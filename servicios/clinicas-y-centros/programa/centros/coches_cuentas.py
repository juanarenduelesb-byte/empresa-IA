"""Concesionario (K1 a K3): las cuentas del IVA y del margen de un coche usado. Funciones puras, sin base de datos.

Es la única fuente de estas cuentas: la usan el stock, la mesa de compra, la venta y el libro del REBU.

Normas leídas en el BOE el 22/12/2026 (copia literal en `servicios/oficios/concesionario/normativa.md`):

- **Ley 37/1992, art. 135.Uno.1.º**: el régimen especial de los bienes usados (REBU) se aplica a lo comprado a «una
  persona que no tenga la condición de empresario o profesional» (a), a un empresario en franquicia (b), en «una
  entrega exenta» (c) o a «otro sujeto pasivo revendedor que haya aplicado a su entrega el régimen especial» (d). Lo
  comprado con factura que desglosa el IVA no está en la lista. **Dos**: el revendedor puede aplicar el régimen general.
- **Art. 136.Uno.1.º b)**: no son bienes usados los «utilizados, renovados o transformados por el propio sujeto pasivo
  transmitente o por su cuenta»; hay renovación cuando el coste de mantener sus características «exceda del precio de
  adquisición».
- **Art. 137.Uno**: la base es «el margen de beneficio de cada operación […] minorado en la cuota» del IVA de ese
  margen; el margen es «la diferencia entre el precio de venta y el precio de compra», los dos con su IVA dentro. Los
  gastos (transporte, taller, gestoría) no restan.

Hipótesis, a confirmar por el asesor (docs/21, pregunta 22): con margen negativo la base es cero y no se compensa con
otro coche (22.a); la renovación se mide con los gastos de taller sin IVA (22.d).
"""

from __future__ import annotations

from .facturacion import base_y_cuota

TIPO_GENERAL_BP = 2100  # Ley 37/1992, art. 90.Uno: 21 %
REGIMENES = {"rebu": "Régimen especial de los bienes usados (REBU)", "general": "Régimen general (21 %)"}
# Cómo tributó la compra. La clave decide el régimen de la venta (art. 135.Uno.1.º).
TRIBUTACION = {
    "particular": "Comprado a un particular",
    "rebu": "Factura de otro revendedor en REBU (sin IVA desglosado)",
    "exenta": "Factura exenta (art. 20.Uno.24.º o 25.º)",
    "franquicia": "Empresario en franquicia de IVA (bien de inversión)",
    "iva": "Factura con el IVA desglosado",
    "fuera": "Comprado fuera de España con IVA del comprador, importado o en Canarias, Ceuta o Melilla",
}
LETRA_135 = {"particular": "a", "franquicia": "b", "exenta": "c", "rebu": "d"}


def regimen_que_cabe(tributacion: str, precio_compra_cent: int, taller_cent: int, uso_propio: bool) -> dict:
    """Qué régimen de IVA puede llevar la venta. `regimen`: «rebu», «general» o None (no se factura con el programa).
    `puede_general`: si el dueño puede elegir el general aunque quepa el REBU (art. 135.Dos)."""
    if tributacion not in TRIBUTACION:
        raise ValueError(tributacion)
    if tributacion == "fuera":
        return {"regimen": None, "puede_general": False, "norma": None, "avisos": [],
                "motivo": "Las compras fuera de España, las importaciones y Canarias, Ceuta y Melilla tienen reglas que"
                          " este programa no lleva: factúralo con tu asesor."}
    if tributacion == "iva":
        return {"regimen": "general", "puede_general": True, "norma": "Ley 37/1992, art. 135.Uno.1.º", "avisos": [],
                "motivo": "Se compró con el IVA desglosado: no está entre las compras que admiten el REBU. Va en"
                          " régimen general y el IVA de la compra se deduce."}
    avisos = []
    if uso_propio:
        return {"regimen": "general", "puede_general": True, "norma": "Ley 37/1992, art. 136.Uno.1.º b)",
                "avisos": ["Sin REBU se paga IVA por todo el precio de venta, no solo por el margen."],
                "motivo": "La casa ha usado el coche (cortesía, empresa): deja de ser «bien usado» para el REBU."}
    if taller_cent > precio_compra_cent:
        return {"regimen": "general", "puede_general": True, "norma": "Ley 37/1992, art. 136.Uno.1.º b)",
                "avisos": ["Sin REBU se paga IVA por todo el precio de venta, no solo por el margen."],
                "motivo": "La puesta a punto ha costado más que la compra: es una «renovación» y deja de ser «bien"
                          " usado» para el REBU."}
    if tributacion == "franquicia":
        avisos.append("Comprueba con el papel que el vendedor estaba en franquicia y que el coche era para él un bien"
                      " de inversión: sin las dos cosas no cabe el REBU.")
    if precio_compra_cent and taller_cent * 100 >= precio_compra_cent * 80:
        avisos.append("La puesta a punto ya pasa del 80 % de lo que costó el coche: si llega a costar más que la"
                      " compra, deja de caber el REBU.")
    return {"regimen": "rebu", "puede_general": True, "avisos": avisos,
            "norma": f"Ley 37/1992, art. 135.Uno.1.º {LETRA_135[tributacion]})",
            "motivo": "Cabe el REBU: el IVA se paga solo por el margen y no se desglosa en la factura."}


def iva_de_la_venta(regimen: str, venta_cent: int, compra_cent: int) -> dict:
    """Base y cuota de la venta. `venta_cent` y `compra_cent`, con todo dentro (lo que se paga).

    REBU (art. 137.Uno): margen = venta − compra; base = margen sin su cuota. General: base y cuota de todo el precio.
    """
    if regimen == "rebu":
        margen = venta_cent - compra_cent
        base, cuota = base_y_cuota(margen, TIPO_GENERAL_BP) if margen > 0 else (0, 0)
        return {"margen_cent": margen, "base_cent": base, "cuota_cent": cuota}
    if regimen == "general":
        base, cuota = base_y_cuota(venta_cent, TIPO_GENERAL_BP)
        return {"margen_cent": None, "base_cent": base, "cuota_cent": cuota}
    raise ValueError(regimen)


def resultado(regimen: str, venta_cent: int, compra_cent: int, compra_iva_cent: int, gastos_cent: int) -> dict:
    """Lo que deja el coche: venta − IVA de la venta − coste de la compra − gastos sin IVA.

    El IVA de la compra solo se recupera en régimen general y si la factura lo desglosaba (arts. 135.Dos y 139). Antes
    del impuesto sobre beneficios y de los gastos generales de la casa (local, sueldos)."""
    iva = iva_de_la_venta(regimen, venta_cent, compra_cent)
    recupera = compra_iva_cent if regimen == "general" else 0
    coste_compra = compra_cent - recupera
    margen_neto = venta_cent - iva["cuota_cent"] - coste_compra - gastos_cent
    return {"regimen": regimen, "venta_cent": venta_cent, "iva_venta_cent": iva["cuota_cent"],
            "base_cent": iva["base_cent"], "margen_rebu_cent": iva["margen_cent"], "compra_cent": compra_cent,
            "iva_compra_deducible_cent": recupera, "coste_compra_cent": coste_compra, "gastos_cent": gastos_cent,
            "margen_neto_cent": margen_neto,
            "margen_bp": round(margen_neto * 10000 / venta_cent) if venta_cent else None}
