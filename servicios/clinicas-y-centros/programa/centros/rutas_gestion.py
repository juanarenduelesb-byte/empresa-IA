"""Rutas de Gestión para autónomos (perfil `gestion`, D-062, propuesta): facturar lo aceptado. Las monta
`app.crear_app`.

Las usan el titular y administración. Las rutas de la caja y de la facturación de ticket siguen cerradas en este perfil:
aquí solo se factura desde un presupuesto aceptado.
"""

import sqlite3
from collections.abc import Callable
from datetime import datetime

from fastapi import FastAPI
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from . import clientes, gestion_factura, presupuestos
from .db import transaccion


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FacturaNueva(_Entrada):
    version_id: int
    fecha_operacion: str = Field(max_length=10)
    vencimiento: str | None = Field(default=None, max_length=10)
    retencion_bp: int = 0


class FacturaRectificar(_Entrada):
    motivo: str = Field(max_length=400)


def montar(app: FastAPI, Ses, Conn, modulo: Callable, gestion: Callable, ahora: Callable[[], str]) -> None:  # noqa: N803
    def _momento() -> datetime:
        return datetime.fromisoformat(ahora())

    def entra(s) -> None:
        modulo("gestion")
        gestion(s)

    def apunta(conn: sqlite3.Connection, s, cliente_id: int, que: str) -> None:
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, que)

    @app.get("/api/facturas-gestion")
    def ver_facturas_gestion(s: Ses, conn: Conn, pres_id: int | None = None):
        entra(s)
        return {"facturas": gestion_factura.lista(conn, pres_id), "por_facturar": gestion_factura.por_facturar(conn),
                "aviso": gestion_factura.DEMO}

    @app.get("/api/facturas-gestion/propuesta/{version_id}")
    def propuesta_factura(version_id: int, s: Ses, conn: Conn):
        entra(s)
        r = gestion_factura.propuesta(conn, version_id, _momento().date())
        apunta(conn, s, presupuestos.cliente_de(conn, presupuestos.version(conn, version_id)["pres_id"]), "ver")
        return r

    @app.post("/api/facturas-gestion", status_code=201)
    def nueva_factura_gestion(datos: FacturaNueva, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            fid = gestion_factura.facturar(conn, datos.version_id, s.persona_id, datos.fecha_operacion,
                                           datos.vencimiento, datos.retencion_bp, _momento())
            r = gestion_factura.ver(conn, fid)
            apunta(conn, s, r["cliente_id"], "cambiar")
        return r

    @app.get("/api/facturas-gestion/{factura_id}")
    def ver_factura_gestion(factura_id: int, s: Ses, conn: Conn):
        entra(s)
        r = gestion_factura.ver(conn, factura_id)
        apunta(conn, s, r["cliente_id"], "ver")
        return r

    @app.get("/api/facturas-gestion/{factura_id}/pdf")
    def pdf_factura_gestion(factura_id: int, s: Ses, conn: Conn):
        entra(s)
        nombre, datos = gestion_factura.hacer_pdf(conn, factura_id)
        apunta(conn, s, gestion_factura.ver(conn, factura_id)["cliente_id"], "ver")
        return Response(datos, media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{nombre}"'})

    @app.post("/api/facturas-gestion/{factura_id}/rectificar", status_code=201)
    def rectificar_factura_gestion(factura_id: int, datos: FacturaRectificar, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            r = gestion_factura.ver(conn, gestion_factura.rectificar(conn, factura_id, datos.motivo, s.persona_id,
                                                                     momento=_momento()))
            apunta(conn, s, r["cliente_id"], "cambiar")
        return r
