"""Nutrición II (D4): consulta online con el enlace de videollamada de cada dietista y bonos de revisiones que
también gasta la consulta online (NU3), próxima revisión con su aviso unos días antes a quien no tiene cita (NU4),
la migración que amplía los avisos sin romper nada y la demo completa de nutrición. Todo inventado."""

import sqlite3
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import avisos, bonos, caja, db, demo, perfiles, revisiones
from centros.errores import BonoNoValido, DatoNoValido
from fastapi.testclient import TestClient
from pydantic import ValidationError

DIA = "2027-01-11"  # lunes
MANANA = "2027-01-12"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
ENLACE = "https://videollamada.ejemplo.invalid/consulta-uno"


@pytest.fixture
def nut(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "nutricion", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    serv = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    yield conn, http, ids, serv, entrar
    conn.close()


def _cita(http, h, serv, persona, cliente, servicio, inicio, sala=None):
    datos = {"cliente_id": cliente, "servicio_id": serv[servicio], "persona_id": persona, "inicio": inicio}
    if sala:
        datos["sala_id"] = sala
    r = http.post("/api/citas", headers=h, json=datos)
    assert r.status_code == 201, r.text
    return r.json()["id"]


# --- NU3: consulta online y bonos de revisiones -----------------------------------------------------------------

def test_perfil_con_consulta_online_que_gasta_el_bono_de_revision():
    p = perfiles.cargar("nutricion")
    assert {"videollamada", "revisiones"} <= set(p.modulos)
    online = next(s for s in p.servicios if s.online)
    assert online.nombre == "Consulta online" and not online.necesita_sala and online.exento_iva
    assert online.gasta_bono_de == "Revisión" and online.consentimiento == "Consulta nutricional online"
    assert "revisiones" not in perfiles.cargar("peluqueria").modulos
    # Un perfil no puede decir que un servicio gasta el bono de otro que no existe (ni el suyo propio).
    datos = p.model_dump()
    datos["servicios"][0]["gasta_bono_de"] = "Servicio que no existe"
    with pytest.raises(ValidationError, match="gasta el bono"):
        perfiles.Perfil(**datos)


def test_la_consulta_online_lleva_el_enlace_en_la_cita_y_en_el_recordatorio(nut):
    conn, http, ids, serv, entrar = nut
    rec, uno = entrar("Recepción Demo"), entrar("Profesional Uno")
    assert http.put("/api/yo/videollamada", headers=uno, json={"enlace": ENLACE}).status_code == 200
    online = _cita(http, rec, serv, ids["Profesional Uno"], 1, "Consulta online", f"{MANANA}T16:00")  # sin consulta
    cita = next(c for c in http.get("/api/agenda", headers=rec, params={"dia": MANANA}).json()["citas"]
                if c["id"] == online)
    assert cita["online"] and cita["enlace_video"] == ENLACE and cita["sala_id"] is None
    avisos.cambiar_config(conn, "recordatorio", activo=True)
    avisos.generar(conn, date.fromisoformat(DIA))
    texto = conn.execute("SELECT texto FROM aviso WHERE cita_id = ?", (online,)).fetchone()["texto"]
    assert ENLACE in texto and "videollamada" in texto


def test_el_bono_de_revisiones_lo_gasta_tambien_la_consulta_online(nut):
    conn, http, ids, serv, entrar = nut
    rec = entrar("Recepción Demo")
    assert conn.execute("SELECT bono_servicio_id FROM servicio WHERE id = ?",
                        (serv["Consulta online"],)).fetchone()[0] == serv["Revisión"]
    r = http.post("/api/cobros", headers=rec, json={
        "cliente_id": 1, "lineas": [{"tipo": "bono", "ref_id": serv["Revisión"], "sesiones": 4,
                                     "precio_unit_cent": 12000}],
        "pagos": [{"forma": "tarjeta", "importe_cent": 12000}]})
    assert r.status_code == 201, r.text
    bono = conn.execute("SELECT id FROM bono WHERE cliente_id = 1").fetchone()["id"]
    assert http.get("/api/catalogo", headers=rec).json()["servicios"][0].keys() >= {"bono_servicio_id"}
    # Una consulta online y una revisión presencial gastan sesiones del mismo bono, desde la caja.
    online = _cita(http, rec, serv, ids["Profesional Uno"], 1, "Consulta online", f"{DIA}T16:00")
    r = http.post("/api/cobros", headers=rec, json={
        "cliente_id": 1, "lineas": [{"tipo": "servicio", "ref_id": serv["Consulta online"], "cita_id": online,
                                     "bono_id": bono}], "pagos": []})
    assert r.status_code == 201, r.text
    assert bonos.restantes(conn, bono) == 3
    sala = http.get("/api/catalogo", headers=rec).json()["salas"][0]["id"]
    presencial = _cita(http, rec, serv, ids["Profesional Dos"], 1, "Revisión", f"{DIA}T17:00", sala)
    r = http.post("/api/cobros", headers=rec, json={
        "cliente_id": 1, "lineas": [{"tipo": "servicio", "ref_id": serv["Revisión"], "cita_id": presencial,
                                     "bono_id": bono}], "pagos": []})
    assert r.status_code == 201, r.text
    assert bonos.restantes(conn, bono) == 2
    # Pero no la primera consulta (otro servicio que no lo gasta), ni al revés: un bono de consulta online no
    # paga una revisión.
    primera = _cita(http, rec, serv, ids["Profesional Uno"], 1, "Primera consulta", f"{MANANA}T10:00", sala)
    with pytest.raises(BonoNoValido, match="otro servicio"):
        bonos.descontar_sesion(conn, bono, primera)
    otro = bonos.crear_bono(conn, 1, serv["Consulta online"], 2, 6000, f"{DIA}T10:00")
    with pytest.raises(BonoNoValido, match="otro servicio"):
        bonos.descontar_sesion(conn, otro, cliente_id=1, servicio_id=serv["Revisión"], fecha=f"{DIA}T18:00")
    # Si el ticket se anula, la sesión vuelve al bono, como en los demás.
    ticket = conn.execute("SELECT ticket_id FROM bono_uso WHERE cita_id = ?", (online,)).fetchone()[0]
    caja.anular(conn, ticket, "Cobrado por error (prueba)", ids["Admin Demo"], f"{DIA}T19:00")
    assert bonos.restantes(conn, bono) == 3


# --- NU4: próxima revisión y su aviso ---------------------------------------------------------------------------

def test_apuntar_la_proxima_revision_por_semanas_o_fecha(nut):
    conn, http, ids, serv, entrar = nut
    rec, uno = entrar("Recepción Demo"), entrar("Profesional Uno")
    assert http.get("/api/clientes/1/revision", headers=rec).json()["revision"] is None
    r = http.post("/api/clientes/1/revision", headers=uno,
                  json={"semanas": 3, "con_persona_id": ids["Profesional Uno"]})
    assert r.status_code == 201, r.text
    rev = r.json()["revision"]
    assert rev["para_dia"] == "2027-02-01" and rev["con_persona"] == "Profesional Uno" and rev["cita"] is None
    # Recepción la ve y la cambia (es quien da la cita); vale la última y la anterior se queda guardada.
    r = http.post("/api/clientes/1/revision", headers=rec, json={"para_dia": "2027-02-03"})
    assert r.status_code == 201 and r.json()["revision"]["para_dia"] == "2027-02-03"
    assert conn.execute("SELECT COUNT(*) FROM revision WHERE cliente_id = 1").fetchone()[0] == 2
    for malo in ({"para_dia": DIA}, {"para_dia": "2027-13-01"}, {"para_dia": "2030-01-01"},
                 {"semanas": 2, "para_dia": "2027-02-03"}, {"con_persona_id": ids["Recepción Demo"], "semanas": 2}):
        assert http.post("/api/clientes/1/revision", headers=rec, json=malo).status_code == 400, malo
    assert http.post("/api/clientes/1/revision", headers=rec, json={"semanas": 0}).status_code == 422
    # Una cita después de apuntarla la cubre (y lo dice la ficha).
    sala = http.get("/api/catalogo", headers=rec).json()["salas"][0]["id"]
    cid = _cita(http, rec, serv, ids["Profesional Uno"], 1, "Revisión", "2027-02-03T10:00", sala)
    assert http.get("/api/clientes/1/revision", headers=rec).json()["revision"]["cita"]["id"] == cid
    # Quitarla es apuntar una vacía; sin revisión, quitarla otra vez no tiene sentido.
    assert http.post("/api/clientes/1/revision", headers=uno, json={}).json()["revision"] is None
    assert http.post("/api/clientes/1/revision", headers=uno, json={}).status_code == 400
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        conn.execute("DELETE FROM revision")
    with pytest.raises(sqlite3.IntegrityError, match="no se modifica"):
        conn.execute("UPDATE revision SET para_dia = '2027-03-01'")


def test_el_aviso_de_revision_sale_dias_antes_a_quien_no_tiene_cita(nut):
    conn, http, ids, serv, entrar = nut
    momento = datetime(2027, 1, 11, 11, 0)
    sin_cita = revisiones.apuntar(conn, 1, ids["Profesional Uno"], "2027-01-25", ids["Profesional Uno"],
                                  momento=momento)
    revisiones.apuntar(conn, 2, ids["Profesional Uno"], "2027-01-25", momento=momento)
    revisiones.apuntar(conn, 3, ids["Profesional Uno"], "2027-03-01", momento=momento)  # aún lejos
    sala = conn.execute("SELECT id FROM sala ORDER BY id").fetchone()["id"]
    rec = entrar("Recepción Demo")
    _cita(http, rec, serv, ids["Profesional Dos"], 2, "Revisión", "2027-01-26T10:00", sala)  # ya pidió hora
    conn.execute("UPDATE cliente SET acepta_comunicaciones = 0 WHERE id = 1")  # no es comercial: le llega igual
    assert avisos.generar(conn, date(2027, 1, 21)) == []  # apagado por defecto
    avisos.cambiar_config(conn, "revision", activo=True)
    assert conn.execute("SELECT dias FROM aviso_config WHERE tipo = 'revision'").fetchone()[0] == 3
    assert avisos.generar(conn, date(2027, 1, 21)) == []  # faltan cuatro días: todavía no
    avisos.generar(conn, date(2027, 1, 22))
    filas = conn.execute("SELECT * FROM aviso WHERE tipo = 'revision'").fetchall()
    assert [f["cliente_id"] for f in filas] == [1] and filas[0]["clave"] == f"revision:{sin_cita}"
    assert "25/01/2027" in filas[0]["texto"] and "revisión" in filas[0]["texto"]
    assert avisos.generar(conn, date(2027, 1, 23)) == []  # uno por revisión apuntada
    # El centro puede poner su texto con {profesional}; los días se cambian como en los demás.
    avisos.cambiar_texto(conn, "revision", "Hola, {nombre}: {profesional} te espera hacia el {dia}.")
    avisos.cambiar_config(conn, "revision", dias=10)
    revisiones.apuntar(conn, 4, ids["Profesional Uno"], "2027-02-01", ids["Profesional Dos"],
                       momento=datetime(2027, 1, 20, 10, 0))
    avisos.generar(conn, date(2027, 1, 23))
    texto = conn.execute("SELECT texto FROM aviso WHERE cliente_id = 4 AND tipo = 'revision'").fetchone()["texto"]
    assert texto.endswith("Profesional Dos te espera hacia el 01/02/2027.")
    with pytest.raises(DatoNoValido, match="no tiene el hueco"):
        avisos.cambiar_texto(conn, "revision", "Hola {importe}")


def test_revision_pasada_hace_mucho_y_quitada_no_avisan(nut):
    conn, http, ids, serv, entrar = nut
    revisiones.apuntar(conn, 1, ids["Profesional Uno"], "2027-01-20", momento=datetime(2027, 1, 11, 10, 0))
    revisiones.apuntar(conn, 2, ids["Profesional Uno"], "2027-01-20", momento=datetime(2027, 1, 11, 10, 0))
    revisiones.apuntar(conn, 2, ids["Profesional Uno"], None, momento=datetime(2027, 1, 12, 10, 0))  # quitada
    avisos.cambiar_config(conn, "revision", activo=True)
    assert avisos.generar(conn, date(2027, 3, 1)) == []  # pasó hace más de 30 días: dejó de venir
    avisos.generar(conn, date(2027, 1, 30))
    assert [f["cliente_id"] for f in conn.execute("SELECT cliente_id FROM aviso WHERE tipo = 'revision'")] == [1]


def test_revisiones_solo_con_el_modulo(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "peluqueria", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    pid = conn.execute("SELECT id FROM persona WHERE nombre = 'Recepción Demo'").fetchone()["id"]
    h = {"Authorization": "Bearer " + http.post("/api/sesion", json={"persona_id": pid, "pin": "3691"}).json()["token"]}
    assert http.get("/api/clientes/1/revision", headers=h).status_code == 403
    assert http.post("/api/clientes/1/revision", headers=h, json={"semanas": 2}).status_code == 403


# --- La migración que amplía los avisos --------------------------------------------------------------------------

def test_la_migracion_22_conserva_avisos_y_correos_con_sus_claves_ajenas(tmp_path):
    ruta = tmp_path / "vieja.sqlite"
    c = sqlite3.connect(ruta)
    c.execute("PRAGMA foreign_keys = ON")
    for numero, archivo in db.migraciones():
        if numero <= 21:
            c.executescript(f"BEGIN;\n{archivo.read_text(encoding='utf-8')}\nPRAGMA user_version = {numero};\nCOMMIT;")
    c.executescript("""
        INSERT INTO centro (id, nombre, sector, creado) VALUES (1, 'Nutrición Vieja (inventada)', 'nutricion',
                                                                '2027-01-04T09:00');
        INSERT INTO cliente (id, nombre, telefono, creado) VALUES (1, 'Cliente Inventada', '600000001',
                                                                   '2027-01-04T09:00');
        UPDATE aviso_config SET activo = 1, texto = 'Hola {nombre}, mañana a las {hora}.' WHERE tipo = 'recordatorio';
        INSERT INTO aviso (id, tipo, clave, cliente_id, para_dia, canal, destino, texto, generado_en)
        VALUES (1, 'recordatorio', 'x:1', 1, '2027-01-10', 'email', 'a@ejemplo.invalid', 'Hola', '2027-01-10T09:00');
        INSERT INTO correo (aviso_id, cliente_id, para, asunto, cuerpo, mensaje, modo, enviado_en)
        VALUES (1, 1, 'a@ejemplo.invalid', 'Asunto', 'Cuerpo', 'Mensaje', 'prueba', '2027-01-10T09:00');
    """)
    c.close()
    conn = db.abrir(ruta)
    assert db.version(conn) >= 22
    conf = {f["tipo"]: f for f in conn.execute("SELECT * FROM aviso_config")}
    assert conf["recordatorio"]["activo"] == 1 and conf["recordatorio"]["texto"].startswith("Hola {nombre}")
    assert conf["revision"]["activo"] == 0 and conf["revision"]["dias"] == 3
    assert conn.execute("SELECT COUNT(*) FROM correo WHERE aviso_id = 1").fetchone()[0] == 1
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1  # vuelven a estar encendidas
    with pytest.raises(sqlite3.IntegrityError):  # y siguen funcionando
        conn.execute("INSERT INTO aviso (tipo, clave, cliente_id, para_dia, canal, destino, texto, generado_en)"
                     " VALUES ('no_existe', 'y', 1, '2027-01-10', 'email', 'a', 'b', 'c')")


def test_una_migracion_que_rompe_claves_ajenas_no_se_aplica():
    conn = db.abrir(":memory:")
    antes = db.version(conn)
    conn.execute("INSERT INTO cliente (id, nombre, creado) VALUES (1, 'Cliente Inventada', '2027-01-04T09:00')")
    rota = "-- rehace-tablas\nINSERT INTO cita_nota_que_no_existe VALUES (1);"
    with pytest.raises(sqlite3.OperationalError):
        db._migrar_rehaciendo_tablas(conn, rota, antes + 1)
    rota = ("-- rehace-tablas\nCREATE TABLE hija (id INTEGER PRIMARY KEY, cliente_id INTEGER REFERENCES cliente(id));"
            "\nINSERT INTO hija VALUES (1, 999);")
    with pytest.raises(RuntimeError, match="claves ajenas rotas"):
        db._migrar_rehaciendo_tablas(conn, rota, antes + 1)
    assert db.version(conn) == antes and not conn.in_transaction
    assert conn.execute("SELECT name FROM sqlite_master WHERE name = 'hija'").fetchone() is None
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


# --- Demo completa ------------------------------------------------------------------------------------------------

def test_demo_completa_de_nutricion_con_online_bonos_y_revisiones():
    conn = db.abrir(":memory:")
    ahora = datetime(2027, 1, 13, 11, 0)
    demo.crear_demo_completa(conn, "nutricion", ahora=ahora)
    online = conn.execute("SELECT COUNT(*) FROM cita ci JOIN servicio se ON se.id = ci.servicio_id"
                          " WHERE se.online = 1 AND ci.estado = 'hecha'").fetchone()[0]
    assert online >= 5
    enlaces = [f[0] for f in conn.execute("SELECT enlace_video FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    assert all(e and e.endswith(".invalid/sala-" + str(k + 1)) for k, e in enumerate(enlaces[:-1]))
    assert enlaces[-1] is None  # la última aún no lo ha puesto: se ve el aviso en la cita
    # Online no se mide la grasa: solo el peso que dice el paciente.
    assert conn.execute("SELECT COUNT(*) FROM medicion m JOIN cita ci ON ci.id = m.cita_id JOIN servicio se"
                        " ON se.id = ci.servicio_id WHERE se.online = 1 AND m.grasa_pct IS NOT NULL"
                        " AND m.nota LIKE '%casa%'").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM bono b JOIN servicio se ON se.id = b.servicio_id"
                        " WHERE se.nombre = 'Revisión'").fetchone()[0] >= 3
    clientes = [f[0] for f in conn.execute("SELECT id FROM cliente")]
    actuales = [revisiones.actual(conn, c) for c in clientes]
    assert sum(1 for r in actuales if r and r["cita"]) >= 10 and sum(1 for r in actuales if r and not r["cita"]) >= 5
    avisos.generar(conn, ahora.date())
    assert conn.execute("SELECT COUNT(*) FROM aviso WHERE tipo = 'revision'").fetchone()[0] >= 1
