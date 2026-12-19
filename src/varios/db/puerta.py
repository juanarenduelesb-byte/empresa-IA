"""Puerta de herramientas (P3, S6a; P21; D-056 propuesta).

Toda capacidad pasa por aquí. En cada llamada, y sin guardar nada en memoria, se revalida en el servidor (Guía v1.4
§5: «revalidar permisos en servidor en cada llamada»):

1. que la capacidad exista en el catálogo y esté en «tested» o «approved»;
2. que la tarea sea del cliente de la identidad y esté en marcha;
3. que el paso de la definición de su plan pida esa capacidad (lista cerrada por tarea);
4. que el cliente la tenga permitida en `permiso_capacidad` (lista cerrada por cliente; denegar por defecto);
5. que los parámetros cumplan las entradas declaradas.

Todo intento queda en `uso_herramienta` y en la auditoría, también lo bloqueado, con los parámetros redactados. La
puerta no lanza excepciones por un bloqueo: si lo hiciera, la transacción se desharía y el intento no quedaría escrito.
Lo que necesita aprobación no se ejecuta aquí: queda «pendiente» (la pausa y la reanudación son de P4).
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import select

from varios.procesos.capacidades import (
    ESTADOS_USABLES,
    ParametrosNoValidos,
    catalogo,
    redactar,
    validar_parametros,
)
from varios.procesos.definiciones import cargar_definicion
from varios.procesos.reintentos import ErrorClasificado

from .modelos import PermisoCapacidad, Plan, Tarea, UsoHerramienta
from .repositorio import ESTADOS_CON_TAREAS, PREFIJO_PLAN, NoEncontrado, Repositorio


def _leer_simulado(p: dict) -> dict:
    return {"longitud": 0, "simulada": True}


def _extraer_simulado(p: dict) -> dict:
    return {"hechos": None, "simulada": True}  # la extracción de verdad llega en S8


def _abrir_parte_simulado(p: dict) -> dict:
    """SIMULADA: un número inventado que depende solo de los parámetros. No sale a la red."""
    huella = hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:10].upper()
    return {"numero_parte": f"SIM-{huella}", "simulada": True}


IMPLEMENTACIONES: dict[str, Callable[[dict], dict]] = {
    "documento.leer": _leer_simulado,
    "modelo.extraer_hechos": _extraer_simulado,
    "aseguradora.abrir_parte": _abrir_parte_simulado,
}


@dataclass(frozen=True)
class Uso:
    resultado: str  # ok, error, bloqueado o pendiente (RESULTADOS_HERRAMIENTA)
    motivo: str
    uso_id: uuid.UUID
    salida: dict | None = None
    error: ErrorClasificado | None = None


@dataclass
class Puerta:
    repo: Repositorio
    implementaciones: dict[str, Callable[[dict], dict]] | None = None

    def usar(self, tarea_id: uuid.UUID, capacidad: str, parametros: object) -> Uso:
        cap = catalogo().get(capacidad)
        tarea = None
        try:
            tarea = self.repo.tarea(tarea_id)
        except NoEncontrado:
            pass
        motivo = self._motivo_bloqueo(cap, capacidad, tarea)
        limpios = None
        if motivo is None:
            try:
                limpios = validar_parametros(cap, parametros)
            except ParametrosNoValidos as e:
                motivo = f"Parámetros no válidos: {e}"
        if motivo is not None:
            return self._anotar(tarea, capacidad, cap, parametros, "bloqueado", motivo)
        if cap["requiere_aprobacion"]:
            return self._anotar(tarea, capacidad, cap, limpios, "pendiente",
                                "Necesita la aprobación de una persona con los parámetros exactos")
        impl = (self.implementaciones or IMPLEMENTACIONES).get(capacidad)
        try:
            if impl is None:
                raise ErrorClasificado("permanente", "Capacidad sin implementación")
            salida = impl(limpios)
        except ErrorClasificado as e:
            return self._anotar(tarea, capacidad, cap, limpios, "error", f"Error {e.tipo}", error=e)
        except Exception:  # cualquier otro fallo es permanente y no enseña su texto
            e = ErrorClasificado("permanente", "Fallo no clasificado de la capacidad")
            return self._anotar(tarea, capacidad, cap, limpios, "error", "Error permanente", error=e)
        return self._anotar(tarea, capacidad, cap, limpios, "ok", "Hecho", salida=salida)

    def _motivo_bloqueo(self, cap: dict | None, capacidad: str, tarea) -> str | None:
        if cap is None:
            return "Capacidad fuera del catálogo"
        if cap.get("estado") not in ESTADOS_USABLES:
            return f"Capacidad en estado {cap.get('estado')}: no se usa"
        if tarea is None:
            return "Tarea no encontrada"  # mismo motivo si no existe o es de otro cliente
        if tarea.estado != "running":
            return f"La tarea está en {tarea.estado}, no en marcha"
        if not (tarea.clave_idempotencia or "").startswith(PREFIJO_PLAN) or tarea.plan_id is None:
            return "La tarea no es de un plan: no tiene capacidades"
        # Repaso del 19/12: también el encargo tiene que estar trabajando (no en QA ni esperando una aprobación) y
        # los pasos de los que depende, hechos.
        sol = self.repo.solicitud(tarea.solicitud_id)
        if sol.estado not in ESTADOS_CON_TAREAS:
            return f"El encargo está en {sol.estado}: sus tareas no usan capacidades"
        if tarea.depende_de:
            hechas = set(self.repo.sesion.scalars(select(Tarea.id).where(
                Tarea.cliente_id == self.repo.cliente_id, Tarea.estado == "succeeded",
                Tarea.id.in_([uuid.UUID(x) for x in tarea.depende_de]))))
            if len(hechas) < len(tarea.depende_de):
                return "Faltan pasos anteriores del plan por terminar"
        if capacidad not in self._capacidades_del_paso(tarea):
            return "El paso de esta tarea no pide esta capacidad"
        permitida = self.repo.sesion.scalar(select(PermisoCapacidad.id).where(
            PermisoCapacidad.cliente_id == self.repo.cliente_id, PermisoCapacidad.capacidad == capacidad,
            PermisoCapacidad.activo.is_(True)))
        if permitida is None:
            return "El cliente no tiene permitida esta capacidad"
        return None

    def _capacidades_del_paso(self, tarea) -> list[str]:
        plan = self.repo.sesion.scalar(select(Plan).where(Plan.id == tarea.plan_id,
                                                          Plan.cliente_id == self.repo.cliente_id))
        if plan is None:
            return []
        defn = cargar_definicion(plan.contenido["definicion"])
        paso = tarea.clave_idempotencia.rsplit(":", 1)[-1]
        return next((t.get("capacidades", []) for t in defn["tareas"] if t["id"] == paso), [])

    def _anotar(self, tarea, capacidad: str, cap: dict | None, parametros: object, resultado: str, motivo: str,
                salida: dict | None = None, error: ErrorClasificado | None = None) -> Uso:
        uso = UsoHerramienta(cliente_id=self.repo.cliente_id, tarea_id=tarea.id if tarea is not None else None,
                             herramienta=capacidad[:100], parametros=redactar(cap, parametros),
                             autorizado=resultado in ("ok", "error", "pendiente"),
                             requiere_aprobacion=bool(cap and cap.get("requiere_aprobacion")), resultado=resultado)
        self.repo.sesion.add(uso)
        self.repo.sesion.flush()
        datos = {"herramienta": capacidad[:100], "tarea": str(tarea.id) if tarea is not None else None}
        if tarea is not None:
            datos["solicitud"] = str(tarea.solicitud_id)
        self.repo.registrar("herramienta", f"uso:{uso.id}", None, resultado, motivo, **datos)
        return Uso(resultado, motivo, uso.id, salida, error)
