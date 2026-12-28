"""C2: lista de espera (N6), QR para entrar desde la tablet (N21) y cobro de lo hecho del plan dental (idea 4 del
informe del 04/12). Centros, clientes y pacientes inventados."""

from datetime import date, timedelta

import pytest
from centros import agenda, caja, db, demo, espera, planes, qr
from centros import app as app_mod
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido, Solape
from fastapi.testclient import TestClient

LUNES = "2027-01-11"  # el mismo lunes que conftest.py

PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


# --- Lista de espera: quién cabe en un hueco que se libera ---

def _escenario(conn, ids):
    """P1 tiene citas a las 10:00 y a las 10:30 del lunes; al anular la de las 10:00 queda libre media hora."""
    p1, p2 = ids["p"]
    corte, barba = ids["serv"]["Corte de pelo"], ids["serv"]["Arreglo de barba"]
    cita = agenda.crear_cita(conn, ids["c"][0], p1, corte, f"{LUNES}T10:00", sala_id=ids["s"][0])
    agenda.crear_cita(conn, ids["c"][1], p1, corte, f"{LUNES}T10:30", sala_id=ids["s"][0])
    gente = [crear_cliente(conn, f"Espera {i}", "Inventada", telefono=f"60000010{i}") for i in range(6)]
    adm = ids["admin"]
    ap = {}
    ap["barba_cualquiera"] = espera.apuntar(conn, gente[0], barba, adm, LUNES, momento="2027-01-01T09:00:00")
    ap["largo"] = espera.apuntar(conn, gente[1], ids["serv"]["Corte y peinado"], adm, LUNES,
                                 momento="2027-01-02T09:00:00")  # 45 min: no cabe en media hora
    ap["otra_persona"] = espera.apuntar(conn, gente[2], barba, adm, LUNES, persona_id=p2,
                                        momento="2027-01-03T09:00:00")
    ap["tarde"] = espera.apuntar(conn, gente[3], ids["serv"]["Lavado y peinado"], adm, LUNES, franja="tarde",
                                 momento="2027-01-04T09:00:00")
    ap["otro_dia"] = espera.apuntar(conn, gente[4], corte, adm, (date.fromisoformat(LUNES) + timedelta(days=1))
                                    .isoformat(), momento="2027-01-05T09:00:00")
    ap["con_p1"] = espera.apuntar(conn, gente[5], corte, adm, LUNES, hasta=LUNES, persona_id=p1, franja="manana",
                                  momento="2027-01-06T09:00:00")
    return cita, ap


def test_al_anular_propone_por_orden_de_llegada_solo_a_quien_cabe(conn, ids):
    cita, ap = _escenario(conn, ids)
    agenda.anular_cita(conn, cita)
    lista = espera.candidatos(conn, f"{LUNES}T10:00", ids["p"][0], ids["s"][0], ahora="2027-01-01T00:00")
    assert [c["id"] for c in lista] == [ap["barba_cualquiera"], ap["con_p1"]]
    assert lista[0]["inicio"] == f"{LUNES}T10:00" and lista[0]["fin"] == f"{LUNES}T10:15"
    assert lista[1]["sala_id_hueco"] == ids["s"][0]  # primero la sala que quedó libre
    assert lista[1]["franja_texto"] == "por la mañana"


def test_hueco_pasado_ocupado_o_fuera_de_horario_no_tiene_candidatos(conn, ids):
    cita, _ = _escenario(conn, ids)
    p1 = ids["p"][0]
    # Ya ha pasado: no se propone a nadie.
    agenda.anular_cita(conn, cita)
    assert espera.candidatos(conn, f"{LUNES}T10:00", p1, ahora=f"{LUNES}T11:00") == []
    # Ocupado de nuevo (otra cita en ese hueco): nadie cabe.
    agenda.crear_cita(conn, ids["c"][0], p1, ids["serv"]["Corte de pelo"], f"{LUNES}T10:00", sala_id=ids["s"][1])
    assert espera.candidatos(conn, f"{LUNES}T10:00", p1, ahora="2027-01-01T00:00") == []
    # Domingo: cerrado.
    assert espera.candidatos(conn, "2027-01-17T10:00", p1, ahora="2027-01-01T00:00") == []


def test_apuntar_valida_y_no_repite(conn, ids):
    c, serv = ids["c"][0], ids["serv"]["Corte de pelo"]
    eid = espera.apuntar(conn, c, serv, ids["admin"], LUNES, nota="  Mejor a primera hora  ")
    with pytest.raises(DatoNoValido, match="ya está en la lista"):
        espera.apuntar(conn, c, serv, ids["admin"], LUNES)
    with pytest.raises(DatoNoValido, match="anterior"):
        espera.apuntar(conn, ids["c"][1], serv, ids["admin"], LUNES, hasta="2027-01-01")
    with pytest.raises(DatoNoValido, match="Franja"):
        espera.apuntar(conn, ids["c"][1], serv, ids["admin"], LUNES, franja="noche")
    with pytest.raises(DatoNoValido, match="no tiene agenda"):
        espera.apuntar(conn, ids["c"][1], serv, ids["admin"], LUNES, persona_id=ids["admin"])
    fila = espera.lista(conn, hoy=LUNES)
    assert [f["id"] for f in fila] == [eid] and fila[0]["nota"] == "Mejor a primera hora"
    assert espera.lista(conn, hoy="2027-02-01")[0]["caducada"] is False  # sin «hasta», no caduca


def test_avisar_citar_y_quitar(conn, ids):
    cita, ap = _escenario(conn, ids)
    agenda.anular_cita(conn, cita)
    espera.marcar_avisado(conn, ap["con_p1"], momento="2027-01-10T18:00:00")
    espera.marcar_avisado(conn, ap["con_p1"], momento="2027-01-10T18:05:00")
    f = conn.execute("SELECT avisos, avisado_en FROM espera WHERE id = ?", (ap["con_p1"],)).fetchone()
    assert (f["avisos"], f["avisado_en"]) == (2, "2027-01-10T18:05:00")
    nueva = espera.citar(conn, ap["con_p1"], f"{LUNES}T10:00", ids["p"][0], ids["s"][0])
    c = conn.execute("SELECT cliente_id, servicio_id, estado, notas FROM cita WHERE id = ?", (nueva,)).fetchone()
    assert c["estado"] == "pendiente" and c["notas"] == "Desde la lista de espera"
    assert ap["con_p1"] not in [x["id"] for x in espera.lista(conn, LUNES)]
    # El hueco ya no está libre: dar otra cita ahí falla y no saca al otro de la lista (todo o nada).
    with pytest.raises(Solape):
        espera.citar(conn, ap["barba_cualquiera"], f"{LUNES}T10:00", ids["p"][0], ids["s"][0])
    assert ap["barba_cualquiera"] in [x["id"] for x in espera.lista(conn, LUNES)]
    espera.quitar(conn, ap["barba_cualquiera"])
    with pytest.raises(DatoNoValido, match="ya no está"):
        espera.marcar_avisado(conn, ap["barba_cualquiera"])


# --- Por la API ---

@pytest.fixture
def demo_http():
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "peluqueria", hoy=date.fromisoformat(LUNES))
    ids = {f["nombre"]: f["id"] for f in c.execute("SELECT id, nombre FROM persona")}

    def http_con(direccion=None):
        http = TestClient(app_mod.crear_app(c, direccion_red=direccion))

        def entrar(nombre):
            r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
            assert r.status_code == 200, r.text
            return {"Authorization": "Bearer " + r.json()["token"]}
        return http, entrar

    yield c, ids, http_con
    c.close()


@pytest.mark.usefixtures("lunes_a_las_ocho")
def test_api_anular_devuelve_a_quien_avisar_y_citar(demo_http):
    conn, ids, http_con = demo_http
    http, entrar = http_con()
    cab = entrar("Recepción Demo")
    p1 = ids["Profesional Uno"]
    corte = conn.execute("SELECT id FROM servicio WHERE nombre = 'Corte de pelo'").fetchone()["id"]
    dia = "2027-01-12"  # martes sin citas de la demo a esa hora
    r = http.post("/api/citas", json={"cliente_id": 1, "persona_id": p1, "servicio_id": corte, "sala_id": 1,
                                      "inicio": f"{dia}T12:00"}, headers=cab)
    cita = r.json()["id"]
    r = http.post("/api/espera", json={"cliente_id": 2, "servicio_id": corte, "desde": dia}, headers=cab)
    assert r.status_code == 201
    eid = r.json()["id"]
    assert http.post("/api/espera", json={"cliente_id": 2, "servicio_id": corte, "desde": dia},
                     headers=cab).status_code == 400
    r = http.post(f"/api/citas/{cita}/anular", headers=cab).json()
    assert r["hueco"]["inicio"] == f"{dia}T12:00"
    assert [x["id"] for x in r["espera"]] == [eid] and r["espera"][0]["telefono"]
    assert http.post(f"/api/espera/{eid}/avisado", headers=cab).status_code == 200
    r = http.post(f"/api/espera/{eid}/citar", json={"inicio": f"{dia}T12:00", "persona_id": p1, "sala_id": 1},
                  headers=cab)
    assert r.status_code == 201
    assert http.get("/api/espera", headers=cab).json()["espera"] == []
    # Sin sesión, nada.
    assert http.get("/api/espera").status_code == 401


def test_api_red_con_qr_solo_si_se_arranca_en_la_wifi(demo_http):
    _, _, http_con = demo_http
    http, entrar = http_con()
    r = http.get("/api/red", headers=entrar("Recepción Demo")).json()
    assert r == {"activa": False, "url": None, "qr_svg": None, "autoridad_url": None, "autoridad_qr_svg": None,
                 "autoridad_huella": None}
    http, entrar = http_con("http://192.168.1.34:8765/")
    r = http.get("/api/red", headers=entrar("Admin Demo")).json()
    assert r["activa"] and r["url"] == "http://192.168.1.34:8765/"
    assert r["qr_svg"].startswith("<svg") and "<script" not in r["qr_svg"]
    assert http.get("/api/red").status_code == 401


# --- El QR ---

# Matriz de «http://192.168.1.34:8765/» generada por `qr.matriz` el 05/12/2026 y leída bien con el lector de QR de
# OpenCV 5.0 (cv2.QRCodeDetector). Si cambia, el QR ha cambiado: hay que volver a leerlo con un lector real.
QR_REFERENCIA = [
    "1111111001111100101111111", "1000001010111100001000001", "1011101010000010101011101",
    "1011101011010111101011101", "1011101001000010001011101", "1000001001111010101000001",
    "1111111010101010101111111", "0000000011000000000000000", "1000001011110101111001110",
    "0110010000001101110011110", "1100011101101101001101011", "0100110011001001100011001",
    "0110101101001010111000001", "1110010011100111000000010", "1010101100111001010101011",
    "1010000000010010100010101", "1000111100111100111110100", "0000000010101011100010100",
    "1111111000010000101011001", "1000001000110010100010011", "1011101000011101111111100",
    "1011101001011000001101011", "1011101001000110010000101", "1000001000100001101110001",
    "1111111010110011101001001",
]


def test_qr_igual_al_comprobado_con_un_lector():
    m = qr.matriz("http://192.168.1.34:8765/")
    assert ["".join("1" if v else "0" for v in fila) for fila in m] == QR_REFERENCIA


def test_qr_se_lee_con_un_lector_real_si_hay_uno():
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    det = cv2.QRCodeDetector()
    for texto in ("http://10.0.0.7:8765/", "ñandú · 1.234,50 €", "x" * 200):
        m = qr.matriz(texto)
        n, esc = len(m), 6
        img = np.full(((n + 8) * esc, (n + 8) * esc), 255, np.uint8)
        for y, fila in enumerate(m):
            for x, v in enumerate(fila):
                if v:
                    img[(y + 4) * esc:(y + 5) * esc, (x + 4) * esc:(x + 5) * esc] = 0
        assert det.detectAndDecode(img)[0] == texto


def test_qr_tamanos_y_limite():
    assert len(qr.matriz("A")) == 21  # versión 1
    assert len(qr.matriz("x" * 213)) == 57  # versión 10, lo máximo
    with pytest.raises(ValueError, match="demasiado largo"):
        qr.matriz("x" * 214)


# --- Dental: lo hecho del plan, con su cobro ---

@pytest.fixture
def dental():
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "dental", hoy=date.today())
    yield c
    c.close()


def _plan_aceptado(conn, cliente=1, doctor=3):
    serv = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}
    pid = planes.crear(conn, cliente, doctor, "Plan inventado")
    a = planes.anadir_linea(conn, pid, serv["Empaste"], pieza=16, cara="O", precio_cent=5500)
    b = planes.anadir_linea(conn, pid, serv["Endodoncia"], pieza=36, precio_cent=18000)
    planes.presentar(conn, pid, doctor)
    planes.decidir(conn, pid, doctor)
    return pid, a, b, serv


def test_cobrar_lo_hecho_del_plan_una_sola_vez(dental):
    conn = dental
    pid, a, b, serv = _plan_aceptado(conn)
    planes.marcar_hecha(conn, a, 3)
    t = planes.tratamientos(conn, 1)
    assert t["hecho_sin_cobrar"] == [a] and t["hecho_sin_cobrar_cent"] == 5500
    ahora = date.today().isoformat() + "T12:00"
    linea = caja.Linea(tipo="servicio", ref_id=serv["Empaste"], plan_linea_id=a)
    tid = caja.cobrar(conn, ahora, 2, [linea], [caja.Pago("tarjeta", 5500)], cliente_id=1)
    lt = conn.execute("SELECT * FROM linea_ticket WHERE ticket_id = ?", (tid,)).fetchone()
    assert lt["plan_linea_id"] == a and lt["precio_unit_cent"] == 5500 and lt["persona_id"] == 3
    t = planes.tratamientos(conn, 1)
    assert t["hecho_sin_cobrar"] == [] and t["hechos"][0]["cobrado_ticket"]
    with pytest.raises(DatoNoValido, match="ya está cobrado"):
        caja.cobrar(conn, ahora, 2, [linea], [caja.Pago("tarjeta", 5500)], cliente_id=1)
    # Anular el ticket deja el tratamiento otra vez sin cobrar.
    caja.anular(conn, tid, "Error al cobrar (prueba)", 1, ahora)
    assert planes.tratamientos(conn, 1)["hecho_sin_cobrar"] == [a]


def test_cobro_del_plan_rechaza_lo_que_no_cuadra(dental):
    conn = dental
    _, a, b, serv = _plan_aceptado(conn)
    ahora = date.today().isoformat() + "T12:00"
    pago = [caja.Pago("efectivo", 5500)]
    casos = [
        ([caja.Linea(tipo="servicio", ref_id=serv["Empaste"], plan_linea_id=a)], 2, "otro paciente"),
        ([caja.Linea(tipo="servicio", ref_id=serv["Endodoncia"], plan_linea_id=a)], 1, "servicio"),
        ([caja.Linea(tipo="producto", ref_id=1, plan_linea_id=a)], 1, "como servicio"),
        ([caja.Linea(tipo="servicio", ref_id=serv["Empaste"], plan_linea_id=a)] * 2, 1, "dos veces"),
        ([caja.Linea(tipo="servicio", ref_id=serv["Empaste"], plan_linea_id=a)], None, "elige el paciente"),
    ]
    for lineas, cliente, error in casos:
        with pytest.raises(DatoNoValido, match=error):
            caja.cobrar(conn, ahora, 2, lineas, pago, cliente_id=cliente)
    assert conn.execute("SELECT COUNT(*) FROM ticket").fetchone()[0] == 0
