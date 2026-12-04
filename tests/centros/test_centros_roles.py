"""Roles (N3) y arreglos del recorrido de B6: qué puede hacer dirección, recepción y una profesional en la API.

Cada fila dice qué roles pueden; al resto la API le contesta 403 con el motivo en español. A los que pueden no
se les exige que la petición salga bien (el cuerpo puede estar incompleto y dar 422): solo que no les cierre la
puerta. Todo inventado.
"""

from datetime import date

import pytest
from centros import app as app_mod
from centros import db, demo
from conftest import LUNES
from fastapi.testclient import TestClient

PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
ROL = {"admin": "Admin Demo", "recepcion": "Recepción Demo", "profesional": "Profesional Uno"}
TODOS = {"admin", "recepcion", "profesional"}


def _centro(sector):
    c = db.abrir(":memory:", hilos=True)
    cliente = TestClient(app_mod.crear_app(c))
    demo.crear_demo(c, sector, hoy=date.fromisoformat(LUNES))
    personas = {f["nombre"]: f["id"] for f in c.execute("SELECT id, nombre FROM persona")}
    cabeceras = {}
    for rol, nombre in ROL.items():
        r = cliente.post("/api/sesion", json={"persona_id": personas[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        cabeceras[rol] = {"Authorization": "Bearer " + r.json()["token"]}
    cliente_id = c.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"]
    return c, cliente, cabeceras, personas, cliente_id


@pytest.fixture
def peluqueria():
    c, *resto = _centro("peluqueria")
    yield resto
    c.close()


@pytest.fixture
def dental():
    c, *resto = _centro("dental")
    yield resto
    c.close()


def _comprueba(cliente, cabeceras, metodo, ruta, cuerpo, pueden):
    for rol, cab in cabeceras.items():
        r = cliente.request(metodo, ruta, headers=cab, json=cuerpo)
        if rol in pueden:
            assert r.status_code not in (401, 403), f"{rol} no debería ver cerrado {metodo} {ruta}: {r.text}"
        else:
            assert r.status_code == 403, f"{rol} debería ver cerrado {metodo} {ruta}: {r.status_code} {r.text}"
            detalle = r.json()["detalle"]
            assert detalle and detalle[0].isupper() and "forbidden" not in detalle.lower()


def test_tabla_de_permisos_de_un_centro(peluqueria):
    cliente, cab, personas, cliente_id = peluqueria
    otra = personas["Profesional Dos"]
    filas = [
        # (método, ruta, cuerpo, roles que pueden)
        ("GET", "/api/hoy", None, TODOS),
        ("GET", "/api/agenda", None, TODOS),
        ("GET", f"/api/clientes/{cliente_id}", None, TODOS),
        ("GET", "/api/gestion", None, {"admin"}),
        ("POST", "/api/gestion/personas", {"nombre": "Persona Inventada", "rol": "profesional", "pin": "8264"},
         {"admin"}),
        ("POST", "/api/gestion/servicios", {"nombre": "Servicio inventado", "duracion_min": 30, "precio_cent": 1000},
         {"admin"}),
        ("PUT", "/api/facturacion/emisor", {"nif": "B00000000", "direccion": "Calle Inventada 1"}, {"admin"}),
        ("POST", "/api/facturacion/series", {"codigo": "Z", "tipo": "simplificada", "descripcion": "Serie inventada"},
         {"admin"}),
        ("GET", f"/api/clientes/{cliente_id}/accesos", None, {"admin"}),
        ("PATCH", "/api/avisos/config/cumpleanos", {"activo": True}, {"admin"}),
        ("POST", "/api/stock/1/entrada", {"cantidad": 2}, {"admin", "recepcion"}),
        ("POST", "/api/tickets/999999/anular", {"motivo": "Prueba inventada"}, {"admin", "recepcion"}),
        ("GET", f"/api/comisiones/{otra}?desde={LUNES}&hasta={LUNES}", None, {"admin"}),
        ("POST", "/api/caja/cierre", {"dia": LUNES, "efectivo_contado_cent": 0}, {"admin", "recepcion"}),
    ]
    for metodo, ruta, cuerpo, pueden in filas:
        _comprueba(cliente, cab, metodo, ruta, cuerpo, pueden)


def test_cada_profesional_ve_solo_sus_comisiones(peluqueria):
    cliente, cab, personas, _ = peluqueria
    yo = personas["Profesional Uno"]
    r = cliente.get(f"/api/comisiones/{yo}?desde={LUNES}&hasta={LUNES}", headers=cab["profesional"])
    assert r.status_code == 200
    r = cliente.get(f"/api/comisiones?desde={LUNES}&hasta={LUNES}", headers=cab["profesional"])
    assert r.status_code == 200
    assert {p["persona_id"] for p in r.json()["comisiones"]} <= {yo}


def test_lo_clinico_es_de_quien_trata_y_no_de_recepcion(dental):
    cliente, cab, _, cliente_id = dental
    _comprueba(cliente, cab, "POST", f"/api/clientes/{cliente_id}/odontograma",
               {"pieza": 16, "cara": "O", "estado": "caries"}, {"admin", "profesional"})
    _comprueba(cliente, cab, "GET", f"/api/clientes/{cliente_id}/odontograma", None, TODOS)


def test_los_datos_no_validos_se_explican_en_espanol(peluqueria):
    cliente, cab, _, _ = peluqueria
    r = cliente.post("/api/gestion/servicios", headers=cab["admin"],
                     json={"nombre": "Corte inventado", "duracion_min": "mucho"})
    assert r.status_code == 422
    assert r.json() == {"detalle": "Revisa los datos: duracion_min tiene que ser un número entero; precio_cent falta."}


def test_el_catalogo_dice_el_rol_y_los_minutos_de_inactividad(peluqueria):
    cliente, cab, _, _ = peluqueria
    for rol, c in cab.items():
        r = cliente.get("/api/catalogo", headers=c).json()
        assert r["yo"]["rol"] == rol
        assert r["inactividad_s"] == app_mod.INACTIVIDAD_S


def test_buscar_clientes_sin_tildes_y_con_su_ultima_visita(peluqueria):
    from centros.clientes import buscar, crear_cliente

    cliente, cab, _, _ = peluqueria
    c = cliente.app.state.centros.conn
    nuevo = crear_cliente(c, "Álvaro", "Núñez Inventado", telefono="600 000 999")
    for texto in ("alvaro", "ÁLVARO núñez", "  alvaro   nunez ", "600000999"):
        assert [x["id"] for x in buscar(c, texto)] == [nuevo], texto
    assert buscar(c, "zzz inventado que no existe") == []
    r = cliente.get("/api/clientes?q=alvaro", headers=cab["recepcion"]).json()["clientes"]
    assert r[0]["id"] == nuevo and r[0]["ultima_visita"] is None and r[0]["proxima_cita"] is None
