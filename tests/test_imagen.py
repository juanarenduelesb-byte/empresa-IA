"""Q7: la imagen de Docker lleva todos los archivos que lee la API. Sin construirla: el paquete, fuera del repositorio,
y al lado solo lo que copia el Dockerfile. Antes faltaba `dominio.json` y no se veía el catálogo de capacidades."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CODIGO = """
import varios.api.app
from varios.procesos.capacidades import catalogo
from varios.procesos.definiciones import cargar_definicion
from varios.seguros.apertura import dominio
from varios.seguros.extraccion import simulado_de_casos
assert catalogo() and dominio() and cargar_definicion("apertura-siniestro") and simulado_de_casos()
print(varios.__file__)
"""


def test_la_api_arranca_solo_con_lo_que_copia_el_dockerfile(tmp_path):
    app, lib = tmp_path / "app", tmp_path / "a" / "b" / "lib"
    shutil.copytree(RAIZ / "src" / "varios", lib / "varios", ignore=shutil.ignore_patterns("__pycache__"))
    for origen, destino in re.findall(r"^COPY (\S+) (\S+)$", (RAIZ / "Dockerfile").read_text("utf-8"), re.M):
        if (RAIZ / origen).is_dir() and origen != "oficina":
            shutil.copytree(RAIZ / origen, app / destino)
    entorno = {k: v for k, v in os.environ.items() if not k.startswith("VARIOS_")} | {"PYTHONPATH": str(lib)}
    r = subprocess.run([sys.executable, "-c", CODIGO], cwd=app, env=entorno, capture_output=True, text=True,
                       timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    assert str(lib) in r.stdout  # la copia, no el repositorio


def test_la_api_no_corre_como_root_ni_con_la_cuenta_del_administrador():
    """24/12, probado con Docker: un fallo de la API no da permisos de root en el contenedor ni la contraseña que se
    salta la separación entre clientes. Las migraciones, que sí la necesitan, van antes."""
    lineas = (RAIZ / "Dockerfile").read_text("utf-8").splitlines()
    usuario = [x for x in lineas if x.startswith("USER ")]
    assert usuario and usuario[-1].split()[1] not in ("root", "0")
    arranque = next(x for x in lineas if x.startswith("CMD "))
    assert lineas.index(usuario[-1]) < lineas.index(arranque)
    assert re.search(r"alembic upgrade head && exec env -u VARIOS_DATABASE_URL_ADMIN uvicorn", arranque)
