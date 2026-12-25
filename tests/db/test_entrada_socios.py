"""S3b: los dos socios entran en la oficina con su usuario a través del proveedor simulado. Datos inventados.

Flujo de código de autorización con PKCE (RFC 7636, RFC 9700) contra `varios.api.idp_simulado`, con los usuarios de
prueba de la semilla (`varios/juan@varios.invalid` y `varios/alvaro@varios.invalid`). La API saca quién es y su cliente
del token verificado; los roles, de la base.
"""

import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
from alembic import command
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from varios.api import idp_simulado, oficina
from varios.api.app import app
from varios.api.identidad import emitir
from varios.config import ajustes
from varios.db.semilla import _id, cargar

from .conftest import _alembic, crear_base
from .test_api_oficina import SECRETO, api  # noqa: F401 (fixture)

VUELTA = "http://testserver/oficina/"
USUARIOS = "varios/juan@varios.invalid,varios/alvaro@varios.invalid"
JUAN = (_id("usuario", "varios", "juan@varios.invalid"), _id("cliente", "varios"))
ALVARO = (_id("usuario", "varios", "alvaro@varios.invalid"), _id("cliente", "varios"))


@pytest.fixture(scope="module")
def base_socios(servidor):
    """Base propia con la semilla: los encargos de los socios no se mezclan con las cuentas de test_semilla.py."""
    url_admin = crear_base(servidor)
    command.upgrade(_alembic(url_admin), "head")
    cargar(url_admin)
    url_app = make_url(url_admin).set(username="varios_app", password="solo-pruebas")
    admin, app_ = create_engine(url_admin), create_engine(url_app)
    yield admin, app_
    admin.dispose()
    app_.dispose()


@pytest.fixture()
def motor_socios(base_socios):
    return base_socios[0]


@pytest.fixture()
def idp(monkeypatch, api, base_socios):  # noqa: F811
    app.dependency_overrides[oficina.obtener_motor] = lambda: base_socios[1]
    monkeypatch.setenv("VARIOS_IDP_SIMULADO", "1")
    monkeypatch.setenv("VARIOS_IDP_SIMULADO_USUARIOS", USUARIOS)
    monkeypatch.setenv("VARIOS_IDP_SIMULADO_REDIRECCIONES", VUELTA)
    ajustes.cache_clear()
    api.base_url = "http://localhost:8000"  # el proveedor simulado solo responde a peticiones a este ordenador
    yield api
    ajustes.cache_clear()


def _pkce() -> tuple[str, str]:
    v = secrets.token_urlsafe(48)
    return v, idp_simulado.reto_s256(v)


def _codigo(api, usuario: str, reto: str, state: str = "estado-1", vuelta: str = VUELTA):  # noqa: F811
    r = api.post("/idp-simulado/authorize", data={"usuario": usuario, "client_id": "oficina", "redirect_uri": vuelta,
                                                  "code_challenge": reto, "state": state}, follow_redirects=False)
    assert r.status_code == 303, r.text
    destino = urlparse(r.headers["location"])
    assert f"{destino.scheme}://{destino.netloc}{destino.path}" == vuelta
    q = parse_qs(destino.query)
    assert q["state"] == [state]
    return q["code"][0]


def _canjear(api, codigo: str, verificador: str, vuelta: str = VUELTA):  # noqa: F811
    return api.post("/idp-simulado/token", data={"grant_type": "authorization_code", "code": codigo,
                                                 "redirect_uri": vuelta, "client_id": "oficina",
                                                 "code_verifier": verificador})


def entrar(api, usuario: str) -> dict:  # noqa: F811
    """Lo que hace la oficina al pulsar «Entrar»: pide código con PKCE, lo canjea y lee /yo."""
    v, reto = _pkce()
    pagina = api.get("/idp-simulado/authorize", params={"response_type": "code", "client_id": "oficina",
                                                         "redirect_uri": VUELTA, "state": "s", "code_challenge": reto,
                                                         "code_challenge_method": "S256"})
    assert pagina.status_code == 200 and usuario.split("/")[1] in pagina.text
    r = _canjear(api, _codigo(api, usuario, reto), v)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_cada_socio_entra_con_su_usuario_y_la_oficina_sabe_quien_es(idp):
    for usuario, nombre, quien in (("varios/juan@varios.invalid", "Juan", JUAN),
                                   ("varios/alvaro@varios.invalid", "Álvaro", ALVARO)):
        yo = idp.get("/yo", headers=entrar(idp, usuario))
        assert yo.status_code == 200
        d = yo.json()
        assert d["nombre"].startswith(nombre) and d["usuario_id"] == str(quien[0])
        assert d["cliente_id"] == str(quien[1]) and d["cliente"].startswith("Varios")
        assert d["roles"] == ["aprobador"] and d["es_persona"] is True


def test_juan_aprueba_lo_que_pidio_alvaro_y_nadie_se_aprueba_a_si_mismo(idp):
    juan, alvaro = entrar(idp, "varios/juan@varios.invalid"), entrar(idp, "varios/alvaro@varios.invalid")
    ok = {"decision": "aprobada", "motivo": "Revisado (inventado)"}

    def pendiente(quien):
        enc = idp.post("/encargos", json={"titulo": "Propuesta (inventada)", "riesgo": "medio"}, headers=quien).json()
        for a in ("EN_CLASIFICACION", "PLANIFICADO", "EN_EJECUCION", "EN_QA"):
            r = idp.post(f"/encargos/{enc['id']}/estado", json={"a": a, "motivo": a}, headers=quien)
            assert r.status_code == 200
        return idp.post(f"/encargos/{enc['id']}/aprobaciones", json={}, headers=quien).json()

    de_alvaro = pendiente(alvaro)
    assert idp.post(f"/aprobaciones/{de_alvaro['id']}/decision", json=ok, headers=alvaro).status_code == 403
    r = idp.post(f"/aprobaciones/{de_alvaro['id']}/decision", json=ok, headers=juan)
    assert r.status_code == 200 and r.json()["aprobador_id"] == str(JUAN[0])
    # Y al revés: lo que pide Juan no lo aprueba Juan, sí Álvaro.
    de_juan = pendiente(juan)
    assert idp.post(f"/aprobaciones/{de_juan['id']}/decision", json=ok, headers=juan).status_code == 403
    assert idp.post(f"/aprobaciones/{de_juan['id']}/decision", json=ok, headers=alvaro).status_code == 200


def test_un_agente_del_espacio_de_los_socios_no_aprueba(idp, motor_socios):
    juan = entrar(idp, "varios/juan@varios.invalid")
    agente = uuid.uuid4()
    with motor_socios.begin() as c:
        c.execute(text("SELECT set_config('varios.cliente_id', :c, true)"), {"c": str(JUAN[1])})
        c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles, es_persona) VALUES "
                       "(:u, :c, :e, 'Agente (inventado)', CAST('[\"aprobador\"]' AS json), false)"),
                  {"u": agente, "c": JUAN[1], "e": f"agente-{agente.hex[:6]}@varios.invalid"})
    enc = idp.post("/encargos", json={"titulo": "Informe (inventado)", "riesgo": "medio"}, headers=juan).json()
    for a in ("EN_CLASIFICACION", "PLANIFICADO", "EN_EJECUCION", "EN_QA"):
        idp.post(f"/encargos/{enc['id']}/estado", json={"a": a, "motivo": a}, headers=juan)
    ap = idp.post(f"/encargos/{enc['id']}/aprobaciones", json={}, headers=juan).json()
    r = idp.post(f"/aprobaciones/{ap['id']}/decision", json={"decision": "aprobada", "motivo": "x"},
                 headers={"Authorization": f"Bearer {emitir(agente, JUAN[1])}"})
    assert r.status_code == 403


def test_token_caducado_mal_firmado_o_de_otro_cliente_se_rechaza(idp):
    a = ajustes()
    base = {"sub": str(JUAN[0]), "cliente": str(JUAN[1]), "iss": a.jwt_emisor, "aud": a.jwt_audiencia}
    ahora = datetime.now(UTC)
    malos = {
        "caducado": jwt.encode(base | {"exp": ahora - timedelta(minutes=1)}, SECRETO, algorithm="HS256"),
        "mal firmado": jwt.encode(base | {"exp": ahora + timedelta(minutes=5)}, "otra-firma-" + "z" * 40,
                                  algorithm="HS256"),
        "de otro cliente": emitir(JUAN[0], _id("cliente", "atalaya")),
        "sin firma": jwt.encode(base | {"exp": ahora + timedelta(minutes=5)}, None, algorithm="none"),
    }
    for nombre, tok in malos.items():
        for ruta in ("/yo", "/encargos"):
            assert idp.get(ruta, headers={"Authorization": f"Bearer {tok}"}).status_code == 401, (nombre, ruta)
    # Y lo de los socios no lo ve nadie de Atalaya.
    juan = entrar(idp, "varios/juan@varios.invalid")
    enc = idp.post("/encargos", json={"titulo": "Solo de los socios (inventado)"}, headers=juan).json()
    tok = emitir(_id("usuario", "atalaya", "gerente@atalaya.invalid"), _id("cliente", "atalaya"))
    gerente = {"Authorization": f"Bearer {tok}"}
    assert idp.get(f"/encargos/{enc['id']}", headers=gerente).status_code == 404


def test_pkce_codigo_de_un_solo_uso_y_direccion_exacta(idp):
    v, reto = _pkce()
    codigo = _codigo(idp, "varios/alvaro@varios.invalid", reto)
    assert _canjear(idp, codigo, "x" * 43).json()["error"] == "invalid_grant"  # verificador que no casa
    assert _canjear(idp, codigo, v).status_code == 400  # ya se ha gastado al fallar
    codigo = _codigo(idp, "varios/alvaro@varios.invalid", reto)
    assert _canjear(idp, codigo, v).status_code == 200
    assert _canjear(idp, codigo, v).json()["error"] == "invalid_grant"  # no se canjea dos veces
    # Otra dirección de vuelta (aunque solo cambie una barra), otro cliente, sin PKCE o un usuario que no es de prueba.
    params = {"response_type": "code", "client_id": "oficina", "redirect_uri": VUELTA, "code_challenge": reto,
              "code_challenge_method": "S256"}
    for cambio in ({"redirect_uri": VUELTA.rstrip("/")}, {"redirect_uri": "https://malo.invalid/oficina/"},
                   {"client_id": "otra"}, {"code_challenge_method": "plain"}, {"code_challenge": ""},
                   {"code_challenge": reto + "\n"}):  # «$» de Python deja pasar un salto de línea final (29/11)
        assert idp.get("/idp-simulado/authorize", params=params | cambio).status_code == 400, cambio
    # Solo formularios (como OAuth), sin el paquete python-multipart: un JSON no se acepta.
    assert idp.post("/idp-simulado/token", json={"grant_type": "authorization_code"}).status_code == 415
    r = idp.post("/idp-simulado/authorize", data={"usuario": "atalaya/gerente@atalaya.invalid", "client_id": "oficina",
                                                  "redirect_uri": VUELTA, "code_challenge": reto})
    assert r.status_code == 400


def test_el_codigo_caduca(idp, monkeypatch):
    v, reto = _pkce()
    codigo = _codigo(idp, "varios/juan@varios.invalid", reto)
    real = idp_simulado.time.monotonic
    monkeypatch.setattr(idp_simulado.time, "monotonic", lambda: real() + idp_simulado.VIDA_CODIGO_S + 1)
    assert _canjear(idp, codigo, v).json()["error"] == "invalid_grant"


def test_apagado_por_defecto_y_nunca_fuera_de_local(api, monkeypatch):  # noqa: F811
    api.base_url = "http://localhost:8000"
    assert api.get("/idp-simulado/estado").status_code == 404
    monkeypatch.setenv("VARIOS_IDP_SIMULADO", "1")
    monkeypatch.setenv("VARIOS_IDP_SIMULADO_USUARIOS", USUARIOS)
    for entorno, codigo in (("local", 200), ("pruebas", 200), ("produccion", 404), ("demo", 404)):
        monkeypatch.setenv("VARIOS_ENTORNO", entorno)
        ajustes.cache_clear()
        assert api.get("/idp-simulado/estado").status_code == codigo, entorno
        assert api.post("/idp-simulado/token", data={"grant_type": "authorization_code", "code": "x",
                                                     "redirect_uri": VUELTA, "client_id": "oficina"}
                        ).status_code in (400, 404)
    ajustes.cache_clear()


def test_la_pagina_de_entrada_escapa_y_no_pide_contrasena(idp):
    _, reto = _pkce()
    r = idp.get("/idp-simulado/authorize", params={"response_type": "code", "client_id": "oficina",
                                                    "redirect_uri": VUELTA, "state": '"><script>x</script>',
                                                    "code_challenge": reto, "code_challenge_method": "S256"})
    assert r.status_code == 200 and "<script>x" not in r.text
    assert not re.search(r'type="password"', r.text)
    assert r.headers["cache-control"] == "no-store"


def test_solo_responde_a_peticiones_a_este_ordenador(idp):
    """Repaso del 28/11: encendido y en local, pero pedido por otro nombre (un servidor con el .env.example copiado, o
    una web con DNS rebinding): 404, como si estuviera apagado. Por localhost, 127.0.0.1 o ::1 sí responde."""
    v, reto = _pkce()
    for host in ("varios.example", "192.168.1.20:8000", "localhost.varios.example", "testserver"):
        assert idp.get("/idp-simulado/estado", headers={"host": host}).status_code == 404, host
        assert idp.post("/idp-simulado/token", headers={"host": host},
                        data={"grant_type": "authorization_code"}).status_code == 404, host
        assert idp.get("/idp-simulado/authorize", headers={"host": host}, params={
            "response_type": "code", "client_id": "oficina", "redirect_uri": VUELTA, "state": "s",
            "code_challenge": reto, "code_challenge_method": "S256"}).status_code == 404, host
        # La que da el código (repaso del 29/11): con un usuario válido, tampoco responde desde otro Host.
        assert idp.post("/idp-simulado/authorize", headers={"host": host}, follow_redirects=False, data={
            "usuario": "varios/juan@varios.invalid", "client_id": "oficina", "redirect_uri": VUELTA,
            "code_challenge": reto, "state": "s"}).status_code == 404, host
    for host in ("localhost:8000", "127.0.0.1:8000", "[::1]:8000", "localhost"):
        assert idp.get("/idp-simulado/estado", headers={"host": host}).status_code == 200, host
    assert idp.post("/idp-simulado/authorize", headers={"host": "127.0.0.1:8000"}, follow_redirects=False, data={
        "usuario": "varios/juan@varios.invalid", "client_id": "oficina", "redirect_uri": VUELTA,
        "code_challenge": reto, "state": "s"}).status_code == 303


def test_con_el_secreto_de_ejemplo_se_dice_que_falta_en_vez_de_un_error_500(idp, monkeypatch):
    """24/12, primer arranque de verdad con Docker: quien copiaba .env.example y cambiaba solo las contraseñas veía la
    lista de usuarios y, al elegir uno, un 500 sin explicación."""
    from varios.api.identidad import SECRETO_DE_EJEMPLO

    v, reto = _pkce()
    params = {"response_type": "code", "client_id": "oficina", "redirect_uri": VUELTA, "code_challenge": reto,
              "code_challenge_method": "S256"}
    codigo = _codigo(idp, "varios/juan@varios.invalid", reto)
    monkeypatch.setenv("VARIOS_JWT_SECRETO", SECRETO_DE_EJEMPLO)
    ajustes.cache_clear()
    r = idp.get("/idp-simulado/authorize", params=params)
    assert r.status_code == 503 and "VARIOS_JWT_SECRETO" in r.text and "preparar_env" in r.text
    assert "juan@varios.invalid" not in r.text and SECRETO_DE_EJEMPLO not in r.text
    r = _canjear(idp, codigo, v)
    assert r.status_code == 400 and "VARIOS_JWT_SECRETO" in r.json()["error_description"]
    ajustes.cache_clear()
