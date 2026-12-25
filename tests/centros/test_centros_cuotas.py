"""Fit II (F2, FT3): tarifas, cuotas mensuales con factura (serie C), mandatos SEPA y remesa pain.008.001.02.
Todo inventado: los IBAN son de una entidad que no existe (9999) y nada se manda a ningún banco."""

import xml.etree.ElementTree as ET
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import cuotas, db, demo, facturacion
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

HOY = date(2027, 1, 11)
AHORA = datetime(2027, 1, 11, 9, 0)
NS = {"p": cuotas.NS}
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


def _iban(n: int) -> str:
    return cuotas.iban_con_control("ES", f"99990001{n:012d}")


@pytest.fixture
def fit():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "fit", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 1")
    admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]
    yield conn, admin
    conn.close()


def _acreedor(conn):
    cuotas.guardar_acreedor(conn, cuotas.identificador_acreedor("B00000000"), _iban(999))


def _socio_con_cuota(conn, admin, n, tarifa, firma="2027-01-02", desde="2027-01-01"):
    cl = crear_cliente(conn, f"Socio{n}", "Inventado")
    cuotas.crear_mandato(conn, cl, f"Socio{n} Inventado", _iban(n), firma, admin, HOY)
    cuotas.alta_cuota(conn, cl, tarifa, desde, admin, HOY)
    return cl


def test_iban_y_identificador_de_acreedor():
    # Ejemplo público del identificador de acreedor del Bundesbank: el cálculo cuadra.
    assert cuotas.identificador_acreedor("09999999999", "DE", "ZZZ") == "DE98ZZZ09999999999"
    assert cuotas.identificador_valido("DE98ZZZ09999999999")
    assert not cuotas.identificador_valido("DE97ZZZ09999999999")
    i = _iban(1)
    assert cuotas.iban_valido(i) and cuotas.iban_valido(cuotas.iban_agrupado(i))
    malo = i[:-1] + str((int(i[-1]) + 1) % 10)
    assert not cuotas.iban_valido(malo)
    assert not cuotas.iban_valido(i[:-1])  # España: 24 caracteres
    with pytest.raises(DatoNoValido, match="IBAN"):
        cuotas.valida_iban(malo)
    assert cuotas.iban_oculto(i).endswith(i[-4:]) and i[4:20] not in cuotas.iban_oculto(i)
    assert cuotas.texto_sepa("Núñez & Cía · Ibáñez", 70) == "Nunez Cia Ibanez"


def test_cuota_pide_mandato_y_genera_recibo_con_factura_serie_c(fit):
    conn, admin = fit
    t = cuotas.crear_tarifa(conn, "Ilimitada", 4900)
    cl = crear_cliente(conn, "Sin", "Mandato")
    with pytest.raises(DatoNoValido, match="mandato"):
        cuotas.alta_cuota(conn, cl, t, "2027-01-01", admin, HOY)
    with pytest.raises(DatoNoValido, match="posterior a hoy"):
        cuotas.crear_mandato(conn, cl, "Sin Mandato", _iban(5), "2027-02-01", admin, HOY)
    ref = cuotas.crear_mandato(conn, cl, "Sin Mandato", _iban(5), "2027-01-05", admin, HOY)["referencia"]
    assert ref == f"FIT{cl:06d}-01"
    with pytest.raises(DatoNoValido, match="ya tiene un mandato"):
        cuotas.crear_mandato(conn, cl, "Sin Mandato", _iban(6), "2027-01-05", admin, HOY)
    cuotas.alta_cuota(conn, cl, t, "2027-01-01", admin, HOY)
    # Subir la tarifa no cambia lo que paga quien ya está dado de alta.
    cuotas.cambiar_tarifa(conn, t, importe_cent=5500)
    r = cuotas.generar_mes(conn, "2027-01", admin, HOY)
    assert r["creados"] == 1 and r["total_cent"] == 4900 and r["facturas"] == ["C2027-00001"]
    f = conn.execute("SELECT * FROM factura WHERE codigo = 'C2027-00001'").fetchone()
    assert f["tipo"] == "simplificada" and f["cliente_id"] == cl and f["total_cent"] == 4900
    assert f["base_cent"] + f["cuota_cent"] == 4900
    linea = conn.execute("SELECT descripcion FROM linea_factura WHERE factura_id = ?", (f["id"],)).fetchone()[0]
    assert linea == "Cuota Ilimitada · enero de 2027"
    # Generar otra vez no repite nada; la caja sigue numerando sus tickets en la serie T.
    assert cuotas.generar_mes(conn, "2027-01", admin, HOY)["creados"] == 0
    assert facturacion._serie(conn, None, "simplificada") == "T"
    with pytest.raises(DatoNoValido, match="mes que viene"):
        cuotas.generar_mes(conn, "2027-03", admin, HOY)


def test_baja_y_mandato_revocado(fit):
    conn, admin = fit
    t = cuotas.crear_tarifa(conn, "2 días", 3500)
    a = _socio_con_cuota(conn, admin, 1, t)
    b = _socio_con_cuota(conn, admin, 2, t)
    assert cuotas.baja_cuota(conn, a, "2027-01", HOY) == {"hasta": "2027-01-31"}
    cuotas.revocar_mandato(conn, b, admin, AHORA)
    feb = cuotas.generar_mes(conn, "2027-02", admin, HOY)
    assert feb["creados"] == 0 and [x["cliente_id"] for x in feb["sin_mandato"]] == [b]
    ene = cuotas.generar_mes(conn, "2027-01", admin, HOY)
    assert ene["creados"] == 1  # a sí paga enero; b no tiene mandato
    with pytest.raises(DatoNoValido, match="ninguna cuota abierta"):
        cuotas.baja_cuota(conn, a, "2027-02", HOY)
    # Con febrero ya generado, la baja no puede ser en enero.
    c = _socio_con_cuota(conn, admin, 3, t)
    cuotas.generar_mes(conn, "2027-02", admin, HOY)
    with pytest.raises(DatoNoValido, match="más tarde"):
        cuotas.baja_cuota(conn, c, "2027-01", HOY)


def test_remesa_pain008_frst_rcur_y_anular(fit):
    conn, admin = fit
    t = cuotas.crear_tarifa(conn, "Ilimitada", 4900)
    t2 = cuotas.crear_tarifa(conn, "Mañanas", 2950)
    s1 = _socio_con_cuota(conn, admin, 1, t)
    _socio_con_cuota(conn, admin, 2, t2)
    cuotas.generar_mes(conn, "2027-01", admin, HOY)
    with pytest.raises(DatoNoValido, match="identificador de acreedor"):
        cuotas.crear_remesa(conn, "2027-01-20", admin, AHORA)
    _acreedor(conn)
    with pytest.raises(DatoNoValido, match="posterior a hoy"):
        cuotas.crear_remesa(conn, "2027-01-11", admin, AHORA)
    r = cuotas.crear_remesa(conn, "2027-01-20", admin, AHORA)
    assert r["recibos"] == 2 and r["total_cent"] == 7850 and r["nombre"] == "remesa-00001-cargo-2027-01-20.xml"
    xml, _ = cuotas.xml_de(conn, r["id"])
    raiz = ET.fromstring(xml.encode())
    assert raiz.tag == f"{{{cuotas.NS}}}Document"
    cab = raiz.find("p:CstmrDrctDbtInitn/p:GrpHdr", NS)
    assert cab.find("p:NbOfTxs", NS).text == "2" and cab.find("p:CtrlSum", NS).text == "78.50"
    pagos = raiz.findall("p:CstmrDrctDbtInitn/p:PmtInf", NS)
    assert [p.find("p:PmtTpInf/p:SeqTp", NS).text for p in pagos] == ["FRST"]
    p = pagos[0]
    # Orden de los elementos del bloque de pago, como lo pide el mensaje.
    assert [e.tag.split("}")[1] for e in p][:12] == ["PmtInfId", "PmtMtd", "NbOfTxs", "CtrlSum", "PmtTpInf",
                                                     "ReqdColltnDt", "Cdtr", "CdtrAcct", "CdtrAgt", "ChrgBr",
                                                     "CdtrSchmeId", "DrctDbtTxInf"]
    assert p.find("p:ReqdColltnDt", NS).text == "2027-01-20"
    assert p.find("p:PmtTpInf/p:LclInstrm/p:Cd", NS).text == "CORE"
    assert cuotas.identificador_valido(p.find("p:CdtrSchmeId/p:Id/p:PrvtId/p:Othr/p:Id", NS).text)
    txs = p.findall("p:DrctDbtTxInf", NS)
    assert sorted(x.find("p:InstdAmt", NS).text for x in txs) == ["29.50", "49.00"]
    for x in txs:
        assert x.find("p:InstdAmt", NS).get("Ccy") == "EUR"
        assert cuotas.iban_valido(x.find("p:DbtrAcct/p:Id/p:IBAN", NS).text)
        assert x.find("p:DrctDbtTx/p:MndtRltdInf/p:DtOfSgntr", NS).text == "2027-01-02"
        assert x.find("p:DbtrAgt/p:FinInstnId/p:Othr/p:Id", NS).text == "NOTPROVIDED"
        assert "Mananas" in x.find("p:RmtInf/p:Ustrd", NS).text or "Ilimitada" in x.find("p:RmtInf/p:Ustrd", NS).text
    # Sin recibos pendientes no hay otra remesa.
    with pytest.raises(DatoNoValido, match="No hay recibos pendientes"):
        cuotas.crear_remesa(conn, "2027-01-21", admin, AHORA)
    # Febrero: los mismos mandatos ya van como RCUR; anularla devuelve los recibos a pendientes.
    cuotas.generar_mes(conn, "2027-02", admin, HOY)
    r2 = cuotas.crear_remesa(conn, "2027-02-05", admin, AHORA)
    seq = ET.fromstring(cuotas.xml_de(conn, r2["id"])[0].encode()).findall(".//p:SeqTp", NS)
    assert [s.text for s in seq] == ["RCUR"]
    with pytest.raises(DatoNoValido, match="por qué"):
        cuotas.anular_remesa(conn, r2["id"], "no", admin, AHORA)
    assert cuotas.anular_remesa(conn, r2["id"], "Me equivoqué de fecha", admin, AHORA) == {"recibos": 2}
    with pytest.raises(DatoNoValido, match="anulada"):
        cuotas.xml_de(conn, r2["id"])
    assert cuotas.resumen_mes(conn, "2027-02", HOY)["totales"]["pendientes"] == 2
    # La de enero ya se cargó: no se anula.
    with pytest.raises(DatoNoValido, match="ya ha llegado"):
        cuotas.anular_remesa(conn, r["id"], "Por probar", admin, datetime(2027, 1, 25, 9))
    assert cuotas.de_cliente(conn, s1)["recibos"][0]["periodo"] == "2027-02"


def test_api_cuotas_por_roles_e_iban_tapado(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fit", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 1")
    http = TestClient(app_mod.crear_app(conn))

    def entrar(nombre):
        pid = conn.execute("SELECT id FROM persona WHERE nombre = ?", (nombre,)).fetchone()["id"]
        r = http.post("/api/sesion", json={"persona_id": pid, "pin": PINES[nombre]})
        return {"Authorization": "Bearer " + r.json()["token"]}

    roles = {p["rol"]: p["nombre"] for p in demo.EQUIPO_DEMO}
    dir_, rec, mon = entrar(roles["admin"]), entrar(roles["recepcion"]), entrar(roles["profesional"])
    assert http.post("/api/tarifas", headers=rec, json={"nombre": "X", "importe_cent": 100}).status_code == 403
    t = http.post("/api/tarifas", headers=dir_, json={"nombre": "Ilimitada", "importe_cent": 4900}).json()["id"]
    assert http.put("/api/sepa/acreedor", headers=dir_, json={"identificador": "ES00000B00000000",
                                                               "iban": _iban(999)}).status_code == 400
    ident = cuotas.identificador_acreedor("B00000000")
    assert http.put("/api/sepa/acreedor", headers=dir_, json={"identificador": ident, "iban": _iban(999)}).is_success
    cl = crear_cliente(conn, "Ana", "Inventada")
    iban = _iban(7)
    r = http.post(f"/api/clientes/{cl}/mandato", headers=rec,
                  json={"titular": "Ana Inventada", "iban": cuotas.iban_agrupado(iban), "fecha_firma": "2027-01-10"})
    assert r.status_code == 201, r.text
    assert http.post(f"/api/clientes/{cl}/cuota", headers=rec, json={"tarifa_id": t, "desde": "2027-01-01"}).is_success
    ficha = http.get(f"/api/clientes/{cl}/cuota", headers=rec).json()
    assert ficha["cuota"]["importe_cent"] == 4900 and iban not in str(ficha)
    assert ficha["mandato"]["iban"][-4:] == iban[-4:]
    # El monitor no ve cuotas ni cuentas.
    assert http.get(f"/api/clientes/{cl}/cuota", headers=mon).status_code == 403
    assert http.get("/api/cuotas", headers=mon).status_code == 403
    assert http.post("/api/cuotas/generar", headers=rec, json={"periodo": "2027-01"}).json()["creados"] == 1
    res = http.get("/api/cuotas?periodo=2027-01", headers=rec).json()
    assert res["totales"]["pendientes"] == 1 and iban not in str(res)
    rem = http.post("/api/remesas", headers=rec, json={"fecha_cobro": "2027-01-20"}).json()
    d = http.get(f"/api/remesas/{rem['id']}.xml", headers=rec)
    assert d.status_code == 200 and "attachment" in d.headers["content-disposition"] and iban in d.text
    assert http.get(f"/api/remesas/{rem['id']}.xml", headers=mon).status_code == 403
    # En otro sector el módulo no existe.
    otra = db.abrir(":memory:", hilos=True)
    demo.crear_demo(otra, "peluqueria", hoy=HOY)
    http2 = TestClient(app_mod.crear_app(otra))
    pid = otra.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]
    tok = http2.post("/api/sesion", json={"persona_id": pid, "pin": PINES[roles["admin"]]}).json()["token"]
    assert http2.get("/api/cuotas", headers={"Authorization": "Bearer " + tok}).status_code == 403
    conn.close()
    otra.close()


def test_la_cuota_no_empieza_el_ultimo_dia_del_mes_pasado(fit):
    """Repaso del 26/12: con «desde» el 31/12, diciembre salía por generar y se cobraba entero por un día."""
    conn, admin = fit
    t = cuotas.crear_tarifa(conn, "Ilimitada", 4900)
    cl = crear_cliente(conn, "Fin", "De Mes")
    cuotas.crear_mandato(conn, cl, "Fin De Mes", _iban(7), "2026-12-31", admin, HOY)
    with pytest.raises(DatoNoValido, match="empieza este mes"):
        cuotas.alta_cuota(conn, cl, t, "2026-12-31", admin, HOY)
    cuotas.alta_cuota(conn, cl, t, "2027-01-01", admin, HOY)
    assert cuotas.generar_mes(conn, "2026-12", admin, HOY)["creados"] == 0


def test_la_baja_no_se_cuela_con_el_mes_mal_escrito(fit):
    """«2027-1» pasaba por anterior a «2027-02» y la cuota se cerraba con un recibo ya hecho para después."""
    conn, admin = fit
    cl = _socio_con_cuota(conn, admin, 8, cuotas.crear_tarifa(conn, "Ilimitada", 4900))
    cuotas.generar_mes(conn, "2027-02", admin, HOY)
    for mes in ("2027-01", "2027-1", "2027-1 ", "", "2027-13"):
        with pytest.raises(DatoNoValido):
            cuotas.baja_cuota(conn, cl, mes, HOY)
