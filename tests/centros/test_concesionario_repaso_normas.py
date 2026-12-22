"""Repaso de K1 a K4 (22/12/2026): lo que se escapaba en el efectivo, la garantía, el libro del REBU y los coches que
vuelven a la casa. Todo inventado. Normas en `servicios/oficios/concesionario/normativa.md`: Ley 7/2012, art. 7.Uno;
RDLeg 1/2007, art. 122; RD 1624/1992, art. 51.a.
"""

import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import coches, db, demo, facturacion
from centros import venta_coches as venta
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

HOY = date(2027, 1, 11)
AHORA = datetime(2027, 1, 11, 10, 0)
COMPRA = {"fecha": "2026-12-01", "canal": "subasta", "tributacion": "rebu", "vendedor_nombre": "Subastas Ejemplo",
          "documento_numero": "S-1", "precio_cent": 50_000}


@pytest.fixture
def listo(conn):
    facturacion.datos_emisor(conn, "B00000000", "Calle Ejemplo 1")
    return conn


def _coche(conn, precio=90_000, matricula="0001XXA", momento=AHORA, bastidor=None, **compra):
    return coches.crear(conn, {"matricula": matricula, "bastidor": bastidor, "marca": "Norvia", "modelo": "Ibis",
                               "km": 90_000, "estado": "a_la_venta", "precio_cent": precio}, {**COMPRA, **compra}, 1,
                        momento)


def _cliente(conn, nombre="Lucía"):
    return crear_cliente(conn, nombre, "García Prieto", telefono="600000101", fiscal_nif="00000000T",
                         fiscal_direccion="Calle Inventada 1, Ejemplo")


def _venta(cliente, precio, **extra):
    return {"cliente_id": cliente, "precio_cent": precio, "consumidor": True, "garantia_meses": 12,
            "garantia_pactada": True, **extra}


def _senal(cliente, precio, forma="efectivo", **extra):
    return {"cliente_id": cliente, "precio_cent": precio, "senal_cent": 20_000, "forma": forma, "hasta": "2027-01-20",
            "condiciones": "Se devuelve entera", **extra}


# --- Efectivo -----------------------------------------------------------------------------------------------------

def test_la_senal_en_efectivo_no_vale_si_la_venta_llega_a_mil_euros(listo):
    conn = listo
    cid, cl = _coche(conn), _cliente(conn)
    venta.reservar(conn, cid, _senal(cl, 90_000), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="Ya ha pagado 200,00 € en efectivo"):
        venta.vender(conn, cid, _venta(cl, 100_000), 1, momento=AHORA)
    assert venta.venta_vigente(conn, cid) is None
    # Por debajo del límite, sí; y también si se le devuelve y lo paga de otra forma.
    venta.anular_reserva(conn, cid, "Paga de otra forma", 1, 20_000, "efectivo", AHORA)
    venta.reservar(conn, cid, _senal(cl, 100_000, "tarjeta"), 1, momento=AHORA)
    venta.vender(conn, cid, _venta(cl, 100_000), 1, momento=AHORA)
    otro = _coche(conn, matricula="0002XXA")
    venta.reservar(conn, otro, _senal(cl, 90_000), 1, momento=AHORA)
    assert venta.vender(conn, otro, _venta(cl, 99_999), 1, momento=AHORA)


def test_el_limite_del_no_residente_no_vale_para_una_empresa(listo):
    conn = listo
    cid, cl = _coche(conn, 500_000), _cliente(conn)
    venta.vender(conn, cid, _venta(cl, 500_000, consumidor=False), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="esta venta es a una empresa"):
        venta.cobrar(conn, cid, "efectivo", 100, 1, "Certificado inventado", True, AHORA)
    otro = _coche(conn, 500_000, "0002XXA")
    venta.reservar(conn, otro, _senal(cl, 500_000, no_residente=True, nota="Certificado inventado"), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="Ya ha pagado"):  # la señal valía para una persona, no para una empresa
        venta.vender(conn, otro, _venta(cl, 500_000, consumidor=False), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="Ya ha pagado"):  # ni si la venta llega a los 10.000 €
        venta.vender(conn, otro, _venta(cl, 1_000_000), 1, momento=AHORA)
    assert venta.vender(conn, otro, _venta(cl, 999_999), 1, momento=AHORA)


def test_no_se_devuelve_en_efectivo_lo_que_se_pago_de_otra_forma(listo):
    conn = listo
    cid, cl = _coche(conn, 500_000), _cliente(conn)
    venta.reservar(conn, cid, _senal(cl, 500_000, "transferencia"), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="solo se devuelve en efectivo"):
        venta.anular_reserva(conn, cid, "Se echa atrás", 1, 20_000, "efectivo", AHORA)
    venta.anular_reserva(conn, cid, "Se echa atrás", 1, 0, None, AHORA)
    with pytest.raises(DatoNoValido, match="solo se devuelve en efectivo"):  # ni después, por la otra puerta
        venta.devolver(conn, cid, cl, "efectivo", 1, 1, momento=AHORA)
    venta.devolver(conn, cid, cl, "transferencia", 20_000, 1, momento=AHORA)
    # Lo que entró en efectivo (no residente) puede salir en efectivo, y nada más.
    venta.reservar(conn, cid, _senal(cl, 500_000, no_residente=True, nota="Certificado inventado"), 1, momento=AHORA)
    venta.anular_reserva(conn, cid, "Se echa atrás", 1, 20_000, "efectivo", AHORA)
    assert venta.efectivo(conn, cid, cl) == 0


# --- Garantía -----------------------------------------------------------------------------------------------------

def _entregado(conn):
    cid = _coche(conn)
    venta.vender(conn, cid, _venta(_cliente(conn), 90_000), 1, momento=AHORA)
    venta.entregar(conn, cid, {"fecha": "2027-01-11", "km": 90_000}, 1, AHORA)
    return cid


def test_un_arreglo_fuera_de_plazo_no_resucita_la_garantia(listo):
    conn = listo
    cid = _entregado(conn)
    tarde = datetime(2028, 3, 20, 10, 0)
    venta.abrir_garantia(conn, cid, "Hace ruido al frenar", "2028-01-20", 1, tarde)
    g = venta.garantia(conn, venta.venta_vigente(conn, cid), tarde.date())
    assert (g["hasta"], g["dias_parados"], g["vigente"]) == ("2028-01-11", 0, False)
    venta.cerrar_garantia(conn, cid, "Pastillas nuevas", "2028-03-20", tarde)
    g = venta.garantia(conn, venta.venta_vigente(conn, cid), date(2028, 1, 21))
    assert g["hasta"] == "2028-01-11" and not g["vigente"]


def test_un_arreglo_abierto_el_ultimo_dia_si_para_el_plazo(listo):
    conn = listo
    cid = _entregado(conn)
    venta.abrir_garantia(conn, cid, "Hace ruido al frenar", "2028-01-11", 1, datetime(2028, 1, 11, 10))
    g = venta.garantia(conn, venta.venta_vigente(conn, cid), date(2028, 1, 31))
    assert (g["hasta"], g["dias_parados"], g["vigente"]) == ("2028-01-31", 20, True)


def test_dos_arreglos_no_cuentan_los_mismos_dias(listo):
    conn = listo
    cid = _entregado(conn)
    luego = AHORA + timedelta(days=90)
    venta.abrir_garantia(conn, cid, "Hace ruido al frenar", "2027-03-01", 1, luego)
    venta.cerrar_garantia(conn, cid, "Pastillas nuevas", "2027-03-11", luego)
    with pytest.raises(DatoNoValido, match="contarían dos veces"):
        venta.abrir_garantia(conn, cid, "No arranca bien", "2027-03-05", 1, luego)
    venta.abrir_garantia(conn, cid, "No arranca bien", "2027-03-11", 1, luego)
    venta.cerrar_garantia(conn, cid, "Batería nueva", "2027-03-15", luego)
    assert venta.garantia(conn, venta.venta_vigente(conn, cid), luego.date())["dias_parados"] == 14


# --- Libro del REBU -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("correccion", [{"precio_cent": 60_000}, {"tributacion": "iva", "precio_cent": 60_500,
                                                                   "iva_cent": 10_500}])
def test_corregir_la_compra_no_cambia_lo_ya_anotado_en_el_libro(listo, correccion):
    conn = listo
    cid, cl = _coche(conn), _cliente(conn)
    fid = venta.vender(conn, cid, _venta(cl, 90_000), 1, momento=AHORA)
    antes = venta.libro_rebu(conn, "2027-01-01", "2027-01-31")
    venta.rectificar(conn, fid, "Faltaba un dato", 1, momento=AHORA)
    coches.apuntar_compra(conn, cid, {**COMPRA, **correccion, "motivo": "Estaba mal apuntada"}, 1, AHORA)
    libro = venta.libro_rebu(conn, "2027-01-01", "2027-01-31")
    assert libro[0] == antes[0] and libro[0]["compra_cent"] == 50_000
    assert (libro[1]["venta_cent"], libro[1]["compra_cent"]) == (-90_000, 50_000)
    assert sum(a["iva_cent"] or 0 for a in libro) == 0
    sin_vender = [a["compra_cent"] for a in venta.libro_rebu(conn, "2026-12-01", "2026-12-31") if not a["factura"]]
    assert sin_vender == ([] if correccion.get("tributacion") == "iva" else [60_000])


# --- El coche que vuelve ------------------------------------------------------------------------------------------

def test_un_coche_vendido_vuelve_a_cambio_de_otro_con_su_ficha_y_su_compra(listo):
    conn = listo
    cid, cl = _coche(conn, bastidor="VF1XXXXXXXXXXXXX1"), _cliente(conn)
    with pytest.raises(DatoNoValido, match="ya es de otro coche"):  # en casa, no se repite
        _coche(conn)
    with pytest.raises(sqlite3.IntegrityError):  # ni por debajo del programa
        conn.execute("INSERT INTO coche (referencia, matricula, marca, modelo, creado_por, creado)"
                     " VALUES ('X', '0001XXA', 'Norvia', 'Ibis', 1, '2027-01-11T10:00:00')")
    fid = venta.vender(conn, cid, _venta(cl, 90_000), 1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="ya se vendió con la ficha"):  # apuntado dos veces por error
        _coche(conn, canal="cambio", tributacion="particular", fecha="2027-01-10")
    luego = datetime(2028, 6, 1, 10, 0)
    otra = _coche(conn, 80_000, momento=luego, canal="cambio", tributacion="particular", fecha="2028-05-30",
                  vendedor_nombre="Lucía García Prieto", precio_cent=40_000)
    v = coches.ficha(conn, otra, luego.date())
    assert v["dias_en_stock"] == 2 and v["compra"]["precio_cent"] == 40_000
    assert [x["id"] for x in v["otras_veces"]] == [cid]
    assert coches.ficha(conn, cid, luego.date())["otras_veces"][0]["estado_texto"] == "A la venta"
    # La factura vieja no se puede anular mientras: el coche estaría dos veces en casa.
    with pytest.raises(DatoNoValido, match="está en casa con otra ficha"):
        facturacion.rectificar(conn, fid, "Datos mal puestos", 1, fecha="2028-06-01")
    assert conn.execute("SELECT COUNT(*) FROM factura").fetchone()[0] == 1  # todo o nada
    venta.vender(conn, otra, _venta(cl, 80_000), 1, momento=luego)
    facturacion.rectificar(conn, fid, "Datos mal puestos", 1, fecha="2028-06-01")
    assert [a["compra_cent"] for a in venta.libro_rebu(conn, "2028-01-01", "2028-12-31") if a["factura"]] == [50_000,
                                                                                                              40_000]


def test_un_coche_de_baja_por_error_se_da_de_alta_bien(listo):
    conn = listo
    mal = _coche(conn)
    coches.mover(conn, mal, "baja", "Apuntado con otra compra")
    bien = _coche(conn)
    with pytest.raises(DatoNoValido, match="ya está en casa con otra ficha"):
        coches.mover(conn, mal, "preparacion")
    coches.mover(conn, bien, "baja", "Al final era el otro")
    coches.mover(conn, mal, "preparacion")


def test_la_migracion_0067_conserva_lo_que_habia(tmp_path):
    # Una base en la 0066 con un coche y su compra: al migrar siguen los dos y las claves cuadran.
    vieja = sqlite3.connect(tmp_path / "v.db", isolation_level=None)
    vieja.row_factory = sqlite3.Row
    todas = db.migraciones()
    original = db.migraciones
    try:
        db.migraciones = lambda: [x for x in todas if x[0] <= 66]
        db.migrar(vieja)
    finally:
        db.migraciones = original
    vieja.execute("INSERT INTO persona (nombre, rol, pin_hash) VALUES ('Ana', 'admin', 'x')")
    vieja.execute("INSERT INTO coche (referencia, matricula, marca, modelo, km, creado_por, creado)"
                  " VALUES ('C2026-0001', '0001XXA', 'Norvia', 'Ibis', 90000, 1, '2026-12-01T10:00:00')")
    vieja.execute("INSERT INTO coche_compra (coche_id, fecha, canal, tributacion, vendedor_nombre, documento_numero,"
                  " precio_cent, persona_id, momento) VALUES (1, '2026-12-01', 'subasta', 'rebu', 'Subastas', 'S-1',"
                  " 50000, 1, '2026-12-01T10:00:00')")
    antes = dict(vieja.execute("SELECT * FROM coche").fetchone())
    assert db.migrar(vieja) == len(todas)
    assert dict(vieja.execute("SELECT * FROM coche").fetchone()) == antes
    assert vieja.execute("PRAGMA foreign_key_check").fetchall() == []
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        vieja.execute("DELETE FROM coche")
    vieja.close()


# --- Rectificativas -----------------------------------------------------------------------------------------------

def test_una_rectificativa_no_lleva_una_fecha_que_no_ha_llegado(monkeypatch, con_concesionario):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T10:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "concesionario", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Ejemplo 1")
    http = TestClient(app_mod.crear_app(conn))
    p = conn.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    pin = next(x["pin"] for x in demo.EQUIPO_DEMO if x["nombre"] == p["nombre"])
    cab = {"Authorization": "Bearer " + http.post("/api/sesion", json={"persona_id": p["id"], "pin": pin}
                                                  ).json()["token"]}
    cid = _coche(conn)
    fid = venta.vender(conn, cid, _venta(_cliente(conn), 90_000), 1, momento=AHORA)
    ruta, cuerpo = f"/api/facturas/{fid}/rectificar", {"motivo": "Datos mal puestos"}
    r = http.post(ruta, headers=cab, json={**cuerpo, "fecha": "2027-01-12"})
    assert r.status_code == 400 and "todavía no ha llegado" in r.text
    assert http.post(ruta, headers=cab, json={**cuerpo, "fecha": "2027-01-11"}).status_code == 201
    conn.close()
