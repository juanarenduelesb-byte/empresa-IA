"""Importar y exportar (C1, N22): CSV y Excel de otro programa con asistente de columnas, vista previa, errores
por fila y deshacer; exportación completa del centro en CSV y JSON. Todo inventado."""

import base64
import io
import json
import sqlite3
import zipfile
from datetime import date

import pytest
from centros import agenda, db, demo, exportar, importar, perfiles
from centros import app as app_mod
from centros.errores import DatoNoValido
from conftest import LUNES
from fastapi.testclient import TestClient

PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}

# Lo que sacaría «otro programa»: títulos a su manera, punto y coma y Windows-1252 (Excel en Windows).
CSV_OTRO = (
    "Nombre;Apellidos;Teléfono móvil;E-mail;F. Nacimiento;Publicidad;Observaciones;Alergia o reacción a tintes\r\n"
    "Lucía;Prados Inventada;612 345 001;lucia@ejemplo.invalid;03/05/1988;Sí;Prefiere tardes;\r\n"
    "Marcos;Ruedo Ficticio;+34 612 345 002;;15/11/79;no;;Leve con PPD\r\n"
    "Lucía;Prados Repetida;612345001;;;;;\r\n"
    ";Sin Nombre;612 345 003;;;;;\r\n"
    "Nerea;Fecha Mala;612 345 004;;31/02/1990;;;\r\n"
    "Olga;Correo Malo;612 345 005;olga@;;;;\r\n"
    "Pablo;Sin Teléfono;;;;si;;\r\n"
).encode("cp1252")


def b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode()


def xlsx(filas, hoja="Hoja1", otra_hoja=None, fechas=()):
    """Un .xlsx mínimo hecho a mano (sin librerías): texto en línea y, en las columnas `fechas`, número de serie
    de Excel con formato de fecha (estilo 1 → numFmtId 14), como lo guarda Excel de verdad."""
    def hoja_xml(fs):
        out = []
        for r, fila in enumerate(fs, start=1):
            celdas = []
            for c, v in enumerate(fila):
                ref = f"{chr(65 + c)}{r}"
                if isinstance(v, date):
                    celdas.append(f'<c r="{ref}" s="1"><v>{(v - date(1899, 12, 30)).days}</v></c>')
                elif isinstance(v, int | float):
                    celdas.append(f'<c r="{ref}"><v>{v}</v></c>')
                elif v:
                    celdas.append(f'<c r="{ref}" t="inlineStr"><is><t>{v}</t></is></c>')
            out.append(f'<row r="{r}">{"".join(celdas)}</row>')
        return ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
                + "".join(out) + "</sheetData></worksheet>")
    hojas = [(otra_hoja, [["Nada", "que", "ver"]])] if otra_hoja else []
    hojas.append((hoja, filas))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/workbook.xml", '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
                   ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                   + "".join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in enumerate(hojas, 1))
                   + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>'
                             for i in range(1, len(hojas) + 1)) + "</Relationships>")
        z.writestr("xl/styles.xml", '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   '<cellXfs><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs></styleSheet>')
        for i, (_, fs) in enumerate(hojas, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", hoja_xml(fs))
    return buf.getvalue()


@pytest.fixture
def centro(tmp_path):
    c = db.abrir(tmp_path / "centro.sqlite", hilos=True)
    demo.crear_demo(c, "peluqueria", hoy=date.fromisoformat(LUNES))
    yield c
    c.close()


def admin(conn):
    return conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]


def perfil_de(conn):
    return perfiles.cargar(conn.execute("SELECT sector FROM centro").fetchone()["sector"])


# --- Convertir celdas -----------------------------------------------------------------------------------------


@pytest.mark.parametrize(("texto", "cent"), [("25", 2500), ("25,5", 2550), ("25.50 €", 2550), ("1.234,50", 123450),
                                              ("1,234.50", 123450), ("€ 12", 1200), ("", None)])
def test_importes_como_los_escribe_cada_programa(texto, cent):
    assert importar.centimos(texto, "Precio") == cent


@pytest.mark.parametrize(("texto", "minutos"), [("45", 45), ("45 min", 45), ("1 h", 60), ("1h 30 min", 90),
                                                 ("1:30", 90), ("1,5 h", 90), ("2 horas", 120)])
def test_duraciones(texto, minutos):
    assert importar.minutos(texto) == minutos


@pytest.mark.parametrize("malo", ["mucho", "0", "3 min", "11 h"])
def test_duraciones_que_no_valen(malo):
    with pytest.raises(DatoNoValido):
        importar.minutos(malo)


def test_fechas_en_espanol_iso_y_serie_de_excel():
    assert importar.fecha("03/05/1988", "F") == "1988-05-03"
    assert importar.fecha("15/11/79", "F") == "1979-11-15"  # dos cifras: el siglo pasado si no, sería futuro
    assert importar.fecha("1988-05-03 00:00:00", "F") == "1988-05-03"
    assert importar.fecha("32266", "F") == "1988-05-03"
    with pytest.raises(DatoNoValido, match="no es una fecha"):
        importar.fecha("31/02/1990", "Fecha de nacimiento")


# --- Clientes desde el CSV de otro programa -------------------------------------------------------------------


def test_asistente_reconoce_las_columnas_y_el_tipo(centro):
    a = importar.analizar(b64(CSV_OTRO), "clientes-otro-programa.csv", perfil=perfil_de(centro))
    assert a["tipo_probable"] == "clientes" and a["filas"] == 7 and a["hojas"] == []
    assert a["titulos"][2] == "Teléfono móvil"  # Windows-1252 leído con sus tildes
    assert a["sugerencias"]["clientes"] == {
        "nombre": 0, "apellidos": 1, "telefono": 2, "email": 3, "fecha_nacimiento": 4, "acepta_comunicaciones": 5,
        "notas": 6, "ficha.alergia_tinte": 7}
    assert a["muestra"][0][0] == "Lucía"
    assert any(c["clave"] == "ficha.alergia_tinte" for c in a["campos"]["clientes"])


def test_vista_previa_dice_que_pasa_con_cada_fila_sin_guardar_nada(centro):
    antes = centro.execute("SELECT COUNT(*) FROM cliente").fetchone()[0]
    leido = importar.leer(b64(CSV_OTRO), "x.csv")
    col = importar.sugerir("clientes", leido["filas"][0])
    v = importar.vista(centro, "clientes", leido["filas"], col, perfil=perfil_de(centro))
    estados = {f["fila"]: (f["estado"], f.get("motivo", "")) for f in v["filas"]}
    assert estados[2][0] == estados[3][0] == estados[8][0] == "nueva"
    assert estados[4] == ("repetida", "Repetido en el archivo (fila 2).")
    assert estados[5] == ("error", "Falta el nombre.")
    assert estados[6][0] == "error" and "31/02/1990" in estados[6][1]
    assert estados[7][0] == "error" and "olga@" in estados[7][1]
    assert (v["nuevas"], v["repetidas"], v["errores"]) == (3, 1, 3)
    assert centro.execute("SELECT COUNT(*) FROM cliente").fetchone()[0] == antes


def test_importar_clientes_y_deshacer_lo_que_no_se_ha_usado(centro):
    a = admin(centro)
    perfil = perfil_de(centro)
    leido = importar.leer(b64(CSV_OTRO), "x.csv")
    col = importar.sugerir("clientes", leido["filas"][0])
    col["ficha.alergia_tinte"] = 7
    r = importar.importar(centro, "clientes", leido["filas"], col, "clientes-otro.csv", a, perfil=perfil)
    assert (r["creadas"], r["repetidas"], r["errores"]) == (3, 1, 3)
    marcos = centro.execute("SELECT * FROM cliente WHERE nombre = 'Marcos'").fetchone()
    assert marcos["fecha_nacimiento"] == "1979-11-15" and marcos["acepta_comunicaciones"] == 0
    assert json.loads(marcos["ficha"]) == {"alergia_tinte": "Leve con PPD"}
    lucia = centro.execute("SELECT * FROM cliente WHERE nombre = 'Lucía'").fetchone()
    assert lucia["acepta_comunicaciones"] == 1 and lucia["email"] == "lucia@ejemplo.invalid"

    # Importar otra vez el mismo archivo no duplica: todo sale como repetido.
    with pytest.raises(DatoNoValido, match="ninguna fila nueva"):
        importar.importar(centro, "clientes", leido["filas"], col, "clientes-otro.csv", a, perfil=perfil)

    # A Marcos ya se le ha dado cita: al deshacer, se queda (y se dice); los otros dos se quitan.
    serv = centro.execute("SELECT id, duracion_min FROM servicio LIMIT 1").fetchone()
    prof = centro.execute("SELECT id FROM persona WHERE rol = 'profesional' LIMIT 1").fetchone()["id"]
    sala = centro.execute("SELECT id FROM sala LIMIT 1").fetchone()["id"]
    agenda.crear_cita(centro, marcos["id"], prof, serv["id"], "2027-01-12T10:00", sala_id=sala)
    d = importar.deshacer(centro, r["id"], a)
    assert d["quitadas"] == 2 and d["se_quedan"] == ["Marcos Ruedo Ficticio"]
    assert centro.execute("SELECT COUNT(*) FROM cliente WHERE nombre IN ('Lucía', 'Pablo')").fetchone()[0] == 0
    h = importar.historial(centro)[0]
    assert h["deshecha_en"] and h["quitadas"] == 2 and h["se_quedan"] == 1
    with pytest.raises(DatoNoValido, match="ya se deshizo"):
        importar.deshacer(centro, r["id"], a)


def test_una_importacion_es_todo_o_nada(centro, monkeypatch):
    leido = importar.leer(b64(CSV_OTRO), "x.csv")
    col = importar.sugerir("clientes", leido["filas"][0])
    antes = centro.execute("SELECT COUNT(*) FROM cliente").fetchone()[0]
    original = importar.crear_cliente
    llamadas = []

    def falla_a_la_tercera(*a, **k):
        llamadas.append(1)
        if len(llamadas) == 3:
            raise sqlite3.OperationalError("disco lleno (simulado)")
        return original(*a, **k)

    monkeypatch.setattr(importar, "crear_cliente", falla_a_la_tercera)
    with pytest.raises(sqlite3.OperationalError):
        importar.importar(centro, "clientes", leido["filas"], col, "x.csv", admin(centro))
    assert centro.execute("SELECT COUNT(*) FROM cliente").fetchone()[0] == antes
    assert centro.execute("SELECT COUNT(*) FROM importacion").fetchone()[0] == 0


def test_formatos_que_no_se_leen_lo_dicen_claro():
    with pytest.raises(DatoNoValido, match="Excel antiguo"):
        importar.leer(b64(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 50), "clientes.xls")
    with pytest.raises(DatoNoValido, match="No se puede leer este Excel"):
        importar.leer(b64(b"PK\x03\x04roto"), "clientes.xlsx")
    with pytest.raises(DatoNoValido, match="no tiene datos"):
        importar.leer(b64(b";;;\r\n;;\r\n"), "vacio.csv")
    with pytest.raises(DatoNoValido, match="no ha llegado bien"):
        importar.leer("esto no es base64!", "x.csv")


# --- Servicios y productos desde Excel ------------------------------------------------------------------------


def test_servicios_y_productos_desde_excel_con_varias_hojas(centro):
    a = admin(centro)
    datos = xlsx([["Tratamiento", "Duración", "PVP"], ["Alisado de prueba", "1 h 30 min", "85,00 €"],
                  ["Corte niño inventado", 20, 12.5], ["CORTE DE PELO", 45, 30], ["Sin precio", 30, ""]],
                 hoja="Servicios", otra_hoja="Portada")
    a1 = importar.analizar(b64(datos), "tarifas.xlsx")
    assert a1["hojas"] == ["Portada", "Servicios"] and a1["hoja"] == "Portada"
    a2 = importar.analizar(b64(datos), "tarifas.xlsx", hoja="Servicios")
    assert a2["tipo_probable"] == "servicios"
    assert a2["sugerencias"]["servicios"] == {"nombre": 0, "duracion": 1, "precio": 2}
    filas = importar.leer(b64(datos), "tarifas.xlsx", "Servicios")["filas"]
    v = importar.vista(centro, "servicios", filas, a2["sugerencias"]["servicios"])
    # «Corte de pelo» ya está en el perfil de peluquería (da igual en mayúsculas).
    assert [(f["estado"], f.get("motivo")) for f in v["filas"]][2:] == [
        ("repetida", "Ya existe un servicio con ese nombre."), ("error", "Falta el precio.")]
    r = importar.importar(centro, "servicios", filas, a2["sugerencias"]["servicios"], "tarifas.xlsx", a,
                          hoja="Servicios")
    assert r["creadas"] == 2
    s = centro.execute("SELECT * FROM servicio WHERE nombre = 'Alisado de prueba'").fetchone()
    assert (s["duracion_min"], s["precio_cent"]) == (90, 8500)

    prods = xlsx([["Artículo", "Precio venta", "Existencias", "Stock mínimo"], ["Champú inventado", "9,90", 12, 3],
                  ["Mascarilla inventada", "14", "", ""]])
    col = importar.sugerir("productos", importar.leer(b64(prods), "p.xlsx")["filas"][0])
    assert col == {"nombre": 0, "precio": 1, "stock": 2, "stock_minimo": 3}
    rp = importar.importar(centro, "productos", importar.leer(b64(prods), "p.xlsx")["filas"], col, "p.xlsx", a)
    champu = centro.execute("SELECT * FROM producto WHERE nombre = 'Champú inventado'").fetchone()
    assert (champu["precio_cent"], champu["stock"], champu["stock_minimo"]) == (990, 12, 3)
    mov = centro.execute("SELECT * FROM movimiento_stock WHERE producto_id = ?", (champu["id"],)).fetchone()
    assert mov["motivo"] == "entrada" and mov["nota"] == "Importado de «p.xlsx»"
    # Deshacer: el que entró con stock no se puede borrar (su movimiento no se borra): queda a cero y desactivado.
    d = importar.deshacer(centro, rp["id"], a)
    assert d == {"quitadas": 2, "se_quedan": [], "desactivados": 1}
    champu = centro.execute("SELECT * FROM producto WHERE id = ?", (champu["id"],)).fetchone()
    assert champu["activo"] == 0 and champu["stock"] == 0 and "importación deshecha" in champu["nombre"]
    assert not centro.execute("SELECT 1 FROM producto WHERE nombre = 'Mascarilla inventada'").fetchone()
    # Y se puede volver a importar el archivo corregido: el nombre ha quedado libre.
    assert importar.importar(centro, "productos", importar.leer(b64(prods), "p.xlsx")["filas"], col, "p.xlsx",
                             a)["creadas"] == 2


def test_fechas_de_excel_con_formato_de_fecha(centro):
    datos = xlsx([["Nombre", "Apellidos", "Fecha de nacimiento"], ["Irene", "Serie Excel", date(1990, 3, 25)]])
    filas = importar.leer(b64(datos), "c.xlsx")["filas"]
    assert filas[1][2] == "1990-03-25"
    importar.importar(centro, "clientes", filas, {"nombre": 0, "apellidos": 1, "fecha_nacimiento": 2}, "c.xlsx",
                      admin(centro))
    assert centro.execute("SELECT fecha_nacimiento FROM cliente WHERE nombre = 'Irene'").fetchone()[0] == "1990-03-25"


# --- Bonos pendientes -----------------------------------------------------------------------------------------


def test_bonos_pendientes_por_nombre_o_telefono(centro):
    a = admin(centro)
    serv = centro.execute("SELECT nombre FROM servicio ORDER BY id LIMIT 1").fetchone()["nombre"]
    cli = centro.execute("SELECT * FROM cliente ORDER BY id LIMIT 1").fetchone()
    nombre = f"{cli['nombre']} {cli['apellidos']}"
    # Dos clientes con el mismo nombre: sin teléfono no se sabe cuál es.
    centro.execute("INSERT INTO cliente (nombre, apellidos, telefono, creado) VALUES ('Clon', 'Igual', '611000001',"
                   " '2027-01-01'), ('Clon', 'Igual', '611000002', '2027-01-01')")
    csv_bonos = (f"Cliente;Teléfono;Tratamiento;Sesiones;Pendientes;Importe;Fecha compra;Caducidad\n"
                 f"{nombre};;{serv};10;4;250;01/12/2026;\n"
                 f"Clon Igual;611 000 002;{serv};;3;;;\n"
                 f"Clon Igual;;{serv};5;2;;;\n"
                 f"Nadie Existe;;{serv};5;2;;;\n"
                 f"{nombre};;Servicio que no hay;5;2;;;\n"
                 f"{nombre};;{serv};5;6;;;\n"
                 f"{nombre};;{serv};5;0;;;\n"
                 f"{nombre};;{serv};5;2;;01/01/2020;31/12/2020\n").encode()
    filas = importar.leer(b64(csv_bonos), "bonos.csv")["filas"]
    col = importar.sugerir("bonos", filas[0])
    assert col == {"cliente": 0, "telefono": 1, "servicio": 2, "sesiones": 3, "restantes": 4, "precio": 5,
                   "vendido": 6, "caduca": 7}
    v = importar.vista(centro, "bonos", filas, col)
    motivos = [f.get("motivo", "nueva") for f in v["filas"]]
    assert motivos[:2] == ["nueva", "nueva"]
    assert "Hay 2 clientes" in motivos[2] and "añade la columna del teléfono" in motivos[2]
    assert "Importa antes los clientes" in motivos[3]
    assert "Gestión › Servicios" in motivos[4]
    assert "entre 0 y 5" in motivos[5]
    assert "no le quedan" in motivos[6]
    assert "Caducó el 31/12/2020" in motivos[7]
    r = importar.importar(centro, "bonos", filas, col, "bonos.csv", a)
    assert r["creadas"] == 2
    b = centro.execute("SELECT * FROM bono WHERE cliente_id = ?", (cli["id"],)).fetchone()
    assert (b["sesiones_total"], b["sesiones_usadas"], b["precio_cent"], b["vendido"]) == (10, 6, 25000, "2026-12-01")
    clon = centro.execute("SELECT b.* FROM bono b JOIN cliente c ON c.id = b.cliente_id"
                          " WHERE c.telefono = '611000002'").fetchone()
    assert (clon["sesiones_total"], clon["sesiones_usadas"]) == (3, 0)
    # Un bono pasado no es una venta: no hay ticket ni cuenta en la caja.
    assert centro.execute("SELECT COUNT(*) FROM linea_ticket WHERE tipo = 'bono'").fetchone()[0] == 0
    assert importar.deshacer(centro, r["id"], a)["quitadas"] == 2


def test_columnas_mal_elegidas(centro):
    filas = [["a", "b"], ["1", "2"]]
    with pytest.raises(DatoNoValido, match="Falta decir qué columna es: Nombre, Duración, Precio con IVA"):
        importar.vista(centro, "servicios", filas, {})
    with pytest.raises(DatoNoValido, match="dos campos"):
        importar.vista(centro, "clientes", filas, {"nombre": 0, "apellidos": 0})
    with pytest.raises(DatoNoValido, match="no es un campo"):
        importar.vista(centro, "clientes", filas, {"pin_hash": 0})


# --- Exportar ---------------------------------------------------------------------------------------------------


def test_exportar_todo_sin_pin_y_volver_a_importarlo_en_otro_centro(centro, tmp_path):
    a = admin(centro)
    perfil = perfil_de(centro)
    cli = centro.execute("SELECT id FROM cliente ORDER BY id LIMIT 1").fetchone()["id"]
    centro.execute("UPDATE cliente SET ficha = ?, telefono = '600 111 222', acepta_comunicaciones = 1 WHERE id = ?",
                   (json.dumps({"alergia_tinte": "=Sospecha"}), cli))
    serv = centro.execute("SELECT id FROM servicio ORDER BY id LIMIT 1").fetchone()["id"]
    centro.execute("INSERT INTO bono (cliente_id, servicio_id, sesiones_total, sesiones_usadas, precio_cent, vendido)"
                   " VALUES (?, ?, 5, 2, 9900, '2027-01-04')", (cli, serv))
    nombre, contenido = exportar.exportar(centro, a, ficha_etiquetas={c.clave: c.etiqueta for c in perfil.campos_ficha})
    assert nombre.startswith("centro-exportacion-") and nombre.endswith(".zip")
    z = zipfile.ZipFile(io.BytesIO(contenido))
    nombres = set(z.namelist())
    assert {"LEEME.txt", "centro.json", "clientes.csv", "servicios.csv", "productos.csv", "bonos.csv", "citas.csv",
            "ventas.csv", "tablas/cliente.csv", "tablas/persona.csv", "tablas/consentimiento.csv"} <= nombres
    assert "tablas/importacion_alta.csv" not in nombres
    todo = json.loads(z.read("centro.json"))
    assert todo["formato"] == "varios-centros/1"
    assert all("pin_hash" not in p for p in todo["tablas"]["persona"])
    assert b"pin_hash" not in z.read("tablas/persona.csv")
    assert len(todo["tablas"]["cliente"]) == centro.execute("SELECT COUNT(*) FROM cliente").fetchone()[0]
    clientes_csv = z.read("clientes.csv").decode("utf-8-sig")
    assert clientes_csv.splitlines()[0].startswith("Código;Nombre;Apellidos;Teléfono;Correo;Fecha de nacimiento")
    assert "'=Sospecha" in clientes_csv  # nada que la hoja de cálculo tome por una fórmula
    assert centro.execute("SELECT COUNT(*) FROM exportacion").fetchone()[0] == 1
    with pytest.raises(sqlite3.IntegrityError):
        centro.execute("DELETE FROM exportacion")

    # Otro centro vacío carga clientes, servicios y bonos de la exportación sin tocar las columnas.
    otro = db.abrir(tmp_path / "otro.sqlite")
    perfiles.iniciar_centro(otro, "peluqueria", "Otra peluquería inventada",
                            [perfiles.PersonaAlta(nombre="Dir Otra", rol="admin", pin="4821", tiene_agenda=False)],
                            con_ejemplos=False)
    a2 = admin(otro)
    for tipo, archivo in (("servicios", "servicios.csv"), ("clientes", "clientes.csv"), ("bonos", "bonos.csv")):
        datos = b64(z.read(archivo))
        an = importar.analizar(datos, archivo, perfil=perfil)
        assert an["tipo_probable"] == tipo
        filas = importar.leer(datos, archivo)["filas"]
        r = importar.importar(otro, tipo, filas, an["sugerencias"][tipo], archivo, a2, perfil=perfil)
        assert r["errores"] == 0, importar.vista(otro, tipo, filas, an["sugerencias"][tipo], perfil=perfil)
    assert otro.execute("SELECT COUNT(*) FROM cliente").fetchone()[0] == \
        centro.execute("SELECT COUNT(*) FROM cliente").fetchone()[0]
    nuevo = otro.execute("SELECT * FROM cliente WHERE telefono = '600 111 222'").fetchone()
    assert json.loads(nuevo["ficha"]) == {"alergia_tinte": "=Sospecha"} and nuevo["acepta_comunicaciones"] == 1
    b = otro.execute("SELECT * FROM bono").fetchone()
    assert (b["sesiones_total"], b["sesiones_usadas"], b["precio_cent"], b["vendido"]) == (5, 2, 9900, "2027-01-04")
    otro.close()


# --- API ------------------------------------------------------------------------------------------------------


def _entrar(cliente, ids, nombre):
    r = cliente.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_api_importar_y_exportar_solo_direccion(centro, tmp_path):
    cliente = TestClient(app_mod.crear_app(centro, carpeta_archivos=tmp_path / "centro-archivos"))
    ids = {f["nombre"]: f["id"] for f in centro.execute("SELECT id, nombre FROM persona")}
    archivo = {"nombre": "clientes.csv", "contenido_base64": b64(CSV_OTRO)}
    for nombre in ("Recepción Demo", "Profesional Uno"):
        cab = _entrar(cliente, ids, nombre)
        assert cliente.post("/api/importar/analizar", headers=cab, json=archivo).status_code == 403
        assert cliente.get("/api/exportar.zip", headers=cab).status_code == 403
        assert cliente.get("/api/importaciones", headers=cab).status_code == 403
    cab = _entrar(cliente, ids, "Admin Demo")
    an = cliente.post("/api/importar/analizar", headers=cab, json=archivo).json()
    pedido = {**archivo, "tipo": "clientes", "columnas": an["sugerencias"]["clientes"]}
    v = cliente.post("/api/importar/vista", headers=cab, json=pedido)
    assert v.status_code == 200, v.text
    assert (v.json()["nuevas"], v.json()["repetidas"], v.json()["errores"]) == (3, 1, 3)
    assert all("datos" not in f for f in v.json()["filas"])
    r = cliente.post("/api/importar", headers=cab, json=pedido)
    assert r.status_code == 201 and r.json()["creadas"] == 3
    h = cliente.get("/api/importaciones", headers=cab).json()
    assert h["importaciones"][0]["persona"] == "Admin Demo" and h["importaciones"][0]["archivo"] == "clientes.csv"
    d = cliente.post(f"/api/importaciones/{r.json()['id']}/deshacer", headers=cab)
    assert d.status_code == 201 and d.json()["quitadas"] == 3
    # Errores en español y un campo que no existe, rechazado.
    malo = cliente.post("/api/importar/vista", headers=cab, json={**pedido, "columnas": {"nombre": 0, "x": 1}})
    assert malo.status_code == 400 and "no es un campo" in malo.json()["detalle"]
    z = cliente.get("/api/exportar.zip", headers=cab)
    assert z.status_code == 200 and z.headers["content-type"] == "application/zip"
    assert "attachment" in z.headers["content-disposition"] and z.headers["cache-control"] == "no-store"
    assert "centro.json" in zipfile.ZipFile(io.BytesIO(z.content)).namelist()
    assert cliente.get("/api/importaciones", headers=cab).json()["exportaciones"][0]["persona"] == "Admin Demo"
