"""Reintentos con espera creciente, clasificación de errores e idempotencia (P22).

Solo se reintentan errores transitorios o de dependencia externa. Autorización,
seguridad, política y errores permanentes no se reintentan nunca.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TypeVar

T = TypeVar("T")

REINTENTABLES = frozenset({"transitorio", "dependencia_externa"})
NO_REINTENTABLES = frozenset({"autorizacion", "seguridad", "politica", "permanente"})


class ErrorClasificado(Exception):
    def __init__(self, tipo: str, mensaje: str = "", esperar_s: float | None = None,
                 insistir: bool = True) -> None:
        if tipo not in REINTENTABLES | NO_REINTENTABLES:
            raise ValueError(f"Tipo de error desconocido: {tipo}")
        super().__init__(mensaje or tipo)
        self.tipo = tipo
        self.esperar_s = esperar_s  # lo que pide esperar quien falla (cabecera `retry-after`), si lo dice
        self.insistir = insistir  # falso: es pasajero, pero quien falla pide que no se repita ahora


class Agotado(Exception):
    def __init__(self, intentos: int, ultimo: ErrorClasificado) -> None:
        super().__init__(f"Agotados {intentos} intentos: {ultimo}")
        self.intentos = intentos
        self.ultimo = ultimo


def espera(intento: int, base: float = 1.0, tope: float = 60.0, azar: random.Random | None = None) -> float:
    """Espera exponencial con jitter completo: entre 0 y min(tope, base·2^(intento-1))."""
    techo = min(tope, base * 2 ** (intento - 1))
    return (azar or random).uniform(0, techo)


def con_reintentos(
    accion: Callable[[], T],
    max_intentos: int = 3,
    dormir: Callable[[float], None] | None = None,
    base: float = 1.0,
    tope: float = 60.0,
    queda: Callable[[], float] | None = None,
) -> T:
    """Ejecuta la acción reintentando solo errores reintentables.

    Si quien falla dice cuánto esperar, se espera al menos eso; si pide más que `tope`, no se insiste.
    Con `queda` (los segundos que quedan de plazo), tampoco si no cabe: sería dormir para nada.
    Por defecto duerme de verdad (`time.sleep`) entre intentos; las pruebas pasan su propio `dormir`.
    """
    dormir = dormir or time.sleep
    for intento in range(1, max_intentos + 1):
        try:
            return accion()
        except ErrorClasificado as e:
            if e.tipo in NO_REINTENTABLES:
                raise
            pausa = max(espera(intento, base, tope), e.esperar_s or 0)
            if (intento == max_intentos or not e.insistir or (e.esperar_s or 0) > tope
                    or (e.esperar_s and queda is not None and pausa >= queda())):
                raise Agotado(intento, e) from e
            dormir(pausa)
    raise AssertionError("inalcanzable")


@dataclass
class RegistroIdempotencia:
    """Guarda el resultado de cada acción externa por su clave.

    En el piloto vivirá en PostgreSQL; aquí, en memoria, para fijar el comportamiento.
    """

    _hechos: dict[str, object] = field(default_factory=dict)

    def ejecutar(self, clave: str, accion: Callable[[], T]) -> T:
        if not clave:
            raise ValueError("Toda acción externa necesita clave de idempotencia")
        if clave in self._hechos:
            return self._hechos[clave]  # type: ignore[return-value]
        resultado = accion()
        self._hechos[clave] = resultado
        return resultado

    def ya_hecho(self, clave: str) -> bool:
        return clave in self._hechos
