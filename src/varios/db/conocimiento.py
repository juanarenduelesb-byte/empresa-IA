"""El conocimiento de cada cliente (NX2, semana S7): del documento original a la búsqueda con cita.

1. **Subir.** Una persona del cliente trae un texto. Se guarda tal cual con su huella y quién puede leerlo, y se queda
   en cuarentena: nadie lo encuentra. Unos detectores fijos lo miran y dejan avisos; no deciden.
2. **Decidir.** Lo acepta una persona con rol de aprobación. Si lleva avisos, no puede ser quien lo subió.
3. **Buscar.** Al aceptarlo se parte en apartados. Cada trozo es literal y su cita dice el apartado y las líneas, para
   abrir el original y comprobarlo.

Aceptado no quiere decir fiable para una IA: su texto sigue siendo un dato, nunca una instrucción (Guía v1.4 §5.1).
Solo texto (.txt y .md). PDF, Word, duplicados parecidos y enlaces rotos quedan fuera.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, select, text, update

from varios.ceo.decision import instrucciones_escondidas
from varios.procesos import reglas
from varios.procesos.reglas import AprobacionInvalida, MensajeNoValido, TransicionInvalida

from .modelos import LARGO_ORIGINAL, FichaConocimiento, FichaFuente, Fuente, Original
from .repositorio import AVISO_ESCONDIDAS, NoEncontrado, Repositorio

AVISO_PERSONALES = "posibles_datos_personales"
LECTORES = ("operador", reglas.ROL_APROBADOR)
EXTENSIONES = (".txt", ".md")
LARGO_TROZO = 1500
CAMBIOS = {"cuarentena": ("aceptado", "rechazado"), "aceptado": ("retirado",), "retirado": ("aceptado", "rechazado"),
           "rechazado": ()}
_PERSONALES = re.compile(r"\b\d{8}-?[A-Za-z]\b|\b[XYZxyz]-?\d{7}-?[A-Za-z]\b|\bES\d{2}(?:[ -]?\d{4}){5}\b"
                         r"|[\w.+-]+@[\w-]+\.\w{2,}|(?<!\d)(?:\+34 ?)?[679]\d{2}(?:[ .-]?\d{2,3}){2,3}(?!\d)")
_TITULO_MD = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_TITULO_TXT = re.compile(r"^(?:(?:art[íi]culo|cap[íi]tulo|secci[óo]n|anexo)\s+\w+.*|\d+(?:\.\d+)*[.)]?\s+\S.*)$", re.I)


def apartados(texto: str, md: bool) -> list[tuple[str, int, int]]:
    """Parte un texto en trozos: (apartado, primera línea, última línea), contando desde 1. No se pierde nada: toda
    línea con texto está en un trozo, y en uno solo."""
    lineas = texto.split("\n")
    cortes: list[tuple[int, str]] = [(0, "")]
    camino: list[tuple[int, str]] = []
    codigo = False
    for i, linea in enumerate(lineas):
        limpia = linea.strip()
        if md and limpia.startswith("```"):
            codigo = not codigo
        nivel, titulo = 0, ""
        if md and not codigo and (m := _TITULO_MD.match(limpia)):
            nivel, titulo = len(m[1]), m[2]
        elif not md and len(limpia) <= 90 and not limpia.endswith((".", ";", ",")) and _TITULO_TXT.match(limpia) and (
                i == 0 or not lineas[i - 1].strip()):
            nivel, titulo = 1, limpia
        if nivel:
            camino = [x for x in camino if x[0] < nivel] + [(nivel, titulo)]
            cortes.append((i, " › ".join(t for _, t in camino)))
    salida = []
    for n, (desde, titulo) in enumerate(cortes):
        hasta = cortes[n + 1][0] if n + 1 < len(cortes) else len(lineas)
        a, largo = desde, 0
        for i in range(desde, hasta):
            if largo and largo + len(lineas[i]) > LARGO_TROZO:
                salida.append((titulo, a, i))
                a, largo = i, 0
            largo += len(lineas[i]) + 1
        salida.append((titulo, a, hasta))
    limpios = []
    for titulo, a, b in salida:
        while a < b and not lineas[a].strip():
            a += 1
        while b > a and not lineas[b - 1].strip():
            b -= 1
        if a < b:
            limpios.append((titulo, a + 1, b))
    return limpios


def cita(apartado: str, a: int, b: int) -> str:
    lineas = f"línea {a}" if a == b else f"líneas {a} a {b}"
    return f"{apartado[:250]} · {lineas}" if apartado else lineas[0].upper() + lineas[1:]


class Conocimiento:
    def __init__(self, repo: Repositorio):
        self.repo, self.sesion, self.quien = repo, repo.sesion, repo.quien

    # --- quién ve qué ---------------------------------------------------------------------------
    def puede_leer(self, o: Original) -> bool:
        """Quien aprueba y quien lo subió, siempre. Los demás, si está aceptado y es para ellos."""
        if reglas.es_aprobador(self.quien) or str(o.subido_por) == self.quien.usuario:
            return True
        return o.estado == "aceptado" and (not o.lectores or bool(set(o.lectores) & self.quien.roles))

    def puede_decidir(self, o: Original) -> bool:
        return reglas.es_aprobador(self.quien) and bool(CAMBIOS[o.estado]) and not (
            o.estado == "cuarentena" and o.avisos and str(o.subido_por) == self.quien.usuario)

    def originales(self) -> list[Original]:
        q = select(Original).where(Original.cliente_id == self.repo.cliente_id).order_by(Original.creado_en.desc())
        return [o for o in self.sesion.scalars(q) if self.puede_leer(o)]

    def original(self, original_id: uuid.UUID, bloquear: bool = False) -> Original:
        q = select(Original).where(Original.id == original_id, Original.cliente_id == self.repo.cliente_id)
        o = self.sesion.scalar(q.with_for_update().execution_options(populate_existing=True) if bloquear else q)
        if o is None or not self.puede_leer(o):  # lo mismo si no existe, es de otro cliente o no es para esta persona
            raise NoEncontrado(str(original_id))
        return o

    # --- entrar ---------------------------------------------------------------------------------
    def subir(self, nombre: str, texto: str, lectores: list[str]) -> Original:
        if not self.quien.persona or not self.quien.roles & set(LECTORES):
            raise AprobacionInvalida("Solo una persona de la empresa, con un papel asignado, añade documentos")
        nombre = re.sub(r"\s+", " ", nombre.replace("\\", "/").rsplit("/", 1)[-1]).strip()
        if not nombre.lower().endswith(EXTENSIONES) or len(nombre) > 200:
            raise MensajeNoValido("De momento solo se guardan archivos de texto: .txt o .md")
        if set(lectores) - set(LECTORES):
            raise MensajeNoValido("No se conoce a quien tiene que poder leerlo")
        if not texto.strip():
            raise MensajeNoValido("El documento está vacío")
        if len(texto) > LARGO_ORIGINAL:
            raise MensajeNoValido(f"El documento pasa de {LARGO_ORIGINAL} caracteres: pártelo en varios")
        if re.search(r"[\x00-\x08\x0e-\x1f\ufffd]", texto):
            raise MensajeNoValido("El archivo no es texto o está dañado")
        try:
            datos = texto.encode("utf-8")
        except UnicodeEncodeError:
            raise MensajeNoValido("El archivo no es texto o está dañado") from None
        huella = hashlib.sha256(datos).hexdigest()
        self.sesion.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"),
                            {"k": f"original:{self.repo.cliente_id}:{huella}"})
        if self.sesion.scalar(select(Original.id).where(
                Original.cliente_id == self.repo.cliente_id, Original.huella_sha256 == huella,
                Original.estado != "rechazado")):
            raise TransicionInvalida("Ese mismo texto ya está guardado. Si no lo ves, pregunta a quien aprueba")
        avisos = ([AVISO_ESCONDIDAS] if instrucciones_escondidas(texto) else []) + (
            [AVISO_PERSONALES] if _PERSONALES.search(texto) else [])
        md = nombre.lower().endswith(".md")
        titulo = next((m[2] for x in texto.split("\n") if md and (m := _TITULO_MD.match(x.strip()))),
                      re.sub(r"[-_ ]+", " ", nombre.rsplit(".", 1)[0]).strip())
        titulo = titulo[:1].upper() + titulo[1:] or nombre
        o = Original(id=uuid.uuid4(), cliente_id=self.repo.cliente_id, nombre=nombre, titulo=titulo[:200],
                     tamano_bytes=len(datos), huella_sha256=huella, contenido=texto, lectores=sorted(set(lectores)),
                     avisos=avisos, estado="cuarentena", subido_por=uuid.UUID(self.quien.usuario))
        self.sesion.add(o)
        self.sesion.flush()
        self.repo.registrar("original_subido", f"original:{o.id}", None, o.estado, "Documento en cuarentena",
                            huella=huella, bytes=len(datos), avisos=avisos, lectores=o.lectores)
        return o

    # --- decidir --------------------------------------------------------------------------------
    def decidir(self, original_id: uuid.UUID, a: str, motivo: str) -> Original:
        """Aceptar (se puede buscar), retirar (deja de salir y se conserva) o rechazar (se borra el texto y lo que salió
        de él; queda la huella)."""
        o = self.original(original_id, bloquear=True)
        reglas.comprobar_aprobador(self.quien, (str(o.subido_por),) if o.avisos and o.estado == "cuarentena" else (),
                                   "Lleva avisos: lo tiene que mirar alguien distinto de quien lo subió")
        reglas.exigir_motivo_decision(motivo)
        if a not in CAMBIOS[o.estado]:
            raise TransicionInvalida(f"Un documento {o.estado} no puede pasar a {a}")
        antes = o.estado
        fichas = select(FichaFuente.ficha_id).join(Fuente, Fuente.id == FichaFuente.fuente_id).where(
            Fuente.cliente_id == self.repo.cliente_id, Fuente.original_id == o.id)
        if a == "aceptado":
            if hashlib.sha256((o.contenido or "").encode("utf-8")).hexdigest() != o.huella_sha256:
                raise TransicionInvalida("El texto guardado no casa con su huella: no se puede usar")
            if antes == "cuarentena":
                self._trocear(o)
            else:
                self._marcar(fichas, "draft")
        elif a == "retirado":
            self._marcar(fichas, "deprecated")
        else:
            ids = list(self.sesion.scalars(fichas))
            self.sesion.execute(delete(FichaFuente).where(FichaFuente.ficha_id.in_(ids)))
            self.sesion.execute(delete(FichaConocimiento).where(FichaConocimiento.id.in_(ids)))
            self.sesion.execute(delete(Fuente).where(Fuente.cliente_id == self.repo.cliente_id,
                                                     Fuente.original_id == o.id))
            o.contenido = None
        o.estado, o.motivo, o.decidido_en = a, motivo.strip(), datetime.now(UTC)
        o.decidido_por = uuid.UUID(self.quien.usuario)
        self.sesion.flush()
        self.repo.registrar("original_decidido", f"original:{o.id}", antes, a, o.motivo, huella=o.huella_sha256)
        return o

    def _marcar(self, fichas, estado: str) -> None:
        self.sesion.execute(update(FichaConocimiento).where(FichaConocimiento.id.in_(fichas)).values(estado=estado)
                            .execution_options(synchronize_session=False))

    def _trocear(self, o: Original) -> None:
        fuente = Fuente(id=uuid.uuid4(), cliente_id=o.cliente_id, codigo=f"original:{o.id}", titulo=o.titulo,
                        tipo="documento", estado="draft", original_id=o.id)
        self.sesion.add(fuente)
        self.sesion.flush()
        lineas = o.contenido.split("\n")
        trozos = apartados(o.contenido, o.nombre.lower().endswith(".md"))
        for n, (apartado, a, b) in enumerate(trozos, 1):
            # El título del documento ya se dice: no se repite en cada apartado.
            apartado = "" if apartado == o.titulo else apartado.removeprefix(f"{o.titulo} › ")
            f = FichaConocimiento(id=uuid.uuid4(), cliente_id=o.cliente_id, codigo=f"original:{o.id}#{n}",
                                  titulo=(f"{o.titulo} · {apartado}" if apartado else o.titulo)[:300],
                                  cuerpo="\n".join(lineas[a - 1:b]), estado="draft", etiquetas=[], origen=o.nombre)
            self.sesion.add(f)
            self.sesion.flush()
            self.sesion.add(FichaFuente(ficha_id=f.id, fuente_id=fuente.id, cliente_id=o.cliente_id,
                                        cita=cita(apartado, a, b)))
        self.sesion.flush()
