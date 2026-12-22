"""Rutas de la API del Concesionario (K1 a K5). En su propio archivo para no hacer más largo `app.py`.

Permisos (se comprueban aquí, no en la pantalla):
- **Dueño** (`admin`): todo; solo él pone las reglas de la mesa de compra y elige un régimen de IVA distinto del
  propuesto.
- **Administración** (`recepcion`): stock, compras, gastos, papeles, mesa, señales, facturas y libro del REBU.
- **Comercial** (`profesional`): ve el stock y el precio de venta. Ni compra, ni gastos, ni margen: `coches.sin_costes`.
"""

# Sin `from __future__ import annotations`: FastAPI necesita las anotaciones de verdad (`Ses` y `Conn` son locales).
from typing import Any

from fastapi import FastAPI
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from . import coches
from . import coches_cuentas as cuentas
from .db import transaccion

_CENT = 10_000_000_000
TABLAS = {"estados": coches.ESTADOS, "combustibles": coches.COMBUSTIBLES, "cambios": coches.CAMBIOS,
          "canales": coches.CANALES, "tributaciones": cuentas.TRIBUTACION, "tipos_gasto": coches.GASTOS,
          "tipos_documento": coches.DOCUMENTOS}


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
