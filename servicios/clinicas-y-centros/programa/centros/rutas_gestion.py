"""Rutas de Gestión para autónomos (perfil `gestion`, D-062, propuesta): facturar lo aceptado. Las monta
`app.crear_app`.

Las usan el titular y administración. Las rutas de la caja y de la facturación de ticket siguen cerradas en este perfil:
aquí solo se factura desde un presupuesto aceptado.
"""

import sqlite3
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from . import clientes, gestion_cuentas, gestion_factura, gestion_gasto, presupuestos
from .db import transaccion
from .errores import NoEncontrado


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FacturaNueva(_Entrada):
    version_id: int
    fecha_operacion: str = Field(max_length=10)
    vencimiento: str | None = Field(default=None, max_length=10)
    retencion_bp: int = 0


class FacturaRectificar(_Entrada):
    motivo: str = Field(max_length=400)


class IvaGasto(_Entrada):
    tipo_bp: int
    base_cent: int
    cuota_cent: int | None = None


class GastoNuevo(_Entrada):
    proveedor: str = Field(max_length=200)
    nif: str | None = Field(default=None, max_length=30)
    numero: str | None = Field(default=None, max_length=60)
    fecha: str = Field(max_length=10)
    fecha_operacion: str | None = Field(default=None, max_length=10)
    categoria: str = Field(max_length=30)
    concepto: str | None = Field(default=None, max_length=300)
    lineas: list[IvaGasto] = Field(max_length=4)
    retencion_bp: int = 0
    vencimiento: str | None = Field(default=None, max_length=10)
    adjunto_base64: str | None = Field(default=None, max_length=12_000_000)
    es_otra: bool = False


class GastoAnular(_Entrada):
    motivo: str = Field(max_length=300)


class NifProveedor(_Entrada):
    nif: str = Field(max_length=30)


class Movimiento(_Entrada):
    fecha: str = Field(max_length=10)
    importe_cent: int
    forma: str = Field(max_length=20)
    nota: str | None = Field(default=None, max_length=300)


class CobroNuevo(Movimiento):
    tipo: str = Field(default="cobro", max_length=12)


def montar(app: FastAPI, Ses, Conn, modulo: Callable, gestion: Callable, ahora: Callable[[], str],  # noqa: N803
           carpeta: Path | None) -> None:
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
        return {"facturas": gestion_cuentas.facturas(conn, _momento().date(), pres_id),
                "por_facturar": gestion_factura.por_facturar(conn), "aviso": gestion_factura.DEMO}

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

    # --- Gastos (GT2) ---
    @app.get("/api/gastos-gestion")
    def ver_gastos_gestion(desde: str, hasta: str, s: Ses, conn: Conn, q: str = "", categoria: str = "",
                           anulados: bool = False, sin_completar: bool = False):
        entra(s)
        return {**gestion_gasto.lista(conn, desde, hasta, q, categoria, anulados, sin_completar),
                "puede_adjuntar": carpeta is not None}

    @app.post("/api/gastos-gestion", status_code=201)
    def nuevo_gasto_gestion(datos: GastoNuevo, s: Ses, conn: Conn):
        entra(s)
        return gestion_gasto.ver(conn, gestion_gasto.apuntar(conn, s.persona_id, carpeta=carpeta, momento=_momento(),
                                                             **datos.model_dump()))

    @app.get("/api/gastos-gestion/{gasto_id}")
    def ver_gasto_gestion(gasto_id: int, s: Ses, conn: Conn):
        entra(s)
        return gestion_gasto.ver(conn, gasto_id)

    @app.post("/api/gastos-gestion/{gasto_id}/corregir", status_code=201)
    def corregir_gasto_gestion(gasto_id: int, datos: GastoNuevo, s: Ses, conn: Conn):
        entra(s)
        return gestion_gasto.ver(conn, gestion_gasto.apuntar(conn, s.persona_id, carpeta=carpeta, momento=_momento(),
                                                             corrige_id=gasto_id, **datos.model_dump()))

    @app.post("/api/gastos-gestion/{gasto_id}/anular")
    def anular_gasto_gestion(gasto_id: int, datos: GastoAnular, s: Ses, conn: Conn):
        entra(s)
        gestion_gasto.anular(conn, gasto_id, s.persona_id, datos.motivo, _momento())
        return gestion_gasto.ver(conn, gasto_id)

    @app.get("/api/gastos-gestion/{gasto_id}/justificante")
    def justificante_gasto_gestion(gasto_id: int, s: Ses, conn: Conn):
        entra(s)
        nombre, mime, datos = gestion_gasto.justificante(conn, carpeta, gasto_id)
        return Response(datos, media_type=mime, headers={"Content-Disposition": f'attachment; filename="{nombre}"',
                                                         "Cache-Control": "no-store"})

    @app.put("/api/proveedores-gestion/{proveedor_id}/nif")
    def nif_proveedor_gestion(proveedor_id: int, datos: NifProveedor, s: Ses, conn: Conn):
        entra(s)
        gestion_gasto.cambiar_nif(conn, proveedor_id, datos.nif)
        return {"proveedores": gestion_gasto.proveedores(conn)}

    # --- Qué me deben y qué debo, y los libros (GT3) ---
    @app.get("/api/cuentas-gestion")
    def ver_cuentas_gestion(s: Ses, conn: Conn):
        entra(s)
        return gestion_cuentas.vista(conn, _momento().date())

    def cobros(conn: sqlite3.Connection, version_id: int) -> dict:
        return {**gestion_cuentas.cuenta(conn, version_id), "formas": gestion_cuentas.FORMAS,
                "movimientos": gestion_cuentas.movimientos(conn, "cobros", version_id)}

    def pagos(conn: sqlite3.Connection, gasto_id: int) -> dict:
        g = gestion_gasto.ver(conn, gasto_id)
        return {**{k: g[k] for k in ("a_pagar_cent", "pagado_cent", "pendiente_cent")},
                "formas": gestion_cuentas.FORMAS,
                "movimientos": gestion_cuentas.movimientos(conn, "pagos", g["recepcion"])}

    def apunta_version(conn: sqlite3.Connection, s, version_id: int, que: str) -> None:
        apunta(conn, s, presupuestos.cliente_de(conn, presupuestos.version(conn, version_id)["pres_id"]), que)

    @app.get("/api/cobros-gestion/{version_id}")
    def ver_cobros_gestion(version_id: int, s: Ses, conn: Conn):
        entra(s)
        apunta_version(conn, s, version_id, "ver")
        return cobros(conn, version_id)

    @app.post("/api/cobros-gestion/{version_id}", status_code=201)
    def nuevo_cobro_gestion(version_id: int, datos: CobroNuevo, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            gestion_cuentas.cobrar(conn, version_id, s.persona_id, momento=_momento(), **datos.model_dump())
            apunta_version(conn, s, version_id, "cambiar")
        return cobros(conn, version_id)

    @app.post("/api/cobros-gestion/{cobro_id}/anular")
    def anular_cobro_gestion(cobro_id: int, datos: GastoAnular, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            m = gestion_cuentas.anular_movimiento(conn, "cobros", cobro_id, s.persona_id, datos.motivo, _momento())
            apunta_version(conn, s, m["version_id"], "cambiar")
        return cobros(conn, m["version_id"])

    @app.get("/api/pagos-gestion/{gasto_id}")
    def ver_pagos_gestion(gasto_id: int, s: Ses, conn: Conn):
        entra(s)
        return pagos(conn, gasto_id)

    @app.post("/api/pagos-gestion/{gasto_id}", status_code=201)
    def nuevo_pago_gestion(gasto_id: int, datos: Movimiento, s: Ses, conn: Conn):
        entra(s)
        gestion_cuentas.pagar(conn, gasto_id, s.persona_id, momento=_momento(), **datos.model_dump())
        return pagos(conn, gasto_id)

    @app.post("/api/pagos-gestion/{pago_id}/anular")
    def anular_pago_gestion(pago_id: int, datos: GastoAnular, s: Ses, conn: Conn):
        entra(s)
        gestion_cuentas.anular_movimiento(conn, "pagos", pago_id, s.persona_id, datos.motivo, _momento())
        return {"ok": True}

    @app.get("/api/facturas-gestion/{factura_id}/aviso")
    def aviso_cobro_gestion(factura_id: int, s: Ses, conn: Conn):
        entra(s)
        r = gestion_cuentas.aviso(conn, factura_id, _momento().date())
        apunta(conn, s, gestion_factura.ver(conn, factura_id)["cliente_id"], "ver")
        return r

    @app.get("/api/libros-gestion/{libro}.csv")
    def libro_gestion(libro: str, desde: str, hasta: str, s: Ses, conn: Conn):
        entra(s)
        hacer = {"ingresos": gestion_cuentas.libro_ingresos, "gastos": gestion_cuentas.libro_gastos}.get(libro)
        if hacer is None:
            raise NoEncontrado("Los libros son el de ingresos y el de gastos.")
        return Response("\ufeff" + hacer(conn, desde, hasta), media_type="text/csv; charset=utf-8", headers={
            "Content-Disposition": f'attachment; filename="libro-{libro}-{desde}-{hasta}.csv"',
            "Cache-Control": "no-store"})
