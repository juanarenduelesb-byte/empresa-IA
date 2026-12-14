"""T9 (13/12/2026): averías ocultas (TA9), garantía de cada reparación (TA13) y días de estancia (TA16).

Del Real Decreto 1457/1986 (texto consolidado del BOE, BOE-A-1986-18896, última modificación 20/06/2020, leído el
12/12/2026; copia literal en `servicios/oficios/taller/normativa.md`) se usan:
- art. 14.6: «Las averías o defectos ocultos que eventualmente puedan aparecer durante la reparación del vehículo
  deberán ser puestos en conocimiento del usuario en el plazo máximo de cuarenta y ocho horas, con expresión de su
  importe, y solamente previa conformidad expresa del mismo podrá realizarse la reparación».
- art. 14.5: solo se trabaja con la conformidad firmada o la renuncia (para que una avería oculta aparezca hace falta
  que la reparación haya empezado).

Los arts. 15 (estancia) y 16 (garantía) no se pudieron leer en el BOE en T9; se leyeron en T10 (13/12/2026) y desde
entonces la garantía y la estancia no bajan de la ley. Dos pruebas de aquí decían que «el programa no trae ningún
plazo»: ahora dicen lo contrario (sin plazo del taller vale el de la ley) y las pruebas con artículo están en
`test_taller_t10.py`. Lo demás se prueba igual: usa el plazo que escribe el taller, copia la garantía al entregar y
propone la estancia sin cobrarla nunca. Taller, clientes y matrículas inventados.
"""

import base64
import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import (
    db,
    demo,
    facturacion,
    garantia_taller,
    mecanico_taller,
    ocultas_taller,
    orden_taller,
    perfiles,
    presupuesto_taller,
    recepcion,
    vehiculos,
)
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = base64.b64encode(demo.firma_demo(1)).decode()
FIRMA_CLIENTE = base64.b64encode(demo.firma_demo(2)).decode()
DOMICILIO = "Calle Ficticia 1, 28000 Ciudad Demo"


@pytest.fixture
def taller():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "taller", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    return conn


def _persona(conn, rol="recepcion", n=0):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchall()[n][0]


def _h(horas):
    return MOMENTO + timedelta(hours=horas)


def _vehiculo(conn, matricula="0000AEI", cliente=1):
    datos = {"matricula": matricula, "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 98000}
    return vehiculos.crear(conn, cliente, datos, _persona(conn), momento=MOMENTO - timedelta(days=200))


def _orden(conn, vid, km=99000, momento=None, aceptar=True):
    """Orden con un trabajo de mano de obra; el cliente lo acepta y el coche queda en el taller."""
    momento = momento or MOMENTO - timedelta(hours=2)
    oid = recepcion.abrir(conn, vid, _persona(conn), perfiles.cargar("taller"), km, combustible=2,
                          motivo="Pierde agua", momento=momento)
    mano = presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), descripcion="Cambiar la bomba de agua",
                                             mano_obra_decimas=20, momento=momento + timedelta(minutes=5))
    pid = presupuesto_taller.presentar(conn, oid, _persona(conn), FIRMA, entrega_dias_habiles=2,
                                       cliente_domicilio=DOMICILIO, momento=momento + timedelta(minutes=10))
    if aceptar:
        presupuesto_taller.aceptar(conn, pid, _persona(conn), FIRMA_CLIENTE, "Cliente Inventado",
                                   momento=momento + timedelta(minutes=20))
    return oid, mano, pid


def _estado(conn, oid):
    return conn.execute("SELECT estado FROM orden WHERE id = ?", (oid,)).fetchone()[0]


def _entregar(conn, oid, momento):
    orden_taller.cambiar_estado(conn, oid, "listo", _persona(conn), momento=momento - timedelta(minutes=30))
    orden_taller.entregar(conn, oid, _persona(conn), "Cliente Inventado", FIRMA_CLIENTE, momento=momento)


# --- TA9: averías ocultas (art. 14.6) -------------------------------------------------------------------------------

def test_art_14_6_la_averia_oculta_aparece_durante_la_reparacion(taller):
    vid = _vehiculo(taller)
    oid, _, pid = _orden(taller, vid, aceptar=False)
    with pytest.raises(DatoNoValido, match="durante la reparación"):  # aún esperando aceptación: va al presupuesto
        ocultas_taller.detectar(taller, oid, _persona(taller, "profesional"), "Junta con fuga", 12000, momento=_h(0))
    presupuesto_taller.aceptar(taller, pid, _persona(taller), FIRMA_CLIENTE, "Cliente Inventado", momento=_h(-1))
    assert _estado(taller, oid) == "en_taller"
    # «con expresión de su importe»: sin importe no se apunta.
    with pytest.raises(DatoNoValido, match=r"importe.*art\. 14\.6"):
        ocultas_taller.detectar(taller, oid, _persona(taller, "profesional"), "Junta con fuga", None, momento=_h(0))
    aid = ocultas_taller.detectar(taller, oid, _persona(taller, "profesional"), "Junta de culata con fuga", 34500,
                                  mano_obra_decimas=40, momento=_h(0))
    a = ocultas_taller.ver(taller, aid, _h(0))
    assert a["estado"] == "detectada" and "345,00 €" in a["aviso_texto"] and "art. 14.6" in a["aviso_texto"]


def test_art_14_6_cuenta_atras_de_48_horas(taller):
    oid, _, _ = _orden(taller, _vehiculo(taller))
    a_tiempo = ocultas_taller.detectar(taller, oid, _persona(taller), "Disco de freno rayado", 9000, momento=_h(0))
    tarde = ocultas_taller.detectar(taller, oid, _persona(taller), "Silentblock roto", 6000, momento=_h(0))
    # «en el plazo máximo de cuarenta y ocho horas»: la cuenta atrás empieza al detectarla.
    p = ocultas_taller.ver(taller, a_tiempo, _h(0))
    assert p["minutos_quedan"] == 48 * 60 and p["vence"] == _h(48).isoformat() and not p["fuera_de_plazo"]
    assert ocultas_taller.ver(taller, a_tiempo, _h(47))["minutos_quedan"] == 60
    assert [x["descripcion"] for x in ocultas_taller.pendientes(taller, _h(1))] == ["Disco de freno rayado",
                                                                                   "Silentblock roto"]
    assert ocultas_taller.avisar(taller, a_tiempo, _persona(taller), "telefono", momento=_h(3))["avisado_a_tiempo"]
    assert ocultas_taller.ver(taller, tarde, _h(49))["fuera_de_plazo"]
    # Pasadas las 48 horas se avisa igual, y queda que fue fuera de plazo: no se esconde.
    t = ocultas_taller.avisar(taller, tarde, _persona(taller), "en_persona", momento=_h(50))
    assert t["fuera_de_plazo"] and t["avisado_a_tiempo"] is False
    assert ocultas_taller.pendientes(taller, _h(51)) == []
    with pytest.raises(DatoNoValido, match="ya está apuntado"):
        ocultas_taller.avisar(taller, tarde, _persona(taller), "correo", momento=_h(52))


def test_art_14_6_solo_con_conformidad_expresa_se_repara(taller):
    oid, _, _ = _orden(taller, _vehiculo(taller))
    mecanico = _persona(taller, "profesional")
    aid = ocultas_taller.detectar(taller, oid, mecanico, "Junta de culata con fuga", 34500, mano_obra_decimas=40,
                                  momento=_h(0))
    antes = taller.execute("SELECT COUNT(*) FROM orden_trabajo WHERE orden_id = ?", (oid,)).fetchone()[0]
    with pytest.raises(DatoNoValido, match=r"Primero se avisa.*art\. 14\.6"):
        ocultas_taller.responder(taller, aid, _persona(taller), True, "Cliente Inventado", "telefono", momento=_h(1))
    ocultas_taller.avisar(taller, aid, _persona(taller), "telefono", momento=_h(1))
    # Sin respuesta, no hay trabajo que empezar: el mecánico no puede repararla.
    assert taller.execute("SELECT COUNT(*) FROM orden_trabajo WHERE orden_id = ?", (oid,)).fetchone()[0] == antes
    with pytest.raises(DatoNoValido, match="expresa"):
        ocultas_taller.responder(taller, aid, _persona(taller), True, " ", "telefono", momento=_h(2))
    a = ocultas_taller.responder(taller, aid, _persona(taller), True, "Cliente Inventado", "telefono",
                                 nota="Dice que sí por teléfono", momento=_h(2))
    assert a["estado"] == "aceptada" and a["respuesta_quien"] == "Cliente Inventado"
    t = taller.execute("SELECT * FROM orden_trabajo WHERE id = ?", (a["trabajo_id"],)).fetchone()
    assert t["estado"] == "aceptado" and t["precio_cent"] == 34500 and t["descripcion"].startswith("Avería oculta")
    # Ya es un trabajo aceptado: el mecánico lo empieza (T7).
    assert mecanico_taller.empezar(taller, a["trabajo_id"], mecanico, momento=_h(3))
    with pytest.raises(DatoNoValido, match="ya está apuntada"):
        ocultas_taller.responder(taller, aid, _persona(taller), False, "Cliente Inventado", "telefono", momento=_h(4))


def test_art_14_6_si_no_la_acepta_no_se_repara_y_queda_apuntado(taller):
    oid, _, _ = _orden(taller, _vehiculo(taller))
    aid = ocultas_taller.detectar(taller, oid, _persona(taller), "Amortiguador con pérdida", 2 * 8000, tipo="pieza",
                                  cantidad=2, momento=_h(0))
    ocultas_taller.avisar(taller, aid, _persona(taller), "en_persona", momento=_h(1))
    a = ocultas_taller.responder(taller, aid, _persona(taller), False, "Cliente Inventado", "en_persona",
                                 firma_base64=FIRMA_CLIENTE, momento=_h(1))
    assert a["estado"] == "rechazada" and a["trabajo_id"] is None and a["con_firma"]
    assert not taller.execute("SELECT 1 FROM orden_trabajo WHERE descripcion LIKE 'Avería oculta%'").fetchone()
    v = orden_taller.ver(taller, oid, _h(2))
    assert [x["estado_texto"] for x in v["ocultas"]] == ["No la acepta"]


def test_art_14_6_con_una_averia_sin_respuesta_no_se_da_por_terminado(taller):
    oid, _, _ = _orden(taller, _vehiculo(taller))
    aid = ocultas_taller.detectar(taller, oid, _persona(taller), "Correa agrietada", 7000, momento=_h(0))
    with pytest.raises(DatoNoValido, match=r"art\. 14\.6"):
        orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller), momento=_h(1))
    ocultas_taller.avisar(taller, aid, _persona(taller), "telefono", momento=_h(1))
    with pytest.raises(DatoNoValido, match=r"art\. 14\.6"):
        orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller), momento=_h(2))
    ocultas_taller.responder(taller, aid, _persona(taller), False, "Cliente Inventado", "telefono", momento=_h(2))
    orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller), momento=_h(3))
    assert _estado(taller, oid) == "listo"


def test_art_14_6_lo_avisado_y_la_respuesta_no_cambian_ni_se_borran(taller):
    oid, _, _ = _orden(taller, _vehiculo(taller))
    aid = ocultas_taller.detectar(taller, oid, _persona(taller), "Correa agrietada", 7000, momento=_h(0))
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("UPDATE averia_oculta SET importe_cent = 1 WHERE id = ?", (aid,))
    with pytest.raises(sqlite3.IntegrityError):  # no se salta el aviso
        taller.execute("UPDATE averia_oculta SET estado = 'aceptada' WHERE id = ?", (aid,))
    ocultas_taller.avisar(taller, aid, _persona(taller), "telefono", momento=_h(1))
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("UPDATE averia_oculta SET avisado_en = ? WHERE id = ?", (_h(0).isoformat(), aid))
    ocultas_taller.responder(taller, aid, _persona(taller), False, "Cliente Inventado", "telefono", momento=_h(2))
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("UPDATE averia_oculta SET respuesta_quien = 'Otro' WHERE id = ?", (aid,))
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("DELETE FROM averia_oculta WHERE id = ?", (aid,))
    with pytest.raises(sqlite3.IntegrityError):  # empieza siempre como detectada
        taller.execute("INSERT INTO averia_oculta (orden_id, descripcion, importe_cent, estado, detectada_por,"
                       " detectada_en) VALUES (?, 'Otra cosa', 1, 'avisada', 1, ?)", (oid, _h(0).isoformat()))


# --- TA13: garantía (desde T10, la del taller no baja de la ley, art. 16.2) ------------------------------------------

def test_ta13_sin_plazo_del_taller_vale_el_de_la_ley(taller):
    a = garantia_taller.ajustes(taller)
    assert a["garantia_meses"] is None and a["garantia_km"] is None and a["garantia_de"] == "ley"
    oid, _, _ = _orden(taller, _vehiculo(taller))
    _entregar(taller, oid, _h(4))
    g = garantia_taller.garantia(taller, oid)  # art. 16.1: «quedarán garantizadas, al menos»
    assert g["base"] == "ley" and (g["meses"], g["km"], g["hasta_dia"]) == (3, 2000, "2027-04-11")


def test_ta13_garantia_copiada_al_entregar_y_aviso_al_volver(taller):
    garantia_taller.guardar_ajustes(taller, garantia_meses=3, garantia_km=2000)  # el plazo que escribe el taller
    vid = _vehiculo(taller)
    oid, _, _ = _orden(taller, vid, km=99000)
    _entregar(taller, oid, _h(4))
    g = garantia_taller.garantia(taller, oid)
    assert (g["desde"], g["hasta_dia"], g["km_desde"], g["hasta_km"]) == (DIA, "2027-04-11", 99000, 101000)
    # Cambiar el plazo después no cambia la garantía ya dada (ni la base deja tocarla).
    garantia_taller.guardar_ajustes(taller, garantia_meses=6)
    assert garantia_taller.garantia(taller, oid)["hasta_dia"] == "2027-04-11"
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("UPDATE orden_garantia SET hasta_dia = '2030-01-01' WHERE orden_id = ?", (oid,))
    # Vuelve dentro de plazo y de kilómetros: la orden nueva lo avisa.
    nueva, _, _ = _orden(taller, vid, km=100500, momento=datetime(2027, 3, 1, 9, 0), aceptar=False)
    avisos = garantia_taller.de_orden(taller, nueva)
    assert [x["orden_id"] for x in avisos] == [oid] and avisos[0]["km_quedan"] == 500
    assert "Cambiar la bomba de agua" in avisos[0]["trabajos"]
    # Con más kilómetros o más tarde, ya no.
    assert garantia_taller.en_garantia(taller, vid, date(2027, 3, 1), 101001) == []
    assert garantia_taller.en_garantia(taller, vid, date(2027, 4, 12), 99500) == []


def test_ta13_el_trabajo_en_garantia_va_a_cero_con_su_motivo(taller):
    garantia_taller.guardar_ajustes(taller, garantia_meses=3)
    vid = _vehiculo(taller)
    oid, _, _ = _orden(taller, vid)
    _entregar(taller, oid, _h(4))
    nueva = recepcion.abrir(taller, vid, _persona(taller), perfiles.cargar("taller"), 99800, combustible=2,
                            motivo="Vuelve a perder agua", momento=datetime(2027, 2, 1, 9, 0))
    with pytest.raises(DatoNoValido, match="motivo"):
        garantia_taller.anadir_en_garantia(taller, nueva, oid, _persona(taller), "Revisar la bomba", "")
    tid = garantia_taller.anadir_en_garantia(taller, nueva, oid, _persona(taller), "Revisar la bomba",
                                             "Gotea por la junta de la bomba cambiada", mano_obra_decimas=10,
                                             momento=datetime(2027, 2, 1, 9, 10))
    t = taller.execute("SELECT precio_cent, descripcion FROM orden_trabajo WHERE id = ?", (tid,)).fetchone()
    assert t["precio_cent"] == 0 and t["descripcion"].startswith("En garantía de OR-")
    assert garantia_taller.trabajos_en_garantia(taller, nueva)[tid]["motivo"].startswith("Gotea")
    # De otra orden sin garantía (o de otro coche) no se puede.
    otro, _, _ = _orden(taller, _vehiculo(taller, "0000AOU", 2), aceptar=False)
    with pytest.raises(DatoNoValido, match="no está en garantía"):
        garantia_taller.anadir_en_garantia(taller, otro, oid, _persona(taller), "Algo", "Por probar")
    # La base no deja apuntar en garantía un trabajo que se cobra.
    cobrado = presupuesto_taller.anadir_trabajo(taller, nueva, _persona(taller), descripcion="Lavado",
                                                precio_unit_cent=1500)
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("INSERT INTO orden_trabajo_garantia (trabajo_id, de_orden_id, motivo, persona_id, creado)"
                       " VALUES (?, ?, 'Por probar', 1, '2027-02-01T10:00:00')", (cobrado, oid))


# --- TA16: estancia (desde T10, tres días hábiles de la ley, art. 15.2; se propone, nunca se cobra sola) -------------

def test_ta16_sin_plazo_del_taller_vale_el_de_la_ley_y_sin_precio_no_se_propone_importe(taller):
    oid, _, _ = _orden(taller, _vehiculo(taller))
    orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller), momento=_h(1))
    garantia_taller.avisar(taller, oid, "recoger", _persona(taller), "telefono", momento=_h(2))  # lunes 11
    e = garantia_taller.estancia(taller, oid, HOY + timedelta(days=30))
    # Tres días hábiles (art. 15.2): libre hasta el jueves 14; del 14 al 10/02 van 27 días. Sin precio, sin importe.
    assert e["dias_habiles"] == 3 and e["tramos"][0]["libre_hasta"] == "2027-01-14"
    assert e["dias"] == 27 and e["propuesta_cent"] is None and not e["con_precio"]


def test_ta16_cuenta_los_dias_que_pasan_del_plazo_y_solo_propone(taller):
    garantia_taller.guardar_ajustes(taller, estancia_dias_habiles=3, estancia_precio_dia_cent=1500)
    oid, _, _ = _orden(taller, _vehiculo(taller))
    with pytest.raises(DatoNoValido, match="Todavía no se puede recoger"):
        garantia_taller.avisar(taller, oid, "recoger", _persona(taller), "telefono", momento=_h(0))
    orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller), momento=_h(1))
    garantia_taller.avisar(taller, oid, "recoger", _persona(taller), "telefono", momento=_h(2))  # lunes 11
    # Tres días hábiles (martes, miércoles y jueves) sin contar; desde el viernes 15, cada día cuenta.
    e = garantia_taller.estancia(taller, oid, date(2027, 1, 14))
    assert e["tramos"][0]["libre_hasta"] == "2027-01-14" and e["dias"] == 0 and e["propuesta_cent"] == 0
    e = garantia_taller.estancia(taller, oid, date(2027, 1, 18))
    assert e["dias"] == 4 and e["propuesta_cent"] == 6000 and e["se_cobra_solo"] is False
    # Al recogerlo deja de contar; y nada se ha cargado solo en la orden.
    orden_taller.entregar(taller, oid, _persona(taller), "Cliente Inventado", FIRMA_CLIENTE,
                          momento=datetime(2027, 1, 16, 10, 0))
    assert garantia_taller.estancia(taller, oid, date(2027, 2, 1))["dias"] == 2
    assert not taller.execute("SELECT 1 FROM orden_trabajo WHERE orden_id = ? AND descripcion LIKE '%stancia%'",
                              (oid,)).fetchone()


def test_ta16_aviso_para_decidir_solo_con_presupuesto_presentado(taller):
    garantia_taller.guardar_ajustes(taller, estancia_dias_habiles=3, estancia_precio_dia_cent=1000)
    vid = _vehiculo(taller)
    oid, _, pid = _orden(taller, vid, aceptar=False)
    garantia_taller.avisar(taller, oid, "decidir", _persona(taller), "correo", momento=_h(0))
    presupuesto_taller.aceptar(taller, pid, _persona(taller), FIRMA_CLIENTE, "Cliente Inventado",
                               momento=datetime(2027, 1, 18, 9, 0))  # decide el lunes siguiente
    e = garantia_taller.estancia(taller, oid, date(2027, 2, 1))
    assert e["tramos"][0]["motivo"] == "decidir" and e["dias"] == 4 and e["propuesta_cent"] == 4000
    with pytest.raises(DatoNoValido, match="presupuesto presentado"):
        garantia_taller.avisar(taller, oid, "decidir", _persona(taller), "correo", momento=datetime(2027, 1, 18, 10))
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("DELETE FROM orden_aviso")


# --- La API ---------------------------------------------------------------------------------------------------------

def _http(monkeypatch, tmp_path, sector="taller", hora="09:00"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T{hora}")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return conn, http, cab


def test_api_el_mecanico_apunta_la_averia_y_recepcion_avisa_y_apunta_la_respuesta(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid, _, _ = _orden(conn, _vehiculo(conn))
    r = http.post(f"/api/ordenes/{oid}/ocultas", headers=cab["profesional"],
                  json={"descripcion": "Junta de culata con fuga", "importe_cent": 34500, "mano_obra_decimas": 40})
    assert r.status_code == 201, r.text
    oculta = r.json()["ocultas"][0]
    assert oculta["minutos_quedan"] == 48 * 60
    r = http.post(f"/api/taller/ocultas/{oculta['id']}/aviso", headers=cab["profesional"], json={"medio": "telefono"})
    assert r.status_code == 403
    r = http.post(f"/api/taller/ocultas/{oculta['id']}/aviso", headers=cab["recepcion"], json={"medio": "telefono"})
    assert r.status_code == 200 and r.json()["ocultas"][0]["avisado_a_tiempo"]
    r = http.post(f"/api/taller/ocultas/{oculta['id']}/respuesta", headers=cab["recepcion"],
                  json={"acepta": True, "quien": "Cliente Inventado", "medio": "telefono"})
    assert r.status_code == 200 and r.json()["ocultas"][0]["estado"] == "aceptada"
    # Los plazos de garantía y estancia los escribe dirección.
    r = http.put("/api/taller/ajustes", headers=cab["recepcion"], json={"garantia_meses": 3})
    assert r.status_code == 403
    r = http.put("/api/taller/ajustes", headers=cab["admin"], json={"garantia_meses": 3, "estancia_dias_habiles": 3,
                                                                     "estancia_precio_dia_cent": 1500})
    assert r.status_code == 200 and r.json()["garantia_meses"] == 3
    v = http.get(f"/api/ordenes/{oid}", headers=cab["profesional"]).json()
    assert "estancia" in v and "en_garantia" in v and v["estancia"]["se_cobra_solo"] is False


def test_api_otro_sector_no_tiene_averias_ocultas(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path, sector="fisio")
    assert http.get("/api/taller/ajustes", headers=cab["admin"]).status_code == 403


def test_la_demo_trae_averias_ocultas_garantia_y_estancia(tmp_path):
    conn = db.abrir(":memory:")
    ahora = datetime(2026, 12, 11, 10, 0)
    demo.crear_demo_completa(conn, "taller", ahora=ahora, carpeta_archivos=tmp_path)
    estados = {f[0] for f in conn.execute("SELECT estado FROM averia_oculta")}
    assert {"detectada", "aceptada", "rechazada"} <= estados
    assert conn.execute("SELECT COUNT(*) FROM orden_garantia").fetchone()[0] >= 1
    assert conn.execute("SELECT COUNT(*) FROM orden_trabajo_garantia").fetchone()[0] >= 1
    assert conn.execute("SELECT COUNT(*) FROM orden_aviso").fetchone()[0] >= 1
    for (oid,) in conn.execute("SELECT orden_id FROM orden_entrega"):
        assert orden_taller.verificar_entrega(conn, oid)


def test_la_web_tiene_averias_garantia_y_estancia():
    from pathlib import Path
    js = (Path(app_mod.__file__).parent / "web" / "app.js").read_text(encoding="utf-8")
    for trozo in ("function bloqueOcultas(", "function bloqueGarantia(", "function bloqueEstancia(",
                  "/ocultas`", "/aviso`", "/respuesta`", "/garantia`", "/avisos`", "/api/taller/ajustes",
                  "48 horas", "art. 14.6", "nunca se cobra sola"):
        assert trozo in js, trozo
