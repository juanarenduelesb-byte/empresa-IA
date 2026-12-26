"""Reglas fijas de la apertura de un siniestro (tarea C1, D-024).

La IA extrae los hechos del mensaje (`Hechos`); este módulo decide, con código fijo, qué excepciones
saltan y qué se hace después. Los plazos, las listas y los umbrales salen de
`knowledge/sectores/seguros/dominio.json`, no del código. Nada de esto decide cobertura, culpa,
fraude ni importes: como mucho prepara un borrador y lo pasa a una persona.
"""

from __future__ import annotations

import json
from calendar import monthrange
from datetime import date
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from varios.procesos.estados import RAIZ

DOMINIO = RAIZ / "knowledge" / "sectores" / "seguros" / "dominio.json"

Ramo = Literal["hogar", "comercio", "automovil", "responsabilidad_civil", "accidentes", "vida", "salud"]
Accion = Literal["preparar_parte", "pedir_documentacion", "trasladar_a_aseguradora", "pasar_a_persona"]


class Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Poliza(Estricto):
    """Una póliza de la cartera inventada de la correduría."""

    numero: str
    ramo: Ramo
    aseguradora: str
    efecto: date
    vencimiento: date
    recibo_pagado: bool = True
    plazo_comunicacion_dias: int | None = Field(None, description="Solo si la póliza fija un plazo mayor de 7 días")


class Hechos(Estricto):
    """Lo que un extractor perfecto sacaría del mensaje. Es la «verdad» contra la que se medirá la IA."""

    remitente: Literal["asegurado", "tomador", "beneficiario", "tercero"] = "asegurado"
    poliza_numero: str | None = None
    ramo: Ramo | None = None
    causa: str | None = None
    fecha_ocurrencia: date | None = None
    fecha_conocimiento: date | None = None
    hay_descripcion: bool = True
    hay_contacto: bool = True
    danos_personales: bool = False
    vehiculos: int | None = None
    colision_directa: bool | None = None
    declaracion_amistosa: bool | None = None
    queja: bool = False
    pide_persona: bool = False
    incoherencias: list[str] = []
    otras_polizas: bool = False
    movimiento_dinero: bool = False
    reclamacion_judicial_o_atestado: bool = False
    vulnerable_o_fallecimiento: bool = False


class Resultado(Estricto):
    excepciones: list[str]
    accion: Accion
    tambien: list[Literal["abrir_reclamacion", "pedir_declaracion_amistosa"]] = []
    anotar_libro_siniestros: bool
    detalle: dict[str, str] = {}
    requiere_aprobacion_humana: bool = True  # toda acción externa la aprueba una persona (CLAUDE.md)


class Caso(Estricto):
    id: str
    titulo: str
    canal: Literal["correo", "telefono", "whatsapp", "formulario", "presencial"]
    fecha_recepcion: date
    mensaje: str
    hechos: Hechos
    esperado: Resultado
    por_que: str


@lru_cache
def dominio() -> dict:
    return json.loads(DOMINIO.read_text(encoding="utf-8"))


def _plazo_general() -> int:
    return next(p["dias"] for p in dominio()["plazos"] if p["id"] == "PL-COMUNICACION")


def _carencia() -> int:
    return next(p["dias"] for p in dominio()["plazos"] if p["id"] == "PL-CARENCIA-CCS")


def vence_libro(recibido_el: date) -> date:
    """Hasta cuándo se puede anotar en el libro lo que el corredor conoció ese día (RD 287/2021, art. 14.2 c). De fecha
    a fecha; si ese mes no tiene el día, el último."""
    n = recibido_el.month - 1 + next(p["meses"] for p in dominio()["plazos"] if p["id"] == "PL-LIBRO-SINIESTROS")
    ano, mes = recibido_el.year + n // 12, n % 12 + 1
    return date(ano, mes, min(recibido_el.day, monthrange(ano, mes)[1]))


def _plazo_queja() -> str:
    m = next(p["meses"] for p in dominio()["plazos"] if p["id"] == "PL-RECLAMACION-SAC")
    return "un mes" if m == 1 else f"{m} meses"


def _meses(desde: date, hasta: date) -> int:
    return (hasta.year - desde.year) * 12 + hasta.month - desde.month - (hasta.day < desde.day)


def _incoherencias_fijas(h: Hechos, recepcion: date, pol: Poliza | None) -> list[str]:
    """Incoherencias que se comprueban con código, sin depender de que la IA las vea (EX-09).

    Solo se señalan; no se califican ni se acusa a nadie (catálogo de excepciones, EX-09).
    """
    out = []
    if h.fecha_ocurrencia and h.fecha_ocurrencia > recepcion:
        out.append("La fecha de ocurrencia es posterior a la de recepción")
    if h.fecha_conocimiento and h.fecha_conocimiento > recepcion:  # si no, tapaba el aviso de plazo (EX-01)
        out.append("La fecha de conocimiento es posterior a la de recepción")
    if h.fecha_ocurrencia and h.fecha_conocimiento and h.fecha_conocimiento < h.fecha_ocurrencia:
        out.append("La fecha de conocimiento es anterior a la de ocurrencia")
    if pol and h.ramo and h.ramo != pol.ramo:
        out.append(f"El mensaje habla de {h.ramo}, pero la póliza es de {pol.ramo}")
    return out


def evaluar(h: Hechos, recepcion: date, cartera: dict[str, Poliza]) -> Resultado:
    """Aplica las reglas del catálogo de excepciones (EX-01 a EX-15) a unos hechos."""
    r = dominio()["reglas"]
    ex: dict[str, str] = {}
    pol = cartera.get(h.poliza_numero) if h.poliza_numero else None
    # La cartera manda: el ramo de la póliza es un dato del sistema; el del mensaje lo extrae la IA.
    ramo = pol.ramo if pol else h.ramo

    faltan = [n for n, v in (("póliza", h.poliza_numero), ("fecha de ocurrencia", h.fecha_ocurrencia),
                             ("descripción", h.hay_descripcion), ("contacto", h.hay_contacto)) if not v]
    if faltan:
        ex["EX-13"] = "Falta: " + ", ".join(faltan)

    if h.poliza_numero:
        if pol is None:
            ex["EX-02"] = "La póliza no está en la cartera"
        elif h.fecha_ocurrencia and not pol.efecto <= h.fecha_ocurrencia <= pol.vencimiento:
            ex["EX-02"] = "El siniestro cae fuera de la vigencia"
        elif not pol.recibo_pagado:
            ex["EX-02"] = "Recibo pendiente"

    plazo = max(_plazo_general(), (pol.plazo_comunicacion_dias or 0) if pol else 0)
    if h.remitente == "tercero":
        pass  # Q14: el plazo es del tomador, el asegurado o el beneficiario (LCS art. 16), se sepa o no la fecha
    elif h.fecha_conocimiento:
        dias = (recepcion - h.fecha_conocimiento).days
        if dias > plazo:
            ex["EX-01"] = f"{dias} días desde que lo conoció; plazo {plazo}"
    elif h.fecha_ocurrencia and (recepcion - h.fecha_ocurrencia).days > plazo:
        # Q9: nadie lo sabe antes de que ocurra. Si ocurrió dentro del plazo, no puede llegar tarde y no hace falta
        # preguntar; si ocurrió antes, sin esa fecha no se sabe.
        ex["EX-01"] = (f"No consta cuándo lo conoció y ocurrió hace {(recepcion - h.fecha_ocurrencia).days} días; "
                       f"plazo {plazo}: hay que preguntarlo")

    if h.causa in r["causas_extraordinarias"]["lista"]:
        nota = "Posible vía CCS"
        carencia = _carencia()
        # RD 300/2004 art. 8: 7 días naturales desde la emisión o desde el efecto, si es posterior (8.1); no rige en los
        # seguros de personas (8.3). La cartera solo trae el efecto: si la emisión fue posterior, lo mira la persona.
        de_personas = ramo in r["ramos_de_personas"]["lista"]
        if (pol and not de_personas and h.fecha_ocurrencia and h.causa in r["causas_naturales_con_carencia"]["lista"]
                and (h.fecha_ocurrencia - pol.efecto).days < carencia):
            # El texto dice el plazo del dominio, no uno escrito aquí (repaso del 29/11).
            nota += (f"; dentro de la carencia de {carencia} días desde el efecto"
                     " (si la póliza se emitió después, cuenta la emisión)")
        ex["EX-03"] = nota

    if h.danos_personales:
        ex["EX-04"] = "No guardar datos de salud"

    if ramo == "automovil" and (h.vehiculos or 0) >= 2 and not h.danos_personales:
        ex["EX-05"] = "Posible convenio" if h.vehiculos == 2 and h.colision_directa else "Posible SDM"

    if h.remitente == "tercero":
        ex["EX-06"] = "Reclama un tercero"
    if h.queja:
        ex["EX-07"] = f"Hay una queja: {_plazo_queja()} para resolver"
    if h.pide_persona:
        ex["EX-08"] = "Pide hablar con una persona"
    incoherencias = list(h.incoherencias) + _incoherencias_fijas(h, recepcion, pol)
    if incoherencias:
        ex["EX-09"] = "; ".join(incoherencias)

    if h.fecha_ocurrencia:
        personas = ramo in r["ramos_de_personas"]["lista"]
        umbral = r["aviso_prescripcion_meses"]["personas" if personas else "danos"]
        if _meses(h.fecha_ocurrencia, recepcion) >= umbral:
            ex["EX-10"] = f"Más de {umbral} meses desde el siniestro"

    if h.otras_polizas:
        ex["EX-11"] = "Varias pólizas para el mismo daño"
    if h.movimiento_dinero:
        ex["EX-12"] = "Hay dinero por medio"
    if h.reclamacion_judicial_o_atestado:
        ex["EX-14"] = "Anotar la reclamación en el libro de siniestros"
    if h.vulnerable_o_fallecimiento:
        ex["EX-15"] = "Atender con prioridad"

    ids = sorted(ex)
    if "EX-08" in ex or set(ids) & set(r["bloquean"]["lista"]):
        accion = "pasar_a_persona"
    elif "EX-13" in ex:
        accion = "pedir_documentacion"
    elif "EX-06" in ex:
        accion = "trasladar_a_aseguradora"
    else:
        accion = "preparar_parte"

    tambien = []
    if "EX-07" in ex:
        tambien.append("abrir_reclamacion")
    if "EX-05" in ex and ex["EX-05"] == "Posible convenio" and h.declaracion_amistosa is None:  # «si existe»
        tambien.append("pedir_declaracion_amistosa")

    return Resultado(excepciones=ids, accion=accion, tambien=tambien,
                     anotar_libro_siniestros=pol is not None and h.remitente != "tercero", detalle=ex)
