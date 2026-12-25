"""Repaso del 24/12/2026 (tanda 6) de la entrada a los programas de gestión: PIN, sesiones y series de las facturas.
Cada prueba fallaba antes de su arreglo, salvo las que dicen que comprueban lo que no debe cambiar. Todo inventado."""

from datetime import date

import pytest
from centros import app as app_mod
from centros import db, demo, facturacion
from centros.clientes import crear_cliente
from fastapi.testclient import TestClient

LUNES = date(2027, 1, 11)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


class Reloj:
    t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def montar(monkeypatch, tmp_path):
    abiertas = []

    def _montar(sector):
        monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T08:00")
        conn = db.abrir(tmp_path / f"{sector}.sqlite", hilos=True)
        abiertas.append(conn)
        demo.crear_demo(conn, sector, hoy=LUNES)
        reloj = Reloj()
        http = TestClient(app_mod.crear_app(conn, reloj=reloj, carpeta_archivos=tmp_path / "archivos"))
        ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
        return conn, http, ids, reloj

    yield _montar
    for c in abiertas:
        c.close()


def _pin(http, ids, nombre, pin=None):
    return http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": pin or PINES[nombre]})


def _cab(r):
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


# --- Copias: al restaurar, la base es otra ---------------------------------------------------------------------------

def test_restaurar_una_copia_cierra_tambien_la_sesion_de_los_socios(montar, tmp_path):
    """La sesión del socio guarda su número de cliente. En la base restaurada ese número puede ser de otra persona."""
    conn, http, ids, _ = montar("fit")
    adm = _cab(_pin(http, ids, "Admin Demo"))
    carpeta = tmp_path / "copias"
    carpeta.mkdir()
    http.put("/api/copias/config", headers=adm, json={"carpeta": str(carpeta), "dias": 30})

    # En la copia, el siguiente número de cliente es de Ana.
    ana = crear_cliente(conn, "Ana", "Inventada")
    http.post(f"/api/clientes/{ana}/acceso-socio", headers=adm)
    copia = http.post("/api/copias", headers=adm).json()["nombre"]
    clave = http.get("/api/copias/clave", headers=adm).json()["clave"]

    # En la base de ahora, ese mismo número es de Beto, que está dentro con su móvil.
    conn.execute("UPDATE cliente SET nombre = 'Beto' WHERE id = ?", (ana,))
    acceso = http.post(f"/api/clientes/{ana}/acceso-socio", headers=adm).json()
    beto = _cab(http.post("/api/socio/sesion", json={"codigo": acceso["codigo"], "pin": acceso["pin"]}))
    assert http.get("/api/socio/clases", headers=beto).json()["socio"] == "Beto"

    r = http.post("/api/copias/restaurar", headers=adm, json={"nombre": copia, "confirmo": True, "clave": clave})
    assert r.status_code == 201, r.text
    r = http.get("/api/socio/clases", headers=beto)
    assert r.status_code == 401, r.json().get("socio")


# --- Intentos por dispositivo ----------------------------------------------------------------------------------------

def test_entrar_con_lo_tuyo_no_borra_los_intentos_contra_otros_socios(montar):
    """Un socio probaba cuatro PIN contra otros, entraba con el suyo y volvía a tener cinco, sin fin."""
    conn, http, ids, _ = montar("fit")
    adm = _cab(_pin(http, ids, "Admin Demo"))
    socios = [crear_cliente(conn, f"Socio {i}", "Inventado") for i in range(7)]
    accesos = [http.post(f"/api/clientes/{s}/acceso-socio", headers=adm).json() for s in socios]
    mio, otros = accesos[0], accesos[1:]

    def probar(acceso, pin):
        return http.post("/api/socio/sesion", json={"codigo": acceso["codigo"], "pin": pin}).status_code

    def malo(acceso):
        return "135791" if acceso["pin"] != "135791" else "135792"

    assert [probar(a, malo(a)) for a in otros[:4]] == [401] * 4
    assert probar(mio, mio["pin"]) == 200
    assert probar(otros[4], malo(otros[4])) == 401  # el quinto fallo de ese móvil
    assert probar(otros[5], malo(otros[5])) == 429


def test_entrar_con_lo_tuyo_no_borra_los_intentos_contra_el_equipo(montar):
    _, http, ids, reloj = montar("peluqueria")
    for nombre in ("Admin Demo", "Recepción Demo", "Admin Demo", "Recepción Demo"):
        assert _pin(http, ids, nombre, "9999").status_code == 401
    assert _pin(http, ids, "Profesional Uno").status_code == 200
    assert _pin(http, ids, "Admin Demo", "9998").status_code == 401
    assert _pin(http, ids, "Profesional Uno").status_code == 429
    reloj.t += app_mod.BLOQUEO_S + 1
    assert _pin(http, ids, "Profesional Uno").status_code == 200


def test_que_entre_su_dueno_no_borra_los_intentos_hechos_desde_otro_movil(montar):
    """Los fallos de un móvil contra Ana cuentan aunque Ana entre después desde el suyo."""
    conn, http, ids, _ = montar("peluqueria")
    ajeno = TestClient(http.app, client=("192.0.2.7", 50000))
    for _ in range(4):
        assert _pin(ajeno, ids, "Profesional Uno", "9999").status_code == 401
    assert _pin(http, ids, "Profesional Uno").status_code == 200
    assert _pin(ajeno, ids, "Profesional Uno", "9998").status_code == 401
    assert _pin(ajeno, ids, "Profesional Dos", "9998").status_code == 429
    assert _pin(http, ids, "Profesional Dos").status_code == 200


def test_quien_se_equivoca_y_luego_acierta_no_deja_fallos_en_el_ordenador(montar):
    """No debe cambiar: en recepción se turnan varias personas en el mismo ordenador y equivocarse es normal."""
    _, http, ids, _ = montar("peluqueria")
    for nombre in ("Admin Demo", "Recepción Demo", "Profesional Uno", "Profesional Dos"):
        assert _pin(http, ids, nombre, "9999").status_code == 401
        assert _pin(http, ids, nombre, "9998").status_code == 401
        assert _pin(http, ids, nombre).status_code == 200


def test_con_un_pin_nuevo_se_entra_sin_esperar_al_bloqueo(montar):
    """Quien olvida su PIN y agota los intentos lo pide a dirección: con el nuevo tenía que esperar cinco minutos."""
    _, http, ids, _ = montar("peluqueria")
    adm = _cab(_pin(http, ids, "Admin Demo"))
    for _ in range(app_mod.MAX_INTENTOS):
        assert _pin(http, ids, "Profesional Uno", "9999").status_code == 401
    assert _pin(http, ids, "Profesional Uno").status_code == 429
    r = http.post(f"/api/gestion/personas/{ids['Profesional Uno']}/pin", headers=adm, json={"pin": "8306"})
    assert r.status_code == 200, r.text
    assert _pin(http, ids, "Profesional Uno", "8306").status_code == 200


# --- Series de facturas ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("tipo,de_siempre", [("simplificada", "T"), ("completa", "F"), ("rectificativa", "R")])
def test_crear_una_serie_no_cambia_la_que_usa_la_caja(montar, tipo, de_siempre):
    """La caja cogía la primera por orden alfabético: crear la «A» le cambiaba la serie a todas las facturas."""
    conn, http, ids, _ = montar("peluqueria")
    adm = _cab(_pin(http, ids, "Admin Demo"))
    assert facturacion._serie(conn, None, tipo) == de_siempre
    r = http.post("/api/facturacion/series", headers=adm,
                  json={"codigo": "A", "tipo": tipo, "descripcion": "Otro local inventado"})
    assert r.status_code == 201, r.text
    assert facturacion._serie(conn, None, tipo) == de_siempre
    assert facturacion._serie(conn, "A", tipo) == "A"
    conn.execute("UPDATE serie SET activa = 0 WHERE codigo = ?", (de_siempre,))
    assert facturacion._serie(conn, None, tipo) == "A"


def test_en_un_gimnasio_la_serie_de_las_cuotas_no_se_crea_a_mano(montar):
    """Con una serie «C» de facturas completas, generar las cuotas del mes fallaba siempre, y una serie no se borra."""
    conn, http, ids, _ = montar("fit")
    adm = _cab(_pin(http, ids, "Admin Demo"))
    conn.execute("DELETE FROM serie WHERE codigo = 'C' AND NOT EXISTS (SELECT 1 FROM factura WHERE serie = 'C')")
    r = http.post("/api/facturacion/series", headers=adm,
                  json={"codigo": "c", "tipo": "completa", "descripcion": "Convenios inventados"})
    assert r.status_code == 400 and "cuotas" in r.json()["detalle"], r.text
