"""Rutas de la API del Concesionario (K1 a K5). En su propio archivo para no hacer más largo `app.py`.

Permisos (se comprueban aquí, no en la pantalla):
- **Dueño** (`admin`): todo; solo él pone las reglas de la mesa de compra y elige un régimen de IVA distinto del
  propuesto.
- **Administración** (`recepcion`): stock, compras, gastos, papeles, mesa, señales, facturas y libro del REBU.
- **Comercial** (`profesional`): ve el stock y el precio de venta. Ni compra, ni gastos, ni margen: `coches.sin_costes`.
"""

# Sin `from __future__ import annotations`: FastAPI necesita las anotaciones de verdad (`Ses` y `Conn` son locales).
from datetime import date
from typing import Any

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from . import clientes, coches, lotes_coches, mesa_coches, venta_coches, visto
from . import coches_cuentas as cuentas
from .db import transaccion
from .errores import DatoNoValido, NoEncontrado

_CENT = 10_000_000_000
TABLAS = {"estados": coches.ESTADOS, "combustibles": coches.COMBUSTIBLES, "cambios": coches.CAMBIOS,
          "canales": coches.CANALES, "tributaciones": cuentas.TRIBUTACION, "tipos_gasto": coches.GASTOS,
          "tipos_documento": coches.DOCUMENTOS, "estados_lote": mesa_coches.ESTADOS,
          "formas_coche": venta_coches.FORMAS, "regimenes": cuentas.REGIMENES}


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CocheDatos(_Entrada):
    matricula: str | None = Field(default=None, max_length=20)
    bastidor: str | None = Field(default=None, max_length=30)
    marca: str | None = Field(default=None, max_length=40)
    modelo: str | None = Field(default=None, max_length=60)
    version: str | None = Field(default=None, max_length=60)
    combustible: str | None = Field(default=None, max_length=20)
    cambio: str | None = Field(default=None, max_length=20)
    matriculado: str | None = Field(default=None, max_length=10)
    km: int | None = Field(default=None, ge=0, le=3_000_000)
    color: str | None = Field(default=None, max_length=40)
    notas: str | None = Field(default=None, max_length=1000)
    defectos: str | None = Field(default=None, max_length=2000)
    uso_propio: bool | None = None
    huella_vista: str | None = Field(default=None, max_length=64)  # los datos tal como estaban al abrirlos


class CompraDatos(_Entrada):
    fecha: str = Field(max_length=10)
    canal: str = Field(max_length=20)
    tributacion: str = Field(max_length=20)
    vendedor_nombre: str = Field(max_length=120)
    vendedor_nif: str | None = Field(default=None, max_length=20)
    documento_numero: str = Field(max_length=60)
    precio_cent: int = Field(ge=1, le=_CENT)
    iva_cent: int | None = Field(default=None, ge=0, le=_CENT)
    motivo: str | None = Field(default=None, max_length=300)


class CocheNuevo(CocheDatos):
    estado: str | None = Field(default=None, max_length=20)
    precio_cent: int | None = Field(default=None, ge=1, le=_CENT)
    compra: CompraDatos


class EstadoCoche(_Entrada):
    estado: str = Field(max_length=20)
    motivo: str | None = Field(default=None, max_length=300)


class PrecioCoche(_Entrada):
    precio_cent: int = Field(ge=1, le=_CENT)


class GastoCoche(_Entrada):
    tipo: str = Field(max_length=20)
    concepto: str = Field(max_length=200)
    proveedor: str | None = Field(default=None, max_length=120)
    factura_numero: str | None = Field(default=None, max_length=60)
    fecha: str = Field(max_length=10)
    base_cent: int = Field(ge=1, le=1_000_000_000)
    iva_cent: int = Field(default=0, ge=0, le=1_000_000_000)


class PapelCoche(_Entrada):
    tipo: str = Field(max_length=20)
    fecha: str = Field(max_length=10)
    caduca: str | None = Field(default=None, max_length=10)
    nota: str | None = Field(default=None, max_length=300)
    contenido_base64: str | None = Field(default=None, max_length=11_200_000)  # 8 MB en base64


class MotivoCoche(_Entrada):
    motivo: str = Field(max_length=300)


class ReglasMesa(_Entrada):
    transporte_cent: int
    puesta_a_punto_cent: int
    gestoria_cent: int
    garantia_cent: int
    comision_fija_cent: int
    comision_bp: int
    comision_en_precio: bool = False
    imprevistos_bp: int
    coste_dia_cent: int
    dias_previstos: int
    margen_min_cent: int
    margen_min_bp: int
    escalon_cent: int


class CuentaMesa(_Entrada):
    tributacion: str = Field(max_length=20)
    puja_con_iva: bool = False
    venta_prevista_cent: int = Field(ge=1, le=_CENT)
    transporte_cent: int | None = Field(default=None, ge=0, le=100_000_000)
    puesta_a_punto_cent: int | None = Field(default=None, ge=0, le=100_000_000)
    gestoria_cent: int | None = Field(default=None, ge=0, le=100_000_000)
    garantia_cent: int | None = Field(default=None, ge=0, le=100_000_000)
    puja_cent: int | None = Field(default=None, ge=1, le=_CENT)


class LoteDatos(_Entrada):
    origen: str | None = Field(default=None, max_length=80)
    numero: str | None = Field(default=None, max_length=40)
    marca: str | None = Field(default=None, max_length=40)
    modelo: str | None = Field(default=None, max_length=60)
    version: str | None = Field(default=None, max_length=60)
    matricula: str | None = Field(default=None, max_length=20)
    bastidor: str | None = Field(default=None, max_length=30)
    combustible: str | None = Field(default=None, max_length=20)
    cambio: str | None = Field(default=None, max_length=20)
    matriculado: str | None = Field(default=None, max_length=10)
    km: int | None = Field(default=None, ge=0, le=3_000_000)
    danos: str | None = Field(default=None, max_length=1000)
    enlace: str | None = Field(default=None, max_length=500)
    cierra: str | None = Field(default=None, max_length=16)
    tributacion: str | None = Field(default=None, max_length=20)
    puja_con_iva: bool | None = None
    salida_cent: int | None = Field(default=None, ge=1, le=_CENT)
    venta_prevista_cent: int | None = Field(default=None, ge=1, le=_CENT)
    transporte_cent: int | None = Field(default=None, ge=0, le=100_000_000)
    puesta_a_punto_cent: int | None = Field(default=None, ge=0, le=100_000_000)
    gestoria_cent: int | None = Field(default=None, ge=0, le=100_000_000)
    garantia_cent: int | None = Field(default=None, ge=0, le=100_000_000)


class DecisionLote(_Entrada):
    accion: str = Field(max_length=20)
    importe_cent: int | None = Field(default=None, ge=1, le=_CENT)
    motivo: str | None = Field(default=None, max_length=300)


class SenalCoche(_Entrada):
    cliente_id: int
    precio_cent: int = Field(ge=1, le=_CENT)
    senal_cent: int = Field(default=0, ge=0, le=_CENT)
    forma: str | None = Field(default=None, max_length=20)
    hasta: str = Field(max_length=10)
    condiciones: str = Field(max_length=500)
    nota: str | None = Field(default=None, max_length=200)
    no_residente: bool = False


class AnularSenal(_Entrada):
    motivo: str = Field(max_length=300)
    devolver_cent: int = Field(default=0, ge=0, le=_CENT)
    forma: str | None = Field(default=None, max_length=20)


class CompradorCoche(_Entrada):
    nombre: str | None = Field(default=None, max_length=120)
    nif: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=200)


class VentaCoche(_Entrada):
    cliente_id: int
    precio_cent: int = Field(ge=1, le=_CENT)
    consumidor: bool
    garantia_meses: int | None = Field(default=None, ge=0, le=60)
    garantia_pactada: bool = False
    regimen: str | None = Field(default=None, max_length=10)
    motivo: str | None = Field(default=None, max_length=300)
    destinatario: CompradorCoche | None = None


class CobroCoche(_Entrada):
    forma: str = Field(max_length=20)
    importe_cent: int = Field(ge=1, le=_CENT)
    nota: str | None = Field(default=None, max_length=200)
    no_residente: bool = False
    ya_vista: int | None = None  # lo que ya iba pagado al abrir la pantalla (`visto.cobro`)


class DevolucionCoche(_Entrada):
    cliente_id: int
    forma: str = Field(max_length=20)
    importe_cent: int = Field(ge=1, le=_CENT)
    nota: str | None = Field(default=None, max_length=200)


class EntregaCoche(_Entrada):
    fecha: str = Field(max_length=10)
    km: int = Field(ge=0, le=3_000_000)
    defectos_aceptados: bool = False
    nota: str | None = Field(default=None, max_length=500)


class AvisoGarantia(_Entrada):
    aviso: str = Field(max_length=500)
    recibido: str = Field(max_length=10)


class CierreGarantia(_Entrada):
    solucion: str = Field(max_length=500)
    devuelto: str = Field(max_length=10)


class ArchivoLotes(_Entrada):
    nombre: str = Field(min_length=1, max_length=200)
    contenido_base64: str = Field(min_length=1, max_length=7_000_000)  # 5 MB en base64
    hoja: str | None = Field(default=None, max_length=120)
    origen: str | None = Field(default=None, max_length=80)


class ImportarLotes(ArchivoLotes):
    columnas: dict[str, int] = Field(max_length=30)
    con_titulos: bool = True
    tributacion: str = Field(max_length=20)
    guardar: bool = False


class Busqueda(_Entrada):
    nombre: str = Field(max_length=60)
    marcas: str | None = Field(default=None, max_length=300)
    modelos: str | None = Field(default=None, max_length=300)
    combustible: str | None = Field(default=None, max_length=20)
    cambio: str | None = Field(default=None, max_length=20)
    anio_min: int | None = None
    km_max: int | None = None
    salida_max_cent: int | None = None
    en_precio: bool = False
    activa: bool = True


def _rango(desde: str, hasta: str) -> tuple[str, str]:
    try:
        d, a = date.fromisoformat(desde).isoformat(), date.fromisoformat(hasta).isoformat()
    except ValueError:
        raise DatoNoValido("Las fechas no son válidas (formato AAAA-MM-DD).") from None
    if d > a:
        raise DatoNoValido("La fecha de inicio va después de la de fin.")
    return d, a


def registrar(app: FastAPI, *, Ses: Any, Conn: Any, modulo, gestion, direccion, momento, carpeta) -> None:  # noqa: N803
    """Añade las rutas a la app. Recibe de `crear_app` la sesión, la conexión y las comprobaciones de permisos."""

    def es_gestion(s) -> bool:
        return s.rol in ("admin", "recepcion")

    def _ficha(s, conn, coche_id: int) -> dict:
        v = coches.ficha(conn, coche_id, momento().date())
        return v if es_gestion(s) else coches.sin_costes(v)

    # --- Stock (K1) ---

    @app.get("/api/coches")
    def ver_coches(s: Ses, conn: Conn, filtro: str = "stock", q: str = ""):
        modulo("coches")
        lista = coches.lista(conn, filtro, q[:60], momento().date())
        if not es_gestion(s):
            return {"coches": [coches.sin_costes(c) for c in lista], "resumen": None, **TABLAS}
        return {"coches": lista, "resumen": coches.resumen_stock(lista), **TABLAS}

    @app.get("/api/coches/tablas")
    def tablas_coches(s: Ses):
        """Los textos de los desplegables (no llevan datos de ningún coche)."""
        modulo("coches")
        return TABLAS

    @app.post("/api/coches", status_code=201)
    def nuevo_coche(datos: CocheNuevo, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        d = datos.model_dump(exclude_none=True)
        compra = d.pop("compra")
        with transaccion(conn):
            cid = coches.crear(conn, d, compra, s.persona_id, momento())
        return _ficha(s, conn, cid)

    @app.get("/api/coches/{coche_id}")
    def ver_coche(coche_id: int, s: Ses, conn: Conn):
        modulo("coches")
        return _ficha(s, conn, coche_id)

    @app.patch("/api/coches/{coche_id}")
    def cambiar_coche(coche_id: int, datos: CocheDatos, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            coches.cambiar(conn, coche_id, datos.model_dump(exclude_unset=True), momento().date())
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/{coche_id}/estado")
    def mover_coche(coche_id: int, datos: EstadoCoche, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            coches.mover(conn, coche_id, datos.estado, datos.motivo)
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/{coche_id}/compra")
    def corregir_compra(coche_id: int, datos: CompraDatos, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            coches.apuntar_compra(conn, coche_id, datos.model_dump(exclude_none=True), s.persona_id, momento())
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/{coche_id}/precio")
    def precio_coche(coche_id: int, datos: PrecioCoche, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            coches.poner_precio(conn, coche_id, datos.precio_cent, s.persona_id, momento())
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/{coche_id}/gastos", status_code=201)
    def nuevo_gasto_coche(coche_id: int, datos: GastoCoche, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            coches.apuntar_gasto(conn, coche_id, datos.model_dump(), s.persona_id, momento())
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/gastos/{gasto_id}/anular")
    def anular_gasto_coche(gasto_id: int, datos: MotivoCoche, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            cid = coches.anular_gasto(conn, gasto_id, datos.motivo, s.persona_id, momento())
        return _ficha(s, conn, cid)

    @app.post("/api/coches/{coche_id}/papeles", status_code=201)
    def nuevo_papel_coche(coche_id: int, datos: PapelCoche, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            coches.apuntar_documento(conn, coche_id, datos.model_dump(exclude_none=True), s.persona_id,
                                     carpeta() if datos.contenido_base64 else None, momento())
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/papeles/{documento_id}/retirar")
    def retirar_papel_coche(documento_id: int, datos: MotivoCoche, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            cid = coches.retirar_documento(conn, documento_id, datos.motivo, s.persona_id, momento())
        return _ficha(s, conn, cid)

    @app.get("/api/coches/papeles/{documento_id}/archivo")
    def bajar_papel_coche(documento_id: int, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        d, contenido = coches.leer_documento(conn, carpeta(), documento_id)
        return Response(contenido, media_type=d["mime"],
                        headers={"Content-Disposition": f'inline; filename="papel-{documento_id}"'})

    # --- Mesa de compra (K2): dueño y administración; las reglas, solo el dueño ---

    @app.get("/api/mesa/reglas")
    def ver_reglas_mesa(s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        return {"reglas": mesa_coches.reglas(conn)}

    @app.put("/api/mesa/reglas")
    def guardar_reglas_mesa(datos: ReglasMesa, s: Ses, conn: Conn):
        modulo("coches")
        direccion(s)
        with transaccion(conn):
            return {"reglas": mesa_coches.guardar_reglas(conn, datos.model_dump(), s.persona_id, momento())}

    @app.post("/api/mesa/cuenta")
    def cuenta_mesa(datos: CuentaMesa, s: Ses, conn: Conn):
        """La cuenta mientras se escribe: no guarda nada."""
        modulo("coches")
        gestion(s)
        d = datos.model_dump()
        if d["tributacion"] not in cuentas.TRIBUTACION:
            raise DatoNoValido("Di cómo va el IVA del lote: de eso depende la cuenta.")
        puja = d.pop("puja_cent")
        return mesa_coches.calcular(conn, d, puja)

    @app.get("/api/lotes")
    def ver_lotes(s: Ses, conn: Conn, filtro: str = "abiertos"):
        modulo("coches")
        gestion(s)
        ultimo = conn.execute("SELECT origen FROM lote ORDER BY id DESC LIMIT 1").fetchone()
        return {"lotes": mesa_coches.lista(conn, filtro, momento()), "reglas": mesa_coches.reglas(conn),
                "ultimo_origen": ultimo["origen"] if ultimo else None, **TABLAS}

    @app.post("/api/lotes", status_code=201)
    def nuevo_lote(datos: LoteDatos, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            lid = mesa_coches.crear(conn, datos.model_dump(exclude_none=True), s.persona_id, momento())
        return mesa_coches.ficha(conn, lid, momento())

    # Lotes desde un archivo, búsquedas y lo aprendido (K4). Van antes que «/api/lotes/{lote_id}».

    @app.post("/api/lotes/archivo")
    def analizar_lotes(datos: ArchivoLotes, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        return lotes_coches.analizar(conn, datos.contenido_base64, datos.nombre, datos.origen, datos.hoja)

    @app.post("/api/lotes/importar")
    def importar_lotes(datos: ImportarLotes, s: Ses, conn: Conn):
        """La vista previa; con `guardar`, también el alta."""
        modulo("coches")
        gestion(s)
        if any(not 0 <= c <= 500 for c in datos.columnas.values()):
            raise DatoNoValido("Una de las columnas no existe en el archivo.")
        return lotes_coches.importar_lotes(conn, datos.contenido_base64, datos.nombre, datos.origen or "",
                                           datos.columnas, datos.tributacion, s.persona_id, datos.con_titulos,
                                           datos.hoja, datos.guardar, momento())

    @app.get("/api/lotes/encajan")
    def lotes_que_encajan(s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        return {"lotes": lotes_coches.que_encajan(conn, momento()), "busquedas": lotes_coches.busquedas(conn)}

    @app.get("/api/lotes/aprendido")
    def lotes_aprendido(s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        return lotes_coches.previsto_y_real(conn, momento().date())

    @app.get("/api/lotes/parecidos")
    def lotes_parecidos(s: Ses, conn: Conn, marca: str, modelo: str):
        modulo("coches")
        gestion(s)
        return lotes_coches.vendidos_parecidos(conn, marca[:40], modelo[:60])

    @app.post("/api/lotes/busquedas", status_code=201)
    def nueva_busqueda(datos: Busqueda, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        lotes_coches.guardar_busqueda(conn, datos.model_dump(), s.persona_id, momento=momento())
        return {"busquedas": lotes_coches.busquedas(conn)}

    @app.put("/api/lotes/busquedas/{busqueda_id}")
    def cambiar_busqueda(busqueda_id: int, datos: Busqueda, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        lotes_coches.guardar_busqueda(conn, datos.model_dump(), s.persona_id, busqueda_id)
        return {"busquedas": lotes_coches.busquedas(conn)}

    @app.delete("/api/lotes/busquedas/{busqueda_id}")
    def quitar_busqueda(busqueda_id: int, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        lotes_coches.borrar_busqueda(conn, busqueda_id)
        return {"busquedas": lotes_coches.busquedas(conn)}

    @app.get("/api/lotes/{lote_id}")
    def ver_lote(lote_id: int, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        return mesa_coches.ficha(conn, lote_id, momento())

    @app.patch("/api/lotes/{lote_id}")
    def cambiar_lote(lote_id: int, datos: LoteDatos, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        d = datos.model_dump(exclude_unset=True)
        for c in ("origen", "marca", "modelo", "tributacion", "puja_con_iva"):  # obligatorios: no se vacían
            if c in d and d[c] is None:
                d.pop(c)
        with transaccion(conn):
            mesa_coches.cambiar(conn, lote_id, d)
        return mesa_coches.ficha(conn, lote_id, momento())

    @app.post("/api/lotes/{lote_id}/decision")
    def decidir_lote(lote_id: int, datos: DecisionLote, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            mesa_coches.decidir(conn, lote_id, datos.accion, s.persona_id, datos.importe_cent, datos.motivo,
                                es_dueno=s.rol == "admin", momento=momento())
        return mesa_coches.ficha(conn, lote_id, momento())

    @app.post("/api/lotes/{lote_id}/stock", status_code=201)
    def lote_al_stock(lote_id: int, datos: CocheNuevo, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        d = datos.model_dump(exclude_none=True)
        compra = d.pop("compra")
        with transaccion(conn):
            cid = mesa_coches.al_stock(conn, lote_id, d, compra, s.persona_id, momento())
        return _ficha(s, conn, cid)

    # --- Venta (K3). La señal también la toma el comercial (sin rebajar el precio); facturar, cobrar y devolver, no ---

    def _rastro(s, conn, cliente_id: int) -> None:
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")

    @app.post("/api/coches/{coche_id}/reserva", status_code=201)
    def reservar_coche(coche_id: int, datos: SenalCoche, s: Ses, conn: Conn):
        modulo("coches")
        with transaccion(conn):
            venta_coches.reservar(conn, coche_id, datos.model_dump(), s.persona_id, puede_rebajar=es_gestion(s),
                                  momento=momento())
            _rastro(s, conn, datos.cliente_id)
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/{coche_id}/reserva/anular")
    def anular_reserva_coche(coche_id: int, datos: AnularSenal, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            venta_coches.anular_reserva(conn, coche_id, datos.motivo, s.persona_id, datos.devolver_cent, datos.forma,
                                        momento())
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/{coche_id}/venta", status_code=201)
    def vender_coche(coche_id: int, datos: VentaCoche, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            fid = venta_coches.vender(conn, coche_id, datos.model_dump(), s.persona_id, es_dueno=s.rol == "admin",
                                      momento=momento())
            _rastro(s, conn, datos.cliente_id)
        return {**_ficha(s, conn, coche_id), "factura_id": fid}

    @app.post("/api/coches/{coche_id}/cobros", status_code=201)
    def cobrar_coche(coche_id: int, datos: CobroCoche, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            v = venta_coches.venta_vigente(conn, coche_id)
            if v:
                visto.cobro(datos.ya_vista, venta_coches.pagado(conn, coche_id, v["cliente_id"]))
            venta_coches.cobrar(conn, coche_id, datos.forma, datos.importe_cent, s.persona_id, datos.nota,
                                datos.no_residente, momento())
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/{coche_id}/devoluciones", status_code=201)
    def devolver_coche(coche_id: int, datos: DevolucionCoche, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            venta_coches.devolver(conn, coche_id, datos.cliente_id, datos.forma, datos.importe_cent, s.persona_id,
                                  datos.nota, momento())
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/{coche_id}/entrega", status_code=201)
    def entregar_coche(coche_id: int, datos: EntregaCoche, s: Ses, conn: Conn):
        """La entrega la hace muchas veces el comercial: también la apunta él."""
        modulo("coches")
        with transaccion(conn):
            venta_coches.entregar(conn, coche_id, datos.model_dump(), s.persona_id, momento())
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/{coche_id}/garantia", status_code=201)
    def abrir_garantia_coche(coche_id: int, datos: AvisoGarantia, s: Ses, conn: Conn):
        modulo("coches")
        with transaccion(conn):
            venta_coches.abrir_garantia(conn, coche_id, datos.aviso, datos.recibido, s.persona_id, momento())
        return _ficha(s, conn, coche_id)

    @app.post("/api/coches/{coche_id}/garantia/cerrar")
    def cerrar_garantia_coche(coche_id: int, datos: CierreGarantia, s: Ses, conn: Conn):
        modulo("coches")
        gestion(s)
        with transaccion(conn):
            venta_coches.cerrar_garantia(conn, coche_id, datos.solucion, datos.devuelto, momento())
        return _ficha(s, conn, coche_id)

    @app.get("/api/clientes/{cliente_id}/coches")
    def ver_coches_cliente(cliente_id: int, s: Ses, conn: Conn):
        modulo("coches")
        if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
            raise NoEncontrado("Ese cliente no existe.")
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"coches": venta_coches.de_cliente(conn, cliente_id, momento().date())}

    @app.get("/api/ventas-coches")
    def ver_ventas_coches(s: Ses, conn: Conn, desde: str, hasta: str):
        modulo("coches")
        gestion(s)
        d, a = _rango(desde, hasta)
        return venta_coches.lista(conn, d, a, momento().date())

    @app.get("/api/libro-rebu")
    def ver_libro_rebu(s: Ses, conn: Conn, desde: str, hasta: str):
        modulo("coches")
        gestion(s)
        return {"apuntes": venta_coches.libro_rebu(conn, *_rango(desde, hasta))}

    @app.get("/api/libro-rebu.csv")
    def bajar_libro_rebu(s: Ses, conn: Conn, desde: str, hasta: str):
        modulo("coches")
        gestion(s)
        d, a = _rango(desde, hasta)
        return PlainTextResponse("\ufeff" + venta_coches.libro_csv(conn, d, a), media_type="text/csv; charset=utf-8",
                                 headers={"Content-Disposition": f'attachment; filename="libro-rebu-{d}-{a}.csv"'})
