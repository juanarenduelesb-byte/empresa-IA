"""Dos personas con lo mismo abierto, segunda parte (repaso del 26/12/2026). Todo inventado.

Lo que la primera dejó sin proteger: las líneas de un presupuesto y de una obra, los turnos y los datos de un viajero. Y
algo peor que perder un cambio: presentar, publicar o firmar algo distinto de lo que se tiene delante, también un
consentimiento.
"""

import base64

import pytest
from centros import app as app_mod
from centros import demo
from recorrido_rutas import AHORA, Recorrido
from test_dos_a_la_vez import _cambiado
from test_hosteleria import bar, web  # noqa: F401 (los dos centros de prueba)

FIRMA = "data:image/png;base64," + base64.b64encode(demo.firma_demo(7)).decode()


@pytest.fixture
def abre(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    abiertos = []

    def _abre(sector):
        c = Recorrido(sector)
        abiertos.append(c)
        cab = c.sesion("admin")

        def pide(metodo, ruta, cuerpo=None):
            return c.http.request(metodo, ruta, headers=cab, json=cuerpo)
        pide.conn = c.conn
        return pide
    yield _abre
    for c in abiertos:
        c.cierra()


# ---------- presupuestos ----------


def _presupuesto(pide) -> dict:
    n = pide.conn.execute("SELECT id FROM cliente ORDER BY id LIMIT 1").fetchone()[0]
    v = pide("POST", "/api/presupuestos", {"cliente_id": n, "titulo": "Pintar el salón", "contrato": "empresa"}).json()
    r = pide("POST", f"/api/presupuestos/{v['id']}/lineas",
             {"descripcion": "Pintura", "unidad": "m2", "cantidad_mil": 40000, "precio_cent": 900})
    assert r.status_code == 201, r.text
    return r.json()


def _linea(ln: dict, **mas) -> dict:
    """Lo que manda la pantalla: la línea entera."""
    return {k: ln[k] for k in ("descripcion", "unidad", "cantidad_mil", "precio_cent", "descuento_bp", "opcional")} | {
        "iva_bp": ln["iva_bp"] if ln["iva_propio"] else None, "huella_vista": ln["huella"], **mas}


def test_el_precio_que_corrige_una_persona_no_lo_deshace_la_otra(abre):
    pide = abre("autonomo")
    v = _presupuesto(pide)
    ln, ruta = v["lineas"][0], f"/api/presupuestos/lineas/{v['lineas'][0]['id']}"
    assert pide("PATCH", ruta, _linea(ln, precio_cent=1200)).status_code == 200
    _cambiado(pide("PATCH", ruta, _linea(ln, cantidad_mil=45000)))
    _cambiado(pide("DELETE", f"{ruta}?huella_vista={ln['huella']}"))
    ahora = pide("GET", f"/api/presupuestos/{v['id']}").json()["lineas"][0]
    assert (ahora["precio_cent"], ahora["cantidad_mil"]) == (1200, 40000)
    # Subirla o bajarla no toca lo que dice, y con lo de ahora delante se guarda.
    assert pide("PATCH", ruta, {"mover": "abajo"}).status_code == 200
    assert pide("PATCH", ruta, _linea(ahora, cantidad_mil=45000)).status_code == 200


def test_el_iva_que_hereda_la_linea_no_es_un_cambio_suyo(abre):
    pide = abre("autonomo")
    v = _presupuesto(pide)
    assert pide("PATCH", f"/api/presupuestos/{v['id']}", {"iva_bp": 1000}).status_code == 200
    ln = v["lineas"][0]
    assert pide("PATCH", f"/api/presupuestos/lineas/{ln['id']}", _linea(ln, precio_cent=950)).status_code == 200


def test_no_se_presenta_un_presupuesto_distinto_del_que_se_tiene_delante(abre):
    pide = abre("autonomo")
    v = _presupuesto(pide)
    ruta = f"/api/presupuestos/{v['id']}/presentar"
    otra = pide("PATCH", f"/api/presupuestos/lineas/{v['lineas'][0]['id']}", _linea(v["lineas"][0], precio_cent=90))
    _cambiado(pide("POST", ruta, {"huella_vista": v["huella"]}))
    assert not pide("GET", f"/api/presupuestos/{v['id']}").json()["versiones"]
    r = pide("POST", ruta, {"huella_vista": otra.json()["huella"]})
    assert r.status_code == 201, r.text
    # También cuenta lo de alrededor (descuento, validez, condiciones), y sin cuerpo se presenta como siempre.
    pide("PATCH", f"/api/presupuestos/{v['id']}", {"descuento_bp": 5000})
    _cambiado(pide("POST", ruta, {"huella_vista": r.json()["huella"]}))
    assert pide("POST", ruta).status_code == 201


def test_las_condiciones_de_otro_no_se_pisan_y_cambiar_otra_cosa_no_estorba(abre):
    pide = abre("autonomo")
    v = _presupuesto(pide)
    ruta, antes = f"/api/presupuestos/{v['id']}", {"condiciones": v["condiciones"]}
    assert pide("PATCH", ruta, {"condiciones": "La mitad al empezar.", "vistos": antes}).status_code == 200
    _cambiado(pide("PATCH", ruta, {"condiciones": "Todo al acabar.", "vistos": antes}))
    assert pide("GET", ruta).json()["condiciones"] == "La mitad al empezar."
    r = pide("PATCH", ruta, {"validez_dias": 45, "vistos": {"validez_dias": v["validez_dias"]}})
    assert r.status_code == 200 and r.json()["condiciones"] == "La mitad al empezar."


# ---------- obras ----------


def _obra(pide) -> tuple[str, dict]:
    for (n,) in pide.conn.execute("SELECT id FROM obra WHERE estado = 'presupuesto' ORDER BY id").fetchall():
        v = pide("GET", f"/api/obras/{n}/presupuesto").json()
        if v["editable"] and any(c["lineas"] for c in v["capitulos"]) and not v["faltan"]:
            return f"/api/obras/{n}", v
    raise AssertionError("la demo no tiene ninguna obra en presupuesto con partidas")


def test_la_partida_de_una_obra_y_su_presupuesto(abre):
    pide = abre("reformas")
    obra, v = _obra(pide)
    ln = next(ln for c in v["capitulos"] for ln in c["lineas"])
    ruta = f"/api/lineas-obra/{ln['id']}"
    datos = {"capitulo_id": ln["capitulo_id"], "unidad": ln["unidad"], "huella_vista": ln["huella"]}
    assert pide("PATCH", ruta, {**datos, "descripcion": "Con retirada de escombro"}).status_code == 200
    _cambiado(pide("PATCH", ruta, {**datos, "descripcion": ln["descripcion"], "precio_cent": 1}))
    presenta = {"tipo_iva_bp": 2100, "motivo_iva": "Lo ha dicho el asesor", "contrato": "empresa"}
    _cambiado(pide("POST", f"{obra}/presupuestos", {**presenta, "huella_vista": v["huella"]}))
    # Una medición nueva también cambia lo que se presenta, aunque no toque los datos de la partida.
    ahora = pide("GET", f"{obra}/presupuesto").json()
    r = pide("POST", f"{ruta}/mediciones", {"uds_mil": 2000}).json()
    assert r["huella"] != ahora["huella"]
    assert next(x for c in r["capitulos"] for x in c["lineas"] if x["id"] == ln["id"])["huella"] == next(
        x for c in ahora["capitulos"] for x in c["lineas"] if x["id"] == ln["id"])["huella"]
    r = pide("POST", f"{obra}/presupuestos", {**presenta, "huella_vista": r["huella"]})
    assert r.status_code == 201, r.text


@pytest.mark.parametrize("que", ["obras", "partidas"])
def test_los_datos_de_la_obra_y_los_precios_del_banco(abre, que):
    pide = abre("reformas")
    if que == "obras":
        ruta, campo, texto = _obra(pide)[0], "notas", "La llave la tiene la portera"
        f = pide("GET", ruta).json()
    else:
        f = pide("GET", "/api/partidas").json()["partidas"][0]
        ruta, campo, texto = f"/api/partidas/{f['id']}", "descripcion", "Con retirada de escombro"
    assert pide("PATCH", ruta, {campo: texto, "huella_vista": f["huella"]}).status_code == 200
    r = pide("PATCH", ruta, {campo: f[campo] or "Otra cosa", "huella_vista": f["huella"]})
    _cambiado(r)
    # Y de ahí en adelante, con la huella nueva, sí.
    lista = pide("GET", ruta).json() if que == "obras" else next(
        p for p in pide("GET", "/api/partidas").json()["partidas"] if p["id"] == f["id"])
    assert lista[campo] == texto
    assert pide("PATCH", ruta, {campo: "Otra", "huella_vista": lista["huella"]}).status_code == 200


def test_el_cliente_no_firma_un_parte_con_horas_que_no_ha_visto(abre):
    pide = abre("reformas")
    n = pide.conn.execute("SELECT id FROM obra WHERE estado = 'en_obra' AND id NOT IN (SELECT obra_id FROM obra_parte"
                          " WHERE fecha = ? AND estado != 'anulado') ORDER BY id", (AHORA.date().isoformat(),)
                          ).fetchone()[0]
    r = pide("POST", f"/api/obras/{n}/partes", {"trabajo": "Alicatado del baño"})
    assert r.status_code == 201, r.text
    ruta = f"/api/partes-obra/{r.json()['id']}"
    visto = pide("POST", f"{ruta}/horas", {"operario": "Operario Inventado", "horas_dec": 40}).json()
    pide("POST", f"{ruta}/horas", {"operario": "Otro Inventado", "horas_dec": 80})
    firma = {"firma_png_base64": FIRMA, "firmante_nombre": "Cliente Inventado"}
    _cambiado(pide("POST", f"{ruta}/cerrar", {**firma, "huella_vista": visto["huella"]}))
    ahora = pide("GET", ruta).json()
    assert ahora["estado"] == "abierto"
    assert pide("POST", f"{ruta}/cerrar", {**firma, "huella_vista": ahora["huella"]}).json()["estado"] == "cerrado"


# ---------- taller ----------


def test_el_taller_no_firma_un_presupuesto_con_un_trabajo_que_no_ha_visto(abre):
    pide = abre("taller")
    for (n,) in pide.conn.execute("SELECT DISTINCT orden_id FROM orden_trabajo WHERE estado = 'propuesto'").fetchall():
        ruta, v = f"/api/ordenes/{n}", pide("GET", f"/api/ordenes/{n}/presupuesto").json()
        cuerpo = {"firma_taller_png_base64": FIRMA, "entrega_dias_habiles": 1, "cliente_domicilio": "Calle Inventada 1"}
        if v["renuncia"] or v["faltan"] or any(p["estado"] == "aceptado" for p in v["presupuestos"]):
            continue
        r = pide("POST", f"{ruta}/trabajos", {"tipo": "pieza", "descripcion": "Filtro", "cantidad": 1,
                                              "precio_unit_cent": 2500})
        assert r.status_code == 201, r.text
        _cambiado(pide("POST", f"{ruta}/presupuestos", {**cuerpo, "huella_vista": v["huella"]}))
        r = pide("POST", f"{ruta}/presupuestos", {**cuerpo, "huella_vista": r.json()["huella"]})
        assert r.status_code == 201, r.text
        return
    raise AssertionError("la demo no tiene ninguna orden con trabajos por presupuestar")


# ---------- turnos ----------


def test_un_turno_que_ha_cambiado_de_persona_no_se_pisa_ni_se_quita(web):  # noqa: F811
    c, cab, _ = web
    jefa, semana = cab["admin"], "/api/turnos?semana=2027-03-01"

    def ve():
        return c.get(semana, headers=jefa).json()
    r = ve()
    uno, otro = [p["id"] for p in r["equipo"] if p["activa"]][:2]
    base = {"persona_id": uno, "fecha": "2027-03-02", "inicio": "12:00", "fin": "16:00",
            "puesto_id": r["puestos"][0]["id"]}
    n = c.post("/api/turnos", headers=jefa, json=base).json()["id"]
    antes = ve()
    t = next(t for t in antes["turnos"] if t["id"] == n)
    ruta = f"/api/turnos/turno/{n}"
    r = c.put(ruta, headers=jefa, json={**base, "persona_id": otro, "huella_vista": t["huella"]})
    assert r.status_code == 200, r.text
    _cambiado(c.put(ruta, headers=jefa, json={**base, "fin": "17:00", "huella_vista": t["huella"]}))
    _cambiado(c.delete(f"{ruta}?huella_vista={t['huella']}", headers=jefa))
    # Publicar lo ve todo el equipo: tiene que ser la semana que se está mirando.
    publica = {"semana": "2027-03-01", "motivo": "Semana de prueba"}
    _cambiado(c.post("/api/turnos/semana/publicar", headers=jefa, json={**publica, "huella_vista": antes["huella"]}))
    ahora = ve()
    assert ahora["publicado"] is None and [t["persona_id"] for t in ahora["turnos"] if t["id"] == n] == [otro]
    r = c.post("/api/turnos/semana/publicar", headers=jefa, json={**publica, "huella_vista": ahora["huella"]})
    assert r.status_code == 201, r.text
    t = next(t for t in ahora["turnos"] if t["id"] == n)
    assert c.delete(f"{ruta}?huella_vista={t['huella']}", headers=jefa).status_code == 200


# ---------- viajeros ----------


def _parte(pide) -> tuple[str, dict]:
    """Una reserva con un viajero completo y todavía sin firmar, o que se pueda dejar así."""
    for (n,) in pide.conn.execute("SELECT id FROM reserva WHERE estado = 'confirmada' ORDER BY id").fetchall():
        p = pide("GET", f"/api/reservas/{n}/parte").json()
        for v in p["viajeros"]:
            if not p["bloqueado"] and v["firma"] and not v["faltan"]:
                return f"/api/reservas/{n}/viajeros/{v['id']}", v
    raise AssertionError("la demo no tiene ningún viajero completo")


def test_los_datos_del_viajero_y_el_documento_que_se_ha_cotejado(abre):
    pide = abre("alojamientos")
    ruta, v = _parte(pide)
    nuevo = {"documento": "00000001R", "tipo_documento": "dni"}
    r = pide("PATCH", ruta, {**nuevo, "huella_vista": v["huella"]})
    assert r.status_code == 200, r.text
    ahora = next(x for x in r.json()["viajeros"] if x["id"] == v["id"])
    _cambiado(pide("PATCH", ruta, {"documento": v["documento"], "huella_vista": v["huella"]}))
    _cambiado(pide("POST", f"{ruta}/documento-visto", {"huella_vista": v["huella"]}))
    assert ahora["documento_visto"] is None  # art. 4.3: el documento es otro
    r = pide("POST", f"{ruta}/documento-visto", {"huella_vista": ahora["huella"]})
    visto = next(x for x in r.json()["viajeros"] if x["id"] == v["id"])
    assert visto["documento_visto"] and visto["huella"] == ahora["huella"]  # verlo no estorba a quien rellena


def test_el_viajero_firma_el_texto_que_ha_leido(abre):
    pide = abre("alojamientos")
    ruta, v = _parte(pide)
    pide("PATCH", ruta, {"residencia_direccion": "Calle Inventada 7"})  # por si ya estaba firmado
    leido = pide("GET", f"{ruta}/texto-firma").json()
    pide("PATCH", ruta, {"residencia_direccion": "Calle Inventada 8"})
    _cambiado(pide("POST", f"{ruta}/firma", {"firma_png_base64": FIRMA, "huella_vista": leido["huella"]}))
    leido = pide("GET", f"{ruta}/texto-firma").json()
    r = pide("POST", f"{ruta}/firma", {"firma_png_base64": FIRMA, "huella_vista": leido["huella"]})
    assert r.status_code == 201, r.text


# ---------- consentimientos, plan dental y recepción del coche ----------


def test_el_paciente_no_firma_un_consentimiento_cuyo_texto_ha_cambiado(abre):
    pide = abre("fisio")
    n = pide.conn.execute("SELECT id FROM cliente WHERE fecha_nacimiento IS NULL OR fecha_nacimiento < '2000'"
                          " ORDER BY id LIMIT 1").fetchone()[0]

    def lee():
        return next(p for p in pide("GET", f"/api/consentimientos/plantillas?cliente_id={n}").json()["plantillas"]
                    if not p["menores"] and not p["por_cita"])
    p, ruta = lee(), f"/api/clientes/{n}/consentimientos"
    firma = {"plantilla": p["nombre"], "firma_png_base64": FIRMA, "explicacion": "En qué consiste y sus riesgos"}
    antes = pide.conn.execute("SELECT COUNT(*) FROM consentimiento").fetchone()[0]
    r = pide("PUT", "/api/gestion/plantillas", {"nombre": p["nombre"], "pide_explicacion": p["pide_explicacion"],
                                                "parrafos": [*p["parrafos"], "Y acepta un riesgo que antes no salía."]})
    assert r.status_code == 200, r.text
    _cambiado(pide("POST", ruta, {**firma, "huella_vista": p["huella"]}))
    assert pide.conn.execute("SELECT COUNT(*) FROM consentimiento").fetchone()[0] == antes
    r = pide("POST", ruta, {**firma, "huella_vista": lee()["huella"]})
    assert r.status_code == 201 and "un riesgo que antes no salía" in r.json()["documento"], r.text


def test_la_autorizacion_de_una_cirugia_es_la_de_la_cita_que_se_ha_leido(abre):
    pide = abre("veterinaria")
    f = pide.conn.execute(
        "SELECT ci.id, ci.cliente_id, substr(ci.inicio, 1, 16) AS inicio, se.nombre AS servicio, a.nombre AS animal,"
        " se.consentimiento AS plantilla FROM cita ci JOIN servicio se ON se.id = ci.servicio_id JOIN animal a"
        " ON a.id = ci.animal_id WHERE ci.estado = 'pendiente' AND se.consentimiento IS NOT NULL AND ci.inicio > ? AND"
        " NOT EXISTS (SELECT 1 FROM consentimiento c WHERE c.cita_id = ci.id) ORDER BY ci.inicio LIMIT 1",
        (AHORA.isoformat(),)).fetchone()
    vista = {k: f[k] for k in ("inicio", "servicio", "animal")}
    cuerpo = {"plantilla": f["plantilla"], "firma_png_base64": FIRMA, "cita_id": f["id"],
              "explicacion": "En qué consiste y sus riesgos"}
    ruta = f"/api/clientes/{f['cliente_id']}/consentimientos"
    _cambiado(pide("POST", ruta, {**cuerpo, "cita_vista": {**vista, "servicio": "Limpieza de boca"}}))
    r = pide("POST", ruta, {**cuerpo, "cita_vista": vista})
    assert r.status_code == 201, r.text


def test_no_se_crea_el_presupuesto_dental_de_un_plan_que_ha_cambiado(abre):
    pide = abre("dental")
    n = pide.conn.execute("SELECT id FROM cliente ORDER BY id LIMIT 1").fetchone()[0]
    r = pide("POST", f"/api/clientes/{n}/planes", {"titulo": "Plan inventado"})
    assert r.status_code == 201, r.text
    ruta = f"/api/planes/{r.json()['id']}"
    uno, otro = [f[0] for f in pide.conn.execute("SELECT id FROM servicio WHERE activo = 1 ORDER BY id LIMIT 2")]
    linea = {"servicio_id": uno, "precio_cent": 6000, "fase": 1}
    r = pide("POST", f"{ruta}/lineas", linea)
    assert r.status_code == 201, r.text
    vista = pide("GET", ruta).json()["huella"]
    pide("POST", f"{ruta}/lineas", {**linea, "servicio_id": otro, "precio_cent": 45000})
    _cambiado(pide("POST", f"{ruta}/presentar", {"huella_vista": vista}))
    r = pide("POST", f"{ruta}/presentar", {"huella_vista": pide("GET", ruta).json()["huella"]})
    assert r.status_code == 201 and r.json()["total_cent"] == 51000, r.text


def test_el_cliente_firma_la_entrada_del_coche_que_ha_visto(abre):
    pide = abre("taller")
    n = pide.conn.execute("SELECT r.orden_id FROM recepcion r JOIN orden o ON o.id = r.orden_id WHERE r.firmado_en IS"
                          " NULL AND o.estado = 'recepcion' ORDER BY r.orden_id").fetchone()[0]
    ruta = f"/api/ordenes/{n}/recepcion"
    v = pide("GET", ruta).json()
    p = v["puntos"][0]
    r = pide("PUT", f"{ruta}/puntos/{p['id']}", {"resultado": list(v["resultados"])[-1], "nota": "Golpe en la puerta"})
    assert r.status_code == 200, r.text
    _cambiado(pide("POST", f"{ruta}/firma", {"firma_png_base64": FIRMA, "huella_vista": v["huella"]}))
    r = pide("POST", f"{ruta}/firma", {"firma_png_base64": FIRMA, "huella_vista": r.json()["huella"]})
    assert r.status_code == 201 and "Golpe en la puerta" in r.json()["documento"], r.text
