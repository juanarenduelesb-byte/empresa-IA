"""Perfiles de sector (JSON en `perfiles/`) y alta de un centro nuevo a partir de uno.

El perfil solo trae datos: nombre de la sala, servicios y productos de ejemplo (con `precio_ejemplo: true`,
porque los precios los pone cada centro), campos de la ficha y módulos activos. Las reglas están en código.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .db import transaccion
from .errores import DatoNoValido, NoEncontrado
from .limpio import Entrada
from .seguridad import hash_pin

CARPETA_PERFILES = Path(__file__).parent / "perfiles"
# Perfiles en construcción (B1: `autonomo`): se cargan por su nombre (demo y pruebas), pero `sectores()` no los da, así
# que el primer arranque no los ofrece ni los admite. Activarlos es mover su archivo a `perfiles/`.
CARPETA_PREPARACION = CARPETA_PERFILES / "preparacion"
_HORA = r"^([01]\d|2[0-3]):[0-5]\d$"


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _solo_ejemplo(v: bool) -> bool:
    if not v:
        raise ValueError("Un perfil solo trae precios de ejemplo: precio_ejemplo tiene que ser true")
    return v


class Sala(_Estricto):
    singular: str
    plural: str
    por_defecto: int = Field(ge=1, le=20)
    # Veterinaria (VE3): salas que son quirófano. Se crean además de las de `por_defecto`; solo se reservan para
    # los servicios de quirófano y nunca dos veces a la vez.
    quirofanos: list[str] = []


class ServicioEjemplo(_Estricto):
    nombre: str
    duracion_min: int = Field(gt=0, le=600)
    precio_cent: int = Field(ge=0)
    precio_ejemplo: bool
    necesita_sala: bool = True
    online: bool = False  # por videollamada, con el enlace de quien atiende (PS2)
    exento_iva: bool = False  # propuesta del perfil; el centro la confirma con su asesor fiscal
    consentimiento: str | None = None  # consentimiento que pide (la cita avisa si el cliente no lo tiene firmado)
    gasta_bono_de: str | None = None  # gasta sesiones del bono de otro servicio del perfil (D4: online → «Revisión»)
    quirofano: bool = False  # se hace en el quirófano (veterinaria, VE3): ocupa una sala marcada como quirófano
    solo_caja: bool = False  # se vende en la caja (suelto o en bono) y no se da como cita (fit: «Clase suelta»)
    # Taller (T1): horas de mano de obra de ejemplo del trabajo, en horas con un decimal (0,5 = media hora). Las pone
    # cada taller; el precio del servicio es solo la mano de obra (horas × precio por hora): las piezas van aparte.
    horas_mano_obra: float | None = Field(default=None, gt=0, le=40)

    @field_validator("horas_mano_obra")
    @classmethod
    def _decimas(cls, v: float | None) -> float | None:
        if v is not None and abs(v * 10 - round(v * 10)) > 1e-9:
            raise ValueError("Las horas de mano de obra van con un decimal como mucho (0,5 o 1,2)")
        return v

    @property
    def mano_obra_decimas(self) -> int | None:
        return None if self.horas_mano_obra is None else round(self.horas_mano_obra * 10)

    _marcado = field_validator("precio_ejemplo")(classmethod(lambda cls, v: _solo_ejemplo(v)))


class ProductoEjemplo(_Estricto):
    nombre: str
    precio_cent: int = Field(ge=0)
    precio_ejemplo: bool
    stock_minimo: int = Field(ge=0, default=0)

    _marcado = field_validator("precio_ejemplo")(classmethod(lambda cls, v: _solo_ejemplo(v)))


class CampoFicha(_Estricto):
    clave: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    etiqueta: str
    tipo: Literal["texto", "fecha", "si_no", "opcion", "numero"]
    sensible: bool = False
    opciones: list[str] | None = None
    alerta_cita: bool = False  # si tiene valor, sale como aviso en cada cita del cliente (alergias, anticoagulantes)


class HallazgoTratamiento(_Estricto):
    servicio: str
    fase: int = Field(default=1, ge=1, le=20)
    con_cara: bool = False  # el tratamiento va en la cara del hallazgo (empaste); si no, en la pieza (corona)


class PautaEjemplo(_Estricto):
    """Vacuna o desparasitación de la cartilla (veterinaria) con un intervalo de ejemplo: lo pone cada clínica."""
    nombre: str
    tipo: Literal["vacuna", "desparasitacion_interna", "desparasitacion_externa"]
    especies: list[Literal["perro", "gato", "conejo", "huron", "ave", "roedor", "reptil", "otra"]] = []
    intervalo_dias: int = Field(ge=7, le=1825)
    intervalo_ejemplo: bool

    @field_validator("intervalo_ejemplo")
    @classmethod
    def _solo_ejemplo(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Un perfil solo trae intervalos de ejemplo: intervalo_ejemplo tiene que ser true")
        return v


class ClaseEjemplo(_Estricto):
    """Tipo de clase de un gimnasio o estudio (fit, FT1) con duración y plazas de ejemplo: las pone cada centro."""
    nombre: str = Field(min_length=1, max_length=60)
    duracion_min: int = Field(ge=15, le=240)
    plazas: int = Field(ge=1, le=200)
    ejemplo: bool

    @field_validator("ejemplo")
    @classmethod
    def _solo_ejemplo(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Un perfil solo trae clases de ejemplo: ejemplo tiene que ser true")
        return v


class PuntoInspeccion(_Estricto):
    """Punto de la inspección de la recepción del taller (T3, TA11): un ejemplo que cada taller cambia."""
    grupo: str = Field(min_length=1, max_length=40)
    nombre: str = Field(min_length=1, max_length=80)
    ejemplo: bool

    @field_validator("ejemplo")
    @classmethod
    def _solo_ejemplo(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Un perfil solo trae puntos de inspección de ejemplo: ejemplo tiene que ser true")
        return v


class Roles(_Estricto):
    """Cómo se llama cada rol en el sector (T1: en el taller, «Jefe de taller», «Recepción» y «Mecánico»).

    Los permisos no cambian: siguen siendo los de admin, recepcion y profesional; solo cambia el nombre que se ve.
    """
    admin: str = Field(default="Dirección", min_length=1, max_length=30)
    recepcion: str = Field(default="Recepción", min_length=1, max_length=30)
    profesional: str = Field(default="Profesional", min_length=1, max_length=30)


class Perfil(_Estricto):
    sector: str = Field(pattern=r"^[a-z]+$")
    nombre: str
    familia: Literal["centros", "oficios", "empresas"] = "centros"  # agrupa el selector del arranque (D-051)
    roles: Roles = Roles()
    sala: Sala
    agenda_por: Literal["profesional", "sala", "profesional_y_sala"]
    nota_precios: str
    nota_iva: str | None = None
    servicios: list[ServicioEjemplo] = []
    productos: list[ProductoEjemplo] = []
    campos_ficha: list[CampoFicha] = []
    modulos: list[str]
    consentimientos: list[str] = []
    # Dental: qué tratamiento propone cada hallazgo del odontograma al pasarlo al plan (caries → Empaste).
    hallazgo_tratamiento: dict[str, HallazgoTratamiento] = {}
    zonas_fotos: list[str] = []  # zonas que se proponen al subir una foto (dental: sonrisa, arcadas…)
    pautas: list[PautaEjemplo] = []  # veterinaria: vacunas y desparasitaciones de la cartilla (V1)
    nota_pautas: str | None = None
    clases: list[ClaseEjemplo] = []  # fit: tipos de clase de ejemplo (F1)
    nota_clases: str | None = None
    # Taller (T1): precio por hora de la mano de obra de ejemplo; el precio de cada servicio sale de sus horas.
    precio_hora_cent: int | None = Field(default=None, gt=0, le=100_000)
    precio_hora_ejemplo: bool | None = None
    # Taller (T3, TA11): plantilla de ejemplo de la inspección en la recepción; cada taller la cambia en Gestión.
    inspeccion: list[PuntoInspeccion] = []
    nota_inspeccion: str | None = None

    @property
    def solo_facturas(self) -> bool:
        """El programa suelto de facturas de proveedores (E3): gastos y pagos, sin presupuestos ni nada que emitir."""
        return set(self.modulos) == {"gestion", "facturas"}

    @model_validator(mode="after")
    def _consentimientos_conocidos(self):
        for s in self.servicios:
            if s.consentimiento is not None and s.consentimiento not in self.consentimientos:
                raise ValueError(f"El servicio «{s.nombre}» pide un consentimiento que el perfil no tiene.")
        nombres = {s.nombre for s in self.servicios}
        for s in self.servicios:
            if s.quirofano and (not self.sala.quirofanos or not s.necesita_sala or s.online):
                raise ValueError(f"El servicio «{s.nombre}» es de quirófano, pero el perfil no tiene quirófano o el"
                                 " servicio no usa sala.")
            if s.gasta_bono_de is not None and (s.gasta_bono_de not in nombres or s.gasta_bono_de == s.nombre):
                raise ValueError(f"El servicio «{s.nombre}» gasta el bono de «{s.gasta_bono_de}», que no es otro"
                                 " servicio del perfil.")
        con_horas = "ordenes" in self.modulos
        if con_horas and (self.precio_hora_cent is None or self.precio_hora_ejemplo is not True):
            raise ValueError("Un perfil con órdenes de reparación trae un precio por hora de ejemplo"
                             " (precio_hora_cent y precio_hora_ejemplo: true).")
        if not con_horas and self.precio_hora_cent is not None:
            raise ValueError("Solo un perfil con órdenes de reparación lleva precio por hora.")
        if con_horas and not self.inspeccion:
            raise ValueError("Un perfil con órdenes de reparación trae una plantilla de inspección de ejemplo.")
        if not con_horas and self.inspeccion:
            raise ValueError("Solo un perfil con órdenes de reparación lleva plantilla de inspección.")
        if len({(p.grupo, p.nombre) for p in self.inspeccion}) != len(self.inspeccion):
            raise ValueError("La plantilla de inspección repite un punto.")
        for s in self.servicios:
            if con_horas and s.horas_mano_obra is None:
                raise ValueError(f"El servicio «{s.nombre}» no dice sus horas de mano de obra.")
            if not con_horas and s.horas_mano_obra is not None:
                raise ValueError(f"El servicio «{s.nombre}» lleva horas de mano de obra, pero el perfil no tiene"
                                 " órdenes de reparación.")
            if con_horas and s.precio_cent != round(s.mano_obra_decimas * self.precio_hora_cent / 10):
                raise ValueError(f"El precio de «{s.nombre}» no es sus horas por el precio por hora del perfil.")
        # Presupuestos (B1, D-057): el perfil no factura ni cobra, así que no puede llevar la caja.
        if "presupuestos" in self.modulos and {"caja", "obras", "ordenes", "reservas"} & set(self.modulos):
            raise ValueError("Un perfil de presupuestos no lleva caja ni módulos que facturan.")
        # Hostelería (HO1): el local ya tiene su TPV y sus reservas; aquí van la carta y la cocina, sin citas ni caja.
        if "carta" in self.modulos and {"agenda", "clientes", "caja"} & set(self.modulos):
            raise ValueError("Un perfil de hostelería no lleva agenda, clientes ni caja.")
        if not self.servicios and "carta" not in self.modulos and not self.solo_facturas:
            raise ValueError("El perfil no trae ningún servicio de ejemplo.")
        # Gestión (GT1, D-062): factura lo que se aceptó en un presupuesto; sin presupuestos no tiene qué facturar.
        if "gestion" in self.modulos and "presupuestos" not in self.modulos and not self.solo_facturas:
            raise ValueError("Un perfil de gestión necesita el módulo de presupuestos.")
        # Facturas de proveedores (E3): lo que se apunta es un gasto de Gestión. Suelto, esos dos módulos y nada más.
        if "facturas" in self.modulos and "gestion" not in self.modulos:
            raise ValueError("Un perfil con facturas de proveedores necesita el módulo de gestión.")
        # Alojamientos (A1): las reservas son de una unidad (apartamento, habitación o casa).
        if "reservas" in self.modulos and "unidades" not in self.modulos:
            raise ValueError("Un perfil con reservas necesita el módulo de unidades.")
        for hallazgo, propuesta in self.hallazgo_tratamiento.items():
            if propuesta.servicio not in nombres:
                raise ValueError(f"El hallazgo «{hallazgo}» propone «{propuesta.servicio}», que no es un servicio"
                                 " del perfil.")
        return self


def sectores() -> list[str]:
    return sorted(p.stem for p in CARPETA_PERFILES.glob("*.json"))


def en_preparacion() -> list[str]:
    return sorted(p.stem for p in CARPETA_PREPARACION.glob("*.json"))


def cargar(sector: str) -> Perfil:
    if sector in sectores():
        ruta = CARPETA_PERFILES / f"{sector}.json"
    elif sector in en_preparacion():
        ruta = CARPETA_PREPARACION / f"{sector}.json"
    else:
        raise NoEncontrado(f"No hay perfil para el sector «{sector}». Hay: {', '.join(sectores())}.")
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    perfil = Perfil.model_validate(datos)
    if perfil.sector != sector:
        raise DatoNoValido(f"El archivo {sector}.json dice que es del sector «{perfil.sector}».")
    return perfil


class PersonaAlta(Entrada):
    nombre: str = Field(min_length=1)
    rol: Literal["admin", "profesional", "recepcion"]
    pin: str
    tiene_agenda: bool = True
    comision_servicios_bp: int = Field(default=0, ge=0, le=10000)
    comision_productos_bp: int = Field(default=0, ge=0, le=10000)


class Tramo(Entrada):
    dia_semana: int = Field(ge=0, le=6)
    abre: str = Field(pattern=_HORA)
    cierra: str = Field(pattern=_HORA)


def horario_habitual() -> list[Tramo]:
    """De lunes a viernes de 9:30 a 14:00 y de 16:00 a 20:00; sábado de 9:30 a 14:00 (inventado)."""
    tramos = []
    for dia in range(5):
        tramos.append(Tramo(dia_semana=dia, abre="09:30", cierra="14:00"))
        tramos.append(Tramo(dia_semana=dia, abre="16:00", cierra="20:00"))
    tramos.append(Tramo(dia_semana=5, abre="09:30", cierra="14:00"))
    return tramos


def iniciar_centro(
    conn: sqlite3.Connection,
    sector: str,
    nombre: str,
    equipo: list[PersonaAlta],
    horario: list[Tramo] | None = None,
    con_ejemplos: bool = True,
    salas: list[str] | None = None,
) -> Perfil:
    """Primer arranque: datos del centro, salas, horario, equipo y, si se quiere, servicios de ejemplo.

    Sin `horario`, el habitual (ver `horario_habitual`); sin `salas`, las del perfil («Puesto 1», «Puesto 2»…).
    """
    perfil = cargar(sector)
    if conn.execute("SELECT 1 FROM centro").fetchone():
        raise DatoNoValido("Este centro ya está dado de alta.")
    if not any(p.rol == "admin" for p in equipo):
        raise DatoNoValido("Hace falta al menos una persona con rol admin.")
    horario = horario_habitual() if horario is None else horario
    if not horario:
        raise DatoNoValido("El centro tiene que abrir al menos un día.")
    for t in horario:
        if t.abre >= t.cierra:
            raise DatoNoValido(f"Tramo de horario al revés: {t.abre}–{t.cierra}.")
    for dia in range(7):
        del_dia = sorted((t.abre, t.cierra) for t in horario if t.dia_semana == dia)
        if any(b[0] < a[1] for a, b in zip(del_dia, del_dia[1:], strict=False)):
            raise DatoNoValido("Hay dos tramos del mismo día que se pisan.")
    if salas is None:
        salas = [f"{perfil.sala.singular.capitalize()} {i}" for i in range(1, perfil.sala.por_defecto + 1)]
    salas = [" ".join(s.split()) for s in salas]
    if not salas or any(not s or len(s) > 60 for s in salas) or len(salas) > 30:
        raise DatoNoValido(f"Pon entre 1 y 30 {perfil.sala.plural}, cada una con nombre (hasta 60 letras).")
    if len({s.casefold() for s in salas}) != len(salas):
        raise DatoNoValido(f"Hay dos {perfil.sala.plural} con el mismo nombre.")
    nombres = [" ".join(p.nombre.split()) for p in equipo]
    if any(not n or len(n) > 120 for n in nombres):
        raise DatoNoValido("Cada persona del equipo necesita un nombre (hasta 120 letras).")
    if len({n.casefold() for n in nombres}) != len(nombres):
        raise DatoNoValido("Hay dos personas del equipo con el mismo nombre: así no se distinguen al entrar.")
    hashes = [hash_pin(p.pin) for p in equipo]  # valida todos los PIN antes de escribir nada
    with transaccion(conn):
        conn.execute(
            "INSERT INTO centro (id, nombre, sector, creado, precio_hora_cent) VALUES (1, ?, ?, ?, ?)",
            (nombre, sector, datetime.now().isoformat(timespec="seconds"), perfil.precio_hora_cent),
        )
        for nombre_sala in salas:
            conn.execute("INSERT INTO sala (nombre) VALUES (?)", (nombre_sala,))
        for nombre_q in perfil.sala.quirofanos:  # VE3: el quirófano se añade a las salas (o se marca si ya está)
            conn.execute("INSERT INTO sala (nombre, quirofano) VALUES (?, 1)"
                         " ON CONFLICT (nombre) DO UPDATE SET quirofano = 1", (nombre_q,))
        for t in horario:
            conn.execute("INSERT INTO horario (dia_semana, abre, cierra) VALUES (?, ?, ?)",
                         (t.dia_semana, t.abre, t.cierra))
        for p, h, nombre_p in zip(equipo, hashes, nombres, strict=True):
            conn.execute(
                "INSERT INTO persona (nombre, rol, pin_hash, tiene_agenda, comision_servicios_bp,"
                " comision_productos_bp) VALUES (?, ?, ?, ?, ?, ?)",
                (nombre_p, p.rol, h, int(p.tiene_agenda), p.comision_servicios_bp, p.comision_productos_bp),
            )
        if con_ejemplos:
            for s in perfil.servicios:
                conn.execute(
                    "INSERT INTO servicio (nombre, duracion_min, precio_cent, necesita_sala, precio_ejemplo,"
                    " exento_iva, consentimiento, online, quirofano, solo_caja, mano_obra_decimas)"
                    " VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?)",
                    (s.nombre, s.duracion_min, s.precio_cent, int(s.necesita_sala), int(s.exento_iva),
                     s.consentimiento, int(s.online), int(s.quirofano), int(s.solo_caja), s.mano_obra_decimas),
                )
            for s in perfil.servicios:
                if s.gasta_bono_de:
                    conn.execute("UPDATE servicio SET bono_servicio_id = (SELECT id FROM servicio WHERE nombre = ?)"
                                 " WHERE nombre = ?", (s.gasta_bono_de, s.nombre))
            for pr in perfil.productos:
                conn.execute(
                    "INSERT INTO producto (nombre, precio_cent, stock_minimo) VALUES (?, ?, ?)",
                    (pr.nombre, pr.precio_cent, pr.stock_minimo),
                )
        if "cartilla" in perfil.modulos:  # las pautas hacen falta para apuntar dosis, con ejemplos o sin ellos
            from .animales import sembrar_pautas

            sembrar_pautas(conn, perfil.pautas)
        if "clases" in perfil.modulos:  # fit: tipos de clase de ejemplo, que el centro cambia en «Clases»
            for c in perfil.clases:
                conn.execute("INSERT INTO clase_tipo (nombre, duracion_min, plazas) VALUES (?, ?, ?)",
                             (c.nombre, c.duracion_min, c.plazas))
    return perfil
