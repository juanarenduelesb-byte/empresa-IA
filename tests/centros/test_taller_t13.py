"""T13 (14/12/2026): avisos del taller (TA4) y VERI*FACTU enchufado como en centros (TA5).

Avisos, reutilizando `avisos.py`: ITV y revisión por coche, coche listo al pasar la orden a «listo» y facturas del
taller sin cobrar (con el cobro de la factura, que faltaba desde T11). **Nada sale solo**: se preparan y recepción los
manda con un toque; estos cuatro no pueden ir «también por correo» automático (lo impide la base).

Del RD 1457/1986 (texto consolidado del BOE, copia literal en `servicios/oficios/taller/normativa.md`) solo se usa:
- art. 14.7.2: «La presentación del resguardo será necesaria tanto para la recogida del presupuesto, como para la
  retirada del vehículo» → el aviso de coche listo pide que traiga el resguardo de depósito;
- art. 15.2: los gastos de estancia corren cuando, «reparado el vehículo, y puesto en conocimiento del usuario este
  hecho», no lo retira en tres días hábiles → preparar el aviso no es avisar: no apunta nada en la orden.
La ITV no se calcula (no se ha leído su norma): se avisa de la fecha apuntada a mano en la ficha. Qué aviso es
comercial lo dirá el abogado (hipótesis, como en centros). Taller, clientes y matrículas inventados.
"""

import base64
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import (
    avisos,
    caja,
    correo,
    db,
    demo,
    factura_taller,
    facturacion,
    orden_taller,
    perfiles,
    presupuesto_taller,
    recepcion,
    siniestro_taller,
    vehiculos,
    verifactu,
)
from centros.errores import CajaCerrada, DatoNoValido
from fastapi.testclient import TestClient

DIA = "2027-01-11"  # lunes
HOY = date.fromisoformat(DIA)
MOMENTO = datetime.fromisoformat(f"{DIA}T09:00")
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
FIRMA = base64.b64encode(demo.firma_demo(1)).decode()
FIRMA_CLIENTE = base64.b64encode(demo.firma_demo(2)).decode()
DOMICILIO = "Calle Ficticia 1, 28000 Ciudad Demo"
NORMATIVA = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "taller" / "normativa.md"


def _nuevo(sector="taller"):
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, sector, hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    return conn


@pytest.fixture
def taller():
    return _nuevo()


def _persona(conn, rol="recepcion"):
    return conn.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()[0]


def _h(horas):
    return MOMENTO + timedelta(hours=horas)


def _cliente(conn, acepta=True, nombre="Cliente Inventado T13", telefono="600000013", email=None):
    cid = conn.execute("INSERT INTO cliente (nombre, telefono, email, acepta_comunicaciones, creado)"
                       " VALUES (?, ?, ?, ?, ?)", (nombre, telefono, email, int(acepta), f"{DIA}T08:00")).lastrowid
    return cid


def _vehiculo(conn, cliente, matricula="0000TCE", **datos):
    datos = {"matricula": matricula, "marca": "Marca Inventada", "modelo": "Modelo Ejemplo", "km": 50000, **datos}
    return vehiculos.crear(conn, cliente, datos, _persona(conn), momento=MOMENTO - timedelta(days=300))


def _encender(conn, tipo, dias=None):
    avisos.cambiar_config(conn, tipo, activo=True, dias=dias)


def _de(conn, tipo, **donde):
    filtro = "".join(f" AND {k} = ?" for k in donde)
    return [dict(f) for f in conn.execute(f"SELECT * FROM aviso WHERE tipo = ?{filtro} ORDER BY id",
                                          (tipo, *donde.values()))]


def _orden(conn, vid, cliente):
    """Orden con mano de obra (2 h, 100 €) y una pieza (80 €): 180 € aceptados."""
    momento = MOMENTO - timedelta(hours=2)
    p = _persona(conn)
    oid = recepcion.abrir(conn, vid, p, perfiles.cargar("taller"), 51000, combustible=2, motivo="Ruido al frenar",
                          momento=momento)
    ids = [presupuesto_taller.anadir_trabajo(conn, oid, p, descripcion="Cambiar pastillas", mano_obra_decimas=20,
                                             precio_unit_cent=10000, momento=momento + timedelta(minutes=5)),
           presupuesto_taller.anadir_trabajo(conn, oid, p, tipo="pieza", descripcion="Pastillas delanteras",
                                             precio_unit_cent=8000, momento=momento + timedelta(minutes=6))]
    pid = presupuesto_taller.presentar(conn, oid, p, FIRMA, entrega_dias_habiles=2, cliente_domicilio=DOMICILIO,
                                       momento=momento + timedelta(minutes=10))
    presupuesto_taller.aceptar(conn, pid, p, FIRMA_CLIENTE, "Cliente Inventado T13",
                               momento=momento + timedelta(minutes=20), trabajos=ids)
    assert conn.execute("SELECT cliente_id FROM orden WHERE id = ?", (oid,)).fetchone()[0] == cliente
    return oid


def _listo(conn, oid, horas=1):
    orden_taller.cambiar_estado(conn, oid, "listo", _persona(conn), momento=_h(horas))


def _facturada(conn, matricula="0000TCF"):
    cid = _cliente(conn, telefono="600000014")
    oid = _orden(conn, _vehiculo(conn, cid, matricula), cid)
    _listo(conn, oid)
    fid = factura_taller.emitir(conn, oid, _persona(conn), FIRMA, "entregadas", momento=_h(2))
    return cid, oid, fid


# --- La base ------------------------------------------------------------------------------------------------------

def test_cuatro_avisos_nuevos_apagados_y_la_base_no_deja_que_salgan_solos_por_correo(taller):
    conf = {f["tipo"]: dict(f) for f in taller.execute("SELECT * FROM aviso_config")}
    assert {t: (conf[t]["activo"], conf[t]["dias"], conf[t]["por_correo"]) for t in avisos.TIPOS_TALLER} == {
        "itv": (0, 30, 0), "revision_coche": (0, 30, 0), "coche_listo": (0, None, 0), "factura_sin_cobrar": (0, 7, 0)}
    assert vehiculos.AVISO_DIAS == 30  # los 30 días son el plazo con el que ya avisa la ficha, no de ninguna norma
    for tipo in avisos.TIPOS_TALLER:
        with pytest.raises(DatoNoValido, match="no salen solos"):
            avisos.cambiar_config(taller, tipo, por_correo=True)
        with pytest.raises(sqlite3.IntegrityError):
            taller.execute("UPDATE aviso_config SET por_correo = 1 WHERE tipo = ?", (tipo,))
    avisos.cambiar_config(taller, "recordatorio", por_correo=True)  # los de centros, como siempre
    assert {t["tipo"]: t for t in avisos.config(taller)}["itv"]["solo_a_mano"] is True


# --- ITV y revisión por coche -------------------------------------------------------------------------------------

def test_itv_por_coche_desde_los_dias_de_antes_hasta_la_fecha_y_solo_a_quien_acepta(taller):
    _encender(taller, "itv")
    acepta, no_acepta = _cliente(taller), _cliente(taller, acepta=False, telefono="600000015")
    itv = (HOY + timedelta(days=20)).isoformat()
    v1 = _vehiculo(taller, acepta, "0000ITA", proxima_itv=itv)
    v2 = _vehiculo(taller, no_acepta, "0000ITB", proxima_itv=itv)
    v3 = _vehiculo(taller, acepta, "0000ITC", proxima_itv=(HOY + timedelta(days=40)).isoformat())
    v4 = _vehiculo(taller, acepta, "0000ITD", proxima_itv=(HOY - timedelta(days=1)).isoformat())
    avisos.generar(taller, HOY)
    a = _de(taller, "itv", vehiculo_id=v1)
    assert len(a) == 1 and a[0]["cliente_id"] == acepta and a[0]["canal"] == "telefono"
    assert "0000ITA" in a[0]["texto"] and itv[8:10] + "/" + itv[5:7] + "/" + itv[:4] in a[0]["texto"]
    assert not _de(taller, "itv", vehiculo_id=v2)  # no acepta comunicaciones: la ITV es comercial
    assert not _de(taller, "itv", vehiculo_id=v3)  # todavía faltan más de 30 días
    assert not _de(taller, "itv", vehiculo_id=v4)  # ya pasó: la ficha lo dice, el aviso no insiste
    avisos.generar(taller, HOY)
    avisos.generar(taller, HOY + timedelta(days=1))
    assert len(_de(taller, "itv", vehiculo_id=v1)) == 1  # uno por fecha apuntada, aunque se genere cada día
    vehiculos.cambiar(taller, v1, {"proxima_itv": (HOY + timedelta(days=25)).isoformat()}, HOY)
    avisos.generar(taller, HOY + timedelta(days=1))
    assert len(_de(taller, "itv", vehiculo_id=v1)) == 2  # fecha nueva, aviso nuevo
    avisos.cambiar_config(taller, "itv", dias=45)
    avisos.generar(taller, HOY + timedelta(days=1))
    assert len(_de(taller, "itv", vehiculo_id=v3)) == 1


def test_revision_por_coche_ni_de_baja_ni_con_el_coche_en_el_taller(taller):
    _encender(taller, "revision_coche", dias=10)
    cid = _cliente(taller)
    fecha = (HOY + timedelta(days=5)).isoformat()
    libre = _vehiculo(taller, cid, "0000RVA", proxima_revision=fecha)
    de_baja = _vehiculo(taller, cid, "0000RVB", proxima_revision=fecha)
    dentro = _vehiculo(taller, cid, "0000RVC", proxima_revision=fecha)
    vehiculos.cambiar(taller, de_baja, {"baja": "vendido"}, HOY)
    _orden(taller, dentro, cid)  # orden abierta: el coche está aquí
    avisos.generar(taller, HOY)
    assert len(_de(taller, "revision_coche", vehiculo_id=libre)) == 1
    assert "le toca la revisión" in _de(taller, "revision_coche", vehiculo_id=libre)[0]["texto"]
    assert not _de(taller, "revision_coche", vehiculo_id=de_baja)
    assert not _de(taller, "revision_coche", vehiculo_id=dentro)


# --- Coche listo ----------------------------------------------------------------------------------------------------

def test_el_art_14_7_2_y_el_15_2_estan_copiados_del_boe():
    texto = " ".join(NORMATIVA.read_text(encoding="utf-8").split())
    assert ("7.2 La presentación del resguardo será necesaria tanto para la recogida del presupuesto, como para la "
            "retirada del vehículo.") in texto
    assert "reparado el vehículo, y puesto en conocimiento del usuario este hecho" in texto


def test_coche_listo_se_prepara_al_pasar_a_listo_pide_el_resguardo_y_no_apunta_el_aviso_de_la_estancia(taller):
    cid = _cliente(taller)
    apagado = _orden(taller, _vehiculo(taller, cid, "0000LSA"), cid)
    _listo(taller, apagado)
    assert not _de(taller, "coche_listo", orden_id=apagado)  # apagado: nada
    _encender(taller, "coche_listo")
    oid = _orden(taller, _vehiculo(taller, cid, "0000LSB"), cid)
    _listo(taller, oid)
    a = _de(taller, "coche_listo", orden_id=oid)
    assert len(a) == 1 and a[0]["estado"] == "preparado" and a[0]["para_dia"] == DIA  # sin esperar al reloj
    assert "0000LSB" in a[0]["texto"] and "resguardo de depósito" in a[0]["texto"]  # art. 14.7.2
    # Preparar no es avisar (art. 15.2): la orden no apunta ningún aviso al cliente por esto.
    assert taller.execute("SELECT COUNT(*) FROM orden_aviso WHERE orden_id = ?", (oid,)).fetchone()[0] == 0
    # Vuelve al taller y otra vez listo: otro aviso. Generar el mismo día no duplica.
    orden_taller.cambiar_estado(taller, oid, "en_taller", _persona(taller), "Falta apretar una rueda", momento=_h(1.5))
    _listo(taller, oid, 1.8)
    avisos.generar(taller, HOY)
    assert len(_de(taller, "coche_listo", orden_id=oid)) == 2
    # Encendido después: el primer día que se genera, los coches que ya estaban listos también.
    avisos.generar(taller, HOY)
    assert len(_de(taller, "coche_listo", orden_id=apagado)) == 1
    with pytest.raises(DatoNoValido, match="no salen solos"):
        avisos.cambiar_config(taller, "coche_listo", por_correo=True)


# --- Cobro de la factura del taller ---------------------------------------------------------------------------------

def test_cobro_de_la_factura_en_varias_veces_entra_en_la_caja_y_nunca_pasa_de_lo_que_falta(taller):
    _, oid, fid = _facturada(taller)
    total = facturacion.factura_completa(taller, fid)["total_cent"]
    assert total == 18000 and factura_taller.pendiente(taller, fid) == total
    antes = caja.resumen_dia(taller, DIA)
    factura_taller.cobrar(taller, fid, _persona(taller), [caja.Pago("efectivo", 5000)], momento=_h(3))
    assert factura_taller.pendiente(taller, fid) == 13000
    with pytest.raises(DatoNoValido, match="faltan 130,00 €"):
        factura_taller.cobrar(taller, fid, _persona(taller), [caja.Pago("tarjeta", 13001)], momento=_h(3))
    factura_taller.cobrar(taller, fid, _persona(taller), [caja.Pago("tarjeta", 10000), caja.Pago("bizum", 3000)],
                          momento=_h(4))
    assert factura_taller.pendiente(taller, fid) == 0
    with pytest.raises(DatoNoValido, match="ya está cobrada"):
        factura_taller.cobrar(taller, fid, _persona(taller), [caja.Pago("efectivo", 1)], momento=_h(4))
    r = caja.resumen_dia(taller, DIA)
    assert r["facturas_taller_cobradas"] == {"cobros": antes["facturas_taller_cobradas"]["cobros"] + 3,
                                             "importe_cent": antes["facturas_taller_cobradas"]["importe_cent"] + total}
    assert r["por_forma"]["efectivo"] - antes["por_forma"]["efectivo"] == 5000  # y en el arqueo
    vigente = factura_taller.de_orden(taller, oid)["vigente"]
    assert vigente["cobrado_cent"] == total and vigente["pendiente_cent"] == 0 and len(vigente["cobros"]) == 3
    # La base: no deja pasarse, ni cambiar ni borrar un cobro.
    with pytest.raises(sqlite3.IntegrityError, match="más de lo que falta"):
        taller.execute("INSERT INTO factura_cobro (factura_id, forma, importe_cent, persona_id, momento)"
                       " VALUES (?, 'efectivo', 1, 1, ?)", (fid, f"{DIA}T15:00"))
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("UPDATE factura_cobro SET importe_cent = 1")
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("DELETE FROM factura_cobro")
    caja.cerrar_caja(taller, DIA, r["por_forma"]["efectivo"], _persona(taller, "admin"))
    _, _, otra = _facturada(taller, "0000TCG")
    with pytest.raises(CajaCerrada):
        factura_taller.cobrar(taller, otra, _persona(taller), [caja.Pago("efectivo", 100)], momento=_h(5))


def test_factura_rectificada_no_se_cobra(taller):
    _, _, fid = _facturada(taller)
    facturacion.rectificar(taller, fid, "Error en las horas", _persona(taller), fecha=DIA)
    assert factura_taller.pendiente(taller, fid) == 0
    with pytest.raises(DatoNoValido, match="rectificada"):
        factura_taller.cobrar(taller, fid, _persona(taller), [caja.Pago("efectivo", 100)], momento=_h(3))
    with pytest.raises(sqlite3.IntegrityError):
        taller.execute("INSERT INTO factura_cobro (factura_id, forma, importe_cent, persona_id, momento)"
                       " VALUES (?, 'efectivo', 1, 1, ?)", (fid, f"{DIA}T15:00"))
    assert fid not in [f["factura_id"] for f in factura_taller.sin_cobrar(taller)]


# --- Facturas sin cobrar ------------------------------------------------------------------------------------------

def test_factura_sin_cobrar_a_los_dias_y_otra_vez_cada_tantos_hasta_que_se_cobra(taller):
    _encender(taller, "factura_sin_cobrar")
    cid, oid, fid = _facturada(taller)
    codigo = facturacion.factura_completa(taller, fid)["codigo"]
    avisos.generar(taller, HOY + timedelta(days=6))
    assert not _de(taller, "factura_sin_cobrar", factura_id=fid)
    avisos.generar(taller, HOY + timedelta(days=7))
    avisos.generar(taller, HOY + timedelta(days=8))
    a = _de(taller, "factura_sin_cobrar", factura_id=fid)
    assert len(a) == 1 and a[0]["cliente_id"] == cid and a[0]["orden_id"] == oid
    assert codigo in a[0]["texto"] and "180,00 €" in a[0]["texto"] and "0000TCF" in a[0]["texto"]
    factura_taller.cobrar(taller, fid, _persona(taller), [caja.Pago("efectivo", 3000)], momento=_h(3))
    avisos.generar(taller, HOY + timedelta(days=14))
    a = _de(taller, "factura_sin_cobrar", factura_id=fid)
    assert len(a) == 2 and "150,00 €" in a[1]["texto"]  # lo que falta, no el total
    factura_taller.cobrar(taller, fid, _persona(taller), [caja.Pago("tarjeta", 15000)], momento=_h(4))
    avisos.generar(taller, HOY + timedelta(days=21))
    assert len(_de(taller, "factura_sin_cobrar", factura_id=fid)) == 2  # cobrada: ya no


def test_la_factura_de_la_aseguradora_no_se_le_reclama_al_cliente(taller):
    _encender(taller, "factura_sin_cobrar")
    cid = _cliente(taller)
    oid = _orden(taller, _vehiculo(taller, cid, "0000SNA"), cid)
    aid = siniestro_taller.crear_aseguradora(taller, "Aseguradora Inventada T13", _persona(taller), "A00000013",
                                             "Calle Ficticia 13, Ciudad Demo", momento=MOMENTO)
    siniestro_taller.abrir(taller, oid, _persona(taller), aid, "SIN-T13", perito_nombre="Perito Inventado",
                           momento=_h(0))
    siniestro_taller.valorar(taller, oid, _persona(taller), 18000, 5000, fecha=DIA, momento=_h(0.5))
    siniestro_taller.guardar_forma(taller, "dos_facturas", "Asesor fiscal inventado", _persona(taller, "admin"),
                                   momento=_h(0.2))
    _listo(taller, oid)
    fc = factura_taller.emitir(taller, oid, _persona(taller), FIRMA, "entregadas", momento=_h(2))
    fa = taller.execute("SELECT factura_id FROM siniestro_factura WHERE orden_id = ? AND para = 'aseguradora'",
                        (oid,)).fetchone()[0]
    pendientes = {f["factura_id"]: f for f in factura_taller.sin_cobrar(taller)}
    assert pendientes[fa]["para"] == "aseguradora" and pendientes[fa]["a_nombre_de"] == "Aseguradora Inventada T13"
    avisos.generar(taller, HOY + timedelta(days=7))
    assert not _de(taller, "factura_sin_cobrar", factura_id=fa)
    assert len(_de(taller, "factura_sin_cobrar", factura_id=fc)) == 1  # la franquicia, sí
    factura_taller.cobrar(taller, fa, _persona(taller), [caja.Pago("transferencia", 13000)], momento=_h(3))
    assert fa not in {f["factura_id"] for f in factura_taller.sin_cobrar(taller)}


# --- Nada sale solo -------------------------------------------------------------------------------------------------

def test_por_correo_solo_uno_a_uno_con_un_toque(taller):
    _encender(taller, "coche_listo")
    correo.cambiar_remitente(taller, "taller@ejemplo.test")
    cid = _cliente(taller, telefono=None, email="cliente13@ejemplo.test")
    oid = _orden(taller, _vehiculo(taller, cid, "0000CRA"), cid)
    _listo(taller, oid)
    assert correo.enviar_automaticos(taller, DIA) == []  # no sale solo
    a = _de(taller, "coche_listo", orden_id=oid)[0]
    assert a["canal"] == "email" and a["estado"] == "preparado"
    correo.enviar_aviso(taller, a["id"], _persona(taller), _h(1.2))  # modo de prueba: se guarda, no sale
    c = taller.execute("SELECT asunto, modo FROM correo WHERE aviso_id = ?", (a["id"],)).fetchone()
    assert c["modo"] == "prueba" and "ya está listo" in c["asunto"]


# --- Otros sectores -------------------------------------------------------------------------------------------------

def test_otros_sectores_no_ven_los_avisos_del_taller_y_no_les_sale_nada():
    conn = _nuevo("peluqueria")
    assert not {t["tipo"] for t in avisos.config(conn, taller=False)} & set(avisos.TIPOS_TALLER)
    for tipo in avisos.TIPOS_TALLER:
        conn.execute("UPDATE aviso_config SET activo = 1 WHERE tipo = ?", (tipo,))
    avisos.generar(conn, HOY)
    assert conn.execute("SELECT COUNT(*) FROM aviso WHERE tipo IN ('itv', 'revision_coche', 'coche_listo',"
                        " 'factura_sin_cobrar')").fetchone()[0] == 0
    assert caja.resumen_dia(conn, DIA)["facturas_taller_cobradas"] == {"cobros": 0, "importe_cent": 0}


# --- TA5: VERI*FACTU enchufado como en centros ----------------------------------------------------------------------

def test_verifactu_registra_las_facturas_del_taller_en_la_misma_cadena_que_centros(taller):
    """Apagado como en centros (la base no deja encenderlo hasta la declaración responsable): aquí se genera a mano,
    como en `test_centros_verifactu.py`. La factura del taller, la de la aseguradora (completa, F1, con su NIF) y la
    rectificativa van en la misma cadena y la cadena cuadra."""
    verifactu.datos_sistema(taller, "Productor Inventado SL", "B99999999", "VC")
    assert verifactu.estado(taller)["activo"] is False
    _, oid, fid = _facturada(taller)
    t0 = datetime(2027, 1, 11, 12, 0)
    alta = verifactu.generar_alta(taller, fid, t0)
    cid = _cliente(taller)
    oid2 = _orden(taller, _vehiculo(taller, cid, "0000VFA"), cid)
    aid = siniestro_taller.crear_aseguradora(taller, "Aseguradora Inventada VF", _persona(taller), "A00000014",
                                             "Calle Ficticia 14, Ciudad Demo", momento=MOMENTO)
    siniestro_taller.abrir(taller, oid2, _persona(taller), aid, "SIN-VF", perito_nombre="Perito Inventado",
                           momento=_h(0))
    siniestro_taller.valorar(taller, oid2, _persona(taller), 18000, 5000, fecha=DIA, momento=_h(0.5))
    siniestro_taller.guardar_forma(taller, "dos_facturas", "Asesor fiscal inventado", _persona(taller, "admin"),
                                   momento=_h(0.2))
    _listo(taller, oid2)
    fc = factura_taller.emitir(taller, oid2, _persona(taller), FIRMA, "entregadas", momento=_h(2))
    fa = taller.execute("SELECT factura_id FROM siniestro_factura WHERE orden_id = ? AND para = 'aseguradora'",
                        (oid2,)).fetchone()[0]
    import json
    bloques = {}
    for i, f in enumerate((fa, fc)):
        rid = verifactu.generar_alta(taller, f, t0 + timedelta(seconds=10 * (i + 1)))
        bloques[f] = json.loads(taller.execute("SELECT contenido FROM registro_facturacion WHERE id = ?",
                                               (rid,)).fetchone()[0])
    assert bloques[fa]["TipoFactura"] == "F1" and bloques[fa]["Destinatarios"][0]["IDDestinatario"]["NIF"] == \
        "A00000014"
    assert bloques[fc]["TipoFactura"] == "F2"
    r = facturacion.rectificar(taller, fid, "Error en las horas", _persona(taller), fecha=DIA)
    verifactu.generar_alta(taller, r, t0 + timedelta(minutes=1))
    assert alta and verifactu.verificar_cadena(taller, ahora=t0 + timedelta(minutes=5)) == []
    qr = verifactu.datos_qr(facturacion.factura_completa(taller, fc))
    assert "B00000000" in qr
    assert facturacion.factura_completa(taller, fc)["taller"] is not None


# --- La API ---------------------------------------------------------------------------------------------------------

def _http(monkeypatch, tmp_path, sector="taller", hora="12:00"):
    monkeypatch.setattr(app_mod, "_ahora", lambda: f"{DIA}T{hora}")
    conn = db.abrir(":memory:", hilos=True)
    demo.crear_demo(conn, sector, hoy=HOY)
    facturacion.datos_emisor(conn, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    http = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path))
    cab = {}
    for rol in ("admin", "recepcion", "profesional"):
        p = conn.execute("SELECT id, nombre FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()
        tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
        cab[rol] = {"Authorization": "Bearer " + tok}
    return conn, http, cab


def test_api_avisos_del_taller_y_cobro_de_la_factura_por_roles(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path)
    tipos = {t["tipo"]: t for t in http.get("/api/avisos/config", headers=cab["admin"]).json()["tipos"]}
    assert set(avisos.TIPOS_TALLER) <= set(tipos) and tipos["coche_listo"]["solo_a_mano"]
    r = http.patch("/api/avisos/config/itv", headers=cab["admin"], json={"por_correo": True})
    assert r.status_code == 400 and "no salen solos" in r.text
    assert http.patch("/api/avisos/config/itv", headers=cab["admin"], json={"activo": True}).status_code == 200
    _, oid, fid = _facturada(conn, "0000APA")
    url = f"/api/ordenes/{oid}/facturas/{fid}/cobro"
    pago = {"pagos": [{"forma": "tarjeta", "importe_cent": 8000}]}
    assert http.post(url, headers=cab["profesional"], json=pago).status_code == 403  # el mecánico no cobra
    _, oid2, _ = _facturada(conn, "0000APB")
    assert http.post(f"/api/ordenes/{oid2}/facturas/{fid}/cobro", headers=cab["recepcion"],
                     json=pago).status_code == 404
    r = http.post(url, headers=cab["recepcion"], json=pago)
    assert r.status_code == 201, r.text
    assert r.json()["factura"]["vigente"]["pendiente_cent"] == 10000
    r = http.post(url, headers=cab["recepcion"], json={"pagos": [{"forma": "efectivo", "importe_cent": 10001}]})
    assert r.status_code == 400 and "faltan 100,00 €" in r.text


def test_api_otro_sector_no_ve_ni_cambia_los_avisos_del_taller(monkeypatch, tmp_path):
    conn, http, cab = _http(monkeypatch, tmp_path, sector="peluqueria")
    tipos = {t["tipo"] for t in http.get("/api/avisos/config", headers=cab["admin"]).json()["tipos"]}
    assert not tipos & set(avisos.TIPOS_TALLER) and "recordatorio" in tipos
    assert http.patch("/api/avisos/config/itv", headers=cab["admin"], json={"activo": True}).status_code == 404
