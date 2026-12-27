"""Repaso del 26/12/2026: qué queda en el ordenador del centro si se va la luz a mitad de guardar. Todo inventado."""

import ast
import base64
import errno
import os
import sqlite3
import time
from datetime import UTC, datetime
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import archivos, certificados, cifrado, copias, db, disco, gastos
from recorrido_rutas import AHORA as AHORA_DEMO
from recorrido_rutas import Recorrido

AHORA = datetime(2027, 1, 13, 21, 0)
FOTO = b"\x89PNG\r\n\x1a\n" + b"foto inventada " * 40
FACTURA = b"%PDF-1.4 factura inventada " * 40
CLAVE = bytes(range(32))


@pytest.fixture
def carpetas(tmp_path):
    return tmp_path / "archivos", tmp_path / "copias"


def _su_archivo(carpeta, sha):
    return carpeta / sha[:2] / sha


def test_no_se_pone_el_nombre_hasta_que_el_disco_lo_tiene(tmp_path, monkeypatch):
    """Si no, al volver la luz la ficha nombra una foto vacía."""
    pasos = []
    monkeypatch.setattr(os, "fsync", lambda fd, de=os.fsync: (pasos.append("disco"), de(fd)))
    monkeypatch.setattr(os, "replace", lambda a, b, de=os.replace: (pasos.append("nombre"), de(a, b)))
    disco.escribe(tmp_path / "una" / "foto", FOTO)
    assert pasos[:2] == ["disco", "nombre"]
    assert (tmp_path / "una" / "foto").read_bytes() == FOTO
    assert [f.name for f in (tmp_path / "una").iterdir()] == ["foto"]


def test_si_no_se_puede_guardar_queda_lo_de_antes_y_ningun_resto(tmp_path, monkeypatch):
    destino = tmp_path / "foto"
    disco.escribe(destino, FOTO)

    def sin_sitio(fd):
        raise OSError("No queda espacio en el disco")

    monkeypatch.setattr(os, "fsync", sin_sitio)
    with pytest.raises(OSError):
        disco.escribe(destino, FACTURA)
    assert destino.read_bytes() == FOTO and [f.name for f in tmp_path.iterdir()] == ["foto"]


def test_volver_a_adjuntar_la_factura_arregla_la_que_quedo_vacia(carpetas):
    """Las fotos ya lo hacían desde el 24/12; las facturas de gastos, no: decía que sí y el documento seguía vacío."""
    donde, _ = carpetas
    sha, mime, tamano = gastos._guardar_adjunto(donde, base64.b64encode(FACTURA).decode())
    assert (mime, tamano) == ("application/pdf", len(FACTURA))
    _su_archivo(donde, sha).write_bytes(b"")
    gastos._guardar_adjunto(donde, base64.b64encode(FACTURA).decode())
    assert archivos.leer_huella(donde, sha) == FACTURA


@pytest.mark.parametrize("clave", [CLAVE, None])
def test_la_copia_de_una_foto_que_quedo_corta_se_rehace(conn, carpetas, clave):
    donde, nube = carpetas
    sha = archivos.escribir(donde, FOTO)
    copias.hacer(conn, nube, "noche", AHORA, donde, clave=clave)
    (copia,) = [f for f in (nube / "archivos").glob("*/*")]
    copia.write_bytes(copia.read_bytes()[:-9])
    assert copias.hacer(conn, nube, "manual", AHORA, donde, clave=clave)["archivos_nuevos"] == 1
    _su_archivo(donde, sha).unlink()
    assert copias._devuelve_archivos(nube / "archivos", donde, clave) == []
    assert archivos.leer_huella(donde, sha) == FOTO


def test_una_foto_estropeada_no_pisa_su_copia_buena_y_restaurar_la_trae(conn, carpetas):
    donde, nube = carpetas
    sha = archivos.escribir(donde, FOTO)
    copias.hacer(conn, nube, "noche", AHORA, donde, clave=CLAVE)
    _su_archivo(donde, sha).write_bytes(b"")
    assert copias.hacer(conn, nube, "manual", AHORA, donde, clave=CLAVE)["archivos_nuevos"] == 0
    copias._devuelve_archivos(nube / "archivos", donde, CLAVE)
    assert archivos.leer_huella(donde, sha) == FOTO


def test_un_archivo_cifrado_ocupa_lo_que_dice_sobra():
    assert len(cifrado.cifrar(FOTO, CLAVE)) == len(FOTO) + cifrado.SOBRA


@pytest.mark.parametrize("roto", ["servidor.crt", "servidor.key", "autoridad.crt", "autoridad.key"])
def test_con_un_certificado_vacio_el_programa_arranca_y_lo_rehace(tmp_path, roto):
    """Antes no arrancaba con `--red`: las tablets del centro se quedaban sin programa hasta que alguien borrara el
    archivo a mano."""
    base, ahora = tmp_path / "centro.sqlite", datetime(2027, 1, 13, tzinfo=UTC)
    r = certificados.preparar(base, "Centro Inventado", "192.0.2.10", ahora)
    antes = certificados.huella(r["autoridad"])
    (r["carpeta"] / roto).write_bytes(b"")
    r = certificados.preparar(base, "Centro Inventado", "192.0.2.10", ahora)
    autoridad = certificados._lee_certificado(r["autoridad"])
    assert certificados._cuadran(certificados._lee_certificado(r["certificado"]), r["clave"], autoridad)
    # Lo del servidor se rehace sin tocar la autoridad, que es la que las tablets tienen instalada.
    assert (certificados.huella(r["autoridad"]) == antes) == roto.startswith("servidor")


def test_se_borran_los_restos_de_un_corte_y_nada_mas(tmp_path, conn, carpetas):
    donde, nube = carpetas
    sha = archivos.escribir(donde, FOTO)
    buena = copias.hacer(conn, nube, "noche", AHORA, donde, clave=CLAVE)["nombre"]
    sistema = tmp_path / "sistema"
    a_medias = sistema / "centro-copia-abc"
    a_medias.mkdir(parents=True)
    (a_medias / "copia.sqlite").write_bytes(b"la base, sin cifrar")
    restos = [a_medias, donde / sha[:2] / "tmpabc", nube / f".{buena}.tmp"]
    for r in restos[1:]:
        r.write_bytes(b"a medias")
    reciente = sistema / "centro-restaurar-xyz"
    reciente.mkdir()
    ajena = sistema / "otra-cosa"
    ajena.mkdir()
    ayer = time.time() - 2 * 24 * 3600
    for r in [*restos, ajena, _su_archivo(donde, sha), nube / buena]:
        os.utime(r, (ayer, ayer))
    assert disco.limpia_restos(donde, nube, sistema) == 3
    assert not any(r.exists() for r in restos)
    assert reciente.is_dir() and ajena.is_dir() and (nube / buena).is_file()
    assert archivos.leer_huella(donde, sha) == FOTO


# --- El disco lleno ------------------------------------------------------------------------------------------------


def test_con_el_disco_lleno_lo_dice_y_no_queda_nada_a_medias(monkeypatch):
    """Antes: «Error 500». Quien estaba en recepción no sabía ni qué pasaba ni si se había guardado."""
    r = Recorrido("dental")
    try:
        cab = r.sesion("admin")
        cuantas = "SELECT COUNT(*) FROM archivo_cliente"
        antes = r.conn.execute(cuantas).fetchone()[0]
        foto = {"tipo": "documento", "contenido_base64": base64.b64encode(FOTO).decode()}

        def sin_sitio(fd):
            raise OSError(errno.ENOSPC, "No space left on device")

        with monkeypatch.context() as m:
            m.setattr(os, "fsync", sin_sitio)
            x = r.http.post("/api/clientes/1/archivos", headers=cab, json=foto)
        assert x.status_code == 507 and "No queda sitio en el disco" in x.json()["detalle"]
        assert r.conn.execute(cuantas).fetchone()[0] == antes
        paginas = r.conn.execute("PRAGMA page_count").fetchone()[0]
        r.conn.execute(f"PRAGMA max_page_count = {paginas}")
        for n in range(400):  # hasta que la base no pueda crecer
            x = r.http.post("/api/clientes", headers=cab, json={"nombre": f"Inventado {n}", "apellidos": "P" * 100})
            if x.status_code != 201:
                break
        assert x.status_code == 507 and "no se ha guardado" in x.json()["detalle"]
        assert not r.conn.in_transaction
        r.conn.execute(f"PRAGMA max_page_count = {paginas + 500}")  # se hace sitio y sigue como si nada
        assert r.http.post("/api/clientes", headers=cab, json={"nombre": "Inventado"}).status_code == 201
    finally:
        r.cierra()


def test_si_falla_el_ultimo_paso_no_se_queda_a_medio_guardar(conn):
    """Con la transacción abierta, lo que se guardara después parecía guardado y se perdía al cerrar."""
    antes = conn.execute("SELECT COUNT(*) FROM archivo_cliente").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError), db.transaccion(conn):
        conn.execute("PRAGMA defer_foreign_keys = ON")
        conn.execute("INSERT INTO archivo_cliente (cliente_id, tipo, sha256, mime, tamano, persona_id, momento)"
                     " VALUES (99999, 'documento', ?, 'application/pdf', 1, 1, '2027-01-13T11:00:00')", ("a" * 64,))
    assert not conn.in_transaction
    assert conn.execute("SELECT COUNT(*) FROM archivo_cliente").fetchone()[0] == antes


def test_otro_fallo_no_se_disfraza_de_disco():
    assert disco.motivo(ConnectionResetError()) is None
    assert disco.motivo(OSError(errno.EROFS, "Read-only file system"))
    assert disco.motivo(ValueError("x")) is None


# --- El cambio y su rastro, a la vez --------------------------------------------------------------------------------


@pytest.mark.parametrize("sector, clave, cuerpo, tablas", [
    ("dental", "POST /api/planes/{}/presentar", {}, ("plan_tratamiento",)),
    ("reformas", "POST /api/obras/{}/presupuestos", {"tipo_iva_bp": 2100}, ("obra_presupuesto", "obra")),
    ("reformas", "POST /api/partes-obra/{}/horas", {"operario": "Operario Inventado", "horas_dec": 20},
     ("obra_parte_horas",)),
])
def test_si_se_corta_antes_del_rastro_no_queda_el_cambio(monkeypatch, sector, clave, cuerpo, tablas):
    """Quién ha cambiado la ficha de un paciente o de un cliente se apuntaba en otro guardado, después: un corte entre
    los dos dejaba el presupuesto presentado sin que constara quién lo tocó."""
    r = Recorrido(sector)
    try:
        monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA_DEMO.isoformat(timespec="seconds"))
        metodo, ruta = clave.split(" ")
        cab = r.sesion("admin")

        def foto():
            return {t: [tuple(f) for f in r.conn.execute(f"SELECT * FROM {t}")] for t in tablas}

        antes, de_verdad = foto(), app_mod.clientes.registrar_acceso

        def se_va_la_luz(conn, persona_id, cliente_id, accion, *a, **k):
            if accion == "cambiar":
                raise RuntimeError("se va la luz")
            return de_verdad(conn, persona_id, cliente_id, accion, *a, **k)

        # El primero de la demo que se deje cambiar: con luz funciona y sin ella no queda nada.
        for n in range(1, 40):
            copia = r.conn.serialize()
            bien = r.http.request(metodo, ruta.format(n), json=cuerpo, headers=cab)
            r.conn.deserialize(copia)
            if bien.status_code < 300:
                break
        assert bien.status_code < 300, bien.text
        monkeypatch.setattr(app_mod.clientes, "registrar_acceso", se_va_la_luz)
        assert r.http.request(metodo, ruta.format(n), json=cuerpo, headers=cab).status_code == 500
        assert foto() == antes
    finally:
        r.cierra()


def test_ninguna_ruta_apunta_el_rastro_en_otro_guardado():
    """Toda ruta que cambia una ficha y lo apunta en sus accesos lo hace en una sola transacción."""
    carpeta = Path(app_mod.__file__).parent
    sueltas, miradas = [], 0
    for archivo in [carpeta / "app.py", *carpeta.glob("rutas_*.py")]:
        for f in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            if not isinstance(f, ast.FunctionDef) or not any(
                    ast.unparse(d).startswith(("app.post(", "app.put(", "app.patch(", "app.delete("))
                    for d in f.decorator_list):
                continue
            texto = ast.unparse(f)
            if "'cambiar')" in texto or "_vista_parte(" in texto:
                miradas += 1
                if "transaccion(" not in texto:
                    sueltas.append(f.name)
    assert miradas > 50 and sueltas == []
