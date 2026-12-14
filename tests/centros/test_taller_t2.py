"""T2 (12/12/2026): ficha del vehículo, búsqueda por matrícula e importar vehículos (TA10 de TERMINADO.md).

Se comprueba la ficha (matrícula o bastidor, marca, modelo, kilómetros y dueño, que cambia sin perder la historia),
que los kilómetros no se cambian ni se borran (se corrigen), la búsqueda por matrícula desde el buscador de arriba,
la importación de vehículos con su vista previa y su deshacer, la exportación y la demo. El formato de la matrícula
no se comprueba (no se ha leído la norma de matriculación) y no se consulta nada fuera del programa. Nada de esto
toca el RD 1457/1986: el contenido legal del presupuesto y del resguardo llega con T4. Taller, clientes y
matrículas inventados («Talleres Ejemplo», 0000AEI…).
"""

import base64
import io
import sqlite3
import zipfile
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import db, demo, exportar, importar, perfiles, vehiculos
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def taller():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "taller", hoy=HOY)
    return conn


def _persona(conn, rol="recepcion"):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()[0]


def _alta(conn, cliente=1, momento=MOMENTO, **datos):
    base = {"matricula": "0000AEI", "marca": "Marca Inventada", "modelo": "Modelo Ejemplo"}
    return vehiculos.crear(conn, cliente, {**base, **datos}, _persona(conn), momento=momento)


def _orden(conn, vid, cliente=1, numero="OR-2027-0001"):
    return conn.execute("INSERT INTO orden (numero, vehiculo_id, cliente_id, entrada, persona_id, creado)"
                        " VALUES (?, ?, ?, ?, ?, ?)", (numero, vid, cliente, f"{DIA}T09:00:00", _persona(conn),
                                                       f"{DIA}T09:00:00")).lastrowid


# --- Ficha del vehículo ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("escrita", ["0000 aei", "0000-AEI", "0000.aei", " 0000aei "])
def test_la_matricula_se_guarda_en_mayusculas_sin_espacios_guiones_ni_puntos(taller, escrita):
    vid = _alta(taller, matricula=escrita)
    assert taller.execute("SELECT matricula FROM vehiculo WHERE id = ?", (vid,)).fetchone()[0] == "0000AEI"


def test_el_formato_de_la_matricula_no_se_comprueba_solo_letras_y_cifras(taller):
    # Sin norma leída, cualquier combinación de letras y cifras vale (una extranjera, una antigua, una de pruebas).
    for m in ("X1", "AB1234CD", "ZZ999"):
        _alta(taller, matricula=m)
    with pytest.raises(DatoNoValido, match="sin tildes ni Ñ"):
        _alta(taller, matricula="0000ÑEI")
    with pytest.raises(DatoNoValido, match="como mucho 12"):
        _alta(taller, matricula="0000AEI0000AEI")


def test_un_vehiculo_lleva_matricula_o_bastidor_marca_y_modelo(taller):
    with pytest.raises(DatoNoValido, match="matrícula o el bastidor"):
        _alta(taller, matricula=None)
    with pytest.raises(DatoNoValido, match="la marca"):
        _alta(taller, marca=" ")
    with pytest.raises(DatoNoValido, match="el modelo"):
        _alta(taller, modelo="")
    vid = _alta(taller, matricula=None, bastidor="demo-0000-0000-00001")
    assert taller.execute("SELECT bastidor FROM vehiculo WHERE id = ?", (vid,)).fetchone()[0] == "DEMO0000000000001"
    with pytest.raises(NoEncontrado):
        _alta(taller, cliente=999)


def test_una_matricula_repetida_dice_de_quien_es_el_coche(taller):
    _alta(taller, cliente=2)
    with pytest.raises(DatoNoValido, match="ya es de otro vehículo: 0000AEI · Marca Inventada Modelo Ejemplo, de"
                                           " Cliente Inventado Dos"):
        _alta(taller, cliente=1, matricula="0000-aei")
    _alta(taller, cliente=1, matricula=None, bastidor="DEMO1")
    with pytest.raises(DatoNoValido, match="Ese bastidor ya es de otro"):
        _alta(taller, cliente=3, matricula="0000OUA", bastidor="demo1")


def test_al_dar_de_alta_queda_su_primer_dueno_y_sus_kilometros(taller):
    vid = _alta(taller, km="125.400", combustible="diesel", anio=2015)
    f = vehiculos.ficha(taller, vid, HOY)
    assert [(d["cliente_id"], d["desde"], d["hasta"]) for d in f["duenos"]] == [(1, DIA, None)]
    assert f["vehiculo"]["km"] == {"km": 125400, "fecha": DIA}
    assert f["kms"][0]["origen"] == "a_mano"
    assert f["vehiculo"]["combustible_texto"] == "Diésel" and f["vehiculo"]["anio"] == 2015
    assert f["vehiculo"]["dueno"]["nombre"] == "Cliente Inventado Uno"
    with pytest.raises(DatoNoValido, match="El año va de 1900"):
        _alta(taller, matricula="0001AEI", anio=HOY.year + 2)
    with pytest.raises(DatoNoValido, match="combustible"):
        _alta(taller, matricula="0001AEI", combustible="carbon")


def test_la_ficha_no_cambia_de_dueno_ni_de_kilometros_por_la_puerta_de_atras(taller):
    vid = _alta(taller)
    with pytest.raises(DatoNoValido, match="Cambiar de dueño"):
        vehiculos.cambiar(taller, vid, {"cliente_id": 2}, HOY)
    with pytest.raises(DatoNoValido, match="Apuntar kilómetros"):
        vehiculos.cambiar(taller, vid, {"km": 10}, HOY)
    with pytest.raises(DatoNoValido, match="matrícula o bastidor"):
        vehiculos.cambiar(taller, vid, {"matricula": ""}, HOY)
    vehiculos.cambiar(taller, vid, {"matricula": "0000 OUA", "color": "Gris plata", "proxima_itv": "2027-02-01"}, HOY)
    v = vehiculos.ficha(taller, vid, HOY)["vehiculo"]
    assert (v["matricula"], v["color"], v["proxima_itv"]) == ("0000OUA", "Gris plata", "2027-02-01")


def test_itv_y_revision_se_apuntan_a_mano_y_la_ficha_avisa(taller):
    vid = _alta(taller, proxima_itv="2027-01-05", proxima_revision="2027-02-05")
    v = vehiculos.ficha(taller, vid, HOY)["vehiculo"]
    assert v["itv_aviso"] == "pasada" and v["revision_aviso"] == "pronto"  # 25 días: dentro de los 30 de aviso
    vehiculos.cambiar(taller, vid, {"proxima_revision": "2027-06-01", "proxima_itv": None}, HOY)
    v = vehiculos.ficha(taller, vid, HOY)["vehiculo"]
    assert v["itv_aviso"] is None and v["revision_aviso"] == "al_dia"
    with pytest.raises(DatoNoValido, match="no es válida"):
        vehiculos.cambiar(taller, vid, {"proxima_itv": "01/02/2027"}, HOY)


def test_baja_sin_borrar_y_no_con_una_orden_abierta(taller):
    vid = _alta(taller)
    oid = _orden(taller, vid)
    with pytest.raises(DatoNoValido, match="Tiene abierta la orden OR-2027-0001"):
        vehiculos.cambiar(taller, vid, {"baja": "vendido"}, HOY)
    persona = _persona(taller)
    taller.execute("INSERT INTO orden_estado (orden_id, desde, hasta, persona_id, momento)"
                   " VALUES (?, 'recepcion', 'anulada', ?, ?)", (oid, persona, f"{DIA}T10:00:00"))
    taller.execute("UPDATE orden SET estado = 'anulada' WHERE id = ?", (oid,))
    vehiculos.cambiar(taller, vid, {"baja": "desguace"}, HOY)
    v = vehiculos.ficha(taller, vid, HOY)["vehiculo"]
    assert (v["baja"], v["baja_fecha"], v["baja_texto"]) == ("desguace", DIA, "Desguace")
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM vehiculo WHERE id = ?", (vid,))
    vehiculos.cambiar(taller, vid, {"baja": None}, HOY)  # vuelve a estar de alta
    assert vehiculos.ficha(taller, vid, HOY)["vehiculo"]["baja_fecha"] is None
    with pytest.raises(DatoNoValido, match="motivo de la baja"):
        vehiculos.cambiar(taller, vid, {"baja": "robado"}, HOY)


# --- Dueños ------------------------------------------------------------------------------------------------------

def test_cambiar_de_dueno_deja_la_historia_y_las_ordenes_del_anterior(taller):
    vid = _alta(taller, momento=datetime(2026, 3, 1, 9, 0))
    _orden(taller, vid, cliente=1)
    with pytest.raises(DatoNoValido, match="ya es el dueño"):
        vehiculos.cambiar_dueno(taller, vid, 1, _persona(taller), momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="todavía no ha llegado"):
        vehiculos.cambiar_dueno(taller, vid, 2, _persona(taller), desde="2027-01-12", momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="desde antes"):
        vehiculos.cambiar_dueno(taller, vid, 2, _persona(taller), desde="2026-02-01", momento=MOMENTO)
    vehiculos.cambiar_dueno(taller, vid, 2, _persona(taller), desde="2026-12-20", momento=MOMENTO)
    f = vehiculos.ficha(taller, vid, HOY)
    assert f["vehiculo"]["cliente_id"] == 2
    assert [(d["nombre"], d["desde"], d["hasta"]) for d in f["duenos"]] == [
        ("Cliente Inventado Uno", "2026-03-01", "2026-12-20"), ("Cliente Inventado Dos", "2026-12-20", None)]
    assert [(o["numero"], o["cliente"], o["de_otro_dueno"]) for o in f["ordenes"]] == [
        ("OR-2027-0001", "Cliente Inventado Uno", True)]
    assert [v["id"] for v in vehiculos.de_cliente(taller, 2, HOY)] == [vid]
    assert vehiculos.de_cliente(taller, 1, HOY) == []


# --- Kilómetros --------------------------------------------------------------------------------------------------

def test_los_kilometros_no_se_cambian_ni_se_borran_se_corrigen(taller):
    vid = _alta(taller)
    p = _persona(taller)
    k1 = vehiculos.apuntar_km(taller, vid, p, 120000, fecha="2026-06-01", momento=MOMENTO)
    vehiculos.apuntar_km(taller, vid, p, 131000, fecha="2026-12-01", momento=MOMENTO)
    with pytest.raises(sqlite3.IntegrityError, match="no se cambian"):
        taller.execute("UPDATE vehiculo_km SET km = 1 WHERE id = ?", (k1,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM vehiculo_km WHERE id = ?", (k1,))
    vehiculos.apuntar_km(taller, vid, p, 121000, corrige_id=k1, momento=MOMENTO)
    assert [k["km"] for k in vehiculos.kms(taller, vid)] == [121000, 131000]  # la corregida ya no sale
    with pytest.raises(DatoNoValido, match="ya está corregida"):
        vehiculos.apuntar_km(taller, vid, p, 122000, corrige_id=k1, momento=MOMENTO)
    otro = _alta(taller, matricula="0001AEI")
    with pytest.raises(NoEncontrado, match="no es de este vehículo"):
        vehiculos.apuntar_km(taller, otro, p, 1, corrige_id=k1, momento=MOMENTO)


def test_menos_kilometros_que_la_lectura_anterior_pide_una_nota(taller):
    vid = _alta(taller, km=150000, momento=datetime(2026, 12, 1, 9, 0))
    with pytest.raises(DatoNoValido, match=r"menos kilómetros que la lectura anterior \(150\.000 km"):
        vehiculos.apuntar_km(taller, vid, _persona(taller), 1200, momento=MOMENTO)
    vehiculos.apuntar_km(taller, vid, _persona(taller), 1200, nota="Cuadro cambiado en otro taller",
                         momento=MOMENTO)
    assert vehiculos.ficha(taller, vid, HOY)["vehiculo"]["km"]["km"] == 1200
    with pytest.raises(DatoNoValido, match="todavía no ha llegado"):
        vehiculos.apuntar_km(taller, vid, _persona(taller), 1300, fecha="2027-01-12", momento=MOMENTO)
    with pytest.raises(DatoNoValido, match="entre 0 y 3.000.000"):
        vehiculos.apuntar_km(taller, vid, _persona(taller), 3_000_001, momento=MOMENTO)


# --- Búsqueda por matrícula --------------------------------------------------------------------------------------

def test_busqueda_por_trozo_de_matricula_o_bastidor_sin_importar_como_se_escriba(taller):
    a = _alta(taller, matricula="1234AEI", cliente=1)
    b = _alta(taller, matricula="9123OUA", cliente=2, bastidor="DEMO000012345")
    c = _alta(taller, matricula="1234OUE", cliente=3)
    vehiculos.cambiar(taller, c, {"baja": "vendido"}, HOY)
    # b, por su bastidor; el de baja, al final y sin quitarlo.
    assert [v["id"] for v in vehiculos.buscar(taller, "1234")] == [a, b, c]
    assert [v["id"] for v in vehiculos.buscar(taller, "123")] == [a, b, c]
    assert [v["id"] for v in vehiculos.buscar(taller, "1234 aei")] == [a]
    assert [v["id"] for v in vehiculos.buscar(taller, "1234-a")] == [a]
    assert [v["id"] for v in vehiculos.buscar(taller, "12345")] == [b]  # por el bastidor
    assert vehiculos.buscar(taller, "1") == [] and vehiculos.buscar(taller, " - ") == []
    r = vehiculos.buscar(taller, "1234AEI")[0]
    assert r["dueno"] == "Cliente Inventado Uno" and r["descripcion"] == "1234AEI · Marca Inventada Modelo Ejemplo"


def test_los_que_empiezan_por_lo_buscado_van_antes(taller):
    medio = _alta(taller, matricula="9123AEI")
    principio = _alta(taller, matricula="1230AEI")
    assert [v["id"] for v in vehiculos.buscar(taller, "123")] == [principio, medio]


# --- API ---------------------------------------------------------------------------------------------------------

def _http(monkeypatch, sector="taller"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=HOY)
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return conn, http, cab


@pytest.fixture
def http_taller(monkeypatch):
    conn, http, cab = _http(monkeypatch)
    yield conn, http, cab
    conn.close()


def test_api_alta_ficha_y_cambios_con_rastro_en_los_accesos(http_taller):
    conn, http, cab = http_taller
    r = http.post("/api/clientes/1/vehiculos", headers=cab["recepcion"], json={
        "matricula": "0000 aei", "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 98000,
        "combustible": "gasolina", "proxima_itv": "2027-01-30"})
    assert r.status_code == 201, r.text
    vid = r.json()["id"]
    assert r.json()["vehiculos"][0]["matricula"] == "0000AEI"
    ficha = http.get(f"/api/vehiculos/{vid}", headers=cab["profesional"]).json()  # el mecánico la ve
    assert ficha["vehiculo"]["itv_aviso"] == "pronto" and ficha["vehiculo"]["km"]["km"] == 98000
    assert ficha["combustibles"]["diesel"] == "Diésel"
    r = http.post(f"/api/vehiculos/{vid}/km", headers=cab["profesional"], json={"km": 99100})
    assert r.status_code == 201 and r.json()["vehiculo"]["km"]["km"] == 99100
    r = http.patch(f"/api/vehiculos/{vid}", headers=cab["recepcion"], json={"color": "Rojo"})
    assert r.status_code == 200 and r.json()["vehiculo"]["color"] == "Rojo"
    assert http.patch(f"/api/vehiculos/{vid}", headers=cab["recepcion"], json={"km": 1}).status_code == 400
    acciones = [tuple(f) for f in conn.execute("SELECT accion, cliente_id FROM acceso_ficha WHERE cliente_id = 1"
                                               " ORDER BY id")]
    assert acciones == [("cambiar", 1), ("ver", 1), ("cambiar", 1), ("cambiar", 1)]
    assert http.get("/api/vehiculos/999", headers=cab["admin"]).status_code == 404


def test_api_cambio_de_dueno_solo_recepcion_o_jefe_y_queda_en_los_dos(http_taller):
    conn, http, cab = http_taller
    vid = http.post("/api/clientes/1/vehiculos", headers=cab["recepcion"], json={
        "matricula": "0000AEI", "marca": "Marca Inventada", "modelo": "Modelo Ejemplo"}).json()["id"]
    r = http.post(f"/api/vehiculos/{vid}/dueno", headers=cab["profesional"], json={"cliente_id": 2})
    assert r.status_code == 403
    r = http.post(f"/api/vehiculos/{vid}/dueno", headers=cab["recepcion"], json={"cliente_id": 2})
    assert r.status_code == 201, r.text
    assert r.json()["vehiculo"]["dueno"]["nombre"] == "Cliente Inventado Dos"
    assert len(r.json()["duenos"]) == 2
    quien = {f[0] for f in conn.execute("SELECT cliente_id FROM acceso_ficha WHERE accion = 'cambiar'")}
    assert {1, 2} <= quien


def test_el_buscador_de_arriba_encuentra_al_cliente_por_la_matricula(http_taller):
    _, http, cab = http_taller
    vid = http.post("/api/clientes/3/vehiculos", headers=cab["recepcion"], json={
        "matricula": "4321AEI", "marca": "Marca Inventada", "modelo": "Modelo Ejemplo"}).json()["id"]
    r = http.get("/api/clientes?q=4321 aei", headers=cab["recepcion"]).json()["clientes"]
    assert r[0]["id"] == 3 and r[0]["vehiculos"][0]["id"] == vid
    assert r[0]["vehiculos"][0]["descripcion"] == "4321AEI · Marca Inventada Modelo Ejemplo"
    r = http.get("/api/clientes?q=Inventado", headers=cab["recepcion"]).json()["clientes"]
    assert len(r) == 5 and not any("vehiculos" in c for c in r)  # por nombre, igual que siempre
    r = http.get("/api/vehiculos?q=4321", headers=cab["profesional"]).json()["vehiculos"]
    assert [v["id"] for v in r] == [vid]


def test_los_vehiculos_son_solo_del_taller(monkeypatch):
    conn, http, cab = _http(monkeypatch, "peluqueria")
    assert http.get("/api/vehiculos?q=0000", headers=cab["admin"]).status_code == 403
    assert http.post("/api/clientes/1/vehiculos", headers=cab["admin"], json={
        "matricula": "0000AEI", "marca": "Marca", "modelo": "Modelo"}).status_code == 403
    r = http.get("/api/clientes?q=Inventado", headers=cab["admin"]).json()["clientes"]
    assert len(r) == 5 and not any("vehiculos" in c for c in r)
    conn.close()


# --- Importar ----------------------------------------------------------------------------------------------------

def _b64(texto: str) -> str:
    return base64.b64encode(texto.encode("utf-8")).decode()


# Lo que sacaría el programa anterior de un taller: dueño y coche en la misma fila, títulos a su manera.
CSV_COCHES = (
    "Propietario;Teléfono;Matrícula;Nº bastidor;Marca;Modelo;Combustible;Año;Km;Fecha ITV\n"
    "Cliente Inventado Uno;600000001;1111 AEI;;Marca Inventada;Modelo Uno;Gasóleo A;2012;145.300;15/03/2027\n"
    "Cliente Inventado Dos;;2222-AEI;DEMO000000000002;Marca Inventada;Modelo Dos;Híbrido enchufable;2021;32000;\n"
    "Cliente Inventado Uno;;1111AEI;;Marca Inventada;Repetido en el archivo;;;;\n"
    "Nadie Inventado;;3333AEI;;Marca Inventada;Sin dueño;;;;\n"
    "Cliente Inventado Tres;;;;Marca Inventada;Sin matrícula ni bastidor;;;;\n"
    "Cliente Inventado Tres;;4444AEI;;Marca Inventada;Combustible raro;Carbón;;;\n"
    "Cliente Inventado Cuatro;;0000OUA;;Marca Inventada;Ya estaba;;;;\n"
)


def _perfil():
    return perfiles.cargar("taller")


def _columnas(conn):
    a = importar.analizar(_b64(CSV_COCHES), "coches.csv", perfil=_perfil())
    return a, a["sugerencias"]["vehiculos"]


def test_importar_vehiculos_reconoce_las_columnas_y_solo_sale_en_el_taller(taller):
    a, col = _columnas(taller)
    assert a["tipo_probable"] == "vehiculos"
    assert col == {"cliente": 0, "telefono": 1, "matricula": 2, "bastidor": 3, "marca": 4, "modelo": 5,
                   "combustible": 6, "anio": 7, "km": 8, "proxima_itv": 9}
    pelu = importar.analizar(_b64(CSV_COCHES), "coches.csv", perfil=perfiles.cargar("peluqueria"))
    assert "vehiculos" not in pelu["campos"] and "vehiculos" not in pelu["sugerencias"]
    filas = importar.leer(_b64(CSV_COCHES), "coches.csv")["filas"]
    with pytest.raises(DatoNoValido, match="Elige qué vas a importar"):
        importar.vista(taller, "vehiculos", filas, col, perfil=perfiles.cargar("peluqueria"))
    with pytest.raises(DatoNoValido, match="Matrícula o Bastidor"):
        importar.vista(taller, "vehiculos", filas, {k: v for k, v in col.items() if k not in ("matricula", "bastidor")},
                       perfil=_perfil())


def test_vista_previa_de_vehiculos_fila_a_fila(taller):
    _alta(taller, cliente=4, matricula="0000OUA")
    _, col = _columnas(taller)
    filas = importar.leer(_b64(CSV_COCHES), "coches.csv")["filas"]
    v = importar.vista(taller, "vehiculos", filas, col, perfil=_perfil(), ahora=f"{DIA}T09:00:00")
    estados = {f["fila"]: (f["estado"], f.get("motivo", "")) for f in v["filas"]}
    assert estados[2][0] == estados[3][0] == "nueva"
    assert estados[4] == ("repetida", "Repetido en el archivo (fila 2).")
    assert estados[5][0] == "error" and "No hay ningún cliente «Nadie Inventado»" in estados[5][1]
    assert estados[6] == ("error", "Falta la matrícula o el bastidor.")
    assert estados[7][0] == "error" and "Combustible: «Carbón»" in estados[7][1]
    assert estados[8] == ("repetida", "Ya hay un vehículo con esa matrícula.")
    nueva = next(f for f in v["filas"] if f["fila"] == 2)["datos"]
    assert (nueva["matricula"], nueva["combustible"], nueva["km"], nueva["proxima_itv"]) == (
        "1111AEI", "diesel", 145300, "2027-03-15")
    assert next(f for f in v["filas"] if f["fila"] == 3)["datos"]["combustible"] == "hibrido"
    assert taller.execute("SELECT COUNT(*) FROM vehiculo").fetchone()[0] == 1  # la vista no guarda nada


def test_importar_y_deshacer_vehiculos(taller):
    _, col = _columnas(taller)
    filas = importar.leer(_b64(CSV_COCHES), "coches.csv")["filas"]
    admin = _persona(taller, "admin")
    r = importar.importar(taller, "vehiculos", filas, col, "coches.csv", admin, perfil=_perfil(),
                          ahora=f"{DIA}T09:00:00")
    assert (r["creadas"], r["repetidas"], r["errores"]) == (3, 1, 3)  # aquí no hay ningún 0000OUA de antes
    uno = taller.execute("SELECT id FROM vehiculo WHERE matricula = '1111AEI'").fetchone()[0]
    dos = taller.execute("SELECT id FROM vehiculo WHERE matricula = '2222AEI'").fetchone()[0]
    f = vehiculos.ficha(taller, uno, HOY)
    assert f["kms"][0]["origen"] == "importado" and f["vehiculo"]["km"]["km"] == 145300
    assert f["duenos"][0]["cliente_id"] == 1
    # El de «dos» se usa en el programa (le apuntan kilómetros): al deshacer, se queda.
    vehiculos.apuntar_km(taller, dos, admin, 33000, momento=MOMENTO)
    d = importar.deshacer(taller, r["id"], admin)
    assert d["quitadas"] == 2 and d["se_quedan"] == ["2222AEI · Marca Inventada Modelo Dos"]
    assert not taller.execute("SELECT 1 FROM vehiculo WHERE id = ?", (uno,)).fetchone()
    assert not taller.execute("SELECT 1 FROM vehiculo_km WHERE vehiculo_id = ?", (uno,)).fetchone()
    assert taller.execute("SELECT 1 FROM vehiculo WHERE id = ?", (dos,)).fetchone()
    # Deshecha la importación, el que se quedó vuelve a no poder borrarse.
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM vehiculo WHERE id = ?", (dos,))


def test_deshacer_no_quita_un_vehiculo_importado_con_orden_ni_con_otro_dueno(taller):
    _, col = _columnas(taller)
    filas = importar.leer(_b64(CSV_COCHES), "coches.csv")["filas"]
    admin = _persona(taller, "admin")
    r = importar.importar(taller, "vehiculos", filas, col, "coches.csv", admin, perfil=_perfil(),
                          ahora=f"{DIA}T09:00:00")
    uno = taller.execute("SELECT id FROM vehiculo WHERE matricula = '1111AEI'").fetchone()[0]
    dos = taller.execute("SELECT id FROM vehiculo WHERE matricula = '2222AEI'").fetchone()[0]
    _orden(taller, uno)
    vehiculos.cambiar_dueno(taller, dos, 3, admin, momento=MOMENTO)
    # Con una orden, ni siquiera a mano se puede borrar aunque la importación siga sin deshacer.
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM vehiculo WHERE id = ?", (uno,))
    d = importar.deshacer(taller, r["id"], admin)
    assert d["quitadas"] == 1 and sorted(d["se_quedan"]) == ["1111AEI · Marca Inventada Modelo Uno",
                                                             "2222AEI · Marca Inventada Modelo Dos"]


def test_la_api_importa_vehiculos_solo_en_el_taller(http_taller, monkeypatch):
    conn, http, cab = http_taller
    a = http.post("/api/importar/analizar", headers=cab["admin"],
                  json={"nombre": "coches.csv", "contenido_base64": _b64(CSV_COCHES)}).json()
    assert a["tipo_probable"] == "vehiculos" and "vehiculos" in a["campos"]
    r = http.post("/api/importar", headers=cab["admin"], json={
        "nombre": "coches.csv", "contenido_base64": _b64(CSV_COCHES), "tipo": "vehiculos",
        "columnas": a["sugerencias"]["vehiculos"]})
    assert r.status_code == 201, r.text
    assert r.json()["creadas"] == 3  # en la demo sencilla no hay ningún 0000OUA
    _, otro, cab2 = _http(monkeypatch, "peluqueria")
    r = otro.post("/api/importar/vista", headers=cab2["admin"], json={
        "nombre": "coches.csv", "contenido_base64": _b64(CSV_COCHES), "tipo": "vehiculos",
        "columnas": a["sugerencias"]["vehiculos"]})
    assert r.status_code == 400


# --- Migración, exportación y demo -------------------------------------------------------------------------------

def test_migracion_33_conserva_las_importaciones_de_antes():
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    for numero, ruta in db.migraciones():
        if numero > 32:
            break
        sql = ruta.read_text(encoding="utf-8")
        if sql.startswith(db.SIN_CLAVES_AJENAS):
            db._migrar_rehaciendo_tablas(conn, sql, numero)
        else:
            conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {numero};\nCOMMIT;")
    conn.execute("INSERT INTO centro (id, nombre, sector, creado) VALUES (1, 'Taller Inventado', 'taller', 'x')")
    conn.execute("INSERT INTO persona (id, nombre, rol, pin_hash) VALUES (1, 'Jefa', 'admin', 'x')")
    conn.execute("INSERT INTO cliente (id, nombre, creado) VALUES (1, 'Cliente Inventado', 'x')")
    conn.execute("INSERT INTO importacion (id, tipo, archivo, persona_id, momento, filas, creadas, repetidas, errores)"
                 " VALUES (1, 'clientes', 'viejo.csv', 1, 'x', 1, 1, 0, 0)")
    conn.execute("INSERT INTO importacion_alta VALUES (1, 'cliente', 1)")
    assert db.migrar(conn) >= 33
    assert tuple(conn.execute("SELECT tipo, archivo FROM importacion").fetchone()) == ("clientes", "viejo.csv")
    assert tuple(conn.execute("SELECT * FROM importacion_alta").fetchone()) == (1, "cliente", 1)
    conn.execute("INSERT INTO importacion (tipo, archivo, persona_id, momento, filas, creadas, repetidas, errores)"
                 " VALUES ('vehiculos', 'coches.csv', 1, 'x', 1, 1, 0, 0)")


def test_la_exportacion_del_taller_lleva_los_vehiculos_y_se_vuelve_a_importar(taller):
    _alta(taller, cliente=2, km=87000, combustible="electrico", proxima_itv="2027-05-02")
    admin = _persona(taller, "admin")
    _, contenido = exportar.exportar(taller, admin, con_vehiculos=True)
    z = zipfile.ZipFile(io.BytesIO(contenido))
    hoja = z.read("vehiculos.csv").decode("utf-8-sig")
    assert "0000AEI" in hoja and "87000" in hoja and "Eléctrico" in hoja and "02/05/2027" in hoja
    assert "vehiculos.csv" in z.read("LEEME.txt").decode("utf-8")
    assert "vehiculo_km" in z.read("centro.json").decode("utf-8")
    # La misma hoja, en otro taller: entra con los mismos datos (el dueño ya está por la demo).
    otro = db.abrir(":memory:")
    demo.crear_demo(otro, "taller", hoy=HOY)
    datos = base64.b64encode(z.read("vehiculos.csv")).decode()
    a = importar.analizar(datos, "vehiculos.csv", perfil=_perfil())
    assert a["tipo_probable"] == "vehiculos"
    filas = importar.leer(datos, "vehiculos.csv")["filas"]
    r = importar.importar(otro, "vehiculos", filas, a["sugerencias"]["vehiculos"], "vehiculos.csv",
                          _persona(otro, "admin"), perfil=_perfil(), ahora=f"{DIA}T09:00:00")
    assert r["creadas"] == 1
    v = vehiculos.ficha(otro, otro.execute("SELECT id FROM vehiculo").fetchone()[0], HOY)["vehiculo"]
    assert (v["matricula"], v["combustible"], v["km"]["km"], v["proxima_itv"], v["cliente_id"]) == (
        "0000AEI", "electrico", 87000, "2027-05-02", 2)
    _, sin = exportar.exportar(taller, admin)
    assert "vehiculos.csv" not in zipfile.ZipFile(io.BytesIO(sin)).namelist()


def test_la_demo_completa_del_taller_trae_coches_creibles():
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "taller", ahora=datetime(2026, 12, 11, 10, 0))
    n, con_matricula, bajas = conn.execute(
        "SELECT COUNT(*), COUNT(matricula), SUM(baja IS NOT NULL) FROM vehiculo").fetchone()
    clientes = conn.execute("SELECT COUNT(*) FROM cliente").fetchone()[0]
    assert n > clientes and con_matricula < n and bajas == 1
    assert not conn.execute("SELECT 1 FROM cliente c WHERE NOT EXISTS"
                            " (SELECT 1 FROM vehiculo_dueno d WHERE d.cliente_id = c.id)").fetchone()
    assert conn.execute("SELECT COUNT(*) FROM vehiculo WHERE id IN (SELECT vehiculo_id FROM vehiculo_dueno"
                        " GROUP BY vehiculo_id HAVING COUNT(*) = 2)").fetchone()[0] == 1
    hoy = date(2026, 12, 11)
    avisos = [vehiculos.ficha(conn, f[0], hoy)["vehiculo"]["itv_aviso"]
              for f in conn.execute("SELECT id FROM vehiculo")]
    assert {"pasada", "pronto"} <= set(avisos)
    # Matrículas inventadas: llevan vocales y no se repiten; los bastidores empiezan por DEMO.
    for (m,) in conn.execute("SELECT matricula FROM vehiculo WHERE matricula IS NOT NULL"):
        assert any(x in m for x in "AEIOU")
    assert not conn.execute("SELECT 1 FROM vehiculo WHERE bastidor IS NOT NULL AND bastidor NOT LIKE 'DEMO%'")\
        .fetchone()
    # Las lecturas de cada coche van subiendo.
    for (vid,) in conn.execute("SELECT id FROM vehiculo"):
        serie = [k["km"] for k in vehiculos.kms(conn, vid)]
        assert serie == sorted(serie)


def test_la_web_tiene_la_ficha_del_vehiculo_y_busca_por_matricula():
    from pathlib import Path

    web = Path(app_mod.__file__).parent / "web"
    js = (web / "app.js").read_text(encoding="utf-8")
    for trozo in ("function bloqueVehiculos(", "function vistaVehiculo(", "function dialogoVehiculo(",
                  "function dialogoKm(", "function dialogoDueno(", "Buscar cliente o matrícula (atajo /)",
                  '["vehiculos", "Vehículos"]', 'taller: "Vehículos"', "el programa no las calcula"):
        assert trozo in js, trozo
    assert ".placa {" in (web / "app.css").read_text(encoding="utf-8")
