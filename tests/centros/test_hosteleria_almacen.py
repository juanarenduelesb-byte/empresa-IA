"""Hostelería, compras y almacén (25/12/2026; H1: HO8, HO9, HO11 y la recepción de HO17). Todo inventado.

Lo que más importa: que lo que llega caliente, caducado o cambiado no entre en silencio, que el programa no diga que
hay algo que nadie ha contado y que el equipo no vea ni precios ni lo que «tendría» que salir al contar.
"""

import re
import sqlite3
from pathlib import Path

import pytest
from centros import almacen, carta, cocina, perfiles
from centros.errores import Conflicto, DatoNoValido, NoEncontrado
from test_hosteleria import AHORA, bar, en_carta, ing, plato, web  # noqa: F401 (los dos centros de prueba)

HOY = AHORA[:10]


def ficha(conn, n, conservacion="ambiente", frio=None, minimo=None):
    almacen.poner_ficha(conn, n, conservacion, frio, minimo)
    return n


def llega(conn, n, cantidad=10000, proveedor="Proveedor A", cuando=AHORA, quien=3, **mas):
    linea = {k: mas.pop(k) for k in ("temp_d", "lote", "fecha_limite", "fecha_tipo", "sustituto", "aceptado", "motivo",
                                     "precio_cent") if k in mas}
    return almacen.recibir(conn, quien, cuando, proveedor, [{"ingrediente_id": n, "cantidad_d": cantidad, **linea}],
                           **mas)


def cuenta(conn, n, contado, cuando=AHORA):
    return almacen.contar(conn, 3, cuando, [{"ingrediente_id": n, "contado_d": contado}])


def hay(conn, nombre):
    return next(i for i in almacen.existencias(conn) if i["nombre"] == nombre)


# ---------- recepción ----------


@pytest.mark.parametrize(("como", "bien", "mal"), [("pescado", 40, 41), ("pescado", 0, -1), ("picada", 20, 21),
                                                   ("preparados", 40, 41), ("congelado", -180, -179)])
def test_la_temperatura_de_llegada_es_la_de_su_articulo(bar, como, bien, mal):  # noqa: F811
    """RD 1021/2022, art. 4.1. Fuera de límite no entra sin decir qué se ha hecho."""
    n = ficha(bar, ing(bar, "Género", []), como)
    with pytest.raises(DatoNoValido, match="mide la temperatura"):
        llega(bar, n)
    assert llega(bar, n, temp_d=bien)["fuera"] == 0
    with pytest.raises(DatoNoValido, match="fuera de temperatura"):
        llega(bar, n, temp_d=mal)
    assert llega(bar, n, temp_d=mal, motivo="Al abatidor enseguida")["fuera"] == 1


def test_lo_demas_lleva_el_limite_de_su_etiqueta(bar):  # noqa: F811
    n = ing(bar, "Mantequilla", [])
    with pytest.raises(DatoNoValido, match="etiqueta"):
        almacen.poner_ficha(bar, n, "frio", None, None)
    ficha(bar, n, "frio", 60)
    assert llega(bar, n, temp_d=60)["fuera"] == 0
    with pytest.raises(DatoNoValido, match="6 °C o menos"):
        llega(bar, n)


def test_cambiar_la_ficha_no_cambia_lo_ya_recibido(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Leche", []), "frio", 80)
    llega(bar, n, temp_d=70)
    ficha(bar, n, "frio", 40)
    x = almacen.recepciones(bar)[0]["lineas"][0]
    assert (x["limite"], x["fuera"]) == ("8 °C o menos", False)


def test_lo_que_nadie_ha_dicho_como_se_guarda_no_dice_que_este_bien(bar):  # noqa: F811
    n = ing(bar, "Nata", [])
    llega(bar, n)
    x = almacen.recepciones(bar)[0]["lineas"][0]
    assert x["limite"] is None and x["temp_d"] is None and hay(bar, "Nata")["conservacion"] is None


def test_lo_caducado_no_se_acepta_y_lo_pasado_de_consumo_preferente_pide_motivo(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Yogur", []))
    ayer = {"fecha_limite": "2027-02-09"}
    with pytest.raises(DatoNoValido, match="caducado"):
        llega(bar, n, **ayer, fecha_tipo="caducidad", motivo="Me lo quedo")
    with pytest.raises(DatoNoValido, match="pasado de fecha"):
        llega(bar, n, **ayer, fecha_tipo="preferente")
    with pytest.raises(DatoNoValido, match="caducidad o de consumo preferente"):
        llega(bar, n, fecha_limite="2027-03-01")
    llega(bar, n, **ayer, fecha_tipo="preferente", motivo="Se gasta hoy")
    llega(bar, n, fecha_limite=HOY, fecha_tipo="caducidad")  # el mismo día todavía vale
    llega(bar, n, **ayer, fecha_tipo="caducidad", aceptado=False, motivo="Venía caducado")


def test_lo_devuelto_queda_escrito_y_no_entra(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Merluza", []), "pescado")
    cuenta(bar, n, 0)
    with pytest.raises(DatoNoValido, match="por qué lo devuelves"):
        llega(bar, n, temp_d=90, aceptado=False)
    llega(bar, n, temp_d=90, aceptado=False, motivo="Llega caliente")
    assert hay(bar, "Merluza")["hay_d"] == 0
    assert almacen.recepciones(bar)[0]["lineas"][0]["motivo"] == "Llega caliente"


def test_si_falla_una_linea_no_se_apunta_ninguna(bar):  # noqa: F811
    a, b = ficha(bar, ing(bar, "Sal", [])), ficha(bar, ing(bar, "Atún", []), "pescado")
    with pytest.raises(DatoNoValido):
        almacen.recibir(bar, 3, AHORA, "Proveedor A", [{"ingrediente_id": a, "cantidad_d": 10},
                                                       {"ingrediente_id": b, "cantidad_d": 10}])
    assert almacen.recepciones(bar) == [] and not bar.execute("SELECT 1 FROM almacen_movimiento").fetchone()


def test_otro_proveedor_u_otra_marca_obligan_a_mirar_la_etiqueta(bar):  # noqa: F811
    """El que recibe no tiene por qué apuntar precios: el cambio se ve igual en la carta."""
    n = ficha(bar, ing(bar, "Salsa", [{"codigo": 9}], (1000, 500)))
    plato(bar, "Bravas", [{"ingrediente_id": n, "cantidad_d": 600}])
    assert llega(bar, n, proveedor="PROVEEDOR a")["revisar"] == []
    # Devolverlo no cambia nada: no ha entrado.
    assert llega(bar, n, proveedor="Proveedor B", aceptado=False, motivo="No es lo pedido")["revisar"] == []
    assert llega(bar, n, proveedor="Proveedor B")["revisar"] == ["Salsa"]
    assert en_carta(bar, "Bravas")["sin_revisar"] == ["Salsa"]
    carta.poner_alergenos(bar, 1, AHORA, n, [{"codigo": 9}])
    # Ya se miró la del B: ni otra entrega suya ni su precio lo vuelven a pedir.
    assert llega(bar, n, proveedor="Proveedor B", cuando="2027-02-10T12:00:00")["revisar"] == []
    assert not carta.poner_precio(bar, 1, "2027-02-10T12:05:00", n, "Proveedor B", "Cubo", 100, 5, HOY)["revisar"]
    r = llega(bar, n, proveedor="Proveedor B", cuando="2027-02-10T12:10:00", sustituto="Salsa de otra marca")
    assert r["revisar"] == ["Salsa"] and "Salsa de otra marca" in carta.versiones(bar)[0]["que"]


def test_se_encuentra_de_quien_vino_un_lote(bar):  # noqa: F811
    """Reglamento (CE) 178/2002, art. 18.2: identificar a quien suministró el alimento."""
    a, b = ficha(bar, ing(bar, "Mejillones", [])), ficha(bar, ing(bar, "Harina", []))
    llega(bar, a, lote="L-204", proveedor="Pescados Ejemplo", albaran="A-77")
    llega(bar, b, lote="H-9", proveedor="Almacén de Prueba")
    r = almacen.recepciones(bar, busca="l-20")
    assert [(x["proveedor"], [y["nombre"] for y in x["lineas"]]) for x in r] == [("Pescados Ejemplo", ["Mejillones"])]
    assert len(almacen.recepciones(bar, busca="a-77")) == 1 and almacen.recepciones(bar, busca="zzz") == []


def test_lo_apuntado_no_se_cambia_se_anota(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Sal", []))
    r = llega(bar, n)["id"]
    almacen.anotar_recepcion(bar, 3, AHORA, r, "El lote bueno es L-5")
    assert almacen.recepciones(bar)[0]["notas"][0]["texto"] == "El lote bueno es L-5"
    almacen.tirar(bar, 3, AHORA, "caido", 10, ingrediente_id=n)
    cuenta(bar, n, 50)
    for t in ("mercancia", "mercancia_linea", "mercancia_nota", "merma", "recuento", "almacen_movimiento"):
        for sql in (f"UPDATE {t} SET id = id + 100", f"DELETE FROM {t}"):
            with pytest.raises(sqlite3.IntegrityError):
                bar.execute(sql)


def test_la_recepcion_entra_en_la_carpeta_de_la_inspeccion(bar):  # noqa: F811
    """HO17; Reglamento (CE) 852/2004, art. 5.4.a."""
    n = ficha(bar, ing(bar, "Merluza", []), "pescado")
    llega(bar, n, temp_d=30, lote="M-1", cuando="2027-02-08T09:00:00")
    r = llega(bar, n, temp_d=80, aceptado=False, motivo="Llega a 8 °C")["id"]
    almacen.anotar_recepcion(bar, 3, AHORA, r, "Avisado el proveedor")
    c = cocina.carpeta(bar, "2027-02-08", HOY, AHORA)
    recibido = [(x["lote"], x["aceptado"], x["fuera"]) for x in c["recepcion"]]
    assert recibido == [("M-1", True, False), (None, False, True)]
    s = c["resumen"]
    assert (s["recibido"], s["devuelto"], s["recibido_fuera"]) == (2, 1, 1)
    assert c["recepcion_notas"][0]["texto"] == "Avisado el proveedor"
    assert cocina.carpeta(bar, HOY, HOY, AHORA)["resumen"]["recibido"] == 1
    assert "precio" not in str(c)


# ---------- lo que hay, recuento y mermas ----------


def test_lo_que_nadie_ha_contado_no_sale_a_cero(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Arroz", [], (1000, 300)), minimo=5000)
    llega(bar, n, 20000)
    x = hay(bar, "Arroz")
    assert x["estado"] == "sin_contar" and x["hay_d"] is None and x["valor_cent"] is None
    assert almacen.sugerencias(bar, 3)["sin_contar"] == ["Arroz"]
    cuenta(bar, n, 18000)
    r = almacen.recuentos(bar)[0]
    assert r["primero"] and r["lineas"][0]["diferencia_d"] is None and r["diferencia_cent"] == 0
    x = hay(bar, "Arroz")
    assert (x["hay_d"], x["estado"], x["valor_cent"]) == (18000, "bien", 540)


def test_el_recuento_manda_y_dice_la_diferencia_con_su_coste(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Arroz", [], (1000, 300)))
    cuenta(bar, n, 10000, "2027-02-01T09:00:00")
    llega(bar, n, 20000, cuando="2027-02-03T09:00:00")
    almacen.tirar(bar, 3, "2027-02-04T09:00:00", "caido", 1000, ingrediente_id=n)
    cuenta(bar, n, 11000, "2027-02-10T09:00:00")
    x = almacen.recuentos(bar)[0]["lineas"][0]
    assert (x["teorico_d"], x["contado_d"], x["diferencia_d"], x["coste_cent"]) == (29000, 11000, -18000, -540)
    y = hay(bar, "Arroz")
    assert (y["hay_d"], y["uso_dia_d"], y["quedan_dias"]) == (11000, 2000, 5)
    with pytest.raises(DatoNoValido, match="dos veces"):
        almacen.contar(bar, 3, AHORA, [{"ingrediente_id": n, "contado_d": 1}] * 2)
    with pytest.raises(DatoNoValido):
        cuenta(bar, n, -1)


def test_corregir_un_recuento_el_mismo_dia_no_falsea_el_gasto(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Arroz", []))
    cuenta(bar, n, 10000, "2027-02-01T09:00:00")
    assert hay(bar, "Arroz")["uso_dia_d"] is None
    cuenta(bar, n, 1000, "2027-02-11T09:00:00")  # se equivoca
    cuenta(bar, n, 5000, "2027-02-11T09:05:00")
    assert hay(bar, "Arroz")["uso_dia_d"] == pytest.approx(500, abs=1)


def test_tirar_un_plato_descuenta_su_receta_con_la_merma(bar):  # noqa: F811
    patata = ficha(bar, ing(bar, "Patata", [], (1000, 100)))
    huevo = ficha(bar, ing(bar, "Huevo", [], (10, 200), "ud"))
    mayo = carta.guardar_plato(bar, 1, AHORA, {
        "nombre": "Mayonesa", "tipo": "elaboracion", "unidad": "g", "rinde_d": 10000,
        "lineas": [{"ingrediente_id": huevo, "cantidad_d": 40}]})
    p = plato(bar, "Tortilla", [{"ingrediente_id": patata, "cantidad_d": 8000, "merma_bp": 2000},
                                {"elaboracion_id": mayo, "cantidad_d": 5000}], rinde_d=40)
    cuenta(bar, patata, 50000)
    cuenta(bar, huevo, 300)
    m = almacen.tirar(bar, 3, AHORA, "devuelto", 20, plato_id=p)  # dos raciones de cuatro
    # Media receta: 400 g limpios son 500 g de patata, y 250 g de mayonesa, un huevo.
    assert (hay(bar, "Patata")["hay_d"], hay(bar, "Huevo")["hay_d"]) == (45000, 290)
    r = almacen.mermas(bar, HOY, HOY)
    assert r["total_cent"] == 70 and r["por_motivo"] == [{"motivo": "Devuelto de sala", "coste_cent": 70}]
    almacen.anular_merma(bar, 1, AHORA, m, "Me confundí de plato")
    assert (hay(bar, "Patata")["hay_d"], hay(bar, "Huevo")["hay_d"]) == (50000, 300)
    r = almacen.mermas(bar, HOY, HOY)
    assert r["total_cent"] == 0 and r["mermas"][0]["anulada"] == "Me confundí de plato"
    with pytest.raises(Conflicto):
        almacen.anular_merma(bar, 1, AHORA, m, "Otra vez")


def test_anular_una_merma_de_antes_de_contar_no_toca_lo_contado(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Arroz", []))
    cuenta(bar, n, 10000)
    m = almacen.tirar(bar, 3, AHORA, "caido", 1000, ingrediente_id=n)
    cuenta(bar, n, 10000)
    almacen.anular_merma(bar, 1, AHORA, m, "No se tiró")
    assert hay(bar, "Arroz")["hay_d"] == 10000


def test_la_merma_sin_precio_no_dice_que_cueste_cero(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Sal", []))
    almacen.tirar(bar, 3, AHORA, "caido", 1000, ingrediente_id=n)
    r = almacen.mermas(bar, HOY, HOY)
    assert r["mermas"][0]["coste_cent"] is None and r["sin_coste"] == 1
    for malo in ({"motivo": "robo"}, {"motivo": "otro"}, {"cantidad_d": 0}, {"plato_id": 1}, {"ingrediente_id": None}):
        with pytest.raises(DatoNoValido):
            almacen.tirar(bar, 3, AHORA, **{"motivo": "caido", "cantidad_d": 1, "ingrediente_id": n, **malo})


def test_si_sale_mas_de_lo_que_habia_pide_contar(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Sal", []))
    cuenta(bar, n, 100)
    almacen.tirar(bar, 3, AHORA, "caido", 300, ingrediente_id=n)
    assert hay(bar, "Sal")["estado"] == "recontar"


def test_las_partidas_avisan_hasta_que_alguien_dice_que_no_quedan(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Nata", [], (1000, 390)))
    cuenta(bar, n, 0)
    for lote, hasta in (("A", "2027-02-11"), ("B", "2027-02-13"), ("C", "2027-02-14")):
        llega(bar, n, 10000, lote=lote, fecha_limite=hasta, fecha_tipo="caducidad")
    ps = almacen.partidas(bar, AHORA)
    assert [(p["lote"], p["dias"]) for p in ps] == [("A", 1), ("B", 3)]
    almacen.cerrar_partida(bar, 3, AHORA, ps[0]["id"])
    with pytest.raises(DatoNoValido, match="más de lo que llegó"):
        almacen.cerrar_partida(bar, 3, AHORA, ps[1]["id"], 10001)
    almacen.cerrar_partida(bar, 3, "2027-02-14T09:00:00", ps[1]["id"], 4000)
    assert [p["lote"] for p in almacen.partidas(bar, "2027-02-14T09:00:00")] == ["C"]
    m = almacen.mermas(bar, "2027-02-14", "2027-02-14")["mermas"][0]
    assert (m["motivo"], m["coste_cent"], m["nota"]) == ("caducado", 156, "Lote B")
    assert hay(bar, "Nata")["hay_d"] == 26000  # lo gastado no se descuenta aquí: lo dice el siguiente recuento
    with pytest.raises(Conflicto):
        almacen.cerrar_partida(bar, 3, AHORA, ps[0]["id"], 10)
    assert len(almacen.mermas(bar, HOY, HOY)["mermas"]) == 0


# ---------- pedidos ----------


def test_el_pedido_cubre_el_minimo_lo_previsto_y_lo_que_viene_de_camino(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Arroz", [], (1000, 300)), minimo=30000)  # bolsas de 1 kg, mínimo 3 kg
    cuenta(bar, n, 60000, "2027-01-31T11:00:00")
    cuenta(bar, n, 20000, AHORA)  # 400 g al día
    s = almacen.sugerencias(bar, 5)
    x = s["proveedores"][0]["lineas"][0]
    # 3 kg de mínimo y 2 kg para cinco días, menos los 2 kg que hay: 3 bolsas.
    assert (x["envases"], x["previsto_d"], s["proveedores"][0]["total_cent"]) == (3, 20000, 900)
    p = almacen.guardar_pedido(bar, 2, AHORA, "Proveedor A", [{"ingrediente_id": n, "envases": 2}], "2027-02-12")
    assert almacen.sugerencias(bar, 5)["proveedores"][0]["lineas"][0]["envases"] == 3  # preparado no es pedido
    almacen.marcar_pedido(bar, 2, AHORA, p)
    assert almacen.sugerencias(bar, 5)["proveedores"][0]["lineas"][0]["envases"] == 1
    ficha(bar, n, minimo=None)
    assert almacen.sugerencias(bar, 5)["proveedores"] == []
    with pytest.raises(DatoNoValido):
        almacen.sugerencias(bar, 0)


def test_la_vida_de_un_pedido(bar):  # noqa: F811
    n, m = ficha(bar, ing(bar, "Arroz", [], (1000, 300))), ficha(bar, ing(bar, "Sal", []))
    lin = [{"ingrediente_id": n, "envases": 5}]
    for mal in ({"lineas": []}, {"lineas": lin * 2}, {"lineas": [{"ingrediente_id": n, "envases": 0}]},
                {"lineas": [{"ingrediente_id": m, "envases": 1}]}, {"lineas": lin, "para_dia": "2027-02-09"},
                {"lineas": lin, "para_dia": "2027-02-30"}):
        with pytest.raises(DatoNoValido):
            almacen.guardar_pedido(bar, 2, AHORA, "Proveedor A", **mal)
    p = almacen.guardar_pedido(bar, 2, AHORA, "Proveedor A", lin, "2027-02-11", "Por la puerta de atrás")
    with pytest.raises(Conflicto, match="todavía no"):
        llega(bar, n, pedido_id=p)
    texto = almacen.pedidos(bar, True)[0]["texto"]
    assert "Bar de prueba" in texto and "11/02/2027" in texto and "Arroz: 5 × Bolsa" in texto
    assert "€" not in texto and "Por la puerta de atrás" in texto
    assert almacen._cuanto({"envases": 5, "formato": "Por kilo", "cantidad_d": 10000, "unidad": "g"}) == "5 kg"
    almacen.marcar_pedido(bar, 2, AHORA, p)
    with pytest.raises(Conflicto, match="ya está mandado"):
        almacen.guardar_pedido(bar, 2, AHORA, "Proveedor A", lin, pedido_id=p)
    for sql in ("DELETE FROM compra_pedido_linea", "UPDATE compra_pedido_linea SET envases = 9"):
        with pytest.raises(sqlite3.IntegrityError):
            bar.execute(sql)
    # Llega una parte; lo demás sigue en camino, y al final no viene.
    llega(bar, n, 30000, pedido_id=p, queda_abierto=True, proveedor="Lo que diga el pedido manda")
    assert almacen.recepciones(bar)[0]["proveedor"] == "Proveedor A" and hay(bar, "Arroz")["en_camino_d"] == 20000
    llega(bar, n, 10000, pedido_id=p, queda_abierto=True, aceptado=False, motivo="Bolsas rotas")
    assert hay(bar, "Arroz")["en_camino_d"] == 20000
    assert almacen.cerrar_pedido(bar, 2, AHORA, p) == "recibido" and hay(bar, "Arroz")["en_camino_d"] == 0
    with pytest.raises(Conflicto, match="ya se recibió"):
        llega(bar, n, pedido_id=p)
    q = almacen.guardar_pedido(bar, 2, AHORA, "Proveedor A", lin)
    assert almacen.cerrar_pedido(bar, 2, AHORA, q) == "anulado"
    with pytest.raises(NoEncontrado):
        almacen.marcar_pedido(bar, 2, AHORA, 99)


def test_un_proveedor_no_sale_dos_veces_por_las_mayusculas(bar):  # noqa: F811
    ing(bar, "Arroz", [], (1000, 300))
    almacen.poner_proveedor(bar, "PROVEEDOR A", "+34 600 000 000", "Antes de las 18:00")
    almacen.poner_proveedor(bar, "Proveedor a", "600 000 001", None)
    assert [(p["telefono"], p["nota"]) for p in almacen.proveedores(bar)] == [("600 000 001", None)]
    for malo in ("12345", "llama a Pepe 600000000"):
        with pytest.raises(DatoNoValido):
            almacen.poner_proveedor(bar, "Proveedor A", malo, None)


# ---------- por la API ----------


def test_el_equipo_recibe_cuenta_y_tira_sin_ver_precios_ni_lo_que_tendria_que_haber(web):  # noqa: F811
    c, cab, _ = web
    eq = cab["profesional"]
    r = c.get("/api/almacen", headers=eq)
    assert r.status_code == 200 and not re.search(r"precio|coste|valor|hay_d|minimo_d|total|telefono", r.text)
    en_hoy = str(c.get("/api/hoy", headers=eq).json()["hosteleria"]["almacen"])
    assert not re.search(r"precio|coste|hay_d|minimo_d", en_hoy)
    assert not re.search(r"precio|coste", c.get("/api/almacen/recepciones", headers=eq).text)
    n = next(i["id"] for i in r.json()["ingredientes"] if i["conservacion"] == "ambiente")
    linea = {"ingrediente_id": n, "cantidad_d": 100}
    assert c.post("/api/almacen/recepciones", headers=eq, json={"proveedor": "Almacén de Prueba", "lineas": [linea]}
                  ).status_code == 201
    r = c.post("/api/almacen/recepciones", headers=eq,
               json={"proveedor": "Almacén de Prueba", "lineas": [{**linea, "precio_cent": 100}]})
    assert r.status_code == 400 and "encargado" in r.json()["detalle"]
    assert c.post("/api/almacen/recuentos", headers=eq, json={"lineas": [{"ingrediente_id": n, "contado_d": 5}]}
                  ).status_code == 201
    assert c.post("/api/almacen/mermas", headers=eq, json={**linea, "motivo": "caido"}).status_code == 201


def test_quien_abre_y_quien_no_cada_puerta_del_almacen(web):  # noqa: F811
    """La tabla de permisos se recorre con los perfiles activos; este no lo está, así que se mira aquí."""
    from test_permisos_rutas import tabla

    c, cab, _ = web
    vistas = 0
    for clave, (modulo, quien) in tabla().items():
        if modulo != "almacen":
            continue
        metodo, ruta = clave.split(" ")
        r = c.request(metodo, re.sub(r"\{\w+\}", "1", ruta), headers=cab["profesional"],
                      json=None if metodo == "GET" else {})
        vistas += 1
        if quien == "todos":
            assert r.status_code != 403, clave
        elif r.status_code != 422:  # sin los datos, FastAPI contesta antes de mirar el rol: se prueba abajo
            assert r.status_code == 403, clave
        assert c.request(metodo, re.sub(r"\{\w+\}", "1", ruta)).status_code in (401, 422), clave
    assert vistas == 17
    eq, dia = cab["profesional"], "?desde=2027-01-01&hasta=2027-02-10"
    for metodo, ruta, cuerpo in (
            ("PUT", "ingredientes/1", {"conservacion": "ambiente"}), ("PUT", "proveedores", {"nombre": "Uno"}),
            ("POST", "pedidos", {"proveedor": "Uno", "lineas": []}), ("GET", "mermas" + dia, None),
            ("PUT", "pedidos/1", {"proveedor": "Uno", "lineas": []}), ("POST", "mermas/1/anular", {"texto": "Error"})):
        assert c.request(metodo, "/api/almacen/" + ruta, headers=eq, json=cuerpo).status_code == 403, ruta
    assert c.get("/api/almacen/mermas" + dia, headers=cab["recepcion"]).status_code == 200


def test_recibir_con_precio_pone_al_dia_el_coste(web):  # noqa: F811
    c, cab, conn = web
    g = cab["recepcion"]
    i = next(x for x in c.get("/api/almacen", headers=g).json()["ingredientes"] if x["nombre"] == "Arroz bomba")
    datos = {"proveedor": "Almacén de Prueba", "lineas": [{"ingrediente_id": i["id"], "envases": 2}]}
    p = c.post("/api/almacen/pedidos", headers=g, json=datos).json()["id"]
    assert c.post(f"/api/almacen/pedidos/{p}/mandado", headers=g).status_code == 200
    r = c.post("/api/almacen/recepciones", headers=g, json={"pedido_id": p, "lineas": [
        {"ingrediente_id": i["id"], "cantidad_d": 100000, "precio_cent": 1777}]})
    assert r.status_code == 201 and r.json()["revisar"] == []
    assert carta.precio(conn, i["id"])["precio_cent"] == 1777
    assert conn.execute("SELECT estado FROM compra_pedido WHERE id = ?", (p,)).fetchone()[0] == "recibido"


def test_la_demo_ensena_el_almacen_entero(web):  # noqa: F811
    c, cab, conn = web
    a = c.get("/api/almacen", headers=cab["admin"]).json()
    assert all(i["conservacion"] and i["estado"] != "sin_contar" for i in a["ingredientes"])
    assert {i["estado"] for i in a["ingredientes"]} >= {"bien", "bajo"} and a["partidas"] and a["llegan"]
    p = c.get("/api/almacen/pedidos", headers=cab["admin"]).json()
    assert len(p["sugerido"]["proveedores"]) >= 2 and {"pedido", "recibido"} <= {x["estado"] for x in p["pedidos"]}
    rs = almacen.recepciones(conn, maximo=1000)
    assert len(rs) >= 15 and any(not x["aceptado"] for r in rs for x in r["lineas"])
    assert any(x["fuera"] and x["aceptado"] for r in rs for x in r["lineas"])
    assert len(almacen.recuentos(conn)) >= 3
    assert c.get("/api/hoy", headers=cab["admin"]).json()["hosteleria"]["almacen"]["bajo"]


def test_el_almacen_no_se_abre_en_otro_sector():
    assert all("almacen" not in perfiles.cargar(s).modulos for s in perfiles.sectores())


def test_ningun_archivo_de_la_pantalla_pisa_una_funcion_de_otro():
    """Los programas comparten página: dos funciones con el mismo nombre en dos archivos dejan rota a la primera en
    todos los sectores, sin ningún error. Pasó al escribir el almacén con el «Recibir» del taller."""
    carpeta = Path(almacen.__file__).parent / "web"
    archivos = re.findall(r'src="/web/([\w.]+)"', (carpeta / "index.html").read_text("utf-8"))
    assert len(archivos) >= 6
    donde: dict[str, str] = {}
    for a in archivos:
        for n in re.findall(r"^(?:async )?(?:function|const|let|class) (\w+)", (carpeta / a).read_text("utf-8"), re.M):
            assert donde.setdefault(n, a) == a, f"«{n}» está en {donde[n]} y en {a}"


# ---------- repaso del 25/12 (tanda de las 17:20) ----------


def test_cuando_vuelve_el_producto_de_siempre_se_mira_otra_vez(bar):  # noqa: F811
    """Un día llega margarina en lugar de mantequilla y se revisa. Al volver la mantequilla, del mismo proveedor, sus
    alérgenos no son los de la margarina."""
    n = ficha(bar, ing(bar, "Mantequilla", [{"codigo": 7}], (1000, 800)))
    plato(bar, "Puré", [{"ingrediente_id": n, "cantidad_d": 200}])
    assert llega(bar, n, sustituto="Margarina vegetal")["revisar"] == ["Mantequilla"]
    carta.poner_alergenos(bar, 1, AHORA, n, [])  # la margarina no lleva leche
    assert en_carta(bar, "Puré")["lleva"] == []
    # Lo que se devuelve no ha entrado: no cambia nada.
    assert llega(bar, n, cuando="2027-02-10T11:30:00", aceptado=False, motivo="Venía roto")["revisar"] == []
    r = llega(bar, n, cuando="2027-02-10T12:00:00")
    assert r["revisar"] == ["Mantequilla"] and en_carta(bar, "Puré")["sin_revisar"] == ["Mantequilla"]
    assert "Mantequilla" in carta.versiones(bar)[0]["que"]
    carta.poner_alergenos(bar, 1, AHORA, n, [{"codigo": 7}])
    assert llega(bar, n, cuando="2027-02-10T13:00:00")["revisar"] == []  # ya se miró: no lo pide más


# ---------- repaso del 25/12/2026 (tanda de las 20:20) ----------


def test_si_no_se_tiro_la_partida_vuelve_a_avisar_de_su_fecha(bar):  # noqa: F811
    """Anular lo tirado dejaba la partida cerrada: la comida seguía en la cámara y nadie avisaba de que caducaba."""
    n = ficha(bar, ing(bar, "Nata", [], (1000, 390)))
    cuenta(bar, n, 0)
    llega(bar, n, 10000, lote="A", fecha_limite="2027-02-11", fecha_tipo="caducidad")
    p = almacen.partidas(bar, AHORA)[0]["id"]
    almacen.cerrar_partida(bar, 3, AHORA, p, 4000)
    assert almacen.partidas(bar, AHORA) == []
    with pytest.raises(sqlite3.IntegrityError):  # sin anular, la marca no se borra
        bar.execute("DELETE FROM lote_cerrado")
    m = almacen.mermas(bar, HOY, HOY)["mermas"][0]["id"]
    almacen.anular_merma(bar, 1, AHORA, m, "Era otra nata")
    assert [x["id"] for x in almacen.partidas(bar, AHORA)] == [p]
    almacen.cerrar_partida(bar, 3, AHORA, p)
    with pytest.raises(sqlite3.IntegrityError):  # y lo que se da por gastado, tampoco
        bar.execute("DELETE FROM lote_cerrado")


def test_lo_que_sale_poco_a_poco_tambien_se_pide(bar):  # noqa: F811
    """Cuatro lechugas en diez días son 0,4 al día: redondeadas antes de multiplicar, el pedido decía que ninguna."""
    n = ficha(bar, ing(bar, "Lechuga", [], (1, 90), "ud"), minimo=20)
    cuenta(bar, n, 60, "2027-01-31T11:00:00")
    cuenta(bar, n, 20, AHORA)
    assert hay(bar, "Lechuga")["uso_dia_d"] == 4
    x = almacen.sugerencias(bar, 5)["proveedores"][0]["lineas"][0]
    assert (x["previsto_d"], x["envases"]) == (20, 2)


def test_lo_que_se_anulo_no_se_tiro_lo_gasto_la_cocina(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Arroz", [], (1000, 300)))
    cuenta(bar, n, 60000, "2027-01-31T11:00:00")
    m = almacen.tirar(bar, 3, "2027-02-01T11:00:00", "caido", 20000, ingrediente_id=n)
    cuenta(bar, n, 20000, AHORA)
    assert hay(bar, "Arroz")["uso_dia_d"] == 2000
    almacen.anular_merma(bar, 1, AHORA, m, "No se tiró")
    assert hay(bar, "Arroz")["uso_dia_d"] == 4000


def test_tirar_un_plato_con_la_receta_a_medias_no_da_un_coste_corto(bar):  # noqa: F811
    carne = ficha(bar, ing(bar, "Carne", [], (1000, 1000)))
    salsa = carta.guardar_plato(bar, 1, AHORA, {"nombre": "Salsa", "tipo": "elaboracion", "unidad": "g",
                                                "rinde_d": 10000, "lineas": []})
    p = plato(bar, "Filete", [{"ingrediente_id": carne, "cantidad_d": 2000},
                              {"elaboracion_id": salsa, "cantidad_d": 500}], en_carta=False)
    cuenta(bar, carne, 10000)
    almacen.tirar(bar, 3, AHORA, "devuelto", 10, plato_id=p)
    r = almacen.mermas(bar, HOY, HOY)
    assert r["mermas"][0]["coste_cent"] is None and r["sin_coste"] == 1
    assert hay(bar, "Carne")["hay_d"] == 8000  # lo que sí se sabe se descuenta


def test_avisa_de_lo_que_ya_esta_en_un_pedido_sin_mandar(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Arroz", [], (1000, 300)), minimo=30000)
    cuenta(bar, n, 0)
    assert almacen.sugerencias(bar, 3)["proveedores"][0]["lineas"][0]["sin_mandar_d"] == 0
    p = almacen.guardar_pedido(bar, 2, AHORA, "Proveedor A", [{"ingrediente_id": n, "envases": 3}])
    assert almacen.sugerencias(bar, 3)["proveedores"][0]["lineas"][0]["sin_mandar_d"] == 30000
    almacen.cerrar_pedido(bar, 2, AHORA, p)
    assert almacen.sugerencias(bar, 3)["proveedores"][0]["lineas"][0]["sin_mandar_d"] == 0


def test_lo_mismo_en_dos_lotes_entra_en_una_recepcion_y_avisa_de_cada_fecha(bar):  # noqa: F811
    n = ficha(bar, ing(bar, "Nata", []))
    cuenta(bar, n, 0)
    almacen.recibir(bar, 3, AHORA, "Proveedor A", [
        {"ingrediente_id": n, "cantidad_d": 4000, "lote": "A", "fecha_limite": "2027-02-11", "fecha_tipo": "caducidad"},
        {"ingrediente_id": n, "cantidad_d": 6000, "lote": "B", "fecha_limite": "2027-02-12", "fecha_tipo": "caducidad"},
        {"ingrediente_id": n, "cantidad_d": 1000, "lote": "B", "aceptado": False, "motivo": "Rota"}])
    assert [(p["lote"], p["cantidad_d"]) for p in almacen.partidas(bar, AHORA)] == [("A", 4000), ("B", 6000)]
    assert hay(bar, "Nata")["hay_d"] == 10000


def test_una_lectura_fuera_de_limite_no_se_olvida_al_cambiar_de_dia(bar):  # noqa: F811
    p = cocina.guardar_punto(bar, {"nombre": "Cámara", "regla": "propia", "min_d": None, "max_d": 40,
                                   "hora_1": "10:00", "hora_2": None})
    x = cocina.apuntar(bar, 3, "2027-02-09T22:00:00", p, 1, 90)["id"]
    assert cocina.hoy(bar, "2027-02-09T23:00:00")["sin_medida_antes"] == []  # ese día ya sale en la ronda
    h = cocina.hoy(bar, AHORA)
    assert h["fuera"] == [] and [(y["id"], y["limite"]) for y in h["sin_medida_antes"]] == [(x, "4 °C o menos")]
    assert cocina.dia(bar, AHORA)["sin_medida_antes"][0]["id"] == x
    cocina.medida(bar, 3, AHORA, x, "Se tiró lo de dentro")
    assert cocina.hoy(bar, AHORA)["sin_medida_antes"] == []
    f = cocina.carpeta(bar, "2027-02-09", HOY, AHORA)["lecturas"][0]
    assert (f["momento"][:10], f["medida_en"]) == ("2027-02-09", AHORA)  # la carpeta dice cuándo se escribió


def test_las_partidas_que_ya_se_quedaron_cerradas_vuelven_al_actualizar():
    sql = (Path(almacen.__file__).parent / "migraciones" / "0087_partida_vuelve.sql").read_text(encoding="utf-8")
    assert "DELETE FROM lote_cerrado WHERE merma_id IN (SELECT merma_id FROM merma_anulada)" in sql
