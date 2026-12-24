"""Repaso del 24/12/2026 de lo que nadie había repasado de las clínicas: fichas, consentimientos, odontograma, planes,
agenda, avisos, comisiones e informes. Cada prueba reproduce un fallo encontrado por un revisor. Todo inventado."""

from __future__ import annotations

import base64
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import (
    avisos,
    clientes,
    comisiones,
    correo,
    db,
    demo,
    gastos,
    informes,
    nutricion,
    odontograma,
    perfiles,
    planes,
)
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

LUNES = date(2027, 1, 11)
FIRMA = "data:image/png;base64," + base64.b64encode(demo.firma_demo(5)).decode()
MADRE = {"nombre": "Madre Inventada", "relacion": "Madre", "firma_png_base64": FIRMA}
MOTIVO = "Patria potestad en exclusiva (inventado)"


class Centro:
    def __init__(self, sector, monkeypatch, tmp_path):
        self.ahora = f"{LUNES}T09:00"
        monkeypatch.setattr(app_mod, "_ahora", lambda: self.ahora)
        self.c = db.abrir(":memory:", hilos=True)
        demo.crear_demo(self.c, sector, hoy=LUNES)
        self.http = TestClient(app_mod.crear_app(self.c, carpeta_archivos=tmp_path / "archivos"))
        pines = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
        self.id, self.cab = {}, {}
        for p in self.c.execute("SELECT id, nombre, rol FROM persona ORDER BY id DESC").fetchall():
            r = self.http.post("/api/sesion", json={"persona_id": p["id"], "pin": pines[p["nombre"]]})
            self.id[p["rol"]], self.cab[p["rol"]] = p["id"], {"Authorization": "Bearer " + r.json()["token"]}

    def __call__(self, metodo, ruta, datos=None, rol="recepcion"):
        return self.http.request(metodo, "/api" + ruta, json=datos, headers=self.cab[rol])

    def cliente(self, **datos):
        r = self("POST", "/clientes", {"nombre": "Alguien Inventado", **datos})
        assert r.status_code == 201, r.text
        return r.json()["id"]

    def servicio(self):
        return self.c.execute("SELECT id FROM servicio WHERE necesita_sala = 0 ORDER BY id").fetchone() or \
            self.c.execute("SELECT id FROM servicio ORDER BY id").fetchone()

    def cita(self, cliente_id, inicio, servicio_id=None):
        s = servicio_id or self.servicio()["id"]
        h = self("GET", f"/hueco?servicio_id={s}&desde={inicio}&persona_id={self.id['profesional']}").json()["hueco"]
        r = self("POST", "/citas", {"cliente_id": cliente_id, "persona_id": h["persona_id"], "servicio_id": s,
                                    "inicio": h["inicio"], "sala_id": h["sala_id"]})
        assert r.status_code == 201, r.text
        return dict(self.c.execute("SELECT * FROM cita WHERE id = ?", (r.json()["id"],)).fetchone())

    def cobra(self, cita, rol="recepcion"):
        p = self.c.execute("SELECT precio_cent FROM servicio WHERE id = ?", (cita["servicio_id"],)).fetchone()[0]
        return self("POST", "/cobros", {"cliente_id": cita["cliente_id"], "lineas": [
            {"tipo": "servicio", "ref_id": cita["servicio_id"], "cita_id": cita["id"]}],
            "pagos": [{"forma": "tarjeta", "importe_cent": p}]}, rol)

    def estado(self, cita):
        return self.c.execute("SELECT * FROM cita WHERE id = ?", (cita["id"],)).fetchone()


@pytest.fixture
def centro(monkeypatch, tmp_path):
    hechos = []

    def crea(sector):
        hechos.append(Centro(sector, monkeypatch, tmp_path))
        return hechos[-1]

    yield crea
    for x in hechos:
        x.c.close()


# --- Fichas ---------------------------------------------------------------------------------------------------------

def test_guardar_la_ficha_abierta_no_borra_la_alergia_que_otra_persona_acaba_de_apuntar(centro):
    x = centro("dental")
    cid = x.cliente()
    vista = x("GET", f"/clientes/{cid}").json()
    assert x("PATCH", f"/clientes/{cid}", {"ficha": {"alergias": "Penicilina"}, "huella_vista": vista["huella"]},
             "profesional").status_code == 200
    r = x("PATCH", f"/clientes/{cid}", {"ficha": {}, "telefono": "600000105", "huella_vista": vista["huella"]})
    assert r.status_code == 409 and "mientras la tenías abierta" in r.text
    ahora = x("GET", f"/clientes/{cid}").json()
    assert ahora["cliente"]["ficha"] == {"alergias": "Penicilina"}
    assert x("PATCH", f"/clientes/{cid}", {"telefono": "600000105", "huella_vista": ahora["huella"]}).status_code == 200


def test_la_valoracion_abierta_no_pisa_la_version_de_otra_persona(centro):
    x = centro("fisio")
    cid = x.cliente()
    assert x("POST", f"/clientes/{cid}/historia", {"alergias": "Frutos secos", "version_vista": 0},
             "profesional").status_code == 201
    r = x("POST", f"/clientes/{cid}/historia", {"objetivos": "Correr", "version_vista": 0}, "admin")
    assert r.status_code == 409
    assert x("GET", f"/clientes/{cid}/historia", rol="admin").json()["actual"]["alergias"] == "Frutos secos"


@pytest.mark.parametrize("datos", [{"email": "begoña@ejemplo.es"}, {"email": "luis"}, {"email": "luis@"},
                                   {"fecha_nacimiento": "2990-01-01"}, {"fecha_nacimiento": "0198-05-05"},
                                   {"fecha_nacimiento": "2017-W01-1"}])
def test_correos_y_fechas_de_nacimiento_que_no_valen(centro, datos):
    assert centro("dental")("POST", "/clientes", {"nombre": "Alguien", **datos}).status_code == 400


def test_un_correo_malo_de_antes_no_tumba_hoy(centro):
    x = centro("peluqueria")
    x.ahora = f"{LUNES}T08:00"
    x.c.execute("UPDATE correo_config SET remitente = 'centro@ejemplo.invalid' WHERE id = 1")
    x.c.execute("UPDATE aviso_config SET activo = 1, por_correo = 1 WHERE tipo = 'recordatorio'")
    malo, bueno = x.cliente(email="a@ejemplo.invalid"), x.cliente(email="b@ejemplo.invalid")
    x.c.execute("UPDATE cliente SET email = 'begoña@ejemplo.invalid' WHERE id = ?", (malo,))
    manana = LUNES + timedelta(days=1)
    x.cita(malo, f"{manana}T10:00")
    x.cita(bueno, f"{manana}T11:00")
    avisos.generar(x.c, LUNES)
    hechos = correo.enviar_automaticos(x.c, LUNES.isoformat())
    assert x.c.execute("SELECT COUNT(*) FROM correo WHERE cliente_id = ?", (bueno,)).fetchone()[0] == 1 and hechos
    aviso = x.c.execute("SELECT id FROM aviso WHERE cliente_id = ?", (malo,)).fetchone()["id"]
    with pytest.raises(DatoNoValido, match="corrígelo en su ficha"):
        correo.enviar_aviso(x.c, aviso, x.id["recepcion"])


def test_buscar_por_telefono_escrito_de_otra_forma_y_por_un_nombre_en_otro_alfabeto(centro):
    x = centro("dental")
    cid = x.cliente(nombre="Олена", telefono="+34 611-22-33-44")
    for texto in ("611223344", "611 22 33 44", "+34611223344", "Олена"):
        assert [c["id"] for c in clientes.buscar(x.c, texto)] == [cid], texto
    assert clientes.buscar(x.c, "Ярослава") == []


# --- Consentimientos ------------------------------------------------------------------------------------------------

def test_un_nino_no_firma_solo_ni_el_consentimiento_ni_el_presupuesto(centro):
    x = centro("dental")
    cid = x.cliente(fecha_nacimiento="2017-01-01")
    p = x("GET", f"/consentimientos/plantillas?cliente_id={cid}").json()
    assert p["firman_otros"] is True
    datos = {"plantilla": "Extracción", "explicacion": "Se explica (inventado)"}
    r = x("POST", f"/clientes/{cid}/consentimientos", {**datos, "firma_png_base64": FIRMA}, "profesional")
    assert r.status_code == 400
    r = x("POST", f"/clientes/{cid}/consentimientos", {**datos, "firmantes": [MADRE], "motivo_un_firmante": MOTIVO},
          "profesional")
    assert r.status_code == 201 and "Madre Inventada (madre)" in r.json()["documento"], r.text
    s = x.c.execute("SELECT id FROM servicio ORDER BY id").fetchone()["id"]
    pid = planes.crear(x.c, cid, x.id["profesional"], "Plan inventado")
    planes.anadir_linea(x.c, pid, s)
    planes.presentar(x.c, pid, x.id["profesional"])
    r = x("POST", f"/planes/{pid}/aceptar_firmado", {"firma_png_base64": FIRMA})
    assert r.status_code == 400 and "firma por él o ella" in r.text
    r = x("POST", f"/planes/{pid}/aceptar_firmado", {"firma_png_base64": FIRMA, "representante": {
        "nombre": "Madre Inventada", "relacion": "Madre"}})
    assert r.status_code == 201, r.text
    assert "Firma en su nombre: Madre Inventada (madre)" in planes.aceptacion(x.c, pid)["documento"]


def _falta(x, cita):
    return x.c.execute("SELECT " + app_mod.SQL_FALTA_CONSENTIMIENTO + " FROM cita ci JOIN servicio se ON se.id ="
                       " ci.servicio_id WHERE ci.id = ?", (cita["id"],)).fetchone()[0]


def test_lo_firmado_por_los_padres_no_vale_a_los_18_ni_lo_que_firmo_de_nino(centro):
    x = centro("psicologia")
    s = x.c.execute("SELECT id, consentimiento FROM servicio WHERE consentimiento IS NOT NULL ORDER BY id").fetchone()
    joven = x.cliente(fecha_nacimiento="2009-01-20")  # cumple 18 el 20/01/2027
    r = x("POST", f"/clientes/{joven}/consentimientos", {
        "plantilla": s["consentimiento"] + " de menores", "explicacion": "Se explica (inventado)",
        "firmantes": [MADRE], "motivo_un_firmante": MOTIVO}, "profesional")
    assert r.status_code == 201, r.text
    assert _falta(x, x.cita(joven, "2027-01-19T10:00", s["id"])) is None
    assert _falta(x, x.cita(joven, "2027-01-20T10:00", s["id"])) == s["consentimiento"]
    otro = x.cliente()  # sin fecha de nacimiento; luego se apunta que tiene 10 años
    r = x("POST", f"/clientes/{otro}/consentimientos", {"plantilla": s["consentimiento"], "explicacion": "Inventada",
                                                        "firma_png_base64": FIRMA}, "profesional")
    assert r.status_code == 201, r.text
    cita = x.cita(otro, "2027-01-13T10:00", s["id"])
    assert _falta(x, cita) is None
    x.c.execute("UPDATE cliente SET fecha_nacimiento = '2017-01-01' WHERE id = ?", (otro,))
    assert _falta(x, cita) == s["consentimiento"]


def test_retirar_lo_firmado_dos_veces_y_dejar_de_recibir_publicidad(centro):
    x = centro("estetica")
    cid = x.cliente(acepta_comunicaciones=True, telefono="600000106", fecha_nacimiento="1990-01-12")
    ids = [x("POST", f"/clientes/{cid}/consentimientos", {"plantilla": "Comunicaciones comerciales",
                                                          "firma_png_base64": FIRMA}).json()["id"] for _ in range(2)]
    x.c.execute("UPDATE aviso_config SET activo = 1 WHERE tipo = 'cumpleanos'")
    manana = LUNES + timedelta(days=1)
    avisos.generar(x.c, manana)
    assert x.c.execute("SELECT estado FROM aviso WHERE cliente_id = ?", (cid,)).fetchone()[0] == "preparado"
    assert x("POST", f"/consentimientos/{ids[1]}/retirar", {"motivo": "No quiere publicidad"}).status_code == 201
    assert all(c["revocado_en"] for c in x("GET", f"/clientes/{cid}/consentimientos").json()["consentimientos"])
    assert x("GET", f"/clientes/{cid}").json()["cliente"]["acepta_comunicaciones"] in (0, False)
    avisos.generar(x.c, manana)
    assert x.c.execute("SELECT estado FROM aviso WHERE cliente_id = ?", (cid,)).fetchone()[0] == "descartado"


# --- Odontograma y planes -------------------------------------------------------------------------------------------

def test_un_diente_que_se_extrae_no_se_empasta_y_un_empaste_de_dos_caras_se_cierra(centro):
    x = centro("dental")
    cid, p = x.cliente(), x.id["profesional"]
    propuestas = {k: v.model_dump() for k, v in perfiles.cargar("dental").hallazgo_tratamiento.items()}
    for pieza, cara, estado in ((16, "O", "caries"), (16, None, "extraer"), (46, "O", "caries"), (46, "M", "caries")):
        odontograma.anotar(x.c, cid, p, pieza, estado, cara)
    pid = planes.crear(x.c, cid, p, "Plan inventado")
    planes.desde_odontograma(x.c, pid, propuestas)
    lineas = planes.ver(x.c, pid)["lineas"]
    assert sorted((ln["pieza"], ln["descripcion"].split()[0]) for ln in lineas) == [(16, "Extracción"), (46, "Empaste")]
    planes.presentar(x.c, pid, p)
    planes.decidir(x.c, pid, p, aceptadas=None)
    for ln in lineas:
        planes.marcar_hecha(x.c, ln["id"], p, estado_odontograma="ausente" if ln["pieza"] == 16 else "obturacion")
    boca = odontograma.actual(x.c, cid)
    assert boca[16]["estado"] == "ausente" and boca[16]["caras"] == {}
    assert boca[46]["caras"] == {"O": "obturacion", "M": "obturacion"}
    otro = planes.crear(x.c, cid, p, "Otro plan")
    assert planes.desde_odontograma(x.c, otro, propuestas) == 0
    with pytest.raises(DatoNoValido, match="no está o es un implante"):
        odontograma.anotar(x.c, cid, p, 16, "caries", "O")


# --- Agenda ---------------------------------------------------------------------------------------------------------

def test_una_cita_futura_cobrada_se_mueve_se_recuerda_y_al_llegar_queda_hecha(centro):
    x = centro("peluqueria")
    cita = x.cita(x.cliente(telefono="600000107"), f"{LUNES + timedelta(days=2)}T10:00")
    assert x.cobra(cita).status_code == 201
    assert x.estado(cita)["estado"] == "pendiente"
    assert x.cobra(cita).status_code == 400  # no se cobra dos veces
    otra = (LUNES + timedelta(days=3)).isoformat()
    assert x("PATCH", f"/citas/{cita['id']}", {"inicio": f"{otra}T12:00"}).status_code == 200
    x.ahora = f"{otra}T12:00"
    assert x("POST", f"/citas/{cita['id']}/llegada").status_code == 200
    assert x.estado(cita)["estado"] == "hecha"


def test_anular_una_cita_cobrada_avisa_de_que_hay_dinero_por_devolver(centro):
    x = centro("peluqueria")
    cita = x.cita(x.cliente(), f"{LUNES + timedelta(days=2)}T10:00")
    ticket = x.cobra(cita).json()
    r = x("POST", f"/citas/{cita['id']}/anular").json()
    assert "devolver el dinero" in r["aviso"] and ticket["numero"] in r["aviso"]


def test_mover_quita_la_confirmacion_y_la_llegada_de_la_hora_de_antes_y_el_recordatorio_viejo(centro):
    x = centro("peluqueria")
    x.c.execute("UPDATE aviso_config SET activo = 1 WHERE tipo = 'recordatorio'")
    manana = LUNES + timedelta(days=1)
    cita = x.cita(x.cliente(telefono="600000108"), f"{manana}T10:00")
    assert x("POST", f"/citas/{cita['id']}/confirmar").status_code == 200
    avisos.generar(x.c, LUNES)
    assert x("PATCH", f"/citas/{cita['id']}", {"inicio": f"{manana}T17:00"}).status_code == 200
    assert x.estado(cita)["confirmada_en"] is None
    avisos.generar(x.c, LUNES)
    quedan = [a["texto"] for a in avisos.del_dia(x.c, LUNES.isoformat(), "preparado") if a["cita_id"] == cita["id"]]
    assert len(quedan) == 1 and "17:00" in quedan[0]
    x("POST", f"/citas/{cita['id']}/llegada")
    assert x("PATCH", f"/citas/{cita['id']}", {"inicio": f"{manana + timedelta(days=1)}T12:00"}).status_code == 200
    assert x.estado(cita)["llego_en"] is None
    assert x("POST", f"/citas/{cita['id']}/anular").status_code == 200
    avisos.generar(x.c, LUNES)
    assert not [a for a in avisos.del_dia(x.c, LUNES.isoformat(), "preparado") if a["cita_id"] == cita["id"]]


def test_no_vino_por_error_tiene_vuelta_atras(centro):
    x = centro("peluqueria")
    cita = x.cita(x.cliente(), f"{LUNES}T10:00")
    assert x("POST", f"/citas/{cita['id']}/al_final_vino").status_code == 400
    assert x("POST", f"/citas/{cita['id']}/no_vino").status_code == 200
    assert x("POST", f"/citas/{cita['id']}/al_final_vino").status_code == 200
    assert x.estado(cita)["estado"] == "pendiente" and x.estado(cita)["llego_en"]


def test_mover_a_sin_sala_la_quita_y_no_decir_nada_la_deja(centro):
    x = centro("peluqueria")
    cita = x.cita(x.cliente(), f"{LUNES}T10:00")
    x.c.execute("UPDATE servicio SET necesita_sala = 0 WHERE id = ?", (cita["servicio_id"],))
    x.c.execute("UPDATE cita SET sala_id = (SELECT MIN(id) FROM sala) WHERE id = ?", (cita["id"],))
    x("PATCH", f"/citas/{cita['id']}", {"inicio": cita["inicio"]})
    assert x.estado(cita)["sala_id"] is not None
    assert x("PATCH", f"/citas/{cita['id']}", {"inicio": cita["inicio"], "sala_id": None}).status_code == 200
    assert x.estado(cita)["sala_id"] is None


def test_la_consulta_en_la_que_se_apunta_la_revision_no_cuenta_como_la_revision(centro):
    from centros import revisiones
    x = centro("nutricion")
    cid = x.cliente(telefono="600000109")
    cita = x.cita(cid, f"{LUNES}T16:00")
    para = LUNES + timedelta(days=21)
    revisiones.apuntar(x.c, cid, x.id["profesional"], para.isoformat(),
                       momento=datetime.fromisoformat(cita["inicio"]) - timedelta(minutes=2))
    assert [r["id"] for r in revisiones.por_avisar(x.c, para, 3)] == [cid]
    x.c.execute("UPDATE aviso_config SET activo = 1 WHERE tipo = 'revision'")
    avisos.generar(x.c, para)
    x.cita(cid, f"{para + timedelta(days=1)}T10:00")
    avisos.generar(x.c, para)
    assert x.c.execute("SELECT estado FROM aviso WHERE tipo = 'revision' AND cliente_id = ?",
                       (cid,)).fetchone()[0] == "descartado"


# --- Dinero ---------------------------------------------------------------------------------------------------------

def test_el_servicio_suelto_que_cobra_quien_lo_hace_es_suyo_y_lo_de_recepcion_se_avisa(centro):
    x = centro("peluqueria")
    s = x.c.execute("SELECT id, precio_cent FROM servicio ORDER BY id").fetchone()
    cuerpo = {"lineas": [{"tipo": "servicio", "ref_id": s["id"]}],
              "pagos": [{"forma": "tarjeta", "importe_cent": s["precio_cent"]}]}
    dia = LUNES.isoformat()
    antes = comisiones.sin_persona(x.c, dia, dia)
    assert x("POST", "/cobros", cuerpo, "profesional").status_code == 201
    assert x.c.execute("SELECT persona_id FROM linea_ticket ORDER BY id DESC").fetchone()[0] == x.id["profesional"]
    assert x("POST", "/cobros", cuerpo).status_code == 201
    r = x("GET", f"/comisiones?desde={dia}&hasta={dia}", rol="admin").json()
    assert r["sin_persona_cent"] == antes + s["precio_cent"]
    assert x("GET", f"/comisiones?desde={dia}&hasta={dia}", rol="profesional").json()["sin_persona_cent"] is None


@pytest.mark.parametrize("sector", ["taller", "fit"])
def test_el_informe_y_el_iva_cuentan_las_facturas_que_no_salen_de_un_ticket(sector):
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, sector, ahora=datetime(2027, 1, 15, 12, 0))
    d, h = "2027-01-01", "2027-03-31"
    sueltas = c.execute("SELECT COUNT(*), SUM(total_cent), SUM(cuota_cent) FROM factura WHERE ticket_id IS NULL"
                        " AND (rectifica_id IS NULL OR rectifica_id IN (SELECT id FROM factura WHERE ticket_id IS"
                        " NULL))"
                        " AND fecha BETWEEN ? AND ?", (d, h)).fetchone()
    tickets = c.execute("SELECT SUM(total_cent) FROM ticket WHERE anulado = 0 AND fecha BETWEEN ? AND ?",
                        (d, h + "T99")).fetchone()[0] or 0
    assert sueltas[0] > 0
    r = informes.resumen(c, d, h)
    assert r["total_cent"] == tickets + sueltas[1] == sum(p["total_cent"] for p in r["serie"]["puntos"])
    base, cuota = c.execute("SELECT tipo_iva_bp, 0 FROM facturacion_config").fetchone()
    gravado = c.execute("SELECT COALESCE(SUM(l.total_cent), 0) FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id"
                        " WHERE t.anulado = 0 AND l.exento_iva = 0 AND t.fecha BETWEEN ? AND ?",
                        (d, h + "T99")).fetchone()[0]
    ventas = gastos._ventas(c, d, h)
    assert ventas["cuota_cent"] == (gastos.desglosar(gravado, base)[1] if gravado else 0) + sueltas[2] + cuota
    c.close()


def test_los_bonos_importados_no_son_ventas_de_hoy(centro):
    x = centro("estetica")
    dia = LUNES.isoformat()
    antes = informes.resumen(x.c, dia, dia)["bonos"]["vendidos"]
    x.c.execute("INSERT INTO bono (cliente_id, servicio_id, sesiones_total, sesiones_usadas, precio_cent, vendido)"
                " SELECT ?, MIN(id), 10, 4, 15000, ? FROM servicio", (x.cliente(), dia))
    assert informes.resumen(x.c, dia, dia)["bonos"]["vendidos"] == antes


# --- Nutrición y notas ----------------------------------------------------------------------------------------------

def test_el_tramo_del_imc_se_decide_sin_redondear(centro):
    x = centro("nutricion")
    cid = x.cliente(fecha_nacimiento="1990-01-01")
    nutricion.medir(x.c, cid, x.id["profesional"], {"peso_kg": 72.2, "talla_cm": 170}, fecha="2026-12-01")  # 24,98
    assert nutricion.mediciones(x.c, cid)[-1]["tramo"]["nombre"] == nutricion.tramo_imc(24.9, 37)["nombre"]
    with pytest.raises(DatoNoValido, match="antes de que naciera"):
        nutricion.medir(x.c, cid, x.id["profesional"], {"peso_kg": 72}, fecha="1989-12-31")


def test_una_nota_de_sesion_no_se_corrige_dos_veces(centro):
    from centros import sesiones
    x = centro("fisio")
    cid, p = x.cliente(), x.id["profesional"]
    n = sesiones.escribir(x.c, cid, p, "Nota inventada", dolor=5)
    sesiones.escribir(x.c, cid, p, "Corregida", corrige_id=n, dolor=4)
    with pytest.raises(DatoNoValido, match="ya está corregida"):
        sesiones.escribir(x.c, cid, p, "Otra vez", corrige_id=n, dolor=3)


def test_el_registro_de_accesos_dice_cuantos_hay_y_se_puede_seguir(centro):
    x = centro("dental")
    cid = x.cliente()
    for _ in range(5):
        x("GET", f"/clientes/{cid}")
    r = x("GET", f"/clientes/{cid}/accesos?limite=2&desde=2", rol="admin").json()
    assert len(r["accesos"]) == 2 and r["total"] >= 6
