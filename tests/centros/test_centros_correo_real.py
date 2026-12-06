"""Envío real de correo con el servidor del centro (C4, N7), probado solo contra un servidor SMTP simulado.

El servidor simulado vive en este archivo: escucha en 127.0.0.1, habla lo justo de SMTP (EHLO, AUTH PLAIN,
MAIL, RCPT, DATA, QUIT), guarda lo que recibe y nunca reenvía nada. Ningún correo sale del ordenador.
Datos inventados: direcciones con el dominio reservado `.invalid`.
"""

from __future__ import annotations

import base64
import email
import socketserver
import threading
from datetime import date
from email import policy

import pytest
from centros import avisos, cifrado, correo, db, exportar, perfiles
from centros.app import crear_app
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

LUNES = "2027-01-11"  # el mismo lunes que conftest

USUARIO, CLAVE = "hola@peluqueria.invalid", "clave-de-aplicacion-inventada"


class _Manejador(socketserver.StreamRequestHandler):
    def _di(self, linea: str) -> None:
        self.wfile.write((linea + "\r\n").encode())

    def handle(self) -> None:
        try:
            self._conversa()
        except (ConnectionError, OSError):
            return  # el cliente cortó (por ejemplo, al intentar SSL contra este servidor sin cifrar)

    def _conversa(self) -> None:
        srv = self.server
        self._di("220 simulado.invalid ESMTP")
        mensaje = {"de": None, "para": []}
        while True:
            linea = self.rfile.readline().decode("utf-8", "replace").rstrip("\r\n")
            if not linea:
                return
            orden = linea.split(" ", 1)[0].upper()
            if orden in ("EHLO", "HELO"):
                self.wfile.write(b"250-simulado.invalid\r\n250-AUTH PLAIN\r\n250 8BITMIME\r\n")
            elif orden == "AUTH":
                partes = linea.split()
                _, usuario, clave = base64.b64decode(partes[2]).decode().split("\x00")
                srv.intentos_login.append(usuario)
                self._di("235 Bien" if (usuario, clave) == (USUARIO, CLAVE) else "535 Credenciales no validas")
            elif orden == "MAIL":
                mensaje = {"de": linea[10:].strip("<> "), "para": []}
                self._di("250 Vale")
            elif orden == "RCPT":
                para = linea[8:].strip("<> ")
                if "rechazo" in para:
                    self._di("550 Buzon desconocido")
                else:
                    mensaje["para"].append(para)
                    self._di("250 Vale")
            elif orden == "DATA":
                self._di("354 Adelante")
                cuerpo = []
                while (x := self.rfile.readline()) not in (b".\r\n", b""):
                    cuerpo.append(x)
                srv.recibidos.append({**mensaje, "datos": b"".join(cuerpo).decode()})
                self._di("250 Recibido")
            elif orden == "QUIT":
                self._di("221 Adios")
                return
            else:
                self._di("250 Vale")


class _Servidor(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


@pytest.fixture
def smtp():
    srv = _Servidor(("127.0.0.1", 0), _Manejador)
    srv.recibidos, srv.intentos_login = [], []
    hilo = threading.Thread(target=srv.serve_forever, daemon=True)
    hilo.start()
    yield srv
    srv.shutdown()
    srv.server_close()


def _puerto_cerrado() -> int:
    s = _Servidor(("127.0.0.1", 0), _Manejador)
    puerto = s.server_address[1]
    s.server_close()
    return puerto


def _cliente_con_aviso(conn, email_="eva@ejemplo.invalid", nombre="Eva"):
    cid = crear_cliente(conn, nombre, "Inventada", email=email_, telefono="600111222", fecha_nacimiento="1990-01-11",
                        acepta_comunicaciones=True)
    avisos.cambiar_config(conn, "cumpleanos", activo=True, por_correo=True)
    avisos.generar(conn, date.fromisoformat(LUNES))
    return [a for a in avisos.del_dia(conn, LUNES) if a["cliente_id"] == cid][0]["id"]


def _configurar(conn, smtp, clave=CLAVE):
    correo.cambiar_remitente(conn, USUARIO)
    correo.cambiar_servidor(conn, "127.0.0.1", smtp.server_address[1], "ninguna", USUARIO, clave)


def test_viene_apagado_y_no_se_enciende_sin_una_prueba_que_salga(conn, ids, smtp):
    assert correo.config(conn)["modo"] == "prueba"
    _configurar(conn, smtp)
    with pytest.raises(DatoNoValido, match="correo de prueba"):
        correo.cambiar_modo(conn, "real")
    with pytest.raises(Exception, match="CHECK"):  # la base tampoco lo deja
        conn.execute("UPDATE correo_config SET modo = 'real'")
    correo.probar(conn, ids["admin"])
    assert len(smtp.recibidos) == 1 and smtp.recibidos[0]["para"] == [USUARIO]  # al propio centro
    correo.cambiar_modo(conn, "real")
    assert correo.config(conn)["modo"] == "real"
    # Cambiar el servidor o el remitente lo devuelve al modo de prueba.
    correo.cambiar_servidor(conn, "127.0.0.1", smtp.server_address[1], "ninguna", USUARIO, None)
    assert correo.config(conn)["modo"] == "prueba" and correo.config(conn)["probado_en"] is None
    correo.probar(conn, ids["admin"])
    correo.cambiar_modo(conn, "real")
    correo.cambiar_remitente(conn, "otra@peluqueria.invalid")
    assert correo.config(conn)["modo"] == "prueba"


def test_aviso_sale_de_verdad_por_el_servidor_simulado(conn, ids, smtp):
    aviso_id = _cliente_con_aviso(conn)
    _configurar(conn, smtp)
    correo.probar(conn, ids["admin"])
    correo.cambiar_modo(conn, "real")
    correo_id = correo.enviar_aviso(conn, aviso_id, ids["admin"])
    recibido = smtp.recibidos[-1]
    assert recibido["de"] == USUARIO and recibido["para"] == ["eva@ejemplo.invalid"]
    assert smtp.intentos_login == [USUARIO, USUARIO]
    msg = email.message_from_string(recibido["datos"], policy=policy.default)
    assert "cumpleaños" in msg["Subject"] and msg["Auto-Submitted"] == "auto-generated"
    fila = conn.execute("SELECT modo, resultado, error FROM correo WHERE id = ?", (correo_id,)).fetchone()
    assert tuple(fila) == ("real", "enviado", None)
    assert conn.execute("SELECT estado FROM aviso WHERE id = ?", (aviso_id,)).fetchone()["estado"] == "enviado"


def test_en_modo_de_prueba_no_se_conecta_a_nada(conn, ids, smtp):
    aviso_id = _cliente_con_aviso(conn)
    _configurar(conn, smtp)  # servidor puesto pero sin encender
    correo_id = correo.enviar_aviso(conn, aviso_id, ids["admin"])
    assert smtp.recibidos == [] and smtp.intentos_login == []
    fila = conn.execute("SELECT modo, resultado FROM correo WHERE id = ?", (correo_id,)).fetchone()
    assert tuple(fila) == ("prueba", "guardado")


def test_fallos_quedan_apuntados_en_espanol_y_el_aviso_sigue_por_mandar(conn, ids, smtp):
    aviso_id = _cliente_con_aviso(conn, "rechazo@ejemplo.invalid")
    _configurar(conn, smtp)
    correo.probar(conn, ids["admin"])
    correo.cambiar_modo(conn, "real")
    with pytest.raises(correo.NoSalio, match="no acepta la dirección rechazo@ejemplo.invalid") as e:
        correo.enviar_aviso(conn, aviso_id, ids["admin"])
    assert e.value.conexion is False
    assert conn.execute("SELECT estado FROM aviso WHERE id = ?", (aviso_id,)).fetchone()["estado"] == "preparado"
    ultimo = correo.bandeja(conn)[0]
    assert ultimo["resultado"] == "fallido" and "no acepta la dirección" in ultimo["error"]
    assert ultimo["estado_aviso"] == "preparado"  # la pantalla ofrece «Reintentar»
    # Los automáticos no lo reintentan solos.
    assert correo.enviar_automaticos(conn, LUNES) == []
    assert len([c for c in correo.bandeja(conn) if c["resultado"] == "fallido"]) == 1


def test_contrasena_mala_puerto_cerrado_y_ssl_contra_un_servidor_sin_cifrar(conn, ids, smtp):
    _configurar(conn, smtp, clave="otra-clave")
    with pytest.raises(correo.NoSalio, match="usuario o la contraseña"):
        correo.probar(conn, ids["admin"])
    assert correo.config(conn)["probado_en"] is None
    correo.cambiar_servidor(conn, "127.0.0.1", _puerto_cerrado(), "ninguna", USUARIO, CLAVE)
    with pytest.raises(correo.NoSalio, match="No se ha podido conectar"):
        correo.probar(conn, ids["admin"])
    correo.cambiar_servidor(conn, "127.0.0.1", smtp.server_address[1], "ssl", USUARIO, CLAVE)
    with pytest.raises(correo.NoSalio, match="cifrar la conexión|cortado la conexión"):
        correo.probar(conn, ids["admin"])
    fallidos = [c for c in correo.bandeja(conn) if c["resultado"] == "fallido"]
    assert len(fallidos) == 3 and all(c["error"] for c in fallidos)
    with pytest.raises(DatoNoValido, match="correo de prueba"):
        correo.cambiar_modo(conn, "real")


def test_automaticos_se_paran_si_no_hay_conexion(conn, ids, smtp):
    _cliente_con_aviso(conn)
    _cliente_con_aviso(conn, "luis@ejemplo.invalid", "Luis")
    _configurar(conn, smtp)
    correo.probar(conn, ids["admin"])
    correo.cambiar_modo(conn, "real")
    smtp.shutdown()
    smtp.server_close()
    assert correo.enviar_automaticos(conn, LUNES) == []
    # Un solo intento apuntado: no insiste con cada aviso.
    assert len([c for c in correo.bandeja(conn) if c["resultado"] == "fallido"]) == 1


def test_sin_cifrar_solo_en_este_ordenador_y_servidor_bien_escrito(conn):
    for malo, motivo in [("smtp.ejemplo.invalid", "Sin cifrar"), ("https://smtp.ejemplo.invalid", "servidor"),
                         ("smtp ejemplo", "servidor")]:
        with pytest.raises(DatoNoValido, match=motivo):
            correo.cambiar_servidor(conn, malo, 25, "ninguna", None, None)
    correo.cambiar_servidor(conn, "smtp.ejemplo.invalid", 587, "starttls", "u@ejemplo.invalid", "x")
    with pytest.raises(DatoNoValido, match="puerto"):
        correo.cambiar_servidor(conn, "smtp.ejemplo.invalid", None, "starttls", None, None)
    # Quitar el servidor lo deja todo limpio.
    correo.cambiar_servidor(conn, "", None, "starttls", None, None)
    c = correo.config(conn)
    assert (c["servidor"], c["usuario"], c["tiene_contrasena"]) == (None, None, False)


def test_la_contrasena_no_sale_por_la_api_ni_en_la_exportacion(conn, smtp):
    _configurar(conn, smtp)
    assert "contrasena" not in correo.config(conn) and correo.config(conn)["tiene_contrasena"] is True
    correo.cambiar_servidor(conn, "127.0.0.1", smtp.server_address[1], "ninguna", USUARIO, None)  # la deja
    # D0 (D-042): la base guarda la contraseña cifrada con la clave del centro, no en claro, y se sigue leyendo.
    guardada = conn.execute("SELECT contrasena FROM correo_config").fetchone()[0]
    assert CLAVE not in guardada and guardada.startswith(cifrado.PREFIJO_TEXTO)
    assert correo.contrasena(conn) == CLAVE
    assert ("correo_config", "contrasena") in exportar.OCULTAS


def test_api_solo_direccion_y_flujo_completo(smtp):
    conn = db.abrir(":memory:", hilos=True)
    perfiles.iniciar_centro(conn, "peluqueria", "Peluquería Ficticia Ejemplo", [
        perfiles.PersonaAlta(nombre="Dire Inventada", rol="admin", pin="4821", tiene_agenda=False),
        perfiles.PersonaAlta(nombre="Recep Inventada", rol="recepcion", pin="5937", tiene_agenda=False)])
    c = TestClient(crear_app(conn))
    equipo = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM persona")}

    def entra(nombre, pin):
        t = c.post("/api/sesion", json={"persona_id": equipo[nombre], "pin": pin}).json()["token"]
        return {"Authorization": f"Bearer {t}"}

    dire, recep = entra("Dire Inventada", "4821"), entra("Recep Inventada", "5937")
    servidor = {"servidor": "127.0.0.1", "puerto": smtp.server_address[1], "seguridad": "ninguna",
                "usuario": USUARIO, "contrasena": CLAVE}
    assert c.put("/api/correo/servidor", json=servidor, headers=recep).status_code == 403
    assert c.post("/api/correo/probar", headers=recep).status_code == 403
    assert c.put("/api/correo/modo", json={"modo": "real"}, headers=recep).status_code == 403
    assert c.put("/api/correo", json={"remitente": USUARIO}, headers=dire).status_code == 200
    r = c.put("/api/correo/servidor", json=servidor, headers=dire)
    assert r.status_code == 200 and "contrasena" not in r.json() and r.json()["tiene_contrasena"]
    assert CLAVE not in r.text
    assert c.put("/api/correo/modo", json={"modo": "real"}, headers=dire).status_code >= 400
    r = c.post("/api/correo/probar", headers=dire)
    assert r.status_code == 201 and r.json()["probado_en"]
    assert c.put("/api/correo/modo", json={"modo": "real"}, headers=dire).json()["modo"] == "real"
    r = c.get("/api/correo", headers=recep)
    assert r.json()["modo"] == "real" and r.json()["correos"][0]["resultado"] == "enviado"
    assert CLAVE not in r.text
    conn.close()


def test_migracion_17_conserva_el_remitente_y_la_bandeja():
    import sqlite3

    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    for numero, ruta in db.migraciones():
        if numero > 16:
            break
        conn.executescript(f"BEGIN;\n{ruta.read_text(encoding='utf-8')}\nPRAGMA user_version = {numero};\nCOMMIT;")
    conn.execute("UPDATE correo_config SET remitente = 'hola@centro.invalid'")
    conn.execute("INSERT INTO correo (para, asunto, cuerpo, mensaje, modo, enviado_en)"
                 " VALUES ('eva@ejemplo.invalid', 'Asunto', 'Texto', 'Mensaje', 'prueba', '2027-01-10T10:00:00')")
    db.migrar(conn)
    assert correo.config(conn)["remitente"] == "hola@centro.invalid" and correo.config(conn)["modo"] == "prueba"
    assert [(c["modo"], c["resultado"]) for c in correo.bandeja(conn)] == [("prueba", "guardado")]
    with pytest.raises(sqlite3.DatabaseError, match="no se borra"):
        conn.execute("DELETE FROM correo")
