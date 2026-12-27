"""El paquete instalable (N1): el lanzador de verdad, en una carpeta de datos vacía, y las piezas del constructor."""

import importlib.util
import json
import os
import re
import signal
import socket
import stat
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import pytest
from centros import db
from centros.errores import DatoNoValido

INSTALADOR = Path(db.__file__).parents[2] / "instalador"


def modulo(nombre):
    spec = importlib.util.spec_from_file_location(f"instalador_{nombre}", INSTALADOR / f"{nombre}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture
def puerto():
    while True:  # hacen falta dos seguidos: el de este ordenador y el de la wifi
        with socket.socket() as a, socket.socket() as b:
            a.bind(("127.0.0.1", 0))
            p = a.getsockname()[1]
            try:
                b.bind(("127.0.0.1", p + 1))
                return p
            except (OSError, OverflowError):
                continue


@pytest.fixture
def abre(tmp_path, puerto):
    procesos = []
    entorno = {**os.environ, "ESCLUSA_DATOS": str(tmp_path / "Mis datos ñ")}

    def f():
        p = subprocess.Popen([sys.executable, str(INSTALADOR / "lanzador.py"), "--sin-ventana", "--puerto",
                              str(puerto)], env=entorno, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        procesos.append(p)
        return p

    yield f
    for p in procesos:
        if p.poll() is None:
            p.kill()
        p.communicate()


def espera(puerto, p):
    for _ in range(300):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/api/estado", timeout=2) as r:
                return json.loads(r.read())
        except OSError:
            assert p.poll() is None, p.stdout.read()
            time.sleep(0.1)
    raise AssertionError("no enciende")


def test_enciende_en_una_carpeta_vacia_y_la_segunda_vez_no_enciende_otro(abre, puerto, tmp_path):
    p = abre()
    assert espera(puerto, p)["iniciado"] is False
    datos = tmp_path / "Mis datos ñ"
    assert (datos / "centro.sqlite").is_file() and (datos / "centro-clave.txt").is_file()
    otro = abre()
    assert otro.wait(timeout=30) == 0
    assert "Ya estaba encendido" in otro.stdout.read()
    assert p.poll() is None
    p.send_signal(signal.SIGTERM)
    assert p.wait(timeout=30) == 0
    assert not (datos / "centro.sqlite-wal").exists(), "al apagar, la base queda en un solo archivo"


def test_si_otro_programa_usa_el_puerto_lo_dice(abre, puerto):
    with socket.socket() as s:
        s.bind(("127.0.0.1", puerto))
        s.listen()
        p = abre()
        assert p.wait(timeout=30) == 1
    assert "Otro programa de este ordenador" in p.stdout.read()


def test_un_programa_viejo_no_abre_datos_de_uno_nuevo(tmp_path):
    ruta = tmp_path / "centro.sqlite"
    conn = db.abrir(ruta)
    ultima = db.version(conn)
    conn.execute(f"PRAGMA user_version = {ultima + 1}")
    conn.close()
    with pytest.raises(DatoNoValido, match="versión más nueva"):
        db.abrir(ruta)


def test_el_programa_se_carga_en_una_carpeta_con_pocas_por_encima():
    """En «C:\\Esclusa\\programa\\centros» no hay cuatro carpetas por encima: el esquema de SEPA no puede romperlo."""
    fuente = (Path(db.__file__).parent / "sepa_esquema.py").read_text(encoding="utf-8")
    assert "len(_AQUI.parents) > 4" in fuente


def test_el_paquete_lleva_todas_las_bibliotecas_que_usa_el_programa():
    pide = {re.split(r"[;=<> ]", x)[0].lower() for x in (INSTALADOR / "requisitos.txt").read_text().splitlines()
            if "==" in x}
    usa = set()
    for f in Path(db.__file__).parent.glob("*.py"):
        usa |= set(re.findall(r"^\s*(?:import|from) ([a-z_0-9]+)", f.read_text(encoding="utf-8"), re.M))
    fuera = usa - set(sys.stdlib_module_names) - {"centros"}
    assert fuera - pide == {"xmlschema"}, "xmlschema es opcional (D-049); lo demás tiene que ir en requisitos.txt"
    assert "tzdata" in pide, "Windows no trae las zonas horarias"


@pytest.mark.skipif(sys.platform == "win32", reason="permisos y enlaces de Mac y Linux")
def test_el_zip_guarda_los_permisos_y_los_enlaces(tmp_path):
    raiz = tmp_path / "Esclusa.app"
    raiz.mkdir()
    (raiz / "python3.13").write_text("x")
    (raiz / "python3.13").chmod(0o755)
    (raiz / "python3").symlink_to("python3.13")
    modulo("construir").comprime(raiz, tmp_path / "p.zip")
    with zipfile.ZipFile(tmp_path / "p.zip") as z:
        modos = {i.filename: i.external_attr >> 16 for i in z.infolist()}
        assert stat.S_ISLNK(modos["Esclusa.app/python3"]) and z.read("Esclusa.app/python3") == b"python3.13"
        assert modos["Esclusa.app/python3.13"] & 0o111


def test_una_pieza_con_otra_huella_no_entra(tmp_path, monkeypatch):
    construir = modulo("construir")
    monkeypatch.setattr(construir, "CACHE", tmp_path)
    (tmp_path / "python.tar.gz").write_bytes(b"otra cosa")
    with pytest.raises(SystemExit, match="huella"):
        construir.baja("https://ejemplo.invalid/python.tar.gz", "0" * 64)
    assert not (tmp_path / "python.tar.gz").exists()
