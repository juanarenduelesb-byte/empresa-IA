"""Borradores de carta de un siniestro (Q11). Plantilla fija y datos ya revisados: aquí no escribe ninguna IA.

Dos cartas, según la acción que dieron las reglas sobre lo que revisó el tramitador:
- `pedir_documentacion`: a quien avisó, con la lista exacta de lo que falta.
- `trasladar_a_aseguradora`: a la aseguradora de la póliza, cuando reclama un tercero (LCS art. 76).

**No se envía nada.** Es un texto para copiar, y ninguna capacidad de la puerta lo manda. Lo que la correduría no tiene
guardado (nombres, contacto) sale como hueco entre corchetes; no se copia nada del mensaje, no se habla de cobertura ni
de culpa, y a un tercero no se le confirma nada de la póliza de otra persona.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import date

VERSION = "cartas-1"  # si cambia un texto, cambia también esto: la carta aprobada dice con cuál se hizo
CON_CARTA = ("pedir_documentacion", "trasladar_a_aseguradora")
_CANAL = {"correo": "por correo", "telefono": "por teléfono", "whatsapp": "por WhatsApp",
          "formulario": "por el formulario", "presencial": "en la oficina"}
# Los códigos del ramo y de la causa no llevan tildes; una carta, sí. Las mismas que en oficina/siniestros.js.
TILDES = {"automovil": "automóvil", "colision": "colisión", "danos": "daños", "electricos": "eléctricos",
          "averia": "avería", "caida": "caída", "inundacion": "inundación", "erupcion": "erupción",
          "volcanica": "volcánica", "ciclonica": "ciclónica", "atipica": "atípica", "rebelion": "rebelión",
          "sedicion": "sedición", "motin": "motín", "actuacion": "actuación"}
_FIRMA = "Un saludo,\n[quién firma]\n{correduria}"
_SALUD = ("Si hay alguien herido, no nos mande informes médicos ni otros datos de salud: díganos solo que hay heridos "
          "y le llamamos.")


@dataclass(frozen=True)
class Carta:
    tipo: str
    plantilla: str
    para: str
    asunto: str
    cuerpo: str
    huecos: list[str]

    @property
    def huella(self) -> str:
        """Lo que se aprueba es este texto exacto."""
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _dia(x: str | None) -> str:
    return f"{date.fromisoformat(x):%d/%m/%Y}" if x else ""


def legible(codigo: str) -> str:
    return " ".join(TILDES.get(p, p) for p in codigo.split("_"))


def _que_falta(v: dict) -> list[str]:
    """Lo mismo que mira EX-13 (`apertura.evaluar`), dicho para quien lo tiene que contestar."""
    tercero = v["remitente"] == "tercero"
    falta = []
    if not v["poliza_numero"]:
        falta.append("El nombre de la persona contra la que reclama y, si la sabe, su compañía de seguros."
                     if tercero else "El número de su póliza. Viene en el contrato y en el recibo.")
    if not v["fecha_ocurrencia"]:
        falta.append("El día en que ocurrió." if tercero or v["fecha_conocimiento"] else
                     "El día en que ocurrió y, si fue otro, el día en que usted lo supo.")
    if not v["hay_descripcion"]:
        falta.append("Qué pasó y qué daños hay, con sus palabras. Si tiene fotos, mándelas.")
    if not v["hay_contacto"]:
        falta.append("Un teléfono o un correo para poder hablar con usted.")
    return falta


def redactar(accion: str, valores: dict, *, correduria: str, aseguradora: str | None, canal: str,
             recibido_el: date) -> Carta | None:
    """La carta que toca, o None si la acción no lleva carta. Siempre sale igual con los mismos datos."""
    firma, aviso = _FIRMA.format(correduria=correduria), f"{_CANAL[canal]} el {recibido_el:%d/%m/%Y}"
    if accion == "pedir_documentacion":
        falta = _que_falta(valores)
        if not falta:
            return None
        lista = "\n".join(f"- {x}" for x in falta)
        cuerpo = (f"Hola, [nombre]:\n\nHemos recibido su aviso {aviso}. Para poder seguir nos falta:\n\n{lista}\n\n"
                  f"Puede contestarnos por el mismo sitio. {_SALUD}\n\n"
                  "En cuanto lo tengamos, le decimos el siguiente paso. Este mensaje no dice si el siniestro está "
                  f"cubierto: eso lo decide la aseguradora.\n\n{firma}")
        return Carta(accion, VERSION, "[quien avisó, por donde escribió]", "Nos falta un dato para seguir con su aviso"
                     if len(falta) == 1 else "Nos faltan datos para seguir con su aviso", cuerpo,
                     ["nombre", "quién firma"])
    if accion == "trasladar_a_aseguradora":
        datos = [f"- Póliza: {valores['poliza_numero']}"]
        if valores["ramo"]:
            datos.append(f"- Ramo: {legible(valores['ramo'])}")
        datos.append(f"- Fecha que declara: {_dia(valores['fecha_ocurrencia'])}")
        if valores["causa"]:
            datos.append(f"- Causa que declara: {legible(valores['causa'])}")
        datos.append(f"- Recibido {aviso}")
        lista = "\n".join(datos)
        cuerpo = ("Buenos días:\n\nLes trasladamos la reclamación de una persona que dice haber sufrido un daño "
                  f"causado por un asegurado suyo:\n\n{lista}\n\nSon datos declarados por quien reclama. No los hemos "
                  "comprobado y no valoramos ni la responsabilidad ni la cobertura.\n\nDatos de contacto de quien "
                  "reclama: [nombre y contacto de quien reclama]\n\nLes pedimos que nos confirmen que la han recibido "
                  f"y el número de expediente.\n\n{firma}")
        huecos = ["nombre y contacto de quien reclama", "quién firma"]
        return Carta(accion, VERSION, aseguradora or "[aseguradora]",
                     f"Reclamación de un tercero · póliza {valores['poliza_numero']}", cuerpo,
                     huecos if aseguradora else ["aseguradora", *huecos])
    return None
