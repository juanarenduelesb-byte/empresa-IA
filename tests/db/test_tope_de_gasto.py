"""NX1: tope de gasto de IA por petición. Proveedor simulado con un precio inventado: no mide ni gasta nada."""

import threading
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from varios.ceo.decision import Senales
from varios.ceo.modelo_adaptador import ModeloPorAdaptador
from varios.config import TOPE_PETICION_POR_DEFECTO_EUR, Ajustes
from varios.db.gasto import GastoDePeticion
from varios.db.repositorio import Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.modelos.adaptador import Adaptador, Peticion, Precio, ProveedorSimulado, TopeSuperado, peor_intento
from varios.procesos.reintentos import Agotado, ErrorClasificado
from varios.seguros.extraccion import simulado_de_casos
from varios.seguros.metricas import PARADO, metricas
from varios.seguros.proceso import CeoSinSenales, ProcesoSiniestro, vuelta

from .apoyo_siniestro import CASO, agente, persona, preparar, recibir

PRECIO = Precio(3.0, 15.0)  # inventado
P = Peticion("sistema", "mensaje", "prueba", max_tokens=1000)
PEOR = peor_intento(P, PRECIO)


@pytest.fixture()
def tope(monkeypatch):
    """Pone el tope (None: sin poner)."""
    def pone(eur):
        monkeypatch.setattr("varios.config.ajustes", lambda: Ajustes(_env_file=None, tope_peticion_eur=eur))
    pone(None)
    return pone


@pytest.fixture()
def cliente(motor_admin, dos_clientes):
    preparar(motor_admin, dos_clientes)
    return dos_clientes["A"]


def adaptador(gasto=None, responder=lambda p: "respuesta corta", **kw):
    prov = ProveedorSimulado(responder, **{k: kw.pop(k) for k in ("fallos",) if k in kw})
    return Adaptador(prov, precio=PRECIO, gasto=gasto, dormir=lambda _: None, **kw)


def cuenta(motor_app, cliente, solicitud=None):
    return GastoDePeticion(motor_app, cliente[0], solicitud or uuid.uuid4())


def test_justo_en_el_tope_cabe_y_una_millonesima_menos_no(motor_app, cliente, tope):
    tope(PEOR)
    assert adaptador(cuenta(motor_app, cliente)).completar(P).texto == "respuesta corta"
    tope(PEOR - 0.000001)
    g = cuenta(motor_app, cliente)
    a = adaptador(g, responder=lambda p: pytest.fail("No se podía llamar"))
    with pytest.raises(TopeSuperado):
        a.completar(P)
    assert g.gastado() == 0 and a.registro == []  # ni se reserva ni consta una llamada que no hubo


def test_suma_todas_las_llamadas_y_cuenta_lo_que_costaron(motor_app, cliente, tope):
    g = cuenta(motor_app, cliente)
    a = adaptador(g)
    tope(PEOR * 1.05)  # dos por lo peor no caben; por lo que cuestan de verdad, sí
    a.completar(P)
    real = Decimal(str(a.registro[0].coste_eur))
    assert g.gastado() == real < Decimal(str(PEOR))
    a.completar(P)
    assert g.gastado() == 2 * real
    with pytest.raises(TopeSuperado):
        for _ in range(100):
            a.completar(P)
    assert g.gastado() <= Decimal(str(PEOR * 1.05))


def test_cada_peticion_lleva_su_cuenta(motor_app, cliente, tope):
    tope(PEOR)
    fallo = [ErrorClasificado("permanente", "x")]
    una, otra = cuenta(motor_app, cliente), cuenta(motor_app, cliente)
    with pytest.raises(ErrorClasificado):
        adaptador(una, fallos=fallo).completar(P)  # se queda con todo el hueco de la primera
    with pytest.raises(TopeSuperado):
        adaptador(una).completar(P)
    assert adaptador(otra).completar(P)


def test_los_reintentos_cuentan_y_se_paran_a_mitad(motor_app, cliente, tope):
    def caidas():
        return [ErrorClasificado("transitorio", "caído") for _ in range(3)]
    tope(PEOR * 3.01)
    g = cuenta(motor_app, cliente)
    with pytest.raises(Agotado):
        adaptador(g, fallos=caidas()).completar(P)
    assert float(g.gastado()) == pytest.approx(3 * PEOR, abs=1e-5)  # no se sabe si se cobraron: por lo peor
    tope(PEOR * 2.5)
    g = cuenta(motor_app, cliente)
    a = adaptador(g, fallos=caidas())
    with pytest.raises(TopeSuperado):
        a.completar(P)
    assert a.registro[0].intentos == 2 and len(a.proveedor.fallos) == 1  # la tercera no salió


def test_si_no_dice_sus_tokens_cuenta_por_lo_peor(motor_app, cliente, tope):
    g = cuenta(motor_app, cliente)
    adaptador(g, responder=lambda p: "").completar(P)
    assert float(g.gastado()) == pytest.approx(PEOR, abs=1e-6)


def test_varias_a_la_vez_no_gastan_el_mismo_hueco(motor_app, cliente, tope):
    tope(PEOR * 3.5)
    g, salida, todas = cuenta(motor_app, cliente), [], threading.Barrier(8)
    dentro = threading.Semaphore(0)

    def llamar():
        def responder(p):
            dentro.acquire(timeout=10)  # nadie contesta hasta que todas han pedido sitio
            return "respuesta corta"
        todas.wait()
        try:
            adaptador(g, responder=responder).completar(P)
            salida.append("ok")
        except TopeSuperado:
            salida.append("tope")
            if salida.count("tope") == 5:
                dentro.release(8)
    hilos = [threading.Thread(target=llamar) for _ in range(8)]
    [h.start() for h in hilos]
    [h.join(30) for h in hilos]
    assert sorted(salida) == ["ok"] * 3 + ["tope"] * 5


def test_sin_precio_un_modelo_de_verdad_no_se_llama(motor_app, cliente, tope):
    a = Adaptador(ProveedorSimulado(lambda p: pytest.fail("No se podía llamar"), nombre="otro"),
                  gasto=cuenta(motor_app, cliente))
    with pytest.raises(TopeSuperado, match="precio"):
        a.completar(P)


def test_sin_tope_puesto_usa_el_suyo_y_lo_dice(motor_app, cliente, tope):
    caro = Precio(3.0, TOPE_PETICION_POR_DEFECTO_EUR * 1000)  # solo la salida ya vale el tope
    a = Adaptador(ProveedorSimulado(lambda p: "x"), precio=caro, gasto=cuenta(motor_app, cliente))
    with pytest.raises(TopeSuperado, match="nadie ha puesto otro") as e:
        a.completar(P)
    assert "0,50 €" in str(e.value)
    tope(0.2)
    with pytest.raises(TopeSuperado) as e:
        a.completar(P)
    assert "0,20 €" in str(e.value) and "nadie" not in str(e.value)


def test_el_tope_se_escribe_con_coma_vacio_o_mal(monkeypatch):
    for escrito, sale in (("", None), (" ", None), ("0,75", 0.75), ("1.5", 1.5), ("0", 0.0)):
        monkeypatch.setenv("VARIOS_TOPE_PETICION_EUR", escrito)
        assert Ajustes(_env_file=None).tope_peticion_eur == sale
    for malo in ("-1", "nan", "inf", "mucho"):
        monkeypatch.setenv("VARIOS_TOPE_PETICION_EUR", malo)
        with pytest.raises(ValueError):
            Ajustes(_env_file=None)


# --- en el proceso ------------------------------------------------------------------------------------
def proceso(proveedor=None):
    return ProcesoSiniestro(Adaptador(proveedor or simulado_de_casos(), precio=PRECIO, dormir=lambda _: None))


def ceo(responder=None):
    return ModeloPorAdaptador(adaptador(responder=responder or (lambda p: Senales().model_dump_json())))


def mira(motor_app, cliente, sid):
    with sesion_de_cliente(motor_app, cliente[0]) as s:
        r = Repositorio(s, persona(*cliente))
        return (r.solicitud(sid).estado, r.extracciones(sid), [x for x in r.esperan_a_persona()
                if x["encargo_id"] == sid], [e.motivo for e in r.eventos(sid)], metricas(r))


def test_si_no_cabe_leer_el_siniestro_se_para_y_va_a_una_persona(motor_app, cliente, tope):
    sid = recibir(motor_app, cliente[0], CASO["S01"].mensaje).solicitud_id
    tope(0.001)
    vuelta(motor_app, agente(cliente[0]), proceso(), CeoSinSenales())
    estado, leido, espera, _, cifras = mira(motor_app, cliente, sid)
    assert estado == "ESCALADO" and leido == []  # nada a medias que parezca leído
    assert any(x["tipo"] == "tarea_parada" and x["motivo"].startswith("Tope de gasto de IA") for x in espera)
    assert cifras["a_persona"]["motivos"] == [{"motivo": PARADO, "casos": 1}]
    assert cifras["ia"]["llamadas"] == 0 and cifras["tope_ia"] == {"eur": 0.001, "por_defecto": False}
    vuelta(motor_app, agente(cliente[0]), proceso(), CeoSinSenales())  # otra vuelta no lo repite
    assert mira(motor_app, cliente, sid)[0] == "ESCALADO"


def test_si_no_cabe_clasificar_va_a_una_persona_a_la_primera(motor_app, cliente, tope):
    sid = recibir(motor_app, cliente[0], CASO["S01"].mensaje).solicitud_id
    tope(0.001)
    modelo = ceo(lambda p: pytest.fail("No se podía llamar"))
    vuelta(motor_app, agente(cliente[0]), proceso(), modelo)
    estado, _, espera, historia, cifras = mira(motor_app, cliente, sid)
    assert estado == "ESCALADO" and [x["tipo"] for x in espera] == ["encargo"]
    assert any("Tope de gasto de IA" in m for m in historia)
    assert cifras["a_persona"] == {"casos": 1, "motivos": [{"motivo": PARADO, "casos": 1}]}


def test_el_ceo_y_la_lectura_van_a_la_misma_cuenta(motor_app, cliente, tope):
    sid = recibir(motor_app, cliente[0], CASO["S01"].mensaje).solicitud_id
    vuelta(motor_app, agente(cliente[0]), proceso(), ceo())
    with sesion_de_cliente(motor_app, cliente[0]) as s:
        costes = s.execute(text("SELECT coste_eur FROM ejecucion_modelo WHERE solicitud_id = :s"), {"s": sid}).scalars()
        costes = list(costes)
    assert len(costes) == 2 and cuenta(motor_app, cliente, sid).gastado() == pytest.approx(sum(costes), abs=2e-6)
    assert mira(motor_app, cliente, sid)[1]  # con el tope de fábrica, un siniestro corriente se lee


def test_un_error_que_deshace_el_paso_no_borra_lo_gastado(motor_app, cliente, tope, monkeypatch):
    sid = recibir(motor_app, cliente[0], CASO["S01"].mensaje).solicitud_id

    def rompe(*a, **k):
        raise RuntimeError("se cae al guardar")
    monkeypatch.setattr(Repositorio, "guardar_extraccion", rompe)
    vuelta(motor_app, agente(cliente[0]), proceso(), CeoSinSenales())
    estado, leido, *_ = mira(motor_app, cliente, sid)
    assert (estado, leido) == ("ESCALADO", []) and cuenta(motor_app, cliente, sid).gastado() > 0


def test_nadie_cambia_ni_ve_la_cuenta_de_otro(motor_app, cliente, dos_clientes, tope):
    g = cuenta(motor_app, cliente)
    adaptador(g).completar(P)
    otro = GastoDePeticion(motor_app, dos_clientes["B"][0], g.solicitud_id)
    assert otro.gastado() == 0 < g.gastado()
    for orden in ("UPDATE gasto_ia SET eur = 0", "DELETE FROM gasto_ia"):
        with pytest.raises(ProgrammingError), sesion_de_cliente(motor_app, cliente[0]) as s:
            s.execute(text(orden))
