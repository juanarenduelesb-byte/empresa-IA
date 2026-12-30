"""El conocimiento del cliente en la oficina (NX2): buscar con cita, y añadir y decidir documentos.

Las reglas (quién lee, quién decide, qué se puede buscar) están en `varios.db.conocimiento`. La búsqueda va en el cuerpo
y no en la dirección: lo que alguien busca puede ser un dato y las direcciones quedan en los registros del servidor.
"""

from __future__ import annotations

import re
import uuid
from typing import Literal

from fastapi import APIRouter
from pydantic import Field

from varios.db.conocimiento import LECTORES, Conocimiento
from varios.db.modelos import LARGO_ORIGINAL

from .oficina import Ctx, Entrada

# De lo común, a la pantalla de un cliente solo llega lo de su oficio (normas, glosarios). El resto de `knowledge/` son
# las fichas internas de Esclusa.
COMUN = "knowledge/sectores/"

router = APIRouter(prefix="/conocimiento", tags=["conocimiento"])


class Busqueda(Entrada):
    texto: str = Field(min_length=1, max_length=300)


class DocumentoNuevo(Entrada):
    nombre: str = Field(min_length=1, max_length=200)
    texto: str = Field(min_length=1, max_length=LARGO_ORIGINAL)
    lectores: list[Literal[LECTORES]] = Field(default=[], max_length=len(LECTORES))  # type: ignore[valid-type]


class Decision(Entrada):
    a: Literal["aceptado", "retirado", "rechazado"]
    motivo: str = Field(min_length=1, max_length=1000)


def _ver(c: Conocimiento, o, nombres: dict) -> dict:
    return {"id": str(o.id), "nombre": o.nombre, "titulo": o.titulo, "estado": o.estado, "avisos": o.avisos,
            "lectores": o.lectores, "huella": o.huella_sha256, "bytes": o.tamano_bytes,
            "subido_por": nombres.get(str(o.subido_por), ""), "creado_en": o.creado_en.isoformat(),
            "decidido_por": nombres.get(str(o.decidido_por), "") if o.decidido_por else None,
            "decidido_en": o.decidido_en.isoformat() if o.decidido_en else None, "motivo": o.motivo,
            "puedes_decidir": c.puede_decidir(o)}


def _fuentes(fuentes: list[dict]) -> list[dict]:
    """La ruta de la ficha en el repositorio no le dice nada a un cliente si hay una norma detrás."""
    return [f for f in fuentes if not f["codigo"].startswith("repo:")] or fuentes


def _trozos(fragmento: str) -> list[dict]:
    """El fragmento en pedazos, con lo encontrado marcado: la pantalla lo pinta sin interpretar HTML."""
    return [{"texto": x.strip("\x02\x03"), "marca": x.startswith("\x02")}
            for x in re.split("(\x02[^\x03]*\x03)", fragmento) if x.strip("\x02\x03")]


@router.post("/buscar")
def buscar(b: Busqueda, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        filas, alguna = repo.buscar_conocimiento(b.texto, 20, COMUN), False
        palabras = re.findall(r"\w+", re.sub(r"(^|\s)-\S+", " ", b.texto))  # lo que se quita con «-» no se busca
        if not filas and len(palabras) > 1:  # quien no es técnico escribe una frase: vale que lleve alguna palabra
            filas = repo.buscar_conocimiento(" OR ".join(p for p in palabras if p.lower() != "or"), 20, COMUN)
            alguna = bool(filas)
        return {"solo_alguna": alguna, "resultados": [{
            "titulo": f["titulo"], "comun": f["cliente_id"] is None, "estado": f["estado"],
            "fragmento": _trozos(f["fragmento"]), "fuentes": _fuentes(f["fuentes"])} for f in filas]}


@router.get("/documentos")
def documentos(ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        c, nombres = Conocimiento(repo), repo.nombres()
        return {"documentos": [_ver(c, o, nombres) for o in c.originales()]}


@router.get("/documentos/{original_id}")
def documento(original_id: uuid.UUID, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        c = Conocimiento(repo)
        o = c.original(original_id)
        return _ver(c, o, repo.nombres()) | {"contenido": o.contenido}


@router.post("/documentos", status_code=201)
def subir(d: DocumentoNuevo, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        c = Conocimiento(repo)
        return _ver(c, c.subir(d.nombre, d.texto, d.lectores), repo.nombres())


@router.post("/documentos/{original_id}/decision")
def decidir(original_id: uuid.UUID, d: Decision, ctx: Ctx) -> dict:
    with ctx.abrir() as repo:
        c = Conocimiento(repo)
        return _ver(c, c.decidir(original_id, d.a, d.motivo), repo.nombres())
