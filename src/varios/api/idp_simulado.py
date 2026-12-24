"""Proveedor de identidad simulado para entrar en la oficina en local (S3b). SOLO desarrollo y pruebas.

Hace de proveedor OpenID Connect mientras D-033 (Keycloak o Entra) está en propuesta: la oficina entra con el flujo de
código de autorización y PKCE, el mismo que usará con el proveedor real, y la API no se entera de cuál es (docs/31).

- Apagado por defecto. Solo responde con `VARIOS_IDP_SIMULADO=1`, `VARIOS_ENTORNO` `local` o `pruebas` y una petición
  dirigida a este ordenador (cabecera Host `localhost`, `127.0.0.1` o `::1`); si no, 404. Lo último (repaso del 28/11)
  corta una web con DNS rebinding (el navegador pone el Host de su dominio) y a quien abra en el navegador un servidor
  con el `.env.example` copiado por su nombre o su IP. No es una llave contra quien llame con un programa: la cabecera
  Host la escribe el que llama (`curl -H 'Host: localhost'`), así que fuera del portátil hay que apagarlo
  (`VARIOS_IDP_SIMULADO=0`); en el portátil lo protege que Docker publique la API solo en 127.0.0.1 (repaso del 29/11).
- Sus usuarios son los de prueba de `VARIOS_IDP_SIMULADO_USUARIOS` («cliente/correo»: `varios/juan@varios.invalid`),
  con los identificadores fijos de la semilla. No pide contraseña: no hay nada que proteger con datos inventados en el
  portátil, y así no hay contraseñas en el repositorio. El proveedor real pedirá contraseña y segundo factor.
- PKCE con S256 obligatorio (RFC 7636 §4.2 y §4.6; RFC 9700 §2.1.1: «Public clients MUST use PKCE»), dirección de
  vuelta comparada tal cual con la lista permitida (RFC 9700 §2.1: «exact string matching»), código de un solo uso que
  caduca a los 60 segundos y va atado al cliente, a la dirección de vuelta y al reto (RFC 6749 §4.1.2: «The client
  MUST NOT use the authorization code more than once»; y dura como mucho diez minutos, recomendado).
- El token lo emite `identidad.emitir`: el mismo que verifica la API. Dice quién es y de qué cliente; los roles siguen
  saliendo de la base de Varios (D-028, D-033).
"""

from __future__ import annotations

import base64
import hashlib
import html
import re
import secrets
import threading
import time
from dataclasses import dataclass
from urllib.parse import parse_qs, urlencode, urlsplit

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from varios.config import ajustes

from .identidad import emitir, falta_secreto

router = APIRouter(prefix="/idp-simulado", include_in_schema=False)

CLIENTE_OFICINA = "oficina"
VIDA_CODIGO_S = 60
MINUTOS_TOKEN = 60
ENTORNOS = ("local", "pruebas")
HOSTS_LOCALES = ("localhost", "127.0.0.1", "::1")
_VERIFICADOR = re.compile(r"[A-Za-z0-9\-._~]{43,128}")  # RFC 7636 §4.1; con fullmatch: «$» admite un «\n» final
_RETO = re.compile(r"[A-Za-z0-9\-_]{43}")  # SHA-256 en base64url sin relleno


@dataclass(frozen=True)
class UsuarioPrueba:
    cliente_slug: str
    email: str

    @property
    def ids(self) -> tuple[str, str]:
        from varios.db.semilla import _id  # noqa: PLC0415 - los mismos identificadores fijos que la semilla

        return str(_id("usuario", self.cliente_slug, self.email)), str(_id("cliente", self.cliente_slug))


@dataclass
class _Codigo:
    usuario: UsuarioPrueba
    redireccion: str
    reto: str
    caduca: float


_codigos: dict[str, _Codigo] = {}
_cerrojo = threading.Lock()


def activo() -> bool:
    a = ajustes()
    return a.idp_simulado and a.entorno in ENTORNOS


def _de_este_ordenador(peticion: Request) -> bool:
    try:
        return urlsplit("//" + peticion.headers.get("host", "")).hostname in HOSTS_LOCALES
    except ValueError:
        return False


def _exigir_activo(peticion: Request) -> None:
    if not activo() or not _de_este_ordenador(peticion):
        raise HTTPException(404, "No encontrado")


def usuarios() -> list[UsuarioPrueba]:
    lista = []
    for parte in ajustes().idp_simulado_usuarios.split(","):
        if "/" in parte.strip():
            slug, email = parte.strip().split("/", 1)
            lista.append(UsuarioPrueba(slug, email))
    return lista


def _redirecciones() -> set[str]:
    return {r.strip() for r in ajustes().idp_simulado_redirecciones.split(",") if r.strip()}


def reto_s256(verificador: str) -> str:
    """RFC 7636 §4.2: BASE64URL-ENCODE(SHA256(ASCII(code_verifier))), sin relleno."""
    return base64.urlsafe_b64encode(hashlib.sha256(verificador.encode("ascii")).digest()).rstrip(b"=").decode()


def _validar_peticion(response_type: str, client_id: str, redirect_uri: str, code_challenge: str,
                      code_challenge_method: str) -> None:
    # Si la dirección de vuelta no está permitida no se redirige a ella: se responde aquí (RFC 9700 §4.1).
    if client_id != CLIENTE_OFICINA or redirect_uri not in _redirecciones():
        raise HTTPException(400, "Cliente o dirección de vuelta no permitidos")
    if response_type != "code" or code_challenge_method != "S256" or not _RETO.fullmatch(code_challenge):
        raise HTTPException(400, "Hace falta response_type=code y PKCE con S256")


@router.get("/estado")
def estado(peticion: Request) -> dict:
    _exigir_activo(peticion)
    return {"activo": True, "cliente": CLIENTE_OFICINA}


@router.get("/authorize", response_class=HTMLResponse)
def autorizar(peticion: Request, response_type: str = "", client_id: str = "", redirect_uri: str = "", state: str = "",
              code_challenge: str = "", code_challenge_method: str = "") -> HTMLResponse:
    _exigir_activo(peticion)
    _validar_peticion(response_type, client_id, redirect_uri, code_challenge, code_challenge_method)
    falta = falta_secreto()  # antes salía la lista de usuarios y, al elegir uno, un error 500 sin explicación (24/12)
    if falta:
        return HTMLResponse("<!doctype html><html lang=es><meta charset=utf-8><title>Falta un paso</title>"
                            "<style>body{font:16px system-ui;max-width:32rem;margin:3rem auto;padding:0 16px}</style>"
                            f"<h1>Falta un paso</h1><p>{html.escape(falta)}.</p><p>Está en el archivo <b>.env</b>. "
                            "Cámbialo y vuelve a ejecutar <code>docker compose up</code>. "
                            "Para la próxima, <code>python3 tools/preparar_env.py</code> lo crea ya listo.</p>",
                            status_code=503, headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY"})
    ocultos = "".join(f'<input type="hidden" name="{k}" value="{html.escape(v)}">' for k, v in (
        ("client_id", client_id), ("redirect_uri", redirect_uri), ("state", state),
        ("code_challenge", code_challenge)))
    botones = "".join(f'<button name="usuario" value="{html.escape(u.cliente_slug + "/" + u.email)}">'
                      f'{html.escape(u.email)}</button>' for u in usuarios())
    if not botones:
        botones = "<p>No hay usuarios de prueba: define VARIOS_IDP_SIMULADO_USUARIOS.</p>"
    pagina = ("<!doctype html><html lang=es><meta charset=utf-8><title>Entrar (proveedor simulado)</title>"
              "<style>body{font:16px system-ui;max-width:28rem;margin:3rem auto;padding:0 16px}button{display:block;"
              "width:100%;margin:8px 0;padding:12px;font:inherit}</style><h1>Entrar en la oficina</h1>"
              "<p>Proveedor de identidad <b>simulado</b>, solo para el portátil y datos inventados (S3b). "
              "El proveedor real pedirá contraseña y segundo factor.</p>"
              f'<form method="post" action="/idp-simulado/authorize">{ocultos}{botones}</form>')
    return HTMLResponse(pagina, headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY"})


@router.post("/authorize")
async def elegir_usuario(peticion: Request) -> RedirectResponse:
    _exigir_activo(peticion)
    f = await _formulario(peticion)
    usuario, client_id, redirect_uri = f.get("usuario", ""), f.get("client_id", ""), f.get("redirect_uri", "")
    code_challenge, state = f.get("code_challenge", ""), f.get("state", "")
    _validar_peticion("code", client_id, redirect_uri, code_challenge, "S256")
    elegido = next((u for u in usuarios() if f"{u.cliente_slug}/{u.email}" == usuario), None)
    if elegido is None:
        raise HTTPException(400, "Usuario de prueba desconocido")
    codigo = secrets.token_urlsafe(32)
    with _cerrojo:
        ahora = time.monotonic()
        for k in [k for k, v in _codigos.items() if v.caduca <= ahora]:
            del _codigos[k]
        _codigos[codigo] = _Codigo(elegido, redirect_uri, code_challenge, ahora + VIDA_CODIGO_S)
    sep = "&" if "?" in redirect_uri else "?"
    return RedirectResponse(f"{redirect_uri}{sep}{urlencode({'code': codigo, 'state': state})}", status_code=303)


async def _formulario(peticion: Request) -> dict[str, str]:
    """Lee un formulario `application/x-www-form-urlencoded` (el que usan OAuth y la página de entrada) con la
    biblioteca estándar: `Form()` de FastAPI pide el paquete python-multipart, que no está en el stack (CLAUDE.md)."""
    if peticion.headers.get("content-type", "").split(";")[0].strip() != "application/x-www-form-urlencoded":
        raise HTTPException(415, "Se espera application/x-www-form-urlencoded")
    cuerpo = await peticion.body()
    if len(cuerpo) > 8192:
        raise HTTPException(413, "Formulario demasiado grande")
    try:
        datos = parse_qs(cuerpo.decode("utf-8"), keep_blank_values=True, strict_parsing=False)
    except UnicodeDecodeError:
        raise HTTPException(400, "Formulario no válido") from None
    return {k: v[0] for k, v in datos.items() if v}


def _error(codigo: str, texto: str) -> JSONResponse:
    # RFC 6749 §5.2: los errores del punto de token van como JSON con `error`.
    return JSONResponse({"error": codigo, "error_description": texto}, status_code=400,
                        headers={"Cache-Control": "no-store"})


@router.post("/token")
async def token(peticion: Request) -> JSONResponse:
    _exigir_activo(peticion)
    f = await _formulario(peticion)
    grant_type, code, redirect_uri = f.get("grant_type", ""), f.get("code", ""), f.get("redirect_uri", "")
    client_id, code_verifier = f.get("client_id", ""), f.get("code_verifier", "")
    if grant_type != "authorization_code":
        return _error("unsupported_grant_type", "Solo authorization_code")
    with _cerrojo:
        guardado = _codigos.pop(code, None)  # de un solo uso: se borra aunque lo que sigue falle
    if guardado is None or guardado.caduca <= time.monotonic():
        return _error("invalid_grant", "Código desconocido, usado o caducado")
    if client_id != CLIENTE_OFICINA or redirect_uri != guardado.redireccion:
        return _error("invalid_grant", "El código no es de este cliente o de esta dirección")
    if not _VERIFICADOR.fullmatch(code_verifier) or not secrets.compare_digest(reto_s256(code_verifier), guardado.reto):
        return _error("invalid_grant", "PKCE: el verificador no casa con el reto")
    if falta := falta_secreto():
        return _error("invalid_request", falta)
    sub, cliente = guardado.usuario.ids
    return JSONResponse({"access_token": emitir(sub, cliente, minutos=MINUTOS_TOKEN), "token_type": "Bearer",
                         "expires_in": MINUTOS_TOKEN * 60}, headers={"Cache-Control": "no-store"})
