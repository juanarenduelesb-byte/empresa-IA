"""Fit III (F3, FT4): recibos devueltos, tarifas especiales, bonos de clases y entrenamientos personales en la agenda
del entrenador. Todo inventado: los IBAN son de una entidad que no existe (9999) y nada se manda a ningún banco."""

import sqlite3
from datetime import date, datetime

import pytest
from centros import agenda, caja, clases, cuotas, db, demo, facturacion
from centros import app as app_mod
from centros.clientes import crear_cliente
from centros.errores import CajaCerrada, DatoNoValido, Solape
from fastapi.testclient import TestClient

HOY = date(2027, 1, 11)  # lunes
AHORA = datetime(2027, 1, 11, 9, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


@pytest.fixture
def fit():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "fit", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 1")
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    yield conn, ids
    conn.close()


def _servicio(conn, nombre):
    return conn.execute("SELECT id FROM servicio WHERE nombre = ?", (nombre,)).fetchone()["id"]


def _tipo(conn, nombre):
    return next(t["id"] for t in clases.tipos(conn) if t["nombre"] == nombre)


def _salas(conn):
    return [f["id"] for f in conn.execute("SELECT id FROM sala ORDER BY id")]


def _iban(n: int) -> str:
    return cuotas.iban_con_control("ES", f"99990001{n:012d}")


# --- Entrenamientos personales en la agenda del entrenador -------------------------------------------------------


def test_un_entrenamiento_no_cae_en_la_clase_del_monitor_ni_en_su_sala(fit):
    conn, ids = fit
    uno, dos = ids["Profesional Uno"], ids["Profesional Dos"]
    sala1, _ = _salas(conn)
    pt = _servicio(conn, "Entrenamiento personal")
    privado = _servicio(conn, "Pilates máquina privado")  # usa sala
    cl = crear_cliente(conn, "Socia", "Inventada")
    # Pilates suelo (50 min) los martes a las 18:00 en la Sala 1 con Profesional Uno.
    hid = clases.crear_horario(conn, _tipo(conn, "Pilates suelo"), 1, "18:00", sala1, uno, HOY, momento=AHORA)
    # La clase del martes aún no existe como fila (sale del horario al mirarla): la agenda la ve igual.
    assert not conn.execute("SELECT 1 FROM clase").fetchone()
    with pytest.raises(Solape, match="Profesional Uno da la clase de Pilates suelo de 18:00 a 18:50"):
        agenda.crear_cita(conn, cl, uno, pt, "2027-01-12T17:30", forzar_horario=True)
    with pytest.raises(Solape, match="tiene la clase de Pilates suelo"):
        agenda.crear_cita(conn, cl, dos, privado, "2027-01-12T18:15", sala_id=sala1, forzar_horario=True)
    # Ya creada la clase, igual; justo al acabar, sí; y otro día, también.
    clases.semana(conn, HOY, AHORA)
    with pytest.raises(Solape, match="da la clase"):
        agenda.crear_cita(conn, cl, uno, pt, "2027-01-12T18:45", forzar_horario=True)
    agenda.crear_cita(conn, cl, uno, pt, "2027-01-12T18:50", forzar_horario=True)
    agenda.crear_cita(conn, cl, uno, pt, "2027-01-13T18:00", forzar_horario=True)
    # Mover una cita encima de la clase tampoco.
    otra = agenda.crear_cita(conn, cl, dos, pt, "2027-01-12T16:00", forzar_horario=True)
    with pytest.raises(Solape, match="tiene la clase"):
        agenda.mover_cita(conn, otra, "2027-01-12T18:00", persona_id=dos, sala_id=sala1)
    # Anulada la clase, la hora queda libre.
    k = conn.execute("SELECT id FROM clase WHERE horario_id = ? AND inicio = '2027-01-12T18:00'", (hid,)).fetchone()
    clases.anular_clase(conn, k["id"], "Monitora de formación", ids["Admin Demo"], AHORA)
    agenda.crear_cita(conn, crear_cliente(conn, "Otro", "Inventado"), dos, privado, "2027-01-12T18:00",
                      sala_id=sala1, forzar_horario=True)


def test_el_buscador_de_huecos_salta_las_clases(fit):
    conn, ids = fit
    uno = ids["Profesional Uno"]
    sala1, sala2 = _salas(conn)
    pt = _servicio(conn, "Entrenamiento personal")
    clases.crear_horario(conn, _tipo(conn, "Pilates suelo"), 1, "10:00", sala1, uno, HOY, momento=AHORA)
    h = agenda.primer_hueco(conn, pt, "2027-01-12T09:30", persona_id=uno, dias=1)
    assert h is not None and not (h.inicio < "2027-01-12T10:50" and "2027-01-12T10:00" < h.fin)
    assert clases.ocupa(conn, h.inicio, h.fin, persona_id=uno) is None


def test_la_clase_suelta_no_se_da_como_cita(fit):
    conn, ids = fit
    suelta = _servicio(conn, "Clase suelta")
    assert conn.execute("SELECT solo_caja FROM servicio WHERE id = ?", (suelta,)).fetchone()[0] == 1
    cl = crear_cliente(conn, "Socia", "Inventada")
    with pytest.raises(DatoNoValido, match="se cobra en la caja"):
        agenda.crear_cita(conn, cl, ids["Profesional Uno"], suelta, "2027-01-12T12:00", forzar_horario=True)
    with pytest.raises(DatoNoValido, match="se cobra en la caja"):
        agenda.primer_hueco(conn, suelta, "2027-01-12T09:00")


def test_poner_una_clase_encima_de_un_entrenamiento_avisa(fit):
    conn, ids = fit
    uno = ids["Profesional Uno"]
    cl = crear_cliente(conn, "Socia", "Inventada")
    agenda.crear_cita(conn, cl, uno, _servicio(conn, "Entrenamiento personal"), "2027-01-20T18:30",
                      forzar_horario=True)  # miércoles de la semana que viene
    hid = clases.crear_horario(conn, _tipo(conn, "Yoga"), 2, "18:00", _salas(conn)[1], uno, HOY, momento=AHORA)
    pisa = clases.citas_que_pisa(conn, hid, HOY)
    assert [c["inicio"] for c in pisa] == ["2027-01-20T18:30"]
    assert "Profesional Uno tiene «Entrenamiento personal» con Socia Inventada" in pisa[0]["texto"]
    otro = clases.crear_horario(conn, _tipo(conn, "Yoga"), 3, "18:00", _salas(conn)[1], uno, HOY, momento=AHORA)
    assert clases.citas_que_pisa(conn, otro, HOY) == []


# --- Bonos de clases ---------------------------------------------------------------------------------------------


def _clase_de_hoy(conn, ids, hora="10:00"):
    clases.crear_horario(conn, _tipo(conn, "Yoga"), 0, hora, _salas(conn)[0], ids["Profesional Uno"], HOY,
                         momento=AHORA)
    clases.semana(conn, HOY, AHORA)
    return conn.execute("SELECT id FROM clase WHERE inicio = ?", (f"2027-01-11T{hora}",)).fetchone()["id"]


def _vender_bono(conn, ids, cliente, sesiones=2, precio=1800):
    caja.cobrar(conn, "2027-01-11T08:30", ids["Recepción Demo"],
                [caja.Linea("bono", _servicio(conn, "Clase suelta"), sesiones=sesiones, precio_unit_cent=precio)],
                [caja.Pago("tarjeta", precio)], cliente_id=cliente)


def test_el_bono_de_clases_se_gasta_al_pasar_lista_y_vuelve_si_se_quita(fit):
    conn, ids = fit
    uno = ids["Profesional Uno"]
    clase = _clase_de_hoy(conn, ids)
    con_bono, sin_nada = crear_cliente(conn, "Bono", "Inventado"), crear_cliente(conn, "Suelta", "Inventada")
    _vender_bono(conn, ids, con_bono)
    r1 = clases.reservar(conn, clase, con_bono, AHORA)["id"]
    r2 = clases.reservar(conn, clase, sin_nada, AHORA)["id"]
    d = {r["cliente_id"]: r for r in clases.detalle(conn, clase, AHORA)["reservas"]}
    assert (d[con_bono]["pago"], d[con_bono]["quedan"], d[con_bono]["gasto_bono"]) == ("bono", 2, False)
    assert d[sin_nada]["pago"] == "sin"
    momento = datetime(2027, 1, 11, 10, 5)
    clases.marcar_asistencia(conn, r1, "vino", uno, "profesional", momento)
    clases.marcar_asistencia(conn, r2, "vino", uno, "profesional", momento)
    bono = conn.execute("SELECT id, sesiones_usadas FROM bono WHERE cliente_id = ?", (con_bono,)).fetchone()
    assert bono["sesiones_usadas"] == 1
    d = {r["cliente_id"]: r for r in clases.detalle(conn, clase, momento)["reservas"]}
    assert (d[con_bono]["gasto_bono"], d[con_bono]["quedan"]) == (True, 1)
    # Marcarlo otra vez no gasta otra; «No vino» la devuelve; quitar la marca, también.
    clases.marcar_asistencia(conn, r1, "vino", uno, "profesional", momento)
    assert conn.execute("SELECT sesiones_usadas FROM bono WHERE id = ?", (bono["id"],)).fetchone()[0] == 1
    clases.marcar_asistencia(conn, r1, "no_vino", uno, "profesional", momento)
    assert conn.execute("SELECT sesiones_usadas FROM bono WHERE id = ?", (bono["id"],)).fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM bono_uso WHERE bono_id = ?", (bono["id"],)).fetchone()[0] == 0
    clases.marcar_asistencia(conn, r1, "vino", uno, "profesional", momento)
    clases.marcar_asistencia(conn, r1, None, uno, "profesional", momento)
    assert conn.execute("SELECT sesiones_usadas FROM bono WHERE id = ?", (bono["id"],)).fetchone()[0] == 0


def test_con_cuota_no_se_gasta_el_bono(fit):
    conn, ids = fit
    admin = ids["Admin Demo"]
    clase = _clase_de_hoy(conn, ids)
    cl = crear_cliente(conn, "Cuota", "Inventada")
    _vender_bono(conn, ids, cl)
    t = cuotas.crear_tarifa(conn, "Ilimitada", 4900)
    cuotas.crear_mandato(conn, cl, "Cuota Inventada", _iban(1), "2027-01-02", admin, HOY)
    cuotas.alta_cuota(conn, cl, t, "2027-01-01", admin, HOY)
    r = clases.reservar(conn, clase, cl, AHORA)["id"]
    assert clases.pago_de(conn, cl, "2027-01-11")["pago"] == "cuota"
    clases.marcar_asistencia(conn, r, "vino", ids["Profesional Uno"], "profesional", datetime(2027, 1, 11, 10, 5))
    assert conn.execute("SELECT sesiones_usadas FROM bono WHERE cliente_id = ?", (cl,)).fetchone()[0] == 0


# --- Tarifa especial ---------------------------------------------------------------------------------------------


def test_tarifa_especial_con_motivo(fit):
    conn, ids = fit
    admin = ids["Admin Demo"]
    t = cuotas.crear_tarifa(conn, "Ilimitada", 4900)
    cl = crear_cliente(conn, "Familiar", "Inventado")
    cuotas.crear_mandato(conn, cl, "Familiar Inventado", _iban(2), "2027-01-02", admin, HOY)
    with pytest.raises(DatoNoValido, match="por qué tiene un precio especial"):
        cuotas.alta_cuota(conn, cl, t, "2027-01-01", admin, HOY, importe_cent=3900)
    cuotas.alta_cuota(conn, cl, t, "2027-01-01", admin, HOY, importe_cent=3900, motivo_especial="Familiar de socio")
    c = cuotas.de_cliente(conn, cl)["cuota"]
    assert (c["importe_cent"], c["importe_tarifa_cent"], c["motivo_especial"]) == (3900, 4900, "Familiar de socio")
    assert cuotas.generar_mes(conn, "2027-01", admin, HOY)["total_cent"] == 3900


# --- Recibos devueltos -------------------------------------------------------------------------------------------


@pytest.fixture
def remesado(fit):
    """Dos socios con su recibo de enero en una remesa que se carga el 15/01."""
    conn, ids = fit
    admin = ids["Admin Demo"]
    cuotas.guardar_acreedor(conn, cuotas.identificador_acreedor("B00000000"), _iban(999))
    t = cuotas.crear_tarifa(conn, "Ilimitada", 4900)
    socios = []
    for n in (1, 2):
        cl = crear_cliente(conn, f"Socio{n}", "Inventado", telefono=f"60000099{n}")
        cuotas.crear_mandato(conn, cl, f"Socio{n} Inventado", _iban(n), "2027-01-02", admin, HOY)
        cuotas.alta_cuota(conn, cl, t, "2027-01-01", admin, HOY)
        socios.append(cl)
    cuotas.generar_mes(conn, "2027-01", admin, HOY)
    cuotas.crear_remesa(conn, "2027-01-15", admin, AHORA)
    recibos = {f["cliente_id"]: f["id"] for f in conn.execute("SELECT id, cliente_id FROM recibo")}
    return conn, ids, socios, recibos


def test_recibo_devuelto_solo_tras_el_cargo_y_con_motivo(remesado):
    conn, ids, (s1, s2), recibos = remesado
    admin = ids["Admin Demo"]
    with pytest.raises(DatoNoValido, match="hasta entonces el banco no puede devolver"):
        cuotas.marcar_devuelto(conn, recibos[s1], "AM04", admin, datetime(2027, 1, 14, 10, 0))
    with pytest.raises(DatoNoValido, match="motivo"):
        cuotas.marcar_devuelto(conn, recibos[s1], "XX99", admin, datetime(2027, 1, 20, 10, 0))
    r = cuotas.marcar_devuelto(conn, recibos[s1], "AC04", admin, datetime(2027, 1, 20, 10, 0), nota="Cambió de banco")
    assert r == {"debe_cent": 4900, "revisar_mandato": True}
    with pytest.raises(DatoNoValido, match="ya está apuntado"):
        cuotas.marcar_devuelto(conn, recibos[s1], "AM04", admin, datetime(2027, 1, 20, 10, 0))
    assert cuotas.marcar_devuelto(conn, recibos[s2], "AM04", admin,
                                  datetime(2027, 1, 20, 10, 0))["revisar_mandato"] is False
    # La base no deja un recibo devuelto sin motivo ni cobrar en recepción uno que no está devuelto.
    with pytest.raises(sqlite3.IntegrityError, match="motivo"):
        conn.execute("UPDATE recibo SET estado = 'remesado', motivo_devolucion = NULL WHERE id = ?", (recibos[s2],))
        conn.execute("UPDATE recibo SET estado = 'devuelto' WHERE id = ?", (recibos[s2],))
    # Un recibo pendiente (sin remesa) no se puede devolver.
    cl = crear_cliente(conn, "Pendiente", "Inventado")
    cuotas.crear_mandato(conn, cl, "Pendiente Inventado", _iban(3), "2027-01-02", admin, HOY)
    cuotas.alta_cuota(conn, cl, cuotas.tarifas(conn)[0]["id"], "2027-01-01", admin, HOY)
    cuotas.generar_mes(conn, "2027-01", admin, HOY)
    pendiente = conn.execute("SELECT id FROM recibo WHERE cliente_id = ?", (cl,)).fetchone()["id"]
    with pytest.raises(DatoNoValido, match="ha ido al banco"):
        cuotas.marcar_devuelto(conn, pendiente, "AM04", admin, datetime(2027, 1, 20, 10, 0))
    with pytest.raises(sqlite3.IntegrityError, match="Solo se cobra"):
        conn.execute("UPDATE recibo SET deuda_cobrada_en = '2027-01-20' WHERE id = ?", (pendiente,))


def test_la_deuda_sale_en_la_ficha_en_hoy_y_en_el_pase_de_lista(remesado):
    conn, ids, (s1, _), recibos = remesado
    cuotas.marcar_devuelto(conn, recibos[s1], "AM04", ids["Admin Demo"], datetime(2027, 1, 20, 10, 0))
    f = cuotas.de_cliente(conn, s1)
    assert f["debe_cent"] == 4900
    assert f["recibos"][0]["estado"] == "devuelto" and f["recibos"][0]["motivo_texto"] == "Sin saldo suficiente"
    d = cuotas.deudas(conn, "Estudio Inventado")
    assert [(x["cliente_id"], x["debe_cent"]) for x in d] == [(s1, 4900)]
    assert "el banco nos ha devuelto el recibo de la cuota de enero de 2027 (49,00 €)" in d[0]["whatsapp"]
    assert clases.pago_de(conn, s1, "2027-01-21") == {"pago": "cuota", "quedan": None, "debe_cent": 4900}


def test_cobrar_la_deuda_entra_en_la_caja_del_dia(remesado):
    conn, ids, (s1, s2), recibos = remesado
    admin, recep = ids["Admin Demo"], ids["Recepción Demo"]
    for s in (s1, s2):
        cuotas.marcar_devuelto(conn, recibos[s], "AM04", admin, datetime(2027, 1, 20, 10, 0))
    with pytest.raises(DatoNoValido, match="efectivo, tarjeta"):
        cuotas.cobrar_deuda(conn, recibos[s1], "cheque", recep, datetime(2027, 1, 21, 11, 0))
    assert cuotas.cobrar_deuda(conn, recibos[s1], "efectivo", recep, datetime(2027, 1, 21, 11, 0)) == {"debe_cent": 0}
    with pytest.raises(DatoNoValido, match="ya está cobrado"):
        cuotas.cobrar_deuda(conn, recibos[s1], "efectivo", recep, datetime(2027, 1, 21, 11, 5))
    r = caja.resumen_dia(conn, "2027-01-21")
    assert r["por_forma"]["efectivo"] == 4900 and r["tickets"] == 0
    assert r["recibos_devueltos_cobrados"] == {"recibos": 1, "importe_cent": 4900}
    cierre = caja.cerrar_caja(conn, "2027-01-21", 4900, admin)
    assert cierre["efectivo_esperado_cent"] == 4900 and cierre["diferencia_cent"] == 0
    with pytest.raises(CajaCerrada):
        cuotas.cobrar_deuda(conn, recibos[s2], "tarjeta", recep, datetime(2027, 1, 21, 19, 0))
    # Ya cobrada no se deshace; la otra, sí (apuntada por error), y vuelve a «cargado».
    with pytest.raises(DatoNoValido, match="ya se cobró"):
        cuotas.deshacer_devolucion(conn, recibos[s1], admin)
    cuotas.deshacer_devolucion(conn, recibos[s2], admin)
    assert conn.execute("SELECT estado, motivo_devolucion FROM recibo WHERE id = ?",
                        (recibos[s2],)).fetchone()[:] == ("remesado", None)
    assert cuotas.deudas(conn, "Estudio Inventado") == []


# --- Por la API: permisos, Hoy, pase de lista y agenda --------------------------------------------------------------


@pytest.fixture
def http(monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-20T10:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fit", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 1")
    cliente = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}

    def entrar(nombre):
        r = cliente.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        return {"Authorization": "Bearer " + r.json()["token"]}

    yield conn, cliente, ids, entrar
    conn.close()


def test_api_devolucion_cobro_precio_especial_y_permisos(http):
    conn, cliente, ids, entrar = http
    admin, recep, monitor = entrar("Admin Demo"), entrar("Recepción Demo"), entrar("Profesional Uno")
    cuotas.guardar_acreedor(conn, cuotas.identificador_acreedor("B00000000"), _iban(999))
    t = cuotas.crear_tarifa(conn, "Ilimitada", 4900)
    cl = crear_cliente(conn, "Socia", "Inventada", telefono="600000991")
    cuotas.crear_mandato(conn, cl, "Socia Inventada", _iban(1), "2027-01-02", ids["Admin Demo"], HOY)
    # El precio especial solo lo pone dirección.
    alta = {"tarifa_id": t, "desde": "2027-02-01", "importe_cent": 3900, "motivo_especial": "Familiar de socia"}
    assert cliente.post(f"/api/clientes/{cl}/cuota", json=alta, headers=recep).status_code == 403
    assert cliente.post(f"/api/clientes/{cl}/cuota", json=alta, headers=admin).status_code == 201
    conn.execute("UPDATE cuota SET desde = '2027-01-01' WHERE cliente_id = ?", (cl,))
    cuotas.generar_mes(conn, "2027-01", ids["Admin Demo"], HOY)
    cuotas.crear_remesa(conn, "2027-01-15", ids["Admin Demo"], AHORA)
    rid = conn.execute("SELECT id FROM recibo WHERE cliente_id = ?", (cl,)).fetchone()["id"]
    # El monitor no apunta devoluciones ni cobra deudas.
    assert cliente.post(f"/api/recibos/{rid}/devuelto", json={"motivo": "AM04"}, headers=monitor).status_code == 403
    r = cliente.post(f"/api/recibos/{rid}/devuelto", json={"motivo": "AM04"}, headers=recep)
    assert r.status_code == 200 and r.json()["debe_cent"] == 3900
    hoy = cliente.get("/api/hoy", headers=recep).json()
    assert [x["cliente_id"] for x in hoy["recibos_devueltos"]] == [cl]
    assert cliente.get("/api/hoy", headers=monitor).json()["recibos_devueltos"] is None
    assert cliente.get("/api/cuotas?periodo=2027-01", headers=recep).json()["deudas"][0]["debe_cent"] == 3900
    # En el pase de lista: el monitor ve cómo paga, no lo que debe.
    clase = _clase_hoy_api(conn, ids)
    clases.reservar(conn, clase, cl, datetime(2027, 1, 20, 9, 0))
    de_monitor = cliente.get(f"/api/clases/{clase}", headers=monitor).json()["reservas"][0]
    de_recep = cliente.get(f"/api/clases/{clase}", headers=recep).json()["reservas"][0]
    assert de_monitor["pago"] == "cuota" and "debe_cent" not in de_monitor
    assert de_recep["debe_cent"] == 3900
    assert cliente.post(f"/api/recibos/{rid}/cobrar", json={"forma": "bizum"}, headers=monitor).status_code == 403
    assert cliente.post(f"/api/recibos/{rid}/cobrar", json={"forma": "bizum"}, headers=recep).json() == {"debe_cent": 0}
    assert cliente.get("/api/hoy", headers=recep).json()["recibos_devueltos"] == []


def _clase_hoy_api(conn, ids):
    clases.crear_horario(conn, _tipo(conn, "Yoga"), 2, "19:00", _salas(conn)[0], ids["Profesional Uno"], HOY,
                         momento=AHORA)
    clases.semana(conn, date(2027, 1, 18), datetime(2027, 1, 20, 9, 0))
    return conn.execute("SELECT id FROM clase WHERE inicio = '2027-01-20T19:00'").fetchone()["id"]


def test_api_agenda_con_las_clases_del_monitor(http):
    conn, cliente, ids, entrar = http
    _clase_hoy_api(conn, ids)
    ag = cliente.get("/api/agenda?dia=2027-01-20", headers=entrar("Recepción Demo")).json()
    assert [(k["tipo"], k["inicio"], k["persona_id"]) for k in ag["clases"]] == [
        ("Yoga", "2027-01-20T19:00", ids["Profesional Uno"])]
    cat = cliente.get("/api/catalogo", headers=entrar("Recepción Demo")).json()
    assert [s["nombre"] for s in cat["servicios"] if s["solo_caja"]] == ["Clase suelta"]


# --- Demo completa -----------------------------------------------------------------------------------------------


def test_demo_fit_completa(tmp_path):
    conn = db.abrir(":memory:")
    ahora = datetime(2027, 1, 13, 12, 0)
    demo.crear_demo_completa(conn, "fit", ahora=ahora, carpeta_archivos=tmp_path)
    # Entrenamientos personales en la agenda de los monitores, nunca encima de sus clases ni en su sala.
    pt = conn.execute("SELECT ci.inicio, ci.fin, ci.persona_id, ci.sala_id FROM cita ci JOIN servicio s"
                      " ON s.id = ci.servicio_id WHERE ci.estado != 'anulada' AND s.nombre LIKE 'Entrenamiento%'"
                      ).fetchall()
    assert len(pt) > 20
    for c in pt:
        assert not conn.execute(
            "SELECT 1 FROM clase WHERE anulada IS NULL AND inicio < ? AND ? < fin AND (persona_id = ? OR sala_id = ?)",
            (c["fin"], c["inicio"], c["persona_id"], c["sala_id"])).fetchone(), dict(c)
    # Clases llenas con lista de espera.
    assert conn.execute("SELECT COUNT(*) FROM reserva_clase WHERE estado = 'espera'").fetchone()[0] > 0
    # Recibos devueltos: dos sin cobrar (uno de cuenta cancelada) y uno ya pagado en recepción.
    deudas = cuotas.deudas(conn, "Demo")
    assert len(deudas) == 2 and any(d["revisar_mandato"] for d in deudas)
    assert conn.execute("SELECT COUNT(*) FROM recibo WHERE estado = 'devuelto' AND deuda_cobrada_en IS NOT NULL"
                        ).fetchone()[0] == 1
    # Una tarifa especial; tres socios con bono de clases que se ha ido gastando; uno sin cuota ni bono.
    assert conn.execute("SELECT COUNT(*) FROM cuota WHERE motivo_especial IS NOT NULL").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM reserva_clase WHERE bono_uso_id IS NOT NULL").fetchone()[0] > 0
    pagos = {clases.pago_de(conn, r["cliente_id"], ahora.date().isoformat())["pago"] for r in conn.execute(
        "SELECT DISTINCT cliente_id FROM reserva_clase")}
    assert pagos == {"cuota", "bono", "sin"}
    assert conn.execute("SELECT COUNT(*) FROM bono b JOIN servicio s ON s.id = b.servicio_id WHERE s.solo_caja = 1"
                        ).fetchone()[0] == 3
