#!/bin/bash
# Doble clic en el Mac: actualiza el repositorio desde GitHub y abre la demo del programa de centros.
# Datos inventados. Para cerrarlo, cierra esta ventana o pulsa Ctrl+C.
set -e
cd "$(dirname "$0")"
echo "Actualizando desde GitHub…"
if [ -d .git ]; then git pull --ff-only || echo "No se pudo actualizar (¿sin conexión?). Sigo con la versión que tienes."; fi
if [ ! -d .venv ]; then echo "Primera vez: preparando Python (1 o 2 minutos)…"; python3 -m venv .venv; fi
source .venv/bin/activate
pip install -q -e ".[dev]"
SECTOR="${1:-}"
if [ -z "$SECTOR" ]; then
  echo ""; echo "¿Qué demo abro?  1) Peluquería   2) Estética   3) Dental   (Enter = peluquería)"
  read -r -t 20 OPCION || true
  case "$OPCION" in 2) SECTOR=estetica ;; 3) SECTOR=dental ;; *) SECTOR=peluqueria ;; esac
fi
echo ""
echo "Abriendo la demo de $SECTOR. Entra como Sara Pons (PIN 3691) o Laura Méndez (PIN 2580)."
( sleep 3; open "http://127.0.0.1:8765/" ) &
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector "$SECTOR"
