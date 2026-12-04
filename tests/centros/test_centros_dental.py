"""Reglas de Dental (C4): odontograma FDI, plan de tratamiento que pasa a presupuesto, exención de IVA por
servicio y avisos de alergias y anticoagulantes. Clínica inventada de la demo; ningún dato real."""

import sqlite3
from datetime import date

import pytest
from centros import caja, clientes, db, demo, odontograma, perfiles, planes
from centros.errores import DatoNoValido

LUNES = "2027-01-11"


@pytest.fixture
def dental():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "dental", hoy=date.fromisoformat(LUNES))
    ids = {
        "admin": conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"],
        "prof": conn.execute("SELECT id FROM persona WHERE rol = 'profesional' ORDER BY id").fetchone()["id"],
        "serv": {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")},
        "cliente": conn.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"],
        "otro": conn.execute("SELECT id FROM cliente ORDER BY id DESC").fetchone()["id"],
    }
    yield conn, ids
    conn.close()


def test_migracion_4_y_tablas(dental):
    conn, _ = dental
    assert db.version(conn) >= 4  # 0005 es facturación (C5)
    tablas = {f[0] for f in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"odontograma", "plan_tratamiento", "plan_linea"} <= tablas


# --- Odontograma ---


def test_numeracion_fdi_32_permanentes_y_20_temporales():
    assert len(odontograma.PERMANENTES) == 32 and len(set(odontograma.PERMANENTES)) == 32
    assert len(odontograma.TEMPORALES) == 20 and len(set(odontograma.TEMPORALES)) == 20
    assert min(odontograma.PERMANENTES) == 11 and max(odontograma.PERMANENTES) == 48
    assert min(odontograma.TEMPORALES) == 51 and max(odontograma.TEMPORALES) == 85
    for valida in (11, 18, 28, 38, 48, 51, 55, 65, 75, 85):
        assert odontograma.es_pieza(valida), valida
    for no_valida in (0, 10, 19, 49, 50, 56, 59, 86, 90, 9, 110, True, "11"):
        assert not odontograma.es_pieza(no_valida), no_valida


def test_nombre_de_la_cara_segun_la_pieza():
    assert odontograma.nombre_cara(11, "O") == "incisal"  # incisivo
    assert odontograma.nombre_cara(13, "O") == "incisal"  # canino
    assert odontograma.nombre_cara(16, "O") == "oclusal"  # molar
    assert odontograma.nombre_cara(16, "L") == "palatina"  # arcada superior
    assert odontograma.nombre_cara(46, "L") == "lingual"  # arcada inferior
    assert odontograma.nombre_cara(54, "L") == "palatina"  # temporal superior


def test_estado_por_pieza_y_por_cara_con_historial(dental):
    conn, ids = dental
    c, p = ids["cliente"], ids["prof"]
    odontograma.anotar(conn, c, p, 16, "caries", cara="O")
    odontograma.anotar(conn, c, p, 16, "caries", cara="M")
    odontograma.anotar(conn, c, p, 36, "ausente")
    odontograma.anotar(conn, c, p, 54, "caries", cara="v")  # minúscula vale
    actual = odontograma.actual(conn, c)
    assert actual[16]["caras"] == {"M": "caries", "O": "caries"} and actual[16]["estado"] is None
    assert actual[36]["estado"] == "ausente"
    assert actual[54]["caras"] == {"V": "caries"}
    # La obturación sustituye a la caries en la cara O; la M sigue con caries; el historial guarda las dos.
    odontograma.anotar(conn, c, p, 16, "obturacion", cara="O")
    assert odontograma.actual(conn, c)[16]["caras"] == {"M": "caries", "O": "obturacion"}
    assert [h["estado"] for h in odontograma.historial(conn, c, 16)] == ["obturacion", "caries", "caries"]
    # «sana» deja la cara sin hallazgos.
    odontograma.anotar(conn, c, p, 16, "sana", cara="M")
    assert odontograma.actual(conn, c)[16]["caras"] == {"O": "obturacion"}
    # Cada cliente tiene su odontograma.
    assert odontograma.actual(conn, ids["otro"]) == {}


@pytest.mark.parametrize("pieza, cara, estado", [
    (19, None, "ausente"),      # no existe
    (56, None, "ausente"),      # temporal 5x llega a 5
    (16, "X", "caries"),        # cara desconocida
    (16, None, "caries"),       # caries es de una cara, no de la pieza entera
    (16, "O", "implante"),      # implante es de la pieza entera
    (16, "O", "inventado"),
])
def test_anotaciones_no_validas(dental, pieza, cara, estado):
    conn, ids = dental
    with pytest.raises(DatoNoValido):
        odontograma.anotar(conn, ids["cliente"], ids["prof"], pieza, estado, cara=cara)


def test_el_odontograma_no_se_cambia_ni_se_borra(dental):
    conn, ids = dental
    anotacion = odontograma.anotar(conn, ids["cliente"], ids["prof"], 21, "corona")
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("UPDATE odontograma SET estado = 'sana' WHERE id = ?", (anotacion,))
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM odontograma WHERE id = ?", (anotacion,))
    with pytest.raises(sqlite3.IntegrityError):  # la base también rechaza una pieza que no es FDI
        conn.execute("INSERT INTO odontograma (cliente_id, pieza, estado, persona_id, momento)"
                     " VALUES (?, 49, 'ausente', ?, 'x')", (ids["cliente"], ids["prof"]))


# --- Plan de tratamiento y presupuesto ---


def _plan_con_dos_fases(conn, ids):
    plan = planes.crear(conn, ids["cliente"], ids["prof"], "Plan inventado")
    l1 = planes.anadir_linea(conn, plan, ids["serv"]["Empaste"], fase=1, pieza=16, cara="O")
    l2 = planes.anadir_linea(conn, plan, ids["serv"]["Endodoncia"], fase=1, pieza=46)
    l3 = planes.anadir_linea(conn, plan, ids["serv"]["Blanqueamiento"], fase=2, precio_cent=27000)
    return plan, (l1, l2, l3)


def test_plan_por_fases_pasa_a_presupuesto(dental):
    conn, ids = dental
    plan, (l1, l2, l3) = _plan_con_dos_fases(conn, ids)
    v = planes.ver(conn, plan)
    assert v["estado"] == "borrador" and v["fases"] == [1, 2]
    assert [ln["descripcion"] for ln in v["lineas"]] == ["Empaste · pieza 16 (oclusal)", "Endodoncia · pieza 46",
                                                         "Blanqueamiento"]
    assert v["sumas_cent"]["total"] == 6000 + 25000 + 27000
    # En borrador se puede quitar una línea.
    l4 = planes.anadir_linea(conn, plan, ids["serv"]["Corona"], fase=3, pieza=11)
    planes.quitar_linea(conn, l4)
    numero = planes.presentar(conn, plan, ids["prof"], dia=LUNES)
    assert numero == "P2027-00001"
    v = planes.ver(conn, plan)
    assert v["estado"] == "presupuestado" and v["total_cent"] == 58000 and v["valido_hasta"] == "2027-02-10"
    # Un segundo presupuesto del año sigue la numeración.
    otro = planes.crear(conn, ids["otro"], ids["prof"], "Otro plan")
    planes.anadir_linea(conn, otro, ids["serv"]["Limpieza dental"])
    assert planes.presentar(conn, otro, ids["prof"], dia=LUNES) == "P2027-00002"


def test_presupuesto_presentado_no_cambia(dental):
    conn, ids = dental
    plan, (l1, _, _) = _plan_con_dos_fases(conn, ids)
    planes.presentar(conn, plan, ids["prof"], dia=LUNES)
    with pytest.raises(DatoNoValido):
        planes.anadir_linea(conn, plan, ids["serv"]["Empaste"])
    with pytest.raises(DatoNoValido):
        planes.quitar_linea(conn, l1)
    with pytest.raises(DatoNoValido):
        planes.presentar(conn, plan, ids["prof"], dia=LUNES)
    # Aunque alguien vaya directo a la base, los disparadores lo impiden.
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("UPDATE plan_linea SET precio_cent = 1 WHERE id = ?", (l1,))
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM plan_linea WHERE id = ?", (l1,))
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("INSERT INTO plan_linea (plan_id, fase, servicio_id, descripcion, precio_cent, exento_iva)"
                     " VALUES (?, 1, ?, 'x', 1, 1)", (plan, ids["serv"]["Empaste"]))


def test_presupuesto_vacio_y_lineas_no_validas(dental):
    conn, ids = dental
    plan = planes.crear(conn, ids["cliente"], ids["prof"], "Vacío")
    with pytest.raises(DatoNoValido):
        planes.presentar(conn, plan, ids["prof"], dia=LUNES)
    for kwargs in ({"pieza": 19}, {"cara": "O"}, {"pieza": 16, "cara": "Z"}, {"fase": 0}, {"precio_cent": -1}):
        with pytest.raises(DatoNoValido):
            planes.anadir_linea(conn, plan, ids["serv"]["Empaste"], **kwargs)
    with pytest.raises(DatoNoValido):
        planes.crear(conn, ids["cliente"], ids["prof"], "  ")


def test_aceptar_en_parte_hecho_y_pendiente(dental):
    conn, ids = dental
    plan, (l1, l2, l3) = _plan_con_dos_fases(conn, ids)
    planes.presentar(conn, plan, ids["prof"], dia=LUNES)
    # El cliente acepta empaste y endodoncia; el blanqueamiento no.
    assert planes.decidir(conn, plan, ids["admin"], aceptadas=[l1, l2], dia=LUNES) == "aceptado"
    v = planes.ver(conn, plan)
    assert {ln["id"]: ln["estado"] for ln in v["lineas"]} == {l1: "aceptada", l2: "aceptada", l3: "no_aceptada"}
    assert v["sumas_cent"]["aceptado"] == 31000 and v["sumas_cent"]["pendiente"] == 31000
    with pytest.raises(DatoNoValido):  # lo no aceptado no se hace
        planes.marcar_hecha(conn, l3, ids["prof"])
    # El empaste se hace y se apunta en el odontograma.
    assert planes.marcar_hecha(conn, l1, ids["prof"], estado_odontograma="obturacion") == "aceptado"
    assert odontograma.actual(conn, ids["cliente"])[16]["caras"]["O"] == "obturacion"
    assert odontograma.historial(conn, ids["cliente"], 16)[0]["plan_linea_id"] == l1
    v = planes.ver(conn, plan)
    assert v["sumas_cent"]["hecho"] == 6000 and v["sumas_cent"]["pendiente"] == 25000
    with pytest.raises(DatoNoValido):
        planes.marcar_hecha(conn, l1, ids["prof"])  # dos veces no
    # Con lo último aceptado hecho, el plan queda terminado.
    assert planes.marcar_hecha(conn, l2, ids["prof"], estado_odontograma="endodoncia") == "terminado"
    assert odontograma.actual(conn, ids["cliente"])[46]["estado"] == "endodoncia"
    assert planes.ver(conn, plan)["sumas_cent"]["pendiente"] == 0


def test_aceptar_todo_rechazar_y_caducado(dental):
    conn, ids = dental
    plan, _ = _plan_con_dos_fases(conn, ids)
    with pytest.raises(DatoNoValido):  # un borrador no se acepta
        planes.decidir(conn, plan, ids["admin"], dia=LUNES)
    planes.presentar(conn, plan, ids["prof"], dia=LUNES, validez_dias=15)
    with pytest.raises(DatoNoValido):  # caducado (aceptar todo también lo comprueba)
        planes.decidir(conn, plan, ids["admin"], dia="2027-01-27")
    with pytest.raises(DatoNoValido):  # línea de otro plan
        planes.decidir(conn, plan, ids["admin"], aceptadas=[999], dia=LUNES)
    assert planes.decidir(conn, plan, ids["admin"], dia="2027-01-26") == "aceptado"
    assert all(ln["estado"] == "aceptada" for ln in planes.ver(conn, plan)["lineas"])
    with pytest.raises(DatoNoValido):  # ya decidido
        planes.decidir(conn, plan, ids["admin"], aceptadas=[], dia=LUNES)
    otro, _ = _plan_con_dos_fases(conn, ids)
    planes.presentar(conn, otro, ids["prof"], dia=LUNES)
    assert planes.decidir(conn, otro, ids["admin"], aceptadas=[], dia="2027-06-01") == "rechazado"  # rechazar sí
    assert {ln["estado"] for ln in planes.ver(conn, otro)["lineas"]} == {"no_aceptada"}


def test_hecha_con_cita_del_mismo_cliente(dental):
    conn, ids = dental
    plan, (l1, l2, _) = _plan_con_dos_fases(conn, ids)
    planes.presentar(conn, plan, ids["prof"], dia=LUNES)
    planes.decidir(conn, plan, ids["admin"], dia=LUNES)
    cita_otro = conn.execute("SELECT id FROM cita WHERE cliente_id != ? LIMIT 1", (ids["cliente"],)).fetchone()["id"]
    with pytest.raises(DatoNoValido):
        planes.marcar_hecha(conn, l1, ids["prof"], cita_id=cita_otro)
    with pytest.raises(DatoNoValido):  # línea sin pieza no se anota en el odontograma
        sin_pieza = conn.execute("SELECT id FROM plan_linea WHERE plan_id = ? AND pieza IS NULL",
                                 (plan,)).fetchone()["id"]
        planes.marcar_hecha(conn, sin_pieza, ids["prof"], estado_odontograma="sana")
    cita = conn.execute("SELECT id FROM cita WHERE cliente_id = ? LIMIT 1", (ids["cliente"],)).fetchone()["id"]
    planes.marcar_hecha(conn, l1, ids["prof"], cita_id=cita)
    assert conn.execute("SELECT cita_id FROM plan_linea WHERE id = ?", (l1,)).fetchone()["cita_id"] == cita
    # Una anotación no válida deshace todo: la línea sigue aceptada.
    with pytest.raises(DatoNoValido):
        planes.marcar_hecha(conn, l2, ids["prof"], estado_odontograma="caries")  # caries no es de pieza entera
    assert conn.execute("SELECT estado FROM plan_linea WHERE id = ?", (l2,)).fetchone()["estado"] == "aceptada"


# --- IVA por servicio ---


def test_servicios_exentos_o_no_segun_el_perfil(dental):
    conn, ids = dental
    exento = {f["nombre"]: f["exento_iva"] for f in conn.execute("SELECT nombre, exento_iva FROM servicio")}
    assert exento["Blanqueamiento"] == 0 and exento["Empaste"] == 1 and exento["Implante"] == 1
    plan, _ = _plan_con_dos_fases(conn, ids)
    sumas = planes.ver(conn, plan)["sumas_cent"]
    assert sumas["exento_iva"] == 31000 and sumas["con_iva"] == 27000
    # Peluquería: sin marca de exención en el perfil, nada exento.
    pelu = db.abrir(":memory:")
    demo.crear_demo(pelu, "peluqueria", hoy=date.fromisoformat(LUNES))
    assert {f[0] for f in pelu.execute("SELECT exento_iva FROM servicio")} == {0}


def test_el_ticket_guarda_la_exencion_de_cada_linea(dental):
    conn, ids = dental
    producto = conn.execute("SELECT id FROM producto").fetchone()["id"]
    lineas = [caja.Linea("servicio", ids["serv"]["Limpieza dental"]),
              caja.Linea("servicio", ids["serv"]["Blanqueamiento"]),
              caja.Linea("producto", producto)]
    total = 5000 + 30000 + 600
    ticket = caja.cobrar(conn, f"{LUNES}T18:00", ids["admin"], lineas, [caja.Pago("tarjeta", total)],
                         cliente_id=ids["cliente"])
    marcas = [f["exento_iva"] for f in conn.execute("SELECT exento_iva FROM linea_ticket WHERE ticket_id = ?"
                                                    " ORDER BY id", (ticket,))]
    assert marcas == [1, 0, 0]
    # Cambiar la marca del servicio después no reescribe lo cobrado.
    conn.execute("UPDATE servicio SET exento_iva = 0 WHERE id = ?", (ids["serv"]["Limpieza dental"],))
    assert conn.execute("SELECT exento_iva FROM linea_ticket WHERE ticket_id = ? ORDER BY id",
                        (ticket,)).fetchone()[0] == 1


# --- Avisos de alergias y anticoagulantes en la cita ---


def test_alertas_de_la_ficha():
    campos = perfiles.cargar("dental").campos_ficha
    assert clientes.alertas({}, campos) == []
    assert clientes.alertas({"anticoagulantes": False, "alergias": ""}, campos) == []
    assert clientes.alertas({"alergias": "Alergia inventada A", "anticoagulantes": True,
                             "medicacion": "Medicación inventada"}, campos) == [
        "Alergias: Alergia inventada A", "Toma anticoagulantes"]  # la medicación no es aviso de cita
    assert clientes.alertas('{"anticoagulantes": true}', campos) == ["Toma anticoagulantes"]
    # Lo que dice «nada» no es una alarma (B6: «Alergias: Ninguna conocida» salía en rojo en cada cita).
    for nada in ("Ninguna conocida", "  ninguna. ", "No", "-", "Ningunas conocidas"):
        assert clientes.alertas({"alergias": nada}, campos) == [], nada
    assert clientes.alertas({"alergias": "Ninguna salvo la penicilina (inventado)"}, campos) != []
    assert clientes.alertas({"alergia_tinte": "x"}, perfiles.cargar("peluqueria").campos_ficha) == []
