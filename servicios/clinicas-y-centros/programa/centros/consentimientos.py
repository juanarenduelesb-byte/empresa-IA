"""Consentimientos firmados en la tablet: documento, imagen de la firma, fecha, hora y huella SHA-256.

Al firmar se compone el documento con los datos del centro y del cliente, la plantilla y la explicación que
escribe el profesional; se guarda ese texto tal cual, su huella SHA-256 (sobre el texto en UTF-8), la imagen
PNG de la firma y su huella, y la fecha y hora. Nada de eso se puede cambiar ni borrar (disparadores en la
base); retirar un consentimiento es otra fila en `consentimiento_revocado`. `verificar` recalcula las huellas
para comprobar que nadie ha tocado el documento ni la firma.

Consentimientos de menores (PS4): las plantillas marcadas con `menores` las firman los progenitores o tutores
en nombre del paciente. Firman los dos o, si firma uno solo, se escribe el motivo por el que no firma el otro
(sale en el documento). Cada firma se guarda con su huella, y las huellas salen también en el texto firmado.
Con la fecha de nacimiento en la ficha, el programa no deja firmar el de menores a un adulto ni el de adultos a
un menor de 16 si hay versión de menores. Regla propuesta, sin revisión legal: la confirma el abogado.

Autorizaciones de una intervención (VE3): las plantillas marcadas con `por_cita` («Cirugía y anestesia» de
veterinaria) se firman para una cita concreta y su animal: el documento dice qué animal (especie, raza, sexo, chip y
último peso), qué intervención, cuándo y quién la hace. Sirven solo para esa cita: otra cirugía pide otra firma.

Las plantillas (`consentimientos.json`) son BORRADORES inventados sin revisión legal ni sanitaria.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import sqlite3
import struct
from datetime import date, datetime
from pathlib import Path

from . import visto
from .errores import DatoNoValido, NoEncontrado

ARCHIVO_PLANTILLAS = Path(__file__).parent / "consentimientos.json"
FIRMA_MIN, FIRMA_MAX = 100, 300 * 1024
PNG = b"\x89PNG\r\n\x1a\n"
MAX_EXPLICACION = 3000
AVISO_BORRADOR = "BORRADOR SIN REVISIÓN LEGAL. NO USAR CON CLIENTES REALES."
COMERCIALES = "Comunicaciones comerciales"
SUFIJO_MENORES = " de menores"  # «Tratamiento psicológico de menores» cuenta como «Tratamiento psicológico»
EDAD_PROPIA = 16  # hipótesis para el abogado: desde los 16 firma el propio paciente (Ley 41/2002, art. 9)
RELACIONES = ("Madre", "Padre", "Tutor o tutora legal")


def plantillas() -> dict[str, dict]:
    datos = json.loads(ARCHIVO_PLANTILLAS.read_text(encoding="utf-8"))
    return {k: v for k, v in datos.items() if not k.startswith("_")}


def disponibles(nombres_perfil: list[str]) -> list[dict]:
    """Plantillas del perfil que ya tienen texto (las que no, aún no se pueden firmar)."""
    todas = plantillas()
    return [{"nombre": n, "version": todas[n]["version"], "pide_explicacion": todas[n]["pide_explicacion"],
             "parrafos": todas[n]["parrafos"], "menores": bool(todas[n].get("menores")),
             "por_cita": bool(todas[n].get("por_cita"))}
            for n in nombres_perfil if n in todas]


def edad(nacimiento: str | None, dia: date) -> int | None:
    """Años cumplidos el `dia`; None si la ficha no tiene una fecha válida."""
    try:
        n = date.fromisoformat(nacimiento or "")
    except ValueError:
        return None
    return dia.year - n.year - ((dia.month, dia.day) < (n.month, n.day))


def _firmantes(firmantes: list[dict] | None, motivo: str | None) -> tuple[list[dict], str | None]:
    """Valida los progenitores o tutores que firman un consentimiento de menores."""
    firmantes = firmantes or []
    if not 1 <= len(firmantes) <= 2:
        raise DatoNoValido("Un consentimiento de menores lo firman los dos progenitores (o uno, con el motivo).")
    salida = []
    for i, f in enumerate(firmantes, start=1):
        nombre = " ".join((f.get("nombre") or "").split())
        if not 3 <= len(nombre) <= 120:
            raise DatoNoValido(f"Escribe el nombre y apellidos de quien firma ({i}.º).")
        if f.get("relacion") not in RELACIONES:
            raise DatoNoValido("Quien firma es la madre, el padre o el tutor o tutora legal.")
        salida.append({"nombre": nombre, "relacion": f["relacion"], "firma": leer_firma(f.get("firma_png_base64"))})
    if len(salida) == 2 and salida[0]["nombre"].casefold() == salida[1]["nombre"].casefold():
        raise DatoNoValido("Las dos firmas son de personas distintas.")
    motivo = " ".join((motivo or "").split()) or None
    if len(salida) == 1:
        if not motivo or len(motivo) < 10:
            raise DatoNoValido("Firma un solo progenitor: escribe por qué no firma el otro (por ejemplo, que tiene"
                               " la patria potestad en exclusiva o que se le ha informado y lo apunta así el juez).")
        if len(motivo) > 300:
            raise DatoNoValido("El motivo tiene como mucho 300 caracteres.")
    else:
        motivo = None
    return salida, motivo


def _lineas_firmantes(firmantes: list[dict], motivo: str | None) -> list[str]:
    lineas = ["Paciente menor de edad. Firman en su nombre:"]
    lineas += [f"{i}. {f['nombre']} ({f['relacion'].lower()}). Huella de su firma: {huella(f['firma'])}"
               for i, f in enumerate(firmantes, start=1)]
    if motivo:
        lineas.append(f"Firma un solo progenitor. Motivo por el que no firma el otro: {motivo}")
    return lineas


def _peso_texto(kg: float) -> str:
    return f"{kg:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " kg"


def _cita_a_la_vista(conn: sqlite3.Connection, cita_id: int) -> dict:
    f = conn.execute("SELECT substr(ci.inicio, 1, 16) AS inicio, se.nombre AS servicio, a.nombre AS animal FROM cita ci"
                     " JOIN servicio se ON se.id = ci.servicio_id LEFT JOIN animal a ON a.id = ci.animal_id"
                     " WHERE ci.id = ?", (cita_id,)).fetchone()
    return dict(f)


def _lineas_cita(conn: sqlite3.Connection, cliente_id: int, cita_id: int | None, plantilla: str, momento: datetime
                 ) -> tuple[list[str], int | None]:
    """Para una autorización por cita: comprueba la cita y escribe el animal y la intervención (VE3). Se firma antes
    de empezar: con la cita pendiente o, si ya está hecha, con la hora de la firma anterior a su inicio."""
    if cita_id is None:
        raise DatoNoValido(f"«{plantilla}» se firma para una intervención concreta: ábrelo desde su cita.")
    cita = conn.execute(
        "SELECT ci.*, se.nombre AS servicio, pe.nombre AS persona, sa.nombre AS sala FROM cita ci"
        " JOIN servicio se ON se.id = ci.servicio_id JOIN persona pe ON pe.id = ci.persona_id"
        " LEFT JOIN sala sa ON sa.id = ci.sala_id WHERE ci.id = ?", (cita_id,)).fetchone()
    if not cita or cita["cliente_id"] != cliente_id:
        raise DatoNoValido("Esa cita no es de este cliente.")
    antes = momento.strftime("%Y-%m-%dT%H:%M") < cita["inicio"]
    if cita["estado"] in ("anulada", "no_vino") or (cita["estado"] == "hecha" and not antes):
        raise DatoNoValido("La autorización se firma antes de la intervención, con la cita pendiente.")
    if conn.execute(
            "SELECT 1 FROM consentimiento c WHERE c.cita_id = ? AND c.plantilla = ? AND NOT EXISTS"
            " (SELECT 1 FROM consentimiento_revocado r WHERE r.consentimiento_id = c.id)",
            (cita_id, plantilla)).fetchone():
        raise DatoNoValido(f"«{plantilla}» ya está firmado para esta cita.")
    lineas = []
    if cita["animal_id"] is not None:
        from .animales import ESPECIES, sexo_texto  # solo veterinaria

        a = dict(conn.execute("SELECT * FROM animal WHERE id = ?", (cita["animal_id"],)).fetchone())
        peso = conn.execute(
            "SELECT w.peso_kg, w.fecha FROM peso_animal w WHERE w.animal_id = ? AND w.id NOT IN"
            " (SELECT corrige_id FROM peso_animal WHERE corrige_id IS NOT NULL) ORDER BY w.fecha DESC, w.momento DESC,"
            " w.id DESC LIMIT 1", (a["id"],)).fetchone()
        partes = [ESPECIES[a["especie"]], a["raza"], sexo_texto(a),
                  f"nacimiento {a['fecha_nacimiento'][8:10]}/{a['fecha_nacimiento'][5:7]}/{a['fecha_nacimiento'][:4]}"
                  + (" (aproximado)" if a["nacimiento_aprox"] else "") if a["fecha_nacimiento"] else None,
                  f"chip {a['chip']}" if a["chip"] else "sin chip",
                  f"{_peso_texto(peso['peso_kg'])} el {peso['fecha'][8:10]}/{peso['fecha'][5:7]}/{peso['fecha'][:4]}"
                  if peso else "sin peso apuntado"]
        lineas.append(f"Animal: {a['nombre']} ({', '.join(x for x in partes if x)}) (ficha {a['id']})")
        if a["alergias"]:
            lineas.append(f"Alergias que constan: {a['alergias']}")
    dia = f"{cita['inicio'][8:10]}/{cita['inicio'][5:7]}/{cita['inicio'][:4]}"
    lineas.append(f"Intervención: {cita['servicio']}, el {dia} a las {cita['inicio'][11:16]}, con {cita['persona']}"
                  + (f" ({cita['sala']})" if cita["sala"] else "") + f" (cita {cita['id']})")
    return lineas, cita["animal_id"]


def huella(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def leer_firma(firma_base64: str) -> bytes:
    """Decodifica la imagen de la firma (PNG en base64, con o sin prefijo `data:image/png;base64,`)."""
    texto = (firma_base64 or "").strip().removeprefix("data:image/png;base64,")
    try:
        datos = base64.b64decode(texto, validate=True)
    except (binascii.Error, ValueError):
        raise DatoNoValido("La firma no llega bien (base64 no válido).") from None
    if not FIRMA_MIN <= len(datos) <= FIRMA_MAX:
        raise DatoNoValido("La imagen de la firma está vacía o es demasiado grande.")
    if not datos.startswith(PNG) or datos[12:16] != b"IHDR":
        raise DatoNoValido("La firma tiene que ser una imagen PNG.")
    ancho, alto = struct.unpack(">II", datos[16:24])
    if not (100 <= ancho <= 4000 and 40 <= alto <= 4000):
        raise DatoNoValido("La imagen de la firma no tiene un tamaño razonable.")
    return datos


def componer(centro: dict, cliente: dict, plantilla: str, datos: dict, explicacion: str | None,
             firmado_en: str, firmantes: list[str] | None = None) -> str:
    """El documento exacto que se firma. Cambiar una coma cambia la huella."""
    lineas = [
        centro["nombre"] + (f" · NIF {centro['nif']}" if centro.get("nif") else ""),
        f"CONSENTIMIENTO: {plantilla} (plantilla {datos['version']})",
        AVISO_BORRADOR,
        "",
        f"Cliente: {' '.join(x for x in (cliente['nombre'], cliente.get('apellidos')) if x)} (ficha {cliente['id']})",
        *(firmantes or []),
        "",
        *datos["parrafos"],
    ]
    if explicacion:
        lineas += ["", "Explicación del profesional:", explicacion]
    dia = f"{firmado_en[8:10]}/{firmado_en[5:7]}/{firmado_en[:4]}"  # 04/12/2026, como lo lee el cliente
    lineas += ["", f"Firmado en el centro el {dia} a las {firmado_en[11:19]}."]
    return "\n".join(lineas)


def huella_texto(p: dict) -> str:
    """Lo que lee quien firma: si el centro cambia el texto mientras tanto, no vale la firma."""
    return visto.huella(p["parrafos"])


def firmar(
    conn: sqlite3.Connection,
    cliente_id: int,
    plantilla: str,
    firma_base64: str,
    persona_id: int,
    nombres_perfil: list[str],
    explicacion: str | None = None,
    momento: datetime | None = None,
    disponibles_centro: list[dict] | None = None,
    firmantes: list[dict] | None = None,
    motivo_un_firmante: str | None = None,
    cita_id: int | None = None,
    huella_vista: str | None = None,
    cita_vista: dict | None = None,
) -> int:
    """Guarda el consentimiento firmado. `nombres_perfil`: consentimientos que el sector permite.

    `disponibles_centro` (de `gestion.plantillas`): las plantillas activas del centro, con sus cambios y las
    propias; si se pasa, manda sobre `nombres_perfil` y el archivo del programa.

    `firmantes` (en plantillas de menores y en cualquiera si el cliente tiene menos de 16 años): [{nombre, relacion,
    firma_png_base64}], uno o dos; con uno, `motivo_un_firmante` es obligatorio. La primera firma es también la del
    consentimiento (`firma_base64` no se usa).

    `cita_id` (solo en plantillas `por_cita`, VE3): la cita de la intervención que se autoriza. `cita_vista`: el
    servicio, el inicio y el animal que enseñaba la pantalla; `huella_vista`: el texto (`huella_texto`).
    """
    if disponibles_centro is not None:
        datos = next((p for p in disponibles_centro if p["nombre"] == plantilla), None)
        if datos is None:
            raise DatoNoValido(f"El centro no tiene activo el consentimiento «{plantilla[:80]}».")
    else:
        if plantilla not in nombres_perfil:
            raise DatoNoValido(f"Este sector no tiene el consentimiento «{plantilla}».")
        datos = plantillas().get(plantilla)
    if datos is None:
        raise DatoNoValido(f"El consentimiento «{plantilla}» todavía no tiene texto.")
    visto.comprobar(huella_vista, huella_texto(datos), "el texto de este consentimiento", "firmarlo")
    explicacion = (explicacion or "").strip() or None
    if datos["pide_explicacion"] and not explicacion:
        raise DatoNoValido("Este consentimiento necesita que el profesional escriba qué ha explicado.")
    if explicacion and len(explicacion) > MAX_EXPLICACION:
        raise DatoNoValido(f"La explicación tiene como mucho {MAX_EXPLICACION} caracteres.")
    cliente = conn.execute("SELECT id, nombre, apellidos, fecha_nacimiento FROM cliente WHERE id = ?",
                           (cliente_id,)).fetchone()
    if not cliente:
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")
    momento = momento or datetime.now()
    anos = edad(cliente["fecha_nacimiento"], momento.date())
    menores = bool(datos.get("menores"))
    nombres = {p["nombre"] for p in disponibles_centro} if disponibles_centro is not None else set(nombres_perfil)
    if not menores and anos is not None and anos < EDAD_PROPIA:
        if plantilla + SUFIJO_MENORES in nombres:
            raise DatoNoValido(f"Según su ficha, {cliente['nombre']} tiene {anos} años: firma «{plantilla}"
                               f"{SUFIJO_MENORES}», con sus progenitores.")
        menores = True  # sin texto propio de menores, el del centro también lo firman sus progenitores
    if menores:
        if anos is not None and anos >= 18:
            raise DatoNoValido(f"Según su ficha, {cliente['nombre']} es mayor de edad: firma el consentimiento de"
                               " adultos.")
        lista, motivo = _firmantes(firmantes, motivo_un_firmante)
        firma = lista[0]["firma"]
        lineas = _lineas_firmantes(lista, motivo)
    else:
        if firmantes:
            raise DatoNoValido("Este consentimiento lo firma el propio cliente.")
        firma = leer_firma(firma_base64)
        lista, lineas = [], None
    animal_id = None
    if datos.get("por_cita"):
        de_cita, animal_id = _lineas_cita(conn, cliente_id, cita_id, plantilla, momento)
        lineas = [*(lineas or []), *de_cita]
        visto.campos(cita_vista, _cita_a_la_vista(conn, cita_id), cita_vista or {}, "la cita que se autoriza",
                     "firmarlo")
    elif cita_id is not None:
        raise DatoNoValido(f"«{plantilla}» no va de una cita concreta: se firma desde la ficha.")
    else:
        cita_id = None
    centro = dict(conn.execute("SELECT nombre, nif FROM centro").fetchone())
    firmado_en = momento.isoformat(timespec="seconds")
    documento = componer(centro, dict(cliente), plantilla, datos, explicacion, firmado_en, lineas)
    cid = conn.execute(
        "INSERT INTO consentimiento (cliente_id, plantilla, version, documento, documento_sha256, firma_png,"
        " firma_sha256, firmado_en, persona_id, cita_id, animal_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (cliente_id, plantilla, datos["version"], documento, huella(documento.encode("utf-8")), firma,
         huella(firma), firmado_en, persona_id, cita_id, animal_id),
    ).lastrowid
    conn.executemany(
        "INSERT INTO consentimiento_firmante (consentimiento_id, orden, nombre, relacion, firma_png, firma_sha256)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        [(cid, i, f["nombre"], f["relacion"], f["firma"], huella(f["firma"])) for i, f in enumerate(lista, start=1)])
    return cid


def revocar(conn: sqlite3.Connection, consentimiento_id: int, persona_id: int, motivo: str | None = None) -> None:
    """Retira el consentimiento y los demás que el cliente tenga vigentes de la misma plantilla (y de la misma cita, si
    son de una intervención): si lo firmó dos veces y dice que no, es que no. Retirar las comunicaciones comerciales
    quita también la casilla de la ficha, que es la que miran los avisos."""
    este = conn.execute("SELECT * FROM consentimiento WHERE id = ?", (consentimiento_id,)).fetchone()
    if not este:
        raise NoEncontrado(f"No existe el consentimiento {consentimiento_id}.")
    if conn.execute("SELECT 1 FROM consentimiento_revocado WHERE consentimiento_id = ?",
                    (consentimiento_id,)).fetchone():
        raise DatoNoValido("Ese consentimiento ya estaba retirado.")
    if motivo is not None and len(motivo) > 300:
        raise DatoNoValido("El motivo tiene como mucho 300 caracteres.")
    base = este["plantilla"].removesuffix(SUFIJO_MENORES)
    ahora = datetime.now().isoformat(timespec="seconds")
    iguales = [f["id"] for f in conn.execute(
        "SELECT id FROM consentimiento c WHERE cliente_id = ? AND plantilla IN (?, ?) AND cita_id IS ? AND NOT EXISTS"
        " (SELECT 1 FROM consentimiento_revocado r WHERE r.consentimiento_id = c.id)",
        (este["cliente_id"], base, base + SUFIJO_MENORES, este["cita_id"]))]
    conn.executemany("INSERT INTO consentimiento_revocado (consentimiento_id, revocado_en, persona_id, motivo)"
                     " VALUES (?, ?, ?, ?)", [(i, ahora, persona_id, motivo) for i in iguales])
    if base == COMERCIALES:
        conn.execute("UPDATE cliente SET acepta_comunicaciones = 0 WHERE id = ?", (este["cliente_id"],))


def sql_vale_por_edad(co: str, dia: str) -> str:
    """Condición SQL: el consentimiento `co` lo firmó quien tenía que firmarlo, con la fecha de nacimiento de hoy en la
    ficha. Lo que firmaron sus progenitores deja de valer cuando cumple 18; lo que firmó con menos de 16 años no vale.
    `dia`: expresión SQL con el día de la cita."""
    nacido = f"(SELECT fecha_nacimiento FROM cliente WHERE id = {co}.cliente_id)"
    otros = f"EXISTS (SELECT 1 FROM consentimiento_firmante cf WHERE cf.consentimiento_id = {co}.id)"
    return (f"({nacido} IS NULL OR CASE WHEN {otros} THEN date({nacido}, '+18 years') > {dia}"
            f" ELSE date({nacido}, '+{EDAD_PROPIA} years') <= substr({co}.firmado_en, 1, 10) END)")


def vigente(conn: sqlite3.Connection, cliente_id: int, plantilla: str, dia: str | None = None) -> bool:
    """¿Tiene el cliente firmado ese consentimiento (o su versión de menores), sin retirar y por quien tocaba?"""
    return conn.execute(
        "SELECT 1 FROM consentimiento c LEFT JOIN consentimiento_revocado r ON r.consentimiento_id = c.id"
        " WHERE c.cliente_id = ? AND c.plantilla IN (?, ?) AND r.consentimiento_id IS NULL AND "
        + sql_vale_por_edad("c", "?"),
        (cliente_id, plantilla, plantilla + SUFIJO_MENORES, dia or date.today().isoformat())).fetchone() is not None


def de_cliente(conn: sqlite3.Connection, cliente_id: int) -> list[dict]:
    """Los consentimientos del cliente; los de una intervención llevan su cita, su animal y el servicio (VE3)."""
    return [dict(f) for f in conn.execute(
        "SELECT c.id, c.plantilla, c.version, c.firmado_en, c.documento_sha256, p.nombre AS persona,"
        " r.revocado_en, c.cita_id, ci.inicio AS cita_inicio, se.nombre AS cita_servicio,"
        " an.nombre AS animal FROM consentimiento c JOIN persona p ON p.id = c.persona_id"
        " LEFT JOIN consentimiento_revocado r ON r.consentimiento_id = c.id"
        " LEFT JOIN cita ci ON ci.id = c.cita_id LEFT JOIN servicio se ON se.id = ci.servicio_id"
        " LEFT JOIN animal an ON an.id = c.animal_id WHERE c.cliente_id = ?"
        " ORDER BY c.firmado_en DESC, c.id DESC", (cliente_id,))]


def ver(conn: sqlite3.Connection, consentimiento_id: int) -> dict:
    """El consentimiento completo, con la firma como imagen, quién lo recogió y la comprobación de las huellas.

    El documento que se enseña e imprime es el texto guardado tal cual (lo que se firmó), no uno recompuesto."""
    fila = conn.execute(
        "SELECT c.*, r.revocado_en, r.motivo, TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente,"
        " p.nombre AS persona, pr.nombre AS retirado_por FROM consentimiento c"
        " JOIN cliente cl ON cl.id = c.cliente_id JOIN persona p ON p.id = c.persona_id"
        " LEFT JOIN consentimiento_revocado r ON r.consentimiento_id = c.id"
        " LEFT JOIN persona pr ON pr.id = r.persona_id WHERE c.id = ?", (consentimiento_id,)
    ).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el consentimiento {consentimiento_id}.")
    datos = dict(fila)
    firma = datos.pop("firma_png")
    datos["firma"] = "data:image/png;base64," + base64.b64encode(firma).decode("ascii")
    datos["firmantes"] = [
        {"orden": f["orden"], "nombre": f["nombre"], "relacion": f["relacion"],
         "firma": "data:image/png;base64," + base64.b64encode(f["firma_png"]).decode("ascii")}
        for f in conn.execute("SELECT * FROM consentimiento_firmante WHERE consentimiento_id = ? ORDER BY orden",
                              (consentimiento_id,))]
    datos["integro"] = verificar(conn, consentimiento_id)
    return datos


def entre(documento: str, antes: str, despues: str) -> str:
    """Lo que un documento guardado dice entre dos trozos fijos (vacío si no están: así no cuadra al recomponerlo)."""
    _, hay, resto = documento.partition(antes)
    dentro, cierra, _ = resto.partition(despues)
    return dentro if hay and cierra else ""


def verificar(conn: sqlite3.Connection, consentimiento_id: int) -> bool:
    """Recalcula las huellas del documento y de la firma y las compara con las guardadas."""
    fila = conn.execute("SELECT documento, documento_sha256, firma_png, firma_sha256 FROM consentimiento"
                        " WHERE id = ?", (consentimiento_id,)).fetchone()
    if not fila:
        raise NoEncontrado(f"No existe el consentimiento {consentimiento_id}.")
    firmantes = conn.execute("SELECT firma_png, firma_sha256 FROM consentimiento_firmante"
                             " WHERE consentimiento_id = ?", (consentimiento_id,)).fetchall()
    return (huella(fila["documento"].encode("utf-8")) == fila["documento_sha256"]
            and huella(fila["firma_png"]) == fila["firma_sha256"]
            and all(huella(f["firma_png"]) == f["firma_sha256"]
                    and f"Huella de su firma: {f['firma_sha256']}" in fila["documento"] for f in firmantes))
