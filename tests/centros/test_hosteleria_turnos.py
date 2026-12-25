"""Hostelería, turnos y registro de jornada (25/12/2026; H2: HO18 a HO20). Todo inventado.

Lo que más importa: que cada límite sea el de su artículo, que nada de lo fichado se pueda cambiar sin que se vea y que
nadie pueda mirar ni corregir el registro de quien no le toca.
"""

import csv
import io
import random
import re
import sqlite3
import time
from datetime import datetime, timedelta

import pytest
from centros import perfiles, turnos
from centros.errores import Conflicto, DatoNoValido, NoEncontrado
from test_hosteleria import AHORA, bar, web  # noqa: F401 (los dos centros de prueba)

LUN = "2027-02-08"  # AHORA es el miércoles 10 a las 11:00
DIEGO, MARTA = 3, 4


def turno(conn, fecha, inicio, fin, persona=DIEGO, **mas):
    return turnos.poner_turno(conn, 2, AHORA, persona, fecha, inicio, fin, 1, **mas)


def avisos(conn, semana=LUN, clase=None):
    return [a["texto"] for a in turnos.cuadrante(conn, semana, True)["avisos"] if clase in (None, a["clase"])]


def ficha(conn, *pasos, persona=DIEGO):
    for tipo, momento in pasos:
        turnos.fichar(conn, persona, momento, tipo)


def jornadas(conn, persona=DIEGO, desde="2027-02-01", hasta="2027-02-28", ahora="2027-02-28T23:00:00"):
    return turnos.registro(conn, persona, desde, hasta, ahora)["jornadas"]


# ---------- cuadrante: ET, art. 34.3 y 34.4 ----------


def test_doce_horas_entre_jornadas(bar):  # noqa: F811
    turno(bar, "2027-02-08", "16:00", "00:00")
    n = turno(bar, "2027-02-09", "12:00", "16:00")
    assert avisos(bar, clase="descanso") == []
    turno(bar, "2027-02-09", "11:59", "16:00", turno_id=n)
    assert "descansa 11 h 59 min" in avisos(bar, clase="descanso")[0]


def test_el_descanso_cruza_de_una_semana_a_otra(bar):  # noqa: F811
    turno(bar, "2027-02-07", "18:00", "02:00")  # domingo
    turno(bar, "2027-02-08", "10:00", "14:00")  # lunes
    assert "descansa 8 h" in avisos(bar, clase="descanso")[0] and "descansa 8 h" in avisos(bar, "2027-02-01")[0]


def test_nueve_horas_al_dia_sumando_el_turno_partido(bar):  # noqa: F811
    turno(bar, "2027-02-08", "11:00", "16:00")
    n = turno(bar, "2027-02-08", "20:00", "00:00")
    assert avisos(bar, clase="dia") == []
    turno(bar, "2027-02-08", "20:00", "00:01", turno_id=n)
    assert "9 h 1 min en un día" in avisos(bar, clase="dia")[0]
    with pytest.raises(DatoNoValido, match="convenio"):
        turnos.poner_ajustes(bar, 600, 720, None)
    turnos.poner_ajustes(bar, 600, 720, "Convenio inventado, art. 12: diez horas en temporada")
    assert avisos(bar, clase="dia") == []
    with pytest.raises(DatoNoValido, match="doce horas"):
        turnos.poner_ajustes(bar, 540, 719, "El convenio dice menos")


def test_los_menores_ocho_horas_diga_lo_que_diga_el_convenio(bar):  # noqa: F811
    turnos.poner_ajustes(bar, 720, 720, "Convenio inventado")
    turnos.poner_ficha(bar, DIEGO, 1, 2400, True)
    turno(bar, "2027-02-08", "10:00", "14:00")
    n = turno(bar, "2027-02-08", "16:00", "20:00")
    assert avisos(bar, clase="dia") == []
    turno(bar, "2027-02-08", "16:00", "20:15", turno_id=n)
    assert "los menores, ocho horas" in avisos(bar, clase="dia")[0]


@pytest.mark.parametrize(("menor", "bien", "mal", "pausa"), [(False, "18:00", "18:01", "15"),
                                                             (True, "16:30", "16:31", "30")])
def test_pausa_en_la_jornada_seguida(bar, menor, bien, mal, pausa):  # noqa: F811
    turnos.poner_ficha(bar, DIEGO, 1, None, menor)
    n = turno(bar, "2027-02-08", "12:00", bien)
    assert avisos(bar, clase="pausa") == []
    turno(bar, "2027-02-08", "12:00", mal, turno_id=n)
    assert f"{pausa} minutos" in avisos(bar, clase="pausa")[0]


def test_dos_tramos_pegados_son_una_jornada_seguida(bar):  # noqa: F811
    turno(bar, "2027-02-08", "10:00", "14:00")
    n = turno(bar, "2027-02-08", "14:00", "17:00")
    assert len(avisos(bar, clase="pausa")) == 1
    turno(bar, "2027-02-08", "14:30", "17:30", turno_id=n)
    assert avisos(bar, clase="pausa") == []


def test_los_turnos_no_se_pisan_ni_pasada_la_medianoche(bar):  # noqa: F811
    n = turno(bar, "2027-02-08", "20:00", "02:00")
    for fecha, a, b in (("2027-02-09", "01:59", "05:00"), ("2027-02-08", "19:00", "20:01"),
                        ("2027-02-08", "21:00", "22:00")):
        with pytest.raises(Conflicto, match="se pisa"):
            turno(bar, fecha, a, b)
    turno(bar, "2027-02-08", "20:00", "02:00", persona=MARTA)
    turno(bar, "2027-02-08", "20:00", "03:00", turno_id=n)  # cambiarlo no choca consigo mismo
    for a, b in (("10:00", "10:00"), ("10:00", "09:00"), ("25:00", "09:00")):
        with pytest.raises(DatoNoValido):
            turno(bar, "2027-02-10", a, b)


def test_copiar_la_semana_no_pisa_lo_que_ya_hay(bar):  # noqa: F811
    turno(bar, "2027-02-01", "10:00", "14:00")
    turno(bar, "2027-02-02", "10:00", "14:00")
    turno(bar, "2027-02-02", "18:00", "20:00", persona=MARTA)
    turno(bar, "2027-02-08", "17:00", "20:00")  # este lunes ya tiene lo suyo
    bar.execute("UPDATE persona SET activa = 0 WHERE id = ?", (MARTA,))
    assert turnos.copiar_semana(bar, 2, AHORA, "2027-02-10") == {"copiados": 1, "saltados": 2}
    assert [(t["fecha"], t["inicio"]) for t in turnos.cuadrante(bar, LUN, True)["turnos"]] == [
        ("2027-02-08", "17:00"), ("2027-02-09", "10:00")]


def test_el_equipo_ve_lo_publicado_y_no_el_borrador(bar):  # noqa: F811
    with pytest.raises(DatoNoValido, match="ningún turno"):
        turnos.publicar(bar, 2, AHORA, LUN)
    n = turno(bar, "2027-02-08", "10:00", "14:00")
    assert turnos.cuadrante(bar, LUN, False)["turnos"] == []
    turnos.publicar(bar, 2, AHORA, LUN)
    with pytest.raises(Conflicto):
        turnos.publicar(bar, 2, AHORA, LUN)
    turno(bar, "2027-02-08", "12:00", "16:00", turno_id=n)
    assert turnos.cuadrante(bar, LUN, True)["cambiado"]
    assert turnos.cuadrante(bar, LUN, False)["turnos"][0]["inicio"] == "10:00"
    turno(bar, "2027-02-08", "20:00", "23:59")
    turno(bar, "2027-02-09", "08:00", "12:00")
    with pytest.raises(DatoNoValido, match="Por qué"):
        turnos.publicar(bar, 2, AHORA, LUN)
    turnos.publicar(bar, 2, AHORA, LUN, "Lo cambia con Marta el mismo día")
    assert len(turnos.cuadrante(bar, LUN, False)["turnos"]) == 3
    with pytest.raises(sqlite3.IntegrityError):
        bar.execute("DELETE FROM cuadrante_publicado")


# ---------- registro de jornada: ET, art. 34.9 ----------


def test_un_dia_partido_con_su_pausa(bar):  # noqa: F811
    ficha(bar, ("entrada", "2027-02-08T10:00:00"), ("pausa", "2027-02-08T12:00:00"),
          ("vuelta", "2027-02-08T12:20:00"), ("salida", "2027-02-08T14:00:00"), ("entrada", "2027-02-08T20:00:00"),
          ("salida", "2027-02-09T00:30:00"))
    r = turnos.registro(bar, DIEGO, LUN, LUN, AHORA)
    assert [(j["entrada"][11:16], j["salida"][11:16], j["pausa_min"], j["minutos"]) for j in r["jornadas"]] == [
        ("10:00", "14:00", 20, 220), ("20:00", "00:30", 0, 270)]  # la noche cuenta en el día en que se entró
    assert (r["minutos"], r["pausa_min"]) == (490, 20)
    assert jornadas(bar, desde="2027-02-09", hasta="2027-02-09") == []


def test_no_se_ficha_dos_veces_ni_en_otro_orden(bar):  # noqa: F811
    with pytest.raises(Conflicto, match="Todavía no"):
        ficha(bar, ("salida", "2027-02-08T10:00:00"))
    ficha(bar, ("entrada", "2027-02-08T10:00:00"))
    with pytest.raises(Conflicto, match="espera un minuto"):
        ficha(bar, ("salida", "2027-02-08T10:00:30"))
    with pytest.raises(Conflicto, match="Ya habías"):
        ficha(bar, ("entrada", "2027-02-08T11:00:00"))
    ficha(bar, ("pausa", "2027-02-08T12:00:00"))
    with pytest.raises(Conflicto, match="pausa"):
        ficha(bar, ("pausa", "2027-02-08T12:05:00"))
    ficha(bar, ("salida", "2027-02-08T12:30:00"))  # se va sin volver de la pausa
    assert jornadas(bar)[0]["minutos"] == 120 and jornadas(bar)[0]["pausa_min"] == 30


def test_quien_olvida_salir_puede_entrar_al_dia_siguiente_y_no_se_inventa_la_hora(bar):  # noqa: F811
    ficha(bar, ("entrada", "2027-02-08T17:00:00"), ("entrada", "2027-02-09T17:00:00"),
          ("salida", "2027-02-09T20:00:00"))
    a, b = jornadas(bar)
    assert (a["falta"], a["salida"], a["minutos"], b["minutos"]) == ("Falta la salida", None, None, 180)
    # La mañana siguiente a un cierre: puede ser que siga o que se le olvidara. Elige quien ficha.
    ficha(bar, ("entrada", "2027-02-09T20:30:00"))
    assert turnos.situacion(bar, DIEGO, "2027-02-10T05:30:00")["puede"] == ["pausa", "salida"]
    assert turnos.situacion(bar, DIEGO, "2027-02-10T09:59:00")["puede"] == ["pausa", "salida", "entrada"]
    # Mientras está dentro, no falta nada: está en marcha.
    ficha(bar, ("entrada", "2027-02-10T10:00:00"))
    j = jornadas(bar, ahora=AHORA)[-1]
    assert j["abierta"] and j["falta"] is None


def test_una_correccion_no_borra_lo_de_antes(bar):  # noqa: F811
    ficha(bar, ("entrada", "2027-02-08T10:20:00"), ("salida", "2027-02-08T14:00:00"))
    f = turnos.fichajes_del_dia(bar, DIEGO, LUN)[0]
    with pytest.raises(DatoNoValido, match="Por qué"):
        turnos.corregir(bar, 2, AHORA, "", fichaje_id=f["id"], momento="2027-02-08T10:00:00")
    with pytest.raises(DatoNoValido, match="no ha llegado"):
        turnos.corregir(bar, 2, AHORA, "Un error", fichaje_id=f["id"], momento="2027-02-10T11:00:01")
    n = turnos.corregir(bar, 2, AHORA, "La tablet no tenía batería", fichaje_id=f["id"], momento="2027-02-08T10:00")
    with pytest.raises(Conflicto, match="ya está corregido"):
        turnos.corregir(bar, 2, AHORA, "Otra vez igual", fichaje_id=f["id"], momento="2027-02-08T10:05:00")
    r = turnos.registro(bar, DIEGO, LUN, LUN, AHORA)
    assert r["jornadas"][0]["minutos"] == 240
    c = r["correcciones"][0]
    assert (c["antes"], c["momento"], c["quien"], c["conforme"]) == (
        "2027-02-08T10:20:00", "2027-02-08T10:00:00", "Sara Pons", None)
    # Quitarlo del todo también deja rastro, y la jornada dice lo que falta.
    turnos.corregir(bar, 2, AHORA, "No vino ese día", fichaje_id=n, quitar=True)
    r = turnos.registro(bar, DIEGO, LUN, LUN, AHORA)
    assert r["jornadas"][0]["falta"] == "Falta la entrada" and len(r["correcciones"]) == 2
    for t in ("fichaje", "fichaje_visto", "fichaje_peticion"):
        if t == "fichaje_visto":
            turnos.responder(bar, DIEGO, AHORA, n, True)
        if t == "fichaje_peticion":
            turnos.pedir(bar, DIEGO, AHORA, LUN, "Sí que vine ese día")
        for sql in (f"UPDATE {t} SET momento = '2027-01-01T00:00:00'", f"DELETE FROM {t}"):
            with pytest.raises(sqlite3.IntegrityError):
                bar.execute(sql)


def test_nadie_puede_colar_un_fichaje_ajeno_sin_motivo(bar):  # noqa: F811
    with pytest.raises(sqlite3.IntegrityError):
        bar.execute("INSERT INTO fichaje (persona_id, tipo, momento, apuntado_por, apuntado_en) VALUES"
                    " (3, 'entrada', ?, 2, ?)", (AHORA, AHORA))


def test_la_persona_dice_si_esta_de_acuerdo(bar):  # noqa: F811
    n = turnos.corregir(bar, 2, AHORA, "Se le olvidó", persona_id=DIEGO, tipo="entrada", momento="2027-02-09T10:00:00")
    assert turnos.hoy(bar, AHORA, DIEGO, False)["mias"] == 1
    with pytest.raises(NoEncontrado):
        turnos.responder(bar, MARTA, AHORA, n, True)
    with pytest.raises(DatoNoValido, match="no te cuadra"):
        turnos.responder(bar, DIEGO, AHORA, n, False)
    turnos.responder(bar, DIEGO, AHORA, n, False, "Entré a las 9:30")
    with pytest.raises(Conflicto):
        turnos.responder(bar, DIEGO, AHORA, n, True)
    c = turnos.registro(bar, DIEGO, LUN, "2027-02-10", AHORA)["correcciones"][0]
    assert c["conforme"] is False and c["respuesta"] == "Entré a las 9:30"
    assert turnos.hoy(bar, AHORA, DIEGO, False)["mias"] == 0


def test_la_noche_que_cambia_la_hora_se_cuentan_las_horas_de_verdad(bar, monkeypatch):  # noqa: F811
    """El 28/03/2027, a las 2:00 son las 3:00: de 20:00 a 4:00 se trabajan siete horas."""
    monkeypatch.setenv("TZ", "Europe/Madrid")
    time.tzset()
    try:
        assert turnos._entre("2027-03-27T20:00:00", "2027-03-28T04:00:00") == 420
        assert turnos._entre("2027-10-30T20:00:00", "2027-10-31T04:00:00") == 540
    finally:
        monkeypatch.undo()
        time.tzset()


def test_la_hoja_para_la_inspeccion_lleva_las_correcciones_y_no_formulas(bar):  # noqa: F811
    ficha(bar, ("entrada", "2027-02-08T10:20:00"), ("salida", "2027-02-08T14:00:00"))
    f = turnos.fichajes_del_dia(bar, DIEGO, LUN)[0]
    turnos.corregir(bar, 2, AHORA, "=HYPERLINK(1)", fichaje_id=f["id"], momento="2027-02-08T10:00:00")
    filas = list(csv.reader(io.StringIO(turnos.registro_csv(bar, [DIEGO], LUN, LUN, AHORA).decode("utf-8-sig")),
                            delimiter=";"))
    assert filas[1][:6] == ["Diego Soler", "08/02/2027", "08/02/2027 10:00", "08/02/2027 14:00", "0", "4:00"]
    assert filas[4][2:6] == ["08/02/2027 10:20", "08/02/2027 10:00", "'=HYPERLINK(1)", "Sara Pons, 10/02/2027 11:00"]


# ---------- previsto frente a hecho ----------


def test_previsto_frente_a_hecho(bar):  # noqa: F811
    turno(bar, "2027-02-08", "10:00", "14:00")
    turno(bar, "2027-02-09", "10:00", "14:00")
    turno(bar, "2027-02-10", "18:00", "22:00")
    ficha(bar, ("entrada", "2027-02-08T10:11:00"), ("salida", "2027-02-08T15:00:00"))
    p = next(x for x in turnos.previsto_y_hecho(bar, LUN, AHORA)["personas"] if x["id"] == DIEGO)
    assert p["previsto_min"] == 0  # sin publicar no hay nada previsto
    turnos.publicar(bar, 2, AHORA, LUN)
    p = next(x for x in turnos.previsto_y_hecho(bar, LUN, AHORA)["personas"] if x["id"] == DIEGO)
    assert (p["previsto_min"], p["previsto_ya_min"], p["hecho_min"]) == (720, 480, 289)
    assert p["dias"][0]["tarde_min"] == 11 and p["dias"][1]["no_ficho"] and not p["dias"][2]["no_ficho"]


def test_hoy_dice_quien_falta(bar):  # noqa: F811
    turno(bar, "2027-02-10", "10:30", "14:00")
    turno(bar, "2027-02-10", "10:00", "14:00", persona=MARTA)
    turno(bar, "2027-02-10", "18:00", "20:00", persona=5)
    turnos.publicar(bar, 2, AHORA, LUN)
    ficha(bar, ("entrada", "2027-02-10T10:00:00"), persona=MARTA)

    def como(ahora):
        return {t["persona"].split()[0]: t["estado"] for t in turnos.hoy(bar, ahora, 1, True)["turnos"]}

    assert como("2027-02-10T10:40:00")["Diego"] == "luego"
    assert como(AHORA) == {"Marta": "dentro", "Diego": "falta", "Irene": "luego"}
    assert como("2027-02-10T14:01:00")["Diego"] == "no_ficho"
    # Turno partido: estar dentro a mediodía no es haber entrado al de la noche.
    turno(bar, "2027-02-10", "20:00", "23:00", persona=MARTA)
    turnos.publicar(bar, 2, AHORA, LUN)
    assert [t["estado"] for t in turnos.hoy(bar, AHORA, 1, True)["turnos"] if t["persona_id"] == MARTA] == [
        "dentro", "luego"]
    # Entrar tres horas antes de su turno también es haber entrado (lo sacó el recorrido de H5).
    ficha(bar, ("entrada", "2027-02-10T15:00:00"), ("salida", "2027-02-10T20:01:00"), persona=5)
    assert [t["estado"] for t in turnos.hoy(bar, "2027-02-10T21:00:00", 1, True)["turnos"]
            if t["persona_id"] == 5] == ["hecho"]
    assert all("estado" not in t for t in turnos.hoy(bar, AHORA, DIEGO, False)["turnos"])


# ---------- por la API ----------


def _id(conn, nombre):
    return conn.execute("SELECT id FROM persona WHERE nombre LIKE ?", (nombre + "%",)).fetchone()[0]


def test_se_ficha_con_el_pin_propio_en_la_tablet_de_otro(web):  # noqa: F811
    c, cab, conn = web
    eq, laura = cab["profesional"], _id(conn, "Laura")
    r = c.post("/api/turnos/fichar", headers=eq, json={"persona_id": laura, "pin": "2580", "tipo": "entrada"})
    assert r.status_code == 200 and r.json()["estado"] == "dentro"
    # Un PIN malo no cierra la sesión de la tablet (sería un 401) y cuenta para el límite de intentos.
    codigos = [c.post("/api/turnos/fichar", headers=eq, json={"persona_id": laura, "pin": "1111"}).status_code
               for _ in range(6)]
    assert codigos[0] == 400 and codigos[-1] == 429
    assert c.post("/api/sesion", json={"persona_id": laura, "pin": "2580"}).status_code == 429
    assert c.get("/api/turnos", headers=eq).status_code == 200


def test_cada_uno_su_registro(web):  # noqa: F811
    c, cab, conn = web
    diego, sara, laura = (_id(conn, n) for n in ("Diego", "Sara", "Laura"))
    q = "desde=2027-02-01&hasta=2027-02-10"
    assert c.get(f"/api/turnos/registro?{q}", headers=cab["profesional"]).json()["persona_id"] == diego
    for ruta in (f"registro?persona_id={sara}&{q}", f"registro.csv?persona_id={sara}&{q}", f"registro.csv?todos=1&{q}",
                 f"fichajes?persona_id={diego}&fecha=2027-02-09", "horas", "peticiones"):
        assert c.get("/api/turnos/" + ruta, headers=cab["profesional"]).status_code == 403, ruta
    assert c.get(f"/api/turnos/registro.csv?{q}", headers=cab["profesional"]).status_code == 200
    # El encargado corrige al equipo, no a sí mismo; eso lo hace el dueño.
    datos = {"motivo": "Se le olvidó fichar", "tipo": "entrada", "momento": "2027-02-06T10:00:00"}
    for quien, de, codigo in (("recepcion", diego, 201), ("recepcion", sara, 403), ("admin", sara, 201),
                              ("admin", laura, 201), ("profesional", diego, 403)):
        r = c.post("/api/turnos/correcciones", headers=cab[quien], json={**datos, "persona_id": de})
        assert r.status_code == codigo, (quien, de)
    f = conn.execute("SELECT id FROM fichaje WHERE persona_id = ? AND motivo IS NULL ORDER BY id DESC",
                     (sara,)).fetchone()
    r = c.post("/api/turnos/correcciones", headers=cab["recepcion"],
               json={"motivo": "No era yo", "fichaje_id": f[0], "persona_id": diego, "quitar": True})
    assert r.status_code == 403  # decir que es de otro no abre la puerta


def test_quien_abre_y_quien_no_cada_puerta_de_los_turnos(web):  # noqa: F811
    from test_permisos_rutas import tabla

    c, cab, _ = web
    rutas = {k: q for k, (m, q) in tabla().items() if m == "turnos"}
    assert len(rutas) == 19
    cuerpos = {"POST /api/turnos": {"persona_id": 3, "fecha": LUN, "inicio": "10:00", "fin": "12:00", "puesto_id": 1},
               "POST /api/turnos/semana/copiar": {"semana": LUN}, "POST /api/turnos/semana/publicar": {"semana": LUN},
               "PUT /api/turnos/ajustes": {"max_dia_min": 540, "descanso_min": 720},
               "POST /api/turnos/correcciones": {"motivo": "Porque sí", "persona_id": 3},
               "POST /api/turnos/peticiones/{peticion_id}/contestar": {"texto": "Hecho"}}
    cuerpos["PUT /api/turnos/turno/{turno_id}"] = cuerpos["POST /api/turnos"]
    for clave, quien in rutas.items():
        metodo, ruta = clave.split(" ")
        url = re.sub(r"\{\w+\}", "1", ruta) + "?desde=2027-02-01&hasta=2027-02-10&fecha=2027-02-09&persona_id=3"
        cuerpo = cuerpos.get(clave, {}) if metodo in ("POST", "PUT") else None
        r = c.request(metodo, url, headers=cab["profesional"], json=cuerpo)
        assert (r.status_code == 403) == (quien != "todos"), (clave, r.status_code)
    assert c.put("/api/turnos/ajustes", headers=cab["recepcion"], json=cuerpos["PUT /api/turnos/ajustes"]
                 ).status_code == 403


def test_la_demo_ensena_los_turnos(web):  # noqa: F811
    c, cab, _ = web
    h = c.get("/api/hoy", headers=cab["admin"]).json()["hosteleria"]["turnos"]
    assert h["publicado"] and h["turnos"] and h["peticiones"] == 1 and len(h["sin_cerrar"]) == 1
    r = c.get("/api/turnos?semana=2027-02-15", headers=cab["admin"]).json()
    assert r["publicado"] is None and [a["clase"] for a in r["avisos"]] == ["descanso"]
    v = c.get("/api/turnos/horas?semana=2027-02-03", headers=cab["admin"]).json()
    assert all(abs(p["hecho_min"] - p["previsto_min"]) < 300 for p in v["personas"] if not p["sin_cerrar"])
    assert c.get("/api/turnos?semana=2027-02-15", headers=cab["profesional"]).json()["turnos"] == []


def test_los_turnos_no_se_abren_en_otro_sector():
    assert all("turnos" not in perfiles.cargar(s).modulos for s in perfiles.sectores())


# ---------- repaso del 25/12 (tanda de las 17:20) ----------


@pytest.mark.parametrize("olvido", [[("pausa", "2027-02-08T21:00:00")],
                                    [("pausa", "2027-02-08T21:00:00"), ("vuelta", "2027-02-08T21:20:00")]])
def test_quien_olvida_salir_despues_de_una_pausa_puede_entrar_al_dia_siguiente(bar, olvido):  # noqa: F811
    """Entró a las 17:00, paró a las 21:00 y se fue sin fichar: a las 11:00 la entrada ya no se ve, pero la pausa sí."""
    ficha(bar, ("entrada", "2027-02-08T17:00:00"), *olvido)
    s = turnos.situacion(bar, DIEGO, "2027-02-09T11:00:00")
    assert (s["estado"], s["entro"], s["puede"]) == ("fuera", None, ["entrada"])
    ficha(bar, ("entrada", "2027-02-09T11:00:00"), ("salida", "2027-02-09T15:00:00"))
    a, b = jornadas(bar)
    assert (a["falta"], a["minutos"], b["falta"], b["minutos"]) == ("Falta la salida", None, None, 240)


def test_una_semana_publicada_se_puede_vaciar(bar):  # noqa: F811
    """Se cierra por obras: si no se puede publicar vacía, el equipo sigue viendo turnos que ya no existen."""
    n = turno(bar, "2027-02-08", "10:00", "14:00")
    turnos.publicar(bar, 2, AHORA, LUN)
    turnos.quitar_turno(bar, n)
    turnos.publicar(bar, 2, AHORA, LUN)
    c = turnos.cuadrante(bar, LUN, False)
    assert c["turnos"] == [] and c["publicado"]
    with pytest.raises(Conflicto):
        turnos.publicar(bar, 2, AHORA, LUN)


def test_quien_se_va_sigue_a_la_vista_mientras_tenga_turnos(bar):  # noqa: F811
    n = turno(bar, "2027-02-11", "10:00", "14:00", persona=MARTA)
    bar.execute("UPDATE persona SET activa = 0 WHERE id = ?", (MARTA,))
    suya = [p for p in turnos.cuadrante(bar, LUN, True)["equipo"] if p["id"] == MARTA]
    assert [(p["activa"], p["minutos"]) for p in suya] == [(False, 240)]
    turnos.quitar_turno(bar, n)
    assert MARTA not in [p["id"] for p in turnos.cuadrante(bar, LUN, True)["equipo"]]


def test_la_noche_que_se_repite_una_hora_se_avisa(bar, monkeypatch):  # noqa: F811
    """El 31/10/2027, las 2:30 pasan dos veces. El programa no sabe cuál fue: lo dice, en vez de dar una hora de
    menos por buena."""
    monkeypatch.setenv("TZ", "Europe/Madrid")
    time.tzset()
    try:
        ficha(bar, ("entrada", "2027-10-29T20:00:00"), ("salida", "2027-10-30T02:30:00"),
              ("entrada", "2027-10-30T20:00:00"), ("salida", "2027-10-31T02:30:00"))
        ficha(bar, ("entrada", "2027-10-30T20:00:00"), ("salida", "2027-10-31T03:30:00"), persona=MARTA)
        rango = {"desde": "2027-10-29", "hasta": "2027-10-31", "ahora": "2027-10-31T12:00:00"}
        assert [j["hora_repetida"] for j in jornadas(bar, **rango)] == [False, True]
        assert [(j["hora_repetida"], j["minutos"]) for j in jornadas(bar, persona=MARTA, **rango)] == [(False, 510)]
        hoja = turnos.registro_csv(bar, [DIEGO], *rango.values()).decode("utf-8-sig")
        assert hoja.count("se atrasó el reloj") == 1
        assert not turnos._hora_repetida("2027-03-28T02:30:00")  # en marzo esa hora no existe, no se repite
    finally:
        monkeypatch.undo()
        time.tzset()


# ---------- la medianoche y las correcciones (repaso del 25/12, tanda de las 22:20) ----------


def corrige(conn, tipo, momento, ahora="2027-02-28T23:00:00", **mas):
    return turnos.corregir(conn, 2, ahora, "Se le olvidó fichar", persona_id=DIEGO, tipo=tipo, momento=momento, **mas)


def test_la_correccion_de_la_madrugada_sale_con_la_noche_a_la_que_toca(bar):  # noqa: F811
    """La noche del domingo se cierra el lunes a la 1:30: el registro de esa semana enseña esa hora corregida, así que
    también tiene que enseñar que se corrigió, quién y por qué (ET, art. 34.9)."""
    ficha(bar, ("entrada", "2027-02-14T18:00:00"))
    corrige(bar, "salida", "2027-02-15T01:30:00")
    ficha(bar, ("entrada", "2027-02-15T18:00:00"), ("salida", "2027-02-15T23:00:00"))
    r = turnos.registro(bar, DIEGO, LUN, "2027-02-14", "2027-02-28T23:00:00")
    assert [j["salida"] for j in r["jornadas"]] == ["2027-02-15T01:30:00"] and len(r["correcciones"]) == 1
    assert "Se le olvidó fichar" in turnos.registro_csv(bar, [DIEGO], LUN, "2027-02-14", "2027-02-28T23:00:00").decode()
    # Lo corregido en la jornada siguiente, no: ya es de la otra semana.
    corrige(bar, "pausa", "2027-02-15T20:00:00")
    assert len(turnos.registro(bar, DIEGO, LUN, "2027-02-14", "2027-02-28T23:00:00")["correcciones"]) == 1


def test_quitar_la_salida_de_la_madrugada_tambien_se_ve_en_su_noche(bar):  # noqa: F811
    ficha(bar, ("entrada", "2027-02-14T18:00:00"), ("salida", "2027-02-15T01:30:00"))
    f = turnos.fichajes_del_dia(bar, DIEGO, "2027-02-14")[-1]
    turnos.corregir(bar, 2, "2027-02-15T09:00:00", "No era suya", fichaje_id=f["id"], quitar=True)
    r = turnos.registro(bar, DIEGO, LUN, "2027-02-14", "2027-02-28T23:00:00")
    assert r["jornadas"][0]["falta"] == "Falta la salida" and [c["quita"] for c in r["correcciones"]] == [True]


def test_dos_olvidos_seguidos_no_suman_una_jornada_de_treinta_horas(bar):  # noqa: F811
    """Se fue sin fichar el lunes y entró sin fichar el martes. Si se apunta la salida del martes antes que lo demás, no
    es una jornada de 32 horas: son dos a las que les falta algo."""
    ficha(bar, ("entrada", "2027-02-08T10:00:00"))
    corrige(bar, "salida", "2027-02-09T18:00:00")
    assert [(j["fecha"], j["falta"], j["minutos"]) for j in jornadas(bar)] == [
        ("2027-02-08", "Falta la salida", None), ("2027-02-09", "Falta la entrada", None)]
    corrige(bar, "salida", "2027-02-08T17:00:00")
    corrige(bar, "entrada", "2027-02-09T10:00:00")
    assert [(j["falta"], j["minutos"]) for j in jornadas(bar)] == [(None, 420), (None, 480)]


def test_salir_y_entrar_en_el_mismo_minuto_vale_en_cualquier_orden(bar):  # noqa: F811
    """Quien corrige apunta horas sin segundos: si pone la entrada de la tarde antes que la salida de la mañana, y son
    a la misma hora, no puede salir que falta una."""
    for tipo, hora in (("entrada", "10:00"), ("entrada", "16:00"), ("salida", "20:00"), ("salida", "16:00")):
        corrige(bar, tipo, f"2027-02-08T{hora}:00")
    assert [(j["falta"], j["minutos"]) for j in jornadas(bar)] == [(None, 360), (None, 240)]


def test_irse_sin_volver_de_la_pausa_se_dice(bar):  # noqa: F811
    """Paró diez minutos, no fichó la vuelta y salió a las 23:00: seis horas contadas como pausa sin que nadie lo
    viera. El programa no inventa la vuelta, pero lo avisa."""
    ficha(bar, ("entrada", "2027-02-08T15:00:00"), ("pausa", "2027-02-08T17:00:00"), ("salida", "2027-02-08T23:00:00"))
    ficha(bar, ("entrada", "2027-02-09T15:00:00"), ("pausa", "2027-02-09T17:00:00"), ("vuelta", "2027-02-09T17:10:00"),
          ("salida", "2027-02-09T23:00:00"))
    assert [(j["sin_vuelta"], j["minutos"]) for j in jornadas(bar)] == [(True, 120), (False, 470)]
    hoja = turnos.registro_csv(bar, [DIEGO], LUN, "2027-02-10", AHORA).decode("utf-8-sig")
    assert hoja.count("sin fichar la vuelta de la pausa") == 1
    p = next(x for x in turnos.previsto_y_hecho(bar, LUN, AHORA)["personas"] if x["id"] == DIEGO)
    assert [d["sin_vuelta"] for d in p["dias"][:3]] == [True, False, False]


def test_pasada_la_medianoche_hoy_sigue_ensenando_a_quien_trabaja(bar):  # noqa: F811
    turno(bar, "2027-02-10", "19:00", "02:00")
    turno(bar, "2027-02-10", "19:00", "02:00", persona=MARTA)
    turno(bar, "2027-02-11", "14:00", "16:00")
    turnos.publicar(bar, 2, AHORA, LUN)
    ficha(bar, ("entrada", "2027-02-10T18:55:00"))

    def como(ahora, todo=True):
        ts = turnos.hoy(bar, ahora, 1, todo)["turnos"]
        return [(t["persona"].split()[0], t["ayer"], t.get("estado")) for t in ts]

    assert como("2027-02-10T23:59:00") == [("Diego", False, "dentro"), ("Marta", False, "falta")]
    assert como("2027-02-11T00:30:00") == [
        ("Diego", True, "dentro"), ("Marta", True, "falta"), ("Diego", False, "luego")]
    assert como("2027-02-11T00:30:00", False) == [("Diego", True, None), ("Marta", True, None), ("Diego", False, None)]
    # Acabó su hora y sigue dentro: se ve. Cuando sale, la noche de ayer desaparece.
    assert como("2027-02-11T02:20:00") == [("Diego", True, "dentro"), ("Diego", False, "luego")]
    ficha(bar, ("salida", "2027-02-11T02:25:00"))
    assert como("2027-02-11T02:30:00") == [("Diego", False, "luego")]


def test_la_noche_del_domingo_se_ve_el_lunes_de_madrugada(bar):  # noqa: F811
    turno(bar, "2027-02-14", "19:00", "02:00")
    turnos.publicar(bar, 2, AHORA, LUN)
    ficha(bar, ("entrada", "2027-02-14T19:00:00"))
    r = turnos.hoy(bar, "2027-02-15T00:30:00", 1, True)
    assert not r["publicado"] and [(t["ayer"], t["estado"]) for t in r["turnos"]] == [(True, "dentro")]


@pytest.mark.parametrize("dia", ["2027-02-10", "2027-02-08"])
def test_quien_entra_a_medianoche_y_ficha_un_poco_antes(bar, dia):  # noqa: F811
    """Limpieza de 00:00 a 04:00, ficha a las 23:55 del día antes: ni faltó ni trabajó un día sin turno."""
    antes = {"2027-02-10": "2027-02-09", "2027-02-08": "2027-02-07"}[dia]
    turno(bar, dia, "00:00", "04:00")
    turnos.publicar(bar, 2, AHORA, LUN)
    ficha(bar, ("entrada", f"{antes}T23:55:00"), ("salida", f"{dia}T04:00:00"))
    p = next(x for x in turnos.previsto_y_hecho(bar, LUN, AHORA)["personas"] if x["id"] == DIEGO)
    d = {x["fecha"]: x for x in p["dias"]}
    assert (d[dia]["hecho_min"], d[dia]["no_ficho"], d[dia]["tarde_min"]) == (245, False, None)
    assert p["hecho_min"] == 245 and not any(x["sin_turno"] for x in p["dias"])
    if dia == LUN:  # y no se cuenta también en la semana de antes
        q = turnos.previsto_y_hecho(bar, "2027-02-01", AHORA)["personas"]
        assert not [x for x in q if x["id"] == DIEGO and x["hecho_min"]]


@pytest.mark.parametrize("semilla", range(12))
def test_cien_noches_al_azar_corregidas_en_cualquier_orden(bar, semilla):  # noqa: F811
    """Una persona, cien días, la mayoría de noche. Se ficha con olvidos y se corrige después, en desorden: al final el
    registro tiene que dar los minutos de verdad, sin nada pendiente y con cada corrección a la vista una vez."""
    azar, base = random.Random(semilla), datetime(2026, 11, 2)
    fin_de_todo = "2027-02-28T23:00:00"
    marcas, verdad = [], {}
    for i in range(100):
        if azar.random() < .2:
            continue
        a = base + timedelta(days=i, minutes=azar.randrange(17 * 60, 21 * 60))
        b = a + timedelta(minutes=azar.randrange(180, 600))
        pausa = azar.randrange(5, 60) if azar.random() < .5 else 0
        marcas.append((a, "entrada"))
        if pausa:
            p = a + timedelta(minutes=azar.randrange(30, 110))
            marcas += [(p, "pausa"), (p + timedelta(minutes=pausa), "vuelta")]
        marcas.append((b, "salida"))
        verdad[f"{a:%Y-%m-%d}"] = (int((b - a).total_seconds()) // 60 - pausa, pausa)
    faltan = []
    for t, tipo in marcas:
        if azar.random() < .7:
            bar.execute("INSERT INTO fichaje (persona_id, tipo, momento, apuntado_por, apuntado_en) VALUES (?, ?, ?, ?,"
                        " ?)", (DIEGO, tipo, t.isoformat(), DIEGO, t.isoformat()))
        else:
            faltan.append((t, tipo))
    azar.shuffle(faltan)
    for t, tipo in faltan:
        corrige(bar, tipo, t.isoformat())
        assert all((j["minutos"] or 0) <= 16 * 60 for j in jornadas(bar, desde="2026-11-02", hasta="2027-02-14"))
    js = jornadas(bar, desde="2026-11-02", hasta="2027-02-14")
    assert {j["fecha"]: (j["minutos"], j["pausa_min"]) for j in js if not j["falta"]} == verdad
    assert len(js) == len(verdad)
    # Semana a semana sale lo mismo que de una vez, y ninguna corrección de una noche se queda sin enseñar.
    lunes = [(base + timedelta(weeks=n)).strftime("%Y-%m-%d") for n in range(15)]
    rs = [turnos.registro(bar, DIEGO, x, (datetime.fromisoformat(x) + timedelta(days=6)).strftime("%Y-%m-%d"),
                          fin_de_todo) for x in lunes]
    assert sum(r["minutos"] for r in rs) == sum(m for m, _ in verdad.values())
    for r in rs:
        suyas = {c["momento"] for c in r["correcciones"]}
        for j in r["jornadas"]:
            assert {f"{t.isoformat()}" for t, _ in faltan if j["entrada"] <= t.isoformat() <= j["salida"]} <= suyas
