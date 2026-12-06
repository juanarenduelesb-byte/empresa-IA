"""Copias de seguridad (C0, N20): copia comprobada con la API de SQLite, 30 días, copia de cada noche y antes de
actualizar, restaurar con copia previa del estado actual y aviso en «Hoy». Todo inventado."""

import sqlite3
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import cifrado, copias, db, demo
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido, NoEncontrado
from conftest import LUNES
from fastapi.testclient import TestClient

PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}
NOCHE = datetime(2027, 1, 11, 21, 30)


@pytest.fixture
def base(tmp_path):
    """Centro inventado en un archivo de verdad (las copias necesitan una base en disco o una carpeta elegida)."""
    ruta = tmp_path / "centro.sqlite"
    c = db.abrir(ruta, hilos=True)
    demo.crear_demo(c, "peluqueria", hoy=date.fromisoformat(LUNES))
    yield c, ruta
    c.close()


def _clientes(conn):
    return conn.execute("SELECT COUNT(*) FROM cliente").fetchone()[0]


def test_copia_comprobada_junto_a_la_base_y_que_abre(base):
    conn, ruta = base
    assert copias.carpeta_de(conn) == ruta.with_name("centro-copias")
    r = copias.hacer(conn, copias.carpeta_de(conn), "manual", NOCHE, quien="Admin Demo")
    assert r["nombre"] == "centro-20270111-213000-manual.sqlite"
    copia = ruta.with_name("centro-copias") / r["nombre"]
    assert copia.is_file() and r["clientes"] == _clientes(conn) > 0
    # La copia abre por su cuenta y tiene lo mismo que la base.
    c2 = sqlite3.connect(copia)
    assert c2.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert c2.execute("SELECT COUNT(*) FROM cliente").fetchone()[0] == _clientes(conn)
    c2.close()
    # Un solo archivo por copia: sin temporales ni «-wal»/«-shm» sueltos (un sincronizador nunca sube una copia a
    # medias), también después de comprobarla, y con su línea en el registro.
    copias.comprobar(copia)
    assert sorted(f.name for f in copia.parent.iterdir()) == [r["nombre"], copias.REGISTRO]
    registro = (copia.parent / copias.REGISTRO).read_text(encoding="utf-8")
    assert "11/01/2027 21:30:00 · Hecha a mano: centro-20270111-213000-manual.sqlite" in registro
    assert "Admin Demo" in registro
    # Dos copias en el mismo segundo no se pisan.
    assert copias.hacer(conn, copia.parent, "manual", NOCHE)["nombre"].endswith("-manual-2.sqlite")


def test_una_copia_danada_o_ajena_no_se_da_por_buena(tmp_path):
    rota = tmp_path / "centro-20270111-213000-manual.sqlite"
    rota.write_bytes(b"SQLite format 3\x00" + b"\x00" * 200)
    with pytest.raises(DatoNoValido):
        copias.comprobar(rota)
    ajena = tmp_path / "otra.sqlite"
    c = sqlite3.connect(ajena)
    c.execute("CREATE TABLE cosa (x)")
    c.close()
    with pytest.raises(DatoNoValido):
        copias.comprobar(ajena)


def test_se_guardan_30_dias_y_siempre_las_cinco_ultimas(base, tmp_path):
    conn, _ = base
    carpeta = tmp_path / "nube"
    for i in range(40):
        copias.hacer(conn, carpeta, "noche", NOCHE - timedelta(days=i))
    borradas = copias.podar(carpeta, 30, NOCHE)
    quedan = copias.listar(carpeta)
    assert len(borradas) == 9 and len(quedan) == 31  # de hoy a hace 30 días
    assert quedan[0]["momento"] == "2027-01-11T21:30:00" and quedan[-1]["momento"] == "2026-12-12T21:30:00"
    # Si el centro estuvo cerrado más de 30 días, no se queda sin copias: las 5 últimas no se borran.
    copias.podar(carpeta, 7, NOCHE + timedelta(days=90))
    assert len(copias.listar(carpeta)) == copias.SIEMPRE_SE_GUARDAN


def test_copia_de_cada_noche_y_si_el_ordenador_estuvo_apagado(base):
    conn, _ = base
    assert copias.toca_copia_nocturna(conn, NOCHE.replace(hour=10))  # no hay ninguna: se hace ya
    carpeta = copias.carpeta_de(conn)
    copias.hacer(conn, carpeta, "manual", NOCHE.replace(hour=10))
    assert not copias.toca_copia_nocturna(conn, NOCHE.replace(hour=20, minute=59))  # aún no es la hora
    assert copias.toca_copia_nocturna(conn, NOCHE)  # 21:30 y no hay copia de esta noche
    copias.hacer(conn, carpeta, "noche", NOCHE)
    assert not copias.toca_copia_nocturna(conn, NOCHE + timedelta(hours=1))  # ya está la de esta noche
    assert not copias.toca_copia_nocturna(conn, NOCHE + timedelta(hours=12))  # mañana a las 09:30
    assert copias.toca_copia_nocturna(conn, NOCHE + timedelta(hours=25))  # el ordenador estuvo apagado


def test_el_hilo_hace_la_copia_de_la_noche(base, tmp_path):
    conn, ruta = base
    archivos = tmp_path / "centro-archivos"
    (archivos / "ab").mkdir(parents=True)
    (archivos / "ab" / "abcdef").write_bytes(b"foto inventada")
    app = app_mod.crear_app(conn, carpeta_archivos=archivos)
    r = app_mod.copia_si_toca(app, NOCHE)
    assert r and r["motivo"] == "noche" and r["archivos_nuevos"] == 1
    # La foto sale cifrada con la clave del centro (D0): en la nube no se ve.
    en_la_nube = (ruta.with_name("centro-copias") / "archivos" / "ab" / "abcdef.cifrado").read_bytes()
    assert b"foto inventada" not in en_la_nube
    assert cifrado.descifrar(en_la_nube, cifrado.clave_de(conn)) == b"foto inventada"
    assert r["nombre"].endswith("-noche.cifrada") and r["cifrada"]
    assert app_mod.copia_si_toca(app, NOCHE + timedelta(minutes=30)) is None
    # La foto no se vuelve a copiar cada noche: va por huella.
    assert app_mod.copia_si_toca(app, NOCHE + timedelta(days=1))["archivos_nuevos"] == 0


def test_copia_antes_de_actualizar(tmp_path):
    ruta = tmp_path / "centro.sqlite"
    c = db.abrir(ruta)
    demo.crear_demo(c, "peluqueria", hoy=date.fromisoformat(LUNES))
    c.close()
    assert copias.antes_de_actualizar(ruta) is None  # ya está al día: no hace falta
    # Una base de verdad de la versión 12: solo con las migraciones hasta la 12 y un centro dado de alta, y un
    # programa que trae lo nuevo. (Antes se quitaban a mano las tablas nuevas y había que tocar esta prueba en
    # cada migración.)
    vieja = tmp_path / "vieja.sqlite"
    c = sqlite3.connect(vieja)
    for numero, archivo in db.migraciones():
        if numero <= 12:
            c.executescript(f"BEGIN;\n{archivo.read_text(encoding='utf-8')}\nPRAGMA user_version = {numero};\nCOMMIT;")
    c.execute("INSERT INTO centro (id, nombre, sector, creado) VALUES (1, 'Peluquería Vieja (inventada)',"
              " 'peluqueria', '2027-01-04T09:00')")
    c.commit()
    c.close()
    r = copias.antes_de_actualizar(vieja, NOCHE)
    assert r["motivo"] == "actualizacion" and (tmp_path / "vieja-copias" / r["nombre"]).is_file()
    assert r["nombre"].endswith(".cifrada")  # con la clave del centro, junto a la base (D0)
    assert copias.comprobar(tmp_path / "vieja-copias" / r["nombre"], cifrado.clave_de_base(vieja))["version"] == 12
    c = db.abrir(vieja)  # ahora sí migra
    assert db.version(c) == db.migraciones()[-1][0]
    c.close()
    assert copias.antes_de_actualizar(tmp_path / "no-existe.sqlite") is None


def test_carpeta_elegida_tiene_que_existir_y_dejar_escribir(base, tmp_path):
    conn, _ = base
    with pytest.raises(DatoNoValido, match="No existe"):
        copias.poner_config(conn, str(tmp_path / "no" / "esta"), 30)
    assert not (tmp_path / "no").exists()
    with pytest.raises(DatoNoValido, match="ruta completa"):
        copias.poner_config(conn, "Google Drive/Copias", 30)
    with pytest.raises(DatoNoValido):
        copias.poner_config(conn, str(tmp_path), 3)
    nube = tmp_path / "Google Drive" / "Copias del centro"
    (tmp_path / "Google Drive").mkdir()  # la sugerencia: existe Google Drive y se crea «Copias del centro» dentro
    assert copias.poner_config(conn, str(nube), 60) == {"carpeta": str(nube), "dias": 60, "hora": "21:00"}
    assert copias.carpeta_de(conn) == nube


def test_sugiere_las_carpetas_que_ya_se_sincronizan(tmp_path):
    (tmp_path / "Dropbox").mkdir()
    (tmp_path / "OneDrive - Centro Ficticio").mkdir()
    (tmp_path / "Library" / "CloudStorage" / "GoogleDrive-centro@ejemplo.invalid" / "My Drive").mkdir(parents=True)
    s = copias.sugerencias(tmp_path)
    assert {x["servicio"] for x in s} == {"Dropbox", "OneDrive", "Google Drive"}
    assert all(x["carpeta"].endswith("Copias del centro") for x in s)
    assert any("My Drive" in x["carpeta"] for x in s)
    assert copias.sugerencias(tmp_path / "vacia") == []


def test_restaurar_vuelve_atras_y_guarda_antes_el_estado_actual(base, tmp_path):
    conn, _ = base
    nube = tmp_path / "nube"
    nube.mkdir()
    copias.poner_config(conn, str(nube), 30)
    antes = _clientes(conn)
    copia = copias.hacer(conn, nube, "noche", NOCHE)
    crear_cliente(conn, "Cliente Posterior", "Inventado")
    assert _clientes(conn) == antes + 1
    r = copias.restaurar(conn, copia["nombre"], ahora=NOCHE + timedelta(hours=13), quien="Admin Demo")
    assert _clientes(conn) == antes  # vuelve al estado de la copia
    assert db.version(conn) == db.migraciones()[-1][0]
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert not [f for f in nube.iterdir() if f.name.endswith(("-wal", "-shm"))]
    # Antes se guardó el estado de justo antes, así que restaurar se puede deshacer.
    assert r["previa"].endswith("antes-de-restaurar.sqlite")
    copias.restaurar(conn, r["previa"], ahora=NOCHE + timedelta(hours=14))
    assert _clientes(conn) == antes + 1
    # La carpeta elegida no vuelve atrás con los datos.
    assert copias.config(conn)["carpeta"] == str(nube)
    assert "Restaurada centro-20270111-213000-noche.sqlite" in (nube / copias.REGISTRO).read_text(encoding="utf-8")


def test_restaurar_solo_copias_de_la_carpeta_y_comprobadas(base, tmp_path):
    conn, _ = base
    carpeta = copias.carpeta_de(conn)
    for nombre in ("../centro.sqlite", "/etc/passwd", "centro-20270111-213000-noche.sqlite/../../x", ""):
        with pytest.raises(DatoNoValido):
            copias.restaurar(conn, nombre)
    with pytest.raises(NoEncontrado):
        copias.restaurar(conn, "centro-20270111-213000-noche.sqlite")
    carpeta.mkdir(exist_ok=True)
    (carpeta / "centro-20270111-213000-noche.sqlite").write_bytes(b"no es una base")
    antes = _clientes(conn)
    with pytest.raises(DatoNoValido):
        copias.restaurar(conn, "centro-20270111-213000-noche.sqlite")
    assert _clientes(conn) == antes  # nada ha cambiado
    assert not [c for c in copias.listar(carpeta) if c["motivo"] == "antes-de-restaurar"]


def test_resumen_avisa_si_no_hay_copias_o_tienen_mas_de_dos_dias(base):
    conn, _ = base
    assert copias.resumen(conn, NOCHE)["aviso"] is True
    copias.hacer(conn, copias.carpeta_de(conn), "noche", NOCHE)
    assert copias.resumen(conn, NOCHE + timedelta(days=2)) == {
        "ultima": "2027-01-11T21:30:00", "dias": 2, "aviso": False, "carpeta_elegida": False}
    assert copias.resumen(conn, NOCHE + timedelta(days=3))["aviso"] is True


# --- API ------------------------------------------------------------------------------------------------------


def _entrar(cliente, ids, nombre):
    r = cliente.post("/api/sesion", json={"persona_id": ids[nombre], "pin": PINES[nombre]})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_api_copias_solo_direccion_y_restaurar_cierra_sesiones(base, tmp_path):
    conn, _ = base
    cliente = TestClient(app_mod.crear_app(conn, carpeta_archivos=tmp_path / "centro-archivos"))
    ids = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}
    for nombre in ("Recepción Demo", "Profesional Uno"):
        cab = _entrar(cliente, ids, nombre)
        assert cliente.get("/api/copias", headers=cab).status_code == 403
        assert cliente.post("/api/copias", headers=cab).status_code == 403
        assert cliente.post("/api/copias/restaurar", headers=cab,
                            json={"nombre": "x", "confirmo": True}).status_code == 403
    recepcion = _entrar(cliente, ids, "Recepción Demo")
    assert cliente.get("/api/hoy", headers=recepcion).json()["copias"]["aviso"] is True
    assert cliente.get("/api/hoy", headers=_entrar(cliente, ids, "Profesional Uno")).json()["copias"] is None

    cab = _entrar(cliente, ids, "Admin Demo")
    nube = tmp_path / "OneDrive" / "Copias del centro"
    nube.mkdir(parents=True)
    assert cliente.put("/api/copias/config", headers=cab, json={"carpeta": str(nube), "dias": 30}).status_code == 200
    hecha = cliente.post("/api/copias", headers=cab)
    assert hecha.status_code == 201, hecha.text
    v = cliente.get("/api/copias", headers=cab).json()
    assert v["carpeta_en_uso"] == str(nube) and v["copias"][0]["nombre"] == hecha.json()["nombre"]
    assert v["resumen"]["aviso"] is False and v["copias"][0]["motivo_texto"] == "Hecha a mano"
    assert cliente.get("/api/hoy", headers=recepcion).json()["copias"]["aviso"] is False

    # Restaurar pide confirmarlo y, hecho, todos vuelven a entrar con su PIN.
    nombre = hecha.json()["nombre"]
    assert cliente.post("/api/copias/restaurar", headers=cab, json={"nombre": nombre}).status_code == 422
    # La copia sale cifrada (D0): sin la clave impresa no se restaura.
    assert hecha.json()["cifrada"] is True
    sin_clave = cliente.post("/api/copias/restaurar", headers=cab, json={"nombre": nombre, "confirmo": True})
    assert sin_clave.status_code == 400 and "clave" in sin_clave.json()["detalle"]
    clave = cliente.get("/api/copias/clave", headers=cab).json()["clave"]
    r = cliente.post("/api/copias/restaurar", headers=cab, json={"nombre": nombre, "confirmo": True,
                                                                 "clave": clave.lower()})
    assert r.status_code == 201, r.text
    assert r.json()["previa"].endswith("antes-de-restaurar.cifrada")
    assert cliente.get("/api/hoy", headers=cab).status_code == 401
    assert cliente.get("/api/hoy", headers=recepcion).status_code == 401
    cab = _entrar(cliente, ids, "Admin Demo")
    assert len(cliente.get("/api/copias", headers=cab).json()["copias"]) == 2
