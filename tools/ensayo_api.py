#!/usr/bin/env python3
"""Ensaya la oficina servida por la API (R9): PostgreSQL desechable, migraciones, semilla, los siniestros inventados,
la API y un navegador con un Claude simulado (`ensayo_api.mjs`). Todo inventado; no llama a nadie y no deja nada.

    python3 tools/ensayo_api.py [texto del ensayo que se quiere pasar]
"""

from __future__ import annotations

import json
import os
import secrets
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
GENTE = {"tramitadora": "tramitador@atalaya.invalid", "gerente": "gerente@atalaya.invalid"}


def main() -> int:
    sys.path[:0] = [str(RAIZ / "tools"), str(RAIZ / "src")]
    import pg_local
    from sqlalchemy import create_engine, text

    c = pg_local.arrancar()
    api = None
    try:
        admin = create_engine(c.url(), isolation_level="AUTOCOMMIT")
        with admin.connect() as con:
            con.execute(text("CREATE DATABASE ensayo"))
            con.execute(text("CREATE ROLE varios_app LOGIN"))  # solo en este PostgreSQL desechable, sin contraseña
        admin.dispose()
        entorno = {**os.environ, "VARIOS_DATABASE_URL": c.url("varios_app", "ensayo"), "VARIOS_ENTORNO": "pruebas",
                   "VARIOS_JWT_SECRETO": secrets.token_hex(32), "VARIOS_SINIESTROS_SIMULADOS": "1",
                   "PYTHONPATH": str(RAIZ / "src")}
        con_admin = {**entorno, "VARIOS_DATABASE_URL_ADMIN": c.url(base="ensayo")}
        for orden in (["alembic", "upgrade", "head"], ["varios.db.semilla"], ["varios.seguros.demo"]):
            subprocess.run([sys.executable, "-m", *orden], cwd=RAIZ, env=con_admin, check=True, capture_output=True)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            puerto = s.getsockname()[1]
        api = subprocess.Popen([sys.executable, "-m", "uvicorn", "varios.api.app:app", "--port", str(puerto),
                                "--log-level", "warning"], cwd=RAIZ, env=entorno)
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{puerto}/health", timeout=2)
                break
            except OSError:
                time.sleep(0.2)
        os.environ.update({k: v for k, v in entorno.items() if k.startswith("VARIOS_")})
        from varios.api.identidad import emitir
        from varios.db.semilla import _id

        pases = {k: emitir(_id("usuario", "atalaya", m), _id("cliente", "atalaya")) for k, m in GENTE.items()}
        datos = json.dumps({"url": f"http://127.0.0.1:{puerto}", "pases": pases})
        return subprocess.run(["node", "tools/ensayo_api.mjs", *sys.argv[1:]], cwd=RAIZ,
                              env={**os.environ, "ENSAYO": datos}).returncode
    finally:
        if api:
            api.terminate()
            api.wait()
        c.parar()


if __name__ == "__main__":
    sys.exit(main())
