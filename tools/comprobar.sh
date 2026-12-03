#!/usr/bin/env bash
# Comprobaciones antes de subir (las mismas que CI). Sale con error si algo falla.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/negocio_texto.py --check
python3 tools/brain_build.py oficina/brain.json >/dev/null
ruff check src migrations tests tools/pg_local.py servicios/clinicas-y-centros/programa
# Sin PostgreSQL, las pruebas de base de datos fallan en vez de saltarse (repaso del 28/11).
VARIOS_EXIGIR_POSTGRES=1 python3 -m pytest -q
python3 tools/check_repo.py
python3 tools/org_gen.py --check
python3 tools/agentes_gen.py --check
echo "Todo en verde."
