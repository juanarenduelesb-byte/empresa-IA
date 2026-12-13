"""T7 (13/12/2026): el tablero del mecánico (TA15): empezar y parar cada trabajo, horas previstas frente a reales por
trabajo y por mecánico, y lo que se pierde a la vista del jefe de taller.

Del Real Decreto 1457/1986 (texto consolidado del BOE, BOE-A-1986-18896, última modificación 20/06/2020, leído el
12/12/2026; copia literal en `servicios/oficios/taller/normativa.md`) solo se usa el art. 14.5: «Únicamente podrá
procederse a la prestación del servicio una vez el usuario, o persona autorizada, haya concedido su conformidad
mediante la firma del presupuesto o haya renunciado de forma fehaciente a la elaboración del mismo». Por eso el
reloj solo empieza en un trabajo aceptado (o con la renuncia firmada). Lo demás (un reloj por persona, previstas
frente a reales, lo que se pierde) no sale del RD: es como lo hace el «Tech Board» de Tekmetric. Taller, clientes y
matrículas inventados.
"""

import base64
import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import (
    db,
    demo,
    facturacion,
    mecanico_taller,
    orden_taller,
    perfiles,
    presupuesto_taller,
    recepcion,
    tablero_taller,
    vehiculos,
)
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = base64.b64encode(demo.firma_demo(1)).decode()
FIRMA_CLIENTE = base64.b64encode(demo.firma_demo(2)).decode()
DOMICILIO = "Calle Ficticia 1, 28000 Ciudad Demo"


@pytest.fixture
def taller():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "taller", hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    return conn


def _persona(conn, rol="recepcion", n=0):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchall()[n][0]


def _orden(conn, matricula="0000AEI", cliente=1):
    datos = {"matricula": matricula, "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 98000}
    vid = vehiculos.crear(conn, cliente, datos, _persona(conn), momento=MOMENTO - timedelta(days=30))
    return recepcion.abrir(conn, vid, _persona(conn), perfiles.cargar("taller"), 99000, combustible=2,
                           motivo="Ruido al frenar", momento=MOMENTO - timedelta(hours=1))


def _mano(conn, oid, texto="Cambiar pastillas", decimas=10):
    return presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), descripcion=texto, mano_obra_decimas=decimas,
                                             momento=MOMENTO - timedelta(minutes=50))


def _con_trabajos(conn, matricula="0000AEI", cliente=1, aceptar=True):
    """Orden con dos trabajos de mano de obra (1 h y 0,5 h) y una pieza; el cliente acepta los dos primeros."""
    oid = _orden(conn, matricula, cliente)
    a = _mano(conn, oid, "Cambiar pastillas", 10)
    b = _mano(conn, oid, "Purgar frenos", 5)
    c = _mano(conn, oid, "Cambiar escobillas", 2)
    pieza = presupuesto_taller.anadir_trabajo(conn, oid, _persona(conn), descripcion="Pastillas", tipo="pieza",
                                              cantidad=1, precio_unit_cent=3890,
                                              momento=MOMENTO - timedelta(minutes=50))
    pid = presupuesto_taller.presentar(conn, oid, _persona(conn), FIRMA, entrega_dias_habiles=2,
                                       cliente_domicilio=DOMICILIO, momento=MOMENTO - timedelta(minutes=40))
    if aceptar:
        presupuesto_taller.aceptar(conn, pid, _persona(conn), FIRMA_CLIENTE, "Cliente Inventado",
                                   momento=MOMENTO - timedelta(minutes=30), trabajos=[a, b, pieza])
    return oid, a, b, c, pieza


def _m(minutos):
    return MOMENTO + timedelta(minutes=minutos)


# --- Cuándo se puede empezar (art. 14.5) --------------------------------------------------------------------------

def test_ta15_solo_se_empieza_un_trabajo_aceptado_con_el_coche_en_el_taller(taller):
    mec = _persona(taller, "profesional")
    oid, a, b, rechazado, pieza = _con_trabajos(taller, aceptar=False)
    with pytest.raises(DatoNoValido, match="en el taller"):
        mecanico_taller.empezar(taller, a, mec, momento=_m(0))  # esperando aceptación
    pid = presupuesto_taller._presentado(taller, oid)["id"]
    presupuesto_taller.aceptar(taller, pid, _persona(taller), FIRMA_CLIENTE, "Cliente Inventado",
                               momento=MOMENTO - timedelta(minutes=10), trabajos=[a, b, pieza])
    with pytest.raises(DatoNoValido, match=r"art\. 14\.5|rechazado"):
        mecanico_taller.empezar(taller, rechazado, mec, momento=_m(0))
    with pytest.raises(DatoNoValido, match="piezas no llevan reloj"):
        mecanico_taller.empezar(taller, pieza, mec, momento=_m(0))
    mecanico_taller.empezar(taller, a, mec, momento=_m(0))
    # La base tampoco deja contar tiempo de una pieza ni de un trabajo rechazado.
    for tid in (pieza, rechazado):
        with pytest.raises(sqlite3.IntegrityError, match="mano de obra"):
            taller.execute("INSERT INTO trabajo_tiempo (trabajo_id, persona_id, inicio) VALUES (?, ?, ?)",
                           (tid, _persona(taller, "profesional", 1), _m(1).isoformat()))
    # Recepción no apunta tiempos de trabajo.
    with pytest.raises(DatoNoValido, match="mecánico o el jefe de taller"):
        mecanico_taller.empezar(taller, b, _persona(taller), momento=_m(1))


def test_ta15_con_la_renuncia_firmada_se_puede_empezar_lo_apuntado(taller):
    oid = _orden(taller)
    tid = _mano(taller, oid, "Cambiar la batería", 3)
    presupuesto_taller.renunciar(taller, oid, _persona(taller), "Cambiar la batería", "Cliente Inventado",
                                 FIRMA_CLIENTE, momento=MOMENTO - timedelta(minutes=20))
    assert taller.execute("SELECT estado FROM orden WHERE id = ?", (oid,)).fetchone()[0] == "en_taller"
    mecanico_taller.empezar(taller, tid, _persona(taller, "profesional"), momento=_m(0))
    assert mecanico_taller.en_marcha(taller, _persona(taller, "profesional"))["trabajo_id"] == tid


# --- Un reloj por persona -----------------------------------------------------------------------------------------

def test_ta15_un_reloj_por_persona_y_quien_empieza_un_coche_sin_nadie_se_lo_queda(taller):
    mec = _persona(taller, "profesional")
    oid, a, b, *_ = _con_trabajos(taller)
    mecanico_taller.empezar(taller, a, mec, momento=_m(0))
    v = orden_taller.ver(taller, oid, HOY)
    assert v["responsable"]["id"] == mec
    assert tablero_taller.historia_responsable(taller, oid)[-1]["por"] == v["responsable"]["nombre"]
    with pytest.raises(DatoNoValido, match="Ya tienes este trabajo en marcha"):
        mecanico_taller.empezar(taller, a, mec, momento=_m(5))
    mecanico_taller.empezar(taller, b, mec, momento=_m(20))  # el de antes se para solo
    tramos = taller.execute("SELECT trabajo_id, fin, motivo FROM trabajo_tiempo ORDER BY id").fetchall()
    assert [tuple(t) for t in tramos] == [(a, _m(20).isoformat(), "otro_trabajo"), (b, None, None)]
    # La base no deja dos relojes abiertos a la misma persona.
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("INSERT INTO trabajo_tiempo (trabajo_id, persona_id, inicio) VALUES (?, ?, ?)",
                       (a, mec, _m(21).isoformat()))
    # Otro mecánico puede ayudar en el mismo trabajo; el coche lo sigue llevando el primero.
    otro = _persona(taller, "profesional", 1)
    mecanico_taller.empezar(taller, b, otro, momento=_m(25))
    assert orden_taller.ver(taller, oid, HOY)["responsable"]["id"] == mec
    t = next(x for x in mecanico_taller.trabajos_de_orden(taller, oid, _m(30)) if x["id"] == b)
    assert len(t["en_marcha"]) == 2 and t["reales_min"] == 10 + 5


# --- Parar, corregir y terminar -------------------------------------------------------------------------------------

def test_ta15_parar_el_de_otro_pide_nota_y_corregir_la_hora_queda_apuntado(taller):
    mec, jefe = _persona(taller, "profesional"), _persona(taller, "admin")
    _, a, *_ = _con_trabajos(taller)
    with pytest.raises(DatoNoValido, match="ningún trabajo en marcha"):
        mecanico_taller.parar(taller, mec, mec, momento=_m(0))
    mecanico_taller.empezar(taller, a, mec, momento=_m(0))
    with pytest.raises(DatoNoValido, match="escribe por qué"):
        mecanico_taller.parar(taller, mec, jefe, momento=_m(200))
    with pytest.raises(DatoNoValido, match="entre la de empezar y ahora"):
        mecanico_taller.parar(taller, mec, jefe, nota="Se olvidó de parar", fin=_m(-5), momento=_m(200))
    with pytest.raises(DatoNoValido, match="entre la de empezar y ahora"):
        mecanico_taller.parar(taller, mec, jefe, nota="Se olvidó de parar", fin=_m(201), momento=_m(200))
    tramo = mecanico_taller.parar(taller, mec, jefe, nota="Se olvidó de parar al comer", fin=_m(50),
                                  momento=_m(200))
    f = taller.execute("SELECT * FROM trabajo_tiempo WHERE id = ?", (tramo,)).fetchone()
    assert (f["fin"], f["motivo"], f["parado_por"], f["nota"]) == (_m(50).isoformat(), "corregido", jefe,
                                                                    "Se olvidó de parar al comer")
    # Cerrado, no cambia ni se borra.
    with pytest.raises(sqlite3.IntegrityError, match="solo se cierra una vez"):
        taller.execute("UPDATE trabajo_tiempo SET fin = ? WHERE id = ?", (_m(60).isoformat(), tramo))
    with pytest.raises(sqlite3.IntegrityError, match="no se borran"):
        taller.execute("DELETE FROM trabajo_tiempo WHERE id = ?", (tramo,))
    # La base pide la nota de una corrección aunque se salte el módulo.
    mecanico_taller.empezar(taller, a, mec, momento=_m(210))
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("UPDATE trabajo_tiempo SET fin = ?, parado_por = ?, motivo = 'corregido' WHERE fin IS NULL",
                       (_m(215).isoformat(), jefe))


def test_ta15_terminar_para_los_relojes_y_no_se_deshace(taller):
    mec, otro = _persona(taller, "profesional"), _persona(taller, "profesional", 1)
    oid, a, b, *_ = _con_trabajos(taller)
    mecanico_taller.empezar(taller, a, mec, momento=_m(0))
    mecanico_taller.empezar(taller, a, otro, momento=_m(10))
    mecanico_taller.terminar(taller, a, mec, momento=_m(40))
    assert mecanico_taller.en_marcha(taller, mec) is None and mecanico_taller.en_marcha(taller, otro) is None
    assert {r["motivo"] for r in taller.execute("SELECT motivo FROM trabajo_tiempo")} == {"terminado"}
    with pytest.raises(DatoNoValido, match="ya está terminado"):
        mecanico_taller.empezar(taller, a, mec, momento=_m(45))
    with pytest.raises(DatoNoValido, match="ya está terminado"):
        mecanico_taller.terminar(taller, a, mec, momento=_m(45))
    with pytest.raises(sqlite3.IntegrityError, match="no se deshace"):
        taller.execute("UPDATE orden_trabajo SET terminado_en = NULL, terminado_por = NULL WHERE id = ?", (a,))
    t = next(x for x in mecanico_taller.trabajos_de_orden(taller, oid, _m(60)) if x["id"] == a)
    assert (t["previstas_min"], t["reales_min"], t["diferencia_min"]) == (60, 40 + 30, 10)


def test_ta15_si_la_orden_sale_del_taller_los_relojes_se_paran_solos(taller):
    mec = _persona(taller, "profesional")
    oid, a, *_ = _con_trabajos(taller)
    mecanico_taller.empezar(taller, a, mec, momento=_m(0))
    orden_taller.cambiar_estado(taller, oid, "esperando_piezas", mec, "Pastillas pedidas", momento=_m(15))
    f = taller.execute("SELECT fin, motivo, nota FROM trabajo_tiempo").fetchone()
    assert (f["fin"], f["motivo"]) == (_m(15).isoformat(), "estado") and "esperando piezas" in f["nota"]
    with pytest.raises(DatoNoValido, match="en el taller"):
        mecanico_taller.empezar(taller, a, mec, momento=_m(20))
    orden_taller.cambiar_estado(taller, oid, "en_taller", mec, momento=_m(60))
    mecanico_taller.empezar(taller, a, mec, momento=_m(61))


# --- Horas por trabajo y por mecánico -------------------------------------------------------------------------------

def test_ta15_horas_por_mecanico_reparte_lo_previsto_y_corta_al_periodo(taller):
    mec, otro = _persona(taller, "profesional"), _persona(taller, "profesional", 1)
    _, a, b, *_ = _con_trabajos(taller)
    # Ayer a última hora, el mecánico empieza las pastillas (1 h previstas) y sigue hoy.
    ayer = MOMENTO - timedelta(hours=10)  # 23:00 del día anterior
    mecanico_taller.empezar(taller, a, mec, momento=ayer)
    mecanico_taller.parar(taller, mec, mec, momento=ayer + timedelta(minutes=30))
    mecanico_taller.empezar(taller, a, mec, momento=_m(0))
    mecanico_taller.empezar(taller, a, otro, momento=_m(0))
    mecanico_taller.terminar(taller, a, mec, momento=_m(30))  # reales: 30 + 30 del mecánico, 30 del otro = 90
    mecanico_taller.empezar(taller, b, otro, momento=_m(40))  # en marcha, 0,5 h previstas
    h = mecanico_taller.horas(taller, HOY, HOY, _m(80))
    p = {x["id"]: x for x in h["personas"]}
    assert p[mec]["trabajadas_min"] == 30  # lo de ayer no entra en el periodo de hoy
    assert p[otro]["trabajadas_min"] == 30 + 40
    # 60 min previstos repartidos según el tiempo de cada uno en ese trabajo (60 y 30 de 90).
    assert (p[mec]["previstas_min"], p[mec]["reales_min"], p[mec]["diferencia_min"]) == (40, 60, 20)
    assert (p[otro]["previstas_min"], p[otro]["reales_min"], p[otro]["diferencia_min"]) == (20, 30, 10)
    assert h["total"]["previstas_min"] == 60 and h["total"]["reales_min"] == 90
    assert [t["id"] for t in h["terminados"]] == [a] and h["terminados"][0]["diferencia_min"] == 30
    marcha = h["en_marcha"]
    assert [(m["persona_id"], m["trabajo_id"], m["minutos"], m["pasado"]) for m in marcha] == [(otro, b, 40, True)]
    # Con el periodo de ayer a hoy, entra todo lo trabajado.
    p2 = {x["id"]: x for x in mecanico_taller.horas(taller, HOY - timedelta(days=1), HOY, _m(80))["personas"]}
    assert p2[mec]["trabajadas_min"] == 60
    with pytest.raises(DatoNoValido):
        mecanico_taller.horas(taller, HOY, HOY - timedelta(days=1))
    with pytest.raises(DatoNoValido):
        mecanico_taller.horas(taller, HOY - timedelta(days=100), HOY)


def test_ta15_un_trabajo_terminado_sin_tiempo_se_ve_y_no_reparte(taller):
    _, a, *_ = _con_trabajos(taller)
    mecanico_taller.terminar(taller, a, _persona(taller, "admin"), momento=_m(10))
    h = mecanico_taller.horas(taller, HOY, HOY, _m(20))
    assert h["terminados"][0]["sin_tiempo"] and h["total"]["previstas_min"] == 0


def test_el_tablero_del_mecanico_no_ensena_clientes_ni_importes(taller):
    mec = _persona(taller, "profesional")
    oid, a, *_ = _con_trabajos(taller)
    libre, *_ = _con_trabajos(taller, "0000AIU", cliente=2)
    mecanico_taller.empezar(taller, a, mec, momento=_m(0))
    t = mecanico_taller.tablero_mecanico(taller, mec, _m(25))
    assert t["en_marcha"]["trabajo_id"] == a and t["en_marcha"]["minutos"] == 25 and t["hoy_min"] == 25
    assert [o["id"] for o in t["mios"]] == [oid] and [o["id"] for o in t["sin_nadie"]] == [libre]
    texto = json.dumps(t, ensure_ascii=False)
    for c in taller.execute("SELECT nombre, apellidos, telefono FROM cliente WHERE id IN (1, 2)"):
        for dato in c:
            if dato:
                assert dato not in texto
    assert "cent" not in texto
    # Lo que ve en cada trabajo: previsto, real y si se puede empezar.
    trabajos = {x["id"]: x for x in t["mios"][0]["trabajos"]}
    assert trabajos[a]["previstas_min"] == 60 and trabajos[a]["reales_min"] == 25


# --- La API --------------------------------------------------------------------------------------------------------

def _http(monkeypatch, tmp_path, sector="taller", hora="09:00"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T{hora}")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    cab = {}
    for rol, n in (("admin", 0), ("recepcion", 0), ("profesional", 0), ("profesional", 1)):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchall()[n]
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol if not n else "otro"] = {"Authorization": "Bearer " + tok}
    return conn, http, cab


def test_api_cada_uno_su_reloj_y_el_jefe_de_taller_corrige(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    oid, a, b, *_ = _con_trabajos(conn)
    mec = _persona(conn, "profesional")
    r = http.post(f"/api/taller/trabajos/{a}/empezar", headers=cab["profesional"])
    assert r.status_code == 201, r.text
    assert r.json()["en_marcha"]["trabajo_id"] == a
    # Otro mecánico no para el reloj ajeno ni corrige horas; tampoco ve el tablero de otro.
    assert http.post("/api/taller/parar", headers=cab["otro"], json={"persona_id": mec, "nota": "x"}
                     ).status_code == 403
    assert http.post("/api/taller/parar", headers=cab["profesional"],
                     json={"nota": "Me olvidé", "fin": f"{DIA}T09:00:00"}).status_code == 403
    assert http.get(f"/api/taller/mecanico?persona_id={mec}", headers=cab["otro"]).status_code == 403
    assert http.get(f"/api/taller/mecanico?persona_id={mec}", headers=cab["recepcion"]).json()["en_marcha"]
    # El otro mecánico no termina un trabajo de un coche que no lleva ni ha tocado.
    assert http.post(f"/api/taller/trabajos/{a}/terminar", headers=cab["otro"]).status_code == 403
    # Recepción para el reloj del mecánico, con nota.
    assert http.post("/api/taller/parar", headers=cab["recepcion"], json={"persona_id": mec}).status_code == 400
    r = http.post("/api/taller/parar", headers=cab["recepcion"], json={"persona_id": mec, "nota": "Se fue a comer"})
    assert r.status_code == 200, r.text
    assert http.post(f"/api/taller/trabajos/{a}/terminar", headers=cab["profesional"]).status_code == 200
    assert http.get(f"/api/ordenes/{oid}/tiempos", headers=cab["otro"]).json()[0]["terminado_en"]
    accesos = conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE cliente_id = 1 AND accion = 'cambiar'"
                           ).fetchone()[0]
    assert accesos >= 2


def test_api_las_horas_solo_las_ve_el_jefe_de_taller(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    _con_trabajos(conn)
    for rol in ("recepcion", "profesional"):
        assert http.get("/api/taller/horas", headers=cab[rol]).status_code == 403, rol
    r = http.get("/api/taller/horas", headers=cab["admin"])
    assert r.status_code == 200 and r.json()["desde"] == DIA  # lunes: la semana empieza hoy
    assert http.get("/api/taller/horas?desde=ayer", headers=cab["admin"]).status_code == 400


def test_api_otro_sector_y_la_pantalla_grande_no_tienen_relojes(monkeypatch, tmp_path):
    _, http, cab = _http(monkeypatch, tmp_path, "peluqueria")
    for metodo, ruta in (("GET", "/api/taller/mecanico"), ("GET", "/api/taller/horas"),
                         ("POST", "/api/taller/parar"), ("POST", "/api/taller/trabajos/1/empezar")):
        assert http.request(metodo, ruta, headers=cab["admin"], json={}).status_code == 403, ruta
    _, http, cab = _http(monkeypatch, tmp_path)
    pantalla = {"Authorization": "Bearer " + http.post("/api/taller/pantalla", headers=cab["recepcion"]
                                                       ).json()["token"]}
    for metodo, ruta in (("GET", "/api/taller/mecanico"), ("GET", "/api/taller/horas"),
                         ("POST", "/api/taller/parar")):
        assert http.request(metodo, ruta, headers=pantalla, json={}).status_code == 403, ruta


# --- Demo y web -----------------------------------------------------------------------------------------------------

def test_la_demo_trae_tiempos_uno_en_marcha_pasado_y_terminados_por_encima_y_por_debajo(tmp_path):
    conn = db.abrir(":memory:")
    ahora = datetime(2026, 12, 11, 10, 0)
    demo.crear_demo_completa(conn, "taller", ahora=ahora, carpeta_archivos=tmp_path)
    h = mecanico_taller.horas(conn, (ahora - timedelta(days=30)).date(), ahora.date(), ahora)
    assert any(m["pasado"] for m in h["en_marcha"])
    difs = [t["diferencia_min"] for t in h["terminados"]]
    assert any(d > 0 for d in difs) and any(d < 0 for d in difs)
    assert conn.execute("SELECT COUNT(*) FROM trabajo_tiempo WHERE motivo = 'estado'").fetchone()[0] >= 1
    # Lo de T5 y T6 sigue cuadrando.
    for (oid,) in conn.execute("SELECT orden_id FROM orden_entrega"):
        assert orden_taller.verificar_entrega(conn, oid)
    assert tablero_taller.tablero(conn, ahora)["con_retraso"] >= 1
    for (oid,) in conn.execute("SELECT orden_id FROM recepcion WHERE firmado_en IS NOT NULL"):
        assert recepcion.verificar(conn, oid, Path(tmp_path))


def test_la_web_tiene_el_tablero_del_mecanico_y_las_horas():
    js = (Path(app_mod.__file__).parent / "web" / "app.js").read_text(encoding="utf-8")
    for trozo in ("async function pintaMecanico(", "async function pintaHoras(", "function dialogoParar(",
                  "/api/taller/mecanico", "/api/taller/horas?desde=", "/api/taller/parar", "/empezar`", "/terminar`",
                  '"Mi trabajo"', '"Horas"', '"Empezar"', '"Parar"', '"Terminar"', "Se pierden"):
        assert trozo in js, trozo
