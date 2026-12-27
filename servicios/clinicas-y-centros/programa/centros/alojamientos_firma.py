"""Alojamientos (A8, 18/12/2026; AL11): firma del parte de cada viajero en la tablet.

Norma: RD 933/2021 (https://www.boe.es/buscar/act.php?id=BOE-A-2021-17461), art. 4.2 y anexo I A.4.a **releídos en
el BOE el 18/12/2026** (texto consolidado, «Última actualización, publicada el 27/10/2021»: sin cambios desde que se
publicó). Copia literal en `servicios/oficios/alojamientos/normativa.md`.

- **Art. 4.2.** «Los partes de entrada […] deberán ser firmados por toda persona mayor de catorce años que haga uso de
  los mismos, conforme al sistema y modelo que se establezca. En el caso de las personas menores de catorce años, sus
  datos serán proporcionados por la persona mayor de edad de la que vayan acompañados.» Así que:
  - firma **cada viajero de 14 años o más** su propio parte (sin fecha de nacimiento no se sabe la edad: se le pide);
  - el menor de 14 **no firma**; su parte (nombre, apellidos, nacimiento, documento si lo tiene y parentesco) sale en
    el texto que firma el adulto que lo acompaña, porque es quien da esos datos.
  - «mayor de catorce años»: el programa pide la firma desde que cumple 14 (`EDAD_FIRMA`, ya en A2). Si «mayor de
    catorce» es «de 15 en adelante» lo dice el abogado; con 14 se pide de más, nunca de menos.
- **Anexo I A.4.a y B.4.a.** «Datos del contrato. – Número de referencia. – Fecha. – Firmas.» El resumen del parte dice
  cuántas firmas hay y cuáles faltan.
- **«Sistema y modelo que se establezca».** No se ha leído ningún modelo de Interior: el texto que se firma es el
  resumen del propio anexo, con cada inciso, como los consentimientos de centros (`consentimientos.py`): se guarda el
  texto exacto, la imagen de la firma, sus huellas SHA-256 y la fecha y hora, y nada se cambia ni se borra.

Lo que se decide aquí sin norma (para el abogado y Juan, ver «Pendiente de tu aprobación» de docs/21):
1. Solo se firma un parte **completo** (sin nada en «falta» salvo la firma): firmar datos a medias no prueba nada.
2. Si después cambia un dato que salía en lo firmado (del viajero, de la reserva o de un menor al que acompaña), la
   firma ya no vale y se pide otra; la vieja se queda con su texto.
3. La firma **no** bloquea apuntar la llegada como comunicada (art. 6.3 b): el plazo de 24 horas corre igual, y que
   la falta de firma frene la comunicación cambiaría pruebas de A2 y A6, que no se tocan sin aprobación.

El texto lleva el número de documento: se guarda **cifrado** con la clave del centro (D-042), y la imagen también.
"""

from __future__ import annotations

import base64
import hashlib
import sqlite3
from datetime import date, datetime

from . import alojamientos as al
from . import alojamientos_parte as ap
from . import cifrado, visto
from .consentimientos import leer_firma
from .errores import DatoNoValido, NoEncontrado

ARTICULO = "RD 933/2021, art. 4.2"


def _huella(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def _linea_viajero(v: dict, profesional: bool) -> list[str]:
    lineas = []
    for campo, texto, inciso_a, inciso_b in ap.CAMPOS_VIAJERO:
        inciso = inciso_a if profesional else inciso_b
        if inciso:
            lineas.append(f"  {inciso} {texto}: {ap._valor(v, campo)}")
    return lineas


def cuerpo(conn: sqlite3.Connection, reserva_id: int, viajero_id: int) -> str:
    """El parte del viajero tal como se firma, sin la línea de la fecha. Cambiar una coma cambia la huella."""
    r = al.reserva(conn, reserva_id)
    profesional = bool(al.es_profesional(conn))
    letra = "A" if profesional else "B"
    lista = ap.viajeros(conn, reserva_id)
    v = next((x for x in lista if x["id"] == viajero_id), None)
    if v is None:
        raise NoEncontrado("Ese viajero no es de esta reserva.")
    centro = conn.execute("SELECT nombre FROM centro").fetchone()[0]
    lineas = [centro, f"PARTE DE ENTRADA DEL VIAJERO ({ARTICULO}; anexo I {letra})",
              "Modelo propio del programa: el «sistema y modelo» de Interior no se ha leído.", "",
              f"{letra}.4.a Número de referencia: {r['numero']}", f"{letra}.4.a Fecha: {r['fecha_contrato']}",
              f"{letra}.4.b Entrada: {r['llegada']} {r['hora_llegada']} · Salida: {r['salida']} {r['hora_salida']}",
              f"Unidad: {r['unidad']}", "", f"{letra}.3 Viajero {v['orden']}", *_linea_viajero(v, profesional)]
    menores = [x for x in lista if x.get("acompanante_id") == v["id"] and not x["firma"]]
    if menores:
        lineas += ["", "Menores de catorce años que me acompañan, cuyos datos doy yo (art. 4.2):"]
        for m in menores:
            lineas.append(f"  Viajero {m['orden']}" + (f" ({m['parentesco']})" if m["parentesco"] else ""))
            lineas += [f"  {x}" for x in _linea_viajero(m, profesional)]
    visto = v["documento_visto"]
    lineas += ["", f"Documento visto por recepción el {visto[8:10]}/{visto[5:7]}/{visto[:4]} (art. 4.3)."
               if visto else "Documento sin ver por recepción (art. 4.3).",
               "Declaro que estos datos son ciertos."]
    return "\n".join(lineas)


def _firmas_viajero(conn: sqlite3.Connection, viajero_id: int) -> list[sqlite3.Row]:
    return conn.execute("SELECT id, cuerpo_sha256, firmado_en FROM viajero_firma WHERE viajero_id = ? ORDER BY id DESC",
                        (viajero_id,)).fetchall()


def estados(conn: sqlite3.Connection, reserva_id: int) -> list[dict]:
    """Por viajero: si firma (art. 4.2) y en qué está su firma: «firmado», «pendiente», «volver a firmar» (cambió algo
    de lo firmado) o «no firma» (menor de 14). Un parte bloqueado (AL12) no tiene viajeros."""
    lista = []
    for v in ap.viajeros(conn, reserva_id):
        e = {"viajero_id": v["id"], "orden": v["orden"], "firma": v["firma"], "firma_id": None, "firmado_en": None,
             "anteriores": 0}
        if not v["firma"]:
            lista.append({**e, "estado": "no firma"})
            continue
        firmas = _firmas_viajero(conn, v["id"])
        actual = _huella(cuerpo(conn, reserva_id, v["id"]).encode("utf-8")) if firmas else None
        vale = next((f for f in firmas if f["cuerpo_sha256"] == actual), None)
        if vale is not None:  # la más reciente que firma exactamente el parte de hoy
            e.update(estado="firmado", firma_id=vale["id"], firmado_en=vale["firmado_en"], anteriores=len(firmas) - 1)
        elif firmas:
            e.update(estado="volver a firmar", firma_id=firmas[0]["id"], anteriores=len(firmas))
        else:
            e["estado"] = "pendiente"
        lista.append(e)
    return lista


def pendientes(conn: sqlite3.Connection, reserva_id: int) -> list[dict]:
    return [e for e in estados(conn, reserva_id) if e["estado"] in ("pendiente", "volver a firmar")]


def firmar(conn: sqlite3.Connection, reserva_id: int, viajero_id: int, firma_base64: str, persona_id: int,
           momento: datetime | None = None, huella_vista: str | None = None) -> int:
    """Guarda la firma del viajero sobre su parte completo (art. 4.2). Solo de 14 años o más."""
    r = ap._reserva_abierta(conn, reserva_id)
    v = next((x for x in ap.viajeros(conn, reserva_id) if x["id"] == viajero_id), None)
    if v is None:
        raise NoEncontrado("Ese viajero no es de esta reserva.")
    if not v["firma"]:
        raise DatoNoValido(f"Tiene {v['edad']} años: los menores de catorce no firman; sus datos van en el parte del"
                           f" adulto que los acompaña ({ARTICULO}).")
    if v["faltan"]:
        f = v["faltan"][0]
        raise DatoNoValido(f"Al parte le faltan {len(v['faltan'])} datos (el primero: {f['texto']}, {f['inciso']}):"
                           " complétalo antes de firmar.")
    falta_menor = next((m for m in ap.viajeros(conn, reserva_id)
                        if m.get("acompanante_id") == viajero_id and not m["firma"] and m["faltan"]), None)
    if falta_menor:
        raise DatoNoValido(f"Al parte del menor que acompaña (viajero {falta_menor['orden']}) le faltan datos:"
                           " complétalo antes, que también lo firma.")
    if next(e for e in estados(conn, reserva_id) if e["viajero_id"] == viajero_id)["estado"] == "firmado":
        raise DatoNoValido("Ese parte ya está firmado y no ha cambiado nada desde entonces.")
    imagen = leer_firma(firma_base64)
    momento = momento or datetime.now()
    texto = cuerpo(conn, reserva_id, viajero_id)
    visto.comprobar(huella_vista, visto.huella(texto), "este parte", "firmarlo")
    firmado_en = momento.isoformat(timespec="seconds")
    documento = f"{texto}\n\nFirmado en {r['numero']} el {firmado_en[8:10]}/{firmado_en[5:7]}/{firmado_en[:4]} a las" \
                f" {firmado_en[11:19]}."
    clave = cifrado.clave_de(conn)
    return conn.execute(
        "INSERT INTO viajero_firma (viajero_id, reserva_id, documento_cifrado, documento_sha256, cuerpo_sha256,"
        " firma_cifrada, firma_sha256, firmado_en, persona_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (viajero_id, reserva_id, cifrado.cifrar_texto(documento, clave), _huella(documento.encode("utf-8")),
         _huella(texto.encode("utf-8")), cifrado.cifrar_texto(base64.b64encode(imagen).decode("ascii"), clave),
         _huella(imagen), firmado_en, persona_id)).lastrowid


def ver(conn: sqlite3.Connection, reserva_id: int, firma_id: int) -> dict:
    """El parte firmado tal cual se firmó, la firma como imagen y la comprobación de las huellas."""
    f = conn.execute("SELECT f.*, p.nombre AS persona FROM viajero_firma f JOIN persona p ON p.id = f.persona_id"
                     " WHERE f.id = ? AND f.reserva_id = ?", (firma_id, reserva_id)).fetchone()
    if not f:
        raise NoEncontrado("Esa firma no es de esta reserva.")
    clave = cifrado.clave_de(conn)
    documento = cifrado.descifrar_texto(f["documento_cifrado"], clave)
    imagen = base64.b64decode(cifrado.descifrar_texto(f["firma_cifrada"], clave))
    e = next((x for x in estados(conn, reserva_id) if x["viajero_id"] == f["viajero_id"]), {})
    return {"id": f["id"], "viajero_id": f["viajero_id"], "firmado_en": f["firmado_en"], "persona": f["persona"],
            "documento": documento, "documento_sha256": f["documento_sha256"],
            "firma": "data:image/png;base64," + base64.b64encode(imagen).decode("ascii"),
            "integro": _huella(documento.encode("utf-8")) == f["documento_sha256"]
            and _huella(imagen) == f["firma_sha256"],
            "vigente": e.get("estado") == "firmado" and e.get("firma_id") == f["id"]}


def linea_resumen(conn: sqlite3.Connection, reserva_id: int) -> str:
    """Para A.4.a «Firmas» del resumen del parte."""
    lista = [e for e in estados(conn, reserva_id) if e["firma"]]
    if not lista:
        return "—"
    hechas = [e for e in lista if e["estado"] == "firmado"]
    faltan = [str(e["orden"]) for e in lista if e["estado"] != "firmado"]
    texto = f"{len(hechas)} de {len(lista)} firmadas en la tablet ({ARTICULO})"
    return texto + (f"; falta la del viajero {', '.join(faltan)}" if faltan else "")


def hoy_pendientes(conn: sqlite3.Connection, hoy: date) -> list[dict]:
    """Estancias de hoy (llegada hasta hoy y salida después) con firmas sin recoger, para «Hoy» (AP1, A9)."""
    lista = []
    for r in conn.execute("SELECT id, numero FROM reserva WHERE estado = 'confirmada' AND llegada <= ? AND salida > ?"
                          " AND NOT EXISTS (SELECT 1 FROM parte_bloqueo b WHERE b.reserva_id = reserva.id)"
                          " ORDER BY llegada, id", (hoy.isoformat(), hoy.isoformat())):
        p = pendientes(conn, r["id"])
        if p:
            lista.append({"reserva_id": r["id"], "numero": r["numero"], "firmas": len(p)})
    return lista
