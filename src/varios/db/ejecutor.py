"""Quién ejecuta las tareas de un plan (Q2, S8; puntos a y g de docs/39). Sin cola ni librería nueva: PostgreSQL.

`Ejecutor.una()` coge una tarea que toca y la hace. En dos transacciones, a propósito:

1. **Tomar.** Se reserva el encargo sin esperar a nadie (`FOR UPDATE SKIP LOCKED`: si otro ejecutor lo tiene, se pasa a
   la siguiente), la tarea pasa a `running` y queda a nombre de este intento hasta una hora. Se confirma antes de
   trabajar: si el proceso cae, queda constancia de que hubo un intento.
2. **Trabajar.** Se vuelve a bloquear y se comprueba que el intento sigue siendo de este ejecutor. El paso hace su
   trabajo, con toda capacidad por la puerta, y la tarea se da por hecha en la misma transacción.

Si un ejecutor cae, su hora pasa y el siguiente que la vea lo cuenta como un fallo, con la clave del intento: el mismo
fallo no cuenta dos veces aunque también lo apunte el primero. Así un mensaje que tumba el proceso no se repite sin fin.

Cómo acaba un paso:
- bien: `succeeded`; tras el último, el encargo pasa a EN_QA;
- la puerta pide aprobación: la tarea queda en pausa y se retoma cuando una persona la aprueba;
- error que se reintenta: `registrar_fallo` pone la hora del siguiente intento;
- lo demás (bloqueo de la puerta, error con una aprobación ya gastada, error no previsto, intentos agotados): la tarea
  queda `blocked` y el encargo ESCALADO, y sale en `Repositorio.esperan_a_persona`;
- hay una parada puesta: no se hace nada ni se cuenta un fallo.

Los pasos de tipo «humano» no los toca: los hace una persona.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine
from sqlalchemy.exc import OperationalError

from varios.procesos.capacidades import catalogo
from varios.procesos.definiciones import DefinicionNoValida
from varios.procesos.reglas import Identidad
from varios.procesos.reintentos import ErrorClasificado

from .modelos import Solicitud, Tarea
from .puerta import Puerta
from .repositorio import ESTADOS_CON_TAREAS, Repositorio
from .sesion import sesion_de_cliente

MARGEN_S = 60  # sobre el `timeout_s` del paso, para guardar el resultado
TIMEOUT_SIN_PASO_S = 60


class EnPausa(Exception):
    """La puerta ha pedido una aprobación: la tarea ya está en `needs_approval`."""


class Parado(Exception):
    """Hay una parada puesta: no es un fallo de la tarea."""


@dataclass
class Trabajo:
    """Lo que recibe un paso. Escribe en la base al final, cuando ya no puede fallar: si lanza `ErrorClasificado`, lo
    escrito hasta ahí se guarda (los usos de la puerta tienen que quedar)."""

    repo: Repositorio
    encargo: Solicitud
    tarea: Tarea
    paso: dict
    puerta: Puerta

    def usar(self, capacidad: str, parametros: dict) -> dict:
        """Usa una capacidad por la puerta y devuelve su salida."""
        uso = self.puerta.usar(self.tarea.id, capacidad, parametros)
        if uso.resultado == "ok":
            return uso.salida or {}
        if uso.resultado == "pendiente":
            raise EnPausa
        if uso.resultado == "error":
            if catalogo()[capacidad]["requiere_aprobacion"]:
                # La aprobación ya está gastada y no se sabe si lo externo se hizo: no se reintenta sin una persona.
                raise ErrorClasificado("politica", "Se llamó con una aprobación y no consta que saliera bien: una "
                                                   "persona comprueba qué pasó")
            raise uso.error
        if self.repo.parada_activa(capacidad) is not None:
            raise Parado
        raise ErrorClasificado("politica", f"La puerta no deja usar {capacidad}: {uso.motivo}")


Paso = Callable[[Trabajo], None]


@dataclass
class Ejecutor:
    engine: Engine
    quien: Identidad  # el agente del cliente; nunca una persona: no puede aprobar ni hacer pasos humanos
    pasos: dict[str, Paso]
    # Las capacidades, atadas a la sesión del cliente y a la tarea que las usa.
    implementaciones: Callable[[Repositorio, Tarea], dict] | None = None
    reloj: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if self.quien.persona:
            raise ValueError("El ejecutor trabaja con la identidad de un agente, no con la de una persona")

    def _repo(self):
        return sesion_de_cliente(self.engine, self.quien.tenant)

    def una(self) -> uuid.UUID | None:
        """Hace una tarea que toque. Devuelve cuál, o None si no hay ninguna."""
        tomada = self._tomar()
        if tomada is None:
            return None
        tarea_id, ejecucion = tomada
        try:
            with self._repo() as s:
                self._trabajar(Repositorio(s, self.quien), tarea_id, ejecucion)
        except Exception as e:  # la transacción se ha deshecho: el fallo se apunta en otra
            tipo = "transitorio" if isinstance(e, OperationalError) else "permanente"
            self._apuntar(tarea_id, ejecucion, ErrorClasificado(tipo, f"Error no previsto: {type(e).__name__}"))
        return tarea_id

    def todas(self, tope: int = 1000) -> int:
        """Hace todo lo que toca ahora. El tope es un cortafuegos, no un límite de trabajo."""
        n = 0
        while n < tope and self.una() is not None:
            n += 1
        return n

    # --- 1. tomar ---------------------------------------------------------------------------
    def _tomar(self) -> tuple[uuid.UUID, uuid.UUID] | None:
        with self._repo() as s:
            candidatas = Repositorio(s, self.quien).tareas_que_tocan(self.reloj())
        for tarea_id in candidatas:
            with self._repo() as s:  # una transacción por candidata: no se van acumulando bloqueos
                repo = Repositorio(s, self.quien)
                ejecucion = self._tomar_esta(repo, tarea_id)
            if ejecucion is not None:
                return tarea_id, ejecucion
        return None

    def _tomar_esta(self, repo: Repositorio, tarea_id: uuid.UUID) -> uuid.UUID | None:
        reservada = repo.reservar(tarea_id)
        if reservada is None:
            return None
        sol, t = reservada
        repo.cerrojo_parada()
        ahora = self.reloj()
        # Se vuelve a mirar con el bloqueo puesto: entre la lista y ahora otro ha podido cogerla o acabarla.
        if repo.parada_activa() is not None or t.id not in repo.tareas_que_tocan(ahora):
            return None
        try:
            paso = repo.paso_de(t)
        except (DefinicionNoValida, OSError, KeyError):
            paso = None  # se toma igual: al trabajar se apunta el fallo y lo ve una persona
        if paso is not None:
            if paso.get("tipo") == "humano" or any(repo.parada_activa(c) for c in paso.get("capacidades", [])):
                return None
        if t.ejecucion_id is not None:  # a otro se le pasó la hora: se cuenta su fallo, una vez
            repo.registrar_fallo(t.id, ErrorClasificado("transitorio", "El ejecutor no terminó a tiempo"), ahora,
                                 clave=clave_fallo(t.ejecucion_id))
            return None  # si quedan intentos, toca otra vez en su `proxima_ejecucion`
        if sol.estado != "EN_EJECUCION":
            repo.mover_solicitud(sol.id, "EN_EJECUCION", "Empieza el trabajo del plan")
        if t.estado == "queued":
            repo.mover_tarea(t.id, "running", "Le toca según el plan")
        plazo = (paso or {}).get("timeout_s", TIMEOUT_SIN_PASO_S) + MARGEN_S
        return repo.tomar(t, ahora + timedelta(seconds=plazo))

    # --- 2. trabajar ------------------------------------------------------------------------
    def _trabajar(self, repo: Repositorio, tarea_id: uuid.UUID, ejecucion: uuid.UUID) -> None:
        sol, t = repo.bloquear_tarea(tarea_id)
        if t.ejecucion_id != ejecucion or t.estado != "running" or sol.estado not in ESTADOS_CON_TAREAS:
            return  # ya no es de este intento: lo paró una persona, o se pasó la hora y lo tiene otro
        repo.cerrojo_parada()
        if repo.parada_activa() is not None:
            repo.soltar(t)
            return
        try:
            try:
                paso = repo.paso_de(t)
            except (DefinicionNoValida, OSError, KeyError) as e:
                raise ErrorClasificado("politica", str(e)[:200]) from e
            hacer = self.pasos.get(paso["id"]) if paso else None
            if hacer is None:
                raise ErrorClasificado("permanente", "Nadie sabe hacer este paso")
            impl = self.implementaciones(repo, t) if self.implementaciones else None
            hacer(Trabajo(repo, sol, t, paso, Puerta(repo, impl)))
        except EnPausa:
            return
        except Parado:
            repo.soltar(t)
            return
        except ErrorClasificado as e:
            repo.registrar_fallo(t.id, e, self.reloj(), clave=clave_fallo(ejecucion))
            return
        repo.mover_tarea(t.id, "succeeded", "Paso hecho", clave=f"hecho:{ejecucion}")
        if all(x.estado in ("succeeded", "cancelled") for x in repo.tareas(sol.id) if x.plan_id is not None):
            repo.mover_solicitud(sol.id, "EN_QA", "Todos los pasos del plan están hechos")

    def _apuntar(self, tarea_id: uuid.UUID, ejecucion: uuid.UUID, error: ErrorClasificado) -> None:
        with self._repo() as s:
            repo = Repositorio(s, self.quien)
            sol, t = repo.bloquear_tarea(tarea_id)
            if t.ejecucion_id == ejecucion and sol.estado in ESTADOS_CON_TAREAS:
                repo.registrar_fallo(t.id, error, self.reloj(), clave=clave_fallo(ejecucion))


def clave_fallo(ejecucion: uuid.UUID) -> str:
    return f"fallo:{ejecucion}"
