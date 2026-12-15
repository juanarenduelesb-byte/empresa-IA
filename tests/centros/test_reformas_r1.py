"""R1 (14/12/2026): perfil `reformas` del programa de centros (D-051), obras (RE10) y banco de precios (RE8).

Se comprueba el perfil (roles de la empresa de reformas, de la familia de oficios), la migración 0045 (obras que no se
borran y solo cambian de estado dejándolo apuntado; partidas cuyo descompuesto suma el precio), los pasos de la obra y
quién los da, el requisito b) del art. 91.Uno.2.10.º de la Ley 37/1992 (vivienda terminada al menos dos años antes del
inicio de la obra; leído en el BOE en R0, copia en `servicios/oficios/reformas/normativa.md`), la importación del banco
de precios con su vista previa y su deshacer, la exportación, la API con sus permisos (el jefe de obra no ve clientes,
caja ni importes) y la demo. Empresa, clientes, obras y precios inventados («Reformas Ejemplo»).
"""

import base64
import io
import sqlite3
import zipfile
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import banco_precios, db, demo, exportar, importar, obras, perfiles
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def reformas():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "reformas", hoy=HOY)
    return conn


def _persona(conn, rol="recepcion"):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()[0]


def _obra(conn, cliente=1, **datos):
    base = {"nombre": "Reforma de baño", "direccion": "Calle Inventada 1", "tipo": "vivienda_particular"}
    return obras.crear(conn, cliente, {**base, **datos}, _persona(conn), hoy=HOY, momento=MOMENTO)


def _partida(conn, **datos):
    base = {"codigo": "ALB-001", "descripcion": "Tabique inventado", "unidad": "m2", "mano_obra_cent": 1800,
            "material_cent": 950, "maquinaria_cent": 50, "subcontrata_cent": 0}
    return banco_precios.crear(conn, {**base, **datos}, momento=MOMENTO)


# --- Perfil -----------------------------------------------------------------------------------------------------

def test_perfil_reformas_es_de_oficios_con_sus_roles():
    p = perfiles.cargar("reformas")
    assert p.familia == "oficios"
    assert p.roles.model_dump() == {"admin": "Dueño", "recepcion": "Oficina", "profesional": "Jefe de obra"}
    assert "obras" in p.modulos
    # Ni bonos, ni comisiones, ni órdenes de taller: es otro oficio.
    assert not {"bonos", "comisiones", "ordenes", "vehiculos"} & set(p.modulos)
    # Las visitas de la agenda no se cobran; precios de ejemplo marcados.
    assert all(s.precio_cent == 0 and s.precio_ejemplo for s in p.servicios)


def test_solo_reformas_tiene_obras():
    for s in perfiles.sectores():
        assert ("obras" in perfiles.cargar(s).modulos) == (s == "reformas")


# --- Obras: datos -------------------------------------------------------------------------------------------------

def test_una_obra_lleva_nombre_direccion_y_tipo_y_se_numera_por_anio(reformas):
    a = _obra(reformas)
    b = _obra(reformas, nombre="Reforma de cocina")
    numeros = [f[0] for f in reformas.execute("SELECT numero FROM obra ORDER BY id")]
    assert numeros == ["OB-2027-0001", "OB-2027-0002"]
    assert reformas.execute("SELECT estado FROM obra WHERE id = ?", (a,)).fetchone()[0] == "presupuesto"
    with pytest.raises(DatoNoValido, match="el nombre"):
        _obra(reformas, nombre=" ")
    with pytest.raises(DatoNoValido, match="tipo de obra"):
        _obra(reformas, tipo="chalet")
    with pytest.raises(DatoNoValido, match="art. 91.Uno.2.10.º a"):
        _obra(reformas, tipo=None)
    with pytest.raises(NoEncontrado):
        _obra(reformas, cliente=999)
    assert b


def test_sin_direccion_toma_la_fiscal_del_cliente_y_si_no_hay_la_pide(reformas):
    with pytest.raises(DatoNoValido, match="la dirección"):
        _obra(reformas, direccion=None)
    reformas.execute("UPDATE cliente SET fiscal_direccion = 'Avenida Ficticia 8, 2.º B' WHERE id = 1")
    oid = _obra(reformas, direccion="")
    assert reformas.execute("SELECT direccion FROM obra WHERE id = ?", (oid,)).fetchone()[0] == \
        "Avenida Ficticia 8, 2.º B"


def test_codigo_postal_y_fechas(reformas):
    with pytest.raises(DatoNoValido, match="cinco cifras"):
        _obra(reformas, codigo_postal="2800")
    with pytest.raises(DatoNoValido, match="antes del inicio"):
        _obra(reformas, inicio="2027-02-01", fin_previsto="2027-01-31")
    oid = _obra(reformas, codigo_postal=" 28 000 ", inicio="2027-02-01", fin_previsto="2027-03-01")
    assert reformas.execute("SELECT codigo_postal FROM obra WHERE id = ?", (oid,)).fetchone()[0] == "28000"


@pytest.mark.parametrize("escrita, guardada", [("2004", "2004"), ("30/06/2004", "2004-06-30"),
                                               ("2004-06-30", "2004-06-30"), ("1/2/1999", "1999-02-01")])
def test_vivienda_terminada_como_anio_o_fecha(reformas, escrita, guardada):
    oid = _obra(reformas, vivienda_terminada=escrita)
    assert reformas.execute("SELECT vivienda_terminada FROM obra WHERE id = ?", (oid,)).fetchone()[0] == guardada


def test_vivienda_terminada_no_futura_y_solo_en_viviendas(reformas):
    with pytest.raises(DatoNoValido, match="entre 1800 y 2027"):
        _obra(reformas, vivienda_terminada="2030")
    with pytest.raises(DatoNoValido, match="no puede ser futura"):
        _obra(reformas, vivienda_terminada="2027-06-01")
    with pytest.raises(DatoNoValido, match="año"):
        _obra(reformas, vivienda_terminada="hace mucho")
    with pytest.raises(DatoNoValido, match="solo se apunta en las obras en una vivienda"):
        _obra(reformas, tipo="local", vivienda_terminada="2000")
    # Pasar una vivienda a local quita el dato (ya no hace falta para el IVA).
    oid = _obra(reformas, vivienda_terminada="2000")
    obras.cambiar(reformas, oid, {"tipo": "local"}, hoy=HOY)
    assert reformas.execute("SELECT tipo, vivienda_terminada FROM obra WHERE id = ?", (oid,)).fetchone()[:] == \
        ("local", None)
    # La base tampoco lo deja.
    with pytest.raises(sqlite3.IntegrityError):
        reformas.execute("UPDATE obra SET vivienda_terminada = '2000' WHERE id = ?", (oid,))


def test_una_obra_no_se_borra_ni_cambia_de_cliente_ni_de_numero(reformas):
    oid = _obra(reformas)
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        reformas.execute("DELETE FROM obra WHERE id = ?", (oid,))
    with pytest.raises(sqlite3.IntegrityError, match="no cambia de número ni de cliente"):
        reformas.execute("UPDATE obra SET cliente_id = 2 WHERE id = ?", (oid,))
    with pytest.raises(sqlite3.IntegrityError, match="no cambia de número ni de cliente"):
        reformas.execute("UPDATE obra SET numero = 'OB-2027-0099' WHERE id = ?", (oid,))


# --- Obras: estados -----------------------------------------------------------------------------------------------

def test_camino_entero_con_fechas_de_inicio_y_fin_real(reformas):
    oid = _obra(reformas)
    p = _persona(reformas)
    obras.cambiar_estado(reformas, oid, "aceptada", p, hoy=HOY, momento=MOMENTO)
    obras.cambiar_estado(reformas, oid, "en_obra", p, hoy=HOY, momento=MOMENTO)
    assert reformas.execute("SELECT inicio FROM obra WHERE id = ?", (oid,)).fetchone()[0] == DIA
    obras.cambiar_estado(reformas, oid, "parada", p, nota="Esperando material", hoy=HOY, momento=MOMENTO)
    obras.cambiar_estado(reformas, oid, "en_obra", p, hoy=HOY, momento=MOMENTO)
    # El inicio no se mueve al seguir tras una parada.
    assert reformas.execute("SELECT inicio FROM obra WHERE id = ?", (oid,)).fetchone()[0] == DIA
    fin = date(2027, 2, 15)
    obras.cambiar_estado(reformas, oid, "terminada", p, hoy=fin, momento=datetime(2027, 2, 15, 18))
    assert reformas.execute("SELECT fin_real FROM obra WHERE id = ?", (oid,)).fetchone()[0] == "2027-02-15"
    # Vuelve para repasos: deja de estar terminada.
    obras.cambiar_estado(reformas, oid, "en_obra", p, hoy=fin, momento=datetime(2027, 2, 16, 9))
    assert reformas.execute("SELECT fin_real FROM obra WHERE id = ?", (oid,)).fetchone()[0] is None
    obras.cambiar_estado(reformas, oid, "terminada", p, hoy=fin, momento=datetime(2027, 2, 16, 12))
    obras.cambiar_estado(reformas, oid, "cerrada", p, hoy=fin, momento=datetime(2027, 2, 16, 13))
    historia = [(f["desde"], f["hasta"]) for f in reformas.execute(
        "SELECT desde, hasta FROM obra_estado WHERE obra_id = ? ORDER BY id", (oid,))]
    assert historia == [("presupuesto", "aceptada"), ("aceptada", "en_obra"), ("en_obra", "parada"),
                        ("parada", "en_obra"), ("en_obra", "terminada"), ("terminada", "en_obra"),
                        ("en_obra", "terminada"), ("terminada", "cerrada")]
    with pytest.raises(DatoNoValido, match="no puede pasar"):
        obras.cambiar_estado(reformas, oid, "en_obra", p, hoy=fin)


def test_pasos_que_no_existen_y_notas_obligatorias(reformas):
    oid = _obra(reformas)
    p = _persona(reformas)
    with pytest.raises(DatoNoValido, match="no puede pasar"):
        obras.cambiar_estado(reformas, oid, "en_obra", p, hoy=HOY)  # sin aceptar
    with pytest.raises(DatoNoValido, match="por qué"):
        obras.cambiar_estado(reformas, oid, "anulada", p, hoy=HOY)
    with pytest.raises(DatoNoValido, match="futura"):
        obras.cambiar_estado(reformas, oid, "aceptada", p, fecha="2027-01-12", hoy=HOY)
    obras.cambiar_estado(reformas, oid, "anulada", p, nota="El cliente no sigue", hoy=HOY)
    with pytest.raises(DatoNoValido, match="ya no se cambia"):
        obras.cambiar(reformas, oid, {"nombre": "Otra"}, hoy=HOY)


def test_la_base_obliga_a_apuntar_cada_cambio_de_estado(reformas):
    oid = _obra(reformas)
    with pytest.raises(sqlite3.IntegrityError, match="apuntándolo antes"):
        reformas.execute("UPDATE obra SET estado = 'aceptada' WHERE id = ?", (oid,))
    obras.cambiar_estado(reformas, oid, "anulada", _persona(reformas), nota="Prueba", hoy=HOY)
    with pytest.raises(sqlite3.IntegrityError, match="no se cambia"):
        reformas.execute("UPDATE obra_estado SET nota = 'otra' WHERE obra_id = ?", (oid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        reformas.execute("DELETE FROM obra_estado WHERE obra_id = ?", (oid,))
    reformas.execute("INSERT INTO obra_estado (obra_id, desde, hasta, persona_id, momento) VALUES (?, 'anulada',"
                     " 'presupuesto', 1, ?)", (oid, MOMENTO.isoformat()))
    with pytest.raises(sqlite3.IntegrityError, match="cerrada o anulada"):
        reformas.execute("UPDATE obra SET estado = 'presupuesto' WHERE id = ?", (oid,))


def test_quien_da_cada_paso():
    # El jefe de obra mueve la obra en el día a día; aceptar, cerrar, anular y volver atrás, dueño y oficina.
    assert obras.pasos("aceptada", "profesional") == ["en_obra"]
    assert set(obras.pasos("en_obra", "profesional")) == {"parada", "terminada"}
    assert obras.pasos("parada", "profesional") == ["en_obra"]
    assert obras.pasos("presupuesto", "profesional") == []
    assert obras.pasos("terminada", "profesional") == []
    assert set(obras.pasos("terminada", "recepcion")) == {"cerrada", "en_obra"}
    assert set(obras.pasos("presupuesto", "admin")) == {"aceptada", "anulada"}


# --- Ley 37/1992, art. 91.Uno.2.10.º b): dos años desde que terminó la vivienda -------------------------------

@pytest.mark.parametrize("terminada, inicio, esperado", [
    ("2004", "2027-01-11", "cumple"),
    ("2024", "2027-01-11", "cumple"),          # terminó como tarde el 31/12/2024: dos años el 31/12/2026
    ("2025", "2027-01-11", "falta"),           # pudo terminar el 1/1/2025 (cumple) o el 31/12/2025 (no)
    ("2026", "2027-01-11", "no_cumple"),       # como pronto el 1/1/2026: dos años el 1/1/2028
    ("2025-01-11", "2027-01-11", "cumple"),    # «al menos dos años»: el mismo día vale
    ("2025-01-12", "2027-01-11", "no_cumple"),
    ("2024-02-29", "2026-02-28", "no_cumple"),  # del 29 de febrero, al 1 de marzo (prudente)
    ("2024-02-29", "2026-03-01", "cumple"),
])
def test_dos_anios_art_91_uno_2_10_b(terminada, inicio, esperado):
    r = obras.dos_anios(terminada, inicio, "vivienda_particular")
    assert r["estado"] == esperado
    assert "91.Uno.2.10.º b" in r["texto"]


def test_dos_anios_sin_datos_o_sin_vivienda():
    assert obras.dos_anios(None, "2027-01-11", "comunidad")["estado"] == "falta"
    assert obras.dos_anios("2000", None, "vivienda_alquilada")["estado"] == "falta"
    for tipo in ("local", "otra_constructora"):
        assert obras.dos_anios(None, "2027-01-11", tipo)["estado"] == "no_aplica"
    # Los tres tipos de vivienda son los del 91.Uno.2.10.º a): particular, comunidad y alquilada como habitual.
    assert set(obras.VIVIENDAS) == {"vivienda_particular", "comunidad", "vivienda_alquilada"}


def test_lista_por_estado_y_texto_y_obras_retrasadas(reformas):
    a = _obra(reformas, nombre="Reforma de baño", fin_previsto="2027-01-05", inicio="2027-01-01")
    b = _obra(reformas, cliente=2, nombre="Pintura", municipio="Pueblo Inventado")
    p = _persona(reformas)
    obras.cambiar_estado(reformas, a, "aceptada", p, hoy=HOY)
    obras.cambiar_estado(reformas, a, "en_obra", p, hoy=HOY)
    obras.cambiar_estado(reformas, b, "anulada", p, nota="No sigue", hoy=HOY)
    assert [o["id"] for o in obras.lista(reformas, "abiertas", hoy=HOY)] == [a]
    assert {o["id"] for o in obras.lista(reformas, None, hoy=HOY)} == {a, b}
    assert [o["id"] for o in obras.lista(reformas, None, q="pueblo", hoy=HOY)] == [b]
    assert obras.lista(reformas, "en_obra", hoy=HOY)[0]["retrasada"] is True
    with pytest.raises(DatoNoValido):
        obras.lista(reformas, "rota")


# --- Banco de precios ---------------------------------------------------------------------------------------------

def test_el_descompuesto_suma_el_precio(reformas):
    pid = _partida(reformas)
    p = banco_precios.ver(reformas, pid)
    assert p["precio_cent"] == 2800 and p["unidad"] == "m²" and p["con_descompuesto"]
    assert p["material_bp"] == round(950 * 10000 / 2800)
    with pytest.raises(DatoNoValido, match="suma 28,00 € y el precio es 30,00 €"):
        _partida(reformas, codigo="ALB-002", precio_cent=3000)
    # La base tampoco deja un descompuesto que no suma.
    with pytest.raises(sqlite3.IntegrityError):
        reformas.execute("UPDATE partida SET material_cent = 1 WHERE id = ?", (pid,))
    with pytest.raises(sqlite3.IntegrityError):
        reformas.execute("UPDATE partida SET maquinaria_cent = NULL WHERE id = ?", (pid,))


def test_partida_sin_descompuesto_y_partes_que_faltan(reformas):
    pid = banco_precios.crear(reformas, {"codigo": "FON-9", "descripcion": "Mampara", "unidad": "ud",
                                         "precio_cent": 42000})
    p = banco_precios.ver(reformas, pid)
    assert not p["con_descompuesto"] and p["material_bp"] is None
    assert banco_precios.resumen(reformas)["sin_descompuesto"] == 1
    # Con una parte escrita, las demás son 0.
    pid = banco_precios.crear(reformas, {"codigo": "SUB-1", "descripcion": "Ventana", "unidad": "ud",
                                         "subcontrata_cent": 52000})
    p = banco_precios.ver(reformas, pid)
    assert (p["precio_cent"], p["mano_obra_cent"], p["material_bp"]) == (52000, 0, 0)
    with pytest.raises(DatoNoValido, match="precio de la partida o su descompuesto"):
        banco_precios.crear(reformas, {"codigo": "X", "descripcion": "Nada", "unidad": "ud"})


def test_codigo_sin_espacios_y_sin_repetir_aunque_cambien_mayusculas(reformas):
    _partida(reformas, codigo="alb-001")
    assert reformas.execute("SELECT codigo FROM partida").fetchone()[0] == "ALB-001"
    with pytest.raises(DatoNoValido, match="Ya hay una partida"):
        _partida(reformas, codigo="Alb-001")
    with pytest.raises(DatoNoValido, match="sin espacios"):
        _partida(reformas, codigo="ALB 002")
    with pytest.raises(DatoNoValido, match="la unidad"):
        _partida(reformas, codigo="ALB-003", unidad=" ")


def test_cambiar_y_dar_de_baja_sin_borrar(reformas):
    pid = _partida(reformas, ejemplo=False)
    banco_precios.cambiar(reformas, pid, {"material_cent": 1200, "mano_obra_cent": 1800, "maquinaria_cent": 50,
                                          "subcontrata_cent": 0})
    assert banco_precios.ver(reformas, pid)["precio_cent"] == 3050
    with pytest.raises(DatoNoValido, match="tienen que coincidir"):
        banco_precios.cambiar(reformas, pid, {"precio_cent": 4000})  # el descompuesto anterior ya no suma
    banco_precios.cambiar(reformas, pid, {"activa": False})
    assert banco_precios.lista(reformas) == []
    assert [p["id"] for p in banco_precios.lista(reformas, con_bajas=True)] == [pid]
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        reformas.execute("DELETE FROM partida WHERE id = ?", (pid,))


def test_cambiar_el_precio_quita_la_marca_de_ejemplo(reformas):
    pid = banco_precios.crear(reformas, {"codigo": "E-1", "descripcion": "Ejemplo", "unidad": "ud",
                                         "precio_cent": 1000}, ejemplo=True)
    banco_precios.cambiar(reformas, pid, {"descripcion": "Ejemplo cambiado"})
    assert banco_precios.ver(reformas, pid)["precio_ejemplo"] is True
    banco_precios.cambiar(reformas, pid, {"precio_cent": 1100})
    assert banco_precios.ver(reformas, pid)["precio_ejemplo"] is False


# --- Importar y exportar el banco de precios ----------------------------------------------------------------------

CSV_BANCO = ("Código;Capítulo;Resumen;Ud;Precio;Mano de obra;Material;Maquinaria;Subcontrata\n"
             "DEM-001;Demoliciones;Demolición de alicatado;m2;10,20;9,00;0;1,20;0\n"
             "ALB-001;Albañilería;Tabique de ladrillo;m2;;18;9,50;0,50;\n"
             "FON-005;Fontanería;Mampara colocada;ud;420,00;;;;\n"
             "MAL-1;Fontanería;No cuadra;ud;100;50;40;;\n"
             "DEM-001;Demoliciones;Repetida en el archivo;m2;5;;;;\n"
             ";Pintura;Sin código;m2;7;;;;\n")


def _leer(conn, texto=CSV_BANCO, tipo="partidas"):
    b64 = base64.b64encode(texto.encode()).decode()
    a = importar.analizar(b64, "banco.csv", perfil=perfiles.cargar("reformas"))
    return a, importar.leer(b64, "banco.csv")


def test_importar_partidas_con_vista_previa_y_deshacer(reformas):
    perfil = perfiles.cargar("reformas")
    a, leido = _leer(reformas)
    assert "partidas" in a["campos"]
    columnas = a["sugerencias"]["partidas"]
    assert set(columnas) >= {"codigo", "capitulo", "descripcion", "unidad", "precio", "mano_obra", "material",
                             "maquinaria", "subcontrata"}
    v = importar.vista(reformas, "partidas", leido["filas"], columnas, perfil=perfil)
    estados = [(f["fila"], f["estado"]) for f in v["filas"]]
    assert estados == [(2, "nueva"), (3, "nueva"), (4, "nueva"), (5, "error"), (6, "repetida"), (7, "error")]
    assert "tienen que coincidir" in v["filas"][3]["motivo"]
    r = importar.importar(reformas, "partidas", leido["filas"], columnas, "banco.csv", _persona(reformas, "admin"),
                          perfil=perfil)
    assert r["creadas"] == 3
    alb = banco_precios.ver(reformas, reformas.execute("SELECT id FROM partida WHERE codigo = 'ALB-001'").fetchone()[0])
    assert alb["precio_cent"] == 2800  # sin precio en el archivo: la suma del descompuesto
    # Una partida cambiada en el programa se queda al deshacer; las otras se quitan.
    banco_precios.cambiar(reformas, alb["id"], {"descripcion": "Tabique cambiado"})
    d = importar.deshacer(reformas, r["id"], _persona(reformas, "admin"))
    assert d["quitadas"] == 2 and len(d["se_quedan"]) == 1
    assert [f[0] for f in reformas.execute("SELECT codigo FROM partida")] == ["ALB-001"]


def test_importar_partidas_pide_precio_o_descompuesto_y_solo_en_reformas(reformas):
    perfil = perfiles.cargar("reformas")
    a, leido = _leer(reformas)
    columnas = {k: v for k, v in a["sugerencias"]["partidas"].items()
                if k not in ("precio", "mano_obra", "material", "maquinaria", "subcontrata")}
    with pytest.raises(DatoNoValido, match="Precio sin IVA"):
        importar.vista(reformas, "partidas", leido["filas"], columnas, perfil=perfil)
    assert "partidas" not in importar.tipos(perfiles.cargar("taller"))
    assert "partidas" in importar.tipos(perfil)


def test_exportar_lleva_el_banco_que_se_vuelve_a_cargar_y_las_obras(reformas):
    _partida(reformas)
    banco_precios.crear(reformas, {"codigo": "FON-005", "descripcion": "Mampara", "unidad": "ud",
                                   "precio_cent": 42000})
    _obra(reformas, vivienda_terminada="2004")
    _nombre, zip_bytes = exportar.exportar(reformas, _persona(reformas, "admin"), con_obras=True, ahora=MOMENTO)
    z = zipfile.ZipFile(io.BytesIO(zip_bytes))
    assert {"partidas.csv", "obras.csv", "tablas/partida.csv", "tablas/obra.csv", "tablas/obra_estado.csv"} <= \
        set(z.namelist())
    assert "partidas.csv" in z.read("LEEME.txt").decode()
    # La hoja del banco se vuelve a importar tal cual en otra empresa.
    otra = db.abrir(":memory:")
    demo.crear_demo(otra, "reformas", hoy=HOY)
    hoja = z.read("partidas.csv")
    b64 = base64.b64encode(hoja).decode()
    perfil = perfiles.cargar("reformas")
    a = importar.analizar(b64, "partidas.csv", perfil=perfil)
    leido = importar.leer(b64, "partidas.csv")
    columnas = a["sugerencias"]["partidas"]
    r = importar.importar(otra, "partidas", leido["filas"], columnas, "partidas.csv", _persona(otra, "admin"),
                          perfil=perfil)
    assert r["creadas"] == 2 and r["errores"] == 0
    assert [(p["codigo"], p["precio_cent"], p["material_cent"]) for p in banco_precios.lista(otra)] == \
        [("ALB-001", 2800, 950), ("FON-005", 42000, None)]
    obras_csv = z.read("obras.csv").decode("utf-8-sig")
    assert "OB-2027-0001" in obras_csv and "Vivienda de un particular" in obras_csv


# --- API y permisos -----------------------------------------------------------------------------------------------

def _http(monkeypatch, sector="reformas"):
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
def api(monkeypatch):
    conn, http, cab = _http(monkeypatch)
    yield http, cab
    conn.close()


def test_api_obras_de_principio_a_fin(api):
    api, cab = api
    oficina = cab["recepcion"]
    r = api.post("/api/clientes/1/obras", headers=oficina, json={
        "nombre": "Reforma de baño", "direccion": "Calle Inventada 3", "tipo": "vivienda_particular",
        "vivienda_terminada": "1998"})
    assert r.status_code == 201, r.text
    oid = r.json()["id"]
    assert r.json()["dos_anios"]["estado"] == "falta"  # sin inicio todavía
    assert [p["estado"] for p in r.json()["pasos"]] == ["aceptada", "anulada"]
    r = api.post(f"/api/obras/{oid}/estado", headers=oficina, json={"estado": "aceptada"})
    assert r.status_code == 201 and r.json()["estado"] == "aceptada"
    assert len(api.get("/api/obras", headers=oficina).json()["obras"]) == 1
    assert api.get("/api/clientes/1/obras", headers=oficina).json()["obras"][0]["numero"].startswith("OB-")
    # El jefe de obra la empieza, pero no la anula ni la cambia.
    jefe = cab["profesional"]
    assert api.post(f"/api/obras/{oid}/estado", headers=jefe, json={"estado": "anulada", "nota": "x"}).status_code \
        == 403
    r = api.post(f"/api/obras/{oid}/estado", headers=jefe, json={"estado": "en_obra"})
    assert r.status_code == 201
    assert r.json()["dos_anios"]["estado"] == "cumple"  # ya tiene inicio
    assert api.patch(f"/api/obras/{oid}", headers=jefe, json={"nombre": "Otra"}).status_code == 403
    # Ve las obras con su cliente, teléfono y dirección; no la lista de clientes, ni la caja, ni el banco de precios.
    lista = api.get("/api/obras", headers=jefe).json()["obras"]
    assert lista[0]["direccion"] == "Calle Inventada 3" and "cliente" in lista[0]
    for ruta in ("/api/clientes", "/api/clientes/1", "/api/clientes/1/obras", "/api/partidas", "/api/partidas.csv"):
        assert api.get(ruta, headers=jefe).status_code == 403, ruta
    hoy = api.get("/api/hoy", headers=jefe).json()
    assert hoy["caja"] is None and hoy["sin_cobrar"] is None
    assert all("precio_cent" not in c for c in hoy["citas"])
    # Ver una obra deja rastro en los accesos de la ficha del cliente.
    api.get(f"/api/obras/{oid}", headers=jefe)
    accesos = api.get("/api/clientes/1/accesos", headers=cab["admin"]).json()["accesos"]
    assert any(a["persona"] == "Profesional Uno" for a in accesos)


def test_api_banco_de_precios(api):
    api, cab = api
    oficina = cab["recepcion"]
    r = api.post("/api/partidas", headers=oficina, json={"codigo": "alb-1", "descripcion": "Tabique", "unidad": "m2",
                                                         "mano_obra_cent": 1800, "material_cent": 950,
                                                         "maquinaria_cent": 50, "subcontrata_cent": 0})
    assert r.status_code == 201, r.text
    assert (r.json()["codigo"], r.json()["precio_cent"], r.json()["unidad"]) == ("ALB-1", 2800, "m²")
    pid = r.json()["id"]
    assert api.post("/api/partidas", headers=oficina, json={"codigo": "ALB-1", "descripcion": "Otra",
                                                            "unidad": "ud", "precio_cent": 1}).status_code == 400
    r = api.patch(f"/api/partidas/{pid}", headers=oficina, json={"activa": False})
    assert r.json()["activa"] is False
    assert api.get("/api/partidas", headers=oficina).json()["partidas"] == []
    assert len(api.get("/api/partidas?bajas=true", headers=oficina).json()["partidas"]) == 1
    csv = api.get("/api/partidas.csv", headers=oficina)
    assert csv.status_code == 200 and "ALB-1" in csv.text and "28,00" in csv.text
    # La importación es cosa del dueño (como toda importación); la oficina no.
    assert api.post("/api/importar/analizar", headers=oficina, json={"nombre": "b.csv", "contenido_base64": "eA=="}
                    ).status_code == 403


def test_otros_sectores_no_tienen_obras(monkeypatch):
    conn, c, cab = _http(monkeypatch, "taller")
    assert c.get("/api/obras", headers=cab["admin"]).status_code == 403
    assert c.get("/api/partidas", headers=cab["admin"]).status_code == 403
    conn.close()


# --- Demo ---------------------------------------------------------------------------------------------------------

def test_demo_completa_de_reformas():
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "reformas", ahora=datetime(2027, 1, 11, 11, 0))
    estados = {f[0] for f in conn.execute("SELECT estado FROM obra")}
    assert estados == set(obras.ESTADOS)
    tipos = {f[0] for f in conn.execute("SELECT tipo FROM obra")}
    assert tipos == set(obras.TIPOS)
    resumen = banco_precios.resumen(conn)
    assert resumen["total"] >= 20 and resumen["sin_descompuesto"] == 1 and resumen["de_ejemplo"] == resumen["total"]
    # Ni bonos ni tickets cobrados con importe: las visitas no se cobran. Desde R3 hay facturas, y todas son de
    # certificaciones de obra (ninguna de un ticket).
    assert conn.execute("SELECT COUNT(*) FROM bono").fetchone()[0] == 0
    assert conn.execute("SELECT COALESCE(SUM(total_cent), 0) FROM ticket").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM factura WHERE id NOT IN (SELECT factura_id FROM obra_certificacion)"
                        ).fetchone()[0] == 0
