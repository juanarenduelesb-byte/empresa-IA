"""Repaso del 07/12/2026 (tanda 03:17): dos cabos que dejó el repaso anterior.

1. En veterinaria, `citas.csv` de Gestión › Exportar no llevaba el animal: al volver a cargar la hoja, las citas
   de un dueño con varios animales no se podían importar. Ahora lleva la columna «Animal», que la importación
   reconoce sola. En los demás sectores la hoja no cambia.
2. La cita que sale de la lista de espera devolvía el aviso de «ya tiene otra cita a esa hora», pero la pantalla
   no lo enseñaba; y ese aviso salía en rojo, como un error, cuando la cita sí se ha guardado (ahora, en ámbar).
Todo inventado."""

import base64
import csv
import io
import zipfile
from datetime import datetime
from pathlib import Path

from centros import app as app_mod
from centros import db, demo, importar, perfiles
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
ADMIN = next(p for p in demo.EQUIPO_COMPLETO if p["rol"] == "admin")
WEB = Path(__file__).resolve().parents[2] / "servicios/clinicas-y-centros/programa/centros/web"


def _exporta(monkeypatch, sector):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, sector, ahora=datetime(2027, 1, 11, 12, 0))  # la de «Probar programa»
    http = TestClient(app_mod.crear_app(conn))
    admin = conn.execute("SELECT id FROM persona WHERE nombre = ?", (ADMIN["nombre"],)).fetchone()["id"]
    token = http.post("/api/sesion", json={"persona_id": admin, "pin": ADMIN["pin"]}).json()["token"]
    r = http.get("/api/exportar.zip", headers={"Authorization": "Bearer " + token})
    assert r.status_code == 200, r.text
    z = zipfile.ZipFile(io.BytesIO(r.content))
    filas = list(csv.reader(io.StringIO(z.read("citas.csv").decode("utf-8-sig")), delimiter=";"))
    return conn, filas, z.read("LEEME.txt").decode("utf-8")


def test_citas_csv_de_veterinaria_lleva_el_animal_y_se_vuelve_a_importar(monkeypatch):
    conn, filas, leeme = _exporta(monkeypatch, "veterinaria")
    titulos, datos = filas[0], filas[1:]
    assert titulos[:5] == ["Día y hora", "Hasta", "Cliente", "Código de cliente", "Animal"]
    assert "con el animal de cada una" in leeme
    # Cada fila lleva el nombre del animal de su cita, tal como está en la base.
    esperado = [f["nombre"] for f in conn.execute(
        "SELECT an.nombre FROM cita ci LEFT JOIN animal an ON an.id = ci.animal_id ORDER BY ci.inicio")]
    assert all(esperado), "en la demo completa de veterinaria todas las citas son de un animal"
    assert datos and [f[4] for f in datos] == esperado
    # La importación reconoce la columna sola, y con ella sabe qué animal es aunque el dueño tenga varios.
    perfil = perfiles.cargar("veterinaria")
    hoja = base64.b64encode(("\n".join(";".join(f) for f in filas[:3]) + "\n").encode()).decode()
    sugeridas = importar.analizar(hoja, "citas.csv", perfil=perfil)["sugerencias"]["citas"]
    assert sugeridas["animal"] == 4 and sugeridas["servicio"] == 5 and sugeridas["cliente"] == 2
    con_dos = conn.execute(
        "SELECT ci.cliente_id, an.id, an.nombre FROM cita ci JOIN animal an ON an.id = ci.animal_id"
        " WHERE an.baja IS NULL AND (SELECT COUNT(*) FROM animal o WHERE o.cliente_id = ci.cliente_id"
        " AND o.baja IS NULL) > 1 LIMIT 1").fetchone()
    assert con_dos, "la demo de veterinaria tiene dueños con varios animales"
    assert importar._animal_importado(conn, con_dos["cliente_id"], con_dos["nombre"]) == con_dos["id"]
    conn.close()


def test_citas_csv_de_otros_sectores_no_cambia(monkeypatch):
    conn, filas, leeme = _exporta(monkeypatch, "fisio")
    assert filas[0] == ["Día y hora", "Hasta", "Cliente", "Código de cliente", "Servicio", "Profesional", "Sala",
                        "Estado", "Notas"]
    assert "animal" not in leeme
    conn.close()


def test_la_pantalla_ensena_el_aviso_al_dar_la_cita_desde_la_lista_y_en_ambar():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    css = (WEB / "app.css").read_text(encoding="utf-8")
    # Las dos formas de dar la cita desde la lista (hueco libre y «buscar hueco») usan la respuesta.
    assert js.count("avisaCitaEspera(e, e.inicio, r)") == 1 and js.count("avisaCitaEspera(e, x.inicio, r)") == 1
    assert js.count('const r = await api("POST", `/api/espera/${e.id}/citar`') == 2
    # El aviso de cita a la vez es ámbar («atencion»), no el rojo de error, en cita nueva, movida y desde la lista.
    assert js.count('r.aviso ? "atencion" : false') == 3
    assert 'el.className = error === "atencion" ? "atencion" : error ? "error" : "";' in js
    assert "#aviso.atencion { background: var(--aviso-claro); color: var(--aviso);" in css
