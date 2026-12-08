"""Repaso del 07/12/2026: en veterinaria cada cita es de un animal del cliente (V1), también la que sale de la
lista de espera y la que se importa de otro programa (antes salían sin animal: sin sus alergias en la cita ni su
autorización de cirugía). Todo inventado."""

import base64
from datetime import date, datetime

import pytest
from centros import animales, db, demo, espera, importar, perfiles
from centros import app as app_mod
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
AHORA = datetime(2027, 1, 11, 12, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


def _http(monkeypatch, sector):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=HOY)
    http = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    return conn, http, ids, entrar


@pytest.fixture
def vet(monkeypatch):
    conn, http, ids, entrar = _http(monkeypatch, "veterinaria")
    # Dos dueños nuevos (inventados): uno con un solo animal y otro con dos.
    uno = conn.execute("INSERT INTO cliente (nombre, apellidos, telefono, creado) VALUES"
                       " ('Nerea', 'Prueba Uno', '600111222', ?)", (AHORA.isoformat(),)).lastrowid
    dos = conn.execute("INSERT INTO cliente (nombre, apellidos, telefono, creado) VALUES"
                       " ('Íñigo', 'Prueba Dos', '600333444', ?)", (AHORA.isoformat(),)).lastrowid
    a_uno = animales.crear(conn, uno, {"nombre": "Lur", "especie": "perro"}, momento=AHORA)
    a_dos = [animales.crear(conn, dos, {"nombre": n, "especie": "gato"}, momento=AHORA) for n in ("Mitxi", "Txuri")]
    yield conn, http, ids, entrar, {"uno": uno, "dos": dos, "a_uno": a_uno, "a_dos": a_dos}
    conn.close()


def _consulta(conn):
    return conn.execute("SELECT id FROM servicio WHERE activo = 1 AND quirofano = 0 ORDER BY id").fetchone()["id"]


def _hueco(http, cab, servicio_id):
    r = http.get(f"/api/hueco?servicio_id={servicio_id}&desde={DIA}T16:00", headers=cab)
    assert r.status_code == 200, r.text
    return r.json()["hueco"]


def test_la_lista_de_espera_da_la_cita_del_animal_apuntado(vet):
    conn, http, _, entrar, c = vet
    rec = entrar("Recepción Demo")
    srv = _consulta(conn)
    # Con dos animales hay que decir cuál; el animal ha de ser del cliente.
    r = http.post("/api/espera", headers=rec, json={"cliente_id": c["dos"], "servicio_id": srv, "desde": DIA})
    assert r.status_code == 400 and "elige el animal" in r.json()["detalle"].lower()
    r = http.post("/api/espera", headers=rec, json={"cliente_id": c["dos"], "servicio_id": srv, "desde": DIA,
                                                     "animal_id": c["a_uno"]})
    assert r.status_code == 400 and "no es de este cliente" in r.json()["detalle"]
    r = http.post("/api/espera", headers=rec, json={"cliente_id": c["dos"], "servicio_id": srv, "desde": DIA,
                                                     "animal_id": c["a_dos"][1]})
    assert r.status_code == 201, r.text
    eid = r.json()["id"]
    # El otro gato del mismo dueño también puede esperar el mismo servicio; el mismo gato, no dos veces.
    assert http.post("/api/espera", headers=rec, json={"cliente_id": c["dos"], "servicio_id": srv, "desde": DIA,
                                                        "animal_id": c["a_dos"][0]}).status_code == 201
    r = http.post("/api/espera", headers=rec, json={"cliente_id": c["dos"], "servicio_id": srv, "desde": DIA,
                                                     "animal_id": c["a_dos"][1]})
    assert r.status_code == 400 and "Ese animal ya está" in r.json()["detalle"]
    lista = {e["id"]: e for e in http.get("/api/espera", headers=rec).json()["espera"]}
    assert lista[eid]["animal"] == "Txuri"
    # Dar la cita: es del animal del apunte (no se puede cambiar por otro).
    h = _hueco(http, rec, srv)
    cuerpo = {"inicio": h["inicio"], "persona_id": h["persona_id"], "sala_id": h["sala_id"]}
    r = http.post(f"/api/espera/{eid}/citar", headers=rec, json={**cuerpo, "animal_id": c["a_dos"][0]})
    assert r.status_code == 400 and "otro animal" in r.json()["detalle"]
    r = http.post(f"/api/espera/{eid}/citar", headers=rec, json=cuerpo)
    assert r.status_code == 201, r.text
    cita = conn.execute("SELECT animal_id, cliente_id FROM cita WHERE id = ?", (r.json()["id"],)).fetchone()
    assert (cita["animal_id"], cita["cliente_id"]) == (c["a_dos"][1], c["dos"])


def test_con_un_solo_animal_vale_ese_y_uno_de_baja_no_tiene_cita(vet):
    conn, http, _, entrar, c = vet
    rec = entrar("Recepción Demo")
    srv = _consulta(conn)
    r = http.post("/api/espera", headers=rec, json={"cliente_id": c["uno"], "servicio_id": srv, "desde": DIA})
    assert r.status_code == 201, r.text
    eid = r.json()["id"]
    assert conn.execute("SELECT animal_id FROM espera WHERE id = ?", (eid,)).fetchone()[0] == c["a_uno"]
    # Si el animal se da de baja mientras espera, la lista no le da cita.
    assert http.patch(f"/api/animales/{c['a_uno']}", headers=rec, json={"baja": "fallecido"}).status_code == 200
    h = _hueco(http, rec, srv)
    r = http.post(f"/api/espera/{eid}/citar", headers=rec,
                  json={"inicio": h["inicio"], "persona_id": h["persona_id"], "sala_id": h["sala_id"]})
    assert r.status_code == 400 and "de baja" in r.json()["detalle"]
    assert conn.execute("SELECT estado FROM espera WHERE id = ?", (eid,)).fetchone()[0] == "esperando"


def test_apuntes_de_antes_sin_animal_piden_elegirlo(vet):
    conn, http, ids, entrar, c = vet
    rec = entrar("Recepción Demo")
    srv = _consulta(conn)
    # Un apunte guardado antes del 07/12 (sin animal), de un dueño con dos gatos.
    eid = espera.apuntar(conn, c["dos"], srv, ids["Recepción Demo"], DIA)
    h = _hueco(http, rec, srv)
    cuerpo = {"inicio": h["inicio"], "persona_id": h["persona_id"], "sala_id": h["sala_id"]}
    r = http.post(f"/api/espera/{eid}/citar", headers=rec, json=cuerpo)
    assert r.status_code == 400 and "elige el animal" in r.json()["detalle"].lower()
    r = http.post(f"/api/espera/{eid}/citar", headers=rec, json={**cuerpo, "animal_id": c["a_dos"][0]})
    assert r.status_code == 201, r.text
    assert conn.execute("SELECT animal_id FROM cita WHERE id = ?", (r.json()["id"],)).fetchone()[0] == c["a_dos"][0]
    assert conn.execute("SELECT animal_id FROM espera WHERE id = ?", (eid,)).fetchone()[0] == c["a_dos"][0]


def test_la_base_no_admite_un_apunte_con_el_animal_de_otro(vet):
    conn, _, ids, _, c = vet
    with pytest.raises(Exception, match="no es de este cliente"):
        conn.execute("INSERT INTO espera (cliente_id, servicio_id, desde, creado_en, creado_por, animal_id)"
                     " VALUES (?, ?, ?, ?, ?, ?)", (c["uno"], _consulta(conn), DIA, DIA, ids["Admin Demo"],
                                                    c["a_dos"][0]))


def test_en_otros_sectores_la_lista_no_lleva_animal(monkeypatch):
    conn, http, _, entrar = _http(monkeypatch, "peluqueria")
    rec = entrar("Recepción Demo")
    srv = conn.execute("SELECT id FROM servicio WHERE activo = 1 ORDER BY id").fetchone()["id"]
    r = http.post("/api/espera", headers=rec, json={"cliente_id": 1, "servicio_id": srv, "desde": DIA,
                                                     "animal_id": 1})
    assert r.status_code == 400 and "no llevan animal" in r.json()["detalle"]
    r = http.post("/api/espera", headers=rec, json={"cliente_id": 1, "servicio_id": srv, "desde": DIA})
    assert r.status_code == 201
    h = _hueco(http, rec, srv)
    r = http.post(f"/api/espera/{r.json()['id']}/citar", headers=rec,
                  json={"inicio": h["inicio"], "persona_id": h["persona_id"], "sala_id": h["sala_id"]})
    assert r.status_code == 201, r.text
    assert conn.execute("SELECT animal_id FROM cita WHERE id = ?", (r.json()["id"],)).fetchone()[0] is None
    conn.close()


def test_importar_citas_en_veterinaria_pone_el_animal(vet):
    conn, _, ids, _, c = vet
    perfil = perfiles.cargar("veterinaria")
    srv = conn.execute("SELECT nombre FROM servicio WHERE id = ?", (_consulta(conn),)).fetchone()["nombre"]
    titulos = ["Cliente", "Teléfono", "Mascota", "Servicio", "Fecha", "Hora", "Veterinario"]
    sugeridas = importar.analizar(
        base64.b64encode((";".join(titulos) + "\n").encode()).decode(), "a.csv",
        perfil=perfil)["sugerencias"]["citas"]
    assert sugeridas["animal"] == 2
    assert "animal" in {x["clave"] for x in importar.campos("citas", perfil)}
    assert "animal" not in {x["clave"] for x in importar.campos("citas", None)}
    vet_nombre = conn.execute("SELECT nombre FROM persona WHERE tiene_agenda = 1 ORDER BY id").fetchone()["nombre"]
    filas = [titulos,
             ["Nerea Prueba Uno", "600111222", "", srv, "13/01/2027", "10:00", vet_nombre],      # su único animal
             ["Íñigo Prueba Dos", "600333444", "txuri", srv, "13/01/2027", "11:00", vet_nombre],  # por el nombre
             ["Íñigo Prueba Dos", "600333444", "", srv, "13/01/2027", "12:00", vet_nombre],      # tiene dos
             ["Íñigo Prueba Dos", "600333444", "Lur", srv, "13/01/2027", "12:30", vet_nombre]]   # Lur no es suyo
    columnas = {"cliente": 0, "telefono": 1, "animal": 2, "servicio": 3, "fecha": 4, "hora": 5, "profesional": 6}
    v = importar.vista(conn, "citas", filas, columnas, perfil=perfil, ahora=f"{DIA}T12:00")
    estados = [(f["estado"], f.get("motivo", "")) for f in v["filas"]]
    assert [e for e, _ in estados] == ["nueva", "nueva", "error", "error"], estados
    assert "2 animales" in estados[2][1] and "Lur" in estados[3][1]
    r = importar.importar(conn, "citas", filas, columnas, "agenda-vieja.csv", ids["Admin Demo"], perfil=perfil,
                          ahora=f"{DIA}T12:00")
    assert r["creadas"] == 2
    puestas = conn.execute("SELECT animal_id FROM cita WHERE notas IS NULL AND inicio LIKE '2027-01-13T1%'"
                           " AND cliente_id IN (?, ?) ORDER BY inicio", (c["uno"], c["dos"])).fetchall()
    assert [p[0] for p in puestas] == [c["a_uno"], c["a_dos"][1]]
    # Fuera de veterinaria la columna «animal» no existe.
    with pytest.raises(DatoNoValido, match="no es un campo"):
        importar.vista(conn, "citas", filas, {"animal": 99, "cliente": 0}, perfil=None, ahora=f"{DIA}T12:00")


def test_la_demo_de_veterinaria_apunta_el_animal_en_la_lista_de_espera():
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "veterinaria", ahora=datetime(2027, 1, 11, 10, 0))
    apuntes = conn.execute("SELECT e.animal_id, a.cliente_id = e.cliente_id AS suyo, a.baja FROM espera e"
                           " LEFT JOIN animal a ON a.id = e.animal_id WHERE e.estado = 'esperando'").fetchall()
    assert apuntes and all(x["animal_id"] and x["suyo"] and x["baja"] is None for x in apuntes)
    conn.close()
