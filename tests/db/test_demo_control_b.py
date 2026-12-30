"""Q13: la demostración del guion del Control B enseña lo que dice el guion. Base aparte; todo inventado y simulado."""

from datetime import date

import pytest
from alembic import command
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from varios.db.repositorio import Repositorio
from varios.db.semilla import _id, cargar
from varios.db.sesion import sesion_de_cliente
from varios.procesos.reglas import Identidad
from varios.seguros import demo
from varios.seguros.expediente import Expediente

from .conftest import _alembic, crear_base

HOY = date(2027, 1, 15)


@pytest.fixture(scope="module")
def engine(servidor):
    admin = crear_base(servidor)
    command.upgrade(_alembic(admin), "head")
    cargar(admin)
    demo.preparar(admin)
    e = create_engine(make_url(admin).set(username="varios_app", password="solo-pruebas"))
    assert demo.recibir(e) == {"atalaya": 16, "senuelo": 4}
    assert demo.recibir_del_guion(e, HOY) == 4
    yield e
    e.dispose()


def _mensaje(repo, texto):
    for s in repo.solicitudes():
        for d in repo.mensajes(s.id):
            if d.nombre and texto(d):
                return s, d
    raise AssertionError("no está")


def test_lo_que_ensena_el_guion(engine, monkeypatch):
    monkeypatch.setattr("varios.db.repositorio.hoy_es", lambda: HOY)
    quien = Identidad(str(_id("usuario", "atalaya", "gerente@atalaya.invalid")), str(_id("cliente", "atalaya")),
                      frozenset({"aprobador"}))
    with sesion_de_cliente(engine, quien.tenant) as s:
        r = Repositorio(s, quien)
        rep, doc = _mensaje(r, lambda d: d.avisos == ["posible_repetido"])
        assert rep.estado == "ESCALADO" and len(r.parecidos(doc)) == 1
        mala, doc = _mensaje(r, lambda d: d.avisos == ["instrucciones_escondidas"])
        assert mala.estado == "ESCALADO" and doc.estado == "cuarentena" and r.extracciones(mala.id) == []
        herido, doc = _mensaje(r, lambda d: d.contenido_borrado_en is not None)
        assert doc.contenido is None and Expediente(r).propuesta(herido.id).resultado["accion"] == "pasar_a_persona"
        [plazo] = r.sin_anotar()
        assert plazo["quedan_dias"] == 17 and r.mensajes(plazo["encargo_id"])[0].canal == "formulario"


def test_repetirla_no_duplica(engine):
    assert demo.recibir_del_guion(engine, HOY) == 0


def test_los_siniestros_no_salen_dos_veces(engine):
    """NV4: la semilla trae los mismos casos como encargos sueltos; tras la demostración solo queda el mensaje."""
    quien = Identidad(str(_id("usuario", "atalaya", "gerente@atalaya.invalid")), str(_id("cliente", "atalaya")),
                      frozenset({"aprobador"}))
    with sesion_de_cliente(engine, quien.tenant) as s:
        titulos = [x.titulo for x in Repositorio(s, quien).solicitudes()]
        assert not [t for t in titulos if t.startswith("Siniestro S")]
        assert len([t for t in titulos if t.startswith("Control A")]) > 5  # lo demás de la semilla sigue
