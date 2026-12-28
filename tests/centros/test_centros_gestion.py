"""Gestión desde la pantalla (B2): equipo, servicios, productos, salas, horario del centro y de cada persona,
festivos y ausencias, plantillas de consentimiento, textos de avisos y primer arranque con horario y salas.
Todo inventado."""

import base64
import struct
import zlib
from datetime import date

import pytest
from centros import agenda, avisos, consentimientos, db, demo, gestion, perfiles
from centros import app as app_mod
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido, FueraDeHorario
from conftest import LUNES
from fastapi.testclient import TestClient

MARTES = "2027-01-12"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


def _png(ancho=200, alto=80) -> bytes:
    fila = b"\x00" + b"\xff" * ancho
    datos = zlib.compress(fila * alto)

    def trozo(tipo, contenido):
        return struct.pack(">I", len(contenido)) + tipo + contenido + struct.pack(">I", zlib.crc32(tipo + contenido))

    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 0, 0, 0, 0))
            + trozo(b"IDAT", datos) + trozo(b"IEND", b""))


FIRMA = base64.b64encode(_png()).decode()


# --- Equipo ---------------------------------------------------------------------------------------------------


def test_alta_cambio_baja_y_pin_de_una_persona(conn, ids):
    nueva = gestion.alta_persona(conn, "  Persona   Nueva  ", "profesional", "8264", comision_servicios_bp=1250)
    fila = conn.execute("SELECT * FROM persona WHERE id = ?", (nueva,)).fetchone()
    assert fila["nombre"] == "Persona Nueva" and fila["comision_servicios_bp"] == 1250 and fila["tiene_agenda"] == 1
    with pytest.raises(DatoNoValido, match="Ya hay una persona"):
        gestion.alta_persona(conn, "persona nueva", "profesional", "8265")
    with pytest.raises(DatoNoValido):
        gestion.alta_persona(conn, "Otra", "profesional", "1234")  # PIN trivial
    gestion.cambiar_persona(conn, nueva, ids["admin"], rol="recepcion", comision_productos_bp=500, tiene_agenda=False)
    fila = conn.execute("SELECT * FROM persona WHERE id = ?", (nueva,)).fetchone()
    assert (fila["rol"], fila["comision_productos_bp"], fila["tiene_agenda"]) == ("recepcion", 500, 0)
    gestion.cambiar_pin(conn, nueva, "9173")
    from centros.seguridad import comprobar_pin

    assert comprobar_pin("9173", conn.execute("SELECT pin_hash FROM persona WHERE id = ?", (nueva,)).fetchone()[0])
    gestion.activar_persona(conn, nueva, False, ids["admin"])
    assert conn.execute("SELECT activa FROM persona WHERE id = ?", (nueva,)).fetchone()[0] == 0
    assert any(p["id"] == nueva and not p["activa"] for p in gestion.equipo(conn))  # sigue en la lista, de baja
    gestion.activar_persona(conn, nueva, True, ids["admin"])


def test_siempre_queda_alguien_de_direccion(conn, ids):
    with pytest.raises(DatoNoValido, match="quitarte a ti mismo"):
        gestion.cambiar_persona(conn, ids["admin"], ids["admin"], rol="profesional")
    with pytest.raises(DatoNoValido, match="darte de baja"):
        gestion.activar_persona(conn, ids["admin"], False, ids["admin"])
    # otra persona de dirección sí puede quitarle el rol, pero nunca dejar el centro sin dirección
    otra = gestion.alta_persona(conn, "Segunda Dirección", "admin", "6150")
    gestion.cambiar_persona(conn, ids["admin"], otra, rol="profesional")
    with pytest.raises(DatoNoValido, match="al menos una persona activa con rol de dirección"):
        gestion.cambiar_persona(conn, otra, ids["admin"], rol="recepcion")
    assert conn.execute("SELECT rol FROM persona WHERE id = ?", (otra,)).fetchone()[0] == "admin"


@pytest.mark.usefixtures("lunes_a_las_ocho")
def test_no_se_da_de_baja_a_quien_tiene_citas_pendientes(conn, ids):
    corte = ids["serv"]["Corte de pelo"]
    cita = agenda.crear_cita(conn, ids["c"][0], ids["p"][0], corte, f"{LUNES}T10:00", sala_id=ids["s"][0])
    with pytest.raises(DatoNoValido, match="1 cita pendiente"):
        gestion.activar_persona(conn, ids["p"][0], False, ids["admin"])
    with pytest.raises(DatoNoValido, match="citas pendientes"):
        gestion.cambiar_persona(conn, ids["p"][0], ids["admin"], tiene_agenda=False)
    with pytest.raises(DatoNoValido, match="1 cita pendiente"):
        gestion.cambiar_sala(conn, ids["s"][0], activa=False)
    agenda.anular_cita(conn, cita)
    gestion.activar_persona(conn, ids["p"][0], False, ids["admin"])
    gestion.cambiar_sala(conn, ids["s"][0], activa=False)
    with pytest.raises(DatoNoValido, match="no tiene agenda o está dada de baja"):
        agenda.crear_cita(conn, ids["c"][0], ids["p"][0], corte, f"{LUNES}T12:00", sala_id=ids["s"][1])


# --- Servicios, productos y salas ----------------------------------------------------------------------------


def test_servicios_con_duracion_precio_e_iva(conn, ids):
    sid = gestion.alta_servicio(conn, "Peinado de fiesta", 50, 3500, exento_iva=False)
    with pytest.raises(DatoNoValido, match="de 5 en 5"):
        gestion.alta_servicio(conn, "Raro", 7, 100)
    with pytest.raises(DatoNoValido, match="Ya hay un servicio"):
        gestion.alta_servicio(conn, "PEINADO DE FIESTA", 30, 100)
    corte = ids["serv"]["Corte de pelo"]
    assert conn.execute("SELECT precio_ejemplo FROM servicio WHERE id = ?", (corte,)).fetchone()[0] == 1
    cita = agenda.crear_cita(conn, ids["c"][0], ids["p"][0], corte, f"{LUNES}T10:00", sala_id=ids["s"][0])
    gestion.cambiar_servicio(conn, corte, precio_cent=2050, duracion_min=45, exento_iva=True)
    f = conn.execute("SELECT * FROM servicio WHERE id = ?", (corte,)).fetchone()
    assert (f["precio_cent"], f["duracion_min"], f["exento_iva"], f["precio_ejemplo"]) == (2050, 45, 1, 0)
    # la cita ya dada guarda su hora de fin
    assert conn.execute("SELECT fin FROM cita WHERE id = ?", (cita,)).fetchone()[0] == f"{LUNES}T10:30"
    gestion.cambiar_servicio(conn, sid, activo=False)
    with pytest.raises(Exception, match="dado de baja"):
        agenda.crear_cita(conn, ids["c"][0], ids["p"][0], sid, f"{LUNES}T12:00", sala_id=ids["s"][0])


def test_productos_con_stock_inicial_y_minimo(conn, ids):
    pid = gestion.alta_producto(conn, "Sérum de puntas", 1450, 2, ids["admin"], stock_inicial=5)
    f = conn.execute("SELECT * FROM producto WHERE id = ?", (pid,)).fetchone()
    assert (f["stock"], f["stock_minimo"], f["precio_cent"]) == (5, 2, 1450)
    mov = conn.execute("SELECT * FROM movimiento_stock WHERE producto_id = ?", (pid,)).fetchone()
    assert mov["motivo"] == "entrada" and mov["cantidad"] == 5
    gestion.cambiar_producto(conn, pid, stock_minimo=6)
    assert next(p for p in gestion.productos(conn) if p["id"] == pid)["bajo"] is True
    with pytest.raises(DatoNoValido):
        gestion.alta_producto(conn, "X", 100, -1, ids["admin"])


def test_salas_alta_renombrar_y_al_menos_una(conn, ids):
    nueva = gestion.alta_sala(conn, "Puesto del fondo")
    gestion.cambiar_sala(conn, nueva, nombre="Puesto junto a la ventana")
    with pytest.raises(DatoNoValido, match="Ya hay una sala"):
        gestion.alta_sala(conn, "puesto junto a la ventana")
    for s in ids["s"]:
        gestion.cambiar_sala(conn, s, activa=False)
    with pytest.raises(DatoNoValido, match="al menos una activa"):
        gestion.cambiar_sala(conn, nueva, activa=False)


# --- Horario, horario por persona y festivos -----------------------------------------------------------------


@pytest.mark.usefixtures("lunes_a_las_ocho")
def test_horario_del_centro_valida_y_avisa_de_citas_fuera(conn, ids):
    corte = ids["serv"]["Corte de pelo"]
    agenda.crear_cita(conn, ids["c"][0], ids["p"][0], corte, f"{LUNES}T17:00", sala_id=ids["s"][0])
    with pytest.raises(DatoNoValido, match="se pisan"):
        gestion.guardar_horario_centro(conn, [{"dia_semana": 0, "abre": "09:00", "cierra": "14:00"},
                                              {"dia_semana": 0, "abre": "13:00", "cierra": "18:00"}])
    with pytest.raises(DatoNoValido, match="cerrar después"):
        gestion.guardar_horario_centro(conn, [{"dia_semana": 0, "abre": "14:00", "cierra": "09:00"}])
    with pytest.raises(DatoNoValido, match="al menos un día"):
        gestion.guardar_horario_centro(conn, [])
    # solo mañanas: la cita de la tarde del lunes queda fuera y se avisa
    fuera = gestion.guardar_horario_centro(conn, [{"dia_semana": d, "abre": "09:00", "cierra": "15:00"}
                                                  for d in range(6)])
    assert [c["inicio"] for c in fuera] == [f"{LUNES}T17:00"]
    with pytest.raises(FueraDeHorario, match="horario del centro"):
        agenda.crear_cita(conn, ids["c"][1], ids["p"][1], corte, f"{LUNES}T16:00", sala_id=ids["s"][1])
    agenda.crear_cita(conn, ids["c"][1], ids["p"][1], corte, f"{LUNES}T09:00", sala_id=ids["s"][1])


def test_horario_propio_de_una_persona(conn, ids):
    corte = ids["serv"]["Corte de pelo"]
    uno = ids["p"][0]
    with pytest.raises(DatoNoValido, match="tiene que caber en el horario del centro"):
        gestion.guardar_horario_persona(conn, uno, [{"dia_semana": 0, "abre": "08:00", "cierra": "12:00"}])
    with pytest.raises(DatoNoValido, match="el centro está cerrado"):
        gestion.guardar_horario_persona(conn, uno, [{"dia_semana": 6, "abre": "10:00", "cierra": "12:00"}])
    # solo lunes y martes por la mañana
    gestion.guardar_horario_persona(conn, uno, [{"dia_semana": 0, "abre": "09:30", "cierra": "14:00"},
                                                {"dia_semana": 1, "abre": "10:00", "cierra": "14:00"}])
    with pytest.raises(FueraDeHorario, match="no trabaja a esa hora"):
        agenda.crear_cita(conn, ids["c"][0], uno, corte, f"{LUNES}T17:00", sala_id=ids["s"][0])
    with pytest.raises(FueraDeHorario, match="no trabaja a esa hora"):
        agenda.crear_cita(conn, ids["c"][0], uno, corte, "2027-01-13T10:00", sala_id=ids["s"][0])  # miércoles
    agenda.crear_cita(conn, ids["c"][0], uno, corte, f"{MARTES}T10:00", sala_id=ids["s"][0])
    # buscar hueco respeta su horario: después de las 14:00 del lunes, el siguiente suyo es el martes
    h = agenda.primer_hueco(conn, corte, f"{LUNES}T13:45", persona_id=uno)
    assert h.inicio == f"{MARTES}T10:30"
    # sin decir persona, se va a quien trabaja a esa hora
    h = agenda.primer_hueco(conn, corte, f"{LUNES}T16:00")
    assert h.persona_id == ids["p"][1]
    # vaciar el horario propio = vuelve a trabajar el del centro
    gestion.guardar_horario_persona(conn, uno, [])
    agenda.crear_cita(conn, ids["c"][1], uno, corte, f"{LUNES}T17:00", sala_id=ids["s"][0])


def test_festivo_del_centro_y_vacaciones_de_una_persona(conn, ids):
    corte = ids["serv"]["Corte de pelo"]
    uno, dos = ids["p"]
    cita = agenda.crear_cita(conn, ids["c"][0], uno, corte, f"{MARTES}T10:00", sala_id=ids["s"][0])
    r = gestion.anadir_festivo(conn, LUNES, None, "Fiesta local", ids["admin"])
    assert r["dias"] == 1 and r["citas_afectadas"] == []
    with pytest.raises(FueraDeHorario, match="el centro está cerrado \\(Fiesta local\\)"):
        agenda.crear_cita(conn, ids["c"][0], dos, corte, f"{LUNES}T10:00", sala_id=ids["s"][0])
    with pytest.raises(DatoNoValido, match="ya estaba marcado"):
        gestion.anadir_festivo(conn, LUNES, None, "Otra vez", ids["admin"])
    # vacaciones de Profesional Uno de martes a jueves: avisa de su cita del martes
    r = gestion.anadir_festivo(conn, MARTES, "2027-01-14", "Vacaciones", ids["admin"], persona_id=uno)
    assert r["dias"] == 3 and [c["id"] for c in r["citas_afectadas"]] == [cita]
    with pytest.raises(FueraDeHorario, match="Profesional Uno no trabaja ese día \\(Vacaciones\\)"):
        agenda.crear_cita(conn, ids["c"][1], uno, corte, "2027-01-13T10:00", sala_id=ids["s"][0])
    agenda.crear_cita(conn, ids["c"][1], dos, corte, "2027-01-13T10:00", sala_id=ids["s"][0])
    h = agenda.primer_hueco(conn, corte, f"{LUNES}T09:00", persona_id=uno)
    assert h.inicio.startswith("2027-01-15")
    grupos = gestion.festivos(conn, LUNES)
    assert [(g["desde"], g["hasta"], g["motivo"]) for g in grupos] == [
        (LUNES, LUNES, "Fiesta local"), (MARTES, "2027-01-14", "Vacaciones")]
    gestion.quitar_festivo(conn, grupos[1]["ids"])
    agenda.crear_cita(conn, ids["c"][1], uno, corte, "2027-01-13T11:00", sala_id=ids["s"][1])
    with pytest.raises(DatoNoValido, match="62 días"):
        gestion.anadir_festivo(conn, "2027-02-01", "2027-06-01", "Demasiado", ids["admin"])
    with pytest.raises(DatoNoValido, match="después de la inicial"):
        gestion.anadir_festivo(conn, "2027-02-05", "2027-02-01", "Al revés", ids["admin"])


# --- Plantillas de consentimiento y textos de avisos ---------------------------------------------------------


def test_plantillas_del_centro_y_lo_firmado_no_cambia(conn, ids):
    perfil = perfiles.cargar("peluqueria")
    nombres = [p["nombre"] for p in gestion.plantillas(conn, perfil)]
    assert nombres == perfil.consentimientos
    firmado = consentimientos.firmar(conn, ids["c"][0], "Comunicaciones comerciales", FIRMA, ids["p"][0],
                                     perfil.consentimientos, disponibles_centro=gestion.plantillas(conn, perfil))
    texto_antes = conn.execute("SELECT documento FROM consentimiento WHERE id = ?", (firmado,)).fetchone()[0]
    # el centro cambia la del programa y crea una propia
    r = gestion.guardar_plantilla(conn, "Comunicaciones comerciales", ["Acepto recibir novedades del centro.", " "],
                                  False, ids["admin"])
    assert r["version"].startswith("centro-")
    gestion.guardar_plantilla(conn, "Alisado con keratina", ["Me han explicado el tratamiento."], True, ids["admin"])
    lista = {p["nombre"]: p for p in gestion.plantillas(conn, perfil)}
    assert lista["Comunicaciones comerciales"]["origen"] == "cambiada"
    assert lista["Comunicaciones comerciales"]["parrafos"] == ["Acepto recibir novedades del centro."]
    assert lista["Alisado con keratina"]["origen"] == "propia"
    nuevo = consentimientos.firmar(conn, ids["c"][1], "Comunicaciones comerciales", FIRMA, ids["p"][0],
                                   perfil.consentimientos, disponibles_centro=gestion.plantillas(conn, perfil))
    doc = consentimientos.ver(conn, nuevo)
    assert "Acepto recibir novedades del centro." in doc["documento"] and doc["version"].startswith("centro-")
    assert consentimientos.ver(conn, firmado)["documento"] == texto_antes and consentimientos.verificar(conn, firmado)
    # la propia pide explicación; desactivada ya no se puede firmar
    with pytest.raises(DatoNoValido, match="explicado"):
        consentimientos.firmar(conn, ids["c"][0], "Alisado con keratina", FIRMA, ids["p"][0], perfil.consentimientos,
                               disponibles_centro=gestion.plantillas(conn, perfil))
    gestion.activar_plantilla(conn, perfil, "Alisado con keratina", False, ids["admin"])
    with pytest.raises(DatoNoValido, match="no tiene activo"):
        consentimientos.firmar(conn, ids["c"][0], "Alisado con keratina", FIRMA, ids["p"][0], perfil.consentimientos,
                               explicacion="x", disponibles_centro=gestion.plantillas(conn, perfil))
    # una del programa se puede desactivar sin cambiar su texto, y volver a la del programa
    gestion.activar_plantilla(conn, perfil, "Prueba de alergia al tinte", False, ids["admin"])
    t = next(p for p in gestion.plantillas(conn, perfil, todas=True) if p["nombre"] == "Prueba de alergia al tinte")
    version_programa = consentimientos.plantillas()["Prueba de alergia al tinte"]["version"]
    assert t["activa"] is False and t["version"] == version_programa
    gestion.volver_a_la_del_programa(conn, "Comunicaciones comerciales")
    lista = {p["nombre"]: p for p in gestion.plantillas(conn, perfil)}
    assert lista["Comunicaciones comerciales"]["origen"] == "programa"
    with pytest.raises(DatoNoValido, match="es del centro"):
        gestion.volver_a_la_del_programa(conn, "Alisado con keratina")
    with pytest.raises(DatoNoValido, match="al menos un párrafo"):
        gestion.guardar_plantilla(conn, "Vacía", ["  "], True, ids["admin"])


def test_textos_de_avisos_propios(conn, ids):
    corte = ids["serv"]["Corte de pelo"]
    cliente = crear_cliente(conn, "Lucía", "Inventada", telefono="600000009", acepta_comunicaciones=True)
    agenda.crear_cita(conn, cliente, ids["p"][0], corte, f"{MARTES}T10:15", sala_id=ids["s"][0])
    with pytest.raises(DatoNoValido, match="no tiene el hueco \\{servicio\\}"):
        avisos.cambiar_texto(conn, "cumpleanos", "Felicidades, {nombre}, por tu {servicio}")
    with pytest.raises(DatoNoValido, match="llave sin cerrar"):
        avisos.cambiar_texto(conn, "recordatorio", "Hola {nombre")
    avisos.cambiar_texto(conn, "recordatorio", "¡Hola, {nombre}! Mañana {dia} a las {hora}: {servicio}. {centro}.")
    avisos.cambiar_config(conn, "recordatorio", activo=True)
    avisos.generar(conn, date.fromisoformat(LUNES))
    texto = conn.execute("SELECT texto FROM aviso WHERE tipo = 'recordatorio'").fetchone()[0]
    assert texto == "¡Hola, Lucía! Mañana 12/01/2027 a las 10:15: Corte de pelo. Peluquería Ficticia Ejemplo."
    conf = {c["tipo"]: c for c in avisos.config(conn)}
    assert conf["recordatorio"]["texto_actual"].startswith("¡Hola") and conf["resena"]["texto"] is None
    avisos.cambiar_texto(conn, "recordatorio", None)
    assert {c["tipo"]: c for c in avisos.config(conn)}["recordatorio"]["texto"] is None
    # un nombre con llaves no se vuelve a sustituir
    assert avisos.componer("Hola, {nombre}.", {"nombre": "{centro}", "centro": "X"}) == "Hola, {centro}."


# --- Primer arranque con horario y salas ----------------------------------------------------------------------


def test_primer_arranque_con_horario_y_salas():
    c = db.abrir(":memory:")
    horario = [perfiles.Tramo(dia_semana=d, abre="10:00", cierra="19:00") for d in range(5)]
    dire = [perfiles.PersonaAlta(nombre="Dir", rol="admin", pin="5827")]
    perfiles.iniciar_centro(c, "estetica", "Centro Ejemplo", dire,
                            horario=horario, salas=["Cabina Rosa", "Cabina  Azul"])
    assert [f[0] for f in c.execute("SELECT nombre FROM sala ORDER BY id")] == ["Cabina Rosa", "Cabina Azul"]
    assert c.execute("SELECT COUNT(*) FROM horario").fetchone()[0] == 5
    c2 = db.abrir(":memory:")
    with pytest.raises(DatoNoValido, match="mismo nombre"):
        perfiles.iniciar_centro(c2, "estetica", "X", [perfiles.PersonaAlta(nombre="Dir", rol="admin", pin="5827")],
                                salas=["Cabina", "cabina"])
    with pytest.raises(DatoNoValido, match="se pisan"):
        perfiles.iniciar_centro(c2, "estetica", "X", [perfiles.PersonaAlta(nombre="Dir", rol="admin", pin="5827")],
                                horario=[perfiles.Tramo(dia_semana=0, abre="09:00", cierra="14:00"),
                                         perfiles.Tramo(dia_semana=0, abre="13:00", cierra="15:00")])
    with pytest.raises(DatoNoValido, match="mismo nombre"):
        perfiles.iniciar_centro(c2, "estetica", "X", [
            perfiles.PersonaAlta(nombre="Ana", rol="admin", pin="5827"),
            perfiles.PersonaAlta(nombre="ana ", rol="profesional", pin="6827")])
    assert c2.execute("SELECT COUNT(*) FROM centro").fetchone()[0] == 0


# --- API: solo dirección, sesiones y agenda -------------------------------------------------------------------


@pytest.fixture
def http():
    c = db.abrir(":memory:", hilos=True)
    cliente = TestClient(app_mod.crear_app(c))
    demo.crear_demo(c, "peluqueria", hoy=date.fromisoformat(LUNES))
    ids = {f["nombre"]: f["id"] for f in c.execute("SELECT id, nombre FROM persona")}
    yield cliente, ids, c
    c.close()


def entrar(cliente, ids, nombre, pin=None):
    r = cliente.post("/api/sesion", json={"persona_id": ids[nombre], "pin": pin or PINES[nombre]})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_api_gestion_solo_direccion(http):
    cliente, ids, _ = http
    for nombre in ("Recepción Demo", "Profesional Uno"):
        cab = entrar(cliente, ids, nombre)
        assert cliente.get("/api/gestion", headers=cab).status_code == 403
        assert cliente.post("/api/gestion/servicios", headers=cab,
                            json={"nombre": "X", "duracion_min": 30, "precio_cent": 100}).status_code == 403
        assert cliente.put("/api/gestion/horario", headers=cab, json={"tramos": []}).status_code == 403
        assert cliente.patch(f"/api/gestion/personas/{ids['Profesional Dos']}", headers=cab,
                             json={"comision_servicios_bp": 9000}).status_code == 403
    cab = entrar(cliente, ids, "Admin Demo")
    g = cliente.get("/api/gestion", headers=cab).json()
    assert {p["nombre"] for p in g["equipo"]} == set(PINES) and g["sala"]["plural"] == "puestos"
    assert len(g["horario"]) == 11 and g["servicios"] and g["productos"]
    assert cliente.post("/api/gestion/servicios", headers=cab,
                        json={"nombre": "X", "duracion_min": 30, "precio_cent": 100, "cosa": 1}).status_code == 422


def test_api_baja_y_pin_cierran_la_sesion_de_esa_persona(http):
    cliente, ids, _ = http
    admin = entrar(cliente, ids, "Admin Demo")
    recep = entrar(cliente, ids, "Recepción Demo")
    assert cliente.get("/api/catalogo", headers=recep).status_code == 200
    r = cliente.post(f"/api/gestion/personas/{ids['Recepción Demo']}/pin", headers=admin, json={"pin": "8053"})
    assert r.status_code == 200
    assert cliente.get("/api/catalogo", headers=recep).status_code == 401
    recep = entrar(cliente, ids, "Recepción Demo", "8053")
    r = cliente.patch(f"/api/gestion/personas/{ids['Recepción Demo']}", headers=admin, json={"rol": "profesional"})
    assert r.status_code == 200
    assert cliente.get("/api/catalogo", headers=recep).status_code == 401
    r = cliente.patch(f"/api/gestion/personas/{ids['Recepción Demo']}", headers=admin, json={"activa": False})
    assert r.status_code == 200
    assert cliente.post("/api/sesion", json={"persona_id": ids["Recepción Demo"], "pin": "8053"}).status_code == 401
    assert ids["Recepción Demo"] not in [p["id"] for p in cliente.get("/api/estado").json()["equipo"]]
    # cambiar el propio PIN no cierra la propia sesión
    r = cliente.post(f"/api/gestion/personas/{ids['Admin Demo']}/pin", headers=admin, json={"pin": "7140"})
    assert r.status_code == 200 and cliente.get("/api/catalogo", headers=admin).status_code == 200
    r = cliente.patch(f"/api/gestion/personas/{ids['Admin Demo']}", headers=admin, json={"activa": False})
    assert r.status_code == 400 and "darte de baja" in r.json()["detalle"]


def test_api_agenda_ensena_festivos_y_horario_de_cada_persona(http):
    cliente, ids, _ = http
    cab = entrar(cliente, ids, "Admin Demo")
    uno, dos = ids["Profesional Uno"], ids["Profesional Dos"]
    r = cliente.put(f"/api/gestion/personas/{uno}/horario", headers=cab,
                    json={"tramos": [{"dia_semana": d, "abre": "09:30", "cierra": "14:00"} for d in range(5)]})
    assert r.status_code == 200, r.text
    assert len(r.json()["horario"]) == 5
    r = cliente.post("/api/gestion/festivos", headers=cab,
                     json={"desde": MARTES, "motivo": "Formación", "persona_id": dos})
    assert r.status_code == 201 and r.json()["dias"] == 1
    cliente.post("/api/gestion/festivos", headers=cab, json={"desde": "2027-01-13", "motivo": "Fiesta local"})
    ag = cliente.get(f"/api/agenda?dia={LUNES}", headers=cab).json()
    col = {c["id"]: c for c in ag["columnas"]}
    assert col[uno]["tramos"] == [{"abre": "09:30", "cierra": "14:00"}] and col[uno]["ausencia"] is None
    assert len(col[dos]["tramos"]) == 2
    ag = cliente.get(f"/api/agenda?dia={MARTES}", headers=cab).json()
    col = {c["id"]: c for c in ag["columnas"]}
    assert col[dos]["tramos"] == [] and col[dos]["ausencia"] == "Formación"
    sem = cliente.get(f"/api/agenda?dia={LUNES}&vista=semana&persona_id={uno}", headers=cab).json()
    miercoles = sem["dias"][2]
    assert miercoles["festivo"] == "Fiesta local" and miercoles["tramos"] == [] and miercoles["tramos_persona"] == []
    assert sem["dias"][0]["tramos_persona"] == [{"abre": "09:30", "cierra": "14:00"}]
    # la cita en la tarde del lunes de Profesional Uno se rechaza con un motivo claro
    serv = cliente.get("/api/catalogo", headers=cab).json()["servicios"][0]["id"]
    sala = cliente.get("/api/catalogo", headers=cab).json()["salas"][0]["id"]
    r = cliente.post("/api/citas", headers=cab, json={"cliente_id": 1, "persona_id": uno, "servicio_id": serv,
                                                      "inicio": f"{LUNES}T17:00", "sala_id": sala})
    assert r.status_code == 400 and "no trabaja a esa hora" in r.json()["detalle"]


def test_api_plantillas_y_avisos_desde_gestion(http):
    cliente, ids, _ = http
    cab = entrar(cliente, ids, "Admin Demo")
    r = cliente.put("/api/gestion/plantillas", headers=cab,
                    json={"nombre": "Alisado con keratina", "parrafos": ["Me han explicado el tratamiento."]})
    assert r.status_code == 200
    nombres = [p["nombre"] for p in cliente.get("/api/consentimientos/plantillas", headers=cab).json()["plantillas"]]
    assert "Alisado con keratina" in nombres
    r = cliente.post("/api/gestion/plantillas/activar", headers=cab, json={"nombre": "Alisado con keratina",
                                                                           "activa": False})
    assert r.status_code == 200
    nombres = [p["nombre"] for p in cliente.get("/api/consentimientos/plantillas", headers=cab).json()["plantillas"]]
    assert "Alisado con keratina" not in nombres
    r = cliente.patch("/api/avisos/config/cumpleanos", headers=cab, json={"texto": "¡Felicidades, {nombre}!"})
    assert r.status_code == 200
    assert {t["tipo"]: t for t in r.json()["tipos"]}["cumpleanos"]["texto_actual"] == "¡Felicidades, {nombre}!"
    r = cliente.patch("/api/avisos/config/cumpleanos", headers=cab, json={"texto": "Hola {apellido}"})
    assert r.status_code == 400 and "{nombre}" in r.json()["detalle"]
    r = cliente.patch("/api/avisos/config/cumpleanos", headers=cab, json={"texto_del_programa": True})
    assert {t["tipo"]: t for t in r.json()["tipos"]}["cumpleanos"]["texto"] is None


def test_api_arranque_con_horario_y_salas():
    c = db.abrir(":memory:", hilos=True)
    cliente = TestClient(app_mod.crear_app(c))
    r = cliente.post("/api/arranque", json={
        "sector": "dental", "nombre": "Clínica   Inventada", "con_ejemplos": True,
        "equipo": [{"nombre": "Dirección", "rol": "admin", "pin": "5827", "tiene_agenda": False}],
        "horario": [{"dia_semana": d, "abre": "09:00", "cierra": "18:00"} for d in range(5)],
        "salas": ["Gabinete A", "Gabinete B", "Gabinete C"]})
    assert r.status_code == 201, r.text
    salas = [f[0] for f in c.execute("SELECT nombre FROM sala ORDER BY id")]
    assert salas == ["Gabinete A", "Gabinete B", "Gabinete C"]
    assert c.execute("SELECT nombre FROM centro").fetchone()[0] == "Clínica Inventada"
    est = cliente.get("/api/estado").json()
    assert {s["sector"]: s for s in est["sectores"]}["dental"]["salas"] == "gabinetes"
