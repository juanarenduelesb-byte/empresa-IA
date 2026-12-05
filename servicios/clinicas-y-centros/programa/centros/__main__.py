"""Arranque del programa: `python -m centros [--demo] [--red] [--puerto N] [--base archivo]`.

Por defecto escucha solo en este ordenador (127.0.0.1). Con `--red` escucha en la red local para que las
tablets y móviles del centro entren por la wifi; entonces el tráfico va sin cifrar (HTTP), así que solo debe
usarse en una wifi privada del centro (ver README).
"""

from __future__ import annotations

import argparse
import socket
import sys
import tempfile
from pathlib import Path

from . import copias, db, demo, perfiles
from .app import crear_app, programar_avisos, programar_copias

PUERTO = 8765


def host_para(red: bool) -> str:
    return "0.0.0.0" if red else "127.0.0.1"


def ip_local() -> str | None:
    """IP de este ordenador en la red local (sin enviar nada: un socket UDP no manda paquetes al conectarse)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))  # dirección de documentación (RFC 5737), no se contacta
            return s.getsockname()[0]
    except OSError:
        return None


def carpeta_archivos(base: Path) -> Path:
    """Fotos y documentos de las fichas, en una carpeta junto a la base: `centro.sqlite` → `centro-archivos/`."""
    return base.with_name(f"{base.stem}-archivos")


def argumentos(args: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m centros", description="Programa de gestión de centros (pruebas).")
    p.add_argument("--demo", action="store_true", help="arranca con un centro inventado en una base temporal")
    p.add_argument("--sector", default="peluqueria", choices=perfiles.sectores(), help="sector de la demo")
    p.add_argument("--red", action="store_true", help="escuchar en la red local (tablets por la wifi)")
    p.add_argument("--puerto", type=int, default=PUERTO)
    p.add_argument("--base", type=Path, default=Path("centro.sqlite"), help="archivo de la base (sin --demo)")
    return p.parse_args(args)


def main(args: list[str] | None = None) -> int:
    a = argumentos(args)
    if a.demo:
        ruta = Path(tempfile.mkdtemp(prefix="centros-demo-")) / "demo.sqlite"
        archivos = ruta.parent / "archivos"
        conn = db.abrir(ruta, hilos=True)
        r = demo.crear_demo_completa(conn, a.sector, carpeta_archivos=archivos)
        print(f"Demo de {r['sector']} con datos inventados en {ruta}")
        print(f"{r['clientes']} clientes y {r['citas']} citas inventadas; hoy es el {r['dia']}. Personas y PIN:")
        for nombre, rol, pin in r["equipo"]:
            print(f"  {nombre:<18} {rol:<12} PIN {pin}")
    else:
        previa = copias.antes_de_actualizar(a.base)  # antes de migrar, por si la actualización sale mal
        if previa:
            print(f"Copia antes de actualizar: {previa['nombre']}")
        conn = db.abrir(a.base, hilos=True)
        archivos = carpeta_archivos(a.base)
        print(f"Base del centro: {a.base.resolve()}")
        print(f"Fotos y documentos de las fichas: {archivos.resolve()}")
    host = host_para(a.red)
    print(f"Abre http://127.0.0.1:{a.puerto}/ en este ordenador.")
    direccion = None
    if a.red:
        ip = ip_local()
        direccion = f"http://{ip}:{a.puerto}/" if ip else None
        print(f"En tablets y móviles de la misma wifi: http://{ip or 'IP-DE-ESTE-ORDENADOR'}:{a.puerto}/")
        print("O en Gestión › Tablets y móviles, apunta con la cámara de la tablet al código QR.")
        print("Aviso: en la red local el tráfico va sin cifrar. Úsalo solo en la wifi privada del centro.")
    import uvicorn

    app = crear_app(conn, carpeta_archivos=archivos, direccion_red=direccion)
    programar_avisos(app)  # los avisos del día se preparan solos (y los de correo salen en modo de prueba)
    programar_copias(app)  # copia de cada noche a la carpeta elegida en Gestión › Copias (la demo, junto a su base)
    uvicorn.run(app, host=host, port=a.puerto, log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main())
