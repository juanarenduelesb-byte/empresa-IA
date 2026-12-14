"""T3 (12/12/2026): recepción del coche en la tablet (TA2 y TA11 de TERMINADO.md).

Se comprueba que recibir el coche abre su orden (número, kilómetros que quedan en la ficha del vehículo, nivel de
combustible y a qué viene), la inspección con la plantilla propia del taller (copiada al abrir: cambiar la plantilla
no cambia lo hecho), las fotos de cómo llega, el punto en «cambiar» que pasa al presupuesto con un toque y la firma
del cliente con su huella, que deja la recepción cerrada (lo protege la base). Nada de esto es el presupuesto ni el
resguardo de depósito del RD 1457/1986, que llegan con T4: no se cita ningún artículo. Taller, clientes y matrículas
inventados («Talleres Ejemplo», 0000AEI…).
"""

import base64
import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import db, demo, perfiles, recepcion, vehiculos
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = base64.b64encode(demo.firma_demo(1)).decode()
FOTO = base64.b64encode(demo.foto_coche_demo(1, golpe=True)).decode()


@pytest.fixture
def taller():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "taller", hoy=HOY)
    return conn


def _persona(conn, rol="recepcion"):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()[0]


def _coche(conn, cliente=1, matricula="0000AEI", km=98000):
    return vehiculos.crear(conn, cliente, {"matricula": matricula, "marca": "Marca Inventada",
                                           "modelo": "Modelo Ejemplo", "km": km},
                           _persona(conn), momento=MOMENTO - timedelta(days=30))


def _abrir(conn, vid, km=99000, momento=MOMENTO, **extra):
    datos = {"combustible": 2, "motivo": "Ruido al frenar", **extra}
    return recepcion.abrir(conn, vid, _persona(conn), perfiles.cargar("taller"), km, momento=momento, **datos)


def _punto(conn, oid, nombre):
    return next(p for p in recepcion.ver(conn, oid)["puntos"] if p["nombre"] == nombre)


# --- Plantilla de inspección ------------------------------------------------------------------------------------

def test_el_taller_trae_una_plantilla_de_ejemplo_y_los_demas_sectores_ninguna():
    p = perfiles.cargar("taller")
    assert len(p.inspeccion) >= 15 and all(x.ejemplo for x in p.inspeccion)
    assert {x.grupo for x in p.inspeccion} >= {"Frenos", "Neumáticos", "Luces"}
    for sector in perfiles.sectores():
        if sector != "taller":
            assert perfiles.cargar(sector).inspeccion == []


def test_un_perfil_con_ordenes_necesita_plantilla_y_solo_de_ejemplo():
    import json

    datos = json.loads((perfiles.CARPETA_PERFILES / "taller.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="plantilla de inspección de ejemplo"):
        perfiles.Perfil.model_validate({**datos, "inspeccion": []})
    malo = [{**datos["inspeccion"][0], "ejemplo": False}]
    with pytest.raises(ValueError, match="ejemplo tiene que ser true"):
        perfiles.Perfil.model_validate({**datos, "inspeccion": malo})
    with pytest.raises(ValueError, match="repite un punto"):
        perfiles.Perfil.model_validate({**datos, "inspeccion": datos["inspeccion"][:1] * 2})


def test_la_plantilla_se_cambia_y_no_toca_las_recepciones_hechas(taller):
    oid = _abrir(taller, _coche(taller))
    antes = [(p["grupo"], p["nombre"]) for p in recepcion.ver(taller, oid)["puntos"]]
    primero = recepcion.puntos(taller)[0]
    recepcion.cambiar_punto(taller, primero["id"], nombre="Chapa y pintura")
    recepcion.cambiar_punto(taller, recepcion.puntos(taller)[1]["id"], activo=False)
    nuevo = recepcion.nuevo_punto(taller, "Frenos", "Freno de mano", MOMENTO)
    assert [(p["grupo"], p["nombre"]) for p in recepcion.ver(taller, oid)["puntos"]] == antes
    lista = recepcion.puntos(taller)
    assert lista[0]["nombre"] == "Chapa y pintura" and not lista[0]["ejemplo"]
    assert len(lista) == len(antes)  # uno retirado y uno nuevo
    frenos = [p["id"] for p in lista if p["grupo"] == "Frenos"]
    assert frenos[-1] == nuevo  # va al final de su grupo
    with pytest.raises(DatoNoValido, match="ya tiene"):
        recepcion.nuevo_punto(taller, "Frenos", "Freno de mano")
    with pytest.raises(sqlite3.IntegrityError, match="se retiran"):
        taller.execute("DELETE FROM inspeccion_punto WHERE id = ?", (nuevo,))
    otra = _abrir(taller, _coche(taller, cliente=2, matricula="0000OUA"))
    nombres = [p["nombre"] for p in recepcion.ver(taller, otra)["puntos"]]
    assert "Chapa y pintura" in nombres and "Freno de mano" in nombres and antes[1][1] not in nombres


def test_la_plantilla_no_se_queda_sin_puntos(taller):
    recepcion.asegurar_plantilla(taller, perfiles.cargar("taller"))
    ids = [p["id"] for p in recepcion.puntos(taller)]
    for pid in ids[:-1]:
        recepcion.cambiar_punto(taller, pid, activo=False)
    with pytest.raises(DatoNoValido, match="un punto como mínimo"):
        recepcion.cambiar_punto(taller, ids[-1], activo=False)


# --- Abrir la recepción -----------------------------------------------------------------------------------------

def test_recibir_el_coche_abre_su_orden_con_kilometros_combustible_y_motivo(taller):
    vid = _coche(taller)
    oid = _abrir(taller, vid, km="99.100", entrega_prevista="2027-01-12")
    o = taller.execute("SELECT * FROM orden WHERE id = ?", (oid,)).fetchone()
    assert o["numero"] == "OR-2027-0001" and o["estado"] == "recepcion" and o["cliente_id"] == 1
    assert o["km_entrada"] == 99100 and o["combustible_cuartos"] == 2 and o["motivo"] == "Ruido al frenar"
    assert o["entrega_prevista"] == "2027-01-12"
    ultima = vehiculos.kms(taller, vid)[-1]
    assert (ultima["km"], ultima["origen"], ultima["orden"]) == (99100, "orden", "OR-2027-0001")
    v = recepcion.ver(taller, oid)
    assert len(v["puntos"]) == len(perfiles.cargar("taller").inspeccion)
    assert v["cuenta"]["sin_revisar"] == len(v["puntos"]) and not v["recepcion"]["firmada"]
    # La ficha del vehículo enseña la orden con su recepción sin firmar.
    o = vehiculos.ficha(taller, vid, HOY)["ordenes"][0]
    assert o["con_recepcion"] and o["recepcion_firmada"] is None


def test_los_numeros_de_orden_siguen_por_anio(taller):
    a = _abrir(taller, _coche(taller))
    recepcion.anular(taller, a, _persona(taller), "Abierta en el coche equivocado", MOMENTO)
    b = _abrir(taller, _coche(taller, cliente=2, matricula="0000OUA"))
    c = _abrir(taller, _coche(taller, cliente=3, matricula="0000EIA"), momento=datetime(2028, 1, 3, 9))
    numeros = [taller.execute("SELECT numero FROM orden WHERE id = ?", (x,)).fetchone()[0] for x in (a, b, c)]
    assert numeros == ["OR-2027-0001", "OR-2027-0002", "OR-2028-0001"]


def test_no_se_recibe_un_coche_ya_dentro_ni_de_baja_ni_sin_kilometros_o_motivo(taller):
    vid = _coche(taller)
    with pytest.raises(DatoNoValido, match="kilómetros del cuadro"):
        _abrir(taller, vid, km=None)
    with pytest.raises(DatoNoValido, match="a qué viene"):
        _abrir(taller, vid, motivo="  ")
    with pytest.raises(DatoNoValido, match="cuartos"):
        _abrir(taller, vid, combustible=5)
    with pytest.raises(DatoNoValido, match="antes de la entrada"):
        _abrir(taller, vid, entrega_prevista="2027-01-10")
    with pytest.raises(DatoNoValido, match="menos kilómetros"):
        _abrir(taller, vid, km=1000)
    assert not taller.execute("SELECT 1 FROM orden").fetchone()  # ni orden ni recepción a medias
    _abrir(taller, vid)
    with pytest.raises(DatoNoValido, match="ya está en el taller con la orden OR-2027-0001"):
        _abrir(taller, vid)
    otro = _coche(taller, cliente=2, matricula="0000OUA")
    vehiculos.cambiar(taller, otro, {"baja": "vendido"}, hoy=HOY)
    with pytest.raises(DatoNoValido, match="dado de baja"):
        _abrir(taller, otro)
    with pytest.raises(NoEncontrado):
        _abrir(taller, 999)


def test_menos_kilometros_que_la_ultima_lectura_se_recibe_con_su_nota(taller):
    vid = _coche(taller)
    oid = _abrir(taller, vid, km=1200, nota_km="Cuadro cambiado en otro taller")
    assert vehiculos.kms(taller, vid)[-1]["nota"] == "Cuadro cambiado en otro taller"
    assert taller.execute("SELECT km_entrada FROM orden WHERE id = ?", (oid,)).fetchone()[0] == 1200


def test_antes_de_firmar_se_corrigen_los_kilometros_sin_borrar_la_lectura(taller):
    vid = _coche(taller)
    oid = _abrir(taller, vid, km=99000)
    recepcion.cambiar(taller, oid, _persona(taller), {"km": 99500, "combustible": 4, "objetos": "Silla infantil",
                                                      "observaciones": "Arañazo en la puerta"}, MOMENTO)
    v = recepcion.ver(taller, oid)
    assert v["orden"]["km_entrada"] == 99500 and v["orden"]["combustible_texto"] == "Lleno"
    assert v["recepcion"]["objetos"] == "Silla infantil"
    assert [k["km"] for k in vehiculos.kms(taller, vid)] == [98000, 99500]
    assert taller.execute("SELECT COUNT(*) FROM vehiculo_km WHERE vehiculo_id = ?", (vid,)).fetchone()[0] == 3


# --- Inspección -------------------------------------------------------------------------------------------------

def test_cada_punto_es_bien_vigilar_o_cambiar_con_su_nota(taller):
    oid = _abrir(taller, _coche(taller))
    p = _punto(taller, oid, "Escobillas")
    recepcion.marcar(taller, oid, p["id"], "vigilar", _persona(taller), "Al límite", MOMENTO)
    assert _punto(taller, oid, "Escobillas")["resultado"] == "vigilar"
    assert recepcion.ver(taller, oid)["cuenta"]["vigilar"] == 1
    recepcion.marcar(taller, oid, p["id"], None, _persona(taller), None, MOMENTO)  # se desmarca
    assert _punto(taller, oid, "Escobillas")["resultado"] is None
    with pytest.raises(DatoNoValido, match="«bien», «vigilar» o «cambiar»"):
        recepcion.marcar(taller, oid, p["id"], "regular", _persona(taller))
    otra = _abrir(taller, _coche(taller, cliente=2, matricula="0000OUA"))
    with pytest.raises(NoEncontrado, match="no es de esta recepción"):
        recepcion.marcar(taller, otra, p["id"], "bien", _persona(taller))
    with pytest.raises(sqlite3.IntegrityError, match="copia de la plantilla"):
        taller.execute("UPDATE recepcion_punto SET nombre = 'Otro' WHERE id = ?", (p["id"],))


def test_un_punto_en_cambiar_pasa_al_presupuesto_con_un_toque(taller):
    oid = _abrir(taller, _coche(taller))
    persona = _persona(taller)
    p = _punto(taller, oid, "Pastillas y discos delanteros")
    with pytest.raises(DatoNoValido, match="no está en «cambiar»"):
        recepcion.al_presupuesto(taller, oid, p["id"], persona, mano_obra_decimas=10)
    recepcion.marcar(taller, oid, p["id"], "cambiar", persona, "Pastillas al 10 %", MOMENTO)
    servicio = taller.execute("SELECT id, precio_cent, mano_obra_decimas FROM servicio"
                              " WHERE nombre = 'Cambio de pastillas de freno (un eje)'").fetchone()
    tid = recepcion.al_presupuesto(taller, oid, p["id"], persona, servicio_id=servicio["id"], momento=MOMENTO)
    t = taller.execute("SELECT * FROM orden_trabajo WHERE id = ?", (tid,)).fetchone()
    assert (t["estado"], t["precio_cent"], t["mano_obra_decimas"], t["recepcion_punto_id"]) == (
        "propuesto", servicio["precio_cent"], servicio["mano_obra_decimas"], p["id"])
    assert "pastillas y discos delanteros" in t["descripcion"]
    assert _punto(taller, oid, "Pastillas y discos delanteros")["en_presupuesto"]
    with pytest.raises(DatoNoValido, match="ya está en el presupuesto"):
        recepcion.al_presupuesto(taller, oid, p["id"], persona, mano_obra_decimas=10)
    # Rechazado, se puede volver a pasar; sin servicio, por horas al precio por hora del taller.
    taller.execute("UPDATE orden_trabajo SET estado = 'rechazado' WHERE id = ?", (tid,))
    otro = recepcion.al_presupuesto(taller, oid, p["id"], persona, mano_obra_decimas=15, momento=MOMENTO)
    hora = taller.execute("SELECT precio_hora_cent FROM centro").fetchone()[0]
    assert taller.execute("SELECT precio_cent, descripcion FROM orden_trabajo WHERE id = ?", (otro,)).fetchone()[:] \
        == (round(15 * hora / 10), "Cambiar: Pastillas y discos delanteros (Pastillas al 10 %)")
    b = _punto(taller, oid, "Batería")
    recepcion.marcar(taller, oid, b["id"], "cambiar", persona, None, MOMENTO)
    with pytest.raises(DatoNoValido, match="Elige un servicio"):
        recepcion.al_presupuesto(taller, oid, b["id"], persona)


# --- Fotos ------------------------------------------------------------------------------------------------------

def test_fotos_de_como_llega_solo_imagenes_y_se_quitan_solo_antes_de_firmar(taller, tmp_path):
    oid = _abrir(taller, _coche(taller))
    persona = _persona(taller)
    fid = recepcion.foto(taller, tmp_path, oid, FOTO, persona, zona="Paragolpes delantero", momento=MOMENTO)
    fila, datos = recepcion.leer_foto(taller, tmp_path, oid, fid)
    assert fila["mime"] == "image/png" and datos == base64.b64decode(FOTO)
    pdf = base64.b64encode(b"%PDF-1.4 inventado").decode()
    with pytest.raises(DatoNoValido, match="Solo se guardan fotos"):
        recepcion.foto(taller, tmp_path, oid, pdf, persona)
    with pytest.raises(DatoNoValido, match="base64"):
        recepcion.foto(taller, tmp_path, oid, "no es base64!", persona)
    otra = recepcion.foto(taller, tmp_path, oid, FOTO, persona, zona="Repetida", momento=MOMENTO)
    recepcion.quitar_foto(taller, oid, otra)
    assert [f["id"] for f in recepcion.ver(taller, oid)["fotos"]] == [fid]
    recepcion.firmar(taller, oid, persona, FIRMA, momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="ya está firmada"):
        recepcion.quitar_foto(taller, oid, fid)
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM orden_foto WHERE id = ?", (fid,))
    with pytest.raises(sqlite3.IntegrityError, match="ya está firmada"):
        taller.execute("INSERT INTO orden_foto (orden_id, fase, sha256, mime, tamano, persona_id, momento)"
                       " VALUES (?, 'recepcion', ?, 'image/png', 1, ?, ?)", (oid, "a" * 64, persona, DIA))


# --- Firma ------------------------------------------------------------------------------------------------------

def _firmada(taller, tmp_path):
    vid = _coche(taller)
    oid = _abrir(taller, vid, entrega_prevista="2027-01-12T18:00")
    persona = _persona(taller)
    recepcion.marcar(taller, oid, _punto(taller, oid, "Escobillas")["id"], "vigilar", persona, "Al límite", MOMENTO)
    recepcion.marcar(taller, oid, _punto(taller, oid, "Batería")["id"], "bien", persona, None, MOMENTO)
    recepcion.cambiar(taller, oid, persona, {"objetos": "Silla infantil"}, MOMENTO)
    fid = recepcion.foto(taller, tmp_path, oid, FOTO, persona, zona="Puerta trasera", momento=MOMENTO)
    recepcion.firmar(taller, oid, persona, FIRMA, momento=MOMENTO + timedelta(minutes=5))
    return oid, fid


def test_el_documento_firmado_dice_como_entra_el_coche(taller, tmp_path):
    oid, _ = _firmada(taller, tmp_path)
    d = recepcion.documento(taller, oid, tmp_path)
    texto = d["documento"]
    for trozo in ("RECEPCIÓN DEL VEHÍCULO · Orden OR-2027-0001", "BORRADOR SIN REVISIÓN LEGAL",
                  "Cliente: Cliente Inventado Uno (ficha 1)", "Matrícula 0000AEI · Marca Inventada Modelo Ejemplo",
                  "Kilómetros: 99.000 km", "Combustible o batería: 1/2", "A qué viene: Ruido al frenar",
                  "Entrega prevista: 12/01/2027 a las 18:00", "Deja en el coche: Silla infantil",
                  "- Escobillas: Vigilar · Al límite", "- Batería: Bien", "- Cinturones: sin revisar",
                  "Fotos a la entrada: 1", "1. Puerta trasera · huella SHA-256 ",
                  "No es un presupuesto ni un resguardo de depósito.",
                  "Firmado por Cliente Inventado Uno en el taller el 11/01/2027 a las 09:05:00"):
        assert trozo in texto, trozo
    assert d["integro"] and d["firma"].startswith("data:image/png;base64,")
    assert "RD 1457" not in texto  # el contenido legal (presupuesto y resguardo) llega con T4


def test_firmada_la_recepcion_ya_no_cambia_nada(taller, tmp_path):
    oid, _ = _firmada(taller, tmp_path)
    persona = _persona(taller)
    p = _punto(taller, oid, "Cinturones")
    with pytest.raises(DatoNoValido, match="ya está firmada"):
        recepcion.marcar(taller, oid, p["id"], "bien", persona)
    with pytest.raises(DatoNoValido, match="ya está firmada"):
        recepcion.cambiar(taller, oid, persona, {"objetos": "Nada"})
    with pytest.raises(DatoNoValido, match="ya está firmada"):
        recepcion.firmar(taller, oid, persona, FIRMA)
    with pytest.raises(sqlite3.IntegrityError, match="firmada ya no cambia"):
        taller.execute("UPDATE recepcion SET documento = 'otro' WHERE orden_id = ?", (oid,))
    with pytest.raises(sqlite3.IntegrityError, match="ya no cambia"):
        taller.execute("UPDATE recepcion_punto SET resultado = 'bien' WHERE id = ?", (p["id"],))
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM recepcion WHERE orden_id = ?", (oid,))
    with pytest.raises(sqlite3.IntegrityError, match="no cambian"):
        taller.execute("UPDATE orden SET km_entrada = 1 WHERE id = ?", (oid,))
    taller.execute("UPDATE orden SET entrega_prevista = '2027-01-13' WHERE id = ?", (oid,))  # la entrega, sí


def test_la_huella_descubre_un_documento_o_una_foto_cambiados(taller, tmp_path):
    oid, fid = _firmada(taller, tmp_path)
    assert recepcion.verificar(taller, oid, tmp_path)
    sha = taller.execute("SELECT sha256 FROM orden_foto WHERE id = ?", (fid,)).fetchone()[0]
    ruta = tmp_path / sha[:2] / sha
    original = ruta.read_bytes()
    ruta.write_bytes(original + b"retocada")
    assert not recepcion.verificar(taller, oid, tmp_path)
    ruta.write_bytes(original)
    assert recepcion.verificar(taller, oid, tmp_path)
    # Alguien con acceso al archivo de la base quita el disparador y cambia el texto: la huella lo descubre.
    taller.execute("DROP TRIGGER recepcion_firmada_cerrada")
    taller.execute("UPDATE recepcion SET documento = replace(documento, '99.000', '90.000') WHERE orden_id = ?",
                   (oid,))
    assert not recepcion.verificar(taller, oid, tmp_path)


def test_si_el_cliente_no_esta_se_apunta_por_que_no_firma(taller):
    oid = _abrir(taller, _coche(taller))
    persona = _persona(taller)
    with pytest.raises(DatoNoValido, match="firma"):
        recepcion.firmar(taller, oid, persona)
    with pytest.raises(DatoNoValido, match="no las dos cosas"):
        recepcion.firmar(taller, oid, persona, FIRMA, sin_firma_motivo="Lo trae la grúa")
    with pytest.raises(DatoNoValido, match="al menos 5"):
        recepcion.firmar(taller, oid, persona, sin_firma_motivo="no")
    recepcion.firmar(taller, oid, persona, sin_firma_motivo="Lo trae la grúa", momento=MOMENTO)
    d = recepcion.documento(taller, oid)
    assert d["firma"] is None and "El cliente no firma: Lo trae la grúa. Lo apunta Recepción Demo" in d["documento"]
    assert d["integro"]


def test_anular_una_orden_en_recepcion_con_su_motivo(taller):
    vid = _coche(taller)
    oid = _abrir(taller, vid)
    with pytest.raises(DatoNoValido, match="al menos 5"):
        recepcion.anular(taller, oid, _persona(taller), "no")
    recepcion.anular(taller, oid, _persona(taller), "Abierta en el coche equivocado", MOMENTO)
    assert taller.execute("SELECT estado FROM orden WHERE id = ?", (oid,)).fetchone()[0] == "anulada"
    with pytest.raises(DatoNoValido, match="anulada"):
        recepcion.firmar(taller, oid, _persona(taller), FIRMA)
    _abrir(taller, vid)  # anulada, el coche se puede recibir otra vez


# --- API --------------------------------------------------------------------------------------------------------

def _http(monkeypatch, tmp_path, sector="taller"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=HOY)
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return conn, http, cab


def test_api_recepcion_completa_en_la_tablet_con_rastro_en_los_accesos(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    vid = http.post("/api/clientes/1/vehiculos", headers=cab["recepcion"], json={
        "matricula": "0000AEI", "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 98000}).json()["id"]
    r = http.post(f"/api/vehiculos/{vid}/recepcion", headers=cab["profesional"], json={  # el mecánico también
        "km": 99000, "combustible": 1, "motivo": "Revisión y ruido al frenar"})
    assert r.status_code == 201, r.text
    oid = r.json()["id"]
    assert r.json()["orden"]["numero"] == "OR-2027-0001" and r.json()["servicios"]
    p = next(x for x in r.json()["puntos"] if x["nombre"] == "Pastillas y discos delanteros")
    r = http.put(f"/api/ordenes/{oid}/recepcion/puntos/{p['id']}", headers=cab["profesional"],
                 json={"resultado": "cambiar", "nota": "Al 10 %"})
    assert r.status_code == 200 and r.json()["cuenta"]["cambiar"] == 1
    r = http.post(f"/api/ordenes/{oid}/recepcion/puntos/{p['id']}/presupuesto", headers=cab["recepcion"],
                  json={"mano_obra_decimas": 10})
    assert r.status_code == 201 and r.json()["trabajos"][0]["precio_cent"] == 4800
    r = http.post(f"/api/ordenes/{oid}/fotos", headers=cab["recepcion"], json={"contenido_base64": FOTO,
                                                                              "zona": "Puerta"})
    assert r.status_code == 201, r.text
    fid = r.json()["fotos"][0]["id"]
    assert "sha256" not in r.json()["fotos"][0]
    foto = http.get(f"/api/ordenes/{oid}/fotos/{fid}", headers=cab["profesional"])
    assert foto.status_code == 200 and foto.headers["content-type"] == "image/png"
    assert http.patch(f"/api/ordenes/{oid}/recepcion", headers=cab["recepcion"],
                      json={"objetos": "Gafas de sol"}).json()["recepcion"]["objetos"] == "Gafas de sol"
    r = http.post(f"/api/ordenes/{oid}/recepcion/firma", headers=cab["recepcion"], json={"firma_png_base64": FIRMA})
    assert r.status_code == 201 and r.json()["integro"] and "huella SHA-256" in r.json()["documento"]
    assert http.delete(f"/api/ordenes/{oid}/fotos/{fid}", headers=cab["recepcion"]).status_code == 400
    assert http.get(f"/api/ordenes/{oid}/recepcion/documento", headers=cab["profesional"]).json()["integro"]
    acciones = {f[0] for f in conn.execute("SELECT accion FROM acceso_ficha WHERE cliente_id = 1")}
    assert acciones == {"ver", "cambiar"}
    assert http.get("/api/recepciones", headers=cab["profesional"]).json()["recepciones"][0]["firmada"]
    assert http.get("/api/ordenes/999/recepcion", headers=cab["admin"]).status_code == 404
    conn.close()


def test_api_la_plantilla_la_cambia_el_jefe_y_anular_recepcion_o_jefe(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    r = http.get("/api/recepcion/plantilla", headers=cab["profesional"])
    assert r.status_code == 200 and len(r.json()["puntos"]) > 10 and "Gestión" in r.json()["nota"]
    nuevo = {"grupo": "Frenos", "nombre": "Freno de mano"}
    assert http.post("/api/recepcion/plantilla", headers=cab["recepcion"], json=nuevo).status_code == 403
    r = http.post("/api/recepcion/plantilla", headers=cab["admin"], json=nuevo)
    assert r.status_code == 201
    pid = r.json()["id"]
    r = http.patch(f"/api/recepcion/plantilla/{pid}", headers=cab["admin"], json={"activo": False})
    assert next(p for p in r.json()["puntos"] if p["id"] == pid)["activo"] == 0
    assert http.patch(f"/api/recepcion/plantilla/{pid}", headers=cab["profesional"],
                      json={"activo": True}).status_code == 403
    vid = http.post("/api/clientes/1/vehiculos", headers=cab["recepcion"], json={
        "matricula": "0000AEI", "marca": "Marca", "modelo": "Modelo"}).json()["id"]
    oid = http.post(f"/api/vehiculos/{vid}/recepcion", headers=cab["recepcion"], json={
        "km": 1000, "motivo": "Revisión"}).json()["id"]
    assert http.post(f"/api/ordenes/{oid}/anular", headers=cab["profesional"],
                     json={"nota": "Equivocada"}).status_code == 403
    r = http.post(f"/api/ordenes/{oid}/anular", headers=cab["recepcion"], json={"nota": "Equivocada"})
    assert r.status_code == 200 and r.json()["orden"]["estado"] == "anulada"
    conn.close()


def test_la_recepcion_es_solo_del_taller(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path, "peluqueria")
    assert http.get("/api/recepcion/plantilla", headers=cab["admin"]).status_code == 403
    assert http.get("/api/recepciones", headers=cab["admin"]).status_code == 403
    assert http.post("/api/ordenes/1/fotos", headers=cab["admin"], json={"contenido_base64": FOTO}).status_code == 403
    assert not conn.execute("SELECT 1 FROM inspeccion_punto").fetchone()
    conn.close()


# --- Demo y web -------------------------------------------------------------------------------------------------

def test_la_demo_del_taller_trae_una_recepcion_firmada_y_otra_a_medias(tmp_path):
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "taller", ahora=datetime(2026, 12, 11, 10, 0), carpeta_archivos=tmp_path)
    # Las dos recepciones de hoy (desde T5 la demo trae también órdenes de días anteriores en otros estados).
    ordenes = [f[0] for f in conn.execute("SELECT id FROM orden WHERE entrada LIKE '2026-12-11%' ORDER BY id")]
    assert len(ordenes) == 2
    firmada, a_medias = (recepcion.ver(conn, x) for x in ordenes)
    assert firmada["recepcion"]["firmada"] and recepcion.verificar(conn, ordenes[0], tmp_path)
    assert firmada["cuenta"]["sin_revisar"] == 0 and firmada["cuenta"]["cambiar"] >= 1 and firmada["trabajos"]
    assert len(firmada["fotos"]) == 2
    assert not a_medias["recepcion"]["firmada"] and a_medias["cuenta"]["sin_revisar"] > 0
    for (vid,) in conn.execute("SELECT id FROM vehiculo"):  # las lecturas siguen subiendo
        serie = [k["km"] for k in vehiculos.kms(conn, vid)]
        assert serie == sorted(serie)


def test_la_web_tiene_la_recepcion_en_la_tablet():
    from pathlib import Path

    web = Path(app_mod.__file__).parent / "web"
    js = (web / "app.js").read_text(encoding="utf-8")
    for trozo in ("function dialogoRecepcionNueva(", "async function pantallaRecepcion(",
                  "function verDocumentoRecepcion(", "async function vistaInspeccion(", "function nivelCombustible(",
                  '"Recibir el coche"', '"Firmar la recepción"', '"El cliente no está para firmar"',
                  '["inspeccion", "Inspección"]', '"Al presupuesto"', 'capture: "environment"'):
        assert trozo in js, trozo
    css = (web / "app.css").read_text(encoding="utf-8")
    assert ".botones-punto" in css and ".nivel-combustible" in css
