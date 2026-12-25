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

from . import (
    clientes,
    facturas_recibidas,
    gestion_cuentas,
    gestion_cuotas,
    gestion_factura,
    gestion_gasto,
    presupuestos,
    visto,
)
from .db import transaccion
from .errores import NoEncontrado


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FacturaNueva(_Entrada):
    version_id: int
    fecha_operacion: str = Field(max_length=10)
    vencimiento: str | None = Field(default=None, max_length=10)
    retencion_bp: int = 0
    clase: str = Field(default="total", max_length=10)
    importe_cent: int | None = None
    concepto: str | None = Field(default=None, max_length=300)
    forma: str | None = Field(default=None, max_length=20)
    cobro_ids: list[int] | None = Field(default=None, max_length=50)
    cobro_nuevo: bool = False
    facturado_cent: int | None = None


class FacturaRectificar(_Entrada):
    motivo: str = Field(max_length=400)


class CuotaEmpezar(_Entrada):
    desde: str = Field(max_length=10)
    cobra: str = Field(default="antes", max_length=10)
    plazo_dias: int = 0
    retencion_bp: int = 0


class CuotaPeriodo(_Entrada):
    version_id: int
    periodo: str = Field(max_length=10)


class CuotasFacturar(_Entrada):
    cuotas: list[CuotaPeriodo] = Field(min_length=1, max_length=200)


class CuotaSaltar(_Entrada):
    periodo: str = Field(max_length=10)
    motivo: str = Field(max_length=300)


class CuotaRecuperar(_Entrada):
    periodo: str = Field(max_length=10)


class CuotaTerminar(_Entrada):
    hasta: str = Field(max_length=10)
    motivo: str = Field(max_length=300)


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


class FacturaSubida(_Entrada):
    nombre: str = Field(max_length=300)
    archivo_base64: str = Field(max_length=12_000_000)


class MiNegocio(_Entrada):
    nombre: str = Field(max_length=120)
    nif: str = Field(max_length=30)


class FacturaApuntar(_Entrada):
    total_cent: int
    gasto: GastoNuevo


class GastoAnular(_Entrada):
    motivo: str = Field(max_length=300)


class NifProveedor(_Entrada):
    nif: str = Field(max_length=30)


class Movimiento(_Entrada):
    fecha: str = Field(max_length=10)
    importe_cent: int
    forma: str = Field(max_length=20)
    nota: str | None = Field(default=None, max_length=300)
    ya_vista: int | None = None  # lo que ya iba pagado al abrir la pantalla (`visto.cobro`)


class CobroNuevo(Movimiento):
    tipo: str = Field(default="cobro", max_length=12)
    factura_id: int | None = None


# Facturas de proveedores suelto (E3): sin presupuestos, clientes, citas ni caja. Lo demás no existe aquí, aunque la
# ruta sea nueva. Del equipo sin permiso de gestión, nada: las facturas de proveedores no las ve todo el mundo.
SUELTO = ("/api/facturas-recibidas", "/api/mi-negocio", "/api/gastos-gestion", "/api/proveedores-gestion",
          "/api/pagos-gestion", "/api/cuentas-gestion", "/api/libros-gestion/gastos.csv",
          "/api/libros-gestion/gestoria.zip", "/api/gestion", "/api/copias", "/api/exportar.zip",
          "/api/importaciones", "/api/red")


def motivo_prohibido_suelto(ruta: str, rol: str) -> str | None:
    """Por qué no se puede pedir esa ruta en el programa suelto de Facturas (None si se puede)."""
    if ruta in ("/api/catalogo", "/api/hoy", "/api/sesion"):
        return None
    if not any(ruta == p or ruta.startswith(p + "/") for p in SUELTO):
        return "Este programa lleva las facturas de tus proveedores: no hace facturas ni lleva clientes, citas o caja."
    if rol not in ("admin", "recepcion"):
        return "Las facturas de proveedores las llevan dirección y administración."
    return None


def montar(app: FastAPI, Ses, Conn, modulo: Callable, gestion: Callable, ahora: Callable[[], str],  # noqa: N803
           carpeta: Path | None, lector: facturas_recibidas.Lector | None = None) -> None:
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
                "por_facturar": gestion_factura.por_facturar(conn), "aviso": gestion_factura.DEMO,
                "cuotas": gestion_cuotas.lista(conn, _momento().date())}

    @app.get("/api/facturas-gestion/propuesta/{version_id}")
    def propuesta_factura(version_id: int, s: Ses, conn: Conn, clase: str = "senal", importe_cent: int | None = None):
        entra(s)
        if importe_cent is not None:  # E1: cómo se reparte una señal o una parte entre los tipos de IVA, sin hacerla
            return {"trozo": gestion_factura.probar(conn, version_id, clase, importe_cent, _momento().date())}
        r = {**gestion_factura.propuesta(conn, version_id, _momento().date()), "formas": gestion_cuentas.FORMAS,
             "senales_sueltas": gestion_cuentas.senales_sueltas(conn, version_id)}
        apunta(conn, s, presupuestos.cliente_de(conn, presupuestos.version(conn, version_id)["pres_id"]), "ver")
        return r

    @app.post("/api/facturas-gestion", status_code=201)
    def nueva_factura_gestion(datos: FacturaNueva, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            fid = gestion_factura.facturar(conn, datos.version_id, s.persona_id, datos.fecha_operacion,
                                           datos.vencimiento, datos.retencion_bp, _momento(), clase=datos.clase,
                                           importe_cent=datos.importe_cent, concepto=datos.concepto,
                                           forma=datos.forma, cobro_ids=datos.cobro_ids, cobro_nuevo=datos.cobro_nuevo,
                                           facturado_cent=datos.facturado_cent)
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

    # --- Lo que se repite (E2) ---
    @app.get("/api/cuotas-gestion")
    def ver_cuotas_gestion(s: Ses, conn: Conn):
        entra(s)
        return gestion_cuotas.lista(conn, _momento().date())

    @app.post("/api/cuotas-gestion/facturas", status_code=201)
    def facturar_cuotas_gestion(datos: CuotasFacturar, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            hechas = [gestion_factura.ver(conn, fid) for fid in gestion_cuotas.facturar(
                conn, [(x.version_id, x.periodo) for x in datos.cuotas], s.persona_id, _momento())]
            for r in hechas:
                apunta(conn, s, r["cliente_id"], "cambiar")
        return {"facturas": [{k: r[k] for k in ("id", "codigo", "total_cent")} for r in hechas]}

    def apunta_cuota(conn: sqlite3.Connection, s, version_id: int, que: str) -> None:
        apunta(conn, s, presupuestos.cliente_de(conn, presupuestos.version(conn, version_id)["pres_id"]), que)

    @app.get("/api/cuotas-gestion/{version_id}")
    def propuesta_cuota_gestion(version_id: int, s: Ses, conn: Conn):
        entra(s)
        r = gestion_cuotas.propuesta(conn, version_id, _momento().date())
        apunta_cuota(conn, s, version_id, "ver")
        return r

    @app.post("/api/cuotas-gestion/{version_id}", status_code=201)
    def empezar_cuota_gestion(version_id: int, datos: CuotaEmpezar, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            gestion_cuotas.empezar(conn, version_id, s.persona_id, momento=_momento(), **datos.model_dump())
            apunta_cuota(conn, s, version_id, "cambiar")
        return gestion_cuotas.lista(conn, _momento().date())

    @app.post("/api/cuotas-gestion/{version_id}/saltar")
    def saltar_cuota_gestion(version_id: int, datos: CuotaSaltar, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            gestion_cuotas.saltar(conn, version_id, datos.periodo, s.persona_id, datos.motivo, _momento())
            apunta_cuota(conn, s, version_id, "cambiar")
        return gestion_cuotas.lista(conn, _momento().date())

    @app.post("/api/cuotas-gestion/{version_id}/recuperar")
    def recuperar_cuota_gestion(version_id: int, datos: CuotaRecuperar, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            gestion_cuotas.recuperar(conn, version_id, datos.periodo, s.persona_id, _momento())
            apunta_cuota(conn, s, version_id, "cambiar")
        return gestion_cuotas.lista(conn, _momento().date())

    @app.post("/api/cuotas-gestion/{version_id}/reanudar")
    def reanudar_cuota_gestion(version_id: int, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            gestion_cuotas.reanudar(conn, version_id)
            apunta_cuota(conn, s, version_id, "cambiar")
        return gestion_cuotas.lista(conn, _momento().date())

    @app.post("/api/cuotas-gestion/{version_id}/terminar")
    def terminar_cuota_gestion(version_id: int, datos: CuotaTerminar, s: Ses, conn: Conn):
        entra(s)
        with transaccion(conn):
            gestion_cuotas.terminar(conn, version_id, s.persona_id, datos.hasta, datos.motivo, _momento())
            apunta_cuota(conn, s, version_id, "cambiar")
        return gestion_cuotas.lista(conn, _momento().date())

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

    # --- La bandeja de facturas de proveedores (E3) ---
    def entra_facturas(s) -> None:
        modulo("facturas")
        gestion(s)

    def bandeja(conn: sqlite3.Connection) -> dict:
        return {**facturas_recibidas.bandeja(conn), "hay_lector": lector is not None,
                "carpeta": str(facturas_recibidas.donde(carpeta)) if carpeta else None}

    @app.put("/api/mi-negocio")
    def guardar_mi_negocio(datos: MiNegocio, s: Ses, conn: Conn):
        entra_facturas(s)
        facturas_recibidas.mi_negocio(conn, datos.nombre, datos.nif)
        return {"ok": True}

    @app.get("/api/facturas-recibidas")
    def ver_facturas_recibidas(s: Ses, conn: Conn):
        entra_facturas(s)
        return bandeja(conn)

    @app.post("/api/facturas-recibidas", status_code=201)
    def subir_factura_recibida(datos: FacturaSubida, s: Ses, conn: Conn):
        entra_facturas(s)
        return {"id": facturas_recibidas.subir(conn, carpeta, datos.archivo_base64, datos.nombre, s.persona_id,
                                               _momento())}

    @app.post("/api/facturas-recibidas/mirar")
    def mirar_facturas_recibidas(s: Ses, conn: Conn):
        entra_facturas(s)
        return {**facturas_recibidas.mirar_carpeta(conn, carpeta, _momento()), **bandeja(conn)}

    @app.get("/api/facturas-recibidas/{factura_id}")
    def ver_factura_recibida(factura_id: int, s: Ses, conn: Conn):
        entra_facturas(s)
        return {**facturas_recibidas.ver(conn, factura_id), "hay_lector": lector is not None,
                "electronica": facturas_recibidas.papel(conn, carpeta, factura_id),
                "categorias": gestion_gasto.CATEGORIAS, "tipos_iva": {str(k): v for k, v in
                                                                     gestion_gasto.TIPOS_IVA.items()},
                "proveedores": gestion_gasto.proveedores(conn)}

    @app.get("/api/facturas-recibidas/{factura_id}/documento")
    def documento_factura_recibida(factura_id: int, s: Ses, conn: Conn):
        entra_facturas(s)
        mime, contenido = facturas_recibidas.documento(conn, carpeta, factura_id)
        if mime == facturas_recibidas.XML:  # un XML puede llevar una página dentro: se baja, nunca se abre aquí
            return Response(contenido, media_type="application/octet-stream", headers={
                "Content-Disposition": f'attachment; filename="factura-{factura_id}.xml"', "Cache-Control": "no-store"})
        return Response(contenido, media_type=mime, headers={"Cache-Control": "no-store"})

    @app.post("/api/facturas-recibidas/{factura_id}/leer")
    def leer_factura_recibida(factura_id: int, s: Ses, conn: Conn):
        entra_facturas(s)
        return facturas_recibidas.leer(conn, carpeta, factura_id, lector, "Lector", _momento().date())

    @app.post("/api/facturas-recibidas/{factura_id}/apuntar", status_code=201)
    def apuntar_factura_recibida(factura_id: int, datos: FacturaApuntar, s: Ses, conn: Conn):
        entra_facturas(s)
        gasto = datos.gasto.model_dump(exclude={"adjunto_base64"})
        return gestion_gasto.ver(conn, facturas_recibidas.apuntar(conn, carpeta, factura_id, s.persona_id,
                                                                  datos.total_cent, gasto, _momento()))

    @app.post("/api/facturas-recibidas/{factura_id}/descartar")
    def descartar_factura_recibida(factura_id: int, datos: GastoAnular, s: Ses, conn: Conn):
        entra_facturas(s)
        facturas_recibidas.descartar(conn, factura_id, s.persona_id, datos.motivo, _momento())
        return bandeja(conn)

    @app.post("/api/facturas-recibidas/{factura_id}/recuperar")
    def recuperar_factura_recibida(factura_id: int, s: Ses, conn: Conn):
        entra_facturas(s)
        facturas_recibidas.recuperar(conn, factura_id)
        return bandeja(conn)

    # --- Qué me deben y qué debo, y los libros (GT3) ---
    @app.get("/api/cuentas-gestion")
    def ver_cuentas_gestion(s: Ses, conn: Conn):
        entra(s)
        return gestion_cuentas.vista(conn, _momento().date())

    def cobros(conn: sqlite3.Connection, version_id: int) -> dict:
        estados = gestion_cuentas.por_factura(conn, version_id)
        return {**gestion_cuentas.cuenta(conn, version_id), "formas": gestion_cuentas.FORMAS,
                "facturas": [{"id": f["id"], "codigo": f["codigo"], "clase": f["clase"], "periodo": f["periodo"],
                              **estados[f["id"]]}
                             for f in gestion_factura.vigentes(conn, version_id)],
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
            visto.cobro(datos.ya_vista, gestion_cuentas.cobrado(conn, version_id))
            gestion_cuentas.cobrar(conn, version_id, s.persona_id, momento=_momento(),
                                   **datos.model_dump(exclude={"ya_vista"}))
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
        with transaccion(conn):
            visto.cobro(datos.ya_vista, gestion_gasto.ver(conn, gasto_id)["pagado_cent"])
            gestion_cuentas.pagar(conn, gasto_id, s.persona_id, momento=_momento(),
                                  **datos.model_dump(exclude={"ya_vista"}))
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

    @app.get("/api/libros-gestion/gestoria.zip")
    def gestoria_gestion(desde: str, hasta: str, s: Ses, conn: Conn):
        con_ingresos = "presupuestos" in modulo("gestion").modulos
        gestion(s)
        datos = gestion_cuentas.para_la_gestoria(conn, carpeta, desde, hasta, con_ingresos)
        return Response(datos, media_type="application/zip", headers={
            "Content-Disposition": f'attachment; filename="gestoria-{desde}-{hasta}.zip"', "Cache-Control": "no-store"})

    @app.get("/api/libros-gestion/{libro}.csv")
    def libro_gestion(libro: str, desde: str, hasta: str, s: Ses, conn: Conn):
        entra(s)
        hacer = {"ingresos": gestion_cuentas.libro_ingresos, "gastos": gestion_cuentas.libro_gastos}.get(libro)
        if hacer is None:
            raise NoEncontrado("Los libros son el de ingresos y el de gastos.")
        return Response("\ufeff" + hacer(conn, desde, hasta), media_type="text/csv; charset=utf-8", headers={
            "Content-Disposition": f'attachment; filename="libro-{libro}-{desde}-{hasta}.csv"',
            "Cache-Control": "no-store"})
