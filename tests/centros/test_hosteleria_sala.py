"""Hostelería, reservas y sala (25/12/2026; H3: HO21 a HO23). Todo inventado.

Lo que más importa: que la alergia que avisa una mesa llegue a la carta de verdad, que no se dé la misma mesa dos veces
y que los datos de quien reserva se borren cuando toca.
"""

import re
from datetime import datetime

import pytest
from centros import app as app_mod
from centros import carta, cocina, perfiles, sala
from centros.errores import Conflicto, DatoNoValido, NoEncontrado
from test_hosteleria import AHORA, bar, ing, plato, web  # noqa: F401 (los dos centros de prueba)

HOY, MANANA = "2027-02-10", "2027-02-11"
COMIDA, CENA = 1, 2


@pytest.fixture
def local(bar):  # noqa: F811
    """Comedor con cuatro mesas en fila (A, B, C y D: 2, 2, 4 y 6) y terraza con una de 4."""
    z, t = sala.guardar_zona(bar, AHORA, "Comedor"), sala.guardar_zona(bar, AHORA, "Terraza")
    a = sala.guardar_mesa(bar, AHORA, {"zona_id": z, "nombre": "A", "plazas": 2})
    b = sala.guardar_mesa(bar, AHORA, {"zona_id": z, "nombre": "B", "plazas": 2, "juntas": [a]})
    c = sala.guardar_mesa(bar, AHORA, {"zona_id": z, "nombre": "C", "plazas": 4, "juntas": [b]})
    d = sala.guardar_mesa(bar, AHORA, {"zona_id": z, "nombre": "D", "plazas": 6})
    e = sala.guardar_mesa(bar, AHORA, {"zona_id": t, "nombre": "E", "plazas": 4})
    return {"conn": bar, "z": z, "t": t, "a": a, "b": b, "c": c, "d": d, "e": e}


def reserva(conn, reserva_id=None, **mas):
    datos = {"fecha": MANANA, "servicio_id": COMIDA, "hora": "14:00", "personas": 2, "nombre": "Nora Ficticia",
             "telefono": "600000001", **mas}
    return sala.guardar(conn, 3, AHORA, datos, reserva_id)


def una(conn, i, fecha=MANANA, ahora=AHORA):
    return next(r for r in sala.dia(conn, fecha, ahora)["reservas"] if r["id"] == i)


# ---------- mesas ----------


def test_propone_la_mesa_que_menos_sitio_pierde_y_luego_las_que_se_juntan(local):
    conn = local["conn"]

    def ops(n, **mas):
        return [o["mesas"] for o in sala.proponer(conn, MANANA, COMIDA, "14:00", n, **mas)]

    assert ops(2)[0] == [local["a"]] and ops(3)[0] == [local["c"]] and ops(5) == [[local["d"]]]
    assert ops(4, zona_id=local["t"]) == [[local["e"]]]
    assert ops(7) == [[local["a"], local["b"], local["c"]]]  # A y C se tocan a través de B
    assert ops(9) == []
    reserva(conn, mesas=[local["b"]])
    assert ops(7) == []  # sin B, A y C no se pueden juntar


def test_una_mesa_no_se_da_dos_veces_a_la_vez(local):
    conn, m = local["conn"], [local["a"]]
    i = reserva(conn, hora="13:00", mesas=m)["id"]
    with pytest.raises(Conflicto, match="A ya está dada a las 13:00"):
        reserva(conn, hora="14:59", mesas=m)
    reserva(conn, hora="15:00", mesas=m)  # la estancia es de dos horas
    reserva(conn, i, hora="13:00", personas=3, mesas=m)  # cambiarla no choca consigo misma
    reserva(conn, hora="13:00", mesas=m, fecha="2027-02-12")
    sala.mover(conn, 3, AHORA, i, "anulada")
    j = reserva(conn, hora="13:00", mesas=m)["id"]
    sala.mover(conn, 3, AHORA, i, "reservada")  # vuelve, pero su mesa ya es de otros
    assert una(conn, i)["mesas"] == [] and una(conn, j)["mesas"] == m


def test_solo_se_juntan_las_que_se_tocan(local):
    conn = local["conn"]
    with pytest.raises(DatoNoValido, match="no se pueden juntar"):
        reserva(conn, mesas=[local["a"], local["c"]])
    r = reserva(conn, personas=9, mesas=[local["a"], local["b"], local["c"]])
    assert "caben 8" in r["aviso"]
    with pytest.raises(DatoNoValido, match="misma zona"):
        sala.guardar_mesa(conn, AHORA, {"zona_id": local["t"], "nombre": "F", "plazas": 2, "juntas": [local["a"]]})
    with pytest.raises(Conflicto, match="reservas por delante"):
        sala.guardar_mesa(conn, AHORA, {"zona_id": local["z"], "nombre": "A", "plazas": 2, "activo": False}, local["a"])
    with pytest.raises(Conflicto, match="reservas por delante"):
        sala.guardar_zona(conn, AHORA, "Comedor", False, local["z"])


def test_cada_servicio_a_sus_horas_y_sus_dias(local):
    conn = local["conn"]
    for mas in ({"hora": "12:59"}, {"hora": "15:31"}, {"fecha": "2027-02-09"}, {"fecha": "2027-02-30"}, {"personas": 0},
                {"nombre": " "}, {"telefono": "123"}, {"alergias": [15]}, {"hora": "25:00"}):
        with pytest.raises(DatoNoValido):
            reserva(conn, **mas)
    sala.guardar_servicio(conn, {"nombre": "Comida", "desde": "13:00", "hasta": "15:30", "estancia_min": 120,
                                 "dias": [4, 5, 6]}, COMIDA)
    with pytest.raises(DatoNoValido, match="no hay comida"):
        reserva(conn)  # mañana es jueves
    assert [s["nombre"] for s in sala.dia(conn, MANANA, AHORA)["servicios"]] == ["Cena"]


# ---------- la vida de una reserva ----------


def test_de_la_lista_de_espera_a_la_mesa(local):
    conn = local["conn"]
    with pytest.raises(DatoNoValido, match="lista de espera"):
        reserva(conn, espera=True, mesas=[local["a"]])
    i = reserva(conn, espera=True)["id"]
    s = sala.dia(conn, MANANA, AHORA)["servicios"][0]
    assert (s["reservas"], s["personas"], s["espera"], s["plazas"]) == (0, 0, 1, 18)
    assert reserva(conn, i, mesas=[local["a"]])["aviso"] is None
    r = una(conn, i)
    assert r["estado"] == "reservada" and [p["que"] for p in r["pasos"]][-1] == "Sale de la lista de espera"


def test_confirmar_la_vispera_y_volver_a_preguntar_si_cambia(local):
    conn = local["conn"]
    i = reserva(conn, nombre="Nora")["id"]
    assert sala.hoy(conn, AHORA)["por_avisar"] == 1
    m = una(conn, i)["mensaje"]
    assert "Nora" in m and "11/02 a las 14:00" in m and "mesa para 2" in m and "Bar de prueba" in m
    sala.avisar(conn, 3, AHORA, i)
    assert sala.hoy(conn, AHORA)["por_avisar"] == 0
    sala.mover(conn, 3, AHORA, i, "confirmada")
    reserva(conn, i, personas=3)
    assert una(conn, i)["estado"] == "confirmada"
    reserva(conn, i, personas=3, hora="14:30")
    assert una(conn, i)["estado"] == "reservada" and una(conn, i)["avisada_en"] is None


def test_no_se_sienta_a_nadie_de_manana_ni_se_salta_pasos(local):
    conn = local["conn"]
    i = reserva(conn)["id"]
    with pytest.raises(DatoNoValido, match="todavía no ha llegado"):
        sala.mover(conn, 3, AHORA, i, "sentada")
    with pytest.raises(Conflicto):
        sala.mover(conn, 3, AHORA, i, "terminada")
    j = reserva(conn, fecha=HOY, hora="12:10", sentar=True)["id"]  # llega sin reserva, antes de la hora
    assert (una(conn, j, HOY)["estado"], una(conn, j, HOY)["origen"]) == ("sentada", "local")
    sala.mover(conn, 3, AHORA, j, "terminada")
    with pytest.raises(Conflicto, match="cerrada"):
        reserva(conn, j, fecha=HOY)


# ---------- alergias y datos ----------


def test_la_alergia_de_la_mesa_se_cruza_con_la_carta_de_ahora(local):
    conn = local["conn"]
    q, s = ing(conn, "Queso", [{"codigo": 7}]), ing(conn, "Salsa nueva")
    plato(conn, "Tosta", [{"ingrediente_id": q, "cantidad_d": 100}])
    plato(conn, "Pasta", [{"ingrediente_id": s, "cantidad_d": 100}])
    i = reserva(conn, alergias=[7, 7])["id"]
    assert una(conn, i)["alergias"] == [{"codigo": 7, "nombre": "Leche"}]
    assert {p["nombre"]: p["estado"] for p in sala.alergias_de(conn, i)["platos"]} == {
        "Tosta": "lleva", "Pasta": "preguntar"}
    carta.poner_alergenos(conn, 1, AHORA, q, [])
    assert {p["nombre"]: p["estado"] for p in sala.alergias_de(conn, i)["platos"]}["Tosta"] == "no_lleva"
    with pytest.raises(DatoNoValido, match="ninguna alergia"):
        sala.alergias_de(conn, reserva(conn, hora="15:00")["id"])


def test_los_datos_se_borran_a_los_dias_que_diga_el_local(local):
    """RGPD, art. 9: una alergia es un dato de salud. No se queda para siempre porque alguien cenara una vez."""
    conn = local["conn"]
    i = reserva(conn, nota="Cumpleaños", alergias=[7], mesas=[local["a"]])["id"]
    assert sala.borrar_pasadas(conn, "2027-02-18T10:00:00") == 0  # día 11 más siete
    assert sala.borrar_pasadas(conn, "2027-02-19T00:01:00") == 1
    r = una(conn, i)
    assert (r["nombre"], r["telefono"], r["nota"], r["alergias"], r["mensaje"]) == (None, None, None, [], None)
    assert r["personas"] == 2 and r["mesas"] == [local["a"]]  # cuánta gente vino, sí
    texto = "\n".join(conn.iterdump())
    assert "Nora Ficticia" not in texto and "600000001" not in texto and "Cumpleaños" not in texto
    with pytest.raises(Conflicto):
        reserva(conn, i, fecha="2027-02-20")
    with pytest.raises(Conflicto):
        sala.mover(conn, 3, AHORA, i, "anulada")
    for d in (0, 91):
        with pytest.raises(DatoNoValido):
            sala.poner_borrado(conn, d)


# ---------- grupos ----------


def _menu(conn):
    q = ing(conn, "Queso", [{"codigo": 7}])
    t = ing(conn, "Tomate", [])
    a = plato(conn, "Tabla de quesos", [{"ingrediente_id": q, "cantidad_d": 100}])
    b = plato(conn, "Ensalada", [{"ingrediente_id": t, "cantidad_d": 100}], en_carta=False)
    return sala.guardar_menu(conn, "Grupo", 3000, [a, b])


def test_el_menu_cerrado_dice_que_choca_con_las_alergias(local):
    conn = local["conn"]
    i = reserva(conn, personas=12, menu_id=_menu(conn), alergias=[7])["id"]
    ps = {p["nombre"]: p["choca"] for p in una(conn, i)["menu"]["platos"]}
    assert ps == {"Tabla de quesos": ["Leche"], "Ensalada": []}  # también lo que no está en la carta
    with pytest.raises(DatoNoValido, match="platos del menú"):
        sala.guardar_menu(conn, "Vacío", 100, [])


@pytest.mark.parametrize(("personas", "encargo", "toca"), [(40, True, False), (41, True, True), (60, False, False)])
def test_comida_testigo_en_encargos_de_mas_de_cuarenta(local, personas, encargo, toca):
    """RD 1086/2020, art. 30.8.e: «Por encargo para grupos o eventos de más de 40 personas»."""
    conn = local["conn"]
    i = reserva(conn, fecha=HOY, personas=personas, encargo=encargo, menu_id=_menu(conn))["id"]
    assert una(conn, i, HOY)["testigo"]["toca"] is toca
    assert len(sala.hoy(conn, AHORA)["testigos"]) == int(toca)
    if toca:
        for p, faltan in (("ensalada", ["Tabla de quesos"]), ("Tabla de quesos", [])):
            cocina.guardar_testigo(conn, 3, AHORA, p, "Grupo de 41", 100, "nevera", i)
            assert una(conn, i, HOY)["testigo"]["faltan"] == faltan
        assert sala.hoy(conn, AHORA)["testigos"] == []


def test_la_senal_y_el_precio_acordado(local):
    conn = local["conn"]
    m = _menu(conn)
    i = reserva(conn, menu_id=m, senal_cent=20000)["id"]
    sala.cobrar_senal(conn, 3, AHORA, i)
    with pytest.raises(Conflicto):
        sala.cobrar_senal(conn, 3, AHORA, i)
    p = [x["id"] for x in sala.menus(conn)[0]["platos"]]
    sala.guardar_menu(conn, "Grupo", 3500, p, menu_id=m)
    reserva(conn, i, menu_id=m, senal_cent=20000, personas=5)
    r = una(conn, i)
    assert r["menu_precio_cent"] == 3000 and r["senal_en"]  # lo que se habló, y la señal sigue cobrada
    reserva(conn, i, menu_id=m, senal_cent=30000, personas=5)
    assert una(conn, i)["senal_en"] is None  # otra señal: hay que volver a decir que se cobró
    with pytest.raises(DatoNoValido):
        sala.cobrar_senal(conn, 3, AHORA, reserva(conn, hora="15:00")["id"])
    with pytest.raises(NoEncontrado):
        cocina.guardar_testigo(conn, 3, AHORA, "Ensalada", "Grupo", 100, "nevera", 999)


# ---------- por la API ----------


def test_quien_abre_y_quien_no_cada_puerta_de_la_sala(web):  # noqa: F811
    from test_permisos_rutas import tabla

    c, cab, _ = web
    rutas = {k: q for k, (m, q) in tabla().items() if m == "sala"}
    assert len(rutas) == 18
    cuerpos = {"servicios": {"nombre": "Uno", "desde": "10:00", "hasta": "12:00", "estancia_min": 60, "dias": [1]},
               "zonas": {"nombre": "Uno"}, "mesas": {"zona_id": 1, "nombre": "Z", "plazas": 2},
               "menus": {"nombre": "Uno", "precio_cent": 1, "platos": [1]}, "ajustes": {"dias": 7}}
    for clave, quien in rutas.items():
        metodo, ruta = clave.split(" ")
        url = re.sub(r"\{\w+\}", "1", ruta) + "?fecha=2027-02-11&servicio_id=1&hora=14:00&personas=2"
        cuerpo = cuerpos.get(ruta.split("/")[3], {}) if metodo != "GET" else None
        r = c.request(metodo, url, headers=cab["profesional"], json=cuerpo)
        assert (r.status_code == 403) == (quien != "todos"), (clave, r.status_code)
        assert c.request(metodo, url, json=cuerpo).status_code in (401, 422), clave
    assert c.put("/api/sala/ajustes", headers=cab["recepcion"], json={"dias": 7}).status_code == 403


def test_la_demo_ensena_la_sala(web):  # noqa: F811
    c, cab, conn = web
    h = c.get("/api/hoy", headers=cab["profesional"]).json()["hosteleria"]["sala"]
    assert len(h["servicios"]) == 2 and h["con_alergias"] and h["testigos"][0]["faltan"] == 4
    d = c.get("/api/sala/dia", headers=cab["profesional"]).json()
    assert {"reservada", "espera"} <= {r["estado"] for r in d["reservas"]}
    assert any(not r["mesas"] for r in d["reservas"])
    viejas = conn.execute("SELECT COUNT(*), COUNT(nombre) FROM sala_reserva WHERE fecha < '2027-02-03'").fetchone()
    assert viejas[0] > 30 and viejas[1] == 0


def test_la_sala_no_se_abre_en_otro_sector():
    assert all("sala" not in perfiles.cargar(s).modulos for s in perfiles.sectores())


# ---------- repaso del 25/12 (tanda de las 17:20) ----------


def test_un_servicio_con_reservas_no_se_quita_ni_pierde_ese_dia(local):
    """Si se quita, la reserva deja de verse en la pantalla y la gente llega igual."""
    conn = local["conn"]
    s = {"nombre": "Comida", "desde": "13:00", "hasta": "15:30", "estancia_min": 120, "dias": [0, 1, 2, 3, 4, 5, 6]}
    i = reserva(conn, espera=True)["id"]  # jueves, y también cuenta quien espera
    for mal in ({"activo": False}, {"dias": [4, 5, 6]}):
        with pytest.raises(Conflicto, match="11/02"):
            sala.guardar_servicio(conn, s | mal, COMIDA, AHORA)
    sala.guardar_servicio(conn, s | {"dias": [3, 4, 5]}, COMIDA, AHORA)  # el jueves sigue
    sala.mover(conn, 3, AHORA, i, "anulada")
    sala.guardar_servicio(conn, s | {"activo": False}, COMIDA, AHORA)


def test_pasar_una_reserva_a_la_lista_de_espera(local):
    conn = local["conn"]
    i = reserva(conn, mesas=[local["a"]])["id"]
    reserva(conn, i, espera=True)
    r = una(conn, i)
    assert (r["estado"], r["mesas"], r["pasos"][-1]["que"]) == ("espera", [], "En lista de espera")
    j = reserva(conn, fecha=HOY, hora="13:00", sentar=True)["id"]
    with pytest.raises(DatoNoValido, match="sentados"):
        reserva(conn, j, fecha=HOY, hora="13:00", espera=True)
    with pytest.raises(DatoNoValido, match="sentados"):
        reserva(conn, j, fecha=MANANA, hora="13:00")


def test_una_mesa_con_gente_no_se_ofrece_aunque_se_haya_pasado_su_hora(local):
    conn, m = local["conn"], [local["a"]]
    i = reserva(conn, fecha=HOY, hora="13:00", sentar=True, mesas=m)["id"]
    tarde = f"{HOY}T15:20:00"  # llevan dos horas y veinte, y la estancia es de dos

    def libres(hora, ahora):
        return [o["mesas"] for o in sala.proponer(conn, HOY, COMIDA, hora, 2, ahora=ahora)]

    assert m not in libres("15:20", tarde) and m in libres("21:00", tarde)
    datos = {"fecha": HOY, "servicio_id": COMIDA, "hora": "15:20", "personas": 2, "nombre": "Otra", "sentar": True,
             "mesas": m}
    with pytest.raises(Conflicto, match="sigue ocupada"):
        sala.guardar(conn, 3, tarde, datos)
    sala.mover(conn, 3, tarde, i, "terminada")
    assert m in libres("15:20", tarde)
    sala.guardar(conn, 3, tarde, datos)


def test_cambiar_una_senal_cobrada_deja_escrito_cuanto_se_cobro(local):
    conn = local["conn"]
    i = reserva(conn, senal_cent=20000)["id"]
    sala.cobrar_senal(conn, 3, AHORA, i)
    reserva(conn, i, senal_cent=30000)
    r = una(conn, i)
    assert r["senal_en"] is None
    assert any("200,00 €" in p["que"] and "300,00 €" in p["que"] for p in r["pasos"])


def test_un_plato_sin_receta_en_un_menu_de_grupo_manda_preguntar(local):
    """La pantalla diría «Ninguno de los 14» de un plato del que no se sabe nada."""
    conn = local["conn"]
    m = sala.guardar_menu(conn, "Grupo", 3000, [plato(conn, "Tarta de la casa", [], en_carta=False)])
    p = una(conn, reserva(conn, personas=12, menu_id=m, alergias=[7])["id"])["menu"]["platos"][0]
    assert p["sin_revisar"] == ["su receta"] and p["choca"] == []


def test_no_se_sientan_dos_grupos_en_la_misma_mesa(local):
    """Repaso del 25/12/2026: con los de las 13:00 sin marcar como idos, se podía sentar encima a los de las 15:00, y el
    plano enseñaba las alergias de unos para todos."""
    conn, m, hoy = local["conn"], [local["a"]], AHORA[:10]

    def a_las(ahora, **mas):
        datos = {"fecha": hoy, "servicio_id": COMIDA, "personas": 2, "nombre": "Nora Ficticia", "mesas": m, **mas}
        return sala.guardar(conn, 3, f"{hoy}T{ahora}:00", datos)["id"]

    uno, dos = a_las("11:00", hora="13:00"), a_las("11:00", hora="15:00")
    sala.mover(conn, 3, f"{hoy}T13:05:00", uno, "sentada")
    with pytest.raises(Conflicto, match="siguen sentados los de las 13:00"):
        sala.mover(conn, 3, f"{hoy}T15:05:00", dos, "sentada")
    sala.mover(conn, 3, f"{hoy}T15:06:00", uno, "terminada")
    sala.mover(conn, 3, f"{hoy}T15:07:00", dos, "sentada")
    with pytest.raises(Conflicto, match="siguen sentados los de las 15:00"):  # volver atrás tampoco
        sala.mover(conn, 3, f"{hoy}T15:08:00", uno, "sentada")


def test_quien_se_sienta_antes_de_su_hora_ya_ocupa_la_mesa(local):
    conn, m, hoy = local["conn"], [local["a"]], AHORA[:10]
    datos = {"fecha": hoy, "servicio_id": COMIDA, "personas": 2, "nombre": "Nora Ficticia", "mesas": m}
    i = sala.guardar(conn, 3, AHORA, {**datos, "hora": "15:30"})["id"]
    sala.mover(conn, 3, f"{hoy}T13:00:00", i, "sentada")
    libres = [x for o in sala.proponer(conn, hoy, COMIDA, "13:15", 2, ahora=f"{hoy}T13:15:00") for x in o["mesas"]]
    assert local["a"] not in libres
    with pytest.raises(Conflicto):
        sala.guardar(conn, 3, f"{hoy}T13:15:00", {**datos, "hora": "13:15", "sentar": True})


def test_los_datos_se_borran_aunque_nadie_abra_las_reservas(local):
    """Repaso del 25/12: la pantalla dice «se borran solos» y solo pasaba al abrirla."""
    conn = local["conn"]
    i = reserva(conn, nota="Cumpleaños", alergias=[7], mesas=[local["a"]])["id"]
    app = app_mod.crear_app(conn)
    assert app_mod.borrar_lo_caducado(app, datetime(2027, 2, 18, 10))["reservas"] == 0
    assert app_mod.borrar_lo_caducado(app, datetime(2027, 2, 19, 0, 1))["reservas"] == 1
    assert una(conn, i)["nombre"] is None
