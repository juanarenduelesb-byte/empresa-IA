"""Repaso del 24/12/2026: al restaurar en un ordenador nuevo, lo cifrado dentro de la base se tiene que abrir.

Antes, los documentos y firmas de los viajeros, el medio de pago, los partes bloqueados y las notas confidenciales
seguían con la clave del ordenador anterior y daban error para siempre. Todo inventado."""

from __future__ import annotations

import base64
import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import alojamientos as al
from centros import alojamientos_conservacion as ac
from centros import alojamientos_firma as af
from centros import alojamientos_parte as ap
from centros import cambio_clave, cifrado, confidencial, copias, db, demo, perfiles
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido

T = datetime(2027, 1, 11, 10, 0)
FIRMA = "data:image/png;base64," + base64.b64encode(demo.firma_demo(7)).decode()
ADULTA = {"nombre": "Lucía", "apellido1": "García", "apellido2": "Prieto", "sexo": "mujer", "documento": "00000000T",
          "soporte": "AAA000000", "tipo_documento": "dni", "nacionalidad": "España", "fecha_nacimiento": "1985-03-04",
          "residencia_direccion": "Calle Falsa 2", "residencia_localidad": "Villaejemplo", "residencia_pais": "España",
          "telefono_movil": "600000102", "correo": "lucia@ejemplo.invalid", "no_consta": ["telefono_fijo"]}


def _ordenador(tmp_path, nombre, perfil="peluqueria"):
    carpeta, nube = tmp_path / nombre, tmp_path / "nube"
    carpeta.mkdir()
    nube.mkdir(exist_ok=True)
    c = db.abrir(carpeta / "centro.sqlite")
    perfiles.iniciar_centro(c, perfil, "Centro inventado",
                            [perfiles.PersonaAlta(nombre="Dueña Inventada", rol="admin", pin="2580"),
                             perfiles.PersonaAlta(nombre="Psicóloga Inventada", rol="profesional", pin="1470")])
    copias.poner_config(c, str(nube), 30)
    return c, cifrado.clave_de(c), nube


def _estancia(conn, unidad, telefono):
    uid = al.crear_unidad(conn, {"nombre": unidad, "tipo": "apartamento", "plazas": 4,
                                 "direccion": "Calle Inventada 1", "habitaciones": 2, "internet": True}, T)
    cid = crear_cliente(conn, "Lucía", "García Prieto", telefono=telefono)
    rid = al.crear_reserva(conn, cid, {"unidad_id": uid, "llegada": "2027-01-20", "salida": "2027-01-23",
                                       "viajeros": 1, "precio_cent": 30000, "origen": "directa"}, 1, T)
    vid = ap.guardar_viajero(conn, rid, dict(ADULTA), 1, momento=T)
    ap.documento_visto(conn, vid, 1, T)
    ap.guardar_pago(conn, rid, {"tipo": "tarjeta", "medio": "Visa ···1111", "titular": "Lucía García",
                                "caducidad": "08/2029", "fecha": "2027-01-11"}, 1, T)
    return rid, af.firmar(conn, rid, vid, FIRMA, 1, T)


def _disparadores(conn):
    return conn.execute("SELECT name, tbl_name, sql FROM sqlite_master WHERE type = 'trigger' ORDER BY name").fetchall()


def _muda(origen, clave, nube, destino, clave_destino, t):
    hecha = copias.hacer(origen, nube, "noche", t, clave=clave)
    return copias.restaurar(destino, hecha["nombre"], None, t + timedelta(hours=1), clave=clave,
                            clave_centro=clave_destino)


def test_los_partes_de_viajeros_se_abren_despues_de_cambiar_dos_veces_de_ordenador(tmp_path):
    a, clave_a, nube = _ordenador(tmp_path, "a")
    al.guardar_alojamiento(a, {"profesional": True}, 1, T)
    vivo, firma = _estancia(a, "Ático", "600000101")
    bloqueado, _ = _estancia(a, "Bajo", "600000103")
    ac.bloquear(a, bloqueado, 1, date(2030, 2, 1), datetime(2030, 2, 1, 9, 0))
    firmado = [tuple(f) for f in a.execute("SELECT documento_sha256, firma_sha256 FROM viajero_firma")]
    b, clave_b, _ = _ordenador(tmp_path, "b")
    d, clave_d, _ = _ordenador(tmp_path, "d")
    r = _muda(a, clave_a, nube, b, clave_b, datetime(2030, 3, 1, 21))
    assert r["aviso"] is None and r["secretos"]["sin_abrir"] == 0 and r["secretos"]["pasados"] >= 6
    _muda(b, clave_b, nube, d, clave_d, datetime(2030, 3, 2, 21))  # el tercero solo conoce la clave del segundo
    for c in (b, d):
        assert [v["documento"] for v in ap.viajeros(c, vivo)] == ["00000000T"]
        assert ap.pago(c, vivo)["medio"] == "Visa ···1111"
        assert af.ver(c, vivo, firma)["firma"] == FIRMA
        # Las huellas de lo que firmó el viajero no cambian: es el mismo texto y la misma firma.
        assert [tuple(f) for f in c.execute("SELECT documento_sha256, firma_sha256 FROM viajero_firma")] == firmado
        x = ac.abrir_para_autoridad(c, bloqueado, "Juzgado inventado", "Diligencia 7/2030", 1, datetime(2030, 3, 5, 12))
        assert x["viajeros"][0]["documento"] == "00000000T" and x["firmas"][0]["firma"] == FIRMA
        assert x["pago"]["medio"] == "Visa ···1111"
        assert [tuple(f) for f in _disparadores(c)] == [tuple(f) for f in _disparadores(a)]  # sigue sin poder cambiarse
        with pytest.raises(sqlite3.DatabaseError):
            c.execute("UPDATE viajero_firma SET firma_cifrada = documento_cifrado")
    for c in (a, b, d):
        c.close()


def test_las_notas_confidenciales_las_sigue_leyendo_solo_quien_las_escribio(tmp_path):
    a, clave_a, nube = _ordenador(tmp_path, "a", "psicologia")
    cid = crear_cliente(a, "Paciente", "Inventado", telefono="600000104")
    confidencial.escribir(a, cid, 2, "Nota inventada de la sesión", momento=T)
    b, clave_b, _ = _ordenador(tmp_path, "b", "psicologia")
    _muda(a, clave_a, nube, b, clave_b, datetime(2027, 2, 1, 21))
    assert "Nota inventada de la sesión" in str(confidencial.mias(b, cid, 2))
    assert "Nota inventada" not in str(confidencial.mias(b, cid, 1))
    confidencial.escribir(b, cid, 2, "Otra, ya en el ordenador nuevo", momento=T + timedelta(days=30))
    with pytest.raises(sqlite3.DatabaseError):
        b.execute("UPDATE clave_notas SET envuelta = 'x'")
    a.close()
    b.close()


def test_lo_que_no_se_abre_se_dice_y_un_bloqueo_manipulado_no_se_arregla(tmp_path):
    a, clave_a, nube = _ordenador(tmp_path, "a")
    al.guardar_alojamiento(a, {"profesional": True}, 1, T)
    rid, _ = _estancia(a, "Ático", "600000101")
    a.execute("UPDATE viajero SET documento_cifrado = ? WHERE reserva_id = ?",
              (cifrado.cifrar_texto("00000000T", cifrado.nueva_clave()), rid))  # de un ordenador aún más antiguo
    otro, _ = _estancia(a, "Bajo", "600000103")
    ac.bloquear(a, otro, 1, date(2030, 2, 1), datetime(2030, 2, 1, 9, 0))
    a.execute("DROP TRIGGER parte_bloqueo_fijo")
    a.execute("UPDATE parte_bloqueo SET huella = ?", ("0" * 64,))
    b, clave_b, _ = _ordenador(tmp_path, "b")
    r = _muda(a, clave_a, nube, b, clave_b, datetime(2030, 3, 1, 21))
    assert r["secretos"]["sin_abrir"] == 2 and "2 datos protegidos" in r["aviso"]
    assert b.execute("SELECT huella FROM parte_bloqueo").fetchone()[0] == "0" * 64
    with pytest.raises(DatoNoValido):
        ac.abrir_para_autoridad(b, otro, "Juzgado inventado", "Diligencia 7/2030", 1)
    a.close()
    b.close()


def test_con_la_misma_clave_no_se_toca_nada(tmp_path):
    a, clave_a, nube = _ordenador(tmp_path, "a")
    al.guardar_alojamiento(a, {"profesional": True}, 1, T)
    _estancia(a, "Ático", "600000101")
    antes = a.execute("SELECT documento_cifrado FROM viajero").fetchone()[0]
    assert _muda(a, clave_a, nube, a, clave_a, datetime(2027, 2, 1, 21))["secretos"] == {"pasados": 0, "sin_abrir": 0}
    assert a.execute("SELECT documento_cifrado FROM viajero").fetchone()[0] == antes
    a.close()


def test_toda_columna_cifrada_de_la_base_tiene_quien_la_pase():
    """Si una migración nueva guarda algo cifrado con otro nombre de columna, esto avisa."""
    c = db.abrir(":memory:")
    fuera = []
    for tabla, sql in c.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table'").fetchall():
        if tabla not in cambio_clave._APARTE:
            fuera += [linea.split()[0] for linea in sql.splitlines()
                      if cifrado.PREFIJO_TEXTO in linea and not linea.split()[0].endswith(("_cifrado", "_cifrada"))]
    assert fuera == []
    c.close()
