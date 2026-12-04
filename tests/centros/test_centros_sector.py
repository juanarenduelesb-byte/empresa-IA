"""Módulos de Peluquería y Estética (C3): fórmula de color, comisiones, stock, archivos, consentimientos y
avisos. Todo inventado; el centro es el de conftest (peluquería, lunes 11/01/2027)."""

import base64
import hashlib
import sqlite3
import struct
import zlib

import pytest
from centros import agenda, archivos, avisos, comisiones, consentimientos, db, formulas, perfiles, stock
from centros.caja import Linea, Pago, anular, cobrar
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido, NoEncontrado
from conftest import LUNES

CORTE = "Corte de pelo"  # 18,00 € de ejemplo
CHAMPU = "Champú de uso diario"  # 12,00 € de ejemplo


def png(ancho=300, alto=120) -> bytes:
    """PNG válido en blanco, hecho a mano (biblioteca estándar), para simular la firma de la tablet."""
    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))
    filas = b"".join(b"\x00" + b"\xff" * ancho for _ in range(alto))
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 0, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(filas)) + trozo(b"IEND", b""))


FIRMA = base64.b64encode(png()).decode()
JPEG = b"\xff\xd8\xff\xe0" + b"foto inventada" * 20


def cita(conn, ids, hora, dia=LUNES, persona=0, cliente=0, servicio=CORTE, forzar=False):
    return agenda.crear_cita(conn, ids["c"][cliente], ids["p"][persona], ids["serv"][servicio], f"{dia}T{hora}",
                             sala_id=ids["s"][persona], forzar_horario=forzar)


def test_migracion_3_y_tablas(conn):
    assert db.version(conn) >= 3
    tablas = {f[0] for f in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"formula_color", "movimiento_stock", "archivo_cliente", "consentimiento", "consentimiento_revocado",
            "aviso_config", "aviso"} <= tablas


# --- Comisiones ---


def _porcentajes(conn, persona, servicios_bp, productos_bp):
    conn.execute("UPDATE persona SET comision_servicios_bp = ?, comision_productos_bp = ? WHERE id = ?",
                 (servicios_bp, productos_bp, persona))


def test_comisiones_por_servicio_y_producto(conn, ids):
    uno, dos = ids["p"]
    _porcentajes(conn, uno, 1000, 500)  # 10 % servicios y 5 % producto
    _porcentajes(conn, dos, 2000, 0)
    conn.execute("UPDATE producto SET stock = 10")
    c1, c2 = cita(conn, ids, "10:00"), cita(conn, ids, "10:00", persona=1, cliente=1)
    cobrar(conn, f"{LUNES}T10:30", ids["admin"],
           [Linea("servicio", ids["serv"][CORTE], cita_id=c1),
            Linea("producto", ids["prod"][CHAMPU], cantidad=2, persona_id=uno)],
           [Pago("tarjeta", 1800 + 2400)], cliente_id=ids["c"][0])
    cobrar(conn, f"{LUNES}T10:40", ids["admin"], [Linea("servicio", ids["serv"][CORTE], cita_id=c2)],
           [Pago("efectivo", 1800)], cliente_id=ids["c"][1])
    r = {x["persona_id"]: x for x in comisiones.calcular(conn, LUNES, LUNES)}
    assert r[uno]["base_servicios_cent"] == 1800 and r[uno]["comision_servicios_cent"] == 180
    assert r[uno]["base_productos_cent"] == 2400 and r[uno]["comision_productos_cent"] == 120
    assert r[uno]["total_cent"] == 300
    assert r[dos]["total_cent"] == 360
    # Cambiar el porcentaje después no cambia lo ya cobrado.
    _porcentajes(conn, uno, 5000, 5000)
    assert {x["persona_id"]: x for x in comisiones.calcular(conn, LUNES, LUNES)}[uno]["total_cent"] == 300
    # Solo las de una persona.
    assert [x["persona_id"] for x in comisiones.calcular(conn, LUNES, LUNES, persona_id=dos)] == [dos]


def test_comisiones_bono_ticket_anulado_y_redondeo(conn, ids):
    uno = ids["p"][0]
    _porcentajes(conn, uno, 1000, 0)
    corte = ids["serv"][CORTE]
    # Venta de bono: cuenta como servicio para quien lo vende.
    cobrar(conn, f"{LUNES}T10:00", ids["admin"],
           [Linea("bono", corte, precio_unit_cent=5000, sesiones=3, persona_id=uno)], [Pago("efectivo", 5000)],
           cliente_id=ids["c"][0])
    bono = conn.execute("SELECT id FROM bono").fetchone()["id"]
    # La sesión gastada vale 0 € y no da comisión otra vez.
    c1 = cita(conn, ids, "11:00")
    cobrar(conn, f"{LUNES}T11:30", ids["admin"], [Linea("servicio", corte, cita_id=c1, bono_id=bono)], [],
           cliente_id=ids["c"][0])
    # Tres servicios de 0,05 €: 1,5 céntimos de comisión se redondean una vez (2), no tres veces (3).
    for minuto in ("12:00", "12:01", "12:02"):
        cobrar(conn, f"{LUNES}T{minuto}", ids["admin"], [Linea("servicio", corte, precio_unit_cent=5, persona_id=uno)],
               [Pago("efectivo", 5)])
    # Un ticket anulado no cuenta.
    anulado = cobrar(conn, f"{LUNES}T13:00", ids["admin"],
                     [Linea("servicio", corte, precio_unit_cent=10000, persona_id=uno)], [Pago("tarjeta", 10000)])
    anular(conn, anulado, "Cobrado por error", ids["admin"], f"{LUNES}T13:05")
    (r,) = comisiones.calcular(conn, LUNES, LUNES)
    assert r["base_servicios_cent"] == 5000 + 0 + 15
    assert r["comision_servicios_cent"] == 500 + 2


def test_producto_sin_persona_es_de_quien_cobra(conn, ids):
    conn.execute("UPDATE producto SET stock = 3")
    tid = cobrar(conn, f"{LUNES}T10:00", ids["p"][1], [Linea("producto", ids["prod"][CHAMPU])], [Pago("bizum", 1200)])
    assert conn.execute("SELECT persona_id FROM linea_ticket WHERE ticket_id = ?", (tid,)).fetchone()[0] == ids["p"][1]


def test_comisiones_fechas_no_validas(conn):
    with pytest.raises(DatoNoValido):
        comisiones.calcular(conn, "2027-02-01", "2027-01-01")
    with pytest.raises(DatoNoValido):
        comisiones.calcular(conn, "ayer", "hoy")


# --- Stock ---


def test_stock_venta_entrada_ajuste_y_minimo(conn, ids):
    champu = ids["prod"][CHAMPU]  # mínimo 3 en el perfil
    assert stock.entrada(conn, champu, 6, ids["admin"], "pedido inventado") == 6
    # Dos líneas del mismo producto: cada movimiento lleva el stock que dejó.
    cobrar(conn, f"{LUNES}T10:00", ids["admin"], [Linea("producto", champu), Linea("producto", champu, cantidad=2)],
           [Pago("efectivo", 3600)])
    movs = stock.movimientos(conn, champu)
    assert [(m["motivo"], m["cantidad"], m["stock_despues"]) for m in movs] == [
        ("venta", -2, 3), ("venta", -1, 5), ("entrada", 6, 6)]
    assert [p["id"] for p in stock.bajo_minimo(conn) if p["id"] == champu] == [champu]
    with pytest.raises(DatoNoValido, match="nota"):
        stock.ajuste(conn, champu, 2, ids["admin"])
    assert stock.ajuste(conn, champu, 2, ids["admin"], "rotura de un bote") == -1
    assert stock.ajuste(conn, champu, 2, ids["admin"], "recuento") == 0  # cuadra: sin movimiento
    assert len(stock.movimientos(conn, champu)) == 4
    assert {p["id"]: p["faltan"] for p in stock.bajo_minimo(conn)}[champu] == 1


def test_stock_entradas_no_validas_y_movimientos_inmutables(conn, ids):
    champu = ids["prod"][CHAMPU]
    for mal in (0, -3, True, 10001):
        with pytest.raises(DatoNoValido):
            stock.entrada(conn, champu, mal, ids["admin"])
    with pytest.raises(NoEncontrado):
        stock.entrada(conn, 999, 1, ids["admin"])
    stock.entrada(conn, champu, 1, ids["admin"])
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("UPDATE movimiento_stock SET cantidad = 100")
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM movimiento_stock")


# --- Fórmula de color ---


def test_formula_de_color(conn, ids):
    c1 = cita(conn, ids, "10:00", servicio="Tinte de raíz")
    f1 = formulas.registrar(conn, ids["c"][0], ids["p"][0], "Marca Inventada", "6.1", fecha="2026-11-02",
                            oxidante="20 vol", proporcion="1:1,5", tiempo_min=35, zona="raíz")
    f2 = formulas.registrar(conn, ids["c"][0], ids["p"][0], "Marca Inventada", "6.3", cita_id=c1, tiempo_min=30)
    lista = formulas.de_cliente(conn, ids["c"][0])
    assert [f["id"] for f in lista] == [f2, f1]  # la última primero
    assert lista[0]["fecha"] == LUNES  # la fecha sale de la cita
    assert formulas.de_cliente(conn, ids["c"][1]) == []


def test_formula_no_valida(conn, ids):
    c_otro = cita(conn, ids, "10:00", cliente=1)
    with pytest.raises(DatoNoValido, match="otro cliente"):
        formulas.registrar(conn, ids["c"][0], ids["p"][0], "Marca", "7", cita_id=c_otro)
    with pytest.raises(DatoNoValido, match="marca y el tono"):
        formulas.registrar(conn, ids["c"][0], ids["p"][0], " ", "7")
    with pytest.raises(DatoNoValido, match="240"):
        formulas.registrar(conn, ids["c"][0], ids["p"][0], "Marca", "7", tiempo_min=500)
    with pytest.raises(NoEncontrado):
        formulas.registrar(conn, 999, ids["p"][0], "Marca", "7")


# --- Archivos (fotos antes y después) ---


def b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode()


def test_fotos_se_guardan_por_huella_y_se_comprueban(conn, ids, tmp_path):
    a1 = archivos.guardar(conn, tmp_path, ids["c"][0], "foto_antes", b64(JPEG), ids["p"][0], zona="mejilla")
    a2 = archivos.guardar(conn, tmp_path, ids["c"][0], "foto_despues", b64(png()), ids["p"][0], zona="mejilla")
    a3 = archivos.guardar(conn, tmp_path, ids["c"][1], "foto_antes", b64(JPEG), ids["p"][0])  # mismo contenido
    sha = hashlib.sha256(JPEG).hexdigest()
    assert (tmp_path / sha[:2] / sha).read_bytes() == JPEG
    assert len([p for p in tmp_path.rglob("*") if p.is_file()]) == 2  # el repetido no se duplica
    fila, datos = archivos.leer(conn, tmp_path, a2)
    assert fila["mime"] == "image/png" and datos.startswith(b"\x89PNG")
    assert [a["id"] for a in archivos.de_cliente(conn, ids["c"][0])] == [a1, a2]
    assert archivos.leer(conn, tmp_path, a3)[1] == JPEG
    # Si alguien cambia el archivo en el disco, no se entrega.
    (tmp_path / sha[:2] / sha).write_bytes(JPEG + b"cambiado")
    with pytest.raises(DatoNoValido, match="modificado"):
        archivos.leer(conn, tmp_path, a1)


def test_archivos_no_validos(conn, ids, tmp_path):
    pdf = b"%PDF-1.4 documento inventado"
    with pytest.raises(DatoNoValido, match="JPEG"):
        archivos.guardar(conn, tmp_path, ids["c"][0], "foto_antes", b64(b"MZ\x90\x00programa"), ids["p"][0])
    with pytest.raises(DatoNoValido, match="JPEG"):
        archivos.guardar(conn, tmp_path, ids["c"][0], "foto_antes", b64(pdf), ids["p"][0])
    assert archivos.guardar(conn, tmp_path, ids["c"][0], "documento", b64(pdf), ids["p"][0])
    with pytest.raises(DatoNoValido, match="base64"):
        archivos.guardar(conn, tmp_path, ids["c"][0], "documento", "no es base64!", ids["p"][0])
    with pytest.raises(DatoNoValido, match="MB"):
        archivos.guardar(conn, tmp_path, ids["c"][0], "foto_antes", b64(JPEG + b"0" * archivos.MAX_BYTES),
                         ids["p"][0])
    c_otro = cita(conn, ids, "10:00", cliente=1)
    with pytest.raises(DatoNoValido, match="otro cliente"):
        archivos.guardar(conn, tmp_path, ids["c"][0], "foto_antes", b64(JPEG), ids["p"][0], cita_id=c_otro)
    with pytest.raises(NoEncontrado):
        archivos.guardar(conn, tmp_path, 999, "foto_antes", b64(JPEG), ids["p"][0])


# --- Consentimientos ---

PELU = perfiles.cargar("peluqueria").consentimientos


@pytest.mark.parametrize("sector", ["peluqueria", "estetica"])
def test_los_consentimientos_del_perfil_tienen_plantilla(sector):
    perfil = perfiles.cargar(sector)
    assert {p["nombre"] for p in consentimientos.disponibles(perfil.consentimientos)} == set(perfil.consentimientos)


def test_firmar_guarda_documento_firma_y_huellas(conn, ids):
    from datetime import datetime

    momento = datetime(2027, 1, 11, 10, 5, 30)
    cid = consentimientos.firmar(conn, ids["c"][0], "Prueba de alergia al tinte", FIRMA, ids["p"][0], PELU,
                                 explicacion="Prueba detrás de la oreja; esperar 48 horas.", momento=momento)
    c = consentimientos.ver(conn, cid)
    assert c["firmado_en"] == "2027-01-11T10:05:30"
    assert "Cliente A Inventado" in c["documento"] and "el 11/01/2027 a las 10:05:30" in c["documento"]
    assert consentimientos.AVISO_BORRADOR in c["documento"]
    assert "esperar 48 horas" in c["documento"]
    assert c["documento_sha256"] == hashlib.sha256(c["documento"].encode("utf-8")).hexdigest()
    assert c["firma_sha256"] == hashlib.sha256(png()).hexdigest()
    assert c["firma"] == "data:image/png;base64," + FIRMA
    assert c["integro"] is True
    assert consentimientos.vigente(conn, ids["c"][0], "Prueba de alergia al tinte")
    # El documento compuesto es siempre el mismo con los mismos datos (la huella se puede recalcular).
    plantilla = consentimientos.plantillas()["Prueba de alergia al tinte"]
    otra = consentimientos.componer({"nombre": "Peluquería Ficticia Ejemplo", "nif": None},
                                    {"id": ids["c"][0], "nombre": "Cliente A", "apellidos": "Inventado"},
                                    "Prueba de alergia al tinte", plantilla,
                                    "Prueba detrás de la oreja; esperar 48 horas.", "2027-01-11T10:05:30")
    assert otra == c["documento"]


def test_consentimiento_no_se_cambia_ni_se_borra_y_se_retira(conn, ids):
    cid = consentimientos.firmar(conn, ids["c"][0], "Comunicaciones comerciales", FIRMA, ids["p"][0], PELU)
    for sql in ("UPDATE consentimiento SET documento = 'otro'", "DELETE FROM consentimiento"):
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute(sql)
    consentimientos.revocar(conn, cid, ids["admin"], "lo pide el cliente")
    assert not consentimientos.vigente(conn, ids["c"][0], "Comunicaciones comerciales")
    assert consentimientos.de_cliente(conn, ids["c"][0])[0]["revocado_en"]
    with pytest.raises(DatoNoValido, match="ya estaba"):
        consentimientos.revocar(conn, cid, ids["admin"])
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM consentimiento_revocado")
    assert consentimientos.verificar(conn, cid)


def test_firmas_no_validas(conn, ids):
    c = ids["c"][0]
    with pytest.raises(DatoNoValido, match="explicado"):
        consentimientos.firmar(conn, c, "Prueba de alergia al tinte", FIRMA, ids["p"][0], PELU)
    with pytest.raises(DatoNoValido, match="no tiene el consentimiento"):
        consentimientos.firmar(conn, c, "Fotodepilación", FIRMA, ids["p"][0], PELU, explicacion="x")
    with pytest.raises(DatoNoValido, match="PNG"):
        consentimientos.firmar(conn, c, "Comunicaciones comerciales", b64(JPEG), ids["p"][0], PELU)
    with pytest.raises(DatoNoValido, match="tamaño"):
        consentimientos.firmar(conn, c, "Comunicaciones comerciales", b64(png(20, 5) + b"\x00" * 200), ids["p"][0],
                               PELU)
    with pytest.raises(DatoNoValido, match="base64"):
        consentimientos.firmar(conn, c, "Comunicaciones comerciales", "%%%", ids["p"][0], PELU)
    with pytest.raises(NoEncontrado):
        consentimientos.firmar(conn, 999, "Comunicaciones comerciales", FIRMA, ids["p"][0], PELU)
    assert conn.execute("SELECT COUNT(*) FROM consentimiento").fetchone()[0] == 0


# --- Avisos ---


def _con_contacto(conn, nombre, acepta=True, nacimiento=None, telefono="600000099", email=None):
    return crear_cliente(conn, nombre, "Inventado", telefono=telefono, email=email, acepta_comunicaciones=acepta,
                         fecha_nacimiento=nacimiento)


def test_avisos_apagados_no_preparan_nada(conn, ids):
    agenda.crear_cita(conn, _con_contacto(conn, "Ana"), ids["p"][0], ids["serv"][CORTE], f"{LUNES}T10:00",
                      sala_id=ids["s"][0])
    assert all(not t["activo"] for t in avisos.config(conn))
    from datetime import date

    assert avisos.generar(conn, date(2027, 1, 10)) == []


def test_recordatorio_la_vispera_sin_duplicar(conn, ids):
    from datetime import date

    avisos.cambiar_config(conn, "recordatorio", activo=True)
    sin_comerciales = _con_contacto(conn, "Berta", acepta=False)
    sin_contacto = crear_cliente(conn, "Carla", "Inventada")
    c1 = agenda.crear_cita(conn, sin_comerciales, ids["p"][0], ids["serv"][CORTE], f"{LUNES}T10:00",
                           sala_id=ids["s"][0])
    agenda.crear_cita(conn, sin_contacto, ids["p"][1], ids["serv"][CORTE], f"{LUNES}T10:00", sala_id=ids["s"][1])
    anulada = agenda.crear_cita(conn, sin_comerciales, ids["p"][0], ids["serv"][CORTE], f"{LUNES}T12:00",
                                sala_id=ids["s"][0])
    agenda.anular_cita(conn, anulada)
    domingo = date(2027, 1, 10)
    nuevos = avisos.generar(conn, domingo)
    lista = avisos.del_dia(conn, "2027-01-10")
    assert len(nuevos) == 1 and lista[0]["cita_id"] == c1  # sin contacto o anulada: nada
    assert lista[0]["canal"] == "telefono" and "mañana a las 10:00" in lista[0]["texto"]
    assert avisos.generar(conn, domingo) == []  # otra vez el mismo día: no duplica
    avisos.marcar(conn, nuevos[0], "hecho_a_mano")
    with pytest.raises(DatoNoValido, match="resuelto"):
        avisos.marcar(conn, nuevos[0], "descartado")


def test_cumpleanos_solo_con_permiso_y_29_de_febrero(conn, ids):
    from datetime import date

    avisos.cambiar_config(conn, "cumpleanos", activo=True)
    si = _con_contacto(conn, "Dora", nacimiento="1990-02-28", email="dora@ejemplo.invalid", telefono=None)
    bisiesto = _con_contacto(conn, "Eva", nacimiento="1992-02-29")
    _con_contacto(conn, "Fina", acepta=False, nacimiento="1985-02-28")
    nuevos = avisos.generar(conn, date(2027, 2, 28))
    assert {a["cliente_id"] for a in avisos.del_dia(conn, "2027-02-28")} == {si, bisiesto}
    assert len(nuevos) == 2
    assert {a["canal"] for a in avisos.del_dia(conn, "2027-02-28")} == {"email", "telefono"}
    avisos.generar(conn, date(2028, 2, 28))
    assert {a["cliente_id"] for a in avisos.del_dia(conn, "2028-02-28")} == {si}  # 2028 es bisiesto: Eva, el 29


def test_sin_venir_y_resena(conn, ids):
    from datetime import date

    avisos.cambiar_config(conn, "sin_venir", activo=True, dias=60)
    with pytest.raises(DatoNoValido, match="enlace"):  # sin enlace de Google no se piden reseñas
        avisos.cambiar_config(conn, "resena", activo=True)
    assert not {t["tipo"]: t for t in avisos.config(conn)}["resena"]["activo"]  # y no queda a medias
    avisos.cambiar_config(conn, "resena", activo=True, enlace="https://ejemplo.invalid/resena-inventada")
    hace_tiempo = _con_contacto(conn, "Gema")
    con_cita_futura = _con_contacto(conn, "Hugo")
    reciente = _con_contacto(conn, "Iris")
    corte, p, s = ids["serv"][CORTE], ids["p"][0], ids["s"][0]
    for cliente, dia in ((hace_tiempo, "2026-11-02"), (con_cita_futura, "2026-11-03"), (reciente, LUNES)):
        cid = agenda.crear_cita(conn, cliente, p, corte, f"{dia}T10:00", sala_id=s)
        conn.execute("UPDATE cita SET estado = 'hecha' WHERE id = ?", (cid,))
    agenda.crear_cita(conn, con_cita_futura, p, corte, "2027-01-20T10:00", sala_id=s)
    martes = date(2027, 1, 12)
    avisos.generar(conn, martes)
    por_tipo = {(a["tipo"], a["cliente_id"]) for a in avisos.del_dia(conn, "2027-01-12")}
    assert por_tipo == {("sin_venir", hace_tiempo), ("resena", reciente)}
    # Otra cita hecha y otra petición de reseña dentro de 180 días: no se vuelve a pedir.
    cid = agenda.crear_cita(conn, reciente, p, corte, "2027-01-13T10:00", sala_id=s)
    conn.execute("UPDATE cita SET estado = 'hecha' WHERE id = ?", (cid,))
    assert avisos.generar(conn, date(2027, 1, 14)) == []


def test_config_avisos_no_valida(conn):
    with pytest.raises(NoEncontrado):
        avisos.cambiar_config(conn, "whatsapp", activo=True)
    with pytest.raises(DatoNoValido):
        avisos.cambiar_config(conn, "cumpleanos", dias=10)
    with pytest.raises(DatoNoValido):
        avisos.cambiar_config(conn, "sin_venir", dias=0)
