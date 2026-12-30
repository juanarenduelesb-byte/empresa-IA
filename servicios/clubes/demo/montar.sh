#!/usr/bin/env bash
# Junta la demo con Three.js y la letra, que ya están en el repositorio, en la carpeta que se diga.
set -euo pipefail
aqui="$(cd "$(dirname "$0")" && pwd)"; raiz="$(cd "$aqui/../../.." && pwd)"; fuera="${1:?Di la carpeta de salida}"
mkdir -p "$fuera/vendor" "$fuera/fuentes" "$fuera/fotos"
cp "$aqui"/{index.html,estilo.css,app.js,datos.js,escena.js,pistas.js,campo.js,foto.js} "$fuera/"
cp "$aqui"/fotos/*.webp "$fuera/fotos/"
cp "$raiz"/oficina/vendor/three/{three.module.js,LICENSE,addons/environments/RoomEnvironment.js,addons/utils/BufferGeometryUtils.js} "$fuera/vendor/"
cp "$raiz"/servicios/clinicas-y-centros/programa/centros/web/fuentes/{instrument-sans-latin-wght-normal.woff2,OFL-instrument-sans.txt} "$fuera/fuentes/"
