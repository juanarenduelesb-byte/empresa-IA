"""Acceso a datos con el cliente de la identidad. Defensa doble: filtro explícito aquí y RLS en PostgreSQL."""

from __future__ import annotations

import hashlib
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from varios.ceo.decision import instrucciones_escondidas
from varios.config import ajustes
from varios.procesos import reglas
from varios.procesos.capacidades import catalogo
from varios.procesos.definiciones import (
    DefinicionNoValida,
    cambio_desde_el_plan,
    cargar_definicion,
    huella_definicion,
    predecesores,
)
from varios.procesos.estados import cargar, cargar_objeto
from varios.procesos.reglas import (
    AprobacionInvalida,
    ClaveReutilizada,
    Identidad,
    MensajeNoValido,
    TransicionInvalida,
)
from varios.procesos.reintentos import NO_REINTENTABLES, ErrorClasificado, espera
from varios.seguros.apertura import vence_libro

from .modelos import (
    CANALES,
    LARGO_MENSAJE,
    Aprobacion,
    DecisionCeo,
    Documento,
    EjecucionModelo,
    EventoAuditoria,
    Extraccion,
    LibroSiniestro,
    Parada,
    Plan,
    Poliza,
    Revision,
    Solicitud,
    Tarea,
    UsoHerramienta,
    Usuario,
)

MAQUINA = cargar("encargo")
MAQUINA_TAREA = cargar_objeto("tarea")
# Estados a los que solo se llega por su propia operación, no por un cambio de estado libre.
SOLO_POR_OPERACION = {"PENDIENTE_APROBACION": "pedir_aprobacion", "ENTREGADO": "decidir_aprobacion"}
ESTADOS_CON_TAREAS = ("PLANIFICADO", "EN_EJECUCION", "RETRABAJO")
# Estados en los que el encargo espera a una persona: son los únicos que se pueden posponer (N3c, como en la oficina).
# Q10: en estos nadie espera ya que un siniestro llegue al libro; lo cerró una persona.
ESTADOS_CERRADOS = ("CERRADO", "RECHAZADO", "CANCELADO")
ESTADOS_QUE_ESPERAN = ("PENDIENTE_APROBACION", "PENDIENTE_INFO", "ESCALADO", "BLOQUEADO")
# Quien firma lo que hace el sistema sin que nadie lo pida (la caducidad). Nunca es un usuario: no puede aprobar.
ACTOR_SISTEMA = "sistema:caducidad"
ACTOR_REINTENTOS = "sistema:reintentos"  # quien escala al agotar intentos; nunca es un usuario (P2)
LARGO_ERROR = 500
MAX_FALLOS_CLASIFICAR = 3
AVISO_ESCONDIDAS, AVISO_REPETIDO = "instrucciones_escondidas", "posible_repetido"
ANOS_DE_MENSAJE = 5  # un mensaje más antiguo es una fecha mal puesta (Q8)
POR_CANAL = {"correo": "por correo", "telefono": "por teléfono", "whatsapp": "por WhatsApp",
             "formulario": "por el formulario", "presencial": "en la oficina"}
# Las claves de idempotencia de las tareas de un plan empiezan así y solo las pone `crear_plan` (P1).
PREFIJO_PLAN = "plan:"


def huella_normal(texto: str) -> str:
    """Q9: la huella de un mensaje sin lo que cambia al reenviarlo o volver a teclearlo: espacios, saltos de línea,
    mayúsculas y signos invisibles. Solo sirve para avisar de un posible repetido, nunca para darlo por el mismo."""
    n = unicodedata.normalize("NFKC", texto).casefold()
    limpio = "".join(c for c in n if not c.isspace() and unicodedata.category(c) != "Cf")
    return hashlib.sha256(limpio.encode("utf-8")).hexdigest()


def hoy_es() -> date:
    return datetime.now(UTC).date()


class NoEncontrado(LookupError):
    """Lo mismo si no existe que si es de otro cliente: no se revela la existencia (OWASP IDOR)."""


@dataclass
class Repositorio:
    sesion: Session
    quien: Identidad

    @property
    def cliente_id(self) -> uuid.UUID:
        return uuid.UUID(self.quien.tenant)

    def crear_solicitud(self, autor_id: uuid.UUID, titulo: str, descripcion: str = "", riesgo: str = "bajo",
                        **_ignorado: object) -> Solicitud:
        """Cualquier `cliente_id` que venga en los datos se ignora: manda la identidad."""
        reglas.exigir_riesgo(riesgo)
        sol = Solicitud(cliente_id=self.cliente_id, autor_id=autor_id, titulo=titulo, descripcion=descripcion,
                        riesgo=riesgo)
        self.sesion.add(sol)
        self.sesion.flush()
        self.registrar("alta", f"solicitud:{sol.id}", None, sol.estado, "Alta de la solicitud", solicitud=str(sol.id))
        return sol

    def solicitud(self, solicitud_id: uuid.UUID, bloquear: bool = False) -> Solicitud:
        """Con `bloquear`, la fila queda reservada hasta el final de la transacción (SELECT … FOR UPDATE):
        dos cambios a la vez sobre el mismo encargo se aplican uno detrás de otro, no a la vez."""
        q = select(Solicitud).where(Solicitud.id == solicitud_id, Solicitud.cliente_id == self.cliente_id)
        # Al bloquear se relee la fila: si no, SQLAlchemy devolvería la copia que ya tenía, quizá vieja (P5).
        sol = self.sesion.scalar(q.with_for_update().execution_options(populate_existing=True) if bloquear else q)
        if sol is None:
            raise NoEncontrado(str(solicitud_id))
        return sol

    def solicitudes(self) -> list[Solicitud]:
        consulta = select(Solicitud).where(Solicitud.cliente_id == self.cliente_id).order_by(Solicitud.creado_en)
        return list(self.sesion.scalars(consulta))

    # --- encargo: cambios de estado -------------------------------------------------
    def _ya_aplicada(self, clave: str | None, objeto: str, accion: str, a: str) -> bool:
        """La clave vale para un cambio de estado de un objeto (un encargo o una tarea): la misma clave en otro encargo,
        en otra tarea del mismo encargo o en el alta de la tarea no deja sin aplicar el cambio (repaso del 28/11).
        Repetir la clave con otro estado de destino no es una repetición sino otra petición: antes devolvía 200 sin
        mover nada y el cambio se perdía en silencio; ahora es un error (repaso de las 07:50 del 28/11)."""
        if not clave:
            return False
        q = select(EventoAuditoria.despues).where(EventoAuditoria.cliente_id == self.cliente_id,
                                                  EventoAuditoria.clave_idempotencia == clave,
                                                  EventoAuditoria.objeto == objeto, EventoAuditoria.accion == accion)
        previos = list(self.sesion.scalars(q.limit(1)))
        if not previos:
            return False
        if previos[0] != a:
            raise ClaveReutilizada(f"La clave de idempotencia ya se usó para pasar a {previos[0]}, no a {a}")
        return True

    def _cambiar(self, sol: Solicitud, a: str, motivo: str, clave: str | None = None, actor: str | None = None,
                 **datos: object) -> None:
        reglas.exigir_permitida(MAQUINA, sol.estado, a)
        antes = sol.estado
        sol.estado = a
        if a in ("CANCELADO", "RECHAZADO"):
            self._borrar_mensajes_al_cerrar(sol)
        if reglas.sube_version(a):
            sol.version += 1
        if sol.pospuesto_hasta is not None:
            # Posponer vale para el estado en que se pospuso; al cambiar de estado se pierde (regla de la oficina, N4).
            datos["pospuesto_retirado"] = sol.pospuesto_hasta.isoformat()
            sol.pospuesto_hasta = None
        self.sesion.flush()
        self.registrar("mover", f"solicitud:{sol.id}", antes, a, motivo, clave, actor=actor, solicitud=str(sol.id),
                       **datos)
        if a in ("RETRABAJO", "PLANIFICADO"):  # PLANIFICADO, por el que se reabre
            self._volver_a_revisar(sol)

    def mover_solicitud(self, solicitud_id: uuid.UUID, a: str, motivo: str, clave: str | None = None) -> Solicitud:
        """Cambio de estado según encargo.json. Toda transición lleva motivo y deja evento de auditoría."""
        sol = self.solicitud(solicitud_id, bloquear=True)
        if self._ya_aplicada(clave, f"solicitud:{sol.id}", "mover", a):
            return sol
        reglas.exigir_motivo(motivo)
        if not self.quien.persona:
            self.exigir_sin_parada()  # P5: con la parada puesta, un agente no hace avanzar nada; una persona sí
        if a in SOLO_POR_OPERACION:
            raise TransicionInvalida(f"A {a} solo se llega con {SOLO_POR_OPERACION[a]} (D-019: todo pasa por un socio)")
        if sol.estado == "PENDIENTE_APROBACION":
            # Guía v1.4 §4: de aquí solo se sale con un aprobador autorizado y la versión exacta, es decir, decidiendo
            # la aprobación. Un cambio libre la dejaría «pendiente» para siempre y lo podría hacer cualquiera.
            raise TransicionInvalida("Un encargo pendiente de aprobación solo sale con decidir_aprobacion")
        if sol.estado == "EN_CLASIFICACION" and not self.quien.persona:
            # Q0: encargo.json, «Decisión del CEO con razones». Sin esto, un agente pasaba a PLANIFICADO sin decisión.
            raise TransicionInvalida("De EN_CLASIFICACION un agente solo sale con la decisión del CEO guardada")
        # De CERRADO y de ESCALADO (también tras caducar una aprobación) solo saca una persona (reglas.py).
        reglas.comprobar_salida(sol.estado, self.quien)
        if a == "EN_QA" and self.sesion.scalar(
                select(func.count()).select_from(Tarea).where(Tarea.cliente_id == self.cliente_id,
                                                              Tarea.solicitud_id == sol.id,
                                                              Tarea.estado == "needs_approval")):
            # En EN_QA las tareas ya no cambian: una que espera el OK quedaría sin decidir y el encargo seguiría hasta
            # entregarse. Primero se decide la tarea (P10, Guía v1.4 §4; repaso del 29/11).
            raise TransicionInvalida("Una tarea de este encargo espera el OK de una persona: decídela antes de QA")
        if a == "EN_QA" and not self.quien.persona and self.sesion.scalar(
                select(func.count()).select_from(Tarea).where(
                    Tarea.cliente_id == self.cliente_id, Tarea.solicitud_id == sol.id, Tarea.plan_id.is_not(None),
                    Tarea.estado.not_in(("succeeded", "cancelled")))):
            # Q2 (punto g de docs/39): en EN_QA las tareas ya no cambian; un paso a medias se quedaba así.
            # Una persona sí puede (lo prueban las pruebas de P4): si vuelve a RETRABAJO, los pasos siguen.
            raise TransicionInvalida("Quedan pasos del plan sin terminar: no se pasa a QA")
        if a == "EN_QA":
            self._exigir_revisado_y_anotado(sol)
        self._cambiar(sol, a, motivo, clave)
        return sol

    def _ultima_revision(self, sol: Solicitud) -> Revision | None:
        return self.sesion.scalar(select(Revision).where(
            Revision.cliente_id == self.cliente_id, Revision.solicitud_id == sol.id)
            .order_by(Revision.creado_en.desc()).limit(1))

    def _exigir_revisado_y_anotado(self, sol: Solicitud) -> None:
        """Q9: un siniestro no se da por terminado, tampoco una persona, sin que el tramitador lo haya revisado en esta
        versión y, si corresponde, esté en el libro (RD 287/2021, art. 15 c). Si el parte ya se abrió, vale la revisión
        con la que se abrió."""
        if not self.mensajes(sol.id):
            return
        r = self._ultima_revision(sol)
        if r is None or r.decision == "devuelta" or (r.version != sol.version and not self.apertura_intentada(sol.id)):
            raise TransicionInvalida("Falta la revisión del tramitador: un siniestro no se da por terminado sin ella")
        if not r.resultado["anotar_libro_siniestros"]:
            return
        a = self.sesion.scalar(select(LibroSiniestro).where(
            LibroSiniestro.cliente_id == self.cliente_id, LibroSiniestro.solicitud_id == sol.id))
        if a is None:
            raise TransicionInvalida("El siniestro no está anotado en el libro: no se da por terminado")
        if a.numero_parte is None and self.tarea_del_paso(sol.id, "abrir").estado == "succeeded":
            raise TransicionInvalida("El parte se abrió y su número aún no está en el libro: falta el paso `registrar`")

    def _volver_a_revisar(self, sol: Solicitud) -> None:
        """Q9: la revisión ya no vale para la versión nueva. Si quedan pasos por hacer, el plan vuelve a la revisión y
        sale en la lista de lo que espera a una persona; antes, el ejecutor intentaba abrir el parte y se paraba. Si el
        plan ya había acabado, lo decide quien lo retome (`Expediente.revisar`)."""
        r = self._ultima_revision(sol)
        if r is None or r.version == sol.version or self.apertura_intentada(sol.id):
            return
        if any(t.estado not in ("succeeded", "cancelled") for t in self.tareas(sol.id) if t.plan_id is not None):
            self.rehacer_desde(self.tarea_del_paso(sol.id, "revisar").id, "El encargo se rehace: se revisa otra vez")

    def posponer(self, solicitud_id: uuid.UUID, hasta: datetime, motivo: str = "") -> Solicitud:
        """Aparta un encargo que espera a una persona hasta `hasta` (N3c). No decide nada: la caducidad sigue contando
        y el encargo vuelve igual que estaba. Solo una persona pospone, y como mucho `posponer_max_dias`."""
        if not self.quien.persona:
            raise AprobacionInvalida("Solo una persona puede posponer")
        sol = self.solicitud(solicitud_id, bloquear=True)
        if sol.estado not in ESTADOS_QUE_ESPERAN:
            raise TransicionInvalida(f"Un encargo en {sol.estado} no espera a nadie: no se pospone")
        if hasta.tzinfo is None:
            raise TransicionInvalida("La hora de vuelta necesita zona horaria")
        ahora = datetime.now(UTC)
        if hasta <= ahora:
            raise TransicionInvalida("Se pospone hasta una hora futura")
        if hasta > ahora + timedelta(days=ajustes().posponer_max_dias):
            raise TransicionInvalida(f"Como mucho {ajustes().posponer_max_dias} días")
        antes = sol.pospuesto_hasta.isoformat() if sol.pospuesto_hasta else None
        sol.pospuesto_hasta = hasta
        self.sesion.flush()
        self.registrar("pospuesto", f"solicitud:{sol.id}", antes, hasta.isoformat(), motivo or "Pospuesto",
                       solicitud=str(sol.id), estado=sol.estado)
        return sol

    # --- mensajes recibidos (Q1, P07) ---------------------------------------------------
    def recibir_mensaje(self, texto: str, canal: str, recibido_el: date) -> tuple[Documento, bool]:
        """Guarda el mensaje de un siniestro como documento en cuarentena y abre su encargo, a la vez. Devuelve
        (documento, nuevo). El mismo texto otra vez devuelve el que ya hay y deja escrito que se repitió: así se ve si
        eran dos personas con las mismas palabras.

        Los detectores fijos lo miran al entrar; si ven órdenes escondidas, queda un aviso y solo una persona lo saca de
        la cuarentena. Lo mismo si es casi igual que otro ya recibido (Q9): puede ser el mismo siniestro reenviado y no
        se abre otro sin que alguien lo mire. El texto no se copia a ningún otro sitio: ni al título ni a la descripción
        del encargo ni a la auditoría."""
        if canal not in CANALES:
            raise MensajeNoValido(f"Canal desconocido: use uno de {', '.join(CANALES)}")
        if not texto.strip():
            raise MensajeNoValido("El mensaje está vacío")
        if len(texto) > LARGO_MENSAJE:
            raise MensajeNoValido(f"El mensaje pasa de {LARGO_MENSAJE} caracteres")
        try:
            datos = texto.encode("utf-8")
        except UnicodeEncodeError:
            raise MensajeNoValido("El mensaje no es texto válido") from None
        if "\x00" in texto:
            raise MensajeNoValido("El mensaje no es texto: lleva caracteres nulos")
        if recibido_el > datetime.now(UTC).date() + timedelta(days=1):  # un día de margen por la zona horaria
            raise MensajeNoValido("La fecha de recepción es futura")
        if recibido_el < datetime.now(UTC).date() - timedelta(days=366 * ANOS_DE_MENSAJE):
            raise MensajeNoValido(f"La fecha de recepción es de hace más de {ANOS_DE_MENSAJE} años")
        huella, normal = hashlib.sha256(datos).hexdigest(), huella_normal(texto)
        # Dos entregas a la vez del mismo mensaje, o de dos casi iguales (Q9), van una detrás de otra: la segunda
        # encuentra la primera. Dos textos iguales tienen también igual la huella normal.
        self.sesion.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"),
                            {"k": f"documento:{self.cliente_id}:{normal}"})
        previo = self.sesion.scalar(select(Documento).where(Documento.cliente_id == self.cliente_id,
                                                            Documento.huella_sha256 == huella))
        if previo is not None:
            self.registrar("documento_repetido", f"documento:{previo.id}", previo.estado, previo.estado,
                           "Ha llegado otra vez el mismo texto: no se crea otro", canal=canal,
                           recibido_el=recibido_el.isoformat(),
                           solicitud=str(previo.solicitud_id) if previo.solicitud_id else None)
            return previo, False
        avisos = [AVISO_ESCONDIDAS] if instrucciones_escondidas(texto) else []
        if self.sesion.scalar(select(Documento.id).where(Documento.cliente_id == self.cliente_id,
                                                         Documento.huella_normal == normal).limit(1)):
            avisos.append(AVISO_REPETIDO)
        autor = uuid.UUID(self.quien.usuario)
        titulo = f"Siniestro recibido {POR_CANAL[canal]} el {recibido_el:%d/%m/%Y}"
        sol = self.crear_solicitud(autor, titulo, riesgo="medio")
        doc = Documento(cliente_id=self.cliente_id, solicitud_id=sol.id, nombre=f"mensaje-{canal}-{recibido_el}.txt",
                        tipo_mime="text/plain", tamano_bytes=len(datos), huella_sha256=huella, ruta="bd:documento",
                        clasificacion="confidencial", subido_por=autor, canal=canal, recibido_el=recibido_el,
                        contenido=texto, huella_normal=normal, avisos=avisos)
        self.sesion.add(doc)
        self.sesion.flush()
        self.registrar("documento_recibido", f"documento:{doc.id}", None, doc.estado,
                       "Mensaje recibido: en cuarentena y no confiable", solicitud=str(sol.id), canal=canal,
                       huella=huella, bytes=len(datos), avisos=doc.avisos)
        return doc, True

    def documento(self, documento_id: uuid.UUID, bloquear: bool = False) -> Documento:
        q = select(Documento).where(Documento.id == documento_id, Documento.cliente_id == self.cliente_id)
        doc = self.sesion.scalar(q.with_for_update().execution_options(populate_existing=True) if bloquear else q)
        if doc is None:
            raise NoEncontrado(str(documento_id))
        return doc

    def documentos(self, solicitud_id: uuid.UUID) -> list[Documento]:
        sol = self.solicitud(solicitud_id)
        q = select(Documento).where(Documento.cliente_id == self.cliente_id, Documento.solicitud_id == sol.id)
        return list(self.sesion.scalars(q.order_by(Documento.creado_en, Documento.id)))

    def mensajes(self, solicitud_id: uuid.UUID) -> list[Documento]:
        """Los documentos del encargo que son el mensaje de un siniestro."""
        return [d for d in self.documentos(solicitud_id) if d.canal is not None]

    def parecidos(self, doc: Documento) -> list[Documento]:
        """Q9: los otros mensajes del cliente que dicen lo mismo salvo espacios, mayúsculas o signos invisibles."""
        if doc.huella_normal is None:
            return []
        q = select(Documento).where(Documento.cliente_id == self.cliente_id, Documento.id != doc.id,
                                    Documento.huella_normal == doc.huella_normal, Documento.solicitud_id.is_not(None))
        return list(self.sesion.scalars(q.order_by(Documento.creado_en, Documento.id)))

    def _borrar_mensajes_al_cerrar(self, sol: Solicitud) -> None:
        """Q8 (D-024): al cerrar un siniestro sin tramitarlo, el texto solo se queda si consta que no hay heridos."""
        xs = self.extracciones(sol.id)
        if xs and xs[-1].valores.get("danos_personales") is False:
            return
        for d in self.mensajes(sol.id):
            self.borrar_contenido(d.id, "Se cierra sin que conste que no hay daños personales (D-024)")

    def salir_de_cuarentena(self, documento_id: uuid.UUID, a: str, motivo: str) -> Documento:
        """A «aceptado» (se puede leer para extraer) o «rechazado». Con avisos de los detectores, solo una persona.
        Aceptado no es confiable: su texto sigue siendo un dato, nunca una instrucción."""
        doc = self.documento(documento_id, bloquear=True)
        reglas.comprobar_cuarentena(doc.estado, a, doc.avisos, self.quien)
        reglas.exigir_motivo(motivo)
        doc.estado = a
        self.sesion.flush()
        self.registrar("documento_mover", f"documento:{doc.id}", "cuarentena", a, motivo,
                       solicitud=str(doc.solicitud_id) if doc.solicitud_id else None)
        if a == "rechazado":  # nadie lo ha leído para saber si lleva datos de salud (D-024)
            self.borrar_contenido(doc.id, "Mensaje rechazado: su texto no se guarda")
        return doc

    def borrar_contenido(self, documento_id: uuid.UUID, motivo: str) -> Documento:
        """Borra el texto y deja la huella (D-024: no se guardan datos de salud). Repetirlo no hace nada."""
        doc = self.documento(documento_id, bloquear=True)
        reglas.exigir_motivo(motivo)
        if doc.contenido is None:
            return doc
        doc.contenido = None
        doc.contenido_borrado_en = datetime.now(UTC)
        self.sesion.flush()
        self.registrar("documento_borrado", f"documento:{doc.id}", doc.estado, doc.estado, motivo,
                       solicitud=str(doc.solicitud_id) if doc.solicitud_id else None, huella=doc.huella_sha256)
        return doc

    # --- llamadas al modelo y hechos extraídos (Q3) ------------------------------------------
    def anotar_llamada(self, llamada, version_instrucciones: str, resultado: str, solicitud_id: uuid.UUID | None = None,
                       tarea_id: uuid.UUID | None = None) -> EjecucionModelo:
        """Una fila de `ejecucion_modelo` por llamada del adaptador (`modelos.adaptador.Llamada`), también las que
        fallan o devuelven algo que no vale. Nunca el texto: ni lo que se pidió ni lo que respondió."""
        ej = EjecucionModelo(
            cliente_id=self.cliente_id, solicitud_id=solicitud_id, tarea_id=tarea_id, proveedor=llamada.proveedor[:50],
            modelo=llamada.modelo[:100], version_instrucciones=version_instrucciones[:50],
            tokens_entrada=llamada.tokens_entrada, tokens_salida=llamada.tokens_salida, coste_eur=llamada.coste_eur,
            latencia_ms=llamada.duracion_ms, resultado=resultado,
            error=llamada.resultado[:200] if resultado == "error" else None)
        self.sesion.add(ej)
        self.sesion.flush()
        return ej

    def guardar_extraccion(self, documento: Documento, tarea_id: uuid.UUID, valores: dict, desconocidos: list[str],
                           notas: list[str], modelo: str) -> Extraccion:
        n = self.sesion.scalar(select(func.count()).select_from(Extraccion).where(
            Extraccion.cliente_id == self.cliente_id, Extraccion.solicitud_id == documento.solicitud_id))
        ex = Extraccion(cliente_id=self.cliente_id, solicitud_id=documento.solicitud_id, documento_id=documento.id,
                        tarea_id=tarea_id, numero=n + 1, valores=valores, desconocidos=desconocidos, notas=notas,
                        modelo=modelo[:160])
        self.sesion.add(ex)
        self.sesion.flush()
        # En la auditoría, qué campos no constan; los valores están en la extracción y no se copian.
        self.registrar("hechos_extraidos", f"extraccion:{ex.id}", None, "extraida",
                       f"{len(valores) - len(desconocidos)} de {len(valores)} campos",
                       solicitud=str(documento.solicitud_id), documento=str(documento.id), desconocidos=desconocidos,
                       notas=notas, modelo=ex.modelo)
        return ex

    def extracciones(self, solicitud_id: uuid.UUID) -> list[Extraccion]:
        sol = self.solicitud(solicitud_id)
        q = select(Extraccion).where(Extraccion.cliente_id == self.cliente_id, Extraccion.solicitud_id == sol.id)
        return list(self.sesion.scalars(q.order_by(Extraccion.numero)))

    def tarea_del_paso(self, solicitud_id: uuid.UUID, paso: str) -> Tarea:
        """La tarea de un paso del plan del encargo. NoEncontrado si no tiene plan o el plan no tiene ese paso."""
        for t in self.tareas(solicitud_id):
            if t.plan_id is not None and (t.clave_idempotencia or "").rsplit(":", 1)[-1] == paso:
                return t
        raise NoEncontrado(paso)

    def polizas(self) -> list[Poliza]:
        return list(self.sesion.scalars(select(Poliza).where(Poliza.cliente_id == self.cliente_id)))

    # --- decisión del CEO (Q0, cierra el Control A) -------------------------------------
    def decisiones(self, solicitud_id: uuid.UUID) -> list[DecisionCeo]:
        sol = self.solicitud(solicitud_id)
        q = select(DecisionCeo).where(DecisionCeo.cliente_id == self.cliente_id, DecisionCeo.solicitud_id == sol.id)
        return list(self.sesion.scalars(q.order_by(DecisionCeo.numero)))

    def _desde_que_entro(self, sol: Solicitud, accion: str) -> int:
        """Cuántas veces consta `accion` desde que el encargo entró en EN_CLASIFICACION: si una persona lo devuelve, se
        cuenta de cero."""
        E, suyo = EventoAuditoria, (EventoAuditoria.cliente_id == self.cliente_id,
                                    EventoAuditoria.objeto == f"solicitud:{sol.id}")
        entro = select(func.coalesce(func.max(E.id), 0)).where(*suyo, E.accion == "mover",
                                                               E.despues == "EN_CLASIFICACION").scalar_subquery()
        return self.sesion.scalar(select(func.count()).select_from(E).where(*suyo, E.accion == accion, E.id > entro))

    def reintentar_clasificacion(self, sol: Solicitud) -> bool:
        """Apunta otro intento antes de llamar al modelo, con el encargo ya bloqueado: así cuenta también el que tumba
        el proceso, que no llega a `fallo_al_clasificar`. False si ya van todos: queda ESCALADO. El primer intento lo
        cuenta la propia entrada en EN_CLASIFICACION."""
        if 1 + self._desde_que_entro(sol, "clasificacion_intento") >= MAX_FALLOS_CLASIFICAR:
            self._cambiar(sol, "ESCALADO", f"{MAX_FALLOS_CLASIFICAR} intentos de clasificar sin acabar: una persona "
                                           "decide", actor=ACTOR_REINTENTOS)
            return False
        self.registrar("clasificacion_intento", f"solicitud:{sol.id}", sol.estado, sol.estado,
                       "Se pide otra vez la decisión del CEO", solicitud=str(sol.id))
        return True

    def fallo_al_clasificar(self, solicitud_id: uuid.UUID, tipo: str, definitivo: str | None = None) -> None:
        """Q8: queda el intento y, al tercero desde que entró, el encargo pasa a una persona. Antes se repetía en cada
        vuelta sin que nadie lo viera. Con `definitivo` (por qué repetirlo no arregla nada), a la primera."""
        sol = self.solicitud(solicitud_id, bloquear=True)
        self.registrar("clasificacion_fallo", f"solicitud:{sol.id}", sol.estado, sol.estado, f"Sin decisión: {tipo}",
                       solicitud=str(sol.id), version=sol.version)
        if definitivo and sol.estado == "EN_CLASIFICACION":
            self._cambiar(sol, "ESCALADO", f"{definitivo[:LARGO_ERROR]}. Una persona decide", actor=ACTOR_REINTENTOS)
            return
        fallos = self._desde_que_entro(sol, "clasificacion_fallo")
        if fallos >= MAX_FALLOS_CLASIFICAR and sol.estado == "EN_CLASIFICACION":
            self._cambiar(sol, "ESCALADO", f"No se ha podido clasificar en {fallos} intentos: una persona decide",
                          actor=ACTOR_REINTENTOS)

    def registrar_decision(self, solicitud_id: uuid.UUID, *, numero: int, version: int, huella_entrada: str,
                           ficha: dict, decision: str, riesgo: str, motivo: str, reglas_ceo: list[str],
                           modelo: str) -> DecisionCeo:
        """Guarda la decisión y mueve el encargo a donde lleva, en la misma transacción: no hay decisión sin su cambio
        de estado ni al revés. `numero` y `version` son los que había al empezar a clasificar; si han cambiado, otro
        clasificó mientras tanto o el encargo se rehízo, y esta decisión ya no vale."""
        sol = self.solicitud(solicitud_id, bloquear=True)
        if not self.quien.persona:
            self.exigir_sin_parada()
        if decision not in reglas.DESTINO_DECISION:
            raise TransicionInvalida(f"Decisión desconocida: {decision}")
        reglas.exigir_motivo(motivo, "La decisión del CEO necesita motivo")
        if sol.estado != "EN_CLASIFICACION":
            raise TransicionInvalida(f"Solo se decide un encargo en EN_CLASIFICACION, no en {sol.estado}")
        hay = self.sesion.scalar(select(func.count()).select_from(DecisionCeo).where(
            DecisionCeo.cliente_id == self.cliente_id, DecisionCeo.solicitud_id == sol.id))
        if numero != hay + 1 or version != sol.version:
            raise TransicionInvalida("El encargo se clasificó otra vez mientras tanto: esta decisión ya no vale")
        antes = sol.riesgo
        d = DecisionCeo(cliente_id=self.cliente_id, solicitud_id=sol.id, numero=numero, version=version,
                        huella_entrada=huella_entrada, ficha=ficha, decision=decision, riesgo=riesgo,
                        motivo=motivo[:LARGO_ERROR], reglas=reglas_ceo, modelo=modelo[:160],
                        decidida_por=self.quien.usuario)
        self.sesion.add(d)
        sol.riesgo = reglas.mayor_riesgo(antes, riesgo)
        self.sesion.flush()
        self.registrar("decision_ceo", f"decision:{d.id}", None, decision, d.motivo, solicitud=str(sol.id),
                       numero=numero, version=version, reglas=reglas_ceo, modelo=d.modelo, huella=huella_entrada,
                       riesgo_antes=antes, riesgo=sol.riesgo)
        destino = reglas.DESTINO_DECISION[decision]
        if destino == "RECHAZADO" and self.mensajes(sol.id):
            destino = "ESCALADO"  # Q8: un siniestro no lo cierra una máquina; el mensaje de fuera podría provocarlo
        self._cambiar(sol, destino, f"{decision}: {d.motivo}", decision=str(d.id))
        return d

    # --- tareas ------------------------------------------------------------------------
    def crear_tarea(self, solicitud_id: uuid.UUID, titulo: str, responsable: str, clave: str | None = None,
                    **_ignorado: object) -> tuple[Tarea, bool]:
        """Devuelve (tarea, creada). Con la misma clave de idempotencia devuelve la que ya existe."""
        if clave and clave.startswith(PREFIJO_PLAN):
            # Si no, una tarea suelta podría ocupar la clave de un paso del plan y el plan la adoptaría (P1).
            raise TransicionInvalida(f"Las claves que empiezan por {PREFIJO_PLAN!r} son de los planes")
        return self._crear_tarea(solicitud_id, titulo, responsable, clave)

    def _crear_tarea(self, solicitud_id: uuid.UUID, titulo: str, responsable: str, clave: str | None = None,
                     plan_id: uuid.UUID | None = None, max_intentos: int = 3) -> tuple[Tarea, bool]:
        sol = self.solicitud(solicitud_id)
        if clave:
            previa = self.sesion.scalar(select(Tarea).where(Tarea.cliente_id == self.cliente_id,
                                                            Tarea.clave_idempotencia == clave))
            if previa is not None:
                if previa.solicitud_id != sol.id:
                    raise TransicionInvalida("La clave de idempotencia ya se usó en otro encargo")
                return previa, False
        if sol.estado not in ESTADOS_CON_TAREAS:
            raise TransicionInvalida(f"Un encargo en {sol.estado} no admite tareas nuevas")
        self.exigir_sin_parada()
        t = Tarea(cliente_id=self.cliente_id, solicitud_id=sol.id, titulo=titulo, responsable=responsable,
                  clave_idempotencia=clave, plan_id=plan_id, max_intentos=max_intentos)
        self.sesion.add(t)
        self.sesion.flush()
        self.registrar("tarea_alta", f"tarea:{t.id}", None, t.estado, f"Tarea: {titulo}", clave, solicitud=str(sol.id))
        return t, True

    # --- plan → tareas (P1, S5; D-056 propuesta) --------------------------------------
    def crear_plan(self, solicitud_id: uuid.UUID, definicion: str = "apertura-siniestro") -> tuple[Plan, list[Tarea]]:
        """Crea el plan del encargo y una tarea por paso de la definición, con su dependencia del flujo.

        Idempotente y sin estado en memoria: cada tarea lleva la clave `plan:<encargo>:<definición>:<paso>`, única por
        cliente en la base de datos (`uq_tarea_cliente_clave`), y el encargo se bloquea mientras tanto. Repetirlo (por
        ejemplo, al reiniciar tras un fallo) devuelve el mismo plan y las mismas tareas, en el estado en que estén."""
        defn = cargar_definicion(definicion)
        sol = self.solicitud(solicitud_id, bloquear=True)
        plan = self.sesion.scalar(select(Plan).where(Plan.cliente_id == self.cliente_id, Plan.solicitud_id == sol.id,
                                                     Plan.contenido["definicion"].as_string() == defn["id"]))
        if plan is None:
            if sol.estado not in ESTADOS_CON_TAREAS:
                raise TransicionInvalida(f"Un encargo en {sol.estado} no admite tareas nuevas")
            self.exigir_sin_parada()
            pasos = [t["id"] for t in defn["tareas"]]
            plan = Plan(cliente_id=self.cliente_id, solicitud_id=sol.id, creado_por=self.quien.usuario,
                        contenido={"definicion": defn["id"], "version": defn["version"], "pasos": pasos,
                                  "huella": huella_definicion(defn)})
            self.sesion.add(plan)
            self.sesion.flush()
            # Repaso del 20/12: el orden de los pasos (`depende_de`) también queda en la auditoría.
            self.registrar("plan_alta", f"plan:{plan.id}", None, defn["version"],
                           f"Plan de {defn['id']} con {len(pasos)} pasos", solicitud=str(sol.id),
                           depende_de={p: predecesores(defn, p) for p in pasos})
        elif cambio_desde_el_plan(plan.contenido, defn):
            # Repaso del 20/12 (02:15): al repetirlo con la definición cambiada se añadían al plan antiguo las tareas
            # de los pasos nuevos. El plan no se toca: una persona decide qué hacer con él.
            raise TransicionInvalida("La definición del proceso cambió después de crear el plan: una persona lo revisa")
        tareas: dict[str, Tarea] = {}
        nuevas = set()
        for paso in defn["tareas"]:
            clave = f"{PREFIJO_PLAN}{sol.id}:{defn['id']}:{paso['id']}"
            t, creada = self._crear_tarea(sol.id, f"{paso['id']}: {paso['criterio_aceptacion']}"[:300],
                                          paso["responsable_logico"], clave, plan_id=plan.id,
                                          max_intentos=paso["max_intentos"])
            if t.plan_id != plan.id:
                raise TransicionInvalida("Una tarea de otro plan ocupa la clave de este paso")
            tareas[paso["id"]] = t
            if creada:
                nuevas.add(paso["id"])
        for paso in nuevas:
            tareas[paso].depende_de = [str(tareas[p].id) for p in predecesores(defn, paso)]
        self.sesion.flush()
        return plan, [tareas[p["id"]] for p in defn["tareas"]]

    def tareas(self, solicitud_id: uuid.UUID) -> list[Tarea]:
        sol = self.solicitud(solicitud_id)
        q = select(Tarea).where(Tarea.cliente_id == self.cliente_id, Tarea.solicitud_id == sol.id)
        return list(self.sesion.scalars(q.order_by(Tarea.creado_en)))

    def tarea(self, tarea_id: uuid.UUID) -> Tarea:
        t = self.sesion.scalar(select(Tarea).where(Tarea.id == tarea_id, Tarea.cliente_id == self.cliente_id))
        if t is None:
            raise NoEncontrado(str(tarea_id))
        return t

    def mover_tarea(self, tarea_id: uuid.UUID, a: str, motivo: str, clave: str | None = None,
                    ejecucion: uuid.UUID | None = None, omitir: bool = False) -> Tarea:
        """Cambio de estado de una tarea según objetos.json (N3c). Cada cambio deja auditoría.

        De una tarea que pide aprobación (needs_approval) solo sale (a succeeded, running o cancelled) una persona con
        rol de aprobación que no sea quien la puso a esperar ni el autor del encargo (las mismas reglas que las
        aprobaciones, P10). Una tarea que alguna vez pidió aprobación solo acaba en succeeded aprobándola."""
        t = self.tarea(tarea_id)
        sol = self.solicitud(t.solicitud_id, bloquear=True)  # primero el encargo, como en el resto de operaciones
        self.sesion.refresh(t, with_for_update=True)
        if self._ya_aplicada(clave, f"tarea:{t.id}", "tarea_mover", a):
            return t
        reglas.exigir_motivo(motivo)
        if not self.quien.persona:
            self.exigir_sin_parada()  # P5: lo mismo con las tareas
        if sol.estado not in ESTADOS_CON_TAREAS:
            raise TransicionInvalida(f"Un encargo en {sol.estado} no admite cambios en sus tareas")
        reglas.exigir_permitida(MAQUINA_TAREA, t.estado, a, "Tarea: ")
        reglas.comprobar_salida_tarea(t.estado, self.quien)
        suyo = ejecucion is not None and t.ejecucion_id == ejecucion
        cierra = t.plan_id is not None and a in ("succeeded", "failed", "cancelled") and bool(self.mensajes(sol.id))
        if cierra:
            self._exigir_cierre_de_siniestro(t, a, omitir)
        if not self.quien.persona and not suyo and (cierra or t.ejecucion_id is not None):
            # Q8: un agente daba por hechos `reglas` o `registrar` a mano, sin hacerlos (la puerta no los mira).
            raise TransicionInvalida("Un paso del plan solo lo da por hecho quien lo ejecuta, o una persona")
        q = (select(EventoAuditoria.actor)
             .where(EventoAuditoria.cliente_id == self.cliente_id, EventoAuditoria.objeto == f"tarea:{t.id}",
                    EventoAuditoria.despues == "needs_approval")
             .order_by(EventoAuditoria.id.desc()).limit(1))
        pidio = self.sesion.scalar(q)  # quien la puso a esperar la última vez (None si nunca pidió aprobación)
        ultima = self._ultima_aprobacion_de_tarea(t.id)
        if t.estado == "needs_approval" and ultima is not None and ultima.decision == "pendiente":
            # P4: espera una aprobación de capacidad ligada a unos parámetros; se sale decidiéndola, no a mano (si
            # no, la aprobación quedaría pendiente para siempre y la tarea volvería a marcha sin que nadie la aprobara).
            raise TransicionInvalida("Esta tarea espera la aprobación de una capacidad: decide esa aprobación")
        if t.estado == "needs_approval" and a == "running" and ultima is not None and ultima.decision == "caducada":
            # Q8: volver a pedir lo que caducó no es aprobarlo. Vale cualquier persona; la puerta pide otra aprobación.
            if not self.quien.persona:
                raise AprobacionInvalida("Solo una persona vuelve a pedir una aprobación caducada")
        elif t.estado == "needs_approval":
            # Toda salida de needs_approval (aprobar, devolver a running o cancelar) es de un aprobador, como las de
            # PENDIENTE_APROBACION (Guía v1.4 §4): si no, se volvía a running y de ahí a succeeded sin aprobar.
            # Igual que en decidir_aprobacion: ni quien la pidió ni el autor del encargo.
            reglas.comprobar_aprobador(self.quien, (pidio, str(sol.autor_id)), "Nadie decide lo que ha pedido él mismo")
        elif a == "succeeded" and pidio is not None and not (
                ultima is not None and ultima.decision == "aprobada" and ultima.usada_en is not None):
            # Salvo que lo que esperaba fuera una capacidad que una persona aprobó y ya se ejecutó con ella (P4).
            raise TransicionInvalida("Esta tarea pidió aprobación: solo se da por hecha aprobándola")
        if a == "succeeded":
            self._exigir_paso_cumplido(t, ultima)
        antes = t.estado
        t.estado = a
        self._soltar(t)
        datos = {}
        if antes == "blocked" and a == "running" and t.intentos:
            # Repaso del 19/12: la persona que desbloquea da una tanda nueva de intentos; si no, el siguiente fallo
            # pasaba del máximo, la base lo rechazaba y no quedaba ni el fallo ni el escalado.
            datos["intentos_antes"] = t.intentos
            t.intentos = 0
        self.sesion.flush()
        self.registrar("tarea_mover", f"tarea:{t.id}", antes, a, motivo, clave, solicitud=str(sol.id), **datos)
        return t

    def _exigir_cierre_de_siniestro(self, t: Tarea, a: str, omitir: bool) -> None:
        """Revisión de Q9: cancelar `revisar` o `registrar` dejaba el siniestro sin salida, o terminado con el parte
        abierto y sin su número en el libro. `registrar` solo se omite por lo que dice la revisión. Una persona aún
        puede dar `revisar` por hecho sin revisar: no se abre nada (lo para `Expediente.parte`) y se revisa después."""
        paso = (t.clave_idempotencia or "").rsplit(":", 1)[-1]
        if paso in ("revisar", "registrar") and a != "succeeded" and not omitir:
            raise TransicionInvalida("Ese paso no se cancela: el siniestro se quedaría sin revisar o sin su número en "
                                     "el libro")

    def anteriores_hechos(self, t: Tarea) -> bool:
        """Los pasos de los que depende están hechos, u omitidos por una persona (Q4)."""
        hechas = self.sesion.scalar(select(func.count()).select_from(Tarea).where(
            Tarea.cliente_id == self.cliente_id, or_(Tarea.estado == "succeeded", Tarea.omitida.is_(True)),
            Tarea.id.in_([uuid.UUID(x) for x in t.depende_de])))
        return hechas == len(t.depende_de)

    def omitir_tarea(self, tarea_id: uuid.UUID, motivo: str) -> Tarea:
        """Un paso del plan que no hace falta, porque lo decide una persona (Q4). Solo si no ha empezado: lo que está en
        marcha o ya pidió una aprobación no se omite."""
        if not self.quien.persona:
            raise AprobacionInvalida("Solo una persona decide que un paso no hace falta")
        _, t = self.bloquear_tarea(tarea_id)
        if t.estado != "queued" or t.plan_id is None:
            raise TransicionInvalida("Solo se omite un paso de un plan que no ha empezado")
        t = self.mover_tarea(tarea_id, "cancelled", motivo, omitir=True)
        t.omitida = True
        self.sesion.flush()
        self.registrar("tarea_omitida", f"tarea:{t.id}", "cancelled", "cancelled", motivo,
                       solicitud=str(t.solicitud_id))
        return t

    def apertura_intentada(self, solicitud_id: uuid.UUID) -> bool:
        """Q9: se llamó (o se intentó llamar) a la aseguradora y nadie ha comprobado que no se abriera."""
        dadas = self.sesion.scalars(select(Aprobacion).where(
            Aprobacion.cliente_id == self.cliente_id, Aprobacion.solicitud_id == solicitud_id,
            Aprobacion.capacidad == "aseguradora.abrir_parte", Aprobacion.decision == "aprobada"))
        return any(self.intentada(a) for a in dadas)

    def hubo_intento(self, aprobacion_id: uuid.UUID) -> bool:
        """La puerta deja escrito, en otra transacción, que va a llamar: si el proceso cae después, solo queda eso."""
        return self.sesion.scalar(select(EventoAuditoria.id).where(
            EventoAuditoria.cliente_id == self.cliente_id, EventoAuditoria.accion == "herramienta_intento",
            EventoAuditoria.objeto == f"intento:{aprobacion_id}").limit(1)) is not None

    def intentada(self, ap: Aprobacion) -> bool:
        """Con esta aprobación se llamó o se pudo llamar, y nadie ha dicho que no se hiciera. `usada_en` no basta: un
        corte tras la llamada deshace esa marca (revisión de Q9: se podía abrir el parte dos veces)."""
        return (ap.usada_en is not None or self.hubo_intento(ap.id)) and not self._intento_descartado(ap.id)

    def aprobado_sin_abrir(self) -> set[uuid.UUID]:
        """R4: los que tienen la apertura aprobada y aún no se ha llamado. Con todo parado (también al restaurar una
        copia) son los que se abrirán solos en cuanto se quite la parada: una persona tiene que verlos antes."""
        dadas = self.sesion.execute(select(Aprobacion, Solicitud.estado, Tarea.estado).where(
            Aprobacion.cliente_id == self.cliente_id, Aprobacion.capacidad == "aseguradora.abrir_parte",
            Aprobacion.decision == "aprobada", Tarea.id == Aprobacion.tarea_id,
            Solicitud.id == Aprobacion.solicitud_id))
        return {a.solicitud_id for a, encargo, tarea in dadas
                if encargo in ESTADOS_CON_TAREAS and tarea in ("queued", "running")
                and a.id == self._ultima_aprobacion_de_tarea(a.tarea_id).id and not self.intentada(a)}

    def rehacer_desde(self, tarea_id: uuid.UUID, motivo: str) -> None:
        """Q9: un paso del plan y todos los que dependen de él vuelven a `queued`. No es un cambio de estado libre
        (objetos.json no deja salir de `succeeded` ni de `cancelled`): solo vale en un encargo que se rehízo, antes de
        que nada saliera fuera, y cada tarea deja su línea en la auditoría."""
        sol, t = self.bloquear_tarea(tarea_id)
        if sol.estado not in ESTADOS_CON_TAREAS or t.plan_id is None or self.apertura_intentada(sol.id):
            raise TransicionInvalida("Los pasos de este encargo no se pueden rehacer")
        del_plan, ids = [x for x in self.tareas(sol.id) if x.plan_id == t.plan_id], {str(t.id)}
        while nuevos := {str(x.id) for x in del_plan if set(x.depende_de) & ids} - ids:
            ids |= nuevos
        for x in del_plan:
            if str(x.id) not in ids or x.estado == "queued":
                continue
            if x.estado == "needs_approval":
                raise TransicionInvalida("Hay una aprobación sin decidir: decídela antes")
            antes, x.estado, x.omitida, x.intentos = x.estado, "queued", False, 0
            x.ultimo_error = x.ultimo_error_tipo = x.proxima_ejecucion = None
            self._soltar(x)
            self.sesion.flush()
            self.registrar("tarea_rehacer", f"tarea:{x.id}", antes, "queued", motivo, solicitud=str(sol.id),
                           version=sol.version)

    def a_qa_si_acabo(self, solicitud_id: uuid.UUID) -> bool:
        """Si no queda ningún paso del plan por hacer, el encargo pasa a EN_QA."""
        if any(x.estado not in ("succeeded", "cancelled") for x in self.tareas(solicitud_id) if x.plan_id is not None):
            return False
        self.mover_solicitud(solicitud_id, "EN_QA", "Todos los pasos del plan están hechos")
        return True

    @staticmethod
    def _soltar(t: Tarea) -> None:
        """La tarea deja de ser de un ejecutor (Q2): cada cambio de estado acaba el intento que hubiera en curso."""
        t.ejecucion_id = t.tomada_hasta = None

    def _exigir_paso_cumplido(self, t: Tarea, ultima: Aprobacion | None) -> None:
        """Repaso del 20/12 (04:35): dar por hecha una tarea de un plan cumple lo que dice su paso en la definición.

        Antes solo lo miraba la puerta, y a mano se podía dar por hecho `revisar` (tipo «humano») siendo un agente,
        `abrir` sin pasar por la puerta ni por su aprobación (también con la aprobación caducada) o un paso con los
        anteriores sin hacer. Empezar un paso fuera de orden sí se puede: la puerta no le deja usar capacidades."""
        try:
            paso = self.paso_de(t)
        except (DefinicionNoValida, OSError, KeyError) as e:
            raise TransicionInvalida(f"No se da por hecha: {str(e)[:200]}") from e
        if paso is None:
            return
        if t.depende_de:
            if not self.anteriores_hechos(t):
                raise TransicionInvalida("Faltan pasos anteriores del plan por terminar")
        if paso.get("tipo") == "humano" and not self.quien.persona:
            raise AprobacionInvalida(f"El paso {paso['id']} es de una persona: solo lo da por hecho una persona")
        caps = catalogo()
        pide = paso.get("aprobacion") or any(caps.get(c, {}).get("requiere_aprobacion")
                                              for c in paso.get("capacidades", []))
        hecho = ultima is not None and ultima.decision == "aprobada" and self.sesion.scalar(
            select(UsoHerramienta.id).where(UsoHerramienta.cliente_id == self.cliente_id,
                                            UsoHerramienta.tarea_id == t.id, UsoHerramienta.aprobacion_id == ultima.id,
                                            UsoHerramienta.resultado == "ok").limit(1)) is not None
        if pide and not hecho:  # «usada» no basta: se marca antes de llamar, también si la llamada falló (P5)
            raise TransicionInvalida(f"El paso {paso['id']} pide aprobación: solo se da por hecho ejecutándolo por "
                                     "la puerta con su aprobación")

    # --- reintentos guardados (P2, S5b) ----------------------------------------------------
    def registrar_fallo(self, tarea_id: uuid.UUID, error: ErrorClasificado, ahora: datetime | None = None,
                        azar=None, clave: str | None = None) -> Tarea:
        """Un intento de la tarea ha fallado. Se guarda en la tarea, no en memoria: tras un reinicio se sabe cuántos
        intentos lleva, qué falló y cuándo toca el siguiente.

        - Transitorio o de dependencia externa con intentos por delante: la tarea sigue en `running` con
          `proxima_ejecucion` (espera exponencial con azar de `reintentos.espera`).
        - Autorización, seguridad, política o permanente (P22: nunca se reintentan), o el último intento: la tarea pasa
          a `blocked`, de donde solo la saca una persona, y el encargo a ESCALADO si su estado lo permite.

        Con `clave` (Q2), el mismo fallo apuntado dos veces cuenta una: el ejecutor pone la de su intento."""
        ahora = ahora or datetime.now(UTC)
        t = self.tarea(tarea_id)
        sol = self.solicitud(t.solicitud_id, bloquear=True)
        self.sesion.refresh(t, with_for_update=True)
        if clave and self.sesion.scalar(select(EventoAuditoria.id).where(
                EventoAuditoria.cliente_id == self.cliente_id, EventoAuditoria.clave_idempotencia == clave,
                EventoAuditoria.objeto == f"tarea:{t.id}", EventoAuditoria.accion == "tarea_fallo").limit(1)):
            return t
        if t.estado != "running":
            raise TransicionInvalida(f"Solo falla una tarea en marcha, no una en {t.estado}")
        if sol.estado not in ESTADOS_CON_TAREAS:
            # Repaso del 19/12: como en mover_tarea. Si no, un fallo escalaba un encargo pendiente de aprobación
            # (PENDIENTE_APROBACION → ESCALADO es solo de la caducidad) y dejaba la aprobación colgando.
            raise TransicionInvalida(f"Un encargo en {sol.estado} no admite cambios en sus tareas")
        try:
            paso, aviso = self.paso_de(t), None
        except (DefinicionNoValida, OSError, KeyError) as e:
            # Repaso del 20/12 (03:25): como en la puerta. Con la definición vigente y no la del plan, un cambio
            # posterior cambiaba qué se reintenta; y si no cargaba, la excepción salía y el fallo no quedaba guardado.
            paso, aviso = None, str(e)[:200]
        # Repaso del 19/12: además de P22, el paso dice qué reintenta (`reintentar_solo` de la definición).
        no_se_reintenta = aviso is not None or error.tipo in NO_REINTENTABLES or (
            paso is not None and error.tipo not in paso.get("reintentar_solo", []))
        if t.intentos < t.max_intentos:  # repaso del 19/12: nunca pasa del máximo (la base lo rechazaría y se perdería)
            t.intentos += 1
        t.ultimo_error_tipo = error.tipo
        t.ultimo_error = str(error)[:LARGO_ERROR]
        para = no_se_reintenta or t.intentos >= t.max_intentos
        causa = f"No se reintenta: {aviso}" if aviso else "No se reintenta" if no_se_reintenta else "Intentos agotados"
        motivo = (f"{causa} "
                  f"({error.tipo}, {t.intentos} de {t.max_intentos}): una persona decide") if para else (
                  f"Fallo {error.tipo}, intento {t.intentos} de {t.max_intentos}: se reintenta")
        if para:
            t.proxima_ejecucion = None
            reglas.exigir_permitida(MAQUINA_TAREA, t.estado, "blocked", "Tarea: ")
            t.estado = "blocked"
        else:
            t.proxima_ejecucion = ahora + timedelta(seconds=espera(t.intentos, azar=azar))
        self._soltar(t)
        self.sesion.flush()
        self.registrar("tarea_fallo", f"tarea:{t.id}", "running", t.estado, motivo, clave, solicitud=str(sol.id),
                       tipo=error.tipo, intentos=t.intentos, max_intentos=t.max_intentos,
                       proxima=t.proxima_ejecucion.isoformat() if t.proxima_ejecucion else None)
        if para and sol.estado == "EN_EJECUCION":  # desde PLANIFICADO o RETRABAJO, la señal es la tarea bloqueada
            self._cambiar(sol, "ESCALADO", motivo, actor=ACTOR_REINTENTOS, tarea=str(t.id))
        return t

    # --- quién ejecuta las tareas (Q2, S8) ---------------------------------------------------
    def tareas_que_tocan(self, ahora: datetime) -> list[uuid.UUID]:
        """Las tareas de un plan que un ejecutor puede coger ya: sin empezar o en marcha y libres, con los pasos
        anteriores hechos y su hora cumplida, de encargos que trabajan. También las de un ejecutor al que se le pasó la
        hora. No mira de quién es el paso (humano o no): eso lo sabe la definición."""
        return list(self.sesion.scalars(text("""
            SELECT t.id FROM tarea t JOIN solicitud s ON s.id = t.solicitud_id AND s.cliente_id = t.cliente_id
            WHERE t.cliente_id = :c AND t.plan_id IS NOT NULL AND t.estado IN ('queued', 'running')
              AND s.estado = ANY(:trabajan)
              AND (t.proxima_ejecucion IS NULL OR t.proxima_ejecucion <= :ahora)
              AND (t.tomada_hasta IS NULL OR t.tomada_hasta <= :ahora)
              AND NOT EXISTS (SELECT 1 FROM json_array_elements_text(t.depende_de) d
                              LEFT JOIN tarea p ON p.id = d::uuid AND p.cliente_id = t.cliente_id
                              WHERE p.estado IS DISTINCT FROM 'succeeded' AND p.omitida IS NOT TRUE)
            ORDER BY coalesce(t.proxima_ejecucion, t.creado_en), t.creado_en, t.id
            """), {"c": self.cliente_id, "trabajan": list(ESTADOS_CON_TAREAS), "ahora": ahora}))

    def reservar(self, tarea_id: uuid.UUID) -> tuple[Solicitud, Tarea] | None:
        """Como `bloquear_tarea`, pero sin esperar: None si otro la tiene (SKIP LOCKED)."""
        t = self.tarea(tarea_id)
        sol = self.sesion.scalar(select(Solicitud).where(
            Solicitud.id == t.solicitud_id, Solicitud.cliente_id == self.cliente_id)
            .with_for_update(skip_locked=True).execution_options(populate_existing=True))
        if sol is None:
            return None
        self.sesion.refresh(t, with_for_update=True)
        return sol, t

    def tomar(self, t: Tarea, hasta: datetime) -> uuid.UUID:
        """El intento queda a nombre de un ejecutor hasta `hasta`. Devuelve su identificador: quien vuelva con otro ya
        no la tiene."""
        t.ejecucion_id, t.tomada_hasta = uuid.uuid4(), hasta
        t.proxima_ejecucion = None
        self.sesion.flush()
        self.registrar("tarea_tomada", f"tarea:{t.id}", t.estado, t.estado, "Un ejecutor empieza un intento",
                       solicitud=str(t.solicitud_id), ejecucion=str(t.ejecucion_id), hasta=hasta.isoformat())
        return t.ejecucion_id

    def soltar(self, t: Tarea) -> None:
        self._soltar(t)
        self.sesion.flush()

    def sin_anotar(self, hoy: date | None = None) -> list[dict]:
        """Q10: los siniestros que siguen sin estar en el libro y a los que se les acaba el plazo; primero, el que antes
        vence. Cuenta desde que llegó el mensaje, esté como esté el encargo: devuelto, parado, en cuarentena,
        pospuesto o a falta de la póliza. No cuentan los de un tercero (así lo dicen los casos) ni los ya cerrados."""
        hoy = hoy or hoy_es()
        anotados = select(LibroSiniestro.solicitud_id).where(LibroSiniestro.cliente_id == self.cliente_id)
        q = select(Solicitud, Documento.recibido_el).join(
            Documento, (Documento.solicitud_id == Solicitud.id) & (Documento.cliente_id == Solicitud.cliente_id)).where(
            Solicitud.cliente_id == self.cliente_id, Documento.canal.is_not(None),
            Solicitud.estado.not_in(ESTADOS_CERRADOS), Solicitud.id.not_in(anotados)).order_by(Documento.recibido_el)
        salida = []
        for sol, recibido in self.sesion.execute(q).all():
            vence = vence_libro(recibido)
            quedan = (vence - hoy).days
            if quedan > ajustes().aviso_libro_dias:
                continue
            r = self._ultima_revision(sol)
            if r is not None and r.decision != "devuelta" and r.valores["remitente"] == "tercero":
                continue
            cuando = (f"el plazo acabó el {vence:%d/%m/%Y}" if quedan < 0 else
                      f"el plazo acaba el {vence:%d/%m/%Y}, " + ("hoy" if quedan == 0 else f"en {quedan} días"
                                                                 if quedan > 1 else "mañana"))
            salida.append({"encargo_id": sol.id, "vence": vence.isoformat(), "quedan_dias": quedan,
                           "motivo": f"Sin anotar en el libro de siniestros: {cuando}"})
        return salida

    def esperan_a_persona(self, hoy: date | None = None) -> list[dict]:
        """Todo lo del cliente que no avanza sin una persona (Q2): la lista que enseña la bandeja. Se calcula cada vez a
        partir del estado guardado; no hay avisos aparte que se puedan perder o quedar viejos."""
        salida, pedidas = [], set()
        encargos = {s.id: s for s in self.solicitudes()}
        for s in encargos.values():
            if s.estado in ESTADOS_QUE_ESPERAN:
                salida.append({"tipo": "encargo", "encargo_id": s.id, "tarea_id": None, "motivo": s.estado})
        for ap in self.sesion.scalars(select(Aprobacion).where(
                Aprobacion.cliente_id == self.cliente_id, Aprobacion.decision == "pendiente",
                Aprobacion.tarea_id.is_not(None)).order_by(Aprobacion.creado_en)):
            pedidas.add(ap.tarea_id)
            salida.append({"tipo": "aprobacion", "encargo_id": ap.solicitud_id, "tarea_id": ap.tarea_id,
                           "motivo": f"Aprobar {ap.capacidad}", "aprobacion_id": ap.id})
        tareas = self.tareas_del_cliente()
        for s in encargos.values():  # Q8: con plan y sin nada por delante, nadie lo movía ni lo veía
            suyas = [t for t in tareas if t.solicitud_id == s.id and t.plan_id is not None]
            if suyas and (s.estado in ("REABIERTO", "EN_CLASIFICACION") or s.estado in ESTADOS_CON_TAREAS and all(
                    t.estado in ("succeeded", "cancelled") for t in suyas)):
                salida.append({"tipo": "encargo", "encargo_id": s.id, "tarea_id": None,
                               "motivo": "No queda ningún paso por hacer: decide cómo sigue"})
        estado = {str(t.id): "succeeded" if t.omitida else t.estado for t in tareas}
        for t in tareas:
            if t.plan_id is None or encargos[t.solicitud_id].estado not in ("ESCALADO", *ESTADOS_CON_TAREAS):
                continue
            base = {"encargo_id": t.solicitud_id, "tarea_id": t.id}
            if t.estado == "needs_approval" and t.id not in pedidas:
                salida.append({"tipo": "tarea_parada", **base, "motivo": "La aprobación caducó: pídela otra vez"})
            elif t.estado == "failed":
                salida.append({"tipo": "tarea_parada", **base, "motivo": "Se dio por fallida y no se puede retomar"})
            elif t.estado == "blocked":
                salida.append({"tipo": "tarea_parada", **base, "motivo": t.ultimo_error or "Parada a mano"})
            elif t.estado == "queued" and any(estado.get(d) == "cancelled" for d in t.depende_de):
                salida.append({"tipo": "plan_parado", **base, "motivo": "Un paso anterior se canceló"})
            elif t.estado in ("queued", "running") and all(estado.get(d) == "succeeded" for d in t.depende_de):
                try:
                    paso = self.paso_de(t)
                except (DefinicionNoValida, OSError, KeyError):
                    continue  # el ejecutor lo toma, apunta el fallo y sale como tarea parada
                if paso is not None and paso.get("tipo") == "humano":
                    salida.append({"tipo": "paso_humano", **base, "motivo": paso["criterio_aceptacion"]})
        # Q10: además de lo que espere cada uno, no en su lugar.
        salida += [{"tipo": "plazo_libro", "tarea_id": None, **x} for x in self.sin_anotar(hoy)]
        return salida

    def paso_de(self, t: Tarea) -> dict | None:
        """El paso de la definición del plan al que pertenece la tarea (None si no es de un plan).

        Lanza DefinicionNoValida si la definición del plan ya no carga o cambió después de crearlo (repaso del 20/12):
        las reglas de un plan son las de su definición, no las de una posterior."""
        if t.plan_id is None or not (t.clave_idempotencia or "").startswith(PREFIJO_PLAN):
            return None
        plan = self.sesion.scalar(select(Plan).where(Plan.id == t.plan_id, Plan.cliente_id == self.cliente_id))
        if plan is None:
            return None
        defn = cargar_definicion(plan.contenido["definicion"])
        if cambio_desde_el_plan(plan.contenido, defn):
            raise DefinicionNoValida("La definición del proceso cambió después de crear el plan: una persona lo revisa")
        nombre = t.clave_idempotencia.rsplit(":", 1)[-1]
        return next((p for p in defn["tareas"] if p["id"] == nombre), None)

    def tareas_del_cliente(self) -> list[Tarea]:
        q = select(Tarea).where(Tarea.cliente_id == self.cliente_id).order_by(Tarea.creado_en)
        return list(self.sesion.scalars(q))

    # --- aprobaciones (P10) --------------------------------------------------------------
    def pedir_aprobacion(self, solicitud_id: uuid.UUID, objeto: str, motivo: str) -> Aprobacion:
        """Pide la aprobación de la versión actual y pasa el encargo de EN_QA a PENDIENTE_APROBACION."""
        sol = self.solicitud(solicitud_id, bloquear=True)
        ap = Aprobacion(cliente_id=self.cliente_id, solicitud_id=sol.id, objeto=objeto, version=sol.version,
                        solicitada_por=self.quien.usuario,
                        caduca_en=datetime.now(UTC) + timedelta(hours=ajustes().aprobacion_caduca_h))
        self.sesion.add(ap)
        self.sesion.flush()
        self._cambiar(sol, "PENDIENTE_APROBACION", motivo or "Pide aprobación", aprobacion=str(ap.id))
        self.registrar("aprobacion_pedida", f"aprobacion:{ap.id}", None, "pendiente", motivo,
                       solicitud=str(sol.id), version=ap.version, caduca_en=ap.caduca_en.isoformat())
        return ap

    def aprobacion(self, aprobacion_id: uuid.UUID) -> Aprobacion:
        ap = self.sesion.scalar(select(Aprobacion).where(Aprobacion.id == aprobacion_id,
                                                         Aprobacion.cliente_id == self.cliente_id))
        if ap is None:
            raise NoEncontrado(str(aprobacion_id))
        return ap

    def aprobaciones(self, solicitud_id: uuid.UUID) -> list[Aprobacion]:
        sol = self.solicitud(solicitud_id)
        q = select(Aprobacion).where(Aprobacion.cliente_id == self.cliente_id, Aprobacion.solicitud_id == sol.id)
        return list(self.sesion.scalars(q.order_by(Aprobacion.creado_en)))

    def decidir_aprobacion(self, aprobacion_id: uuid.UUID, aprobada: bool, motivo: str,
                           si_rechaza: str = "RETRABAJO") -> Aprobacion:
        """Aprobar o rechazar. Reglas de P10 y de motor.aprobar, en código y no en el modelo.

        Al rechazar, el aprobador elige entre devolver (RETRABAJO, versión + 1) o rechazar del todo (RECHAZADO): son las
        dos salidas de PENDIENTE_APROBACION que da la Guía v1.4 §4 además de ENTREGADO.
        """
        if si_rechaza not in ("RETRABAJO", "RECHAZADO"):
            raise TransicionInvalida(f"Al rechazar se va a RETRABAJO o a RECHAZADO, no a {si_rechaza}")
        ap = self.aprobacion(aprobacion_id)
        if ap.tarea_id is not None:
            if not aprobada and si_rechaza == "RECHAZADO":
                # P5: antes se ignoraba en silencio. Rechazar una capacidad cancela la tarea; el encargo no cambia.
                raise TransicionInvalida("Rechazar una capacidad cancela su tarea; el encargo no se rechaza así")
            return self.decidir_aprobacion_capacidad(aprobacion_id, aprobada, motivo)
        sol = self.solicitud(ap.solicitud_id, bloquear=True)
        self.sesion.refresh(ap, with_for_update=True)  # nadie más la decide a la vez
        if ap.decision == "caducada":
            raise AprobacionInvalida("Esta aprobación caducó sin decisión: el encargo ha vuelto como pregunta")
        if ap.decision != "pendiente":
            raise AprobacionInvalida("Esta aprobación ya está decidida")
        if ap.caduca_en is not None and ap.caduca_en <= datetime.now(UTC):
            raise AprobacionInvalida("Esta aprobación ha caducado: ya no se puede decidir")
        reglas.comprobar_aprobador(self.quien, (ap.solicitada_por, str(sol.autor_id), *self.revisores(sol.id)))
        if sol.estado != "PENDIENTE_APROBACION" or ap.version != sol.version:
            raise AprobacionInvalida("La aprobación es de otra versión o el encargo ya no la espera")
        reglas.exigir_motivo_decision(motivo)
        ap.decision = "aprobada" if aprobada else "rechazada"
        ap.aprobador_id = uuid.UUID(self.quien.usuario)
        ap.motivo = motivo
        ap.decidida_en = datetime.now(UTC)
        self.sesion.flush()
        self.registrar("aprobacion_decidida", f"aprobacion:{ap.id}", "pendiente", ap.decision, motivo,
                       solicitud=str(sol.id), version=ap.version)
        self._cambiar(sol, "ENTREGADO" if aprobada else si_rechaza, motivo, aprobacion=str(ap.id))
        return ap

    def revisores(self, solicitud_id: uuid.UUID) -> list[str]:
        """Q4: quien revisó los datos de un siniestro no aprueba su apertura ni su entrega: sería su propio trabajo."""
        return [str(u) for u in self.sesion.scalars(select(Revision.revisado_por).distinct().where(
            Revision.cliente_id == self.cliente_id, Revision.solicitud_id == solicitud_id))]

    def caducar_vencidas(self, ahora: datetime | None = None) -> list[Aprobacion]:
        """Caduca las aprobaciones pendientes de este cliente cuyo plazo ha pasado (N3c; P10: nunca aprobación tácita).

        Caducidad perezosa, como la expiración pasiva de Redis (`REDIS-EXPIRE`): no hace falta un proceso aparte; se
        comprueba al empezar cada petición del cliente, dentro de su transacción y con su RLS, así que un cliente no
        caduca nunca lo de otro. La aprobación queda «caducada» sin aprobador y el encargo pasa a ESCALADO: vuelve como
        pregunta y no continúa. Bloquea en el mismo orden que `decidir_aprobacion` (encargo y después aprobación) para
        que una decisión y una caducidad a la vez no se crucen."""
        ahora = ahora or datetime.now(UTC)
        q = select(Aprobacion.id, Aprobacion.solicitud_id).where(
            Aprobacion.cliente_id == self.cliente_id, Aprobacion.decision == "pendiente",
            Aprobacion.caduca_en.is_not(None), Aprobacion.caduca_en <= ahora).order_by(Aprobacion.solicitud_id)
        caducadas = []
        for ap_id, sol_id in self.sesion.execute(q).all():
            sol = self.solicitud(sol_id, bloquear=True)
            ap = self.aprobacion(ap_id)
            self.sesion.refresh(ap, with_for_update=True)
            if ap.decision != "pendiente":  # la decidió alguien mientras esperábamos el bloqueo
                continue
            ap.decision = "caducada"
            ap.decidida_en = ahora
            ap.motivo = "Caducó sin decisión: no continúa y vuelve como pregunta"
            self.sesion.flush()
            self.registrar("aprobacion_caducada", f"aprobacion:{ap.id}", "pendiente", "caducada", ap.motivo,
                           actor=ACTOR_SISTEMA, solicitud=str(sol.id), version=ap.version,
                           caduca_en=ap.caduca_en.isoformat(), disparado_por=self.quien.usuario)
            if sol.estado == "PENDIENTE_APROBACION" or (ap.tarea_id is not None
                                                         and MAQUINA.permitida(sol.estado, "ESCALADO")):
                # La de una capacidad (P4) también vuelve como pregunta: la tarea sigue en pausa y nada se ejecuta.
                self._cambiar(sol, "ESCALADO", "Aprobación caducada: una persona decide cómo seguir",
                              actor=ACTOR_SISTEMA, aprobacion=str(ap.id))
            caducadas.append(ap)
        return caducadas

    # --- aprobación de una capacidad: pausa y reanuda (P4, S6b) ------------------------------
    def _ultima_aprobacion_de_tarea(self, tarea_id: uuid.UUID) -> Aprobacion | None:
        q = (select(Aprobacion).where(Aprobacion.cliente_id == self.cliente_id, Aprobacion.tarea_id == tarea_id)
             .order_by(Aprobacion.creado_en.desc(), Aprobacion.id).limit(1))
        return self.sesion.scalar(q)

    def bloquear_tarea(self, tarea_id: uuid.UUID) -> tuple[Solicitud, Tarea]:
        """Encargo y después tarea, en el mismo orden que el resto de operaciones (sin cruces entre transacciones), y
        releídos: lo que se compruebe después ya no lo cambia otra transacción hasta el final de esta."""
        t = self.tarea(tarea_id)
        sol = self.solicitud(t.solicitud_id, bloquear=True)
        self.sesion.refresh(t, with_for_update=True)
        return sol, t

    def aprobacion_de_capacidad(self, tarea_id: uuid.UUID, capacidad: str, huella: str) -> Aprobacion | None:
        """La aprobación dada para esta tarea, esta capacidad y estos parámetros exactos, reservada hasta el final de la
        transacción: dos usos a la vez con la misma aprobación se aplican uno detrás de otro y solo uno ejecuta.
        Solo vale la de la versión actual del encargo: si se rehízo (RETRABAJO o REABIERTO), hay que aprobar otra vez
        (Guía v1.4 §4; repaso P5)."""
        sol, _ = self.bloquear_tarea(tarea_id)
        q = (select(Aprobacion)
             .where(Aprobacion.cliente_id == self.cliente_id, Aprobacion.tarea_id == tarea_id,
                    Aprobacion.capacidad == capacidad, Aprobacion.huella_parametros == huella,
                    Aprobacion.decision == "aprobada", Aprobacion.version == sol.version)
             .order_by(Aprobacion.decidida_en.desc()).limit(1)
             .with_for_update().execution_options(populate_existing=True))
        ap = self.sesion.scalar(q)
        # Q8: una persona comprobó que con esta no se hizo nada: ya no cuenta y hay que aprobar de nuevo.
        return None if ap is not None and self._intento_descartado(ap.id) else ap

    def pedir_aprobacion_capacidad(self, tarea_id: uuid.UUID, capacidad: str, huella: str,
                                   motivo: str) -> Aprobacion:
        """La puerta la pide: la tarea pasa a `needs_approval` (pausa) y la aprobación queda ligada a la tarea, a la
        capacidad y a la huella de los parámetros exactos (Guía v1.4 §5: «aprobación vinculada al payload exacto»).
        La pide la identidad que usa la puerta; por eso esa identidad no la puede decidir."""
        sol, t = self.bloquear_tarea(tarea_id)
        if t.estado != "running" or sol.estado not in ESTADOS_CON_TAREAS:
            raise TransicionInvalida(f"Solo pide aprobación una tarea en marcha de un encargo que trabaja, no una en "
                                     f"{t.estado} de un encargo en {sol.estado}")
        ap = Aprobacion(cliente_id=self.cliente_id, solicitud_id=sol.id, objeto=f"capacidad:{capacidad}"[:200],
                        version=sol.version, solicitada_por=self.quien.usuario, tarea_id=t.id, capacidad=capacidad,
                        huella_parametros=huella,
                        caduca_en=datetime.now(UTC) + timedelta(hours=ajustes().aprobacion_caduca_h))
        self.sesion.add(ap)
        reglas.exigir_permitida(MAQUINA_TAREA, t.estado, "needs_approval", "Tarea: ")
        t.estado = "needs_approval"
        self._soltar(t)
        self.sesion.flush()
        self.registrar("aprobacion_pedida", f"aprobacion:{ap.id}", None, "pendiente", motivo, solicitud=str(sol.id),
                       tarea=str(t.id), capacidad=capacidad, huella=huella, version=ap.version,
                       caduca_en=ap.caduca_en.isoformat())
        self.registrar("tarea_mover", f"tarea:{t.id}", "running", "needs_approval", motivo, solicitud=str(sol.id),
                       aprobacion=str(ap.id))
        return ap

    def decidir_aprobacion_capacidad(self, aprobacion_id: uuid.UUID, aprobada: bool, motivo: str) -> Aprobacion:
        """Una persona del mismo cliente, con rol de aprobación, que no la pidió ni es la autora del encargo, decide.
        Aprobada: la tarea vuelve a marcha y la puerta ejecutará la capacidad con esos parámetros, una sola vez.
        Rechazada: la tarea se cancela. En los dos casos queda en la auditoría."""
        ap = self.aprobacion(aprobacion_id)
        if ap.tarea_id is None:
            raise AprobacionInvalida("Esta aprobación es del encargo, no de una capacidad")
        sol, t = self.bloquear_tarea(ap.tarea_id)
        self.sesion.refresh(ap, with_for_update=True)
        if ap.decision == "caducada":
            raise AprobacionInvalida("Esta aprobación caducó sin decisión: el encargo ha vuelto como pregunta")
        if ap.decision != "pendiente":
            raise AprobacionInvalida("Esta aprobación ya está decidida")
        if ap.caduca_en is not None and ap.caduca_en <= datetime.now(UTC):
            raise AprobacionInvalida("Esta aprobación ha caducado: ya no se puede decidir")
        reglas.comprobar_aprobador(self.quien, (ap.solicitada_por, str(sol.autor_id), *self.revisores(sol.id)))
        if t.estado != "needs_approval" or sol.estado not in ESTADOS_CON_TAREAS or ap.version != sol.version:
            raise AprobacionInvalida("La tarea ya no espera esta aprobación o el encargo es de otra versión")
        reglas.exigir_motivo_decision(motivo)
        ap.decision = "aprobada" if aprobada else "rechazada"
        ap.aprobador_id = uuid.UUID(self.quien.usuario)
        ap.motivo = motivo
        ap.decidida_en = datetime.now(UTC)
        a = "running" if aprobada else "cancelled"
        reglas.exigir_permitida(MAQUINA_TAREA, t.estado, a, "Tarea: ")
        t.estado = a
        self.sesion.flush()
        self.registrar("aprobacion_decidida", f"aprobacion:{ap.id}", "pendiente", ap.decision, motivo,
                       solicitud=str(sol.id), tarea=str(t.id), capacidad=ap.capacidad, huella=ap.huella_parametros)
        self.registrar("tarea_mover", f"tarea:{t.id}", "needs_approval", a, motivo, solicitud=str(sol.id),
                       aprobacion=str(ap.id))
        return ap

    def comprobar_intento(self, tarea_id: uuid.UUID, hecho: bool, motivo: str,
                          salida: dict | None = None) -> Aprobacion:
        """Q8: se llamó con una aprobación y no consta que saliera bien. Una persona con rol de aprobación comprueba qué
        pasó: si no se hizo, la puerta podrá pedir **otra** aprobación; si se hizo, se anota lo que devolvió. En los dos
        casos la tarea vuelve a marcha. Sin esto, el siniestro no podía seguir de ninguna manera."""
        sol, t = self.bloquear_tarea(tarea_id)
        ap = self._ultima_aprobacion_de_tarea(t.id)
        if ap is None or not self.intentada(ap) or t.estado != "blocked":
            raise TransicionInvalida("No hay ningún intento por comprobar en esta tarea")
        reglas.comprobar_aprobador(self.quien, (ap.solicitada_por, str(sol.autor_id), *self.revisores(sol.id)))
        reglas.exigir_motivo_decision(motivo)
        if hecho:
            if not salida:
                raise TransicionInvalida("Si se hizo, hace falta lo que devolvió")
            uso = UsoHerramienta(cliente_id=self.cliente_id, tarea_id=t.id, herramienta=ap.capacidad, parametros={},
                                 autorizado=True, requiere_aprobacion=True, resultado="ok", aprobacion_id=ap.id,
                                 huella_parametros=ap.huella_parametros, salida=salida)
            self.sesion.add(uso)
        if ap.usada_en is None:  # el corte deshizo la marca: se pone ahora, que ya se sabe qué pasó
            self.marcar_usada(ap)
        self.registrar("intento_comprobado", f"intento:{ap.id}", None, "hecho" if hecho else "no_hecho", motivo,
                       solicitud=str(sol.id), tarea=str(t.id), capacidad=ap.capacidad)
        if sol.estado == "ESCALADO":
            self._cambiar(sol, "PLANIFICADO", f"Comprobado: {'se hizo' if hecho else 'no se hizo'}. {motivo}")
        self.mover_tarea(t.id, "running", motivo)
        if hecho:  # aquí mismo, sin volver a pasar por el paso: si el encargo se rehízo, su revisión es de antes
            self.mover_tarea(t.id, "succeeded", motivo)
        return ap

    def _intento_descartado(self, aprobacion_id: uuid.UUID) -> bool:
        return self.sesion.scalar(select(EventoAuditoria.id).where(
            EventoAuditoria.cliente_id == self.cliente_id, EventoAuditoria.accion == "intento_comprobado",
            EventoAuditoria.objeto == f"intento:{aprobacion_id}", EventoAuditoria.despues == "no_hecho")
            .limit(1)) is not None

    def marcar_usada(self, ap: Aprobacion) -> None:
        """Se ha intentado ejecutar la capacidad con esta aprobación (bien o con error): ya no se ejecuta otra vez con
        ella. También con error: un corte puede llegar después de que lo externo se hiciera (repaso P5)."""
        if ap.decision != "aprobada" or ap.usada_en is not None:
            raise AprobacionInvalida("Esta aprobación no está aprobada o ya se usó")
        ap.usada_en = datetime.now(UTC)
        self.sesion.flush()

    # --- botón de parada (P4, S6b) ------------------------------------------------------------
    def parada_activa(self, capacidad: str | None = None) -> Parada | None:
        """La parada puesta que alcanza a `capacidad`: la de todo el cliente o la de esa capacidad. Sin capacidad, solo
        la de todo el cliente."""
        cond = Parada.capacidad.is_(None) if capacidad is None else or_(Parada.capacidad.is_(None),
                                                                         Parada.capacidad == capacidad)
        q = (select(Parada).where(Parada.cliente_id == self.cliente_id, Parada.quitada_en.is_(None), cond)
             .order_by(Parada.capacidad.is_not(None), Parada.puesta_en).limit(1))
        return self.sesion.scalar(q)

    def cerrojo_parada(self, exclusivo: bool = False) -> None:
        """Cerrojo de la transacción para el cliente: la puerta lo toma compartido y poner una parada, exclusivo. Así
        una parada puesta a la vez que un uso espera a que el uso acabe, o el uso la ve (repaso P5)."""
        funcion = "pg_advisory_xact_lock" if exclusivo else "pg_advisory_xact_lock_shared"
        self.sesion.execute(text(f"SELECT {funcion}(hashtext(:k))"), {"k": f"parada:{self.cliente_id}"})

    def exigir_sin_parada(self) -> None:
        p = self.parada_activa()
        if p is not None:
            raise TransicionInvalida(f"Parada puesta para todo el cliente ({p.motivo}): no se crean tareas nuevas")

    def paradas(self) -> list[Parada]:
        q = select(Parada).where(Parada.cliente_id == self.cliente_id).order_by(Parada.puesta_en)
        return list(self.sesion.scalars(q))

    def poner_parada(self, motivo: str, capacidad: str | None = None) -> Parada:
        """Para todo lo del cliente (o una capacidad). Solo una persona con rol de aprobación. Ponerla otra vez cuando
        ya está puesta devuelve la que hay (no hay dos a la vez: índice único `uq_parada_puesta`)."""
        reglas.comprobar_parada(self.quien, "poner")
        reglas.exigir_motivo(motivo, "La parada necesita motivo")
        if capacidad is not None and capacidad not in catalogo():
            # Repaso P5: una mal escrita se guardaba y no paraba nada; quien la ponía creía haber parado.
            raise TransicionInvalida(f"La capacidad {capacidad!r} no está en el catálogo: no hay nada que parar")
        self.cerrojo_parada(exclusivo=True)
        previa = self.sesion.scalar(select(Parada).where(
            Parada.cliente_id == self.cliente_id, Parada.quitada_en.is_(None),
            Parada.capacidad.is_(None) if capacidad is None else Parada.capacidad == capacidad))
        if previa is not None:
            return previa
        p = Parada(cliente_id=self.cliente_id, capacidad=capacidad, motivo=motivo, puesta_por=self.quien.usuario)
        self.sesion.add(p)
        self.sesion.flush()
        self.registrar("parada_puesta", f"parada:{p.id}", None, "puesta", motivo, capacidad=capacidad or "*")
        return p

    def quitar_parada(self, parada_id: uuid.UUID, motivo: str) -> Parada:
        """Solo una persona con rol de aprobación; un agente nunca. Queda en la auditoría con su motivo."""
        reglas.comprobar_parada(self.quien, "quitar")
        reglas.exigir_motivo(motivo, "Quitar la parada necesita motivo")
        p = self.sesion.scalar(select(Parada).where(Parada.id == parada_id, Parada.cliente_id == self.cliente_id)
                               .with_for_update())
        if p is None:
            raise NoEncontrado(str(parada_id))
        if p.quitada_en is not None:
            raise TransicionInvalida("Esta parada ya está quitada")
        p.quitada_por = self.quien.usuario
        p.quitada_en = datetime.now(UTC)
        p.motivo_quitar = motivo
        self.sesion.flush()
        self.registrar("parada_quitada", f"parada:{p.id}", "puesta", "quitada", motivo, capacidad=p.capacidad or "*")
        return p

    def ultimas_aprobaciones(self) -> dict[uuid.UUID, Aprobacion]:
        """La última aprobación de cada encargo del cliente (para la lista de la oficina). Las de una capacidad (P4)
        son de una tarea, no del encargo: no cuentan aquí."""
        q = select(Aprobacion).where(Aprobacion.cliente_id == self.cliente_id,
                                     Aprobacion.tarea_id.is_(None)).order_by(Aprobacion.creado_en)
        return {a.solicitud_id: a for a in self.sesion.scalars(q)}

    def ultimos_cambios(self) -> dict[str, EventoAuditoria]:
        """N3d: el último cambio de estado de cada encargo y de cada tarea del cliente (`solicitud:<id>` o
        `tarea:<id>`), para que una oficina vea quién movió lo suyo desde otra oficina y por qué."""
        ultimos = (select(func.max(EventoAuditoria.id))
                   .where(EventoAuditoria.cliente_id == self.cliente_id,
                          EventoAuditoria.accion.in_(("alta", "mover", "tarea_alta", "tarea_mover")))
                   .group_by(EventoAuditoria.objeto))
        q = select(EventoAuditoria).where(EventoAuditoria.id.in_(ultimos))
        return {e.objeto: e for e in self.sesion.scalars(q)}

    def nombres(self) -> dict[str, str]:
        """Nombre de cada usuario del cliente, para enseñar quién hizo un cambio (no se envía su correo)."""
        return {str(u.id): u.nombre for u in self.sesion.scalars(select(Usuario).where(
            Usuario.cliente_id == self.cliente_id))}

    # --- auditoría ----------------------------------------------------------------------
    def eventos(self, solicitud_id: uuid.UUID) -> list[EventoAuditoria]:
        sol = self.solicitud(solicitud_id)
        q = select(EventoAuditoria).where(
            EventoAuditoria.cliente_id == self.cliente_id,
            or_(EventoAuditoria.objeto == f"solicitud:{sol.id}",
                EventoAuditoria.datos["solicitud"].as_string() == str(sol.id)),
        )
        return list(self.sesion.scalars(q.order_by(EventoAuditoria.id)))

    def registrar(self, accion: str, objeto: str, antes: str | None, despues: str | None, motivo: str,
                  clave: str | None = None, actor: str | None = None, **datos: object) -> EventoAuditoria:
        ev = EventoAuditoria(cliente_id=self.cliente_id, actor=actor or self.quien.usuario, accion=accion,
                             objeto=objeto,
                             antes=antes, despues=despues, motivo=motivo, clave_idempotencia=clave, datos=datos)
        self.sesion.add(ev)
        self.sesion.flush()
        return ev

    def buscar_conocimiento(self, consulta: str, limite: int = 10, comun: str = "") -> list[dict]:
        """Búsqueda de texto con permisos y cita obligatoria: fichas sin fuente no se devuelven. Entre clientes, la RLS
        y el filtro de aquí. Dentro del cliente (NX2), lo que sale de un original solo lo encuentra quien puede leerlo,
        y solo mientras está aceptado. `fragmento` marca lo encontrado entre los caracteres 2 y 3. Del conocimiento
        común, solo lo que empieza por `comun`; con él puesto, lo del cliente va primero."""
        filas = self.sesion.execute(
            text(
                """
                SELECT f.id, f.codigo, f.titulo, f.estado, f.cliente_id,
                       ts_rank(f.busqueda, q) AS relevancia,
                       ts_headline('spanish', f.cuerpo, q, :marcas) AS fragmento,
                       json_agg(json_build_object('codigo', fu.codigo, 'titulo', fu.titulo, 'url', fu.url,
                                                  'cita', ff.cita, 'original', fu.original_id)
                                ORDER BY fu.codigo) AS fuentes
                FROM ficha_conocimiento f
                CROSS JOIN websearch_to_tsquery('spanish', :consulta) q
                JOIN ficha_fuente ff ON ff.ficha_id = f.id
                JOIN fuente fu ON fu.id = ff.fuente_id
                WHERE f.busqueda @@ q AND f.estado NOT IN ('deprecated', 'raw')
                  AND (f.cliente_id = :cliente OR f.cliente_id IS NULL AND starts_with(f.origen, :comun))
                  AND NOT EXISTS (
                    SELECT 1 FROM ficha_fuente f2 JOIN fuente u2 ON u2.id = f2.fuente_id
                    LEFT JOIN original o ON o.id = u2.original_id
                    WHERE f2.ficha_id = f.id AND u2.original_id IS NOT NULL
                      AND NOT coalesce(o.estado = 'aceptado' AND (:lo_ve_todo OR json_array_length(o.lectores) = 0
                                       OR jsonb_exists_any(o.lectores::jsonb, :papeles)), false))
                GROUP BY f.id, q
                ORDER BY (:comun <> '' AND f.cliente_id IS NULL), relevancia DESC, f.codigo
                LIMIT :limite
                """
            ),
            {"consulta": consulta, "cliente": self.cliente_id, "limite": limite, "comun": comun,
             "lo_ve_todo": reglas.es_aprobador(self.quien), "papeles": sorted(self.quien.roles),
             "marcas": "StartSel=\x02, StopSel=\x03, MaxWords=45, MinWords=20, MaxFragments=2, "
                       "FragmentDelimiter=\" … \""},
        ).mappings()
        return [dict(f) for f in filas]
