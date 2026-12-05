"""P3 (C4): confirmar o deshacer antes de borrar o anular, y «Deshacer» de los avisos marcados por error.

La parte de pantalla (botón ocupado, pantalla de espera y de error con «Volver a intentar», «Deshacer» en el
aviso) se comprobó con Playwright (capturas `estados-*` del 05/12). Aquí, lo que se puede fijar con pruebas:
la API de deshacer y que ninguna acción que borra, anula o quita algo guardado sale sin confirmación.
"""

import re
from datetime import date
from pathlib import Path

import pytest
from centros import avisos
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido

APP_JS = Path(__file__).resolve().parents[2] / "servicios/clinicas-y-centros/programa/centros/web/app.js"
DESTRUCTIVO = re.compile(r'api\("(?:DELETE|POST)", `[^`]*/(?:anular|quitar|borrar|retirar|restaurar|deshacer)\b'
                         r'|api\("DELETE", `')
# Una confirmación propia (`confirma`) en las líneas de antes, o la llamada está dentro de una ventana propia con
# lo que pasa y el motivo (el «enviar» del formulario de una función `dialogo…`).
CONFIRMA = re.compile(r"confirma\(")
FUNCION = re.compile(r"^(?:async )?function (\w+)\(")


def test_sin_dialogos_del_navegador():
    js = APP_JS.read_text(encoding="utf-8")
    assert not re.search(r"(?<![\w.])(?:window\.)?(?:confirm|prompt|alert)\(", js)


def test_lo_que_borra_o_anula_pide_confirmacion_antes():
    lineas = APP_JS.read_text(encoding="utf-8").splitlines()
    sin_confirmar = []
    for i, linea in enumerate(lineas):
        if not DESTRUCTIVO.search(linea) or "/api/avisos/" in linea:  # los avisos se deshacen (abajo)
            continue
        antes = "\n".join(lineas[max(0, i - 10):i + 1])
        funcion = next((m.group(1) for x in reversed(lineas[:i]) if (m := FUNCION.match(x))), "")
        en_ventana = funcion.startswith("dialogo") and 'addEventListener("submit"' in "\n".join(lineas[max(0, i - 3):i])
        if not CONFIRMA.search(antes) and not en_ventana:
            sin_confirmar.append(f"{i + 1}: {linea.strip()[:100]}")
    assert not sin_confirmar, "Sin confirmar:\n" + "\n".join(sin_confirmar)


def test_avisos_marcados_por_error_se_deshacen(conn):
    cid = crear_cliente(conn, "Eva", "Inventada", telefono="600111222", fecha_nacimiento="1990-01-11",
                        acepta_comunicaciones=True)
    avisos.cambiar_config(conn, "cumpleanos", activo=True)
    avisos.generar(conn, date(2027, 1, 11))
    aviso = [a for a in avisos.del_dia(conn, "2027-01-11") if a["cliente_id"] == cid][0]["id"]
    with pytest.raises(DatoNoValido, match="no se puede deshacer"):
        avisos.deshacer(conn, aviso)  # sigue preparado
    for estado in ("descartado", "hecho_a_mano"):
        avisos.marcar(conn, aviso, estado)
        avisos.deshacer(conn, aviso)
        fila = conn.execute("SELECT estado, resuelto_en FROM aviso WHERE id = ?", (aviso,)).fetchone()
        assert tuple(fila) == ("preparado", None)
    conn.execute("UPDATE aviso SET estado = 'enviado' WHERE id = ?", (aviso,))
    with pytest.raises(DatoNoValido, match="ya salió por correo"):
        avisos.deshacer(conn, aviso)
