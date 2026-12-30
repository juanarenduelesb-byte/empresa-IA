"""Las cuatro cifras del proceso que un cliente entiende (Q15, S10): tiempo por caso, cuántos salen sin corregir, cuáles
acaban en una persona y por qué, y lo que cuesta la IA. Se calculan al pedirlas con lo que ya está guardado.

- Van siempre con el recuento: con pocos casos, un porcentaje suelto engaña.
- El tiempo es de reloj, desde que el mensaje entra en el programa, e incluye la espera a las personas. **No es lo que
  trabaja nadie** ni lo que se ahorra: para eso hay que medir antes cómo se hace hoy.
- «Sin corregir» compara lo que leyó el modelo con lo que dejó la persona. Con el modelo simulado no mide a una IA.
- Un coste que no se conoce se dice; no se pone cero.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from statistics import median

from sqlalchemy import select

from varios.config import tope_por_peticion
from varios.db.modelos import Documento, EjecucionModelo, UsoHerramienta
from varios.db.repositorio import Repositorio

from .apertura import dominio
from .expediente import A_MANO, Expediente

APERTURA = "aseguradora.abrir_parte"
PARADO, DEVUELTO = "El programa se paró y lo tiene que mirar alguien", "Quien lo revisó lo devolvió"


def _tiempos(minutos: list[float]) -> dict | None:
    if not minutos:
        return None
    return {"casos": len(minutos), "mediana_min": round(median(minutos), 1), "menor_min": round(min(minutos), 1),
            "mayor_min": round(max(minutos), 1)}


def _minutos(desde: datetime, hasta: datetime) -> float:
    return max((hasta - desde).total_seconds() / 60, 0.0)


def _lectura(revision, modelo: str) -> str:
    """Cómo dejó la persona lo que había leído el modelo."""
    if modelo == A_MANO:
        return "a_mano"
    if any(c["extraido"] is not None for c in revision.correcciones.values()):
        return "corregidos"
    return "completados" if revision.correcciones else "sin_tocar"


def _motivos(resultado: dict) -> list[str]:
    nombres = {e["id"]: e["nombre"] for e in dominio()["excepciones"]}
    llevan = {*dominio()["reglas"]["bloquean"]["lista"], "EX-08"}  # las que mandan el caso a una persona
    return [nombres[x] for x in resultado["excepciones"] if x in llevan]


def metricas(repo: Repositorio) -> dict:
    exp, cliente = Expediente(repo), repo.cliente_id
    entro = {d.solicitud_id: d.creado_en for d in repo.sesion.scalars(select(Documento).where(
        Documento.cliente_id == cliente, Documento.canal.is_not(None), Documento.solicitud_id.is_not(None)))}
    abierto = {u.tarea_id: u.creado_en for u in repo.sesion.scalars(select(UsoHerramienta).where(
        UsoHerramienta.cliente_id == cliente, UsoHerramienta.herramienta == APERTURA,
        UsoHerramienta.resultado == "ok"))}
    a_revision, a_parte, lecturas, motivos, a_persona = [], [], Counter(), Counter(), 0
    for sid, desde in entro.items():
        tareas = [t for t in repo.tareas(sid) if t.plan_id is not None]
        a_parte += [_minutos(desde, abierto[t.id]) for t in tareas if t.id in abierto]
        r, p = exp.revision(sid), exp.propuesta(sid)
        if r is not None and r.decision != "devuelta":
            a_revision.append(_minutos(desde, r.creado_en))
            modelo = next(x.modelo for x in repo.extracciones(sid) if x.id == r.extraccion_id)
            lecturas[_lectura(r, modelo)] += 1
        suyos = _motivos((r or p).resultado) if p is not None else []
        if r is not None and r.decision == "devuelta":
            suyos.append(DEVUELTO)
        elif any(t.estado == "blocked" for t in tareas):
            suyos.append(PARADO)
        if not tareas and (d := next(iter(reversed(repo.decisiones(sid))), None)) and d.decision != "CONTINUAR":
            suyos.append(d.motivo)
        elif not tareas and d is None and repo.solicitud(sid).estado == "ESCALADO":
            suyos.append(PARADO)  # NX1: se paró antes de clasificarlo y no contaba en ningún sitio
        a_persona += bool(suyos)
        motivos.update(suyos)
    revisados = sum(lecturas.values())
    return {
        "siniestros": len(entro), "revisados": revisados,
        "tiempo": {"hasta_revisar": _tiempos(a_revision), "hasta_abrir": _tiempos(a_parte)},
        "lectura": {k: lecturas[k] for k in ("sin_tocar", "completados", "corregidos", "a_mano")} | {
            "por_ciento_sin_tocar": round(100 * lecturas["sin_tocar"] / revisados) if revisados else None},
        # Un caso puede tener varios motivos: suman más que los casos.
        "a_persona": {"casos": a_persona, "motivos": [{"motivo": m, "casos": n} for m, n in
                                                     sorted(motivos.items(), key=lambda x: (-x[1], x[0]))]},
        "ia": _ia(repo, set(entro)),
        "tope_ia": dict(zip(("eur", "por_defecto"), tope_por_peticion(), strict=True)),  # NX1
    }


def _ia(repo: Repositorio, siniestros: set) -> dict:
    llamadas = [e for e in repo.sesion.scalars(select(EjecucionModelo).where(
        EjecucionModelo.cliente_id == repo.cliente_id)) if e.solicitud_id in siniestros]
    casos = {e.solicitud_id for e in llamadas}
    simuladas = sum(e.proveedor == "simulado" for e in llamadas)
    con_precio = [e.coste_eur for e in llamadas if e.coste_eur is not None]
    completo = bool(llamadas) and not simuladas and len(con_precio) == len(llamadas)
    return {"llamadas": len(llamadas), "simuladas": simuladas, "sin_precio": len(llamadas) - len(con_precio),
            "coste_eur": float(sum(con_precio)) if completo else None,
            "por_caso_eur": float(sum(con_precio) / len(casos)) if completo else None}
