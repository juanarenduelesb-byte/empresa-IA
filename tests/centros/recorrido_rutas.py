"""Ayuda de `test_permisos_rutas.py`: llama a cada ruta del programa de centros con cada rol, sin escribirlas a mano.

El cuerpo de cada petición sale del esquema de su modelo (lo mínimo que pasa la validación): así la petición llega a
la función y se ve si le cierra la puerta. Lo que el generador no acierta está en `CUERPOS` y `CAMINO`. Todo inventado.
"""

import re
import tempfile
from datetime import datetime
from pathlib import Path

from centros import app as app_mod
from centros import db, demo
from fastapi.testclient import TestClient
from pydantic import TypeAdapter

AHORA = datetime(2027, 1, 13, 11, 0)
ROLES = ("admin", "recepcion", "profesional")
CUERPOS = {  # solo lo que el generador no acierta; se añade a lo generado
    "POST /api/espera/{espera_id}/citar": {"inicio": "2027-01-14T10:00"},
    "POST /api/obras/{obra_id}/subcontratas": {"inicio": "2027-01-14", "aceptado_el": "2027-01-12"},
    "POST /api/clases-horario": {"hora": "10:00"},
    "POST /api/resenas-estancia/{resena_id}": {"estado": "descartada"},
}
CAMINO = {"tipo": {"/api/ordenes/{orden_id}/documentos/{tipo}": "presupuesto"}}
TEXTOS = ("8264", "2027-01-12", "2027-01-12T10:00", "10:00", "2027-01", "A", "12345678Z", "28001", "a@b.es", "#aabbcc")
DIAS = {"dia", "desde", "hasta", "fecha", "entrada", "salida"}
# Fechas de la demo en rutas que sin ellas miran el día de hoy: la prueba no puede depender del día en que se pasa.
CON_DIA = {"GET /api/agenda": {"dia": "2027-01-13", "vista": "semana"}, "GET /api/hoy": {"dia": "2027-01-13"}}
CONSULTA = {"desde": "2026-11-01", "hasta": "2027-01-31", "inicio": "2027-01-14T10:00"}


def ejemplo(esquema: dict, defs: dict, nombre: str = ""):
    """Un valor mínimo que cumple el esquema JSON de un modelo."""
    if "$ref" in esquema:
        return ejemplo(defs[esquema["$ref"].split("/")[-1]], defs, nombre)
    for clave in ("default", "const"):
        if clave in esquema:
            return esquema[clave]
    if "enum" in esquema:
        return esquema["enum"][0]
    if "anyOf" in esquema:
        return ejemplo(esquema["anyOf"][0], defs, nombre)
    tipo = esquema.get("type")
    if tipo == "object":
        return {n: ejemplo(p, defs, n) for n, p in esquema.get("properties", {}).items()
                if n in esquema.get("required", [])}
    if tipo == "array":
        return [ejemplo(esquema["items"], defs, nombre) for _ in range(max(1, esquema.get("minItems", 0)))]
    if tipo in ("integer", "number"):
        return max(1, esquema.get("minimum", esquema.get("exclusiveMinimum", 0) + 1))
    if tipo == "boolean":
        return True
    if "pattern" in esquema:
        return next(t for t in TEXTOS if re.search(esquema["pattern"], t))
    if nombre in DIAS:
        return "2027-01-12"
    return ("Texto inventado " * 40)[:max(esquema.get("minLength", 1), min(12, esquema.get("maxLength", 12)))]


class Recorrido:
    """Un centro de la demo completa con una sesión abierta por rol."""

    def __init__(self, sector: str):
        self.conn = db.abrir(":memory:", hilos=True)
        self._carpeta = tempfile.TemporaryDirectory()
        self.app = app_mod.crear_app(self.conn, carpeta_archivos=Path(self._carpeta.name))
        self.http = TestClient(self.app, raise_server_exceptions=False)
        demo.crear_demo_completa(self.conn, sector, ahora=AHORA, carpeta_archivos=Path(self._carpeta.name))
        self.conn.commit()
        self._copia = self.conn.serialize()
        self.personas = {r: self.conn.execute("SELECT id FROM persona WHERE rol = ? AND activa = 1 ORDER BY id",
                                              (r,)).fetchone()["id"] for r in ROLES}

    def cierra(self):
        self.conn.close()
        self._carpeta.cleanup()

    def sesion(self, rol: str, pantalla: bool = False) -> dict:
        estado = self.app.state.centros
        s = app_mod.Sesion(self.personas[rol], "Persona Inventada", rol, estado.reloj())
        s.pantalla = pantalla
        estado.sesiones[f"t-{rol}"] = s
        return {"Authorization": f"Bearer t-{rol}"}

    def rutas(self) -> dict:
        """«MÉTODO /ruta» → ruta de FastAPI, solo las que tienen función (no los archivos de la web)."""
        return {f"{m} {r.path}": r for r in self.app.routes if hasattr(r, "dependant") for m in sorted(r.methods)}

    def llama(self, clave: str, ruta, rol: str, numero: int = 1, pantalla: bool = False):
        metodo = clave.split(" ")[0]
        camino = re.sub(r"{([^}]+)}", lambda m: CAMINO.get(m[1], {}).get(ruta.path, str(numero)), ruta.path)
        cuerpo = None
        if ruta.body_field is not None:
            esquema = TypeAdapter(ruta.body_field.field_info.annotation).json_schema()
            cuerpo = {**ejemplo(esquema, esquema.get("$defs", {})), **CUERPOS.get(clave, {})}
        consulta = {p.alias: CONSULTA.get(p.alias) or ejemplo(
            TypeAdapter(p.field_info.annotation).json_schema(), {}, p.alias)
            for p in ruta.dependant.query_params if p.field_info.is_required()} | CON_DIA.get(clave, {})
        r = self.http.request(metodo, camino, params=consulta, json=cuerpo, headers=self.sesion(rol, pantalla))
        if metodo != "GET" and r.status_code < 400:  # lo que haya cambiado se deshace: la siguiente ruta parte igual
            self.conn.rollback()
            self.conn.deserialize(self._copia)
        return r
