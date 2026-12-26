"""Rutas de Hostelería (carta, coste por plato, almacén, turnos, sala y registros de cocina). Las monta `app.crear_app`.

Permisos (se comprueban aquí, no en la pantalla):
- **Dueño** y **encargado**: ingredientes, recetas, costes, plan de cocina y su firma. El IVA y el
  margen que se quiere, solo el dueño.
- **Equipo** (cocina y sala): consulta la carta y sus versiones y apunta en cocina. Ni recetas ni costes.
- Almacén: el equipo recibe, cuenta y apunta lo que se tira, sin ver precios ni lo que el programa cree que hay (así el
  recuento es de verdad). Pedidos, mínimos, diferencias y anular una merma, dueño y encargado.
- Turnos: el cuadrante lo hacen dueño y encargado; el equipo ve lo publicado. Cada persona ficha con su PIN, ve su
  registro y contesta a sus correcciones. El de los demás, solo dueño y encargado. Nadie corrige su propio registro,
  salvo el dueño. Los límites del convenio, el dueño.
- Sala: cualquiera del equipo apunta reservas y sienta (coge el teléfono quien está). Las mesas, los servicios y los
  menús cerrados, dueño y encargado; cuántos días se guardan los datos de quien reserva, el dueño.
- La carpeta para la inspección la abre cualquiera: el inspector puede llegar cuando solo está el equipo.
"""

# Sin `from __future__ import annotations`: FastAPI necesita las anotaciones de verdad (`Ses` y `Conn` son locales).
import sqlite3
from collections.abc import Callable

from fastapi import FastAPI, Request, Response
from pydantic import Field

from . import almacen, carta, cocina, copias, sala, turnos, ventas_tpv
from .errores import DatoNoValido
from .limpio import Entrada as _Entrada

GESTION = ("admin", "recepcion")
# Lo que usa este perfil. Lo demás (clientes, citas, caja, facturas…) no existe aquí, aunque la ruta sea nueva.
PERMITIDAS = ("/api/catalogo", "/api/hoy", "/api/sesion", "/api/yo", "/api/carta", "/api/cocina", "/api/almacen",
              "/api/turnos", "/api/sala", "/api/gestion", "/api/copias", "/api/exportar.zip",
              "/api/importar", "/api/importaciones", "/api/red")


def motivo_prohibido(ruta: str) -> str | None:
    if any(ruta == p or ruta.startswith(p + "/") for p in PERMITIDAS):
        return None
    return "Este programa va al lado del TPV: no lleva fichas de clientes ni caja. Eso sigue en el TPV del local."


def hoy(conn: sqlite3.Connection, ahora: str, rol: str, persona_id: int) -> dict:
    return {"dia": ahora[:10], "hosteleria": {"sala": sala.hoy(conn, ahora), "cocina": cocina.hoy(conn, ahora),
                                              "carta": carta.hoy(conn, con_costes=rol in GESTION),
                                              "almacen": almacen.hoy(conn, ahora, rol in GESTION) | (
                                                  {"sin_ventas": ventas_tpv.pendientes(conn, ahora)}
                                                  if rol in GESTION else {}),
                                              "turnos": turnos.hoy(conn, ahora, persona_id, rol in GESTION)},
            "copias": copias.resumen(conn) if rol in GESTION else None}


_HUELLA = Field(default=None, max_length=64)  # lo que enseñaba la pantalla al abrirlo (`visto.py`)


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
    huella_vista: str | None = _HUELLA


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
    huella_vista: str | None = _HUELLA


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
    reserva_id: int | None = None


_FECHA = r"^\d{4}-\d{2}-\d{2}$"


class FichaAlmacen(_Entrada):
    conservacion: str | None = Field(default=None, max_length=12)
    frio_max_d: int | None = None
    minimo_d: int | None = None


class Contacto(_Entrada):
    nombre: str = Field(max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    nota: str | None = Field(default=None, max_length=300)


class LineaPedido(_Entrada):
    ingrediente_id: int
    envases: int


class Pedido(_Entrada):
    proveedor: str = Field(max_length=120)
    para_dia: str | None = Field(default=None, pattern=_FECHA)
    nota: str | None = Field(default=None, max_length=400)
    lineas: list[LineaPedido] = Field(max_length=200)
    huella_vista: str | None = _HUELLA


class PedidoMandado(_Entrada):
    huella_vista: str | None = _HUELLA


class LineaRecibida(_Entrada):
    ingrediente_id: int
    cantidad_d: int
    temp_d: int | None = None
    lote: str | None = Field(default=None, max_length=60)
    fecha_limite: str | None = Field(default=None, pattern=_FECHA)
    fecha_tipo: str | None = Field(default=None, max_length=12)
    sustituto: str | None = Field(default=None, max_length=120)
    aceptado: bool = True
    motivo: str | None = Field(default=None, max_length=300)
    precio_cent: int | None = Field(default=None, ge=0, le=10_000_000)


class Recepcion(_Entrada):
    proveedor: str = Field(default="", max_length=120)
    pedido_id: int | None = None
    albaran: str | None = Field(default=None, max_length=60)
    queda_abierto: bool = False
    lineas: list[LineaRecibida] = Field(max_length=200)


class Partida(_Entrada):
    tirado_d: int | None = None
    # Con esta, las demás caducadas hace más de una semana de las que tampoco queda nada (dirección y recepción).
    antiguas: list[int] | None = Field(default=None, min_length=1, max_length=20000)


class Merma(_Entrada):
    ingrediente_id: int | None = None
    plato_id: int | None = None
    cantidad_d: int
    motivo: str = Field(max_length=12)
    nota: str | None = Field(default=None, max_length=300)


class LineaContada(_Entrada):
    ingrediente_id: int
    contado_d: int


class Recuento(_Entrada):
    lineas: list[LineaContada] = Field(max_length=2000)
    nota: str | None = Field(default=None, max_length=300)


_HORA = r"^([01]\d|2[0-3]):[0-5]\d$"


class ArchivoVentas(_Entrada):
    nombre: str = Field(max_length=200)
    contenido_base64: str
    hoja: str | None = Field(default=None, max_length=80)


class VentasTPV(ArchivoVentas):
    columnas: dict[str, int] = {}
    con_titulos: bool = True
    dia: str | None = Field(default=None, pattern=_FECHA)


class TraerVentas(VentasTPV):
    nombres: dict[str, int | None] = {}


class Turno(_Entrada):
    persona_id: int
    fecha: str = Field(pattern=_FECHA)
    inicio: str = Field(pattern=_HORA)
    fin: str = Field(pattern=_HORA)
    puesto_id: int
    nota: str | None = Field(default=None, max_length=200)
    huella_vista: str | None = _HUELLA


class Semana(_Entrada):
    semana: str = Field(pattern=_FECHA)
    motivo: str | None = Field(default=None, max_length=400)


class Publicar(Semana):
    huella_vista: str | None = _HUELLA  # la semana que se tiene delante al publicarla


class FichaTurnos(_Entrada):
    puesto_id: int | None = None
    semana_min: int | None = None
    menor: bool = False


class AjustesTurnos(_Entrada):
    max_dia_min: int
    descanso_min: int
    convenio: str | None = Field(default=None, max_length=300)


class QuienFicha(_Entrada):
    persona_id: int
    pin: str = Field(min_length=1, max_length=8)
    tipo: str | None = Field(default=None, max_length=8)


class Correccion(_Entrada):
    motivo: str = Field(max_length=300)
    persona_id: int | None = None
    fichaje_id: int | None = None
    tipo: str | None = Field(default=None, max_length=8)
    momento: str | None = Field(default=None, max_length=19)
    quitar: bool = False


class Visto(_Entrada):
    conforme: bool
    nota: str | None = Field(default=None, max_length=400)


class Peticion(_Entrada):
    fecha: str = Field(pattern=_FECHA)
    texto: str = Field(max_length=400)


class Reserva(_Entrada):
    fecha: str = Field(pattern=_FECHA)
    servicio_id: int
    hora: str = Field(pattern=_HORA)
    personas: int
    nombre: str = Field(max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    nota: str | None = Field(default=None, max_length=300)
    zona_id: int | None = None
    alergias: list[int] = Field(default=[], max_length=14)
    mesas: list[int] = Field(default=[], max_length=30)
    espera: bool = False
    sentar: bool = False
    origen: str = Field(default="telefono", pattern="^(telefono|local)$")
    menu_id: int | None = None
    encargo: bool = False
    senal_cent: int = Field(default=0, ge=0, le=100_000_000)
    huella_vista: str | None = _HUELLA


class EstadoReserva(_Entrada):
    estado: str = Field(max_length=12)


class ServicioSala(_Entrada):
    nombre: str = Field(max_length=60)
    desde: str = Field(pattern=_HORA)
    hasta: str = Field(pattern=_HORA)
    estancia_min: int
    dias: list[int] = Field(max_length=7)
    activo: bool = True


class ZonaSala(_Entrada):
    nombre: str = Field(max_length=60)
    activo: bool = True


class Mesa(_Entrada):
    zona_id: int
    nombre: str = Field(max_length=30)
    plazas: int
    juntas: list[int] = Field(default=[], max_length=30)
    activo: bool = True


class Menu(_Entrada):
    nombre: str = Field(max_length=100)
    precio_cent: int
    platos: list[int] = Field(max_length=60)
    activo: bool = True


class BorrarDatos(_Entrada):
    dias: int


def montar(app: FastAPI, Ses, Conn, modulo: Callable, gestion: Callable, direccion: Callable,  # noqa: N803
           ahora: Callable[[], str], comprueba_pin: Callable) -> None:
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
        return carta.consulta(conn, [int(x) if x.isdecimal() else 0 for x in alergias.split(",")][:14])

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
        carta.poner_alergenos(conn, s.persona_id, ahora(), ingrediente_id, [a.model_dump() for a in datos.alergenos],
                              datos.huella_vista)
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

    # --- almacén ---
    @app.get("/api/almacen")
    def ver_almacen(s: Ses, conn: Conn):
        modulo("almacen")
        g = s.rol in GESTION
        return {"dia": ahora()[:10], "ingredientes": almacen.existencias(conn, con_cifras=g),
                "partidas": almacen.partidas(conn, ahora()), "llegan": almacen.pedidos(conn, g, abiertos=True),
                "conservacion": almacen.CONSERVACION, "motivos": almacen.MOTIVOS,
                "proveedores": [p["nombre"] for p in almacen.proveedores(conn)],
                "platos": [dict(f) for f in conn.execute("SELECT id, nombre, tipo, unidad FROM plato WHERE activo = 1"
                                                         " AND id IN (SELECT plato_id FROM plato_linea)"
                                                         " ORDER BY nombre COLLATE NOCASE")]}

    @app.put("/api/almacen/ingredientes/{ingrediente_id}")
    def poner_ficha_almacen(ingrediente_id: int, datos: FichaAlmacen, s: Ses, conn: Conn):
        manda(s, "almacen")
        almacen.poner_ficha(conn, ingrediente_id, **datos.model_dump())
        return {"ok": True}

    @app.put("/api/almacen/proveedores")
    def poner_proveedor(datos: Contacto, s: Ses, conn: Conn):
        manda(s, "almacen")
        almacen.poner_proveedor(conn, **datos.model_dump())
        return {"ok": True}

    @app.get("/api/almacen/pedidos")
    def ver_pedidos(s: Ses, conn: Conn, dias: int = 3):
        manda(s, "almacen")
        return {"sugerido": almacen.sugerencias(conn, dias), "pedidos": almacen.pedidos(conn, True),
                "proveedores": almacen.proveedores(conn)}

    @app.post("/api/almacen/pedidos", status_code=201)
    def nuevo_pedido(datos: Pedido, s: Ses, conn: Conn):
        manda(s, "almacen")
        return {"id": almacen.guardar_pedido(conn, s.persona_id, ahora(), **datos.model_dump())}

    @app.put("/api/almacen/pedidos/{pedido_id}")
    def cambiar_pedido(pedido_id: int, datos: Pedido, s: Ses, conn: Conn):
        manda(s, "almacen")
        return {"id": almacen.guardar_pedido(conn, s.persona_id, ahora(), **datos.model_dump(), pedido_id=pedido_id)}

    @app.post("/api/almacen/pedidos/{pedido_id}/mandado")
    def pedido_mandado(pedido_id: int, s: Ses, conn: Conn, datos: PedidoMandado | None = None):
        manda(s, "almacen")
        almacen.marcar_pedido(conn, s.persona_id, ahora(), pedido_id, datos.huella_vista if datos else None)
        return {"ok": True}

    @app.post("/api/almacen/pedidos/{pedido_id}/cerrar")
    def cerrar_pedido(pedido_id: int, s: Ses, conn: Conn):
        manda(s, "almacen")
        return {"estado": almacen.cerrar_pedido(conn, s.persona_id, ahora(), pedido_id)}

    @app.get("/api/almacen/recepciones")
    def ver_recepciones(s: Ses, conn: Conn, busca: str = ""):
        modulo("almacen")
        return {"recepciones": almacen.recepciones(conn, busca=busca[:80])}

    @app.post("/api/almacen/recepciones", status_code=201)
    def recibir_mercancia(datos: Recepcion, s: Ses, conn: Conn):
        modulo("almacen")
        return almacen.recibir(conn, s.persona_id, ahora(), **datos.model_dump(), con_precios=s.rol in GESTION)

    @app.post("/api/almacen/recepciones/{recepcion_id}/notas", status_code=201)
    def anotar_recepcion(recepcion_id: int, datos: Texto, s: Ses, conn: Conn):
        modulo("almacen")
        almacen.anotar_recepcion(conn, s.persona_id, ahora(), recepcion_id, datos.texto)
        return {"ok": True}

    @app.post("/api/almacen/partidas/{linea_id}/cerrar", status_code=201)
    def cerrar_partida(linea_id: int, datos: Partida, s: Ses, conn: Conn):
        modulo("almacen")
        if datos.antiguas:
            gestion(s)
            if datos.tirado_d is not None:
                raise DatoNoValido("Lo que se tira se apunta partida a partida.")
            return {"cerradas": almacen.cerrar_antiguas(conn, s.persona_id, ahora(), [linea_id, *datos.antiguas])}
        almacen.cerrar_partida(conn, s.persona_id, ahora(), linea_id, datos.tirado_d)
        return {"ok": True}

    @app.get("/api/almacen/mermas")
    def ver_mermas(s: Ses, conn: Conn, desde: str, hasta: str):
        manda(s, "almacen")
        return almacen.mermas(conn, desde, hasta)

    @app.post("/api/almacen/mermas", status_code=201)
    def apuntar_merma(datos: Merma, s: Ses, conn: Conn):
        modulo("almacen")
        return {"id": almacen.tirar(conn, s.persona_id, ahora(), **datos.model_dump())}

    @app.post("/api/almacen/mermas/{merma_id}/anular", status_code=201)
    def anular_merma(merma_id: int, datos: Texto, s: Ses, conn: Conn):
        manda(s, "almacen")
        almacen.anular_merma(conn, s.persona_id, ahora(), merma_id, datos.texto)
        return {"ok": True}

    @app.get("/api/almacen/recuentos")
    def ver_recuentos(s: Ses, conn: Conn):
        manda(s, "almacen")
        return {"recuentos": almacen.recuentos(conn)}

    @app.post("/api/almacen/recuentos", status_code=201)
    def apuntar_recuento(datos: Recuento, s: Ses, conn: Conn):
        modulo("almacen")
        return {"id": almacen.contar(conn, s.persona_id, ahora(), [x.model_dump() for x in datos.lineas], datos.nota)}

    # --- ventas del TPV ---
    @app.get("/api/almacen/ventas")
    def ver_ventas(s: Ses, conn: Conn):
        manda(s, "ventas")
        return {"archivos": ventas_tpv.archivos(conn), "periodos": ventas_tpv.periodos(conn)}

    @app.post("/api/almacen/ventas/analizar")
    def analizar_ventas(datos: ArchivoVentas, s: Ses, conn: Conn):
        manda(s, "ventas")
        return ventas_tpv.analizar(datos.contenido_base64, datos.nombre, datos.hoja)

    @app.post("/api/almacen/ventas/vista")
    def vista_ventas(datos: VentasTPV, s: Ses, conn: Conn):
        manda(s, "ventas")
        return ventas_tpv.vista(conn, ahora(), datos.model_dump())

    @app.post("/api/almacen/ventas", status_code=201)
    def traer_ventas(datos: TraerVentas, s: Ses, conn: Conn):
        manda(s, "ventas")
        d = datos.model_dump()
        return ventas_tpv.traer(conn, s.persona_id, ahora(), d, d.pop("nombres"))

    @app.post("/api/almacen/ventas/{archivo_id}/deshacer", status_code=201)
    def deshacer_ventas(archivo_id: int, s: Ses, conn: Conn):
        manda(s, "ventas")
        ventas_tpv.deshacer(conn, s.persona_id, ahora(), archivo_id)
        return {"ok": True}

    # --- turnos y jornada ---
    def suyo(s, persona_id: int | None) -> int:
        """De quién se pide el registro: el propio, siempre; el de otra persona, dueño y encargado."""
        modulo("turnos")
        if persona_id is None or persona_id == s.persona_id:
            return s.persona_id
        gestion(s)
        return persona_id

    @app.get("/api/turnos")
    def ver_cuadrante(s: Ses, conn: Conn, semana: str | None = None):
        modulo("turnos")
        return turnos.cuadrante(conn, semana or ahora()[:10], s.rol in GESTION)

    @app.post("/api/turnos", status_code=201)
    def nuevo_turno(datos: Turno, s: Ses, conn: Conn):
        manda(s, "turnos")
        return {"id": turnos.poner_turno(conn, s.persona_id, ahora(), **datos.model_dump())}

    @app.put("/api/turnos/turno/{turno_id}")
    def cambiar_turno(turno_id: int, datos: Turno, s: Ses, conn: Conn):
        manda(s, "turnos")
        return {"id": turnos.poner_turno(conn, s.persona_id, ahora(), **datos.model_dump(), turno_id=turno_id)}

    @app.delete("/api/turnos/turno/{turno_id}")
    def quitar_turno(turno_id: int, s: Ses, conn: Conn, huella_vista: str | None = None):
        manda(s, "turnos")
        turnos.quitar_turno(conn, turno_id, huella_vista)
        return {"ok": True}

    @app.post("/api/turnos/semana/copiar")
    def copiar_semana(datos: Semana, s: Ses, conn: Conn):
        manda(s, "turnos")
        return turnos.copiar_semana(conn, s.persona_id, ahora(), datos.semana)

    @app.post("/api/turnos/semana/publicar", status_code=201)
    def publicar_semana(datos: Publicar, s: Ses, conn: Conn):
        manda(s, "turnos")
        turnos.publicar(conn, s.persona_id, ahora(), datos.semana, datos.motivo, datos.huella_vista)
        return {"ok": True}

    @app.put("/api/turnos/personas/{persona_id}")
    def ficha_turnos(persona_id: int, datos: FichaTurnos, s: Ses, conn: Conn):
        manda(s, "turnos")
        turnos.poner_ficha(conn, persona_id, **datos.model_dump())
        return {"ok": True}

    @app.put("/api/turnos/ajustes")
    def ajustes_turnos(datos: AjustesTurnos, s: Ses, conn: Conn):
        modulo("turnos")
        direccion(s)
        turnos.poner_ajustes(conn, **datos.model_dump())
        return {"ok": True}

    @app.get("/api/turnos/fichar")
    def quien_ficha(s: Ses, conn: Conn):
        modulo("turnos")
        return {"equipo": [{"id": p["id"], "nombre": p["nombre"], "puesto": p["puesto"]} for p in turnos.equipo(conn)]}

    @app.post("/api/turnos/fichar")
    def fichar(datos: QuienFicha, request: Request, s: Ses, conn: Conn):
        """Con el PIN de quien ficha, aunque la tablet esté abierta con otra persona. Sin `tipo`, dice cómo está."""
        modulo("turnos")
        comprueba_pin(conn, datos.persona_id, datos.pin, request)
        if datos.tipo is None:
            return turnos.situacion(conn, datos.persona_id, ahora())
        return turnos.fichar(conn, datos.persona_id, ahora(), datos.tipo)

    @app.get("/api/turnos/registro")
    def ver_registro(s: Ses, conn: Conn, desde: str, hasta: str, persona_id: int | None = None):
        p = suyo(s, persona_id)
        return turnos.registro(conn, p, desde, hasta, ahora()) | {
            "peticiones": turnos.peticiones(conn, p), "puede_corregir": s.rol == "admin" or (
                s.rol in GESTION and p != s.persona_id)}

    @app.get("/api/turnos/registro.csv")
    def registro_csv(s: Ses, conn: Conn, desde: str, hasta: str, persona_id: int | None = None, todos: bool = False):
        if todos:
            manda(s, "turnos")
            personas = [p["id"] for p in turnos.equipo(conn, todos=True)]  # también quien ya no está (cuatro años)
        else:
            personas = [suyo(s, persona_id)]
        contenido = turnos.registro_csv(conn, personas, desde, hasta, ahora())
        return Response(contenido, media_type="text/csv; charset=utf-8", headers={
            "Content-Disposition": f'attachment; filename="registro-de-jornada-{desde[:10]}-{hasta[:10]}.csv"',
            "Cache-Control": "no-store"})

    @app.get("/api/turnos/fichajes")
    def ver_fichajes(s: Ses, conn: Conn, fecha: str, persona_id: int):
        manda(s, "turnos")
        return {"fichajes": turnos.fichajes_del_dia(conn, persona_id, fecha)}

    @app.post("/api/turnos/correcciones", status_code=201)
    def corregir_fichaje(datos: Correccion, s: Ses, conn: Conn):
        manda(s, "turnos")
        de = turnos.de_quien(conn, datos.fichaje_id) if datos.fichaje_id is not None else datos.persona_id
        if de == s.persona_id:
            direccion(s)
        return {"id": turnos.corregir(conn, s.persona_id, ahora(), **datos.model_dump())}

    @app.post("/api/turnos/correcciones/{fichaje_id}/visto", status_code=201)
    def contestar_correccion(fichaje_id: int, datos: Visto, s: Ses, conn: Conn):
        modulo("turnos")
        turnos.responder(conn, s.persona_id, ahora(), fichaje_id, datos.conforme, datos.nota)
        return {"ok": True}

    @app.get("/api/turnos/peticiones")
    def ver_peticiones(s: Ses, conn: Conn):
        manda(s, "turnos")
        return {"peticiones": turnos.peticiones(conn)}

    @app.post("/api/turnos/peticiones", status_code=201)
    def pedir_correccion(datos: Peticion, s: Ses, conn: Conn):
        modulo("turnos")
        return {"id": turnos.pedir(conn, s.persona_id, ahora(), datos.fecha, datos.texto)}

    @app.post("/api/turnos/peticiones/{peticion_id}/contestar", status_code=201)
    def contestar_peticion(peticion_id: int, datos: Texto, s: Ses, conn: Conn):
        manda(s, "turnos")
        turnos.resolver(conn, s.persona_id, ahora(), peticion_id, datos.texto)
        return {"ok": True}

    @app.get("/api/turnos/horas")
    def ver_horas(s: Ses, conn: Conn, semana: str | None = None):
        manda(s, "turnos")
        return turnos.previsto_y_hecho(conn, semana or ahora()[:10], ahora())

    # --- sala ---
    @app.get("/api/sala/dia")
    def ver_sala(s: Ses, conn: Conn, fecha: str | None = None):
        modulo("sala")
        sala.borrar_pasadas(conn, ahora())
        return sala.dia(conn, fecha or ahora()[:10], ahora())

    @app.get("/api/sala/proponer")
    def proponer_mesa(s: Ses, conn: Conn, fecha: str, servicio_id: int, hora: str, personas: int,
                      zona_id: int | None = None, reserva_id: int | None = None):
        modulo("sala")
        if not sala.HORA.fullmatch(hora) or not 1 <= personas <= 500:
            raise DatoNoValido("Di la hora y cuántas personas son.")
        return {"opciones": sala.proponer(conn, fecha, servicio_id, hora, personas, zona_id, reserva_id,
                                          ahora())}

    @app.post("/api/sala/reservas", status_code=201)
    def nueva_reserva(datos: Reserva, s: Ses, conn: Conn):
        modulo("sala")
        return sala.guardar(conn, s.persona_id, ahora(), datos.model_dump())

    @app.put("/api/sala/reservas/{reserva_id}")
    def cambiar_reserva(reserva_id: int, datos: Reserva, s: Ses, conn: Conn):
        modulo("sala")
        return sala.guardar(conn, s.persona_id, ahora(), datos.model_dump(), reserva_id)

    @app.post("/api/sala/reservas/{reserva_id}/estado")
    def mover_reserva(reserva_id: int, datos: EstadoReserva, s: Ses, conn: Conn):
        modulo("sala")
        sala.mover(conn, s.persona_id, ahora(), reserva_id, datos.estado)
        return {"ok": True}

    @app.post("/api/sala/reservas/{reserva_id}/avisada")
    def reserva_avisada(reserva_id: int, s: Ses, conn: Conn):
        modulo("sala")
        sala.avisar(conn, s.persona_id, ahora(), reserva_id)
        return {"ok": True}

    @app.post("/api/sala/reservas/{reserva_id}/senal")
    def senal_cobrada(reserva_id: int, s: Ses, conn: Conn):
        modulo("sala")
        sala.cobrar_senal(conn, s.persona_id, ahora(), reserva_id)
        return {"ok": True}

    @app.get("/api/sala/reservas/{reserva_id}/alergias")
    def alergias_reserva(reserva_id: int, s: Ses, conn: Conn):
        modulo("sala")
        return sala.alergias_de(conn, reserva_id)

    @app.get("/api/sala/local")
    def ver_local(s: Ses, conn: Conn):
        manda(s, "sala")
        return sala.local(conn, todo=True) | {"menus": sala.menus(conn, todos=True), "platos": [
            dict(f) for f in conn.execute("SELECT id, nombre, categoria FROM plato WHERE tipo = 'plato' AND activo = 1"
                                          " ORDER BY nombre COLLATE NOCASE")]}

    @app.post("/api/sala/servicios", status_code=201)
    def nuevo_servicio_sala(datos: ServicioSala, s: Ses, conn: Conn):
        manda(s, "sala")
        return {"id": sala.guardar_servicio(conn, datos.model_dump())}

    @app.put("/api/sala/servicios/{servicio_id}")
    def cambiar_servicio_sala(servicio_id: int, datos: ServicioSala, s: Ses, conn: Conn):
        manda(s, "sala")
        return {"id": sala.guardar_servicio(conn, datos.model_dump(), servicio_id, ahora())}

    @app.post("/api/sala/zonas", status_code=201)
    def nueva_zona_sala(datos: ZonaSala, s: Ses, conn: Conn):
        manda(s, "sala")
        return {"id": sala.guardar_zona(conn, ahora(), datos.nombre)}

    @app.put("/api/sala/zonas/{zona_id}")
    def cambiar_zona_sala(zona_id: int, datos: ZonaSala, s: Ses, conn: Conn):
        manda(s, "sala")
        return {"id": sala.guardar_zona(conn, ahora(), datos.nombre, datos.activo, zona_id)}

    @app.post("/api/sala/mesas", status_code=201)
    def nueva_mesa(datos: Mesa, s: Ses, conn: Conn):
        manda(s, "sala")
        return {"id": sala.guardar_mesa(conn, ahora(), datos.model_dump())}

    @app.put("/api/sala/mesas/{mesa_id}")
    def cambiar_mesa(mesa_id: int, datos: Mesa, s: Ses, conn: Conn):
        manda(s, "sala")
        return {"id": sala.guardar_mesa(conn, ahora(), datos.model_dump(), mesa_id)}

    @app.post("/api/sala/menus", status_code=201)
    def nuevo_menu(datos: Menu, s: Ses, conn: Conn):
        manda(s, "sala")
        return {"id": sala.guardar_menu(conn, **datos.model_dump())}

    @app.put("/api/sala/menus/{menu_id}")
    def cambiar_menu(menu_id: int, datos: Menu, s: Ses, conn: Conn):
        manda(s, "sala")
        return {"id": sala.guardar_menu(conn, **datos.model_dump(), menu_id=menu_id)}

    @app.put("/api/sala/ajustes")
    def ajustes_sala(datos: BorrarDatos, s: Ses, conn: Conn):
        modulo("sala")
        direccion(s)
        sala.poner_borrado(conn, datos.dias)
        return {"ok": True}
