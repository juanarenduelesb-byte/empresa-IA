"""Repaso crítico de Alojamientos (19/12/2026, tras A6 a A11). Sin norma nueva: lo que se cita ya está leído en el BOE y
copiado en `servicios/oficios/alojamientos/normativa.md`. Todo inventado.

- La lista de espera (clientes con nombre, teléfono y precio) no es de Limpieza (A1; F1 de la auditoría A10). A11 la
  cerró en `GET /api/espera` y al anular una cita, pero `GET /api/espera/candidatos` (a quién le cabe un hueco) la
  seguía dando entera a Limpieza y al jefe de obra de Reformas (R11). Cada prueba lleva su control: recepción sí
  recibe al candidato, para que un `[]` no pase por no haber nadie en la lista.
- `espera.candidatos` descarta los huecos pasados con la hora del reloj: aquí se fija, para que la prueba no deje de
  probar nada cuando llegue la fecha de la demo.
"""

from __future__ import annotations

from datetime import datetime

import pytest
from centros import agenda, db, demo, espera
from centros import app as app_mod
from fastapi.testclient import TestClient

DIA = "2027-01-11"
AHORA = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}


class _Reloj(datetime):
    @classmethod
    def now(cls, tz=None):  # noqa: ARG003 (la firma de datetime.now)
        return AHORA


def _abrir(monkeypatch, sector: str):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    monkeypatch.setattr(espera, "datetime", _Reloj)
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, sector, ahora=AHORA)
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return conn, http, cab


def _hueco_con_candidato(conn, http, cab) -> tuple[str, int]:
    """Apunta a un cliente en la lista de espera y busca un hueco libre de la persona donde recepción lo ve."""
    servicio = conn.execute("SELECT id FROM servicio WHERE activo = 1 ORDER BY id").fetchone()["id"]
    cli = conn.execute("SELECT id FROM cliente ORDER BY id DESC").fetchone()["id"]
    recep = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()["id"]
    espera.apuntar(conn, cli, servicio, recep, DIA, nota="Quiere un hueco (inventado)")
    conn.commit()
    personas = conn.execute("SELECT id FROM persona WHERE activa = 1 AND tiene_agenda = 1 ORDER BY id")
    for persona in [f["id"] for f in personas]:
        for hora in range(9, 20):
            inicio = f"{DIA}T{hora:02d}:00"
            r = http.get(f"/api/espera/candidatos?inicio={inicio}&persona_id={persona}", headers=cab["recepcion"])
            if r.status_code == 200 and r.json()["espera"]:
                assert r.json()["espera"][0]["telefono"] is not None  # lo que no tiene que ver Limpieza
                return inicio, persona
    pytest.fail("La demo no deja ningún hueco libre con candidato: la prueba no probaría nada")


@pytest.mark.parametrize("sector", ["alojamientos", "reformas"])
def test_candidatos_de_la_lista_de_espera_no_son_de_limpieza_ni_del_jefe_de_obra(monkeypatch, sector):
    conn, http, cab = _abrir(monkeypatch, sector)
    try:
        inicio, persona = _hueco_con_candidato(conn, http, cab)
        r = http.get(f"/api/espera/candidatos?inicio={inicio}&persona_id={persona}", headers=cab["profesional"])
        assert r.status_code == 200 and r.json() == {"espera": []}
    finally:
        conn.close()


def test_al_anular_una_cita_recepcion_recibe_candidatos_y_limpieza_no(monkeypatch):
    """La de A11 (F1) sin control: si nadie cabía en el hueco, el `[]` de Limpieza no probaba nada."""
    conn, http, cab = _abrir(monkeypatch, "alojamientos")
    try:
        inicio, persona = _hueco_con_candidato(conn, http, cab)
        servicio = conn.execute("SELECT servicio_id FROM espera").fetchone()[0]
        cli = conn.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"]
        for quien, recibe in (("profesional", False), ("recepcion", True)):
            cita = agenda.crear_cita(conn, cli, persona, servicio, inicio)  # el hueco con candidato, ocupado
            r = http.post(f"/api/citas/{cita}/anular", headers=cab[quien])
            assert r.status_code == 200
            assert bool(r.json()["espera"]) is recibe, quien
    finally:
        conn.close()


def test_limpieza_no_da_de_alta_ni_cambia_huespedes(monkeypatch):
    """A1: Limpieza no ve huéspedes (`GET /api/clientes` da 403 y la web le quita Clientes), pero podía darlos de alta
    y cambiarles el teléfono a ciegas por la API. Recepción, sí."""
    conn, http, cab = _abrir(monkeypatch, "alojamientos")
    try:
        cli = conn.execute("SELECT id, telefono FROM cliente ORDER BY id").fetchone()
        n = conn.execute("SELECT COUNT(*) FROM cliente").fetchone()[0]
        nuevo = {"nombre": "Huésped", "apellidos": "Inventado Prueba", "telefono": "600000001"}
        r = http.post("/api/clientes", headers=cab["profesional"], json=nuevo)
        assert r.status_code == 403 and "recepción" in r.text
        r = http.patch(f"/api/clientes/{cli['id']}", headers=cab["profesional"], json={"telefono": "611111111"})
        assert r.status_code == 403
        assert conn.execute("SELECT COUNT(*) FROM cliente").fetchone()[0] == n
        assert conn.execute("SELECT telefono FROM cliente WHERE id = ?", (cli["id"],)).fetchone()[0] == cli["telefono"]
        assert http.post("/api/clientes", headers=cab["recepcion"], json=nuevo).status_code == 201
        r = http.patch(f"/api/clientes/{cli['id']}", headers=cab["recepcion"], json={"telefono": "611111111"})
        assert r.status_code == 200
    finally:
        conn.close()
