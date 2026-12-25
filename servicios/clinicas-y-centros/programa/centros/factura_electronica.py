"""Leer una factura electrónica sin IA (E3; FA1 y LI2 de los `TERMINADO.md`; D-067, propuesta): el archivo ya trae los
datos en su sitio y aquí solo se copian al formulario que revisa una persona.

Lo que lee, con su fuente leída el 25/12/2026 (qué se leyó y qué no, en `facturas/normativa.md`):
- **Facturae 3.2, 3.2.1 y 3.2.2**, con los esquemas oficiales (facturae.gob.es/formato/ultima-version). Solo la raíz
  lleva espacio de nombres; sus hijos, no.
- **UBL 2.1, solo facturas (`Invoice`)**, con la estructura de Peppol BIS Billing 3.0 (docs.peppol.eu).

Reglas:
- **No comprueba la firma electrónica** ni valida contra el esquema: si falta un dato obligatorio, no entra y se dice.
- **No interpreta lo que no sabe.** Otra moneda, otro impuesto, una rectificativa o un código que no se ha leído se
  dicen como aviso, y lo mira una persona.
- **Un archivo de fuera no es de fiar.** Se rechaza cualquier XML con DOCTYPE (por ahí llegan las entidades que se
  multiplican o leen archivos del ordenador), con demasiados elementos o con nombres y números fuera de lo normal.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from xml.etree.ElementTree import Element, TreeBuilder
from xml.parsers import expat

from .errores import DatoNoValido

FACTURAE = {
    "http://www.facturae.es/Facturae/2009/v3.2/Facturae": "Facturae 3.2",
    "http://www.facturae.es/Facturae/2014/v3.2.1/Facturae": "Facturae 3.2.1",
    "http://www.facturae.gob.es/formato/Versiones/Facturaev3_2_2.xml": "Facturae 3.2.2",
}
_UBL = "urn:oasis:names:specification:ubl:schema:xsd:"
UBL = _UBL + "Invoice-2"
_NS = {"a": _UBL + "CommonAggregateComponents-2", "b": _UBL + "CommonBasicComponents-2"}
_FIRMA = "{http://www.w3.org/2000/09/xmldsig#}Signature"
MAX_ELEMENTOS = 200_000
MAX_IMPUESTOS = 50
MAX_NOMBRE = 300  # del espacio de nombres: se repite en cada elemento, y uno larguísimo llena la memoria
MAX_LINEAS = 200  # las que se enseñan; los importes salen de los totales, no de sumar líneas
MARGEN_CENT = 5
MAX_NUMERO = 40  # lo que cabe en el gasto
_NUMERO = re.compile(r"[+-]?\d{1,15}(\.\d{1,20})?([eE][+-]?\d)?")
# Facturae, TaxTypeCodeType: los que pueden salir en una factura corriente. Los demás se dicen por su código.
_IMPUESTOS = {"01": "IVA", "02": "IPSI", "03": "IGIC", "04": "IRPF"}
NO_ES = ("Es un XML, pero no una factura electrónica de las que lee el programa (Facturae 3.2, 3.2.1 o 3.2.2, o UBL"
         " 2.1): pide también su PDF.")


@dataclass
class Leida:
    """`datos` tiene la forma de `facturas_recibidas.Lectura`; `papel` es lo que se enseña al lado del formulario."""
    formato: str
    datos: dict
    papel: dict
    avisos: list[str] = field(default_factory=list)


def es_xml(contenido: bytes) -> bool:
    if contenido.startswith((b"\xff\xfe<", b"\xfe\xff\x00<")):  # UTF-16
        return True
    return contenido.removeprefix(b"\xef\xbb\xbf").lstrip(b" \r\n\t")[:1] == b"<"


def _arbol(contenido: bytes) -> Element:
    obra, cuantos = TreeBuilder(), 0
    lector = expat.ParserCreate(namespace_separator="}")

    def nombre(n: str) -> str:
        return "{" + n if "}" in n else n

    def abre(n: str, atributos: dict) -> None:
        nonlocal cuantos
        cuantos += 1
        if cuantos > MAX_ELEMENTOS:
            raise DatoNoValido("La factura electrónica es demasiado grande para leerla: pide también su PDF.")
        obra.start(nombre(n), {nombre(k): v for k, v in atributos.items()})

    def doctype(*_) -> None:
        raise DatoNoValido("Ese XML lleva instrucciones que una factura no necesita (DOCTYPE) y, por seguridad, no se"
                           " abre.")

    def espacio(_, uri: str | None) -> None:
        if len(uri or "") > MAX_NOMBRE:
            raise DatoNoValido("Ese XML no tiene la forma de una factura electrónica y no se abre.")

    lector.StartElementHandler = abre
    lector.StartNamespaceDeclHandler = espacio
    lector.EndElementHandler = lambda n: obra.end(nombre(n))
    lector.CharacterDataHandler = obra.data
    lector.StartDoctypeDeclHandler = doctype
    lector.buffer_text = True
    try:
        lector.Parse(contenido, True)
        return obra.close()
    except (expat.ExpatError, LookupError, ValueError) as e:
        if isinstance(e, DatoNoValido):
            raise
        raise DatoNoValido("El XML está roto o cortado: pide que te lo manden otra vez.") from None


# --- Piezas --------------------------------------------------------------------------------------------------------

def _txt(e: Element | None, ruta: str, maximo: int = 300) -> str | None:
    """El texto de ese hijo, en una línea y sin caracteres que no se ven."""
    hijo = None if e is None else e.find(ruta, _NS)
    valor = "" if hijo is None else " ".join((hijo.text or "").split())
    return "".join(c for c in valor if c.isprintable())[:maximo].strip() or None


def _hace_falta(valor, que: str):
    if valor is None:
        raise DatoNoValido(f"La factura electrónica está incompleta: no trae {que}. Pide que te la manden otra vez.")
    return valor


def _num(e: Element | None, ruta: str) -> Decimal | None:
    valor = _txt(e, ruta)
    if valor is None:
        return None
    if not _NUMERO.fullmatch(valor):
        raise DatoNoValido(f"La factura electrónica trae un número que no se entiende («{valor[:30]}»).")
    numero = Decimal(valor)
    if abs(numero) > 10**12:
        raise DatoNoValido(f"La factura electrónica trae un número que no se entiende («{valor[:30]}»).")
    return numero


def _euros(e: Element | None, ruta: str) -> Decimal | None:
    """En euros con dos decimales: Facturae admite hasta ocho."""
    valor = _num(e, ruta)
    return None if valor is None else valor.quantize(Decimal("0.01"), ROUND_HALF_UP)


def _cent(x: Decimal | None) -> int | None:
    return None if x is None else int(x * 100)


def _dia(e: Element | None, ruta: str) -> date | None:
    valor = _txt(e, ruta)
    if valor is None:
        return None
    if not re.fullmatch(r"\d{4}-\d\d-\d\d(Z|[+-]\d\d:\d\d)?", valor):
        raise DatoNoValido(f"La factura electrónica trae una fecha que no se entiende («{valor[:30]}»).")
    try:
        return date.fromisoformat(valor[:10])
    except ValueError:
        raise DatoNoValido(f"La factura electrónica trae una fecha que no existe («{valor[:10]}»).") from None


def nif(valor: str | None) -> str | None:
    """Sin espacios ni guiones, y sin el «ES» del NIF intracomunitario cuando detrás va un NIF español (nueve)."""
    limpio = re.sub(r"[\s.\-]", "", valor or "").upper()
    return (limpio[2:] if re.fullmatch(r"ES[A-Z0-9]{9}", limpio) else limpio) or None


def _es(x: Decimal) -> str:
    """Un número como se escribe aquí: 1.234,50."""
    return f"{x:,f}".translate(str.maketrans(",.", ".,"))


def _pct(x: Decimal) -> str:
    entero = x.quantize(Decimal(1)) if x == x.to_integral_value() else x.normalize()
    return f"{entero:f}".replace(".", ",") + " %"


def _iva(filas: list[tuple[Decimal, Decimal, Decimal | None]], avisos: list[str]) -> list[dict]:
    """Junta las bases del mismo tipo: así las pide el gasto. Lo que no se pueda apuntar se dice y se queda fuera."""
    suma: dict[Decimal, list[Decimal]] = {}
    for tipo, base, cuota in filas:
        if cuota is None:
            cuota = (base * tipo / 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
        x = suma.setdefault(tipo, [Decimal(0), Decimal(0)])
        x[0] += base
        x[1] += cuota
    salida = []
    for tipo, (base, cuota) in suma.items():
        if not base and not cuota:
            continue
        if base <= 0 or cuota < 0:
            avisos.append(f"La base al {_pct(tipo)} no es mayor que cero ({_es(base)} €): un abono no se apunta como"
                          " gasto. Pregúntale a tu gestoría.")
        elif tipo != tipo.quantize(Decimal("0.01")) or not 0 <= tipo <= 100 or base > 1_000_000 or cuota > 1_000_000:
            avisos.append(f"Lleva una base al {_pct(tipo)} de {_es(base)} € que el programa no puede rellenar: mírala.")
        else:
            salida.append({"tipo": tipo.quantize(Decimal("0.01")), "base": base, "cuota": cuota})
    return salida


def _a_pagar(total: Decimal, pide: Decimal | None, avisos: list[str], por: list[str]) -> None:
    if pide is not None and pide != total:
        avisos.append(f"El total es {_es(total)} € y pide pagar {_es(pide)} €"
                      + (f" ({', '.join(por)})" if por else "") + ": míralo antes de pagar.")
    elif pide is None and por:
        avisos.append(f"Lleva {', '.join(por)} y no dice cuánto queda por pagar: míralo antes de pagar.")


def _numero(numero: str, avisos: list[str]) -> str | None:
    """El número, si cabe entero: cortado, dos facturas distintas parecerían la misma."""
    if len(numero) <= MAX_NUMERO:
        return numero
    avisos.append(f"El número de la factura es más largo de lo que cabe ({numero[:80]}): escríbelo tú, abreviado.")
    return None


def _sin_iva(motivos: list[str], avisos: list[str]) -> None:
    avisos.append("Una parte va sin IVA" + (f": «{motivos[0][:160]}»." if motivos else " y no dice por qué: míralo."))


def _cerrar(formato: str, avisos: list[str], *, emisor: tuple, cliente: tuple, numero: str, fecha: date,
            operacion: date | None, vencimiento: date | None, moneda: str, iva: list[dict], retencion: Decimal | None,
            total: Decimal, pide: Decimal | None, lineas: list[dict], ajustes: list[dict], impuestos: list[dict],
            notas: list[str], firmada: bool) -> Leida:
    if vencimiento and vencimiento < fecha:
        avisos.append("El vencimiento que trae es anterior a la factura: no se ha copiado.")
        vencimiento = None
    if moneda != "EUR":
        avisos.append(f"Está en otra moneda ({moneda}): los importes no se copian. Pregúntale a tu gestoría a qué"
                      " cambio va.")
        iva, retencion = [], None
    if total < 0:
        avisos.append("El total es negativo: es un abono y no se apunta como gasto. Pregúntale a tu gestoría.")
    cabe = moneda == "EUR" and 0 <= total <= 1_000_000
    concepto = lineas[0]["texto"] if lineas else None
    datos = {"proveedor": emisor[0][:120], "nif": emisor[1] and emisor[1][:30],
             "numero": _numero(numero, avisos), "fecha": fecha,
             "vencimiento": vencimiento, "iva": iva[:4], "retencion": retencion, "total": total if cabe else None,
             "fecha_operacion": operacion if operacion != fecha else None, "concepto": concepto and concepto[:200]}
    papel = {"formato": formato, "firmada": firmada, "moneda": moneda,
             "emisor": {"nombre": emisor[0], "nif": emisor[1]}, "cliente": {"nombre": cliente[0], "nif": cliente[1]},
             "numero": numero, "fecha": fecha.isoformat(), "vencimiento": vencimiento and vencimiento.isoformat(),
             "lineas": lineas[:MAX_LINEAS], "mas_lineas": max(0, len(lineas) - MAX_LINEAS),
             "ajustes": [x for x in ajustes if x["importe_cent"]], "impuestos": impuestos, "notas": notas[:10],
             "total_cent": _cent(total), "a_pagar_cent": _cent(pide)}
    return Leida(formato, datos, papel, avisos)


# --- Facturae ------------------------------------------------------------------------------------------------------

def _parte_facturae(parte: Element | None, quien: str) -> tuple[str, str | None]:
    trozos = (_txt(parte, f"Individual/{x}") for x in ("Name", "FirstSurname", "SecondSurname"))
    persona = " ".join(x for x in trozos if x)
    nombre = _txt(parte, "LegalEntity/CorporateName") or persona or None
    return _hace_falta(nombre, f"el nombre {quien}"), nif(_txt(parte, "TaxIdentification/TaxIdentificationNumber"))


def _facturae(raiz: Element, formato: str) -> Leida:
    facturas = raiz.findall("Invoices/Invoice")
    if len(facturas) != 1:
        raise DatoNoValido(f"Ese archivo trae {len(facturas)} facturas juntas y cada una se apunta por separado: pide"
                           " que te las manden de una en una." if facturas else
                           "La factura electrónica está incompleta: no trae ninguna factura dentro.")
    f, avisos = facturas[0], []
    cabeza, emision, totales = f.find("InvoiceHeader"), f.find("InvoiceIssueData"), f.find("InvoiceTotals")
    serie, numero = _txt(cabeza, "InvoiceSeriesCode"), _hace_falta(_txt(cabeza, "InvoiceNumber"), "el número")
    if serie:  # dos campos de hasta 20: con el guion, uno de más
        numero = f"{serie}-{numero}" if len(serie + numero) < MAX_NUMERO else serie + numero
    clase = _txt(cabeza, "InvoiceClass") or ""
    if clase in ("OR", "CR"):
        de = _txt(cabeza, "Corrective/InvoiceNumber")
        avisos.append("Es una rectificativa" + (f" de la factura {de}" if de else "") + ": mira si sustituye a una que"
                      " ya tenías apuntada.")
    if clase in ("CO", "CR", "CC"):
        avisos.append("Es una copia: mira que no esté ya apuntada.")
    if raiz.find("FileHeader/FactoringAssignmentData") is not None:
        avisos.append("El cobro está cedido a otra empresa (factoring): mira a quién hay que pagar antes de hacerlo.")
    notas = _textos(f, "LegalLiterals/LegalReference", "AdditionalData/InvoiceAdditionalInformation")
    motivos = _textos(f, "Items/InvoiceLine/SpecialTaxableEvent/SpecialTaxableEventReason") + notas
    filas, impuestos = [], []
    for t in _pocos(f.findall("TaxesOutputs/Tax")):
        codigo = _txt(t, "TaxTypeCode") or "?"
        nombre = _IMPUESTOS.get(codigo, f"otro impuesto (código {codigo})")
        tipo = _hace_falta(_num(t, "TaxRate"), "el tipo de un impuesto")
        base = _hace_falta(_euros(t, "TaxableBase/TotalAmount"), "la base de un impuesto")
        cuota, recargo = _euros(t, "TaxAmount/TotalAmount"), _euros(t, "EquivalenceSurchargeAmount/TotalAmount")
        impuestos.append({"nombre": nombre, "tipo": _pct(tipo), "base_cent": _cent(base), "cuota_cent": _cent(cuota)})
        if codigo != "01":
            avisos.append(f"Lleva {nombre}, que no es IVA y este programa no lo apunta: pregúntale a tu gestoría.")
            continue
        filas.append((tipo, base, cuota))
        if not tipo and base:
            _sin_iva(motivos, avisos)
        if recargo:
            impuestos.append({"nombre": "Recargo de equivalencia", "tipo": "", "base_cent": None,
                              "cuota_cent": _cent(recargo)})
            avisos.append(f"Lleva recargo de equivalencia ({_es(recargo)} €), que este programa no apunta: no va a"
                          " cuadrar. Pregúntale a tu gestoría.")
    iva = _iva(filas, avisos)
    retenidas = _pocos(f.findall("TaxesWithheld/Tax"))
    retencion, retenido = None, Decimal(0)
    toda = sum((x["base"] for x in iva), Decimal(0))
    for t in retenidas:
        codigo, tipo = _txt(t, "TaxTypeCode") or "?", _hace_falta(_num(t, "TaxRate"), "el tipo de la retención")
        base = _hace_falta(_euros(t, "TaxableBase/TotalAmount"), "la base de la retención")
        cuota = _euros(t, "TaxAmount/TotalAmount")
        impuestos.append({"nombre": f"Retención de {_IMPUESTOS.get(codigo, f'otro impuesto (código {codigo})')}",
                          "tipo": _pct(tipo), "base_cent": _cent(base), "cuota_cent": None if cuota is None
                          else -_cent(cuota)})
        if not tipo and not cuota:
            continue
        if len(retenidas) > 1 or codigo != "04" or not 0 <= tipo <= 50 or tipo != tipo.quantize(Decimal("0.01")):
            avisos.append("Lleva una retención que el programa no sabe copiar: escríbela tú mirando la factura.")
        elif abs((cuota if cuota is not None else base * tipo / 100) - toda * tipo / 100) * 100 > MARGEN_CENT:
            avisos.append(f"La retención del {_pct(tipo)} no va sobre toda la base: el programa solo admite que vaya"
                          " sobre toda. Pregúntale a tu gestoría.")
        else:
            retencion, retenido = tipo.quantize(Decimal("0.01")), cuota if cuota is not None else base * tipo / 100
    total = _hace_falta(_euros(totales, "InvoiceTotal"), "el total")  # ya sin la retención, según el esquema
    if retencion and abs(toda + sum(x["cuota"] for x in iva) - retenido - total) * 100 > MARGEN_CENT:
        avisos.append("El total no cuadra con la retención que dice llevar: mira si te la han restado.")
    por = [t for t, ruta in (("anticipos", "PaymentsOnAccount"), ("subvenciones", "Subsidies"),
                             ("gastos suplidos", "ReimbursableExpenses"), ("una garantía retenida", "AmountsWithheld"),
                             ("gastos financieros", "TotalFinancialExpenses"), ("pago en especie", "PaymentInKind"))
           if totales.find(ruta) is not None]
    pide = _euros(totales, "TotalExecutableAmount")
    _a_pagar(total, pide, avisos, por)
    plazos = sorted(filter(None, (_dia(x, "InstallmentDueDate") for x in f.findall("PaymentDetails/Installment"))))
    if len(set(plazos)) > 1:
        avisos.append(f"Se paga en {len(plazos)} plazos: se ha puesto el primero.")
    fecha = _hace_falta(_dia(emision, "IssueDate"), "la fecha")
    ajustes = [{"nombre": "Descuentos", "importe_cent": -(_cent(_euros(totales, "TotalGeneralDiscounts")) or 0)},
               {"nombre": "Cargos", "importe_cent": _cent(_euros(totales, "TotalGeneralSurcharges")) or 0}]
    lineas = [{"texto": _txt(x, "ItemDescription") or "Sin descripción", "cantidad": _cantidad(_num(x, "Quantity")),
               "importe_cent": _cent(_euros(x, "GrossAmount"))} for x in f.findall("Items/InvoiceLine")]
    return _cerrar(formato, avisos, emisor=_parte_facturae(raiz.find("Parties/SellerParty"), "de quien la emite"),
                   cliente=_parte_facturae(raiz.find("Parties/BuyerParty"), "del cliente"), numero=numero,
                   fecha=fecha, operacion=_dia(emision, "OperationDate"),
                   vencimiento=next((x for x in plazos if x >= fecha), plazos[0] if plazos else None),
                   moneda=_hace_falta(_txt(emision, "InvoiceCurrencyCode", 3), "la moneda"), iva=iva,
                   retencion=retencion, total=total, pide=pide, lineas=lineas, ajustes=ajustes,
                   impuestos=impuestos, notas=notas, firmada=raiz.find(_FIRMA) is not None)


def _textos(e: Element, *rutas: str) -> list[str]:
    """Los textos de esos sitios, sin repetir."""
    todos = (" ".join((x.text or "").split())[:300] for ruta in rutas for x in e.findall(ruta, _NS))
    return list(dict.fromkeys("".join(c for c in t if c.isprintable()) for t in todos if t))


def _pocos(impuestos: list[Element]) -> list[Element]:
    if len(impuestos) > MAX_IMPUESTOS:
        raise DatoNoValido("La factura electrónica trae demasiados impuestos para leerla: pide también su PDF.")
    return impuestos


def _cantidad(x: Decimal | None) -> str | None:
    return None if x is None else _pct(x)[:-2]


# --- UBL -----------------------------------------------------------------------------------------------------------

def _parte_ubl(raiz: Element, quien: str, texto: str) -> tuple[str, str | None]:
    p = raiz.find(f"a:{quien}/a:Party", _NS)
    nombre = _txt(p, "a:PartyLegalEntity/b:RegistrationName") or _txt(p, "a:PartyName/b:Name")
    # Puede haber dos identificadores fiscales: el del IVA es el que dice «VAT».
    suyos = [] if p is None else p.findall("a:PartyTaxScheme", _NS)
    del_iva = next((x for x in suyos if _txt(x, "a:TaxScheme/b:ID") == "VAT"), None)
    return _hace_falta(nombre, f"el nombre {texto}"), nif(_txt(del_iva, "b:CompanyID")
                                                         or _txt(p, "a:PartyLegalEntity/b:CompanyID"))


def _ubl(raiz: Element) -> Leida:
    avisos: list[str] = []
    tipo_doc = _txt(raiz, "b:InvoiceTypeCode")
    if tipo_doc != "380":  # el único código leído en la fuente; de los demás no se dice qué son
        avisos.append(f"No es una factura corriente (código {tipo_doc or 'sin poner'}): mira qué es antes de"
                      " apuntarla.")
    if (otra := _txt(raiz, "a:BillingReference/a:InvoiceDocumentReference/b:ID", 60)):
        avisos.append(f"Se refiere a otra factura anterior, la {otra}: mira si la corrige.")
    filas, impuestos = [], []
    # Con dos monedas hay dos TaxTotal, y solo uno trae el desglose.
    for t in _pocos(raiz.findall("a:TaxTotal/a:TaxSubtotal", _NS)):
        cat = t.find("a:TaxCategory", _NS)
        codigo, esquema = _txt(cat, "b:ID", 10), _txt(cat, "a:TaxScheme/b:ID", 20)
        tipo = _num(cat, "b:Percent") or Decimal(0)
        base = _hace_falta(_euros(t, "b:TaxableAmount"), "la base de un impuesto")
        cuota = _hace_falta(_euros(t, "b:TaxAmount"), "la cuota de un impuesto")
        impuestos.append({"nombre": "IVA" if esquema == "VAT" else f"Impuesto {esquema or 'sin nombre'}",
                          "tipo": _pct(tipo), "base_cent": _cent(base), "cuota_cent": _cent(cuota)})
        if esquema != "VAT":
            avisos.append(f"Lleva un impuesto que no es IVA ({esquema or 'sin nombre'}) y este programa no lo apunta:"
                          " pregúntale a tu gestoría.")
            continue
        if codigo != "S" and tipo:
            avisos.append(f"El impuesto lleva el código «{codigo or '?'}», que no es el corriente, y no se ha copiado:"
                          " mira en la factura si es IVA.")
            continue
        if not tipo and base:
            _sin_iva(_textos(cat, "b:TaxExemptionReason"), avisos)
        filas.append((tipo, base, cuota))
    if raiz.find("a:WithholdingTaxTotal", _NS) is not None:
        avisos.append("Parece que lleva una retención, y el programa no sabe copiarla de este formato: escríbela tú"
                      " mirando la factura.")
    totales = raiz.find("a:LegalMonetaryTotal", _NS)
    total = _hace_falta(_euros(totales, "b:TaxInclusiveAmount"), "el total")
    pide = _euros(totales, "b:PayableAmount")
    _a_pagar(total, pide, avisos, ["hay algo pagado por adelantado"] if _euros(totales, "b:PrepaidAmount") else [])
    ajustes = [{"nombre": "Descuentos", "importe_cent": -(_cent(_euros(totales, "b:AllowanceTotalAmount")) or 0)},
               {"nombre": "Cargos", "importe_cent": _cent(_euros(totales, "b:ChargeTotalAmount")) or 0}]
    lineas = [{"texto": _txt(x, "a:Item/b:Name") or "Sin descripción", "cantidad": _cantidad(
        _num(x, "b:InvoicedQuantity")), "importe_cent": _cent(_euros(x, "b:LineExtensionAmount"))}
        for x in raiz.findall("a:InvoiceLine", _NS)]
    return _cerrar("UBL 2.1", avisos, emisor=_parte_ubl(raiz, "AccountingSupplierParty", "de quien la emite"),
                   cliente=_parte_ubl(raiz, "AccountingCustomerParty", "del cliente"),
                   numero=_hace_falta(_txt(raiz, "b:ID"), "el número"),
                   fecha=_hace_falta(_dia(raiz, "b:IssueDate"), "la fecha"), operacion=_dia(raiz, "b:TaxPointDate"),
                   vencimiento=_dia(raiz, "b:DueDate"),
                   moneda=_hace_falta(_txt(raiz, "b:DocumentCurrencyCode", 3), "la moneda"), iva=_iva(filas, avisos),
                   retencion=None, total=total, pide=pide, lineas=lineas, ajustes=ajustes,
                   impuestos=impuestos, notas=_textos(raiz, "b:Note"), firmada=raiz.find(f".//{_FIRMA}") is not None)


def leer(contenido: bytes) -> Leida:
    """La factura que trae el archivo. Si no es una de las que lee, o le falta algo obligatorio, `DatoNoValido`."""
    try:
        return _leer(_arbol(contenido))
    except (ArithmeticError, ValueError, RecursionError) as e:  # un archivo raro no puede parar a los demás
        if isinstance(e, DatoNoValido):
            raise
        raise DatoNoValido("Ese XML no se puede leer: pide que te lo manden otra vez, o su PDF.") from None


def _leer(raiz: Element) -> Leida:
    ns, _, nombre = raiz.tag.rpartition("}")
    ns = ns.removeprefix("{")
    if nombre == "Facturae" and ns in FACTURAE:
        return _facturae(raiz, FACTURAE[ns])
    if nombre == "Invoice" and ns == UBL:
        return _ubl(raiz)
    if nombre == "CreditNote" and ns.startswith(_UBL):
        raise DatoNoValido("Es un abono electrónico (CreditNote), no una factura: un abono no se apunta como gasto."
                           " Guárdalo para tu gestoría.")
    if nombre == "Facturae":
        raise DatoNoValido("Es una factura electrónica Facturae de una versión que el programa no lee (lee la 3.2, la"
                           " 3.2.1 y la 3.2.2): pide también su PDF.")
    raise DatoNoValido(NO_ES)
