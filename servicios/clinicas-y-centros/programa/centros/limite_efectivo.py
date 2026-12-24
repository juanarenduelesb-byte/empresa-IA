"""Límite de los pagos en efectivo, para la caja, el Taller y Reformas (repaso del 22/12/2026).

Ley 7/2012, art. 7.Uno, leído en el BOE el 22/12/2026 (copia literal en
`servicios/oficios/concesionario/normativa.md`): «No podrán pagarse en efectivo las operaciones, en las que alguna de
las partes intervinientes actúe en calidad de empresario o profesional, con un importe igual o superior a 1.000 euros»
(1), y «se sumarán los importes de todas las operaciones o pagos en que se haya podido fraccionar la entrega de bienes
o la prestación de servicios» (2). Así que una operación de 1.000 € o más no admite efectivo **ni en parte**. Lo que
paga el cliente, con IVA, es el importe que se compara.

Qué es «la operación» en cada sitio lo decide quien llama: el ticket entero, lo facturado de una orden del taller al
mismo destinatario, o la obra entera (sus certificaciones son pagos de un mismo contrato). La venta de coches tiene su
propia regla, con la excepción de quien no tiene su domicilio fiscal en España (`venta_coches.py`); aquí esa excepción
(hasta 10.000 €, con su justificación) no está hecha: ese cliente paga con otro medio. Borrador sin revisión legal.
"""

from __future__ import annotations

from .errores import DatoNoValido

LIMITE_CENT = 100_000  # Ley 7/2012, art. 7.Uno.1: «igual o superior a 1.000 euros»
NORMA = "Ley 7/2012, art. 7.Uno"


def pasa(operacion_cent: int) -> bool:
    return operacion_cent >= LIMITE_CENT


def comprobar(pagos, operacion_cent: int, que: str) -> None:
    """Falla si alguno de los pagos es en efectivo y la operación llega a 1.000 €. `que`: «Esta obra», «Esta venta»…"""
    if pasa(operacion_cent) and any(p.forma == "efectivo" for p in pagos):
        euros = f"{operacion_cent // 100:,}".replace(",", ".") + f",{operacion_cent % 100:02d} €"
        raise DatoNoValido(f"{que} es de {euros}: a partir de 1.000 € no se cobra nada en efectivo, tampoco una parte"
                           f" ({NORMA}). Usa tarjeta o transferencia y guarda el justificante cinco años.")
