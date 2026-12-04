"""Peluquería terminada (B3): visitas sin cobrar, reseña con enlace de Google, correo en modo de prueba,
avisos que se preparan solos al abrir «Hoy», detalle de comisiones por persona y fórmulas comparables.
Todo inventado; nada se envía."""

import email
import sqlite3
from datetime import date, timedelta
from email import policy

import pytest
from centros import agenda, avisos, comisiones, correo, db, demo, formulas
from centros import app as app_mod
from centros.caja import Linea, Pago, cobrar
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from conftest import LUNES
from fastapi.testclient import TestClient

CORTE = "Corte de pelo"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
ENLACE = "https://resenas.ejemplo.invalid/peluqueria-ficticia"


def _visita_sin_cobrar(conn, ids, dia=LUNES, hora="10:00", cliente=None):
    cid = agenda.crear_cita(conn, cliente or ids["c"][0], ids["p"][0], ids["serv"][CORTE], f"{dia}T{hora}",
                            sala_id=ids["s"][0])
    agenda.marcar_llegada(conn, cid, f"{dia}T{hora}")
    return cid


def _con_correo(conn, nombre, email_=None, telefono=None, nacimiento=None, acepta=True):
    return crear_cliente(conn, nombre, "Inventada", email=email_, telefono=telefono, fecha_nacimiento=nacimiento,
                         acepta_comunicaciones=acepta)


# --- Migración ----------------------------------------------------------------------------------------------


def test_migracion_10_conserva_los_avisos_y_sus_claves():
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    for numero, ruta in db.migraciones():
        if numero > 9:
            break
        conn.executescript(f"BEGIN;\n{ruta.read_text(encoding='utf-8')}\nPRAGMA user_version = {numero};\nCOMMIT;")
    conn.execute("INSERT INTO centro (id, nombre, sector, creado) VALUES (1, 'Centro Inventado', 'peluqueria', 'x')")
    conn.execute("INSERT INTO cliente (nombre, creado) VALUES ('Clienta Inventada', 'x')")
    conn.execute("UPDATE aviso_config SET activo = 1, texto = 'Hola, {nombre}.' WHERE tipo = 'cumpleanos'")
    conn.execute("INSERT INTO aviso (tipo, clave, cliente_id, para_dia, canal, destino, texto, estado, generado_en)"
                 " VALUES ('cumpleanos', 'cumpleanos:1:2026', 1, '2026-12-01', 'telefono', '600000000', 'Hola',"
                 " 'hecho_a_mano', '2026-12-01T09:00')")
    assert db.migrar(conn) >= 10
    a = conn.execute("SELECT * FROM aviso").fetchone()
    assert (a["clave"], a["estado"], a["resuelto_en"]) == ("cumpleanos:1:2026", "hecho_a_mano", None)
    conf = {f["tipo"]: dict(f) for f in conn.execute("SELECT * FROM aviso_config")}
    assert conf["cumpleanos"]["activo"] == 1 and conf["cumpleanos"]["texto"] == "Hola, {nombre}."
    assert conf["sin_cobrar"] == {"tipo": "sin_cobrar", "activo": 0, "dias": 7, "texto": None, "enlace": None,
                                  "por_correo": 0}
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    sql = conn.execute("SELECT sql FROM sqlite_master WHERE name = 'aviso'").fetchone()[0]
    assert '"aviso_config"' in sql and "aviso_config_nueva" not in sql  # la clave ajena sigue a la tabla buena
    with pytest.raises(sqlite3.IntegrityError):  # y funciona
        conn.execute("INSERT INTO aviso (tipo, clave, cliente_id, para_dia, canal, destino, texto, generado_en)"
                     " VALUES ('otro', 'k', 1, 'd', 'telefono', '6', 't', 'g')")


# --- Visitas sin cobrar -------------------------------------------------------------------------------------


def test_visita_sin_cobrar_se_avisa_el_dia_despues_y_cada_semana_hasta_cobrarla(conn, ids):
    crear = ids["c"][0]
    conn.execute("UPDATE cliente SET telefono = '600111222', acepta_comunicaciones = 0 WHERE id = ?", (crear,))
    cita = _visita_sin_cobrar(conn, ids)
    otra = _visita_sin_cobrar(conn, ids, hora="11:00", cliente=ids["c"][1])  # sin teléfono ni correo: sin aviso
    hoy_lunes = date.fromisoformat(LUNES)
    assert [v["cita_id"] for v in avisos.visitas_sin_cobrar(conn, hoy_lunes)] == []  # del mismo día, aún no
    assert [v["cita_id"] for v in avisos.visitas_sin_cobrar(conn, hoy_lunes + timedelta(days=1))] == [cita, otra]
    assert avisos.generar(conn, hoy_lunes + timedelta(days=1)) == []  # apagado
    avisos.cambiar_config(conn, "sin_cobrar", activo=True)
    nuevos = avisos.generar(conn, hoy_lunes + timedelta(days=1))
    assert len(nuevos) == 1  # no pide aceptar comunicaciones: es parte del servicio
    a = avisos.del_dia(conn, "2027-01-12")[0]
    assert a["tipo"] == "sin_cobrar" and "11/01/2027" in a["texto"] and "18,00 €" in a["texto"]
    for d in range(2, 8):  # la misma semana no se repite
        assert avisos.generar(conn, hoy_lunes + timedelta(days=d)) == []
    assert len(avisos.generar(conn, hoy_lunes + timedelta(days=8))) == 1  # a la semana, otra vez
    cobrar(conn, "2027-01-19T10:00", ids["admin"], [Linea("servicio", ids["serv"][CORTE], cita_id=cita)],
           [Pago("efectivo", 1800)], cliente_id=crear)
    assert avisos.generar(conn, hoy_lunes + timedelta(days=15)) == []  # cobrada: se acabó
    assert [v["cita_id"] for v in avisos.visitas_sin_cobrar(conn, hoy_lunes + timedelta(days=15))] == [otra]
    # más de 90 días: ya no se reclama desde aquí
    assert avisos.visitas_sin_cobrar(conn, hoy_lunes + timedelta(days=92)) == []


def test_sin_cobrar_sale_el_primer_dia_que_se_abre(conn, ids):
    conn.execute("UPDATE cliente SET telefono = '600111222' WHERE id = ?", (ids["c"][0],))
    _visita_sin_cobrar(conn, ids)
    avisos.cambiar_config(conn, "sin_cobrar", activo=True, dias=3)
    lunes = date.fromisoformat(LUNES)
    assert len(avisos.generar(conn, lunes + timedelta(days=2))) == 1  # el día después nadie abrió
    assert avisos.generar(conn, lunes + timedelta(days=3)) == []
    assert len(avisos.generar(conn, lunes + timedelta(days=4))) == 1  # tanda siguiente (cada 3 días)


# --- Reseña con enlace de Google ----------------------------------------------------------------------------


@pytest.mark.parametrize("malo", ["http://ejemplo.es/r", "javascript:alert(1)", "https://", "https://sin punto",
                                  "https://ejemplo.es/<b>", "ejemplo.es/resena"])
def test_enlace_de_resena_valido(conn, malo):
    with pytest.raises(DatoNoValido, match="https://"):
        avisos.cambiar_config(conn, "resena", enlace=malo)


def test_resena_lleva_el_enlace_y_no_se_enciende_sin_el(conn, ids):
    with pytest.raises(DatoNoValido, match="enlace"):
        avisos.cambiar_config(conn, "resena", activo=True)
    avisos.cambiar_config(conn, "resena", activo=True, enlace=ENLACE)
    with pytest.raises(DatoNoValido, match="enlace"):  # encendido, no se puede quitar el enlace
        avisos.cambiar_config(conn, "resena", enlace="")
    assert {t["tipo"]: t for t in avisos.config(conn)}["resena"]["enlace"] == ENLACE
    # Un texto propio sin {enlace} deja quitar el enlace.
    avisos.cambiar_texto(conn, "resena", "Gracias, {nombre}. ¡Hasta pronto!")
    avisos.cambiar_config(conn, "resena", enlace="")
    with pytest.raises(DatoNoValido, match="enlace"):  # y volver a poner {enlace} sin enlace, no
        avisos.cambiar_texto(conn, "resena", "Gracias, {nombre}: {enlace}")
    with pytest.raises(DatoNoValido, match="enlace"):
        avisos.cambiar_texto(conn, "resena", None)  # volver al del programa, que lleva {enlace}, tampoco
    assert {t["tipo"]: t for t in avisos.config(conn)}["resena"]["texto"] is not None  # no se ha cambiado
    avisos.cambiar_config(conn, "resena", enlace=ENLACE)
    avisos.cambiar_texto(conn, "resena", None)
    cliente = _con_correo(conn, "Rita", telefono="600222333")
    cid = agenda.crear_cita(conn, cliente, ids["p"][0], ids["serv"][CORTE], f"{LUNES}T10:00", sala_id=ids["s"][0])
    conn.execute("UPDATE cita SET estado = 'hecha' WHERE id = ?", (cid,))
    avisos.generar(conn, date(2027, 1, 12))
    a = avisos.del_dia(conn, "2027-01-12")[0]
    assert a["tipo"] == "resena" and a["texto"].endswith(ENLACE)


# --- Correo en modo de prueba -------------------------------------------------------------------------------


def _cumple_hoy(conn, nombre, **kw):
    return _con_correo(conn, nombre, nacimiento="1990-01-12", **kw)


def test_correo_se_compone_entero_y_se_guarda_sin_salir(conn, ids):
    avisos.cambiar_config(conn, "cumpleanos", activo=True)
    con_correo = _cumple_hoy(conn, "Eva", email_="eva@ejemplo.invalid", telefono="600333444")
    sin_correo = _cumple_hoy(conn, "Fran", telefono="600555666")
    avisos.generar(conn, date(2027, 1, 12))
    por_cliente = {a["cliente_id"]: a for a in avisos.del_dia(conn, "2027-01-12")}
    with pytest.raises(DatoNoValido, match="correo del centro"):
        correo.enviar_aviso(conn, por_cliente[con_correo]["id"], ids["admin"])
    with pytest.raises(DatoNoValido, match="correo no parece"):
        correo.cambiar_remitente(conn, "no es un correo")
    correo.cambiar_remitente(conn, "hola@peluqueria.invalid")
    with pytest.raises(DatoNoValido, match="no tiene correo"):
        correo.enviar_aviso(conn, por_cliente[sin_correo]["id"], ids["admin"])
    correo_id = correo.enviar_aviso(conn, por_cliente[con_correo]["id"], ids["admin"])
    msg = email.message_from_string(correo.mensaje(conn, correo_id), policy=policy.default)
    assert msg["To"].addresses[0].addr_spec == "eva@ejemplo.invalid"
    assert msg["From"].addresses[0].addr_spec == "hola@peluqueria.invalid"
    assert msg["From"].addresses[0].display_name == "Peluquería Ficticia Ejemplo"
    assert msg["Subject"] == "¡Feliz cumpleaños de parte de Peluquería Ficticia Ejemplo!"
    assert "Eva" in msg.get_content() and msg["Message-ID"] and msg["Date"]
    estado = {a["cliente_id"]: a["estado"] for a in avisos.del_dia(conn, "2027-01-12")}
    assert estado == {con_correo: "enviado", sin_correo: "preparado"}
    with pytest.raises(DatoNoValido, match="resuelto"):  # dos veces, no
        correo.enviar_aviso(conn, por_cliente[con_correo]["id"], ids["admin"])
    with pytest.raises(DatoNoValido, match="resuelto"):
        avisos.marcar(conn, por_cliente[con_correo]["id"], "descartado")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE correo SET para = 'otra@ejemplo.invalid'")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM correo")
    assert [c["modo"] for c in correo.bandeja(conn)] == ["prueba"]


def test_cabeceras_sin_saltos_de_linea(conn, ids):
    conn.execute("UPDATE centro SET nombre = ?", ("Centro\nBcc: espia@ejemplo.invalid",))
    correo.cambiar_remitente(conn, "hola@peluqueria.invalid")
    avisos.cambiar_config(conn, "cumpleanos", activo=True)
    _cumple_hoy(conn, "Gala", email_="gala@ejemplo.invalid")
    avisos.generar(conn, date(2027, 1, 12))
    correo_id = correo.enviar_aviso(conn, avisos.del_dia(conn, "2027-01-12")[0]["id"], None)
    msg = email.message_from_string(correo.mensaje(conn, correo_id), policy=policy.default)
    assert msg["Bcc"] is None and "espia" not in "".join(msg.keys()).lower()


def test_automaticos_solo_los_tipos_por_correo_y_a_quien_tiene_correo(conn, ids):
    avisos.cambiar_config(conn, "cumpleanos", activo=True)
    avisos.cambiar_config(conn, "recordatorio", activo=True, por_correo=True)
    con_correo = _cumple_hoy(conn, "Hana", email_="hana@ejemplo.invalid")
    sin_correo = _con_correo(conn, "Iker", telefono="600777888")
    for cliente, hora in ((con_correo, "10:00"), (sin_correo, "11:00")):
        agenda.crear_cita(conn, cliente, ids["p"][0], ids["serv"][CORTE], f"2027-01-13T{hora}", sala_id=ids["s"][0])
    avisos.generar(conn, date(2027, 1, 12))
    assert correo.enviar_automaticos(conn, "2027-01-12") == []  # sin correo del centro no sale nada
    correo.cambiar_remitente(conn, "hola@peluqueria.invalid")
    assert len(correo.enviar_automaticos(conn, "2027-01-12")) == 1
    estado = {(a["tipo"], a["cliente_id"]): a["estado"] for a in avisos.del_dia(conn, "2027-01-12")}
    assert estado == {("recordatorio", con_correo): "enviado", ("recordatorio", sin_correo): "preparado",
                      ("cumpleanos", con_correo): "preparado"}  # el cumpleaños no va por correo
    assert correo.enviar_automaticos(conn, "2027-01-12") == []  # no se repite


# --- API ----------------------------------------------------------------------------------------------------


@pytest.fixture
def http():
    c = db.abrir(":memory:", hilos=True)
    cliente = TestClient(app_mod.crear_app(c))
    demo.crear_demo(c, "peluqueria", hoy=date.today())
    ids = {f["nombre"]: f["id"] for f in c.execute("SELECT id, nombre FROM persona")}
    yield cliente, ids, c
    c.close()


def entrar(cliente, ids, nombre):
    r = cliente.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_api_hoy_prepara_los_avisos_y_manda_los_de_correo(http):
    cliente, ids, conn = http
    admin, recep, prof = (entrar(cliente, ids, n) for n in ("Admin Demo", "Recepción Demo", "Profesional Uno"))
    hoy = date.today()
    nacimiento = f"1990-{hoy.month:02d}-{hoy.day:02d}" if (hoy.month, hoy.day) != (2, 29) else "1992-02-29"
    _con_correo(conn, "Clienta Correo", email_="clienta@ejemplo.invalid", nacimiento=nacimiento)
    _con_correo(conn, "Cliente Teléfono", telefono="600999000", nacimiento=nacimiento)
    assert cliente.patch("/api/avisos/config/cumpleanos", headers=recep, json={"por_correo": True}).status_code == 403
    r = cliente.patch("/api/avisos/config/cumpleanos", headers=admin, json={"activo": True, "por_correo": True})
    assert r.status_code == 200 and {t["tipo"]: t for t in r.json()["tipos"]}["cumpleanos"]["por_correo"] is True
    r = cliente.patch("/api/avisos/config/resena", headers=admin, json={"activo": True})
    assert r.status_code == 400 and "enlace" in r.text  # sin enlace no se enciende…
    r = cliente.patch("/api/avisos/config/resena", headers=admin, json={"activo": True, "enlace": ENLACE})
    assert r.status_code == 200  # …y con enlace, sí, en la misma llamada
    assert cliente.put("/api/correo", headers=recep, json={"remitente": "a@b.es"}).status_code == 403
    assert cliente.put("/api/correo", headers=admin, json={"remitente": "hola@demo.invalid"}).status_code == 200

    h = cliente.get("/api/hoy", headers=recep).json()
    por_mandar = {a["cliente"] for a in h["avisos_por_mandar"]}
    assert por_mandar == {"Cliente Teléfono Inventada"}  # el de correo ya salió (modo de prueba)
    bandeja = cliente.get("/api/correo", headers=recep).json()
    assert bandeja["modo"] == "prueba" and [c["para"] for c in bandeja["correos"]] == ["clienta@ejemplo.invalid"]
    crudo = cliente.get(f"/api/correo/{bandeja['correos'][0]['id']}", headers=admin)
    assert crudo.status_code == 200 and "To: Clienta Correo Inventada <clienta@ejemplo.invalid>" in crudo.text
    assert cliente.get("/api/hoy", headers=recep).json()["avisos_por_mandar"] == h["avisos_por_mandar"]  # no duplica
    # Un profesional no ve avisos ni bandeja (ni los prepara al abrir «Hoy»).
    assert cliente.get("/api/hoy", headers=prof).json()["avisos_por_mandar"] is None
    assert cliente.get("/api/correo", headers=prof).status_code == 403
    # Mandar a mano por correo: el de teléfono no tiene correo.
    aviso = h["avisos_por_mandar"][0]
    r = cliente.post(f"/api/avisos/{aviso['id']}/correo", headers=recep)
    assert r.status_code == 400 and "no tiene correo" in r.text
    r = cliente.post(f"/api/avisos/{aviso['id']}/estado", headers=recep, json={"estado": "hecho_a_mano"})
    assert r.status_code == 200
    assert cliente.get("/api/hoy", headers=recep).json()["avisos_por_mandar"] == []


def test_api_hoy_visitas_sin_cobrar_de_dias_anteriores(http):
    cliente, ids, conn = http
    recep = entrar(cliente, ids, "Recepción Demo")
    cita = conn.execute("SELECT * FROM cita ORDER BY id").fetchone()
    dia = date.fromisoformat(cita["inicio"][:10])
    agenda.marcar_llegada(conn, cita["id"], cita["inicio"])
    r = cliente.get(f"/api/hoy?dia={(dia + timedelta(days=1)).isoformat()}", headers=recep).json()
    assert [v["cita_id"] for v in r["sin_cobrar_anteriores"]] == [cita["id"]]
    v = r["sin_cobrar_anteriores"][0]
    assert v["servicio_id"] == cita["servicio_id"] and v["cliente_id"] == cita["cliente_id"] and v["precio_cent"] > 0


def test_api_detalle_de_comisiones(http):
    cliente, ids, conn = http
    admin, uno, dos = (entrar(cliente, ids, n) for n in ("Admin Demo", "Profesional Uno", "Profesional Dos"))
    p1, p2 = ids["Profesional Uno"], ids["Profesional Dos"]
    servicio = conn.execute("SELECT id, precio_cent FROM servicio WHERE precio_cent > 0 ORDER BY id").fetchone()
    hoy = date.today().isoformat()
    for persona in (p1, p1, p2):
        cobrar(conn, f"{hoy}T10:00", ids["Admin Demo"], [Linea("servicio", servicio["id"], persona_id=persona)],
               [Pago("tarjeta", servicio["precio_cent"])])
    r = cliente.get(f"/api/comisiones/{p1}?desde={hoy}&hasta={hoy}", headers=uno).json()
    assert r["persona"] == "Profesional Uno" and len(r["lineas"]) == 2
    assert r["resumen"]["comision_servicios_cent"] == comisiones._redondeo(2 * servicio["precio_cent"], 1000)
    assert r["resumen"]["lineas_servicios"] == 2 and r["resumen"]["porcentajes_servicios_bp"] == [1000]
    assert all(x["bp"] == 1000 and x["clase"] == "servicios" for x in r["lineas"])
    assert cliente.get(f"/api/comisiones/{p2}?desde={hoy}&hasta={hoy}", headers=uno).status_code == 403
    assert cliente.get(f"/api/comisiones/{p2}?desde={hoy}&hasta={hoy}", headers=dos).status_code == 200
    assert len(cliente.get(f"/api/comisiones/{p2}?desde={hoy}&hasta={hoy}", headers=admin).json()["lineas"]) == 1
    assert cliente.get(f"/api/comisiones/9999?desde={hoy}&hasta={hoy}", headers=admin).status_code == 404
    malo = cliente.get(f"/api/comisiones/{p1}?desde=2025-01-01&hasta={hoy}", headers=admin)
    assert malo.status_code == 400 and "un año" in malo.text


def test_detalle_de_comisiones_sin_anulados_y_con_producto(conn, ids):
    from centros import caja

    conn.execute("UPDATE persona SET comision_servicios_bp = 1000, comision_productos_bp = 500 WHERE id = ?",
                 (ids["p"][0],))
    conn.execute("UPDATE producto SET stock = 5")
    prod = next(iter(ids["prod"].values()))
    precio = conn.execute("SELECT precio_cent FROM producto WHERE id = ?", (prod,)).fetchone()[0]
    t1 = cobrar(conn, f"{LUNES}T10:00", ids["admin"], [Linea("servicio", ids["serv"][CORTE], persona_id=ids["p"][0]),
                                                      Linea("producto", prod, persona_id=ids["p"][0])],
                [Pago("tarjeta", 1800 + precio)])
    cobrar(conn, f"{LUNES}T11:00", ids["admin"], [Linea("servicio", ids["serv"][CORTE], persona_id=ids["p"][0])],
           [Pago("efectivo", 1800)])
    caja.anular(conn, t1 if isinstance(t1, int) else t1["id"], "Error al cobrar", ids["admin"], f"{LUNES}T12:00")
    lineas = comisiones.detalle(conn, LUNES, LUNES, ids["p"][0])
    assert [(x["clase"], x["base_cent"], x["comision_cent"]) for x in lineas] == [("servicios", 1800, 180)]


# --- Fórmulas comparables -----------------------------------------------------------------------------------


def test_formulas_ordenadas_para_comparar(conn, ids):
    cliente = ids["c"][0]
    formulas.registrar(conn, cliente, ids["p"][0], "Marca Ficticia", "7.1", fecha="2026-11-01", oxidante="20 vol",
                       tiempo_min=35)
    formulas.registrar(conn, cliente, ids["p"][1], "Marca Ficticia", "7.13", fecha="2026-12-01", oxidante="20 vol",
                       tiempo_min=30, resultado="Más cálido")
    lista = formulas.de_cliente(conn, cliente)
    assert [f["tono"] for f in lista] == ["7.13", "7.1"]  # la última primero: la que se compara con las demás
    assert lista[0]["persona"] == "Profesional Dos" and lista[1]["persona"] == "Profesional Uno"


def test_el_servidor_prepara_los_avisos_solo(http):
    """El hilo del servidor prepara los avisos del día aunque nadie abra «Hoy» (y no duplica)."""
    cliente, ids, conn = http
    hoy = date.today()
    nacimiento = f"1990-{hoy.month:02d}-{hoy.day:02d}" if (hoy.month, hoy.day) != (2, 29) else "1992-02-29"
    _con_correo(conn, "Nora", email_="nora@ejemplo.invalid", nacimiento=nacimiento)
    avisos.cambiar_config(conn, "cumpleanos", activo=True, por_correo=True)
    correo.cambiar_remitente(conn, "hola@demo.invalid")
    estado = cliente.app.state.centros
    assert app_mod.preparar_avisos(conn, estado.perfil()) == 1
    assert app_mod.preparar_avisos(conn, estado.perfil()) == 0
    assert [c["para"] for c in correo.bandeja(conn)] == ["nora@ejemplo.invalid"]
    assert app_mod.preparar_avisos(conn, None) == 0  # sin centro dado de alta, nada
    import threading
    import time

    hilo = app_mod.programar_avisos(cliente.app, cada_segundos=3600)
    time.sleep(0.2)
    assert hilo.daemon and hilo.is_alive() and hilo in threading.enumerate()
