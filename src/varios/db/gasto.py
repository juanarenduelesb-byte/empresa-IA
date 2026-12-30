"""Tope de gasto de IA por petición (NX1; lo pedía S4). Suma todas las llamadas de un encargo: las del CEO, las de la
extracción y sus reintentos.

Antes de cada intento se **reserva** lo más que puede costar y, si no cabe, no se llama: `TopeSuperado`, que nunca se
reintenta y acaba en una persona. Al llegar la respuesta se **ajusta** a lo que costó. Si no llega (un fallo, una
respuesta que no dice sus tokens, el proceso caído), la reserva se queda entera: no se sabe si se cobró.

- Cada apunte se confirma en su propia transacción, antes de llamar: se cuenta aunque la del paso se deshaga.
- Dos llamadas a la vez no pueden gastar el mismo hueco: un cerrojo por encargo junta el mirar y el reservar.
- La tabla solo crece (`reserva` y `ajuste`): lo gastado es la suma de `eur`.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from decimal import ROUND_UP, Decimal

from sqlalchemy import Engine, func, select, text

from varios.config import tope_por_peticion
from varios.modelos.adaptador import TopeSuperado

from .modelos import GastoIa
from .sesion import sesion_de_cliente


def _euros(x: float) -> Decimal:
    """A millonésimas y hacia arriba: el redondeo nunca deja gastar de más."""
    return Decimal(str(round(x, 9))).quantize(Decimal("0.000001"), rounding=ROUND_UP)


def _en_llano(x: Decimal) -> str:
    """En céntimos, hacia arriba; por debajo de uno, tal cual (un tope de 0,001 € no se lee como un céntimo)."""
    dos = x.quantize(Decimal("0.01"), rounding=ROUND_UP)
    return f"{dos if x == 0 or x >= Decimal('0.01') else x.normalize():f}".replace(".", ",") + " €"


@dataclass(frozen=True)
class GastoDePeticion:
    """El contador de un encargo. Cumple `varios.modelos.adaptador.Gasto`."""

    engine: Engine
    cliente_id: uuid.UUID
    solicitud_id: uuid.UUID

    def _gastado(self, s) -> Decimal:
        return s.scalar(select(func.coalesce(func.sum(GastoIa.eur), 0)).where(
            GastoIa.cliente_id == self.cliente_id, GastoIa.solicitud_id == self.solicitud_id))

    def gastado(self) -> Decimal:
        with sesion_de_cliente(self.engine, self.cliente_id) as s:
            return self._gastado(s)

    def reservar(self, proposito: str, eur: float) -> tuple[uuid.UUID, Decimal]:
        tope, por_defecto = tope_por_peticion()
        tope, pide = Decimal(str(tope)), _euros(eur)
        with sesion_de_cliente(self.engine, self.cliente_id) as s:
            s.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"gasto_ia:{self.solicitud_id}"})
            lleva = self._gastado(s)
            if lleva + pide > tope:
                raise TopeSuperado(
                    f"Tope de gasto de IA: esta petición lleva {_en_llano(lleva)} y otra llamada puede costar hasta "
                    f"{_en_llano(pide)}; el tope es {_en_llano(tope)}"
                    + (" (el que trae el programa: nadie ha puesto otro)" if por_defecto else ""))
            fila = GastoIa(id=uuid.uuid4(), cliente_id=self.cliente_id, solicitud_id=self.solicitud_id,
                           concepto="reserva", proposito=proposito[:200], eur=pide)
            s.add(fila)
        return fila.id, pide

    def ajustar(self, reserva: tuple[uuid.UUID, Decimal], eur: float) -> None:
        reserva_id, reservado = reserva
        with sesion_de_cliente(self.engine, self.cliente_id) as s:
            s.add(GastoIa(cliente_id=self.cliente_id, solicitud_id=self.solicitud_id, concepto="ajuste",
                          reserva_id=reserva_id, eur=_euros(eur) - reservado))
