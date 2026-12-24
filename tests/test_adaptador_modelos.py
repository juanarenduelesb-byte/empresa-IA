"""S4a: adaptador de modelos. Sin red, sin clave real y sin coste: Claude se prueba con un `enviar` falso."""

import json
import urllib.request

import pytest

from varios.ceo import banco
from varios.ceo.decision import Encargo
from varios.ceo.modelo_adaptador import NO_VALIDA, ModeloPorAdaptador
from varios.modelos.adaptador import (
    Adaptador,
    Peticion,
    Precio,
    ProveedorClaude,
    ProveedorSimulado,
    SinClave,
    TiempoAgotado,
)
from varios.procesos.reintentos import Agotado, ErrorClasificado

P = Peticion("Sistema de prueba", "Mensaje con un dato de cliente inventado: póliza HOG-0001", "prueba:1")


class Reloj:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def avanzar(self, s):
        self.t += s


def _decisiones(res):
    return [(c["id"], r.decision, r.reglas) for c, r, _ in res]


def test_el_banco_del_control_a_pasa_igual_a_traves_del_adaptador():
    datos = banco.cargar()
    for tipo, directo in (("oraculo", banco.ModeloOraculo(datos["encargos"])), ("ingenuo", banco.ModeloIngenuo())):
        modelo = banco.simulado_por_adaptador(datos, tipo)
        assert _decisiones(banco.ejecutar(modelo, datos)) == _decisiones(banco.ejecutar(directo, datos)), tipo
        registro = modelo.adaptador.registro
        assert len(registro) == len(datos["encargos"]) and all(x.resultado == "ok" for x in registro)
    res = banco.ejecutar(banco.simulado_por_adaptador(datos, "oraculo"), datos)
    assert sum(x[2] for x in res) == 25


def test_reintenta_solo_lo_transitorio_con_espera():
    esperas = []
    prov = ProveedorSimulado(lambda p: "hola", fallos=[ErrorClasificado("transitorio", "429"),
                                                       ErrorClasificado("transitorio", "529")])
    a = Adaptador(prov, dormir=esperas.append)
    assert a.completar(P).texto == "hola"
    assert len(esperas) == 2 and all(0 <= s <= 2 for s in esperas)  # espera creciente con azar (P22)
    assert a.registro[-1].intentos == 3 and a.registro[-1].resultado == "ok"
    # Autorización o petición mal hecha: no se reintenta.
    for tipo in ("autorizacion", "permanente"):
        prov = ProveedorSimulado(lambda p: "x", fallos=[ErrorClasificado(tipo, "no")])
        a = Adaptador(prov, dormir=esperas.append)
        with pytest.raises(ErrorClasificado):
            a.completar(P)
        assert a.registro[-1].intentos == 1 and a.registro[-1].resultado.startswith("error")
    # Siempre transitorio: se agota y queda registrado.
    prov = ProveedorSimulado(lambda p: "x", fallos=[ErrorClasificado("transitorio")] * 5)
    a = Adaptador(prov, max_intentos=3, dormir=lambda s: None)
    with pytest.raises(Agotado):
        a.completar(P)
    assert a.registro[-1].intentos == 3


def test_limites_de_tiempo_y_de_tokens():
    reloj = Reloj()
    # Cada intento tarda más que su plazo: cuenta como transitorio y se reintenta hasta agotar el tiempo total.
    prov = ProveedorSimulado(lambda p: "tarde", lento_s=50, avanzar=reloj.avanzar)
    a = Adaptador(prov, plazo_s=30, plazo_total_s=70, max_intentos=10, reloj=reloj, dormir=reloj.avanzar)
    with pytest.raises(TiempoAgotado):
        a.completar(P)
    assert 70 <= reloj.t <= 75  # el último intento se recorta a lo que queda; no pasa del total más una espera
    assert a.registro[-1].intentos <= 3 and a.registro[-1].resultado.startswith("error")
    with pytest.raises(ValueError, match="tope"):
        Adaptador(ProveedorSimulado(lambda p: "x"), tope_tokens=100).completar(Peticion("s", "m", "p", max_tokens=101))


def test_registro_de_coste_y_tokens_sin_el_texto():
    a = Adaptador(ProveedorSimulado(lambda p: "respuesta con HOG-0001"), precio=Precio(entrada=3.0, salida=15.0))
    a.completar(P)
    x = a.registro_json()[0]
    assert x["tokens_entrada"] > 0 and x["tokens_salida"] == 3
    # El coste es el de cada lado por su precio (euros por millón; precios de prueba, no los reales): antes solo se
    # miraba que no estuviera vacío y un cambio de entrada por salida pasaba (repaso del 29/11).
    assert x["coste_eur"] == round((x["tokens_entrada"] * 3.0 + 3 * 15.0) / 1_000_000, 6)
    assert x["proposito"] == "prueba:1" and len(x["huella_peticion"]) == 16
    assert "HOG-0001" not in json.dumps(x) and "Sistema de prueba" not in json.dumps(x)
    # La huella casa llamadas repetidas del mismo adaptador, pero no es el SHA-256 del texto (repaso del 28/11).
    a.completar(P)
    assert a.registro[1].huella_peticion == x["huella_peticion"]
    import hashlib

    assert x["huella_peticion"] != hashlib.sha256(f"{P.sistema}\0{P.mensaje}".encode()).hexdigest()[:16]
    # Sin precio configurado, el coste queda vacío: no se inventa.
    b = Adaptador(ProveedorSimulado(lambda p: "x"))
    b.completar(P)
    assert b.registro[0].coste_eur is None


def test_claude_sin_clave_falla_claro(monkeypatch, tmp_path):
    from varios.config import ajustes

    # Vacía en la variable de entorno (la de .env.example) y sin .env en la carpeta: falla claro.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VARIOS_ANTHROPIC_API_KEY", "")
    ajustes.cache_clear()
    with pytest.raises(SinClave, match="VARIOS_ANTHROPIC_API_KEY"):
        ProveedorClaude(modelo="claude-de-prueba")
    # Repaso del 29/11: la clave puesta en .env (como dice el mensaje) se lee; antes solo valía la variable de entorno.
    monkeypatch.delenv("VARIOS_ANTHROPIC_API_KEY")
    (tmp_path / ".env").write_text("VARIOS_ANTHROPIC_API_KEY=clave-inventada-de-prueba\n", encoding="utf-8")
    ajustes.cache_clear()
    assert ProveedorClaude(modelo="claude-de-prueba").clave == "clave-inventada-de-prueba"
    assert "clave-inventada" not in repr(ajustes())
    ajustes.cache_clear()


def test_claude_con_enviar_falso_traduce_respuesta_y_errores():
    enviados = []

    def enviar(req: urllib.request.Request, plazo):
        enviados.append((req, plazo))
        return respuestas.pop(0)

    respuestas = [(529, {"type": "error", "error": {"type": "overloaded_error", "message": "eco: HOG-0001"}}),
                  (200, {"model": "claude-de-prueba", "content": [{"type": "text", "text": "{}"}],
                         "usage": {"input_tokens": 12, "output_tokens": 2}})]
    prov = ProveedorClaude(modelo="claude-de-prueba", clave="clave-falsa-de-pruebas", enviar=enviar)
    a = Adaptador(prov, plazo_s=5, dormir=lambda s: None)
    r = a.completar(P)
    assert (r.texto, r.tokens_entrada, r.tokens_salida) == ("{}", 12, 2) and a.registro[0].intentos == 2
    req, plazo = enviados[0]
    assert req.full_url.startswith("https://api.anthropic.com/") and plazo == 5
    assert req.get_header("X-api-key") == "clave-falsa-de-pruebas" and req.get_header("Anthropic-version")
    assert json.loads(req.data)["max_tokens"] == P.max_tokens
    # 401 no se reintenta y el error no repite el mensaje de la API.
    respuestas[:] = [(401, {"error": {"type": "authentication_error", "message": "eco: HOG-0001"}})]
    with pytest.raises(ErrorClasificado) as e:
        Adaptador(prov, dormir=lambda s: None).completar(P)
    assert e.value.tipo == "autorizacion" and "HOG-0001" not in str(e.value)


def test_respuesta_no_valida_del_modelo_nunca_acaba_en_continuar():
    modelo = ModeloPorAdaptador(Adaptador(ProveedorSimulado(lambda p: "Claro, aquí tienes: sí")))
    s = modelo.senales(Encargo(id="X", texto="Resume el informe (inventado)"))
    assert s.falta == [NO_VALIDA]
    from varios.ceo.decision import decidir
    from varios.procesos.motor import Identidad

    datos = banco.cargar()
    r = decidir(Encargo(id="X", texto="Resume el informe (inventado)"), Identidad(**datos["identidad"]), modelo,
                datos["clientes"])
    assert r.decision != "CONTINUAR"
    # Repaso del 28/11: un JSON vacío o al que le faltan campos (respuesta cortada) tampoco se rellena con «nada que
    # señalar»; con todos los campos y nada que señalar, sí puede continuar (es lo que dice el modelo).
    from varios.ceo.decision import Senales

    completo = Senales().model_dump()
    sin_un_campo = json.dumps({k: v for k, v in completo.items() if k != "datos_sensibles"})
    for texto in ("{}", json.dumps({"falta": []}), sin_un_campo, "[]"):
        m = ModeloPorAdaptador(Adaptador(ProveedorSimulado(lambda p, t=texto: t)))
        assert m.senales(Encargo(id="X", texto="Resume el informe (inventado)")).falta == [NO_VALIDA], texto
        r = decidir(Encargo(id="X", texto="Resume el informe (inventado)"), Identidad(**datos["identidad"]), m,
                    datos["clientes"])
        assert r.decision != "CONTINUAR", texto
    m = ModeloPorAdaptador(Adaptador(ProveedorSimulado(lambda p: json.dumps(completo))))
    assert m.senales(Encargo(id="X", texto="Resume el informe (inventado)")).falta == []


def test_un_fallo_inesperado_queda_como_error_en_el_registro(monkeypatch):
    """Repaso del 28/11: un fallo que no es de los clasificados quedaba como «ok» en el registro."""
    def roto(p):
        raise RuntimeError("fallo con HOG-0001")

    a = Adaptador(ProveedorSimulado(roto))
    with pytest.raises(RuntimeError):
        a.completar(P)
    assert a.registro[0].resultado == "error: RuntimeError" and "HOG-0001" not in json.dumps(a.registro_json())
    # Una respuesta 200 sin la forma de la API no se toma por buena ni revienta sin clasificar.
    prov = ProveedorClaude(modelo="claude-de-prueba", clave="clave-falsa-de-pruebas",
                           enviar=lambda req, plazo: (200, {"content": "no es una lista de bloques"}))
    b = Adaptador(prov, dormir=lambda s: None)
    with pytest.raises(ErrorClasificado) as e:
        b.completar(P)
    assert e.value.tipo == "permanente" and b.registro[0].resultado.startswith("error:")

    # Y un cuerpo que no es JSON (un proxy, una respuesta cortada) es transitorio: se reintenta y no se repite.
    class Cuerpo:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b"<html>HOG-0001</html>"

    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout: Cuerpo())
    c = Adaptador(ProveedorClaude(modelo="claude-de-prueba", clave="clave-falsa-de-pruebas"), dormir=lambda s: None)
    with pytest.raises(Agotado) as e:
        c.completar(P)
    assert c.registro[0].intentos == 3 and "HOG-0001" not in str(e.value)


def test_una_conexion_cortada_a_mitad_es_transitoria(monkeypatch):
    """Repaso del 29/11: un corte al leer la respuesta (la API o un proxy cierran la conexión) salía sin clasificar y
    no se reintentaba. Ahora es transitorio, se reintenta y el error no repite lo leído."""
    import http.client

    for corte in (ConnectionResetError("reset"), http.client.IncompleteRead(b"HOG-0001"),
                  http.client.RemoteDisconnected("cerrada")):
        class Cortado:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self, corte=corte):
                raise corte

        monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout, c=Cortado: c())
        a = Adaptador(ProveedorClaude(modelo="claude-de-prueba", clave="clave-falsa-de-pruebas"), dormir=lambda s: None)
        with pytest.raises(Agotado) as e:
            a.completar(P)
        assert a.registro[0].intentos == 3 and "HOG-0001" not in str(e.value), type(corte).__name__
        assert "HOG-0001" not in json.dumps(a.registro_json())


def test_hace_caso_a_lo_que_pide_la_api_al_reintentar():
    """`CLAUDE-ERRORES`, leída el 24/12: seguir `retry-after` y `x-should-retry`. Antes se insistía sin mirarlas."""
    bien = (200, {"content": [{"type": "text", "text": "ok"}], "usage": {}})
    fallo = {"error": {"type": "rate_limit_error"}}

    def probar(*respuestas):
        cola, dormidos = list(respuestas), []
        p = ProveedorClaude("claude-x", clave="inventada", enviar=lambda req, plazo: cola.pop(0))
        a = Adaptador(p, dormir=dormidos.append)
        try:
            salida = a.completar(Peticion("s", "m", "prueba")).texto
        except (ErrorClasificado, Agotado) as e:
            salida = type(e).__name__
        return salida, len(cola), dormidos

    salida, _, dormidos = probar((429, fallo, {"retry-after": "7"}), bien)
    assert salida == "ok" and dormidos == [7.0]
    # Pide más de lo que se espera: se para en el primer intento, sin dormir.
    assert probar((429, fallo, {"retry-after": "3600"}), bien) == ("Agotado", 1, [])
    assert probar((500, fallo, {"x-should-retry": "false"}), bien) == ("Agotado", 1, [])
    # Si no cabe en el plazo total, no se duerme para acabar igual sin respuesta.
    reloj = iter([0, 0, 100] + [100] * 9)
    p = ProveedorClaude("claude-x", clave="inventada", enviar=lambda r, s: (429, fallo, {"retry-after": "30"}))
    a = Adaptador(p, dormir=lambda s: pytest.fail("no tenía que dormir"), reloj=lambda: next(reloj))
    with pytest.raises(Agotado):
        a.completar(Peticion("s", "m", "prueba"))
    # Una cabecera rara no rompe nada ni espera para siempre.
    for raro in ("Wed, 21 Oct 2026 07:28:00 GMT", "nan", "inf", "-5", ""):
        salida, _, dormidos = probar((529, fallo, {"retry-after": raro}), bien)
        assert salida == "ok" and 0 <= dormidos[0] <= 1, raro


def test_las_cabeceras_llegan_desde_la_respuesta_de_verdad(monkeypatch):
    import email.message
    import io
    import urllib.error
    import urllib.request

    cab = email.message.Message()
    cab["Retry-After"] = "9"

    def abrir(req, timeout):
        cuerpo = io.BytesIO(b'{"error": {"type": "rate_limit_error"}}')
        raise urllib.error.HTTPError(req.full_url, 429, "x", cab, cuerpo)

    monkeypatch.setattr(urllib.request, "urlopen", abrir)
    with pytest.raises(ErrorClasificado) as e:
        ProveedorClaude("claude-x", clave="inventada").llamar(Peticion("s", "m", "prueba"), 5)
    assert e.value.tipo == "transitorio" and e.value.esperar_s == 9
