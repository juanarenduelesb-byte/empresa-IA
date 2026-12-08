"""Psicología II (D2): videollamada configurable por profesional en la cita y en el recordatorio (PS2), tareas
para el paciente imprimibles y por WhatsApp y bonos de sesiones (PS3), consentimientos de menores con los dos
progenitores o el motivo, y de terapia online (PS4), y la demo completa de psicología. Todo inventado."""

import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import avisos, consentimientos, db, demo, perfiles, tareas
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
MANANA = "2027-01-12"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
ENLACE = "https://videollamada.ejemplo.invalid/sala-uno"
FIRMA = demo._b64(demo.firma_demo(1))


@pytest.fixture
def psi(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "psicologia", hoy=date.fromisoformat(DIA))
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


# --- PS2: videollamada ------------------------------------------------------------------------------------------

def test_perfil_sesion_online_con_videollamada_y_consentimiento_propio():
    p = perfiles.cargar("psicologia")
    online = next(s for s in p.servicios if s.nombre == "Sesión online")
    assert online.online and not online.necesita_sala and online.consentimiento == "Terapia online"
    assert not any(s.online for s in p.servicios if s.nombre != "Sesión online")
    assert {"videollamada", "tareas"} <= set(p.modulos)
    assert {"Tratamiento psicológico de menores", "Terapia online"} <= set(p.consentimientos)
    textos = consentimientos.plantillas()
    assert textos["Tratamiento psicológico de menores"]["menores"] is True
    assert all(textos[n]["version"].startswith("borrador") for n in ("Terapia online",
                                                                    "Tratamiento psicológico de menores"))
    assert perfiles.cargar("fisio").modulos.count("videollamada") == 0  # en fisio no sale


def test_cada_profesional_pone_su_enlace_y_va_en_la_cita_online(psi):
    conn, http, ids, serv, entrar = psi
    uno, rec, adm = entrar("Profesional Uno"), entrar("Recepción Demo"), entrar("Admin Demo")
    assert http.put("/api/yo/videollamada", headers=uno, json={"enlace": "http://inseguro.ejemplo.invalid/x"}
                    ).status_code == 400  # solo https
    assert http.put("/api/yo/videollamada", headers=uno, json={"enlace": "https://sin espacios.es/x"}
                    ).status_code == 400
    r = http.put("/api/yo/videollamada", headers=uno, json={"enlace": ENLACE})
    assert r.status_code == 200 and r.json()["enlace"] == ENLACE
    assert http.get("/api/yo/videollamada", headers=uno).json()["enlace"] == ENLACE
    # Recepción no tiene sala propia; el de otra persona lo cambia dirección en Gestión.
    assert http.put("/api/yo/videollamada", headers=rec, json={"enlace": ENLACE}).status_code == 403
    assert http.put(f"/api/gestion/personas/{ids['Profesional Dos']}/videollamada", headers=rec,
                    json={"enlace": ENLACE}).status_code == 403
    r = http.put(f"/api/gestion/personas/{ids['Profesional Dos']}/videollamada", headers=adm,
                 json={"enlace": "https://videollamada.ejemplo.invalid/sala-dos"})
    assert r.status_code == 200
    assert {p["nombre"]: p["enlace_video"] for p in r.json()["equipo"]}["Profesional Dos"].endswith("sala-dos")
    assert http.put(f"/api/gestion/personas/{ids['Recepción Demo']}/videollamada", headers=adm,
                    json={"enlace": ENLACE}).status_code == 400  # sin agenda no atiende online

    sala = http.get("/api/catalogo", headers=rec).json()["salas"][0]["id"]
    online = _cita(http, rec, serv, ids["Profesional Uno"], 1, "Sesión online", f"{MANANA}T16:00")
    presencial = _cita(http, rec, serv, ids["Profesional Uno"], 2, "Sesión de seguimiento", f"{MANANA}T17:00", sala)
    citas = {c["id"]: c for c in http.get("/api/agenda", headers=rec, params={"dia": MANANA}).json()["citas"]}
    assert citas[online]["online"] and citas[online]["enlace_video"] == ENLACE
    assert not citas[presencial]["online"] and citas[presencial]["enlace_video"] is None
    ficha = http.get("/api/clientes/1", headers=rec).json()
    assert next(c for c in ficha["citas"] if c["id"] == online)["enlace_video"] == ENLACE
    # Quitar el enlace: la cita sigue siendo online, pero sin enlace (la pantalla lo avisa).
    assert http.put("/api/yo/videollamada", headers=uno, json={"enlace": ""}).json()["enlace"] is None
    citas = {c["id"]: c for c in http.get("/api/agenda", headers=rec, params={"dia": MANANA}).json()["citas"]}
    assert citas[online]["online"] and citas[online]["enlace_video"] is None


def test_el_recordatorio_de_la_sesion_online_lleva_el_enlace(psi):
    conn, http, ids, serv, entrar = psi
    rec = entrar("Recepción Demo")
    http.put("/api/yo/videollamada", headers=entrar("Profesional Uno"), json={"enlace": ENLACE})
    sala = http.get("/api/catalogo", headers=rec).json()["salas"][0]["id"]
    online = _cita(http, rec, serv, ids["Profesional Uno"], 1, "Sesión online", f"{MANANA}T16:00")
    presencial = _cita(http, rec, serv, ids["Profesional Uno"], 2, "Sesión de seguimiento", f"{MANANA}T17:00", sala)
    avisos.cambiar_config(conn, "recordatorio", activo=True)
    avisos.generar(conn, date.fromisoformat(DIA))
    textos = {f["cita_id"]: f["texto"] for f in conn.execute("SELECT cita_id, texto FROM aviso")}
    assert ENLACE in textos[online] and "videollamada" in textos[online]
    assert ENLACE not in textos[presencial] and "videollamada" not in textos[presencial]
    # Con su propio texto, el centro coloca el enlace donde quiera con {videollamada} (y no se repite al final).
    avisos.cambiar_texto(conn, "recordatorio", "Mañana a las {hora}, {nombre}. Tu sala: {videollamada}")
    assert avisos.con_videollamada("Tu sala: x", "Tu sala: {videollamada}", ENLACE) == "Tu sala: x"
    with pytest.raises(DatoNoValido):
        avisos.cambiar_texto(conn, "cumpleanos", "Feliz día {videollamada}")  # solo el recordatorio la tiene


def test_servicio_online_se_marca_en_gestion(psi):
    conn, http, ids, serv, entrar = psi
    adm = entrar("Admin Demo")
    r = http.post("/api/gestion/servicios", headers=adm, json={
        "nombre": "Orientación online", "duracion_min": 30, "precio_cent": 3000, "necesita_sala": False,
        "online": True})
    assert r.status_code == 201, r.text
    servicios = {s["nombre"]: s for s in http.get("/api/gestion", headers=adm).json()["servicios"]}
    assert servicios["Orientación online"]["online"] and servicios["Sesión online"]["online"]
    assert not servicios["Primera consulta"]["online"]
    http.patch(f"/api/gestion/servicios/{r.json()['id']}", headers=adm, json={"online": False})
    assert not conn.execute("SELECT online FROM servicio WHERE id = ?", (r.json()["id"],)).fetchone()[0]


# --- PS3: tareas y bonos ----------------------------------------------------------------------------------------

def test_tareas_desde_plantilla_impresas_y_por_whatsapp(psi):
    conn, http, ids, serv, entrar = psi
    uno, rec = entrar("Profesional Uno"), entrar("Recepción Demo")
    r = http.post("/api/tareas/plantillas", headers=uno, json={
        "titulo": "Registro de pensamientos", "instrucciones": "Apunta qué pasó, qué pensaste y qué sentiste."})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert http.post("/api/tareas/plantillas", headers=uno, json={
        "titulo": "registro de pensamientos", "instrucciones": "Otra"}).status_code == 400  # nombre repetido
    r = http.post("/api/clientes/1/tareas", headers=uno, json={"plantilla_id": pid, "para_cuando": "La próxima sesión"})
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    # Cambiar la plantilla no cambia lo entregado.
    http.patch(f"/api/tareas/plantillas/{pid}", headers=uno, json={"instrucciones": "Texto nuevo de la plantilla."})
    doc = http.get(f"/api/tareas/{tid}/documento", headers=uno).json()
    assert doc["instrucciones"] == "Apunta qué pasó, qué pensaste y qué sentiste."
    assert doc["persona"] == "Profesional Uno" and doc["centro"]["nombre"]
    assert "Apunta qué pasó" in doc["whatsapp"] and "La próxima sesión" in doc["whatsapp"]
    assert doc["whatsapp"].startswith("Hola, Cliente.")
    # Una escrita para este paciente, sin plantilla.
    r = http.post("/api/clientes/1/tareas", headers=uno, json={"titulo": "Paseo diario",
                                                              "instrucciones": "Sal 20 minutos cada tarde."})
    lista = http.get("/api/clientes/1/tareas", headers=uno).json()["tareas"]
    assert [t["titulo"] for t in lista] == ["Paseo diario", "Registro de pensamientos"]
    assert all("whatsapp" in t for t in lista)
    assert http.post("/api/clientes/1/tareas", headers=uno, json={"titulo": "Sin texto"}).status_code == 400
    # Retirada: ya no se entrega.
    http.patch(f"/api/tareas/plantillas/{pid}", headers=uno, json={"activa": False})
    assert http.post("/api/clientes/1/tareas", headers=uno, json={"plantilla_id": pid}).status_code == 400
    # Recepción no ve las tareas (son parte de la terapia).
    assert http.get("/api/clientes/1/tareas", headers=rec).status_code == 403
    assert http.get(f"/api/tareas/{tid}/documento", headers=rec).status_code == 403
    assert http.get("/api/tareas/plantillas", headers=rec).status_code == 403
    # No se cambian ni se borran.
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("UPDATE tarea_paciente SET instrucciones = 'x' WHERE id = ?", (tid,))
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM tarea_paciente WHERE id = ?", (tid,))
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM tarea_plantilla WHERE id = ?", (pid,))
    accesos = conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE cliente_id = 1").fetchone()[0]
    assert accesos >= 3  # quién ha visto y entregado tareas queda apuntado


def test_tareas_solo_en_sectores_con_el_modulo(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fisio", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    pid = conn.execute("SELECT id FROM persona WHERE nombre = 'Profesional Uno'").fetchone()[0]
    h = {"Authorization": "Bearer " + http.post("/api/sesion", json={"persona_id": pid, "pin": PINES[
        "Profesional Uno"]}).json()["token"]}
    assert http.get("/api/clientes/1/tareas", headers=h).status_code == 403
    assert http.get("/api/yo/videollamada", headers=h).status_code == 403


def test_bono_de_sesiones_de_psicologia(psi):
    conn, http, ids, serv, entrar = psi
    rec = entrar("Recepción Demo")
    r = http.post("/api/cobros", headers=rec, json={
        "cliente_id": 1, "lineas": [{"tipo": "bono", "ref_id": serv["Sesión de seguimiento"], "sesiones": 4,
                                     "precio_unit_cent": 20000}],
        "pagos": [{"forma": "tarjeta", "importe_cent": 20000}]})
    assert r.status_code == 201, r.text
    bono = conn.execute("SELECT * FROM bono WHERE cliente_id = 1").fetchone()
    assert bono["sesiones_total"] == 4 and bono["servicio_id"] == serv["Sesión de seguimiento"]


# --- PS4: consentimientos de menores y de terapia online -------------------------------------------------------

def _firmar(http, h, cliente, plantilla, **extra):
    return http.post(f"/api/clientes/{cliente}/consentimientos", headers=h, json={"plantilla": plantilla, **extra})


def _edad(conn, cliente, anos):
    conn.execute("UPDATE cliente SET fecha_nacimiento = ? WHERE id = ?",
                 (date(2027 - anos, 1, 1).isoformat(), cliente))


PADRES = [{"nombre": "Madre Inventada Prueba", "relacion": "Madre", "firma_png_base64": FIRMA},
          {"nombre": "Padre Inventado Prueba", "relacion": "Padre",
           "firma_png_base64": demo._b64(demo.firma_demo(2))}]
MENORES = "Tratamiento psicológico de menores"
EXPL = "Explicado a los dos progenitores y al menor. Texto de prueba."


def test_menor_firman_los_dos_progenitores(psi):
    conn, http, ids, serv, entrar = psi
    uno = entrar("Profesional Uno")
    _edad(conn, 1, 12)
    r = _firmar(http, uno, 1, MENORES, explicacion=EXPL, firmantes=PADRES)
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["integro"] and [f["nombre"] for f in doc["firmantes"]] == [p["nombre"] for p in PADRES]
    assert "Paciente menor de edad" in doc["documento"] and "Padre Inventado Prueba (padre)" in doc["documento"]
    huella2 = consentimientos.huella(consentimientos.leer_firma(PADRES[1]["firma_png_base64"]))
    assert f"Huella de su firma: {huella2}" in doc["documento"]  # la segunda firma queda atada al texto
    assert "Firma un solo progenitor" not in doc["documento"]
    # Cuenta como el «Tratamiento psicológico» que pide la cita.
    assert consentimientos.vigente(conn, 1, "Tratamiento psicológico")
    rec = entrar("Recepción Demo")
    sala = http.get("/api/catalogo", headers=rec).json()["salas"][0]["id"]
    cid = _cita(http, rec, serv, ids["Profesional Uno"], 1, "Sesión de seguimiento", f"{MANANA}T10:00", sala)
    cita = next(c for c in http.get("/api/agenda", headers=rec, params={"dia": MANANA}).json()["citas"]
                if c["id"] == cid)
    assert cita["falta_consentimiento"] is None
    # Si alguien toca la segunda firma, la comprobación lo detecta.
    conn.execute("DROP TRIGGER firmante_sin_cambios")
    conn.execute("UPDATE consentimiento_firmante SET firma_png = ? WHERE orden = 2",
                 (consentimientos.leer_firma(FIRMA),))
    assert not consentimientos.verificar(conn, doc["id"])


def test_menor_con_un_solo_progenitor_pide_el_motivo(psi):
    conn, http, ids, serv, entrar = psi
    uno = entrar("Profesional Uno")
    _edad(conn, 2, 10)
    r = _firmar(http, uno, 2, MENORES, explicacion=EXPL, firmantes=PADRES[:1])
    assert r.status_code == 400 and "por qué no firma el otro" in r.json()["detalle"]
    motivo = "Tiene la patria potestad en exclusiva por resolución judicial (prueba)."
    r = _firmar(http, uno, 2, MENORES, explicacion=EXPL, firmantes=PADRES[:1], motivo_un_firmante=motivo)
    assert r.status_code == 201, r.text
    assert f"Motivo por el que no firma el otro: {motivo}" in r.json()["documento"]
    assert len(r.json()["firmantes"]) == 1
    # Los dos con el mismo nombre, sin relación válida o sin nombre: no.
    mal = [{**PADRES[0]}, {**PADRES[1], "nombre": PADRES[0]["nombre"]}]
    assert _firmar(http, uno, 2, MENORES, explicacion=EXPL, firmantes=mal).status_code == 400
    assert _firmar(http, uno, 2, MENORES, explicacion=EXPL,
                   firmantes=[{**PADRES[0], "relacion": "Vecina"}], motivo_un_firmante=motivo).status_code == 400
    assert _firmar(http, uno, 2, MENORES, explicacion=EXPL).status_code == 400  # sin progenitores


def test_edad_de_la_ficha_elige_el_consentimiento(psi):
    conn, http, ids, serv, entrar = psi
    uno = entrar("Profesional Uno")
    _edad(conn, 3, 30)
    r = _firmar(http, uno, 3, MENORES, explicacion=EXPL, firmantes=PADRES)
    assert r.status_code == 400 and "mayor de edad" in r.json()["detalle"]
    _edad(conn, 4, 13)
    r = _firmar(http, uno, 4, "Tratamiento psicológico", explicacion=EXPL, firma_png_base64=FIRMA)
    assert r.status_code == 400 and MENORES in r.json()["detalle"]
    # Desde los 16 firma el propio paciente (hipótesis para el abogado) y un adulto no lleva progenitores.
    _edad(conn, 5, 16)
    assert _firmar(http, uno, 5, "Tratamiento psicológico", explicacion=EXPL, firma_png_base64=FIRMA
                   ).status_code == 201
    assert _firmar(http, uno, 3, "Tratamiento psicológico", explicacion=EXPL, firma_png_base64=FIRMA,
                   firmantes=PADRES).status_code == 400
    # Sin fecha en la ficha decide el profesional.
    conn.execute("UPDATE cliente SET fecha_nacimiento = NULL WHERE id = 3")
    assert _firmar(http, uno, 3, MENORES, explicacion=EXPL, firmantes=PADRES).status_code == 201
    assert consentimientos.edad("2014-01-12", date(2027, 1, 11)) == 12
    assert consentimientos.edad("2014-01-11", date(2027, 1, 11)) == 13
    assert consentimientos.edad(None, date(2027, 1, 11)) is None


def test_terapia_online_se_firma_y_la_pide_la_cita_online(psi):
    conn, http, ids, serv, entrar = psi
    rec, uno = entrar("Recepción Demo"), entrar("Profesional Uno")
    cid = _cita(http, rec, serv, ids["Profesional Uno"], 1, "Sesión online", f"{MANANA}T10:00")
    cita = next(c for c in http.get("/api/agenda", headers=rec, params={"dia": MANANA}).json()["citas"]
                if c["id"] == cid)
    assert cita["falta_consentimiento"] == "Terapia online"
    r = _firmar(http, uno, 1, "Terapia online", firma_png_base64=FIRMA)
    assert r.status_code == 201, r.text
    assert "112" in r.json()["documento"] and r.json()["firmantes"] == []
    cita = next(c for c in http.get("/api/agenda", headers=rec, params={"dia": MANANA}).json()["citas"]
                if c["id"] == cid)
    assert cita["falta_consentimiento"] is None


# --- Demo completa --------------------------------------------------------------------------------------------

def test_demo_completa_de_psicologia(tmp_path):
    conn = db.abrir(tmp_path / "demo.sqlite")
    ahora = datetime(2027, 1, 11, 12, 0)
    demo.crear_demo_completa(conn, "psicologia", ahora=ahora)
    # Dos menores, firmados por sus progenitores (uno con los dos, otro con uno y el motivo).
    menores = conn.execute("SELECT id FROM consentimiento WHERE plantilla = ?", (MENORES,)).fetchall()
    assert len(menores) == 2 and all(consentimientos.verificar(conn, f["id"]) for f in menores)
    firmantes = sorted(conn.execute("SELECT consentimiento_id, COUNT(*) FROM consentimiento_firmante"
                                    " GROUP BY 1").fetchall(), key=lambda f: -f[1])
    assert [f[1] for f in firmantes] == [2, 1]
    for f in conn.execute("SELECT c.fecha_nacimiento FROM consentimiento co JOIN cliente c ON c.id = co.cliente_id"
                          " WHERE co.plantilla = ?", (MENORES,)):
        assert consentimientos.edad(f[0], ahora.date()) < 16
    # Los menores no tienen terapia de pareja ni sesiones online.
    assert not conn.execute(
        "SELECT 1 FROM cita ci JOIN servicio se ON se.id = ci.servicio_id JOIN consentimiento co"
        " ON co.cliente_id = ci.cliente_id AND co.plantilla = ? WHERE se.nombre IN ('Terapia de pareja',"
        " 'Sesión online')", (MENORES,)).fetchone()
    # Terapia online firmada sin la explicación de otro sector.
    assert "cabina" not in " ".join(f[0] for f in conn.execute("SELECT documento FROM consentimiento"))
    # Enlaces: todos menos la última profesional (para ver el aviso en la cita).
    enlaces = [f[0] for f in conn.execute("SELECT enlace_video FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    assert all(enlaces[:-1]) and enlaces[-1] is None
    assert conn.execute("SELECT online FROM servicio WHERE nombre = 'Sesión online'").fetchone()[0] == 1
    # Tareas: plantillas del centro y entregadas; bonos de sesiones de seguimiento.
    assert len(tareas.plantillas(conn)) == 5
    entregadas = conn.execute("SELECT COUNT(*) FROM tarea_paciente").fetchone()[0]
    assert entregadas >= 10
    assert conn.execute("SELECT COUNT(*) FROM bono b JOIN servicio s ON s.id = b.servicio_id"
                        " WHERE s.nombre = 'Sesión de seguimiento'").fetchone()[0] >= 4
    # Las notas casan con el tipo de sesión: de una cita online, la nota habla de la videollamada.
    from centros import confidencial

    nota = conn.execute("SELECT n.id, n.persona_id FROM nota_confidencial n JOIN cita ci ON ci.id = n.cita_id"
                        " JOIN servicio se ON se.id = ci.servicio_id WHERE se.nombre = 'Sesión online' LIMIT 1"
                        ).fetchone()
    assert "ideollamada" in confidencial.una(conn, nota["id"], nota["persona_id"])["texto"]
    pareja = conn.execute("SELECT n.id, n.persona_id FROM nota_confidencial n JOIN cita ci ON ci.id = n.cita_id"
                          " JOIN servicio se ON se.id = ci.servicio_id WHERE se.nombre = 'Terapia de pareja'"
                          " LIMIT 1").fetchone()
    assert "onjunta" in confidencial.una(conn, pareja["id"], pareja["persona_id"])["texto"] or \
        "turnos" in confidencial.una(conn, pareja["id"], pareja["persona_id"])["texto"]
    # Una sesión online de mañana prepara su recordatorio con el enlace.
    avisos.generar(conn, ahora.date())
    manana = (ahora.date() + timedelta(days=1)).isoformat()
    con_enlace = conn.execute(
        "SELECT a.texto, p.enlace_video FROM aviso a JOIN cita ci ON ci.id = a.cita_id JOIN servicio se"
        " ON se.id = ci.servicio_id JOIN persona p ON p.id = ci.persona_id WHERE a.tipo = 'recordatorio'"
        " AND se.online = 1 AND p.enlace_video IS NOT NULL AND substr(ci.inicio, 1, 10) >= ?", (manana,)).fetchall()
    assert all(f["enlace_video"] in f["texto"] for f in con_enlace)
    conn.close()
