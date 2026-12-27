"""Actualizar y recuperar (N3, 27/12/2026). Las bases de `datos/` las hizo el programa de verdad de aquel día (commits
df6b2b8d y cbda12d6 del historial) con su demo: todo inventado. Si una migración nueva pierde algo de un negocio que
lleva semanas con el programa, falla aquí."""

import lzma
import shutil
import sqlite3
from pathlib import Path

import pytest
from centros import cifrado, copias, db, demo
from centros.app import crear_app
from fastapi.testclient import TestClient

DATOS = Path(__file__).parent / "datos"


def filas_de(ruta: Path) -> dict[str, list[dict]]:
    c = sqlite3.connect(ruta)
    c.row_factory = sqlite3.Row
    tablas = [t for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'") if t[:7] != "sqlite_"]
    salida = {t: [dict(f) for f in c.execute(f'SELECT * FROM "{t}"')] for t in tablas}  # noqa: S608
    c.close()
    return salida


@pytest.mark.parametrize(("archivo", "version"), [("peluqueria-2026-12-06", 21), ("taller-2026-12-15", 54)])
def test_actualizar_un_negocio_de_hace_semanas_no_pierde_nada(tmp_path, archivo, version):
    base = tmp_path / "centro.sqlite"
    base.write_bytes(lzma.decompress((DATOS / f"{archivo}.sqlite.xz").read_bytes()))
    antes = filas_de(base)
    assert sum(map(len, antes.values())) > 1000
    previa = copias.antes_de_actualizar(base)
    assert previa and previa["nombre"].endswith("-actualizacion.cifrada"), "antes de tocarla, una copia"
    conn = db.abrir(base)
    assert db.version(conn) == db.migraciones()[-1][0] > version
    assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    conn.close()
    ahora = filas_de(base)
    for tabla, viejas in antes.items():
        assert tabla in ahora, f"falta la tabla {tabla}"
        if not viejas:
            continue
        quedan = [k for k in viejas[0] if ahora[tabla] and k in ahora[tabla][0]]
        assert quedan == list(viejas[0]), f"en {tabla} faltan columnas"
        nuevas = {repr([f[k] for k in quedan]) for f in ahora[tabla]}
        perdidas = [f for f in viejas if repr(list(f.values())) not in nuevas]
        assert not perdidas, f"{len(perdidas)} filas de {tabla} ya no son las que eran"

    with TestClient(crear_app(db.abrir(base, hilos=True), carpeta_archivos=tmp_path / "centro-archivos")) as http:
        quien = next(p for p in http.get("/api/estado").json()["equipo"] if p["nombre"] == "Laura Méndez")
        token = http.post("/api/sesion", json={"persona_id": quien["id"], "pin": "2580"}).json()["token"]
        cabeceras = {"Authorization": f"Bearer {token}"}
        for ruta in ("/api/catalogo", "/api/hoy", "/api/clientes", "/api/gestion", "/api/exportar.zip"):
            assert http.get(ruta, headers=cabeceras).status_code == 200, ruta


@pytest.fixture
def ordenador_roto(tmp_path):
    """Lo único que queda: la carpeta de las copias y la clave en un papel."""
    roto = tmp_path / "roto"
    roto.mkdir()
    conn = db.abrir(roto / "centro.sqlite", hilos=True)
    demo.crear_demo_completa(conn, "peluqueria", carpeta_archivos=roto / "centro-archivos")
    clave = cifrado.clave_de(conn)
    carpeta = tmp_path / "Mi pendrive ñ"
    carpeta.mkdir()
    copias.hacer(conn, carpeta, "manual", carpeta_archivos=roto / "centro-archivos", clave=clave)
    cuentas = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]  # noqa: S608
               for t in ("cliente", "cita", "ticket", "factura", "formula_color")}
    fotos = sum(1 for x in (roto / "centro-archivos").rglob("*") if x.is_file())
    conn.close()
    shutil.rmtree(roto)
    return carpeta, cifrado.texto_de(clave), cuentas, fotos


def test_recuperar_en_otro_ordenador_solo_con_la_carpeta_y_la_clave(tmp_path, ordenador_roto):
    carpeta, papel, cuentas, fotos = ordenador_roto
    nuevo = tmp_path / "nuevo"
    nuevo.mkdir()
    conn = db.abrir(nuevo / "centro.sqlite", hilos=True)
    with TestClient(crear_app(conn, carpeta_archivos=nuevo / "centro-archivos")) as http:
        mal = http.post("/api/arranque/copias", json={"carpeta": str(tmp_path)})
        assert mal.status_code == 404 and "no hay copias" in mal.json()["detalle"]
        r = http.post("/api/arranque/copias", json={"carpeta": f'"{carpeta}"'}).json()  # Windows la copia con comillas
        pedido = {"carpeta": r["carpeta"], "nombre": r["copias"][0]["nombre"]}
        for clave in (None, cifrado.texto_de(cifrado.nueva_clave())):
            assert http.post("/api/arranque/restaurar", json={**pedido, "clave": clave}).status_code >= 400
            assert http.get("/api/estado").json()["iniciado"] is False, "con otra clave no se toca nada"
        # Escrita a mano desde el papel: en minúsculas y sin guiones
        bien = http.post("/api/arranque/restaurar", json={**pedido, "clave": papel.lower().replace("-", " ")})
        assert bien.status_code == 201, bien.text
        quien = next(p for p in http.get("/api/estado").json()["equipo"] if p["nombre"] == "Laura Méndez")
        assert http.post("/api/sesion", json={"persona_id": quien["id"], "pin": "2580"}).status_code == 200
        for t, n in cuentas.items():
            assert conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] == n  # noqa: S608
        assert fotos and sum(1 for x in (nuevo / "centro-archivos").rglob("*") if x.is_file()) == fotos
        # Con el centro en marcha, esta puerta ya no existe
        assert http.post("/api/arranque/copias", json={"carpeta": str(carpeta)}).status_code == 403
        assert http.post("/api/arranque/restaurar", json={**pedido, "clave": papel}).status_code == 403


def test_por_la_wifi_no_se_recuperan_copias(tmp_path):
    app = crear_app(db.abrir(tmp_path / "centro.sqlite", hilos=True))
    with TestClient(app, base_url="https://192.0.2.10") as http:
        assert http.post("/api/arranque/copias", json={"carpeta": str(tmp_path)}).status_code == 403

