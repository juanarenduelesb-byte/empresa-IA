#!/usr/bin/env python3
"""Construye el paquete que se le da a un cliente (N1): el programa con su propio Python, sin instalar nada más.

  python3 construir.py mac windows linux     (por defecto, el de este ordenador)
  python3 construir.py mac --salida ~/Desktop
  python3 construir.py linux --con-perfil hosteleria     solo para probar un perfil que un socio no ha activado

Vale desde cualquier ordenador: no compila nada. Junta tres cosas: Python ya hecho para cada sistema
(python-build-standalone), las bibliotecas de `requisitos.txt` y el programa. Todo lo que baja se comprueba con su
huella; si no coincide, se para. El paquete sale **sin firmar** y no se sube al repositorio.

El del Mac es para los de chip de Apple (M1 o posterior): `cryptography` ya no se publica para los Mac con Intel.
"""

from __future__ import annotations

import argparse
import hashlib
import platform
import plistlib
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PROGRAMA = AQUI.parent / "programa" / "centros"
SERVICIOS = AQUI.parent.parent
CACHE = Path.home() / ".cache" / "esclusa-instalador"

PY = "3.13.14"
FECHA_PY = "20260718"
URL_PY = ("https://github.com/astral-sh/python-build-standalone/releases/download/{f}/"
          "cpython-{v}%2B{f}-{t}-install_only_stripped.tar.gz")
SISTEMAS = {  # sistema: (nombre de la compilación, huella SHA-256 publicada en SHA256SUMS, plataformas de las ruedas)
    "mac": ("aarch64-apple-darwin", "06469835e1b0f73bcdb6c498a1d60ce579cc43a980754490a6f1e30062f43850",
            ["macosx_11_0_arm64", "macosx_11_0_universal2"]),
    "windows": ("x86_64-pc-windows-msvc", "91ea0cd883295458fa766eae36241df3ecc21f7029814189707d54b450e55c69",
                ["win_amd64"]),
    "linux": ("x86_64-unknown-linux-gnu", "571a710c62520b26dbadbd16e8850e24565c01dea94440223bc16caa21614021",
              ["manylinux2014_x86_64", "manylinux_2_28_x86_64"]),
}
SOBRA = ("test", "idlelib", "ensurepip", "turtledemo", "lib2to3", "pydoc_data", "site-packages")  # no se usa: pesa


def baja(url: str, huella: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    destino = CACHE / url.rsplit("/", 1)[1].replace("%2B", "+")
    if not destino.is_file():
        print(f"  bajando {destino.name}")
        parcial = destino.with_suffix(".parcial")
        with urllib.request.urlopen(url, timeout=120) as r, parcial.open("wb") as f:
            shutil.copyfileobj(r, f)
        parcial.replace(destino)
    if hashlib.sha256(destino.read_bytes()).hexdigest() != huella:
        destino.unlink()
        raise SystemExit(f"La huella de {destino.name} no es la publicada. No se construye nada.")
    return destino


def pon_python(sistema: str, destino: Path) -> None:
    nombre, huella, _ = SISTEMAS[sistema]
    with tarfile.open(baja(URL_PY.format(f=FECHA_PY, v=PY, t=nombre), huella)) as t:
        t.extractall(destino, filter="tar")  # deja destino/python
    base = destino / "python"
    lib = base / "Lib" if sistema == "windows" else base / "lib" / f"python{PY.rsplit('.', 1)[0]}"
    for x in SOBRA:
        shutil.rmtree(lib / x, ignore_errors=True)
    for x in ("include", "libs", "Scripts", "share"):
        shutil.rmtree(base / x, ignore_errors=True)


def pon_bibliotecas(sistema: str, destino: Path) -> None:
    lineas, bloque, quiere = [], [], True  # las marcas («; sys_platform == …») las resolvería pip para este ordenador
    for linea in (AQUI / "requisitos.txt").read_text(encoding="utf-8").splitlines():
        if linea.startswith("#"):
            continue
        if "==" in linea:
            quiere = "sys_platform == 'win32'" not in linea or sistema == "windows"
            linea = linea.split(" ; ")[0].removesuffix(" \\") + " \\"
        if quiere:
            bloque.append(linea)
    lineas = bloque
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(lineas) + "\n")
    orden = [sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "--no-deps",
             "--require-hashes", "--only-binary", ":all:", "--python-version", PY.rsplit(".", 1)[0],
             "--implementation", "cp", "--abi", "cp313", "--abi", "abi3", "--abi", "none", "--target", str(destino),
             "-r", f.name]
    for p in SISTEMAS[sistema][2]:
        orden += ["--platform", p]
    try:
        subprocess.run(orden, check=True)
    finally:
        Path(f.name).unlink()
    shutil.rmtree(destino / "bin", ignore_errors=True)


def pon_programa(destino: Path, con_perfil: list[str]) -> None:
    shutil.copytree(PROGRAMA, destino / "programa" / "centros", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy(AQUI / "lanzador.py", destino)
    for sector in con_perfil:
        propio = SERVICIOS / sector / "perfil.json"
        if not propio.is_file():
            propio = PROGRAMA / "perfiles" / "preparacion" / f"{sector}.json"
        shutil.copy(propio, destino / "programa" / "centros" / "perfiles" / f"{sector}.json")


def version() -> str:
    """El día del último cambio del repositorio: es lo que se le pregunta al cliente cuando llama."""
    r = subprocess.run(["git", "-C", str(AQUI), "log", "-1", "--format=%cd", "--date=format:%Y.%m.%d"],
                       capture_output=True, text=True, check=False)
    return r.stdout.strip() or time.strftime("%Y.%m.%d")


def comprime(raiz: Path, zip_: Path) -> None:
    """Zip con los permisos y los enlaces del Mac y de Linux (los dos sistemas los entienden al descomprimir)."""
    with zipfile.ZipFile(zip_, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for x in sorted(raiz.rglob("*")):
            nombre = x.relative_to(raiz.parent).as_posix()
            if x.is_symlink():
                i = zipfile.ZipInfo(nombre, date_time=time.localtime()[:6])
                i.create_system, i.external_attr = 3, (stat.S_IFLNK | 0o777) << 16
                z.writestr(i, str(x.readlink()))
            elif x.is_file():
                z.write(x, nombre)


GUION = """#!/bin/sh
# Abre Esclusa con su propio Python. No usa nada del ordenador.
AQUI="$(cd "$(dirname "$0")" && pwd)"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
unset PYTHONHOME PYTHONPATH
exec "$AQUI/{donde}python/bin/python3" "$AQUI/{donde}lanzador.py" "$@"
"""


def construye(sistema: str, salida: Path, con_perfil: list[str]) -> Path:
    print(f"{sistema}:")
    with tempfile.TemporaryDirectory() as t:
        v = version()
        raiz = Path(t) / ("Esclusa.app" if sistema.startswith("mac") else "Esclusa")
        dentro = raiz / "Contents" / "Resources" if sistema.startswith("mac") else raiz
        dentro.mkdir(parents=True)
        pon_python(sistema, dentro)
        pon_bibliotecas(sistema, dentro / "paquetes")
        pon_programa(dentro, con_perfil)
        (dentro / "version.txt").write_text(v + "\n", encoding="utf-8")
        if sistema.startswith("mac"):
            (raiz / "Contents" / "MacOS").mkdir()
            guion = raiz / "Contents" / "MacOS" / "Esclusa"
            guion.write_text(GUION.format(donde="../Resources/"), encoding="utf-8")
            guion.chmod(0o755)
            with (raiz / "Contents" / "Info.plist").open("wb") as f:
                plistlib.dump({"CFBundleName": "Esclusa", "CFBundleDisplayName": "Esclusa",
                               "CFBundleIdentifier": "eu.esclusa.programa", "CFBundleExecutable": "Esclusa",
                               "CFBundlePackageType": "APPL", "CFBundleVersion": v, "CFBundleShortVersionString": v,
                               "LSMinimumSystemVersion": "11.0", "NSHighResolutionCapable": True}, f)
        elif sistema == "windows":
            pon_exe(raiz)
        else:
            guion = raiz / "esclusa"
            guion.write_text(GUION.format(donde=""), encoding="utf-8")
            guion.chmod(0o755)
        salida.mkdir(parents=True, exist_ok=True)
        zip_ = salida / f"Esclusa-{sistema}-{v}.zip"
        zip_.unlink(missing_ok=True)
        comprime(raiz, zip_)
    print(f"  {zip_}  ({zip_.stat().st_size / 1e6:.0f} MB)  SHA-256 {hashlib.sha256(zip_.read_bytes()).hexdigest()}")
    return zip_


def pon_exe(raiz: Path) -> None:
    """`Esclusa.exe` sin compilar: el lanzador que usa pip para sus programas de Windows (distlib, licencia PSF) con
    nuestra orden detrás. `<launcher_dir>` es la carpeta del propio .exe, así que funciona donde se descomprima."""
    import io

    import pip._vendor.distlib as distlib

    lanzador = Path(distlib.__file__).parent / "w64.exe"
    if not lanzador.is_file():  # Debian y Ubuntu lo quitan de su pip
        raise SystemExit("Falta w64.exe en este pip. Usa un Python de python.org o de Homebrew.")
    orden = io.BytesIO()
    with zipfile.ZipFile(orden, "w") as z:
        z.writestr("__main__.py", "import os, runpy, sys\n"
                   "aqui = os.path.dirname(os.path.abspath(sys.argv[0]))\n"
                   "sys.path.insert(0, aqui)\n"
                   "runpy.run_path(os.path.join(aqui, 'lanzador.py'), run_name='__main__')\n")
    (raiz / "Esclusa.exe").write_bytes(lanzador.read_bytes() + b"#!<launcher_dir>\\python\\pythonw.exe -s\r\n"
                                       + orden.getvalue())
    # Por si un antivirus no deja abrir el .exe
    (raiz / "Abrir Esclusa (si el otro no funciona).bat").write_bytes(
        b'@echo off\r\ncd /d "%~dp0"\r\nstart "" python\\pythonw.exe -s lanzador.py\r\n')


def de_este_ordenador() -> str:
    if sys.platform == "darwin":
        if platform.machine() != "arm64":
            raise SystemExit("Este Mac es de Intel y para esos no hay paquete. Di qué construir: mac, windows o linux.")
        return "mac"
    return "windows" if sys.platform == "win32" else "linux"


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("sistemas", nargs="*", metavar="sistema", help=", ".join(SISTEMAS))
    a.add_argument("--salida", type=Path, default=Path.home() / "Downloads")
    a.add_argument("--con-perfil", action="append", default=[], metavar="SECTOR")
    o = a.parse_args()
    malos = set(o.sistemas) - set(SISTEMAS)
    if malos:
        a.error(f"no conozco {', '.join(malos)}. Hay: {', '.join(SISTEMAS)}")
    for s in o.sistemas or [de_este_ordenador()]:
        construye(s, o.salida, o.con_perfil)


if __name__ == "__main__":
    main()
