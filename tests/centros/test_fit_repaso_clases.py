"""Repaso de las clases de Fit (24/12/2026): reservas, lista de espera, días de cierre y bonos. Cada prueba fallaba
antes del arreglo. Todo inventado."""

from __future__ import annotations

from datetime import date, datetime

import pytest
from centros import app as app_mod
from centros import bonos, clases, db, demo, gestion
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

LUNES = date(2027, 1, 11)
SIGUIENTE = date(2027, 1, 18)
OCHO = datetime(2027, 1, 11, 8, 0)


class Fit:
    """Un estudio con una clase de una plaza los lunes a las 18:00, en una sala y con un monitor libres a esa hora."""

    def __init__(self, conn):
        self.conn = conn
        self.ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
        self.admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]
        self.salas = [f["id"] for f in conn.execute("SELECT id FROM sala ORDER BY id")]
        self.tipos = {t["nombre"]: t["id"] for t in clases.tipos(conn)}
        self.monitor, self.otro = self.ids["Profesional Uno"], self.ids["Profesional Dos"]
        self.linea = self.poner("Pilates máquina", 0, self.monitor)
        self.a, self.b, self.c = (crear_cliente(conn, f"Socio{i}", "Inventado") for i in range(3))

    def poner(self, tipo, sala, monitor, hora="18:00", momento=OCHO, plazas=1):
        return clases.crear_horario(self.conn, self.tipos[tipo], 0, hora, self.salas[sala], monitor, momento.date(),
                                    plazas=plazas, momento=momento)

    def clase(self, linea, dia=LUNES):
        clases.semana(self.conn, dia, OCHO)
        f = self.conn.execute("SELECT id FROM clase WHERE horario_id = ? AND substr(inicio, 1, 10) = ?",
                              (linea, dia.isoformat())).fetchone()
        return f["id"] if f else None

    def reserva(self, clase, cliente):
        return self.conn.execute("SELECT * FROM reserva_clase WHERE clase_id = ? AND cliente_id = ? ORDER BY id DESC",
                                 (clase, cliente)).fetchone()

    def bono(self, cliente):
        suelta = self.conn.execute("SELECT id FROM servicio WHERE solo_caja = 1").fetchone()["id"]
        return bonos.crear_bono(self.conn, cliente, suelta, 10, 8000, "2027-01-04T10:00")

    def usadas(self, bono):
        return self.conn.execute("SELECT sesiones_usadas FROM bono WHERE id = ?", (bono,)).fetchone()[0]


@pytest.fixture
def fit():
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, "fit", hoy=LUNES)
    yield Fit(conn)
    conn.close()


# --- Lista de espera ---------------------------------------------------------------------------------------------


def test_la_lista_no_sube_a_quien_ya_tiene_otra_clase_a_esa_hora(fit):
    """Quien espera en una clase puede coger plaza en otra a la misma hora; al liberarse la primera, sube el
    siguiente que sí puede ir, y no quien se quedaría con dos plazas a la vez."""
    yoga = fit.clase(fit.poner("Yoga", 1, fit.otro))
    pilates = fit.clase(fit.linea)
    for x in (fit.a, fit.b, fit.c):
        clases.reservar(fit.conn, pilates, x, OCHO)
    clases.reservar(fit.conn, yoga, fit.b, OCHO)
    r = clases.anular_reserva(fit.conn, fit.reserva(pilates, fit.a)["id"], OCHO)
    assert [x["cliente_id"] for x in r["subidos"]] == [fit.c]
    assert fit.reserva(pilates, fit.b)["estado"] == "espera"  # conserva su sitio
    # Si deja la otra clase y se libera la plaza, le toca.
    clases.anular_reserva(fit.conn, fit.reserva(yoga, fit.b)["id"], OCHO)
    r = clases.anular_reserva(fit.conn, fit.reserva(pilates, fit.c)["id"], OCHO)
    assert [x["cliente_id"] for x in r["subidos"]] == [fit.b]


def test_en_la_puerta_se_da_la_plaza_libre_a_quien_estaba_en_la_lista(fit):
    cid = fit.clase(fit.linea)
    clases.reservar(fit.conn, cid, fit.a, OCHO)
    clases.reservar(fit.conn, cid, fit.b, OCHO)
    clases.anular_reserva(fit.conn, fit.reserva(cid, fit.a)["id"], datetime(2027, 1, 11, 17, 50))
    empezada = datetime(2027, 1, 11, 18, 5)
    with pytest.raises(DatoNoValido, match="ya ha empezado"):
        clases.reservar(fit.conn, cid, fit.b, empezada, origen="socio")
    assert clases.reservar(fit.conn, cid, fit.b, empezada)["estado"] == "reservada"
    clases.marcar_asistencia(fit.conn, fit.reserva(cid, fit.b)["id"], "vino", fit.admin, "admin", empezada)


def test_al_dejar_la_otra_clase_coge_el_sitio_que_estaba_libre(fit):
    """b espera en Pilates con plaza en Yoga. Se libera Pilates y no puede subir; al quitarse de Yoga (o anularse esa
    clase), sube sola y sale para avisarla."""
    yoga, pilates = fit.clase(fit.poner("Yoga", 1, fit.otro)), fit.clase(fit.linea)
    for deja in ("reserva", "clase"):
        for x in (fit.a, fit.b):
            clases.reservar(fit.conn, pilates, x, OCHO)
        clases.reservar(fit.conn, yoga, fit.b, OCHO)
        assert clases.anular_reserva(fit.conn, fit.reserva(pilates, fit.a)["id"], OCHO)["subidos"] == []
        if deja == "reserva":
            clases.anular_reserva(fit.conn, fit.reserva(yoga, fit.b)["id"], OCHO)
        else:
            clases.anular_clase(fit.conn, yoga, "Avería", fit.admin, OCHO)
        assert fit.reserva(pilates, fit.b)["estado"] == "reservada"
        assert pilates in [x["clase_id"] for x in clases.subidas_sin_avisar(fit.conn, OCHO, "Centro")]
        clases.anular_reserva(fit.conn, fit.reserva(pilates, fit.b)["id"], OCHO)


# --- Lo que ya se pasó en la lista --------------------------------------------------------------------------------


def test_anular_a_quien_ya_se_marco_devuelve_su_sesion_del_bono(fit):
    """La lista se pasa desde 15 minutos antes: en ese rato, anular la reserva o la clase no puede fallar ni
    quedarse con la sesión del bono."""
    cid, bono = fit.clase(fit.linea), fit.bono(fit.a)
    antes = datetime(2027, 1, 11, 17, 50)
    clases.reservar(fit.conn, cid, fit.a, OCHO)
    rid = fit.reserva(cid, fit.a)["id"]
    clases.marcar_asistencia(fit.conn, rid, "vino", fit.admin, "admin", antes)
    assert fit.usadas(bono) == 1
    clases.anular_reserva(fit.conn, rid, antes)
    assert fit.usadas(bono) == 0
    assert (fit.reserva(cid, fit.a)["estado"], fit.reserva(cid, fit.a)["asistencia"]) == ("anulada", None)

    clases.reservar(fit.conn, cid, fit.a, antes)
    clases.marcar_asistencia(fit.conn, fit.reserva(cid, fit.a)["id"], "vino", fit.admin, "admin", antes)
    assert clases.anular_clase(fit.conn, cid, "Avería", fit.admin, antes) == {"reservas_anuladas": 1}
    assert fit.usadas(bono) == 0


def test_el_socio_no_recupera_la_sesion_despues_de_que_le_pasen_lista(fit):
    """Lo encontró la revisión independiente del 24/12, en el arreglo de arriba."""
    cid, bono = fit.clase(fit.linea), fit.bono(fit.a)
    antes = datetime(2027, 1, 11, 17, 50)
    clases.reservar(fit.conn, cid, fit.a, OCHO)
    rid = fit.reserva(cid, fit.a)["id"]
    clases.marcar_asistencia(fit.conn, rid, "vino", fit.admin, "admin", antes)
    with pytest.raises(DatoNoValido, match="recepción"):
        clases.anular_reserva(fit.conn, rid, antes, por="socio", cliente_id=fit.a)
    assert fit.usadas(bono) == 1 and fit.reserva(cid, fit.a)["asistencia"] == "vino"


# --- Días de cierre y ausencias -----------------------------------------------------------------------------------


def test_un_festivo_no_tiene_clases_que_reservar(fit):
    gestion.anadir_festivo(fit.conn, "2027-01-18", None, "Fiesta local", fit.admin)
    assert fit.clase(fit.linea, SIGUIENTE) is None
    vista = clases.clases_para_socio(fit.conn, fit.a, OCHO)["clases"]
    assert vista and not [c for c in vista if c["inicio"].startswith("2027-01-18")]
    # Si se quita el festivo, las clases vuelven.
    gestion.quitar_festivo(fit.conn, [f["id"] for f in fit.conn.execute("SELECT id FROM festivo")])
    assert fit.clase(fit.linea, SIGUIENTE)


@pytest.mark.usefixtures("lunes_a_las_ocho")
def test_un_festivo_puesto_despues_avisa_de_las_clases_con_reservas(fit):
    cid, vacia = fit.clase(fit.linea, SIGUIENTE), fit.clase(fit.poner("Yoga", 1, fit.otro), SIGUIENTE)
    clases.reservar(fit.conn, cid, fit.a, OCHO)
    r = gestion.anadir_festivo(fit.conn, "2027-01-18", None, "Fiesta local", fit.admin)
    mias = [c for c in r["clases_afectadas"] if c["id"] == cid]
    assert [(c["tipo"], c["inicio"], c["reservas"]) for c in mias] == [("Pilates máquina", "2027-01-18T18:00", 1)]
    # Nadie más entra; la que tiene gente se sigue viendo para anularla y avisar, y las vacías, no.
    with pytest.raises(DatoNoValido, match="cerrado"):
        clases.reservar(fit.conn, cid, fit.b, OCHO)
    del_18 = [c for c in clases.semana(fit.conn, SIGUIENTE, OCHO)["clases"] if c["inicio"][:10] == "2027-01-18"]
    assert cid in [c["id"] for c in del_18] and vacia not in [c["id"] for c in del_18]
    assert all(c["reservadas"] or c["espera"] for c in del_18)
    assert {c["cierre"] for c in del_18} == {"Fiesta local"}
    # El socio con plaza la sigue viendo; los demás, no.
    assert cid in [c["id"] for c in clases.clases_para_socio(fit.conn, fit.a, OCHO)["clases"]]
    assert cid not in [c["id"] for c in clases.clases_para_socio(fit.conn, fit.b, OCHO)["clases"]]
    clases.anular_clase(fit.conn, cid, "Fiesta local", fit.admin, OCHO)
    assert len(clases.anuladas_por_avisar(fit.conn, cid, "Centro")) == 1


def test_en_un_dia_cerrado_nadie_sube_de_la_lista(fit):
    cid = fit.clase(fit.linea, SIGUIENTE)
    for x in (fit.a, fit.b):
        clases.reservar(fit.conn, cid, x, OCHO)
    gestion.anadir_festivo(fit.conn, "2027-01-18", None, "Fiesta local", fit.admin)
    assert clases.anular_reserva(fit.conn, fit.reserva(cid, fit.a)["id"], OCHO)["subidos"] == []
    assert clases.libres_con_espera(fit.conn, datetime(2027, 1, 18, 9, 0)) == []  # ni «Hoy» pide llamar a nadie


@pytest.mark.usefixtures("lunes_a_las_ocho")
def test_al_quitar_el_festivo_la_plaza_libre_es_del_primero_de_la_lista(fit):
    cid = fit.clase(fit.linea, SIGUIENTE)
    for x in (fit.a, fit.b):
        clases.reservar(fit.conn, cid, x, OCHO)
    gestion.anadir_festivo(fit.conn, "2027-01-18", None, "Puesto por error", fit.admin)
    clases.anular_reserva(fit.conn, fit.reserva(cid, fit.a)["id"], OCHO)
    gestion.quitar_festivo(fit.conn, [f["id"] for f in fit.conn.execute("SELECT id FROM festivo")])
    assert fit.reserva(cid, fit.b)["estado"] == "reservada"


def test_en_un_dia_cerrado_ni_se_avisa_de_plazas_ni_se_ve_lo_vacio(fit):
    """Sube de la lista y después se cierra el día: no se le escribe que ya tiene plaza, y el móvil dice que cierra."""
    cid = fit.clase(fit.linea, SIGUIENTE)
    for x in (fit.a, fit.b):
        clases.reservar(fit.conn, cid, x, OCHO)
    clases.anular_reserva(fit.conn, fit.reserva(cid, fit.a)["id"], OCHO)
    assert cid in [x["clase_id"] for x in clases.subidas_sin_avisar(fit.conn, OCHO, "Centro")]
    gestion.anadir_festivo(fit.conn, "2027-01-18", None, "Fiesta local", fit.admin)
    assert cid not in [x["clase_id"] for x in clases.subidas_sin_avisar(fit.conn, OCHO, "Centro")]
    movil = {c["id"]: c for c in clases.clases_para_socio(fit.conn, fit.b, OCHO)["clases"]}
    assert movil[cid]["cierre"] == "Fiesta local"
    clases.anular_reserva(fit.conn, fit.reserva(cid, fit.b)["id"], OCHO)
    assert cid not in [c["id"] for c in clases.semana(fit.conn, SIGUIENTE, OCHO)["clases"]]


@pytest.mark.usefixtures("lunes_a_las_ocho")
def test_las_vacaciones_del_monitor_avisan_de_sus_clases(fit):
    """No se quitan solas: puede darlas otro. Pero hay que saberlo, también las que aún no se han abierto."""
    r = gestion.anadir_festivo(fit.conn, "2027-03-01", "2027-03-07", "Vacaciones", fit.admin, fit.monitor)
    assert ("Pilates máquina", "2027-03-01T18:00") in [(c["tipo"], c["inicio"]) for c in r["clases_afectadas"]]
    assert {c["monitor"] for c in r["clases_afectadas"]} == {"Profesional Uno"}


def test_no_se_da_de_baja_a_un_monitor_ni_una_sala_con_clases(fit):
    fit.conn.execute("UPDATE cita SET estado = 'anulada' WHERE estado = 'pendiente'")
    with pytest.raises(DatoNoValido, match="horario de clases"):
        gestion.activar_persona(fit.conn, fit.monitor, False, fit.admin)
    with pytest.raises(DatoNoValido, match="horario de clases"):
        gestion.cambiar_sala(fit.conn, fit.salas[0], activa=False)
    for h in clases.horario(fit.conn):
        clases.quitar_horario(fit.conn, h["id"], fit.admin, OCHO)
    gestion.activar_persona(fit.conn, fit.monitor, False, fit.admin)
    gestion.cambiar_sala(fit.conn, fit.salas[0], activa=False)


# --- Horario ------------------------------------------------------------------------------------------------------


def test_una_clase_puesta_por_la_tarde_no_crea_la_de_esa_manana(fit):
    tarde = datetime(2027, 1, 11, 19, 0)
    linea = fit.poner("Yoga", 1, fit.otro, hora="07:00", momento=tarde)
    assert fit.clase(linea) is None
    assert fit.clase(linea, SIGUIENTE)


def test_cambiar_el_monitor_no_toca_la_clase_de_hoy_que_ya_paso(fit):
    """Aunque nadie hubiera abierto «Clases» ese día."""
    linea = fit.poner("Yoga", 1, fit.monitor, hora="07:30", momento=datetime(2027, 1, 4, 9, 0))
    clases.cambiar_horario(fit.conn, linea, {"persona_id": fit.otro}, datetime(2027, 1, 11, 12, 0))
    cid = fit.clase(linea)
    assert fit.conn.execute("SELECT persona_id FROM clase WHERE id = ?", (cid,)).fetchone()[0] == fit.monitor


# --- Acceso del socio ---------------------------------------------------------------------------------------------


def test_un_pin_nuevo_cierra_las_sesiones_abiertas_con_el_anterior(fit, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: "2027-01-11T08:00")
    web = TestClient(app_mod.crear_app(fit.conn))
    pin = next(p["pin"] for p in demo.EQUIPO_DEMO if p["nombre"] == "Recepción Demo")
    rec = {"Authorization": "Bearer " + web.post("/api/sesion", json={
        "persona_id": fit.ids["Recepción Demo"], "pin": pin}).json()["token"]}
    acceso = web.post(f"/api/clientes/{fit.a}/acceso-socio", headers=rec).json()
    movil = {"Authorization": "Bearer " + web.post("/api/socio/sesion", json={
        "codigo": acceso["codigo"], "pin": acceso["pin"]}).json()["token"]}
    assert web.get("/api/socio/clases", headers=movil).status_code == 200
    web.post(f"/api/clientes/{fit.a}/acceso-socio", headers=rec)
    assert web.get("/api/socio/clases", headers=movil).status_code == 401
