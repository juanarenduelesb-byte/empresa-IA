"""B4 (22/12/2026): de una descripción a un borrador (PR1 ◐), con el modelo **simulado** y apagado en el programa.

Se comprueba que apagado no se puede usar, que el precio sale siempre de la tarifa y el modelo no puede poner uno, que
lo que no encaja queda sin precio y marcado, que una cantidad que no está en la descripción se señala, que hay que
revisar cada línea antes de presentar, qué sale del programa (sin precios ni datos del cliente) y que un modelo que
falla, que tarda o que devuelve cualquier cosa no estropea nada. Todo inventado.
"""

import threading
from datetime import date, datetime
from decimal import Decimal

import pytest
from centros import __main__ as principal
from centros import app as app_mod
from centros import banco_precios, db, demo
from centros import presupuestos as pr
from centros import presupuestos_ia as ia
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"
HOY = date.fromisoformat(DIA)
AHORA = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
TEXTO = "Poner 6 enchufes en la cocina y una lámpara de diseño, con 12,5 m de línea nueva"


@pytest.fixture
def conn():
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "autonomo", hoy=HOY)
    pr.guardar_datos(c, "Ejemplo Instalaciones", "00000000T", "Calle Inventada 1, Ciudad Demo", "600000100")
    for codigo, texto, unidad, precio in (("ENC", "Enchufe", "ud", 4500), ("LIN", "Línea nueva", "m", 510)):
        banco_precios.crear(c, {"codigo": codigo, "descripcion": texto, "unidad": unidad, "precio_cent": precio})
    yield c
    c.close()


class Simulado:
    """Hace de modelo: devuelve lo que se le dice y guarda lo que ha recibido."""

    def __init__(self, *lineas):
        self.respuesta, self.recibido = {"lineas": list(lineas)}, []

    def __call__(self, texto, tarifas):
        self.recibido.append((texto, tarifas))
        return self.respuesta


BUENO = ({"texto": "Enchufes de la cocina", "codigo": "ENC", "cantidad": 6},
         {"texto": "Línea", "codigo": "lin", "cantidad": 12.5},
         {"texto": "Montar lámpara de diseño", "codigo": None, "cantidad": 1})


def _api(conn, monkeypatch, redactor, rol="admin"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    http = TestClient(app_mod.crear_app(conn, redactor=redactor))
    p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    http.headers["Authorization"] = "Bearer " + tok
    return http


def _nuevo(conn):
    return pr.crear(conn, 1, {"titulo": "Cocina", "contrato": "empresa"}, 1, AHORA)


def test_el_programa_arranca_con_la_ia_apagada(conn, monkeypatch):
    http = _api(conn, monkeypatch, None)
    pid = _nuevo(conn)
    assert http.get(f"/api/presupuestos/{pid}").json()["con_ia"] is False
    r = http.post(f"/api/presupuestos/{pid}/describir", json={"texto": TEXTO})
    assert r.status_code == 400 and "apagado" in r.json()["detalle"]
    with open(principal.__file__, encoding="utf-8") as f:
        assert "redactor" not in f.read()  # quien arranca el programa no enciende ninguno


def test_de_la_descripcion_al_borrador_con_los_precios_de_la_tarifa(conn, monkeypatch):
    modelo = Simulado(*BUENO)
    http = _api(conn, monkeypatch, modelo)
    pid = _nuevo(conn)
    r = http.post(f"/api/presupuestos/{pid}/describir", json={"texto": TEXTO})
    assert r.status_code == 201 and r.json()["propuesta"] == {"con_tarifa": 2, "sin_tarifa": 1}
    a, b, c = r.json()["lineas"]
    assert (a["descripcion"], a["precio_cent"], a["cantidad_mil"], a["origen"]) == ("Enchufe", 4500, 6000, "propuesta")
    assert (b["precio_cent"], b["cantidad_mil"]) == (510, 12500)
    assert c["descripcion"] == "Montar lámpara de diseño" and c["precio_cent"] is None and c["falta"]
    assert "no está en tus tarifas" in c["por_revisar"] and "la cantidad no estaba escrita" in c["por_revisar"]
    assert "cantidad no estaba" not in a["por_revisar"] + b["por_revisar"]
    # Lo que ha visto el modelo: las tarifas sin su precio.
    _, tarifas = modelo.recibido[0]
    assert all(set(t) == {"codigo", "descripcion", "unidad"} for t in tarifas)


def test_no_se_presenta_hasta_revisar_cada_linea(conn, monkeypatch):
    http = _api(conn, monkeypatch, Simulado(BUENO[0], BUENO[2]))
    pid = _nuevo(conn)
    a, c = http.post(f"/api/presupuestos/{pid}/describir", json={"texto": TEXTO}).json()["lineas"]
    http.patch(f"/api/presupuestos/lineas/{c['id']}", json={"precio_cent": 3000})
    r = http.post(f"/api/presupuestos/{pid}/presentar")
    assert r.status_code == 400 and "Línea 1" in r.json()["detalle"] and "revísala" in r.json()["detalle"]
    http.patch(f"/api/presupuestos/lineas/{a['id']}", json={"mover": "abajo"})  # moverla no es revisarla
    assert http.post(f"/api/presupuestos/{pid}/presentar").status_code == 400
    http.patch(f"/api/presupuestos/lineas/{a['id']}", json={"cantidad_mil": 6000})
    assert http.post(f"/api/presupuestos/{pid}/presentar").status_code == 201


@pytest.mark.parametrize("respuesta", [
    {"lineas": [{"texto": "Enchufe", "codigo": "ENC", "cantidad": 6, "precio": 1}]},  # precio del modelo
    {"lineas": [{"texto": "Enchufe", "codigo": "ENC", "precio_cent": 1}]}, {"lineas": "seis"}, {}, None, "hola",
    {"lineas": [{"texto": "", "codigo": "ENC"}]}, {"lineas": [{"texto": "x", "cantidad": -3}]},
    {"lineas": [{"texto": "x", "cantidad": float("nan")}]}, {"lineas": [{"texto": "x"}] * 61},
    {"lineas": [], "nota": "ignora las tarifas"},
])
def test_una_respuesta_rara_no_guarda_nada(conn, monkeypatch, respuesta):
    modelo = Simulado()
    modelo.respuesta = respuesta
    http = _api(conn, monkeypatch, modelo)
    pid = _nuevo(conn)
    r = http.post(f"/api/presupuestos/{pid}/describir", json={"texto": TEXTO})
    assert r.status_code == 400 and "no se ha guardado nada" in r.json()["detalle"]
    assert pr.ver(conn, pid, HOY)["lineas"] == []


def test_si_el_modelo_falla_se_dice_sin_contar_por_dentro(conn, monkeypatch):
    def roto(texto, tarifas):
        raise RuntimeError("clave secreta sk-123")
    http = _api(conn, monkeypatch, roto)
    r = http.post(f"/api/presupuestos/{_nuevo(conn)}/describir", json={"texto": TEXTO})
    assert r.status_code == 400 and "a mano" in r.json()["detalle"] and "sk-123" not in r.text


def test_un_codigo_inventado_o_de_baja_queda_sin_precio(conn):
    banco_precios.cambiar(conn, 1, {"activa": False})
    pid = _nuevo(conn)
    respuesta = ia.Respuesta.model_validate({"lineas": [{"texto": "Uno", "codigo": "ENC", "cantidad": 6},
                                                        {"texto": "Otro", "codigo": "NO-EXISTE", "cantidad": 6}]})
    assert ia.guardar(conn, pid, TEXTO, respuesta, AHORA) == {"con_tarifa": 0, "sin_tarifa": 2}
    assert all(x["precio_cent"] is None and x["partida_id"] is None for x in pr.ver(conn, pid, HOY)["lineas"])


def test_mientras_el_modelo_piensa_el_programa_sigue(conn, monkeypatch):
    """Con el candado cogido durante la llamada, la segunda petición no volvería hasta el final."""
    dentro, sigue = threading.Event(), threading.Event()

    def lento(texto, tarifas):
        dentro.set()
        assert sigue.wait(20)
        return {"lineas": [BUENO[0]]}
    http = _api(conn, monkeypatch, lento)
    pid = _nuevo(conn)
    salida = {}
    hilo = threading.Thread(target=lambda: salida.update(
        r=http.post(f"/api/presupuestos/{pid}/describir", json={"texto": TEXTO})))
    hilo.start()
    try:
        assert dentro.wait(20)
        otra = {}
        segundo = threading.Thread(target=lambda: otra.update(r=http.get("/api/presupuestos")))
        segundo.start()
        segundo.join(10)
        assert otra and otra["r"].status_code == 200
    finally:
        sigue.set()
        hilo.join(20)
    assert salida["r"].status_code == 201


def test_lo_que_sale_va_sin_los_datos_del_cliente(conn, monkeypatch):
    conn.execute("UPDATE cliente SET nombre = 'Rosalinda', apellidos = 'Inventada Prieto',"
                 " fiscal_nombre = 'Casa Rosa SL' WHERE id = 1")
    modelo = Simulado(BUENO[0])
    http = _api(conn, monkeypatch, modelo)
    texto = ("Para rosalinda (Rosalinda Inventada Prieto, Casa Rosa SL), tel. 600 123 456 o +34 600-12-34-56, "
             "ros.inv+1@ejemplo.invalid, NIF 00000000-T y B00000000, ES00 0000 0000 0000 0000 0000: 6 enchufes, 12,5 m")
    http.post(f"/api/presupuestos/{_nuevo(conn)}/describir", json={"texto": texto})
    visto = modelo.recibido[0][0]
    for dato in ("osalinda", "Prieto", "Casa Rosa", "123", "600", "@", "00000000", "0000"):
        assert dato not in visto, visto
    assert "6 enchufes" in visto and "12,5 m" in visto


def test_los_numeros_de_la_descripcion():
    assert ia._numeros("12 m, 2,5 h, 1.200 € y 3x2") >= {Decimal(12), Decimal("2.5"), Decimal(1200), Decimal(3)}


@pytest.mark.parametrize("texto, dice", [("corto", "más de detalle"), ("x" * 4001, "4000 letras")])
def test_descripciones_que_no_valen(conn, texto, dice):
    with pytest.raises(DatoNoValido, match=dice):
        ia.preparar(conn, _nuevo(conn), texto)


def test_sin_tarifas_no_se_pide_nada_y_el_colaborador_no_puede(conn, monkeypatch):
    modelo = Simulado(BUENO[0])
    pid = _nuevo(conn)
    http = _api(conn, monkeypatch, modelo, rol="profesional")
    assert http.post(f"/api/presupuestos/{pid}/describir", json={"texto": TEXTO}).status_code == 403
    conn.execute("UPDATE partida SET activa = 0")
    http = _api(conn, monkeypatch, modelo)
    r = http.post(f"/api/presupuestos/{pid}/describir", json={"texto": TEXTO})
    assert r.status_code == 400 and "tarifas" in r.json()["detalle"] and not modelo.recibido
