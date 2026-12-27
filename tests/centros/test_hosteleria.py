"""Hostelería (24/12/2026): carta con alérgenos, coste por plato y registros de cocina (HO1 a HO7 y HO12 a HO17).

Cada límite se prueba con su artículo (`servicios/hosteleria/normativa.md`). Lo que más importa: que nada sin revisar
pase por bueno, que un plato no pueda esconder lo que lleva, que la carta diga siempre lo último y que lo apuntado en
cocina no se cambie. Todo inventado.
"""

import re
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import carta, cocina, db, demo, hosteleria_demo, perfiles
from centros.errores import Conflicto, DatoNoValido
from fastapi.testclient import TestClient

AHORA = "2027-02-10T11:00:00"
PINES = {"admin": ("Laura", "2580"), "recepcion": ("Sara", "3691"), "profesional": ("Diego", "7395")}


@pytest.fixture
def bar(con_hosteleria):
    conn = db.abrir()
    perfiles.iniciar_centro(
        conn, "hosteleria", "Bar de prueba", [perfiles.PersonaAlta(**p) for p in hosteleria_demo.EQUIPO]
    )
    yield conn
    conn.close()


def ing(conn, nombre, alergenos=None, precio=None, unidad="g", cuando=AHORA):
    n = carta.crear_ingrediente(conn, 1, cuando, nombre, unidad)
    if precio:
        carta.poner_precio(conn, 1, cuando, n, "Proveedor A", "Bolsa", precio[0] * 10, precio[1], cuando[:10])
    if alergenos is not None:
        carta.poner_alergenos(conn, 1, cuando, n, alergenos)
    return n


def plato(conn, nombre, lineas, plato_id=None, **mas):
    datos = {
        "nombre": nombre,
        "tipo": "plato",
        "categoria": "Entrantes",
        "rinde_d": 10,
        "precio_cent": 1100,
        "en_carta": True,
        "lineas": lineas,
        "puede": [],
        **mas,
    }
    return carta.guardar_plato(conn, 1, AHORA, datos, plato_id)


def en_carta(conn, nombre):
    return next(p for p in carta.version(conn)["platos"] if p["nombre"] == nombre)


def codigos(p):
    return [a["codigo"] for a in p["lleva"]]


# ---------- alérgenos ----------


def test_los_catorce_son_los_del_anexo_ii():
    """Reglamento (UE) 1169/2011, anexo II: catorce puntos, con los cereales y los frutos de cáscara uno a uno."""
    norma = (Path(__file__).resolve().parents[2] / "servicios" / "hosteleria" / "normativa.md").read_text("utf-8")
    anexo = norma[norma.index("SUSTANCIAS O PRODUCTOS QUE CAUSAN") :]
    puntos = dict(re.findall(r"^> (\d+)\. (.+)$", anexo, re.M)[:14])
    assert sorted(map(int, puntos)) == sorted(carta.ALERGENOS) == list(range(1, 15))
    raiz = {
        1: "gluten",
        2: "Crustáceos",
        3: "Huevos",
        4: "Pescado",
        5: "Cacahuetes",
        6: "Soja",
        7: "Leche",
        8: "Frutos de cáscara",
        9: "Apio",
        10: "Mostaza",
        11: "sésamo",
        12: "sulfitos",
        13: "Altramuces",
        14: "Moluscos",
    }
    for c, palabra in raiz.items():
        assert palabra in puntos[str(c)] and palabra.lower() in carta.ALERGENOS[c]["nombre"].lower()
    for cual in carta.CEREALES:
        assert cual in puntos["1"]
    for cual in carta.FRUTOS:
        assert cual in puntos["8"]


def test_un_ingrediente_nuevo_sale_sin_revisar_y_nunca_sin_alergenos(bar):
    plato(bar, "Ensalada", [{"ingrediente_id": ing(bar, "Salsa nueva"), "cantidad_d": 100}])
    assert en_carta(bar, "Ensalada")["sin_revisar"] == ["Salsa nueva"]
    assert carta.consulta(bar, [7])["platos"][0]["estado"] == "preguntar"


def test_hay_que_decir_que_cereal_o_que_fruto(bar):
    """RD 126/2015, art. 4.1.b: referencia clara a la sustancia según figura en el anexo II."""
    n = ing(bar, "Harina")
    with pytest.raises(DatoNoValido, match="di cuál"):
        carta.poner_alergenos(bar, 1, AHORA, n, [{"codigo": 1}])
    with pytest.raises(DatoNoValido, match="no está en el anexo"):
        carta.poner_alergenos(bar, 1, AHORA, n, [{"codigo": 1, "cuales": ["maíz"]}])
    carta.poner_alergenos(bar, 1, AHORA, n, [{"codigo": 1, "cuales": ["trigo", "centeno"]}])
    assert carta.ingredientes(bar)[0]["alergenos"][0]["cuales"] == ["trigo", "centeno"]


def test_el_plato_hereda_de_ingredientes_y_elaboraciones(bar):
    leche = ing(bar, "Leche", [{"codigo": 7}], (1000, 100))
    harina = ing(bar, "Harina", [{"codigo": 1, "cuales": ["trigo"]}], (1000, 80))
    jamon = ing(bar, "Jamón", [], (1000, 3000))
    bechamel = carta.guardar_plato(
        bar,
        1,
        AHORA,
        {
            "nombre": "Bechamel",
            "tipo": "elaboracion",
            "unidad": "g",
            "rinde_d": 10000,
            "lineas": [{"ingrediente_id": leche, "cantidad_d": 9000}, {"ingrediente_id": harina, "cantidad_d": 1000}],
        },
    )
    masa = carta.guardar_plato(
        bar,
        1,
        AHORA,
        {
            "nombre": "Masa",
            "tipo": "elaboracion",
            "unidad": "g",
            "rinde_d": 10000,
            "lineas": [{"elaboracion_id": bechamel, "cantidad_d": 10000}],
        },
    )
    plato(
        bar, "Croquetas", [{"elaboracion_id": masa, "cantidad_d": 2000}, {"ingrediente_id": jamon, "cantidad_d": 300}]
    )
    p = en_carta(bar, "Croquetas")
    assert codigos(p) == [1, 7] and p["lleva"][0]["cuales"] == ["trigo"] and p["lleva"][1]["de"] == ["Leche"]
    # Cambia el ingrediente y la carta cambia sola, dos recetas más arriba.
    carta.poner_alergenos(bar, 1, AHORA, leche, [])
    assert codigos(en_carta(bar, "Croquetas")) == [1]
    # Una elaboración no puede acabar dentro de sí misma, ni dando la vuelta.
    with pytest.raises(DatoNoValido, match="a sí misma"):
        carta.guardar_plato(
            bar,
            1,
            AHORA,
            {
                "nombre": "Bechamel",
                "tipo": "elaboracion",
                "unidad": "g",
                "rinde_d": 10000,
                "lineas": [{"elaboracion_id": masa, "cantidad_d": 10}],
            },
            bechamel,
        )
    assert len(carta.ver_plato(bar, bechamel)["lineas"]) == 2


def test_puede_contener_va_aparte_y_con_motivo(bar):
    n = ing(bar, "Lechuga", [])
    with pytest.raises(DatoNoValido, match="motivo"):
        plato(bar, "Ensalada", [{"ingrediente_id": n, "cantidad_d": 900}], puede=[{"codigo": 8, "motivo": ""}])
    plato(
        bar,
        "Ensalada",
        [{"ingrediente_id": n, "cantidad_d": 900}],
        puede=[{"codigo": 8, "motivo": "Se corta en la mesa de los postres"}],
    )
    p = en_carta(bar, "Ensalada")
    assert not p["lleva"] and p["puede"][0]["motivos"] == ["Se corta en la mesa de los postres"]
    assert carta.consulta(bar, [8])["platos"][0]["estado"] == "puede"
    assert carta.consulta(bar, [7])["platos"][0]["estado"] == "no_lleva"


def test_lo_que_se_sabe_que_lleva_manda_sobre_lo_que_falta(bar):
    a, b = ing(bar, "Queso", [{"codigo": 7}]), ing(bar, "Salsa")
    plato(bar, "Tosta", [{"ingrediente_id": a, "cantidad_d": 100}, {"ingrediente_id": b, "cantidad_d": 100}])
    assert carta.consulta(bar, [7])["platos"][0]["estado"] == "lleva"
    assert carta.consulta(bar, [9])["platos"][0]["estado"] == "preguntar"
    for malas in ([], [15], [0]):
        with pytest.raises(DatoNoValido):
            carta.consulta(bar, malas)


def test_cambiar_de_proveedor_obliga_a_revisar(bar):
    n = ing(bar, "Salsa brava", [{"codigo": 9}], (2000, 940))
    plato(bar, "Bravas", [{"ingrediente_id": n, "cantidad_d": 600}])
    assert not carta.poner_precio(bar, 1, AHORA, n, "proveedor a", "Cubo", 20000, 990, AHORA[:10])["revisar"]
    assert codigos(en_carta(bar, "Bravas")) == [9]
    assert carta.poner_precio(bar, 1, AHORA, n, "Proveedor B", "Cubo", 20000, 900, AHORA[:10])["revisar"]
    p = en_carta(bar, "Bravas")
    assert not p["lleva"] and p["sin_revisar"] == ["Salsa brava"]
    i = carta.ingredientes(bar)[0]
    assert i["alergenos"] == [] and [a["codigo"] for a in i["antes"]] == [9]


def test_cada_cambio_de_la_carta_deja_una_version_que_no_se_toca(bar):
    """RD 126/2015, art. 6.5.a.2.º: el registro escrito o electrónico del local."""
    n = ing(bar, "Tomate", [], (1000, 220))
    assert carta.version(bar) is None
    p = plato(bar, "Tomate aliñado", [{"ingrediente_id": n, "cantidad_d": 2000}])
    plato(bar, "Tomate aliñado", [{"ingrediente_id": n, "cantidad_d": 2500}], p)  # la cantidad no se ve en la carta
    assert [v["numero"] for v in carta.versiones(bar)] == [1]
    plato(bar, "Tomate aliñado", [{"ingrediente_id": n, "cantidad_d": 2500}], p, precio_cent=1200)
    plato(bar, "Tomate aliñado", [{"ingrediente_id": n, "cantidad_d": 2500}], p, precio_cent=1200, en_carta=False)
    assert [v["que"] for v in carta.versiones(bar)] == [
        "Sale Tomate aliñado",
        "Tomate aliñado pasa de 11,00 € a 12,00 €",
        "Entra Tomate aliñado",
    ]
    assert carta.version(bar, 1)["platos"][0]["precio_cent"] == 1100 and carta.version(bar)["platos"] == []
    for sql in (
        "UPDATE carta_version SET que = 'x'",
        "DELETE FROM carta_version",
        "UPDATE ingrediente_precio SET precio_cent = 1",
    ):
        with pytest.raises(sqlite3.IntegrityError):
            bar.execute(sql)
    bar.execute("DROP TRIGGER carta_version_sin_cambios")
    bar.execute("UPDATE carta_version SET contenido = '[]' WHERE numero = 1")
    assert not carta.version(bar, 1)["integra"] and carta.version(bar, 2)["integra"]


def test_en_la_carta_solo_entra_lo_que_tiene_receta_precio_y_apartado(bar):
    n = ing(bar, "Pan", [])
    for mas in ({"lineas": []}, {"precio_cent": None}, {"categoria": None}, {"activo": False}):
        with pytest.raises(DatoNoValido):
            plato(bar, "Pan", mas.pop("lineas", [{"ingrediente_id": n, "cantidad_d": 100}]), **mas)
    plato(bar, "Pan con tomate", [{"ingrediente_id": n, "cantidad_d": 100}])
    with pytest.raises(Conflicto, match="Pan con tomate"):
        carta.cambiar_ingrediente(bar, 1, AHORA, n, activo=False)
    with pytest.raises(Conflicto):
        carta.crear_ingrediente(bar, 1, AHORA, "PAN", "g")


# ---------- coste ----------


def test_el_coste_cuenta_la_merma_las_elaboraciones_y_el_iva(bar):
    patata = ing(bar, "Patata", [], (25000, 2100))  # 0,084 céntimos el gramo
    aceite = ing(bar, "Aceite", [], (5000, 3500), "ml")  # 0,7 céntimos el mililitro
    alioli = carta.guardar_plato(
        bar,
        1,
        AHORA,
        {
            "nombre": "Alioli",
            "tipo": "elaboracion",
            "unidad": "g",
            "rinde_d": 10000,
            "lineas": [{"ingrediente_id": aceite, "cantidad_d": 8000}],
        },
    )
    p = plato(
        bar,
        "Patatas",
        [
            {"ingrediente_id": patata, "cantidad_d": 8000, "merma_bp": 2000},
            {"elaboracion_id": alioli, "cantidad_d": 1000},
        ],
        rinde_d=40,
    )
    # 800 g limpios son 1.000 g comprados: 84 c. 100 g de alioli llevan 80 ml: 56 c. Entre cuatro: 35 c.
    c = carta.ver_plato(bar, p)["cuentas"]
    assert c["coste_cent"] == 35 and c["margen_bp"] is None  # nadie ha dicho el IVA: el programa no lo supone
    assert carta.ver_plato(bar, alioli)["cuentas"]["coste_kilo_cent"] == 560
    carta.poner_ajustes(bar, 1000, 9700)
    c = carta.ver_plato(bar, p)["cuentas"]  # 11,00 € con IVA son 10,00 €
    assert (c["deja_cent"], c["margen_bp"], c["margen_bajo"]) == (965, 9650, True)
    sal = ing(bar, "Sal", [])
    plato(bar, "Patatas", [{"ingrediente_id": sal, "cantidad_d": 10}], p)
    c = carta.ver_plato(bar, p)["cuentas"]
    assert c["sin_precio"] == ["Sal"] and c["margen_bp"] is None  # con un precio sin poner no hay margen que valga


def test_manda_el_ultimo_precio_por_fecha_no_por_orden(bar):
    n = ing(bar, "Pulpo", [], (1000, 2700))
    carta.poner_precio(bar, 1, AHORA, n, "Proveedor A", "Kilo", 10000, 2000, "2027-01-05")
    assert carta.precio(bar, n)["precio_cent"] == 2700
    with pytest.raises(DatoNoValido, match="mañana"):
        carta.poner_precio(bar, 1, AHORA, n, "Proveedor A", "Kilo", 10000, 2000, "2027-02-11")


# ---------- cocina ----------


def punto(conn, **mas):
    return cocina.guardar_punto(conn, {"nombre": "Cámara", "regla": "frio_largo", "hora_1": "10:00", **mas})


@pytest.mark.parametrize(
    ("regla", "bien", "mal"),
    [
        ("pescado", 40, 41),
        ("pescado", 0, -1),
        ("picada", 20, 21),
        ("preparados", 40, 41),
        ("congelado", -180, -179),
        ("frio_largo", 40, 41),
        ("frio_corto", 80, 81),
        ("caliente", 630, 629),
    ],
)
def test_cada_limite_es_el_de_su_articulo(bar, regla, bien, mal):
    """RD 1021/2022, art. 4.1, y RD 1086/2020, art. 30.2 y 30.3."""
    p = punto(bar, regla=regla)
    assert not cocina.apuntar(bar, 3, AHORA, p, 1, bien)["fuera"]
    assert cocina.apuntar(bar, 3, AHORA, p, 1, mal, "Repito")["fuera"]


def test_el_limite_del_local_puede_ser_mas_estricto_y_no_mas_flojo(bar):
    punto(bar, max_d=30)
    for mas in (
        {"max_d": 50},
        {"regla": "caliente", "min_d": 600},
        {"regla": "congelado", "max_d": -150},
        {"regla": "propia"},
        {"regla": "propia", "min_d": 50, "max_d": 40},
        {"hora_1": "25:00"},
        {"hora_2": "09:00"},
        {"regla": "inventada"},
    ):
        with pytest.raises(DatoNoValido):
            punto(bar, **{"nombre": "Otra", **mas})


def test_fuera_de_limite_pide_medida_y_lo_apuntado_no_se_cambia(bar):
    """Reglamento (CE) 852/2004, art. 5.2.e y 5.2.g."""
    p = punto(bar)
    assert cocina.rondas(bar, "2027-02-10T09:00:00")[0]["estado"] == "pendiente"
    assert cocina.rondas(bar, AHORA)[0]["estado"] == "tarde"
    r = cocina.apuntar(bar, 3, AHORA, p, 1, 61)
    assert cocina.rondas(bar, AHORA)[0]["estado"] == "falta_medida"
    cocina.medida(bar, 3, AHORA, r["id"], "Tirar el género")
    assert cocina.rondas(bar, AHORA)[0]["estado"] == "fuera"
    with pytest.raises(Conflicto):
        cocina.medida(bar, 3, AHORA, r["id"], "Otra cosa")
    r = cocina.apuntar(bar, 3, AHORA, p, 1, 30)  # repetir una mala no necesita nota
    assert cocina.rondas(bar, AHORA)[0]["estado"] == "bien"
    with pytest.raises(DatoNoValido, match="por qué la repites"):
        cocina.apuntar(bar, 3, AHORA, p, 1, 20)
    with pytest.raises(DatoNoValido, match="no necesita"):
        cocina.medida(bar, 3, AHORA, r["id"], "Nada")
    with pytest.raises(DatoNoValido):
        cocina.apuntar(bar, 3, AHORA, p, 2, 30)  # ese punto solo tiene una lectura
    for t in ("cocina_lectura", "cocina_medida"):
        for sql in (f"UPDATE {t} SET persona_id = 1", f"DELETE FROM {t}"):
            with pytest.raises(sqlite3.IntegrityError):
                bar.execute(sql)


def test_una_lectura_mala_sin_medida_no_se_tapa_con_otra_buena(bar):
    p = punto(bar)
    cocina.apuntar(bar, 3, AHORA, p, 1, 61)
    cocina.apuntar(bar, 3, AHORA, p, 1, 30)
    assert cocina.rondas(bar, AHORA)[0]["estado"] == "falta_medida"


def test_cambiar_el_plan_no_cambia_lo_ya_apuntado(bar):
    p = punto(bar)
    cocina.apuntar(bar, 3, AHORA, p, 1, 38)
    cocina.guardar_punto(bar, {"nombre": "Cámara", "regla": "frio_largo", "max_d": 20, "hora_1": "10:00"}, p)
    x = cocina.carpeta(bar, "2027-02-10", "2027-02-10", AHORA)["lecturas"][0]
    assert (x["limite"], x["fuera"]) == ("4 °C o menos", 0)


def test_enfriar_en_menos_de_dos_horas(bar):
    """RD 1086/2020, art. 30.6: «de 60 °C a 10 °C en menos de dos horas»."""
    with pytest.raises(DatoNoValido, match="60 °C o más"):
        cocina.empezar(bar, 3, "2027-02-10T10:00:00", "enfriar", "Caldo", 590)
    a = cocina.empezar(bar, 3, "2027-02-10T10:00:00", "enfriar", "Caldo", 700)
    assert not cocina.leer_proceso(bar, 3, "2027-02-10T11:00:00", a, 101)["terminado"]
    assert cocina.leer_proceso(bar, 3, "2027-02-10T11:59:59", a, 100)["terminado"]
    b = cocina.empezar(bar, 3, "2027-02-10T10:00:00", "enfriar", "Sofrito", 600)
    assert cocina.leer_proceso(bar, 3, "2027-02-10T12:00:00", b, 80) == {"terminado": False, "a_tiempo": False}
    assert cocina.hoy(bar, "2027-02-10T12:00:00")["procesos"][0]["fuera_de_tiempo"]
    cocina.descartar(bar, 3, "2027-02-10T12:01:00", b, "No llegó a tiempo")
    with pytest.raises(Conflicto):
        cocina.leer_proceso(bar, 3, "2027-02-10T12:02:00", b, 80)


def test_recalentar_a_74_quince_segundos_en_una_hora(bar):
    """RD 1086/2020, art. 30.7."""
    a = cocina.empezar(bar, 3, "2027-02-10T13:00:00", "recalentar", "Carrillera")
    assert not cocina.leer_proceso(bar, 3, "2027-02-10T13:20:00", a, 800)["terminado"]  # falta decir los 15 segundos
    assert not cocina.leer_proceso(bar, 3, "2027-02-10T13:30:00", a, 739, True)["terminado"]
    assert cocina.leer_proceso(bar, 3, "2027-02-10T14:00:00", a, 740, True)["terminado"]
    b = cocina.empezar(bar, 3, "2027-02-10T13:00:00", "recalentar", "Guiso")
    assert not cocina.leer_proceso(bar, 3, "2027-02-10T14:00:01", b, 740, True)["terminado"]


def test_comida_testigo_cien_gramos_y_siete_dias(bar):
    """RD 1086/2020, art. 30.8 a 30.10."""
    with pytest.raises(DatoNoValido, match="100 g"):
        cocina.guardar_testigo(bar, 3, AHORA, "Arroz", "Boda, 80 personas", 99, "nevera")
    t = cocina.guardar_testigo(bar, 3, AHORA, "Arroz", "Boda, 80 personas", 100, "nevera")
    with pytest.raises(DatoNoValido, match="17/02/2027"):
        cocina.tirar_testigo(bar, 3, "2027-02-16T23:59:00", t)
    cocina.tirar_testigo(bar, 3, "2027-02-17T09:00:00", t)
    with pytest.raises(Conflicto):
        cocina.tirar_testigo(bar, 3, "2027-02-17T09:01:00", t)


def test_la_limpieza_dice_lo_que_toca_y_lo_atrasado(bar):
    z = cocina.guardar_zona(bar, {"nombre": "Campana", "como": "Desengrasante", "cada_dias": 7})
    assert cocina.limpieza(bar, AHORA)[0]["pendiente"] and not cocina.limpieza(bar, AHORA)[0]["atrasada"]
    cocina.limpiar(bar, 3, AHORA, z)
    with pytest.raises(Conflicto):
        cocina.limpiar(bar, 4, AHORA, z)
    assert not cocina.limpieza(bar, "2027-02-16T09:00:00")[0]["pendiente"]
    assert cocina.limpieza(bar, "2027-02-17T09:00:00")[0]["pendiente"]
    assert cocina.limpieza(bar, "2027-02-18T09:00:00")[0]["atrasada"]


def test_el_plan_firmado_avisa_si_cambia(bar):
    """RD 1021/2022, art. 20: una persona responsable de aplicarlo."""
    with pytest.raises(DatoNoValido, match="puntos de control"):
        cocina.firmar_plan(bar, 1, AHORA, "Laura Méndez")
    p = punto(bar)
    cocina.firmar_plan(bar, 1, AHORA, "Laura Méndez")
    assert cocina.plan(bar)["firma"]["al_dia"]
    cocina.guardar_punto(bar, {"nombre": "Cámara", "regla": "frio_largo", "max_d": 30, "hora_1": "10:00"}, p)
    assert not cocina.plan(bar)["firma"]["al_dia"]


def test_la_carpeta_no_esconde_los_dias_sin_apuntar(bar):
    p = punto(bar)
    cocina.apuntar(bar, 3, "2027-02-08T09:30:00", p, 1, 61)
    cocina.apuntar(bar, 3, AHORA, p, 1, 20)
    r = cocina.carpeta(bar, "2027-02-08", "2027-02-28", AHORA)
    assert r["dias_sin_lecturas"] == ["2027-02-09"]  # los días que aún no han llegado no cuentan
    assert r["resumen"]["fuera"] == r["resumen"]["sin_medida"] == 1 and len(r["huella"]) == 64
    for a, b in (("2027-02-10", "2027-02-01"), ("2025-01-01", "2027-02-01"), ("ayer", "hoy")):
        with pytest.raises(DatoNoValido):
            cocina.carpeta(bar, a, b, AHORA)


# ---------- el programa entero ----------


@pytest.fixture
def web(con_hosteleria, monkeypatch):
    ahora = datetime(2027, 2, 10, 11, 21)
    monkeypatch.setattr(app_mod, "_ahora", lambda: ahora.isoformat(timespec="seconds"))
    conn = db.abrir(hilos=True)
    demo.crear_demo_completa(conn, "hosteleria", ahora)
    with TestClient(app_mod.crear_app(conn)) as c:
        cab = {}
        for rol, (nombre, pin) in PINES.items():
            pid = conn.execute("SELECT id FROM persona WHERE nombre LIKE ?", (nombre + "%",)).fetchone()[0]
            cab[rol] = {
                "Authorization": "Bearer " + c.post("/api/sesion", json={"persona_id": pid, "pin": pin}).json()["token"]
            }
        yield c, cab, conn
    conn.close()


def test_el_equipo_apunta_y_consulta_pero_no_ve_costes_ni_cambia_recetas(web):
    c, cab, _ = web
    eq = cab["profesional"]
    hoy = c.get("/api/hoy", headers=eq).json()
    assert "margen_bajo" not in hoy["hosteleria"]["carta"] and "coste" not in str(hoy)
    assert "coste" not in c.get("/api/carta", headers=eq).text
    for ruta in ("/api/carta/platos", "/api/carta/ingredientes"):
        assert c.get(ruta, headers=eq).status_code == 403
    assert c.get("/api/carta/consulta?alergias=7,8", headers=eq).status_code == 200
    assert c.get("/api/carta/consulta?alergias=leche", headers=eq).status_code == 400
    assert c.get("/api/cocina/carpeta?desde=2027-01-10&hasta=2027-02-10", headers=eq).status_code == 200
    assert (
        c.post("/api/cocina/lecturas", headers=eq, json={"punto_id": 5, "turno": 1, "valor_d": 51}).json()["fuera"]
        is False
    )
    assert c.post("/api/cocina/plan/firma", headers=eq, json={"responsable": "Diego"}).status_code == 403
    assert c.put("/api/carta/ajustes", headers=cab["recepcion"], json={"iva_bp": 1000}).status_code == 403


def test_no_hay_clientes_citas_ni_caja(web):
    c, cab, _ = web
    for ruta in ("/api/clientes", "/api/agenda", "/api/caja", "/api/facturas", "/api/informes", "/api/avisos"):
        r = c.get(ruta, headers=cab["admin"])
        assert r.status_code == 403 and "TPV" in r.json()["detalle"]
    assert c.get("/api/exportar.zip", headers=cab["admin"]).status_code == 200


def test_las_rutas_de_hosteleria_no_se_abren_en_otro_sector(web, con_hosteleria):
    conn = db.abrir(hilos=True)
    demo.crear_demo(conn, "peluqueria")
    with TestClient(app_mod.crear_app(conn)) as c:
        t = c.post("/api/sesion", json={"persona_id": 1, "pin": demo.EQUIPO_DEMO[0]["pin"]}).json()["token"]
        for ruta in ("/api/carta", "/api/cocina", "/api/cocina/plan"):
            assert c.get(ruta, headers={"Authorization": "Bearer " + t}).status_code == 403
    conn.close()


def test_la_demo_tiene_un_mes_de_verdad_y_algo_que_resolver(web):
    c, cab, conn = web
    h = c.get("/api/hoy", headers=cab["admin"]).json()["hosteleria"]
    assert h["carta"]["platos"] >= 30 and h["carta"]["sin_revisar"][0]["nombre"] == "Patatas bravas"
    assert h["carta"]["margen_bajo"] and h["cocina"]["fuera"][0]["estado"] == "falta_medida" and h["cocina"]["tarde"]
    r = c.get("/api/cocina/carpeta?desde=2027-01-11&hasta=2027-02-10", headers=cab["admin"]).json()
    assert not r["dias_sin_lecturas"] and r["resumen"]["sin_medida"] == 1 and r["resumen"]["fuera"] >= 5
    assert all(not p["cuentas"]["sin_precio"] for p in carta.platos(conn))


def test_sigue_sin_activar():
    """D-012: activar un sector lo decide un socio."""
    assert "hosteleria" not in perfiles.sectores() and "hosteleria" not in perfiles.en_preparacion()


# ---------- repaso del 25/12 (tanda de las 17:20) ----------


def test_una_elaboracion_sin_receta_no_pasa_por_limpia(bar):
    """Una bechamel sin rellenar lleva leche igual: el plato que la usa no puede salir como «no lleva»."""
    pan = ing(bar, "Pan rallado", [{"codigo": 1, "cuales": ["trigo"]}], (1000, 200))
    vacia = {"nombre": "Bechamel", "tipo": "elaboracion", "unidad": "g", "rinde_d": 10000, "lineas": []}
    b = carta.guardar_plato(bar, 1, AHORA, vacia)
    croquetas = plato(bar, "Croquetas", [{"ingrediente_id": pan, "cantidad_d": 200},
                                         {"elaboracion_id": b, "cantidad_d": 1000}])
    assert en_carta(bar, "Croquetas")["sin_revisar"] == ["La receta de Bechamel"]
    assert carta.consulta(bar, [7])["platos"][0]["estado"] == "preguntar"
    assert carta.consulta(bar, [1])["platos"][0]["estado"] == "lleva"  # lo que se sabe sigue mandando
    # Y su coste tampoco es cero: falta.
    v = carta.ver_plato(bar, croquetas)
    assert v["cuentas"]["sin_precio"] == ["La receta de Bechamel"] and v["cuentas"]["margen_bp"] is None
    leche = ing(bar, "Leche", [{"codigo": 7}], (1000, 100))
    carta.guardar_plato(bar, 1, AHORA, vacia | {"lineas": [{"ingrediente_id": leche, "cantidad_d": 9000}]}, b)
    assert carta.consulta(bar, [7])["platos"][0]["estado"] == "lleva"
    carta.guardar_plato(bar, 1, AHORA, vacia, b)  # y si se vacía después, vuelve a preguntar
    assert carta.consulta(bar, [7])["platos"][0]["estado"] == "preguntar"
