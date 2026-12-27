"""Repaso del 26/12/2026: el cambio de año y la noche en que cambia la hora. Todo inventado."""

import io
import json
import os
import shutil
import subprocess
import time
import zipfile
from datetime import date, datetime
from pathlib import Path

import pytest
from centros import cocina, db, demo, gestion_cuentas, gestion_factura, perfiles, turnos
from centros import presupuestos as pr
from centros import presupuestos_firma as pf
from centros import recepcionista_lengua as lengua

WEB = Path(cocina.__file__).parent / "web"


@pytest.fixture
def en_madrid(monkeypatch):
    monkeypatch.setenv("TZ", "Europe/Madrid")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


@pytest.fixture
def bar():
    c = db.abrir(":memory:")
    perfiles.iniciar_centro(c, "peluqueria", "Bar Inventado", [
        perfiles.PersonaAlta(nombre="Cocina Inventada", rol="admin", pin="4821")])
    yield c
    c.close()


def test_enfriar_la_noche_en_que_se_atrasa_el_reloj(bar, en_madrid):
    """RD 1086/2020, art. 30.6: menos de dos horas. De 1:30 a 2:40 del 31/10/2027 pueden ser dos horas y diez."""
    a = cocina.empezar(bar, 1, "2027-10-31T01:30:00", "enfriar", "Caldo", 700)
    assert cocina.leer_proceso(bar, 1, "2027-10-31T02:40:00", a, 90) == {"terminado": False, "a_tiempo": False}
    b = cocina.empezar(bar, 1, "2027-10-31T01:30:00", "enfriar", "Salsa", 700)
    assert cocina.leer_proceso(bar, 1, "2027-10-31T01:59:00", b, 90)["terminado"]


def test_enfriar_la_noche_en_que_se_adelanta_el_reloj(bar, en_madrid):
    """De 1:30 a 3:40 del 28/03/2027 va una hora y diez: no hay que tirar nada."""
    a = cocina.empezar(bar, 1, "2027-03-28T01:30:00", "enfriar", "Caldo", 700)
    p = cocina.hoy(bar, "2027-03-28T03:40:00")["procesos"][0]
    assert (p["quedan_min"], p["fuera_de_tiempo"], p["tope"]) == (50, False, "2027-03-28T04:30:00")
    assert cocina.leer_proceso(bar, 1, "2027-03-28T03:40:00", a, 90)["terminado"]


def test_el_cuadrante_cuenta_las_horas_de_verdad(en_madrid):
    """Salir a las 22:00 del sábado y entrar a las 10:00 del domingo en que se adelanta el reloj son once horas de
    descanso, no doce (ET, art. 34.3); y de 20:00 a 5:00 la noche en que se atrasa, diez de trabajo, no nueve."""
    def avisos(*ts):
        ts = [{"persona_id": 1, "persona": "Ana Inventada", "fecha": f, "inicio": a, "fin": b} for f, a, b in ts]
        r = turnos.revisar(ts, {}, {"max_dia_min": 540, "descanso_min": 720}, date(2027, 1, 1), date(2027, 12, 31))
        return [(x["clase"], x["texto"]) for x in r if x["clase"] != "pausa"]

    [(clase, texto)] = avisos(("2027-03-27", "18:00", "22:00"), ("2027-03-28", "10:00", "14:00"))
    assert clase == "descanso" and "descansa 11 h." in texto
    assert avisos(("2027-03-20", "18:00", "22:00"), ("2027-03-21", "10:00", "14:00")) == []
    [(clase, texto)] = avisos(("2027-10-30", "20:00", "05:00"))
    assert clase == "dia" and "10 h en un día" in texto
    assert avisos(("2027-10-23", "20:00", "05:00")) == []


@pytest.mark.parametrize(("hoy", "texto", "dia"), [
    (date(2027, 12, 30), "el 29 de febrero", date(2028, 2, 29)), (date(2028, 1, 5), "el 29/2", date(2028, 2, 29)),
    (date(2026, 12, 30), "el 29 de febrero", None), (date(2028, 3, 1), "el 29 de febrero", None),
    (date(2026, 12, 30), "el 2 de enero", date(2027, 1, 2)), (date(2026, 12, 31), "el 31", date(2026, 12, 31))])
def test_el_recepcionista_y_el_ano_que_viene(hoy, texto, dia):
    c = lengua.cuando(lengua.plano(texto), hoy)
    assert (c.dia, c.no_existe) == (dia, dia is None)


def test_la_gestoria_sabe_lo_facturado_en_enero_por_trabajos_de_diciembre(con_gestion):
    """El envío del cuarto trimestre no decía que faltaba esa factura; en el siguiente va con su día de trabajo."""
    c = db.abrir(":memory:")
    demo.crear_demo(c, "gestion", hoy=date(2027, 1, 8))
    pr.guardar_datos(c, "Ejemplo Instalaciones", "00000000T", "Calle Inventada 1, Ciudad Demo", "600000100")
    c.execute("UPDATE cliente SET fiscal_nombre = 'Taller Inventado SL', fiscal_nif = 'B00000000',"
              " fiscal_direccion = 'Calle Ficticia 2' WHERE id = 1")
    diciembre, ahora, hechas = datetime(2026, 12, 20, 9, 0), datetime(2027, 1, 8, 18, 0), {}
    for titulo in ("Cuadro nuevo", "Reparar un enchufe"):
        pid = pr.crear(c, 1, {"titulo": titulo, "contrato": "local"}, 1, diciembre)
        pr.anadir_linea(c, pid, {"descripcion": titulo, "cantidad_mil": 1000, "precio_cent": 10000}, diciembre)
        vid = pr.presentar(c, pid, 1, diciembre)
        pf.aceptar(c, vid, 1, "Ana Inventada", medio="papel", fecha_papel="2026-12-20", momento=diciembre)
        fid = gestion_factura.facturar(c, vid, 1, "2026-12-30", momento=ahora)
        hechas[fid] = c.execute("SELECT codigo FROM factura WHERE id = ?", (fid,)).fetchone()[0]

    def falta(desde, hasta):
        z = zipfile.ZipFile(io.BytesIO(gestion_cuentas.para_la_gestoria(c, None, desde, hasta)))
        return z.read("FALTA.txt").decode("utf-8") if "FALTA.txt" in z.namelist() else ""

    cuarto = falta("2026-10-01", "2026-12-31")
    for codigo in hechas.values():
        assert f"{codigo}, del 08/01/2027 (trabajo o cobro del 30/12/2026)" in cuarto
        assert codigo not in falta("2027-01-01", "2027-03-31")
    uno, otro = hechas.items()
    gestion_factura.rectificar(c, uno[0], "El NIF estaba mal", 1, momento=ahora)
    cuarto = falta("2026-10-01", "2026-12-31")  # la rectificada entera ya no hay que contarla
    assert uno[1] not in cuarto and otro[1] in cuarto
    c.close()


@pytest.mark.skipif(not shutil.which("node"), reason="sin Node no se puede ejecutar la pantalla")
def test_los_periodos_de_la_pantalla_en_enero():
    """El 4 de enero, Impuestos abría en un trimestre vacío y el anterior no estaba entre los botones."""
    t = (WEB / "app.js").read_text("utf-8")

    def funcion(nombre):
        desde = t.index(f"function {nombre}(")
        return t[desde:t.index("\n}", desde) + 2]

    codigo = "\n".join([
        "let hoyFijo; const hoyISO = () => hoyFijo;", funcion("rangoFacturas"), funcion("trimestreDe"),
        """const en = (hoy, clave) => { hoyFijo = hoy; return rangoFacturas(clave).join(" "); };
        console.log(JSON.stringify([
          ["2027-01-04", "2027-05-10", "2028-04-01", "2027-12-31"].map((d) => en(d, "trimestre_pasado")),
          en("2027-01-04", "anio_pasado"), en("2027-01-04", "mes_pasado"),
          ["2027-01-01", "2027-01-30", "2027-01-31", "2027-04-20", "2027-04-21", "2027-12-31"].map((d) => {
            const x = trimestreDe(d); return `${x.t}T${x.anio}`; }),
        ]))"""])
    r = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, timeout=60, check=True,
                       env={**os.environ, "TZ": "Europe/Madrid"})
    trimestres, anio, mes, abre = json.loads(r.stdout)
    assert trimestres == ["2026-10-01 2026-12-31", "2027-01-01 2027-03-31", "2028-01-01 2028-03-31",
                          "2027-07-01 2027-09-30"]
    assert (anio, mes) == ("2026-01-01 2026-12-31", "2026-12-01 2026-12-31")
    assert abre == ["4T2026", "4T2026", "1T2027", "1T2027", "2T2027", "4T2027"]
