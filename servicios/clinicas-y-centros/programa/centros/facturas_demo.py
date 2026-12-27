"""Demo de Facturas de proveedores suelto (perfil `facturas`, E3): una tienda inventada con tres meses de gastos y una
bandeja con un caso de cada: dos facturas electrónicas que se leen solas (una, con retención), otra que no va a su
nombre, una foto y un PDF para copiar a mano. Todo inventado; los NIF no son válidos a propósito.
"""

from __future__ import annotations

import base64
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from . import facturas_recibidas, gestion_cuentas, gestion_gasto, perfiles
from .gestion_demo import _papel

NOMBRE, NIF = "Papelería Ejemplo (inventada)", "B20000001"
EQUIPO = [
    {"nombre": "Nuria Inventada", "rol": "admin", "pin": "4821", "tiene_agenda": False},
    {"nombre": "Óscar Inventado", "rol": "recepcion", "pin": "5937", "tiene_agenda": False},
    {"nombre": "Pilar Inventada", "rol": "profesional", "pin": "7264", "tiene_agenda": False},
]
# (días atrás, proveedor, NIF, número, categoría, concepto, [(IVA, base)], retención, días hasta vencer, justificante,
#  cuánto está pagado: todo, la mitad o nada)
GASTOS = [
    (88, "Distribuidora de Papel Inventada", "B20000011", "D-2201", "material", "Papel y cuadernos",
     [(2100, 128450)], 0, 30, True, 1),
    (80, "Local Ficticio SL", "B20000012", "L-10", "alquiler", "Alquiler del local", [(2100, 95000)], 1900, 5, True, 1),
    (61, "Editorial de Ejemplo", "A20000013", "E-5510", "material", "Libros de texto", [(400, 212600)], 0, 30, True, 1),
    (50, "Local Ficticio SL", "B20000012", "L-11", "alquiler", "Alquiler del local", [(2100, 95000)], 1900, 5, True, 1),
    (42, "Luz Inventada", "A20000014", "7781-02", "suministros", "Electricidad", [(2100, 14320)], 0, 0, True, 1),
    (36, "Seguros Ficticios", "A10000002", "P-90311", "seguros", "Seguro del local", [(0, 41200)], 0, 0, True, 1),
    (29, "Distribuidora de Papel Inventada", "B20000011", "D-2318", "material", "Material de oficina",
     [(2100, 86390)], 0, 30, True, 0.5),
    (20, "Local Ficticio SL", "B20000012", "L-12", "alquiler", "Alquiler del local", [(2100, 95000)], 1900, 5, True, 1),
    (15, "Transportes de Ejemplo", "B20000015", None, "otros", "Portes", [(2100, 3800)], 0, 0, False, 1),
    (10, "Limpiezas Inventadas", "B20000016", "118", "otros", "Limpieza del mes", [(2100, 18000)], 0, 12, True, 0),
    (4, "Editorial de Ejemplo", "A20000013", "E-5702", "material", "Agendas y calendarios",
     [(2100, 32400), (400, 9800)], 0, 30, True, 0),
]


def _d(cent: int) -> str:
    return f"{cent // 100}.{cent % 100:02d}"


def _facturae(emisor: str, serie: str, numero: str, dia: date, vence: date, lineas: list[tuple[str, int, int]],
              nif_cliente: str = NIF, cliente: str = NOMBRE, retencion: int = 0) -> bytes:
    """Una factura Facturae 3.2.2 de mentira, con los campos obligatorios del esquema. `emisor` va ya en XML."""
    por_tipo: dict[int, int] = {}
    for _, bp, base in lineas:
        por_tipo[bp] = por_tipo.get(bp, 0) + base
    base, cuota = sum(por_tipo.values()), sum(b * bp // 10000 for bp, b in por_tipo.items())
    retenido = base * retencion // 10000
    total = _d(base + cuota - retenido)

    def impuesto(bp: int, b: int, codigo: str = "01") -> str:
        return (f"<Tax><TaxTypeCode>{codigo}</TaxTypeCode><TaxRate>{_d(bp)}</TaxRate><TaxableBase><TotalAmount>{_d(b)}"
                f"</TotalAmount></TaxableBase><TaxAmount><TotalAmount>{_d(b * bp // 10000)}</TotalAmount></TaxAmount>"
                "</Tax>")

    direccion = ("<AddressInSpain><Address>Calle Inventada 1</Address><PostCode>28000</PostCode><Town>Demo</Town>"
                 "<Province>Demo</Province><CountryCode>ESP</CountryCode></AddressInSpain>")
    texto = f"""<?xml version="1.0" encoding="UTF-8"?>
<fe:Facturae xmlns:fe="http://www.facturae.gob.es/formato/Versiones/Facturaev3_2_2.xml">
<FileHeader><SchemaVersion>3.2.2</SchemaVersion><Modality>I</Modality><InvoiceIssuerType>EM</InvoiceIssuerType>
<Batch><BatchIdentifier>{serie}{numero}</BatchIdentifier><InvoicesCount>1</InvoicesCount>
<TotalInvoicesAmount><TotalAmount>{total}</TotalAmount></TotalInvoicesAmount>
<TotalOutstandingAmount><TotalAmount>{total}</TotalAmount></TotalOutstandingAmount>
<TotalExecutableAmount><TotalAmount>{total}</TotalAmount></TotalExecutableAmount>
<InvoiceCurrencyCode>EUR</InvoiceCurrencyCode></Batch></FileHeader>
<Parties><SellerParty>{emisor.replace("[DIRECCION]", direccion)}</SellerParty>
<BuyerParty><TaxIdentification><PersonTypeCode>J</PersonTypeCode><ResidenceTypeCode>R</ResidenceTypeCode>
<TaxIdentificationNumber>{nif_cliente}</TaxIdentificationNumber></TaxIdentification>
<LegalEntity><CorporateName>{cliente}</CorporateName>{direccion}</LegalEntity></BuyerParty></Parties>
<Invoices><Invoice><InvoiceHeader><InvoiceNumber>{numero}</InvoiceNumber><InvoiceSeriesCode>{serie}</InvoiceSeriesCode>
<InvoiceDocumentType>FC</InvoiceDocumentType><InvoiceClass>OO</InvoiceClass></InvoiceHeader>
<InvoiceIssueData><IssueDate>{dia}</IssueDate><InvoiceCurrencyCode>EUR</InvoiceCurrencyCode>
<TaxCurrencyCode>EUR</TaxCurrencyCode><LanguageName>es</LanguageName></InvoiceIssueData>
<TaxesOutputs>{"".join(impuesto(bp, b) for bp, b in por_tipo.items())}</TaxesOutputs>
{f"<TaxesWithheld>{impuesto(retencion, base, '04')}</TaxesWithheld>" if retencion else ""}
<InvoiceTotals><TotalGrossAmount>{_d(base)}</TotalGrossAmount>
<TotalGrossAmountBeforeTaxes>{_d(base)}</TotalGrossAmountBeforeTaxes><TotalTaxOutputs>{_d(cuota)}</TotalTaxOutputs>
<TotalTaxesWithheld>{_d(retenido)}</TotalTaxesWithheld><InvoiceTotal>{total}</InvoiceTotal>
<TotalOutstandingAmount>{total}</TotalOutstandingAmount><TotalExecutableAmount>{total}</TotalExecutableAmount>
</InvoiceTotals><Items>{"".join(
        f"<InvoiceLine><ItemDescription>{t}</ItemDescription><Quantity>1</Quantity>"
        f"<UnitPriceWithoutTax>{_d(b)}</UnitPriceWithoutTax><TotalCost>{_d(b)}</TotalCost><GrossAmount>{_d(b)}"
        f"</GrossAmount><TaxesOutputs>{impuesto(bp, b)}</TaxesOutputs></InvoiceLine>" for t, bp, b in lineas)}</Items>
<PaymentDetails><Installment><InstallmentDueDate>{vence}</InstallmentDueDate><InstallmentAmount>{total}
</InstallmentAmount><PaymentMeans>04</PaymentMeans></Installment></PaymentDetails></Invoice></Invoices></fe:Facturae>"""
    return texto.encode("utf-8")


def _empresa(nombre: str, nif: str) -> str:
    return (f"<TaxIdentification><PersonTypeCode>J</PersonTypeCode><ResidenceTypeCode>R</ResidenceTypeCode>"
            f"<TaxIdentificationNumber>{nif}</TaxIdentificationNumber></TaxIdentification><LegalEntity><CorporateName>"
            f"{nombre}</CorporateName>[DIRECCION]</LegalEntity>")


def _persona(nombre: str, apellido: str, nif: str) -> str:
    return (f"<TaxIdentification><PersonTypeCode>F</PersonTypeCode><ResidenceTypeCode>R</ResidenceTypeCode>"
            f"<TaxIdentificationNumber>{nif}</TaxIdentificationNumber></TaxIdentification><Individual><Name>{nombre}"
            f"</Name><FirstSurname>{apellido}</FirstSurname>[DIRECCION]</Individual>")


def _bandeja(conn: sqlite3.Connection, persona: int, ahora: datetime, carpeta: Path) -> None:
    hoy, papel = ahora.date(), Path(__file__).parent / "demo_recibida_2.png"
    ayer, mes = hoy - timedelta(days=1), hoy + timedelta(days=30)
    documentos = [
        ("factura-D-2405.xml", _facturae(
            _empresa("Distribuidora de Papel Inventada", "B20000011"), "D", "2405", ayer, mes,
            [("Papel A4, 40 cajas", 2100, 74800), ("Cuadernos, 200 unidades", 2100, 31000),
             ("Libros de lectura", 400, 26500)])),
        ("rosa-inventada-diseno.xml", _facturae(
            _persona("Rosa", "Inventada", "00000003A"), "2", "31", ayer, hoy + timedelta(days=15),
            [("Diseño del catálogo", 2100, 60000)], retencion=1500)),
        ("factura-T-88.xml", _facturae(
            _empresa("Toldos de Ejemplo", "B20000017"), "T", "88", ayer, mes, [("Toldo nuevo", 2100, 54000)],
            nif_cliente="B20000099", cliente="Librería de al Lado (inventada)")),
        ("foto-ferreteria.png", papel.read_bytes()),
        ("imprenta-tarjetas.pdf", base64.b64decode(_papel("Imprenta Inventada", "I-88"))),
    ]
    for nombre, contenido in documentos:
        facturas_recibidas.subir(conn, carpeta, base64.b64encode(contenido).decode("ascii"), nombre, persona, ahora)


def crear(conn: sqlite3.Connection, ahora: datetime, carpeta: Path | None = None) -> dict:
    ahora = ahora.replace(second=0, microsecond=0)
    perfiles.iniciar_centro(conn, "facturas", NOMBRE, [perfiles.PersonaAlta(**p) for p in EQUIPO])
    facturas_recibidas.mi_negocio(conn, NOMBRE, NIF)
    persona = conn.execute("SELECT id FROM persona WHERE rol = 'recepcion'").fetchone()[0]
    for dias, proveedor, nif, numero, categoria, concepto, iva, retencion, plazo, papel, pagado in GASTOS:
        cuando = ahora - timedelta(days=dias)
        dia = cuando.date()
        gid = gestion_gasto.apuntar(
            conn, persona, proveedor, dia.isoformat(), categoria, [{"tipo_bp": t, "base_cent": b} for t, b in iva],
            nif=nif, numero=numero, concepto=concepto, retencion_bp=retencion, carpeta=carpeta, momento=cuando,
            vencimiento=(dia + timedelta(days=plazo)).isoformat(),
            adjunto_base64=_papel(proveedor, numero) if papel and carpeta else None)
        if pagado:
            total = gestion_gasto.ver(conn, gid)["a_pagar_cent"]
            gestion_cuentas.pagar(conn, gid, persona, dia.isoformat(), round(total * pagado), "transferencia",
                                  momento=cuando)
    if carpeta:
        _bandeja(conn, persona, ahora, carpeta)
    return {"sector": "facturas", "dia": ahora.date().isoformat(), "clientes": 0, "citas": 0,
            "equipo": [(p["nombre"], p["rol"], p["pin"]) for p in EQUIPO]}
