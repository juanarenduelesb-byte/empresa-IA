"""Repaso del 26/12/2026: si se corta la wifi justo al guardar, repetirlo no lo guarda dos veces, y quien tarda media
hora en escribir no pierde lo escrito. Todo inventado."""

import asyncio
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from centros import app as app_mod
from centros.repeticiones import RECUERDA_S, UnaVez
from test_centros_api import Reloj, centro, cliente_http, conn, entrar, reloj  # noqa: F401

NUMERO = "0123456789abcdef0123456789abcdef"
OTRO = NUMERO[::-1]
CLIENTE = {"nombre": "Cliente", "apellidos": "Inventado de Prueba"}


def _cuantos(conn):  # noqa: F811
    return conn.execute("SELECT COUNT(*) FROM cliente WHERE apellidos = ?", (CLIENTE["apellidos"],)).fetchone()[0]


def _crea(http, cab, numero):
    return http.post("/api/clientes", json=CLIENTE, headers={**cab, "X-Peticion": numero})


def test_repetir_lo_que_se_quedo_sin_respuesta_no_lo_guarda_dos_veces(centro, conn):  # noqa: F811
    http, ids = centro
    cab = entrar(http, ids, "Recepción Demo")
    primera, segunda = _crea(http, cab, NUMERO), _crea(http, cab, NUMERO)
    assert primera.status_code == segunda.status_code == 201 and primera.json() == segunda.json()
    assert segunda.headers["content-type"] == primera.headers["content-type"]
    assert _cuantos(conn) == 1
    assert _crea(http, cab, OTRO).status_code == 201 and _cuantos(conn) == 2  # otro número es otro cambio


def test_lo_recordado_solo_vuelve_a_la_misma_sesion_y_mientras_dura(centro, conn, reloj):  # noqa: F811
    http, ids = centro
    una, otra = entrar(http, ids, "Recepción Demo"), entrar(http, ids, "Admin Demo")
    _crea(http, una, NUMERO)
    assert _crea(http, otra, NUMERO).status_code == 201 and _cuantos(conn) == 2
    reloj.t += RECUERDA_S + 1
    assert _crea(http, una, NUMERO).status_code == 201 and _cuantos(conn) == 3
    http.delete("/api/sesion", headers=una)
    assert _crea(http, una, NUMERO).status_code == 401 and _crea(http, {}, NUMERO).status_code == 401


def test_quien_sigue_escribiendo_no_pierde_la_sesion(centro, reloj):  # noqa: F811
    """La pantalla no se cerraba porque veía teclear, pero el programa solo contaba peticiones: a los treinta minutos de
    escribir una nota, guardar daba «la sesión ha caducado» y se perdía todo."""
    http, ids = centro
    cab = entrar(http, ids, "Profesional Uno")
    for _ in range(4):
        reloj.t += app_mod.INACTIVIDAD_S * 0.8
        assert http.get("/api/catalogo", headers=cab).status_code == 200
    reloj.t += app_mod.INACTIVIDAD_S + 1
    assert http.get("/api/catalogo", headers=cab).status_code == 401
    app = (Path(app_mod.__file__).parent / "web" / "app.js").read_text("utf-8")
    vigila = app[app.index("function vigilaInactividad("):app.index("let loEscrito")]
    assert 'api("GET", "/api/catalogo")' in vigila and "limite / 6" in vigila


# --- El corte de verdad: quien lo pidió ya no está -----------------------------------------------------------


class _Programa:
    def __init__(self, estado=201):
        self.veces, self.estado, self.sigue = 0, estado, asyncio.Event()

    async def __call__(self, scope, receive, send):
        assert (await receive())["body"] == b"{}"
        self.veces += 1
        await self.sigue.wait()
        await send({"type": "http.response.start", "status": self.estado, "headers": []})
        await send({"type": "http.response.body", "body": b"hecho %d" % self.veces})


async def _pide(capa, numero=NUMERO, trozos=({"type": "http.request", "body": b"{}"},)):
    faltan, salida = list(trozos), []

    async def recibe():
        return faltan.pop(0)

    async def manda(m):
        salida.append(m)

    cabeceras = [(b"authorization", b"Bearer t"), (b"x-peticion", numero.encode())]
    await capa({"type": "http", "method": "POST", "path": "/api/cobros", "headers": cabeceras}, recibe, manda)
    return b"".join(m.get("body", b"") for m in salida)


def _capa(programa, reloj=None):  # noqa: F811
    return UnaVez(programa, viva=lambda t: t == "t", reloj=reloj or Reloj())


def test_si_quien_lo_pidio_se_va_termina_y_su_respuesta_le_espera():
    async def prueba():
        programa = _Programa()
        capa = _capa(programa)
        primera = asyncio.create_task(_pide(capa))
        await asyncio.sleep(0.01)
        primera.cancel()
        with pytest.raises(asyncio.CancelledError):
            await primera
        repetida = asyncio.create_task(_pide(capa))  # vuelve a pulsar cuando la primera aún no ha acabado
        await asyncio.sleep(0.01)
        programa.sigue.set()
        assert await repetida == b"hecho 1" == await _pide(capa)
        assert programa.veces == 1 and not capa.en_marcha

    asyncio.run(prueba())


def test_un_fallo_interno_no_se_recuerda_y_un_envio_a_medias_no_se_hace():
    async def prueba():
        programa = _Programa(estado=500)
        programa.sigue.set()
        capa = _capa(programa)
        assert await _pide(capa) == b"hecho 1" and await _pide(capa) == b"hecho 2"
        a_medias = ({"type": "http.request", "body": b"{", "more_body": True}, {"type": "http.disconnect"})
        assert await _pide(capa, OTRO, a_medias) == b"" and programa.veces == 2

    asyncio.run(prueba())


def test_no_recuerda_mas_de_la_cuenta():
    async def prueba():
        programa = _Programa()
        programa.sigue.set()
        capa = _capa(programa)
        for n in range(320):
            await _pide(capa, f"{n:032x}")
        assert len(capa.hechas) <= 301

    asyncio.run(prueba())


@pytest.mark.skipif(not shutil.which("node"), reason="sin Node no se puede ejecutar la pantalla")
def test_la_pantalla_repite_el_numero_solo_si_no_hubo_respuesta():
    app = (Path(app_mod.__file__).parent / "web" / "app.js").read_text("utf-8")
    desde = app.index("async function api(")
    codigo = "const estado = { token: 't' }, salirSesion = () => {}, apartaLoEscrito = () => {};\n" \
        + app[desde:app.index("// Envuelve una acción", desde)] + """
    const vistos = []; let pasa = "bien";
    globalThis.fetch = async (ruta, o) => {
      vistos.push(o.headers["X-Peticion"] || null);
      if (pasa === "corte") throw new TypeError("Failed to fetch");
      const json = async () => { if (pasa === "a medias") throw new TypeError("network error"); return {}; };
      return { ok: true, status: 201, json };
    };
    const pide = (como, metodo = "POST", cuerpo = { a: 1 }) => {
      pasa = como; return api(metodo, "/api/x", cuerpo).catch((e) => e.message);
    };
    (async () => {
      await pide("bien"); await pide("bien");                          // dos cambios iguales y seguidos: son dos
      const m = await pide("corte"); await pide("a medias"); await pide("bien");  // el mismo, hasta que hay respuesta
      await pide("bien");                                              // y otro, después
      await pide("corte"); await pide("bien", "POST", { a: 2 });       // corregido antes de repetir: es otro
      await pide("corte", "GET", undefined);
      console.log(JSON.stringify([vistos, m]));
    })();
    """
    r = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, timeout=60, check=True)
    v, mensaje = json.loads(r.stdout)
    assert v[2] == v[3] == v[4] and v[8] is None
    assert len({*v[:3], *v[5:8]}) == 6
    assert "no se guardará dos veces" in mensaje
