"""G3: VERI*FACTU listo para enchufar. Lo que dicen el RD 1007/2023 (RRSIF), la Orden HAC/1177/2024 y los documentos
técnicos de la AEAT de la huella (v0.1.2) y del QR (v0.5.0), leídos el 09/12/2026. Los ejemplos de esos documentos
están copiados tal cual: si el programa no da lo mismo, la prueba falla. Lo que aún falta (XSD, firma y servicio web)
tiene su prueba saltada con su nombre. Centro inventado de las pruebas (peluquería); NIF de productor inventado."""

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from centros import caja, db, facturacion, verifactu
from centros.errores import DatoNoValido

LUNES = "2027-01-11"
T0 = datetime(2027, 1, 11, 10, 0, 0)  # hora de Madrid (+01:00 en enero)
DEST = facturacion.Destinatario("Empresa Inventada SL", "B00000000", "Calle Ficticia 1, Ciudad Ejemplo")


@pytest.fixture
def centro(conn):
    with db.transaccion(conn):
        facturacion.datos_emisor(conn, "B11111111", "Calle Inventada 2, Ciudad Ejemplo")
        verifactu.datos_sistema(conn, "Productor Inventado SL", "B99999999", "VC")
    return conn


def _factura(conn, ids, cuando=f"{LUNES}T10:00", precio=1210, tipo="simplificada"):
    pid = next(iter(ids["prod"].values()))
    conn.execute("UPDATE producto SET stock = 50 WHERE id = ?", (pid,))
    t = caja.cobrar(conn, cuando, ids["admin"], [caja.Linea("producto", pid, precio_unit_cent=precio)],
                    [caja.Pago("efectivo", precio)])
    return facturacion.emitir(conn, t, ids["admin"], tipo, DEST if tipo == "completa" else None)


def _bloque(conn, rid):
    return json.loads(conn.execute("SELECT contenido FROM registro_facturacion WHERE id = ?", (rid,)).fetchone()[0])


def _quitar_protecciones(conn, tabla):
    """Simula que alguien toca el archivo de la base por fuera del programa."""
    conn.execute(f"DROP TRIGGER {tabla}_sin_cambios")


# --- Documentos de la AEAT: sus ejemplos, tal cual ------------------------------------------------------------------

def test_huella_reproduce_los_tres_ejemplos_de_la_aeat():
    """Documento de la huella v0.1.2, apartado 6 (casos 1, 2 y 3)."""
    caso1 = [("IDEmisorFactura", "89890001K"), ("NumSerieFactura", "12345678/G33"),
             ("FechaExpedicionFactura", "01-01-2024"), ("TipoFactura", "F1"), ("CuotaTotal", "12.35"),
             ("ImporteTotal", "123.45"), ("Huella", ""), ("FechaHoraHusoGenRegistro", "2024-01-01T19:20:30+01:00")]
    assert verifactu.cadena_huella(caso1) == (
        "IDEmisorFactura=89890001K&NumSerieFactura=12345678/G33&FechaExpedicionFactura=01-01-2024&TipoFactura=F1"
        "&CuotaTotal=12.35&ImporteTotal=123.45&Huella=&FechaHoraHusoGenRegistro=2024-01-01T19:20:30+01:00")
    h1 = verifactu.huella_oficial(caso1)
    assert h1 == "3C464DAF61ACB827C65FDA19F352A4E3BDC2C640E9E9FC4CC058073F38F12F60"
    caso2 = [("IDEmisorFactura", "89890001K"), ("NumSerieFactura", "12345679/G34"),
             ("FechaExpedicionFactura", "01-01-2024"), ("TipoFactura", "F1"), ("CuotaTotal", "12.35"),
             ("ImporteTotal", "123.45"), ("Huella", h1), ("FechaHoraHusoGenRegistro", "2024-01-01T19:20:35+01:00")]
    h2 = verifactu.huella_oficial(caso2)
    assert h2 == "F7B94CFD8924EDFF273501B01EE5153E4CE8F259766F88CF6ACB8935802A2B97"
    caso3 = [("IDEmisorFacturaAnulada", "89890001K"), ("NumSerieFacturaAnulada", "12345679/G34"),
             ("FechaExpedicionFacturaAnulada", "01-01-2024"), ("Huella", h2),
             ("FechaHoraHusoGenRegistro", "2024-01-01T19:20:40+01:00")]
    assert verifactu.huella_oficial(caso3) == "177547C0D57AC74748561D054A9CEC14B4C4EA23D1BEFD6F2E69E3A388F90C68"
    # Apartado 3: sin espacios al principio ni al final de cada valor.
    con_espacios = [(n, f" {v} ") for n, v in caso1]
    assert verifactu.huella_oficial(con_espacios) == h1


def test_url_del_qr_como_en_los_ejemplos_de_la_aeat():
    """Documento del QR v0.5.0: «URL encoding» (apartado 4) y las cuatro URL de ejemplo (apartado 8)."""
    assert verifactu.url_qr("89890001K", "12345678&G33", "01-01-2024", "241.4", True, produccion=False) == (
        "https://prewww2.aeat.es/wlpl/TIKE-CONT/ValidarQR?nif=89890001K&numserie=12345678%26G33&fecha=01-01-2024"
        "&importe=241.4")
    ejemplos = {
        (True, False): "https://prewww2.aeat.es/wlpl/TIKE-CONT/ValidarQR?",
        (False, False): "https://prewww2.aeat.es/wlpl/TIKE-CONT/ValidarQRNoVerifactu?",
        (True, True): "https://www2.agenciatributaria.gob.es/wlpl/TIKE-CONT/ValidarQR?",
        (False, True): "https://www2.agenciatributaria.gob.es/wlpl/TIKE-CONT/ValidarQRNoVerifactu?",
    }
    for (verificable, produccion), base in ejemplos.items():
        url = verifactu.url_qr("89890001K", "12345678-G33", "01-09-2024", "241.4", verificable, produccion)
        assert url == base + "nif=89890001K&numserie=12345678-G33&fecha=01-09-2024&importe=241.4"
        assert "formato=" not in url
    with pytest.raises(DatoNoValido, match="ASCII"):
        verifactu.url_qr("89890001K", "Nº1", "01-09-2024", "1.00", False)


def test_qr_de_una_factura_del_programa(centro, ids):
    f = facturacion.factura_completa(centro, _factura(centro, ids))
    assert verifactu.datos_qr(f) == ("https://www2.agenciatributaria.gob.es/wlpl/TIKE-CONT/ValidarQRNoVerifactu?"
                                     "nif=B11111111&numserie=T2027-00001&fecha=11-01-2027&importe=12.10")
    with pytest.raises(DatoNoValido):
        verifactu.datos_qr({})


# --- Registro de alta y de anulación (RRSIF arts. 9 a 11; anexo de la Orden) ----------------------------------------

def test_registro_de_alta_con_los_campos_del_reglamento(centro, ids):
    conn = centro
    r1 = verifactu.generar_alta(conn, _factura(conn, ids), T0)
    b = _bloque(conn, r1)
    assert b["IDVersion"] == "1.0" and b["TipoFactura"] == "F2"
    assert b["IDFactura"] == {"IDEmisorFactura": "B11111111", "NumSerieFactura": "T2027-00001",
                              "FechaExpedicionFactura": "11-01-2027"}
    assert b["CuotaTotal"] == "2.10" and b["ImporteTotal"] == "12.10"
    assert b["Desglose"] == [{"Impuesto": "01", "ClaveRegimen": "01", "CalificacionOperacion": "S1",
                              "TipoImpositivo": "21.00", "BaseImponibleOimporteNoSujeto": "10.00",
                              "CuotaRepercutida": "2.10"}]
    assert b["Encadenamiento"] == {"PrimerRegistro": "S"}
    assert b["FechaHoraHusoGenRegistro"] == "2027-01-11T10:00:00+01:00"
    assert b["SistemaInformatico"]["NIF"] == "B99999999" and b["SistemaInformatico"]["IndicadorMultiplesOT"] == "N"
    assert b["TipoHuella"] == "01" and b["Huella"] == verifactu.huella_oficial(verifactu.campos_huella_alta(b))
    # Completa con destinatario, encadenada a la anterior con los primeros 64 caracteres de su huella.
    r2 = verifactu.generar_alta(conn, _factura(conn, ids, tipo="completa"), T0 + timedelta(seconds=5))
    b2 = _bloque(conn, r2)
    assert b2["TipoFactura"] == "F1" and b2["Destinatarios"][0]["IDDestinatario"]["NIF"] == "B00000000"
    assert b2["Encadenamiento"] == {"RegistroAnterior": {
        "IDEmisorFactura": "B11111111", "NumSerieFactura": "T2027-00001", "FechaExpedicionFactura": "11-01-2027",
        "Huella": b["Huella"][:64]}}
    # En verano el huso es +02:00.
    r3 = verifactu.generar_alta(conn, _factura(conn, ids, cuando="2027-07-05T10:00"), datetime(2027, 7, 5, 10))
    assert _bloque(conn, r3)["FechaHoraHusoGenRegistro"].endswith("+02:00")
    with pytest.raises(DatoNoValido, match="ya tiene"):
        verifactu.generar_alta(conn, 1, datetime(2027, 7, 5, 11))


def test_rectificativa_y_anulacion_en_la_misma_cadena(centro, ids):
    conn = centro
    f = _factura(conn, ids)
    verifactu.generar_alta(conn, f, T0)
    r = facturacion.rectificar(conn, f, "Error en el importe", ids["admin"], fecha=LUNES)
    b = _bloque(conn, verifactu.generar_alta(conn, r, T0 + timedelta(minutes=1)))
    assert b["TipoFactura"] == "R5" and b["TipoRectificativa"] == "I"  # rectifica una simplificada, por diferencias
    assert b["FacturasRectificadas"][0]["IDFacturaRectificada"]["NumSerieFactura"] == "T2027-00001"
    assert b["ImporteTotal"] == "-12.10"
    ra = verifactu.generar_anulacion(conn, r, T0 + timedelta(minutes=2))
    a = _bloque(conn, ra)
    assert a["IDFactura"] == {"IDEmisorFacturaAnulada": "B11111111", "NumSerieFacturaAnulada": "R2027-00001",
                              "FechaExpedicionFacturaAnulada": "11-01-2027"}
    assert a["Encadenamiento"]["RegistroAnterior"]["NumSerieFactura"] == "R2027-00001"
    assert a["Huella"] == verifactu.huella_oficial(verifactu.campos_huella_anulacion(a))
    with pytest.raises(DatoNoValido, match="ya está anulado"):
        verifactu.generar_anulacion(conn, r, T0 + timedelta(minutes=3))
    assert verifactu.verificar_cadena(conn, ahora=T0 + timedelta(minutes=5)) == []


def test_sin_datos_del_productor_no_se_genera(conn, ids):
    with db.transaccion(conn):
        facturacion.datos_emisor(conn, "B11111111", "Calle Inventada 2")
    with pytest.raises(verifactu.VerifactuNoDisponible, match="productor"):
        verifactu.generar_alta(conn, _factura(conn, ids), T0)
    assert conn.execute("SELECT COUNT(*) FROM registro_facturacion").fetchone()[0] == 0
    assert set(verifactu.estado(conn)["falta_productor"]) == {"productor_nombre", "productor_nif", "id_sistema"}


def test_con_verifactu_apagado_facturar_no_genera_nada(centro, ids):
    _factura(centro, ids)
    assert centro.execute("SELECT COUNT(*) FROM registro_facturacion").fetchone()[0] == 0
    with pytest.raises(sqlite3.IntegrityError):
        centro.execute("UPDATE facturacion_config SET verifactu_activo = 1")


# --- Integridad, trazabilidad y alarma (Orden arts. 6 y 7) ----------------------------------------------------------

def test_los_registros_no_se_cambian_ni_se_borran(centro, ids):
    verifactu.generar_alta(centro, _factura(centro, ids), T0)
    verifactu.evento(centro, "01", ahora=T0)
    for tabla in ("registro_facturacion", "registro_evento"):
        with pytest.raises(sqlite3.IntegrityError):
            centro.execute(f"UPDATE {tabla} SET huella = 'X'")
        with pytest.raises(sqlite3.IntegrityError):
            centro.execute(f"DELETE FROM {tabla}")


def test_comprobar_la_cadena_detecta_lo_tocado_y_deja_la_alarma(centro, ids):
    conn = centro
    for n in range(3):
        verifactu.generar_alta(conn, _factura(conn, ids), T0 + timedelta(seconds=n))
    ahora = T0 + timedelta(minutes=10)
    assert verifactu.comprobar(conn, ahora=ahora) == []
    assert verifactu.estado(conn)["alarma"] is False
    _quitar_protecciones(conn, "registro_facturacion")
    b = _bloque(conn, 2)
    b["ImporteTotal"] = "1.00"  # alguien cambia el importe del segundo registro
    conn.execute("UPDATE registro_facturacion SET contenido = ? WHERE id = 2", (json.dumps(b),))
    anomalias = verifactu.comprobar(conn, ahora=ahora)
    assert [(a["id"], a["tipo_anomalia"]) for a in anomalias] == [(2, "01")]
    tipos = [f[0] for f in conn.execute("SELECT tipo_evento FROM registro_evento ORDER BY id")]
    assert tipos == ["03", "03", "04"]
    assert verifactu.estado(conn)["alarma"] is True
    # Y no se genera ningún registro nuevo encima de una cadena rota (art. 7.i)... si lo roto es el último.
    conn.execute("UPDATE registro_facturacion SET huella = 'OTRA' WHERE id = 3")
    with pytest.raises(verifactu.VerifactuAnomalia):
        verifactu.generar_alta(conn, _factura(conn, ids), ahora)
    tipos_tras = {a["tipo_anomalia"] for a in verifactu.verificar_cadena(conn, ahora=ahora)}
    assert {"01"} <= tipos_tras


def test_enlace_roto_y_fechas_fuera_de_orden(centro, ids):
    conn = centro
    for n in range(3):
        verifactu.generar_alta(conn, _factura(conn, ids), T0 + timedelta(seconds=n))
    _quitar_protecciones(conn, "registro_facturacion")
    conn.execute("UPDATE registro_facturacion SET anterior_huella = 'ABC' WHERE id = 3")
    conn.execute("UPDATE registro_facturacion SET generado_en = '2027-01-11T09:00:00+01:00' WHERE id = 2")
    codigos = {(a["id"], a["tipo_anomalia"]) for a in verifactu.verificar_cadena(conn, ahora=T0 + timedelta(hours=1))}
    # El id 2 tocado solo en la columna: no coincide con su bloque guardado (03) y queda antes que el 1 (11).
    assert (3, "08") in codigos and (2, "11") in codigos and (2, "03") in codigos
    # Un registro con hora futura: anomalía 13 y no se genera otro hasta corregir el reloj (art. 7.i.2.º).
    conn.execute("UPDATE registro_facturacion SET generado_en = '2027-01-12T10:00:00+01:00' WHERE id = 3")
    assert (3, "13") in {(a["id"], a["tipo_anomalia"]) for a in verifactu.verificar_cadena(conn, ahora=T0)}
    with pytest.raises(verifactu.VerifactuAnomalia, match="reloj"):
        verifactu.generar_alta(conn, _factura(conn, ids), T0 + timedelta(minutes=5))


def test_navegar_por_la_cadena(centro, ids):
    conn = centro
    for n in range(3):
        verifactu.generar_alta(conn, _factura(conn, ids), T0 + timedelta(seconds=n))
    medio = verifactu.navegar(conn, 2, T0 + timedelta(minutes=1))
    assert medio["anterior"] == {"id": 1, "huella_ok": True, "fechas_ok": True}
    assert medio["siguiente"] == {"id": 3, "huella_ok": True, "fechas_ok": True}
    assert verifactu.navegar(conn, 1, T0)["anterior"] is None and verifactu.navegar(conn, 3, T0)["siguiente"] is None


# --- Registro de eventos y conservación (Orden arts. 8 y 9) --------------------------------------------------------

def test_eventos_encadenados_y_resumen_cada_seis_horas(centro, ids):
    conn = centro
    primero = verifactu.evento(conn, "01", ahora=T0)
    assert verifactu.resumen_si_toca(conn, T0 + timedelta(hours=5)) is None
    verifactu.generar_alta(conn, _factura(conn, ids), T0 + timedelta(hours=1))
    rid = verifactu.resumen_si_toca(conn, T0 + timedelta(hours=6))
    ev = json.loads(conn.execute("SELECT contenido FROM registro_evento WHERE id = ?", (rid,)).fetchone()[0])
    assert ev["TipoEvento"] == "10"
    resumen = ev["DatosPropiosEvento"]["ResumenEventos"]
    assert resumen["NumeroDeRegistrosFacturacionAltaGenerados"] == 1 and resumen["SumaImporteTotalAlta"] == "12.10"
    assert ev["Encadenamiento"]["EventoAnterior"]["TipoEvento"] == "01"
    assert ev["HuellaEvento"] == verifactu.huella_oficial(verifactu.campos_huella_evento(ev))
    primer = json.loads(conn.execute("SELECT contenido FROM registro_evento WHERE id = ?", (primero,)).fetchone()[0])
    assert primer["Encadenamiento"] == {"PrimerEvento": "S"}
    # Sin eventos en las 6 horas siguientes, el resumen se genera igual y lo dice (art. 9.2).
    vacio = verifactu.resumen_si_toca(conn, T0 + timedelta(hours=12))
    ev2 = json.loads(conn.execute("SELECT contenido FROM registro_evento WHERE id = ?", (vacio,)).fetchone()[0])
    assert ev2["DatosPropiosEvento"]["ResumenEventos"]["TipoEvento"] == []
    assert ev2["OtrosDatosEvento"] == "Sin eventos en el periodo"
    assert verifactu.resumen_si_toca(conn, T0 + timedelta(hours=13), al_cerrar=True) is not None
    assert verifactu.verificar_cadena(conn, ahora=T0 + timedelta(hours=14), tabla="registro_evento") == []


def test_exportar_un_periodo_con_su_evento(centro, ids):
    conn = centro
    verifactu.generar_alta(conn, _factura(conn, ids), T0)
    verifactu.generar_alta(conn, _factura(conn, ids, cuando="2027-02-01T10:00"), datetime(2027, 2, 1, 10))
    salida = json.loads(verifactu.exportar(conn, "2027-01-01", "2027-01-31", datetime(2027, 2, 2, 9)))
    assert len(salida["registros"]) == 1 and "RegistroAlta" in salida["registros"][0]
    ev = json.loads(conn.execute("SELECT contenido FROM registro_evento WHERE tipo_evento = '08'").fetchone()[0])
    datos = ev["DatosPropiosEvento"]["ExportacionRegFacturacionPeriodo"]
    assert datos["NumeroDeRegistrosFacturacionAltaExportados"] == 1
    assert datos["RegistrosFacturacionExportadosDejanDeConservarse"] == "N"
    assert conn.execute("SELECT COUNT(*) FROM registro_facturacion").fetchone()[0] == 2  # se siguen conservando
    with pytest.raises(DatoNoValido):
        verifactu.exportar(conn, "2027-02-01", "2027-01-01")


# --- Cola de envío apagada (Orden art. 16) --------------------------------------------------------------------------

def test_cola_de_envio_apagada_con_control_de_flujo(centro, ids):
    conn = centro
    for n in range(2):
        verifactu.generar_alta(conn, _factura(conn, ids), T0 + timedelta(seconds=n))
    r = verifactu.procesar_cola(conn)
    assert r["enviados"] == 0 and r["pendientes"] == 2 and "apagado" in r["motivo"]
    e = verifactu.estado(conn)
    assert e["envio_aeat"] is False and e["aviso_envio"].startswith("Faltan 2 registros")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE verifactu_sistema SET envio_activo = 1")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM cola_envio_aeat")
    # 60 segundos entre envíos o 1.000 registros, lo que llegue antes.
    assert verifactu.siguiente_lote(conn, T0 + timedelta(seconds=30), ultimo_envio=T0) == []
    assert verifactu.siguiente_lote(conn, T0 + timedelta(seconds=60), ultimo_envio=T0) == [1, 2]
    assert verifactu.siguiente_lote(conn, T0) == [1, 2]


# --- Huecos: documentos de la AEAT que faltan ----------------------------------------------------------------------

def test_huecos_fallan_con_su_nombre():
    for funcion, nombre in ((verifactu.xml_registro, "xml"), (verifactu.firmar, "firma"),
                            (verifactu.remitir, "envio")):
        with pytest.raises(verifactu.VerifactuNoDisponible, match=f"Hueco «{nombre}»"):
            funcion({})
    assert set(verifactu.HUECOS) == {"xml", "firma", "envio"}


# Documentos que faltan y dónde van (docs/fuentes/aeat/README.md). Sin ellos, su prueba se salta y dice por qué; con
# ellos, falla hasta que una tanda implemente el hueco con el documento delante y sus ejemplos.
AEAT = Path(__file__).resolve().parents[2] / "docs" / "fuentes" / "aeat"
DOCUMENTOS = {"xml": AEAT / "xsd", "firma": AEAT / "firma.pdf", "envio": AEAT / "servicio-web.pdf"}


def _documento(hueco: str) -> None:
    ruta = DOCUMENTOS[hueco]
    presente = any(ruta.glob("*.xsd")) if ruta.suffix == "" and ruta.is_dir() else ruta.is_file()
    if not presente:
        pytest.skip(f"Hueco «{hueco}»: falta {ruta.relative_to(AEAT.parents[2])} (ver docs/fuentes/aeat/README.md)")
    pytest.fail(f"Ya está {ruta.name}: implementa el hueco «{hueco}» con el documento y convierte sus ejemplos en esta"
                " prueba.")


def test_registro_valida_con_el_xsd_de_la_aeat():
    """Con el XSD: `xml_registro` escribe el registro de alta de la demo y valida contra el esquema."""
    _documento("xml")


def test_firma_xades_de_los_registros():
    """Con la política de firma: `firmar` firma un registro y la firma se comprueba (Orden art. 6.d)."""
    _documento("firma")


def test_envio_al_entorno_de_pruebas_de_la_aeat():
    """Con el servicio web: `remitir` arma un lote como el de sus ejemplos (Orden art. 16). Nada se envía de verdad."""
    _documento("envio")
