"""T10 (13/12/2026): los arts. 9, 15 y 16 del RD 1457/1986 en el taller (TA9, TA13, TA14 y TA16).

Leídos del BOE el 13/12/2026 (texto consolidado, BOE-A-1986-18896, última modificación 20/06/2020; copia literal en
`servicios/oficios/taller/normativa.md`). Lo que se prueba con cada uno:
- art. 9.6: «Todos los talleres están obligados a tener a disposición del público justificación documental que
  acredite el origen y precio de los repuestos utilizados en las reparaciones.» → cada pieza usada con su proveedor y
  su factura, y las que no la tienen, a la vista (TA14).
- art. 15.2: estancia solo pasado «el plazo de tres días hábiles», «cuando el vehículo se encuentre en locales bajo
  custodia del taller y por los días que excedan del citado plazo» (TA16).
- art. 16.1 y 16.2: «quedarán garantizadas, al menos», «a los tres meses o 2.000 kilómetros recorridos», «vehículos
  industriales [...] a los quince días o 2.000 kilómetros recorridos», «salvo que las piezas incluidas en la
  reparación tengan un plazo de garantía superior, en cuyo caso y para éstas regirá el de mayor duración» (TA13).
- art. 16.6: lo no aceptado de las averías ocultas tiene que constar «en la factura, así como la necesidad de su
  reparación» (TA9; la factura es T11).
Taller, clientes, proveedores y matrículas inventados.
"""

import base64
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import (
    db,
    demo,
    facturacion,
    garantia_taller,
    ocultas_taller,
    orden_taller,
    perfiles,
    presupuesto_taller,
    recambios_taller,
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
NORMATIVA = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "taller" / "normativa.md"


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


def _vehiculo(conn, matricula="0000AEI", cliente=1, industrial=False):
    datos = {"matricula": matricula, "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 98000,
             "industrial": industrial}
    return vehiculos.crear(conn, cliente, datos, _persona(conn), momento=MOMENTO - timedelta(days=200))


def _orden(conn, vid, km=99000, momento=None, con_pieza=False, otra_pieza=False):
    """Orden con un trabajo de mano de obra (y, si se pide, una o dos piezas); el cliente lo acepta todo."""
    momento = momento or MOMENTO - timedelta(hours=2)
    oid = recepcion.abrir(conn, vid, _persona(conn), perfiles.cargar("taller"), km, combustible=2,
                          motivo="Pierde agua", momento=momento)
    mano = presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), descripcion="Cambiar la bomba de agua",
                                             mano_obra_decimas=20, momento=momento + timedelta(minutes=5))
    pieza = presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), tipo="pieza", descripcion="Bomba de agua",
                                              precio_unit_cent=3890, momento=momento + timedelta(minutes=6)) \
        if con_pieza else None
    if otra_pieza:
        presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), tipo="pieza", descripcion="Termostato",
                                          precio_unit_cent=2500, momento=momento + timedelta(minutes=7))
    pid = presupuesto_taller.presentar(conn, oid, _persona(conn), FIRMA, entrega_dias_habiles=2,
                                       cliente_domicilio=DOMICILIO, momento=momento + timedelta(minutes=10))
    presupuesto_taller.aceptar(conn, pid, _persona(conn), FIRMA_CLIENTE, "Cliente Inventado",
                               momento=momento + timedelta(minutes=20))
    return oid, mano, pieza


def _entregar(conn, oid, momento):
    orden_taller.cambiar_estado(conn, oid, "listo", _persona(conn), momento=momento - timedelta(minutes=30))
    orden_taller.entregar(conn, oid, _persona(conn), "Cliente Inventado", FIRMA_CLIENTE, momento=momento)


def test_los_articulos_estan_copiados_del_boe():
    texto = NORMATIVA.read_text(encoding="utf-8")
    for trozo in ("## Artículo 9", "## Artículo 15", "## Artículo 16",
                  "6. Todos los talleres están obligados a tener a disposición del público justificación\n"
                  "documental que acredite el origen y precio de los repuestos utilizados en las reparaciones.",
                  "retirada del vehículo en el plazo de tres días hábiles. En todo caso, dichos gastos de",
                  "2. La garantía que otorgue el taller al respecto caducará a los tres meses o 2.000",
                  "a los quince días o 2.000 kilómetros recorridos",
                  "referida falta de aceptación se haya hecho constar en la factura, así como la necesidad de",
                  "BOE-A-1986-18896"):
        assert trozo in texto, trozo


# --- TA13: garantía (art. 16.1 y 16.2) ------------------------------------------------------------------------------

def test_art_16_2_sin_plazo_del_taller_vale_la_ley_y_en_industriales_quince_dias(taller):
    normal, industrial = _vehiculo(taller), _vehiculo(taller, "0000AOU", 2, industrial=True)
    assert taller.execute("SELECT industrial FROM vehiculo WHERE id = ?", (industrial,)).fetchone()[0] == 1
    o1, _, _ = _orden(taller, normal, km=99000)
    o2, _, _ = _orden(taller, industrial, km=99500)
    _entregar(taller, o1, _h(4))
    _entregar(taller, o2, _h(4))
    g1, g2 = garantia_taller.garantia(taller, o1), garantia_taller.garantia(taller, o2)
    # «a los tres meses o 2.000 kilómetros recorridos», desde «la fecha de entrega del vehículo»
    assert (g1["base"], g1["meses"], g1["hasta_dia"], g1["hasta_km"]) == ("ley", 3, "2027-04-11", 101000)
    # industriales: «a los quince días o 2.000 kilómetros recorridos»
    assert (g2["base"], g2["dias"], g2["hasta_dia"], g2["hasta_km"], g2["industrial"]) == \
        ("ley", 15, "2027-01-26", 101500, 1)
    assert [x["orden_id"] for x in garantia_taller.en_garantia(taller, industrial, date(2027, 1, 26), 100000)] == [o2]
    assert garantia_taller.en_garantia(taller, industrial, date(2027, 1, 27), 100000) == []


def test_art_16_2_el_taller_puede_dar_mas_pero_no_menos(taller):
    for kwargs in ({"garantia_meses": 2}, {"garantia_km": 1999}, {"estancia_dias_habiles": 2}):
        with pytest.raises(DatoNoValido, match=r"art\. 1[56]\.2"):
            garantia_taller.guardar_ajustes(taller, **kwargs)
    with pytest.raises(sqlite3.IntegrityError):  # la base tampoco lo deja
        taller.execute("UPDATE centro SET garantia_meses = 1")
    garantia_taller.guardar_ajustes(taller, garantia_meses=6, garantia_km=10000)
    industrial = _vehiculo(taller, "0000AOU", 2, industrial=True)
    oid, _, _ = _orden(taller, industrial, km=99000)
    _entregar(taller, oid, _h(4))
    g = garantia_taller.garantia(taller, oid)  # la del taller, más que la ley, también para el industrial
    assert (g["base"], g["meses"], g["hasta_dia"], g["hasta_km"]) == ("taller", 6, "2027-07-11", 109000)
    with pytest.raises(sqlite3.IntegrityError, match="art. 16.2"):  # una garantía por debajo de la ley no entra
        taller.execute("INSERT INTO orden_garantia (orden_id, meses, km, desde, km_desde, hasta_dia, hasta_km, creado,"
                       " dias, base, industrial) VALUES (?, 1, 500, ?, 1000, '2027-02-11', 1500, ?, NULL, 'taller', 0)",
                       (_orden(taller, _vehiculo(taller))[0], DIA, DIA))


def test_art_16_2_la_pieza_con_mas_garantia_manda_para_ella(taller):
    vid = _vehiculo(taller)
    oid, mano, pieza = _orden(taller, vid, km=99000, con_pieza=True)
    with pytest.raises(DatoNoValido, match="pieza aceptada"):
        garantia_taller.apuntar_pieza(taller, mano, _persona(taller), meses=24)
    with pytest.raises(DatoNoValido, match="más garantía que la reparación"):  # 3 meses o 2.000 km: no es superior
        garantia_taller.apuntar_pieza(taller, pieza, _persona(taller), meses=3, km=2000)
    garantia_taller.apuntar_pieza(taller, pieza, _persona(taller), meses=24, km=30000,
                                  nota="Garantía del fabricante", momento=_h(1))
    with pytest.raises(DatoNoValido, match="no cambia"):
        garantia_taller.apuntar_pieza(taller, pieza, _persona(taller), meses=36)
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("DELETE FROM pieza_garantia")
    _entregar(taller, oid, _h(4))
    # A los cinco meses la reparación ya no está en garantía (tres meses), pero la bomba sí (24 meses).
    vuelta = garantia_taller.en_garantia(taller, vid, date(2027, 6, 11), 100500)
    assert len(vuelta) == 1 and vuelta[0]["solo_piezas"] and vuelta[0]["trabajos"] == ["Bomba de agua"]
    nueva = recepcion.abrir(taller, vid, _persona(taller), perfiles.cargar("taller"), 100500, combustible=2,
                            motivo="Vuelve a perder agua", momento=datetime(2027, 6, 11, 9, 0))
    tid = garantia_taller.anadir_en_garantia(taller, nueva, oid, _persona(taller), "Cambiar la bomba otra vez",
                                             "La bomba nueva gotea", tipo="pieza", momento=datetime(2027, 6, 11, 9, 5))
    assert taller.execute("SELECT precio_cent FROM orden_trabajo WHERE id = ?", (tid,)).fetchone()[0] == 0
    # Para la pieza, el mayor en tiempo y en kilómetros (24 meses o 30.000 km desde los 99.000 con que entró).
    assert garantia_taller.en_garantia(taller, vid, date(2027, 6, 11), 129000)[0]["km_quedan"] == 0
    assert garantia_taller.en_garantia(taller, vid, date(2027, 6, 11), 129001) == []
    assert garantia_taller.en_garantia(taller, vid, date(2029, 1, 12), 100000) == []
    # Entregado el coche, ya no se apunta el plazo de una pieza (ni lo deja la base).
    with pytest.raises(DatoNoValido, match="ya se ha entregado"):
        garantia_taller.apuntar_pieza(taller, pieza, _persona(taller), km=50000)


# --- TA16: estancia (art. 15.2) -------------------------------------------------------------------------------------

def test_art_15_2_tres_dias_habiles_y_solo_bajo_custodia(taller):
    garantia_taller.guardar_ajustes(taller, estancia_precio_dia_cent=1500)
    oid, _, _ = _orden(taller, _vehiculo(taller))
    orden_taller.cambiar_estado(taller, oid, "listo", _persona(taller), momento=_h(1))
    garantia_taller.avisar(taller, oid, "recoger", _persona(taller), "telefono", momento=_h(2))  # lunes 11
    e = garantia_taller.estancia(taller, oid, date(2027, 1, 18))
    # «en el plazo de tres días hábiles» (martes, miércoles y jueves) y «por los días que excedan»: del 14 al 18, 4.
    assert e["dias_habiles"] == 3 and e["tramos"][0]["libre_hasta"] == "2027-01-14"
    assert e["dias"] == 4 and e["propuesta_cent"] == 6000 and e["se_cobra_solo"] is False
    # Si el coche no queda «en locales bajo custodia del taller», no hay estancia.
    otro, _, _ = _orden(taller, _vehiculo(taller, "0000AOU", 2))
    orden_taller.cambiar_estado(taller, otro, "listo", _persona(taller), momento=_h(1))
    garantia_taller.avisar(taller, otro, "recoger", _persona(taller), "telefono", momento=_h(2), bajo_custodia=False)
    e = garantia_taller.estancia(taller, otro, date(2027, 1, 18))
    assert not e["tramos"][0]["bajo_custodia"] and e["dias"] == 0 and e["propuesta_cent"] == 0
    # El taller puede esperar más de tres días hábiles; menos, no (lo prueba la de arriba).
    garantia_taller.guardar_ajustes(taller, estancia_dias_habiles=5, estancia_precio_dia_cent=1500)
    assert garantia_taller.estancia(taller, oid, date(2027, 1, 18))["tramos"][0]["libre_hasta"] == "2027-01-18"


# --- TA9: lo no aceptado, a la factura (art. 16.6) ------------------------------------------------------------------

def test_art_16_6_la_averia_oculta_no_aceptada_lleva_su_texto_para_la_factura(taller):
    oid, _, _ = _orden(taller, _vehiculo(taller))
    no = ocultas_taller.detectar(taller, oid, _persona(taller, "profesional"), "Rótula de dirección con holgura",
                                 8900, mano_obra_decimas=8, momento=_h(0))
    si = ocultas_taller.detectar(taller, oid, _persona(taller, "profesional"), "Manguito agrietado", 3480,
                                 tipo="pieza", momento=_h(0))
    for aid in (no, si):
        ocultas_taller.avisar(taller, aid, _persona(taller), "telefono", momento=_h(1))
    ocultas_taller.responder(taller, no, _persona(taller), False, "Cliente Inventado", "en_persona", momento=_h(2))
    ocultas_taller.responder(taller, si, _persona(taller), True, "Cliente Inventado", "telefono", momento=_h(2))
    f = ocultas_taller.para_factura(taller, oid)
    assert [x["oculta_id"] for x in f] == [no]
    t = f[0]["texto"]
    assert t.startswith("No aceptada por el cliente") and "Rótula de dirección con holgura" in t
    assert "necesita reparación (art. 16.6)" in t and "11/01/2027" in t
    assert orden_taller.ver(taller, oid, _h(3))["ocultas_para_factura"] == f


# --- TA14: justificación del origen y precio de los repuestos (art. 9.6) --------------------------------------------

def test_art_9_6_cada_repuesto_con_su_proveedor_y_factura_y_lo_que_falta(taller):
    oid, _, pieza = _orden(taller, _vehiculo(taller), con_pieza=True, otra_pieza=True)
    otra = taller.execute("SELECT id FROM orden_trabajo WHERE orden_id = ? AND descripcion = 'Termostato'",
                          (oid,)).fetchone()[0]  # aceptada y sin pedir
    prov = recambios_taller.crear_proveedor(taller, "Recambios Inventados SL", _persona(taller, "admin"),
                                            nif="B00000011", momento=_h(-3))
    pedido = recambios_taller.pedir(taller, pieza, prov, _persona(taller), "BA-1", momento=_h(0))
    recambios_taller.recibir(taller, pedido, _persona(taller), "F-EJ-9", DIA, 2000, momento=_h(1))
    j = recambios_taller.justificacion(taller, oid, con_costes=True)
    assert [x["trabajo_id"] for x in j["justificadas"]] == [pieza]
    x = j["justificadas"][0]
    assert (x["proveedor"], x["proveedor_nif"], x["factura_numero"], x["factura_fecha"], x["coste_unit_cent"]) == \
        ("Recambios Inventados SL", "B00000011", "F-EJ-9", DIA, 2000)
    assert [x["trabajo_id"] for x in j["sin_justificar"]] == [otra] and "No consta su entrada" in \
        j["sin_justificar"][0]["porque"]
    assert "art. 9.6" in j["norma"]
    # Sin costes (recepción, mecánico): el proveedor sí, la factura y el coste no (como en T8).
    j = recambios_taller.justificacion(taller, oid)
    assert j["justificadas"][0]["con_factura"] and "factura_numero" not in j["justificadas"][0]
    assert "coste_unit_cent" not in j["justificadas"][0]


# --- La API y la web ------------------------------------------------------------------------------------------------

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


def test_api_garantia_de_pieza_industrial_custodia_y_justificacion(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    vid = _vehiculo(conn)
    r = http.patch(f"/api/vehiculos/{vid}", headers=cab["recepcion"], json={"industrial": True})
    assert r.status_code == 200, r.text
    assert conn.execute("SELECT industrial FROM vehiculo WHERE id = ?", (vid,)).fetchone()[0] == 1
    oid, _, pieza = _orden(conn, vid, con_pieza=True)
    url = f"/api/ordenes/{oid}/trabajos/{pieza}/garantia-pieza"
    assert http.post(url, headers=cab["profesional"], json={"meses": 24}).status_code == 403
    r = http.post(url, headers=cab["recepcion"], json={"meses": 24, "nota": "Del fabricante"})
    assert r.status_code == 201, r.text
    v = r.json()
    assert v["piezas_garantia"][str(pieza)]["meses"] == 24
    assert v["plazo_garantia"] == {"de": "ley", "meses": None, "dias": 15, "km": 2000}  # industrial, sin plazo propio
    otra, _, _ = _orden(conn, _vehiculo(conn, "0000AOU", 2))
    assert http.post(f"/api/ordenes/{otra}/trabajos/{pieza}/garantia-pieza", headers=cab["recepcion"],
                     json={"meses": 24}).status_code == 404
    # Ajustes por debajo de la ley: 400 con el artículo.
    r = http.put("/api/taller/ajustes", headers=cab["admin"], json={"garantia_meses": 2})
    assert r.status_code == 400 and "16.2" in r.text
    a = http.get("/api/taller/ajustes", headers=cab["recepcion"]).json()
    assert a["ley"] == {"meses": 3, "km": 2000, "dias_industrial": 15, "estancia_dias_habiles": 3}
    # El aviso dice si el coche queda bajo custodia (art. 15.2).
    orden_taller.cambiar_estado(conn, otra, "listo", _persona(conn), momento=_h(-1))
    r = http.post(f"/api/ordenes/{otra}/avisos", headers=cab["recepcion"],
                  json={"motivo": "recoger", "medio": "telefono", "bajo_custodia": False})
    assert r.status_code == 201 and r.json()["estancia"]["tramos"][0]["bajo_custodia"] is False
    # Justificación de los repuestos: todos la ven; la factura y el coste, solo el jefe.
    for rol in ("recepcion", "profesional", "admin"):
        r = http.get(f"/api/ordenes/{oid}/recambios/justificacion", headers=cab[rol])
        assert r.status_code == 200 and r.json()["con_costes"] is (rol == "admin")


def test_la_demo_trae_una_pieza_con_mas_garantia(tmp_path):
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "taller", ahora=datetime(2026, 12, 11, 10, 0), carpeta_archivos=tmp_path)
    assert conn.execute("SELECT COUNT(*) FROM pieza_garantia").fetchone()[0] >= 1
    a = garantia_taller.ajustes(conn)
    assert a["garantia_meses"] >= 3 and a["garantia_km"] >= 2000 and a["estancia_dias_habiles"] >= 3


def test_la_web_tiene_lo_de_t10():
    js = (Path(app_mod.__file__).parent / "web" / "app.js").read_text(encoding="utf-8")
    for trozo in ("function bloqueJustificacion(", "/garantia-pieza`", "bajo_custodia:", "name: \"industrial\"",
                  "ocultas_para_factura", "art. 9.6", "art. 15.2", "art. 16.2", "art. 16.6"):
        assert trozo in js, trozo
    assert "los arts. 15 y 16 no se han leído" not in js and "aviso_norma" not in js
