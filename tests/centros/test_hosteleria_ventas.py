"""Hostelería, ventas del TPV desde un archivo (25/12/2026; H4: HO10 y el resto de HO11). Todo inventado.

Lo que más importa: que un día no entre dos veces, que nada sin reconocer se dé por bueno y que las cuentas cuadren
aunque las ventas lleguen después del recuento.
"""

import base64
import re
import sqlite3

import pytest
from centros import almacen, carta, perfiles, ventas_tpv
from centros.errores import Conflicto, DatoNoValido, NoEncontrado
from test_hosteleria import AHORA, bar, ing, plato, web  # noqa: F401 (los dos centros de prueba)

CSV = ("Fecha;Artículo;Uds;Importe\n08/02/2027;Tortilla;10;110,00\n08/02/2027;CAÑA;30;60,00\n"
       "09/02/2027;tortilla;5;55,00\n")


def archivo(texto=CSV, **mas):
    return {"nombre": "cierre.csv", "contenido_base64": base64.b64encode(texto.encode()).decode(), "con_titulos": True,
            "columnas": {"fecha": 0, "plato": 1, "unidades": 2, "importe": 3}, **mas}


@pytest.fixture
def local(bar):  # noqa: F811
    """Una tortilla que lleva 200 g de patata (a 1 €/kg) con un 20 % de merma: 250 g y 25 céntimos."""
    p = ing(bar, "Patata", [], (1000, 100))
    t = plato(bar, "Tortilla", [{"ingrediente_id": p, "cantidad_d": 2000, "merma_bp": 2000}])
    carta.poner_ajustes(bar, 1000, None)
    return {"conn": bar, "patata": p, "tortilla": t}


def cuenta(d, contado, cuando):
    return almacen.contar(d["conn"], 3, cuando, [{"ingrediente_id": d["patata"], "contado_d": contado}])


def hay(d):
    return almacen.existencias(d["conn"])[0]["hay_d"]


def trae(d, texto=CSV, nombres=None, **mas):
    return ventas_tpv.traer(d["conn"], 2, AHORA, archivo(texto, **mas), {"cana": None} if nombres is None else nombres)


# ---------- leer el archivo ----------


def test_reconoce_las_columnas_por_su_titulo():
    a = archivo()
    r = ventas_tpv.analizar(a["contenido_base64"], a["nombre"])
    assert r["columnas"] == {"plato": 1, "unidades": 2, "fecha": 0, "importe": 3} and r["filas"] == 3


@pytest.mark.parametrize(("texto", "decimas"), [("3", 30), ("2,5", 25), ("2.5", 25), ("1.234", 12340), ("1.0", 10),
                                                ("12.00", 120), ("-2", -20)])
def test_las_unidades_como_las_escriba_el_tpv(texto, decimas):
    assert ventas_tpv._unidades(texto) == decimas


def test_la_vista_no_guarda_nada_y_propone_lo_que_se_parece(local):
    conn = local["conn"]
    v = ventas_tpv.vista(conn, AHORA, archivo(CSV + "09/02/2027;TORTILLA PATATA;2;22\nTOTAL;;47;247\n;Total;47;247\n"))
    n = {x["clave"]: x for x in v["nombres"]}
    assert n["tortilla"]["sabido"] and n["tortilla"]["unidades_d"] == 150
    assert not n["cana"]["sabido"] and n["cana"]["plato_id"] is None
    assert not n["tortilla patata"]["sabido"] and n["tortilla patata"]["plato_id"] == local["tortilla"]
    assert (v["dias"], v["totales"], v["importe_cent"]) == (["2027-02-08", "2027-02-09"], 2, 24700)
    assert conn.execute("SELECT COUNT(*) FROM venta_archivo").fetchone()[0] == 0


def test_lo_que_no_se_entiende_se_dice_y_no_entra(local):
    malo = CSV + "31/02/2027;Tortilla;1;11\n09/02/2027;Tortilla;dos;22\n11/02/2027;Tortilla;1;11\n"
    v = ventas_tpv.vista(local["conn"], AHORA, archivo(malo))
    assert [e["fila"] for e in v["errores"]] == [5, 6, 7] and "no ha llegado" in v["errores"][2]["texto"]
    with pytest.raises(DatoNoValido, match="3 filas"):
        trae(local, malo)
    with pytest.raises(DatoNoValido, match="devoluciones"):
        trae(local, "Fecha;Artículo;Uds;Importe\n08/02/2027;Tortilla;-1;-11,00\n")
    with pytest.raises(DatoNoValido, match="qué columna"):
        ventas_tpv.vista(local["conn"], AHORA, archivo(columnas={"plato": 1}))
    sin_dia = {"columnas": {"plato": 1, "unidades": 2}}
    with pytest.raises(DatoNoValido, match="de qué día"):
        ventas_tpv.vista(local["conn"], AHORA, archivo(**sin_dia))
    assert ventas_tpv.vista(local["conn"], AHORA, archivo(**sin_dia, dia="2027-02-09"))["dias"] == ["2027-02-09"]


# ---------- traerlas ----------


def test_hay_que_decir_que_es_cada_nombre_una_sola_vez(local):
    with pytest.raises(DatoNoValido, match="CAÑA"):
        trae(local, nombres={})
    with pytest.raises(NoEncontrado):
        trae(local, nombres={"cana": 999})
    trae(local)
    trae(local, "Fecha;Artículo;Uds;Importe\n07/02/2027;caña;3;6\n", nombres={})  # ya se acuerda


def test_un_dia_no_entra_dos_veces_y_se_puede_deshacer(local):
    conn = local["conn"]
    cuenta(local, 100000, "2027-02-07T09:00:00")
    a = trae(local)["id"]
    assert hay(local) == 100000 - 15 * 2500
    with pytest.raises(Conflicto, match="09/02"):
        trae(local, "Fecha;Artículo;Uds;Importe\n09/02/2027;Tortilla;1;11\n")
    ventas_tpv.deshacer(conn, 2, AHORA, a)
    assert hay(local) == 100000
    with pytest.raises(Conflicto):
        ventas_tpv.deshacer(conn, 2, AHORA, a)
    trae(local)
    assert hay(local) == 62500
    for t in ("venta_archivo", "venta_dia", "venta_archivo_deshecho"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(f"DELETE FROM {t}")


def test_las_ventas_que_llegan_despues_del_recuento_no_se_descuentan_otra_vez(local):
    cuenta(local, 100000, "2027-02-07T09:00:00")
    cuenta(local, 70000, "2027-02-09T09:00:00")  # antes de abrir el 9: ya faltan las del 8
    trae(local)
    assert hay(local) == 70000 - 5 * 2500  # solo las del 9
    cuenta(local, 57000, "2027-02-09T23:50:00")  # ya cerrado: con las del 9 dentro
    assert hay(local) == 57000


# ---------- el coste de verdad ----------


def test_lo_que_salio_se_reparte_entre_receta_merma_y_sin_explicar(local):
    conn = local["conn"]
    cuenta(local, 100000, "2027-02-08T09:00:00")
    almacen.tirar(conn, 3, "2027-02-08T12:00:00", "caido", 5000, ingrediente_id=local["patata"])
    cuenta(local, 50000, "2027-02-10T09:00:00")
    p = ventas_tpv.periodos(conn)[0]
    assert (p["salio_cent"], p["tirado_cent"], p["receta_cent"], p["dias"]) == (500, 50, 0, 2)
    assert p["dias_sin_ventas"] == ["2027-02-08", "2027-02-09"] and p["real_bp"] is None and not p["hay_ventas"]
    trae(local)  # llegan después del recuento y el recuento no se toca
    p = ventas_tpv.periodos(conn)[0]
    # Salieron 5 kg: 3,75 de quince tortillas, 0,5 que se cayeron y 0,75 que nadie explica.
    assert (p["salio_cent"], p["receta_cent"], p["tirado_cent"], p["resto_cent"]) == (500, 375, 50, 75)
    assert p["lineas"][0]["resto_d"] == 7500
    # Las cañas no cuentan: 165 € de tortillas son 150 € sin IVA. 3,3 % de coste real y 2,5 % según las recetas.
    assert (p["ventas_cent"], p["real_bp"], p["receta_bp"]) == (15000, 333, 250)
    assert almacen.recuentos(conn)[0]["lineas"][0]["diferencia_d"] == -45000


def test_sin_iva_o_con_un_dia_de_menos_no_hay_porcentaje(local):
    conn = local["conn"]
    cuenta(local, 100000, "2027-02-08T09:00:00")
    cuenta(local, 50000, "2027-02-10T09:00:00")
    trae(local, "Fecha;Artículo;Uds;Importe\n08/02/2027;Tortilla;10;110,00\n", nombres={})
    p = ventas_tpv.periodos(conn)[0]
    assert p["dias_sin_ventas"] == ["2027-02-09"] and p["real_bp"] is None and p["hay_ventas"]
    trae(local, "Fecha;Artículo;Uds;Importe\n09/02/2027;Tortilla;10;110,00\n", nombres={})
    assert ventas_tpv.periodos(conn)[0]["real_bp"]
    carta.poner_ajustes(conn, None, None)
    assert ventas_tpv.periodos(conn)[0]["real_bp"] is None  # el programa no supone el IVA


def test_el_coste_es_el_del_dia_del_recuento(local):
    conn = local["conn"]
    cuenta(local, 100000, "2027-02-07T09:00:00")
    cuenta(local, 90000, "2027-02-08T09:00:00")
    carta.poner_precio(conn, 1, AHORA, local["patata"], "Proveedor A", "Bolsa", 10000, 900, AHORA[:10])
    # El primer precio lleva fecha del 10: a falta de otro anterior, vale el primero que hubo.
    assert ventas_tpv._precio_en(conn, local["patata"], "2027-02-01") is not None
    carta.poner_precio(conn, 1, AHORA, local["patata"], "Proveedor A", "Bolsa", 10000, 100, "2027-02-01")
    assert ventas_tpv.periodos(conn)[0]["salio_cent"] == 100


def test_sin_contarlo_todo_no_hay_porcentaje(local):
    """Repaso R del 25/12: contando solo la patata, el coste de un plato que lleva también huevo salía a la mitad."""
    conn = local["conn"]
    huevo = ing(conn, "Huevo", [], (1000, 300))
    plato(conn, "Huevos rotos", [{"ingrediente_id": local["patata"], "cantidad_d": 1000, "merma_bp": 0},
                                 {"ingrediente_id": huevo, "cantidad_d": 1000, "merma_bp": 0}])
    dos = "Fecha;Artículo;Uds;Importe\n08/02/2027;Huevos rotos;10;110,00\n"
    cuenta(local, 100000, "2027-02-08T09:00:00")
    cuenta(local, 80000, "2027-02-09T09:00:00")
    trae(local, dos, nombres={})
    p = ventas_tpv.periodos(conn)[0]
    assert p["sin_comparar"] == ["Huevo"] and p["real_bp"] is None and p["receta_bp"] is None
    assert p["salio_cent"] == 200  # los euros sí: de lo que se ha contado


def test_cada_cosa_contada_desde_un_dia_distinto_no_da_porcentaje(local):
    conn = local["conn"]
    sal = ing(conn, "Sal", [], (1000, 50))
    cuenta(local, 100000, "2027-02-07T09:00:00")
    almacen.contar(conn, 3, "2027-02-08T09:00:00", [{"ingrediente_id": sal, "contado_d": 10000}])
    almacen.contar(conn, 3, "2027-02-10T09:00:00", [{"ingrediente_id": sal, "contado_d": 9000},
                                                    {"ingrediente_id": local["patata"], "contado_d": 50000}])
    trae(local, CSV + "07/02/2027;Tortilla;1;11,00\n")
    p = ventas_tpv.periodos(conn)[0]
    assert not p["dias_sin_ventas"] and p["distintos"] and p["real_bp"] is None


def test_un_plato_sin_receta_no_abarata_lo_que_dicen_las_recetas(local):
    conn = local["conn"]
    carta.guardar_plato(conn, 2, AHORA, {"tipo": "plato", "nombre": "Flan", "rinde_d": 10, "lineas": []})
    cuenta(local, 100000, "2027-02-08T09:00:00")
    cuenta(local, 50000, "2027-02-10T09:00:00")
    trae(local, CSV + "09/02/2027;Flan;5;25,00\n")
    p = ventas_tpv.periodos(conn)[0]
    assert p["sin_receta"] == ["Flan"] and p["receta_bp"] is None and p["real_bp"]


def test_lo_tirado_que_se_anula_despues_del_recuento_no_cuenta_como_tirado(local):
    conn = local["conn"]
    cuenta(local, 100000, "2027-02-08T09:00:00")
    m = almacen.tirar(conn, 3, "2027-02-08T12:00:00", "caido", 5000, ingrediente_id=local["patata"])
    cuenta(local, 50000, "2027-02-10T09:00:00")
    almacen.anular_merma(conn, 2, "2027-02-10T10:00:00", m, "Era de otro día")
    p = ventas_tpv.periodos(conn)[0]
    assert (p["salio_cent"], p["tirado_cent"], p["resto_cent"]) == (500, 0, 500)


def test_una_fila_sin_importe_deja_ese_plato_sin_importe(local):
    v = ventas_tpv.vista(local["conn"], AHORA, archivo(CSV + "08/02/2027;Tortilla;3;\n"))
    assert v["importe_cent"] == 6000 + 5500  # la caña y la tortilla del 9


def test_si_se_elige_mal_la_columna_se_dice(local):
    codigo = "Fecha;Artículo;Uds;Importe\n08/02/2027;Tortilla;8410000000017;11,00\n"
    v = ventas_tpv.vista(local["conn"], AHORA, archivo(codigo))
    assert "demasiadas unidades" in v["errores"][0]["texto"]
    with pytest.raises(DatoNoValido, match="demasiadas unidades"):
        trae(local, codigo, nombres={})


# ---------- por la API ----------


def test_solo_dueno_y_encargado(web):  # noqa: F811
    from test_permisos_rutas import tabla

    c, cab, _ = web
    rutas = [k for k, (m, _q) in tabla().items() if m == "ventas"]
    assert len(rutas) == 5
    for clave in rutas:
        metodo, ruta = clave.split(" ")
        r = c.request(metodo, re.sub(r"\{\w+\}", "1", ruta), headers=cab["profesional"],
                      json=None if metodo == "GET" else archivo() if "deshacer" not in ruta else {})
        assert r.status_code == (422 if ruta.endswith("analizar") else 403), clave  # analizar no admite esos campos
    a = archivo()
    corto = {k: a[k] for k in ("nombre", "contenido_base64")}
    assert c.post("/api/almacen/ventas/analizar", headers=cab["profesional"], json=corto).status_code == 403
    assert c.post("/api/almacen/ventas/analizar", headers=cab["recepcion"], json=corto).status_code == 200


def test_la_demo_ensena_el_coste_de_verdad(web):  # noqa: F811
    c, cab, conn = web
    r = c.get("/api/almacen/ventas", headers=cab["admin"]).json()
    assert len(r["archivos"]) == 4 and len(r["periodos"]) == 4
    for p in r["periodos"]:
        assert not p["dias_sin_ventas"] and 1500 < p["receta_bp"] < p["real_bp"] < 4500
        assert 0 < p["resto_cent"] < p["salio_cent"] * 0.2
    assert "Jamón ibérico" in [x["nombre"] for x in r["periodos"][0]["lineas"][:3]]
    assert c.get("/api/hoy", headers=cab["admin"]).json()["hosteleria"]["almacen"]["sin_ventas"] == 1


def test_las_ventas_no_se_abren_en_otro_sector():
    assert all("ventas" not in perfiles.cargar(s).modulos for s in perfiles.sectores())


def test_una_elaboracion_sin_receta_tampoco_abarata_lo_que_dicen_las_recetas(local):
    conn = local["conn"]
    m = carta.guardar_plato(conn, 2, AHORA, {"tipo": "elaboracion", "nombre": "Alioli", "unidad": "g",
                                             "rinde_d": 10000, "lineas": []})
    carta.guardar_plato(conn, 2, AHORA, {"tipo": "plato", "nombre": "Bravas", "rinde_d": 10, "lineas": [
        {"ingrediente_id": local["patata"], "cantidad_d": 2000}, {"elaboracion_id": m, "cantidad_d": 300}]})
    cuenta(local, 100000, "2027-02-08T09:00:00")
    cuenta(local, 50000, "2027-02-10T09:00:00")
    trae(local, CSV + "09/02/2027;Bravas;5;25,00\n")
    p = ventas_tpv.periodos(conn)[0]
    assert p["sin_receta"] == ["Bravas"] and p["receta_bp"] is None


# ---------- los cierres como salen de verdad (repaso R del 26/12/2026) ----------


def test_un_tpv_que_saca_tres_decimales_no_multiplica_por_mil(local):
    """«0.500» eran quinientas raciones y «1.500», mil quinientas: el almacén se quedaba vacío de golpe."""
    t = ("Fecha;Artículo;Cantidad;Importe\n08/02/2027;Tortilla;2.000;22.000\n08/02/2027;Tortilla;1.500;16.500\n"
         "08/02/2027;Tortilla;0.500;5.500\n")
    v = ventas_tpv.vista(local["conn"], AHORA, archivo(t))
    assert (v["raciones_d"], v["importe_cent"]) == (40, 4400)


@pytest.mark.parametrize(("unidades", "importes", "raciones_d", "cent"), [
    (("1.234", "10"), ("13.574,00", "110,00"), 12440, 1368400),  # millares, como se escriben aquí
    (("1.234", "10"), ("13.574", "110"), 12440, 1368400),
    (("2,000", "1,500"), ("22,00", "16,50"), 35, 3850),
    (("12.000", "1.500", "3"), ("108.00", "16.50", "12.00"), 165, 13650),  # el total, a veces, va sin decimales
    (("2.5", "1.250"), ("27.5", "13.75"), 37, 4125),
    (("10 uds", "2-"), ("110,00 €", "22,00-"), 80, 8800),  # el signo detrás es una devolución
])
def test_puntos_comas_y_signos(local, unidades, importes, raciones_d, cent):
    t = "Fecha;Artículo;Uds;Importe\n" + "".join(f"08/02/2027;Tortilla;{u};{e}\n"
                                               for u, e in zip(unidades, importes, strict=True))
    v = ventas_tpv.vista(local["conn"], AHORA, archivo(t))
    assert (v["n_errores"], v["raciones_d"], v["importe_cent"]) == (0, raciones_d, cent)


def test_los_titulos_de_familia_no_paran_el_archivo_y_se_dicen(local):
    t = "Artículo;Uds;Importe\nENTRANTES;;\nTortilla;10;110,00\nTotal familia ENTRANTES;10;110,00\nPOSTRES;;\n"
    v = ventas_tpv.vista(local["conn"], AHORA, archivo(t, columnas={"plato": 0, "unidades": 1, "importe": 2},
                                                       dia="2027-02-08"))
    assert (v["n_errores"], v["sin_datos"], v["totales"], v["raciones_d"]) == (0, ["ENTRANTES", "POSTRES"], 1, 100)
    # Con importe y sin unidades no es un título: algo falta y se dice.
    v = ventas_tpv.vista(local["conn"], AHORA, archivo(CSV + "09/02/2027;Tortilla;;11,00\n"))
    assert v["n_errores"] == 1 and not v["sin_datos"]


def test_lo_que_hay_encima_de_los_titulos_no_estorba(local):
    a = archivo("Bar de prueba\nCierre de caja;08/02/2027\n\n" + CSV)
    r = ventas_tpv.analizar(a["contenido_base64"], a["nombre"])
    assert r["columnas"] == {"plato": 1, "unidades": 2, "fecha": 0, "importe": 3} and r["filas"] == 3
    assert ventas_tpv.vista(local["conn"], AHORA, a)["raciones_d"] == 450
