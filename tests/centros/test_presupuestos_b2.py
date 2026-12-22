"""B2 (22/12/2026): logo, PDF sin librería nueva y aceptación con firma (PR2, PR9 y PR10 de Empresas y autónomos).

Se comprueba que se acepta dentro de la validez, con las líneas opcionales que elige el cliente, con firma o en papel;
la petición expresa de empezar antes (RDLeg 1/2007, art. 99.3) y el último día para desistir (arts. 102.1 y 104.a); que
lo firmado no cambia; que el PDF se abre con otro programa (`pdftotext`, si está) y dice lo mismo que el documento; y
que el escritor de PDF aguanta textos largos, símbolos raros e imágenes dañadas. Todo inventado.
"""

import base64
import shutil
import sqlite3
import struct
import subprocess
import zlib
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import db, demo, pdf_sencillo
from centros import presupuestos as pr
from centros import presupuestos_firma as pf
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"
HOY = date.fromisoformat(DIA)
AHORA = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = base64.b64encode(demo.firma_demo(1)).decode("ascii")
# Un JPEG gris de 8 × 8 hecho a mano (JFIF, una tabla de cuantificación y un solo bloque): basta para el PDF.
JPEG = base64.b64encode(
    b"\xff\xd8\xff\xdb\x00\x43\x00" + b"\x10" * 64 + b"\xff\xc0\x00\x0b\x08\x00\x08\x00\x08\x01\x01\x11\x00"
    + b"\xff\xc4\x00\x14\x00\x01" + b"\x00" * 15 + b"\x00" + b"\xff\xc4\x00\x14\x10\x01" + b"\x00" * 15 + b"\x00"
    + b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00\x3f\xff\xd9").decode("ascii")


@pytest.fixture
def conn():
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, "autonomo", hoy=HOY)
    pr.guardar_datos(c, "Ejemplo Instalaciones", "00000000T", "Calle Inventada 1, Ciudad Demo", "600000100")
    yield c
    c.close()


def _presentado(c, contrato="empresa", **datos):
    pid = pr.crear(c, 1, {"titulo": "Cuadro eléctrico", "contrato": contrato, **datos}, 1, AHORA)
    pr.anadir_linea(c, pid, {"descripcion": "Cuadro", "cantidad_mil": 1000, "precio_cent": 40000}, AHORA)
    pr.anadir_linea(c, pid, {"descripcion": "Plano del cuadro", "cantidad_mil": 1000, "precio_cent": 6000,
                             "opcional": True}, AHORA)
    return pid, pr.presentar(c, pid, 1, AHORA)


def _pdf_a_texto(datos, tmp_path):
    if not shutil.which("pdftotext"):
        pytest.skip("sin pdftotext en este ordenador")
    ruta = tmp_path / "p.pdf"
    ruta.write_bytes(datos)
    r = subprocess.run(["pdftotext", "-layout", str(ruta), "-"], capture_output=True, check=True)
    assert not r.stderr, r.stderr
    return r.stdout.decode("utf-8")


# --- Aceptar ---

def test_acepta_con_firma_y_elige_las_opcionales(conn):
    pid, vid = _presentado(conn)
    pf.aceptar(conn, vid, 1, "Ana Inventada", firma_base64=FIRMA, opcionales=[2], momento=AHORA)
    v = pr.version(conn, vid)
    assert v["estado"] == "aceptado" and v["total_cent"] == 48400 and v["aceptado_total_cent"] == 55660
    assert "Con estas líneas opcionales:\n- Plano del cuadro: 60,00 € sin IVA" in v["aceptacion_documento"]
    assert v["documento_sha256"] in v["aceptacion_documento"] and "desistir" not in v["aceptacion_documento"]
    assert pf.verificar(conn, vid) and pr.ver(conn, pid, HOY)["editable"] is False
    with pytest.raises(DatoNoValido, match="ya no se cambia"):
        pr.cambiar(conn, pid, {"descuento_bp": 100})
    with pytest.raises(DatoNoValido, match="aceptado"):
        pf.aceptar(conn, vid, 1, "Ana Inventada", firma_base64=FIRMA, momento=AHORA)
    assert pr.lista(conn, HOY)[0]["total_cent"] == 55660


def test_sin_opcionales_dice_cuales_no(conn):
    _, vid = _presentado(conn)
    pf.aceptar(conn, vid, 1, "Ana Inventada", firma_base64=FIRMA, momento=AHORA)
    v = pr.version(conn, vid)
    assert v["aceptado_total_cent"] == v["total_cent"]
    assert "Sin estas líneas opcionales:\n- Plano del cuadro" in v["aceptacion_documento"]


@pytest.mark.parametrize("cambio, dice", [
    ({"firma_base64": None}, "firma"), ({"firmante_nombre": " "}, "nombre de quien acepta"),
    ({"opcionales": [1]}, "opcionales de este presupuesto"), ({"opcionales": [9]}, "opcionales de este presupuesto"),
    ({"medio": "telepatía"}, "firma en la pantalla o en papel"), ({"medio": "papel"}, "qué día"),
    ({"medio": "papel", "fecha_papel": "2027-01-12"}, "entre el día en que se presentó y hoy"),
    ({"medio": "papel", "fecha_papel": "2027-01-10"}, "entre el día en que se presentó y hoy"),
    ({"momento": AHORA + timedelta(days=31)}, "valía hasta"),
])
def test_lo_que_no_se_puede_aceptar(conn, cambio, dice):
    pid, vid = _presentado(conn)
    datos = {"firmante_nombre": "Ana Inventada", "firma_base64": FIRMA, "momento": AHORA, **cambio}
    with pytest.raises(DatoNoValido, match=dice):
        pf.aceptar(conn, vid, 1, **datos)
    assert pr.ver(conn, pid, HOY)["estado"] == "presentado"


def test_en_papel_con_su_fecha_aunque_se_apunte_ya_caducado(conn):
    pid, vid = _presentado(conn, validez_dias=5)
    luego = AHORA + timedelta(days=9)
    pf.aceptar(conn, vid, 1, "Ana Inventada", medio="papel", fecha_papel="2027-01-14", momento=luego)
    v = pr.version(conn, vid)
    assert v["decidido_en"][:10] == "2027-01-14" and v["firma_png"] is None and pf.verificar(conn, vid)
    assert "Aceptado en papel por Ana Inventada el 14/01/2027" in v["aceptacion_documento"]


def test_solo_se_acepta_la_ultima_version(conn):
    pid, v1 = _presentado(conn)
    pr.cambiar(conn, pid, {"descuento_bp": 1000})
    v2 = pr.presentar(conn, pid, 1, AHORA)
    with pytest.raises(DatoNoValido, match="sustituido"):
        pf.aceptar(conn, v1, 1, "Ana Inventada", firma_base64=FIRMA, momento=AHORA)
    pf.aceptar(conn, v2, 1, "Ana Inventada", firma_base64=FIRMA, momento=AHORA)


def test_al_aceptar_el_borrador_vuelve_a_lo_firmado(conn):
    pid, vid = _presentado(conn)
    ln = pr.ver(conn, pid, HOY)["lineas"][0]["id"]
    pr.cambiar_linea(conn, ln, {"precio_cent": 1})
    pr.cambiar(conn, pid, {"titulo": "Otra cosa"})
    pf.aceptar(conn, vid, 1, "Ana Inventada", firma_base64=FIRMA, momento=AHORA)
    v = pr.ver(conn, pid, HOY)
    assert v["titulo"] == "Cuadro eléctrico" and v["lineas"][0]["precio_cent"] == 40000
    assert v["totales"]["total_cent"] == 48400


# --- Desistimiento (RDLeg 1/2007, arts. 99.3, 102.1 y 104.a) ---

@pytest.mark.parametrize("contrato, dias", [("fuera", 14), ("distancia", 14), ("visita", 30)])
def test_hay_que_preguntar_si_quiere_que_empiece_antes(conn, contrato, dias):
    _, vid = _presentado(conn, contrato=contrato)
    with pytest.raises(DatoNoValido, match="art. 99.3"):
        pf.aceptar(conn, vid, 1, "Ana Inventada", firma_base64=FIRMA, momento=AHORA)
    pf.aceptar(conn, vid, 1, "Ana Inventada", firma_base64=FIRMA, empezar_antes=True, momento=AHORA)
    doc = pf.documento(conn, vid, HOY)
    assert doc["desistir_hasta"] == (HOY + timedelta(days=dias)).isoformat()
    assert "Pido expresamente" in doc["aceptacion"] and "habré perdido mi derecho" in doc["aceptacion"]


def test_si_no_pide_empezar_antes_el_documento_lo_dice(conn):
    _, vid = _presentado(conn, contrato="fuera")
    pf.aceptar(conn, vid, 1, "Ana Inventada", firma_base64=FIRMA, empezar_antes=False, momento=AHORA)
    assert "No pide que se empiece antes de que acabe el plazo para desistir (25/01/2027)" in \
        pr.version(conn, vid)["aceptacion_documento"]


def test_lo_aceptado_no_cambia_y_se_nota_si_se_toca(conn):
    _, vid = _presentado(conn)
    pf.aceptar(conn, vid, 1, "Ana Inventada", firma_base64=FIRMA, momento=AHORA)
    for sql in ("UPDATE pres_version SET firmante_nombre = 'Otra'", "UPDATE pres_version SET estado = 'presentado'",
                "UPDATE pres_version_linea SET elegida = 1"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql)
    conn.execute("DROP TRIGGER pres_version_fija")
    conn.execute("UPDATE pres_version SET firmante_nombre = 'Otra Persona'")
    assert not pf.verificar(conn, vid)
    with pytest.raises(DatoNoValido, match="no se hace el PDF"):
        pf.hacer_pdf(conn, vid)


# --- PDF y logo ---

def test_el_pdf_dice_lo_mismo_que_el_documento(conn, tmp_path):
    pf.guardar_logo(conn, JPEG)
    _, vid = _presentado(conn, contrato="fuera", retencion_bp=1500, descuento_bp=1000,
                         condiciones="La mitad al empezar")
    nombre, datos = pf.hacer_pdf(conn, vid)
    assert nombre == "presupuesto-P-2027-0001.pdf" and datos.startswith(b"%PDF-1.4") and b"/DCTDecode" in datos
    texto = " ".join(_pdf_a_texto(datos, tmp_path).split())
    for trozo in ("P-2027-0001", "Ejemplo Instalaciones", "NIF 00000000T", "Válido hasta el 10/02/2027",
                  "Total con impuestos 435,60 €", "Descuento del 10 % -40,00 €", "La mitad al empezar",
                  "Opcional: no está en el total", "No es una factura", "Página 1 de 2",
                  "MODELO DE FORMULARIO DE DESISTIMIENTO", "firma del cliente"):
        assert trozo in texto, trozo


def test_el_pdf_aceptado_lleva_la_firma_y_quien(conn, tmp_path):
    _, vid = _presentado(conn)
    pf.aceptar(conn, vid, 1, "Ana Inventada", firma_base64=FIRMA, opcionales=[2], momento=AHORA)
    _, datos = pf.hacer_pdf(conn, vid)
    assert datos.count(b"/Subtype /Image") == 1
    texto = _pdf_a_texto(datos, tmp_path)
    assert "Total aceptado, con impuestos: 556,60 €" in texto and "Firma: Ana Inventada, el 11/01/2027" in texto


def test_un_presupuesto_muy_largo_pasa_de_pagina_y_no_pierde_lineas(conn, tmp_path):
    pid = pr.crear(conn, 1, {"titulo": "Muy largo", "contrato": "empresa",
                             "condiciones": "\n".join(f"Condición {i}" for i in range(60))}, 1, AHORA)
    for i in range(80):
        pr.anadir_linea(conn, pid, {"descripcion": f"Línea número {i} " + "con mucho texto que explicar " * 5,
                                    "cantidad_mil": 1500, "precio_cent": 1000 + i}, AHORA)
    _, datos = pf.hacer_pdf(conn, pr.presentar(conn, pid, 1, AHORA))
    texto = _pdf_a_texto(datos, tmp_path)
    assert all(f"Línea número {i} " in texto for i in range(80)) and "Condición 59" in texto
    assert texto.count("Precio sin IVA") >= 4  # los títulos de la tabla se repiten en cada página


@pytest.mark.parametrize("malo", ["", "no es base64", base64.b64encode(b"\x89PNG" + b"0" * 200).decode(),
                                  base64.b64encode(b"\xff\xd8" + b"\xff" * 300).decode(),
                                  base64.b64encode(b"\xff\xd8\xff\xc0" + b"\x00" * 200).decode(),
                                  base64.b64encode(b"\xff\xd8" + b"a" * 700_000).decode()])
def test_el_logo_tiene_que_ser_un_jpeg_razonable(conn, malo):
    with pytest.raises(DatoNoValido):
        pf.guardar_logo(conn, malo)
    assert pf.logo(conn) is None


def test_poner_y_quitar_el_logo(conn):
    pf.guardar_logo(conn, "data:image/jpeg;base64," + JPEG)
    assert pf.logo(conn) == "data:image/jpeg;base64," + JPEG
    pf.guardar_logo(conn, None)
    assert pf.logo(conn) is None


def test_letras_que_no_estan_en_la_fuente():
    assert pdf_sencillo.winansi("Ñandú 5 € ² «x» −3") == "Ñandú 5 € ² «x» -3".encode("cp1252")
    assert pdf_sencillo.winansi("Kőszeg 漢\n") == b"Koszeg ?"
    assert pdf_sencillo.partir("", 9, 100) == [""]
    largas = pdf_sencillo.partir("a" * 400 + " fin", 9, 100)
    assert "".join(largas) == "a" * 400 + " fin" and all(pdf_sencillo.ancho(x, 9) <= 100 for x in largas)
    p = pdf_sencillo.Pdf("(título) con \\ barras")
    p.pagina()
    p.texto(50, 50, "paréntesis ( sin cerrar \\ y barra")
    assert p.bytes().endswith(b"%%EOF\n")


def _png(tipo, canales, filtro, pixel, w=3, h=3):
    """PNG de w × h con todas las filas en el filtro dado, codificado aquí a mano (para no probarlo consigo mismo)."""
    filas, previa = b"", bytes(w * canales)
    for _ in range(h):
        fila = bytes(pixel) * w
        izq = bytes(canales) + fila[:-canales]
        diag = bytes(canales) + previa[:-canales]

        resta = []
        for a, b, c in zip(izq, previa, diag, strict=True):
            p = a + b - c
            paeth = a if abs(p - a) <= min(abs(p - b), abs(p - c)) else b if abs(p - b) <= abs(p - c) else c
            resta.append((0, a, b, (a + b) // 2, paeth)[filtro])
        filas += bytes([filtro]) + bytes((v - r) & 255 for v, r in zip(fila, resta, strict=True))
        previa = fila

    def trozo(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, tipo, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(filas)) + trozo(b"IEND", b""))


@pytest.mark.parametrize("filtro", range(5))
@pytest.mark.parametrize("tipo, canales, pixel, sale", [(2, 3, (10, 200, 30), (10, 200, 30)), (0, 1, (77,), (77,) * 3),
                                                        (6, 4, (0, 0, 0, 0), (255,) * 3),
                                                        (6, 4, (9, 8, 7, 255), (9, 8, 7)),
                                                        (4, 2, (0, 255), (0, 0, 0))])
def test_lee_los_png_de_la_firma_con_todos_sus_filtros(filtro, tipo, canales, pixel, sale):
    w, h, rgb = pdf_sencillo.png_a_rgb(_png(tipo, canales, filtro, pixel))
    assert (w, h) == (3, 3) and rgb == bytes(sale) * 9


def test_png_que_no_vale():
    bueno = _png(2, 3, 0, (1, 2, 3))
    for malo in (b"x", bueno[:40], bueno[:45] + b"zz" + bueno[47:], _png(2, 3, 0, (1, 2, 3)).replace(
            struct.pack(">II", 3, 3), struct.pack(">II", 60000, 60000), 1)):
        with pytest.raises(ValueError):
            pdf_sencillo.png_a_rgb(malo)


# --- API ---

def test_api_firma_pdf_y_logo_con_sus_permisos(conn, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T09:00")
    http = TestClient(app_mod.crear_app(conn))
    cab = {}
    for rol in ("admin", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    _, vid = _presentado(conn, contrato="fuera")
    base = f"/api/presupuestos/versiones/{vid}"
    cuerpo = {"firmante_nombre": "Ana Inventada", "firma_png_base64": FIRMA, "opcionales": [2], "empezar_antes": True}
    assert http.post(base + "/aceptar", headers=cab["profesional"], json=cuerpo).status_code == 403
    assert http.get(base + "/pdf", headers=cab["profesional"]).status_code == 403
    assert http.get(base + "/pdf").status_code == 401
    assert http.put("/api/mis-datos/logo", headers=cab["admin"], json={"jpeg_base64": JPEG}).status_code == 200
    r = http.post(base + "/aceptar", headers=cab["admin"], json=cuerpo)
    assert r.status_code == 200 and r.json()["estado"] == "aceptado" and r.json()["firma"] and r.json()["logo"]
    pdf = http.get(base + "/pdf", headers=cab["admin"])
    assert pdf.headers["content-type"] == "application/pdf" and pdf.content[:5] == b"%PDF-"
    assert 'filename="presupuesto-P-2027-0001.pdf"' in pdf.headers["content-disposition"]


def test_la_demo_trae_logo_y_aceptados_con_firma_y_en_papel():
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "autonomo", ahora=AHORA)
    medios = {f[0] for f in c.execute("SELECT aceptado_medio FROM pres_version WHERE estado = 'aceptado'")}
    assert medios == {"firma", "papel"} and pf.logo(c)
    assert all(pr.recuento(c, HOY).values())
    for (vid,) in c.execute("SELECT id FROM pres_version").fetchall():
        assert pf.verificar(c, vid) and pf.hacer_pdf(c, vid)[1].startswith(b"%PDF-")
