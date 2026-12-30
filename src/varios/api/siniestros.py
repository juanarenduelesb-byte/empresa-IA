"""La bandeja del siniestro para quien hace de tramitador (Q7, punto d de docs/39).

Leer: una lista y un detalle con todo lo del siniestro. Decidir: las rutas de siempre (`/revision`, `/aprobaciones`,
`/documentos`, `/paradas`). `POST /siniestros/avanzar` hace lo que toca sin una persona; mientras no haya un modelo de
verdad ni decidido quién lo lanza, solo existe con `VARIOS_SINIESTROS_SIMULADOS=1` en local y con el modelo SIMULADO.
"""

from __future__ import annotations

import uuid
from typing import Annotated, get_args

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import Engine, select

from varios.config import ajustes
from varios.db.modelos import Documento, Usuario
from varios.db.repositorio import NoEncontrado
from varios.modelos.adaptador import Adaptador
from varios.procesos.reglas import ROL_APROBADOR, AprobacionInvalida, Identidad
from varios.seguros.apertura import Ramo, dominio
from varios.seguros.expediente import Expediente
from varios.seguros.extraccion import causas, simulado_de_casos
from varios.seguros.metricas import metricas
from varios.seguros.proceso import CeoSinSenales, ProcesoSiniestro, vuelta

from .idp_simulado import ENTORNOS
from .oficina import Ctx, _aprobacion, _documento, obtener_motor

router = APIRouter(prefix="/siniestros", tags=["siniestros"])
# Lo que más urge primero: un siniestro sale una vez en la lista, con lo que le falta.
ORDEN = ("aprobacion", "paso_humano", "tarea_parada", "plan_parado", "encargo", "plazo_libro", "carta")


def _le_toca(repo, tipo: str, encargo_id: uuid.UUID) -> bool:
    """Si quien mira puede hacer lo que falta (NV4). Aprobar pide el rol y no haber revisado los datos; es solo para
    enseñarlo en su sitio: quien lo impide de verdad es la aprobación."""
    return tipo not in ("aprobacion", "carta") or repo.quien.persona and ROL_APROBADOR in repo.quien.roles and \
        repo.quien.usuario not in repo.revisores(encargo_id)


def _otra_aprueba(repo, encargo_id: uuid.UUID) -> bool:
    """Si, aparte de quien mira, queda alguien que podría aprobar este siniestro."""
    fuera = {repo.quien.usuario, *repo.revisores(encargo_id)}
    return any(ROL_APROBADOR in u.roles and str(u.id) not in fuera for u in repo.sesion.scalars(select(Usuario).where(
        Usuario.cliente_id == repo.cliente_id, Usuario.es_persona.is_(True), Usuario.activo.is_(True))))


def _simulado() -> bool:
    return ajustes().siniestros_simulados and ajustes().entorno in ENTORNOS


@router.get("")
def bandeja(ctx: Ctx) -> dict:
    """Los siniestros del cliente del token, con lo que espera cada uno."""
    with ctx.abrir() as repo:
        docs = {d.solicitud_id: d for d in repo.sesion.scalars(select(Documento).where(
            Documento.cliente_id == repo.cliente_id, Documento.canal.is_not(None)))}
        espera: dict[uuid.UUID, dict] = {}
        todo = repo.esperan_a_persona() + Expediente(repo).cartas_por_aprobar()
        plazo = {x["encargo_id"]: x["motivo"] for x in todo if x["tipo"] == "plazo_libro"}
        for x in sorted(todo, key=lambda x: ORDEN.index(x["tipo"])):
            espera.setdefault(x["encargo_id"], x)
        lista, por_abrir = [], repo.aprobado_sin_abrir()
        for s in repo.solicitudes():
            if s.id in docs:
                p, r = Expediente(repo).propuesta(s.id), Expediente(repo).revision(s.id)
                x = next(iter(reversed(repo.extracciones(s.id))), None)
                v = (r or x).valores if x else {}
                lista.append({"id": str(s.id), "titulo": s.titulo, "estado": s.estado, "riesgo": s.riesgo,
                              "canal": docs[s.id].canal, "recibido_el": docs[s.id].recibido_el.isoformat(),
                              "espera": espera[s.id]["tipo"] if s.id in espera else None,
                              "te_toca": s.id in espera and _le_toca(repo, espera[s.id]["tipo"], s.id),
                              "plazo_libro": plazo.get(s.id), "por_abrir": s.id in por_abrir,
                              "poliza": v.get("poliza_numero"), "ramo": v.get("ramo"), "causa": v.get("causa"),
                              "accion": (r or p).resultado["accion"] if p else None,
                              "excepciones": (r or p).resultado["excepciones"] if p else []})
        # Q10: primero, a los que se les acaba el plazo; después, lo que solo falta aprobar.
        lista.sort(key=lambda x: (x["plazo_libro"] is None,
                                  not (x["te_toca"] and x["espera"] in ("aprobacion", "carta"))))
        return {"siniestros": lista, "se_puede_avanzar": _simulado(),
                "excepciones": {e["id"]: e["nombre"] for e in dominio()["excepciones"]}}


@router.get("/metricas")
def ver_metricas(ctx: Ctx) -> dict:
    """Q15: tiempo, lectura sin corregir, lo que acaba en una persona y coste de la IA, solo del cliente del token."""
    with ctx.abrir() as repo:
        return metricas(repo)


@router.get("/{encargo_id}")
def detalle(encargo_id: uuid.UUID, ctx: Ctx) -> dict:
    """Todo lo de un siniestro en una llamada: mensaje, decisión, hechos, reglas, revisión, aprobación y libro."""
    with ctx.abrir() as repo:
        sol = repo.solicitud(encargo_id)
        docs = [d for d in repo.documentos(sol.id) if d.canal is not None]
        if not docs:
            raise NoEncontrado(str(encargo_id))  # un encargo que no es un siniestro
        x = next(iter(reversed(repo.extracciones(sol.id))), None)
        nombres = repo.nombres()
        exp = Expediente(repo).ver(sol.id)
        if exp["carta"] and exp["carta"]["decision"]:
            exp["carta"]["decision"]["nombre"] = nombres.get(exp["carta"]["decision"]["por"], "")
        espera = [y for y in repo.esperan_a_persona() if y["encargo_id"] == sol.id]
        if exp["revision"]:
            exp["revision"]["nombre"] = nombres.get(exp["revision"]["revisado_por"], "")
        return {
            "id": str(sol.id), "titulo": sol.titulo, "estado": sol.estado, "riesgo": sol.riesgo,
            "mensaje": _documento(docs[-1]) | {"parecidos": [
                {"encargo_id": str(p.solicitud_id), "recibido_el": p.recibido_el.isoformat(), "canal": p.canal}
                for p in repo.parecidos(docs[-1])]},
            "decision": next(({"decision": d.decision, "motivo": d.motivo, "modelo": d.modelo}
                              for d in reversed(repo.decisiones(sol.id))), None),
            "extraccion": x and {"valores": x.valores, "desconocidos": x.desconocidos, "notas": x.notas,
                                 "modelo": x.modelo},
            **exp,
            "aprobacion": next((_aprobacion(a) | {"intentada": repo.intentada(a)}
                                for a in reversed(repo.aprobaciones(sol.id)) if a.tarea_id), None),
            "tareas": [{"id": str(t.id), "paso": (t.clave_idempotencia or "").rsplit(":", 1)[-1], "estado": t.estado,
                        "omitida": t.omitida, "error": t.ultimo_error if t.estado == "blocked" else None}
                       for t in repo.tareas(sol.id) if t.plan_id is not None],
            "espera": [y["tipo"] for y in espera],
            "por_abrir": sol.id in repo.aprobado_sin_abrir(),
            "plazo_libro": next((y["motivo"] for y in espera if y["tipo"] == "plazo_libro"), None),
            # Quien revisó alguna vez los datos no aprueba la apertura (Q4), aunque la última revisión sea de otro.
            "revisores": repo.revisores(sol.id), "otra_aprueba": _otra_aprueba(repo, sol.id),
            "historia": [{"momento": e.momento.isoformat(), "actor": nombres.get(e.actor, e.actor), "accion": e.accion,
                          "despues": e.despues, "motivo": e.motivo} for e in repo.eventos(sol.id)],
            "opciones": {"ramo": list(get_args(Ramo)), "causa": list(causas()),
                         "remitente": ["asegurado", "tomador", "beneficiario", "tercero"]},
        }


@router.post("/avanzar")
def avanzar(ctx: Ctx, engine: Annotated[Engine, Depends(obtener_motor)]) -> dict:
    """Hace lo que toca ahora en el cliente del token, con su agente. La persona lo pide; lo hace el agente, que no
    puede revisar ni aprobar."""
    if not _simulado():
        raise HTTPException(404, "No encontrado")
    with ctx.abrir() as repo:
        if not repo.quien.persona:
            raise AprobacionInvalida("Solo una persona lo pide desde la oficina")
        agente = repo.sesion.scalar(select(Usuario.id).where(
            Usuario.cliente_id == repo.cliente_id, Usuario.es_persona.is_(False), Usuario.activo.is_(True))
            .order_by(Usuario.creado_en, Usuario.id).limit(1))
        cliente = repo.quien.tenant
    if agente is None:
        raise HTTPException(409, "Este cliente no tiene un agente que haga el trabajo")
    quien = Identidad(usuario=str(agente), tenant=cliente, persona=False)
    hechas = vuelta(engine, quien, ProcesoSiniestro(Adaptador(simulado_de_casos())), CeoSinSenales())
    return {"tareas": hechas, "simulado": True}


