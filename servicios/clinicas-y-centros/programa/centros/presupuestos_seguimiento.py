"""Presupuestos (B3, PR3 y PR11): los que esperan respuesta, los que caducan, recordarlos y por qué se pierden.

- **Esperan respuesta.** Todo lo presentado sin decidir. «Toca recordar» cuando han pasado N días desde que se presentó
  o desde el último contacto (5 si el titular no pone otra cosa: hipótesis, no sale de ninguna fuente) y sigue valiendo.
- **Con un toque.** El texto sale preparado con el nombre, el número, el total y hasta cuándo vale; se abre WhatsApp o
  el correo y **lo manda la persona**: el programa no envía nada. El PDF se adjunta a mano (un enlace no puede
  llevarlo). Al abrirlo queda apuntado; no se sabe si al final se mandó ni si el cliente lo leyó.
- **Caducar** no es aceptar ni perder: sale aparte para volver a presentarlo o darlo por perdido.
- **Cómo van.** De los presentados en un periodo, cuántos se aceptan y cuántos se pierden, en número y en importe, y por
  qué. El porcentaje va sobre los ya decididos; los caducados sin apuntar se cuentan aparte para no maquillarlo.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime

from . import presupuestos as pr
from .errores import DatoNoValido
from .presupuesto_obra import _dia, _eur, _texto
from .presupuestos_firma import fin_desistimiento

DIAS_RECORDATORIO = 5
MEDIOS = {"whatsapp": "WhatsApp", "correo": "Correo", "telefono": "Llamada", "en_mano": "En mano"}
TIPOS = {"envio": "Enviado", "recordatorio": "Recordado", "nota": "Nota"}
CADUCA_PRONTO = 7  # días
CADUCADOS_RECIENTES = 30
ACEPTADOS_RECIENTES = 30


def dias_recordatorio(conn: sqlite3.Connection) -> int:
    f = conn.execute("SELECT dias_recordatorio FROM pres_ajustes").fetchone()
    return f[0] if f else DIAS_RECORDATORIO


def guardar_dias(conn: sqlite3.Connection, dias: int) -> None:
    if isinstance(dias, bool) or not isinstance(dias, int) or not 1 <= dias <= 60:
        raise DatoNoValido("Los días para recordar van de 1 a 60.")
    conn.execute("INSERT INTO pres_ajustes (id, dias_recordatorio) VALUES (1, ?) ON CONFLICT (id) DO UPDATE SET"
                 " dias_recordatorio = excluded.dias_recordatorio", (dias,))


def apuntar(conn: sqlite3.Connection, version_id: int, persona_id: int, tipo: str, medio: str | None = None,
            texto: str | None = None, momento: datetime | None = None) -> int:
    v = pr.version(conn, version_id)
    if tipo not in TIPOS or (tipo == "nota") != (medio is None) or (medio is not None and medio not in MEDIOS):
        raise DatoNoValido("Di cómo ha sido el contacto: WhatsApp, correo, llamada o en mano.")
    momento = momento or datetime.now()
    if tipo != "nota":
        pr.exige_abierta(v)
    if tipo == "recordatorio" and momento.date().isoformat() > v["valido_hasta"]:
        raise DatoNoValido(f"El presupuesto {v['numero']} ya no vale: preséntalo otra vez antes de recordarlo.")
    texto = _texto(texto, "la nota", 1000)
    if tipo == "nota" and not texto:
        raise DatoNoValido("Escribe la nota.")
    return conn.execute("INSERT INTO pres_contacto (version_id, tipo, medio, texto, momento, persona_id)"
                        " VALUES (?, ?, ?, ?, ?, ?)",
                        (version_id, tipo, medio, texto, momento.isoformat(timespec="seconds"), persona_id)).lastrowid


def contactos(conn: sqlite3.Connection, pres_id: int) -> list[dict]:
    """Todo el seguimiento del presupuesto, de todas sus versiones, el último primero."""
    return [{**dict(f), "tipo_texto": TIPOS[f["tipo"]], "medio_texto": MEDIOS.get(f["medio"])} for f in conn.execute(
        "SELECT c.id, c.tipo, c.medio, c.texto, c.momento, v.version, p.nombre AS persona FROM pres_contacto c"
        " JOIN pres_version v ON v.id = c.version_id JOIN persona p ON p.id = c.persona_id WHERE v.pres_id = ?"
        " ORDER BY c.momento DESC, c.id DESC", (pres_id,))]


def mensajes(conn: sqlite3.Connection, version_id: int, hoy: date | None = None) -> dict:
    """Los textos preparados para mandar o recordar esa versión. Salen de lo guardado; no los escribe ninguna IA."""
    hoy = hoy or date.today()
    v = pr.version(conn, version_id)
    d = json.loads(v["datos"])
    c = conn.execute("SELECT c.nombre, c.telefono, c.email, c.fiscal_nif FROM cliente c JOIN pres p ON p.cliente_id ="
                     " c.id WHERE p.id = ?", (v["pres_id"],)).fetchone()
    hola = "Hola:" if c["fiscal_nif"] else f"Hola, {c['nombre'].split()[0]}:"
    firma = d["emisor"]["nombre"]
    quedan = (date.fromisoformat(v["valido_hasta"]) - hoy).days
    plazo = ("vale solo hasta hoy" if quedan == 0 else "vale hasta mañana" if quedan == 1
             else f"vale hasta el {_dia(v['valido_hasta'])}")
    total = f"{_eur(v['total_cent'])} con impuestos"
    otra = f" (versión {v['version']})" if v["version"] > 1 else ""
    return {
        "numero": v["numero"], "telefono": c["telefono"], "email": c["email"], "version_id": version_id,
        "asunto": f"Presupuesto {v['numero']}: {d['titulo']}",
        "envio": f"{hola}\nTe mando el presupuesto {v['numero']}{otra} de «{d['titulo']}»: {total}. {plazo[0].upper()}"
                 f"{plazo[1:]}. Si tienes cualquier duda, me dices.\n{firma}",
        "recordatorio": f"{hola}\n¿Has podido mirar el presupuesto {v['numero']} de «{d['titulo']}»? Son {total} y"
                        f" {plazo}. Si quieres que cambie algo, me dices.\n{firma}",
    }


def pendientes(conn: sqlite3.Connection, hoy: date | None = None) -> list[dict]:
    """Los que esperan respuesta y los caducados sin decidir: primero lo que toca recordar y lo que caduca antes."""
    hoy = hoy or date.today()
    cada = dias_recordatorio(conn)
    salida = []
    for x in pr.lista(conn, hoy):
        if x["estado"] not in ("presentado", "caducado"):
            continue
        u = conn.execute("SELECT tipo, momento FROM pres_contacto WHERE version_id = ? AND tipo != 'nota'"
                         " ORDER BY momento DESC, id DESC LIMIT 1", (x["version_id"],)).fetchone()
        n = conn.execute("SELECT COUNT(*) FROM pres_contacto WHERE version_id = ? AND tipo = 'recordatorio'",
                         (x["version_id"],)).fetchone()[0]
        ultimo = max(x["presentado_en"], u["momento"] if u else "")[:10]
        sin_noticias = (hoy - date.fromisoformat(ultimo)).days
        quedan = (date.fromisoformat(x["valido_hasta"]) - hoy).days
        salida.append({**{k: x[k] for k in ("id", "numero", "version", "version_id", "titulo", "cliente", "cliente_id",
                                            "telefono", "email", "total_cent", "estado", "estado_texto",
                                            "presentado_en", "valido_hasta")},
                       "dias_esperando": (hoy - date.fromisoformat(x["presentado_en"][:10])).days,
                       "enviado": u is not None, "recordatorios": n, "sin_noticias_dias": sin_noticias,
                       "quedan_dias": quedan, "caduca_pronto": 0 <= quedan <= CADUCA_PRONTO,
                       "toca": x["estado"] == "presentado" and sin_noticias >= cada})
    return sorted(salida, key=lambda p: (p["estado"] == "caducado", not p["toca"],
                                         p["quedan_dias"] if p["estado"] == "presentado" else -p["quedan_dias"]))


def vista(conn: sqlite3.Connection, hoy: date | None = None) -> dict:
    lista = pendientes(conn, hoy)
    esperan = [p for p in lista if p["estado"] == "presentado"]
    return {"esperan": esperan, "caducados": [p for p in lista if p["estado"] == "caducado"],
            "esperan_cent": sum(p["total_cent"] for p in esperan), "dias_recordatorio": dias_recordatorio(conn),
            "motivos": pr.MOTIVOS}


def hoy(conn: sqlite3.Connection, dia: date) -> dict:
    """Para «Hoy» del titular y administración (PRP1)."""
    v = vista(conn, dia)
    aceptados = []
    for f in conn.execute(
            "SELECT v.id, v.pres_id, v.numero, v.datos, v.decidido_en, v.aceptado_total_cent, v.empezar_antes,"
            " p.cliente_id, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente FROM pres_version v"
            " JOIN pres p ON p.id = v.pres_id JOIN cliente c ON c.id = p.cliente_id WHERE v.estado = 'aceptado' AND"
            " NOT EXISTS (SELECT 1 FROM pres_anulacion a WHERE a.version_id = v.id) AND"
            " julianday(?) - julianday(substr(v.decidido_en, 1, 10)) BETWEEN 0 AND ? ORDER BY v.decidido_en DESC",
            (dia.isoformat(), ACEPTADOS_RECIENTES)):
        d = json.loads(f["datos"])
        fin = fin_desistimiento(d, date.fromisoformat(f["decidido_en"][:10]))
        cita = conn.execute("SELECT MIN(inicio) FROM cita WHERE cliente_id = ? AND estado != 'anulada' AND inicio >= ?",
                            (f["cliente_id"], dia.isoformat())).fetchone()[0]
        aceptados.append({"id": f["pres_id"], "numero": f["numero"], "titulo": d["titulo"], "cliente": f["cliente"],
                          "cliente_id": f["cliente_id"], "total_cent": f["aceptado_total_cent"],
                          "decidido_en": f["decidido_en"], "proxima_cita": cita,
                          # Sin petición expresa, hasta que pase el plazo no conviene empezar (RDLeg 1/2007, art. 99.3).
                          "esperar_hasta": fin.isoformat() if fin and fin >= dia and not f["empezar_antes"] else None})
    caducados = [p for p in v["caducados"] if -p["quedan_dias"] <= CADUCADOS_RECIENTES]
    return {"esperan": len(v["esperan"]), "esperan_cent": v["esperan_cent"],
            "recordar": [p for p in v["esperan"] if p["toca"]],
            "caducan": [p for p in v["esperan"] if p["caduca_pronto"]], "caducados": caducados,
            "aceptados": aceptados, "borradores": pr.lista(conn, dia, "borrador")[:5],
            "dias_recordatorio": v["dias_recordatorio"]}


def como_van(conn: sqlite3.Connection, desde: date, hasta: date, dia: date | None = None) -> dict:
    """Los presentados por primera vez en el periodo y cómo están hoy."""
    dia = dia or date.today()
    if hasta < desde:
        raise DatoNoValido("El periodo va al revés.")
    primera = {f["pres_id"]: f["d"] for f in conn.execute(
        "SELECT pres_id, MIN(substr(presentado_en, 1, 10)) AS d FROM pres_version GROUP BY pres_id")}
    dentro = [x for x in pr.lista(conn, dia) if x["version_id"]
              and desde.isoformat() <= primera[x["id"]] <= hasta.isoformat()]
    grupos = {k: {"n": 0, "cent": 0} for k in ("presentado", "caducado", "aceptado", "rechazado", "anulado")}
    motivos: dict[str, dict] = {}
    dias = []
    for x in dentro:
        g = grupos[x["estado"]]
        g["n"] += 1
        g["cent"] += x["total_cent"]
        if x["estado"] == "rechazado":
            m = motivos.setdefault(x["motivo"], {"motivo": x["motivo"], "texto": x["motivo_texto"], "n": 0, "cent": 0})
            m["n"] += 1
            m["cent"] += x["total_cent"]
        if x["estado"] == "aceptado":
            dias.append((date.fromisoformat(x["decidido_en"][:10]) - date.fromisoformat(primera[x["id"]])).days)
    # Lo aceptado que luego se anuló cuenta como decidido, pero no como ganado.
    decididos = sum(grupos[k]["n"] for k in ("aceptado", "rechazado", "anulado"))
    dinero = sum(grupos[k]["cent"] for k in ("aceptado", "rechazado", "anulado"))
    return {"desde": desde.isoformat(), "hasta": hasta.isoformat(), "presentados": len(dentro),
            "presentados_cent": sum(g["cent"] for g in grupos.values()), "grupos": grupos, "decididos": decididos,
            "aceptados_pct": round(100 * grupos["aceptado"]["n"] / decididos) if decididos else None,
            "aceptados_dinero_pct": round(100 * grupos["aceptado"]["cent"] / dinero) if dinero else None,
            "dias_en_aceptar": sorted(dias)[len(dias) // 2] if dias else None,
            "motivos": sorted(motivos.values(), key=lambda m: (-m["n"], -m["cent"]))}
