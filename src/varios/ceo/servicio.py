"""El CEO limitado sobre la base de datos (Q0, punto 0 de docs/39): clasifica un encargo y guarda lo que decide.

Tres pasos, con la llamada al modelo fuera de toda transacción (puede tardar dos minutos y no debe tener bloqueado el
encargo mientras tanto):

1. el encargo pasa a EN_CLASIFICACION y se lee lo que hay que clasificar;
2. el modelo saca las señales y deciden las reglas fijas (`decision.evaluar`);
3. se guarda la decisión y el encargo va a donde lleva, en una sola transacción (`Repositorio.registrar_decision`).

Si el proceso cae entre medias, el encargo sigue en EN_CLASIFICACION y se vuelve a llamar. Si dos clasifican a la vez,
la segunda decisión se rechaza. Si el modelo falla, no se decide nada y queda en la auditoría.
"""

from __future__ import annotations

import hashlib
import json
import uuid

from sqlalchemy import Engine

from varios.db.modelos import DecisionCeo
from varios.db.repositorio import Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.procesos.reglas import Identidad

from .decision import Encargo, Modelo, evaluar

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
        if sol.estado in ESTADOS_QUE_SE_CLASIFICAN:
            repo.mover_solicitud(sol.id, "EN_CLASIFICACION", "El CEO limitado clasifica el encargo")
        texto = "\n".join(x for x in (sol.titulo, sol.descripcion) if x)
        if documento is None:
            documento = "\n\n".join(d.contenido for d in repo.documentos(sol.id) if d.contenido) or None
        version, numero = sol.version, len(repo.decisiones(sol.id)) + 1
    try:
        r, ficha = evaluar(Encargo(id=str(solicitud_id), texto=texto, documento=documento), quien, modelo,
                           clientes or {})
    except Exception as e:
        with sesion_de_cliente(engine, quien.tenant) as s:  # solo el tipo: el texto del error podría repetir el encargo
            Repositorio(s, quien).registrar("clasificacion_fallo", f"solicitud:{solicitud_id}", "EN_CLASIFICACION",
                                            "EN_CLASIFICACION", f"Sin decisión: {type(e).__name__}",
                                            solicitud=str(solicitud_id))
        raise
    with sesion_de_cliente(engine, quien.tenant) as s:
        return Repositorio(s, quien).registrar_decision(
            solicitud_id, numero=numero, version=version, huella_entrada=huella_entrada(texto, documento),
            ficha={k: c.model_dump() for k, c in ficha.items()}, decision=r.decision, riesgo=r.riesgo,
            motivo=r.motivo, reglas_ceo=r.reglas, modelo=getattr(modelo, "nombre", type(modelo).__name__))
