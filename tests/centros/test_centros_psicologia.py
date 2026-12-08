"""Psicología I (D1): perfil sobre la historia clínica común, agenda de sesiones de 50 minutos con sus tipos
(primera, seguimiento, pareja y online) y notas de sesión confidenciales (PS1), cifradas con una clave de cada
profesional que solo lee quien las escribe. Todo inventado."""

import io
import json
import zipfile
from datetime import date

import pytest
from centros import app as app_mod
from centros import confidencial, db, demo, exportar, perfiles
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
SECRETO = "El paciente cuenta algo muy privado: palabra-clave-inventada-7731."


@pytest.fixture
def psi(tmp_path, monkeypatch):
    """Centro de psicología de la demo sencilla en un archivo (para mirar los bytes de la base)."""
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    ruta = tmp_path / "centro.sqlite"
    conn = db.abrir(ruta, hilos=True)
    demo.crear_demo(conn, "psicologia", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path / "archivos"))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    serv = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    yield conn, http, ids, serv, entrar, ruta
    conn.close()


# --- Perfil y agenda --------------------------------------------------------------------------------------------

def test_perfil_de_psicologia_sesiones_de_50_minutos_y_tipos():
    p = perfiles.cargar("psicologia")
    tipos = {s.nombre: s for s in p.servicios}
    assert set(tipos) == {"Primera consulta", "Sesión de seguimiento", "Terapia de pareja", "Sesión online"}
    assert all(s.duracion_min == 50 and s.exento_iva and s.precio_ejemplo for s in p.servicios)
    assert not tipos["Sesión online"].necesita_sala and tipos["Primera consulta"].necesita_sala
    assert {"historia_clinica", "notas_confidenciales", "bonos", "consentimientos"} <= set(p.modulos)
    # Las notas de psicología no van en las notas de sesión compartidas ni hay escala de dolor ni ejercicios.
    assert not {"notas_sesion", "escala_dolor", "ejercicios"} & set(p.modulos)
    assert not [c for c in p.campos_ficha if c.sensible]  # lo de salud va en la historia, no en la ficha
    from pathlib import Path

    from centros import consentimientos
    textos = json.loads((Path(consentimientos.__file__).parent / "consentimientos.json").read_text(encoding="utf-8"))
    assert textos["Tratamiento psicológico"]["version"].startswith("borrador")  # sin revisión legal


def test_agenda_de_50_minutos_y_sesion_online_sin_sala(psi):
    conn, http, ids, serv, entrar, _ = psi
    h = entrar("Recepción Demo")
    sala = http.get("/api/catalogo", headers=h).json()["salas"][0]["id"]
    r = http.post("/api/citas", headers=h, json={"cliente_id": 1, "servicio_id": serv["Primera consulta"],
                                                 "persona_id": ids["Profesional Uno"], "inicio": f"{DIA}T16:00",
                                                 "sala_id": sala})
    assert r.status_code == 201, r.text
    cita = conn.execute("SELECT inicio, fin FROM cita WHERE id = ?", (r.json()["id"],)).fetchone()
    assert (cita["inicio"], cita["fin"]) == (f"{DIA}T16:00", f"{DIA}T16:50")
    r = http.post("/api/citas", headers=h, json={"cliente_id": 2, "servicio_id": serv["Sesión online"],
                                                 "persona_id": ids["Profesional Dos"], "inicio": f"{DIA}T16:00"})
    assert r.status_code == 201, r.text
    assert conn.execute("SELECT sala_id FROM cita WHERE id = ?", (r.json()["id"],)).fetchone()[0] is None


# --- Notas confidenciales (PS1) -----------------------------------------------------------------------------------

def test_solo_lee_las_notas_quien_las_escribe(psi):
    conn, http, ids, serv, entrar, _ = psi
    uno, dos = entrar("Profesional Uno"), entrar("Profesional Dos")
    r = http.post("/api/clientes/1/confidenciales", headers=uno, json={"texto": SECRETO})
    assert r.status_code == 201, r.text
    nota = r.json()["id"]
    assert [n["texto"] for n in r.json()["notas"]] == [SECRETO]

    mias = http.get("/api/clientes/1/confidenciales", headers=uno).json()
    assert [n["texto"] for n in mias["notas"]] == [SECRETO] and mias["de_otros"] == 0
    assert http.get(f"/api/confidenciales/{nota}", headers=uno).json()["texto"] == SECRETO

    # Otro profesional: ve que hay una nota de otro, sin contenido; leerla, 403.
    suyas = http.get("/api/clientes/1/confidenciales", headers=dos)
    assert suyas.status_code == 200 and suyas.json()["notas"] == [] and suyas.json()["de_otros"] == 1
    assert SECRETO not in suyas.text
    r = http.get(f"/api/confidenciales/{nota}", headers=dos)
    assert r.status_code == 403 and SECRETO not in r.text
    # Tampoco puede «corregirla» para colarse en ella.
    r = http.post("/api/clientes/1/confidenciales", headers=dos, json={"texto": "x", "corrige_id": nota})
    assert r.status_code == 404

    # Dirección (sin agenda) y recepción: 403 en todo, por la API.
    for quien in ("Admin Demo", "Recepción Demo"):
        h = entrar(quien)
        for r in (http.get("/api/clientes/1/confidenciales", headers=h),
                  http.get(f"/api/confidenciales/{nota}", headers=h),
                  http.post("/api/clientes/1/confidenciales", headers=h, json={"texto": "intento"})):
            assert r.status_code == 403, (quien, r.text)
            assert SECRETO not in r.text
        assert http.get("/api/catalogo", headers=h).json()["yo"]["notas_confidenciales"] is False
    assert http.get("/api/catalogo", headers=uno).json()["yo"]["notas_confidenciales"] is True
    # El acceso queda en el registro de la ficha.
    assert conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE persona_id = ? AND cliente_id = 1",
                        (ids["Profesional Uno"],)).fetchone()[0] >= 3


def test_en_la_base_no_estan_en_claro(psi):
    conn, http, ids, serv, entrar, ruta = psi
    uno = entrar("Profesional Uno")
    assert http.post("/api/clientes/2/confidenciales", headers=uno, json={"texto": SECRETO}).status_code == 201
    fila = conn.execute("SELECT contenido FROM nota_confidencial").fetchone()
    assert SECRETO.encode() not in fila["contenido"]
    clave = conn.execute("SELECT envuelta FROM clave_notas WHERE persona_id = ?", (ids["Profesional Uno"],)).fetchone()
    assert clave is not None
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    crudo = ruta.read_bytes() + (ruta.with_name(ruta.name + "-wal").read_bytes()
                                 if ruta.with_name(ruta.name + "-wal").exists() else b"")
    assert b"palabra-clave-inventada-7731" not in crudo
    assert "palabra-clave-inventada-7731".encode("utf-16-le") not in crudo
    # La clave del centro no está en la base (va en su archivo, junto a ella).
    from centros import cifrado
    assert cifrado.clave_de_base(ruta, crear=False) not in crudo


def test_copiada_a_otra_persona_u_otro_paciente_no_se_lee(psi):
    conn, http, ids, serv, entrar, _ = psi
    uno, dos = ids["Profesional Uno"], ids["Profesional Dos"]
    nid = confidencial.escribir(conn, 1, uno, SECRETO)
    confidencial.escribir(conn, 1, dos, "Nota propia de Dos (inventada).")
    f = conn.execute("SELECT * FROM nota_confidencial WHERE id = ?", (nid,)).fetchone()
    # Alguien con acceso a la base copia el contenido de Uno como si fuera de Dos, o de otro paciente.
    for cliente, persona in ((1, dos), (2, uno)):
        otra = conn.execute("INSERT INTO nota_confidencial (cliente_id, persona_id, momento, contenido)"
                            " VALUES (?, ?, ?, ?)", (cliente, persona, f["momento"], f["contenido"])).lastrowid
        with pytest.raises(DatoNoValido, match="no se puede abrir"):
            confidencial.una(conn, otra, persona)
    # La clave envuelta de Uno puesta a otra persona tampoco abre nada.
    envuelta = conn.execute("SELECT envuelta FROM clave_notas WHERE persona_id = ?", (uno,)).fetchone()[0]
    tres = conn.execute("INSERT INTO persona (nombre, rol, pin_hash) VALUES ('Profesional Tres', 'profesional', 'x')"
                        ).lastrowid
    conn.execute("INSERT INTO clave_notas (persona_id, envuelta, creada) VALUES (?, ?, '2027-01-11')", (tres, envuelta))
    with pytest.raises(DatoNoValido, match="clave de tus notas"):
        confidencial.escribir(conn, 1, tres, "x")


def test_no_se_cambian_ni_se_borran_y_se_corrigen(psi):
    conn, http, ids, serv, entrar, _ = psi
    uno = entrar("Profesional Uno")
    nid = http.post("/api/clientes/3/confidenciales", headers=uno, json={"texto": "Primera versión."}).json()["id"]
    import sqlite3
    with pytest.raises(sqlite3.DatabaseError, match="no se modifican"):
        conn.execute("UPDATE nota_confidencial SET corrige_id = NULL WHERE id = ?", (nid,))
    with pytest.raises(sqlite3.DatabaseError, match="no se borran"):
        conn.execute("DELETE FROM nota_confidencial WHERE id = ?", (nid,))
    with pytest.raises(sqlite3.DatabaseError, match="no se borra"):
        conn.execute("DELETE FROM clave_notas")
    r = http.post("/api/clientes/3/confidenciales", headers=uno, json={"texto": "Corregida.", "corrige_id": nid})
    assert r.status_code == 201
    notas = {n["id"]: n for n in r.json()["notas"]}
    assert notas[nid]["corregida_por"] == r.json()["id"] and notas[nid]["texto"] == "Primera versión."
    r = http.post("/api/clientes/4/confidenciales", headers=uno, json={"texto": "x", "corrige_id": nid})
    assert r.status_code == 400  # la nota que corriges es de otro paciente


def test_cita_de_otro_paciente_futura_o_anulada(psi):
    conn, http, ids, serv, entrar, _ = psi
    uno = entrar("Profesional Uno")
    cita = conn.execute("SELECT id, cliente_id FROM cita ORDER BY id LIMIT 1").fetchone()
    otro = 5 if cita["cliente_id"] != 5 else 4
    r = http.post(f"/api/clientes/{otro}/confidenciales", headers=uno, json={"texto": "x", "cita_id": cita["id"]})
    assert r.status_code == 400 and "otro paciente" in r.json()["detalle"]
    r = http.post(f"/api/clientes/{cita['cliente_id']}/confidenciales", headers=uno,
                  json={"texto": "Nota de la sesión de hoy (inventada).", "cita_id": cita["id"]})
    assert r.status_code == 201 and r.json()["notas"][0]["cita_id"] == cita["id"]
    with pytest.raises(NoEncontrado):
        confidencial.escribir(conn, 999, ids["Profesional Uno"], "x")
    with pytest.raises(DatoNoValido, match="quien atiende"):
        confidencial.escribir(conn, 1, ids["Recepción Demo"], "x")


def test_direccion_que_pasa_consulta_lee_solo_las_suyas(psi):
    conn, http, ids, serv, entrar, _ = psi
    confidencial.escribir(conn, 1, ids["Profesional Uno"], SECRETO)
    conn.execute("UPDATE persona SET tiene_agenda = 1 WHERE id = ?", (ids["Admin Demo"],))
    adm = entrar("Admin Demo")
    r = http.post("/api/clientes/1/confidenciales", headers=adm, json={"texto": "Nota de la directora (inventada)."})
    assert r.status_code == 201
    assert [n["texto"] for n in r.json()["notas"]] == ["Nota de la directora (inventada)."]
    assert r.json()["de_otros"] == 1 and SECRETO not in json.dumps(r.json())


def test_no_salen_al_exportar(psi):
    conn, http, ids, serv, entrar, _ = psi
    uno = entrar("Profesional Uno")
    assert http.post("/api/clientes/1/confidenciales", headers=uno, json={"texto": SECRETO}).status_code == 201
    assert {"nota_confidencial", "clave_notas"} <= exportar.SIN_EXPORTAR
    assert not {"nota_confidencial", "clave_notas"} & set(exportar.tablas(conn))
    r = http.get("/api/exportar.zip", headers=entrar("Admin Demo"))
    assert r.status_code == 200, r.text[:200]
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        nombres = z.namelist()
        todo = b"".join(z.read(n) for n in nombres)
    assert not [n for n in nombres if "confidencial" in n or "clave_notas" in n]
    assert b"palabra-clave-inventada-7731" not in todo


def test_fuera_de_psicologia_no_hay_notas_confidenciales(tmp_path, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fisio", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    pid = conn.execute("SELECT id FROM persona WHERE nombre = 'Profesional Uno'").fetchone()[0]
    h = {"Authorization": "Bearer " + http.post("/api/sesion", json={"persona_id": pid, "pin": PINES["Profesional Uno"]}
                                               ).json()["token"]}
    assert http.get("/api/clientes/1/confidenciales", headers=h).status_code == 403
    assert http.get("/api/catalogo", headers=h).json()["yo"]["notas_confidenciales"] is False


def test_demo_completa_de_psicologia_con_notas_cifradas():
    conn = db.abrir(":memory:")
    r = demo.crear_demo_completa(conn, "psicologia")
    assert r["clientes"] > 20
    notas, autores = conn.execute("SELECT COUNT(*), COUNT(DISTINCT persona_id) FROM nota_confidencial").fetchone()
    assert notas > 50 and autores >= 2
    con_cita = conn.execute("SELECT COUNT(DISTINCT cliente_id) FROM cita WHERE estado != 'anulada'").fetchone()[0]
    assert conn.execute("SELECT COUNT(DISTINCT cliente_id) FROM historia_clinica").fetchone()[0] == con_cita
    assert not conn.execute("SELECT 1 FROM nota_sesion").fetchone()  # nada de notas compartidas en psicología
    pid, cid = conn.execute("SELECT persona_id, cliente_id FROM nota_confidencial LIMIT 1").fetchone()
    assert all("inventado" in n["texto"] for n in confidencial.mias(conn, cid, pid)["notas"])
