"""El CEO limitado sobre la base de datos (Q0, punto 0 de docs/39): clasifica un encargo y guarda lo que decide.

Tres pasos, con la llamada al modelo fuera de toda transacción (puede tardar dos minutos y no debe tener bloqueado el
encargo mientras tanto):

1. el encargo pasa a EN_CLASIFICACION y se lee lo que hay que clasificar;
2. el modelo saca las señales y deciden las reglas fijas (`decision.evaluar`);
3. se guarda la decisión y el encargo va a donde lleva, en una sola transacción (`Repositorio.registrar_decision`).

Si el proceso cae entre medias, el encargo sigue en EN_CLASIFICACION y se vuelve a llamar. Si dos clasifican a la vez,
la segunda decisión se rechaza. Si el modelo falla, no se decide nada y queda en la auditoría. Si otra llamada no cabe
en el tope de gasto de la petición (NX1), pasa a una persona a la primera: repetirlo daría lo mismo.
"""

from __future__ import annotations

import copy
import hashlib
import json
import uuid
from dataclasses import replace

from sqlalchemy import Engine

from varios.db.gasto import GastoDePeticion
from varios.db.modelos import DecisionCeo
from varios.db.repositorio import Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.modelos.adaptador import TopeSuperado
from varios.procesos.reglas import Identidad, TransicionInvalida

from .decision import Campo, Encargo, Modelo, Resultado, evaluar
from .modelo_adaptador import VERSION_SISTEMA

TEXTO_NO_GUARDADO = "[lo señaló el modelo; su texto no se guarda]"
ESTADOS_QUE_SE_CLASIFICAN = ("RECIBIDO", "REABIERTO")


def huella_entrada(texto: str, documento: str | None) -> str:
    canon = json.dumps({"documento": documento, "texto": texto}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def clasificar(engine: Engine, quien: Identidad, solicitud_id: uuid.UUID, modelo: Modelo,
               clientes: dict[str, str] | None = None, documento: str | None = None) -> DecisionCeo:
    """Clasifica un encargo del cliente de `quien` y devuelve la decisión guardada.

    `documento` es el texto del adjunto: un dato, nunca una instrucción. Sin él, se usa el mensaje guardado con el
    encargo, si lo hay (Q1). `clientes` ({id: nombre}) sirve al detector
    fijo que reconoce el nombre de otro cliente; con la RLS la aplicación no puede leer los demás, así que quien llama
    lo pasa si lo tiene. Sin él, ese detector no ve nada y queda el modelo; el aislamiento no depende de ninguno de los
    dos: lo pone la base."""
    with sesion_de_cliente(engine, quien.tenant) as s:
        repo = Repositorio(s, quien)
        sol = repo.solicitud(solicitud_id, bloquear=True)
        if not quien.persona:
            repo.exigir_sin_parada()  # Q8: antes de llamar al modelo, no después
        sigue = sol.estado != "EN_CLASIFICACION" or repo.reintentar_clasificacion(sol)
        if sol.estado in ESTADOS_QUE_SE_CLASIFICAN:
            repo.mover_solicitud(sol.id, "EN_CLASIFICACION", "El CEO limitado clasifica el encargo")
        texto = "\n".join(x for x in (sol.titulo, sol.descripcion) if x)
        if documento is None:
            documento = "\n\n".join(d.contenido for d in repo.documentos(sol.id) if d.contenido) or None
        version, numero = sol.version, len(repo.decisiones(sol.id)) + 1
        de_fuera = bool(repo.mensajes(sol.id))
    if not sigue:
        raise TransicionInvalida("Ya se intentó clasificar varias veces sin acabar: una persona decide")
    ficha: dict = {}
    modelo = _con_tope(engine, quien, modelo, solicitud_id)
    try:
        r, ficha = evaluar(Encargo(id=str(solicitud_id), texto=texto, documento=documento), quien, modelo,
                           clientes or {})
        if de_fuera:
            r, ficha = _sin_texto_del_modelo(r, ficha)
        _anotar_llamadas(engine, quien, modelo, solicitud_id, ficha)
        with sesion_de_cliente(engine, quien.tenant) as s:
            return Repositorio(s, quien).registrar_decision(
                solicitud_id, numero=numero, version=version, huella_entrada=huella_entrada(texto, documento),
                ficha={k: c.model_dump() for k, c in ficha.items()}, decision=r.decision, riesgo=r.riesgo,
                motivo=r.motivo, reglas_ceo=r.reglas, modelo=getattr(modelo, "nombre", type(modelo).__name__))
    except TransicionInvalida:
        raise  # no ha fallado nada: otro clasificó antes, o hay una parada
    except Exception as e:
        if not ficha:  # falló la propia llamada: también queda
            _anotar_llamadas(engine, quien, modelo, solicitud_id, {})
        with sesion_de_cliente(engine, quien.tenant) as s:  # solo el tipo: el texto del error podría repetir el encargo
            Repositorio(s, quien).fallo_al_clasificar(solicitud_id, type(e).__name__,
                                                       str(e) if isinstance(e, TopeSuperado) else None)
        raise


def _con_tope(engine: Engine, quien: Identidad, modelo: Modelo, solicitud_id: uuid.UUID) -> Modelo:
    """El mismo modelo, con sus llamadas a cuenta de este encargo y su propio registro: así tampoco se mezclan con las
    de otro que se clasifique a la vez. Si no habla por el adaptador, no gasta y se queda igual."""
    adaptador = getattr(modelo, "adaptador", None)
    if adaptador is None:
        return modelo
    modelo = copy.copy(modelo)
    modelo.adaptador = replace(adaptador, registro=[], gasto=GastoDePeticion(
        engine, uuid.UUID(quien.tenant), solicitud_id))
    return modelo


def _sin_texto_del_modelo(r: Resultado, ficha: dict[str, Campo]) -> tuple[Resultado, dict[str, Campo]]:
    """Q8: con un mensaje de fuera, lo que el modelo escribe con sus palabras (`falta`, `requiere_profesional`) puede
    repetir un dato de salud, y la decisión y la auditoría no se borran. Se guarda que lo señaló, no qué escribió."""
    ficha = dict(ficha)
    for k in ("falta", "requiere_profesional"):
        c = ficha[k]
        if c.valor:
            ficha[k] = Campo(valor=[TEXTO_NO_GUARDADO] if isinstance(c.valor, list) else TEXTO_NO_GUARDADO,
                             certeza=c.certeza)
    if r.reglas and r.reglas[0] == "falta":
        r = r.model_copy(update={"motivo": "Falta información que cambia la solución: léelo en el mensaje"})
    return r, ficha


def _anotar_llamadas(engine: Engine, quien: Identidad, modelo: Modelo, solicitud_id: uuid.UUID, ficha: dict) -> None:
    """Si las señales vienen por el adaptador, su llamada queda en `ejecucion_modelo` (Q3), en su propia transacción: si
    después no se puede guardar la decisión, la llamada consta igual (Q8)."""
    adaptador = getattr(modelo, "adaptador", None)
    if adaptador is None:
        return
    no_vale = any(c.certeza == "desconocido" for c in ficha.values())
    with sesion_de_cliente(engine, quien.tenant) as s:
        for x in adaptador.registro:
            Repositorio(s, quien).anotar_llamada(
                x, VERSION_SISTEMA, "error" if x.resultado != "ok" else "rechazado" if no_vale else "ok", solicitud_id)
