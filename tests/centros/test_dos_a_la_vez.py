"""Dos personas con lo mismo abierto (repaso del 25/12/2026). Todo inventado.

Las dos abren la ficha, una guarda y después guarda la otra, que tiene delante lo de antes. Hasta este repaso ganaba la
última sin decir nada, y lo que apuntó la primera desaparecía: una alergia, un ingrediente, un motivo. Solo la ficha del
cliente lo miraba.
"""

import pytest
from centros import app as app_mod
from centros import carta, sala
from centros.errores import Cambiado
from recorrido_rutas import AHORA as AHORA_DEMO
from recorrido_rutas import Recorrido
from test_hosteleria import AHORA, bar, ing, plato, web  # noqa: F401 (los dos centros de prueba)

LACTEOS, HUEVOS = 7, 3


def _cambiado(r):
    assert r.status_code == 409 and r.json()["cambiado"] is True, r.text
    assert "No se ha guardado nada" in r.json()["detalle"]


def _reserva_editable(r: dict, servicio_id: int, **mas) -> dict:
    """Lo que manda la pantalla: la reserva entera."""
    return {k: r[k] for k in ("fecha", "hora", "personas", "nombre", "telefono", "nota", "zona_id", "mesas", "menu_id",
                              "encargo", "senal_cent")} | {
        "servicio_id": servicio_id, "alergias": [a["codigo"] for a in r["alergias"]], "huella_vista": r["huella"],
        **mas}


def _dia_con_reserva(c, cab):
    d = c.get("/api/sala/dia?fecha=2027-02-10", headers=cab).json()
    r = next(r for r in d["reservas"] if r["estado"] in ("reservada", "confirmada") and not r["alergias"])
    return r, r["servicio_id"]


def test_la_alergia_que_apunta_una_persona_no_la_borra_la_que_cambia_la_nota(web):  # noqa: F811
    c, cab, _ = web
    r, s = _dia_con_reserva(c, cab["recepcion"])
    ruta = f"/api/sala/reservas/{r['id']}"
    con_alergia = _reserva_editable(r, s, alergias=[LACTEOS])
    assert c.put(ruta, headers=cab["recepcion"], json=con_alergia).status_code == 200
    _cambiado(c.put(ruta, headers=cab["profesional"], json=_reserva_editable(r, s, nota="Trona")))
    ahora = next(x for x in c.get("/api/sala/dia?fecha=2027-02-10", headers=cab["recepcion"]).json()["reservas"]
                 if x["id"] == r["id"])
    assert [a["codigo"] for a in ahora["alergias"]] == [LACTEOS] and ahora["nota"] == r["nota"]
    # Con lo de ahora delante, se guarda y la alergia sigue.
    assert c.put(ruta, headers=cab["profesional"], json=_reserva_editable(ahora, s, nota="Trona")).status_code == 200


def test_confirmar_una_reserva_no_estorba_a_quien_la_esta_cambiando(web):  # noqa: F811
    c, cab, _ = web
    r, s = _dia_con_reserva(c, cab["recepcion"])
    otro = "confirmada" if r["estado"] == "reservada" else "sentada"
    assert c.post(f"/api/sala/reservas/{r['id']}/estado", headers=cab["recepcion"], json={"estado": otro}
                  ).status_code == 200
    assert c.put(f"/api/sala/reservas/{r['id']}", headers=cab["recepcion"],
                 json=_reserva_editable(r, s, nota="Trona")).status_code == 200


def test_la_receta_no_pierde_el_ingrediente_que_ha_puesto_otro(bar):  # noqa: F811
    harina, huevo = ing(bar, "Harina", []), ing(bar, "Huevo", [{"codigo": HUEVOS}])
    p = plato(bar, "Croquetas", [{"ingrediente_id": harina, "cantidad_d": 1000}])
    vista = carta.ver_plato(bar, p)["huella"]
    plato(bar, "Croquetas", [{"ingrediente_id": harina, "cantidad_d": 1000}, {"ingrediente_id": huevo,
                                                                            "cantidad_d": 500}], p, huella_vista=vista)
    with pytest.raises(Cambiado):
        plato(bar, "Croquetas", [{"ingrediente_id": harina, "cantidad_d": 1000}], p, precio_cent=1200,
              huella_vista=vista)
    assert [a["codigo"] for a in carta.ver_plato(bar, p)["alergenos"]["lleva"]] == [HUEVOS]


def test_la_etiqueta_del_producto_de_antes_no_vale_para_el_que_acaba_de_llegar(bar):  # noqa: F811
    """Alguien mira la etiqueta de la mantequilla; entretanto entra la de otro proveedor, que pide mirarse otra vez."""
    m = ing(bar, "Mantequilla", [{"codigo": LACTEOS}], precio=(1000, 900))
    vista = next(i for i in carta.ingredientes(bar) if i["id"] == m)["huella"]
    assert carta.poner_precio(bar, 1, AHORA, m, "Proveedor B", "Bolsa", 10000, 800, AHORA[:10])["revisar"]
    with pytest.raises(Cambiado):
        carta.poner_alergenos(bar, 1, AHORA, m, [], vista)
    assert next(i for i in carta.ingredientes(bar) if i["id"] == m)["revisado_en"] is None


def test_un_pedido_cambiado_despues_de_mandarlo_no_se_da_por_mandado(web):  # noqa: F811
    c, cab, _ = web
    jefa = cab["admin"]
    i = next(i for i in c.get("/api/carta/ingredientes", headers=jefa).json()["ingredientes"]
             if i["activo"] and i["precio"])
    datos = {"proveedor": i["precio"]["proveedor"], "lineas": [{"ingrediente_id": i["id"], "envases": 2}]}
    n = c.post("/api/almacen/pedidos", headers=jefa, json=datos).json()["id"]

    def pedido():
        return next(p for p in c.get("/api/almacen/pedidos", headers=jefa).json()["pedidos"] if p["id"] == n)

    vista = pedido()["huella"]
    nuevo = {**datos, "lineas": [{"ingrediente_id": i["id"], "envases": 5}], "huella_vista": vista}
    assert c.put(f"/api/almacen/pedidos/{n}", headers=jefa, json=nuevo).status_code == 200
    _cambiado(c.put(f"/api/almacen/pedidos/{n}", headers=jefa, json={**nuevo, "nota": "Por la mañana"}))
    _cambiado(c.post(f"/api/almacen/pedidos/{n}/mandado", headers=jefa, json={"huella_vista": vista}))
    assert pedido()["estado"] == "preparado"
    r = c.post(f"/api/almacen/pedidos/{n}/mandado", headers=jefa, json={"huella_vista": pedido()["huella"]})
    assert r.status_code == 200 and pedido()["estado"] == "pedido"


def test_sin_huella_se_guarda_como_siempre(bar):  # noqa: F811
    r = sala.guardar(bar, 3, AHORA, {"fecha": "2027-02-11", "servicio_id": 1, "hora": "14:00", "personas": 2,
                                     "nombre": "Nora Ficticia"})
    sala.guardar(bar, 3, AHORA, {"fecha": "2027-02-11", "servicio_id": 1, "hora": "14:30", "personas": 3,
                                 "nombre": "Nora Ficticia"}, r["id"])


# Los que ya existían: la ficha entera en un PATCH.
FICHAS = {
    "veterinaria": ("animal", "/api/animales", "animal", "huella", "alergias", "Penicilina"),
    "taller": ("vehiculo", "/api/vehiculos", "vehiculo", "huella", "notas", "Llamar antes de tocar los frenos"),
    "alojamientos": ("reserva", "/api/reservas", None, "version", "notas", "Llega tarde: dejar la llave"),
    "concesionario": ("coche", "/api/coches", None, "huella", "defectos", "Pierde aceite"),
}


@pytest.mark.parametrize("sector", FICHAS)
def test_lo_que_apunta_el_primero_no_lo_borra_el_segundo(sector, con_concesionario, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA_DEMO.isoformat(timespec="seconds"))
    tabla, ruta, dentro, marca, campo, texto = FICHAS[sector]
    c = Recorrido(sector)
    try:
        cab = c.sesion("admin")
        for (n,) in c.conn.execute(f"SELECT id FROM {tabla} ORDER BY id DESC").fetchall():  # noqa: S608
            f = c.http.get(f"{ruta}/{n}", headers=cab).json()
            f = f[dentro] if dentro else f
            vista = {f"{marca}_vista": f[marca]}
            if c.http.patch(f"{ruta}/{n}", headers=cab, json={campo: texto, **vista}).status_code == 200:
                break  # alguna está anulada o vendida y no se cambia
        else:
            pytest.fail("ninguna se deja cambiar")
        _cambiado(c.http.patch(f"{ruta}/{n}", headers=cab, json={campo: None, **vista}))
        f = c.http.get(f"{ruta}/{n}", headers=cab).json()
        assert (f[dentro] if dentro else f)[campo] == texto
    finally:
        c.cierra()


# ---------- dos personas apuntan el mismo pago ----------


def _pendientes(sector: str, c) -> tuple[str, dict, int, int]:
    """(ruta del cobro, cuerpo de un pago de un euro, lo que ya iba pagado, lo que falta) de algo a medio cobrar."""
    cab = c.sesion("admin")
    pago = {"pagos": [{"forma": "transferencia", "importe_cent": 100}]}
    if sector == "taller":
        for o, f in c.conn.execute("SELECT orden_id, factura_id FROM orden_factura ORDER BY factura_id DESC"
                                   ).fetchall():
            for v in c.http.get(f"/api/ordenes/{o}", headers=cab).json()["factura"]["vigentes"]:
                if v["id"] == f and v["pendiente_cent"] > 300:
                    return f"/api/ordenes/{o}/facturas/{f}/cobro", pago, v["cobrado_cent"], v["pendiente_cent"]
    if sector == "reformas":
        for (n,) in c.conn.execute("SELECT id FROM obra_certificacion ORDER BY id DESC").fetchall():
            d = c.http.get(f"/api/certificaciones-obra/{n}", headers=cab).json()
            if d["pendiente_cent"] > 300:
                return f"/api/certificaciones-obra/{n}/cobros", pago, d["cobrado_cent"], d["pendiente_cent"]
    if sector == "concesionario":
        for (n,) in c.conn.execute("SELECT coche_id FROM coche_venta ORDER BY id DESC").fetchall():
            v = c.http.get(f"/api/coches/{n}", headers=cab).json()["comercial"]["venta"]
            if v and v["falta_cent"] > 300:
                return f"/api/coches/{n}/cobros", {"forma": "transferencia", "importe_cent": 100}, v["pagado_cent"], v[
                    "falta_cent"]
    if sector == "gestion":
        for (n,) in c.conn.execute("SELECT DISTINCT version_id FROM gestion_vigente").fetchall():
            r = c.http.get(f"/api/cobros-gestion/{n}", headers=cab).json()
            if r["pendiente_cent"] > 300:
                return f"/api/cobros-gestion/{n}", {"forma": "transferencia", "importe_cent": 100,
                                                    "fecha": "2027-01-12"}, r["cobrado_cent"], r["pendiente_cent"]
    if sector == "facturas":
        for (n,) in c.conn.execute("SELECT id FROM gestion_gasto WHERE anulado_en IS NULL").fetchall():
            r = c.http.get(f"/api/pagos-gestion/{n}", headers=cab).json()
            if r["pendiente_cent"] > 300:
                return f"/api/pagos-gestion/{n}", {"forma": "transferencia", "importe_cent": 100,
                                                   "fecha": "2027-01-12"}, r["pagado_cent"], r["pendiente_cent"]
    raise AssertionError("la demo no tiene nada a medio cobrar")


@pytest.mark.parametrize("sector", ["taller", "reformas", "concesionario", "gestion", "facturas"])
def test_el_mismo_pago_a_medias_no_se_apunta_dos_veces(sector, request, monkeypatch):
    if sector in ("concesionario", "gestion", "facturas"):
        request.getfixturevalue(f"con_{sector}")
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA_DEMO.isoformat(timespec="seconds"))
    c = Recorrido(sector)
    try:
        ruta, cuerpo, ya, falta = _pendientes(sector, c)
        cab = c.sesion("admin")
        r = c.http.post(ruta, headers=cab, json={**cuerpo, "ya_vista": ya})
        assert r.status_code == 201, r.text
        r = c.http.post(ruta, headers=cab, json={**cuerpo, "ya_vista": ya})  # la otra persona, con lo de antes
        assert r.status_code == 409 and r.json()["cambiado"] and "No se ha apuntado nada" in r.json()["detalle"]
        assert _pendientes(sector, c)[2:] == (ya + 100, falta - 100)
        # Si de verdad es otro pago, con lo de ahora delante entra.
        assert c.http.post(ruta, headers=cab, json={**cuerpo, "ya_vista": ya + 100}).status_code == 201
    finally:
        c.cierra()
