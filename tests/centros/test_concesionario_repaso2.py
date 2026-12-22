"""Segundo repaso crítico de Concesionario (22/12/2026, K1 a K5): lo que salió leyendo el código con otros ojos, cada
cosa con su prueba. Todo inventado."""

import base64
import io
import zipfile
from datetime import date, datetime

import pytest
from centros import coches, facturacion, importar
from centros import lotes_coches as lotes
from centros import mesa_coches as mesa
from centros import venta_coches as venta
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido

AHORA = datetime(2027, 1, 11, 10, 0)
HOY = AHORA.date()
COMPRA = {"fecha": "2026-12-01", "canal": "subasta", "tributacion": "rebu", "precio_cent": 500_000,
          "vendedor_nombre": "Subastas Ejemplo", "documento_numero": "S-1"}
REGLAS = {"transporte_cent": 20_000, "puesta_a_punto_cent": 50_000, "gestoria_cent": 10_000, "garantia_cent": 0,
          "comision_fija_cent": 0, "comision_bp": 0, "comision_en_precio": False, "imprevistos_bp": 0,
          "coste_dia_cent": 500, "dias_previstos": 40, "margen_min_cent": 100_000, "margen_min_bp": 0,
          "escalon_cent": 5_000}


@pytest.fixture
def uno(conn):
    facturacion.datos_emisor(conn, "B00000000", "Calle Ejemplo 1")
    cid = coches.crear(conn, {"matricula": "0001XXA", "marca": "Norvia", "modelo": "Ibis", "km": 90_000,
                              "estado": "a_la_venta", "precio_cent": 900_000}, COMPRA, 1, AHORA)
    cl = crear_cliente(conn, "Lucía", "García Prieto", telefono="600000101", fiscal_nif="00000000T",
                       fiscal_direccion="Calle Inventada 1, Ejemplo")
    return conn, cid, cl


def _vende(conn, cid, cl, precio=900_000, momento=AHORA, **extra):
    return venta.vender(conn, cid, {"cliente_id": cl, "precio_cent": precio, "consumidor": True, "garantia_meses": 12,
                                    "garantia_pactada": True, **extra}, 1, momento=momento)


def _entregado(conn, cid, cl, **extra):
    fid = _vende(conn, cid, cl, **extra)
    venta.entregar(conn, cid, {"fecha": "2027-01-11", "km": 90_100}, 1, AHORA)
    return fid


def _garantia(conn, cid, hoy):
    return venta.garantia(conn, venta.venta_vigente(conn, cid), date.fromisoformat(hoy))


# --- Garantía (RDLeg 1/2007, art. 122) ----------------------------------------------------------------------------

def test_un_arreglo_dentro_de_plazo_abre_sitio_al_siguiente(uno):
    """El segundo entra pasado el año, pero dentro del año más los días del primero: sí cuenta."""
    conn, cid, cl = uno
    _entregado(conn, cid, cl)
    for aviso, entra, sale in (("No carga la batería", "2028-01-01", "2028-01-21"),
                               ("Pierde aceite", "2028-01-25", "2028-01-30")):
        venta.abrir_garantia(conn, cid, aviso, entra, 1, datetime.fromisoformat(entra + "T09:00"))
        venta.cerrar_garantia(conn, cid, "Arreglado", sale, datetime.fromisoformat(sale + "T09:00"))
    g = _garantia(conn, cid, "2028-02-01")
    assert (g["dias_parados"], g["hasta"], g["vigente"]) == (25, "2028-02-05", True)


# --- Venta deshecha y vuelta a hacer ------------------------------------------------------------------------------

def test_un_coche_devuelto_lleva_los_kilometros_de_la_entrega(uno):
    conn, cid, cl = uno
    fid = _entregado(conn, cid, cl)
    venta.rectificar(conn, fid, "Se deshace la venta", 1, momento=AHORA)
    assert coches.ficha(conn, cid, HOY)["km"] == 90_100
    coches.mover(conn, cid, "a_la_venta")
    nueva = _vende(conn, cid, cl)
    linea = conn.execute("SELECT descripcion FROM linea_factura WHERE factura_id = ?", (nueva,)).fetchone()[0]
    assert "90.100 km" in linea


def test_avisa_si_una_factura_del_taller_tardia_deja_sin_sitio_al_rebu(uno):
    conn, cid, cl = uno
    _vende(conn, cid, cl)
    gasto = {"tipo": "taller", "concepto": "Motor", "fecha": "2027-01-10", "iva_cent": 0}
    coches.apuntar_gasto(conn, cid, {**gasto, "base_cent": 500_000}, 1, AHORA)
    assert coches.ficha(conn, cid, HOY)["regimen"]["avisos"] == []
    coches.apuntar_gasto(conn, cid, {**gasto, "base_cent": 1}, 1, AHORA)
    r = coches.ficha(conn, cid, HOY)["regimen"]
    assert r["regimen"] == "rebu" and "136.Uno.1.º b" in r["avisos"][0]  # avisa; la factura no cambia sola


# --- El archivo de lotes ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("dia,hora,sale", [
    ("05/01/27", "18:30", "2027-01-05T18:30"), ("05/01/2027 18:30", "", "2027-01-05T18:30"),
    ("05/01/2027", "0.770833", "2027-01-05T18:30"), ("05/01/2027", "18.30 h", "2027-01-05T18:30"),
    ("05/01/2027", "", "2027-01-05T23:59")])
def test_cuando_cierra_un_lote(dia, hora, sale):
    """Con el año en dos cifras, en diciembre, una subasta de enero salía cerrada desde 1927."""
    assert lotes._cierra(dia, hora) == sale


def test_un_cierre_de_hace_un_siglo_no_entra():
    with pytest.raises(DatoNoValido, match="Cierra"):
        lotes._cierra("05/01/1927", "18:30")


def _excel(valor):
    """Un .xlsx mínimo con una celda con formato de fecha y hora (estilo 22 de Excel)."""
    m = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{m}" xmlns:r="{r}"><sheets><sheet name="Lotes" sheetId="1"'
                                      ' r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship'
                   f' Id="rId1" Type="{r}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/styles.xml", f'<styleSheet xmlns="{m}"><cellXfs count="2"><xf numFmtId="0"/><xf numFmtId="22"/>'
                                    '</cellXfs></styleSheet>')
        z.writestr("xl/worksheets/sheet1.xml",
                   f'<worksheet xmlns="{m}"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Cierre</t></is></c>'
                   f'</row><row r="2"><c r="A2" s="1"><v>{valor}</v></c></row></sheetData></worksheet>')
    return base64.b64encode(salida.getvalue()).decode()


@pytest.mark.parametrize("fraccion,texto", [(0, "2027-01-12"), (18.5 / 24, "2027-01-12 18:30")])
def test_excel_no_pierde_la_hora_de_una_celda_con_dia_y_hora(fraccion, texto):
    serie = (date(2027, 1, 12) - date(1899, 12, 30)).days + fraccion
    celda = importar.leer(_excel(serie), "lotes.xlsx")["filas"][1][0]
    assert celda == texto and importar.fecha(celda, "Día") == "2027-01-12"
    assert lotes._cierra(celda, "") == ("2027-01-12T18:30" if fraccion else "2027-01-12T23:59")


def _importa(conn, texto, guardar=True):
    return lotes.importar_lotes(conn, base64.b64encode(texto.encode()).decode(), "l.csv", "Subastas Ejemplo",
                                lotes.sugerir(texto.splitlines()[0].split(";")), "rebu", 1, guardar=guardar,
                                momento=AHORA)


def test_un_lote_de_mas_de_cien_mil_euros_entra(conn):
    mesa.guardar_reglas(conn, REGLAS, 1, AHORA)
    v = _importa(conn, "Lote;Marca;Modelo;Precio salida;PVP\nB-1;Tarsis;Gran;105.000,00 €;139.900\n")
    assert v["cuantos"]["entra"] == 1
    assert mesa.lista(conn, ahora=AHORA)[0]["salida_cent"] == 10_500_000
    with pytest.raises(DatoNoValido, match="demasiado alto"):  # en lo demás, el tope de siempre
        importar.centimos("105000", "Precio")


def test_un_lote_descartado_no_vuelve_al_subir_otra_vez_el_archivo(conn):
    mesa.guardar_reglas(conn, REGLAS, 1, AHORA)
    archivo = "Lote;Marca;Modelo;Cierre\nB-1;Tarsis;Uno;{}\nB-2;Tarsis;Dos;{}\n"
    _importa(conn, archivo.format("15/01/2027", "15/01/2027"))
    primero = conn.execute("SELECT id FROM lote WHERE numero = 'B-1'").fetchone()[0]
    mesa.decidir(conn, primero, "descartado", 1, motivo="Golpe delantero", momento=AHORA)
    v = _importa(conn, archivo.format("15/01/2027", "15/01/2027"), guardar=False)
    assert [f["estado"] for f in v["filas"]] == ["ya_esta", "ya_esta"] and "descartado" in v["filas"][0]["motivo"]
    # El mismo número en otra subasta (cierra otro día) es otro lote.
    assert _importa(conn, archivo.format("22/01/2027", "22/01/2027"), guardar=False)["filas"][0]["estado"] == "entra"


# --- La mesa ------------------------------------------------------------------------------------------------------

def test_un_lote_de_fuera_de_espana_dice_que_hacer(conn):
    mesa.guardar_reglas(conn, REGLAS, 1, AHORA)
    lid = mesa.crear(conn, {"origen": "Subasta de fuera", "marca": "Tarsis", "modelo": "Uno", "tributacion": "fuera",
                            "venta_prevista_cent": 1_000_000}, 1, AHORA)
    for accion in ("pujado", "ganado"):
        with pytest.raises(DatoNoValido, match="Nuevo coche"):
            mesa.decidir(conn, lid, accion, 1, 500_000, es_dueno=True, momento=AHORA)
    mesa.decidir(conn, lid, "descartado", 1, motivo="Se lleva aparte", momento=AHORA)

