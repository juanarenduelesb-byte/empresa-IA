"""Guardar una sola vez aunque la respuesta se pierda (repaso del 26/12/2026).

En una tablet, la wifi puede cortarse cuando el programa ya ha cobrado o guardado pero la respuesta aún no ha llegado.
La pantalla dice que no hay conexión, la persona vuelve a pulsar y el cobro entraba dos veces. Ahora la pantalla manda
con cada cambio un número al azar y, si no le llega la respuesta, lo repite con el mismo número: el programa ve que ya
lo hizo y contesta lo que contestó, sin hacerlo otra vez.

Se guarda en memoria, pocos minutos, y solo se le devuelve a la misma sesión.
"""

from __future__ import annotations

import asyncio
import re
import time
from collections import OrderedDict
from collections.abc import Callable

CABECERA = b"x-peticion"
RECUERDA_S = 15 * 60  # más que lo que la pantalla repite el mismo número (10 minutos, `api` en app.js)
CUANTAS = 300
MAX_BYTES = 1024 * 1024
_NUMERO = re.compile(rb"^[0-9a-f-]{16,64}$")


class UnaVez:
    """Middleware ASGI. Va por fuera de todo: guarda la respuesta entera, con sus cabeceras."""

    def __init__(self, app, viva: Callable[[str], bool], reloj: Callable[[], float] = time.monotonic):
        self.app, self.viva, self.reloj = app, viva, reloj
        self.hechas: OrderedDict[tuple, tuple[float, list]] = OrderedDict()
        self.en_marcha: dict[tuple, asyncio.Task] = {}

    async def __call__(self, scope, receive, send):
        clave = self._clave(scope)
        if clave is None:
            return await self.app(scope, receive, send)
        self._olvida()
        if clave in self.hechas:
            mensajes = self.hechas[clave][1]
        else:
            tarea = self.en_marcha.get(clave)
            if tarea is None:
                cuerpo = await _lee(receive)
                if cuerpo is None:  # se cortó antes de llegar entera: no se hace nada
                    return None
                tarea = self.en_marcha[clave] = asyncio.create_task(self._hace(clave, scope, cuerpo))
            # `shield`: si quien lo pidió se va, lo empezado termina y su respuesta queda para cuando lo repita.
            mensajes = await asyncio.shield(tarea)
        for m in mensajes:
            await send(m)
        return None

    def _clave(self, scope) -> tuple | None:
        if scope["type"] != "http" or scope["method"] in ("GET", "HEAD", "OPTIONS"):
            return None
        cabeceras = dict(scope["headers"])
        numero, sesion = cabeceras.get(CABECERA, b""), cabeceras.get(b"authorization", b"")
        if not _NUMERO.match(numero) or not self.viva(sesion.decode("latin-1").removeprefix("Bearer ").strip()):
            return None  # sin sesión no hay nada que recordar ni que devolver: la ruta dirá que hay que entrar
        return sesion, scope["method"], scope["path"], numero

    async def _hace(self, clave: tuple, scope, cuerpo: bytes) -> list:
        mensajes: list = []
        entregado = False

        async def recibe():
            nonlocal entregado
            if entregado:
                await asyncio.Event().wait()  # no hay más: quien escucha si se ha cortado, espera
            entregado = True
            return {"type": "http.request", "body": cuerpo, "more_body": False}

        async def manda(m):
            mensajes.append(m)

        try:
            await self.app(scope, recibe, manda)
            ocupa = sum(len(m.get("body", b"")) for m in mensajes)
            if mensajes and mensajes[0]["status"] < 500 and ocupa <= MAX_BYTES:
                self.hechas[clave] = (self.reloj(), mensajes)
            return mensajes
        finally:
            self.en_marcha.pop(clave, None)

    def _olvida(self) -> None:
        limite = self.reloj() - RECUERDA_S
        while self.hechas and (len(self.hechas) > CUANTAS or next(iter(self.hechas.values()))[0] < limite):
            self.hechas.popitem(last=False)


async def _lee(receive) -> bytes | None:
    trozos = []
    while True:
        m = await receive()
        if m["type"] == "http.disconnect":
            return None
        trozos.append(m.get("body", b""))
        if not m.get("more_body"):
            return b"".join(trozos)
