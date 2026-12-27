"""Repaso del 26/12/2026: lo que se pega con caracteres que no se ven y las fechas con el año a medias.

Un teléfono copiado de los contactos o un correo de una web traen marcas invisibles, y «27» en el calendario del
navegador es el año 27. Todo inventado.
"""

import base64
import json
import re

import pytest
from centros import importar, limpio, perfiles
from centros.errores import DatoNoValido
from pydantic import TypeAdapter
from recorrido_rutas import AHORA, Recorrido, ejemplo
from test_hosteleria import bar, web  # noqa: F401 (el bar de prueba)

INVISIBLE = "\u200b"


@pytest.fixture(scope="module")
def centro():
    with pytest.MonkeyPatch.context() as m:
        m.setattr("centros.app._ahora", lambda: AHORA.isoformat(timespec="seconds"))
        r = Recorrido("alojamientos")
        yield r
        r.cierra()


def pide(centro, metodo, ruta, **mas):
    return centro.http.request(metodo, ruta, headers=centro.sesion("admin"), **mas)


@pytest.mark.parametrize(("entra", "sale"), [
    ("\u202a+34 611 22 33 44\u202c", "+34 611 22 33 44"),  # un teléfono copiado de los contactos
    (f"{INVISIBLE}ana@ejemplo.es\ufeff", "ana@ejemplo.es"),
    ("ES91\u00a02100\u202f0418", "ES91 2100 0418"),
    ("a\x00b\x07", "ab"),
    ("Pin\u0303o\u0301n", "Piñón"),  # la tilde aparte, como la escriben los Mac
    ("medio emoji \ud83d", "medio emoji "),
    ("Uno\x0bDos", "Uno Dos"),
    ("Línea\nOtra\tcon 👩\u200d🔧 y ñ", "Línea\nOtra\tcon 👩\u200d🔧 y ñ"),  # esto se queda como está
])
def test_lo_que_no_se_ve_se_quita(entra, sale):
    assert limpio.texto(entra) == sale


def test_un_correo_y_un_telefono_pegados_entran_limpios(centro):
    r = pide(centro, "POST", "/api/clientes", json={
        "nombre": f"Rosa{INVISIBLE}", "telefono": "\u202a+34 611 22 33 44\u202c",
        "email": f"{INVISIBLE}rosa@ejemplo.es"})
    assert r.status_code == 201, r.text
    f = centro.conn.execute("SELECT nombre, telefono, email FROM cliente WHERE id = ?", (r.json()["id"],)).fetchone()
    assert tuple(f) == ("Rosa", "+34 611 22 33 44", "rosa@ejemplo.es")
    # Y se encuentra pegando el mismo teléfono en el buscador.
    hallados = pide(centro, "GET", "/api/clientes", params={"texto": "\u202a+34 611 22 33 44\u202c"}).json()["clientes"]
    assert r.json()["id"] in [c["id"] for c in hallados]


def test_un_nombre_invisible_no_es_un_nombre(centro):
    assert pide(centro, "POST", "/api/clientes", json={"nombre": INVISIBLE * 3}).status_code == 422


def test_medio_emoji_o_un_caracter_de_control_no_rompen_el_programa(centro):
    for texto in (r"\ud83d", r"\u0000", r"a\u0000b"):
        r = centro.http.post("/api/gestion/festivos", headers=centro.sesion("admin"),
                             content=f'{{"desde": "2027-05-04", "motivo": "{texto}"}}')
        assert r.status_code < 500, (texto, r.text)


def test_el_mismo_ingrediente_no_entra_dos_veces_por_algo_que_no_se_ve(web):  # noqa: F811
    """Si no, los alérgenos se apuntaban en uno y el plato llevaba el otro."""
    http, cab, _ = web
    assert http.post("/api/carta/ingredientes", json={"nombre": "Piñones de prueba", "unidad": "g"},
                     headers=cab["admin"]).status_code < 300
    r = http.post("/api/carta/ingredientes", json={"nombre": f"Pin\u0303ones{INVISIBLE}\u00a0de prueba", "unidad": "g"},
                  headers=cab["admin"])
    assert r.status_code in (400, 409), r.text


def test_lo_importado_tambien_se_limpia():
    archivo = f"Nombre;Teléfono\nRosa{INVISIBLE} Pérez;\u202a611 22 33 44\u202c\n".encode()
    filas = importar.leer(base64.b64encode(archivo).decode(), "clientes.csv")["filas"]
    assert filas[1] == ["Rosa Pérez", "611 22 33 44"]


def test_el_alta_del_centro_tambien():
    p = perfiles.PersonaAlta(nombre=f"Laura{INVISIBLE}", rol="admin", pin="2580")
    assert p.nombre == "Laura"


@pytest.mark.parametrize("fecha", ["0019-05-04", "0202-05-04", "9999-12-31"])
def test_un_anio_a_medias_no_entra_en_el_parte_de_un_viajero(centro, fecha):
    """«04/05/19» en el calendario del navegador es el año 19: un niño salía como mayor de edad."""
    antes = centro.conn.execute("SELECT COUNT(*) FROM viajero").fetchone()[0]
    r = pide(centro, "POST", "/api/reservas/1/viajeros", json={"fecha_nacimiento": fecha})
    assert r.status_code == 400 and "cuatro cifras" in r.json()["detalle"], r.text
    assert centro.conn.execute("SELECT COUNT(*) FROM viajero").fetchone()[0] == antes


def test_una_fecha_con_hora_tambien_y_un_texto_no():
    class Prueba(limpio.Entrada):
        a: str

    with pytest.raises(DatoNoValido):
        Prueba(a="0027-01-13T10:00")
    assert Prueba(a="Referencia 0027-01-13").a == "Referencia 0027-01-13"
    assert Prueba(a="1800-01-01").a == "1800-01-01"


def test_una_cifra_rara_en_la_direccion_no_rompe_la_consulta_de_mesa(web):  # noqa: F811
    http, cab, _ = web
    assert http.get("/api/carta/consulta", params={"alergias": "²"}, headers=cab["admin"]).status_code == 400


def test_un_calendario_en_el_ultimo_anio_dice_que_no(centro):
    r = pide(centro, "GET", "/api/reservas", params={"desde": "9999-12-31"})
    assert r.status_code == 400, r.text


def test_un_hueco_desde_el_anio_uno_no_rompe(centro):
    from centros import agenda

    assert agenda.a_texto(agenda.a_fecha("0001-01-01T09:00")) == "0001-01-01T09:00"


@pytest.mark.parametrize("letras", ["utf-8", "utf-8-sig", "utf-16", "cp1252", "mac_roman"])
def test_un_archivo_se_lee_con_las_letras_de_quien_lo_guardo(letras):
    """«Texto Unicode» de Excel llegaba en una sola columna, y el CSV de Excel en un Mac, con «Mar’a Pe–a»."""
    archivo = "Nombre\tTeléfono\nMaría Peña\t611223344\nÓscar Núñez\t622334455\n".encode(letras)
    assert importar.leer(base64.b64encode(archivo).decode(), "clientes.txt")["filas"] == [
        ["Nombre", "Teléfono"], ["María Peña", "611223344"], ["Óscar Núñez", "622334455"]]


def test_un_apostrofo_o_un_guion_de_windows_no_es_un_mac():
    archivo = "Nombre;Nota\nO’Donnell;Lunes – martes\n".encode("cp1252")
    assert importar.leer(base64.b64encode(archivo).decode(), "c.csv")["filas"][1] == ["O’Donnell", "Lunes – martes"]


def _textos(esquema: dict):
    """Los campos de texto de un modelo, sin entrar en listas."""
    for nombre, campo in esquema.get("properties", {}).items():
        if any(x.get("type") == "string" for x in [campo, *campo.get("anyOf", [])]):
            yield nombre


@pytest.mark.parametrize("sector", ["taller", "reformas", "fit"])
def test_ninguna_ruta_se_rompe_con_lo_que_no_se_puede_escribir(sector, monkeypatch):
    """Cada campo de texto de cada ruta, con medio emoji, un carácter nulo y una fecha del año 19. Las rutas salen de la
    aplicación: una nueva que no use `limpio.Entrada` falla aquí."""
    monkeypatch.setattr("centros.app._ahora", lambda: AHORA.isoformat(timespec="seconds"))
    c, rotas = Recorrido(sector), []
    try:
        for clave, ruta in c.rutas().items():
            if ruta.body_field is None or "copias" in clave:
                continue
            metodo, camino = clave.split(" ")
            camino = re.sub(r"{[^}]+}", "1", camino)
            esquema = TypeAdapter(ruta.body_field.field_info.annotation).json_schema()
            defs = esquema.get("$defs", {})
            for campo in _textos(esquema):
                for malo in ("\ud83d", "a\x00b", "0019-05-04"):
                    cuerpo = json.dumps({**ejemplo(esquema, defs), campo: malo})
                    r = c.http.request(metodo, camino, content=cuerpo, headers=c.sesion("admin"))
                    if r.status_code >= 500:
                        rotas.append(f"{clave} · {campo} = {malo!a}: {r.text[:80]}")
                    if r.status_code < 400:
                        c.conn.rollback()
                        c.conn.deserialize(c._copia)
    finally:
        c.cierra()
    assert not rotas, "\n".join(rotas)
