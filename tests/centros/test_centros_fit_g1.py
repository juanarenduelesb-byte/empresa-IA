"""G1 (09/12/2026): Fit perfecto. La lista de espera deja de subir sola una hora antes de la clase (como Momence,
bsport o WodBoard) y la plaza que se libera después la coge quien llegue primero, también alguien de la lista;
anular a menos de una hora queda como «a última hora» (solo si tenía plaza) y se ve en la clase y en la ficha;
«Ahora en el centro» no deja ahí todo el día a quien llegó y no se cobró. Todo inventado."""

from datetime import date, datetime, timedelta

import pytest
from centros import agenda, clases, db, demo
from centros import app as app_mod
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

LUNES = date(2027, 1, 11)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def fit():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "fit", hoy=LUNES)
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    sala = conn.execute("SELECT id FROM sala ORDER BY id").fetchone()["id"]
    tipo = {t["nombre"]: t["id"] for t in clases.tipos(conn)}["Pilates máquina"]
    momento = datetime(2027, 1, 11, 8, 0)
    hid = clases.crear_horario(conn, tipo, 0, "18:00", sala, ids["Profesional Uno"], LUNES, plazas=1, momento=momento)
    clases.semana(conn, LUNES, momento)
    cid = conn.execute("SELECT id FROM clase WHERE horario_id = ? AND inicio = '2027-01-11T18:00'",
                       (hid,)).fetchone()["id"]
    a, b, c = (crear_cliente(conn, f"Socio{i}", "Inventado") for i in range(3))
    clases.reservar(conn, cid, a, momento)
    clases.reservar(conn, cid, b, momento)  # lista de espera, n.º 1
    yield conn, ids, cid, a, b, c
    conn.close()


def _reserva(conn, cid, cliente):
    return conn.execute("SELECT * FROM reserva_clase WHERE clase_id = ? AND cliente_id = ?", (cid, cliente)).fetchone()


def test_la_lista_sube_sola_hasta_una_hora_antes(fit):
    conn, _, cid, a, b, _ = fit
    justo_antes = datetime(2027, 1, 11, 16, 59)
    assert clases.detalle(conn, cid, justo_antes)["lista_sube_sola"] is True
    r = clases.anular_reserva(conn, _reserva(conn, cid, a)["id"], justo_antes, por="socio")
    assert [x["cliente_id"] for x in r["subidos"]] == [b]
    assert _reserva(conn, cid, a)["tarde"] is None  # a una hora y un minuto aún no es «a última hora»


def test_a_menos_de_una_hora_la_plaza_queda_libre_y_se_ve_en_hoy(fit):
    conn, _, cid, a, b, c = fit
    tarde = datetime(2027, 1, 11, 17, 20)
    r = clases.anular_reserva(conn, _reserva(conn, cid, a)["id"], tarde, por="socio")
    assert r["subidos"] == []  # nadie se enteraría a tiempo: no sube nadie solo
    det = clases.detalle(conn, cid, tarde)
    assert det["libres"] == 1 and det["lista_sube_sola"] is False and len(det["lista_espera"]) == 1
    assert [x["tarde"] for x in det["anuladas"]] == [1]
    assert clases.libres_con_espera(conn, tarde) == [
        {"clase_id": cid, "tipo": "Pilates máquina", "inicio": "2027-01-11T18:00", "libres": 1, "espera": 1}]
    # Ni las clases de otro día ni las que ya empezaron salen en «Hoy».
    assert clases.libres_con_espera(conn, datetime(2027, 1, 11, 18, 0)) == []
    # Quien está en la lista coge la plaza: sin pasar por «Hoy» para avisarla, porque ya lo sabe.
    assert clases.reservar(conn, cid, b, tarde, origen="socio") == {"id": _reserva(conn, cid, b)["id"],
                                                                     "estado": "reservada", "posicion": None}
    assert clases.subidas_sin_avisar(conn, tarde, "Centro") == []
    assert clases.libres_con_espera(conn, tarde) == []
    # Con la plaza cogida, el siguiente vuelve a la lista de espera y no puede colarse.
    assert clases.reservar(conn, cid, c, tarde)["estado"] == "espera"
    with pytest.raises(DatoNoValido, match="ya tiene sitio en la lista de espera"):
        clases.reservar(conn, cid, c, tarde, origen="socio")


def test_coger_la_plaza_no_salta_la_regla_de_dos_clases_a_la_vez(fit):
    conn, ids, cid, a, b, _ = fit
    sala2 = conn.execute("SELECT id FROM sala ORDER BY id DESC").fetchone()["id"]
    yoga = {t["nombre"]: t["id"] for t in clases.tipos(conn)}["Yoga"]
    momento = datetime(2027, 1, 11, 8, 0)
    hid = clases.crear_horario(conn, yoga, 0, "18:00", sala2, ids["Profesional Dos"], LUNES, momento=momento)
    clases.semana(conn, LUNES, momento)
    otra = conn.execute("SELECT id FROM clase WHERE horario_id = ?", (hid,)).fetchone()["id"]
    clases.reservar(conn, otra, b, momento)  # b tiene plaza en Yoga a la misma hora
    tarde = datetime(2027, 1, 11, 17, 30)
    clases.anular_reserva(conn, _reserva(conn, cid, a)["id"], tarde)
    with pytest.raises(DatoNoValido, match="coincide con esta"):
        clases.reservar(conn, cid, b, tarde, origen="socio")


def test_anular_a_ultima_hora_solo_cuenta_si_tenia_plaza_y_sale_en_la_ficha(fit):
    conn, _, cid, a, b, _ = fit
    tarde = datetime(2027, 1, 11, 17, 30)
    clases.anular_reserva(conn, _reserva(conn, cid, b)["id"], tarde, por="socio")  # sale de la lista: no cuenta
    clases.anular_reserva(conn, _reserva(conn, cid, a)["id"], tarde, por="centro")
    assert _reserva(conn, cid, b)["tarde"] is None and _reserva(conn, cid, a)["tarde"] == 1
    despues = datetime(2027, 1, 12, 9, 0)
    assert clases.de_cliente(conn, a, despues)["anuladas_tarde"] == 1
    assert clases.de_cliente(conn, b, despues)["anuladas_tarde"] == 0
    # Anular la clase entera a última hora no es culpa del socio: su reserva no cuenta como anulada tarde.
    c = crear_cliente(conn, "Carla", "Inventada")
    clases.reservar(conn, cid, c, tarde)
    clases.anular_clase(conn, cid, "Avería en la sala", 1, datetime(2027, 1, 11, 17, 45))
    assert _reserva(conn, cid, c)["tarde"] is None
    # La base solo admite la marca o nada.
    with pytest.raises(Exception, match="CHECK"):
        conn.execute("UPDATE reserva_clase SET tarde = 2")


def test_la_pagina_del_socio_avisa_y_deja_coger_la_plaza(monkeypatch):
    ahora = {"v": "2027-01-11T08:00"}
    monkeypatch.setattr(app_mod, "_ahora", lambda: ahora["v"])
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fit", hoy=LUNES)
    cliente = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    rec = {"Authorization": "Bearer " + cliente.post("/api/sesion", json={
        "persona_id": ids["Recepción Demo"], "pin": PINES["Recepción Demo"]}).json()["token"]}
    sala = conn.execute("SELECT id FROM sala ORDER BY id").fetchone()["id"]
    tipo = conn.execute("SELECT id FROM clase_tipo WHERE nombre = 'Pilates máquina'").fetchone()["id"]
    clases.crear_horario(conn, tipo, 0, "18:00", sala, ids["Profesional Uno"], LUNES, plazas=1,
                         momento=datetime(2027, 1, 11, 8, 0))
    a, b = crear_cliente(conn, "Ana", "Inventada"), crear_cliente(conn, "Beto", "Inventado")
    tok = {}
    for x in (a, b):
        acc = cliente.post(f"/api/clientes/{x}/acceso-socio", headers=rec).json()
        tok[x] = {"Authorization": "Bearer " + cliente.post("/api/socio/sesion", json={
            "codigo": acc["codigo"], "pin": acc["pin"]}).json()["token"]}
    cid = cliente.get("/api/socio/clases", headers=tok[a]).json()["clases"][0]["id"]
    cliente.post("/api/socio/reservas", json={"clase_id": cid}, headers=tok[a])
    cliente.post("/api/socio/reservas", json={"clase_id": cid}, headers=tok[b])
    vista = cliente.get("/api/socio/clases", headers=tok[a]).json()["clases"][0]
    assert vista["lista_sube_sola"] is True and vista["anular_es_tarde"] is False
    ahora["v"] = "2027-01-11T17:15"
    vista = cliente.get("/api/socio/clases", headers=tok[a]).json()["clases"][0]
    assert vista["lista_sube_sola"] is False and vista["anular_es_tarde"] is True
    reserva_a = vista["mia"]["reserva_id"]
    assert cliente.post(f"/api/socio/reservas/{reserva_a}/anular", headers=tok[a]).json() == {"ok": True,
                                                                                            "subieron": 0}
    hoy = cliente.get("/api/hoy?dia=2027-01-11", headers=rec).json()
    assert [x["clase_id"] for x in hoy["libres_con_espera"]] == [cid]
    det = cliente.get(f"/api/clases/{cid}", headers=rec).json()
    assert det["lista_sube_sola"] is False and det["anuladas"][0]["tarde"] == 1
    vista_b = cliente.get("/api/socio/clases", headers=tok[b]).json()["clases"][0]
    assert vista_b["libres"] == 1 and vista_b["mia"]["estado"] == "espera"
    assert cliente.post("/api/socio/reservas", json={"clase_id": cid}, headers=tok[b]).json()["estado"] == "reservada"
    assert cliente.get("/api/hoy?dia=2027-01-11", headers=rec).json()["libres_con_espera"] == []
    conn.close()


def test_ahora_en_el_centro_no_guarda_todo_el_dia_a_quien_no_se_cobro(monkeypatch):
    ahora = {"v": "2027-01-11T10:10"}
    monkeypatch.setattr(app_mod, "_ahora", lambda: ahora["v"])
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fisio", hoy=LUNES)
    cliente = TestClient(app_mod.crear_app(conn))
    p = conn.execute("SELECT id, nombre FROM persona WHERE rol = 'recepcion'").fetchone()
    rec = {"Authorization": "Bearer " + cliente.post("/api/sesion", json={
        "persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]}
    conn.execute("DELETE FROM cita WHERE substr(inicio, 1, 10) = '2027-01-11'")
    prof = conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id").fetchone()["id"]
    serv = conn.execute("SELECT id FROM servicio WHERE activo = 1 AND solo_caja = 0 ORDER BY id").fetchone()["id"]
    cli = crear_cliente(conn, "Ana", "Inventada")
    cita = agenda.crear_cita(conn, cli, prof, serv, "2027-01-11T10:00",
                             sala_id=conn.execute("SELECT id FROM sala ORDER BY id").fetchone()["id"])
    agenda.marcar_llegada(conn, cita, "2027-01-11T10:00")
    fin = conn.execute("SELECT fin FROM cita WHERE id = ?", (cita,)).fetchone()["fin"]
    assert [c["id"] for c in cliente.get("/api/hoy?dia=2027-01-11", headers=rec).json()["en_centro"]] == [cita]
    ahora["v"] = (datetime.fromisoformat(fin) + timedelta(hours=8)).isoformat(timespec="minutes")
    hoy = cliente.get("/api/hoy?dia=2027-01-11", headers=rec).json()
    assert hoy["en_centro"] == []
    assert cita in [c["id"] for c in hoy["citas"] if c["llego_en"] and not c["cobrada"]]  # sigue para cobrarla
    conn.close()
