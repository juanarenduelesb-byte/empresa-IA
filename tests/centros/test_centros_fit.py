"""Fit I (F1): horario de clases con plazas, reservas, lista de espera que sube sola y pase de asistencia (FT1), y
página de reservas de los socios con su código y su PIN, que solo ve y toca lo suyo (FT2). Todo inventado."""

import sqlite3
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import clases, db, demo, perfiles
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

LUNES = date(2027, 1, 11)
AHORA = datetime(2027, 1, 11, 8, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def fit():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "fit", hoy=LUNES)
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    salas = [f["id"] for f in conn.execute("SELECT id FROM sala ORDER BY id")]
    tipos = {t["nombre"]: t["id"] for t in clases.tipos(conn)}
    yield conn, ids, salas, tipos
    conn.close()


def _socios(conn, n):
    return [crear_cliente(conn, f"Socio{i}", "Inventado") for i in range(n)]


def _clase_lunes(conn, ids, salas, tipos, plazas=2, hora="10:00", tipo="Pilates máquina"):
    hid = clases.crear_horario(conn, tipos[tipo], 0, hora, salas[0], ids["Profesional Uno"], LUNES, plazas=plazas,
                               momento=AHORA)
    clases.semana(conn, LUNES, AHORA)
    return hid, conn.execute("SELECT id FROM clase WHERE horario_id = ? AND inicio = ?",
                             (hid, f"{LUNES.isoformat()}T{hora}")).fetchone()["id"]


def test_perfil_fit_trae_clases_de_ejemplo():
    p = perfiles.cargar("fit")
    assert {"clases", "reserva_socios"} <= set(p.modulos)
    assert p.clases and all(c.ejemplo for c in p.clases) and "ejemplo" in p.nota_clases
    datos = p.model_dump()
    datos["clases"][0]["ejemplo"] = False
    with pytest.raises(ValueError, match="ejemplo"):
        perfiles.Perfil.model_validate(datos)


def test_horario_semanal_sin_choques_de_sala_ni_de_monitor(fit):
    conn, ids, salas, tipos = fit
    uno, dos = ids["Profesional Uno"], ids["Profesional Dos"]
    clases.crear_horario(conn, tipos["Yoga"], 0, "10:00", salas[0], uno, LUNES, momento=AHORA)
    with pytest.raises(DatoNoValido, match="Sala 1 ya tiene Yoga de 10:00 a 11:00 los lunes"):
        clases.crear_horario(conn, tipos["Pilates suelo"], 0, "10:30", salas[0], dos, LUNES, momento=AHORA)
    with pytest.raises(DatoNoValido, match="Profesional Uno ya da Yoga"):
        clases.crear_horario(conn, tipos["Pilates suelo"], 0, "10:30", salas[1], uno, LUNES, momento=AHORA)
    # Otro día, o justo al acabar, sí.
    clases.crear_horario(conn, tipos["Pilates suelo"], 1, "10:30", salas[0], uno, LUNES, momento=AHORA)
    clases.crear_horario(conn, tipos["Pilates suelo"], 0, "11:00", salas[0], uno, LUNES, momento=AHORA)
    h = clases.horario(conn)
    assert [(x["dia"], x["hora"], x["fin"], x["plazas"]) for x in h] == [
        ("lunes", "10:00", "11:00", 14), ("lunes", "11:00", "11:50", 12), ("martes", "10:30", "11:20", 12)]
    with pytest.raises(DatoNoValido, match="hora"):
        clases.crear_horario(conn, tipos["Yoga"], 2, "25:00", salas[0], uno, LUNES, momento=AHORA)


def test_las_clases_salen_del_horario_y_copian_plazas(fit):
    conn, ids, salas, tipos = fit
    clases.crear_horario(conn, tipos["Yoga"], 2, "19:00", salas[1], ids["Profesional Dos"], LUNES, momento=AHORA)
    s = clases.semana(conn, LUNES, AHORA)
    assert [(c["tipo"], c["inicio"], c["plazas"], c["libres"], c["estado"]) for c in s["clases"]] == [
        ("Yoga", "2027-01-13T19:00", 14, 14, "con_plazas")]
    clases.semana(conn, LUNES, AHORA)  # mirarla otra vez no la duplica
    assert conn.execute("SELECT COUNT(*) FROM clase").fetchone()[0] == 1
    # Las semanas pasadas no se rellenan con clases que nunca existieron.
    assert clases.semana(conn, date(2027, 1, 4), AHORA)["clases"] == []


def test_reserva_con_plaza_y_lista_de_espera_que_sube_sola(fit):
    conn, ids, salas, tipos = fit
    _, cid = _clase_lunes(conn, ids, salas, tipos, plazas=2)
    a, b, c, d = _socios(conn, 4)
    assert clases.reservar(conn, cid, a, AHORA)["estado"] == "reservada"
    assert clases.reservar(conn, cid, b, AHORA)["estado"] == "reservada"
    assert clases.reservar(conn, cid, c, AHORA) == {"id": 3, "estado": "espera", "posicion": 1}
    assert clases.reservar(conn, cid, d, AHORA)["posicion"] == 2
    with pytest.raises(DatoNoValido, match="ya tiene sitio en la lista de espera"):
        clases.reservar(conn, cid, c, AHORA)
    det = clases.detalle(conn, cid, AHORA)
    assert det["estado"] == "llena" and det["libres"] == 0 and [r["posicion"] for r in det["lista_espera"]] == [1, 2]
    # Se libera una plaza: sube el primero de la lista, solo, y queda pendiente de avisar.
    r = clases.anular_reserva(conn, 1, AHORA)
    assert [x["cliente_id"] for x in r["subidos"]] == [c]
    det = clases.detalle(conn, cid, AHORA)
    assert {x["cliente_id"] for x in det["reservas"]} == {b, c}
    assert det["lista_espera"][0]["cliente_id"] == d and det["lista_espera"][0]["posicion"] == 1
    pend = clases.subidas_sin_avisar(conn, AHORA, "Centro")
    assert [x["cliente_id"] for x in pend] == [c] and "se ha liberado una plaza" in pend[0]["whatsapp"]
    clases.marcar_avisado(conn, pend[0]["id"], ids["Recepción Demo"], AHORA)
    assert clases.subidas_sin_avisar(conn, AHORA, "Centro") == []
    # Salir de la lista de espera no hace subir a nadie.
    assert clases.anular_reserva(conn, 4, AHORA)["subidos"] == []


def test_la_base_no_deja_mas_reservas_que_plazas(fit):
    conn, ids, salas, tipos = fit
    _, cid = _clase_lunes(conn, ids, salas, tipos, plazas=1)
    a, b = _socios(conn, 2)
    clases.reservar(conn, cid, a, AHORA)
    with pytest.raises(sqlite3.IntegrityError, match="llena"):
        conn.execute("INSERT INTO reserva_clase (clase_id, cliente_id, estado, origen, creada)"
                     " VALUES (?, ?, 'reservada', 'centro', 'x')", (cid, b))
    with pytest.raises(sqlite3.IntegrityError, match="más reservas que plazas"):
        conn.execute("UPDATE clase SET plazas = 0 + 0 WHERE id = ?", (cid,))


def test_subir_plazas_en_el_horario_sube_la_lista_y_bajar_por_debajo_no_se_deja(fit):
    conn, ids, salas, tipos = fit
    hid, cid = _clase_lunes(conn, ids, salas, tipos, plazas=2)
    a, b, c, d = _socios(conn, 4)
    for x in (a, b, c, d):
        clases.reservar(conn, cid, x, AHORA)
    with pytest.raises(DatoNoValido, match="ya tiene 2 reservas"):
        clases.cambiar_horario(conn, hid, {"plazas": 1}, AHORA)
    r = clases.cambiar_horario(conn, hid, {"plazas": 3}, AHORA)
    assert [x["cliente_id"] for x in r["subidos"]] == [c]
    assert clases.detalle(conn, cid, AHORA)["plazas"] == 3


def test_quitar_del_horario_anula_las_clases_futuras_y_no_vuelven(fit):
    conn, ids, salas, tipos = fit
    hid, cid = _clase_lunes(conn, ids, salas, tipos, plazas=4)
    (a,) = _socios(conn, 1)
    clases.reservar(conn, cid, a, AHORA)
    r = clases.quitar_horario(conn, hid, ids["Admin Demo"], AHORA)
    assert r == {"clases": 1, "reservas_anuladas": 1}
    s = clases.semana(conn, LUNES, AHORA)
    assert [c["estado"] for c in s["clases"]] == ["anulada"]
    assert clases.semana(conn, date(2027, 1, 18), AHORA)["clases"] == []
    assert clases.horario(conn) == []
    aviso = clases.anuladas_por_avisar(conn, cid, "Centro")
    assert len(aviso) == 1 and "se ha anulado" in aviso[0]["whatsapp"]


def test_no_se_reserva_ni_se_anula_lo_que_ya_empezo(fit):
    conn, ids, salas, tipos = fit
    _, cid = _clase_lunes(conn, ids, salas, tipos, plazas=4)
    a, b = _socios(conn, 2)
    clases.reservar(conn, cid, a, AHORA)
    durante = datetime(2027, 1, 11, 10, 10)
    with pytest.raises(DatoNoValido, match="ya ha empezado"):
        clases.reservar(conn, cid, b, durante, origen="socio")
    assert clases.reservar(conn, cid, b, durante)["estado"] == "reservada"  # en la puerta, desde el centro
    conn.execute("UPDATE clase SET plazas = 2 WHERE id = ?", (cid,))
    with pytest.raises(DatoNoValido, match="empezado y está llena"):  # empezada y llena: ni lista de espera
        clases.reservar(conn, cid, crear_cliente(conn, "Puerta", "Inventada"), durante)
    with pytest.raises(DatoNoValido, match="ya ha empezado"):
        clases.anular_reserva(conn, 1, durante)
    with pytest.raises(DatoNoValido, match="terminado"):
        clases.reservar(conn, cid, crear_cliente(conn, "Tarde", "Inventado"), datetime(2027, 1, 11, 11, 0))


def test_no_tiene_plaza_en_dos_clases_a_la_vez(fit):
    conn, ids, salas, tipos = fit
    _, c1 = _clase_lunes(conn, ids, salas, tipos, plazas=4)
    clases.crear_horario(conn, tipos["Yoga"], 0, "10:30", salas[1], ids["Profesional Dos"], LUNES, momento=AHORA)
    clases.semana(conn, LUNES, AHORA)
    c2 = conn.execute("SELECT id FROM clase WHERE inicio = '2027-01-11T10:30'").fetchone()["id"]
    (a,) = _socios(conn, 1)
    clases.reservar(conn, c1, a, AHORA)
    with pytest.raises(DatoNoValido, match="coincide"):
        clases.reservar(conn, c2, a, AHORA)


def test_pase_de_asistencia_del_monitor(fit):
    conn, ids, salas, tipos = fit
    _, cid = _clase_lunes(conn, ids, salas, tipos, plazas=1)
    a, b = _socios(conn, 2)
    clases.reservar(conn, cid, a, AHORA)
    clases.reservar(conn, cid, b, AHORA)  # en espera
    uno, dos = ids["Profesional Uno"], ids["Profesional Dos"]
    with pytest.raises(DatoNoValido, match="15 minutos antes"):
        clases.marcar_asistencia(conn, 1, "vino", uno, "profesional", datetime(2027, 1, 11, 9, 40))
    pronto = datetime(2027, 1, 11, 9, 46)
    with pytest.raises(PermissionError):
        clases.marcar_asistencia(conn, 1, "vino", dos, "profesional", pronto)
    with pytest.raises(DatoNoValido, match="quien tiene plaza"):
        clases.marcar_asistencia(conn, 2, "vino", uno, "profesional", pronto)
    clases.marcar_asistencia(conn, 1, "vino", uno, "profesional", pronto)
    assert clases.detalle(conn, cid, pronto)["vinieron"] == 1
    clases.marcar_asistencia(conn, 1, "no_vino", ids["Recepción Demo"], "recepcion", pronto)
    clases.marcar_asistencia(conn, 1, None, uno, "profesional", pronto)
    with pytest.raises(DatoNoValido, match="día de la clase"):
        clases.marcar_asistencia(conn, 1, "vino", uno, "profesional", datetime(2027, 1, 12, 9, 0))
    with pytest.raises(sqlite3.IntegrityError):  # la base tampoco: asistencia solo con plaza
        conn.execute("UPDATE reserva_clase SET asistencia = 'vino' WHERE id = 2")


def test_anular_una_clase_anula_sus_reservas(fit):
    conn, ids, salas, tipos = fit
    _, cid = _clase_lunes(conn, ids, salas, tipos, plazas=1)
    a, b = _socios(conn, 2)
    clases.reservar(conn, cid, a, AHORA)
    clases.reservar(conn, cid, b, AHORA)
    assert clases.anular_clase(conn, cid, "Monitor de baja", ids["Admin Demo"], AHORA) == {"reservas_anuladas": 2}
    with pytest.raises(DatoNoValido, match="anulada"):
        clases.reservar(conn, cid, a, AHORA)
    with pytest.raises(sqlite3.IntegrityError, match="anulada"):
        conn.execute("INSERT INTO reserva_clase (clase_id, cliente_id, estado, origen, creada)"
                     " VALUES (?, ?, 'espera', 'centro', 'x')", (cid, a))


def test_acceso_del_socio_codigo_fijo_y_pin_nuevo_con_hash(fit):
    conn, *_ = fit
    (a,) = _socios(conn, 1)
    uno = clases.dar_acceso(conn, a)
    assert len(uno["codigo"]) == 6 and len(uno["pin"]) == 6
    fila = conn.execute("SELECT socio_codigo, socio_pin_hash FROM cliente WHERE id = ?", (a,)).fetchone()
    assert fila["socio_codigo"] == uno["codigo"] and uno["pin"] not in fila["socio_pin_hash"]
    dos = clases.dar_acceso(conn, a)
    assert dos["codigo"] == uno["codigo"]
    with pytest.raises(NoEncontrado):
        clases.dar_acceso(conn, 9999)


# --- API: equipo y página de los socios ---


@pytest.fixture
def http(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T08:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fit", hoy=LUNES)
    cliente = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}

    def entrar(nombre):
        r = cliente.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        return {"Authorization": "Bearer " + r.json()["token"]}

    yield conn, cliente, ids, entrar
    conn.close()


def _socio(cliente, codigo, pin):
    r = cliente.post("/api/socio/sesion", json={"codigo": codigo, "pin": pin})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_api_horario_solo_direccion_y_clases_para_todo_el_equipo(http):
    conn, cliente, ids, entrar = http
    admin, rec, uno = entrar("Admin Demo"), entrar("Recepción Demo"), entrar("Profesional Uno")
    t = cliente.get("/api/clases-horario", headers=rec).json()
    yoga = next(x["id"] for x in t["tipos"] if x["nombre"] == "Yoga")
    sala = conn.execute("SELECT id FROM sala ORDER BY id").fetchone()["id"]
    cuerpo = {"tipo_id": yoga, "dia_semana": 0, "hora": "10:00", "sala_id": sala, "persona_id": ids["Profesional Uno"]}
    assert cliente.post("/api/clases-horario", json=cuerpo, headers=rec).status_code == 403
    assert cliente.post("/api/clases-horario", json=cuerpo, headers=admin).status_code == 201
    semana = cliente.get("/api/clases?desde=2027-01-13", headers=uno).json()
    assert semana["desde"] == "2027-01-11" and len(semana["clases"]) == 1
    assert cliente.get("/api/clases?mias=true", headers=entrar("Profesional Dos")).json()["clases"] == []
    hoy = cliente.get("/api/hoy?dia=2027-01-11", headers=rec).json()
    assert [c["tipo"] for c in hoy["clases"]] == ["Yoga"] and hoy["subidas_sin_avisar"] == []


def test_api_otro_sector_no_tiene_clases(monkeypatch):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fisio", hoy=LUNES)
    cliente = TestClient(app_mod.crear_app(conn))
    p = conn.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = cliente.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    assert cliente.get("/api/clases", headers={"Authorization": "Bearer " + tok}).status_code == 403
    assert cliente.post("/api/socio/sesion", json={"codigo": "123456", "pin": "135790"}).status_code == 403
    assert cliente.get("/api/hoy", headers={"Authorization": "Bearer " + tok}).json()["clases"] is None


def test_socio_solo_ve_y_toca_lo_suyo(http):
    conn, cliente, ids, entrar = http
    rec = entrar("Recepción Demo")
    sala = conn.execute("SELECT id FROM sala ORDER BY id").fetchone()["id"]
    tipo = conn.execute("SELECT id FROM clase_tipo WHERE nombre = 'Pilates máquina'").fetchone()["id"]
    clases.crear_horario(conn, tipo, 1, "18:00", sala, ids["Profesional Uno"], LUNES, plazas=1, momento=AHORA)
    a, b = crear_cliente(conn, "Ana", "Inventada"), crear_cliente(conn, "Beto", "Inventado")
    acc_a = cliente.post(f"/api/clientes/{a}/acceso-socio", headers=rec).json()
    acc_b = cliente.post(f"/api/clientes/{b}/acceso-socio", headers=rec).json()
    sa, sb = _socio(cliente, acc_a["codigo"], acc_a["pin"]), _socio(cliente, acc_b["codigo"], acc_b["pin"])
    # El token de socio no abre nada del equipo.
    assert cliente.get("/api/clientes", headers=sa).status_code == 401
    assert cliente.get("/api/clases", headers=sa).status_code == 401
    vista = cliente.get("/api/socio/clases", headers=sa).json()
    assert vista["socio"] == "Ana" and len(vista["clases"]) == 2  # dos martes dentro de los 14 días
    cid = vista["clases"][0]["id"]
    assert cliente.post("/api/socio/reservas", json={"clase_id": cid}, headers=sa).json()["estado"] == "reservada"
    r = cliente.post("/api/socio/reservas", json={"clase_id": cid}, headers=sb).json()
    assert r["estado"] == "espera" and r["posicion"] == 1
    vista_b = cliente.get("/api/socio/clases", headers=sb).json()["clases"][0]
    assert vista_b["libres"] == 0 and vista_b["mia"]["estado"] == "espera" and "Ana" not in str(vista_b)
    # Beto no puede anular la reserva de Ana (ni con su id) ni colar otro cliente en el cuerpo.
    reserva_ana = conn.execute("SELECT id FROM reserva_clase WHERE cliente_id = ?", (a,)).fetchone()["id"]
    assert cliente.post(f"/api/socio/reservas/{reserva_ana}/anular", headers=sb).status_code == 404
    assert cliente.post("/api/socio/reservas", json={"clase_id": cid, "cliente_id": a}, headers=sb).status_code == 422
    # Ana anula: Beto sube solo; a Ana no se le dice quién.
    r = cliente.post(f"/api/socio/reservas/{reserva_ana}/anular", headers=sa).json()
    assert r == {"ok": True, "subieron": 1}
    assert cliente.get("/api/socio/clases", headers=sb).json()["clases"][0]["mia"]["estado"] == "reservada"
    # Recepción ve que Beto subió y tiene su WhatsApp escrito.
    det = cliente.get(f"/api/clases/{cid}", headers=rec).json()
    assert det["reservas"][0]["cliente_id"] == b and "plaza" in det["reservas"][0]["whatsapp"]
    # Quitar el acceso cierra la sesión del socio.
    cliente.post(f"/api/clientes/{b}/acceso-socio/quitar", headers=rec)
    assert cliente.get("/api/socio/clases", headers=sb).status_code == 401


def test_socio_pin_mal_se_bloquea(http):
    conn, cliente, _, entrar = http
    a = crear_cliente(conn, "Ana", "Inventada")
    acc = cliente.post(f"/api/clientes/{a}/acceso-socio", headers=entrar("Recepción Demo")).json()
    malo = "000000" if acc["pin"] != "000000" else "111111"
    for _ in range(5):
        assert cliente.post("/api/socio/sesion", json={"codigo": acc["codigo"], "pin": malo}).status_code == 401
    assert cliente.post("/api/socio/sesion", json={"codigo": acc["codigo"], "pin": acc["pin"]}).status_code == 429


def test_monitor_pasa_lista_solo_en_sus_clases(http, monkeypatch):
    conn, cliente, ids, entrar = http
    sala = conn.execute("SELECT id FROM sala ORDER BY id").fetchone()["id"]
    tipo = conn.execute("SELECT id FROM clase_tipo WHERE nombre = 'Yoga'").fetchone()["id"]
    clases.crear_horario(conn, tipo, 0, "10:00", sala, ids["Profesional Uno"], LUNES, momento=AHORA)
    clases.semana(conn, LUNES, AHORA)
    cid = conn.execute("SELECT id FROM clase").fetchone()["id"]
    clases.reservar(conn, cid, crear_cliente(conn, "Ana", "Inventada"), AHORA)
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T09:50")
    uno, dos = entrar("Profesional Uno"), entrar("Profesional Dos")
    assert cliente.get(f"/api/clases/{cid}", headers=uno).json()["puede_pasar_lista"] is True
    assert cliente.get(f"/api/clases/{cid}", headers=dos).json()["puede_pasar_lista"] is False
    assert cliente.post("/api/reservas-clase/1/asistencia", json={"asistencia": "vino"}, headers=dos).status_code == 403
    assert cliente.post("/api/reservas-clase/1/asistencia", json={"asistencia": "vino"}, headers=uno).status_code == 200
    # El monitor no anula reservas ni clases: eso es de recepción o dirección.
    assert cliente.post(f"/api/clases/{cid}/anular", json={"motivo": "x"}, headers=uno).status_code == 403


def test_pagina_de_socios_se_sirve():
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fit", hoy=LUNES)
    r = TestClient(app_mod.crear_app(conn)).get("/socios")
    assert r.status_code == 200 and "socios.js" in r.text
