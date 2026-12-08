"""D0 (D-042): copias cifradas con la clave del centro, clave equivocada que no toca nada, copias antiguas sin
cifrar que se restauran con aviso, contraseña del correo cifrada y HTTPS en la wifi con la autoridad del centro.
Todo inventado."""

import socket
import sqlite3
import ssl
import threading
import time
import urllib.request
from datetime import date, datetime, timedelta

import pytest
from centros import app as app_mod
from centros import certificados, cifrado, copias, correo, db, demo
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from conftest import LUNES
from cryptography import x509

NOCHE = datetime(2027, 1, 11, 21, 30)


@pytest.fixture
def base(tmp_path):
    ruta = tmp_path / "centro.sqlite"
    c = db.abrir(ruta, hilos=True)
    demo.crear_demo(c, "peluqueria", hoy=date.fromisoformat(LUNES))
    yield c, ruta
    c.close()


def _clientes(conn):
    return conn.execute("SELECT COUNT(*) FROM cliente").fetchone()[0]


def test_la_clave_se_crea_una_vez_junto_a_la_base_y_se_puede_escribir_a_mano(base):
    conn, ruta = base
    clave = cifrado.clave_de(conn)
    archivo = cifrado.archivo_de_clave(ruta)
    assert archivo.is_file() and (archivo.stat().st_mode & 0o077) == 0  # solo el usuario del ordenador
    assert cifrado.clave_de(conn) == clave  # no cambia en cada arranque
    texto = cifrado.texto_de(clave)
    assert len(texto.split("-")) == 13 and all(len(g) == 4 for g in texto.split("-"))
    assert cifrado.leer_texto(texto.lower().replace("-", " ")) == clave
    with pytest.raises(DatoNoValido):
        cifrado.leer_texto(texto[:-5])
    # La clave no va dentro de la base (ni, por tanto, dentro de sus copias).
    assert texto.encode() not in ruta.read_bytes()


def test_una_copia_cifrada_no_se_lee_sin_la_clave(base):
    conn, _ = base
    carpeta = copias.carpeta_de(conn)
    clave = cifrado.clave_de(conn)
    r = copias.hacer(conn, carpeta, "manual", NOCHE, clave=clave)
    copia = carpeta / r["nombre"]
    datos = copia.read_bytes()
    assert r["cifrada"] and copia.suffix == ".cifrada"
    assert not datos.startswith(b"SQLite format 3") and b"Inventad" not in datos  # nada en claro
    with pytest.raises(sqlite3.DatabaseError):  # SQLite no la abre
        sqlite3.connect(copia).execute("SELECT * FROM cliente").fetchall()
    with pytest.raises(DatoNoValido, match="clave"):
        copias.comprobar(copia)
    assert copias.comprobar(copia, clave)["clientes"] == _clientes(conn)
    # En la carpeta de la nube nunca hay un archivo sin cifrar, ni temporal.
    assert sorted(f.name for f in carpeta.iterdir() if f.is_file()) == sorted([r["nombre"], copias.REGISTRO])
    assert copias.listar(carpeta)[0]["cifrada"] is True


def test_clave_equivocada_no_restaura_nada_y_no_rompe_la_base(base):
    conn, _ = base
    carpeta = copias.carpeta_de(conn)
    clave = cifrado.clave_de(conn)
    hecha = copias.hacer(conn, carpeta, "noche", NOCHE, clave=clave)
    crear_cliente(conn, "Cliente Posterior", "Inventado")
    antes = _clientes(conn)
    for mala in (None, cifrado.nueva_clave()):
        with pytest.raises(DatoNoValido):
            copias.restaurar(conn, hecha["nombre"], clave=mala, clave_centro=clave)
    assert _clientes(conn) == antes  # la base sigue igual
    assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert [c["motivo"] for c in copias.listar(carpeta)] == ["noche"]  # ni siquiera la copia previa
    # Una copia cifrada tocada (un byte cambiado) se detecta y tampoco restaura.
    ruta = carpeta / hecha["nombre"]
    datos = bytearray(ruta.read_bytes())
    datos[-40] ^= 1
    ruta.write_bytes(bytes(datos))
    with pytest.raises(DatoNoValido, match="dañada"):
        copias.restaurar(conn, hecha["nombre"], clave=clave, clave_centro=clave)
    assert _clientes(conn) == antes


def test_con_la_clave_buena_restaura_y_la_previa_tambien_va_cifrada(base, tmp_path):
    conn, _ = base
    nube = tmp_path / "nube"
    nube.mkdir()
    copias.poner_config(conn, str(nube), 30)
    clave = cifrado.clave_de(conn)
    antes = _clientes(conn)
    hecha = copias.hacer(conn, nube, "noche", NOCHE, clave=clave)
    crear_cliente(conn, "Cliente Posterior", "Inventado")
    r = copias.restaurar(conn, hecha["nombre"], ahora=NOCHE + timedelta(hours=12), clave=clave, clave_centro=clave)
    assert _clientes(conn) == antes and r["cifrada"] and r["aviso"] is None
    assert r["previa"].endswith("antes-de-restaurar.cifrada")
    assert not [f for f in nube.iterdir() if f.name.endswith((".sqlite", ".tmp"))]


def test_las_copias_antiguas_sin_cifrar_se_restauran_con_aviso(base):
    conn, _ = base
    carpeta = copias.carpeta_de(conn)
    clave = cifrado.clave_de(conn)
    vieja = copias.hacer(conn, carpeta, "noche", NOCHE)  # como las de antes de D0
    assert vieja["nombre"].endswith(".sqlite") and not vieja["cifrada"]
    crear_cliente(conn, "Cliente Posterior", "Inventado")
    r = copias.restaurar(conn, vieja["nombre"], ahora=NOCHE + timedelta(hours=1), clave_centro=clave)
    assert r["aviso"] == copias.AVISO_SIN_CIFRAR and not r["cifrada"]
    assert r["previa"].endswith(".cifrada")  # lo nuevo ya sale cifrado


def test_la_contrasena_del_correo_se_cifra_y_tras_restaurar_en_otro_ordenador(base, tmp_path):
    conn, _ = base
    conn.execute("UPDATE correo_config SET contrasena = 'clave-de-prueba-inventada' WHERE id = 1")  # de antes de D0
    app_mod.crear_app(conn)  # al arrancar se cifra
    guardada = conn.execute("SELECT contrasena FROM correo_config").fetchone()[0]
    assert guardada.startswith(cifrado.PREFIJO_TEXTO) and "clave-de-prueba" not in guardada
    assert correo.contrasena(conn) == "clave-de-prueba-inventada"
    assert correo.cifrar_contrasena_guardada(conn) == "igual"
    # Otro ordenador (otra clave): con la clave de la copia se pasa a la suya; sin ella, se borra y vuelve a prueba.
    otra = cifrado.nueva_clave()
    cifrado.archivo_de_clave(base[1]).write_text(cifrado.texto_de(otra) + "\n", encoding="utf-8")
    clave_vieja = cifrado.leer_texto(cifrado.texto_de(cifrado.nueva_clave()))  # no es la de la copia
    assert correo.cifrar_contrasena_guardada(conn, clave_vieja) == "borrada"
    assert conn.execute("SELECT contrasena, modo FROM correo_config").fetchone()[:] == (None, "prueba")


# --- HTTPS en la wifi ---------------------------------------------------------------------------------------


def test_certificados_de_la_autoridad_del_centro(tmp_path):
    base = tmp_path / "centro.sqlite"
    r = certificados.preparar(base, "Centro Inventado", "192.168.1.34")
    autoridad = x509.load_pem_x509_certificate(r["autoridad"].read_bytes())
    servidor = x509.load_pem_x509_certificate(r["certificado"].read_bytes())
    assert autoridad.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
    assert servidor.issuer == autoridad.subject
    servidor.verify_directly_issued_by(autoridad)
    nombres = servidor.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    assert {str(i) for i in nombres.get_values_for_type(x509.IPAddress)} == {"127.0.0.1", "192.168.1.34"}
    assert (r["clave"].stat().st_mode & 0o077) == 0
    # Misma IP: no se rehace; otra IP: se rehace con la misma autoridad.
    antes = r["certificado"].read_bytes()
    assert certificados.preparar(base, "Centro Inventado", "192.168.1.34")["certificado"].read_bytes() == antes
    r2 = certificados.preparar(base, "Centro Inventado", "192.168.1.50")
    assert r2["certificado"].read_bytes() != antes and r2["autoridad"].read_bytes() == r["autoridad"].read_bytes()


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_el_servidor_responde_por_https_y_reparte_la_autoridad(base, tmp_path):
    import uvicorn

    conn, ruta = base
    tls = certificados.preparar(ruta, "Peluquería Inventada", None)
    puerto = _puerto_libre()
    url = f"https://127.0.0.1:{puerto}/"
    app = app_mod.crear_app(conn, direccion_red=url, autoridad=tls["autoridad"])
    servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="warning",
                                             ssl_certfile=str(tls["certificado"]), ssl_keyfile=str(tls["clave"])))
    hilo = threading.Thread(target=servidor.run, daemon=True)
    hilo.start()
    try:
        for _ in range(100):
            if servidor.started:
                break
            time.sleep(0.05)
        contexto = ssl.create_default_context(cafile=str(tls["autoridad"]))  # la tablet con la autoridad instalada
        with urllib.request.urlopen(url + "api/estado", context=contexto, timeout=5) as r:
            assert r.status == 200
        with urllib.request.urlopen(url + "autoridad.crt", context=contexto, timeout=5) as r:
            assert r.read() == tls["autoridad"].read_bytes() and b"PRIVATE" not in tls["autoridad"].read_bytes()
        # Sin la autoridad instalada, el navegador no se fía (no hay HTTPS «a medias»).
        with pytest.raises(urllib.error.URLError):
            urllib.request.urlopen(url + "api/estado", context=ssl.create_default_context(), timeout=5)
    finally:
        servidor.should_exit = True
        hilo.join(timeout=5)
