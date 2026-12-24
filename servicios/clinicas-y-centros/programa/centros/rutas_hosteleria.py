"""Rutas de Hostelería (carta, coste por plato y registros de cocina). Las monta `app.crear_app`.

Permisos (se comprueban aquí, no en la pantalla):
- **Dueño** y **encargado**: ingredientes, recetas, costes, plan de cocina y su firma. El IVA y el
  margen que se quiere, solo el dueño.
- **Equipo** (cocina y sala): consulta la carta y sus versiones y apunta en cocina. Ni recetas ni costes.
- La carpeta para la inspección la abre cualquiera: el inspector puede llegar cuando solo está el equipo.
"""

# Sin `from __future__ import annotations`: FastAPI necesita las anotaciones de verdad (`Ses` y `Conn` son locales).
import sqlite3
from collections.abc import Callable

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from . import carta, cocina, copias

GESTION = ("admin", "recepcion")
# Lo que usa este perfil. Lo demás (clientes, citas, caja, facturas…) no existe aquí, aunque la ruta sea nueva.
PERMITIDAS = ("/api/catalogo", "/api/hoy", "/api/sesion", "/api/yo", "/api/carta", "/api/cocina", "/api/gestion",
              "/api/copias", "/api/exportar.zip", "/api/importaciones", "/api/red")


def motivo_prohibido(ruta: str) -> str | None:
    if any(ruta == p or ruta.startswith(p + "/") for p in PERMITIDAS):
        return None
    return "Este programa lleva la carta y la cocina: las reservas, los clientes y la caja siguen en el TPV del local."


def hoy(conn: sqlite3.Connection, ahora: str, rol: str) -> dict:
    return {"dia": ahora[:10], "hosteleria": {"cocina": cocina.hoy(conn, ahora),
                                              "carta": carta.hoy(conn, con_costes=rol in GESTION)},
            "copias": copias.resumen(conn) if rol in GESTION else None}


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class IngredienteNuevo(_Entrada):
    nombre: str = Field(max_length=120)
    unidad: str = Field(max_length=2)


class IngredienteCambio(_Entrada):
    nombre: str | None = Field(default=None, max_length=120)
    activo: bool | None = None


class Alergeno(_Entrada):
    codigo: int
    tipo: str = Field(default="contiene", max_length=8)
    cuales: list[str] = Field(default=[], max_length=8)


class Alergenos(_Entrada):
    alergenos: list[Alergeno] = Field(max_length=14)


class Precio(_Entrada):
    proveedor: str = Field(max_length=120)
    formato: str = Field(max_length=100)
    cantidad_d: int
    precio_cent: int
    fecha: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class Linea(_Entrada):
    ingrediente_id: int | None = None
    elaboracion_id: int | None = None
    cantidad_d: int
    merma_bp: int = 0


class Puede(_Entrada):
    codigo: int
    motivo: str = Field(max_length=300)


class Plato(_Entrada):
    nombre: str = Field(max_length=120)
    tipo: str = Field(max_length=12)
    categoria: str | None = Field(default=None, max_length=60)
    descripcion: str | None = Field(default=None, max_length=400)
    rinde_d: int
    unidad: str | None = Field(default=None, max_length=6)
    precio_cent: int | None = Field(default=None, ge=0, le=1_000_000)
    en_carta: bool = False
    activo: bool = True
    lineas: list[Linea] = Field(default=[], max_length=80)
    puede: list[Puede] = Field(default=[], max_length=14)


class Ajustes(_Entrada):
    iva_bp: int | None = None
    margen_min_bp: int | None = None


class Punto(_Entrada):
    nombre: str = Field(max_length=100)
    regla: str = Field(max_length=20)
    min_d: int | None = Field(default=None, ge=-1000, le=3000)
    max_d: int | None = Field(default=None, ge=-1000, le=3000)
    hora_1: str = Field(max_length=5)
    hora_2: str | None = Field(default=None, max_length=5)
    activo: bool = True


class Zona(_Entrada):
    nombre: str = Field(max_length=100)
    como: str = Field(max_length=400)
    cada_dias: int
    activo: bool = True


class Firma(_Entrada):
    responsable: str = Field(max_length=120)


class Lectura(_Entrada):
    punto_id: int
    turno: int
    valor_d: int
    nota: str | None = Field(default=None, max_length=300)


class Texto(_Entrada):
    texto: str = Field(max_length=400)


class Proceso(_Entrada):
    tipo: str = Field(max_length=12)
    nombre: str = Field(max_length=120)
    valor_d: int | None = None


class LecturaProceso(_Entrada):
    valor_d: int
    quince: bool = False


class Limpieza(_Entrada):
    zona_id: int
    nota: str | None = Field(default=None, max_length=300)


class Testigo(_Entrada):
    plato: str = Field(max_length=120)
    motivo: str = Field(max_length=200)
    gramos: int
    donde: str = Field(max_length=12)


def montar(app: FastAPI, Ses, Conn, modulo: Callable, gestion: Callable, direccion: Callable,  # noqa: N803
           ahora: Callable[[], str]) -> None:
    def manda(s, cual: str = "carta") -> None:
        modulo(cual)
        gestion(s)

    # --- carta ---
    @app.get("/api/carta")
    def ver_carta(s: Ses, conn: Conn):
        modulo("carta")
        return {"version": carta.version(conn), "alergenos": carta.tabla(),
                "avisos": {"alergenos": carta.AVISO_ALERGENOS, "llevar": carta.AVISO_LLEVAR}}

    @app.get("/api/carta/versiones")
    def ver_versiones(s: Ses, conn: Conn):
        modulo("carta")
        return {"versiones": carta.versiones(conn)}

    @app.get("/api/carta/versiones/{numero}")
    def ver_version(numero: int, s: Ses, conn: Conn):
        modulo("carta")
        return carta.version(conn, numero)

    @app.get("/api/carta/consulta")
    def consultar_mesa(s: Ses, conn: Conn, alergias: str):
        modulo("carta")
        return carta.consulta(conn, [int(x) if x.isdigit() else 0 for x in alergias.split(",")][:14])

    @app.get("/api/carta/ingredientes")
    def ver_ingredientes(s: Ses, conn: Conn):
        manda(s)
        return {"ingredientes": carta.ingredientes(conn), "alergenos": carta.tabla()}

    @app.post("/api/carta/ingredientes", status_code=201)
    def nuevo_ingrediente(datos: IngredienteNuevo, s: Ses, conn: Conn):
        manda(s)
        return {"id": carta.crear_ingrediente(conn, s.persona_id, ahora(), datos.nombre, datos.unidad)}

    @app.patch("/api/carta/ingredientes/{ingrediente_id}")
    def cambiar_ingrediente(ingrediente_id: int, datos: IngredienteCambio, s: Ses, conn: Conn):
        manda(s)
        carta.cambiar_ingrediente(conn, s.persona_id, ahora(), ingrediente_id, datos.nombre, datos.activo)
        return {"ok": True}

    @app.put("/api/carta/ingredientes/{ingrediente_id}/alergenos")
    def poner_alergenos(ingrediente_id: int, datos: Alergenos, s: Ses, conn: Conn):
        manda(s)
        carta.poner_alergenos(conn, s.persona_id, ahora(), ingrediente_id, [a.model_dump() for a in datos.alergenos])
        return {"ok": True}

    @app.post("/api/carta/ingredientes/{ingrediente_id}/precios", status_code=201)
    def poner_precio(ingrediente_id: int, datos: Precio, s: Ses, conn: Conn):
        manda(s)
        return carta.poner_precio(conn, s.persona_id, ahora(), ingrediente_id, **datos.model_dump())

    @app.get("/api/carta/platos")
    def ver_platos(s: Ses, conn: Conn):
        manda(s)
        return {"platos": carta.platos(conn), "ajustes": carta.ajustes(conn), "alergenos": carta.tabla()}

    @app.get("/api/carta/platos/{plato_id}")
    def ver_plato(plato_id: int, s: Ses, conn: Conn):
        manda(s)
        return carta.ver_plato(conn, plato_id)

    @app.post("/api/carta/platos", status_code=201)
    def nuevo_plato(datos: Plato, s: Ses, conn: Conn):
        manda(s)
        return {"id": carta.guardar_plato(conn, s.persona_id, ahora(), datos.model_dump())}

    @app.put("/api/carta/platos/{plato_id}")
    def guardar_plato(plato_id: int, datos: Plato, s: Ses, conn: Conn):
        manda(s)
        return {"id": carta.guardar_plato(conn, s.persona_id, ahora(), datos.model_dump(), plato_id)}

    @app.put("/api/carta/ajustes")
    def poner_ajustes(datos: Ajustes, s: Ses, conn: Conn):
        modulo("carta")
        direccion(s)
        carta.poner_ajustes(conn, datos.iva_bp, datos.margen_min_bp)
        return {"ok": True}

    # --- cocina ---
    @app.get("/api/cocina")
    def ver_cocina(s: Ses, conn: Conn):
        modulo("cocina")
        return cocina.dia(conn, ahora())

    @app.post("/api/cocina/lecturas", status_code=201)
    def apuntar_lectura(datos: Lectura, s: Ses, conn: Conn):
        modulo("cocina")
        return cocina.apuntar(conn, s.persona_id, ahora(), datos.punto_id, datos.turno, datos.valor_d, datos.nota)

    @app.post("/api/cocina/lecturas/{lectura_id}/medida", status_code=201)
    def apuntar_medida(lectura_id: int, datos: Texto, s: Ses, conn: Conn):
        modulo("cocina")
        cocina.medida(conn, s.persona_id, ahora(), lectura_id, datos.texto)
        return {"ok": True}

    @app.post("/api/cocina/procesos", status_code=201)
    def empezar_proceso(datos: Proceso, s: Ses, conn: Conn):
        modulo("cocina")
        return {"id": cocina.empezar(conn, s.persona_id, ahora(), datos.tipo, datos.nombre, datos.valor_d)}

    @app.post("/api/cocina/procesos/{proceso_id}/lecturas", status_code=201)
    def leer_proceso(proceso_id: int, datos: LecturaProceso, s: Ses, conn: Conn):
        modulo("cocina")
        return cocina.leer_proceso(conn, s.persona_id, ahora(), proceso_id, datos.valor_d, datos.quince)

    @app.post("/api/cocina/procesos/{proceso_id}/descartar")
    def descartar_proceso(proceso_id: int, datos: Texto, s: Ses, conn: Conn):
        modulo("cocina")
        cocina.descartar(conn, s.persona_id, ahora(), proceso_id, datos.texto)
        return {"ok": True}

    @app.post("/api/cocina/limpieza", status_code=201)
    def apuntar_limpieza(datos: Limpieza, s: Ses, conn: Conn):
        modulo("cocina")
        cocina.limpiar(conn, s.persona_id, ahora(), datos.zona_id, datos.nota)
        return {"ok": True}

    @app.post("/api/cocina/testigos", status_code=201)
    def nuevo_testigo(datos: Testigo, s: Ses, conn: Conn):
        modulo("cocina")
        return {"id": cocina.guardar_testigo(conn, s.persona_id, ahora(), **datos.model_dump())}

    @app.post("/api/cocina/testigos/{testigo_id}/tirar")
    def tirar_testigo(testigo_id: int, s: Ses, conn: Conn):
        modulo("cocina")
        cocina.tirar_testigo(conn, s.persona_id, ahora(), testigo_id)
        return {"ok": True}

    @app.get("/api/cocina/carpeta")
    def ver_carpeta(s: Ses, conn: Conn, desde: str, hasta: str):
        modulo("cocina")
        return cocina.carpeta(conn, desde, hasta, ahora())

    @app.get("/api/cocina/plan")
    def ver_plan(s: Ses, conn: Conn):
        modulo("cocina")
        return cocina.plan(conn)

    @app.post("/api/cocina/plan/puntos", status_code=201)
    def nuevo_punto(datos: Punto, s: Ses, conn: Conn):
        manda(s, "cocina")
        return {"id": cocina.guardar_punto(conn, datos.model_dump())}

    @app.put("/api/cocina/plan/puntos/{punto_id}")
    def cambiar_punto(punto_id: int, datos: Punto, s: Ses, conn: Conn):
        manda(s, "cocina")
        return {"id": cocina.guardar_punto(conn, datos.model_dump(), punto_id)}

    @app.post("/api/cocina/plan/zonas", status_code=201)
    def nueva_zona(datos: Zona, s: Ses, conn: Conn):
        manda(s, "cocina")
        return {"id": cocina.guardar_zona(conn, datos.model_dump())}

    @app.put("/api/cocina/plan/zonas/{zona_id}")
    def cambiar_zona(zona_id: int, datos: Zona, s: Ses, conn: Conn):
        manda(s, "cocina")
        return {"id": cocina.guardar_zona(conn, datos.model_dump(), zona_id)}

    @app.post("/api/cocina/plan/firma", status_code=201)
    def firmar_plan(datos: Firma, s: Ses, conn: Conn):
        manda(s, "cocina")
        return {"numero": cocina.firmar_plan(conn, s.persona_id, ahora(), datos.responsable)}
