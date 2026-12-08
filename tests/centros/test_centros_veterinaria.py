"""Veterinaria I (V1): el cliente tiene sus animales con peso e historia (VE1) y cada cita es de un animal; cartilla
de vacunas y desparasitaciones con la próxima dosis calculada y aviso por WhatsApp desde «Hoy» (VE2). Todo
inventado."""

import sqlite3
from datetime import date, datetime

import pytest
from centros import animales, db, demo, perfiles
from centros import app as app_mod
from centros.errores import DatoNoValido, NoEncontrado
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
AHORA = datetime(2027, 1, 11, 12, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
CHIP = "724098100123456"  # inventado


@pytest.fixture
def vet(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "veterinaria", hoy=HOY)
    http = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    yield conn, http, ids, entrar
    conn.close()


def _pauta(conn, nombre):
    return conn.execute("SELECT id FROM pauta_dosis WHERE nombre = ?", (nombre,)).fetchone()["id"]


def test_perfil_de_veterinaria():
    p = perfiles.cargar("veterinaria")
    assert {"animales", "cartilla"} <= set(p.modulos)
    assert "historia_clinica" not in p.modulos  # la historia es de cada animal, no del dueño
    assert not any(s.exento_iva for s in p.servicios)  # IVA general (propuesta para el asesor)
    assert all(x.intervalo_ejemplo for x in p.pautas) and p.nota_pautas and "ejemplo" in p.nota_pautas
    assert {x.tipo for x in p.pautas} == set(animales.TIPOS_DOSIS)


def test_un_perfil_no_puede_traer_intervalos_como_si_fueran_de_la_clinica():
    datos = perfiles.cargar("veterinaria").model_dump()
    datos["pautas"][0]["intervalo_ejemplo"] = False
    with pytest.raises(ValueError, match="ejemplo"):
        perfiles.Perfil.model_validate(datos)


def test_alta_de_animal_con_chip_edad_y_primer_peso(vet):
    conn, _, ids, _ = vet
    uno = ids["Profesional Uno"]
    a = animales.crear(conn, 1, {"nombre": " Toby ", "especie": "perro", "raza": "Mestizo", "sexo": "macho",
                                 "esterilizado": True, "fecha_nacimiento": "2023-03-20", "chip": "724 0981 0012 3456",
                                 "peso_kg": "12,4"}, persona_id=uno, momento=AHORA)
    f = animales.ficha(conn, a, HOY)
    assert f["nombre"] == "Toby" and f["chip"] == CHIP and f["sexo_texto"] == "Macho castrado"
    assert f["edad"] == "3 años" and f["dueno"]["id"] == 1
    assert [p["peso_kg"] for p in animales.pesos(conn, a)] == [12.4]
    # El mismo chip no puede ser de otro animal; un chip de 14 cifras no vale.
    with pytest.raises(DatoNoValido, match="ya es de Toby"):
        animales.crear(conn, 2, {"nombre": "Otro", "especie": "perro", "chip": CHIP}, momento=AHORA)
    with pytest.raises(DatoNoValido, match="15 cifras"):
        animales.crear(conn, 2, {"nombre": "Otro", "especie": "perro", "chip": "72409810012345"}, momento=AHORA)
    with pytest.raises(DatoNoValido, match="especie"):
        animales.crear(conn, 2, {"nombre": "Otro", "especie": "dinosaurio"}, momento=AHORA)
    with pytest.raises(DatoNoValido, match="posterior a hoy"):
        animales.crear(conn, 2, {"nombre": "Otro", "especie": "gato", "fecha_nacimiento": "2027-02-01"},
                       momento=AHORA)
    with pytest.raises(sqlite3.IntegrityError):  # la base tampoco admite otro chip
        conn.execute("INSERT INTO animal (cliente_id, nombre, especie, chip, creado) VALUES (2, 'X', 'gato', ?, 'x')",
                     ("12345",))


@pytest.mark.parametrize(("nacio", "aprox", "texto"), [
    ("2027-01-08", False, "menos de una semana"), ("2026-12-14", False, "4 semanas"), ("2026-10-11", False,
     "3 meses"), ("2026-01-12", False, "11 meses"), ("2026-01-11", False, "1 año"), ("2019-06-01", True,
     "unos 7 años")])
def test_edad_en_palabras(nacio, aprox, texto):
    assert animales.edad(nacio, HOY, aprox) == texto


def test_los_animales_no_se_borran_ni_cambian_de_dueno(vet):
    conn, *_ = vet
    a = animales.crear(conn, 1, {"nombre": "Misi", "especie": "gato"}, momento=AHORA)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM animal WHERE id = ?", (a,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE animal SET cliente_id = 2 WHERE id = ?", (a,))
    with pytest.raises(DatoNoValido, match="no cambia de dueño"):
        animales.cambiar(conn, a, {"cliente_id": 2}, HOY)
    animales.cambiar(conn, a, {"baja": "fallecido"}, HOY)
    f = animales.ficha(conn, a, HOY)
    assert f["baja"] == "fallecido" and f["baja_fecha"] == DIA and f["baja_texto"] == "Fallecido"
    animales.cambiar(conn, a, {"baja": None}, HOY)
    assert animales.ficha(conn, a, HOY)["baja"] is None


def test_peso_se_corrige_sin_borrar(vet):
    conn, _, ids, _ = vet
    uno = ids["Profesional Uno"]
    a = animales.crear(conn, 1, {"nombre": "Luna", "especie": "gato"}, momento=AHORA)
    p1 = animales.pesar(conn, a, uno, 42, fecha="2026-12-01", momento=AHORA)  # en gramos por error
    animales.pesar(conn, a, uno, "4,3", fecha="2027-01-05", momento=AHORA)
    animales.pesar(conn, a, uno, "4,2", fecha="2026-12-01", corrige_id=p1, momento=AHORA)
    assert [p["peso_kg"] for p in animales.pesos(conn, a)] == [4.2, 4.3]
    assert conn.execute("SELECT COUNT(*) FROM peso_animal WHERE animal_id = ?", (a,)).fetchone()[0] == 3
    with pytest.raises(DatoNoValido, match="ya está corregido"):
        animales.pesar(conn, a, uno, 4, corrige_id=p1, momento=AHORA)
    with pytest.raises(DatoNoValido, match="todavía no ha llegado"):
        animales.pesar(conn, a, uno, 4, fecha="2027-01-12", momento=AHORA)
    with pytest.raises(DatoNoValido, match="entre 0,01 y 150"):
        animales.pesar(conn, a, uno, 4300, momento=AHORA)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE peso_animal SET peso_kg = 1 WHERE id = ?", (p1,))


def test_proxima_dosis_calculada_cambiada_y_sin_proxima(vet):
    conn, _, ids, _ = vet
    uno = ids["Profesional Uno"]
    perro = animales.crear(conn, 1, {"nombre": "Toby", "especie": "perro"}, momento=AHORA)
    rabia, interna = _pauta(conn, "Rabia"), _pauta(conn, "Desparasitación interna")
    d = animales.aplicar(conn, perro, rabia, uno, fecha="2026-01-20", lote="L-0001", momento=AHORA)
    assert conn.execute("SELECT proxima FROM dosis WHERE id = ?", (d,)).fetchone()[0] == "2027-01-20"  # +365
    animales.aplicar(conn, perro, interna, uno, fecha="2026-12-01", proxima="2027-02-15", momento=AHORA)
    prox = {p["pauta"]: p for p in animales.proximas(conn, perro, HOY)}
    assert prox["Rabia"]["estado"] == "este_mes" and prox["Rabia"]["dias"] == 9
    assert prox["Desparasitación interna"]["proxima"] == "2027-02-15"
    assert prox["Desparasitación interna"]["estado"] == "al_dia"  # a 35 días y en otro mes
    # Una vacuna de gato no se le pone a un perro; la próxima no puede ser antes; una última dosis no tiene próxima.
    with pytest.raises(DatoNoValido, match="no es para un perro"):
        animales.aplicar(conn, perro, _pauta(conn, "Trivalente felina"), uno, momento=AHORA)
    with pytest.raises(DatoNoValido, match="después de esta"):
        animales.aplicar(conn, perro, rabia, uno, fecha="2027-01-10", proxima="2027-01-10", momento=AHORA)
    animales.aplicar(conn, perro, _pauta(conn, "Tos de las perreras"), uno, sin_proxima=True, momento=AHORA)
    assert {p["pauta"]: p["estado"] for p in animales.proximas(conn, perro, HOY)}["Tos de las perreras"] \
        == "sin_proxima"
    # La dosis nueva de rabia sustituye a la anterior en «próximas».
    animales.aplicar(conn, perro, rabia, uno, fecha="2027-01-11", momento=AHORA)
    assert {p["pauta"]: p["proxima"] for p in animales.proximas(conn, perro, HOY)}["Rabia"] == "2028-01-11"
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM dosis WHERE id = ?", (d,))


def test_estado_de_la_proxima_dosis():
    assert animales.estado_proxima("2027-01-10", HOY) == ("vencida", -1)
    assert animales.estado_proxima("2027-01-11", HOY) == ("este_mes", 0)
    assert animales.estado_proxima("2027-01-31", HOY) == ("este_mes", 20)
    assert animales.estado_proxima("2027-02-10", HOY) == ("este_mes", 30)  # 30 días aunque sea otro mes
    assert animales.estado_proxima("2027-02-11", HOY) == ("al_dia", 31)
    assert animales.estado_proxima(None, HOY) == ("sin_proxima", None)


def test_del_mes_vencidas_bajas_y_corregidas(vet):
    conn, _, ids, _ = vet
    uno = ids["Profesional Uno"]
    toby = animales.crear(conn, 1, {"nombre": "Toby", "especie": "perro"}, momento=AHORA)
    misi = animales.crear(conn, 2, {"nombre": "Misi", "especie": "gato"}, momento=AHORA)
    viejo = animales.crear(conn, 3, {"nombre": "Viejo", "especie": "perro"}, momento=AHORA)
    rabia = _pauta(conn, "Rabia")
    animales.aplicar(conn, toby, rabia, uno, fecha="2026-01-20", momento=AHORA)  # toca el 20/01
    mal = animales.aplicar(conn, misi, rabia, uno, fecha="2025-12-20", momento=AHORA)  # vencida el 20/12
    animales.aplicar(conn, viejo, rabia, uno, fecha="2026-01-05", momento=AHORA)  # vencida el 05/01: de baja
    animales.cambiar(conn, viejo, {"baja": "no_viene"}, HOY)
    lista = animales.del_mes(conn, HOY)
    assert [(x["animal"], x["estado"]) for x in lista] == [("Misi", "vencida"), ("Toby", "este_mes")]
    # Si la dosis de Misi se corrige con la fecha buena (puesta en noviembre de 2026), ya no sale.
    animales.aplicar(conn, misi, rabia, uno, fecha="2026-11-20", corrige_id=mal, momento=AHORA)
    assert [x["animal"] for x in animales.del_mes(conn, HOY)] == ["Toby"]
    # Lo vencido hace más de 180 días deja de salir en «Hoy» (sigue en la cartilla como vencida).
    animales.cambiar(conn, viejo, {"baja": None}, HOY)
    assert "Viejo" in [x["animal"] for x in animales.del_mes(conn, HOY)]
    assert "Viejo" not in [x["animal"] for x in animales.del_mes(conn, date(2027, 8, 1))]


def test_texto_del_whatsapp():
    item = {"nombre_pila": "Ana", "animal": "Toby", "tipo": "vacuna", "pauta": "Rabia", "proxima": "2027-01-20"}
    t = animales.texto_whatsapp(item, "Clínica Demo", HOY)
    assert t.startswith("Hola, Ana. Te escribimos de Clínica Demo: a Toby le toca la vacuna (Rabia) el 20 de enero")
    assert "le tocaba" in animales.texto_whatsapp({**item, "proxima": "2027-01-02"}, "C", HOY)
    assert "le toca la vacuna (Rabia) hoy" in animales.texto_whatsapp({**item, "proxima": DIA}, "C", HOY)
    dos = animales.texto_whatsapp([{**item, "tipo": "desparasitacion_interna", "pauta": "Desparasitación interna",
                                    "proxima": "2027-01-25"}, item], "C", HOY)
    assert "a Toby le toca la vacuna (Rabia) el 20 de enero y la desparasitación interna el 25 de enero." in dos
    t = animales.texto_whatsapp({**item, "tipo": "desparasitacion_interna", "pauta": "Desparasitación interna"},
                                "C", HOY)
    assert "la desparasitación interna el" in t and "(Desparasitación interna)" not in t


def test_pautas_de_la_clinica(vet):
    conn, *_ = vet
    rabia = _pauta(conn, "Rabia")
    animales.cambiar_pauta(conn, rabia, intervalo_dias=1095)
    p = next(x for x in animales.pautas(conn) if x["id"] == rabia)
    assert p["intervalo_dias"] == 1095 and not p["intervalo_ejemplo"]  # ya es de la clínica
    assert all(x["nombre"] != "Trivalente felina" for x in animales.pautas(conn, "perro"))
    assert any(x["nombre"] == "Desparasitación interna" for x in animales.pautas(conn, "reptil"))  # a todas
    with pytest.raises(DatoNoValido, match="Ya hay"):
        animales.crear_pauta(conn, "rabia", "vacuna", ["perro"], 365)
    with pytest.raises(DatoNoValido, match="entre 7 días"):
        animales.cambiar_pauta(conn, rabia, intervalo_dias=3)
    animales.cambiar_pauta(conn, rabia, activa=False)
    with pytest.raises(DatoNoValido, match="retirada"):
        animales.aplicar(conn, animales.crear(conn, 1, {"nombre": "T", "especie": "perro"}, momento=AHORA), rabia,
                         1, momento=AHORA)


# --- API ---------------------------------------------------------------------------------------------------------

def test_api_animales_cita_de_un_animal_y_agenda(vet):
    conn, http, ids, entrar = vet
    rec, pro = entrar("Recepción Demo"), entrar("Profesional Uno")
    r = http.post("/api/clientes/1/animales", headers=rec, json={"nombre": "Toby", "especie": "perro",
                                                                   "alergias": "Amoxicilina", "chip": CHIP})
    assert r.status_code == 201, r.text
    toby = r.json()["id"]
    # Recepción no apunta pesos; quien pesa sí.
    assert http.post("/api/clientes/1/animales", headers=rec, json={"nombre": "Kira", "especie": "perro",
                                                                      "peso_kg": 20}).status_code == 403
    assert http.post(f"/api/animales/{toby}/pesos", headers=rec, json={"peso_kg": 12}).status_code == 403
    assert http.post(f"/api/animales/{toby}/pesos", headers=pro, json={"peso_kg": 12.5}).status_code == 201
    misi = http.post("/api/clientes/2/animales", headers=rec, json={"nombre": "Misi", "especie": "gato"}).json()["id"]
    servicio = conn.execute("SELECT id FROM servicio WHERE nombre = 'Consulta'").fetchone()["id"]
    cita = {"cliente_id": 1, "persona_id": ids["Profesional Uno"], "servicio_id": servicio,
            "inicio": "2027-01-12T10:00", "sala_id": 1}
    r = http.post("/api/citas", headers=rec, json=cita)
    assert r.status_code == 400 and "Elige el animal" in r.json()["detalle"]
    r = http.post("/api/citas", headers=rec, json={**cita, "animal_id": misi})  # Misi es de otro cliente
    assert r.status_code == 400 and "no es de este cliente" in r.json()["detalle"]
    r = http.post("/api/citas", headers=rec, json={**cita, "animal_id": toby})
    assert r.status_code == 201, r.text
    ag = http.get("/api/agenda?dia=2027-01-12", headers=rec).json()
    c = next(x for x in ag["citas"] if x["id"] == r.json()["id"])
    assert c["animal"] == "Toby" and c["especie"] == "perro" and "Alergias: Amoxicilina" in c["alertas"]
    ficha = http.get("/api/clientes/1", headers=rec).json()
    assert any(x["animal"] == "Toby" for x in ficha["citas"])
    # La base tampoco deja cambiar la cita a un animal de otro dueño.
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE cita SET animal_id = ? WHERE id = ?", (misi, r.json()["id"]))
    # Un animal de baja no recibe cita nueva.
    http.patch(f"/api/animales/{toby}", headers=rec, json={"baja": "no_viene"})
    r = http.post("/api/citas", headers=rec, json={**cita, "inicio": "2027-01-13T10:00", "animal_id": toby})
    assert r.status_code == 400 and "de baja" in r.json()["detalle"]
    lista = http.get("/api/clientes/1/animales", headers=rec).json()
    assert lista["animales"][0]["baja_texto"] == "Ya no viene" and lista["especies"]["huron"] == "Hurón"


def test_api_en_otro_sector_no_hay_animales(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fisio", hoy=HOY)
    http = TestClient(app_mod.crear_app(conn))
    pid = conn.execute("SELECT id FROM persona WHERE nombre = 'Recepción Demo'").fetchone()["id"]
    tok = http.post("/api/sesion", json={"persona_id": pid, "pin": PINES["Recepción Demo"]}).json()["token"]
    cab = {"Authorization": "Bearer " + tok}
    assert http.get("/api/clientes/1/animales", headers=cab).status_code == 403
    assert http.get("/api/pautas", headers=cab).status_code == 403
    assert not conn.execute("SELECT 1 FROM pauta_dosis").fetchone()  # sin cartilla no se siembran pautas
    servicio = conn.execute("SELECT id FROM servicio").fetchone()["id"]
    pro = conn.execute("SELECT id FROM persona WHERE nombre = 'Profesional Uno'").fetchone()["id"]
    r = http.post("/api/citas", headers=cab, json={"cliente_id": 1, "persona_id": pro, "servicio_id": servicio,
                                                    "inicio": "2027-01-12T10:00", "animal_id": 1})
    assert r.status_code == 400
    conn.close()


def test_api_cartilla_dosis_y_aviso_desde_hoy(vet):
    conn, http, ids, entrar = vet
    rec, pro, adm = entrar("Recepción Demo"), entrar("Profesional Uno"), entrar("Admin Demo")
    toby = http.post("/api/clientes/1/animales", headers=rec, json={"nombre": "Toby", "especie": "perro"}).json()["id"]
    rabia = _pauta(conn, "Rabia")
    assert http.post(f"/api/animales/{toby}/dosis", headers=rec, json={"pauta_id": rabia}).status_code == 403
    r = http.post(f"/api/animales/{toby}/dosis", headers=pro, json={"pauta_id": rabia, "fecha": "2026-01-25",
                                                                     "lote": "L-0001"})
    assert r.status_code == 201, r.text
    cart = r.json()["cartilla"]
    assert cart["proximas"][0]["proxima"] == "2027-01-25" and cart["proximas"][0]["estado"] == "este_mes"
    assert all(p["nombre"] != "Trivalente felina" for p in cart["pautas"])  # solo las del perro
    interna = _pauta(conn, "Desparasitación interna")
    http.post(f"/api/animales/{toby}/dosis", headers=pro, json={"pauta_id": interna, "fecha": "2026-10-20"})
    hoy = http.get(f"/api/hoy?dia={DIA}", headers=rec).json()
    [v] = hoy["vacunas_mes"]  # un aviso por animal, con todo lo que le toca
    assert v["animal"] == "Toby" and v["avisado_en"] is None and v["pendiente"] and v["estado"] == "este_mes"
    assert [d["pauta"] for d in v["dosis"]] == ["Desparasitación interna", "Rabia"]
    assert "a Toby le toca la desparasitación interna el 18 de enero y la vacuna (Rabia) el 25 de enero" \
        in v["whatsapp"]
    for d in v["dosis"]:
        assert http.post(f"/api/dosis/{d['dosis_id']}/avisado", headers=rec).status_code == 200
    v = http.get(f"/api/hoy?dia={DIA}", headers=rec).json()["vacunas_mes"][0]
    assert v["avisado_en"].startswith(DIA) and v["avisado_por"] == "Recepción Demo" and not v["pendiente"]
    # Las pautas las cambia dirección, no recepción ni profesionales.
    assert http.patch(f"/api/pautas/{rabia}", headers=rec, json={"intervalo_dias": 1095}).status_code == 403
    assert http.patch(f"/api/pautas/{rabia}", headers=pro, json={"intervalo_dias": 1095}).status_code == 403
    r = http.patch(f"/api/pautas/{rabia}", headers=adm, json={"intervalo_dias": 1095})
    assert r.status_code == 200 and next(p for p in r.json()["pautas"] if p["id"] == rabia)["intervalo_dias"] == 1095
    assert http.get("/api/pautas", headers=rec).json()["nota"]


def test_api_historia_del_animal_solo_clinicos_y_por_versiones(vet):
    conn, http, _, entrar = vet
    rec, pro = entrar("Recepción Demo"), entrar("Profesional Uno")
    toby = http.post("/api/clientes/1/animales", headers=rec, json={"nombre": "Toby", "especie": "perro"}).json()["id"]
    kira = http.post("/api/clientes/1/animales", headers=rec, json={"nombre": "Kira", "especie": "perro"}).json()["id"]
    assert http.get(f"/api/animales/{toby}/historia", headers=rec).status_code == 403
    assert http.post(f"/api/animales/{toby}/historia", headers=rec, json={"motivo": "x"}).status_code == 403
    for texto in ("Cojea de la pata trasera", "Cojea menos"):
        assert http.post(f"/api/animales/{toby}/historia", headers=pro,
                         json={"motivo": texto, "medicacion": "Antiinflamatorio (inventado)"}).status_code == 201
    assert http.post(f"/api/animales/{kira}/historia", headers=pro, json={"motivo": "Revisión"}).status_code == 201
    h = http.get(f"/api/animales/{toby}/historia", headers=pro).json()
    assert h["actual"]["version"] == 2 and h["actual"]["motivo"] == "Cojea menos" and len(h["versiones"]) == 2
    assert http.get(f"/api/animales/{kira}/historia", headers=pro).json()["actual"]["version"] == 1
    # La medicación sale como aviso del animal en la cita y en su ficha; la historia no se toca en la base.
    alertas = http.get(f"/api/animales/{toby}", headers=rec).json()["alertas"]
    assert "Medicación: Antiinflamatorio (inventado)" in alertas
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE historia_animal SET motivo = 'otro'")
    assert http.get("/api/animales/999", headers=rec).status_code == 404


def test_errores_de_no_encontrado(vet):
    conn, *_ = vet
    with pytest.raises(NoEncontrado):
        animales.crear(conn, 999, {"nombre": "X", "especie": "gato"})
    with pytest.raises(NoEncontrado):
        animales.marcar_avisado(conn, 999, 1)
