"""Q16: la copia del sistema de referencia se restaura de verdad, en otra base, y se comprueba. Datos inventados."""

import json

import copia_bd
import pytest
from copia_bd import Fallo, Servidor, hacer, main, restaurar
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError

from varios.db.repositorio import Repositorio
from varios.db.sesion import motor, sesion_de_cliente
from varios.modelos.adaptador import Adaptador
from varios.seguros.expediente import Expediente
from varios.seguros.extraccion import simulado_de_casos
from varios.seguros.proceso import CeoSinSenales, ProcesoSiniestro, vuelta

from .apoyo_siniestro import CASO, agente, persona, preparar, recibir
from .test_ensayo_control_b import dos  # noqa: F401


def _url(sa: str) -> str:
    return sa.replace("postgresql+psycopg://", "postgresql://")


@pytest.fixture()
def srv(base):
    return Servidor(_url(base[0]))


@pytest.fixture()
def restaurada(base, srv):
    """Restaura una copia y da el motor de la aplicación sobre ella. Al acabar, borra la base."""
    hechas = []

    def f(copia):
        nombre, ficha = restaurar(srv, copia)
        e = motor(make_url(base[1]).set(database=nombre).render_as_string(hide_password=False))
        hechas.append((nombre, e))
        return e, nombre, ficha
    yield f
    for nombre, e in hechas:
        e.dispose()
        srv.sql(f'DROP DATABASE "{nombre}"', "postgres")


def _vuelta(engine, ca):
    return vuelta(engine, agente(ca), ProcesoSiniestro(Adaptador(simulado_de_casos(), dormir=lambda _: None)),
                  CeoSinSenales())


def _partes(engine, ca):
    with sesion_de_cliente(engine, ca) as s:
        return s.execute(text("SELECT count(*) FROM uso_herramienta WHERE herramienta = 'aseguradora.abrir_parte' "
                              "AND resultado = 'ok'")).scalar()


def test_se_restaura_igual_y_no_repite_lo_que_se_abrio_despues(motor_app, dos, srv, restaurada, tmp_path):  # noqa: F811
    """El caso que da miedo: la copia es de cuando el parte estaba aprobado y sin abrir. Después se abrió. Al
    restaurar, el programa lo abriría otra vez."""
    ca, ua = dos["A"]
    sid = recibir(motor_app, ca, CASO["S01"].mensaje).solicitud_id
    _vuelta(motor_app, ca)
    with sesion_de_cliente(motor_app, ca) as s:
        Expediente(Repositorio(s, persona(ca, dos["tA"], "operador"))).revisar(sid, "aceptada", "Mirado")
    _vuelta(motor_app, ca)
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, persona(ca, ua))
        ap = next(x for x in repo.esperan_a_persona() if x["tipo"] == "aprobacion")
        repo.decidir_aprobacion(ap["aprobacion_id"], True, "Correcto")
    copia = hacer(srv, tmp_path)
    _vuelta(motor_app, ca)
    assert _partes(motor_app, ca) == 1

    nueva, _, ficha = restaurada(copia)
    assert ficha["tablas"]["documento"][0] >= 1 and _partes(nueva, ca) == 0
    _vuelta(nueva, ca)
    assert _partes(nueva, ca) == 0  # está parado: no lo repite
    with sesion_de_cliente(nueva, ca) as s:
        repo = Repositorio(s, persona(ca, ua))
        p = repo.parada_activa()
        assert p.puesta_por == "sistema:restauracion" and "Restaurado de la copia" in p.motivo
        repo.quitar_parada(p.id, "Mirado con la aseguradora: ese parte no llegó a abrirse")  # solo una persona
    _vuelta(nueva, ca)
    assert _partes(nueva, ca) == 1  # y sigue por donde iba, con la secuencia de la auditoría en su sitio
    with sesion_de_cliente(motor_app, ca) as s:
        assert Repositorio(s, persona(ca, ua)).parada_activa() is None  # la de antes no se ha tocado


def test_en_la_restaurada_los_clientes_siguen_separados(motor_app, motor_admin, dos_clientes, srv, restaurada,
                                                        tmp_path):
    preparar(motor_admin, dos_clientes)
    (ca, _), (cb, _) = dos_clientes["A"], dos_clientes["B"]
    recibir(motor_app, ca, CASO["S01"].mensaje)
    nueva, *_ = restaurada(hacer(srv, tmp_path))
    cuenta = text("SELECT count(*) FROM documento")
    with sesion_de_cliente(nueva, ca) as s:
        assert s.execute(cuenta).scalar() == 1
    with sesion_de_cliente(nueva, cb) as s:
        assert s.execute(cuenta).scalar() == 0
    with nueva.connect() as c:
        assert c.execute(cuenta).scalar() == 0  # sin cliente, nada
    with pytest.raises(DBAPIError), sesion_de_cliente(nueva, ca) as s:
        s.execute(text("UPDATE evento_auditoria SET motivo = 'x'"))


def test_una_copia_danada_no_se_restaura(srv, tmp_path):
    copia = hacer(srv, tmp_path)
    assert copia.stat().st_mode & 0o077 == 0 and copia.with_suffix(".json").stat().st_mode & 0o077 == 0
    datos = bytearray(copia.read_bytes())
    datos[len(datos) // 2] ^= 1
    copia.write_bytes(datos)
    with pytest.raises(Fallo, match="dañada"):
        restaurar(srv, copia, "nunca")
    copia.with_suffix(".json").unlink()
    with pytest.raises(Fallo, match="los dos archivos"):
        restaurar(srv, copia, "nunca")
    assert srv.sql("SELECT count(*) FROM pg_database WHERE datname = 'nunca'", "postgres") == "0"


def test_no_pisa_una_base_que_ya_existe(srv, tmp_path):
    copia = hacer(srv, tmp_path)
    antes = srv.sql("SELECT count(*) FROM evento_auditoria")
    with pytest.raises(Fallo, match="no pisa nada"):
        restaurar(srv, copia, srv.base)
    with pytest.raises(Fallo, match="minúsculas"):
        restaurar(srv, copia, 'x"; DROP')
    assert srv.sql("SELECT count(*) FROM evento_auditoria") == antes


def test_si_no_queda_igual_lo_dice(srv, tmp_path):
    copia = hacer(srv, tmp_path)
    ficha = copia.with_suffix(".json")
    d = json.loads(ficha.read_text())
    d["tablas"]["cliente"][0] += 1
    d["seguridad"].append("politica|inventada")
    ficha.write_text(json.dumps(d))
    try:
        with pytest.raises(Fallo) as e:
            restaurar(srv, copia, "mal_restaurada")
        assert "Tabla cliente" in str(e.value) and "Protección que falta: politica|inventada" in str(e.value)
    finally:
        srv.sql("DROP DATABASE IF EXISTS mal_restaurada", "postgres")


def test_lo_que_entra_mientras_se_copia_no_la_estropea(srv, motor_admin, restaurada, tmp_path, monkeypatch):
    """Entra un cliente entre contar y copiar: la copia es del instante de la cuenta."""
    de_verdad = Servidor.lanzar

    def lanzar(self, orden, **k):
        if "pg_dump" in orden:
            with motor_admin.begin() as c:
                c.execute(text("INSERT INTO cliente (id, nombre, slug) VALUES (gen_random_uuid(), 'Tarde (inventado)', "
                               "'tarde-' || gen_random_uuid())"))
        return de_verdad(self, orden, **k)
    monkeypatch.setattr(Servidor, "lanzar", lanzar)
    antes = int(srv.sql("SELECT count(*) FROM cliente"))
    _, _, ficha = restaurada(hacer(srv, tmp_path))
    assert ficha["tablas"]["cliente"][0] == antes == int(srv.sql("SELECT count(*) FROM cliente")) - 1


def test_no_deja_copias_a_medias_ni_dentro_del_repositorio(base, srv, tmp_path, monkeypatch, capsys):
    with pytest.raises(Fallo, match="repositorio"):
        hacer(srv, copia_bd.RAIZ / "copias")
    de_verdad = Servidor.lanzar
    monkeypatch.setattr(Servidor, "lanzar", lambda self, orden, **k: de_verdad(
        self, [*orden, "--no-existe"] if "pg_dump" in orden else orden, **k))
    with pytest.raises(Fallo):
        hacer(srv, tmp_path)
    assert list(tmp_path.iterdir()) == []
    assert main(["--url", _url(base[0]).rsplit("/", 1)[0] + "/template1", "hacer", str(tmp_path)]) == 1
    assert "no es la del sistema" in capsys.readouterr().err


def test_la_orden_entera(base, srv, tmp_path, capsys):
    url = _url(base[0])
    assert main(["--url", url, "hacer", str(tmp_path)]) == 0
    [copia] = tmp_path.glob("*.dump")
    assert "No va cifrada" in capsys.readouterr().out
    try:
        assert main(["--url", url, "restaurar", str(copia), "--base", "de_la_orden"]) == 0
        assert "PARADOS" in capsys.readouterr().out
        e = create_engine(make_url(base[0]).set(database="de_la_orden"))
        with e.connect() as c:
            # Todos, y del todo: la base la comparten otras pruebas, que dejan paradas de una sola capacidad.
            sin_parar = c.execute(text("SELECT count(*) FROM cliente c WHERE NOT EXISTS (SELECT 1 FROM parada p WHERE "
                                       "p.cliente_id = c.id AND p.capacidad IS NULL AND p.quitada_en IS NULL)"))
            assert sin_parar.scalar() == 0
        e.dispose()
    finally:
        srv.sql("DROP DATABASE IF EXISTS de_la_orden", "postgres")


def test_un_intento_fallido_no_deja_nada_en_medio(srv, tmp_path, monkeypatch):
    """R4: la base a medias se quedaba, y repetir la orden de la hoja decía «Ya existe»."""
    copia, de_verdad = hacer(srv, tmp_path), Servidor.lanzar
    with monkeypatch.context() as m:
        m.setattr(Servidor, "lanzar", lambda self, orden, **k: de_verdad(
            self, [*orden, "--no-existe"] if "pg_restore" in orden else orden, **k))
        with pytest.raises(Fallo):
            restaurar(srv, copia, "otra_vez")
    try:
        assert restaurar(srv, copia, "otra_vez")[0] == "otra_vez"
    finally:
        srv.sql("DROP DATABASE IF EXISTS otra_vez", "postgres")


def test_si_no_queda_igual_tambien_esta_parada(base, srv, tmp_path, dos_clientes):
    copia = hacer(srv, tmp_path)
    ficha = copia.with_suffix(".json")
    d = json.loads(ficha.read_text())
    d["tablas"]["cliente"][0] += 1
    ficha.write_text(json.dumps(d))
    try:
        with pytest.raises(Fallo, match="No la uses"):
            restaurar(srv, copia, "mal_y_parada")
        assert int(srv.sql("SELECT count(*) FROM cliente", "mal_y_parada")) > 0
        assert srv.sql("SELECT count(*) FROM cliente c WHERE NOT EXISTS (SELECT 1 FROM parada p WHERE p.cliente_id = "
                       "c.id AND p.capacidad IS NULL AND p.quitada_en IS NULL)", "mal_y_parada") == "0"
    finally:
        srv.sql("DROP DATABASE IF EXISTS mal_y_parada", "postgres")


def test_un_pg_dump_mas_nuevo_que_la_base_no_hace_copias_que_no_se_restauran(base, tmp_path, monkeypatch):
    """GitHub, 29/12/2026: cliente 18 y base 16. La copia salía bien y al restaurarla no entraba."""
    for p in ("pg_dump", "pg_restore"):
        (tmp_path / p).write_text('#!/bin/sh\necho "pg_dump (PostgreSQL) 99.1"\n')
        (tmp_path / p).chmod(0o755)
    srv = Servidor(_url(base[0]))
    srv.entorno["PATH"] = f"{tmp_path}:{srv.entorno['PATH']}"
    monkeypatch.setattr(copia_bd, "CLIENTES", ("/no/existe/{}",))
    with pytest.raises(Fallo, match="no se podría restaurar"):
        hacer(srv, tmp_path / "copias")
    assert not list((tmp_path / "copias").glob("*"))
    # Si el de su versión está en el ordenador, lo encuentra solo
    casa = tmp_path / "suyo"
    casa.mkdir()
    version = srv.sql("SHOW server_version").split()[0]
    for p in ("pg_dump", "pg_restore"):
        (casa / p).write_text(f'#!/bin/sh\necho "pg_dump (PostgreSQL) {version}"\n')
        (casa / p).chmod(0o755)
    monkeypatch.setattr(copia_bd, "CLIENTES", ("/no/existe/{}", str(casa)))
    srv.casar()
    assert srv.entorno["PATH"].startswith(str(casa))
