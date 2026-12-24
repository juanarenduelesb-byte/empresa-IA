"""B3 (22/12/2026): seguimiento de los presupuestos (PR3, PR11 y los datos de «Hoy», PRP1).

Se comprueba cuándo toca recordar (desde el último contacto, no solo desde que se presentó), que un caducado no se
recuerda ni cuenta como aceptado (RDLeg 1/2007, art. 101.1), los textos preparados, que nada se envía ni se borra, los
porcentajes de «Cómo van», el aviso de no empezar antes de que acabe el plazo para desistir (art. 99.3) y los permisos.
"""

import base64
import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import db, demo
from centros import presupuestos as pr
from centros import presupuestos_firma as pf
from centros import presupuestos_seguimiento as seg
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"
HOY = date.fromisoformat(DIA)
AHORA = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = base64.b64encode(demo.firma_demo(1)).decode("ascii")


@pytest.fixture
def conn():
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "autonomo", hoy=HOY)
    pr.guardar_datos(c, "Ejemplo Instalaciones", "00000000T", "Calle Inventada 1, Ciudad Demo", "600000100")
    yield c
    c.close()


def _presentado(c, precio=10000, momento=AHORA, contrato="empresa", **datos):
    pid = pr.crear(c, 1, {"titulo": "Trabajo", "contrato": contrato, **datos}, 1, momento)
    pr.anadir_linea(c, pid, {"descripcion": "Trabajo", "cantidad_mil": 1000, "precio_cent": precio}, momento)
    return pid, pr.presentar(c, pid, 1, momento)


def _uno(c, dias):
    return seg.pendientes(c, HOY + timedelta(days=dias))[0]


def test_toca_recordar_a_los_cinco_dias_del_ultimo_contacto(conn):
    _, vid = _presentado(conn)
    assert [_uno(conn, d)["toca"] for d in (0, 4, 5, 30)] == [False, False, True, True]
    seg.apuntar(conn, vid, 1, "recordatorio", "whatsapp", momento=AHORA + timedelta(days=5))
    x = _uno(conn, 9)
    assert not x["toca"] and x["recordatorios"] == 1 and x["enviado"] and x["dias_esperando"] == 9
    assert _uno(conn, 10)["toca"]
    seg.apuntar(conn, vid, 1, "nota", texto="Lo piensa", momento=AHORA + timedelta(days=10))
    assert _uno(conn, 10)["toca"]  # una nota no es haber hablado con él
    seg.guardar_dias(conn, 12)
    assert not _uno(conn, 10)["toca"] and _uno(conn, 17)["toca"]
    for malo in (0, 61, True, "5"):
        with pytest.raises(DatoNoValido):
            seg.guardar_dias(conn, malo)


def test_caducado_no_se_recuerda_y_sale_aparte(conn):
    _, vid = _presentado(conn, validez_dias=10)
    assert _uno(conn, 10)["quedan_dias"] == 0 and _uno(conn, 10)["caduca_pronto"]
    x = _uno(conn, 11)
    assert x["estado"] == "caducado" and not x["toca"] and not x["caduca_pronto"]
    with pytest.raises(DatoNoValido, match="ya no vale"):
        seg.apuntar(conn, vid, 1, "recordatorio", "correo", momento=AHORA + timedelta(days=11))
    v = seg.vista(conn, HOY + timedelta(days=11))
    assert not v["esperan"] and v["esperan_cent"] == 0 and len(v["caducados"]) == 1


def test_una_version_nueva_empieza_de_cero(conn):
    pid, v1 = _presentado(conn)
    seg.apuntar(conn, v1, 1, "envio", "en_mano", momento=AHORA)
    pr.cambiar(conn, pid, {"descuento_bp": 1000})
    v2 = pr.presentar(conn, pid, 1, AHORA + timedelta(days=8))
    x = _uno(conn, 9)
    assert x["version_id"] == v2 and not x["enviado"] and not x["toca"]
    with pytest.raises(DatoNoValido, match="sustituido"):
        seg.apuntar(conn, v1, 1, "recordatorio", "correo", momento=AHORA)
    assert [c["version"] for c in seg.contactos(conn, pid)] == [1]


@pytest.mark.parametrize("tipo, medio, texto", [("envio", None, None), ("envio", "paloma", None), ("nota", None, " "),
                                                ("nota", "correo", "x"), ("otro", "correo", None)])
def test_contactos_que_no_valen(conn, tipo, medio, texto):
    _, vid = _presentado(conn)
    with pytest.raises(DatoNoValido):
        seg.apuntar(conn, vid, 1, tipo, medio, texto, AHORA)


def test_lo_apuntado_no_cambia(conn):
    _, vid = _presentado(conn)
    seg.apuntar(conn, vid, 1, "envio", "correo", momento=AHORA)
    for sql in ("UPDATE pres_contacto SET medio = 'whatsapp'", "DELETE FROM pres_contacto"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)


def test_los_mensajes_salen_de_lo_guardado(conn):
    _, vid = _presentado(conn)
    m = seg.mensajes(conn, vid, HOY)
    nombre = conn.execute("SELECT nombre FROM cliente WHERE id = 1").fetchone()[0].split()[0]
    assert m["envio"].startswith(f"Hola, {nombre}:\n")
    assert "121,00 € con impuestos. Vale hasta el 10/02/2027." in m["envio"]
    assert "P-2027-0001" in m["recordatorio"] and m["recordatorio"].endswith("Ejemplo Instalaciones")
    assert "vale solo hasta hoy" in seg.mensajes(conn, vid, HOY + timedelta(days=30))["recordatorio"]
    assert "vale hasta mañana" in seg.mensajes(conn, vid, HOY + timedelta(days=29))["recordatorio"]


# --- Cómo van ---

def test_como_van_en_numero_y_en_dinero_sin_maquillar_los_caducados(conn):
    _, a = _presentado(conn, 30000)
    pf.aceptar(conn, a, 1, "Ana Inventada", firma_base64=FIRMA, momento=AHORA + timedelta(days=4))
    _, b = _presentado(conn, 10000)
    pr.rechazar(conn, b, 1, "precio", momento=AHORA + timedelta(days=1))
    _presentado(conn, 5000, validez_dias=3)  # caduca
    _presentado(conn, 7000)  # espera
    r = seg.como_van(conn, HOY, HOY, HOY + timedelta(days=6))
    assert r["presentados"] == 4 and r["decididos"] == 2
    assert r["aceptados_pct"] == 50 and r["aceptados_dinero_pct"] == 75 and r["dias_en_aceptar"] == 4
    assert r["grupos"]["caducado"] == {"n": 1, "cent": 6050} and r["motivos"][0]["texto"] == "Precio"
    vacio = seg.como_van(conn, HOY - timedelta(days=9), HOY - timedelta(days=1), HOY)
    assert vacio["presentados"] == 0 and vacio["aceptados_pct"] is None
    with pytest.raises(DatoNoValido):
        seg.como_van(conn, HOY, HOY - timedelta(days=1))


# --- «Hoy» ---

def test_hoy_avisa_de_no_empezar_si_el_cliente_no_lo_ha_pedido(conn):
    _, a = _presentado(conn, contrato="fuera")
    pf.aceptar(conn, a, 1, "Ana Inventada", firma_base64=FIRMA, empezar_antes=False, momento=AHORA)
    _, b = _presentado(conn, contrato="fuera")
    pf.aceptar(conn, b, 1, "Ana Inventada", firma_base64=FIRMA, empezar_antes=True, momento=AHORA)

    def hasta(dias):
        return {x["numero"]: x["esperar_hasta"] for x in seg.hoy(conn, HOY + timedelta(days=dias))["aceptados"]}
    assert hasta(0) == {"P-2027-0001": "2027-01-25", "P-2027-0002": None}
    assert hasta(14)["P-2027-0001"] == "2027-01-25" and hasta(15)["P-2027-0001"] is None
    assert hasta(31) == {}


def test_api_de_seguimiento_y_hoy_por_rol(conn, monkeypatch):
    luego = f"{(HOY + timedelta(days=7)).isoformat()}T09:00"
    monkeypatch.setattr(app_mod, "_ahora", lambda: luego)
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    _, vid = _presentado(conn)
    adm, col = cab["recepcion"], cab["profesional"]
    assert http.get("/api/presupuestos/seguimiento", headers=adm).json()["esperan"][0]["toca"] is True
    base = f"/api/presupuestos/versiones/{vid}"
    assert "Hola" in http.get(base + "/mensajes", headers=adm).json()["recordatorio"]
    r = http.post(base + "/contactos", headers=adm, json={"tipo": "recordatorio", "medio": "whatsapp"})
    assert r.status_code == 201 and r.json()["contactos"][0]["medio_texto"] == "WhatsApp"
    assert http.get("/api/presupuestos/seguimiento", headers=adm).json()["esperan"][0]["toca"] is False
    assert http.put("/api/presupuestos/ajustes", headers=adm, json={"dias_recordatorio": 3}).status_code == 200
    q = f"/api/presupuestos/como-van?desde={DIA}&hasta="
    assert http.get(q + DIA, headers=adm).json()["presentados"] == 1
    assert http.get(q + "ayer", headers=adm).status_code == 400
    for ruta in ("/api/presupuestos/seguimiento", q + DIA, base + "/mensajes"):
        assert http.get(ruta, headers=col).status_code == 403
    dia = luego[:10]
    assert http.get(f"/api/hoy?dia={dia}", headers=adm).json()["presupuestos"]["esperan"] == 1
    assert http.get(f"/api/hoy?dia={dia}", headers=col).json()["presupuestos"] is None
    # Nada sale: ni un correo en la cola.
    assert conn.execute("SELECT COUNT(*) FROM correo").fetchone()[0] == 0
