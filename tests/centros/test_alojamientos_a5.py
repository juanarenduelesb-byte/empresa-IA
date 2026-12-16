"""A5 (16/12/2026): pantallas de parte de viajeros, calendarios de plataformas y limpiezas, con su API.

Lo que piden las normas ya estaba en los módulos (A2 a A4) y se comprueba aquí detrás de la sesión y del rol, con su
artículo, leído en la fuente oficial el 14 y el 15/12/2026 (`servicios/oficios/alojamientos/normativa.md`):
- RD 933/2021: art. 4.2 (firman los mayores de 14), art. 4.3 (documento visto), art. 6.3 (dos plazos de 24 horas) y
  anexo I A.3 y A.4.d (datos del viajero y del pago; el número de la tarjeta no se guarda, pregunta 20.a).
- RFC 5545: §3.8.4.7 (UID: reimportar no duplica), §3.6.1 (DTEND no inclusivo) y el «Ocupado» sin datos del huésped.
- **Nada se envía a SES.Hospedajes** (su formato no se ha leído, AL1 ◐) y el enlace .ics no se lee (D-044).
- Limpieza ve sus limpiezas con la unidad, sin viajeros, teléfonos ni importes; no entra en partes ni calendarios.
Todo inventado: «Apartamentos Ejemplo», documentos DEMO… y 00000000T.
"""

import base64
from datetime import datetime
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import db, demo
from fastapi.testclient import TestClient

DIA = "2027-01-11"
AHORA = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}
WEB = Path(app_mod.__file__).parent / "web"
# PNG de 1×1 píxel (inventado), para la foto de la limpieza.
PNG = base64.b64encode(bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000100"
    "05fe02fea73581e40000000049454e44ae426082")).decode()


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "alojamientos", ahora=AHORA)
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path / "archivos"))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok, "_id": p["id"]}
    yield conn, http, {k: {"Authorization": v["Authorization"]} for k, v in cab.items()}, {k: v["_id"] for k, v in
                                                                                             cab.items()}
    conn.close()


def _reserva_de_hoy_sin_parte(conn, http, cab):
    """Una reserva nueva que llega hoy en una unidad nueva, con dos viajeros y sin parte."""
    uid = http.post("/api/unidades", headers=cab["admin"], json={"nombre": "Prueba A5", "tipo": "apartamento",
                                                                 "plazas": 4}).json()["id"]
    cid = conn.execute("SELECT id FROM cliente ORDER BY id LIMIT 1").fetchone()[0]
    r = http.post(f"/api/clientes/{cid}/reservas", headers=cab["recepcion"], json={
        "unidad_id": uid, "llegada": DIA, "salida": "2027-01-14", "viajeros": 2, "precio_cent": 30000,
        "origen": "directa", "fecha_contrato": DIA})
    assert r.status_code == 201, r.text
    return uid, r.json()["id"]


# --- Parte de viajeros (AL1 ◐, AL9, AL10 y AL13) ---------------------------------------------------------------

def test_el_parte_se_rellena_cifrado_y_la_llegada_no_se_comunica_incompleta(api):
    conn, http, cab, _ = api
    _, rid = _reserva_de_hoy_sin_parte(conn, http, cab)
    rec = cab["recepcion"]
    p = http.get(f"/api/reservas/{rid}/parte", headers=rec).json()
    assert p["profesional"] is True and p["formato_oficial"] is False
    # Anexo I A.3: cada campo con su inciso (el soporte, A.3.f, solo en el profesional).
    assert {"campo": "soporte", "texto": "Número de soporte del documento", "inciso": "A.3.f"} in p["campos"]
    assert any(f["campo"] == "viajeros" for f in p["faltan"])
    r = http.post(f"/api/reservas/{rid}/viajeros", headers=rec, json={
        "nombre": "Prueba", "apellido1": "Inventada", "documento": "00000000T", "tipo_documento": "dni",
        "fecha_nacimiento": "1980-05-05", "no_consta": ["telefono_fijo"]})
    assert r.status_code == 201, r.text
    v = r.json()["viajeros"][0]
    assert v["documento"] == "00000000T" and v["firma"] is True  # art. 4.2: mayor de 14, firma
    # El número de documento se guarda cifrado (D-042), no en claro.
    guardado = conn.execute("SELECT documento_cifrado FROM viajero WHERE id = ?", (v["id"],)).fetchone()[0]
    assert guardado and "00000000T" not in str(guardado)
    # Art. 4.3: sin «documento visto» el parte no está completo; recepción lo marca.
    assert any(f["campo"] == "documento_visto" and f["inciso"] == "art. 4.3" for f in v["faltan"])
    r = http.post(f"/api/reservas/{rid}/viajeros/{v['id']}/documento-visto", headers=rec)
    assert r.status_code == 200 and r.json()["viajeros"][0]["documento_visto"]
    # Art. 6.3 b): la llegada se apunta y, con el parte incompleto, no se da por comunicada.
    r = http.post(f"/api/reservas/{rid}/llegada", headers=rec)
    assert r.status_code == 200 and r.json()["llegada_apuntada"] is True
    llegada = next(x for x in r.json()["plazos"] if x["tipo"] == "llegada")
    r = http.post(f"/api/reservas/{rid}/comunicado", headers=rec, json={"version": llegada["version"]})
    assert r.status_code == 400 and "Complétalo" in r.json()["detalle"]
    # Art. 6.3 a): el alta sí se apunta como comunicada, con su justificante.
    plazos = http.get(f"/api/reservas/{rid}/parte", headers=rec).json()["plazos"]
    alta = next(x for x in plazos if x["tipo"] == "alta")
    r = http.post(f"/api/reservas/{rid}/comunicado", headers=rec, json={"version": alta["version"],
                                                                         "justificante": "DEMO-1"})
    assert r.status_code == 200
    assert next(x for x in r.json()["plazos"] if x["tipo"] == "alta")["estado"] == "a tiempo"
    # Ver el parte deja rastro en los accesos de la ficha del titular.
    assert conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE persona_id IS NOT NULL").fetchone()[0] > 0


def test_el_pago_nunca_guarda_el_numero_de_la_tarjeta(api):
    conn, http, cab, _ = api
    _, rid = _reserva_de_hoy_sin_parte(conn, http, cab)
    # Anexo I A.4.d pide «tipo de tarjeta y número»; hasta que lo diga el abogado (pregunta 20.a), no se guarda.
    r = http.put(f"/api/reservas/{rid}/pago", headers=cab["recepcion"], json={
        "tipo": "tarjeta", "medio": "Visa 4000 0000 0000 0002", "titular": "Prueba Inventada"})
    assert r.status_code == 400 and "no se guarda" in r.json()["detalle"]
    r = http.put(f"/api/reservas/{rid}/pago", headers=cab["recepcion"], json={
        "tipo": "tarjeta", "medio": "Visa terminada en 0002", "titular": "Prueba Inventada",
        "caducidad": "08/2029", "fecha": DIA})
    assert r.status_code == 200 and r.json()["pago"]["medio"] == "Visa terminada en 0002"
    assert "terminada en 0002" not in str(conn.execute("SELECT medio_cifrado FROM reserva_pago").fetchall())


def test_nada_se_envia_a_ses_hospedajes_y_el_resumen_lo_dice(api):
    conn, http, cab, _ = api
    rid = conn.execute("SELECT reserva_id FROM viajero ORDER BY id LIMIT 1").fetchone()[0]
    p = http.get(f"/api/reservas/{rid}/parte", headers=cab["recepcion"]).json()
    assert p["resumen"].startswith("RESUMEN PARA COPIAR A MANO EN SES.HOSPEDAJES")
    assert "No es el fichero oficial" in p["resumen"] and "Nada se ha enviado" in p["resumen"]
    r = http.post(f"/api/reservas/{rid}/enviar-parte", headers=cab["admin"])
    assert r.status_code == 400 and "apagado" in r.json()["detalle"]


def test_los_avisos_dicen_lo_que_vence_y_la_demo_no_abre_con_cien_vencidos(api):
    conn, http, cab, _ = api
    r = http.get("/api/alojamiento/avisos", headers=cab["recepcion"]).json()
    estados = [p["estado"] for p in r["comunicar"]]
    # La demo deja una estancia con la llegada vencida sin comunicar (art. 6.3 b) y nada más vencido de días atrás.
    assert any(p["tipo"] == "llegada" and p["estado"] == "vencido" for p in r["comunicar"])
    assert estados.count("vencido") <= 3 and len(r["comunicar"]) < 30
    assert r["llegadas"] and all(x["faltan"] for x in r["llegadas"])  # AL2: el parte de mañana, incompleto
    assert r["solapes"] and r["solapes"][0]["unidad"] == "Bajo A"  # el .ics de Booking de la demo


def test_limpieza_no_entra_en_partes_calendarios_ni_avisos(api):
    conn, http, cab, _ = api
    limp = cab["profesional"]
    rid = conn.execute("SELECT reserva_id FROM viajero ORDER BY id LIMIT 1").fetchone()[0]
    vid = conn.execute("SELECT id FROM viajero WHERE reserva_id = ? LIMIT 1", (rid,)).fetchone()[0]
    uid = conn.execute("SELECT id FROM unidad ORDER BY id LIMIT 1").fetchone()[0]
    cal = conn.execute("SELECT id FROM calendario_externo LIMIT 1").fetchone()[0]
    blo = conn.execute("SELECT id FROM bloqueo_externo LIMIT 1").fetchone()[0]
    for metodo, ruta, cuerpo in [
            ("GET", f"/api/reservas/{rid}/parte", None), ("POST", f"/api/reservas/{rid}/viajeros", {"nombre": "x"}),
            ("PATCH", f"/api/reservas/{rid}/viajeros/{vid}", {"nombre": "x"}),
            ("POST", f"/api/reservas/{rid}/viajeros/{vid}/documento-visto", None),
            ("PUT", f"/api/reservas/{rid}/pago", {"tipo": "efectivo"}), ("POST", f"/api/reservas/{rid}/llegada", None),
            ("GET", "/api/alojamiento/avisos", None), ("GET", f"/api/unidades/{uid}/calendarios", None),
            ("GET", f"/api/unidades/{uid}/calendario.ics", None),
            ("POST", f"/api/calendarios/{cal}/vista-previa", {"contenido_base64": "QQ=="}),
            ("POST", f"/api/bloqueos/{blo}/no-es-problema", {"motivo": "x"})]:
        r = http.request(metodo, ruta, headers=limp, json=cuerpo)
        assert r.status_code == 403, (ruta, r.status_code)


# --- Calendarios de plataformas (AL3 y AL14) --------------------------------------------------------------------

def _ics(uid_evento: str, desde: str, hasta: str) -> str:
    texto = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Plataforma inventada//Prueba//ES\r\nBEGIN:VEVENT\r\n"
             f"UID:{uid_evento}\r\nDTSTAMP:20270101T000000Z\r\nDTSTART;VALUE=DATE:{desde}\r\n"
             f"DTEND;VALUE=DATE:{hasta}\r\nSUMMARY:Reserved\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
    return base64.b64encode(texto.encode()).decode()


def test_importar_un_ics_con_vista_previa_sin_duplicar_y_completar_el_bloqueo(api):
    conn, http, cab, _ = api
    uid, _ = _reserva_de_hoy_sin_parte(conn, http, cab)
    # El dueño añade el calendario de Airbnb; recepción no (lo configura el dueño).
    assert http.post(f"/api/unidades/{uid}/calendarios", headers=cab["recepcion"],
                     json={"origen": "airbnb"}).status_code == 403
    r = http.post(f"/api/unidades/{uid}/calendarios", headers=cab["admin"],
                  json={"origen": "airbnb", "enlace": "webcal://ejemplo.invalid/cal.ics"})
    assert r.status_code == 201, r.text
    cal = r.json()["calendarios"][0]
    assert cal["enlace"] == "https://ejemplo.invalid/cal.ics" and cal["enlace_encendido"] is False
    # Leer el enlace está apagado hasta D-044: responde con el porqué.
    r = http.post(f"/api/calendarios/{cal['id']}/actualizar", headers=cab["recepcion"])
    assert r.status_code == 400 and "D-044" in r.json()["detalle"]
    archivo = {"contenido_base64": _ics("prueba-a5@plataforma.invalid", "20270120", "20270123"),
               "archivo": "airbnb.ics"}
    previa = http.post(f"/api/calendarios/{cal['id']}/vista-previa", headers=cab["recepcion"], json=archivo).json()
    assert previa["nuevos"] == 1
    assert conn.execute("SELECT COUNT(*) FROM bloqueo_externo WHERE calendario_id = ?", (cal["id"],)).fetchone()[0] == 0
    r = http.post(f"/api/calendarios/{cal['id']}/importar", headers=cab["recepcion"], json=archivo)
    assert r.status_code == 200 and r.json()["resultado"]["nuevos"] == 1
    # RFC 5545, §3.8.4.7: por el UID, importar otra vez el mismo archivo no duplica.
    r = http.post(f"/api/calendarios/{cal['id']}/importar", headers=cab["recepcion"], json=archivo)
    assert r.json()["resultado"]["nuevos"] == 0 and r.json()["resultado"]["iguales"] == 1
    bloqueo = next(b for b in r.json()["bloqueos"] if b["calendario_id"] == cal["id"])
    assert bloqueo["noches"] == 3  # §3.6.1: del 20 al 23 son tres noches (DTEND no inclusivo)
    cid = conn.execute("SELECT id FROM cliente ORDER BY id DESC LIMIT 1").fetchone()[0]
    r = http.post(f"/api/bloqueos/{bloqueo['id']}/completar", headers=cab["recepcion"], json={
        "cliente_id": cid, "viajeros": 2, "precio_cent": 45000, "referencia_origen": "DEMO-A5"})
    assert r.status_code == 201, r.text
    res = http.get(f"/api/reservas/{r.json()['reserva_id']}", headers=cab["recepcion"]).json()
    assert (res["llegada"], res["salida"], res["origen"]) == ("2027-01-20", "2027-01-23", "airbnb")


def test_el_calendario_exportado_dice_ocupado_sin_datos_del_huesped(api):
    conn, http, cab, _ = api
    bajo = conn.execute("SELECT id FROM unidad WHERE nombre = 'Bajo A'").fetchone()[0]
    r = http.get(f"/api/unidades/{bajo}/calendario.ics", headers=cab["recepcion"])
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/calendar")
    assert 'filename="bajo-a-' in r.headers["content-disposition"]
    texto = r.text
    assert texto.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n") and "SUMMARY:Ocupado" in texto
    nombres = [f[0] for f in conn.execute("SELECT nombre FROM cliente")]
    assert not any(n in texto for n in nombres)
    # Para Booking.com se quita lo que vino de Booking.com (no se le devuelven sus noches).
    todo = texto.count("BEGIN:VEVENT")
    para = http.get(f"/api/unidades/{bajo}/calendario.ics?para=booking", headers=cab["recepcion"]).text
    assert para.count("BEGIN:VEVENT") < todo and "bloqueo-" not in para


# --- Limpiezas (AL4, AL15) y reseñas (AL5) ----------------------------------------------------------------------

def test_limpieza_hace_la_suya_en_el_movil_sin_ver_viajeros_ni_importes(api):
    conn, http, cab, ids = api
    limp = cab["profesional"]
    mias = http.get("/api/limpiezas", headers=limp).json()["mias"]
    assert mias
    for li in mias:
        assert not {"reserva_id", "reserva", "anulada_motivo"} & set(li)
        assert li["persona_id"] in (None, ids["profesional"])
    texto = str(mias)
    for n in (f[0] for f in conn.execute("SELECT nombre FROM cliente")):
        assert n not in texto
    lid = next(li["id"] for li in mias if li["estado"] == "pendiente" and li["dia"] == DIA)
    if not next(li for li in mias if li["id"] == lid)["persona_id"]:
        assert http.post(f"/api/limpiezas/{lid}/quedarme", headers=limp).status_code == 200
    r = http.post(f"/api/limpiezas/{lid}/empezar", headers=limp)
    assert r.status_code == 200 and r.json()["estado"] == "limpiando"
    punto = r.json()["puntos"][0]["id"]
    assert http.post(f"/api/limpiezas/{lid}/puntos/{punto}", headers=limp, json={"hecho": True}).json()["hechos"] == 1
    r = http.post(f"/api/limpiezas/{lid}/fotos", headers=limp, json={"contenido_base64": PNG})
    assert r.status_code == 201 and r.json()["fotos"]
    foto = r.json()["fotos"][0]["id"]
    assert http.get(f"/api/limpiezas/fotos/{foto}", headers=limp).headers["content-type"] == "image/png"
    # Con puntos sin marcar, no se termina sin decir por qué.
    assert http.post(f"/api/limpiezas/{lid}/terminar", headers=limp, json={}).status_code == 400
    r = http.post(f"/api/limpiezas/{lid}/terminar", headers=limp,
                  json={"sin_hacer_motivo": "Prueba", "incidencia": "Bombilla fundida (inventado)"})
    assert r.status_code == 200 and r.json()["estado"] == "hecha"
    # Limpieza no ve la lista de todas ni asigna.
    assert "limpiezas" not in http.get("/api/limpiezas", headers=limp).json()
    assert http.post(f"/api/limpiezas/{lid}/asignar", headers=limp, json={"persona_id": None}).status_code == 400


def test_el_dueno_y_recepcion_ven_todas_asignan_y_marcan_resenas_a_mano(api):
    conn, http, cab, ids = api
    r = http.get("/api/limpiezas", headers=cab["recepcion"]).json()
    assert r["limpiezas"] and len(r["unidades"]) == 6 and r["equipo"]
    assert {u["estado"] for u in r["unidades"]} <= {"lista", "ocupada", "sucia", "limpiando"}
    libre = next(li for li in r["limpiezas"] if li["estado"] == "pendiente")
    quien = r["equipo"][0]["id"]
    x = http.post(f"/api/limpiezas/{libre['id']}/asignar", headers=cab["recepcion"], json={"persona_id": quien})
    assert x.status_code == 200 and x.json()["persona_id"] == quien
    # La lista de comprobación la cambia el dueño, no recepción.
    assert http.put("/api/limpiezas-plantilla", headers=cab["recepcion"], json={"puntos": ["A"]}).status_code == 400
    puntos = ["Ventilar", "Cambiar sábanas"]
    r2 = http.put("/api/limpiezas-plantilla", headers=cab["admin"], json={"puntos": puntos})
    assert r2.json()["plantilla"] == puntos
    # AL5: preparadas, no salen solas; recepción las marca.
    assert r["resenas"] and r["config_resena"]["activa"] is True
    x = http.post(f"/api/resenas-estancia/{r['resenas'][0]['id']}", headers=cab["recepcion"],
                  json={"estado": "hecha_a_mano"})
    assert x.status_code == 200 and len(x.json()["resenas"]) == len(r["resenas"]) - 1


def test_la_pantalla_tiene_parte_calendarios_y_limpiezas():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert 'data-vista="limpiezas" hidden' in html
    assert "limpiezas: pintaLimpiezas" in js and "Mis limpiezas" in js
    for f in ("function dialogoParte(", "function pintaCalendariosAloj(", "function dialogoVistaPreviaIcs(",
              "function dialogoLimpieza(", "function bloqueAvisosAlojamiento("):
        assert f in js
    # Las normas se citan donde se enseñan, y lo que no se hace se dice.
    for cita in ("art. 4.2", "art. 4.3", "art. 6.3", "A.4.d", "§3.6.1", "§3.8.4.7", "D-044", "SES.Hospedajes"):
        assert cita in js, cita
    assert "Enviar a Interior (apagado)" in js
    # AL10: lo que vence sale también en «Hoy» para recepción y el dueño (Limpieza no lo ve).
    assert 'tieneModulo("reservas") && esGestion() ? bloqueAvisosAlojamiento(' in js
    # Alojamientos en el menú de la demo (opción 10).
    command = (WEB.parents[4] / "Probar programa de centros.command").read_text(encoding="utf-8")
    assert "10) Alojamientos" in command and "10) SECTOR=alojamientos" in command
