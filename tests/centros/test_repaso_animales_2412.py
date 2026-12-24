"""Repaso del 24/12/2026: animales, archivos y certificados. Cada prueba fallaba antes de su arreglo. Todo inventado."""

import base64
from datetime import date, datetime

import pytest
from centros import animales, archivos, certificados, db, demo
from centros.errores import DatoNoValido, NoEncontrado
from cryptography import x509

AHORA = datetime(2026, 12, 14, 11, 0)
HOY = AHORA.date()
CHIP = "999000000000123"


@pytest.fixture
def vet():
    conn = db.abrir(":memory:")
    demo.crear_demo(conn, "veterinaria", hoy=HOY)
    yield conn
    conn.close()


def _alta(conn, cliente, **datos):
    return animales.crear(conn, cliente, {"nombre": "Luno", "especie": "perro", "chip": CHIP, **datos}, momento=AHORA)


def test_el_animal_que_cambia_de_dueno_se_da_de_alta_con_su_chip(vet):
    a = _alta(vet, 1)
    with pytest.raises(DatoNoValido, match="dalo antes de baja"):
        _alta(vet, 2)
    animales.cambiar(vet, a, {"baja": "otro_dueno"}, HOY)
    b = _alta(vet, 2)
    assert animales.ficha(vet, b, HOY)["chip"] == animales.ficha(vet, a, HOY)["chip"] == CHIP
    # Con el nuevo dueño ya dado de alta, el de antes no puede volver con el mismo chip, ni tenerlo un tercero.
    with pytest.raises(DatoNoValido, match="Ese chip ya es de"):
        animales.cambiar(vet, a, {"baja": None}, HOY)
    with pytest.raises(DatoNoValido, match="Ese chip ya es de"):
        _alta(vet, 1, nombre="Otro")
    animales.cambiar(vet, a, {"notas": "Se fue con su hija", "chip": CHIP, "baja": "otro_dueno"}, HOY)


def test_fallecer_o_dejar_de_venir_no_libera_el_chip(vet):
    a = _alta(vet, 1)
    for motivo in ("fallecido", "no_viene"):
        animales.cambiar(vet, a, {"baja": motivo}, HOY)
        with pytest.raises(DatoNoValido, match="Ese chip ya es de"):
            _alta(vet, 2)


def test_guardar_la_ficha_no_cambia_la_fecha_de_la_baja(vet):
    a = _alta(vet, 1)
    animales.cambiar(vet, a, {"baja": "fallecido"}, date(2026, 12, 1))
    animales.cambiar(vet, a, {"notas": "Muy querido", "baja": "fallecido"}, HOY)  # así lo manda la ficha
    f = animales.ficha(vet, a, HOY)
    assert f["baja_fecha"] == "2026-12-01" and f["notas"] == "Muy querido"
    animales.cambiar(vet, a, {"baja": "no_viene"}, HOY)  # otro motivo sí es otra baja
    assert animales.ficha(vet, a, HOY)["baja_fecha"] == HOY.isoformat()


def test_la_migracion_conserva_los_animales_y_sus_reglas(tmp_path, monkeypatch):
    todas = db.migraciones()
    numero = next(n for n, ruta in todas if ruta.name.endswith("_chip_cambia_de_dueno.sql"))
    monkeypatch.setattr(db, "migraciones", lambda: [m for m in todas if m[0] < numero])
    ruta = tmp_path / "centro.sqlite"
    conn = db.abrir(ruta)
    demo.crear_demo_completa(conn, "veterinaria", ahora=AHORA)
    antes = [tuple(f) for f in conn.execute("SELECT * FROM animal ORDER BY id")]
    citas = conn.execute("SELECT COUNT(*) FROM cita WHERE animal_id IS NOT NULL").fetchone()[0]
    conn.close()
    monkeypatch.setattr(db, "migraciones", lambda: todas)
    conn = db.abrir(ruta)
    assert antes and [tuple(f) for f in conn.execute("SELECT * FROM animal ORDER BY id")] == antes
    assert conn.execute("SELECT COUNT(*) FROM cita WHERE animal_id IS NOT NULL").fetchone()[0] == citas
    assert not conn.execute("PRAGMA foreign_key_check").fetchall()
    for sql in ("DELETE FROM animal WHERE id = 1", "UPDATE animal SET cliente_id = cliente_id + 1 WHERE id = 1"):
        with pytest.raises(db.sqlite3.IntegrityError):
            conn.execute(sql)
    conn.close()


def test_volver_a_subir_un_archivo_estropeado_lo_arregla(vet, tmp_path):
    foto = b"\x89PNG\r\n\x1a\n" + b"0" * 200
    sube = lambda: archivos.guardar(vet, tmp_path, 1, "foto_antes", base64.b64encode(foto).decode(), 1)  # noqa: E731
    a = sube()
    ruta = next(p for p in tmp_path.rglob("*") if p.is_file())
    ruta.write_bytes(b"")  # un corte de luz a mitad de una copia
    with pytest.raises(DatoNoValido, match="no coincide"):
        archivos.leer(vet, tmp_path, a)
    sube()
    assert archivos.leer(vet, tmp_path, a)[1] == foto
    ruta.unlink()
    with pytest.raises(NoEncontrado):
        archivos.leer(vet, tmp_path, a)


def _firmado_por(r) -> None:
    autoridad = x509.load_pem_x509_certificate(r["autoridad"].read_bytes())
    x509.load_pem_x509_certificate(r["certificado"].read_bytes()).verify_directly_issued_by(autoridad)


def test_si_falta_la_autoridad_el_certificado_se_rehace_con_la_nueva(tmp_path):
    base = tmp_path / "centro.sqlite"
    r = certificados.preparar(base, "Centro Inventado", "192.168.1.34")
    r["autoridad"].unlink()
    r = certificados.preparar(base, "Centro Inventado", "192.168.1.34")
    _firmado_por(r)


def test_una_clave_que_no_es_la_del_certificado_se_rehace(tmp_path):
    base, otra = tmp_path / "centro.sqlite", tmp_path / "otro.sqlite"
    r = certificados.preparar(base, "Centro Inventado", "192.168.1.34")
    antes = r["certificado"].read_bytes()
    r["clave"].write_bytes(certificados.preparar(otra, "Otro", None)["clave"].read_bytes())  # corte entre las dos
    r = certificados.preparar(base, "Centro Inventado", "192.168.1.34")
    assert r["certificado"].read_bytes() != antes
    _firmado_por(r)
    assert certificados.preparar(base, "Centro Inventado", "192.168.1.34")["certificado"].read_bytes() \
        == r["certificado"].read_bytes()
