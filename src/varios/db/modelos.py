"""Modelo de datos del núcleo (plan S2) y del conocimiento (plan S7).

Reglas que el esquema hace cumplir, además del código:
- Toda fila operativa lleva `cliente_id` (el tenant). La aplicación lo toma de la identidad, nunca de la petición,
  y PostgreSQL lo vuelve a comprobar con RLS (migración 0002).
- Los estados son los de processes/definitions (encargo.json y objetos.json); una prueba comprueba que coinciden.
- La auditoría no se puede modificar ni borrar (disparador en la migración 0002).
- El conocimiento con `cliente_id` nulo es común (normas, sectores); el resto solo lo ve su cliente.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from varios.procesos.reglas import DESTINO_DECISION, RIESGOS  # una sola lista con el motor (P1, D-056)
from varios.procesos.reintentos import NO_REINTENTABLES, REINTENTABLES

CONVENCION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

ESTADOS_SOLICITUD = (
    "RECIBIDO", "EN_CLASIFICACION", "PENDIENTE_INFO", "PLANIFICADO", "EN_EJECUCION", "EN_QA",
    "PENDIENTE_APROBACION", "ENTREGADO", "CERRADO", "BLOQUEADO", "ESCALADO", "RETRABAJO", "RECHAZADO",
    "CANCELADO", "REABIERTO",
)
TIPOS_ERROR = tuple(sorted(REINTENTABLES | NO_REINTENTABLES))  # P2
ESTADOS_TAREA = ("queued", "running", "needs_approval", "succeeded", "blocked", "failed", "cancelled")
ESTADOS_FICHA = ("raw", "draft", "validated", "approved", "deprecated", "disputed")
CLASIFICACIONES = ("publico", "interno", "confidencial", "datos_personales", "datos_salud")
ESTADOS_DOCUMENTO = ("cuarentena", "aceptado", "rechazado")
ESTADOS_ORIGINAL = ("cuarentena", "aceptado", "retirado", "rechazado")  # NX2
LARGO_ORIGINAL = 200_000
CANALES = ("correo", "telefono", "whatsapp", "formulario", "presencial")  # los de seguros/apertura.py (Caso)
LARGO_MENSAJE = 20_000  # caracteres; el mismo tope que la entrada de `modelo.extraer_hechos` (capacidades.json)
DECISIONES = ("pendiente", "aprobada", "rechazada", "caducada")  # caducada: sin decidir en plazo (N3c)
DECISIONES_CEO = tuple(DESTINO_DECISION)  # Q0: las cinco de docs/14
# RD 287/2021, art. 15 c): «reclamación judicial, administrativa, ante el defensor del asegurado de la entidad o de
# cualquier otra índole». «por_clasificar»: el mensaje habla de una y falta que una persona diga cuál.
RECLAMACIONES = ("ninguna", "por_clasificar", "judicial", "administrativa", "defensor", "otra")
DECISIONES_REVISION = ("aceptada", "corregida", "devuelta")
RESULTADOS_MODELO = ("ok", "error", "rechazado")
RESULTADOS_HERRAMIENTA = ("ok", "error", "bloqueado", "pendiente")


def _en(columna: str, valores: tuple[str, ...]) -> str:
    return f"{columna} IN ({', '.join(repr(v) for v in valores)})"


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCION)


def _id() -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


def _cliente(nullable: bool = False) -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, ForeignKey("cliente.id", ondelete="RESTRICT"), nullable=nullable, index=True)


def _creado() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


# Mismo cliente en las referencias (repaso del 29/11, 05:30; D-038, propuesta). Las claves foráneas sueltas se
# comprueban sin RLS (`PG-RLS-DOC`: «Referential integrity checks […] always bypass row security»), así que la base
# aceptaba una tarea de un cliente colgada del encargo de otro: solo lo impedía el código. Cada tabla con hijos tiene
# además (cliente_id, id) único, y cada referencia lleva una segunda clave (cliente_id, columna) contra ese par. La
# clave suelta se queda para el ON DELETE (CASCADE o SET NULL); la doble, sin acción, se comprueba al final de la
# sentencia, y con la columna a NULL no se mira (MATCH SIMPLE).
def _mismo_cliente_unico(tabla: str) -> UniqueConstraint:
    return UniqueConstraint("cliente_id", "id", name=f"uq_{tabla}_cliente_id_id")


def _mismo_cliente(tabla: str, columna: str, destino: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(["cliente_id", columna], [f"{destino}.cliente_id", f"{destino}.id"],
                                name=f"fk_{tabla}_{columna}_mismo_cliente")


class Cliente(Base):
    """El tenant. Varios es un cliente más para su propio trabajo interno."""

    __tablename__ = "cliente"
    id: Mapped[uuid.UUID] = _id()
    nombre: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    creado_en: Mapped[datetime] = _creado()


class Usuario(Base):
    __tablename__ = "usuario"
    __table_args__ = (UniqueConstraint("cliente_id", "email", name="uq_usuario_cliente_email"),
                      _mismo_cliente_unico("usuario"))
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    email: Mapped[str] = mapped_column(String(320))
    nombre: Mapped[str] = mapped_column(String(200))
    roles: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    es_persona: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    activo: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    creado_en: Mapped[datetime] = _creado()


class Solicitud(Base):
    """El encargo (Guía v1.4 §4): lo que alguien pide, con su estado y su riesgo."""

    __tablename__ = "solicitud"
    __table_args__ = (
        CheckConstraint(_en("estado", ESTADOS_SOLICITUD), name="estado"),
        CheckConstraint(_en("riesgo", RIESGOS), name="riesgo"),
        _mismo_cliente_unico("solicitud"),
        _mismo_cliente("solicitud", "autor_id", "usuario"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    autor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("usuario.id"))
    titulo: Mapped[str] = mapped_column(String(300))
    descripcion: Mapped[str] = mapped_column(Text, default="", server_default="")
    estado: Mapped[str] = mapped_column(String(30), default="RECIBIDO", server_default="RECIBIDO")
    riesgo: Mapped[str] = mapped_column(String(10), default="bajo", server_default="bajo")
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    version_definicion: Mapped[str | None] = mapped_column(String(20))
    # Apartado por un socio hasta esta hora (N3c). No decide nada; se pierde al cambiar de estado.
    pospuesto_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creado_en: Mapped[datetime] = _creado()
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class DecisionCeo(Base):
    """La decisión del CEO sobre un encargo (Q0, cierra el Control A): ficha con la certeza de cada campo, decisión y
    motivo. Una por clasificación: si el encargo vuelve a clasificarse, otra fila. La aplicación solo da de alta y lee
    (migración 0011): lo decidido no se corrige, se vuelve a decidir."""

    __tablename__ = "decision_ceo"
    __table_args__ = (
        CheckConstraint(_en("decision", DECISIONES_CEO), name="decision"),
        CheckConstraint(_en("riesgo", RIESGOS), name="riesgo"),
        CheckConstraint("length(btrim(motivo)) > 0", name="motivo"),
        CheckConstraint("length(huella_entrada) = 64", name="huella"),
        CheckConstraint("numero > 0", name="numero"),
        UniqueConstraint("cliente_id", "solicitud_id", "numero", name="uq_decision_ceo_cliente_solicitud_numero"),
        _mismo_cliente("decision_ceo", "solicitud_id", "solicitud"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="RESTRICT"), index=True)
    numero: Mapped[int] = mapped_column(Integer)
    version: Mapped[int] = mapped_column(Integer)  # la del encargo cuando se decidió
    huella_entrada: Mapped[str] = mapped_column(String(64))  # SHA-256 de lo que se clasificó (texto y adjunto)
    ficha: Mapped[dict] = mapped_column(JSON)
    decision: Mapped[str] = mapped_column(String(10))
    riesgo: Mapped[str] = mapped_column(String(10))
    motivo: Mapped[str] = mapped_column(Text)
    reglas: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    modelo: Mapped[str] = mapped_column(String(160))  # quién sacó las señales; «simulado/…» no es una IA de verdad
    decidida_por: Mapped[str] = mapped_column(String(200))
    creado_en: Mapped[datetime] = _creado()


class Plan(Base):
    __tablename__ = "plan"
    __table_args__ = (
        _mismo_cliente_unico("plan"),
        _mismo_cliente("plan", "solicitud_id", "solicitud"),
        _mismo_cliente("plan", "aprobado_por", "usuario"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    contenido: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    creado_por: Mapped[str] = mapped_column(String(200))
    aprobado_por: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = _creado()


class Tarea(Base):
    __tablename__ = "tarea"
    __table_args__ = (
        CheckConstraint(_en("estado", ESTADOS_TAREA), name="estado"),
        CheckConstraint("intentos >= 0 AND intentos <= max_intentos", name="intentos"),
        CheckConstraint("ultimo_error_tipo IS NULL OR " + _en("ultimo_error_tipo", TIPOS_ERROR),
                        name="ultimo_error_tipo"),
        CheckConstraint("length(ultimo_error) <= 500", name="ultimo_error_largo"),
        CheckConstraint("(ejecucion_id IS NULL) = (tomada_hasta IS NULL)", name="ejecucion"),
        CheckConstraint("ejecucion_id IS NULL OR estado = 'running'", name="ejecucion_en_marcha"),
        CheckConstraint("NOT omitida OR estado = 'cancelled'", name="omitida"),
        UniqueConstraint("cliente_id", "clave_idempotencia", name="uq_tarea_cliente_clave"),
        _mismo_cliente_unico("tarea"),
        _mismo_cliente("tarea", "solicitud_id", "solicitud"),
        _mismo_cliente("tarea", "plan_id", "plan"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="CASCADE"), index=True)
    plan_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("plan.id", ondelete="SET NULL"))
    titulo: Mapped[str] = mapped_column(String(300))
    responsable: Mapped[str] = mapped_column(String(200))
    estado: Mapped[str] = mapped_column(String(20), default="queued", server_default="queued")
    intentos: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    max_intentos: Mapped[int] = mapped_column(Integer, default=3, server_default="3")
    clave_idempotencia: Mapped[str | None] = mapped_column(String(200))
    depende_de: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    # P2: el último fallo y cuándo toca el siguiente intento (clasificación de procesos/reintentos.py)
    ultimo_error_tipo: Mapped[str | None] = mapped_column(String(20))
    ultimo_error: Mapped[str | None] = mapped_column(Text)
    proxima_ejecucion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Q2: el intento en curso de un ejecutor y hasta cuándo es suyo. Si pasa la hora sin acabar, otro lo cuenta como
    # fallo (una vez) y sigue. Solo mientras la tarea está en marcha.
    ejecucion_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    tomada_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Q4: paso que no hace falta según lo que decidió una persona. Los que dependen de él siguen; uno cancelado sin
    # esto para el plan.
    omitida: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    creado_en: Mapped[datetime] = _creado()
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Documento(Base):
    """Documento recibido. Entra en cuarentena y se identifica por su huella (plan S7).

    Q1: el mensaje de un siniestro guarda aquí su texto (`contenido`), y solo aquí: ni en el encargo ni en la auditoría.
    Así se puede borrar en un sitio (daños personales, D-024) y queda la huella. Es siempre contenido no confiable
    (Guía v1.4 §5.1), aunque salga de la cuarentena: la base no deja marcarlo de otra forma."""

    __tablename__ = "documento"
    __table_args__ = (
        CheckConstraint(_en("clasificacion", CLASIFICACIONES), name="clasificacion"),
        CheckConstraint(_en("estado", ESTADOS_DOCUMENTO), name="estado"),
        CheckConstraint("length(huella_sha256) = 64", name="huella"),
        CheckConstraint("no_confiable", name="no_confiable"),
        CheckConstraint("canal IS NULL OR " + _en("canal", CANALES), name="canal"),
        CheckConstraint(f"length(contenido) <= {LARGO_MENSAJE}", name="contenido_largo"),
        CheckConstraint("contenido_borrado_en IS NULL OR contenido IS NULL", name="contenido_borrado"),
        CheckConstraint("huella_normal IS NULL OR length(huella_normal) = 64", name="huella_normal"),
        UniqueConstraint("cliente_id", "huella_sha256", name="uq_documento_cliente_huella"),
        Index("ix_documento_cliente_huella_normal", "cliente_id", "huella_normal"),
        _mismo_cliente_unico("documento"),
        _mismo_cliente("documento", "solicitud_id", "solicitud"),
        _mismo_cliente("documento", "subido_por", "usuario"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="SET NULL"))
    nombre: Mapped[str] = mapped_column(String(300))
    tipo_mime: Mapped[str] = mapped_column(String(100))
    tamano_bytes: Mapped[int] = mapped_column(BigInteger)
    huella_sha256: Mapped[str] = mapped_column(String(64))
    # Q9: la del texto sin espacios, mayúsculas ni signos invisibles. Vacía en lo recibido antes de la migración 0018.
    huella_normal: Mapped[str | None] = mapped_column(String(64))
    ruta: Mapped[str] = mapped_column(String(500))
    clasificacion: Mapped[str] = mapped_column(String(20), default="interno", server_default="interno")
    estado: Mapped[str] = mapped_column(String(20), default="cuarentena", server_default="cuarentena")
    subido_por: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("usuario.id"))
    canal: Mapped[str | None] = mapped_column(String(20))
    recibido_el: Mapped[date | None] = mapped_column(Date)
    contenido: Mapped[str | None] = mapped_column(Text)
    contenido_borrado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    no_confiable: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    avisos: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")  # lo que vieron los detectores fijos
    creado_en: Mapped[datetime] = _creado()


class Extraccion(Base):
    """Los hechos que el modelo sacó de un mensaje, ya validados (Q3). Tal como salieron: la aplicación da de alta y
    lee, nunca los cambia; lo que corrija el tramitador se guarda aparte, junto a esto (Q4). `desconocidos` son los
    campos que no constan: se dicen, no se rellenan."""

    __tablename__ = "extraccion"
    __table_args__ = (
        CheckConstraint("numero > 0", name="numero"),
        UniqueConstraint("cliente_id", "solicitud_id", "numero", name="uq_extraccion_cliente_solicitud_numero"),
        _mismo_cliente_unico("extraccion"),
        _mismo_cliente("extraccion", "solicitud_id", "solicitud"),
        _mismo_cliente("extraccion", "documento_id", "documento"),
        _mismo_cliente("extraccion", "tarea_id", "tarea"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="RESTRICT"), index=True)
    documento_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("documento.id", ondelete="CASCADE"))
    tarea_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("tarea.id", ondelete="SET NULL"))
    numero: Mapped[int] = mapped_column(Integer)
    valores: Mapped[dict] = mapped_column(JSON)
    desconocidos: Mapped[list] = mapped_column(JSON)
    notas: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")  # lo que quitó el código y por qué
    modelo: Mapped[str] = mapped_column(String(160))
    creado_en: Mapped[datetime] = _creado()


class Propuesta(Base):
    """Lo que dicen las reglas fijas sobre unos hechos extraídos (Q4): excepciones, acción y lo que tiene que confirmar
    una persona porque el mensaje no lo dice. Una por extracción; la aplicación da de alta y lee."""

    __tablename__ = "propuesta"
    __table_args__ = (
        UniqueConstraint("cliente_id", "extraccion_id", name="uq_propuesta_cliente_extraccion"),
        _mismo_cliente("propuesta", "solicitud_id", "solicitud"),
        _mismo_cliente("propuesta", "extraccion_id", "extraccion"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="RESTRICT"), index=True)
    extraccion_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("extraccion.id", ondelete="CASCADE"))
    resultado: Mapped[dict] = mapped_column(JSON)
    por_confirmar: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    creado_en: Mapped[datetime] = _creado()


class Revision(Base):
    """Lo que decidió el tramitador sobre los hechos y la propuesta (Q4). `correcciones` guarda, por campo, lo que dijo
    el modelo y lo que puso la persona; `valores`, los hechos que valen. La aplicación da de alta y lee."""

    __tablename__ = "revision"
    __table_args__ = (
        CheckConstraint(_en("decision", DECISIONES_REVISION), name="decision"),
        CheckConstraint("length(btrim(motivo)) > 0", name="motivo"),
        _mismo_cliente_unico("revision"),
        _mismo_cliente("revision", "solicitud_id", "solicitud"),
        _mismo_cliente("revision", "extraccion_id", "extraccion"),
        _mismo_cliente("revision", "revisado_por", "usuario"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="RESTRICT"), index=True)
    extraccion_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("extraccion.id", ondelete="CASCADE"))
    version: Mapped[int] = mapped_column(Integer)  # la del encargo
    decision: Mapped[str] = mapped_column(String(10))
    valores: Mapped[dict] = mapped_column(JSON)
    correcciones: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    resultado: Mapped[dict] = mapped_column(JSON)
    motivo: Mapped[str] = mapped_column(Text)
    revisado_por: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = _creado()


class Carta(Base):
    """Una carta de un siniestro que una persona aprobó o rechazó, con el texto exacto (Q11). Una por revisión. No se
    envía: aprobarla quiere decir que se puede copiar y mandar a mano. La aplicación da de alta y lee."""

    __tablename__ = "carta"
    __table_args__ = (
        CheckConstraint("decision IN ('aprobada', 'rechazada')", name="decision"),
        CheckConstraint("length(btrim(motivo)) > 0", name="motivo"),
        CheckConstraint("length(huella) = 64", name="huella"),
        UniqueConstraint("cliente_id", "revision_id", name="uq_carta_cliente_revision"),
        _mismo_cliente("carta", "solicitud_id", "solicitud"),
        _mismo_cliente("carta", "revision_id", "revision"),
        _mismo_cliente("carta", "decidida_por", "usuario"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="RESTRICT"), index=True)
    revision_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("revision.id", ondelete="RESTRICT"))
    texto: Mapped[dict] = mapped_column(JSON)
    huella: Mapped[str] = mapped_column(String(64))
    decision: Mapped[str] = mapped_column(String(10))
    motivo: Mapped[str] = mapped_column(Text)
    decidida_por: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("usuario.id", ondelete="RESTRICT"))
    creado_en: Mapped[datetime] = _creado()


class Aprobacion(Base):
    """Aprobación humana (P10). Nadie se aprueba a sí mismo."""

    __tablename__ = "aprobacion"
    __table_args__ = (
        CheckConstraint(_en("decision", DECISIONES), name="decision"),
        # Caducada: no la ha decidido nadie, así que no tiene aprobador (P10: nunca aprobación tácita).
        CheckConstraint(
            "decision = 'pendiente' "
            "OR (decision = 'caducada' AND aprobador_id IS NULL AND decidida_en IS NOT NULL) "
            "OR (decision IN ('aprobada', 'rechazada') AND aprobador_id IS NOT NULL AND decidida_en IS NOT NULL)",
            name="decidida",
        ),
        Index("ix_aprobacion_pendiente_caduca", "cliente_id", "caduca_en",
              postgresql_where=text("decision = 'pendiente'")),
        CheckConstraint("aprobador_id IS NULL OR solicitada_por <> aprobador_id::text", name="no_autoaprobacion"),
        # P4: la de una capacidad va ligada a su tarea y a la huella de los parámetros exactos (Guía v1.4 §5).
        CheckConstraint("(tarea_id IS NULL AND capacidad IS NULL AND huella_parametros IS NULL AND usada_en IS NULL) "
                        "OR (tarea_id IS NOT NULL AND capacidad IS NOT NULL AND length(huella_parametros) = 64)",
                        name="de_capacidad"),
        CheckConstraint("usada_en IS NULL OR decision = 'aprobada'", name="usada_si_aprobada"),
        # Una tarea espera, como mucho, una aprobación a la vez.
        Index("uq_aprobacion_tarea_pendiente", "cliente_id", "tarea_id", unique=True,
              postgresql_where=text("decision = 'pendiente' AND tarea_id IS NOT NULL")),
        _mismo_cliente_unico("aprobacion"),
        _mismo_cliente("aprobacion", "solicitud_id", "solicitud"),
        _mismo_cliente("aprobacion", "aprobador_id", "usuario"),
        _mismo_cliente("aprobacion", "tarea_id", "tarea"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="CASCADE"), index=True)
    objeto: Mapped[str] = mapped_column(String(200))
    version: Mapped[int] = mapped_column(Integer)
    solicitada_por: Mapped[str] = mapped_column(String(200))
    aprobador_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("usuario.id"))
    decision: Mapped[str] = mapped_column(String(12), default="pendiente", server_default="pendiente")
    motivo: Mapped[str] = mapped_column(Text, default="", server_default="")
    creado_en: Mapped[datetime] = _creado()
    decidida_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    caduca_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # P4: solo en las aprobaciones de una capacidad. `usada_en`: cuándo se ejecutó con ella (una sola vez).
    tarea_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("tarea.id", ondelete="CASCADE"))
    capacidad: Mapped[str | None] = mapped_column(String(100))
    huella_parametros: Mapped[str | None] = mapped_column(String(64))
    usada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PermisoCapacidad(Base):
    """Capacidad que el cliente tiene permitida (P3). Lo que no está, la puerta lo deniega. La aplicación solo lee."""

    __tablename__ = "permiso_capacidad"
    __table_args__ = (UniqueConstraint("cliente_id", "capacidad", name="uq_permiso_capacidad_cliente_capacidad"),)
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    capacidad: Mapped[str] = mapped_column(String(100))
    activo: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    creado_en: Mapped[datetime] = _creado()


class Poliza(Base):
    """Póliza de la cartera del cliente (A5), copia de su sistema para el proceso de referencia. Inventadas hasta L2."""

    __tablename__ = "poliza"
    __table_args__ = (
        CheckConstraint("vencimiento >= efecto", name="vigencia"),
        UniqueConstraint("cliente_id", "numero", name="uq_poliza_cliente_numero"),
        _mismo_cliente_unico("poliza"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    numero: Mapped[str] = mapped_column(String(60))
    ramo: Mapped[str] = mapped_column(String(40))
    aseguradora: Mapped[str] = mapped_column(String(200), default="", server_default="")
    efecto: Mapped[date] = mapped_column(Date)
    vencimiento: Mapped[date] = mapped_column(Date)
    # Q4: lo que miran las reglas de apertura (EX-01 y EX-02) y la tabla no tenía.
    recibo_pagado: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    plazo_comunicacion_dias: Mapped[int | None] = mapped_column(Integer)
    creado_en: Mapped[datetime] = _creado()


class LibroSiniestro(Base):
    """Libro-registro de siniestros tramitados (RD 287/2021, art. 15 c; Q5): numeración correlativa por serie, póliza,
    fechas de ocurrencia, declaración y liquidación, y si hay reclamación. Se anota cuando el tramitador da por buenos
    los hechos. La aplicación no borra: después solo puede poner el número de parte, la liquidación y la reclamación, y
    el encargo no se puede borrar mientras esté en el libro."""

    __tablename__ = "libro_siniestro"
    __table_args__ = (
        CheckConstraint("numero > 0", name="numero"),
        CheckConstraint(_en("reclamacion", RECLAMACIONES), name="reclamacion"),
        CheckConstraint("fecha_liquidacion IS NULL OR fecha_liquidacion >= fecha_declaracion", name="liquidacion"),
        UniqueConstraint("cliente_id", "serie", "numero", name="uq_libro_siniestro_cliente_serie_numero"),
        UniqueConstraint("cliente_id", "solicitud_id", name="uq_libro_siniestro_cliente_solicitud"),
        _mismo_cliente("libro_siniestro", "solicitud_id", "solicitud"),
        _mismo_cliente("libro_siniestro", "revision_id", "revision"),
        _mismo_cliente("libro_siniestro", "poliza_id", "poliza"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="RESTRICT"))
    revision_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("revision.id", ondelete="RESTRICT"))
    serie: Mapped[str] = mapped_column(String(20))
    numero: Mapped[int] = mapped_column(Integer)
    poliza_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("poliza.id", ondelete="RESTRICT"))
    poliza_numero: Mapped[str] = mapped_column(String(60))  # como estaba al anotarlo
    fecha_ocurrencia: Mapped[date | None] = mapped_column(Date)
    fecha_conocimiento: Mapped[date | None] = mapped_column(Date)  # del asegurado (LCS, art. 16)
    fecha_declaracion: Mapped[date] = mapped_column(Date)  # cuándo llegó el mensaje
    fecha_liquidacion: Mapped[date | None] = mapped_column(Date)
    reclamacion: Mapped[str] = mapped_column(String(20), default="ninguna", server_default="ninguna")
    numero_parte: Mapped[str | None] = mapped_column(String(100))
    anotado_por: Mapped[str] = mapped_column(String(200))
    creado_en: Mapped[datetime] = _creado()


class EventoAuditoria(Base):
    """Registro inmutable de todo cambio de estado y acción (integrations/contracts/evento-auditoria.schema.json)."""

    __tablename__ = "evento_auditoria"
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    cliente_id: Mapped[uuid.UUID] = _cliente()
    momento: Mapped[datetime] = _creado()
    actor: Mapped[str] = mapped_column(String(200))
    accion: Mapped[str] = mapped_column(String(100))
    objeto: Mapped[str] = mapped_column(String(200))
    antes: Mapped[str | None] = mapped_column(String(50))
    despues: Mapped[str | None] = mapped_column(String(50))
    motivo: Mapped[str] = mapped_column(Text, default="", server_default="")
    version_definicion: Mapped[str | None] = mapped_column(String(20))
    clave_idempotencia: Mapped[str | None] = mapped_column(String(200))
    datos: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")


class EjecucionModelo(Base):
    """Cada llamada a un modelo de IA: quién, qué modelo, cuánto costó y cómo acabó (P16, P29)."""

    __tablename__ = "ejecucion_modelo"
    __table_args__ = (
        CheckConstraint(_en("resultado", RESULTADOS_MODELO), name="resultado"),
        _mismo_cliente("ejecucion_modelo", "solicitud_id", "solicitud"),
        _mismo_cliente("ejecucion_modelo", "tarea_id", "tarea"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    solicitud_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("solicitud.id", ondelete="SET NULL"))
    tarea_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("tarea.id", ondelete="SET NULL"))
    proveedor: Mapped[str] = mapped_column(String(50))
    modelo: Mapped[str] = mapped_column(String(100))
    version_instrucciones: Mapped[str] = mapped_column(String(50))
    tokens_entrada: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens_salida: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # Q3: vacío si no hay precio configurado. Antes quedaba 0 €, que es una cifra falsa.
    coste_eur: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    latencia_ms: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    resultado: Mapped[str] = mapped_column(String(12))
    error: Mapped[str | None] = mapped_column(Text)
    creado_en: Mapped[datetime] = _creado()


class GastoIa(Base):
    """Lo reservado y lo gastado en IA por cada encargo (NX1, `varios.db.gasto`). Solo crece."""

    __tablename__ = "gasto_ia"
    __table_args__ = (
        CheckConstraint("concepto IN ('reserva', 'ajuste')", name="concepto"),
        CheckConstraint("(concepto = 'ajuste') = (reserva_id IS NOT NULL)", name="ajuste"),
        CheckConstraint("concepto = 'ajuste' OR eur >= 0", name="reserva"),
        _mismo_cliente("gasto_ia", "reserva_id", "gasto_ia"),
        UniqueConstraint("cliente_id", "id", name="uq_gasto_ia_cliente_id_id"),
        UniqueConstraint("cliente_id", "reserva_id", name="uq_gasto_ia_un_ajuste"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    # Sin clave ajena a propósito: el paso tiene su encargo bloqueado mientras se apunta (migración 0020).
    solicitud_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    concepto: Mapped[str] = mapped_column(String(10))
    reserva_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    proposito: Mapped[str] = mapped_column(String(200), default="", server_default="")
    eur: Mapped[Decimal] = mapped_column(Numeric(12, 6))
    creado_en: Mapped[datetime] = _creado()


class UsoHerramienta(Base):
    """Cada intento de usar una herramienta, autorizado o no (P21)."""

    __tablename__ = "uso_herramienta"
    __table_args__ = (
        CheckConstraint(_en("resultado", RESULTADOS_HERRAMIENTA), name="resultado"),
        _mismo_cliente("uso_herramienta", "tarea_id", "tarea"),
        _mismo_cliente("uso_herramienta", "aprobacion_id", "aprobacion"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    tarea_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("tarea.id", ondelete="SET NULL"))
    herramienta: Mapped[str] = mapped_column(String(100))
    parametros: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    autorizado: Mapped[bool] = mapped_column(Boolean)
    requiere_aprobacion: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    aprobacion_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("aprobacion.id", ondelete="SET NULL"))
    resultado: Mapped[str] = mapped_column(String(12))
    # P4: lo que devolvió (para repetir sin volver a ejecutar) y la huella de los parámetros sin redactar.
    salida: Mapped[dict | None] = mapped_column(JSON)
    huella_parametros: Mapped[str | None] = mapped_column(String(64))
    creado_en: Mapped[datetime] = _creado()


class Parada(Base):
    """Botón de parada (P4, S6b): mientras está puesta, la puerta bloquea todo lo del cliente (o solo una capacidad) y
    no se crean tareas nuevas. Solo la pone y la quita una persona con rol de aprobación. No se borra: queda el
    historial; la aplicación solo puede escribir las columnas de quitarla (migración 0010)."""

    __tablename__ = "parada"
    __table_args__ = (
        CheckConstraint("length(btrim(motivo)) > 0", name="motivo"),
        CheckConstraint("(quitada_en IS NULL AND quitada_por IS NULL) "
                        "OR (quitada_en IS NOT NULL AND quitada_por IS NOT NULL AND length(btrim(motivo_quitar)) > 0)",
                        name="quitada"),
        # Una sola parada puesta por cliente y capacidad (la de todo el cliente tiene la capacidad a NULL).
        Index("uq_parada_puesta", "cliente_id", "capacidad", unique=True, postgresql_nulls_not_distinct=True,
              postgresql_where=text("quitada_en IS NULL")),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    capacidad: Mapped[str | None] = mapped_column(String(100))  # NULL: todo el cliente
    motivo: Mapped[str] = mapped_column(Text)
    puesta_por: Mapped[str] = mapped_column(String(200))
    puesta_en: Mapped[datetime] = _creado()
    quitada_por: Mapped[str | None] = mapped_column(String(200))
    quitada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    motivo_quitar: Mapped[str | None] = mapped_column(Text)


# ----------------------------- Conocimiento (cerebro) -----------------------------


class Original(Base):
    """Un documento del cliente, tal como llegó (NX2, `varios.db.conocimiento`). El texto no se cambia: la base solo
    deja borrarlo entero, al rechazarlo. `lectores` son los papeles que pueden leerlo; vacío, todos los del cliente."""

    __tablename__ = "original"
    __table_args__ = (
        CheckConstraint(_en("estado", ESTADOS_ORIGINAL), name="estado"),
        CheckConstraint("length(huella_sha256) = 64", name="huella"),
        CheckConstraint(f"length(contenido) <= {LARGO_ORIGINAL}", name="largo"),
        CheckConstraint("(estado = 'rechazado') = (contenido IS NULL)", name="borrado"),
        CheckConstraint("estado = 'cuarentena' OR (decidido_por IS NOT NULL AND length(btrim(motivo)) > 0)",
                        name="decidido"),
        Index("uq_original_huella", "cliente_id", "huella_sha256", unique=True,
              postgresql_where=text("estado <> 'rechazado'")),
        _mismo_cliente_unico("original"),
        _mismo_cliente("original", "subido_por", "usuario"),
        _mismo_cliente("original", "decidido_por", "usuario"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID] = _cliente()
    nombre: Mapped[str] = mapped_column(String(200))
    titulo: Mapped[str] = mapped_column(String(200))
    tamano_bytes: Mapped[int] = mapped_column(BigInteger)
    huella_sha256: Mapped[str] = mapped_column(String(64))
    contenido: Mapped[str | None] = mapped_column(Text)
    lectores: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    avisos: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    estado: Mapped[str] = mapped_column(String(12), default="cuarentena", server_default="cuarentena")
    subido_por: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = _creado()
    decidido_por: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("usuario.id"))
    decidido_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    motivo: Mapped[str | None] = mapped_column(Text)


class Fuente(Base):
    """Fuente citable. Las comunes (cliente_id nulo) vienen de tools/org_data/fuentes.py."""

    __tablename__ = "fuente"
    __table_args__ = (
        UniqueConstraint("cliente_id", "codigo", name="uq_fuente_cliente_codigo", postgresql_nulls_not_distinct=True),
        CheckConstraint("original_id IS NULL OR cliente_id IS NOT NULL", name="original_con_cliente"),
        _mismo_cliente("fuente", "original_id", "original"),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID | None] = _cliente(nullable=True)
    codigo: Mapped[str] = mapped_column(String(80))
    titulo: Mapped[str] = mapped_column(String(500))
    organismo: Mapped[str] = mapped_column(String(200), default="", server_default="")
    url: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    tipo: Mapped[str] = mapped_column(String(60), default="", server_default="")
    autoridad: Mapped[str] = mapped_column(String(20), default="", server_default="")
    vigencia: Mapped[str] = mapped_column(String(60), default="", server_default="")
    original_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("original.id"))  # NX2: de qué documento sale
    estado: Mapped[str] = mapped_column(String(20), default="draft", server_default="draft")
    creado_en: Mapped[datetime] = _creado()


class FichaConocimiento(Base):
    """Unidad de conocimiento con estado y fuentes. La búsqueda solo devuelve fichas con al menos una fuente."""

    __tablename__ = "ficha_conocimiento"
    __table_args__ = (
        CheckConstraint(_en("estado", ESTADOS_FICHA), name="estado"),
        UniqueConstraint(
            "cliente_id", "codigo", name="uq_ficha_conocimiento_cliente_codigo", postgresql_nulls_not_distinct=True
        ),
    )
    id: Mapped[uuid.UUID] = _id()
    cliente_id: Mapped[uuid.UUID | None] = _cliente(nullable=True)
    codigo: Mapped[str] = mapped_column(String(160))
    titulo: Mapped[str] = mapped_column(String(300))
    cuerpo: Mapped[str] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(String(12), default="draft", server_default="draft")
    etiquetas: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    origen: Mapped[str] = mapped_column(String(300), default="", server_default="")
    creado_en: Mapped[datetime] = _creado()
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class FichaFuente(Base):
    __tablename__ = "ficha_fuente"
    ficha_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("ficha_conocimiento.id", ondelete="CASCADE"), primary_key=True
    )
    fuente_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("fuente.id", ondelete="RESTRICT"), primary_key=True)
    cliente_id: Mapped[uuid.UUID | None] = _cliente(nullable=True)
    cita: Mapped[str] = mapped_column(String(300), default="", server_default="")


TABLAS_DE_CLIENTE = (
    "usuario", "solicitud", "plan", "tarea", "documento", "aprobacion", "evento_auditoria",
    "ejecucion_modelo", "uso_herramienta", "permiso_capacidad", "parada", "decision_ceo",
    "extraccion", "propuesta", "revision", "libro_siniestro",
)
TABLAS_DE_CONOCIMIENTO = ("fuente", "ficha_conocimiento", "ficha_fuente")
