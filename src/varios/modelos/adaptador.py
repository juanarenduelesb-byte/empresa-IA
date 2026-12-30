"""Adaptador de modelos (S4a): una sola interfaz para hablar con el modelo, simulado o Claude.

- `Adaptador.completar(Peticion) -> Respuesta`. Cada proveedor implementa `llamar(peticion, plazo_s)`.
- Límites: tiempo por intento (`plazo_s`), tiempo total con los reintentos (`plazo_total_s`) y tope de tokens de
  salida. Reintentos con espera creciente y azar con `varios.procesos.reintentos` (P22): solo los errores
  transitorios (límite de peticiones, sobrecarga, error del servidor, tiempo agotado, conexión
  cortada); nunca los de autorización ni
  los de una petición mal hecha.
- Registro por llamada: proveedor, modelo, propósito, tokens de entrada y salida, coste (solo si hay precio
  configurado: no se inventa), duración, intentos y resultado. **Nunca el texto** de la petición ni de la respuesta:
  puede llevar datos de clientes. Solo una huella para casar llamadas repetidas del mismo adaptador, con una clave
  aleatoria de ese adaptador (HMAC): sin la clave no se puede comprobar si un texto corto (una póliza, un DNI) es el
  de una llamada calculando su SHA-256 (repaso del 28/11).
- `ProveedorClaude` está preparado pero no se usa en CI: sin `VARIOS_ANTHROPIC_API_KEY` falla con un mensaje claro
  al crearlo, nunca en silencio. Habla con la API de mensajes con la biblioteca estándar (sin el SDK de Anthropic).
  Los códigos de error y cuándo se reintentan, leídos en su documentación el 24/12/2026 (`CLAUDE-ERRORES`): sigue
  `x-should-retry` y `retry-after`. La forma de la respuesta y las cabeceras, leídas el 30/12/2026
  (`CLAUDE-MENSAJES`): `x-api-key` y la versión 2023-06-01 siguen valiendo, aunque hay otras más nuevas. Los modelos
  de ahora razonan antes de contestar y eso **cuenta dentro de `max_tokens`**. Sin probar con una clave de verdad.
"""

from __future__ import annotations

import hashlib
import hmac
import http.client
import json
import secrets
import ssl
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Protocol

from varios.config import ajustes
from varios.procesos.reintentos import Agotado, ErrorClasificado, con_reintentos


class SinClave(Exception):
    """El proveedor real no tiene clave: se dice claro y no se llama a nada."""


class TiempoAgotado(Exception):
    """Se acabó el tiempo total de la llamada, reintentos incluidos."""


def version_de(nombre: str, instrucciones: str) -> str:
    """Identifica las instrucciones que leyó el modelo por su contenido: si cambian, cambia la versión sin que nadie se
    acuerde de subirla (Q3)."""
    return f"{nombre}@{hashlib.sha256(instrucciones.encode()).hexdigest()[:12]}"


@dataclass(frozen=True)
class Peticion:
    sistema: str
    mensaje: str
    proposito: str  # para qué es la llamada (p. ej. «ceo:senales:E-01»); va al registro, el texto no
    max_tokens: int = 1024


@dataclass(frozen=True)
class Respuesta:
    texto: str
    modelo: str
    tokens_entrada: int
    tokens_salida: int
    parada: str = ""  # por qué dejó de escribir (`stop_reason`): «max_tokens» es una respuesta cortada


@dataclass
class Llamada:
    momento: str
    proveedor: str
    modelo: str
    proposito: str
    huella_peticion: str
    tokens_entrada: int = 0
    tokens_salida: int = 0
    coste_eur: float | None = None
    duracion_ms: int = 0
    intentos: int = 0
    resultado: str = "ok"


class ErrorApi(ErrorClasificado):
    """Un error que contestó la API, con su código HTTP para poder explicarlo."""

    def __init__(self, codigo: int, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.codigo = codigo


class Proveedor(Protocol):
    nombre: str
    modelo: str

    def llamar(self, peticion: Peticion, plazo_s: float) -> Respuesta: ...


@dataclass(frozen=True)
class Precio:
    """Euros por millón de tokens. Sin precio, el coste queda vacío (no se inventa una cifra)."""

    entrada: float
    salida: float


@dataclass
class Adaptador:
    proveedor: Proveedor
    plazo_s: float = 30.0
    plazo_total_s: float = 120.0
    max_intentos: int = 3
    tope_tokens: int = 4096
    precio: Precio | None = None
    dormir: Callable[[float], None] | None = None
    reloj: Callable[[], float] = time.monotonic
    registro: list[Llamada] = field(default_factory=list)
    _clave_huella: bytes = field(default_factory=lambda: secrets.token_bytes(32), repr=False)

    def completar(self, p: Peticion) -> Respuesta:
        if p.max_tokens > self.tope_tokens:
            raise ValueError(f"max_tokens {p.max_tokens} pasa del tope de {self.tope_tokens}")
        inicio, intentos = self.reloj(), 0
        llamada = Llamada(momento=datetime.now(UTC).isoformat(timespec="seconds"), proveedor=self.proveedor.nombre,
                          modelo=self.proveedor.modelo, proposito=p.proposito,
                          huella_peticion=hmac.new(self._clave_huella, f"{p.sistema}\0{p.mensaje}".encode(),
                                                           hashlib.sha256).hexdigest()[:16])

        def intento() -> Respuesta:
            nonlocal intentos
            queda = self.plazo_total_s - (self.reloj() - inicio)
            if queda <= 0:
                raise TiempoAgotado(f"Más de {self.plazo_total_s} s en total para «{p.proposito}»")
            intentos += 1
            return self.proveedor.llamar(p, min(self.plazo_s, queda))

        try:
            r = con_reintentos(intento, max_intentos=self.max_intentos, dormir=self.dormir,
                               queda=lambda: self.plazo_total_s - (self.reloj() - inicio))
        except (ErrorClasificado, Agotado, TiempoAgotado) as e:
            llamada.resultado = f"error: {type(e).__name__}: {getattr(e, 'tipo', '') or getattr(e, 'ultimo', '')}"
            raise
        except Exception as e:
            # Cualquier otro fallo (un error de programación, una respuesta rara) también queda como error en el
            # registro, solo con su tipo: antes quedaba como «ok» (repaso del 28/11).
            llamada.resultado = f"error: {type(e).__name__}"
            raise
        finally:
            llamada.intentos = intentos
            llamada.duracion_ms = int((self.reloj() - inicio) * 1000)
            self.registro.append(llamada)
        llamada.modelo, llamada.tokens_entrada, llamada.tokens_salida = r.modelo, r.tokens_entrada, r.tokens_salida
        if self.precio:
            llamada.coste_eur = round((r.tokens_entrada * self.precio.entrada +
                                       r.tokens_salida * self.precio.salida) / 1_000_000, 6)
        return r

    def registro_json(self) -> list[dict]:
        return [asdict(x) for x in self.registro]


# --- Proveedores ---------------------------------------------------------------------------------------

def _tokens(texto: str) -> int:
    """Cuenta aproximada para el simulado (una palabra, un token). No es la del modelo real."""
    return len(texto.split())


@dataclass
class ProveedorSimulado:
    """El modelo de las pruebas: una función que responde al mensaje. Sin red ni coste.

    `fallos` es una lista de errores que lanza antes de responder, para probar los reintentos; `lento_s` simula una
    respuesta que tarda (con un reloj de pruebas, sin esperar de verdad)."""

    responder: Callable[[Peticion], str]
    nombre: str = "simulado"
    modelo: str = "simulado-1"
    fallos: list[Exception] = field(default_factory=list)
    lento_s: float = 0.0
    avanzar: Callable[[float], None] | None = None

    def llamar(self, peticion: Peticion, plazo_s: float) -> Respuesta:
        if self.lento_s:
            if self.avanzar:
                self.avanzar(min(self.lento_s, plazo_s))
            if self.lento_s > plazo_s:
                raise ErrorClasificado("transitorio", f"Sin respuesta en {plazo_s} s")
        if self.fallos:
            raise self.fallos.pop(0)
        texto = self.responder(peticion)
        return Respuesta(texto, self.modelo, _tokens(peticion.sistema) + _tokens(peticion.mensaje), _tokens(texto))


URL_MENSAJES = "https://api.anthropic.com/v1/messages"
VERSION_API = "2023-06-01"
# Los que reintenta su propia biblioteca: «408, 409, 429, and 500 and above» (`CLAUDE-ERRORES`).
TRANSITORIOS = {408, 409, 429, 500, 502, 503, 504, 529}
AUTORIZACION = {401, 403}
SIN_CERTIFICADO = "No se ha podido comprobar el certificado de la API"


def _segundos(cabeceras: dict) -> float | None:
    """`retry-after` en segundos. Si viene de otra forma (una fecha) o no tiene sentido, como si no viniera."""
    try:
        s = float(cabeceras.get("retry-after", ""))
    except (TypeError, ValueError):
        return None
    return s if 0 <= s < float("inf") else None


@dataclass
class ProveedorClaude:
    """Claude por la API de mensajes. Preparado, sin uso en CI: las pruebas le pasan un `enviar` falso."""

    modelo: str
    clave: str | None = None
    nombre: str = "claude"
    # Devuelve código, cuerpo y, si las hay, las cabeceras de la respuesta (en minúsculas).
    enviar: Callable[[urllib.request.Request, float], tuple] | None = None

    def __post_init__(self) -> None:
        if not self.clave:  # de la variable de entorno o de .env, como el resto de ajustes
            guardada = ajustes().anthropic_api_key
            self.clave = guardada.get_secret_value() if guardada else None
        self.clave = (self.clave or "").strip()  # un espacio o un salto de línea al copiarla
        if not self.clave:
            raise SinClave("Falta VARIOS_ANTHROPIC_API_KEY: el adaptador de Claude no llama a nada sin clave. "
                           "Usa ProveedorSimulado para pruebas o define la clave fuera del repositorio (.env)")
        if not self.modelo:
            raise ValueError("Falta el modelo de Claude")

    def _enviar(self, req: urllib.request.Request, plazo_s: float) -> tuple[int, dict, dict]:
        try:
            with urllib.request.urlopen(req, timeout=plazo_s) as r:  # noqa: S310 - URL fija de la API
                cuerpo = r.read()
                try:
                    return r.status, json.loads(cuerpo), {}
                except ValueError:
                    # Un proxy o una respuesta cortada: se trata como transitorio y no se repite su contenido.
                    raise ErrorClasificado("transitorio", "La API respondió algo que no es JSON") from None
        except urllib.error.HTTPError as e:
            try:
                cuerpo = json.loads(e.read())
            except ValueError:
                cuerpo = {}
            return e.code, cuerpo, {k.lower(): v for k, v in (e.headers or {}).items()}
        except (TimeoutError, urllib.error.URLError) as e:
            if isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):  # repetirlo no lo arregla
                raise ErrorClasificado("permanente", SIN_CERTIFICADO) from None
            raise ErrorClasificado("transitorio", f"Sin respuesta de la API: {type(e).__name__}") from None
        except (ConnectionError, http.client.HTTPException) as e:
            # Conexión cortada a mitad de la respuesta (repaso del 29/11): transitorio, sin repetir lo leído.
            raise ErrorClasificado("transitorio", f"Conexión cortada con la API: {type(e).__name__}") from None

    def llamar(self, peticion: Peticion, plazo_s: float) -> Respuesta:
        cuerpo = json.dumps({"model": self.modelo, "max_tokens": peticion.max_tokens, "system": peticion.sistema,
                             "messages": [{"role": "user", "content": peticion.mensaje}]}).encode()
        req = urllib.request.Request(URL_MENSAJES, data=cuerpo, method="POST", headers={
            "x-api-key": self.clave or "", "anthropic-version": VERSION_API, "content-type": "application/json"})
        codigo, datos, *resto = (self.enviar or self._enviar)(req, plazo_s)
        if codigo != 200:
            # Solo el tipo de error: el mensaje de la API podría repetir parte de lo enviado.
            error = datos.get("error") if isinstance(datos, dict) else None
            tipo = error.get("type", "desconocido") if isinstance(error, dict) else "desconocido"
            cabeceras = resto[0] if resto else {}
            clase = ("transitorio" if codigo in TRANSITORIOS else "autorizacion" if codigo in AUTORIZACION
                     else "permanente")
            raise ErrorApi(codigo, clase, f"API de Claude: HTTP {codigo} ({tipo})", _segundos(cabeceras),
                           insistir=cabeceras.get("x-should-retry") != "false")
        try:
            texto = "".join(b.get("text", "") for b in datos.get("content", []) if b.get("type") == "text")
            uso = datos.get("usage", {})
            return Respuesta(texto, datos.get("model", self.modelo), int(uso.get("input_tokens", 0)),
                             int(uso.get("output_tokens", 0)), str(datos.get("stop_reason") or ""))
        except (AttributeError, TypeError, ValueError):
            raise ErrorClasificado("permanente", "API de Claude: respuesta sin la forma esperada") from None
