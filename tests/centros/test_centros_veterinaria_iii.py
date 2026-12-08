"""Veterinaria III (V3): la demo completa de veterinaria (`python -m centros --demo --sector veterinaria`) con la
clínica, tres veterinarios, animales de varias especies, vacunas vencidas y por vencer (también un cachorro a mitad
de la primovacunación), una cirugía en el quirófano el mismo día y la opción 7 del `.command`. Todo inventado."""

import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

import pytest
from centros import animales, db, demo
from centros import app as app_mod
from fastapi.testclient import TestClient

RAIZ = Path(__file__).resolve().parents[2]
PROGRAMA = RAIZ / "servicios" / "clinicas-y-centros" / "programa"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}


def _demo(ahora: datetime):
    conn = db.abrir(":memory:", hilos=True)
    r = demo.crear_demo_completa(conn, "veterinaria", ahora=ahora)
    return conn, r


def _cirugias_del_dia(conn, dia: str):
    return conn.execute(
        "SELECT ci.id, ci.inicio, ci.estado, ci.llego_en, ci.sala_id, sa.nombre AS sala, se.nombre AS servicio,"
        " an.especie, an.sexo, an.esterilizado, an.cliente_id AS dueno, ci.cliente_id,"
        " (SELECT COUNT(*) FROM consentimiento co WHERE co.cita_id = ci.id) AS firmadas,"
        " EXISTS (SELECT 1 FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id"
        "         WHERE l.cita_id = ci.id AND t.anulado = 0) AS cobrada"
        " FROM cita ci JOIN servicio se ON se.id = ci.servicio_id JOIN sala sa ON sa.id = ci.sala_id"
        " JOIN animal an ON an.id = ci.animal_id"
        " WHERE se.quirofano = 1 AND ci.estado != 'anulada' AND substr(ci.inicio, 1, 10) = ?"
        " ORDER BY ci.inicio", (dia,)).fetchall()


def test_demo_de_veterinaria_con_clinica_veterinarios_y_especies():
    conn, r = _demo(datetime(2027, 1, 11, 9, 40))
    assert r["sector"] == "veterinaria"
    assert conn.execute("SELECT nombre FROM centro").fetchone()[0] == "Clínica Veterinaria Demo (inventada)"
    vets = [f[0] for f in conn.execute("SELECT nombre FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    assert vets == ["Marta Ruiz", "Diego Soler", "Irene Calvo"]
    especies = {f[0]: f[1] for f in conn.execute("SELECT especie, COUNT(*) FROM animal GROUP BY especie")}
    assert set(especies) >= {"perro", "gato", "conejo", "huron", "ave"} and especies["perro"] > especies["gato"]
    # Cada cita es de un animal de su dueño, y los chips son de los reservados a pruebas (999…).
    assert conn.execute("SELECT COUNT(*) FROM cita WHERE animal_id IS NULL").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM cita ci JOIN animal an ON an.id = ci.animal_id"
                        " WHERE an.cliente_id != ci.cliente_id").fetchone()[0] == 0
    assert all(c.startswith("999") for (c,) in conn.execute("SELECT chip FROM animal WHERE chip IS NOT NULL"))
    # El sexo casa con el nombre cuando el nombre lo dice.
    for nombre, sexo in conn.execute("SELECT nombre, sexo FROM animal"):
        assert demo.SEXO_DEMO.get(nombre, sexo) == sexo, nombre
    # Pienso con stock bajo para enseñar «Pedir».
    assert conn.execute("SELECT COUNT(*) FROM producto WHERE stock <= stock_minimo").fetchone()[0] >= 1
    conn.close()


def test_demo_con_vacunas_vencidas_por_vencer_y_primovacunacion():
    ahora = datetime(2027, 1, 11, 9, 40)
    conn, _ = _demo(ahora)
    lista = animales.del_mes(conn, ahora.date())
    vencidas = [x for x in lista if x["estado"] == "vencida"]
    por_vencer = [x for x in lista if x["estado"] == "este_mes"]
    assert len(vencidas) >= 5 and len(por_vencer) >= 10
    assert {x["pauta"] for x in vencidas} & {"Rabia", "Trivalente felina", "Polivalente del perro (con leptospirosis)"}
    assert sum(1 for x in lista if x["avisado_en"]) == 1  # una ya avisada por recepción, el resto por avisar
    # Un cachorro o gatito con la primera dosis puesta y la segunda dentro de este mes.
    primo = conn.execute("SELECT d.animal_id, d.fecha, d.proxima FROM dosis d WHERE d.nota LIKE 'Primovacunación%'"
                         ).fetchall()
    assert primo
    for p in primo:
        assert (date.fromisoformat(p["proxima"]) - date.fromisoformat(p["fecha"])).days == 28
        assert any(x["animal_id"] == p["animal_id"] and x["estado"] == "este_mes" for x in lista)
    # Ninguna dosis antes de nacer (pasaba con las desparasitaciones de los cachorros).
    assert conn.execute("SELECT COUNT(*) FROM dosis d JOIN animal a ON a.id = d.animal_id"
                        " WHERE d.fecha < a.fecha_nacimiento").fetchone()[0] == 0
    conn.close()


def test_cirugia_de_hoy_pendiente_y_sin_firmar_por_la_manana(monkeypatch):
    ahora = datetime(2027, 1, 11, 9, 40)
    conn, r = _demo(ahora)
    cir = _cirugias_del_dia(conn, r["dia"])
    assert cir, "la demo tiene que traer una cirugía el día de hoy"
    quiro = conn.execute("SELECT id FROM sala WHERE nombre = 'Quirófano'").fetchone()[0]
    assert all(c["sala_id"] == quiro and c["dueno"] == c["cliente_id"] for c in cir)
    ester = [c for c in cir if c["servicio"] == "Esterilización"]
    if ester:  # la que pone V3: una perra o gata sin esterilizar
        assert ester[0]["especie"] in ("perro", "gato") and ester[0]["sexo"] == "hembra"
        assert not ester[0]["esterilizado"]
    proxima = next(c for c in cir if c["inicio"] > "2027-01-11T09:40")
    assert proxima["estado"] == "pendiente" and proxima["firmadas"] == 0
    # «Hoy» avisa a recepción de que falta firmar la autorización, con el animal.
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T09:40")
    http = TestClient(app_mod.crear_app(conn))
    sara = conn.execute("SELECT id FROM persona WHERE nombre = 'Sara Pons'").fetchone()[0]
    tok = http.post("/api/sesion", json={"persona_id": sara, "pin": PINES["Sara Pons"]}).json()["token"]
    hoy = http.get(f"/api/hoy?dia={r['dia']}", headers={"Authorization": "Bearer " + tok}).json()
    faltan = {c["id"]: c for c in hoy["consentimientos_que_faltan"]}
    assert proxima["id"] in faltan and faltan[proxima["id"]]["falta_consentimiento"] == "Cirugía y anestesia"
    assert faltan[proxima["id"]]["animal"]
    assert hoy["vacunas_mes"] and any(d["estado"] == "vencida" for g in hoy["vacunas_mes"] for d in g["dosis"])
    assert any(p["nombre"].startswith("Pienso") for p in hoy["stock_bajo"])
    conn.close()


@pytest.mark.parametrize("hora", ["00:20", "13:05"])
def test_cirugia_de_hoy_tambien_de_madrugada_y_por_la_tarde(hora):
    ahora = datetime.fromisoformat(f"2026-12-07T{hora}")  # lunes
    conn, r = _demo(ahora)
    assert r["dia"] == "2026-12-07"
    cir = _cirugias_del_dia(conn, r["dia"])
    assert any(c["inicio"] > ahora.isoformat() and c["estado"] == "pendiente" for c in cir)
    conn.close()


def test_cirugia_de_hoy_de_noche_ya_hecha_firmada_antes_y_cobrada():
    ahora = datetime(2026, 12, 7, 21, 30)
    conn, r = _demo(ahora)
    cir = _cirugias_del_dia(conn, r["dia"])
    assert cir and all(c["estado"] == "hecha" and c["llego_en"] and c["firmadas"] == 1 for c in cir)
    assert all(c["cobrada"] for c in cir if c["servicio"] == "Esterilización")
    # Firmada antes de entrar al quirófano.
    for c in cir:
        firmado = conn.execute("SELECT firmado_en FROM consentimiento WHERE cita_id = ?", (c["id"],)).fetchone()[0]
        assert firmado < c["inicio"]
    conn.close()


def test_la_cirugia_de_hoy_no_se_duplica():
    ahora = datetime(2027, 1, 11, 9, 40)
    conn, r = _demo(ahora)
    antes = len(_cirugias_del_dia(conn, r["dia"]))
    vets = [f[0] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1")]
    recepcion = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()[0]
    assert demo._cirugia_de_hoy(conn, ahora, vets, recepcion, de_baja=0) is None
    assert len(_cirugias_del_dia(conn, r["dia"])) == antes
    conn.close()


def test_arranque_de_la_demo_y_opcion_del_command():
    ayuda = subprocess.run([sys.executable, "-m", "centros", "--help"], cwd=PROGRAMA, capture_output=True,
                           text=True, check=True).stdout
    assert "veterinaria" in ayuda
    command = (RAIZ / "Probar programa de centros.command").read_text(encoding="utf-8")
    assert "7) Veterinaria" in command and re.search(r"\b7\) SECTOR=veterinaria\b", command)
    guia = (RAIZ / "servicios" / "clinicas-y-centros" / "veterinaria" / "GUIA.md").read_text(encoding="utf-8")
    assert "--demo --sector veterinaria" in guia and "opción 7" in guia
    for nombre, pin in PINES.items():  # la guía da los PIN de verdad de la demo
        if nombre in guia:
            assert f"PIN {pin}" in guia, nombre
