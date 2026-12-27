"""«Exportar todo» en Hostelería, Gestión y Facturas (repaso del 25/12/2026). Todo inventado."""

import csv
import io
import zipfile
from datetime import datetime

import pytest
from centros import carta, db, demo, exportar, gestion_cuentas, perfiles
from test_hosteleria import bar, ing, plato, web  # noqa: F401

DE_CLIENTES = {"clientes.csv", "servicios.csv", "productos.csv", "bonos.csv", "citas.csv", "ventas.csv"}


def zip_de(conn, sector: str) -> zipfile.ZipFile:
    return zipfile.ZipFile(io.BytesIO(exportar.exportar(conn, 1, modulos=set(perfiles.cargar(sector).modulos))[1]))


def hoja(z: zipfile.ZipFile, nombre: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(z.read(nombre).decode("utf-8-sig")), delimiter=";"))


def sueltas(z: zipfile.ZipFile) -> set[str]:
    return {n for n in z.namelist() if "/" not in n and n.endswith(".csv")}


def linea(ingrediente: int, cantidad_d: int) -> dict:
    return {"ingrediente_id": ingrediente, "cantidad_d": cantidad_d}


def test_un_bar_se_lleva_lo_suyo_y_no_hojas_de_clientes_vacias(con_hosteleria):
    conn = db.abrir()
    demo.crear_demo_completa(conn, "hosteleria", datetime(2027, 2, 10, 11))
    z = zip_de(conn, "hosteleria")
    assert sueltas(z) == {"ingredientes.csv", "platos.csv", "recetas.csv", "reservas.csv",
                          "registro-de-jornada-2027.csv"}
    leeme = z.read("LEEME.txt").decode()
    assert all(n in leeme for n in sueltas(z)) and "clientes.csv" not in leeme and "{" not in leeme
    assert "datos personales y de salud" in leeme  # las alergias de las reservas
    assert len(hoja(z, "reservas.csv")) == conn.execute("SELECT COUNT(*) FROM sala_reserva").fetchone()[0]
    assert len(hoja(z, "recetas.csv")) == conn.execute("SELECT COUNT(*) FROM plato_linea").fetchone()[0]
    borradas = [r for r in hoja(z, "reservas.csv") if r["Datos borrados"]]
    assert borradas and not any(r["Nombre"] or r["Teléfono"] or r["Alergias"] for r in borradas)
    conn.close()


def test_los_alergenos_de_la_hoja_son_los_de_la_carta_y_lo_que_falta_se_dice(bar):  # noqa: F811
    leche = ing(bar, "Leche", [{"codigo": 7, "tipo": "contiene"}], precio=(1000, 100))
    raro = ing(bar, "Polvo sin mirar")
    plato(bar, "Natillas", [linea(leche, 2000)])
    plato(bar, "Misterio", [linea(leche, 2000), linea(raro, 10)])
    z = zip_de(bar, "hosteleria")
    platos = {p["Plato"]: p for p in hoja(z, "platos.csv")}
    assert (platos["Natillas"]["Lleva"], platos["Natillas"]["Falta por revisar"]) == ("Leche", "")
    assert platos["Natillas"]["Coste"] == "0,20"
    assert platos["Misterio"]["Falta por revisar"] == "Polvo sin mirar" and platos["Misterio"]["Coste"] == ""
    ingredientes = {i["Ingrediente"]: i for i in hoja(z, "ingredientes.csv")}
    assert ingredientes["Polvo sin mirar"]["Alérgenos revisados"] == "SIN REVISAR"
    assert ingredientes["Leche"]["Cantidad del formato"] == "1000"
    assert carta.platos(bar)[0]["cuentas"]  # la hoja sale de aquí


def test_gestion_lleva_facturas_y_gastos_como_en_sus_libros(con_gestion):
    conn = db.abrir()
    demo.crear_demo_completa(conn, "gestion", datetime(2027, 2, 10, 11))
    z = zip_de(conn, "gestion")
    assert DE_CLIENTES | {"facturas.csv", "gastos.csv", "proveedores.csv", "presupuestos.csv"} <= sueltas(z)
    libro = gestion_cuentas.libro_ingresos(conn, "0001-01-01", "9999-12-31")
    assert z.read("facturas.csv").decode("utf-8-sig") == libro and len(libro.splitlines()) > 5
    assert "facturas.csv" in z.read("LEEME.txt").decode()
    conn.close()


@pytest.mark.parametrize("sector", ["peluqueria", "taller"])
def test_un_centro_de_citas_sigue_igual(sector):
    conn = db.abrir()
    demo.crear_demo(conn, sector)
    z = zip_de(conn, sector)
    assert sueltas(z) == DE_CLIENTES
    assert "clientes.csv   Fichas de clientes" in z.read("LEEME.txt").decode()
    conn.close()


def test_por_la_pantalla_solo_direccion(web):  # noqa: F811
    c, cab, _ = web
    assert [c.get("/api/exportar.zip", headers=cab[r]).status_code for r in ("profesional", "recepcion")] == [403, 403]
    r = c.get("/api/exportar.zip", headers=cab["admin"])
    assert "platos.csv" in zipfile.ZipFile(io.BytesIO(r.content)).namelist()
