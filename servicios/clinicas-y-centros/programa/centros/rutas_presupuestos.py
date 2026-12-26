"""Rutas de Presupuestos (perfil `autonomo`, D-057). Las monta `app.crear_app`, con sus mismas sesiones y candado.

El titular y administración hacen todo; el colaborador, nada de esto (ni tarifas, ni importes, ni clientes). Todo lo
que lee o cambia un presupuesto deja rastro en los accesos de la ficha del cliente.
"""

import sqlite3
import threading
from collections.abc import Callable
from datetime import date, datetime

from fastapi import FastAPI
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from . import clientes, presupuestos, presupuestos_firma, presupuestos_ia, presupuestos_seguimiento
from .db import transaccion
from .errores import DatoNoValido

# El perfil no factura ni cobra (por eso queda fuera de VERI*FACTU): estas rutas no existen para él.
SIN_FACTURAR = ("/api/caja", "/api/cobros", "/api/tickets", "/api/facturas", "/api/facturacion", "/api/impuestos",
                "/api/impuestos.csv", "/api/gastos", "/api/gastos.csv", "/api/informes")
# Lo único que puede pedir el colaborador: su agenda y sus citas. Lo demás se le niega aunque la ruta sea nueva. La
# lista de espera la pide la pantalla de la agenda: le llega vacía y no puede cambiarla (`sin_jefe_obra` en app.py).
DE_COLABORADOR = {"/api/catalogo", "/api/hoy", "/api/agenda", "/api/sesion", "/api/espera"}


MAX_LISTA = 500  # filas que se mandan a la pantalla; los recuentos y el seguimiento van sobre todos


def _dentro(ruta: str, prefijos: tuple[str, ...]) -> bool:
    return any(ruta == p or ruta.startswith(p + "/") for p in prefijos)


def motivo_prohibido(ruta: str, rol: str, metodo: str, factura: bool = False) -> str | None:
    """Por qué no se puede pedir esa ruta con este perfil (None si se puede)."""
    if _dentro(ruta, SIN_FACTURAR):
        if factura:  # Gestión (GT1): no hay caja ni tickets; la factura sale del presupuesto
            return "Aquí se factura desde un presupuesto aceptado: no hay caja ni tickets."
        return "Este programa hace presupuestos: no factura, no cobra ni lleva la caja."
    if rol not in ("admin", "recepcion") and ruta not in DE_COLABORADOR:
        return "Los clientes, las tarifas y los presupuestos los llevan el titular y administración."
    if rol not in ("admin", "recepcion") and metodo != "GET" and ruta != "/api/sesion":
        return "La agenda la llevan el titular y administración: tú ves la tuya."
    return None


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PresDatos(_Entrada):
    titulo: str | None = Field(default=None, max_length=200)
    lugar: str | None = Field(default=None, max_length=300)
    iva_bp: int | None = None
    sin_iva_motivo: str | None = Field(default=None, max_length=400)
    descuento_bp: int | None = None
    retencion_bp: int | None = None
    validez_dias: int | None = None
    condiciones: str | None = Field(default=None, max_length=3000)
    contrato: str | None = Field(default=None, max_length=20)
    cada: str | None = Field(default=None, max_length=12)


class PresCambio(PresDatos):
    vistos: PresDatos | None = None  # lo que había en la pantalla en lo que se cambia (`visto.campos`)


class PresNuevo(PresDatos):
    cliente_id: int


class PresLinea(_Entrada):
    partida_id: int | None = None
    descripcion: str | None = Field(default=None, max_length=600)
    unidad: str | None = Field(default=None, max_length=20)
    cantidad_mil: int | None = None
    precio_cent: int | None = None
    descuento_bp: int | None = None
    iva_bp: int | None = None
    opcional: bool | None = None
    mover: str | None = Field(default=None, max_length=10)
    huella_vista: str | None = Field(default=None, max_length=64)  # la línea tal como estaba al abrirla


class PresPresentar(_Entrada):
    huella_vista: str | None = Field(default=None, max_length=64)  # el borrador que se tiene delante al presentarlo


class PresPerdido(_Entrada):
    motivo: str = Field(max_length=20)
    nota: str | None = Field(default=None, max_length=400)


class PresAceptar(_Entrada):
    firmante_nombre: str = Field(max_length=200)
    medio: str = Field(default="firma", max_length=10)
    firma_png_base64: str | None = Field(default=None, max_length=3_000_000)
    autorizado: bool = False
    opcionales: list[int] = Field(default=[], max_length=presupuestos.MAX_LINEAS)
    empezar_antes: bool | None = None
    fecha_papel: str | None = Field(default=None, max_length=10)


class PresAnular(_Entrada):
    motivo: str = Field(max_length=20)
    dia: str | None = Field(default=None, max_length=10)
    nota: str | None = Field(default=None, max_length=400)


class Contacto(_Entrada):
    tipo: str = Field(max_length=20)
    medio: str | None = Field(default=None, max_length=20)
    texto: str | None = Field(default=None, max_length=1200)


class Descripcion(_Entrada):
    texto: str = Field(max_length=presupuestos_ia.MAX_TEXTO + 1000)


class AjustesPres(_Entrada):
    dias_recordatorio: int


class Logo(_Entrada):
    jpeg_base64: str | None = Field(max_length=900_000)


class PresRepetir(_Entrada):
    cliente_id: int | None = None


class MisDatos(_Entrada):
    nombre: str = Field(max_length=200)
    nif: str = Field(max_length=30)
    direccion: str = Field(max_length=400)
    telefono: str = Field(max_length=40)


def _puestos(datos: BaseModel, nulos: set[str] = frozenset(), fuera: set[str] = frozenset()) -> dict:
    """Lo que viene en la petición. Un `null` solo vale en los campos que se pueden vaciar."""
    return {k: v for k, v in datos.model_dump(exclude_unset=True, exclude=set(fuera)).items()
            if v is not None or k in nulos}


NULOS_PRES = {"titulo", "lugar", "sin_iva_motivo", "condiciones"}
NULOS_LINEA = {"descripcion", "cantidad_mil", "precio_cent", "iva_bp"}


def montar(app: FastAPI, Ses, Conn, modulo: Callable, gestion: Callable, ahora: Callable[[], str],  # noqa: N803
           candado: threading.Lock, base: sqlite3.Connection, redactor: presupuestos_ia.Redactor | None) -> None:
    def _momento() -> datetime:
        return datetime.fromisoformat(ahora())

    def entra(s) -> None:
        modulo("presupuestos")
        gestion(s)

    def apunta(conn: sqlite3.Connection, s, pres_id: int, que: str) -> None:
        clientes.registrar_acceso(conn, s.persona_id, presupuestos.cliente_de(conn, pres_id), que)

    def vista(conn: sqlite3.Connection, pres_id: int) -> dict:
        return {**presupuestos.ver(conn, pres_id, _momento().date()),
                "contactos": presupuestos_seguimiento.contactos(conn, pres_id), "con_ia": redactor is not None}

    def cambia(conn: sqlite3.Connection, s, pres_id: int, hacer: Callable) -> dict:
        with transaccion(conn):
            hacer()
            apunta(conn, s, pres_id, "cambiar")
        return vista(conn, pres_id)

    @app.get("/api/presupuestos")
    def ver_presupuestos(s: Ses, conn: Conn, estado: str = "", q: str = "", cliente_id: int | None = None):
        entra(s)
        hoy = _momento().date()
        return {"presupuestos": presupuestos.lista(conn, hoy, estado, q, cliente_id, MAX_LISTA),
                "recuento": presupuestos.recuento(conn, hoy), "estados": presupuestos.ESTADOS,
                "opciones": presupuestos.opciones()}

    # Seguimiento (B3, PR3 y PR11). Estas rutas van antes de «/api/presupuestos/{pres_id}».
    @app.get("/api/presupuestos/seguimiento")
    def seguimiento_presupuestos(s: Ses, conn: Conn):
        entra(s)
        return presupuestos_seguimiento.vista(conn, _momento().date())

    @app.put("/api/presupuestos/ajustes")
    def ajustes_presupuestos(datos: AjustesPres, s: Ses, conn: Conn):
        entra(s)
        presupuestos_seguimiento.guardar_dias(conn, datos.dias_recordatorio)
        return presupuestos_seguimiento.vista(conn, _momento().date())

    @app.get("/api/presupuestos/como-van")
    def como_van_presupuestos(s: Ses, conn: Conn, desde: str, hasta: str):
        entra(s)
        try:
            a, b = date.fromisoformat(desde), date.fromisoformat(hasta)
        except ValueError:
            raise DatoNoValido("Las fechas del periodo no son válidas.") from None
        return presupuestos_seguimiento.como_van(conn, a, b, _momento().date())

    @app.get("/api/presupuestos/versiones/{version_id}/mensajes")
    def mensajes_presupuesto(version_id: int, s: Ses, conn: Conn):
        entra(s)
        r = presupuestos_seguimiento.mensajes(conn, version_id, _momento().date())
        apunta(conn, s, presupuestos.version(conn, version_id)["pres_id"], "ver")
        return r

    @app.post("/api/presupuestos/versiones/{version_id}/contactos", status_code=201)
    def apuntar_contacto(version_id: int, datos: Contacto, s: Ses, conn: Conn):
        entra(s)
        pres_id = presupuestos.version(conn, version_id)["pres_id"]
        return cambia(conn, s, pres_id, lambda: presupuestos_seguimiento.apuntar(
            conn, version_id, s.persona_id, datos.tipo, datos.medio, datos.texto, _momento()))

    @app.post("/api/presupuestos", status_code=201)
    def nuevo_presupuesto(datos: PresNuevo, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            pid = presupuestos.crear(conn, datos.cliente_id, _puestos(datos, NULOS_PRES, {"cliente_id"}), s.persona_id,
                                     _momento())
            apunta(conn, s, pid, "cambiar")
        return vista(conn, pid)

    @app.get("/api/presupuestos/{pres_id}")
    def ver_presupuesto(pres_id: int, s: Ses, conn: Conn):
        entra(s)
        r = vista(conn, pres_id)
        apunta(conn, s, pres_id, "ver")
        return r

    @app.patch("/api/presupuestos/{pres_id}")
    def cambiar_presupuesto(pres_id: int, datos: PresCambio, s: Ses, conn: Conn):
        entra(s)
        vistos = datos.vistos.model_dump(exclude_unset=True) if datos.vistos else None
        return cambia(conn, s, pres_id, lambda: presupuestos.cambiar(
            conn, pres_id, _puestos(datos, NULOS_PRES, {"vistos"}), _momento(), vistos))

    @app.delete("/api/presupuestos/{pres_id}")
    def descartar_presupuesto(pres_id: int, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            apunta(conn, s, pres_id, "cambiar")
            presupuestos.descartar(conn, pres_id)
        return {"ok": True}

    @app.post("/api/presupuestos/{pres_id}/lineas", status_code=201)
    def nueva_linea_presupuesto(pres_id: int, datos: PresLinea, s: Ses, conn: Conn):
        entra(s)
        return cambia(conn, s, pres_id, lambda: presupuestos.anadir_linea(
            conn, pres_id, _puestos(datos, NULOS_LINEA, {"mover", "huella_vista"}), _momento()))

    @app.patch("/api/presupuestos/lineas/{linea_id}")
    def cambiar_linea_presupuesto(linea_id: int, datos: PresLinea, s: Ses, conn: Conn):
        entra(s)
        pres_id = presupuestos.pres_de_linea(conn, linea_id)
        return cambia(conn, s, pres_id, lambda: presupuestos.cambiar_linea(
            conn, linea_id, _puestos(datos, NULOS_LINEA, {"mover", "partida_id", "huella_vista"}), datos.mover,
            _momento(), datos.huella_vista))

    @app.delete("/api/presupuestos/lineas/{linea_id}")
    def quitar_linea_presupuesto(linea_id: int, s: Ses, conn: Conn, huella_vista: str | None = None):
        entra(s)
        pres_id = presupuestos.pres_de_linea(conn, linea_id)
        return cambia(conn, s, pres_id, lambda: presupuestos.quitar_linea(conn, linea_id, _momento(),
                                                                          huella_vista))

    @app.post("/api/presupuestos/{pres_id}/describir", status_code=201)
    def describir_presupuesto(pres_id: int, datos: Descripcion, s: Ses):
        """B4: sin `Conn` a propósito. El candado se suelta mientras responde el modelo: si tarda, el resto del
        programa sigue funcionando."""
        with candado:
            entra(s)
            if redactor is None:
                raise DatoNoValido("Preparar el presupuesto a partir de una descripción está apagado en este programa.")
            texto, tarifas = presupuestos_ia.preparar(base, pres_id, datos.texto)
        respuesta = presupuestos_ia.pedir(redactor, texto, tarifas)
        with candado:
            with transaccion(base):
                r = presupuestos_ia.guardar(base, pres_id, texto, respuesta, _momento())
                apunta(base, s, pres_id, "cambiar")
            return {**vista(base, pres_id), "propuesta": r}

    @app.post("/api/presupuestos/{pres_id}/presentar", status_code=201)
    def presentar_presupuesto(pres_id: int, s: Ses, conn: Conn, datos: PresPresentar | None = None):
        entra(s)
        with transaccion(conn):
            vid = presupuestos.presentar(conn, pres_id, s.persona_id, _momento(), datos.huella_vista if datos else None)
            apunta(conn, s, pres_id, "cambiar")
        return {**vista(conn, pres_id), "version_id": vid}

    @app.post("/api/presupuestos/{pres_id}/repetir", status_code=201)
    def repetir_presupuesto(pres_id: int, datos: PresRepetir, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            r = presupuestos.repetir(conn, pres_id, s.persona_id, datos.cliente_id, _momento())
            apunta(conn, s, r["id"], "cambiar")
        return {**vista(conn, r["id"]), "precios_cambiados": r["precios_cambiados"]}

    @app.get("/api/presupuestos/versiones/{version_id}")
    def ver_version_presupuesto(version_id: int, s: Ses, conn: Conn):
        entra(s)
        r = presupuestos_firma.documento(conn, version_id, _momento().date())
        apunta(conn, s, r["pres_id"], "ver")
        return r

    @app.get("/api/presupuestos/versiones/{version_id}/cambios")
    def cambios_version_presupuesto(version_id: int, anterior: int, s: Ses, conn: Conn):
        entra(s)
        r = presupuestos.comparar(conn, anterior, version_id)
        apunta(conn, s, presupuestos.version(conn, version_id)["pres_id"], "ver")
        return r

    @app.post("/api/presupuestos/versiones/{version_id}/perdido")
    def presupuesto_perdido(version_id: int, datos: PresPerdido, s: Ses, conn: Conn):
        entra(s)
        pres_id = presupuestos.version(conn, version_id)["pres_id"]
        return cambia(conn, s, pres_id, lambda: presupuestos.rechazar(conn, version_id, s.persona_id, datos.motivo,
                                                                      datos.nota, _momento()))

    @app.post("/api/presupuestos/versiones/{version_id}/aceptar")
    def aceptar_presupuesto(version_id: int, datos: PresAceptar, s: Ses, conn: Conn):
        entra(s)
        pres_id = presupuestos.version(conn, version_id)["pres_id"]
        with transaccion(conn):
            presupuestos_firma.aceptar(conn, version_id, s.persona_id, datos.firmante_nombre, datos.medio,
                                       datos.firma_png_base64, datos.autorizado, datos.opcionales, datos.empezar_antes,
                                       datos.fecha_papel, _momento())
            apunta(conn, s, pres_id, "cambiar")
        return presupuestos_firma.documento(conn, version_id, _momento().date())

    @app.post("/api/presupuestos/versiones/{version_id}/anular")
    def anular_presupuesto(version_id: int, datos: PresAnular, s: Ses, conn: Conn):
        entra(s)
        pres_id = presupuestos.version(conn, version_id)["pres_id"]
        with transaccion(conn):
            presupuestos_firma.anular(conn, version_id, s.persona_id, datos.motivo, datos.dia, datos.nota, _momento())
            apunta(conn, s, pres_id, "cambiar")
        return presupuestos_firma.documento(conn, version_id, _momento().date())

    @app.get("/api/presupuestos/versiones/{version_id}/pdf")
    def pdf_presupuesto(version_id: int, s: Ses, conn: Conn):
        entra(s)
        nombre, datos = presupuestos_firma.hacer_pdf(conn, version_id)
        apunta(conn, s, presupuestos.version(conn, version_id)["pres_id"], "ver")
        return Response(datos, media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{nombre}"'})

    @app.get("/api/mis-datos/logo")
    def ver_logo(s: Ses, conn: Conn):
        entra(s)
        return {"logo": presupuestos_firma.logo(conn)}

    @app.put("/api/mis-datos/logo")
    def guardar_logo(datos: Logo, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            presupuestos_firma.guardar_logo(conn, datos.jpeg_base64, _momento())
        return {"logo": presupuestos_firma.logo(conn)}

    @app.put("/api/mis-datos")
    def guardar_mis_datos(datos: MisDatos, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            presupuestos.guardar_datos(conn, **datos.model_dump())
        return {"ok": True}
