"""El expediente de un siniestro en la base: propuesta de las reglas y revisión del tramitador (Q4, punto 6 de docs/39).

- `proponer`: las reglas fijas (`apertura.evaluar`) sobre los hechos extraídos y la cartera del cliente. Con daños
  personales, el texto del mensaje se borra aquí (D-024): queda «hay daños personales», y el detalle lo lleva una
  persona desde el canal original.
- `revisar`: una persona acepta, corrige o devuelve. Si corrige, las reglas se vuelven a pasar sobre lo corregido: la
  persona cambia hechos, no la conclusión. Lo que el mensaje no dice y puede cambiar el camino (`CRITICOS`) hay que
  confirmarlo antes de aceptar.

- `anotar_en_libro`: el libro-registro de siniestros (RD 287/2021, arts. 14 y 15 c). La norma pide anotarlos «tan
  pronto sean conocidos» por el corredor: se anota al revisar, sin esperar a que se apruebe ni se abra el parte.
- `parte`: lo que se manda a la aseguradora, calculado siempre igual a partir de la revisión. Es lo que ve quien
  aprueba.

Las operaciones las llama el servidor con la identidad autenticada; el cliente sale de ella, como en `Repositorio`.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict
from datetime import UTC, date, datetime

from pydantic import ValidationError
from sqlalchemy import func, select, text

from varios.db import modelos
from varios.db.puerta import huella_parametros
from varios.db.repositorio import ESTADOS_CERRADOS, ESTADOS_CON_TAREAS, NoEncontrado, Repositorio
from varios.procesos.reglas import (
    AprobacionInvalida,
    MensajeNoValido,
    TransicionInvalida,
    comprobar_aprobador,
    exigir_motivo,
    exigir_motivo_decision,
)
from varios.procesos.reintentos import ErrorClasificado

from .apertura import Poliza, Resultado, evaluar
from .cartas import CON_CARTA, Carta, legible, redactar
from .extraccion import CAMPOS, HAY_INCOHERENCIAS, Extraido, a_hechos

# Si el mensaje no lo dice, una persona lo confirma: según lo que sea, cambia lo que se hace. Propuesta de Q4, por
# validar con tramitadores. La causa, porque una extraordinaria va por el Consorcio y no como un parte corriente.
CRITICOS = ("remitente", "danos_personales", "vulnerable_o_fallecimiento", "reclamacion_judicial_o_atestado",
            "movimiento_dinero", "otras_polizas", "pide_persona", "queja", "causa")


def sin_confirmar(valores: dict, r: Resultado) -> list[str]:
    """Lo que falta por confirmar. Cuándo lo supo el asegurado solo cuenta si de eso depende el aviso de plazo (Q9)."""
    faltan = [c for c in CRITICOS if valores[c] is None]
    if "EX-01" in r.excepciones and valores["fecha_conocimiento"] is None:
        faltan.append("fecha_conocimiento")
    return faltan


def _reclama(v: dict) -> bool:
    return bool(v["queja"] or v["reclamacion_judicial_o_atestado"])


MOTIVO_NO_GUARDADO = "Hay daños personales: el motivo que escribió la persona no se guarda (D-024)"
A_MANO = "persona/a mano"  # en `extraccion.modelo`: no lo leyó ningún modelo
MOTIVO_SIN_CONSTAR = "No consta si hay daños personales: el motivo que escribió la persona no se guarda (D-024)"
MOTIVO_A_MANO = "El modelo no consiguió leerlo: lo lee una persona"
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
                              por_confirmar=sin_confirmar(x.valores, r))
        self.repo.sesion.add(p)
        self.repo.sesion.flush()
        self.repo.registrar("propuesta", f"propuesta:{p.id}", None, r.accion, "Reglas fijas sobre los hechos extraídos",
                            solicitud=str(solicitud_id), excepciones=r.excepciones, por_confirmar=p.por_confirmar)
        if x.valores["danos_personales"]:
            self.repo.borrar_contenido(x.documento_id, MOTIVO_SALUD)
        return p

    # --- lo que el modelo no pudo leer ----------------------------------------------------------
    def leer_a_mano(self, solicitud_id: uuid.UUID, motivo: str) -> modelos.Extraccion:
        """Repaso del 24/12: si el modelo no conseguía leer un mensaje, solo se podía cancelar y no llegaba al libro.
        Una persona se hace cargo: se guarda una lectura con **todo** en blanco, a su nombre, y las reglas y la revisión
        siguen como siempre. Lo que cambia el camino hay que confirmarlo, así que nada se da por supuesto.

        El motivo se pide y no se guarda: quien lo escribe acaba de leer un mensaje del que aún no consta si hay
        heridos, y la auditoría no se puede borrar (D-024). Quién y cuándo sí quedan."""
        repo = self.repo
        if not repo.quien.persona:
            raise AprobacionInvalida("Solo una persona se hace cargo de leer el mensaje")
        exigir_motivo(motivo, "Leerlo a mano necesita motivo")
        sol = repo.solicitud(solicitud_id, bloquear=True)
        t, docs = repo.tarea_del_paso(sol.id, "extraer"), repo.mensajes(sol.id)
        if sol.estado not in ("ESCALADO", *ESTADOS_CON_TAREAS) or t.estado != "blocked" or repo.extracciones(sol.id) \
                or len(docs) != 1 or docs[0].estado != "aceptado":
            raise TransicionInvalida("Este mensaje no está parado porque el modelo no lo pudiera leer")
        if sol.estado == "ESCALADO":
            repo.mover_solicitud(sol.id, "PLANIFICADO", MOTIVO_A_MANO)
        repo.mover_tarea(t.id, "running", MOTIVO_A_MANO)
        x = repo.guardar_extraccion(docs[0], t.id, dict.fromkeys(CAMPOS), list(CAMPOS), [], A_MANO)
        repo.mover_tarea(t.id, "succeeded", "Lo lee una persona")
        return x

    # --- paso `revisar`, de una persona -------------------------------------------------------
    def se_puede_rehacer(self, sol: modelos.Solicitud) -> bool:
        """Q9: el encargo se rehízo (RETRABAJO o REABIERTO) después de revisarlo, o alguien dio la revisión por hecha
        sin hacerla, y no se ha llamado a la aseguradora. Con el parte abierto, o sin saber si se abrió, no se vuelve a
        revisar: podría abrirse otro."""
        if sol.estado not in ESTADOS_CON_TAREAS or self.propuesta(sol.id) is None or \
                self.repo.tarea_del_paso(sol.id, "revisar").estado != "succeeded":
            return False
        r = self.revision(sol.id)
        vale = r is not None and r.decision != "devuelta" and r.version == sol.version
        return not vale and not self.repo.apertura_intentada(sol.id)

    def revisar(self, solicitud_id: uuid.UUID, decision: str, motivo: str,
                correcciones: dict | None = None) -> modelos.Revision:
        """Si se vuelve a revisar tras rehacerlo, se parte de lo que quedó en la revisión anterior."""
        repo, correcciones = self.repo, dict(correcciones or {})
        if not repo.quien.persona:
            raise AprobacionInvalida("Solo una persona revisa los hechos de un siniestro")
        if decision not in modelos.DECISIONES_REVISION:
            raise TransicionInvalida(f"Decisión desconocida: {decision}")
        exigir_motivo(motivo, "La revisión necesita motivo")
        sol = repo.solicitud(solicitud_id, bloquear=True)  # dos tramitadores a la vez: uno detrás de otro
        t = repo.tarea_del_paso(sol.id, "revisar")
        p, previa = self.propuesta(sol.id), self.revision(sol.id)
        if self.se_puede_rehacer(sol):
            repo.rehacer_desde(t.id, "Se vuelve a revisar: el encargo se rehízo")
        if sol.estado not in ESTADOS_CON_TAREAS or t.estado not in ("queued", "running") or p is None or \
                not repo.anteriores_hechos(t):
            raise TransicionInvalida("Este siniestro no está esperando una revisión")
        x = repo.extracciones(sol.id)[-1]
        base = previa.valores if previa is not None else x.valores
        valores, cambios = self._corregir(x.valores, base, correcciones)
        if decision == "corregida" and valores == base:
            raise TransicionInvalida("No hay ninguna corrección: si todo está bien, acéptala")
        if decision != "corregida" and correcciones:
            raise TransicionInvalida("Las correcciones van con la decisión «corregida»")
        if valores["danos_personales"] and valores["poliza_numero"] is not None and \
                valores["poliza_numero"] not in {p.numero for p in repo.polizas()}:
            # Como al extraer (Q8): con heridos, el único texto que se guarda es un número de la cartera.
            raise MensajeNoValido("Con heridos, la póliza tiene que ser de la cartera o quedarse vacía")
        r = self._evaluar(valores, self._recibido_el(x))
        faltan = sin_confirmar(valores, r)
        if decision != "devuelta" and faltan:
            raise TransicionInvalida("El mensaje no lo dice: confírmalo antes de seguir: " + ", ".join(faltan))
        if valores["danos_personales"]:
            motivo = MOTIVO_NO_GUARDADO  # Q8: iría a la revisión y a la auditoría, que no se borran
        elif valores["danos_personales"] is None:  # solo al devolverlo: para lo demás hay que confirmarlo antes
            motivo = MOTIVO_SIN_CONSTAR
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
        if r.anotar_libro_siniestros:
            self.anotar_en_libro(rev, self._recibido_el(x))
        self._anotar_rectificacion(sol.id)
        if r.accion != "preparar_parte":
            repo.omitir_tarea(repo.tarea_del_paso(sol.id, "abrir").id, f"No se abre parte: {r.accion}")
        if not r.anotar_libro_siniestros:
            repo.omitir_tarea(repo.tarea_del_paso(sol.id, "registrar").id, "No se anota en el libro de siniestros")
        repo.a_qa_si_acabo(sol.id)
        return rev

    @staticmethod
    def _corregir(extraidos: dict, base: dict, correcciones: dict) -> tuple[dict, dict]:
        """Los valores que valen y, por campo cambiado, lo que dijo el modelo y lo que puso la persona. `base` es de lo
        que se parte: lo extraído o, si ya se revisó, lo que quedó entonces."""
        ajenos = sorted(set(correcciones) - set(CAMPOS))
        if ajenos:
            raise MensajeNoValido(f"Hay {len(ajenos)} campos que no son del siniestro")
        try:
            valores = Extraido.model_validate_json(json.dumps(base | correcciones)).model_dump(mode="json")
        except (ValidationError, TypeError, ValueError) as e:
            malos = sorted({str(x["loc"][0]) for x in e.errors() if x["loc"]}) if isinstance(e, ValidationError) else []
            raise MensajeNoValido("Valor no válido en: " + (", ".join(malos) or "las correcciones")) from None
        if valores["incoherencias"]:
            valores["incoherencias"] = [HAY_INCOHERENCIAS]
        cambios = {c: {"extraido": extraidos[c], "corregido": valores[c]} for c in CAMPOS
                   if valores[c] != extraidos[c]}
        return valores, cambios

    # --- paso `abrir` -----------------------------------------------------------------------
    def parte(self, solicitud_id: uuid.UUID) -> dict:
        """Los parámetros exactos de la apertura, a partir de lo que dio por bueno el tramitador. La descripción la
        compone el código con el ramo y la causa: el texto del mensaje no sale de aquí."""
        r, sol = self.revision(solicitud_id), self.repo.solicitud(solicitud_id)
        if r is None or r.decision == "devuelta" or r.version != sol.version:
            raise ErrorClasificado("politica", "No hay una revisión del tramitador que valga para esta versión")
        if r.resultado["accion"] != "preparar_parte":
            raise ErrorClasificado("politica", f"La acción revisada es {r.resultado['accion']}: no se abre parte")
        v = r.valores
        return {"poliza_numero": v["poliza_numero"], "fecha_siniestro": v["fecha_ocurrencia"],
                "descripcion": f"Siniestro de {legible(v['ramo'] or 'ramo sin indicar')}. "
                               f"Causa declarada: {legible(v['causa'] or 'sin indicar')}."}

    # --- cartas (Q11): se redactan y se aprueban, no se envían --------------------------------
    def carta(self, solicitud_id: uuid.UUID) -> tuple[modelos.Revision, Carta] | None:
        """El borrador que toca según la última revisión, calculado siempre igual. None si no lleva carta, si la
        revisión ya no vale para esta versión o si el siniestro se cerró sin tramitar."""
        r, sol = self.revision(solicitud_id), self.repo.solicitud(solicitud_id)
        if r is None or r.decision == "devuelta" or r.version != sol.version or \
                sol.estado in ESTADOS_CERRADOS:
            return None
        if r.resultado["accion"] not in CON_CARTA:  # con heridos la acción es siempre `pasar_a_persona`
            return None
        x = next(e for e in self.repo.extracciones(solicitud_id) if e.id == r.extraccion_id)
        doc = self.repo.documento(x.documento_id)
        poliza = next((p for p in self.repo.polizas() if p.numero == r.valores["poliza_numero"]), None)
        c = redactar(r.resultado["accion"], r.valores, aseguradora=poliza.aseguradora if poliza else None,
                     correduria=self.repo.sesion.get(modelos.Cliente, self.repo.cliente_id).nombre, canal=doc.canal,
                     recibido_el=doc.recibido_el)
        return None if c is None else (r, c)

    def carta_decidida(self, revision_id: uuid.UUID) -> modelos.Carta | None:
        return self.repo.sesion.scalar(select(modelos.Carta).where(
            modelos.Carta.cliente_id == self.repo.cliente_id, modelos.Carta.revision_id == revision_id))

    def decidir_carta(self, solicitud_id: uuid.UUID, huella: str, aprobada: bool, motivo: str) -> modelos.Carta:
        """Una persona con rol de aprobación, que no sea quien revisó los datos, da por bueno **ese** texto o lo
        rechaza. Aprobarla no manda nada ni mueve el encargo: queda el texto, quién y por qué."""
        repo = self.repo
        sol = repo.solicitud(solicitud_id, bloquear=True)  # dos decisiones a la vez: una detrás de otra
        hay = self.carta(sol.id)
        if hay is None:
            raise TransicionInvalida("Este siniestro no tiene ninguna carta por aprobar")
        r, c = hay
        comprobar_aprobador(repo.quien, (str(sol.autor_id), str(r.revisado_por)),
                            "Quien revisó los datos no aprueba la carta")
        exigir_motivo_decision(motivo)
        if self.carta_decidida(r.id) is not None:
            raise TransicionInvalida("Esta carta ya está decidida: si los datos cambian, se revisa otra vez")
        if huella != c.huella:
            raise AprobacionInvalida("La carta ha cambiado desde que la abriste: vuelve a leerla")
        fila = modelos.Carta(cliente_id=repo.cliente_id, solicitud_id=sol.id, revision_id=r.id, texto=asdict(c),
                             huella=c.huella, decision="aprobada" if aprobada else "rechazada", motivo=motivo,
                             decidida_por=uuid.UUID(repo.quien.usuario))
        repo.sesion.add(fila)
        repo.sesion.flush()
        repo.registrar("carta_decidida", f"carta:{fila.id}", None, fila.decision, motivo, solicitud=str(sol.id),
                       tipo=c.tipo, plantilla=c.plantilla, huella=c.huella, enviada=False)
        return fila

    def cartas_por_aprobar(self) -> list[dict]:
        """Los siniestros con un borrador sin decidir. Va aparte de `esperan_a_persona`: no frena el encargo."""
        R, C = modelos.Revision, modelos.Carta
        q = select(R.solicitud_id).where(R.cliente_id == self.repo.cliente_id, R.id.not_in(
            select(C.revision_id).where(C.cliente_id == self.repo.cliente_id))).distinct()
        salida = []
        for sid in self.repo.sesion.scalars(q).all():
            hay = self.carta(sid)
            if hay is not None and self.carta_decidida(hay[0].id) is None:
                salida.append({"tipo": "carta", "encargo_id": sid, "tarea_id": None,
                               "motivo": f"Carta por aprobar: {hay[1].asunto}"})
        return salida

    def _ver_carta(self, solicitud_id: uuid.UUID) -> dict | None:
        hay = self.carta(solicitud_id)
        if hay is None:
            return None
        r, c = hay
        d = self.carta_decidida(r.id)  # lo decidido se enseña como se aprobó, aunque la plantilla cambie después
        return {**(d.texto if d else asdict(c)), "huella": d.huella if d else c.huella, "enviada": False,
                "decision": d and {"decision": d.decision, "motivo": d.motivo, "por": str(d.decidida_por),
                                   "creado_en": d.creado_en.isoformat()}}

    # --- libro de siniestros (RD 287/2021, arts. 14 y 15 c) ------------------------------------
    def anotar_en_libro(self, rev: modelos.Revision, declarado_el: date) -> modelos.LibroSiniestro:
        """Una anotación por siniestro, con número correlativo dentro de la serie (el año de la declaración). El cerrojo
        pone en fila las anotaciones a la vez: ni se repite un número ni queda un hueco."""
        previa = self.anotacion(rev.solicitud_id)
        if previa is not None:
            return previa
        repo, v = self.repo, rev.valores
        poliza = next(p for p in repo.polizas() if p.numero == v["poliza_numero"])
        serie = str(declarado_el.year)
        repo.sesion.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"),
                            {"k": f"libro:{repo.cliente_id}:{serie}"})
        ultimo = repo.sesion.scalar(select(func.max(modelos.LibroSiniestro.numero)).where(
            modelos.LibroSiniestro.cliente_id == repo.cliente_id, modelos.LibroSiniestro.serie == serie))
        a = modelos.LibroSiniestro(
            cliente_id=repo.cliente_id, solicitud_id=rev.solicitud_id, revision_id=rev.id, serie=serie,
            numero=(ultimo or 0) + 1, poliza_id=poliza.id, poliza_numero=poliza.numero,
            fecha_ocurrencia=v["fecha_ocurrencia"], fecha_conocimiento=v["fecha_conocimiento"],
            fecha_declaracion=declarado_el, anotado_por=repo.quien.usuario,
            reclamacion="por_clasificar" if _reclama(v) else "ninguna")
        repo.sesion.add(a)
        repo.sesion.flush()
        repo.registrar("libro_anotado", f"libro:{a.id}", None, f"{serie}/{a.numero}",
                       "Anotado en el libro de siniestros (RD 287/2021, art. 15 c)", solicitud=str(rev.solicitud_id))
        return a

    def rectificacion(self, a: modelos.LibroSiniestro) -> dict:
        """Q9: lo que una revisión posterior cambió de lo anotado. La fila del libro no se toca: queda lo que se anotó
        y, al lado, lo que vale ahora. Sale de la revisión, que no se puede cambiar ni borrar."""
        R = modelos.Revision
        rev = self.repo.sesion.scalar(select(R).where(
            R.cliente_id == self.repo.cliente_id, R.solicitud_id == a.solicitud_id, R.decision != "devuelta")
            .order_by(R.creado_en.desc()).limit(1))
        if rev is None or rev.id == a.revision_id:
            return {}
        antes = {c: getattr(a, c) for c in ("poliza_numero", "fecha_ocurrencia", "fecha_conocimiento")}
        antes = {c: v.isoformat() if isinstance(v, date) else v for c, v in antes.items()}
        cambios = {c: [v, rev.valores[c]] for c, v in antes.items() if v != rev.valores[c]}
        if a.reclamacion == "ninguna" and _reclama(rev.valores):
            cambios["reclamacion"] = ["ninguna", "por_clasificar"]  # se clasifica con `actualizar_libro`
        if not rev.resultado["anotar_libro_siniestros"]:
            cambios["corresponde"] = [True, False]
        return cambios

    def _anotar_rectificacion(self, solicitud_id: uuid.UUID) -> None:
        a = self.anotacion(solicitud_id)
        cambios = self.rectificacion(a) if a is not None else {}
        if cambios:
            self.repo.registrar("libro_rectificado", f"libro:{a.id}", None, f"{a.serie}/{a.numero}",
                                "Otra revisión cambia lo anotado: en el libro queda lo de antes y lo de ahora",
                                solicitud=str(solicitud_id), cambios=cambios)

    def anotacion(self, solicitud_id: uuid.UUID) -> modelos.LibroSiniestro | None:
        return self._una(modelos.LibroSiniestro, solicitud_id)

    def libro(self) -> list[modelos.LibroSiniestro]:
        L = modelos.LibroSiniestro
        return list(self.repo.sesion.scalars(select(L).where(L.cliente_id == self.repo.cliente_id)
                                             .order_by(L.serie, L.numero)))

    def completar_libro(self, solicitud_id: uuid.UUID) -> modelos.LibroSiniestro:
        """Paso `registrar`: el siniestro está en el libro y, si se abrió el parte, con el número que dio la aseguradora
        simulada. Repetirlo no cambia nada."""
        a = self.anotacion(solicitud_id)
        if a is None:
            raise ErrorClasificado("permanente", "El siniestro no está anotado en el libro")
        abrir = self.repo.tarea_del_paso(solicitud_id, "abrir")
        if abrir.omitida or a.numero_parte is not None:
            return a
        U = modelos.UsoHerramienta
        uso = self.repo.sesion.scalar(select(U).where(
            U.cliente_id == self.repo.cliente_id, U.tarea_id == abrir.id, U.resultado == "ok",
            U.aprobacion_id.is_not(None)).order_by(U.creado_en).limit(1))
        if uso is None or not (uso.salida or {}).get("numero_parte"):
            raise ErrorClasificado("permanente", "No consta el número del parte abierto")
        a.numero_parte = uso.salida["numero_parte"]
        self.repo.sesion.flush()
        self.repo.registrar("libro_parte", f"libro:{a.id}", None, a.numero_parte, "Número de parte (simulado)",
                            solicitud=str(solicitud_id))
        return a

    def actualizar_libro(self, anotacion_id: uuid.UUID, motivo: str, fecha_liquidacion: date | None = None,
                         reclamacion: str | None = None) -> modelos.LibroSiniestro:
        """La liquidación y la reclamación llegan después. Solo una persona, con motivo, y queda lo de antes."""
        if not self.repo.quien.persona:
            raise AprobacionInvalida("Solo una persona cambia el libro de siniestros")
        exigir_motivo(motivo, "Un cambio en el libro necesita motivo")
        L = modelos.LibroSiniestro
        a = self.repo.sesion.scalar(select(L).where(L.id == anotacion_id, L.cliente_id == self.repo.cliente_id)
                                    .with_for_update())
        if a is None:
            raise NoEncontrado(str(anotacion_id))
        if reclamacion is not None and reclamacion not in modelos.RECLAMACIONES:
            raise MensajeNoValido("Tipo de reclamación desconocido")
        if fecha_liquidacion is not None and not a.fecha_declaracion <= fecha_liquidacion <= datetime.now(UTC).date():
            raise MensajeNoValido("La liquidación va entre la declaración y hoy")
        nuevos = {k: v for k, v in (("fecha_liquidacion", fecha_liquidacion), ("reclamacion", reclamacion))
                  if v is not None and v != getattr(a, k)}
        if not nuevos:
            raise TransicionInvalida("No hay ningún cambio que anotar")
        cambios = {k: [str(getattr(a, k)) if getattr(a, k) else None, str(v)] for k, v in nuevos.items()}
        for k, v in nuevos.items():
            setattr(a, k, v)
        self.repo.sesion.flush()
        self.repo.registrar("libro_cambio", f"libro:{a.id}", None, f"{a.serie}/{a.numero}", motivo,
                            solicitud=str(a.solicitud_id), cambios=cambios)
        return a

    # --- para la API ------------------------------------------------------------------------
    def ver(self, solicitud_id: uuid.UUID) -> dict:
        sol = self.repo.solicitud(solicitud_id)
        p, r, a = self.propuesta(sol.id), self.revision(sol.id), self.anotacion(sol.id)
        try:
            parte = self.parte(sol.id)
            parte = {"parametros": parte, "huella": huella_parametros(parte)}
        except ErrorClasificado:
            parte = None
        return {
            "encargo_id": str(sol.id),
            "propuesta": p and {"resultado": p.resultado, "por_confirmar": p.por_confirmar,
                                "creado_en": p.creado_en.isoformat()},
            "revision": r and {"decision": r.decision, "valores": r.valores, "correcciones": r.correcciones,
                               "resultado": r.resultado, "motivo": r.motivo, "revisado_por": str(r.revisado_por),
                               "creado_en": r.creado_en.isoformat()},
            # Lo que se va a mandar, y su huella: la misma que lleva la aprobación si es de esto.
            "parte": parte,
            "carta": self._ver_carta(sol.id),
            "libro": a and ver_anotacion(a, self.rectificacion(a)),
            "se_puede_revisar_otra_vez": self.se_puede_rehacer(sol),
        }


def ver_anotacion(a: modelos.LibroSiniestro, rectificacion: dict) -> dict:
    fechas = ("fecha_ocurrencia", "fecha_conocimiento", "fecha_declaracion", "fecha_liquidacion")
    return {"id": str(a.id), "encargo_id": str(a.solicitud_id), "serie": a.serie, "numero": a.numero,
            "poliza_numero": a.poliza_numero, "reclamacion": a.reclamacion, "numero_parte": a.numero_parte,
            "anotado_en": a.creado_en.isoformat(), "rectificacion": rectificacion,
            **{f: getattr(a, f).isoformat() if getattr(a, f) else None for f in fechas}}
