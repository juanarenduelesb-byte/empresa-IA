"""El expediente de un siniestro en la base: propuesta de las reglas y revisión del tramitador (Q4, punto 6 de docs/39).

- `proponer`: las reglas fijas (`apertura.evaluar`) sobre los hechos extraídos y la cartera del cliente. Con daños
  personales, el texto del mensaje se borra aquí (D-024): queda «hay daños personales», y el detalle lo lleva una
  persona desde el canal original.
- `revisar`: una persona acepta, corrige o devuelve. Si corrige, las reglas se vuelven a pasar sobre lo corregido: la
  persona cambia hechos, no la conclusión. Lo que el mensaje no dice y puede cambiar el camino (`CRITICOS`) hay que
  confirmarlo antes de aceptar.

Las dos operaciones las llama el servidor con la identidad autenticada; el cliente sale de ella, como en `Repositorio`.
"""

from __future__ import annotations

import json
import uuid
from datetime import date

from pydantic import ValidationError
from sqlalchemy import select

from varios.db import modelos
from varios.db.repositorio import ESTADOS_CON_TAREAS, NoEncontrado, Repositorio
from varios.procesos.reglas import AprobacionInvalida, MensajeNoValido, TransicionInvalida, exigir_motivo
from varios.procesos.reintentos import ErrorClasificado

from .apertura import Poliza, Resultado, evaluar
from .extraccion import CAMPOS, NO_SE_GUARDA, Extraido, a_hechos

# Si el mensaje no lo dice, una persona lo confirma: con cualquiera de ellos a «sí» cambia lo que se hace. Propuesta de
# Q4, por validar con tramitadores.
CRITICOS = ("remitente", "danos_personales", "vulnerable_o_fallecimiento", "reclamacion_judicial_o_atestado",
            "movimiento_dinero", "otras_polizas")
MOTIVO_SALUD = "Daños personales: no se guardan datos de salud (D-024)"


class Expediente:
    def __init__(self, repo: Repositorio) -> None:
        self.repo = repo

    # --- lo que hay -------------------------------------------------------------------------
    def _una(self, tabla, solicitud_id: uuid.UUID):
        return self.repo.sesion.scalar(select(tabla).where(
            tabla.cliente_id == self.repo.cliente_id, tabla.solicitud_id == solicitud_id)
            .order_by(tabla.creado_en.desc()).limit(1))

    def extraccion(self, solicitud_id: uuid.UUID) -> modelos.Extraccion:
        todas = self.repo.extracciones(solicitud_id)
        if not todas:
            raise NoEncontrado("extracción")
        return todas[-1]

    def propuesta(self, solicitud_id: uuid.UUID) -> modelos.Propuesta | None:
        return self._una(modelos.Propuesta, solicitud_id)

    def revision(self, solicitud_id: uuid.UUID) -> modelos.Revision | None:
        return self._una(modelos.Revision, solicitud_id)

    def _recibido_el(self, x: modelos.Extraccion) -> date:
        return self.repo.documento(x.documento_id).recibido_el

    def _evaluar(self, valores: dict, recibido_el: date) -> Resultado:
        cartera = {p.numero: Poliza(numero=p.numero, ramo=p.ramo, aseguradora=p.aseguradora, efecto=p.efecto,
                                    vencimiento=p.vencimiento, recibo_pagado=p.recibo_pagado,
                                    plazo_comunicacion_dias=p.plazo_comunicacion_dias) for p in self.repo.polizas()}
        return evaluar(a_hechos(valores), recibido_el, cartera)

    # --- paso `reglas` ----------------------------------------------------------------------
    def proponer(self, solicitud_id: uuid.UUID) -> modelos.Propuesta:
        try:
            x = self.extraccion(solicitud_id)
        except NoEncontrado:
            raise ErrorClasificado("permanente", "No hay hechos extraídos sobre los que aplicar las reglas") from None
        r = self._evaluar(x.valores, self._recibido_el(x))
        p = modelos.Propuesta(cliente_id=self.repo.cliente_id, solicitud_id=solicitud_id, extraccion_id=x.id,
                              resultado=r.model_dump(mode="json"),
                              por_confirmar=[c for c in CRITICOS if x.valores[c] is None])
        self.repo.sesion.add(p)
        self.repo.sesion.flush()
        self.repo.registrar("propuesta", f"propuesta:{p.id}", None, r.accion, "Reglas fijas sobre los hechos extraídos",
                            solicitud=str(solicitud_id), excepciones=r.excepciones, por_confirmar=p.por_confirmar)
        if x.valores["danos_personales"]:
            self.repo.borrar_contenido(x.documento_id, MOTIVO_SALUD)
        return p

    # --- paso `revisar`, de una persona -------------------------------------------------------
    def revisar(self, solicitud_id: uuid.UUID, decision: str, motivo: str,
                correcciones: dict | None = None) -> modelos.Revision:
        repo, correcciones = self.repo, dict(correcciones or {})
        if not repo.quien.persona:
            raise AprobacionInvalida("Solo una persona revisa los hechos de un siniestro")
        if decision not in modelos.DECISIONES_REVISION:
            raise TransicionInvalida(f"Decisión desconocida: {decision}")
        exigir_motivo(motivo, "La revisión necesita motivo")
        sol = repo.solicitud(solicitud_id, bloquear=True)  # dos tramitadores a la vez: uno detrás de otro
        t = repo.tarea_del_paso(sol.id, "revisar")
        p = self.propuesta(sol.id)
        if sol.estado not in ESTADOS_CON_TAREAS or t.estado not in ("queued", "running") or p is None or \
                not repo.anteriores_hechos(t):
            raise TransicionInvalida("Este siniestro no está esperando una revisión")
        x = repo.extracciones(sol.id)[-1]
        valores, cambios = self._corregir(x.valores, correcciones)
        if decision == "corregida" and not cambios:
            raise TransicionInvalida("No hay ninguna corrección: si todo está bien, acéptala")
        if decision != "corregida" and correcciones:
            raise TransicionInvalida("Las correcciones van con la decisión «corregida»")
        faltan = [c for c in CRITICOS if valores[c] is None]
        if decision != "devuelta" and faltan:
            raise TransicionInvalida("El mensaje no lo dice: confírmalo antes de seguir: " + ", ".join(faltan))
        r = self._evaluar(valores, self._recibido_el(x))
        rev = modelos.Revision(cliente_id=repo.cliente_id, solicitud_id=sol.id, extraccion_id=x.id, version=sol.version,
                               decision=decision, valores=valores, correcciones=cambios,
                               resultado=r.model_dump(mode="json"), motivo=motivo,
                               revisado_por=uuid.UUID(repo.quien.usuario))
        repo.sesion.add(rev)
        repo.sesion.flush()
        # En la auditoría, qué campos se corrigieron; los valores están en la revisión.
        repo.registrar("revision", f"revision:{rev.id}", None, decision, motivo, solicitud=str(sol.id),
                       corregidos=sorted(cambios), propone=r.accion, excepciones=r.excepciones)
        if valores["danos_personales"]:
            repo.borrar_contenido(x.documento_id, MOTIVO_SALUD)
        if sol.estado != "EN_EJECUCION":  # se retoma tras devolverlo
            repo.mover_solicitud(sol.id, "EN_EJECUCION", "El tramitador lo retoma")
        if t.estado == "queued":
            repo.mover_tarea(t.id, "running", "El tramitador lo revisa")
        if decision == "devuelta":
            repo.mover_tarea(t.id, "blocked", motivo)
            repo.mover_solicitud(sol.id, "ESCALADO", f"El tramitador lo devuelve: {motivo}")
            return rev
        repo.mover_tarea(t.id, "succeeded", motivo)
        if r.accion != "preparar_parte":
            repo.omitir_tarea(repo.tarea_del_paso(sol.id, "abrir").id, f"No se abre parte: {r.accion}")
        if not r.anotar_libro_siniestros:
            repo.omitir_tarea(repo.tarea_del_paso(sol.id, "registrar").id, "No se anota en el libro de siniestros")
        repo.a_qa_si_acabo(sol.id)
        return rev

    @staticmethod
    def _corregir(extraidos: dict, correcciones: dict) -> tuple[dict, dict]:
        """Los valores que valen y, por campo cambiado, lo que dijo el modelo y lo que puso la persona."""
        ajenos = sorted(set(correcciones) - set(CAMPOS))
        if ajenos:
            raise MensajeNoValido(f"Hay {len(ajenos)} campos que no son del siniestro")
        try:
            valores = Extraido.model_validate_json(json.dumps(extraidos | correcciones)).model_dump(mode="json")
        except (ValidationError, TypeError, ValueError) as e:
            malos = sorted({str(x["loc"][0]) for x in e.errors() if x["loc"]}) if isinstance(e, ValidationError) else []
            raise MensajeNoValido("Valor no válido en: " + (", ".join(malos) or "las correcciones")) from None
        if valores["danos_personales"] is not False and valores["incoherencias"]:
            valores["incoherencias"] = [NO_SE_GUARDA]
        cambios = {c: {"extraido": extraidos[c], "corregido": valores[c]} for c in CAMPOS
                   if valores[c] != extraidos[c]}
        return valores, cambios

    # --- para la API ------------------------------------------------------------------------
    def ver(self, solicitud_id: uuid.UUID) -> dict:
        sol = self.repo.solicitud(solicitud_id)
        p, r = self.propuesta(sol.id), self.revision(sol.id)
        return {
            "encargo_id": str(sol.id),
            "propuesta": p and {"resultado": p.resultado, "por_confirmar": p.por_confirmar,
                                "creado_en": p.creado_en.isoformat()},
            "revision": r and {"decision": r.decision, "valores": r.valores, "correcciones": r.correcciones,
                               "resultado": r.resultado, "motivo": r.motivo, "revisado_por": str(r.revisado_por),
                               "creado_en": r.creado_en.isoformat()},
        }
