"""Nutrición I (D3): mediciones con IMC y su tramo, objetivo y evolución (NU1), y planes de dieta con menú semanal
imprimibles y por WhatsApp, con plantillas propias del centro (NU2). Todo inventado."""

import sqlite3
from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import db, demo, nutricion, perfiles
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
AHORA = datetime(2027, 1, 11, 12, 0)
MENU = {"Lunes": {"Desayuno": "Tostada con tomate", "Comida": "Lentejas con verduras", "Cena": "Tortilla y ensalada"},
        "Martes": {"Comida": "Pollo al horno", "Cena": "  "}}


@pytest.fixture
def nut(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "nutricion", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    yield conn, http, ids, entrar
    conn.close()


def test_perfil_de_nutricion():
    p = perfiles.cargar("nutricion")
    assert {"historia_clinica", "mediciones", "dietas"} <= set(p.modulos)
    assert p.sala.singular == "consulta"
    assert all(s.exento_iva and s.precio_ejemplo for s in p.servicios)  # propuesta para el asesor fiscal
    assert "Tratamiento nutricional" in p.consentimientos
    assert "mediciones" not in perfiles.cargar("fisio").modulos


@pytest.mark.parametrize(("valor", "tramo"), [
    (18.4, "Bajo peso"), (18.5, "Normal"), (24.9, "Normal"), (25.0, "Sobrepeso"), (29.9, "Sobrepeso"),
    (30.0, "Obesidad de grado I"), (35.0, "Obesidad de grado II"), (39.9, "Obesidad de grado II"),
    (40.0, "Obesidad de grado III")])
def test_tramos_del_imc_de_la_oms_en_los_limites(valor, tramo):
    assert nutricion.tramo_imc(valor, 40)["nombre"] == tramo
    assert nutricion.tramo_imc(valor, None)["nombre"] == tramo  # sin fecha de nacimiento: como adulto


def test_imc_y_menores_sin_tramo():
    assert nutricion.imc(70, 175) == 22.9
    assert nutricion.imc(70, None) is None and nutricion.imc(None, 170) is None
    t = nutricion.tramo_imc(17.0, 12)
    assert t["nivel"] == "sin_tramo" and "tablas por edad" in t["nombre"]
    assert nutricion.edad("2010-01-12", date(2027, 1, 11)) == 16
    assert nutricion.edad("2010-01-11", date(2027, 1, 11)) == 17


def test_medir_con_coma_talla_heredada_y_correccion(nut):
    conn, _, ids, _ = nut
    uno = ids["Profesional Uno"]
    a = nutricion.medir(conn, 1, uno, {"peso_kg": "82,5", "talla_cm": 170}, fecha="2026-12-01", momento=AHORA)
    nutricion.medir(conn, 1, uno, {"peso_kg": 81.0, "cintura_cm": 95}, fecha="2026-12-15", momento=AHORA)
    serie = nutricion.mediciones(conn, 1)
    assert [m["peso_kg"] for m in serie] == [82.5, 81.0]
    assert serie[1]["talla_cm"] == 170 and not serie[1]["talla_medida"]  # la talla sale de la anterior
    assert serie[1]["imc"] == 28.0 and serie[1]["tramo"]["nombre"] == "Sobrepeso"
    # Corregir no borra: la corregida desaparece de la serie y queda en la base.
    nutricion.medir(conn, 1, uno, {"peso_kg": 72.5, "talla_cm": 170}, fecha="2026-12-01", corrige_id=a,
                    momento=AHORA)
    assert [m["peso_kg"] for m in nutricion.mediciones(conn, 1)] == [72.5, 81.0]
    assert conn.execute("SELECT COUNT(*) FROM medicion WHERE cliente_id = 1").fetchone()[0] == 3
    with pytest.raises(DatoNoValido):
        nutricion.medir(conn, 1, uno, {"peso_kg": 70}, corrige_id=a)  # ya corregida
    with pytest.raises(NoEncontrado):
        nutricion.medir(conn, 2, uno, {"peso_kg": 70}, corrige_id=a)  # de otro cliente
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE medicion SET peso_kg = 60 WHERE id = ?", (a,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM medicion WHERE id = ?", (a,))


@pytest.mark.parametrize("datos", [{}, {"talla_cm": 170}, {"peso_kg": 7000}, {"peso_kg": "setenta"},
                                   {"grasa_pct": 90}, {"cintura_cm": 3}])
def test_medidas_que_no_entran(nut, datos):
    conn, _, ids, _ = nut
    with pytest.raises(DatoNoValido):
        nutricion.medir(conn, 1, ids["Profesional Uno"], datos)


def test_fechas_de_medicion_y_objetivo(nut):
    conn, _, ids, _ = nut
    uno = ids["Profesional Uno"]
    ahora = AHORA
    with pytest.raises(DatoNoValido):
        nutricion.medir(conn, 1, uno, {"peso_kg": 70}, fecha="2027-01-12", momento=ahora)  # futuro
    with pytest.raises(DatoNoValido):
        nutricion.poner_objetivo(conn, 1, uno, peso_kg=65, para_fecha="2027-01-11", momento=ahora)  # no futuro
    with pytest.raises(DatoNoValido):
        nutricion.poner_objetivo(conn, 1, uno, momento=ahora)  # vacío


def test_evolucion_con_objetivo_y_lo_que_falta(nut):
    conn, _, ids, _ = nut
    uno = ids["Profesional Uno"]
    for f, p in (("2026-11-02", 90), ("2026-11-30", 88.4), ("2027-01-04", 86.0)):
        nutricion.medir(conn, 1, uno, {"peso_kg": p, "talla_cm": 180 if f == "2026-11-02" else None}, fecha=f,
                        momento=AHORA)
    nutricion.poner_objetivo(conn, 1, uno, peso_kg=80)
    nutricion.poner_objetivo(conn, 1, uno, peso_kg=82, texto="Cenar antes de las 21:30")  # vale el último
    e = nutricion.evolucion(conn, 1)
    r = e["resumen"]["peso_kg"]
    assert (r["ultimo"], r["cambio"], r["medidas"], r["objetivo"], r["falta"]) == (86.0, -4.0, 3, 82, -4.0)
    assert e["objetivo"]["texto"] == "Cenar antes de las 21:30"
    assert e["mediciones"][0]["fecha"] == "2027-01-04"  # la más reciente primero
    assert conn.execute("SELECT COUNT(*) FROM objetivo_nutricion").fetchone()[0] == 2


def test_menu_limpio_y_plantillas_que_no_se_borran(nut):
    conn, _, ids, _ = nut
    limpio = nutricion.limpiar_menu(MENU)
    assert limpio == {"Lunes": {"Desayuno": "Tostada con tomate", "Comida": "Lentejas con verduras",
                                "Cena": "Tortilla y ensalada"}, "Martes": {"Comida": "Pollo al horno"}}
    for malo in ({}, {"Lunes": {"Cena": " "}}, {"Lunesx": {"Cena": "x"}}, {"Lunes": {"Almuerzo": "x"}},
                 {"Lunes": {"Cena": "x" * 201}}, {"Lunes": "x"}):
        with pytest.raises(DatoNoValido):
            nutricion.limpiar_menu(malo)
    pid = nutricion.crear_plantilla(conn, "Mediterránea", MENU, "Agua como bebida", ids["Profesional Uno"])
    with pytest.raises(DatoNoValido):
        nutricion.crear_plantilla(conn, "mediterránea", MENU)  # mismo nombre
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM dieta_plantilla WHERE id = ?", (pid,))
    nutricion.cambiar_plantilla(conn, pid, activa=False)
    assert nutricion.plantillas(conn) == [] and len(nutricion.plantillas(conn, todas=True)) == 1
    with pytest.raises(DatoNoValido):
        nutricion.entregar(conn, 1, ids["Profesional Uno"], "Semana 1", MENU, plantilla_id=pid)  # retirada


def test_plan_entregado_es_copia_exacta(nut):
    conn, _, ids, _ = nut
    uno = ids["Profesional Uno"]
    pid = nutricion.crear_plantilla(conn, "Mediterránea", MENU, "Agua como bebida", uno)
    plan = nutricion.entregar(conn, 1, uno, "Mediterránea · semana 1", MENU, "Agua como bebida", plantilla_id=pid)
    nutricion.cambiar_plantilla(conn, pid, menu={"Lunes": {"Cena": "Otra cosa"}}, indicaciones="")
    p = nutricion.plan(conn, plan)
    assert p["menu"]["Lunes"]["Cena"] == "Tortilla y ensalada" and p["indicaciones"] == "Agua como bebida"
    assert nutricion.plantillas(conn)[0]["indicaciones"] is None
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE plan_dieta SET titulo = 'x' WHERE id = ?", (plan,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM plan_dieta WHERE id = ?", (plan,))
    segundo = nutricion.entregar(conn, 1, uno, "Semana 2", {"Lunes": {"Comida": "Garbanzos"}})
    planes = nutricion.de_cliente(conn, 1)
    assert [x["id"] for x in planes] == [segundo, plan] and planes[0]["vigente"] and not planes[1]["vigente"]


def test_whatsapp_del_menu_no_repite_dias_iguales(nut):
    conn, _, ids, _ = nut
    menu = {"Lunes": {"Comida": "Lentejas"}, "Martes": {"Comida": "Lentejas"}, "Miércoles": {"Comida": "Arroz"}}
    p = nutricion.plan(conn, nutricion.entregar(conn, 1, ids["Profesional Uno"], "Semana 1", menu, "Agua"))
    texto = nutricion.texto_whatsapp(p, "Centro")
    assert texto.startswith("Hola, Cliente.") and "*Lunes*\nComida: Lentejas" in texto
    assert "*Martes*: igual que el día anterior." in texto and "*Miércoles*\nComida: Arroz" in texto
    assert "Agua" in texto and "Jueves" not in texto


def test_api_por_rol_y_registro_de_accesos(nut):
    conn, http, ids, entrar = nut
    uno, rec, adm = entrar("Profesional Uno"), entrar("Recepción Demo"), entrar("Admin Demo")
    # Datos de salud: recepción no ve ni apunta mediciones ni planes.
    for metodo, ruta, cuerpo in (("get", "/api/clientes/1/mediciones", None),
                                 ("post", "/api/clientes/1/mediciones", {"peso_kg": 70}),
                                 ("post", "/api/clientes/1/objetivo", {"peso_kg": 65}),
                                 ("get", "/api/clientes/1/dietas", None),
                                 ("post", "/api/clientes/1/dietas", {"titulo": "x", "menu": MENU}),
                                 ("get", "/api/dietas/plantillas", None)):
        r = http.request(metodo.upper(), ruta, headers=rec, json=cuerpo)
        assert r.status_code == 403, (ruta, r.text)
    r = http.post("/api/clientes/1/mediciones", headers=uno, json={"peso_kg": 72.5, "talla_cm": 170})
    assert r.status_code == 201, r.text
    m = r.json()["mediciones"][0]
    assert (m["imc"], m["tramo"]["nombre"]) == (25.1, "Sobrepeso")
    assert http.post("/api/clientes/1/mediciones", headers=uno, json={"talla_cm": 170}).status_code == 400
    r = http.post("/api/clientes/1/objetivo", headers=adm, json={"peso_kg": 68, "para_fecha": "2027-04-01"})
    assert r.status_code == 201 and r.json()["resumen"]["peso_kg"]["falta"] == -4.5
    r = http.post("/api/dietas/plantillas", headers=uno, json={"titulo": "Mediterránea", "menu": MENU})
    assert r.status_code == 201
    pid = r.json()["id"]
    r = http.post("/api/clientes/1/dietas", headers=uno, json={"plantilla_id": pid, "titulo": "Semana 1",
                                                               "menu": MENU, "indicaciones": "Agua"})
    assert r.status_code == 201, r.text
    doc = http.get(f"/api/dietas/{r.json()['id']}/documento", headers=uno).json()
    assert doc["menu"]["Lunes"]["Comida"] == "Lentejas con verduras" and "*Lunes*" in doc["whatsapp"]
    assert doc["dias"][0] == "Lunes" and doc["comidas"][2] == "Comida"
    assert http.post("/api/clientes/1/dietas", headers=uno, json={"titulo": "x", "menu": {}}).status_code == 400
    r = http.patch(f"/api/dietas/plantillas/{pid}", headers=uno, json={"activa": False})
    assert r.status_code == 200 and not r.json()["plantillas"][0]["activa"]
    accesos = conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE cliente_id = 1").fetchone()[0]
    assert accesos >= 4


def test_otro_sector_no_tiene_nutricion(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fisio", hoy=date.fromisoformat(DIA))
    http = TestClient(app_mod.crear_app(conn))
    adm = next(p for p in demo.EQUIPO_DEMO if p["rol"] == "admin")
    pid = conn.execute("SELECT id FROM persona WHERE nombre = ?", (adm["nombre"],)).fetchone()["id"]
    h = {"Authorization": "Bearer " + http.post("/api/sesion", json={"persona_id": pid, "pin": adm["pin"]}
                                                ).json()["token"]}
    assert http.get("/api/clientes/1/mediciones", headers=h).status_code == 403
    assert http.get("/api/dietas/plantillas", headers=h).status_code == 403
    conn.close()


def test_demo_completa_de_nutricion():
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "nutricion", ahora=datetime(2027, 1, 11, 12, 0))
    assert conn.execute("SELECT COUNT(*) FROM medicion").fetchone()[0] > 50
    assert conn.execute("SELECT COUNT(*) FROM dieta_plantilla").fetchone()[0] == 3
    assert conn.execute("SELECT COUNT(*) FROM plan_dieta").fetchone()[0] > 5
    assert conn.execute("SELECT COUNT(*) FROM objetivo_nutricion").fetchone()[0] > 5
    # Ninguna medición es de un día posterior a hoy y todas las de una cita son de ese cliente.
    assert not conn.execute("SELECT 1 FROM medicion WHERE fecha > '2027-01-11'").fetchone()
    assert not conn.execute("SELECT 1 FROM medicion m JOIN cita c ON c.id = m.cita_id"
                            " WHERE c.cliente_id != m.cliente_id").fetchone()
    con_imc = [m for cl, in conn.execute("SELECT DISTINCT cliente_id FROM medicion")
               for m in nutricion.mediciones(conn, cl) if m["imc"]]
    assert con_imc and all(m["tramo"] for m in con_imc)
    conn.close()
