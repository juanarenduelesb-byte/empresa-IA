"""Arranque del programa: `python -m centros [--demo] [--red] [--puerto N] [--base archivo] [--complemento C]`.

Por defecto escucha solo en este ordenador (127.0.0.1). Con `--red` escucha en la red local para que las
tablets y móviles del centro entren por la wifi; entonces sirve HTTPS con el certificado de la autoridad propia
del centro (D0, D-042; ver `certificados.py`), que cada tablet instala desde el QR de Gestión › Tablets y móviles.
`--sin-https` lo apaga (solo para probar: el tráfico iría sin cifrar).
"""

from __future__ import annotations

import argparse
import socket
import sys
import tempfile
from pathlib import Path

from . import certificados, cifrado, copias, db, demo, perfiles, recepcionista, recepcionista_demo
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
    p.add_argument("--sector", default="peluqueria", choices=perfiles.sectores() + perfiles.en_preparacion(),
                   help="sector de la demo")
    p.add_argument("--red", action="store_true", help="escuchar en la red local (tablets por la wifi), con HTTPS")
    p.add_argument("--sin-https", action="store_true", help="con --red, sin HTTPS (solo para probar)")
    p.add_argument("--puerto", type=int, default=PUERTO)
    p.add_argument("--base", type=Path, default=Path("centro.sqlite"), help="archivo de la base (sin --demo)")
    p.add_argument("--complemento", choices=["recepcionista"],
                   help="pone un complemento en este centro (se queda puesto; hace falta que esté dado de alta)")
    return p.parse_args(args)


def poner_complemento(conn, cual: str | None, es_demo: bool = False) -> None:
    """El recepcionista (C1) va aparte del sector: lo pone quien instala. Antes del alta no se sabe con qué sector."""
    if cual is None:
        return
    fila = conn.execute("SELECT sector FROM centro").fetchone()
    if not fila:
        print("El complemento se pone con el centro ya dado de alta: da el alta y vuelve a arrancar igual.")
        return
    modulos = perfiles.cargar(fila["sector"]).modulos
    recepcionista.poner(conn, modulos)
    if es_demo:
        recepcionista_demo.crear(conn, modulos)
    print("Complemento puesto: Recepcionista (por escrito, sin canal conectado).")


def main(args: list[str] | None = None) -> int:
    a = argumentos(args)
    if a.demo:
        ruta = Path(tempfile.mkdtemp(prefix="centros-demo-")) / "demo.sqlite"
        archivos = ruta.parent / "archivos"
        conn = db.abrir(ruta, hilos=True)
        r = demo.crear_demo_completa(conn, a.sector, carpeta_archivos=archivos)
        print(f"Demo de {r['sector']} con datos inventados en {ruta}")
        print(f"{r['clientes']} clientes y {r['citas']} citas inventadas; hoy es el {r['dia']}. Personas y PIN:")
        roles = perfiles.cargar(r["sector"]).roles.model_dump()  # con el nombre del sector (taller: Mecánico)
        for nombre, rol, pin in r["equipo"]:
            print(f"  {nombre:<18} {roles[rol]:<16} PIN {pin}")
        if r.get("socio_demo"):  # fit: página de reservas de los socios
            s = r["socio_demo"]
            print(f"Página de los socios: /socios · {s['nombre']}: código {s['codigo']}, PIN {s['pin']}")
    else:
        previa = copias.antes_de_actualizar(a.base)  # antes de migrar, por si la actualización sale mal
        if previa:
            print(f"Copia antes de actualizar: {previa['nombre']}")
        nueva = not cifrado.archivo_de_clave(a.base).is_file()
        conn = db.abrir(a.base, hilos=True)
        archivos = carpeta_archivos(a.base)
        clave = cifrado.clave_de_base(a.base)  # se crea al instalar (primer arranque)
        if nueva:
            print("Clave de las copias del centro (imprímela y guárdala fuera del ordenador; también en Gestión ›"
                  " Copias):")
            print(f"  {cifrado.texto_de(clave)}")
        print(f"Base del centro: {a.base.resolve()}")
        print(f"Fotos y documentos de las fichas: {archivos.resolve()}")
    poner_complemento(conn, a.complemento, a.demo)
    host = host_para(a.red)
    https = a.red and not a.sin_https
    tls = {}
    if https:
        ip = ip_local()
        centro = conn.execute("SELECT nombre FROM centro").fetchone()
        base = ruta if a.demo else a.base
        tls = certificados.preparar(base, centro[0] if centro else "el centro", ip)
    esquema = "https" if https else "http"
    print(f"Abre {esquema}://127.0.0.1:{a.puerto}/ en este ordenador.")
    direccion = None
    if a.red:
        ip = ip_local()
        direccion = f"{esquema}://{ip}:{a.puerto}/" if ip else None
        print(f"En tablets y móviles de la misma wifi: {esquema}://{ip or 'IP-DE-ESTE-ORDENADOR'}:{a.puerto}/")
        print("O en Gestión › Tablets y móviles, apunta con la cámara de la tablet al código QR.")
        if https:
            print(f"HTTPS con la autoridad del centro ({tls['autoridad']}): instálala en cada tablet desde el primer"
                  " QR de Gestión › Tablets y móviles, y en este ordenador si el navegador avisa.")
        else:
            print("Aviso: sin HTTPS el tráfico va sin cifrar. Úsalo solo para probar.")
    import uvicorn

    app = crear_app(conn, carpeta_archivos=archivos, direccion_red=direccion,
                    autoridad=tls.get("autoridad"))
    programar_avisos(app)  # los avisos del día se preparan solos (y los de correo salen en modo de prueba)
    programar_copias(app)  # copia de cada noche a la carpeta elegida en Gestión › Copias (la demo, junto a su base)
    ssl = {"ssl_certfile": str(tls["certificado"]), "ssl_keyfile": str(tls["clave"])} if tls else {}
    uvicorn.run(app, host=host, port=a.puerto, log_level="warning", **ssl)
    return 0


if __name__ == "__main__":
    sys.exit(main())
