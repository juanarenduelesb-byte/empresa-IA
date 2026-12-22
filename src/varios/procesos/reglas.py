"""Reglas del encargo y de sus tareas, una sola vez (P1, D-056 propuesta).

Las usan el motor de referencia en memoria (`procesos/motor.py`) y el repositorio de la base de datos
(`db/repositorio.py`). Antes cada uno tenía su copia y cada arreglo de repaso había que hacerlo dos veces (28 y
29/11). Son funciones puras: reciben la identidad y los datos y lanzan una excepción si la regla no se cumple. Las
transiciones permitidas no están aquí: salen de `processes/definitions/` (`estados.py`).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .estados import MaquinaEstados

RIESGOS = ("bajo", "medio", "alto", "critico")
# Rehacer o reabrir sube la versión: una aprobación vieja nunca vale para lo que se rehaga (Guía v1.4 §4).
ESTADOS_NUEVA_VERSION = frozenset({"RETRABAJO", "REABIERTO"})
ROL_APROBADOR = "aprobador"


# Q0: a qué estado lleva cada decisión del CEO desde EN_CLASIFICACION (encargo.json, «Decisión del CEO con razones»;
# docs/14, «Siguiente paso»). DERIVAR también espera a una persona: ella pasa el contexto al profesional.
DESTINO_DECISION = {"CONTINUAR": "PLANIFICADO", "PREGUNTAR": "PENDIENTE_INFO", "ESCALAR": "ESCALADO",
                    "RECHAZAR": "RECHAZADO", "DERIVAR": "ESCALADO"}


class TransicionInvalida(Exception):
    pass


class AprobacionInvalida(Exception):
    pass


class MensajeNoValido(Exception):
    """Un mensaje que no se guarda: vacío, demasiado largo, que no es texto o de un canal desconocido (Q1)."""


class ClaveReutilizada(Exception):
    """La clave de idempotencia ya se usó para otro cambio del mismo encargo (borrador IETF del Idempotency-Key, §2.7:
    reusar la clave con otra petición es un error, `IETF-IDEMPOTENCY-KEY`; la API responde 422)."""


@dataclass(frozen=True)
class Identidad:
    usuario: str
    tenant: str
    roles: frozenset[str] = frozenset()
    persona: bool = True  # False para agentes y procesos


def exigir_riesgo(riesgo: str) -> None:
    if riesgo not in RIESGOS:
        raise ValueError(f"Riesgo desconocido: {riesgo}")


def mayor_riesgo(a: str, b: str) -> str:
    """Q0: la decisión del CEO puede subir el riesgo que puso quien dio de alta el encargo, nunca bajarlo."""
    exigir_riesgo(a)
    exigir_riesgo(b)
    return max(a, b, key=RIESGOS.index)


def exigir_motivo(motivo: str, mensaje: str = "Toda transición necesita motivo") -> None:
    if not motivo.strip():
        raise TransicionInvalida(mensaje)


def exigir_permitida(maquina: MaquinaEstados, de: str, a: str, objeto: str = "") -> None:
    if not maquina.permitida(de, a):
        raise TransicionInvalida(f"{objeto}{de} → {a} no está permitida")


def comprobar_cuarentena(de: str, a: str, avisos: Iterable[str], quien: Identidad) -> None:
    """Q1: un documento sale una sola vez de la cuarentena, y si un detector fijo vio algo (instrucciones escondidas),
    solo lo saca una persona (Guía v1.4 §5.1)."""
    if de != "cuarentena" or a not in ("aceptado", "rechazado"):
        raise TransicionInvalida(f"Documento: {de} → {a} no está permitida")
    if list(avisos) and not quien.persona:
        raise AprobacionInvalida("El mensaje lleva avisos: solo una persona lo saca de la cuarentena")


def es_aprobador(quien: Identidad) -> bool:
    return quien.persona and ROL_APROBADOR in quien.roles


def comprobar_salida(de: str, quien: Identidad) -> None:
    """Quién puede sacar un encargo de un estado que espera a una persona."""
    if de == "CERRADO" and not es_aprobador(quien):
        # Guía v1.4 §4: CERRADO → REABIERTO «solo con motivo, autorización y nueva versión» (repaso del 28/11).
        raise AprobacionInvalida("Reabrir un encargo cerrado necesita una persona con rol de aprobación")
    if de == "BLOQUEADO" and not quien.persona:
        # encargo.json: «Resolver causa y registrar quién autoriza reanudar» (Q8): lo autoriza una persona.
        raise AprobacionInvalida("Un encargo bloqueado solo lo reanuda una persona")
    if de == "ESCALADO" and not quien.persona:
        # encargo.json: de ESCALADO sale «una persona identificada» que decide cómo seguir (repaso del 28/11).
        raise AprobacionInvalida("De ESCALADO solo sale una persona que decide cómo seguir")


def comprobar_aprobador(quien: Identidad, excluidos: Iterable[str | None],
                        propio: str = "Nadie aprueba lo que ha pedido él mismo") -> None:
    """P10: una persona, con rol de aprobación, que no sea ninguno de `excluidos` (el autor del encargo, quien pidió la
    aprobación o quien puso la tarea a esperar)."""
    if not quien.persona:
        raise AprobacionInvalida("Solo una persona puede aprobar")
    if quien.usuario in {e for e in excluidos if e}:
        raise AprobacionInvalida(propio)
    if ROL_APROBADOR not in quien.roles:
        raise AprobacionInvalida("Falta el rol de aprobación")


def comprobar_salida_tarea(de: str, quien: Identidad) -> None:
    """P2: una tarea bloqueada (por un error que no se reintenta, por agotar los intentos o porque alguien la paró)
    solo la vuelve a poner en marcha una persona: el límite de intentos «acaba en una persona» (ciclo-encargo.json)."""
    if de == "blocked" and not quien.persona:
        raise AprobacionInvalida("Una tarea bloqueada solo la desbloquea una persona")


def comprobar_parada(quien: Identidad, accion: str = "poner") -> None:
    """P4: el botón de parada lo ponen y lo quitan solo personas con rol de aprobación. Un agente nunca lo quita: si
    pudiera, una parada no pararía a quien se quiere parar."""
    if not quien.persona:
        raise AprobacionInvalida(f"Solo una persona puede {accion} la parada")
    if ROL_APROBADOR not in quien.roles:
        raise AprobacionInvalida(f"Falta el rol de aprobación para {accion} la parada")


def exigir_motivo_decision(motivo: str) -> None:
    # La API lo exigía y el motor (la especificación) no (repaso del 29/11).
    if not motivo.strip():
        raise AprobacionInvalida("La decisión necesita motivo")


def sube_version(a: str) -> bool:
    return a in ESTADOS_NUEVA_VERSION
