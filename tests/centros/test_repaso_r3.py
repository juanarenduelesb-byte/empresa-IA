"""Repaso de N2 y N3 (27/12/2026), por una tanda que no los hizo: otros archivos sucios y otra forma de equivocarse al
recuperar una copia. Todo inventado."""

import base64
from pathlib import Path

import pytest
from centros import cifrado, copias, db, importar
from centros.app import ClienteCambio, crear_app
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient
from test_centros_importar import xlsx
from test_primer_dia_n2 import negocio, trae

TITULOS = "Nombre;Apellidos;Teléfono;Email;Fecha nacimiento;Alergias;Observaciones\n"


def test_una_fila_mala_no_para_la_importacion_entera():
    """La vista previa la daba por buena y, al importar, no entraba nadie: ni se decía qué fila era."""
    conn, perfil = negocio("peluqueria")
    _, filas, r = trae(conn, perfil, TITULOS + "Ana;Uno;611000001;ana@ejemplo.invalid;;;\n"
                                               "Eva;Dos;611000002;maría@ejemplo.invalid;;;\n"
                                               "Luz;Tres;611000003;;01/05/1899;;\n")
    assert (r["creadas"], r["errores"]) == (1, 2)
    assert "maría@" in filas["Eva"]["motivo"] and "1900" in filas["Luz"]["motivo"]


def test_si_aun_asi_falla_al_guardar_se_dice_la_fila(monkeypatch):
    conn, perfil = negocio("peluqueria")

    def falla(*a, **k):
        raise DatoNoValido("No vale.")

    monkeypatch.setattr(importar, "crear_cliente", falla)
    with pytest.raises(DatoNoValido, match="No se ha importado nada. Fila 2: No vale"):
        trae(conn, perfil, "Nombre;Teléfono\nAna;611000001\n")


def test_lo_que_se_escribe_para_no_dejar_la_casilla_vacia():
    conn, perfil = negocio("peluqueria")
    _, _, r = trae(conn, perfil, TITULOS + "Ana;Uno;-;no tiene;00/00/0000;No;\nEva;Dos;000000000;N/A;01/01/1900;-;\n"
                                           "Luz;Tres;000000000;sin correo;;ninguna;\n")
    assert (r["creadas"], r["errores"], r["repetidas"]) == (3, 0, 0), "un teléfono de relleno no es el mismo cliente"
    for f in conn.execute("SELECT * FROM cliente"):
        assert (f["telefono"], f["email"], f["fecha_nacimiento"], f["avisos"]) == (None, None, None, None)


def test_la_alergia_no_se_pierde_si_ya_habia_otro_aviso_y_no_se_inventa():
    conn, perfil = negocio("peluqueria")
    largo = "alergia al amoniaco. " + "Le gusta venir pronto. " * 30
    trae(conn, perfil, TITULOS + "Eva;Dos;611000002;;;llega tarde;alérgica al tinte\n"
                                 "Luz;Tres;611000003;;;;Sin alergias conocidas. Prefiere tardes\n"
                                 "Sol;Cuatro;611000004;;;;Sin alergias, salvo al níquel\n"
                                 f"Mar;Cinco;611000005;;;;{largo}\n")
    c = {f["nombre"]: dict(f) for f in conn.execute("SELECT * FROM cliente")}
    assert c["Eva"]["avisos"] == "alérgica al tinte · llega tarde"
    assert c["Luz"]["avisos"] is None, "una alarma falsa enseña a no mirar las de verdad"
    assert "níquel" in c["Sol"]["avisos"]
    assert c["Mar"]["avisos"].startswith("alergia al amoniaco") and c["Mar"]["notas"] == largo.strip()
    for f in c.values():  # lo importado se puede volver a guardar desde su ficha
        ClienteCambio(avisos=f["avisos"], notas=f["notas"], telefono=f["telefono"])


@pytest.mark.parametrize(("escrito", "telefono", "en_notas"), [
    ("915554433 611000006", "611000006", "915554433"),
    ("611000007 (madre) 622000008 (Ana)", "611000007", "622000008 (Ana)"),
    ("611000009.0", "611000009", ""),
    ("0034 611 000 002, preguntar por la madre", "0034 611 000 002", "preguntar por la madre"),
])
def test_telefonos_como_se_escriben(escrito, telefono, en_notas):
    conn, perfil = negocio("peluqueria")
    trae(conn, perfil, f"Nombre;Teléfono\nAna Uno;{escrito}\n")
    f = conn.execute("SELECT * FROM cliente").fetchone()
    assert f["telefono"] == telefono and en_notas in (f["notas"] or "")


def test_madre_e_hija_con_el_mismo_telefono_se_ven():
    conn, perfil = negocio("peluqueria")
    _, filas, _ = trae(conn, perfil, "Nombre;Teléfono\nAna Uno;611000001\nLola Uno;611000001\n")
    assert "«Ana Uno»" in filas["Lola Uno"]["motivo"] and "otra persona" in filas["Lola Uno"]["motivo"]


def test_nombres_con_maria_abreviada():
    conn, perfil = negocio("peluqueria")
    trae(conn, perfil, "Cliente;Móvil\nMª Carmen Gil Prado;611000001\nMª Gil;611000002\n")
    assert [(f["nombre"], f["apellidos"]) for f in conn.execute("SELECT * FROM cliente ORDER BY id")] == [
        ("Mª Carmen", "Gil Prado"), ("Mª", "Gil")]


def test_precios_y_duraciones_de_una_tarifa_escrita_a_mano():
    conn, perfil = negocio("peluqueria")
    _, _, r = trae(conn, perfil, "Servicio;Precio;Duración\nCorte;25.-;media hora\nBarba;12 euros;1 hora y media\n"
                                 "Corte;18;30\n")
    s = {f["nombre"]: (f["duracion_min"], f["precio_cent"]) for f in conn.execute("SELECT * FROM servicio")}
    assert s == {"Corte": (30, 2500), "Barba": (90, 1200)} and r["repetidas"] == 1


def test_la_carta_con_los_apartados_en_su_propia_linea():
    """Es como está escrita casi cualquier carta: había que poner el apartado a mano, plato por plato."""
    conn, perfil = negocio("hosteleria")
    _, filas, r = trae(conn, perfil, "NUESTRA CARTA;\nENTRANTES;\nCroquetas;9,50\nJamón;18\nPOSTRES;\nTarta;6\n")
    assert r["creadas"] == 3 and "«Entrantes»" in filas["ENTRANTES"]["motivo"]
    assert {f["nombre"]: f["categoria"] for f in conn.execute("SELECT * FROM plato")} == {
        "Croquetas": "Entrantes", "Jamón": "Entrantes", "Tarta": "Postres"}


def test_excel_con_la_primera_hoja_en_blanco():
    datos = xlsx([["Nombre", "Teléfono"], ["Ana Uno", "611000001"]], hoja="Clientas", otra_hoja="Vacía")
    import io
    import zipfile
    entra, sale = zipfile.ZipFile(io.BytesIO(datos)), io.BytesIO()
    with zipfile.ZipFile(sale, "w") as z:
        for n in entra.namelist():
            vacia = b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData/></worksheet>'
            z.writestr(n, vacia if n.endswith("sheet1.xml") else entra.read(n))
    a = importar.analizar(base64.b64encode(sale.getvalue()).decode(), "c.xlsx")
    assert (a["hoja"], a["hojas"], a["filas"]) == ("Clientas", ["Vacía", "Clientas"], 1)


# --- Recuperar una copia ---------------------------------------------------------------------------------------


@pytest.fixture
def nuevo(tmp_path):
    viejo = db.abrir(tmp_path / "viejo.sqlite", hilos=True)
    from centros import perfiles
    perfiles.iniciar_centro(viejo, "peluqueria", "Inventada",
                            [perfiles.PersonaAlta(nombre="Dueña", rol="admin", pin="7391")])
    clave, carpeta = cifrado.clave_de(viejo), tmp_path / "copias"
    copia = copias.hacer(viejo, carpeta, "manual", clave=clave)["nombre"]
    viejo.close()
    (tmp_path / "nuevo").mkdir()
    conn = db.abrir(tmp_path / "nuevo" / "centro.sqlite", hilos=True)
    with TestClient(crear_app(conn, carpeta_archivos=tmp_path / "nuevo" / "archivos")) as http:
        yield http, carpeta, copia, cifrado.texto_de(clave)


def test_senalar_la_copia_en_vez_de_su_carpeta(nuevo):
    http, carpeta, copia, _ = nuevo
    r = http.post("/api/arranque/copias", json={"carpeta": f"'{carpeta / copia}'"})
    assert r.status_code == 200 and r.json()["carpeta"] == str(carpeta)


@pytest.mark.parametrize("ruta", ["~nadie-se-llama-asi/x", "/" + "x" * 400])
def test_una_ruta_imposible_no_es_un_error_500(nuevo, ruta):
    assert nuevo[0].post("/api/arranque/copias", json={"carpeta": ruta}).status_code == 404


def test_el_mac_no_deja_mirar_en_la_carpeta(nuevo, monkeypatch):
    http, carpeta, _, _ = nuevo
    de_verdad = Path.iterdir

    def niega(self):
        if self == carpeta:
            raise PermissionError(1, "Operation not permitted")
        return de_verdad(self)

    monkeypatch.setattr(Path, "iterdir", niega)
    r = http.post("/api/arranque/copias", json={"carpeta": str(carpeta)})
    assert r.status_code == 403 and "Privacidad y seguridad" in r.json()["detalle"]


def test_un_pendrive_protegido_dice_que_hacer(nuevo, monkeypatch):
    http, carpeta, copia, clave = nuevo

    def protegida(_):
        raise DatoNoValido("No se puede escribir ahí.")

    monkeypatch.setattr(copias, "comprobar_carpeta", protegida)
    r = http.post("/api/arranque/restaurar", json={"carpeta": str(carpeta), "nombre": copia, "clave": clave})
    assert r.status_code == 400 and "copia antes esa carpeta" in r.json()["detalle"]
    assert http.get("/api/estado").json()["iniciado"] is False


def test_el_pie_no_dice_que_los_datos_de_un_negocio_de_verdad_son_inventados():
    from centros import demo, facturas_demo, presupuestos_demo
    web = Path(db.__file__).parent / "web"
    assert "Programa en pruebas: no apto para clientes." in (web / "app.js").read_text(encoding="utf-8")
    assert "inventados" not in (web / "socios.html").read_text(encoding="utf-8")
    for nombre in (*demo.NOMBRES_DEMO.values(), facturas_demo.NOMBRE, presupuestos_demo.NOMBRE):
        assert "inventad" in nombre, "la demo se reconoce por su nombre"
