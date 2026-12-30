"""Los pasos de `apertura-siniestro.json` hechos con código (S8; docs/39, sección 4).

Q3: `leer` y `extraer`. Q4: `reglas`; `revisar` es de una persona (`expediente.Expediente.revisar`).
Q5: `abrir` (simulado, con aprobación) y `registrar` (libro de siniestros). Cada paso es una
función que recibe un `Trabajo` del ejecutor (`varios.db.ejecutor`), usa las capacidades por la puerta y escribe al
final. Las capacidades van atadas al cliente de la sesión y a la tarea: aunque se les pida un documento de otro encargo,
no lo dan.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, replace

from sqlalchemy import Engine, select

from varios.ceo.decision import Modelo, Senales
from varios.ceo.servicio import clasificar
from varios.db.ejecutor import Ejecutor, Paso, Trabajo
from varios.db.gasto import GastoDePeticion
from varios.db.modelos import Documento, Plan, Solicitud, Tarea
from varios.db.puerta import IMPLEMENTACIONES
from varios.db.repositorio import NoEncontrado, Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.modelos.adaptador import Adaptador, TiempoAgotado
from varios.procesos.reglas import AprobacionInvalida, Identidad, TransicionInvalida
from varios.procesos.reintentos import Agotado, ErrorClasificado

from . import extraccion
from .expediente import MOTIVO_SALUD, Expediente


def mensaje_de(repo: Repositorio, solicitud_id: uuid.UUID) -> Documento:
    """El mensaje del siniestro. Uno por encargo: si hay varios o ninguno, lo mira una persona."""
    docs = [d for d in repo.documentos(solicitud_id) if d.canal is not None]
    if len(docs) != 1:
        raise ErrorClasificado("permanente", f"El encargo tiene {len(docs)} mensajes y se esperaba uno")
    return docs[0]


def _texto(doc: Documento) -> str:
    if doc.contenido is None:
        raise ErrorClasificado("politica", "El texto del mensaje se borró: lo lleva una persona")
    if hashlib.sha256(doc.contenido.encode("utf-8")).hexdigest() != doc.huella_sha256:
        raise ErrorClasificado("seguridad", "El texto del mensaje no casa con su huella")
    return doc.contenido


@dataclass
class ProcesoSiniestro:
    adaptador: Adaptador

    def pasos(self) -> dict[str, Paso]:
        return {"leer": self.leer, "extraer": self.extraer, "reglas": self.reglas, "abrir": self.abrir,
                "registrar": self.registrar}

    def implementaciones(self, repo: Repositorio, tarea: Tarea) -> dict:
        """Lo que hace cada capacidad. Las que no están aquí, la puerta las da por no implementadas."""

        def leer(p: dict) -> dict:
            doc = repo.documento(uuid.UUID(p["documento_id"]))
            if doc.solicitud_id != tarea.solicitud_id:
                raise NoEncontrado(p["documento_id"])  # del mismo cliente, pero de otro encargo
            return {"longitud": len(_texto(doc))}

        def extraer(p: dict) -> dict:
            doc = mensaje_de(repo, tarea.solicitud_id)
            if p["texto"] != _texto(doc) or doc.estado != "aceptado":
                raise ErrorClasificado("politica", "Solo se extrae del mensaje del encargo, fuera de la cuarentena")
            # Un adaptador por llamada: su registro no se mezcla con el de otra tarea que vaya a la vez.
            adaptador = replace(self.adaptador, registro=[], gasto=GastoDePeticion(
                repo.sesion.get_bind(), repo.cliente_id, tarea.solicitud_id))
            resultado = "error"
            try:
                r = adaptador.completar(extraccion.peticion(p["texto"], doc.recibido_el, doc.canal,
                                                            f"siniestro:extraer:{tarea.id}"))
                resultado = "rechazado"
                x = extraccion.validar(r.texto, p["texto"])
                resultado = "ok"
            except (Agotado, TiempoAgotado):
                raise ErrorClasificado("dependencia_externa", "El modelo no respondió") from None
            except extraccion.RespuestaNoValida as e:
                raise ErrorClasificado("dependencia_externa", str(e)) from None
            finally:
                for llamada in adaptador.registro:
                    repo.anotar_llamada(llamada, extraccion.VERSION, resultado, tarea.solicitud_id, tarea.id)
            return {"valores": x.valores, "desconocidos": x.desconocidos, "notas": x.notas}

        return {"documento.leer": leer, "modelo.extraer_hechos": extraer,
                "aseguradora.abrir_parte": IMPLEMENTACIONES["aseguradora.abrir_parte"]}  # SIMULADA: no sale a la red

    # --- pasos ------------------------------------------------------------------------------
    def leer(self, t: Trabajo) -> None:
        doc = mensaje_de(t.repo, t.encargo.id)
        t.usar("documento.leer", {"documento_id": str(doc.id)})
        if doc.estado == "rechazado":
            raise ErrorClasificado("politica", "Una persona rechazó este mensaje")
        if doc.estado == "cuarentena":
            try:
                t.repo.salir_de_cuarentena(doc.id, "aceptado", "Es texto, casa con su huella y no lleva avisos")
            except AprobacionInvalida as e:
                raise ErrorClasificado("seguridad", str(e)) from e

    def extraer(self, t: Trabajo) -> None:
        doc = mensaje_de(t.repo, t.encargo.id)
        x = t.usar("modelo.extraer_hechos", {"texto": _texto(doc)})
        valores, desconocidos, notas = x["valores"], list(x["desconocidos"]), list(x["notas"])
        if valores["danos_personales"] is not False and valores["poliza_numero"] is not None and \
                valores["poliza_numero"] not in {p.numero for p in t.repo.polizas()}:
            # Q8: con heridos, o sin saberlo, solo se guarda un número que sea de la cartera: es el único texto del
            # mensaje que queda, y la extracción no se puede cambiar.
            valores["poliza_numero"] = None
            desconocidos.append("poliza_numero")
            notas.append("poliza_numero: no está en la cartera y con daños personales no se guarda")
        p = self.adaptador.proveedor
        t.repo.guardar_extraccion(doc, t.tarea.id, valores, desconocidos, notas, f"{p.nombre}/{p.modelo}")
        if valores["danos_personales"]:  # aquí y no en `reglas` (Q8): si el plan se para entre medias, ya está borrado
            t.repo.borrar_contenido(doc.id, MOTIVO_SALUD)

    def reglas(self, t: Trabajo) -> None:
        Expediente(t.repo).proponer(t.encargo.id)

    def abrir(self, t: Trabajo) -> None:
        """La puerta pide la aprobación la primera vez y ejecuta la segunda. Los parámetros salen de la revisión y no de
        la memoria: si algo cambiara entre medias, la aprobación no valdría."""
        t.usar("aseguradora.abrir_parte", Expediente(t.repo).parte(t.encargo.id))

    def registrar(self, t: Trabajo) -> None:
        Expediente(t.repo).completar_libro(t.encargo.id)


class CeoSinSenales:
    """SIMULADO: un modelo que no ve nada que señalar. Deciden los detectores y las reglas fijas del CEO."""

    nombre = "simulado/sin-senales"

    def senales(self, encargo) -> Senales:
        return Senales()


# --- una vuelta entera ----------------------------------------------------------------------------------
def pendientes_de_entrar(repo: Repositorio) -> list[uuid.UUID]:
    """Mensajes recibidos que aún no tienen plan: sin clasificar, a medio clasificar o clasificados sin plan (un corte
    entre una cosa y la otra). Se mira en la base cada vez: no hay nada en memoria que se pierda."""
    con_mensaje = select(Documento.solicitud_id).where(Documento.cliente_id == repo.cliente_id,
                                                       Documento.canal.is_not(None))
    con_plan = select(Plan.solicitud_id).where(Plan.cliente_id == repo.cliente_id)
    q = select(Solicitud.id).where(
        Solicitud.cliente_id == repo.cliente_id, Solicitud.id.in_(con_mensaje), Solicitud.id.not_in(con_plan),
        Solicitud.estado.in_(("RECIBIDO", "EN_CLASIFICACION", "PLANIFICADO"))).order_by(Solicitud.creado_en)
    return list(repo.sesion.scalars(q))


class SinPlan(RuntimeError):
    """El CEO dijo CONTINUAR y el plan no se pudo crear. No es del mensaje: lo tiene que ver quien lleva el programa."""


def entrar(engine: Engine, quien: Identidad, solicitud_id: uuid.UUID, modelo: Modelo) -> None:
    """El CEO clasifica el siniestro (Q0) y, si dice CONTINUAR, se crea su plan. Repetirlo sigue donde se quedó."""
    with sesion_de_cliente(engine, quien.tenant) as s:
        estado = Repositorio(s, quien).solicitud(solicitud_id).estado
    if estado != "PLANIFICADO" and clasificar(engine, quien, solicitud_id, modelo).decision != "CONTINUAR":
        return
    try:
        with sesion_de_cliente(engine, quien.tenant) as s:
            Repositorio(s, quien).crear_plan(solicitud_id)
    except TransicionInvalida:
        raise  # hay una parada, o la definición cambió
    except Exception as e:
        raise SinPlan(f"No se pudo crear el plan: {type(e).__name__}") from e


def vuelta(engine: Engine, quien: Identidad, proceso: ProcesoSiniestro, modelo: Modelo, **opciones) -> int:
    """Hace todo lo que se puede hacer ahora sin una persona, para un cliente. Devuelve cuántas tareas hizo.

    Si un plan no se puede crear, hace lo demás y lanza `SinPlan` al final: nada lo apunta en la base, y callado se
    repetiría en cada vuelta sin que nadie lo viera."""
    sin_plan: SinPlan | None = None
    with sesion_de_cliente(engine, quien.tenant) as s:
        repo = Repositorio(s, quien)
        nuevos = [] if repo.parada_activa() is not None else pendientes_de_entrar(repo)
    for sid in nuevos:
        try:
            entrar(engine, quien, sid, modelo)
        except SinPlan as e:
            sin_plan = sin_plan or e
        except Exception:  # noqa: BLE001 - uno malo no para a los demás (Q8). `clasificar` ya ha dejado escrito el fallo
            continue  # y al tercero lo pasa a una persona; si otra vuelta se adelantó, no hay nada que apuntar
    hechas = Ejecutor(engine, quien, proceso.pasos(), proceso.implementaciones, **opciones).todas()
    if sin_plan is not None:
        raise sin_plan
    return hechas
