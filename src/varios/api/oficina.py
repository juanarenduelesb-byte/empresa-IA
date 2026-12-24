"""Encargos, tareas y aprobaciones de la oficina sobre PostgreSQL (N3a y N3c, M-041).

Cada petición: token verificado → usuario activo de un cliente activo (el del token) → una transacción con ese
cliente fijado (RLS) → el repositorio aplica las reglas y deja un evento de auditoría por cambio. Cualquier
`cliente_id` en el cuerpo se ignora. Lo de otro cliente responde 404, igual que lo que no existe (OWASP IDOR).
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime
from functools import lru_cache
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import Engine, select

from varios.config import ajustes
from varios.db.modelos import CANALES, LARGO_MENSAJE, RECLAMACIONES, RIESGOS, Cliente, Usuario
from varios.db.repositorio import MAQUINA, MAQUINA_TAREA, ClaveReutilizada, NoEncontrado, Repositorio
from varios.db.sesion import motor, sesion_de_cliente
from varios.procesos.motor import AprobacionInvalida, Identidad, TransicionInvalida
from varios.procesos.reglas import MensajeNoValido
from varios.seguros.expediente import Expediente, ver_anotacion

from .identidad import NoAutenticado, verificar

router = APIRouter(tags=["oficina"])
_portador = HTTPBearer(auto_error=False)


@lru_cache
def _motor_de(url: str | None) -> Engine:
    return motor(url)


def obtener_motor() -> Engine:
    """Un motor (y un grupo de conexiones) por dirección de la base, compartido por la API y `/health`. Se sustituye
    en las pruebas por el motor de la base de pruebas."""
    return _motor_de(ajustes().database_url)


class Credencial(BaseModel):
    usuario_id: uuid.UUID
    cliente_id: uuid.UUID


def credencial(cred: Annotated[HTTPAuthorizationCredentials | None, Depends(_portador)]) -> Credencial:
    """Solo verifica el token. El usuario se comprueba en la misma transacción que el trabajo (`abrir`)."""
    if cred is None:
        raise _no_autenticado()
    try:
        usuario_id, cliente_id = verificar(cred.credentials)
    except NoAutenticado:
        raise _no_autenticado() from None
    return Credencial(usuario_id=usuario_id, cliente_id=cliente_id)


def _no_autenticado() -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, "No autenticado", headers={"WWW-Authenticate": "Bearer"})


def _quien_entra(s, c: Credencial) -> tuple[Usuario, Cliente]:
    """El usuario del token, activo, de un cliente activo. Repaso del 29/11 (05:30): `cliente.activo` existía pero no se
    miraba, así que un cliente dado de baja seguía entrando con sus usuarios. Responde igual que un token no válido."""
    u = s.scalar(select(Usuario).where(Usuario.id == c.usuario_id, Usuario.cliente_id == c.cliente_id))
    cliente = s.get(Cliente, c.cliente_id)
    if u is None or not u.activo or cliente is None or not cliente.activo:
        raise _no_autenticado()
    return u, cliente


class Contexto:
    """Una transacción por petición con el cliente del token fijado. Si algo falla, no se guarda nada."""

    def __init__(self, c: Annotated[Credencial, Depends(credencial)],
                 engine: Annotated[Engine, Depends(obtener_motor)]) -> None:
        self.c, self.engine = c, engine

    def _repositorio(self, s) -> Repositorio:
        u, _cliente = _quien_entra(s, self.c)
        quien = Identidad(usuario=str(u.id), tenant=str(self.c.cliente_id), roles=frozenset(u.roles or []),
                          persona=u.es_persona)
        return Repositorio(s, quien)

    @contextmanager
    def abrir(self) -> Iterator[Repositorio]:
        # Primero, en su propia transacción, caducan las aprobaciones vencidas de este cliente (N3c). Va aparte para
        # que una petición que falla (por ejemplo, decidir lo que acaba de caducar) no deshaga la caducidad.
        with sesion_de_cliente(self.engine, self.c.cliente_id) as s:
            self._repositorio(s).caducar_vencidas()
        with sesion_de_cliente(self.engine, self.c.cliente_id) as s:
            yield self._repositorio(s)


def errores_de_dominio(app) -> None:
    """Traduce las reglas del repositorio a HTTP. La transacción ya se ha deshecho al llegar aquí."""
    from fastapi.responses import JSONResponse

    # Solo errores del dominio, con mensajes escritos por nosotros. Un ValueError cualquiera no se traduce: su texto
    # podría enseñar detalles internos (hoja de FastAPI de OWASP). La validación de entrada la hace Pydantic (422).
    codigos = {NoEncontrado: 404, AprobacionInvalida: 403, TransicionInvalida: 409, ClaveReutilizada: 422,
               MensajeNoValido: 422}
    for clase, codigo in codigos.items():
        def manejar(_peticion, exc, codigo=codigo, clase=clase):
            detalle = "No encontrado" if clase is NoEncontrado else str(exc)
            return JSONResponse({"detail": detalle}, status_code=codigo)
        app.add_exception_handler(clase, manejar)


Ctx = Annotated[Contexto, Depends()]


# --- Esquemas: lo que entra no trae cliente ni autor; si los trae, se ignoran (extra="ignore"). ---
class Entrada(BaseModel):
    model_config = ConfigDict(extra="ignore")

    @model_validator(mode="before")
    @classmethod
    def _sin_nulos(cls, datos: Any) -> Any:
        """PostgreSQL no guarda el carácter nulo en un texto: sin esto era un error 500 (Q8)."""
        if _lleva_nulo(datos):
            raise ValueError("Hay caracteres nulos")
        return datos


MAX_NIVELES = 20  # ninguna petición de la oficina anida tanto


def _lleva_nulo(datos: Any) -> bool:
    """Sin recursión: con miles de listas anidadas, recorrerlas (o repetirlas en el error 422) era un error 500."""
    por_ver = [(datos, 0)]
    while por_ver:
        x, nivel = por_ver.pop()
        if nivel > MAX_NIVELES:
            raise HTTPException(422, "Petición con demasiados niveles")
        if isinstance(x, str) and "\x00" in x:
            return True
        hijos = [*x.keys(), *x.values()] if isinstance(x, dict) else x if isinstance(x, list) else ()
        por_ver += [(h, nivel + 1) for h in hijos]
    return False


class EncargoNuevo(Entrada):
    titulo: str = Field(min_length=1, max_length=300)
    descripcion: str = ""
    riesgo: Literal[RIESGOS] = "bajo"  # type: ignore[valid-type]


class CambioEstado(Entrada):
    a: str
    motivo: str = Field(min_length=1)
    clave_idempotencia: str | None = Field(default=None, max_length=200)


class TareaNueva(Entrada):
    titulo: str = Field(min_length=1, max_length=300)
    responsable: str = Field(min_length=1, max_length=200)
    clave_idempotencia: str | None = Field(default=None, max_length=200)


class PeticionAprobacion(Entrada):
    objeto: str = Field(default="entregable", max_length=200)
    motivo: str = ""


class MensajeNuevo(Entrada):
    texto: str = Field(min_length=1, max_length=LARGO_MENSAJE)
    canal: Literal[CANALES]
    recibido_el: date | None = None  # sin fecha, hoy


class SalidaCuarentena(Entrada):
    a: Literal["aceptado", "rechazado"]
    motivo: str = Field(min_length=1, max_length=500)


class RevisionNueva(Entrada):
    decision: Literal["aceptada", "corregida", "devuelta"]
    correcciones: dict[str, Any] = Field(default_factory=dict, max_length=30)
    motivo: str = Field(min_length=1, max_length=500)


class DecisionCarta(Entrada):
    huella: str = Field(min_length=64, max_length=64)
    decision: Literal["aprobada", "rechazada"]
    motivo: str = Field(min_length=1, max_length=500)


class Motivo(Entrada):
    motivo: str = Field(min_length=1, max_length=500)


class AperturaComprobada(Entrada):
    abierto: bool
    numero_parte: str | None = Field(default=None, min_length=1, max_length=100)
    motivo: str = Field(min_length=1, max_length=500)


class CambioLibro(Entrada):
    fecha_liquidacion: date | None = None
    reclamacion: Literal[RECLAMACIONES] | None = None
    motivo: str = Field(min_length=1, max_length=500)


class NuevaParada(Entrada):
    motivo: str = Field(min_length=1, max_length=500)
    capacidad: str | None = Field(default=None, max_length=100)  # sin capacidad: todo el cliente


class QuitarParada(Entrada):
    motivo: str = Field(min_length=1, max_length=500)


class Posposicion(Entrada):
    hasta: AwareDatetime
    motivo: str = Field(default="", max_length=500)


class CambioTarea(Entrada):
    a: str
    motivo: str = Field(min_length=1)
    clave_idempotencia: str | None = Field(default=None, max_length=200)


class Decision(Entrada):
    decision: Literal["aprobada", "rechazada"]
    motivo: str = Field(min_length=1)
    # Solo cuenta al rechazar: devolver para rehacer (por defecto) o rechazar del todo (Guía v1.4 §4).
    si_rechaza: Literal["RETRABAJO", "RECHAZADO"] = "RETRABAJO"


def _iso(d) -> str | None:
    return d.isoformat() if d else None


def _encargo(s, aprobacion=None, tareas=None, cambios=None, nombres=None) -> dict:
    """El encargo y, en la lista, su última aprobación, sus tareas y el último cambio de estado de cada uno: la oficina
    se rehace solo con esto (N3c) y ve lo que movió otra persona u otra oficina (N3d)."""
    e = {"id": str(s.id), "titulo": s.titulo, "descripcion": s.descripcion, "estado": s.estado, "riesgo": s.riesgo,
         "version": s.version, "autor_id": str(s.autor_id), "creado_en": s.creado_en.isoformat(),
         "pospuesto_hasta": _iso(s.pospuesto_hasta)}
    if aprobacion is not None or tareas is not None:
        e["aprobacion"] = _aprobacion(aprobacion) if aprobacion is not None else None
        e["tareas"] = [_tarea(t, cambios, nombres) for t in tareas or []]
        e["ultimo_cambio"] = _cambio((cambios or {}).get(f"solicitud:{s.id}"), nombres)
    return e


def _cambio(ev, nombres) -> dict | None:
    """Quién (identificador y nombre, nunca el correo), cuándo, de qué estado a cuál y por qué."""
    if ev is None:
        return None
    return {"actor": ev.actor, "nombre": (nombres or {}).get(ev.actor, ev.actor), "de": ev.antes, "a": ev.despues,
            "motivo": ev.motivo, "momento": _iso(ev.momento)}


def _tarea(t, cambios=None, nombres=None) -> dict:
    d = {"id": str(t.id), "encargo_id": str(t.solicitud_id), "titulo": t.titulo, "responsable": t.responsable,
         "estado": t.estado, "clave_idempotencia": t.clave_idempotencia,
         "plan_id": str(t.plan_id) if t.plan_id else None, "depende_de": list(t.depende_de or []),
         "intentos": t.intentos, "max_intentos": t.max_intentos, "ultimo_error_tipo": t.ultimo_error_tipo,
         "proxima_ejecucion": _iso(t.proxima_ejecucion)}
    if cambios is not None:
        d["ultimo_cambio"] = _cambio(cambios.get(f"tarea:{t.id}"), nombres)
    return d


def _aprobacion(a) -> dict:
    return {"id": str(a.id), "encargo_id": str(a.solicitud_id), "objeto": a.objeto, "version": a.version,
            "solicitada_por": a.solicitada_por, "aprobador_id": str(a.aprobador_id) if a.aprobador_id else None,
            "decision": a.decision, "motivo": a.motivo, "creado_en": _iso(a.creado_en),
            "caduca_en": _iso(a.caduca_en), "decidida_en": _iso(a.decidida_en),
            # P4: las de una capacidad van ligadas a su tarea y a la huella de los parámetros exactos
            "tarea_id": str(a.tarea_id) if a.tarea_id else None, "capacidad": a.capacidad,
            "huella_parametros": a.huella_parametros, "usada_en": _iso(a.usada_en)}


def _documento(d) -> dict:
    """El texto va marcado: quien lo enseñe o se lo dé a un modelo lo trata como dato (Guía v1.4 §5.1)."""
    return {"id": str(d.id), "encargo_id": str(d.solicitud_id) if d.solicitud_id else None, "nombre": d.nombre,
            "canal": d.canal, "recibido_el": _iso(d.recibido_el), "estado": d.estado, "no_confiable": d.no_confiable,
            "avisos": d.avisos, "huella_sha256": d.huella_sha256, "contenido": d.contenido,
            "contenido_borrado_en": _iso(d.contenido_borrado_en), "creado_en": _iso(d.creado_en)}


def _parada(p) -> dict:
    return {"id": str(p.id), "capacidad": p.capacidad, "motivo": p.motivo, "puesta_por": p.puesta_por,
            "puesta_en": _iso(p.puesta_en), "quitada_por": p.quitada_por, "quitada_en": _iso(p.quitada_en),
            "motivo_quitar": p.motivo_quitar}


@router.get("/definiciones/encargo")
def definicion_encargo(c: Annotated[Credencial, Depends(credencial)]) -> dict:
    """Transiciones de encargo.json, para que la oficina no copie la tabla (la fuente sigue siendo el JSON)."""
    return {"id": MAQUINA.id, "version": MAQUINA.version, "inicial": MAQUINA.inicial,
            "transiciones": {k: sorted(v) for k, v in MAQUINA.transiciones.items()}}


@router.post("/encargos", status_code=201)
def crear_encargo(datos: EncargoNuevo, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        sol = repo.crear_solicitud(uuid.UUID(repo.quien.usuario), datos.titulo, datos.descripcion, datos.riesgo)
        return _encargo(sol)


@router.get("/encargos")
def listar_encargos(ctx: Ctx) -> list[dict]:
    with ctx.abrir() as repo:
        aprob, tareas = repo.ultimas_aprobaciones(), {}
        for t in repo.tareas_del_cliente():
            tareas.setdefault(t.solicitud_id, []).append(t)
        cambios, nombres = repo.ultimos_cambios(), repo.nombres()
        return [_encargo(s, aprob.get(s.id), tareas.get(s.id, []), cambios, nombres) for s in repo.solicitudes()]


@router.get("/encargos/{encargo_id}")
def ver_encargo(encargo_id: uuid.UUID, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        return _encargo(repo.solicitud(encargo_id))


@router.post("/encargos/{encargo_id}/estado")
def cambiar_estado(encargo_id: uuid.UUID, datos: CambioEstado, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        return _encargo(repo.mover_solicitud(encargo_id, datos.a, datos.motivo, datos.clave_idempotencia))


@router.post("/encargos/{encargo_id}/posponer")
def posponer(encargo_id: uuid.UUID, datos: Posposicion, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        return _encargo(repo.posponer(encargo_id, datos.hasta, datos.motivo))


@router.post("/tareas/{tarea_id}/estado")
def cambiar_estado_tarea(tarea_id: uuid.UUID, datos: CambioTarea, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        return _tarea(repo.mover_tarea(tarea_id, datos.a, datos.motivo, datos.clave_idempotencia))


@router.get("/definiciones/tarea")
def definicion_tarea(c: Annotated[Credencial, Depends(credencial)]) -> dict:
    return {"id": MAQUINA_TAREA.id, "version": MAQUINA_TAREA.version, "inicial": MAQUINA_TAREA.inicial,
            "transiciones": {k: sorted(v) for k, v in MAQUINA_TAREA.transiciones.items()}}


@router.post("/encargos/{encargo_id}/tareas", status_code=201)
def crear_tarea(encargo_id: uuid.UUID, datos: TareaNueva, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        t, _ = repo.crear_tarea(encargo_id, datos.titulo, datos.responsable, datos.clave_idempotencia)
        return _tarea(t)


@router.post("/encargos/{encargo_id}/plan")
def crear_plan(encargo_id: uuid.UUID, ctx: Ctx) -> dict:
    """P1: plan del proceso de referencia (apertura-siniestro) con una tarea por paso. Repetirlo no duplica nada.
    La definición no llega en la petición: la elige el servidor."""
    with ctx.abrir() as repo:
        plan, tareas = repo.crear_plan(encargo_id)
        return {"id": str(plan.id), "encargo_id": str(plan.solicitud_id), "definicion": plan.contenido["definicion"],
                "version": plan.contenido["version"], "tareas": [_tarea(t) for t in tareas]}


@router.get("/encargos/{encargo_id}/tareas")
def listar_tareas(encargo_id: uuid.UUID, ctx: Ctx) -> list[dict]:
    with ctx.abrir() as repo:
        return [_tarea(t) for t in repo.tareas(encargo_id)]


@router.post("/encargos/{encargo_id}/aprobaciones", status_code=201)
def pedir_aprobacion(encargo_id: uuid.UUID, datos: PeticionAprobacion, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        return _aprobacion(repo.pedir_aprobacion(encargo_id, datos.objeto, datos.motivo))


@router.get("/encargos/{encargo_id}/aprobaciones")
def listar_aprobaciones(encargo_id: uuid.UUID, ctx: Ctx) -> list[dict]:
    with ctx.abrir() as repo:
        return [_aprobacion(a) for a in repo.aprobaciones(encargo_id)]


@router.post("/aprobaciones/{aprobacion_id}/decision")
def decidir(aprobacion_id: uuid.UUID, datos: Decision, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        return _aprobacion(repo.decidir_aprobacion(aprobacion_id, datos.decision == "aprobada", datos.motivo,
                                                     datos.si_rechaza))


@router.get("/pendientes")
def lo_que_espera(ctx: Ctx) -> list[dict]:
    """Q2: lo que no avanza sin una persona (encargos que esperan, aprobaciones de capacidad, pasos humanos que tocan y
    tareas paradas), solo del cliente de la identidad."""
    with ctx.abrir() as repo:
        return [{k: str(v) if isinstance(v, uuid.UUID) else v for k, v in x.items()}
                for x in repo.esperan_a_persona() + Expediente(repo).cartas_por_aprobar()]


@router.get("/paradas")
def listar_paradas(ctx: Ctx) -> list[dict]:
    """Las paradas del cliente de la identidad, puestas y quitadas (P4)."""
    with ctx.abrir() as repo:
        return [_parada(p) for p in repo.paradas()]


@router.post("/paradas", status_code=201)
def poner_parada(datos: NuevaParada, ctx: Ctx) -> dict:
    """Botón de parada (P4): solo una persona con rol de aprobación; para lo de su cliente y nada más."""
    with ctx.abrir() as repo:
        return _parada(repo.poner_parada(datos.motivo, datos.capacidad))


@router.post("/paradas/{parada_id}/quitar")
def quitar_parada(parada_id: uuid.UUID, datos: QuitarParada, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        return _parada(repo.quitar_parada(parada_id, datos.motivo))


@router.post("/mensajes", status_code=201)
def recibir_mensaje(datos: MensajeNuevo, ctx: Ctx, respuesta: Response) -> dict:
    """Q1: el mensaje de un siniestro entra como documento en cuarentena, con su encargo. El mismo texto otra vez
    responde 200 con el que ya hay."""
    with ctx.abrir() as repo:
        doc, nuevo = repo.recibir_mensaje(datos.texto, datos.canal, datos.recibido_el or datetime.now(UTC).date())
        if not nuevo:
            respuesta.status_code = 200
        return dict(_documento(doc), nuevo=nuevo)


@router.get("/encargos/{encargo_id}/documentos")
def listar_documentos(encargo_id: uuid.UUID, ctx: Ctx) -> list[dict]:
    with ctx.abrir() as repo:
        return [_documento(d) for d in repo.documentos(encargo_id)]


@router.post("/documentos/{documento_id}/estado")
def sacar_de_cuarentena(documento_id: uuid.UUID, datos: SalidaCuarentena, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        return _documento(repo.salir_de_cuarentena(documento_id, datos.a, datos.motivo))


@router.post("/documentos/{documento_id}/borrar")
def borrar_texto(documento_id: uuid.UUID, datos: Motivo, ctx: Ctx) -> dict:
    """Q8 (D-024): una persona ve un dato de salud que nadie marcó y borra el texto. Queda la huella."""
    with ctx.abrir() as repo:
        if not repo.quien.persona:
            raise AprobacionInvalida("Solo una persona borra un mensaje a mano")
        return _documento(repo.borrar_contenido(documento_id, datos.motivo))


@router.post("/encargos/{encargo_id}/apertura-comprobada")
def apertura_comprobada(encargo_id: uuid.UUID, datos: AperturaComprobada, ctx: Ctx) -> dict:
    """Q8: se llamó a la aseguradora y no consta cómo acabó. Una persona que puede aprobar dice qué pasó."""
    with ctx.abrir() as repo:
        t = repo.tarea_del_paso(encargo_id, "abrir")
        repo.comprobar_intento(t.id, datos.abierto, datos.motivo,
                               {"numero_parte": datos.numero_parte} if datos.numero_parte else None)
        return Expediente(repo).ver(encargo_id)


@router.get("/encargos/{encargo_id}/extracciones")
def listar_extracciones(encargo_id: uuid.UUID, ctx: Ctx) -> list[dict]:
    """Los hechos que sacó el modelo, tal como salieron, y lo que no consta (Q3)."""
    with ctx.abrir() as repo:
        return [{"id": str(x.id), "encargo_id": str(x.solicitud_id), "documento_id": str(x.documento_id),
                 "numero": x.numero, "valores": x.valores, "desconocidos": x.desconocidos, "notas": x.notas,
                 "modelo": x.modelo, "creado_en": _iso(x.creado_en)} for x in repo.extracciones(encargo_id)]


@router.get("/encargos/{encargo_id}/expediente")
def ver_expediente(encargo_id: uuid.UUID, ctx: Ctx) -> dict:
    """Lo que proponen las reglas y lo que decidió el tramitador (Q4)."""
    with ctx.abrir() as repo:
        return Expediente(repo).ver(encargo_id)


@router.post("/encargos/{encargo_id}/revision", status_code=201)
def revisar(encargo_id: uuid.UUID, datos: RevisionNueva, ctx: Ctx) -> dict:
    """El tramitador acepta, corrige o devuelve (Q4). Solo una persona del cliente del token."""
    with ctx.abrir() as repo:
        Expediente(repo).revisar(encargo_id, datos.decision, datos.motivo, datos.correcciones)
        return Expediente(repo).ver(encargo_id)


@router.post("/encargos/{encargo_id}/leer-a-mano", status_code=201)
def leer_a_mano(encargo_id: uuid.UUID, datos: Motivo, ctx: Ctx) -> dict:
    """El modelo no pudo leer el mensaje: una persona rellena los datos al revisarlo."""
    with ctx.abrir() as repo:
        Expediente(repo).leer_a_mano(encargo_id, datos.motivo)
        return Expediente(repo).ver(encargo_id)


@router.post("/encargos/{encargo_id}/carta", status_code=201)
def decidir_carta(encargo_id: uuid.UUID, datos: DecisionCarta, ctx: Ctx) -> dict:
    """Aprueba o rechaza el borrador de carta (Q11), con la huella del texto que se ha leído. **No envía nada.**"""
    with ctx.abrir() as repo:
        Expediente(repo).decidir_carta(encargo_id, datos.huella, datos.decision == "aprobada", datos.motivo)
        return Expediente(repo).ver(encargo_id)


@router.get("/libro-siniestros")
def ver_libro(ctx: Ctx) -> list[dict]:
    """Libro-registro de siniestros del cliente del token (RD 287/2021, art. 15 c; Q5)."""
    with ctx.abrir() as repo:
        exp = Expediente(repo)
        return [ver_anotacion(a, exp.rectificacion(a)) for a in exp.libro()]


@router.post("/libro-siniestros/{anotacion_id}")
def cambiar_libro(anotacion_id: uuid.UUID, datos: CambioLibro, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        exp = Expediente(repo)
        a = exp.actualizar_libro(anotacion_id, datos.motivo, datos.fecha_liquidacion, datos.reclamacion)
        return ver_anotacion(a, exp.rectificacion(a))


@router.get("/encargos/{encargo_id}/decisiones")
def listar_decisiones(encargo_id: uuid.UUID, ctx: Ctx) -> list[dict]:
    """Las decisiones del CEO sobre el encargo, en orden (Q0). Solo lectura: decide `varios.ceo.servicio.clasificar`."""
    with ctx.abrir() as repo:
        return [{"id": str(d.id), "encargo_id": str(d.solicitud_id), "numero": d.numero, "version": d.version,
                 "decision": d.decision, "riesgo": d.riesgo, "motivo": d.motivo, "reglas": d.reglas, "ficha": d.ficha,
                 "modelo": d.modelo, "decidida_por": d.decidida_por, "creado_en": _iso(d.creado_en)}
                for d in repo.decisiones(encargo_id)]


@router.get("/encargos/{encargo_id}/auditoria")
def auditoria(encargo_id: uuid.UUID, ctx: Ctx) -> list[dict]:
    with ctx.abrir() as repo:
        return [{"id": e.id, "momento": e.momento.isoformat(), "actor": e.actor, "accion": e.accion, "objeto": e.objeto,
                 "antes": e.antes, "despues": e.despues, "motivo": e.motivo} for e in repo.eventos(encargo_id)]


@router.get("/yo")
def yo(c: Annotated[Credencial, Depends(credencial)], engine: Annotated[Engine, Depends(obtener_motor)]) -> dict:
    """Quién ha entrado (S3b), para que la oficina lo enseñe. Todo sale del token verificado y de la base: nombre,
    cliente y roles de Varios, nunca de lo que diga el token sobre ellos."""
    with sesion_de_cliente(engine, c.cliente_id) as s:
        u, cliente = _quien_entra(s, c)
        return {"usuario_id": str(u.id), "nombre": u.nombre, "cliente_id": str(c.cliente_id),
                "cliente": cliente.nombre, "roles": list(u.roles or []), "es_persona": u.es_persona}
