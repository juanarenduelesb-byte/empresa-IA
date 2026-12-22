"""Arranca la demo de Concesionario con el perfil **preparado y sin activar** (`../perfil.json`), para mirar pantallas
y hacer el recorrido. No lo activa en el programa: usa una copia de la carpeta de perfiles en un sitio temporal.

    python3 servicios/oficios/concesionario/auditoria/servidor.py 8765

Cuando Juan apruebe activar el perfil (docs/21, «Pendiente de tu aprobación»), basta con
`python3 -m centros --demo --sector concesionario`.
"""
import shutil
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(RAIZ / "servicios" / "clinicas-y-centros" / "programa"))

import uvicorn  # noqa: E402
from centros import app, db, demo, perfiles  # noqa: E402

puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
with tempfile.TemporaryDirectory() as tmp:
    aparte = Path(tmp) / "perfiles"
    shutil.copytree(perfiles.CARPETA_PERFILES, aparte)
    shutil.copy(RAIZ / "servicios" / "oficios" / "concesionario" / "perfil.json", aparte / "concesionario.json")
    perfiles.CARPETA_PERFILES = aparte
    conn = db.abrir(":memory:", hilos=True)
    archivos = Path(tmp) / "archivos"
    demo.crear_demo_completa(conn, "concesionario", carpeta_archivos=archivos)
    uvicorn.run(app.crear_app(conn, carpeta_archivos=archivos), host="127.0.0.1", port=puerto, log_level="warning")
