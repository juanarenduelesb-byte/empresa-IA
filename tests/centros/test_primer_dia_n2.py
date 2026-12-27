"""El primer día (N2, 27/12/2026): lo que un negocio tiene de verdad, con archivos sucios. Todo inventado."""

import base64
import json
from pathlib import Path

import pytest
from centros import carta, db, importar, perfiles
from centros.errores import DatoNoValido

BAR = Path(db.__file__).parents[3] / "hosteleria" / "perfil.json"
PERSONA = perfiles.PersonaAlta(nombre="Dueña", rol="admin", pin="7391")


def negocio(sector, con_ejemplos=False):
    conn = db.abrir(":memory:")
    if sector == "hosteleria":  # sin activar: se prueba con su perfil, como hace la demo
        conn.execute("INSERT INTO persona (nombre, rol, pin_hash) VALUES ('Dueña', 'admin', 'x')")
        return conn, perfiles.Perfil.model_validate(json.loads(BAR.read_text(encoding="utf-8")))
    perfiles.iniciar_centro(conn, sector, "Mi negocio", [PERSONA], con_ejemplos=con_ejemplos)
    return conn, perfiles.cargar(sector)


def trae(conn, perfil, texto, codificacion="utf-8"):
    """Los tres pasos de la pantalla sin tocar nada: analizar, ver e importar."""
    b64 = base64.b64encode(texto.encode(codificacion)).decode()
    a = importar.analizar(b64, "archivo.csv", perfil=perfil)
    tipo, columnas = a["tipo_probable"], a["sugerencias"][a["tipo_probable"]]
    filas = importar.leer(b64, "archivo.csv")["filas"]
    v = importar.vista(conn, tipo, filas, columnas, a["con_titulos"], perfil)
    r = importar.importar(conn, tipo, filas, columnas, "archivo.csv", 1, con_titulos=a["con_titulos"], perfil=perfil)
    clave = ("nombre", "nombre_completo", "matricula")
    return tipo, {next((f["celdas"][k] for k in clave if f["celdas"].get(k)), None): f for f in v["filas"]}, r


def test_listado_con_el_nombre_del_negocio_encima_y_el_total_debajo():
    conn, perfil = negocio("peluqueria")
    tipo, filas, r = trae(conn, perfil, (
        "Listado de clientas;;;\nPeluquería Ejemplo, 12/12/2026;;;\n;;;\nNombre;Móvil;Cumple;Observaciones\n"
        "MARÍA LÓPEZ;611 22 33 44;3/5/85;alergia al amoniaco\nPérez Ruiz, Ana;+34 622.11.22.33 / 91 555 44 33;;\n"
        "Lola;622334455;14-feb;prefiere tardes\nTotal clientas: 3;;;\n"), "cp1252")
    assert (tipo, r["creadas"], r["errores"]) == ("clientes", 3, 1)
    assert "total" in filas["Total clientas: 3"]["motivo"]
    c = {f["nombre"]: dict(f) for f in conn.execute("SELECT * FROM cliente")}
    assert c["MARÍA"]["avisos"] == "alergia al amoniaco", "una alergia en Observaciones se tiene que ver en la agenda"
    assert c["MARÍA"]["fecha_nacimiento"] == "1985-05-03"
    assert c["Ana"]["telefono"] == "+34 622.11.22.33" and "91 555 44 33" in c["Ana"]["notas"]
    assert c["Lola"]["fecha_nacimiento"] is None and c["Lola"]["notas"] == "prefiere tardes · Cumpleaños: 14-feb"


def test_la_tarifa_de_la_pared_sin_titulos():
    conn, perfil = negocio("peluqueria")
    tipo, filas, r = trae(conn, perfil, "TARIFAS 2026,,\nSEÑORA,,\nCorte y peinado,25 €,45'\nMechas,desde 60€,2h\n"
                                        "Tinte,32,1h15\nPeinado,15-18 €,30 min\nCABALLERO,,\nCorte,14€,\n")
    assert (tipo, r["creadas"]) == ("servicios", 4)
    s = {f["nombre"]: (f["duracion_min"], f["precio_cent"]) for f in conn.execute("SELECT * FROM servicio")}
    assert s == {"Corte y peinado": (45, 2500), "Mechas": (120, 6000), "Tinte": (75, 3200), "Corte": (30, 1400)}
    assert "dos precios" in filas["Peinado"]["motivo"] and "30 minutos" in filas["Corte"]["aviso"]


def test_el_precio_de_ejemplo_se_cambia_por_el_del_archivo():
    """Con los servicios de ejemplo cargados, el precio de verdad se saltaba y se quedaba el inventado."""
    conn, perfil = negocio("peluqueria", con_ejemplos=True)
    texto = "Servicio;Precio\nCorte de pelo;21,50\n"
    _, filas, r = trae(conn, perfil, texto)
    assert filas["Corte de pelo"]["estado"] == "repetida" and "se pone el tuyo" in filas["Corte de pelo"]["aviso"]
    s = conn.execute("SELECT * FROM servicio WHERE nombre = 'Corte de pelo'").fetchone()
    assert (r["creadas"], r["cambiadas"], s["precio_cent"], s["precio_ejemplo"]) == (0, 1, 2150, 0)
    with pytest.raises(DatoNoValido, match="ninguna fila nueva"):  # ya es suyo: no se pisa otra vez
        trae(conn, perfil, texto.replace("21,50", "99"))


def test_taller_con_marca_y_modelo_juntos_y_horas():
    conn, perfil = negocio("taller")
    trae(conn, perfil, "Cliente;NIF;Tlf\nJuan Pérez Gómez;12345678Z;600111222\n")
    tipo, _, r = trae(conn, perfil, "Matrícula;Marca/Modelo;Titular;Teléfono;Km;ITV\n"
                                    "1234-BCD;SEAT IBIZA 1.4;Juan Pérez Gómez;600111222;125.000;05/2027\n")
    v = conn.execute("SELECT * FROM vehiculo").fetchone()
    assert (tipo, r["creadas"]) == ("vehiculos", 1)
    assert (v["matricula"], v["marca"], v["modelo"], v["proxima_itv"]) == ("1234BCD", "SEAT", "IBIZA 1.4", "2027-05-01")
    tipo, filas, r = trae(conn, perfil, "Trabajo;Horas;Precio\nCambio de aceite;0,5;24\nPastillas;1;48 + IVA\n")
    assert (tipo, r["creadas"]) == ("servicios", 1) and "con IVA" in filas["Pastillas"]["motivo"]
    assert conn.execute("SELECT duracion_min FROM servicio").fetchone()[0] == 30


def test_la_carta_y_los_ingredientes_de_un_bar():
    conn, perfil = negocio("hosteleria")
    tipo, filas, r = trae(conn, perfil, "TABERNA;;\nFamilia;Artículo;PVP\nEntrantes;Croquetas;9,50 €\n"
                                        "Entrantes;Jamón;desde 12\n;Postres caseros;\nPostres;Tarta;6\n")
    assert (tipo, r["creadas"], r["errores"]) == ("platos", 3, 1)
    p = conn.execute("SELECT * FROM plato WHERE nombre = 'Croquetas'").fetchone()
    assert (p["categoria"], p["precio_cent"], p["en_carta"]) == ("Entrantes", 950, 0)
    assert not carta.ver_plato(conn, p["id"])["en_carta"], "sin receta no se sabe qué alérgenos lleva: no va a la carta"
    tipo, _, i = trae(conn, perfil, "Producto;Formato\nHarina;saco 25 kg\nHuevos;docena\nAceite;5 L\n")
    assert tipo == "ingredientes"
    assert {f["nombre"]: f["unidad"] for f in conn.execute("SELECT nombre, unidad FROM ingrediente")} == {
        "Harina": "g", "Huevos": "ud", "Aceite": "ml"}
    assert all(x["revisado_en"] is None for x in map(dict, conn.execute("SELECT * FROM ingrediente")))
    assert importar.deshacer(conn, i["id"], 1)["quitadas"] == 3
    assert importar.deshacer(conn, r["id"], 1)["quitadas"] == 3


def test_un_archivo_normal_se_lee_como_siempre():
    conn, perfil = negocio("peluqueria")
    b64 = base64.b64encode(b"Nombre;Apellidos;Telefono\nTelefono;Movil;600111222\n").decode()
    a = importar.analizar(b64, "a.csv", perfil=perfil)
    assert (a["titulos"], a["filas"], a["con_titulos"]) == (["Nombre", "Apellidos", "Telefono"], 1, True)
