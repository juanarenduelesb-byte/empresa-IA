"""Estética terminada (B4): servicios que piden consentimiento y lo avisan en la cita, agenda por cabina, notas
de cada sesión, documento firmado con nombres y fecha en español, demo de estética y venta con stock y
comisiones. Todo inventado."""

import sqlite3
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import comisiones, consentimientos, db, demo, perfiles, sesiones
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient
from pydantic import ValidationError
from test_centros_sector import FIRMA

DIA = "2027-01-11"  # lunes
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def est(tmp_path, monkeypatch):
    """Centro de estética de la demo sencilla; «ahora» es el lunes 11/01/2027 a las 12:00."""
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "estetica", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    serv = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    yield conn, http, ids, serv, entrar
    conn.close()


def nueva_cita(http, h, ids, serv, cliente, servicio, inicio, persona="Profesional Uno", sala=0):
    """Cita por la API; si el servicio necesita cabina, en la cabina `sala` (0 o 1)."""
    cat = http.get("/api/catalogo", headers=h).json()
    necesita = next(s for s in cat["servicios"] if s["nombre"] == servicio)["necesita_sala"]
    sala_id = cat["salas"][sala]["id"] if necesita else None
    r = http.post("/api/citas", headers=h, json={"cliente_id": cliente, "servicio_id": serv[servicio],
                                                 "persona_id": ids[persona], "inicio": inicio, "sala_id": sala_id})
    assert r.status_code == 201, r.text
    return r.json()["id"]


# --- Perfil y migración ---------------------------------------------------------------------------------------

def test_perfil_de_estetica_pide_consentimiento_en_sus_tratamientos():
    p = perfiles.cargar("estetica")
    pide = {s.nombre: s.consentimiento for s in p.servicios if s.consentimiento}
    assert pide == {"Sesión de fotodepilación": "Fotodepilación", "Peeling químico": "Peeling",
                    "Micropigmentación de cejas": "Micropigmentación"}
    assert all(s.precio_ejemplo for s in p.servicios)  # precios inventados, marcados
    alertas = [c.clave for c in p.campos_ficha if c.alerta_cita]
    assert alertas == ["contraindicaciones", "alergias"]
    assert "notas_sesion" in p.modulos


def test_perfil_no_admite_un_consentimiento_que_no_tiene():
    datos = perfiles.cargar("estetica").model_dump()
    datos["servicios"][0]["consentimiento"] = "Uno que no existe"
    with pytest.raises(ValidationError):
        perfiles.Perfil.model_validate(datos)


def test_migracion_11_marca_la_fotodepilacion_de_centros_ya_creados():
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    for numero, ruta in db.migraciones():
        if numero > 10:
            break
        conn.executescript(f"BEGIN;\n{ruta.read_text(encoding='utf-8')}\nPRAGMA user_version = {numero};\nCOMMIT;")
    conn.execute("INSERT INTO centro (id, nombre, sector, creado) VALUES (1, 'Centro Inventado', 'estetica', 'x')")
    for nombre in ("Sesión de fotodepilación", "Manicura"):
        conn.execute("INSERT INTO servicio (nombre, duracion_min, precio_cent) VALUES (?, 30, 1000)", (nombre,))
    assert db.migrar(conn) >= 11
    pide = dict(conn.execute("SELECT nombre, consentimiento FROM servicio").fetchall())
    assert pide == {"Sesión de fotodepilación": "Fotodepilación", "Manicura": None}


# --- La cita avisa si falta el consentimiento --------------------------------------------------------------------

def test_la_cita_avisa_si_falta_el_consentimiento_hasta_que_se_firma(est):
    conn, http, ids, serv, entrar = est
    h = entrar("Recepción Demo")
    cita = nueva_cita(http, h, ids, serv, 1, "Peeling químico", f"{DIA}T16:00")
    otra = nueva_cita(http, h, ids, serv, 2, "Manicura", f"{DIA}T16:00", persona="Profesional Dos", sala=1)

    def de_agenda():
        citas = {c["id"]: c for c in http.get(f"/api/agenda?dia={DIA}", headers=h).json()["citas"]}
        return citas[cita]["falta_consentimiento"], citas[otra]["falta_consentimiento"]

    assert de_agenda() == ("Peeling", None)
    hoy = http.get(f"/api/hoy?dia={DIA}", headers=h).json()
    assert [c["id"] for c in hoy["consentimientos_que_faltan"]] == [cita]
    ficha = http.get("/api/clientes/1", headers=h).json()
    assert next(c for c in ficha["citas"] if c["id"] == cita)["falta_consentimiento"] == "Peeling"

    r = http.post("/api/clientes/1/consentimientos", headers=h, json={
        "plantilla": "Peeling", "firma_png_base64": FIRMA, "explicacion": "Explicado en cabina (prueba)."})
    assert r.status_code == 201, r.text
    assert de_agenda() == (None, None)
    assert http.get(f"/api/hoy?dia={DIA}", headers=h).json()["consentimientos_que_faltan"] == []

    # Si el cliente lo retira, la cita vuelve a avisar.
    assert http.post(f"/api/consentimientos/{r.json()['id']}/retirar", headers=entrar("Admin Demo"),
                     json={"motivo": "Lo pide el cliente"}).status_code == 201
    assert de_agenda() == ("Peeling", None)
    x = http.get(f"/api/consentimientos/{r.json()['id']}", headers=h).json()
    assert x["retirado_por"] == "Admin Demo" and x["motivo"] == "Lo pide el cliente"


def test_consentimiento_firmado_con_nombres_y_fecha_en_espanol(est):
    conn, http, ids, _, entrar = est
    momento = datetime(2027, 1, 11, 9, 41, 7)
    cid = consentimientos.firmar(conn, 1, "Fotodepilación", FIRMA, ids["Profesional Uno"],
                                 perfiles.cargar("estetica").consentimientos, explicacion="Prueba.", momento=momento)
    x = http.get(f"/api/consentimientos/{cid}", headers=entrar("Profesional Uno")).json()
    assert x["cliente"] == "Cliente Inventado Uno" and x["persona"] == "Profesional Uno"
    assert x["firmado_en"] == "2027-01-11T09:41:07" and x["integro"] is True
    assert x["documento"].endswith("Firmado en el centro el 11/01/2027 a las 09:41:07.")
    assert x["firma"].startswith("data:image/png;base64,")


def test_la_alerta_de_contraindicaciones_sale_en_la_cita(est):
    conn, http, ids, serv, entrar = est
    h = entrar("Recepción Demo")
    ficha = {"contraindicaciones": "Tatuaje en la zona (prueba)", "alergias": "Látex", "tipo_piel": "Mixta"}
    assert http.patch("/api/clientes/3", headers=h, json={"ficha": ficha}).status_code == 200
    cita = nueva_cita(http, h, ids, serv, 3, "Limpieza facial", f"{DIA}T17:00")
    c = next(x for x in http.get(f"/api/agenda?dia={DIA}", headers=h).json()["citas"] if x["id"] == cita)
    assert c["alertas"] == ["Contraindicaciones: Tatuaje en la zona (prueba)", "Alergias: Látex"]
    assert "ficha" not in c  # la agenda no devuelve la ficha entera


# --- Agenda por cabina ------------------------------------------------------------------------------------------

def test_agenda_por_cabina_con_columna_sin_cabina(est):
    conn, http, ids, serv, entrar = est
    h = entrar("Recepción Demo")
    manicura = nueva_cita(http, h, ids, serv, 4, "Manicura", f"{DIA}T18:00")  # no necesita cabina
    ag = http.get(f"/api/agenda?dia={DIA}&por=sala", headers=h).json()
    assert ag["columnas_por"] == "sala" and ag["puede_por_sala"] is True
    nombres = [c["nombre"] for c in ag["columnas"]]
    assert nombres[:2] == ["Cabina 1", "Cabina 2"] and nombres[-1] == "Sin cabina"
    assert next(c for c in ag["citas"] if c["id"] == manicura)["sala_id"] is None
    por_persona = http.get(f"/api/agenda?dia={DIA}", headers=h).json()
    assert por_persona["columnas_por"] == "persona"
    assert http.get(f"/api/agenda?dia={DIA}&por=otra", headers=h).status_code == 400


def test_peluqueria_no_tiene_agenda_por_sala(tmp_path):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "peluqueria", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    pid = conn.execute("SELECT id FROM persona WHERE nombre = 'Recepción Demo'").fetchone()["id"]
    h = {"Authorization": "Bearer " + http.post("/api/sesion", json={"persona_id": pid, "pin": "3691"}).json()["token"]}
    r = http.get(f"/api/agenda?dia={DIA}&por=sala", headers=h)
    assert r.status_code == 400 and "por profesional" in r.json()["detalle"]
    assert http.get(f"/api/agenda?dia={DIA}", headers=h).json()["puede_por_sala"] is False


# --- Notas de sesión --------------------------------------------------------------------------------------------

def test_notas_de_sesion_solo_para_quien_atiende(est):
    conn, http, ids, serv, entrar = est
    hp, hr = entrar("Profesional Uno"), entrar("Recepción Demo")
    cita = nueva_cita(http, hr, ids, serv, 1, "Sesión de fotodepilación", f"{DIA}T09:30")
    r = http.post("/api/clientes/1/notas", headers=hp, json={
        "cita_id": cita, "zona": "Axilas", "ajustes": "Nivel 3 (prueba)", "texto": "Bien tolerada.\nSin rojez."})
    assert r.status_code == 201, r.text
    nota = r.json()["notas"][0]
    assert (nota["servicio"], nota["zona"]) == ("Sesión de fotodepilación", "Axilas")
    assert nota["persona"] == "Profesional Uno"
    assert nota["texto"] == "Bien tolerada.\nSin rojez."  # respeta los saltos de línea
    # Recepción no ve ni escribe notas (pueden llevar datos de salud).
    assert http.get("/api/clientes/1/notas", headers=hr).status_code == 403
    assert http.post("/api/clientes/1/notas", headers=hr, json={"texto": "x"}).status_code == 403
    vista = http.get("/api/clientes/1/notas", headers=entrar("Admin Demo")).json()
    assert len(vista["notas"]) == 1 and next(c for c in vista["citas"] if c["id"] == cita)["con_nota"] == 1
    assert vista["notas"][0]["momento"] == f"{DIA}T12:00:00"  # la hora del centro
    acciones = [f[0] for f in conn.execute("SELECT accion FROM acceso_ficha WHERE cliente_id = 1 ORDER BY id")]
    assert "cambiar" in acciones and acciones[-1] == "ver"


def test_notas_no_se_cambian_y_se_corrigen_con_otra(est):
    conn, http, ids, serv, entrar = est
    h = entrar("Profesional Uno")
    primera = http.post("/api/clientes/1/notas", headers=h, json={"texto": "Nivel equivocado"}).json()["id"]
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("UPDATE nota_sesion SET texto = 'otra cosa' WHERE id = ?", (primera,))
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM nota_sesion WHERE id = ?", (primera,))
    r = http.post("/api/clientes/1/notas", headers=h, json={"texto": "Nivel bueno", "corrige_id": primera})
    notas = {n["id"]: n for n in r.json()["notas"]}
    assert notas[primera]["corregida_por"] == r.json()["id"] and notas[r.json()["id"]]["corrige_id"] == primera
    # No se corrige una nota de otro cliente.
    assert http.post("/api/clientes/2/notas", headers=h, json={"texto": "x", "corrige_id": primera}).status_code == 400


def test_notas_validan_la_cita(est):
    conn, http, ids, serv, entrar = est
    hr, hp = entrar("Recepción Demo"), entrar("Profesional Uno")
    de_otro = nueva_cita(http, hr, ids, serv, 2, "Manicura", f"{DIA}T16:00")
    futura = nueva_cita(http, hr, ids, serv, 1, "Manicura", "2027-01-12T16:00")
    anulada = nueva_cita(http, hr, ids, serv, 1, "Manicura", f"{DIA}T17:00")
    http.post(f"/api/citas/{anulada}/anular", headers=hr)
    for cita, texto in ((de_otro, "otro cliente"), (futura, "todavía no ha llegado"), (anulada, "no se hizo")):
        r = http.post("/api/clientes/1/notas", headers=hp, json={"texto": "Prueba", "cita_id": cita})
        assert r.status_code == 400 and texto in r.json()["detalle"], (texto, r.text)
    for malo in ({"texto": ""}, {"texto": "a" * 2001}, {"texto": "x", "zona": "z" * 61}):
        assert http.post("/api/clientes/1/notas", headers=hp, json=malo).status_code == 422
    with pytest.raises(DatoNoValido):
        sesiones.escribir(conn, 1, ids["Profesional Uno"], "   ")


def test_notas_solo_en_sectores_con_el_modulo(tmp_path):
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "peluqueria", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    pid = conn.execute("SELECT id FROM persona WHERE nombre = 'Profesional Uno'").fetchone()["id"]
    h = {"Authorization": "Bearer " + http.post("/api/sesion", json={"persona_id": pid, "pin": "4826"}).json()["token"]}
    assert http.get("/api/clientes/1/notas", headers=h).status_code == 403


# --- Gestión: qué consentimiento pide cada servicio --------------------------------------------------------------

def test_gestion_elige_el_consentimiento_de_un_servicio(est):
    conn, http, ids, serv, entrar = est
    h = entrar("Admin Demo")
    g = http.get("/api/gestion", headers=h).json()
    assert "Micropigmentación" in g["consentimientos"]
    masaje = serv["Masaje relajante"]
    r = http.patch(f"/api/gestion/servicios/{masaje}", headers=h, json={"consentimiento": "Peeling"})
    assert r.status_code == 200
    assert conn.execute("SELECT consentimiento FROM servicio WHERE id = ?", (masaje,)).fetchone()[0] == "Peeling"
    r = http.patch(f"/api/gestion/servicios/{masaje}", headers=h, json={"consentimiento": "Inventado"})
    assert r.status_code == 400 and "no tiene el consentimiento" in r.json()["detalle"]
    assert http.patch(f"/api/gestion/servicios/{masaje}", headers=h, json={"consentimiento": ""}).status_code == 200
    assert conn.execute("SELECT consentimiento FROM servicio WHERE id = ?", (masaje,)).fetchone()[0] is None
    r = http.post("/api/gestion/servicios", headers=h, json={"nombre": "Láser de prueba", "duracion_min": 30,
                                                             "precio_cent": 5000, "consentimiento": "Fotodepilación"})
    assert r.status_code == 201
    cat = http.get("/api/catalogo", headers=h).json()
    assert next(s for s in cat["servicios"] if s["id"] == r.json()["id"])["consentimiento"] == "Fotodepilación"
    assert "Fotos antes y después" in cat["perfil"]["consentimientos"]
    assert http.patch(f"/api/gestion/servicios/{masaje}", headers=entrar("Recepción Demo"),
                      json={"consentimiento": ""}).status_code == 403


# --- Venta con stock y comisiones (ES4) y bono (ES3) ------------------------------------------------------------

def test_venta_de_producto_descuenta_stock_y_da_comision(est):
    conn, http, ids, serv, entrar = est
    h = entrar("Recepción Demo")
    prod = conn.execute("SELECT id, stock, precio_cent FROM producto WHERE nombre = ?",
                        ("Protector solar SPF 50",)).fetchone()
    conn.execute("UPDATE persona SET comision_productos_bp = 500 WHERE nombre = 'Profesional Uno'")
    bono_serv = serv["Sesión de fotodepilación"]
    r = http.post("/api/cobros", headers=h, json={
        "cliente_id": 1, "lineas": [
            {"tipo": "producto", "ref_id": prod["id"], "cantidad": 2, "persona_id": ids["Profesional Uno"]},
            {"tipo": "bono", "ref_id": bono_serv, "sesiones": 6, "precio_unit_cent": 30000}],
        "pagos": [{"forma": "tarjeta", "importe_cent": 2 * prod["precio_cent"] + 30000}], "momento": f"{DIA}T12:00"})
    assert r.status_code == 201, r.text
    assert conn.execute("SELECT stock FROM producto WHERE id = ?", (prod["id"],)).fetchone()[0] == prod["stock"] - 2
    resumen = {x["persona_id"]: x for x in comisiones.calcular(conn, DIA, DIA)}
    assert resumen[ids["Profesional Uno"]]["comision_productos_cent"] == round(2 * prod["precio_cent"] * .05)
    bonos = http.get("/api/clientes/1", headers=h).json()["bonos"]
    assert [(b["servicio"], b["sesiones_total"], b["sesiones_usadas"]) for b in bonos] == [
        ("Sesión de fotodepilación", 6, 0)]


# --- Demo de estética -------------------------------------------------------------------------------------------

def test_demo_de_estetica_trae_firmas_notas_fotos_y_un_aviso(tmp_path):
    conn = db.abrir(":memory:", hilos=True)
    ahora = datetime(2027, 1, 13, 10, 0)  # miércoles
    demo.crear_demo_completa(conn, "estetica", ahora=ahora, carpeta_archivos=tmp_path)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    assert n("SELECT COUNT(*) FROM consentimiento") > 20
    assert n("SELECT COUNT(*) FROM nota_sesion") > 50
    assert n("SELECT COUNT(*) FROM archivo_cliente WHERE tipo = 'foto_antes'") == 3
    assert n("SELECT COUNT(*) FROM archivo_cliente WHERE tipo = 'foto_despues'") >= 3
    # Cada foto tiene su autorización firmada antes de hacerla, y su archivo cuadra con la huella.
    from centros import archivos
    for f in conn.execute("SELECT id, cliente_id, momento FROM archivo_cliente"):
        firmada = conn.execute("SELECT firmado_en FROM consentimiento WHERE cliente_id = ? AND plantilla = ?",
                               (f["cliente_id"], archivos.CONSENTIMIENTO_FOTOS)).fetchone()[0]
        assert firmada < f["momento"]
        archivos.leer(conn, tmp_path, f["id"])
    # Ningún tratamiento ya hecho se quedó sin su consentimiento firmado antes.
    sin_firma = n("SELECT COUNT(*) FROM cita ci JOIN servicio se ON se.id = ci.servicio_id"
                  " WHERE ci.estado = 'hecha' AND se.consentimiento IS NOT NULL AND NOT EXISTS ("
                  " SELECT 1 FROM consentimiento co WHERE co.cliente_id = ci.cliente_id"
                  " AND co.plantilla = se.consentimiento AND co.firmado_en < ci.inicio)")
    assert sin_firma == 0
    # Y una clienta que viene hoy a un tratamiento aún no lo ha firmado: se ve el aviso.
    pendientes = n("SELECT COUNT(*) FROM cita ci JOIN servicio se ON se.id = ci.servicio_id"
                   " WHERE ci.estado = 'pendiente' AND substr(ci.inicio, 1, 10) = '2027-01-13'"
                   " AND se.consentimiento IS NOT NULL AND NOT EXISTS (SELECT 1 FROM consentimiento co"
                   " WHERE co.cliente_id = ci.cliente_id AND co.plantilla = se.consentimiento)")
    assert pendientes >= 1
    assert n("SELECT COUNT(*) FROM bono b JOIN servicio se ON se.id = b.servicio_id"
             " WHERE se.nombre = 'Sesión de fotodepilación'") >= 4
    assert n("SELECT COUNT(*) FROM cliente WHERE ficha LIKE '%contraindicaciones%'") >= 1
    for i in range(1, 4):
        assert consentimientos.verificar(conn, i)
