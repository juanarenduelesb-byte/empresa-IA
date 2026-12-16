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
  echo ""; echo "¿Qué demo abro?  1) Peluquería   2) Estética   3) Dental   4) Fisio   5) Psicología   6) Nutrición   7) Veterinaria   8) Fit   9) Taller   10) Alojamientos   11) Reformas   (Enter = peluquería)"
  read -r -t 20 OPCION || true
  case "$OPCION" in 2) SECTOR=estetica ;; 3) SECTOR=dental ;; 4) SECTOR=fisio ;; 5) SECTOR=psicologia ;; 6) SECTOR=nutricion ;; 7) SECTOR=veterinaria ;; 8) SECTOR=fit ;; 9) SECTOR=taller ;; 10) SECTOR=alojamientos ;; 11) SECTOR=reformas ;; *) SECTOR=peluqueria ;; esac
fi
RED=""
echo ""; echo "¿También en tablets y móviles por la wifi (solo en una wifi privada)?  s) sí   (Enter = solo este ordenador)"
read -r -t 20 WIFI || true
ESQUEMA="http"
case "$WIFI" in s|S|si|sí|Sí) RED="--red"; ESQUEMA="https"; echo "En la tablet: Gestión › Tablets y móviles tiene los códigos QR (primero la autoridad del centro, para HTTPS; luego entrar)." ;; esac
echo ""
echo "Abriendo la demo de $SECTOR. Entra como Sara Pons (PIN 3691) o Laura Méndez (PIN 2580)."
( sleep 3; open "$ESQUEMA://127.0.0.1:8765/" ) &
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector "$SECTOR" $RED
