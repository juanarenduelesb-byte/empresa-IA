"""Rutas de Presupuestos (perfil `autonomo`, D-057). Las monta `app.crear_app`, con sus mismas sesiones y candado.

El titular y administración hacen todo; el colaborador, nada de esto (ni tarifas, ni importes, ni clientes). Todo lo
que lee o cambia un presupuesto deja rastro en los accesos de la ficha del cliente.
"""

import sqlite3
from collections.abc import Callable
from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from . import clientes, presupuestos
from .db import transaccion

# El perfil no factura ni cobra (por eso queda fuera de VERI*FACTU): estas rutas no existen para él.
SIN_FACTURAR = ("/api/caja", "/api/cobros", "/api/tickets", "/api/facturas", "/api/facturacion", "/api/impuestos",
                "/api/impuestos.csv", "/api/gastos", "/api/gastos.csv", "/api/informes")
# Lo único que puede pedir el colaborador: su agenda y sus citas. Lo demás se le niega aunque la ruta sea nueva. La
# lista de espera la pide la pantalla de la agenda: le llega vacía y no puede cambiarla (`sin_jefe_obra` en app.py).
DE_COLABORADOR = ("/api/catalogo", "/api/hoy", "/api/agenda", "/api/citas", "/api/sesion", "/api/espera")


def _dentro(ruta: str, prefijos: tuple[str, ...]) -> bool:
    return any(ruta == p or ruta.startswith(p + "/") for p in prefijos)


def motivo_prohibido(ruta: str, rol: str) -> str | None:
    """Por qué no se puede pedir esa ruta con este perfil (None si se puede)."""
    if _dentro(ruta, SIN_FACTURAR):
        return "Este programa hace presupuestos: no factura, no cobra ni lleva la caja."
    if rol not in ("admin", "recepcion") and not _dentro(ruta, DE_COLABORADOR):
        return "Los clientes, las tarifas y los presupuestos los llevan el titular y administración."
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


class PresPerdido(_Entrada):
    motivo: str = Field(max_length=20)
    nota: str | None = Field(default=None, max_length=400)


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


def montar(app: FastAPI, Ses, Conn, modulo: Callable, gestion: Callable, ahora: Callable[[], str]) -> Callable:  # noqa: N803
    def _momento() -> datetime:
        return datetime.fromisoformat(ahora())

    def entra(s) -> None:
        modulo("presupuestos")
        gestion(s)

    def apunta(conn: sqlite3.Connection, s, pres_id: int, que: str) -> None:
        clientes.registrar_acceso(conn, s.persona_id, presupuestos.cliente_de(conn, pres_id), que)

    def vista(conn: sqlite3.Connection, pres_id: int) -> dict:
        return presupuestos.ver(conn, pres_id, _momento().date())

    def cambia(conn: sqlite3.Connection, s, pres_id: int, hacer: Callable) -> dict:
        with transaccion(conn):
            hacer()
            apunta(conn, s, pres_id, "cambiar")
        return vista(conn, pres_id)

    @app.get("/api/presupuestos")
    def ver_presupuestos(s: Ses, conn: Conn, estado: str = "", q: str = "", cliente_id: int | None = None):
        entra(s)
        hoy = _momento().date()
        return {"presupuestos": presupuestos.lista(conn, hoy, estado, q, cliente_id),
                "recuento": presupuestos.recuento(conn, hoy), "estados": presupuestos.ESTADOS,
                "opciones": presupuestos.opciones()}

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
    def cambiar_presupuesto(pres_id: int, datos: PresDatos, s: Ses, conn: Conn):
        entra(s)
        return cambia(conn, s, pres_id, lambda: presupuestos.cambiar(conn, pres_id, _puestos(datos, NULOS_PRES),
                                                                     _momento()))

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
            conn, pres_id, _puestos(datos, NULOS_LINEA, {"mover"}), _momento()))

    @app.patch("/api/presupuestos/lineas/{linea_id}")
    def cambiar_linea_presupuesto(linea_id: int, datos: PresLinea, s: Ses, conn: Conn):
        entra(s)
        pres_id = presupuestos.pres_de_linea(conn, linea_id)
        return cambia(conn, s, pres_id, lambda: presupuestos.cambiar_linea(
            conn, linea_id, _puestos(datos, NULOS_LINEA, {"mover", "partida_id"}), datos.mover, _momento()))

    @app.delete("/api/presupuestos/lineas/{linea_id}")
    def quitar_linea_presupuesto(linea_id: int, s: Ses, conn: Conn):
        entra(s)
        pres_id = presupuestos.pres_de_linea(conn, linea_id)
        return cambia(conn, s, pres_id, lambda: presupuestos.quitar_linea(conn, linea_id, _momento()))

    @app.post("/api/presupuestos/{pres_id}/presentar", status_code=201)
    def presentar_presupuesto(pres_id: int, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            vid = presupuestos.presentar(conn, pres_id, s.persona_id, _momento())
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
        r = presupuestos.documento(conn, version_id, _momento().date())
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

    @app.put("/api/mis-datos")
    def guardar_mis_datos(datos: MisDatos, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            presupuestos.guardar_datos(conn, **datos.model_dump())
        return {"ok": True}

    return entra
