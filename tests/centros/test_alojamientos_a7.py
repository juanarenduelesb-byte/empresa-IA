"""A7 (18/12/2026): la factura de la estancia (AL6) con el IVA de cada reserva (AL16).

Normas leídas en el BOE el 18/12/2026 (copia literal en `servicios/oficios/alojamientos/normativa.md`, §1 bis y
§1 quater):
- Ley 37/1992, art. 20.Uno.23.º e') en la redacción del RDL 29/2026, art. 7.Uno, «con efectos desde el 1 de diciembre de
  2026»: no están exentos los apartamentos o viviendas amueblados con servicios propios de la industria hotelera o de
  30 noches o menos, «excepto si se produce en el apartamento o vivienda arrendada en la que el arrendador tenga su
  residencia habitual, en cuyo caso estarán exentos».
- Ley 37/1992, art. 91.Uno.2.2.º (RDL 29/2026, art. 7.Dos): esos arrendamientos van al 10 %.
- Ley 37/1992, art. 75.Uno.7.º: en los arrendamientos el IVA se devenga cuando el precio es exigible (aviso).
- RD 1619/2012, art. 4.1.a (simplificada hasta 400 € con IVA), 6.1 (completa: NIF y domicilio del destinatario, 6.1.d
  3.º y e; exenta, referencia al precepto, 6.1.j) y 7 (simplificada).
El tipo lo propone el programa y lo confirma el dueño. Todo inventado.
"""

import sqlite3
from datetime import datetime

import pytest
from centros import alojamientos as al
from centros import alojamientos_factura as af
from centros import app as app_mod
from centros import db, demo, facturacion, gastos, perfiles, verifactu
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

MOMENTO = datetime(2027, 1, 20, 10, 0)


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    perfiles.iniciar_centro(c, "peluqueria", "Apartamentos Ejemplo (inventados)",
                            [perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580"),
                             perfiles.PersonaAlta(nombre="Recepción Inventada", rol="profesional", pin="1357")])
    facturacion.datos_emisor(c, "B00000000", "Calle Inventada 1, Villaejemplo")
    al.guardar_alojamiento(c, {"profesional": True}, 1, MOMENTO)
    return c


def _unidad(conn, nombre="Ático", tipo="apartamento", iva=None):
    uid = al.crear_unidad(conn, {"nombre": nombre, "tipo": tipo, "plazas": 4, "direccion": "Calle Inventada 1",
                                 "habitaciones": 2, "internet": True}, MOMENTO)
    if iva is not None:
        af.guardar_iva_unidad(conn, uid, iva, 1, MOMENTO)
    return uid


AMUEBLADA = {"amueblada": True, "servicios_hoteleros": False, "residencia_dueno": False}


def _reserva(conn, uid, llegada="2027-01-11", salida="2027-01-14", precio=33000, cliente=None, contrato=None):
    cid = cliente or crear_cliente(conn, "Lucía", "García Prieto", telefono="600000101")
    momento = datetime.fromisoformat(f"{contrato}T09:00") if contrato else MOMENTO
    return al.crear_reserva(conn, cid, {"unidad_id": uid, "llegada": llegada, "salida": salida, "viajeros": 2,
                                        "precio_cent": precio, "origen": "directa"}, 1, momento)


def _fiscal(conn, rid):
    cid = conn.execute("SELECT cliente_id FROM reserva WHERE id = ?", (rid,)).fetchone()[0]
    conn.execute("UPDATE cliente SET fiscal_nombre = 'Lucía García Prieto', fiscal_nif = '00000000T',"
                 " fiscal_direccion = 'Calle Falsa 2, Villaejemplo' WHERE id = ?", (cid,))


# --- La propuesta (AL16): Ley 37/1992, art. 20.Uno.23.º e') y 91.Uno.2.2.º ------------------------------------------

def test_amueblada_de_30_noches_o_menos_al_10(conn):
    rid = _reserva(conn, _unidad(conn, iva=AMUEBLADA))
    p = af.propuesta(conn, rid)
    assert p["regimen"] == "reducido"
    assert "art. 20.Uno.23.º e')" in p["motivo"] and "art. 91.Uno.2.2.º" in p["motivo"]
    assert "segundo guion" in p["motivo"]
    assert all(r["articulo"] for r in p["requisitos"])


def test_justo_30_noches_al_10_y_31_exenta(conn):
    uid = _unidad(conn, iva=AMUEBLADA)
    # «no supere las 30 noches»: 30 sí, 31 no.
    r30 = _reserva(conn, uid, "2027-01-01", "2027-01-31")
    assert af.propuesta(conn, r30)["regimen"] == "reducido"
    r31 = _reserva(conn, uid, "2027-02-01", "2027-03-04")
    p = af.propuesta(conn, r31)
    assert p["noches"] == 31 and p["regimen"] == "exenta" and "art. 20.Uno.23.º b)" in p["motivo"]


def test_residencia_habitual_del_dueno_exenta(conn):
    # «excepto si se produce en el apartamento o vivienda arrendada en la que el arrendador tenga su residencia
    # habitual, en cuyo caso estarán exentos».
    uid = _unidad(conn, tipo="habitacion", iva={**AMUEBLADA, "residencia_dueno": True})
    p = af.propuesta(conn, _reserva(conn, uid))
    assert p["regimen"] == "exenta" and "residencia habitual" in p["motivo"]
    assert any("habitación" in a for a in p["avisos"])


def test_servicios_hoteleros_al_10_aunque_sea_larga_o_su_casa(conn):
    # Primer guion: con servicios propios de la industria hotelera no hay exención, dure lo que dure.
    uid = _unidad(conn, iva={"amueblada": True, "servicios_hoteleros": True, "servicios": "Limpieza diaria y desayuno",
                             "residencia_dueno": True})
    p = af.propuesta(conn, _reserva(conn, uid, "2027-02-01", "2027-03-15"))
    assert p["regimen"] == "reducido" and "primer guion" in p["motivo"] and "Limpieza diaria" in p["motivo"]
    with pytest.raises(DatoNoValido, match="qué servicios"):
        af.guardar_iva_unidad(conn, uid, {"amueblada": True, "servicios_hoteleros": True, "residencia_dueno": False},
                              1, MOMENTO)


def test_sin_decir_o_sin_amueblar_o_antes_del_1_12_no_propone(conn):
    sin_decir = _reserva(conn, _unidad(conn, "Bajo"))
    assert af.propuesta(conn, sin_decir)["regimen"] is None
    sin_amueblar = _reserva(conn, _unidad(conn, "Primero", iva={**AMUEBLADA, "amueblada": False}))
    assert af.propuesta(conn, sin_amueblar)["regimen"] is None
    # RDL 29/2026, art. 7: «con efectos desde el 1 de diciembre de 2026»; la redacción anterior no se ha leído.
    antes = _reserva(conn, _unidad(conn, "Segundo", iva=AMUEBLADA), "2026-11-28", "2026-12-02", contrato="2026-11-01")
    p = af.propuesta(conn, antes)
    assert p["regimen"] is None and "1/12/2026" in p["motivo"]


def test_avisa_del_devengo_y_de_las_reservas_seguidas(conn):
    uid = _unidad(conn, iva=AMUEBLADA)
    cid = crear_cliente(conn, "Pedro", "Ruiz Inventado", telefono="600000202")
    # Contratada en noviembre para enero: art. 75.Uno.7.º (devengo cuando el precio es exigible).
    a = _reserva(conn, uid, "2027-01-01", "2027-01-21", cliente=cid, contrato="2026-11-20")
    b = _reserva(conn, uid, "2027-01-21", "2027-02-05", cliente=cid)
    p = af.propuesta(conn, a)
    assert any("art. 75.Uno.7.º" in x for x in p["avisos"])
    # 20 + 15 noches seguidas del mismo titular: el programa propone por reserva y avisa (pregunta 20.e).
    assert p["regimen"] == "reducido" and any("35 noches" in x for x in p["avisos"])
    assert any("35 noches" in x for x in af.propuesta(conn, b)["avisos"])


# --- La factura (AL6) ----------------------------------------------------------------------------------------------

def test_factura_simplificada_al_10_con_iva_incluido(conn):
    rid = _reserva(conn, _unidad(conn, iva=AMUEBLADA))  # 330,00 € con IVA, 3 noches
    fid = af.emitir(conn, rid, 2, "reducido", momento=MOMENTO)
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (fid,)).fetchone()
    assert f["tipo"] == "simplificada" and f["tipo_iva_bp"] == 1000
    assert (f["base_cent"], f["cuota_cent"], f["exento_cent"], f["total_cent"]) == (30000, 3000, 0, 33000)
    doc = af.documento(conn, fid)["documento"]
    assert "FACTURA SIMPLIFICADA" in doc and "IVA del 10 %: 30,00 €" in doc and "100,00 € por noche sin IVA" in doc
    assert "art. 91.Uno.2.2.º" in doc and "estancia del 11/01/2027 al 14/01/2027" in doc  # RD 1619/2012, art. 7.1.c
    assert verifactu.estado(conn)["activo"] is False
    assert conn.execute("SELECT COUNT(*) FROM registro_facturacion").fetchone()[0] == 0  # apagado: no genera nada


def test_exenta_lleva_la_referencia_al_precepto_art_6_1_j(conn):
    uid = _unidad(conn, iva=AMUEBLADA)
    rid = _reserva(conn, uid, "2027-02-01", "2027-03-10", precio=120000)
    _fiscal(conn, rid)
    with pytest.raises(DatoNoValido, match="art. 4.1.a"):  # más de 400 €: completa
        af.emitir(conn, rid, 1, "exenta", momento=MOMENTO)
    fid = af.emitir(conn, rid, 1, "exenta", tipo="completa", momento=MOMENTO)
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (fid,)).fetchone()
    assert (f["base_cent"], f["cuota_cent"], f["exento_cent"], f["tipo_iva_bp"]) == (0, 0, 120000, 0)
    assert f["destinatario_nif"] == "00000000T"
    completa = facturacion.factura_completa(conn, fid)
    assert completa["texto_exencion"] == af.MENCION_EXENTA and "art. 20.Uno.23.º" in completa["texto_exencion"]
    assert completa["estancia"]["regimen"] == "exenta"
    # VERI*FACTU (anexo de la Orden HAC/1177/2024): la exenta va como «E1», sin línea sujeta.
    assert verifactu._desglose(f) == [{"Impuesto": "01", "ClaveRegimen": "01", "OperacionExenta": "E1",
                                       "BaseImponibleOimporteNoSujeto": "1200.00"}]


def test_completa_pide_nif_y_domicilio(conn):
    rid = _reserva(conn, _unidad(conn, iva=AMUEBLADA))
    with pytest.raises(DatoNoValido, match="6.1.c, d 3.º y e"):
        af.emitir(conn, rid, 1, "reducido", tipo="completa", momento=MOMENTO)
    fid = af.emitir(conn, rid, 1, "reducido", tipo="completa", momento=MOMENTO,
                    destinatario={"nombre": "Empresa Inventada SL", "nif": "b11111111", "direccion": "Polígono 3"})
    f = conn.execute("SELECT * FROM factura WHERE id = ?", (fid,)).fetchone()
    assert f["destinatario_nif"] == "B11111111" and f["tipo"] == "completa"


def test_recepcion_solo_con_lo_propuesto_y_el_dueno_con_motivo(conn):
    uid = _unidad(conn, iva=AMUEBLADA)
    rid = _reserva(conn, uid)
    with pytest.raises(DatoNoValido, match="es del dueño"):
        af.emitir(conn, rid, 2, "exenta", momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="escribe por qué"):
        af.emitir(conn, rid, 1, "exenta", puede_elegir=True, momento=MOMENTO)
    fid = af.emitir(conn, rid, 1, "exenta", puede_elegir=True, motivo="Es mi vivienda habitual: me lo dijo la gestoría",
                    momento=MOMENTO)
    d = af.documento(conn, fid)
    assert d["propuesto"] == "reducido" and d["regimen"] == "exenta"
    assert "IVA elegido por el dueño: Es mi vivienda habitual" in d["documento"]
    # Sin propuesta (la unidad sin decir), recepción no factura.
    otra = _reserva(conn, _unidad(conn, "Bajo"))
    with pytest.raises(DatoNoValido, match="es del dueño"):
        af.emitir(conn, otra, 2, "reducido", momento=MOMENTO)


def test_una_vigente_rectificar_y_otra_y_la_base_lo_impide(conn):
    rid = _reserva(conn, _unidad(conn, iva=AMUEBLADA))
    fid = af.emitir(conn, rid, 1, "reducido", momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="rectifícala"):
        af.emitir(conn, rid, 1, "reducido", momento=MOMENTO)
    # Se rectifica por el camino de siempre (facturacion.rectificar) y sale con su tipo, no con el del centro.
    rect = facturacion.rectificar(conn, fid, "Cambia el precio de la estancia", 1, fecha="2027-01-21")
    r = conn.execute("SELECT * FROM factura WHERE id = ?", (rect,)).fetchone()
    assert (r["tipo"], r["tipo_iva_bp"], r["base_cent"], r["cuota_cent"], r["total_cent"]) == (
        "rectificativa", 1000, -30000, -3000, -33000)
    assert "reserva RS-" in r["motivo"]
    otra = af.emitir(conn, rid, 1, "reducido", momento=MOMENTO)
    assert [x["vigente"] for x in af.facturas(conn, rid)] == [False, True] and af.de_reserva(conn, rid)["vigente"][
        "factura_id"] == otra
    with pytest.raises(sqlite3.DatabaseError, match="no cambia"):
        conn.execute("UPDATE reserva_factura SET regimen = 'exenta'")
    with pytest.raises(sqlite3.DatabaseError, match="no se borra"):
        conn.execute("DELETE FROM reserva_factura")


def test_anulada_no_se_factura_y_avisa_si_cambia(conn):
    uid = _unidad(conn, iva=AMUEBLADA)
    rid = _reserva(conn, uid)
    af.emitir(conn, rid, 1, "reducido", momento=MOMENTO)
    al.cambiar_reserva(conn, rid, {"precio_cent": 36000}, 1, "Una noche de cuna", MOMENTO)
    assert any("ha cambiado" in a for a in af.de_reserva(conn, rid)["avisos"])
    otra = _reserva(conn, uid, "2027-03-01", "2027-03-03")
    al.anular_reserva(conn, otra, "El cliente cancela", 1, MOMENTO)
    with pytest.raises(DatoNoValido, match="anulada no se factura"):
        af.emitir(conn, otra, 1, "reducido", momento=MOMENTO)


def test_impuestos_ven_las_estancias(conn):
    uid = _unidad(conn, iva=AMUEBLADA)
    af.emitir(conn, _reserva(conn, uid), 1, "reducido", momento=MOMENTO)
    larga = _reserva(conn, uid, "2027-02-01", "2027-03-10", precio=120000)
    _fiscal(conn, larga)
    af.emitir(conn, larga, 1, "exenta", tipo="completa", momento=MOMENTO)
    v = gastos.resumen_trimestre(conn, 2027, 1)["ventas"]
    assert {"tipo_iva_bp": 1000, "base_cent": 30000, "cuota_cent": 3000} in v["por_tipo"]
    assert v["exento_cent"] == 120000 and v["cuota_cent"] == 3000


# --- La API: recepción factura con lo propuesto; el IVA de la unidad y elegir otro, el dueño; Limpieza, nada --------

def test_api_roles(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T09:00")
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(c, "alojamientos", ahora=datetime(2027, 1, 11, 9, 0))
    http = TestClient(app_mod.crear_app(c))
    pines = {p["nombre"]: p["pin"] for p in demo.EQUIPO_COMPLETO}
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = c.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": pines[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    uid = http.post("/api/unidades", headers=cab["admin"], json={"nombre": "Prueba A7", "tipo": "apartamento",
                                                                  "plazas": 3}).json()["id"]
    cid = crear_cliente(c, "Lucía", "García Inventada", telefono="600000303")
    rid = al.crear_reserva(c, cid, {"unidad_id": uid, "llegada": "2027-01-12", "salida": "2027-01-15", "viajeros": 2,
                                    "precio_cent": 33000, "origen": "directa"}, 1, datetime(2027, 1, 11, 9, 0))
    url = f"/api/reservas/{rid}/factura"
    # Limpieza: ni facturas ni importes.
    assert http.get(url, headers=cab["profesional"]).status_code == 403
    assert http.post(url, headers=cab["profesional"], json={"regimen": "reducido"}).status_code == 403
    # Recepción ve que no hay propuesta (la unidad sin decir) y no dice el IVA de la unidad.
    assert http.get(url, headers=cab["recepcion"]).json()["propuesta"]["regimen"] is None
    assert http.put(f"/api/unidades/{uid}/iva", headers=cab["recepcion"], json=AMUEBLADA).status_code == 403
    assert http.put(f"/api/unidades/{uid}/iva", headers=cab["admin"], json=AMUEBLADA).status_code == 200
    r = http.post(url, headers=cab["recepcion"], json={"regimen": "exenta"})
    assert r.status_code == 400 and "es del dueño" in r.json()["detalle"]
    r = http.post(url, headers=cab["recepcion"], json={"regimen": "reducido"})
    assert r.status_code == 201, r.text
    assert "IVA del 10 %" in r.json()["documento"]["documento"] and r.json()["vigente"]["regimen"] == "reducido"
    fid = r.json()["factura_id"]
    r = http.post(f"/api/facturas-estancia/{fid}/rectificar", headers=cab["recepcion"],
                  json={"motivo": "Precio mal apuntado"})
    assert r.status_code == 201 and r.json()["vigente"] is None
    # El dueño factura otro IVA con su motivo.
    r = http.post(url, headers=cab["admin"], json={"regimen": "exenta", "motivo": "Lo dice la gestoría: vivo allí"})
    assert r.status_code == 201 and r.json()["vigente"]["regimen"] == "exenta"
    c.close()
