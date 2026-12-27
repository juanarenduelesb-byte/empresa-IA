"""E3 (25/12/2026): leer una factura electrónica sin IA y el programa suelto de Facturas (FA5 y FA6; D-067).

Los archivos se escriben aquí a mano siguiendo la estructura leída en `facturas/normativa.md`; no salen del generador de
la demo. Se comprueba que lo que trae cada formato llega al formulario al céntimo; que lo que el programa no sabe
apuntar lo dice en vez de callarlo; que un archivo malicioso no entra; que nada se apunta sin una persona; y que el
programa suelto no enseña ni abre nada más que facturas, gastos y pagos. Todo inventado.
"""

import base64
import io
import os
import random
import zipfile
from datetime import date, datetime
from decimal import Decimal

import pytest
from centros import app as app_mod
from centros import db, demo, perfiles
from centros import factura_electronica as fe
from centros import facturas_recibidas as fr
from centros import gestion_gasto as gg
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient
from recorrido_rutas import AHORA as AHORA_RECORRIDO
from recorrido_rutas import ROLES, Recorrido
from test_permisos_rutas import tabla

AHORA = datetime(2027, 1, 20, 9, 0)
NS322 = "http://www.facturae.gob.es/formato/Versiones/Facturaev3_2_2.xml"
MIO = "B20000001"


def _impuesto(codigo, tipo, base, cuota, extra=""):
    return (f"<Tax><TaxTypeCode>{codigo}</TaxTypeCode><TaxRate>{tipo}</TaxRate><TaxableBase><TotalAmount>{base}"
            f"</TotalAmount></TaxableBase><TaxAmount><TotalAmount>{cuota}</TotalAmount></TaxAmount>{extra}</Tax>")


def facturae(ns=NS322, clase="OO", cabeza="", repercutidos=None, retenidos="", total="1060.00", pide=None, moneda="EUR",
             plazos=("2027-02-10",), extra_totales="", nif=MIO, veces=1, operacion="", final=""):
    repercutidos = repercutidos if repercutidos is not None else _impuesto("01", "21.00", "1000.00", "210.00")
    pagos = "".join(f"<Installment><InstallmentDueDate>{x}</InstallmentDueDate><InstallmentAmount>1.00"
                    "</InstallmentAmount><PaymentMeans>04</PaymentMeans></Installment>" for x in plazos)
    una = f"""<Invoice><InvoiceHeader><InvoiceNumber>31</InvoiceNumber><InvoiceSeriesCode>A</InvoiceSeriesCode>
      <InvoiceDocumentType>FC</InvoiceDocumentType><InvoiceClass>{clase}</InvoiceClass>{cabeza}</InvoiceHeader>
      <InvoiceIssueData><IssueDate>2027-01-11</IssueDate>{operacion}<InvoiceCurrencyCode>{moneda}</InvoiceCurrencyCode>
      <TaxCurrencyCode>EUR</TaxCurrencyCode><LanguageName>es</LanguageName></InvoiceIssueData>
      <TaxesOutputs>{repercutidos}</TaxesOutputs>{retenidos}
      <InvoiceTotals><InvoiceTotal>{total}</InvoiceTotal>{extra_totales}
      <TotalExecutableAmount>{pide or total}</TotalExecutableAmount></InvoiceTotals>
      <Items><InvoiceLine><ItemDescription>Diseño  del
      catálogo</ItemDescription><Quantity>2.0</Quantity><GrossAmount>1000.000000</GrossAmount></InvoiceLine></Items>
      <PaymentDetails>{pagos}</PaymentDetails></Invoice>"""
    return f"""<?xml version="1.0" encoding="UTF-8"?><fe:Facturae xmlns:fe="{ns}"><FileHeader/>
      <Parties><SellerParty><TaxIdentification><PersonTypeCode>F</PersonTypeCode><TaxIdentificationNumber>ES00000003A
      </TaxIdentificationNumber></TaxIdentification><Individual><Name>Rosa</Name><FirstSurname>Inventada</FirstSurname>
      <SecondSurname>Ficticia</SecondSurname></Individual></SellerParty>
      <BuyerParty><TaxIdentification><TaxIdentificationNumber>{nif}</TaxIdentificationNumber></TaxIdentification>
      <LegalEntity><CorporateName>Papelería Ejemplo</CorporateName></LegalEntity></BuyerParty></Parties>
      <Invoices>{una * veces}</Invoices>{final}</fe:Facturae>""".encode()


IRPF = f"<TaxesWithheld>{_impuesto('04', '15.00', '1000.00', '150.00')}</TaxesWithheld>"


def ubl(tipo="380", subtotales=None, total="133.10", pide=None, extra="", moneda="EUR", antes="", totales=""):
    subtotales = subtotales if subtotales is not None else _sub("S", "21", "110.00", "23.10")
    b, a = "urn:oasis:names:specification:ubl:schema:xsd:", "CommonAggregateComponents-2"
    return f"""<Invoice xmlns="{b}Invoice-2" xmlns:cac="{b}{a}" xmlns:cbc="{b}CommonBasicComponents-2">
      <cbc:ID>F/2027-9</cbc:ID><cbc:IssueDate>2027-01-12</cbc:IssueDate><cbc:DueDate>2027-02-11</cbc:DueDate>
      <cbc:InvoiceTypeCode>{tipo}</cbc:InvoiceTypeCode><cbc:DocumentCurrencyCode>{moneda}</cbc:DocumentCurrencyCode>
      {antes}<cac:AccountingSupplierParty><cac:Party><cac:PartyName><cbc:Name>Marca Comercial</cbc:Name></cac:PartyName>
      <cac:PartyTaxScheme><cbc:CompanyID>OTRO-1</cbc:CompanyID><cac:TaxScheme><cbc:ID>TAX</cbc:ID></cac:TaxScheme>
      </cac:PartyTaxScheme><cac:PartyTaxScheme><cbc:CompanyID>ESB30000001</cbc:CompanyID><cac:TaxScheme>
      <cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:PartyTaxScheme><cac:PartyLegalEntity><cbc:RegistrationName>Suministros
      Inventados SL</cbc:RegistrationName></cac:PartyLegalEntity></cac:Party></cac:AccountingSupplierParty>
      <cac:AccountingCustomerParty><cac:Party><cac:PartyLegalEntity><cbc:RegistrationName>Papelería Ejemplo
      </cbc:RegistrationName><cbc:CompanyID>{MIO}</cbc:CompanyID></cac:PartyLegalEntity></cac:Party>
      </cac:AccountingCustomerParty><cac:TaxTotal><cbc:TaxAmount currencyID="EUR">23.10</cbc:TaxAmount>{subtotales}
      </cac:TaxTotal>{extra}<cac:LegalMonetaryTotal><cbc:TaxInclusiveAmount currencyID="EUR">{total}
      </cbc:TaxInclusiveAmount>{totales}<cbc:PayableAmount currencyID="EUR">{pide or total}</cbc:PayableAmount>
      </cac:LegalMonetaryTotal><cac:InvoiceLine><cbc:ID>1</cbc:ID><cbc:InvoicedQuantity unitCode="C62">3
      </cbc:InvoicedQuantity><cbc:LineExtensionAmount currencyID="EUR">110.00</cbc:LineExtensionAmount><cac:Item>
      <cbc:Name>Tóner</cbc:Name></cac:Item></cac:InvoiceLine></Invoice>""".encode()


def _sub(codigo, tipo, base, cuota, motivo="", esquema="VAT"):
    por = f"<cbc:TaxExemptionReason>{motivo}</cbc:TaxExemptionReason>" if motivo else ""
    return (f"<cac:TaxSubtotal><cbc:TaxableAmount>{base}</cbc:TaxableAmount><cbc:TaxAmount>{cuota}</cbc:TaxAmount>"
            f"<cac:TaxCategory><cbc:ID>{codigo}</cbc:ID><cbc:Percent>{tipo}</cbc:Percent>{por}<cac:TaxScheme><cbc:ID>"
            f"{esquema}</cbc:ID></cac:TaxScheme></cac:TaxCategory></cac:TaxSubtotal>")


# --- Lo que trae cada formato --------------------------------------------------------------------------------------

@pytest.mark.parametrize("ns, formato", [
    (NS322, "Facturae 3.2.2"), ("http://www.facturae.es/Facturae/2014/v3.2.1/Facturae", "Facturae 3.2.1"),
    ("http://www.facturae.es/Facturae/2009/v3.2/Facturae", "Facturae 3.2")])
def test_facturae_con_retencion(ns, formato):
    x = fe.leer(facturae(ns=ns, retenidos=IRPF, operacion="<OperationDate>2027-01-08</OperationDate>"))
    assert (x.formato, x.avisos) == (formato, [])
    assert x.datos == {
        "proveedor": "Rosa Inventada Ficticia", "nif": "00000003A", "numero": "A-31", "fecha": date(2027, 1, 11),
        "vencimiento": date(2027, 2, 10), "iva": [{"tipo": Decimal("21.00"), "base": Decimal("1000.00"),
                                                   "cuota": Decimal("210.00")}],
        "retencion": Decimal("15.00"), "total": Decimal("1060.00"), "fecha_operacion": date(2027, 1, 8),
        "concepto": "Diseño del catálogo"}
    assert x.papel["lineas"] == [{"texto": "Diseño del catálogo", "cantidad": "2", "importe_cent": 100000}]
    assert x.papel["cliente"] == {"nombre": "Papelería Ejemplo", "nif": MIO} and x.papel["firmada"] is False
    d = fr.ordenar(fr.Lectura.model_validate(x.datos), AHORA.date())
    assert d["dudas"] == [] and d["total_cent"] == 106000 and d["retencion_bp"] == 1500  # el total va ya sin retención


def test_ubl():
    x = fe.leer(ubl())
    assert (x.formato, x.avisos) == ("UBL 2.1", [])
    assert x.datos["proveedor"] == "Suministros Inventados SL" and x.datos["nif"] == "B30000001"  # el del IVA, sin «ES»
    assert x.datos["numero"] == "F/2027-9" and x.datos["vencimiento"] == date(2027, 2, 11)
    d = fr.ordenar(fr.Lectura.model_validate(x.datos), AHORA.date())
    assert d["dudas"] == [] and d["lineas"] == [{"tipo_bp": 2100, "base_cent": 11000, "cuota_cent": 2310}]


def test_junta_las_bases_del_mismo_tipo_y_redondea_ocho_decimales():
    dos = (_impuesto("01", "21", "100.12500000", "21.02625000") + _impuesto("01", "21.00", "50", "10.50")
           + _impuesto("01", "10.0", "20", "2") + _impuesto("01", "0.00", "5.00", "0.00"))
    x = fe.leer(facturae(repercutidos=dos, total="208.66"))
    assert [(str(i["tipo"]), str(i["base"]), str(i["cuota"])) for i in x.datos["iva"]] == [
        ("21.00", "150.13", "31.53"), ("10.00", "20.00", "2.00"), ("0.00", "5.00", "0.00")]
    assert fr.ordenar(fr.Lectura.model_validate(x.datos), AHORA.date())["dudas"] == []


def test_la_firma_se_ve_y_no_se_da_por_buena():
    firma = '<ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#"><ds:SignedInfo/></ds:Signature>'
    assert fe.leer(facturae(final=firma)).papel["firmada"] is True


# --- Lo que no sabe, lo dice ---------------------------------------------------------------------------------------

RECARGO = ("<EquivalenceSurcharge>5.20</EquivalenceSurcharge><EquivalenceSurchargeAmount><TotalAmount>52.00"
           "</TotalAmount></EquivalenceSurchargeAmount>")


@pytest.mark.parametrize("archivo, aviso", [
    (facturae(clase="OR", cabeza="<Corrective><InvoiceNumber>30</InvoiceNumber></Corrective>"),
     "rectificativa de la factura 30"),
    (facturae(clase="CO"), "Es una copia"),
    (facturae(moneda="USD"), "otra moneda (USD)"),
    (facturae(repercutidos=_impuesto("03", "7.00", "1000.00", "70.00")), "Lleva IGIC"),
    (facturae(repercutidos=_impuesto("07", "7.00", "1000.00", "70.00")), "otro impuesto (código 07)"),
    (facturae(repercutidos=_impuesto("01", "21.00", "1000.00", "210.00", RECARGO)), "de equivalencia (52,00 €)"),
    (facturae(repercutidos=_impuesto("01", "21.00", "-1000.00", "-210.00"), total="-1210.00"), "es un abono"),
    (facturae(retenidos=IRPF.replace("1000.00", "500.00").replace("150.00", "75.00")), "no va sobre toda la base"),
    (facturae(retenidos=IRPF.replace(">04<", ">28<")), "no sabe copiar"),
    (facturae(plazos=("2027-03-10", "2027-02-10")), "2 plazos"),
    (facturae(plazos=("2026-12-10",)), "anterior a la factura"),
    (facturae(pide="900.00", extra_totales="<PaymentsOnAccount/>"), "pide pagar 900,00 € (anticipos)"),
    (ubl(tipo="381"), "código 381"),
    (ubl(antes="<cac:BillingReference><cac:InvoiceDocumentReference><cbc:ID>F/8</cbc:ID></cac:InvoiceDocumentReference>"
               "</cac:BillingReference>"), "la F/8"),
    (ubl(subtotales=_sub("E", "0", "110.00", "0", "Exenta por el art. X")), "«Exenta por el art. X»"),
    (ubl(subtotales=_sub("L", "7", "110.00", "7.70")), "código «L»"),
    (ubl(subtotales=_sub("S", "7", "110.00", "7.70", esquema="IGIC")), "no es IVA (IGIC)"),
    (ubl(extra="<cac:WithholdingTaxTotal/>"), "retención"),
    (ubl(pide="33.10", totales="<cbc:PrepaidAmount>100.00</cbc:PrepaidAmount>"), "pagado por adelantado"),
])
def test_lo_que_no_sabe_apuntar_lo_avisa(archivo, aviso):
    x = fe.leer(archivo)
    assert any(aviso in a for a in x.avisos), x.avisos
    fr.Lectura.model_validate(x.datos)  # y aun así entra en la bandeja


MOTIVO = "<LegalLiterals><LegalReference>Inversión del sujeto pasivo</LegalReference></LegalLiterals>"


def test_sin_iva_dice_el_motivo_que_trae():
    x = fe.leer(facturae(repercutidos=_impuesto("01", "0.00", "1000.00", "0.00"), total="1000.00").replace(
        b"</PaymentDetails>", b"</PaymentDetails>" + MOTIVO.encode()))
    assert x.avisos == ["Una parte va sin IVA: «Inversión del sujeto pasivo»."]
    assert x.papel["notas"] == ["Inversión del sujeto pasivo"]


def test_otro_impuesto_en_ubl_no_se_copia_como_iva():
    x = fe.leer(ubl(subtotales=_sub("M", "10", "110.00", "11.00"), total="121.00"))
    assert x.datos["iva"] == [] and "código «M»" in x.avisos[0]


def test_un_numero_que_no_cabe_no_se_corta():
    """Cortado, dos facturas distintas parecerían la misma."""
    largo = "F" * 41
    x = fe.leer(ubl().replace(b"F/2027-9", largo.encode()))
    assert x.datos["numero"] is None and largo in x.avisos[0] and x.papel["numero"] == largo
    justo = facturae().replace(b">31<", b">" + b"1" * 20 + b"<").replace(b">A<", b">" + b"A" * 20 + b"<")
    assert fe.leer(justo).datos["numero"] == "A" * 20 + "1" * 20


def test_avisa_si_el_total_no_lleva_restada_la_retencion():
    assert any("retención que dice llevar" in a for a in fe.leer(facturae(retenidos=IRPF, total="1210.00")).avisos)


def test_avisa_del_factoring_de_los_descuentos_y_de_un_anticipo_sin_resto():
    x = fe.leer(facturae(extra_totales="<TotalGeneralDiscounts>50.00</TotalGeneralDiscounts>").replace(
        b"<FileHeader/>", b"<FileHeader><FactoringAssignmentData/></FileHeader>"))
    assert "factoring" in x.avisos[0] and x.papel["ajustes"] == [{"nombre": "Descuentos", "importe_cent": -5000}]
    x = fe.leer(facturae(extra_totales="<PaymentsOnAccount/>").replace(
        b"<TotalExecutableAmount>1060.00</TotalExecutableAmount>", b""))
    assert any("no dice cuánto queda" in a for a in x.avisos)


def test_con_retencion_un_centimo_de_redondeo_cuadra_y_dos_no():
    lineas = [{"base_cent": 1010, "cuota_cent": 212}]  # 10,10 + 2,121 − 1,515 = 10,706
    assert fr.no_cuadra(lineas, 1500, 1071) is None and fr.no_cuadra(lineas, 0, 1221) is not None
    assert "Hay 0,02 € de diferencia" in fr.no_cuadra(lineas, 1500, 1072)


@pytest.mark.parametrize("cambio, duda", [
    ((b"2027-01-11", b"2018-01-11"), "seis años"), ((b"2027-02-10", b"2028-06-10"), "más de un año")])
def test_las_fechas_que_no_se_podran_apuntar_se_dicen_antes(cambio, duda):
    d = fr.ordenar(fr.Lectura.model_validate(fe.leer(facturae(total="1210.00").replace(*cambio)).datos), AHORA.date())
    assert any(duda in x for x in d["dudas"])


def test_en_otra_moneda_no_copia_importes():
    x = fe.leer(facturae(moneda="USD", retenidos=IRPF))
    assert x.datos["iva"] == [] and x.datos["total"] is None and x.datos["retencion"] is None
    assert x.papel["total_cent"] == 106000 and x.papel["moneda"] == "USD"


# --- Lo que no entra -----------------------------------------------------------------------------------------------

BOMBA = b'<?xml version="1.0"?><!DOCTYPE a [<!ENTITY b "' + b"x" * 1000 + b'"><!ENTITY c "&b;&b;&b;">]><a>&c;</a>'
FUERA = b'<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/hostname">]><a>&x;</a>'


@pytest.mark.parametrize("archivo, error", [
    (BOMBA, "DOCTYPE"), (FUERA, "DOCTYPE"), (facturae()[:-40], "roto o cortado"),
    (b'<a xmlns="' + b"u" * 5000 + b'"><b/></a>', "no tiene la forma"),
    (facturae(total="999999999999999e9"), "no se entiende"),
    (facturae(repercutidos=_impuesto("01", "0.00", "1.00", "0.00") * 60), "demasiados impuestos"),
    (b"<html><body>Hola</body></html>", "no una factura electr"), (facturae(ns="http://otra/v4"), "versi"),
    (b'<CreditNote xmlns="urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2"/>', "abono"),
    (facturae(veces=3), "3 facturas juntas"), (facturae(veces=0), "ninguna factura"),
    (facturae(total="NaN"), "no se entiende"), (facturae(total="1e999"), "no se entiende"),
    (facturae().replace(b"<IssueDate>2027-01-11</IssueDate>", b""), "no trae la fecha"),
    (facturae().replace(b"2027-01-11", b"2027-02-30"), "no existe"),
    (facturae().replace(b"<InvoiceTotal>1060.00</InvoiceTotal>", b""), "no trae el total"),
    (ubl().replace(b"<cbc:ID>F/2027-9</cbc:ID>", b""), "el n.mero"),
])
def test_lo_que_no_entra_dice_por_que(archivo, error):
    with pytest.raises(DatoNoValido, match=error):
        fe.leer(archivo)


def test_demasiados_elementos(monkeypatch):
    monkeypatch.setattr(fe, "MAX_ELEMENTOS", 20)
    with pytest.raises(DatoNoValido, match="demasiado grande"):
        fe.leer(facturae())


def test_un_archivo_estropeado_nunca_rompe_el_programa():
    """Mil cambios al azar: o se lee con una forma que vale, o se rechaza con su motivo. Nunca otro error."""
    azar, buenos = random.Random(25), (facturae(retenidos=IRPF), ubl())
    for i in range(1000):
        x = bytearray(buenos[i % 2])
        for _ in range(azar.randint(1, 4)):
            a = azar.randrange(len(x))
            if azar.random() < 0.5:
                x[a] = azar.randrange(32, 127)
            else:
                del x[a:a + azar.randint(1, 60)]
        try:
            fr.ordenar(fr.Lectura.model_validate(fe.leer(bytes(x)).datos), AHORA.date())
        except DatoNoValido:
            pass


# --- En la bandeja -------------------------------------------------------------------------------------------------

@pytest.fixture
def conn(con_facturas):
    c = db.abrir(":memory:", hilos=True)
    perfiles.iniciar_centro(c, "facturas", "Papelería Ejemplo", [
        perfiles.PersonaAlta(nombre="Nuria Inventada", rol="admin", pin="4821", tiene_agenda=False),
        perfiles.PersonaAlta(nombre="Pilar Inventada", rol="profesional", pin="7264", tiene_agenda=False)])
    yield c
    c.close()


@pytest.fixture
def carpeta(tmp_path):
    c = tmp_path / "archivos"
    c.mkdir()
    return c


def b64(contenido):
    return base64.b64encode(contenido).decode("ascii")


GASTO = {"proveedor": "Rosa Inventada Ficticia", "nif": "00000003A", "numero": "A-31", "fecha": "2027-01-11",
         "categoria": "publicidad", "retencion_bp": 1500,
         "lineas": [{"tipo_bp": 2100, "base_cent": 100000, "cuota_cent": 21000}]}


def test_entra_leida_y_la_apunta_una_persona(conn, carpeta):
    original = facturae(retenidos=IRPF)
    fid = fr.subir(conn, carpeta, b64(original), "rosa.xml", 1, AHORA)
    r = fr.ver(conn, fid)
    assert r["estado"] == "pendiente" and r["lectura"]["dudas"] == [] and "Facturae 3.2.2" in r["lectura_de"]
    assert conn.execute("SELECT COUNT(*) FROM gestion_gasto").fetchone()[0] == 0  # leída no es apuntada
    gid = fr.apuntar(conn, carpeta, fid, 1, 106000, dict(GASTO), AHORA)
    assert gg.ver(conn, gid)["a_pagar_cent"] == 106000
    assert gg.justificante(conn, carpeta, gid) == ("G2027-0001.xml", "application/xml", original)
    # Corregir el gasto conserva la factura.
    otro = gg.apuntar(conn, 1, carpeta=carpeta, momento=AHORA, corrige_id=gid, **{**GASTO, "categoria": "otros"})
    assert gg.justificante(conn, carpeta, otro)[2] == original


def test_avisa_si_va_a_nombre_de_otro_tambien_si_el_nif_se_pone_despues(conn, carpeta):
    fid = fr.subir(conn, carpeta, b64(facturae(nif="B99999999", total="1210.00")), "ajena.xml", 1, AHORA)
    assert fr.ver(conn, fid)["lectura"]["dudas"] == [] and fr.bandeja(conn)["tiene_nif"] is False
    fr.mi_negocio(conn, "Papelería Ejemplo", " b-20000001 ")
    dudas = fr.ver(conn, fid)["lectura"]["dudas"]
    assert len(dudas) == 1 and "B99999999" in dudas[0] and MIO in dudas[0]
    assert fr.bandeja(conn)["pendientes"][0]["lectura"]["dudas"] == dudas
    mia = fr.subir(conn, carpeta, b64(facturae(nif="ES" + MIO, total="1210.00")), "mia.xml", 1, AHORA)
    assert fr.ver(conn, mia)["lectura"]["dudas"] == []


def test_la_misma_factura_en_pdf_y_en_xml_avisa(conn, carpeta):
    gg.apuntar(conn, 1, momento=AHORA, **{**GASTO, "numero": "A/31"})
    fid = fr.subir(conn, carpeta, b64(facturae(retenidos=IRPF)), "rosa.xml", 1, AHORA)
    with pytest.raises(DatoNoValido, match="parece el mismo"):
        fr.apuntar(conn, carpeta, fid, 1, 106000, dict(GASTO), AHORA)


def test_desde_la_carpeta_entra_la_buena_y_de_la_mala_dice_por_que(conn, carpeta):
    import os

    fr.mirar_carpeta(conn, carpeta, AHORA)
    for nombre, contenido in (("buena.xsig", facturae()), ("bomba.xml", BOMBA), ("web.xml", b"<html/>")):
        ruta = fr.donde(carpeta) / nombre
        ruta.write_bytes(contenido)
        os.utime(ruta, (1_700_000_000, 1_700_000_000))
    r = fr.mirar_carpeta(conn, carpeta, AHORA)
    assert r["nuevas"] == 1 and len(r["sin_leer"]) == 2
    assert "DOCTYPE" in r["sin_leer"][0] and "no una factura electrónica" in r["sin_leer"][1]
    assert fr.mirar_carpeta(conn, carpeta, AHORA)["nuevas"] == 0


# --- El programa suelto --------------------------------------------------------------------------------------------

@pytest.fixture
def http(conn, carpeta, monkeypatch):
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
    c = TestClient(app_mod.crear_app(conn, carpeta_archivos=carpeta))

    def llama(metodo, ruta, rol="admin", **kw):
        fila = conn.execute("SELECT id FROM persona WHERE rol = ?", (rol,)).fetchone()[0]
        pin = {"admin": "4821", "profesional": "7264"}[rol]
        tok = c.post("/api/sesion", json={"persona_id": fila, "pin": pin}).json()["token"]
        return c.request(metodo, ruta, headers={"Authorization": "Bearer " + tok}, **kw)
    return llama


def test_si_muchas_no_se_leen_dice_cuantas_faltan_por_nombrar(conn, carpeta):
    vigilada = fr.donde(carpeta)
    vigilada.mkdir(parents=True, exist_ok=True)
    for i in range(23):
        ruta = vigilada / f"{i:02d}.xml"
        ruta.write_bytes(b"<otra>%d</otra>" % i)
        os.utime(ruta, (1, 1))
    sin_leer = fr.mirar_carpeta(conn, carpeta, AHORA)["sin_leer"]
    assert len(sin_leer) == 21 and sin_leer[-1] == "y 3 más"


def test_por_la_api_el_xml_se_ve_pero_nunca_se_abre(http):
    malo = facturae().replace(b"Dise\xc3\xb1o", b"&lt;script&gt;alert(1)&lt;/script&gt;")
    fid = http("POST", "/api/facturas-recibidas", json={"nombre": "x.xml", "archivo_base64": b64(malo)}).json()["id"]
    r = http("GET", f"/api/facturas-recibidas/{fid}").json()
    assert r["electronica"]["lineas"][0]["texto"].startswith("<script>")  # texto: la pantalla no lo ejecuta
    doc = http("GET", f"/api/facturas-recibidas/{fid}/documento")
    assert doc.content == malo and doc.headers["content-type"] == "application/octet-stream"
    assert doc.headers["content-disposition"].startswith("attachment")


def test_el_zip_de_la_gestoria_suelto_no_lleva_ingresos(http):
    fid = http("POST", "/api/facturas-recibidas",
               json={"nombre": "x.xml", "archivo_base64": b64(facturae(retenidos=IRPF))}).json()["id"]
    r = http("POST", f"/api/facturas-recibidas/{fid}/apuntar", json={"total_cent": 106000, "gasto": GASTO})
    assert r.status_code == 201, r.text
    z = zipfile.ZipFile(io.BytesIO(http(
        "GET", "/api/libros-gestion/gestoria.zip?desde=2027-01-01&hasta=2027-03-31").content))
    assert sorted(z.namelist()) == ["gastos/G2027-0001.xml", "libro-gastos-2027-01-01-2027-03-31.csv"]


def test_hoy_y_mi_negocio(http):
    assert http("PUT", "/api/mi-negocio", json={"nombre": "Papelería Ejemplo", "nif": "mal!"}).status_code == 400
    assert http("PUT", "/api/mi-negocio", json={"nombre": "Papelería Ejemplo", "nif": MIO}).status_code == 200
    http("POST", "/api/facturas-recibidas", json={"nombre": "x.xml", "archivo_base64": b64(facturae(nif="B9999999X"))})
    f = http("GET", "/api/hoy").json()["facturas"]
    assert (f["por_revisar"], f["con_dudas"], f["pagos"]) == (1, 1, [])
    suyo = http("GET", "/api/hoy", rol="profesional").json()
    assert suyo["facturas"] is None and suyo["copias"] is None


def test_suelto_no_abre_nada_que_no_sea_suyo(con_facturas, monkeypatch):
    """Se llama a cada ruta del programa con cada rol: fuera de facturas, gastos, pagos y configuración, cerrado."""
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA_RECORRIDO.isoformat(timespec="seconds"))
    r, permisos, abiertas = Recorrido("facturas"), tabla(), {}
    for clave, ruta in r.rutas().items():
        if permisos[clave][1] == "sin sesion":
            continue
        for rol in ROLES:
            if r.llama(clave, ruta, rol).status_code not in (401, 403):
                abiertas.setdefault(rol, set()).add(clave.split(" ")[1])
    r.cierra()
    from centros.rutas_gestion import SUELTO

    basicas = {"/api/catalogo", "/api/hoy"}
    assert abiertas["profesional"] - basicas == set()
    for rol in ("admin", "recepcion"):
        fuera = {x for x in abiertas[rol] - basicas if not any(x == p or x.startswith(p + "/") for p in SUELTO)}
        assert fuera <= {"/api/libros-gestion/{libro}.csv"}
        assert {"/api/facturas-recibidas", "/api/gastos-gestion", "/api/mi-negocio"} <= abiertas[rol]


def test_el_libro_de_ingresos_no_existe_suelto(http):
    dias = "?desde=2027-01-01&hasta=2027-03-31"
    assert http("GET", "/api/libros-gestion/gastos.csv" + dias).status_code == 200
    assert http("GET", "/api/libros-gestion/ingresos.csv" + dias).status_code == 403


def test_el_perfil_esta_preparado_y_sin_activar(con_facturas):
    p = perfiles.cargar("facturas")
    assert p.solo_facturas and p.modulos == ["gestion", "facturas"]
    con_agenda = p.model_dump() | {"modulos": ["gestion", "facturas", "agenda"]}
    with pytest.raises(ValueError):
        perfiles.Perfil.model_validate(con_agenda)


def test_sin_activar():
    assert "facturas" not in perfiles.sectores() and "facturas" not in perfiles.en_preparacion()


def test_la_demo_ensena_un_caso_de_cada(con_facturas, tmp_path):
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "facturas", ahora=AHORA, carpeta_archivos=tmp_path / "archivos")
    x = fr.bandeja(c)["pendientes"]
    assert [len(y["lectura"]["dudas"]) if y["lectura"] else None for y in x] == [0, 0, 1, None, None]
    assert "Librería de al Lado" in x[2]["lectura"]["dudas"][0]
    c.close()
