"""Base de datos, migración, PIN y perfiles de sector del núcleo de centros (C1)."""

import sqlite3

import pytest
from centros import db, perfiles, seguridad
from centros.errores import DatoNoValido, NoEncontrado


def test_migracion_crea_todas_las_tablas_y_la_version(tmp_path):
    ruta = tmp_path / "centro.sqlite"
    c = db.abrir(ruta)
    tablas = {f[0] for f in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    esperadas = {"centro", "horario", "persona", "sala", "servicio", "producto", "cliente", "cita",
                 "bono", "bono_uso", "ticket", "linea_ticket", "cobro", "cierre_caja"}
    assert esperadas <= tablas
    assert db.version(c) == len(db.migraciones())
    c.close()
    # Volver a abrir no reaplica la migración (fallaría con «table already exists»).
    c2 = db.abrir(ruta)
    assert db.version(c2) == len(db.migraciones())
    c2.close()


def test_claves_ajenas_activas(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO cita (cliente_id, persona_id, servicio_id, inicio, fin)"
                     " VALUES (999, 999, 999, '2027-01-11T10:00', '2027-01-11T10:30')")


def test_pin_se_guarda_con_hash_y_se_comprueba(conn):
    guardados = [f["pin_hash"] for f in conn.execute("SELECT pin_hash FROM persona")]
    assert all(h.startswith("scrypt$") for h in guardados)
    # El PIN no va en claro en ningún campo (buscarlo como subcadena fallaba a veces: la sal y el hash en
    # hexadecimal pueden contener «4821» por azar).
    assert not any(pin in h.split("$") for h in guardados for pin in ("4821", "5937"))
    assert all(len(h.split("$")) == 6 and len(h.split("$")[5]) == 64 for h in guardados)
    admin = conn.execute("SELECT pin_hash FROM persona WHERE rol = 'admin'").fetchone()["pin_hash"]
    assert seguridad.comprobar_pin("4821", admin)
    assert not seguridad.comprobar_pin("4822", admin)
    assert not seguridad.comprobar_pin("4821", "basura")


def test_mismo_pin_da_hash_distinto():
    assert seguridad.hash_pin("4821") != seguridad.hash_pin("4821")


@pytest.mark.parametrize("pin", ["123", "123456789", "12a4", "1111", "1234", "4321", "", "４８２１"])
def test_pin_no_valido(pin):
    with pytest.raises(DatoNoValido):
        seguridad.hash_pin(pin)


@pytest.mark.parametrize("sector,sala", [("peluqueria", "puesto"), ("estetica", "cabina"), ("dental", "gabinete")])
def test_perfiles_cargan_y_solo_traen_precios_de_ejemplo(sector, sala):
    p = perfiles.cargar(sector)
    assert p.sector == sector
    assert p.sala.singular == sala
    assert p.servicios and all(s.precio_ejemplo for s in p.servicios)
    assert all(pr.precio_ejemplo for pr in p.productos)
    assert "agenda" in p.modulos and "caja" in p.modulos


def test_los_tres_sectores_del_primer_tramo_existen():
    assert {"peluqueria", "estetica", "dental"} <= set(perfiles.sectores())


def test_un_perfil_con_precio_real_no_se_acepta():
    datos = perfiles.cargar("peluqueria").model_dump()
    datos["servicios"][0]["precio_ejemplo"] = False
    with pytest.raises(ValueError):
        perfiles.Perfil.model_validate(datos)


def test_sector_desconocido():
    with pytest.raises(NoEncontrado):
        perfiles.cargar("../secreto")


def test_alta_crea_salas_con_el_nombre_del_sector_y_servicios_marcados(conn):
    salas = [f["nombre"] for f in conn.execute("SELECT nombre FROM sala ORDER BY id")]
    assert salas == ["Puesto 1", "Puesto 2", "Puesto 3"]
    assert conn.execute("SELECT COUNT(*) FROM servicio WHERE precio_ejemplo = 0").fetchone()[0] == 0
    assert conn.execute("SELECT sector FROM centro").fetchone()[0] == "peluqueria"


def test_alta_dos_veces_falla(conn):
    with pytest.raises(DatoNoValido):
        perfiles.iniciar_centro(conn, "peluqueria", "Otro", [perfiles.PersonaAlta(nombre="A", rol="admin", pin="4821")])


def test_alta_sin_admin_o_con_pin_malo_no_deja_nada():
    c = db.abrir()
    with pytest.raises(DatoNoValido):
        perfiles.iniciar_centro(c, "dental", "X", [perfiles.PersonaAlta(nombre="A", rol="profesional", pin="4821")])
    with pytest.raises(DatoNoValido):
        perfiles.iniciar_centro(c, "dental", "X", [perfiles.PersonaAlta(nombre="A", rol="admin", pin="1111")])
    assert c.execute("SELECT COUNT(*) FROM centro").fetchone()[0] == 0
    assert c.execute("SELECT COUNT(*) FROM persona").fetchone()[0] == 0
