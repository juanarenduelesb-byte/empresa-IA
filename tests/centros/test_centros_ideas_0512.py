"""Ideas del informe del 05/12 (D5): la caja de «Hoy» de madrugada, imágenes en los ejercicios de fisio con la
biblioteca gestionable, e importar citas futuras e historial de ventas del programa anterior. Todo inventado."""

import base64
import io
import sqlite3
import zipfile
from datetime import date, datetime

import pytest
from centros import agenda, caja, db, demo, ejercicios, importar
from centros import app as app_mod
from conftest import LUNES
from fastapi.testclient import TestClient

PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
# PNG de 1×1 y otro distinto (dos imágenes válidas e inventadas) y un PDF, que no es una imagen.
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEAwS2OUAAAAABJRU5E"
                       "rkJggg==")
PNG_2 = demo.foto_demo(3, 2)
PDF = b"%PDF-1.4\n% inventado\n"


def b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode()


def _cliente_http(monkeypatch, sector, dia, hora="12:00", carpeta=None):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{dia}T{hora}")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=date.fromisoformat(dia))
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=carpeta))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}

    def entrar(nombre):
        r = http.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    return conn, http, ids, entrar


# --- La caja de «Hoy» de madrugada ------------------------------------------------------------------------------

def test_hoy_de_madrugada_ensena_lo_cobrado_el_ultimo_dia_abierto(monkeypatch):
    """La demo abierta a las 03:00 de un miércoles: hoy aún no hay cobros (las citas son de luego) y «Hoy» enseña
    lo del martes en vez de un «0 tickets» a secas. Con el primer cobro del día, ya solo lo de hoy."""
    miercoles = "2027-01-13"
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{miercoles}T03:00")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo_completa(conn, "fisio", ahora=datetime.fromisoformat(f"{miercoles}T03:00"))
    http = TestClient(app_mod.crear_app(conn))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    pin = next(p["pin"] for p in demo.EQUIPO_COMPLETO if p["rol"] == "recepcion")
    recepcion = next(p["nombre"] for p in demo.EQUIPO_COMPLETO if p["rol"] == "recepcion")
    token = http.post("/api/sesion", json={"persona_id": ids[recepcion], "pin": pin}).json()["token"]
    h = {"Authorization": "Bearer " + token}

    r = http.get(f"/api/hoy?dia={miercoles}", headers=h).json()
    assert r["caja"]["tickets"] == 0 and r["total_citas"] > 0  # el día tiene citas, pero aún no ha empezado
    martes = caja.resumen_dia(conn, "2027-01-12")
    assert martes["tickets"] > 0
    assert r["caja_anterior"] == {"dia": "2027-01-12", "tickets": martes["tickets"], "total_cent": martes["total_cent"]}

    # Un día cerrado (domingo) mira al último con caja (el sábado), no al día anterior a ciegas.
    assert caja.ultimo_dia_con_cobros(conn, "2027-01-11")["dia"] == "2027-01-09"
    # Los tickets anulados no cuentan.
    for t in conn.execute("SELECT id FROM ticket WHERE substr(fecha, 1, 10) = '2027-01-12' AND anulado = 0").fetchall():
        caja.anular(conn, t["id"], "Cobrado por error (prueba)", ids[recepcion], f"{miercoles}T03:05")
    assert caja.ultimo_dia_con_cobros(conn, miercoles)["dia"] == "2027-01-11"

    # En cuanto se cobra algo hoy, la tarjeta ya no mira atrás.
    servicio = conn.execute("SELECT id, precio_cent FROM servicio WHERE precio_cent > 0 ORDER BY id").fetchone()
    persona = conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id").fetchone()["id"]
    caja.cobrar(conn, f"{miercoles}T09:10", ids[recepcion],
                [caja.Linea("servicio", servicio["id"], persona_id=persona)],
                [caja.Pago("tarjeta", servicio["precio_cent"])])
    r = http.get(f"/api/hoy?dia={miercoles}", headers=h).json()
    assert r["caja"]["tickets"] == 1 and r["caja_anterior"] is None


def test_centro_recien_abierto_sin_cobros_no_inventa_nada(monkeypatch):
    conn, http, ids, entrar = _cliente_http(monkeypatch, "peluqueria", LUNES)
    r = http.get(f"/api/hoy?dia={LUNES}", headers=entrar("Recepción Demo")).json()
    assert r["caja"]["tickets"] == 0 and r["caja_anterior"] is None


# --- Imágenes en los ejercicios y biblioteca --------------------------------------------------------------------

def test_imagen_del_ejercicio_sale_en_el_plan_y_el_plan_guarda_la_suya(monkeypatch, tmp_path):
    conn, http, ids, entrar = _cliente_http(monkeypatch, "fisio", LUNES, carpeta=tmp_path)
    pro = entrar("Profesional Uno")
    ej = http.post("/api/ejercicios", headers=pro, json={
        "nombre": "Puente de glúteo", "zona": "Cadera",
        "descripcion": "Tumbado boca arriba, sube la cadera."}).json()["id"]
    assert http.put(f"/api/ejercicios/{ej}/imagen", headers=pro, json={"contenido_base64": b64(PNG)}).status_code == 200
    biblio = {e["id"]: e for e in http.get("/api/ejercicios", headers=pro).json()["ejercicios"]}
    assert biblio[ej]["tiene_imagen"] == 1
    r = http.get(f"/api/ejercicios/{ej}/imagen", headers=pro)
    assert r.status_code == 200 and r.content == PNG and r.headers["content-type"] == "image/png"

    cliente = conn.execute("SELECT id FROM cliente ORDER BY id").fetchone()["id"]
    plan = http.post(f"/api/clientes/{cliente}/ejercicios", headers=pro,
                     json={"titulo": "Cadera", "lineas": [{"ejercicio_id": ej}]}).json()["id"]
    doc = http.get(f"/api/planes-ejercicios/{plan}/documento", headers=pro).json()
    assert doc["lineas"][0]["tiene_imagen"] == 1
    assert http.get(f"/api/planes-ejercicios/{plan}/imagenes/1", headers=pro).content == PNG

    # Cambiar la imagen de la biblioteca no cambia la del plan entregado; quitarla, tampoco.
    r = http.put(f"/api/ejercicios/{ej}/imagen", headers=pro, json={"contenido_base64": b64(PNG_2)})
    assert r.status_code == 200
    assert http.get(f"/api/ejercicios/{ej}/imagen", headers=pro).content == PNG_2
    assert http.get(f"/api/planes-ejercicios/{plan}/imagenes/1", headers=pro).content == PNG
    assert http.delete(f"/api/ejercicios/{ej}/imagen", headers=pro).status_code == 200
    assert http.get(f"/api/ejercicios/{ej}/imagen", headers=pro).status_code == 404
    assert http.get(f"/api/planes-ejercicios/{plan}/imagenes/1", headers=pro).content == PNG
    # Un plan nuevo sin imagen en la biblioteca no lleva imagen.
    plan2 = http.post(f"/api/clientes/{cliente}/ejercicios", headers=pro,
                      json={"titulo": "Cadera 2", "lineas": [{"ejercicio_id": ej}]}).json()["id"]
    assert http.get(f"/api/planes-ejercicios/{plan2}/imagenes/1", headers=pro).status_code == 404

    # La exportación del centro lleva la imagen del plan entregado (por su huella).
    adm = entrar("Admin Demo")
    z = zipfile.ZipFile(io.BytesIO(http.get("/api/exportar.zip", headers=adm).content))
    import hashlib
    assert f"archivos/{hashlib.sha256(PNG).hexdigest()}" in z.namelist()


def test_imagen_del_ejercicio_solo_imagenes_y_solo_quien_trata(monkeypatch, tmp_path):
    conn, http, ids, entrar = _cliente_http(monkeypatch, "fisio", LUNES, carpeta=tmp_path)
    pro, rec, adm = entrar("Profesional Uno"), entrar("Recepción Demo"), entrar("Admin Demo")
    ej = http.post("/api/ejercicios", headers=adm,
                   json={"nombre": "Plancha", "descripcion": "Aguanta recto."}).json()["id"]
    r = http.put(f"/api/ejercicios/{ej}/imagen", headers=pro, json={"contenido_base64": b64(PDF)})
    assert r.status_code == 400 and "JPEG, PNG o WebP" in r.json()["detalle"]
    r = http.put(f"/api/ejercicios/{ej}/imagen", headers=pro, json={"contenido_base64": "no es base64!"})
    assert r.status_code == 400
    with pytest.raises(Exception, match="pasa de 3 MB"):
        ejercicios.poner_imagen(conn, tmp_path, ej, b64(PNG + b"0" * ejercicios.MAX_IMAGEN))
    # Recepción no gestiona la biblioteca ni ve sus imágenes.
    assert http.put(f"/api/ejercicios/{ej}/imagen", headers=rec, json={"contenido_base64": b64(PNG)}).status_code == 403
    assert http.put(f"/api/ejercicios/{ej}/imagen", headers=adm, json={"contenido_base64": b64(PNG)}).status_code == 200
    assert http.get(f"/api/ejercicios/{ej}/imagen", headers=rec).status_code == 403
    # Retirar y volver a activar desde la biblioteca (Gestión › Ejercicios); los retirados solo con «todos».
    assert http.patch(f"/api/ejercicios/{ej}", headers=adm, json={"activo": False}).status_code == 200
    assert ej not in [e["id"] for e in http.get("/api/ejercicios", headers=adm).json()["ejercicios"]]
    assert ej in [e["id"] for e in http.get("/api/ejercicios?todos=true", headers=adm).json()["ejercicios"]]
    # Si alguien cambia el archivo en el disco, no se entrega.
    sha = conn.execute("SELECT imagen_sha256 FROM ejercicio WHERE id = ?", (ej,)).fetchone()[0]
    (tmp_path / sha[:2] / sha).write_bytes(PNG_2)
    assert http.get(f"/api/ejercicios/{ej}/imagen", headers=adm).status_code == 400
    # En otro sector, el módulo no existe.
    _, http2, _, entrar2 = _cliente_http(monkeypatch, "peluqueria", LUNES, carpeta=tmp_path)
    assert http2.put("/api/ejercicios/1/imagen", headers=entrar2("Admin Demo"),
                     json={"contenido_base64": b64(PNG)}).status_code in (403, 404)


# --- Importar citas futuras -------------------------------------------------------------------------------------

TITULOS_CITAS = ["Cliente", "Teléfono", "Servicio", "Fecha", "Hora", "Empleado", "Estado", "Observaciones"]


def _columnas(tipo, titulos):
    return importar.sugerir(tipo, titulos)


def test_importar_citas_con_las_reglas_de_la_agenda(conn, ids):
    """Peluquería del conftest: lunes 11/01/2027, abre 09:30–14:00 y 16:00–20:00. Hoy son las 12:00 del lunes."""
    ahora = f"{LUNES}T12:00"
    filas = [TITULOS_CITAS,
             ["Cliente A Inventado", "", "Corte de pelo", "12/01/2027", "10:00", "Profesional Uno", "Pendiente",
              "Primera vez"],
             ["Cliente B Inventado", "", "Corte de pelo", "2027-01-12 10:00", "", "Profesional Dos", "", ""],
             ["Cliente B Inventado", "", "Corte de pelo", "12/01/2027", "10:15", "Profesional Uno", "", ""],  # se pisa
             ["Cliente A Inventado", "", "Corte de pelo", "11/01/2027", "10:00", "Profesional Uno", "", ""],  # pasada
             ["Cliente A Inventado", "", "Corte de pelo", "12/01/2027", "15:00", "Profesional Uno", "", ""],  # cerrado
             ["Cliente A Inventado", "", "Corte de pelo", "13/01/2027", "10:00", "Nadie Inventado", "", ""],
             ["Cliente A Inventado", "", "Corte de pelo", "13/01/2027", "11:00", "Profesional Uno", "Anulada", ""],
             ["Cliente C Inexistente", "", "Corte de pelo", "13/01/2027", "11:00", "Profesional Uno", "", ""],
             # 12:00 como la guarda Excel (fracción del día) y el nombre en minúsculas
             ["Cliente A Inventado", "", "Corte de pelo", "13/01/2027", "0.5", "profesional uno", "", ""]]
    columnas = _columnas("citas", TITULOS_CITAS)
    assert {"cliente", "telefono", "servicio", "fecha", "hora", "profesional", "estado", "notas"} <= columnas.keys()
    antes = conn.execute("SELECT COUNT(*) FROM cita").fetchone()[0]
    v = importar.vista(conn, "citas", filas, columnas, ahora=ahora)
    assert conn.execute("SELECT COUNT(*) FROM cita").fetchone()[0] == antes  # la vista no deja nada
    estado = {f["fila"]: (f["estado"], f.get("motivo", "")) for f in v["filas"]}
    assert estado[2][0] == estado[3][0] == estado[10][0] == "nueva"
    assert estado[4][0] == "error" and "ya tiene una cita" in estado[4][1]
    assert estado[5][0] == "error" and "Ya ha pasado" in estado[5][1]
    assert estado[6][0] == "error"  # 15:00 es la hora de comer: fuera del horario
    assert estado[7][0] == "error" and "Nadie Inventado" in estado[7][1]
    assert estado[8][0] == "error" and "Anulada" in estado[8][1]
    assert estado[9][0] == "error" and "Importa antes los clientes" in estado[9][1]

    r = importar.importar(conn, "citas", filas, columnas, "agenda-antigua.csv", ids["admin"], ahora=ahora)
    assert r["creadas"] == 3
    citas = conn.execute("SELECT * FROM cita ORDER BY id DESC LIMIT 3").fetchall()
    assert {c["inicio"] for c in citas} == {"2027-01-12T10:00", "2027-01-13T12:00"}
    assert all(c["sala_id"] for c in citas)  # el corte necesita puesto: el primero libre
    assert any(c["notas"] == "Primera vez" for c in citas)
    # Volver a importar el mismo archivo: las que entraron salen como «ya estaban».
    v = importar.vista(conn, "citas", filas, columnas, ahora=ahora)
    assert v["nuevas"] == 0 and v["repetidas"] == 3

    # Deshacer: se quitan las que siguen intactas; la que ya ha llegado se queda.
    llegada = next(c["id"] for c in citas if c["inicio"] == "2027-01-13T12:00")
    agenda.marcar_llegada(conn, llegada, "2027-01-13T11:58")
    d = importar.deshacer(conn, r["id"], ids["admin"])
    assert d["quitadas"] == 2 and len(d["se_quedan"]) == 1 and "13/01/2027 12:00" in d["se_quedan"][0]
    assert conn.execute("SELECT COUNT(*) FROM cita").fetchone()[0] == antes + 1


def test_reconoce_las_columnas_de_otros_programas_y_de_la_exportacion_propia():
    # «Nº ticket» (con el ordinal) y los títulos de citas.csv y ventas.csv que saca Gestión › Exportar.
    assert importar.sugerir("ventas", ["Nº ticket", "Fecha", "Cliente", "Artículo", "PVP"]) == {
        "documento": 0, "fecha": 1, "cliente": 2, "concepto": 3, "importe": 4}
    citas = importar.sugerir("citas", ["Día y hora", "Hasta", "Cliente", "Código de cliente", "Servicio",
                                       "Profesional", "Sala", "Estado", "Notas"])
    assert citas == {"fecha": 0, "cliente": 2, "servicio": 4, "profesional": 5, "sala": 6, "estado": 7, "notas": 8}
    ventas = importar.sugerir("ventas", ["Ticket", "Fecha", "Cliente", "Tipo", "Concepto", "Cantidad", "Precio",
                                         "Total", "Profesional", "Anulado"])
    assert ventas["importe"] == 7 and ventas["documento"] == 0 and ventas["anulado"] == 9


def test_importar_citas_pide_el_profesional_si_hay_varios(conn, ids):
    filas = [["Cliente", "Servicio", "Fecha", "Con"],
             ["Cliente A Inventado", "Corte de pelo", "12/01/2027 10:00", "Uno"],
             ["Cliente A Inventado", "Corte de pelo", "12/01/2027 11:00", "Profesional"]]
    with pytest.raises(Exception, match="Profesional"):
        importar.vista(conn, "citas", filas, {"cliente": 0, "servicio": 1, "fecha": 2}, ahora=f"{LUNES}T12:00")
    v = importar.vista(conn, "citas", filas, {"cliente": 0, "servicio": 1, "fecha": 2, "profesional": 3},
                       ahora=f"{LUNES}T12:00")
    # «Uno» no es el nombre de nadie; «Profesional» es el nombre de pila de dos: hay que poner el apellido.
    assert [f.get("motivo", "") for f in v["filas"]][0].startswith("No hay ningún profesional")
    assert "varios profesionales" in v["filas"][1]["motivo"]


# --- Importar historial de ventas -------------------------------------------------------------------------------

def test_importar_ventas_va_a_la_ficha_y_no_a_la_caja(monkeypatch):
    conn, http, ids, entrar = _cliente_http(monkeypatch, "peluqueria", LUNES)
    adm = entrar("Admin Demo")
    cli = conn.execute("SELECT id, nombre, apellidos, telefono FROM cliente ORDER BY id LIMIT 2").fetchall()
    nombre = [f"{c['nombre']} {c['apellidos'] or ''}".strip() for c in cli]
    # Como el ventas.csv que exporta el propio programa: «Precio» (de una unidad) y «Total».
    csv = ("Ticket;Fecha;Cliente;Tipo;Concepto;Cantidad;Precio;Total;Profesional;Anulado\r\n"
           f"T-100;15/03/2026;{nombre[0]};Servicio;Corte de pelo;1;18,00;18,00;Ana;\r\n"
           f"T-101;16/03/2026 17:30;{nombre[0]};Producto;Champú;2;9,50;19,00;Ana;no\r\n"
           f"T-102;20/03/2026;{nombre[1]};Servicio;Mechas;1;60,00;60,00;;sí\r\n"
           f"T-103;12/01/2027;{nombre[1]};Servicio;Mechas;1;60,00;60,00;;\r\n"
           f"T-104;10/01/2027;Nadie Inventado;Servicio;Mechas;1;60,00;60,00;;\r\n"
           f"T-100;15/03/2026;{nombre[0]};Servicio;Corte de pelo;1;18,00;18,00;Ana;\r\n").encode()
    a = http.post("/api/importar/analizar", headers=adm,
                  json={"nombre": "ventas.csv", "contenido_base64": b64(csv)}).json()
    col = a["sugerencias"]["ventas"]
    assert col["importe"] == 7 and col["documento"] == 0 and col["concepto"] == 4  # el total, no el precio
    pedido = {"nombre": "ventas.csv", "contenido_base64": b64(csv), "tipo": "ventas", "columnas": col}
    v = http.post("/api/importar/vista", headers=adm, json=pedido).json()
    assert (v["nuevas"], v["repetidas"], v["errores"]) == (2, 1, 3)
    motivos = " ".join(f.get("motivo", "") for f in v["filas"])
    assert "anulada" in motivos and "posterior a hoy" in motivos and "Nadie Inventado" in motivos

    tickets_antes = conn.execute("SELECT COUNT(*) FROM ticket").fetchone()[0]
    r = http.post("/api/importar", headers=adm, json=pedido)
    assert r.status_code == 201 and r.json()["creadas"] == 2
    assert conn.execute("SELECT COUNT(*) FROM ticket").fetchone()[0] == tickets_antes  # no es caja
    assert caja.resumen_dia(conn, "2026-03-15")["tickets"] == 0
    ficha = http.get(f"/api/clientes/{cli[0]['id']}", headers=entrar("Recepción Demo")).json()
    assert [(x["fecha"], x["concepto"], x["importe_cent"], x["documento"]) for x in ficha["ventas_importadas"]] == [
        ("2026-03-16", "Champú", 1900, "T-101"), ("2026-03-15", "Corte de pelo", 1800, "T-100")]
    # No se cambia a mano; se quita deshaciendo la importación.
    with pytest.raises(sqlite3.IntegrityError, match="no se cambia"):
        conn.execute("UPDATE venta_importada SET importe_cent = 1")
    v = http.post("/api/importar/vista", headers=adm, json=pedido).json()
    assert v["nuevas"] == 0 and v["repetidas"] == 3
    imp = http.get("/api/importaciones", headers=adm).json()["importaciones"][0]
    assert imp["tipo"] == "ventas"
    d = http.post(f"/api/importaciones/{imp['id']}/deshacer", headers=adm).json()
    assert d["quitadas"] == 2 and conn.execute("SELECT COUNT(*) FROM venta_importada").fetchone()[0] == 0
    # Solo dirección importa.
    assert http.post("/api/importar/vista", headers=entrar("Recepción Demo"), json=pedido).status_code == 403


def test_migracion_0023_conserva_las_importaciones_anteriores(monkeypatch):
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    todas = db.migraciones()
    monkeypatch.setattr(db, "migraciones", lambda: [m for m in todas if m[0] <= 22])
    db.migrar(conn)
    conn.execute("INSERT INTO persona (nombre, rol, pin_hash) VALUES ('Admin Inventada', 'admin', 'x')")
    conn.execute("INSERT INTO importacion (tipo, archivo, persona_id, momento, filas, creadas, repetidas, errores)"
                 " VALUES ('servicios', 'viejo.csv', 1, '2026-12-01T10:00:00', 1, 1, 0, 0)")
    conn.execute("INSERT INTO importacion_alta VALUES (1, 'servicio', 7)")
    monkeypatch.setattr(db, "migraciones", lambda: todas)
    assert db.migrar(conn) == len(todas)
    assert conn.execute("SELECT tipo, archivo FROM importacion").fetchone()[:] == ("servicios", "viejo.csv")
    assert conn.execute("SELECT * FROM importacion_alta").fetchone()[:] == (1, "servicio", 7)
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    conn.execute("INSERT INTO importacion (tipo, archivo, persona_id, momento, filas, creadas, repetidas, errores)"
                 " VALUES ('citas', 'agenda.csv', 1, '2026-12-06T10:00:00', 1, 1, 0, 0)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO importacion_alta VALUES (99, 'cita', 1)")  # la clave ajena sigue viva
