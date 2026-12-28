"""Veterinaria II (V2): agenda por veterinario y por quirófano, que nunca se reserva dos veces ni para consultas
(VE3); autorización de cirugía y anestesia firmada en la tablet para cada intervención, con el animal (VE3); caja
con pienso y antiparasitarios con stock, IVA general y aviso de stock bajo (VE4). Todo inventado."""

import sqlite3
from datetime import date, datetime

import pytest
from centros import agenda, animales, caja, consentimientos, db, demo, facturacion, perfiles
from centros import app as app_mod
from centros.errores import DatoNoValido, Solape
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
AHORA = datetime(2027, 1, 11, 12, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = demo._b64(demo.firma_demo(7))
EXPL = "Esterilización con anestesia general; ayuno de 8 horas. Texto de prueba."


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


def _id(conn, tabla, nombre):
    return conn.execute(f"SELECT id FROM {tabla} WHERE nombre = ?", (nombre,)).fetchone()["id"]


def _animal(conn, cliente, nombre="Luna"):
    return animales.crear(conn, cliente, {"nombre": nombre, "especie": "perro", "raza": "Mestizo", "sexo": "hembra",
                                          "fecha_nacimiento": "2024-05-02", "chip": None, "alergias": "Amoxicilina"},
                          momento=AHORA)


# --- Perfil ------------------------------------------------------------------------------------------------------

def test_perfil_con_quirofano_cirugias_y_productos():
    p = perfiles.cargar("veterinaria")
    assert p.sala.quirofanos == ["Quirófano"] and {"quirofano", "stock"} <= set(p.modulos)
    cirugias = [s for s in p.servicios if s.quirofano]
    assert len(cirugias) == 3 and all(s.consentimiento == "Cirugía y anestesia" for s in cirugias)
    assert "Cirugía y anestesia" in p.consentimientos
    assert consentimientos.plantillas()["Cirugía y anestesia"]["por_cita"] is True
    nombres = [x.nombre for x in p.productos]
    assert any("Pienso" in n for n in nombres) and any("antiparasitari" in n for n in nombres)
    assert all(x.precio_ejemplo and x.stock_minimo > 0 for x in p.productos)
    assert not any(s.exento_iva for s in p.servicios)  # IVA general: propuesta para el asesor


def test_un_perfil_sin_quirofano_no_puede_tener_cirugias():
    datos = perfiles.cargar("veterinaria").model_dump()
    datos["sala"]["quirofanos"] = []
    with pytest.raises(ValueError, match="quirófano"):
        perfiles.Perfil.model_validate(datos)


def test_el_centro_nuevo_tiene_su_quirofano(vet):
    conn, *_ = vet
    salas = {f["nombre"]: f["quirofano"] for f in conn.execute("SELECT nombre, quirofano FROM sala")}
    assert salas == {"Consulta 1": 0, "Consulta 2": 0, "Quirófano": 1}
    assert conn.execute("SELECT COUNT(*) FROM servicio WHERE quirofano = 1").fetchone()[0] == 3


def test_migracion_25_da_quirofano_a_las_clinicas_ya_creadas():
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    for numero, ruta in db.migraciones():
        if numero > 24:
            break
        conn.executescript(f"BEGIN;\n{ruta.read_text(encoding='utf-8')}\nPRAGMA user_version = {numero};\nCOMMIT;")
    conn.execute("INSERT INTO centro (id, nombre, sector, creado) VALUES (1, 'Clínica Inventada', 'veterinaria', 'x')")
    conn.execute("INSERT INTO sala (nombre) VALUES ('Consulta 1')")
    assert db.migrar(conn) >= 25
    assert [tuple(f) for f in conn.execute("SELECT nombre, quirofano FROM sala ORDER BY id")] == [
        ("Consulta 1", 0), ("Quirófano", 1)]
    cir = conn.execute("SELECT nombre, quirofano, consentimiento, precio_ejemplo FROM servicio").fetchall()
    assert len(cir) == 3 and all(f["quirofano"] == 1 and f["consentimiento"] == "Cirugía y anestesia"
                                 and f["precio_ejemplo"] == 1 for f in cir)


def test_migracion_25_no_toca_otros_sectores():
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.row_factory = sqlite3.Row
    for numero, ruta in db.migraciones():
        if numero > 24:
            break
        conn.executescript(f"BEGIN;\n{ruta.read_text(encoding='utf-8')}\nPRAGMA user_version = {numero};\nCOMMIT;")
    conn.execute("INSERT INTO centro (id, nombre, sector, creado) VALUES (1, 'Fisio Inventada', 'fisio', 'x')")
    db.migrar(conn)
    assert conn.execute("SELECT COUNT(*) FROM sala").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM servicio").fetchone()[0] == 0


# --- Quirófano (VE3) ---------------------------------------------------------------------------------------------

def test_el_quirofano_no_se_reserva_dos_veces(vet):
    conn, _, ids, _ = vet
    quiro, ester = _id(conn, "sala", "Quirófano"), _id(conn, "servicio", "Esterilización")
    uno, dos = ids["Profesional Uno"], ids["Profesional Dos"]
    a1, a2 = _animal(conn, 1), _animal(conn, 2, "Kira")
    agenda.crear_cita(conn, 1, uno, ester, "2027-01-12T10:00", sala_id=quiro, animal_id=a1)
    # Otro veterinario libre a esa hora: el quirófano está ocupado de 10:00 a 11:30.
    with pytest.raises(Solape, match="Quirófano ya tiene una cita de 10:00 a 11:30"):
        agenda.crear_cita(conn, 2, dos, ester, "2027-01-12T11:00", sala_id=quiro, animal_id=a2)
    agenda.crear_cita(conn, 2, dos, ester, "2027-01-12T11:30", sala_id=quiro, animal_id=a2)  # justo al acabar
    # El primer hueco de una cirugía para otro veterinario va después del quirófano ocupado.
    h = agenda.primer_hueco(conn, ester, "2027-01-12T10:00", persona_id=uno, dias=1)
    assert h is not None and h.sala_id == quiro and h.inicio >= "2027-01-12T13:00"


def test_la_base_tampoco_deja_reservar_dos_veces_el_quirofano(vet):
    conn, _, ids, _ = vet
    quiro, ester = _id(conn, "sala", "Quirófano"), _id(conn, "servicio", "Esterilización")
    a1 = _animal(conn, 1)
    c1 = agenda.crear_cita(conn, 1, ids["Profesional Uno"], ester, "2027-01-12T10:00", sala_id=quiro, animal_id=a1)
    with pytest.raises(sqlite3.IntegrityError, match="quirófano"):
        conn.execute("INSERT INTO cita (cliente_id, persona_id, sala_id, servicio_id, inicio, fin)"
                     " VALUES (2, ?, ?, ?, '2027-01-12T11:00', '2027-01-12T12:00')",
                     (ids["Profesional Dos"], quiro, ester))
    c2 = conn.execute("INSERT INTO cita (cliente_id, persona_id, sala_id, servicio_id, inicio, fin)"
                      " VALUES (2, ?, ?, ?, '2027-01-12T12:00', '2027-01-12T13:00')",
                      (ids["Profesional Dos"], quiro, ester)).lastrowid
    with pytest.raises(sqlite3.IntegrityError, match="quirófano"):
        conn.execute("UPDATE cita SET inicio = '2027-01-12T11:00' WHERE id = ?", (c2,))
    # Anulada, deja libre el quirófano; volver a activarla encima de otra tampoco cuela.
    conn.execute("UPDATE cita SET estado = 'anulada' WHERE id = ?", (c1,))
    conn.execute("UPDATE cita SET inicio = '2027-01-12T10:00' WHERE id = ?", (c2,))
    with pytest.raises(sqlite3.IntegrityError, match="quirófano"):
        conn.execute("UPDATE cita SET estado = 'pendiente' WHERE id = ?", (c1,))


def test_cirugias_en_el_quirofano_y_consultas_fuera(vet):
    conn, _, ids, _ = vet
    quiro, consulta1 = _id(conn, "sala", "Quirófano"), _id(conn, "sala", "Consulta 1")
    ester, consulta = _id(conn, "servicio", "Esterilización"), _id(conn, "servicio", "Consulta")
    a1 = _animal(conn, 1)
    uno = ids["Profesional Uno"]
    with pytest.raises(DatoNoValido, match="se hace en el quirófano"):
        agenda.crear_cita(conn, 1, uno, ester, "2027-01-12T10:00", sala_id=consulta1, animal_id=a1)
    with pytest.raises(DatoNoValido, match="es un quirófano: solo se reserva para cirugías"):
        agenda.crear_cita(conn, 1, uno, consulta, "2027-01-12T10:00", sala_id=quiro, animal_id=a1)
    c = agenda.crear_cita(conn, 1, uno, consulta, "2027-01-12T10:00", sala_id=consulta1, animal_id=a1)
    with pytest.raises(DatoNoValido, match="es un quirófano"):
        agenda.mover_cita(conn, c, "2027-01-12T10:00", sala_id=quiro)
    # Buscando huecos, las cirugías solo salen en el quirófano y lo demás nunca en él.
    assert {x.sala_id for x in agenda.huecos(conn, ester, "2027-01-12T09:30", limite=20)} == {quiro}
    assert quiro not in {x.sala_id for x in agenda.huecos(conn, consulta, "2027-01-12T09:30", limite=40)}


def test_api_agenda_por_quirofano_y_catalogo(vet):
    conn, http, ids, entrar = vet
    rec = entrar("Recepción Demo")
    quiro, ester = _id(conn, "sala", "Quirófano"), _id(conn, "servicio", "Esterilización")
    a1 = _animal(conn, 1)
    r = http.post("/api/citas", headers=rec, json={"cliente_id": 1, "persona_id": ids["Profesional Uno"],
                                                   "servicio_id": ester, "inicio": "2027-01-12T10:00",
                                                   "sala_id": quiro, "animal_id": a1})
    assert r.status_code == 201, r.text
    r2 = http.post("/api/citas", headers=rec, json={"cliente_id": 1, "persona_id": ids["Profesional Dos"],
                                                    "servicio_id": ester, "inicio": "2027-01-12T10:30",
                                                    "sala_id": quiro, "animal_id": a1})
    assert r2.status_code == 409 and "Quirófano ya tiene una cita" in r2.json()["detalle"]
    ag = http.get("/api/agenda?dia=2027-01-12&por=sala", headers=rec).json()
    col = next(x for x in ag["columnas"] if x["id"] == quiro)
    assert col["quirofano"] == 1 and [c["id"] for c in ag["citas"] if c["sala_id"] == quiro] == [r.json()["id"]]
    cat = http.get("/api/catalogo", headers=rec).json()
    assert cat["perfil"]["consentimientos_por_cita"] == ["Cirugía y anestesia"]
    assert next(s for s in cat["salas"] if s["id"] == quiro)["quirofano"] == 1
    assert next(s for s in cat["servicios"] if s["id"] == ester)["quirofano"] == 1


@pytest.mark.usefixtures("lunes_a_las_ocho")
def test_api_gestion_de_quirofano_solo_direccion(vet):
    conn, http, ids, entrar = vet
    adm, rec = entrar("Admin Demo"), entrar("Recepción Demo")
    assert http.post("/api/gestion/salas", headers=rec, json={"nombre": "Quirófano 2", "quirofano": True}
                     ).status_code == 403
    r = http.post("/api/gestion/salas", headers=adm, json={"nombre": "Quirófano 2", "quirofano": True})
    assert r.status_code == 201
    q2 = r.json()["id"]
    salas = http.patch(f"/api/gestion/salas/{q2}", headers=adm, json={"quirofano": False}).json()["salas"]
    assert next(s for s in salas if s["id"] == q2)["quirofano"] is False
    # Un servicio nuevo de quirófano; no puede ser online ni ir sin sala.
    r = http.post("/api/gestion/servicios", headers=adm, json={"nombre": "Cesárea", "duracion_min": 120,
                                                               "precio_cent": 40000, "quirofano": True,
                                                               "consentimiento": "Cirugía y anestesia"})
    assert r.status_code == 201, r.text
    r = http.post("/api/gestion/servicios", headers=adm, json={"nombre": "Otra", "duracion_min": 30,
                                                               "precio_cent": 100, "quirofano": True,
                                                               "necesita_sala": False})
    assert r.status_code == 400 and "quirófano" in r.json()["detalle"]
    # Con citas pendientes, el quirófano no deja de serlo ni una cirugía deja de ir a quirófano.
    quiro, ester = _id(conn, "sala", "Quirófano"), _id(conn, "servicio", "Esterilización")
    agenda.crear_cita(conn, 1, ids["Profesional Uno"], ester, "2027-01-12T10:00", sala_id=quiro,
                      animal_id=_animal(conn, 1))
    r = http.patch(f"/api/gestion/salas/{quiro}", headers=adm, json={"quirofano": False})
    assert r.status_code == 400 and "cita" in r.json()["detalle"]
    r = http.patch(f"/api/gestion/servicios/{ester}", headers=adm, json={"quirofano": False})
    assert r.status_code == 400 and "cita" in r.json()["detalle"]
    # Cambiar el precio sí, aunque tenga citas.
    assert http.patch(f"/api/gestion/servicios/{ester}", headers=adm, json={"precio_cent": 19000}).status_code == 200


def test_en_otro_sector_no_hay_quirofano(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T12:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fisio", hoy=HOY)
    http = TestClient(app_mod.crear_app(conn))
    adm = next(f for f in conn.execute("SELECT id, nombre FROM persona") if f["nombre"] == "Admin Demo")
    tok = http.post("/api/sesion", json={"persona_id": adm["id"], "pin": PINES["Admin Demo"]}).json()["token"]
    h = {"Authorization": "Bearer " + tok}
    r = http.post("/api/gestion/salas", headers=h, json={"nombre": "Sala X", "quirofano": True})
    assert r.status_code == 400 and "no tiene quirófano" in r.json()["detalle"]
    assert http.post("/api/gestion/salas", headers=h, json={"nombre": "Sala X"}).status_code == 201
    assert http.get("/api/catalogo", headers=h).json()["perfil"]["consentimientos_por_cita"] == []
    conn.close()


# --- Autorización de cirugía y anestesia (VE3) -------------------------------------------------------------------

def _cirugia(conn, ids, cliente, animal, inicio="2027-01-12T10:00", persona="Profesional Uno"):
    return agenda.crear_cita(conn, cliente, ids[persona], _id(conn, "servicio", "Esterilización"), inicio,
                             sala_id=_id(conn, "sala", "Quirófano"), animal_id=animal)


def _firmar(http, h, cliente, **extra):
    return http.post(f"/api/clientes/{cliente}/consentimientos", headers=h,
                     json={"plantilla": "Cirugía y anestesia", "firma_png_base64": FIRMA, "explicacion": EXPL,
                           **extra})


def test_autorizacion_de_cirugia_por_cita_con_el_animal(vet):
    conn, http, ids, entrar = vet
    pro = entrar("Profesional Uno")
    luna = _animal(conn, 1)
    animales.pesar(conn, luna, ids["Profesional Uno"], "18,4", fecha="2027-01-05", momento=AHORA)
    c1 = _cirugia(conn, ids, 1, luna)
    c2 = _cirugia(conn, ids, 1, luna, "2027-02-15T10:00")
    falta = {c["id"]: c["falta_consentimiento"] for c in http.get("/api/clientes/1", headers=pro).json()["citas"]}
    assert falta[c1] == falta[c2] == "Cirugía y anestesia"
    # Sin cita no se firma: es para una intervención concreta.
    r = _firmar(http, pro, 1)
    assert r.status_code == 400 and "intervención concreta" in r.json()["detalle"]
    r = _firmar(http, pro, 1, cita_id=c1)
    assert r.status_code == 201, r.text
    doc = r.json()["documento"]
    assert "Animal: Luna (Perro, Mestizo, Hembra, nacimiento 02/05/2024, sin chip, 18,4 kg el 05/01/2027)" in doc
    assert "Alergias que constan: Amoxicilina" in doc
    assert f"Intervención: Esterilización, el 12/01/2027 a las 10:00, con Profesional Uno (Quirófano) (cita {c1})" \
        in doc
    assert r.json()["integro"] is True
    fila = conn.execute("SELECT cita_id, animal_id FROM consentimiento WHERE id = ?", (r.json()["id"],)).fetchone()
    assert (fila["cita_id"], fila["animal_id"]) == (c1, luna)
    # Firmada la primera cirugía, la segunda sigue pidiendo la suya.
    falta = {c["id"]: c["falta_consentimiento"] for c in http.get("/api/clientes/1", headers=pro).json()["citas"]}
    assert falta[c1] is None and falta[c2] == "Cirugía y anestesia"
    hoy = http.get("/api/agenda?dia=2027-01-12", headers=pro).json()
    assert next(c for c in hoy["citas"] if c["id"] == c1)["falta_consentimiento"] is None
    # Dos veces la misma, no.
    r = _firmar(http, pro, 1, cita_id=c1)
    assert r.status_code == 400 and "ya está firmado" in r.json()["detalle"]
    lista = http.get("/api/clientes/1/consentimientos", headers=pro).json()["consentimientos"]
    assert lista[0]["animal"] == "Luna" and lista[0]["cita_servicio"] == "Esterilización"


def test_autorizacion_no_vale_para_otra_cita_ni_otro_cliente(vet):
    conn, http, ids, entrar = vet
    pro, adm = entrar("Profesional Uno"), entrar("Admin Demo")
    luna, kira = _animal(conn, 1), _animal(conn, 2, "Kira")
    c1 = _cirugia(conn, ids, 1, luna)
    c_otro = _cirugia(conn, ids, 2, kira, "2027-01-13T10:00")
    r = _firmar(http, pro, 1, cita_id=c_otro)  # la cita es de otro cliente
    assert r.status_code == 400 and "no es de este cliente" in r.json()["detalle"]
    # Un consentimiento que no es de una cita no lleva cita.
    r = http.post("/api/clientes/1/consentimientos", headers=pro,
                  json={"plantilla": "Comunicaciones comerciales", "firma_png_base64": FIRMA, "cita_id": c1})
    assert r.status_code == 400 and "no va de una cita concreta" in r.json()["detalle"]
    # Retirada, la cita vuelve a pedirla y se puede firmar otra.
    cid = _firmar(http, pro, 1, cita_id=c1).json()["id"]
    assert http.post(f"/api/consentimientos/{cid}/retirar", headers=adm, json={"motivo": "Lo pide el dueño"}
                     ).status_code == 201
    falta = {c["id"]: c["falta_consentimiento"] for c in http.get("/api/clientes/1", headers=pro).json()["citas"]}
    assert falta[c1] == "Cirugía y anestesia"
    assert _firmar(http, pro, 1, cita_id=c1).status_code == 201
    # Una cita anulada ya no se autoriza.
    agenda.anular_cita(conn, c_otro)
    r = _firmar(http, pro, 2, cita_id=c_otro)
    assert r.status_code == 400 and "antes de la intervención" in r.json()["detalle"]


def test_autorizacion_de_una_cita_ya_hecha_solo_con_hora_anterior(vet):
    conn, _, ids, _ = vet
    luna = _animal(conn, 1)
    c = _cirugia(conn, ids, 1, luna)
    conn.execute("UPDATE cita SET estado = 'hecha' WHERE id = ?", (c,))
    nombres = perfiles.cargar("veterinaria").consentimientos
    with pytest.raises(DatoNoValido, match="antes de la intervención"):
        consentimientos.firmar(conn, 1, "Cirugía y anestesia", FIRMA, ids["Profesional Uno"], nombres,
                               explicacion=EXPL, momento=datetime(2027, 1, 12, 10, 5), cita_id=c)
    # Recogida antes de empezar (por ejemplo, pasada desde papel en la demo): vale.
    consentimientos.firmar(conn, 1, "Cirugía y anestesia", FIRMA, ids["Profesional Uno"], nombres,
                           explicacion=EXPL, momento=datetime(2027, 1, 12, 9, 40), cita_id=c)


def test_hoy_avisa_de_la_cirugia_sin_autorizar(vet):
    conn, http, ids, entrar = vet
    rec = entrar("Recepción Demo")
    luna = _animal(conn, 1)
    c = _cirugia(conn, ids, 1, luna, f"{DIA}T17:00")
    hoy = http.get(f"/api/hoy?dia={DIA}", headers=rec).json()
    faltan = [x for x in hoy["consentimientos_que_faltan"] if x["id"] == c]
    assert faltan and faltan[0]["falta_consentimiento"] == "Cirugía y anestesia" and faltan[0]["animal"] == "Luna"


def test_demo_completa_de_veterinaria_con_cirugias_autorizadas():
    conn = db.abrir(":memory:")
    demo.crear_demo_completa(conn, "veterinaria", ahora=datetime(2027, 1, 11, 11, 0))
    cir = conn.execute("SELECT ci.id, ci.inicio, ci.estado, ci.sala_id, ci.animal_id FROM cita ci JOIN servicio se"
                       " ON se.id = ci.servicio_id WHERE se.quirofano = 1 AND ci.estado != 'anulada'").fetchall()
    quiro = _id(conn, "sala", "Quirófano")
    assert cir and all(c["sala_id"] == quiro and c["animal_id"] for c in cir)
    firmadas = {f["cita_id"] for f in conn.execute("SELECT cita_id FROM consentimiento WHERE cita_id IS NOT NULL")}
    pasadas = [c["id"] for c in cir if c["inicio"] < "2027-01-11T11:00"]
    futuras = [c["id"] for c in cir if c["inicio"] > "2027-01-11T11:00"]
    assert set(pasadas) <= firmadas  # lo ya operado, autorizado antes
    assert futuras and futuras[0] not in firmadas  # la próxima cirugía, pendiente de firmar
    assert all(consentimientos.verificar(conn, f["id"]) for f in conn.execute(
        "SELECT id FROM consentimiento WHERE cita_id IS NOT NULL"))
    conn.close()


# --- Caja con pienso y antiparasitarios (VE4) --------------------------------------------------------------------

def test_venta_de_pienso_y_antiparasitario_con_iva_general_y_stock(vet):
    conn, http, ids, entrar = vet
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 1, Ciudad Demo")
    pienso = _id(conn, "producto", "Pienso perro adulto 12 kg")
    pipeta = _id(conn, "producto", "Pipeta antiparasitaria perro mediano (3 uds.)")
    consulta = _id(conn, "servicio", "Consulta")
    conn.execute("UPDATE producto SET stock = 6 WHERE id = ?", (pienso,))
    luna = _animal(conn, 1)
    cita = agenda.crear_cita(conn, 1, ids["Profesional Uno"], consulta, f"{DIA}T18:00",
                             sala_id=_id(conn, "sala", "Consulta 1"), animal_id=luna)
    precios = {f["id"]: f["precio_cent"] for f in conn.execute("SELECT id, precio_cent FROM producto")}
    pc = conn.execute("SELECT precio_cent FROM servicio WHERE id = ?", (consulta,)).fetchone()["precio_cent"]
    total = pc + 2 * precios[pienso] + precios[pipeta]
    t = caja.cobrar(conn, f"{DIA}T18:30", ids["Recepción Demo"],
                    [caja.Linea("servicio", consulta, cita_id=cita), caja.Linea("producto", pienso, cantidad=2),
                     caja.Linea("producto", pipeta)], [caja.Pago("tarjeta", total)], cliente_id=1)
    assert conn.execute("SELECT stock FROM producto WHERE id = ?", (pienso,)).fetchone()["stock"] == 4
    f = facturacion.emitir(conn, t, ids["Recepción Demo"])
    fac = conn.execute("SELECT * FROM factura WHERE id = ?", (f,)).fetchone()
    base, cuota = facturacion.base_y_cuota(total, 2100)
    assert (fac["tipo_iva_bp"], fac["exento_cent"], fac["base_cent"], fac["cuota_cent"]) == (2100, 0, base, cuota)
    assert conn.execute("SELECT COUNT(*) FROM linea_factura WHERE factura_id = ? AND exento_iva = 0",
                        (f,)).fetchone()[0] == 3
    # Con 4 sacos el pienso llega al mínimo: sale en «Hoy» para pedir.
    rec = entrar("Recepción Demo")
    bajo = http.get(f"/api/hoy?dia={DIA}", headers=rec).json()["stock_bajo"]
    assert any(x["id"] == pienso and x["stock"] == 4 for x in bajo)
