"""C3: informes (N19), gastos e impuestos orientativos (N15). Centro, clientes, proveedores e importes inventados."""

import base64
import io
import zipfile
from datetime import date, datetime

import pytest
from centros import agenda, caja, db, demo, exportar, gastos, informes
from centros import app as app_mod
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

LUNES = "2027-01-11"  # el mismo lunes que conftest.py
AHORA = datetime(2027, 1, 20, 12, 0)
PDF = demo.pdf_demo("Factura inventada de prueba")


def _precio(conn, servicio_id):
    return conn.execute("SELECT precio_cent FROM servicio WHERE id = ?", (servicio_id,)).fetchone()[0]


def _cobrar_cita(conn, ids, cliente, persona, servicio, inicio, sala=0):
    cita = agenda.crear_cita(conn, cliente, persona, servicio, inicio, sala_id=ids["s"][sala])
    precio = _precio(conn, servicio)
    caja.cobrar(conn, inicio, ids["admin"], [caja.Linea("servicio", servicio, cita_id=cita)],
                [caja.Pago("tarjeta", precio)], cliente_id=cliente)
    return cita, precio


# --- Informes ---

def test_resumen_cuenta_lo_cobrado_sin_anulados_ni_sesiones_de_bono(conn, ids):
    p1, p2 = ids["p"]
    corte, barba = ids["serv"]["Corte de pelo"], ids["serv"]["Arreglo de barba"]
    a, b = ids["c"]
    _, pc = _cobrar_cita(conn, ids, a, p1, corte, f"{LUNES}T10:00")
    _, pb = _cobrar_cita(conn, ids, b, p2, barba, f"{LUNES}T10:00", sala=1)
    # Un bono vendido (sin profesional) y una sesión gastada después: el ticket de la sesión vale 0 €.
    t_bono = caja.cobrar(conn, f"{LUNES}T12:00", ids["admin"],
                         [caja.Linea("bono", corte, precio_unit_cent=10000, sesiones=5)],
                         [caja.Pago("efectivo", 10000)], cliente_id=b)
    bono_id = conn.execute("SELECT bono_id FROM linea_ticket WHERE ticket_id = ?", (t_bono,)).fetchone()[0]
    caja.cobrar(conn, "2027-01-12T10:00", ids["admin"], [caja.Linea("servicio", corte, bono_id=bono_id, persona_id=p1)],
                [], cliente_id=b)
    # Una venta anulada no cuenta.
    t = caja.cobrar(conn, f"{LUNES}T13:00", ids["admin"], [caja.Linea("servicio", corte)], [caja.Pago("tarjeta", pc)])
    caja.anular(conn, t, "Cobrado dos veces", ids["admin"], f"{LUNES}T13:05")

    r = informes.resumen(conn, LUNES, "2027-01-17")
    assert r["total_cent"] == pc + pb + 10000
    assert r["tickets"] == 3  # el de la sesión de bono (0 €) no entra en el ticket medio
    assert r["ticket_medio_cent"] == round((pc + pb + 10000) / 3)
    por = {x["persona"]: x for x in r["profesionales"]}
    assert por["Profesional Uno"]["total_cent"] == pc and por["Profesional Uno"]["citas_hechas"] == 1
    assert por["Sin profesional"]["total_cent"] == 10000  # el bono se vendió sin persona
    serv = {x["servicio"]: x for x in r["servicios"]}
    assert serv["Corte de pelo"]["veces"] == 2 and serv["Corte de pelo"]["con_bono"] == 1
    assert serv["Corte de pelo"]["total_cent"] == pc
    assert r["bonos"] == {"vendidos": 1, "vendidos_cent": 10000, "sesiones_vendidas": 5, "sesiones_gastadas": 1,
                          "sesiones_pendientes": 4}
    assert r["serie"]["por"] == "dia" and len(r["serie"]["puntos"]) == 7
    assert r["serie"]["puntos"][0]["total_cent"] == pc + pb + 10000
    assert r["anterior"] == {"desde": "2027-01-04", "hasta": "2027-01-10", "total_cent": 0, "tickets": 0,
                             "ticket_medio_cent": 0, "clientes": 0}
    assert r["variacion_total_pct"] is None  # sin nada antes, no se inventa un porcentaje


def test_clientes_nuevos_y_recurrentes_y_variacion(conn, ids):
    p1 = ids["p"][0]
    corte = ids["serv"]["Corte de pelo"]
    a, b = ids["c"]
    _cobrar_cita(conn, ids, a, p1, corte, "2027-01-04T10:00")  # semana anterior: a viene por primera vez
    _cobrar_cita(conn, ids, a, p1, corte, f"{LUNES}T10:00")
    _cobrar_cita(conn, ids, b, p1, corte, f"{LUNES}T11:00")
    r = informes.resumen(conn, LUNES, "2027-01-17")
    assert r["clientes"]["atendidos"] == 2
    assert r["clientes"]["nuevos"] == 1 and r["clientes"]["recurrentes"] == 1
    assert r["variacion_total_pct"] == 100 and r["variacion_clientes_pct"] == 100


def test_ocupacion_sobre_el_horario_de_cada_persona(conn, ids):
    p1, p2 = ids["p"]
    corte = ids["serv"]["Corte de pelo"]
    dur = conn.execute("SELECT duracion_min FROM servicio WHERE id = ?", (corte,)).fetchone()[0]
    agenda.crear_cita(conn, ids["c"][0], p1, corte, f"{LUNES}T10:00", sala_id=ids["s"][0])
    anulada = agenda.crear_cita(conn, ids["c"][1], p1, corte, f"{LUNES}T11:00", sala_id=ids["s"][0])
    agenda.anular_cita(conn, anulada)
    r = informes.resumen(conn, LUNES, LUNES)
    abiertos = sum(int((b - a).total_seconds() // 60) for a, b in agenda.tramos_del_dia(conn, date(2027, 1, 11), p1))
    o = {x["persona"]: x for x in r["ocupacion"]}
    assert o["Profesional Uno"]["minutos_ocupados"] == dur  # la anulada no cuenta
    assert o["Profesional Uno"]["minutos_abiertos"] == abiertos
    assert o["Profesional Uno"]["ocupacion_pct"] == round(100 * dur / abiertos)
    assert o["Profesional Dos"]["minutos_ocupados"] == 0
    # Domingo cerrado: nadie tiene horas abiertas ni sale en la lista.
    assert informes.resumen(conn, "2027-01-17", "2027-01-17")["ocupacion"] == []


def test_periodo_largo_va_por_meses_y_limites(conn):
    r = informes.resumen(conn, "2027-01-01", "2027-06-30")
    assert r["serie"]["por"] == "mes" and [p["clave"] for p in r["serie"]["puntos"]][:2] == ["2027-01", "2027-02"]
    assert informes.resumen(conn, "2027-01-01", "2027-03-31")["serie"]["por"] == "dia"  # un trimestre, por días
    with pytest.raises(DatoNoValido):
        informes.resumen(conn, "2027-02-01", "2027-01-01")
    with pytest.raises(DatoNoValido):
        informes.resumen(conn, "2026-01-01", "2027-06-01")
    with pytest.raises(DatoNoValido):
        informes.informe_csv(conn, "2027-01-01", "2027-01-31", "nominas")


def test_csv_del_informe(conn, ids):
    _, pc = _cobrar_cita(conn, ids, ids["c"][0], ids["p"][0], ids["serv"]["Corte de pelo"], f"{LUNES}T10:00")
    texto = informes.informe_csv(conn, LUNES, "2027-01-12", "dias")
    filas = texto.strip().split("\r\n")
    assert filas[0] == "Día;Tickets;Facturado (IVA incluido)"
    assert filas[1] == f"11/01/2027;1;{pc // 100},{pc % 100:02d}"
    assert informes.informe_csv(conn, LUNES, LUNES, "servicios").startswith("Servicio;Veces;De ellas con bono;")


# --- Gastos ---

def test_desglose_del_total():
    assert gastos.desglosar(12100, 2100) == (10000, 2100)
    assert gastos.desglosar(100, 2100) == (83, 17)
    assert gastos.desglosar(5000, 0) == (5000, 0)
    for total in range(1, 3000, 7):
        base, cuota = gastos.desglosar(total, 1000)
        assert base + cuota == total and abs(base * 11000 - total * 10000) <= 5500


def test_apuntar_validaciones(conn, ids):
    adm = ids["admin"]
    ok = {"fecha": "2027-01-15", "categoria": "producto", "proveedor": "Proveedor Inventado SL", "total_cent": 12100,
          "tipo_iva_bp": 2100, "momento": AHORA}
    gid = gastos.apuntar(conn, adm, **ok)
    g = conn.execute("SELECT base_cent, cuota_cent, total_cent FROM gasto WHERE id = ?", (gid,)).fetchone()
    assert tuple(g) == (10000, 2100, 12100)
    for cambio, texto in (({"fecha": "2027-01-21"}, "posterior a hoy"), ({"fecha": "15/01/2027"}, "AAAA-MM-DD"),
                          ({"categoria": "caprichos"}, "Categoría"), ({"tipo_iva_bp": 1500}, "0, 4, 10 o 21"),
                          ({"total_cent": 0}, "mayor que cero"), ({"proveedor": "  "}, "proveedor"),
                          ({"forma_pago": "cheque"}, "Forma de pago")):
        with pytest.raises(DatoNoValido, match=texto):
            gastos.apuntar(conn, adm, **{**ok, **cambio})
    with pytest.raises(DatoNoValido, match="carpeta"):
        gastos.apuntar(conn, adm, **ok, adjunto_base64=base64.b64encode(PDF).decode())


def test_corregir_borrar_y_la_base_no_deja_cambiar(conn, ids, tmp_path):
    adm = ids["admin"]
    b64 = base64.b64encode(PDF).decode()
    gid = gastos.apuntar(conn, adm, "2027-01-15", "alquiler", "Inmobiliaria Ficticia SL", 145200, 2100,
                         adjunto_base64=b64, carpeta=tmp_path, momento=AHORA)
    assert gastos.adjunto(conn, tmp_path, gid) == ("application/pdf", PDF)
    nuevo = gastos.apuntar(conn, adm, "2027-01-15", "alquiler", "Inmobiliaria Ficticia SL", 150000, 2100,
                           corrige_id=gid, carpeta=tmp_path, momento=AHORA)
    viejo = conn.execute("SELECT borrado_en, motivo_borrado FROM gasto WHERE id = ?", (gid,)).fetchone()
    assert viejo["borrado_en"] and viejo["motivo_borrado"] == f"Corregido por el gasto {nuevo}"
    assert gastos.adjunto(conn, tmp_path, nuevo)[1] == PDF  # la corrección conserva la factura
    with pytest.raises(DatoNoValido, match="ya está borrado"):
        gastos.apuntar(conn, adm, "2027-01-15", "alquiler", "X", 100, 2100, corrige_id=gid, momento=AHORA)
    r = gastos.lista(conn, "2027-01-01", "2027-01-31")
    assert [g["id"] for g in r["gastos"]] == [nuevo] and r["totales"]["total_cent"] == 150000
    assert len(gastos.lista(conn, "2027-01-01", "2027-01-31", borrados=True)["gastos"]) == 2
    gastos.borrar(conn, nuevo, adm, "Apuntado dos veces")
    assert gastos.lista(conn, "2027-01-01", "2027-01-31")["totales"]["numero"] == 0
    with pytest.raises(DatoNoValido):
        gastos.borrar(conn, nuevo, adm, "Otra vez")
    with pytest.raises(NoEncontrado):
        gastos.borrar(conn, 999, adm, "No existe")
    # La base impide cambiar importes o borrar la fila, aunque se intente por fuera del programa.
    with pytest.raises(Exception, match="no se cambia"):
        conn.execute("UPDATE gasto SET total_cent = 1, base_cent = 1, cuota_cent = 0 WHERE id = ?", (nuevo,))
    with pytest.raises(Exception, match="no se borra"):
        conn.execute("DELETE FROM gasto WHERE id = ?", (gid,))
    # Si alguien cambia la factura en el disco, no se entrega.
    ruta = tmp_path / gastos.hashlib.sha256(PDF).hexdigest()[:2] / gastos.hashlib.sha256(PDF).hexdigest()
    ruta.write_bytes(PDF + b"cambio")
    with pytest.raises(DatoNoValido, match="modificado"):
        gastos.adjunto(conn, tmp_path, gid)


def test_adjunto_solo_pdf_o_foto(conn, ids, tmp_path):
    with pytest.raises(DatoNoValido, match="PDF o como foto"):
        gastos.apuntar(conn, ids["admin"], "2027-01-15", "otros", "Proveedor Inventado", 1000, 2100,
                       adjunto_base64=base64.b64encode(b"<html>no</html>").decode(), carpeta=tmp_path, momento=AHORA)


# --- Resumen trimestral orientativo ---

def test_trimestre_con_iva(conn, ids):
    _, pc = _cobrar_cita(conn, ids, ids["c"][0], ids["p"][0], ids["serv"]["Corte de pelo"], f"{LUNES}T10:00")
    gastos.apuntar(conn, ids["admin"], "2027-01-15", "producto", "Proveedor Inventado", 12100, 2100, momento=AHORA)
    gastos.apuntar(conn, ids["admin"], "2027-01-16", "seguros", "Aseguradora Inventada", 5000, 0, momento=AHORA)
    gastos.apuntar(conn, ids["admin"], "2026-12-30", "producto", "Del año pasado", 9999, 2100, momento=AHORA)
    r = gastos.resumen_trimestre(conn, 2027, 1)
    base, cuota = gastos.desglosar(pc, 2100)
    assert (r["desde"], r["hasta"], r["plazo_303"]) == ("2027-01-01", "2027-03-31", "del 1 al 20 de abril de 2027")
    assert r["situacion_iva"] == "con_iva"
    assert r["iva_repercutido_cent"] == cuota and r["iva_soportado_cent"] == 2100
    assert r["resultado_iva_cent"] == cuota - 2100
    assert r["ingresos_cent"] == base and r["gastos_cent"] == 10000 + 5000
    assert r["diferencia_cent"] == base - 15000 and r["acumulado"]["diferencia_cent"] == base - 15000
    assert "revisar con la gestoría" in r["nota"]
    assert gastos.plazo(2027, 4) == "del 1 al 30 de enero de 2028"
    texto = gastos.resumen_csv(conn, 2027, 1)
    assert "Resultado de IVA (orientativo)" in texto and "revisar con la gestoría" in texto
    with pytest.raises(DatoNoValido):
        gastos.resumen_trimestre(conn, 2027, 5)


def test_trimestre_exento_y_mixto():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "dental", hoy=date(2027, 1, 11))
    adm = c.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()[0]
    exento = c.execute("SELECT id, precio_cent FROM servicio WHERE exento_iva = 1 AND precio_cent > 0"
                       " ORDER BY id").fetchone()
    caja.cobrar(c, f"{LUNES}T10:00", adm, [caja.Linea("servicio", exento["id"])],
                [caja.Pago("tarjeta", exento["precio_cent"])])
    gastos.apuntar(c, adm, "2027-01-15", "producto", "Depósito Dental Inventado", 12100, 2100, momento=AHORA)
    r = gastos.resumen_trimestre(c, 2027, 1)
    assert r["situacion_iva"] == "exenta" and r["iva_deducible_cent"] == 0
    assert r["gastos_cent"] == 12100  # sin derecho a deducir, el IVA es más coste
    assert r["ingresos_cent"] == exento["precio_cent"] and "no se recupera" in r["aviso"]
    con_iva = c.execute("SELECT id, precio_cent FROM servicio WHERE exento_iva = 0 AND precio_cent > 0"
                        " ORDER BY id").fetchone()
    assert con_iva is not None  # el blanqueamiento estético lleva IVA: con él, actividad mixta (prorrata)
    caja.cobrar(c, f"{LUNES}T11:00", adm, [caja.Linea("servicio", con_iva["id"])],
                [caja.Pago("tarjeta", con_iva["precio_cent"])])
    r = gastos.resumen_trimestre(c, 2027, 1)
    assert r["situacion_iva"] == "mixta" and "prorrata" in r["aviso"]
    c.close()


# --- API y permisos ---

@pytest.fixture
def http(tmp_path):
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "peluqueria", hoy=date.fromisoformat(LUNES))
    ids = {f["nombre"]: f["id"] for f in c.execute("SELECT id, nombre FROM persona")}
    pines = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
    cliente = TestClient(app_mod.crear_app(c, carpeta_archivos=tmp_path))

    def entrar(nombre):
        r = cliente.post("/api/sesion", json={"persona_id": ids[nombre], "pin": pines[nombre]})
        return {"Authorization": "Bearer " + r.json()["token"]}
    yield c, cliente, entrar, tmp_path
    c.close()


RUTAS = [("GET", "/api/informes?desde=2027-01-01&hasta=2027-01-31"),
         ("GET", "/api/informes/dias.csv?desde=2027-01-01&hasta=2027-01-31"),
         ("GET", "/api/gastos?desde=2027-01-01&hasta=2027-01-31"),
         ("GET", "/api/gastos.csv?desde=2027-01-01&hasta=2027-01-31"),
         ("POST", "/api/gastos"), ("POST", "/api/gastos/1/corregir"), ("POST", "/api/gastos/1/borrar"),
         ("GET", "/api/gastos/1/documento"),
         ("GET", "/api/impuestos?anio=2027&trimestre=1"), ("GET", "/api/impuestos.csv?anio=2027&trimestre=1")]


@pytest.mark.parametrize("quien", ["Recepción Demo", "Profesional Uno"])
def test_solo_direccion(http, quien):
    _, cliente, entrar, _ = http
    cab = entrar(quien)
    gasto = {"fecha": "2027-01-10", "categoria": "otros", "proveedor": "X", "total_cent": 100, "tipo_iva_bp": 2100}
    for metodo, ruta in RUTAS:
        cuerpo = None if metodo == "GET" else {"motivo": "Prueba"} if ruta.endswith("borrar") else gasto
        r = cliente.request(metodo, ruta, headers=cab, json=cuerpo)
        assert r.status_code == 403, (ruta, r.status_code)
        assert "dirección" in r.json()["detalle"]
    assert cliente.get(RUTAS[0][1]).status_code == 401  # sin sesión, nada


def test_api_gastos_e_informes_de_punta_a_punta(http):
    conn, cliente, entrar, carpeta = http
    cab = entrar("Admin Demo")
    hoy = date.today().isoformat()
    r = cliente.post("/api/gastos", headers=cab, json={
        "fecha": hoy, "categoria": "producto", "proveedor": "Distribuidora Inventada SL", "total_cent": 9680,
        "tipo_iva_bp": 2100, "concepto": "Champús", "forma_pago": "tarjeta",
        "adjunto_base64": base64.b64encode(PDF).decode()})
    assert r.status_code == 201, r.text
    gid = r.json()["id"]
    lista = cliente.get(f"/api/gastos?desde={hoy}&hasta={hoy}", headers=cab).json()
    assert lista["totales"] == {"base_cent": 8000, "cuota_cent": 1680, "total_cent": 9680, "numero": 1}
    assert lista["gastos"][0]["tiene_adjunto"] and lista["puede_adjuntar"]
    doc = cliente.get(f"/api/gastos/{gid}/documento", headers=cab)
    assert doc.status_code == 200 and doc.content == PDF and doc.headers["content-type"] == "application/pdf"
    csv = cliente.get(f"/api/gastos.csv?desde={hoy}&hasta={hoy}", headers=cab)
    assert csv.text.startswith("﻿Fecha;Proveedor") and "80,00;21;16,80;96,80;tarjeta;sí" in csv.text
    assert cliente.post(f"/api/gastos/{gid}/borrar", headers=cab, json={"motivo": "Prueba"}).json() == {"ok": True}
    assert cliente.get(f"/api/gastos?desde={hoy}&hasta={hoy}", headers=cab).json()["totales"]["numero"] == 0
    r = cliente.get(f"/api/informes?desde={hoy}&hasta={hoy}", headers=cab)
    assert r.status_code == 200 and "ocupacion" in r.json()
    assert cliente.get(f"/api/informes/nada.csv?desde={hoy}&hasta={hoy}", headers=cab).status_code == 400
    imp = cliente.get(f"/api/impuestos?anio={hoy[:4]}&trimestre=1", headers=cab)
    assert imp.status_code == 200 and imp.json()["nota"].startswith("Orientativo")
    # La factura del gasto sale también en la exportación del centro (portabilidad).
    _, zbytes = exportar.exportar(conn, 1, carpeta)
    nombres = zipfile.ZipFile(io.BytesIO(zbytes)).namelist()
    assert f"archivos/{gastos.hashlib.sha256(PDF).hexdigest()}" in nombres and "tablas/gasto.csv" in nombres


def test_demo_completa_trae_gastos_con_y_sin_factura(tmp_path):
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "peluqueria", ahora=datetime(2026, 12, 5, 11, 0), carpeta_archivos=tmp_path)
    r = gastos.lista(c, "2026-01-01", "2026-12-05")
    assert r["totales"]["numero"] >= 8 and 0 < r["sin_documento"] < r["totales"]["numero"]
    primero = c.execute("SELECT MIN(substr(fecha, 1, 10)) FROM ticket").fetchone()[0]
    assert min(g["fecha"] for g in r["gastos"]) >= primero  # nada de gastos antes de que haya actividad
    q = gastos.resumen_trimestre(c, 2026, 4)
    assert q["diferencia_cent"] > 0  # la demo no enseña un centro en pérdidas
    c.close()
