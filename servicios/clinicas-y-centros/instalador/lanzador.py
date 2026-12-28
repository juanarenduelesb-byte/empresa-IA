"""Lo que se abre con doble clic en el ordenador del cliente (N1): enciende el programa, abre el navegador y enseña una
ventana pequeña que dice que está encendido y sirve para apagarlo. Sin terminal.

- **Los datos van aparte del programa**, en la carpeta de datos del usuario. Actualizar es cambiar la carpeta del
  programa por la nueva; los datos no se tocan.
- **Dos puertas:** este ordenador entra por http://127.0.0.1 (no sale del ordenador, así que el navegador no avisa de
  nada) y, solo si se marca en la ventana, las tablets entran por la wifi con HTTPS y la autoridad del centro (D-042).
- **Abrirlo dos veces no enciende dos programas:** la segunda vez abre el navegador en el que ya está encendido. Si el
  primero aún está arrancando (dos dobles clics seguidos), el segundo lo espera: nunca abren la base los dos a la vez.
- Lo que saldría por la terminal va a `registro.txt`, para quien dé soporte. Ahí no se escribe la clave de las copias.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import signal
import socket
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
import webbrowser
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
for sitio in (AQUI / "paquetes", AQUI / "programa", AQUI.parent / "programa"):  # el último, en el repositorio
    if sitio.is_dir():
        sys.path.insert(0, str(sitio))

PUERTO = 8765  # el de este ordenador; el de la wifi es el siguiente
MAX_REGISTRO = 2_000_000
ESPERA = 90  # segundos a que acabe de encenderse el otro; actualizar una base de años o un antivirus tardan


def carpeta_de_datos() -> Path:
    propia = os.environ.get("ESCLUSA_DATOS")
    if propia:
        return Path(propia)
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Esclusa"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Esclusa"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "esclusa"


def ya_encendido(puerto: int) -> bool:
    """¿Contesta ahí nuestro programa? Otro programa en ese puerto no vale."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/api/estado", timeout=2) as r:
            return "sectores" in json.loads(r.read())
    except (OSError, ValueError):
        return False


def libre(puerto: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if sys.platform != "win32":  # en Windows, REUSEADDR deja usar un puerto ocupado
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, puerto))
            return True
        except OSError:
            return False


def _bloquea(f) -> None:
    if sys.platform == "win32":
        import msvcrt

        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)


def reserva(datos: Path):
    """El turno para usar estos datos, o None si lo tiene otro. Lo guarda el sistema: si el programa se cae o se va la
    luz, se suelta solo. Se tiene hasta apagar."""
    f = (datos / "en-uso").open("a+b")
    try:
        _bloquea(f)
    except OSError:  # el número del error cambia de un sistema a otro: se mira si este disco sabe dar turnos
        try:
            with tempfile.TemporaryFile(dir=datos) as prueba:
                _bloquea(prueba)
        except OSError:
            traceback.print_exc()  # una carpeta de red, por ejemplo: mejor abrir que no abrir
            return f
        f.close()
        return None
    return f


def espera_turno(datos: Path, puerto: int):
    """El turno, o None si en ese rato el otro ya se ha encendido. Repaso de N1: dos dobles clics seguidos actualizaban
    la base a la vez, y salía «no se ha abierto» cuando sí se había abierto."""
    limite = time.monotonic() + ESPERA
    while True:
        turno = reserva(datos)
        if turno is not None or ya_encendido(puerto):
            return turno
        if time.monotonic() > limite:
            raise RuntimeError("Esclusa ya se está abriendo y tarda más de lo normal. Espera un par de minutos; si no "
                               "sale, reinicia el ordenador y vuelve a abrirla.")
        time.sleep(0.5)


class Programa:
    """El programa encendido: la base, la app y sus dos servidores en un hilo."""

    def __init__(self, datos: Path, puerto: int = PUERTO):
        from centros import copias, db
        from centros.__main__ import carpeta_archivos
        from centros.app import crear_app, programar_avisos, programar_copias

        datos.mkdir(parents=True, exist_ok=True)
        if sys.platform != "win32":
            datos.chmod(0o700)
        self.datos, self.base, self.puerto = datos, datos / "centro.sqlite", puerto
        previa = copias.antes_de_actualizar(self.base)
        if previa:
            print(f"Copia antes de actualizar: {previa['nombre']}")
        self.conn = db.abrir(self.base, hilos=True)
        self.app = crear_app(self.conn, carpeta_archivos=carpeta_archivos(self.base))
        programar_avisos(self.app)
        programar_copias(self.app)
        self.bucle = asyncio.new_event_loop()
        self.hilo = threading.Thread(target=self.bucle.run_forever, name="servidor", daemon=True)
        self.hilo.start()
        self.servidores: dict[str, tuple] = {}
        self._enciende("aqui", "127.0.0.1", puerto)

    @property
    def direccion(self) -> str:
        return f"http://127.0.0.1:{self.puerto}/"

    def _enciende(self, cual: str, host: str, puerto: int, **tls) -> None:
        import uvicorn

        servidor = uvicorn.Server(uvicorn.Config(self.app, host=host, port=puerto, log_level="warning", **tls))
        servidor.install_signal_handlers = lambda: None
        tarea = asyncio.run_coroutine_threadsafe(self._sirve(servidor), self.bucle)
        for _ in range(100):
            if servidor.started:
                self.servidores[cual] = (servidor, tarea)
                return
            if tarea.done():
                break
            threading.Event().wait(0.1)
        servidor.should_exit = True
        raise RuntimeError(f"No se ha podido encender en el puerto {puerto}: lo está usando otro programa.")

    @staticmethod
    async def _sirve(servidor) -> None:
        try:
            await servidor.serve()
        except SystemExit:  # uvicorn sale así si el puerto está ocupado; aquí no puede tumbar el programa
            pass

    def _apaga(self, cual: str) -> None:
        servidor, tarea = self.servidores.pop(cual)
        servidor.should_exit = True
        try:
            tarea.result(timeout=8)
        except Exception:  # noqa: BLE001  (se está cerrando: una petición colgada no lo impide)
            servidor.force_exit = True

    @property
    def tablets(self) -> str | None:
        return self.app.state.direccion_red

    def pon_tablets(self, si: bool) -> str | None:
        """Abre o cierra la puerta de la wifi. Devuelve la dirección, o None si está cerrada."""
        from centros import certificados
        from centros.__main__ import ip_local

        if "wifi" in self.servidores:
            self._apaga("wifi")
        self.app.state.direccion_red = self.app.state.autoridad = None
        if not si:
            return None
        ip = ip_local()
        if not ip:
            raise RuntimeError("Este ordenador no está conectado a ninguna wifi ni red.")
        with self.app.state.centros.candado:
            fila = self.conn.execute("SELECT nombre FROM centro").fetchone()
        tls = certificados.preparar(self.base, fila[0] if fila else "el centro", ip)
        self._enciende("wifi", "0.0.0.0", self.puerto + 1,
                       ssl_certfile=str(tls["certificado"]), ssl_keyfile=str(tls["clave"]))
        self.app.state.autoridad = tls["autoridad"]
        self.app.state.direccion_red = f"https://{ip}:{self.puerto + 1}/"
        return self.tablets

    def apaga(self) -> None:
        for cual in list(self.servidores):
            self._apaga(cual)
        with self.app.state.centros.candado:  # espera a que acabe lo que se esté guardando
            self.conn.close()
        self.bucle.call_soon_threadsafe(self.bucle.stop)


# --- Lo que recuerda la ventana -----------------------------------------------------------------------------------


def lee_ajustes(datos: Path) -> dict:
    try:
        a = json.loads((datos / "ajustes.json").read_text(encoding="utf-8"))
        return a if isinstance(a, dict) else {}
    except (OSError, ValueError):
        return {}


def guarda_ajustes(datos: Path, **cambios) -> None:
    nuevo = datos / "ajustes.json.nuevo"
    nuevo.write_text(json.dumps({**lee_ajustes(datos), **cambios}), encoding="utf-8")
    nuevo.replace(datos / "ajustes.json")


# --- Ventana ------------------------------------------------------------------------------------------------------

FONDO, TEXTO, TENUE, ACENTO, MAL = "#EDF2F3", "#0C1416", "#56646A", "#0A6B76", "#B83232"


def ventana(p: Programa) -> None:
    import tkinter as tk
    from tkinter import messagebox

    v = tk.Tk()
    v.title("Esclusa")
    v.configure(bg=FONDO, padx=28, pady=22)
    v.resizable(False, False)
    letra = "Segoe UI" if sys.platform == "win32" else "Helvetica"

    def texto(t="", tam=12, color=TEXTO, negrita=False, arriba=0):
        e = tk.Label(v, text=t, bg=FONDO, fg=color, justify="left", anchor="w", wraplength=400,
                     font=(letra, tam, "bold" if negrita else "normal"))
        e.pack(fill="x", pady=(arriba, 0))
        return e

    def boton(padre, t, orden, principal=False):
        # En el Mac los botones del sistema no admiten color de fondo: se deja el suyo, que se lee bien
        color = {} if sys.platform == "darwin" else {
            "bg": ACENTO if principal else "#FFFFFF", "fg": "#FFFFFF" if principal else TEXTO, "relief": "flat",
            "activebackground": "#085660" if principal else "#E3F0F1", "bd": 0,
            "activeforeground": "#FFFFFF" if principal else TEXTO}
        b = tk.Button(padre, text=t, command=orden, font=(letra, 12), padx=16, pady=8, **color)
        b.pack(side="left", padx=(0, 10))
        return b

    texto("Esclusa está encendido", 17, negrita=True)
    texto("Deja esta ventana abierta mientras trabajas; la puedes minimizar. Si la cierras, el programa se apaga.",
          color=TENUE, arriba=4)
    fila = tk.Frame(v, bg=FONDO)
    fila.pack(fill="x", pady=(16, 0))
    boton(fila, "Abrir el programa", lambda: webbrowser.open(p.direccion), principal=True).focus_set()

    def cierra():
        if messagebox.askokcancel("Apagar Esclusa", "Se apaga en este ordenador y en las tablets. Lo guardado no se "
                                  "pierde.\n\n¿Apagarlo?", parent=v):
            v.destroy()

    boton(fila, "Apagar", cierra)
    marca = tk.BooleanVar(value=False)
    aviso = texto("", 11, TENUE)

    def cambia_tablets(avisa=True):
        try:
            d = p.pon_tablets(marca.get())
            aviso.configure(fg=TENUE, text="" if not d else f"Las tablets entran por {d}\nEl código para la cámara "
                            "está en Gestión › Tablets y móviles. Solo en tu wifi, nunca en una abierta.")
            guarda_ajustes(p.datos, tablets=marca.get())
        except Exception as e:  # noqa: BLE001  (se dice en la ventana; aquí sigue abierto)
            traceback.print_exc()
            marca.set(False)
            aviso.configure(fg=MAL, text=f"No se han podido encender las tablets. {e}")

    casilla = tk.Checkbutton(v, text="Usarlo también en tablets y móviles de esta wifi", variable=marca,
                             command=cambia_tablets, bg=FONDO, fg=TEXTO, activebackground=FONDO, font=(letra, 12),
                             anchor="w", highlightthickness=0, selectcolor="#FFFFFF")
    casilla.pack(fill="x", pady=(18, 0), before=aviso)
    texto(f"Los datos están en {p.datos}", 10, TENUE, arriba=14)
    v.protocol("WM_DELETE_WINDOW", cierra)
    if sys.platform == "darwin":
        v.createcommand("::tk::mac::Quit", cierra)
        v.createcommand("::tk::mac::ReopenApplication", lambda: (v.deiconify(), webbrowser.open(p.direccion)))
    if lee_ajustes(p.datos).get("tablets"):
        marca.set(True)
        v.after(200, cambia_tablets)
    webbrowser.open(p.direccion)
    v.mainloop()


def di_error(mensaje: str) -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox

        raiz = tk.Tk()
        raiz.withdraw()
        messagebox.showerror("Esclusa no se ha abierto", mensaje, parent=raiz)
        raiz.destroy()
    except Exception:  # noqa: BLE001  (sin pantalla, queda en el registro)
        print(mensaje)


def abre_registro(datos: Path) -> None:
    ruta = datos / "registro.txt"
    if ruta.is_file() and ruta.stat().st_size > MAX_REGISTRO:
        ruta.replace(datos / "registro-anterior.txt")
    sys.stdout = sys.stderr = ruta.open("a", encoding="utf-8", buffering=1)
    print(f"\n--- {datetime.now():%d/%m/%Y %H:%M:%S} · {sys.platform} · Python {sys.version.split()[0]}")


def main(args: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description="Enciende Esclusa.")
    a.add_argument("--sin-ventana", action="store_true", help="sin ventana ni navegador (pruebas y soporte)")
    a.add_argument("--tablets", action="store_true", help="con --sin-ventana, abre también la puerta de la wifi")
    a.add_argument("--puerto", type=int, default=PUERTO)
    o = a.parse_args(args)
    datos = carpeta_de_datos()
    try:
        datos.mkdir(parents=True, exist_ok=True)
        if not o.sin_ventana:
            abre_registro(datos)
        turno = None if ya_encendido(o.puerto) else espera_turno(datos, o.puerto)
        if turno is None:
            print("Ya estaba encendido.")
            if not o.sin_ventana:
                webbrowser.open(f"http://127.0.0.1:{o.puerto}/")
            return 0
        if not libre(o.puerto):
            raise RuntimeError(f"Otro programa de este ordenador está usando el puerto {o.puerto}. Ciérralo, o "
                               "reinicia el ordenador, y vuelve a abrir Esclusa.")
        p = Programa(datos, o.puerto)
    except Exception as e:  # noqa: BLE001  (a quien lo usa se le dice en llano; el detalle queda en el registro)
        traceback.print_exc()
        di_error(f"{e}\n\nLos datos siguen en su sitio. Si llamas para pedir ayuda, el detalle está en "
                 f"{datos / 'registro.txt'}")
        return 1
    try:
        if o.sin_ventana:
            signal.signal(signal.SIGTERM, signal.default_int_handler)  # que lo paren también cierra bien la base
            if o.tablets:
                try:
                    print(f"Tablets: {p.pon_tablets(True)}", flush=True)
                except RuntimeError as e:
                    print(f"Sin tablets: {e}", flush=True)
            print(f"Encendido en {p.direccion}", flush=True)
            threading.Event().wait()
        else:
            ventana(p)
    except KeyboardInterrupt:
        pass
    finally:
        p.apaga()
        turno.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
