"""Caja completa (B1): ticket o factura al cobrar, anular con motivo, gastar sesión de bono sin cita, cierre con
anulados, listado de facturas y transacciones anidadas. Todo inventado."""

from datetime import date

import pytest
from centros import app as app_mod
from centros import bonos, caja, db, demo, facturacion
from centros.caja import Linea, Pago, anular, cobrar
from centros.errores import BonoNoValido, CajaCerrada, DatoNoValido
from conftest import LUNES
from fastapi.testclient import TestClient

# --- Núcleo ---------------------------------------------------------------------------------------------------


def _emisor(conn):
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 1, Ciudad Demo")


def test_transaccion_anidada_deshace_solo_lo_de_dentro(conn, ids):
    with db.transaccion(conn):
        conn.execute("UPDATE producto SET stock = 7")
        with pytest.raises(DatoNoValido), db.transaccion(conn):
            conn.execute("UPDATE producto SET stock = 99")
            raise DatoNoValido("falla dentro")
    assert {f["stock"] for f in conn.execute("SELECT stock FROM producto")} == {7}
    with pytest.raises(DatoNoValido), db.transaccion(conn):
        with db.transaccion(conn):
            conn.execute("UPDATE producto SET stock = 1")
        raise DatoNoValido("falla fuera")
    assert {f["stock"] for f in conn.execute("SELECT stock FROM producto")} == {7}


def test_anular_devuelve_stock_cita_y_sesion_y_no_cuenta_en_caja(conn, ids):
    conn.execute("UPDATE producto SET stock = 5")
    prod = next(iter(ids["prod"].values()))
    corte = next(iter(ids["serv"].values()))
    from centros import agenda
    cita = agenda.crear_cita(conn, ids["c"][0], ids["p"][0], corte, f"{LUNES}T10:00", sala_id=ids["s"][0])
    precio = conn.execute("SELECT precio_cent FROM servicio WHERE id = ?", (corte,)).fetchone()["precio_cent"]
    pprod = conn.execute("SELECT precio_cent FROM producto WHERE id = ?", (prod,)).fetchone()["precio_cent"]
    t = cobrar(conn, f"{LUNES}T11:00", ids["admin"],
               [Linea("servicio", corte, cita_id=cita), Linea("producto", prod, cantidad=2)],
               [Pago("efectivo", precio), Pago("tarjeta", 2 * pprod)], cliente_id=ids["c"][0])
    assert conn.execute("SELECT stock FROM producto WHERE id = ?", (prod,)).fetchone()["stock"] == 3
    assert caja.resumen_dia(conn, LUNES)["tickets"] == 1

    with pytest.raises(DatoNoValido):
        anular(conn, t, "no", ids["admin"], f"{LUNES}T12:00")  # motivo demasiado corto
    hecho = anular(conn, t, "Cobrado dos veces por error", ids["admin"], f"{LUNES}T12:00")
    assert hecho["devolver"] == {"efectivo": precio, "tarjeta": 2 * pprod}
    assert hecho["productos"] == 2 and hecho["citas"] == 1 and hecho["rectificativa"] is None
    assert conn.execute("SELECT stock FROM producto WHERE id = ?", (prod,)).fetchone()["stock"] == 5
    mov = conn.execute("SELECT * FROM movimiento_stock WHERE motivo = 'anulacion'").fetchone()
    assert mov["cantidad"] == 2 and mov["stock_despues"] == 5 and mov["ticket_id"] == t
    assert conn.execute("SELECT estado FROM cita WHERE id = ?", (cita,)).fetchone()["estado"] == "pendiente"
    r = caja.resumen_dia(conn, LUNES)
    assert r["tickets"] == 0 and r["total_cent"] == 0 and r["anulados"] == 1
    fila = conn.execute("SELECT * FROM ticket WHERE id = ?", (t,)).fetchone()
    assert fila["anulado"] == 1 and fila["motivo_anulacion"] == "Cobrado dos veces por error"
    # La cita se puede volver a cobrar; el anulado no vuelve atrás ni se borra.
    cobrar(conn, f"{LUNES}T12:10", ids["admin"], [Linea("servicio", corte, cita_id=cita)],
           [Pago("tarjeta", precio)], cliente_id=ids["c"][0])
    with pytest.raises(DatoNoValido):
        anular(conn, t, "Otra vez por si acaso", ids["admin"], f"{LUNES}T12:20")
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE ticket SET anulado = 0 WHERE id = ?", (t,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM ticket WHERE id = ?", (t,))
    with pytest.raises(sqlite3.IntegrityError):  # anular a mano, sin motivo, tampoco
        conn.execute("UPDATE ticket SET anulado = 1 WHERE id != ?", (t,))


def test_anular_con_factura_emite_rectificativa_y_todo_o_nada(conn, ids):
    _emisor(conn)
    corte = next(iter(ids["serv"].values()))
    t = cobrar(conn, f"{LUNES}T10:00", ids["admin"], [Linea("servicio", corte, precio_unit_cent=2420)],
               [Pago("tarjeta", 2420)])
    fid = facturacion.emitir(conn, t, ids["admin"])
    hecho = anular(conn, t, "La clienta no quería el servicio", ids["admin"], f"{LUNES}T18:00")
    assert hecho["rectificativa"] == "R2027-00001"
    r = conn.execute("SELECT * FROM factura WHERE rectifica_id = ?", (fid,)).fetchone()
    assert r["total_cent"] == -2420 and "La clienta no quería el servicio" in r["motivo"]
    assert "del 11/01/2027" in r["motivo"]  # fecha en formato español en el documento
    assert facturacion.factura_vigente(conn, t) is None

    # Caja cerrada: no se anula y no queda nada a medias.
    t2 = cobrar(conn, f"{LUNES}T11:00", ids["admin"], [Linea("servicio", corte, precio_unit_cent=1000)],
                [Pago("efectivo", 1000)])
    caja.cerrar_caja(conn, LUNES, 1000, ids["admin"])
    with pytest.raises(CajaCerrada):
        anular(conn, t2, "Se equivocó de precio", ids["admin"], f"{LUNES}T19:00")
    assert conn.execute("SELECT anulado FROM ticket WHERE id = ?", (t2,)).fetchone()["anulado"] == 0


def test_bono_vendido_se_anula_solo_sin_estrenar(conn, ids):
    corte = next(iter(ids["serv"].values()))
    t = cobrar(conn, f"{LUNES}T10:00", ids["admin"],
               [Linea("bono", corte, sesiones=5, precio_unit_cent=10000)], [Pago("tarjeta", 10000)],
               cliente_id=ids["c"][0])
    bono = conn.execute("SELECT id FROM bono").fetchone()["id"]
    cobrar(conn, f"{LUNES}T10:30", ids["admin"], [Linea("servicio", corte, bono_id=bono)], [],
           cliente_id=ids["c"][0])
    with pytest.raises(DatoNoValido, match="sesión"):
        anular(conn, t, "Se arrepiente del bono", ids["admin"], f"{LUNES}T11:00")
    # Otro bono sin estrenar sí se anula y ya no se puede gastar.
    t2 = cobrar(conn, f"{LUNES}T12:00", ids["admin"],
                [Linea("bono", corte, sesiones=3, precio_unit_cent=6000)], [Pago("tarjeta", 6000)],
                cliente_id=ids["c"][1])
    bono2 = conn.execute("SELECT id FROM bono WHERE cliente_id = ?", (ids["c"][1],)).fetchone()["id"]
    anular(conn, t2, "Se arrepiente del bono", ids["admin"], f"{LUNES}T12:05")
    with pytest.raises(BonoNoValido, match="anulado"):
        cobrar(conn, f"{LUNES}T12:30", ids["admin"], [Linea("servicio", corte, bono_id=bono2)], [],
               cliente_id=ids["c"][1])


def test_gastar_sesion_sin_cita_y_devolverla_al_anular(conn, ids):
    corte = next(iter(ids["serv"].values()))
    otro = [s for s in ids["serv"].values() if s != corte][0]
    cobrar(conn, f"{LUNES}T10:00", ids["admin"], [Linea("bono", corte, sesiones=2, precio_unit_cent=5000,
                                                          caduca="2027-02-01")],
           [Pago("tarjeta", 5000)], cliente_id=ids["c"][0])
    bono = conn.execute("SELECT id FROM bono").fetchone()["id"]
    with pytest.raises(DatoNoValido, match="cliente"):  # sin cliente en el ticket
        cobrar(conn, f"{LUNES}T11:00", ids["admin"], [Linea("servicio", corte, bono_id=bono)], [])
    with pytest.raises(BonoNoValido, match="otro cliente"):
        cobrar(conn, f"{LUNES}T11:00", ids["admin"], [Linea("servicio", corte, bono_id=bono)], [],
               cliente_id=ids["c"][1])
    with pytest.raises(BonoNoValido, match="otro servicio"):
        cobrar(conn, f"{LUNES}T11:00", ids["admin"], [Linea("servicio", otro, bono_id=bono)], [],
               cliente_id=ids["c"][0])
    with pytest.raises(BonoNoValido, match="caducó el 01/02/2027"):
        cobrar(conn, "2027-02-02T11:00", ids["admin"], [Linea("servicio", corte, bono_id=bono)], [],
               cliente_id=ids["c"][0])
    t = cobrar(conn, f"{LUNES}T11:00", ids["admin"], [Linea("servicio", corte, bono_id=bono)], [],
               cliente_id=ids["c"][0])
    assert bonos.restantes(conn, bono) == 1
    uso = conn.execute("SELECT * FROM bono_uso").fetchone()
    assert uso["cita_id"] is None and uso["ticket_id"] == t
    linea = conn.execute("SELECT descripcion, total_cent FROM linea_ticket WHERE ticket_id = ?", (t,)).fetchone()
    assert linea["descripcion"].endswith("· sesión de bono") and linea["total_cent"] == 0
    assert conn.execute("SELECT total_cent FROM ticket WHERE id = ?", (t,)).fetchone()["total_cent"] == 0
    anular(conn, t, "Sesión apuntada a la clienta equivocada", ids["admin"], f"{LUNES}T11:30")
    assert bonos.restantes(conn, bono) == 2
    assert conn.execute("SELECT COUNT(*) FROM bono_uso").fetchone()[0] == 0


# --- API ------------------------------------------------------------------------------------------------------

DIA = "2027-01-11"
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def api():
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "peluqueria", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    personas = {f["rol"]: (f["id"], f["nombre"]) for f in conn.execute("SELECT id, rol, nombre FROM persona")}

    def entrar(rol):
        pid, nombre = personas[rol]
        r = http.post("/api/sesion", json={"persona_id": pid, "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    yield conn, http, entrar
    conn.close()


def _servicio(conn):
    return dict(conn.execute("SELECT id, precio_cent FROM servicio WHERE precio_cent > 0 ORDER BY id").fetchone())


def test_cobrar_con_factura_completa_y_guardar_datos_fiscales(api):
    conn, http, entrar = api
    rec = entrar("recepcion")
    s = _servicio(conn)
    cliente = conn.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"]
    cobro = {"cliente_id": cliente, "momento": f"{DIA}T10:00",
             "lineas": [{"tipo": "servicio", "ref_id": s["id"]}],
             "pagos": [{"forma": "tarjeta", "importe_cent": s["precio_cent"]}],
             "factura": {"tipo": "completa", "guardar_en_ficha": True,
                         "destinatario": {"nombre": "Empresa Ficticia SL", "nif": "b-11111111",
                                          "direccion": "Avenida Inventada 2"}}}
    # Sin NIF del centro no hay factura… y tampoco queda el cobro a medias.
    r = http.post("/api/cobros", headers=rec, json=cobro)
    assert r.status_code == 400 and "NIF" in r.json()["detalle"]
    assert conn.execute("SELECT COUNT(*) FROM ticket").fetchone()[0] == 0
    _emisor(conn)
    r = http.post("/api/cobros", headers=rec, json=cobro)
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["factura"]["codigo"] == "F2027-00001" and d["factura"]["destinatario_nif"] == "B-11111111"
    assert d["facturas"][0]["codigo"] == "F2027-00001"
    ficha = http.get(f"/api/clientes/{cliente}", headers=rec).json()["cliente"]
    assert ficha["fiscal_nombre"] == "Empresa Ficticia SL" and ficha["fiscal_nif"] == "B11111111"
    # Un profesional cobra, pero la factura la hace recepción o dirección.
    pro = entrar("profesional")
    r = http.post("/api/cobros", headers=pro, json={**cobro, "factura": {"tipo": "simplificada"}})
    assert r.status_code == 403
    # Simplificada, sin datos.
    r = http.post("/api/cobros", headers=rec, json={**cobro, "factura": {"tipo": "simplificada"}})
    assert r.status_code == 201 and r.json()["factura"]["codigo"] == "T2027-00001"
    # Solo ticket.
    sin = {k: v for k, v in cobro.items() if k != "factura"}
    r = http.post("/api/cobros", headers=rec, json=sin)
    assert r.status_code == 201 and r.json()["factura"] is None


def test_anular_por_api_permisos_y_caja_del_dia(api):
    conn, http, entrar = api
    rec, pro = entrar("recepcion"), entrar("profesional")
    s = _servicio(conn)
    r = http.post("/api/cobros", headers=pro, json={
        "momento": f"{DIA}T10:00", "lineas": [{"tipo": "servicio", "ref_id": s["id"]}],
        "pagos": [{"forma": "efectivo", "importe_cent": s["precio_cent"]}]})
    t = r.json()["id"]
    assert http.post(f"/api/tickets/{t}/anular", headers=pro, json={"motivo": "Me he equivocado"}).status_code == 403
    assert http.post(f"/api/tickets/{t}/anular", headers=rec, json={"motivo": "no"}).status_code == 422
    r = http.post(f"/api/tickets/{t}/anular", headers=rec, json={"motivo": "Cobrado a otra clienta"})
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["devolver"] == {"efectivo": s["precio_cent"]}
    assert d["detalle"]["anulado"] == 1 and d["detalle"]["anulado_por_nombre"] == "Recepción Demo"
    caja_dia = http.get("/api/caja", headers=rec, params={"dia": DIA}).json()
    assert caja_dia["tickets"] == 0 and caja_dia["anulados"] == 1
    (fila,) = caja_dia["tickets_dia"]
    assert fila["anulado"] == 1 and fila["motivo_anulacion"] == "Cobrado a otra clienta"
    assert http.post(f"/api/tickets/{t}/anular", headers=rec,
                     json={"motivo": "Otra vez por si acaso"}).status_code == 400


def test_listado_de_facturas_con_totales_y_rectificadas(api):
    conn, http, entrar = api
    adm = entrar("admin")
    _emisor(conn)
    s = _servicio(conn)
    for hora in ("10:00", "11:00"):
        http.post("/api/cobros", headers=adm, json={
            "momento": f"{DIA}T{hora}", "lineas": [{"tipo": "servicio", "ref_id": s["id"], "precio_unit_cent": 1210}],
            "pagos": [{"forma": "tarjeta", "importe_cent": 1210}], "factura": {"tipo": "simplificada"}})
    primera = conn.execute("SELECT id FROM factura ORDER BY id").fetchone()["id"]
    http.post(f"/api/facturas/{primera}/rectificar", headers=adm, json={"motivo": "Precio mal puesto", "fecha": DIA})
    r = http.get("/api/facturas", headers=adm, params={"desde": DIA, "hasta": DIA}).json()
    assert [f["codigo"] for f in r["facturas"]] == ["R2027-00001", "T2027-00002", "T2027-00001"]
    assert r["totales"] == {"numero": 3, "total_cent": 1210, "base_cent": 1000, "cuota_cent": 210, "exento_cent": 0}
    t1 = next(f for f in r["facturas"] if f["codigo"] == "T2027-00001")
    assert t1["rectificada_por"] == "R2027-00001"
    assert next(f for f in r["facturas"] if f["codigo"] == "R2027-00001")["rectifica"] == "T2027-00001"
    assert http.get("/api/facturas", headers=adm, params={"desde": DIA, "hasta": "2027-01-01"}).status_code == 400


def test_demo_completa_trae_facturas_anulado_y_bono_gastado():
    conn = db.abrir(":memory:")
    from datetime import datetime
    demo.crear_demo_completa(conn, "peluqueria", ahora=datetime(2027, 1, 13, 12, 0))
    tipos = {f["tipo"] for f in conn.execute("SELECT DISTINCT tipo FROM factura")}
    assert tipos == {"simplificada", "completa", "rectificativa"}
    assert conn.execute("SELECT COUNT(*) FROM ticket WHERE anulado = 1").fetchone()[0] >= 1
    assert conn.execute("SELECT COUNT(*) FROM bono_uso").fetchone()[0] >= 1
    assert conn.execute("SELECT COUNT(*) FROM cliente WHERE fiscal_nif IS NOT NULL").fetchone()[0] >= 1
    centro = conn.execute("SELECT nif, direccion FROM centro").fetchone()
    assert centro["nif"] and centro["direccion"]
