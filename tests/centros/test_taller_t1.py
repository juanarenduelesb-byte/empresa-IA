"""T1 (11/12/2026): perfil `taller` del programa de centros (D-051), base de vehículos y órdenes, y nombres de rol.

El taller es un perfil más: mismo núcleo, mismo instalador. Aquí se comprueba el perfil (roles con nombres del
taller, servicios con horas de mano de obra y precio por hora de ejemplo), la migración 0032 (vehículos que no se
borran y cambian de dueño sin perder la historia; órdenes que solo cambian de estado dejándolo apuntado) y que el
primer arranque y la gestión enseñan el taller. Nada de esto toca el RD 1457/1986: el contenido legal del
presupuesto y del resguardo llega con T4. Taller y matrículas inventados («Talleres Ejemplo», 0000AAA…).
"""

import sqlite3
from datetime import date

import pytest
from centros import app as app_mod
from centros import db, demo, perfiles
from fastapi.testclient import TestClient
from pydantic import ValidationError

DIA = "2027-01-11"  # lunes
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
MOMENTO = "2027-01-11T09:00:00"
OFICIOS = {"taller", "reformas", "alojamientos"}  # perfiles de oficios hasta hoy (D-051); el resto, centros


# --- Perfil -----------------------------------------------------------------------------------------------------

def test_perfil_taller_es_de_oficios_con_los_roles_del_taller():
    p = perfiles.cargar("taller")
    assert p.familia == "oficios"
    assert p.roles.model_dump() == {"admin": "Jefe de taller", "recepcion": "Recepción", "profesional": "Mecánico"}
    assert {"vehiculos", "ordenes"} <= set(p.modulos)
    assert p.sala.singular == "elevador"
    # Un taller no vende bonos ni paga comisiones por defecto.
    assert not {"bonos", "comisiones"} & set(p.modulos)


def test_los_demas_sectores_siguen_siendo_centros_con_sus_roles_de_siempre():
    for s in perfiles.sectores():
        if s in OFICIOS:  # los oficios tienen sus propios roles (Reformas, R1: test_reformas_r1.py)
            continue
        p = perfiles.cargar(s)
        assert p.familia == "centros"
        assert p.roles.model_dump() == {"admin": "Dirección", "recepcion": "Recepción", "profesional": "Profesional"}
        assert p.precio_hora_cent is None and all(x.horas_mano_obra is None for x in p.servicios)


def test_cada_servicio_del_taller_lleva_horas_y_su_precio_es_horas_por_precio_hora():
    p = perfiles.cargar("taller")
    assert p.precio_hora_ejemplo is True and p.precio_hora_cent > 0
    for s in p.servicios:
        assert s.precio_ejemplo is True
        assert s.horas_mano_obra is not None
        assert s.precio_cent == round(s.mano_obra_decimas * p.precio_hora_cent / 10)
        assert s.duracion_min % 5 == 0 and s.duracion_min >= 5


def _taller_dict():
    return perfiles.cargar("taller").model_dump()


def test_el_perfil_no_deja_horas_ni_precios_que_no_cuadran():
    datos = _taller_dict()
    datos["servicios"][0]["precio_cent"] += 1
    with pytest.raises(ValidationError, match="no es sus horas por el precio por hora"):
        perfiles.Perfil.model_validate(datos)
    datos = _taller_dict()
    datos["servicios"][0]["horas_mano_obra"] = 0.25  # dos decimales
    with pytest.raises(ValidationError, match="un decimal"):
        perfiles.Perfil.model_validate(datos)
    datos = _taller_dict()
    datos["servicios"][0]["horas_mano_obra"] = None
    with pytest.raises(ValidationError, match="no dice sus horas"):
        perfiles.Perfil.model_validate(datos)
    datos = _taller_dict()
    datos["precio_hora_ejemplo"] = False
    with pytest.raises(ValidationError, match="precio por hora de ejemplo"):
        perfiles.Perfil.model_validate(datos)
    pelu = perfiles.cargar("peluqueria").model_dump()
    pelu["servicios"][0]["horas_mano_obra"] = 0.5
    with pytest.raises(ValidationError, match="no tiene órdenes de reparación"):
        perfiles.Perfil.model_validate(pelu)


def test_alta_de_un_taller_guarda_horas_y_precio_por_hora():
    conn = db.abrir(":memory:")
    perfiles.iniciar_centro(conn, "taller", "Talleres Ejemplo",
                            [perfiles.PersonaAlta(nombre="Jefa Inventada", rol="admin", pin="2580")])
    assert conn.execute("SELECT precio_hora_cent FROM centro").fetchone()[0] == 4800
    aceite = conn.execute("SELECT mano_obra_decimas, precio_cent, precio_ejemplo FROM servicio"
                          " WHERE nombre = 'Cambio de aceite y filtro'").fetchone()
    assert tuple(aceite) == (5, 2400, 1)
    assert conn.execute("SELECT COUNT(*) FROM servicio WHERE mano_obra_decimas IS NULL").fetchone()[0] == 0
    assert [f[0] for f in conn.execute("SELECT nombre FROM sala ORDER BY id")] == [
        "Elevador 1", "Elevador 2", "Elevador 3"]


def test_un_centro_de_otro_sector_no_lleva_horas_ni_precio_por_hora():
    conn = db.abrir(":memory:")
    perfiles.iniciar_centro(conn, "peluqueria", "Peluquería Inventada",
                            [perfiles.PersonaAlta(nombre="Admin", rol="admin", pin="2580")])
    assert conn.execute("SELECT precio_hora_cent FROM centro").fetchone()[0] is None
    assert conn.execute("SELECT COUNT(*) FROM servicio WHERE mano_obra_decimas IS NOT NULL").fetchone()[0] == 0


# --- Migración 0032: vehículos y órdenes ------------------------------------------------------------------------

@pytest.fixture
def taller():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "taller", hoy=date.fromisoformat(DIA))
    return conn


def _vehiculo(conn, cliente=1, matricula="0000AAA", bastidor=None):
    vid = conn.execute("INSERT INTO vehiculo (cliente_id, matricula, bastidor, marca, modelo, creado)"
                       " VALUES (?, ?, ?, 'Marca Inventada', 'Modelo Ejemplo', ?)",
                       (cliente, matricula, bastidor, MOMENTO)).lastrowid
    conn.execute("INSERT INTO vehiculo_dueno (vehiculo_id, cliente_id, desde, momento) VALUES (?, ?, ?, ?)",
                 (vid, cliente, DIA, MOMENTO))
    return vid


def _orden(conn, vid, numero="OR-2027-0001", cliente=1):
    persona = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()[0]
    return conn.execute("INSERT INTO orden (numero, vehiculo_id, cliente_id, entrada, persona_id, creado)"
                        " VALUES (?, ?, ?, ?, ?, ?)", (numero, vid, cliente, MOMENTO, persona, MOMENTO)).lastrowid


def _paso(conn, oid, desde, hasta):
    persona = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()[0]
    conn.execute("INSERT INTO orden_estado (orden_id, desde, hasta, persona_id, momento) VALUES (?, ?, ?, ?, ?)",
                 (oid, desde, hasta, persona, MOMENTO))
    conn.execute("UPDATE orden SET estado = ? WHERE id = ?", (hasta, oid))


@pytest.mark.parametrize("matricula", ["0000-aaa", "0000 AAA", "0000aaa", "", "0000AAA00000X"])
def test_la_matricula_se_guarda_en_mayusculas_sin_espacios_ni_guiones(taller, matricula):
    with pytest.raises(sqlite3.IntegrityError):
        _vehiculo(taller, matricula=matricula)


def test_un_vehiculo_lleva_matricula_o_bastidor_y_no_se_repiten(taller):
    with pytest.raises(sqlite3.IntegrityError):
        _vehiculo(taller, matricula=None, bastidor=None)
    _vehiculo(taller, matricula=None, bastidor="VF0INVENTADO00001")  # sin matrícula (coche nuevo o de fuera)
    _vehiculo(taller, matricula="0000AAA")
    with pytest.raises(sqlite3.IntegrityError):
        _vehiculo(taller, matricula="0000AAA")


def test_un_vehiculo_no_se_borra_y_su_historia_de_duenos_tampoco(taller):
    vid = _vehiculo(taller)
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM vehiculo WHERE id = ?", (vid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        taller.execute("DELETE FROM vehiculo_dueno WHERE vehiculo_id = ?", (vid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se cambia"):
        taller.execute("UPDATE vehiculo_dueno SET cliente_id = 2 WHERE vehiculo_id = ?", (vid,))


def test_cambiar_de_dueno_pide_apuntarlo_antes_y_no_pierde_la_historia(taller):
    vid = _vehiculo(taller, cliente=1)
    with pytest.raises(sqlite3.IntegrityError, match="historia de dueños"):
        taller.execute("UPDATE vehiculo SET cliente_id = 2 WHERE id = ?", (vid,))
    taller.execute("INSERT INTO vehiculo_dueno (vehiculo_id, cliente_id, desde, momento) VALUES (?, 2, ?, ?)",
                   (vid, "2027-02-01", MOMENTO))
    taller.execute("UPDATE vehiculo SET cliente_id = 2 WHERE id = ?", (vid,))
    duenos = [f[0] for f in taller.execute("SELECT cliente_id FROM vehiculo_dueno WHERE vehiculo_id = ? ORDER BY id",
                                           (vid,))]
    assert duenos == [1, 2]
    # Las órdenes del dueño anterior siguen con el coche y con quien las encargó.
    taller.execute("UPDATE vehiculo SET marca = 'Otra Marca Inventada' WHERE id = ?", (vid,))  # el resto sí cambia


def test_una_orden_solo_cambia_de_estado_si_queda_apuntado_quien_y_cuando(taller):
    oid = _orden(taller, _vehiculo(taller))
    assert taller.execute("SELECT estado FROM orden WHERE id = ?", (oid,)).fetchone()[0] == "recepcion"
    with pytest.raises(sqlite3.IntegrityError, match="apuntándolo antes"):
        taller.execute("UPDATE orden SET estado = 'en_taller' WHERE id = ?", (oid,))
    _paso(taller, oid, "recepcion", "esperando_aceptacion")
    # Un paso apuntado no vale para otro distinto.
    with pytest.raises(sqlite3.IntegrityError, match="apuntándolo antes"):
        taller.execute("UPDATE orden SET estado = 'listo' WHERE id = ?", (oid,))
    for desde, hasta in [("esperando_aceptacion", "en_taller"), ("en_taller", "esperando_piezas"),
                         ("esperando_piezas", "en_taller"), ("en_taller", "listo"), ("listo", "entregado")]:
        _paso(taller, oid, desde, hasta)
    assert taller.execute("SELECT COUNT(*) FROM orden_estado WHERE orden_id = ?", (oid,)).fetchone()[0] == 6
    with pytest.raises(sqlite3.IntegrityError, match="ya no cambia de estado"):
        _paso(taller, oid, "entregado", "anulada")


def test_las_ordenes_y_su_historia_no_se_borran_ni_cambian_de_coche(taller):
    vid = _vehiculo(taller)
    oid = _orden(taller, vid)
    _paso(taller, oid, "recepcion", "anulada")
    with pytest.raises(sqlite3.IntegrityError, match="se anulan"):
        taller.execute("DELETE FROM orden WHERE id = ?", (oid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borra"):
        taller.execute("DELETE FROM orden_estado WHERE orden_id = ?", (oid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se cambia"):
        taller.execute("UPDATE orden_estado SET persona_id = 1 WHERE orden_id = ?", (oid,))
    otro = _vehiculo(taller, matricula="0000BBB")
    with pytest.raises(sqlite3.IntegrityError, match="no cambia de número, de vehículo ni de cliente"):
        taller.execute("UPDATE orden SET vehiculo_id = ? WHERE id = ?", (otro, oid))
    with pytest.raises(sqlite3.IntegrityError):
        _orden(taller, vid, numero="2027-0002")  # el número lleva su prefijo OR-año-


def test_un_trabajo_apuntado_no_cambia_ni_se_borra_solo_se_acepta_o_rechaza(taller):
    oid = _orden(taller, _vehiculo(taller))
    aceite = taller.execute("SELECT id, mano_obra_decimas, precio_cent FROM servicio"
                            " WHERE nombre = 'Cambio de aceite y filtro'").fetchone()
    tid = taller.execute("INSERT INTO orden_trabajo (orden_id, servicio_id, descripcion, mano_obra_decimas,"
                         " precio_cent, creado) VALUES (?, ?, 'Cambio de aceite y filtro', ?, ?, ?)",
                         (oid, aceite["id"], aceite["mano_obra_decimas"], aceite["precio_cent"], MOMENTO)).lastrowid
    with pytest.raises(sqlite3.IntegrityError, match="recházalo y apunta otro"):
        taller.execute("UPDATE orden_trabajo SET precio_cent = 0 WHERE id = ?", (tid,))
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM orden_trabajo WHERE id = ?", (tid,))
    taller.execute("UPDATE orden_trabajo SET estado = 'aceptado' WHERE id = ?", (tid,))
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("UPDATE orden_trabajo SET estado = 'hecho' WHERE id = ?", (tid,))


def test_migracion_32_no_toca_los_datos_de_otro_sector():
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    for numero, ruta in db.migraciones():
        if numero > 31:
            break
        if ruta.read_text(encoding="utf-8").startswith(db.SIN_CLAVES_AJENAS):
            db._migrar_rehaciendo_tablas(conn, ruta.read_text(encoding="utf-8"), numero)
        else:
            conn.executescript(f"BEGIN;\n{ruta.read_text(encoding='utf-8')}\nPRAGMA user_version = {numero};\nCOMMIT;")
    conn.execute("INSERT INTO centro (id, nombre, sector, creado) VALUES (1, 'Fisio Inventada', 'fisio', 'x')")
    conn.execute("INSERT INTO servicio (nombre, duracion_min, precio_cent) VALUES ('Sesión', 45, 4000)")
    assert db.migrar(conn) >= 32
    assert tuple(conn.execute("SELECT nombre, duracion_min, precio_cent, mano_obra_decimas FROM servicio")
                 .fetchone()) == ("Sesión", 45, 4000, None)
    assert conn.execute("SELECT sector, precio_hora_cent FROM centro").fetchone()[1] is None
    assert conn.execute("SELECT COUNT(*) FROM vehiculo").fetchone()[0] == 0


# --- Primer arranque, catálogo y gestión ------------------------------------------------------------------------

def test_el_primer_arranque_ofrece_el_taller_en_oficios_con_sus_roles():
    conn = db.abrir(":memory:", hilos=True)
    http = TestClient(app_mod.crear_app(conn))
    est = http.get("/api/estado").json()
    taller = next(x for x in est["sectores"] if x["sector"] == "taller")
    assert taller["familia"] == "oficios" and taller["nombre"] == "Taller mecánico"
    assert taller["roles"]["profesional"] == "Mecánico" and taller["salas"] == "elevadores"
    assert all(x["familia"] == "centros" for x in est["sectores"] if x["sector"] not in OFICIOS)
    assert {x["sector"] for x in est["sectores"] if x["familia"] == "oficios"} == OFICIOS
    r = http.post("/api/arranque", json={
        "sector": "taller", "nombre": "Talleres Ejemplo", "con_ejemplos": True,
        "equipo": [{"nombre": "Jefa Inventada", "rol": "admin", "pin": "2580"},
                   {"nombre": "Mecánico Inventado", "rol": "profesional", "pin": "4826"}]})
    assert r.status_code == 201, r.text
    assert conn.execute("SELECT sector FROM centro").fetchone()[0] == "taller"


@pytest.fixture
def http_taller(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "taller", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    admin = conn.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": admin["id"], "pin": PINES[admin["nombre"]]}).json()["token"]
    yield conn, http, {"Authorization": "Bearer " + tok}
    conn.close()


def test_el_catalogo_del_taller_trae_roles_horas_y_precio_por_hora(http_taller):
    _, http, cab = http_taller
    cat = http.get("/api/catalogo", headers=cab).json()
    assert cat["perfil"]["roles"] == {"admin": "Jefe de taller", "recepcion": "Recepción", "profesional": "Mecánico"}
    assert cat["perfil"]["familia"] == "oficios"
    assert cat["centro"]["precio_hora_cent"] == 4800
    assert all(s["mano_obra_decimas"] for s in cat["servicios"])
    assert cat["centro"]["nombre"] == "Talleres Ejemplo (inventado)"


def test_gestion_del_taller_crea_y_cambia_servicios_con_horas(http_taller):
    conn, http, cab = http_taller
    r = http.post("/api/gestion/servicios", headers=cab, json={
        "nombre": "Cambio de amortiguadores (un eje)", "duracion_min": 120, "precio_cent": 9600,
        "mano_obra_decimas": 20})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    r = http.patch(f"/api/gestion/servicios/{sid}", headers=cab, json={"mano_obra_decimas": 25})
    assert r.status_code == 200, r.text
    assert conn.execute("SELECT mano_obra_decimas FROM servicio WHERE id = ?", (sid,)).fetchone()[0] == 25
    servicio = next(s for s in http.get("/api/gestion", headers=cab).json()["servicios"] if s["id"] == sid)
    assert servicio["mano_obra_decimas"] == 25
    assert http.patch(f"/api/gestion/servicios/{sid}", headers=cab,
                      json={"mano_obra_decimas": 0}).status_code == 422


def test_las_horas_de_mano_de_obra_son_solo_del_taller(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "peluqueria", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    admin = conn.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": admin["id"], "pin": PINES[admin["nombre"]]}).json()["token"]
    cab = {"Authorization": "Bearer " + tok}
    r = http.post("/api/gestion/servicios", headers=cab, json={
        "nombre": "Corte inventado", "duracion_min": 30, "precio_cent": 1500, "mano_obra_decimas": 5})
    assert r.status_code == 400 and "taller" in r.json()["detalle"]
    cat = http.get("/api/catalogo", headers=cab).json()
    assert cat["perfil"]["roles"]["admin"] == "Dirección"


def test_la_web_usa_los_nombres_de_rol_del_sector():
    from pathlib import Path

    js = (Path(app_mod.__file__).parent / "web" / "app.js").read_text(encoding="utf-8")
    assert "function nombreRol(" in js
    assert "NOMBRE_ROL[" not in js.replace("NOMBRE_ROL[r] || r", "")  # todo pasa por nombreRol
    assert 'h("label", {}, "Profesional"' not in js
    assert 'h("optgroup", { label: nombre }' in js  # centros y oficios por separado en el primer arranque
