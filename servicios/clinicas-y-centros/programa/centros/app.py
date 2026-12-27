"""Servidor local del centro: API JSON y la interfaz web (HTML, CSS y JS sin librerías) en la misma app.

Un proceso, un archivo SQLite y una conexión protegida con un candado: en un centro pequeño hay pocas
peticiones a la vez y así nadie escribe a medias (D-041). Cada persona entra con su PIN; la sesión es un
token aleatorio que vive en memoria y caduca tras un rato sin uso. Los intentos fallidos de PIN se limitan
por persona y por dispositivo. La interfaz y la API solo se sirven en la red local si se arranca con `--red`.
"""


import base64
import binascii
import json
import secrets
import sqlite3
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import Field

from . import (
    agenda,
    alojamientos,
    alojamientos_calendario,
    alojamientos_conservacion,
    alojamientos_factura,
    alojamientos_firma,
    alojamientos_parte,
    alojamientos_salida,
    animales,
    archivos,
    avisos,
    banco_precios,
    caja,
    certificacion_obra,
    certificados,
    cifrado,
    clases,
    clientes,
    comisiones,
    confidencial,
    consentimientos,
    copias,
    correo,
    coste_obra,
    cuotas,
    db,
    disco,
    ejercicios,
    espera,
    exportar,
    factura_taller,
    facturacion,
    facturas_recibidas,
    formulas,
    garantia_taller,
    gastos,
    gestion_cuentas,
    historia,
    hoy_alojamientos,
    hoy_coches,
    hoy_obras,
    hoy_taller,
    importar,
    informes,
    mecanico_taller,
    nutricion,
    obras,
    ocultas_taller,
    odontograma,
    orden_taller,
    partes_obra,
    pedidos_obra,
    perfiles,
    planes,
    presupuesto_obra,
    presupuesto_taller,
    presupuestos_ia,
    presupuestos_seguimiento,
    qr,
    recambios_taller,
    recepcion,
    recepcionista,
    repeticiones,
    revisiones,
    rutas_coches,
    rutas_gestion,
    rutas_hosteleria,
    rutas_presupuestos,
    rutas_recepcionista,
    sepa_esquema,
    sesiones,
    siniestro_taller,
    stock,
    subcontratas_obra,
    tablero_taller,
    tareas,
    vehiculos,
    venta_coches,
    verifactu,
    videollamada,
    visto,
)
from . import gestion as gestion_mod
from . import sala as sala_mesas
from .errores import CajaCerrada, Cambiado, Conflicto, DatoNoValido, ErrorCentro, NoEncontrado, Solape
from .limpio import Entrada as _Entrada
from .seguridad import comprobar_pin

CARPETA_WEB = Path(__file__).parent / "web"
MAX_INTENTOS = 5
BLOQUEO_S = 5 * 60
INACTIVIDAD_S = 30 * 60
INACTIVIDAD_SOCIO_S = 15 * 60  # página de reservas de los socios (FT2)
ROLES_CIERRE = ("admin", "recepcion")
ROLES_GESTION = ("admin", "recepcion")  # stock, avisos y retirar consentimientos
ROLES_CLINICOS = ("admin", "profesional")  # odontograma, líneas del plan y marcar tratamientos hechos

CABECERAS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data: blob:; style-src 'self'; script-src 'self';"
    " frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


class NoAutorizado(ErrorCentro):
    pass


class Prohibido(ErrorCentro):
    pass


class Bloqueado(ErrorCentro):
    pass


@dataclass
class Sesion:
    persona_id: int
    nombre: str
    rol: str
    ultimo_uso: float
    pantalla: bool = False  # T6: la pantalla grande del taller, que solo lee el tablero (sin nombres ni importes)


# Lo único que puede pedir la sesión de la pantalla grande del taller (T6).
RUTAS_PANTALLA = {("GET", "/api/taller/pantalla")}


@dataclass
class SesionSocio:
    """Sesión de un socio en la página de reservas (FT2): solo su cliente, nunca el del equipo."""
    cliente_id: int
    ultimo_uso: float


@dataclass
class Estado:
    conn: sqlite3.Connection
    candado: threading.Lock = field(default_factory=threading.Lock)
    sesiones: dict[str, Sesion] = field(default_factory=dict)
    socios: dict[str, "SesionSocio"] = field(default_factory=dict)  # fit (FT2): sesiones de la página de reservas
    fallos: dict[str, list[tuple[float, str]]] = field(default_factory=dict)  # cuándo y con quién se intentaba
    reloj: Callable[[], float] = time.monotonic
    _perfil: perfiles.Perfil | None = None

    def perfil(self) -> perfiles.Perfil | None:
        if self._perfil is None:
            fila = self.conn.execute("SELECT sector FROM centro").fetchone()
            if fila:
                self._perfil = perfiles.cargar(fila["sector"])
                if recepcionista.puesto(self.conn):  # complemento (C1): se suma al sector que sea
                    self._perfil = self._perfil.model_copy(
                        update={"modulos": [*self._perfil.modulos, "recepcionista"]})
        return self._perfil


# --- Modelos de entrada -------------------------------------------------------------------------------------


class EsperaNueva(_Entrada):
    cliente_id: int
    servicio_id: int
    persona_id: int | None = None
    desde: str = Field(max_length=10)
    hasta: str | None = Field(default=None, max_length=10)
    franja: Literal["cualquiera", "manana", "tarde"] = "cualquiera"
    nota: str | None = Field(default=None, max_length=300)
    animal_id: int | None = None  # veterinaria: de qué animal es (con uno solo de alta, ese)


class EsperaCita(_Entrada):
    inicio: str = Field(max_length=16)
    persona_id: int
    sala_id: int | None = None
    animal_id: int | None = None  # veterinaria: si el apunte no lo dice (apuntes de antes del 07/12)


class Arranque(_Entrada):
    sector: str
    nombre: str = Field(min_length=1, max_length=120)
    equipo: list[perfiles.PersonaAlta] = Field(min_length=1, max_length=50)
    con_ejemplos: bool = True
    horario: list[perfiles.Tramo] | None = Field(default=None, max_length=28)
    salas: list[Annotated[str, Field(max_length=60)]] | None = Field(default=None, max_length=30)


class Entrar(_Entrada):
    persona_id: int
    pin: str = Field(max_length=8)


# --- Fit (F1): clases, reservas y página de los socios ---


class ClaseTipoNuevo(_Entrada):
    nombre: str = Field(max_length=60)
    duracion_min: int
    plazas: int


class ClaseTipoCambio(_Entrada):
    nombre: str | None = Field(default=None, max_length=60)
    duracion_min: int | None = None
    plazas: int | None = None
    activa: bool | None = None


class HorarioNuevo(_Entrada):
    tipo_id: int
    dia_semana: int
    hora: str = Field(max_length=5)
    sala_id: int
    persona_id: int
    plazas: int | None = None
    duracion_min: int | None = None


class HorarioCambio(_Entrada):
    plazas: int | None = None
    sala_id: int | None = None
    persona_id: int | None = None


class ReservaCentro(_Entrada):
    cliente_id: int


class ReservaSocio(_Entrada):
    clase_id: int


class Asistencia(_Entrada):
    asistencia: Literal["vino", "no_vino"] | None


class AnularClase(_Entrada):
    motivo: str = Field(max_length=200)


class EntrarSocio(_Entrada):
    codigo: str = Field(max_length=12)
    pin: str = Field(max_length=8)


# --- Fit (F2, FT3): cuotas mensuales, mandatos SEPA y remesas ---


class TarifaNueva(_Entrada):
    nombre: str = Field(max_length=60)
    importe_cent: int


class TarifaCambio(_Entrada):
    importe_cent: int | None = None
    activa: bool | None = None


class Acreedor(_Entrada):
    identificador: str = Field(max_length=40)
    iban: str = Field(max_length=42)
    bic: str | None = Field(default=None, max_length=11)


class MandatoNuevo(_Entrada):
    titular: str = Field(max_length=70)
    iban: str = Field(max_length=42)
    fecha_firma: str = Field(max_length=10)
    referencia: str | None = Field(default=None, max_length=35)
    bic: str | None = Field(default=None, max_length=11)


class CuotaAlta(_Entrada):
    tarifa_id: int
    desde: str = Field(max_length=10)
    importe_cent: int | None = None  # precio especial (F3): solo dirección, con motivo
    motivo_especial: str | None = Field(default=None, max_length=120)


class ReciboDevuelto(_Entrada):
    motivo: str = Field(max_length=4)
    nota: str | None = Field(default=None, max_length=200)


class CobroDeuda(_Entrada):
    forma: str = Field(max_length=20)


class CuotaBaja(_Entrada):
    ultimo_mes: str = Field(max_length=7)


class Periodo(_Entrada):
    periodo: str = Field(max_length=7)


class RemesaNueva(_Entrada):
    fecha_cobro: str = Field(max_length=10)


class AnularRemesa(_Entrada):
    motivo: str = Field(max_length=200)


class CitaNueva(_Entrada):
    cliente_id: int
    persona_id: int
    servicio_id: int
    inicio: str
    sala_id: int | None = None
    notas: str | None = Field(default=None, max_length=500)
    animal_id: int | None = None  # veterinaria: de qué animal es la cita (obligatorio en ese sector)


class CitaMover(_Entrada):
    inicio: str
    persona_id: int | None = None
    sala_id: int | None = None


class ClienteNuevo(_Entrada):
    nombre: str = Field(min_length=1, max_length=120)
    apellidos: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=120)
    fecha_nacimiento: str | None = None
    acepta_comunicaciones: bool = False
    avisos: str | None = Field(default=None, max_length=500)
    notas: str | None = Field(default=None, max_length=2000)
    ficha: dict = {}
    fiscal_nombre: str | None = Field(default=None, max_length=120)
    fiscal_nif: str | None = Field(default=None, max_length=20)
    fiscal_direccion: str | None = Field(default=None, max_length=200)


class ClienteCambio(_Entrada):
    huella_vista: str | None = Field(default=None, max_length=64)  # la ficha tal como estaba al abrirla
    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    apellidos: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=120)
    fecha_nacimiento: str | None = None
    acepta_comunicaciones: bool | None = None
    avisos: str | None = Field(default=None, max_length=500)
    notas: str | None = Field(default=None, max_length=2000)
    ficha: dict | None = None
    fiscal_nombre: str | None = Field(default=None, max_length=120)
    fiscal_nif: str | None = Field(default=None, max_length=20)
    fiscal_direccion: str | None = Field(default=None, max_length=200)


class LineaEntrada(_Entrada):
    tipo: Literal["servicio", "producto", "bono"]
    ref_id: int
    cantidad: int = Field(default=1, ge=1, le=999)
    precio_unit_cent: int | None = Field(default=None, ge=0)
    persona_id: int | None = None
    cita_id: int | None = None
    bono_id: int | None = None
    sesiones: int | None = Field(default=None, ge=1, le=100)
    caduca: str | None = None
    plan_linea_id: int | None = None


class PagoEntrada(_Entrada):
    forma: Literal["efectivo", "tarjeta", "bizum", "transferencia"]
    importe_cent: int = Field(gt=0)


class FacturaDelCobro(_Entrada):
    tipo: Literal["simplificada", "completa"] = "simplificada"
    destinatario: "DestinatarioEntrada | None" = None
    guardar_en_ficha: bool = False  # guarda nombre, NIF y dirección en la ficha del cliente para la próxima vez


class Cobro(_Entrada):
    cliente_id: int | None = None
    lineas: list[LineaEntrada] = Field(min_length=1, max_length=50)
    pagos: list[PagoEntrada] = Field(default=[], max_length=5)  # vacío solo si el total es 0 (todo con bono)
    momento: str | None = None  # por defecto, ahora (hora del ordenador del centro)
    factura: FacturaDelCobro | None = None  # sin ella, solo ticket


class Anulacion(_Entrada):
    motivo: str = Field(min_length=5, max_length=300)


class GastoNuevo(_Entrada):
    fecha: str = Field(min_length=10, max_length=10)
    categoria: str = Field(min_length=1, max_length=40)
    proveedor: str = Field(min_length=1, max_length=120)
    concepto: str | None = Field(default=None, max_length=200)
    numero_factura: str | None = Field(default=None, max_length=40)
    total_cent: int = Field(gt=0)
    tipo_iva_bp: int = Field(ge=0, le=10000)
    forma_pago: str | None = Field(default=None, max_length=20)
    adjunto_base64: str | None = Field(default=None, max_length=11_200_000)  # 8 MB en base64


class GastoBorrar(_Entrada):
    motivo: str = Field(min_length=3, max_length=200)


class Cierre(_Entrada):
    dia: str
    efectivo_contado_cent: int = Field(ge=0)
    fondo_inicial_cent: int = Field(default=0, ge=0)


class FormulaNueva(_Entrada):
    marca: str = Field(min_length=1, max_length=60)
    tono: str = Field(min_length=1, max_length=60)
    fecha: str | None = None
    cita_id: int | None = None
    zona: str | None = Field(default=None, max_length=60)
    oxidante: str | None = Field(default=None, max_length=30)
    proporcion: str | None = Field(default=None, max_length=30)
    tiempo_min: int | None = Field(default=None, ge=1, le=240)
    resultado: str | None = Field(default=None, max_length=500)


class EntradaStock(_Entrada):
    cantidad: int = Field(ge=1, le=10000)
    nota: str | None = Field(default=None, max_length=300)


class AjusteStock(_Entrada):
    contado: int = Field(ge=0, le=100000)
    nota: str = Field(min_length=1, max_length=300)


class ArchivoNuevo(_Entrada):
    tipo: Literal["foto_antes", "foto_despues", "documento"]
    contenido_base64: str = Field(min_length=1, max_length=11_200_000)  # 8 MB en base64
    zona: str | None = Field(default=None, max_length=60)
    cita_id: int | None = None
    nota: str | None = Field(default=None, max_length=300)


class Firmante(_Entrada):
    nombre: str = Field(min_length=1, max_length=120)
    relacion: str = Field(min_length=1, max_length=40)
    firma_png_base64: str = Field(min_length=1, max_length=420_000)


class CitaVista(_Entrada):
    """La intervención que enseñaba la pantalla al firmar."""
    inicio: str | None = Field(default=None, max_length=16)
    servicio: str | None = Field(default=None, max_length=200)
    animal: str | None = Field(default=None, max_length=120)


class Firma(_Entrada):
    plantilla: str = Field(min_length=1, max_length=80)
    firma_png_base64: str | None = Field(default=None, min_length=1, max_length=420_000)
    explicacion: str | None = Field(default=None, max_length=3000)
    # Consentimientos de menores (PS4): firman los progenitores; con uno solo, el motivo.
    firmantes: list[Firmante] | None = Field(default=None, max_length=2)
    motivo_un_firmante: str | None = Field(default=None, max_length=300)
    cita_id: int | None = None  # autorizaciones de una intervención (VE3): la cita que se autoriza
    huella_vista: str | None = Field(default=None, max_length=64)  # el texto que ha leído quien firma
    cita_vista: CitaVista | None = None


class Videollamada(_Entrada):
    enlace: str | None = Field(default=None, max_length=300)  # vacío lo quita


class TareaPlantillaDatos(_Entrada):
    titulo: str | None = Field(default=None, max_length=80)
    instrucciones: str | None = Field(default=None, max_length=2000)
    activa: bool | None = None


class TareaNueva(_Entrada):
    plantilla_id: int | None = None
    titulo: str | None = Field(default=None, max_length=80)
    instrucciones: str | None = Field(default=None, max_length=2000)
    para_cuando: str | None = Field(default=None, max_length=60)


class RevisionNueva(_Entrada):
    para_dia: str | None = Field(default=None, max_length=10)  # vacía: quita la revisión prevista
    semanas: int | None = Field(default=None, ge=1, le=104)  # o «dentro de N semanas» desde hoy
    con_persona_id: int | None = None
    nota: str | None = Field(default=None, max_length=200)


class MedicionNueva(_Entrada):
    fecha: str | None = Field(default=None, max_length=10)  # vacía: hoy; sirve para pasar mediciones en papel
    cita_id: int | None = None
    corrige_id: int | None = None
    nota: str | None = Field(default=None, max_length=300)
    talla_cm: float | None = None
    peso_kg: float | None = None
    grasa_pct: float | None = None
    musculo_kg: float | None = None
    cintura_cm: float | None = None
    cadera_cm: float | None = None
    brazo_cm: float | None = None
    muslo_cm: float | None = None


class AnimalDatos(_Entrada):
    nombre: str | None = Field(default=None, max_length=60)
    especie: str | None = Field(default=None, max_length=20)
    raza: str | None = Field(default=None, max_length=60)
    sexo: str | None = Field(default=None, max_length=10)
    esterilizado: bool | None = None
    fecha_nacimiento: str | None = Field(default=None, max_length=10)
    nacimiento_aprox: bool | None = None
    chip: str | None = Field(default=None, max_length=30)
    color: str | None = Field(default=None, max_length=60)
    alergias: str | None = Field(default=None, max_length=300)
    notas: str | None = Field(default=None, max_length=1000)
    peso_kg: float | None = None  # solo al dar de alta: primera pesada
    baja: str | None = Field(default=None, max_length=20)  # solo al cambiar: motivo, o vacío para volver
    huella_vista: str | None = Field(default=None, max_length=64)  # la ficha tal como estaba al abrirla


class VehiculoDatos(_Entrada):
    matricula: str | None = Field(default=None, max_length=20)
    bastidor: str | None = Field(default=None, max_length=30)
    marca: str | None = Field(default=None, max_length=40)
    modelo: str | None = Field(default=None, max_length=60)
    version: str | None = Field(default=None, max_length=60)
    combustible: str | None = Field(default=None, max_length=20)
    anio: int | None = None
    color: str | None = Field(default=None, max_length=40)
    proxima_itv: str | None = Field(default=None, max_length=10)
    proxima_revision: str | None = Field(default=None, max_length=10)
    notas: str | None = Field(default=None, max_length=1000)
    industrial: bool | None = None  # T10: art. 16.2 del RD 1457/1986 (garantía de los industriales)
    km: int | None = None  # solo al dar de alta: primera lectura
    baja: str | None = Field(default=None, max_length=20)  # solo al cambiar: motivo, o vacío para volver
    huella_vista: str | None = Field(default=None, max_length=64)  # los datos tal como estaban al abrirlos


class ObraDatos(_Entrada):
    """Reformas (R1, RE10): datos de una obra. Al cambiar, solo lo que venga."""
    nombre: str | None = Field(default=None, max_length=200)
    direccion: str | None = Field(default=None, max_length=300)
    codigo_postal: str | None = Field(default=None, max_length=10)
    municipio: str | None = Field(default=None, max_length=120)
    tipo: str | None = Field(default=None, max_length=30)
    vivienda_terminada: str | None = Field(default=None, max_length=12)
    inicio: str | None = Field(default=None, max_length=10)
    fin_previsto: str | None = Field(default=None, max_length=10)
    fin_real: str | None = Field(default=None, max_length=10)
    jefe_id: int | None = None
    notas: str | None = Field(default=None, max_length=1000)
    huella_vista: str | None = Field(default=None, max_length=64)


class EstadoObra(_Entrada):
    estado: str = Field(max_length=20)
    nota: str | None = Field(default=None, max_length=300)
    fecha: str | None = Field(default=None, max_length=10)


class AlojamientoDatos(_Entrada):
    """Alojamientos (A1, AL7): datos del que alquila, anexo I incisos 1 y 2 del RD 933/2021. Solo lo que venga."""
    profesional: bool | None = None
    titular: str | None = Field(default=None, max_length=200)
    nif: str | None = Field(default=None, max_length=30)
    municipio: str | None = Field(default=None, max_length=120)
    provincia: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=40)
    correo: str | None = Field(default=None, max_length=200)
    web: str | None = Field(default=None, max_length=300)
    url_anuncio: str | None = Field(default=None, max_length=400)
    tipo_establecimiento: str | None = Field(default=None, max_length=100)
    denominacion: str | None = Field(default=None, max_length=200)
    direccion: str | None = Field(default=None, max_length=300)
    codigo_postal: str | None = Field(default=None, max_length=20)
    localidad: str | None = Field(default=None, max_length=120)
    provincia_establecimiento: str | None = Field(default=None, max_length=120)
    nombre: str | None = Field(default=None, max_length=100)
    apellido1: str | None = Field(default=None, max_length=100)
    apellido2: str | None = Field(default=None, max_length=100)
    sexo: str | None = Field(default=None, max_length=10)
    documento: str | None = Field(default=None, max_length=40)
    tipo_documento: str | None = Field(default=None, max_length=12)
    nacionalidad: str | None = Field(default=None, max_length=100)
    fecha_nacimiento: str | None = Field(default=None, max_length=10)


class UnidadDatos(_Entrada):
    """Alojamientos (A1, AL7): una unidad (apartamento, habitación o casa) con A.4.c y B.2. Al cambiar, solo lo que
    venga."""
    nombre: str | None = Field(default=None, max_length=100)
    tipo: str | None = Field(default=None, max_length=20)
    plazas: int | None = None
    habitaciones: int | None = None
    internet: bool | None = None
    direccion: str | None = Field(default=None, max_length=300)
    codigo_postal: str | None = Field(default=None, max_length=20)
    localidad: str | None = Field(default=None, max_length=120)
    provincia: str | None = Field(default=None, max_length=120)
    pais: str | None = Field(default=None, max_length=100)
    hora_llegada: str | None = Field(default=None, max_length=5)
    hora_salida: str | None = Field(default=None, max_length=5)
    notas: str | None = Field(default=None, max_length=1200)


class ReservaDatos(_Entrada):
    """Alojamientos (A1, AL8): una reserva a mano (A.4.a y b). Al cambiar, solo lo que venga, con su motivo."""
    version_vista: int | None = None  # la de la reserva al abrirla para cambiarla
    unidad_id: int | None = None
    llegada: str | None = Field(default=None, max_length=10)
    hora_llegada: str | None = Field(default=None, max_length=5)
    salida: str | None = Field(default=None, max_length=10)
    hora_salida: str | None = Field(default=None, max_length=5)
    viajeros: int | None = None
    precio_cent: int | None = None
    origen: str | None = Field(default=None, max_length=12)
    referencia_origen: str | None = Field(default=None, max_length=60)
    fecha_contrato: str | None = Field(default=None, max_length=10)
    notas: str | None = Field(default=None, max_length=1200)
    motivo: str | None = Field(default=None, max_length=400)


class Motivo(_Entrada):
    motivo: str = Field(max_length=400)


class UnidadIva(_Entrada):
    """Alojamientos (A7, AL16): lo que el dueño dice de la unidad para el IVA (Ley 37/1992, art. 20.Uno.23.º e')."""
    amueblada: bool
    servicios_hoteleros: bool
    servicios: str | None = Field(default=None, max_length=400)
    residencia_dueno: bool


class DestinatarioEstancia(_Entrada):
    nombre: str | None = Field(default=None, max_length=250)
    nif: str | None = Field(default=None, max_length=30)
    direccion: str | None = Field(default=None, max_length=350)


class FacturaEstancia(_Entrada):
    """Alojamientos (A7, AL6): la factura de la estancia. `regimen`: exenta, reducido (10 %) o general (21 %)."""
    regimen: str = Field(max_length=10)
    tipo: str = Field(default="simplificada", max_length=12)
    motivo: str | None = Field(default=None, max_length=400)
    destinatario: DestinatarioEstancia | None = None


class ViajeroDatos(_Entrada):
    """Alojamientos (A5, AL9): el parte de un viajero, anexo I A.3 o B.3 del RD 933/2021. Al cambiar, solo lo que venga.
    El número de documento y el de soporte se guardan cifrados (`alojamientos_parte`)."""
    nombre: str | None = Field(default=None, max_length=100)
    apellido1: str | None = Field(default=None, max_length=100)
    apellido2: str | None = Field(default=None, max_length=100)
    sexo: str | None = Field(default=None, max_length=10)
    documento: str | None = Field(default=None, max_length=40)
    soporte: str | None = Field(default=None, max_length=40)
    tipo_documento: str | None = Field(default=None, max_length=12)
    nacionalidad: str | None = Field(default=None, max_length=100)
    fecha_nacimiento: str | None = Field(default=None, max_length=10)
    residencia_direccion: str | None = Field(default=None, max_length=300)
    residencia_localidad: str | None = Field(default=None, max_length=120)
    residencia_pais: str | None = Field(default=None, max_length=100)
    telefono_fijo: str | None = Field(default=None, max_length=40)
    telefono_movil: str | None = Field(default=None, max_length=40)
    correo: str | None = Field(default=None, max_length=200)
    parentesco: str | None = Field(default=None, max_length=60)
    acompanante_id: int | None = None
    no_consta: list[str] | None = Field(default=None, max_length=10)
    huella_vista: str | None = Field(default=None, max_length=64)


class DocumentoVisto(_Entrada):
    huella_vista: str | None = Field(default=None, max_length=64)  # los datos que se han cotejado


class PagoEstancia(_Entrada):
    """Alojamientos (A5, AL13): anexo I A.4.d o B.4.c, sin el número de la tarjeta."""
    tipo: str = Field(max_length=20)
    medio: str | None = Field(default=None, max_length=120)
    titular: str | None = Field(default=None, max_length=200)
    caducidad: str | None = Field(default=None, max_length=10)
    fecha: str | None = Field(default=None, max_length=10)


class FirmaParte(_Entrada):
    """Alojamientos (A8, AL11): la firma de un viajero de 14 años o más sobre su parte (RD 933/2021, art. 4.2)."""
    firma_png_base64: str = Field(min_length=1, max_length=420_000)
    huella_vista: str | None = Field(default=None, max_length=64)  # el texto que ha leído quien firma


class Comunicado(_Entrada):
    """Alojamientos (A5, AL10): un momento del art. 6.3 ya comunicado a mano en SES.Hospedajes."""
    version: int
    justificante: str | None = Field(default=None, max_length=200)


class LlegadaEstancia(_Entrada):
    """Alojamientos (repaso del 22/12): cuándo llegaron, si no es ahora mismo (RD 933/2021, art. 6.3 b)."""
    cuando: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")


class AnulacionReserva(_Entrada):
    """Alojamientos: el motivo y, si la llegada se apuntó por error, el dueño lo dice (repaso del 22/12)."""
    motivo: str = Field(max_length=400)
    llegada_por_error: bool = False


class PeticionAutoridad(_Entrada):
    """Alojamientos (A6, AL12): quién pide un parte bloqueado y por qué (LO 3/2018, art. 32.2)."""
    autoridad: str = Field(max_length=200)
    motivo: str = Field(max_length=400)


class CalendarioNuevo(_Entrada):
    origen: str = Field(max_length=12)
    nombre: str | None = Field(default=None, max_length=80)
    enlace: str | None = Field(default=None, max_length=600)


class ArchivoIcs(_Entrada):
    """Un .ics descargado de la plataforma (RFC 5545), en base64. 2 MB como mucho, como `MAX_BYTES`."""
    contenido_base64: str = Field(min_length=1, max_length=2_800_000)
    archivo: str | None = Field(default=None, max_length=200)


class CompletarBloqueo(_Entrada):
    cliente_id: int
    viajeros: int
    precio_cent: int
    referencia_origen: str | None = Field(default=None, max_length=60)
    fecha_contrato: str | None = Field(default=None, max_length=10)
    notas: str | None = Field(default=None, max_length=1200)


class EnlazarBloqueo(_Entrada):
    reserva_id: int


class LimpiezaNueva(_Entrada):
    unidad_id: int
    dia: str = Field(max_length=10)
    encargo: str = Field(max_length=300)


class AsignarLimpieza(_Entrada):
    persona_id: int | None = None


class PuntoLimpieza(_Entrada):
    hecho: bool


class FotoLimpieza(_Entrada):
    contenido_base64: str = Field(min_length=1, max_length=11_200_000)  # 8 MB en base64
    nota: str | None = Field(default=None, max_length=300)


class TerminarLimpieza(_Entrada):
    incidencia: str | None = Field(default=None, max_length=600)
    sin_hacer_motivo: str | None = Field(default=None, max_length=400)


class PlantillaLimpieza(_Entrada):
    puntos: list[str] = Field(min_length=1, max_length=40)


class ResenaEstancia(_Entrada):
    estado: str = Field(max_length=20)


class PartidaDatos(_Entrada):
    """Reformas (R1, RE8): una partida del banco de precios, en céntimos y sin IVA. Al cambiar, solo lo que venga."""
    codigo: str | None = Field(default=None, max_length=40)
    capitulo: str | None = Field(default=None, max_length=120)
    descripcion: str | None = Field(default=None, max_length=600)
    unidad: str | None = Field(default=None, max_length=20)
    precio_cent: int | None = None
    mano_obra_cent: int | None = None
    material_cent: int | None = None
    maquinaria_cent: int | None = None
    subcontrata_cent: int | None = None
    activa: bool | None = None
    huella_vista: str | None = Field(default=None, max_length=64)


class KmNuevo(_Entrada):
    km: int
    fecha: str | None = Field(default=None, max_length=10)
    nota: str | None = Field(default=None, max_length=300)
    corrige_id: int | None = None


class RecepcionNueva(_Entrada):
    km: int
    combustible: int | None = Field(default=None, ge=0, le=4)
    motivo: str = Field(max_length=1000)
    entrega_prevista: str | None = Field(default=None, max_length=16)
    nota_km: str | None = Field(default=None, max_length=300)
    cita_id: int | None = None


class RecepcionCambio(_Entrada):
    km: int | None = None
    nota_km: str | None = Field(default=None, max_length=300)
    combustible: int | None = Field(default=None, ge=0, le=4)
    motivo: str | None = Field(default=None, max_length=1000)
    entrega_prevista: str | None = Field(default=None, max_length=16)
    objetos: str | None = Field(default=None, max_length=500)
    observaciones: str | None = Field(default=None, max_length=2000)


class PuntoMarca(_Entrada):
    resultado: Literal["bien", "vigilar", "cambiar"] | None = None
    nota: str | None = Field(default=None, max_length=300)


class FotoOrden(_Entrada):
    contenido_base64: str = Field(max_length=12 * 1024 * 1024)
    zona: str | None = Field(default=None, max_length=60)
    nota: str | None = Field(default=None, max_length=300)
    recepcion_punto_id: int | None = None


class FirmaRecepcion(_Entrada):
    firma_png_base64: str | None = Field(default=None, max_length=500_000)
    sin_firma_motivo: str | None = Field(default=None, max_length=300)
    huella_vista: str | None = Field(default=None, max_length=64)  # lo que ve el cliente al firmar


class PuntoAlPresupuesto(_Entrada):
    servicio_id: int | None = None
    descripcion: str | None = Field(default=None, max_length=300)
    mano_obra_decimas: int | None = Field(default=None, ge=1, le=400)
    precio_cent: int | None = Field(default=None, ge=0, le=100_000_000)


class CapituloObra(_Entrada):
    """Reformas (R2, RE9): un capítulo del presupuesto de la obra."""
    nombre: str | None = Field(default=None, max_length=120)
    mover: Literal["arriba", "abajo"] | None = None


class LineaObra(_Entrada):
    """Reformas (R2, RE9): una partida del presupuesto (del banco o escrita), en céntimos sin IVA y milésimas."""
    partida_id: int | None = None
    capitulo_id: int | None = None
    codigo: str | None = Field(default=None, max_length=40)
    descripcion: str | None = Field(default=None, max_length=600)
    unidad: str | None = Field(default=None, max_length=20)
    precio_cent: int | None = None
    mano_obra_cent: int | None = None
    material_cent: int | None = None
    maquinaria_cent: int | None = None
    subcontrata_cent: int | None = None
    cantidad_mil: int | None = None
    huella_vista: str | None = Field(default=None, max_length=64)


class MedicionObra(_Entrada):
    comentario: str | None = Field(default=None, max_length=200)
    uds_mil: int | None = None
    largo_mil: int | None = None
    ancho_mil: int | None = None
    alto_mil: int | None = None


class PresupuestoObraNuevo(_Entrada):
    tipo_iva_bp: int
    validez_dias: int = Field(default=30, ge=1, le=365)
    motivo_iva: str | None = Field(default=None, max_length=300)
    contrato: str | None = Field(default=None, max_length=20)  # quién contrata y dónde firma (RDLeg 1/2007)
    huella_vista: str | None = Field(default=None, max_length=64)  # el borrador que se tiene delante


class CertificacionObra(_Entrada):
    """Reformas (R3, RE2): lo ejecutado a origen de cada partida del presupuesto aceptado (milésimas) hasta un día."""
    hasta: str | None = Field(default=None, max_length=10)
    origen: dict[int, int] = Field(default_factory=dict, max_length=999)
    tipo_iva_bp: int | None = None
    motivo_iva: str | None = Field(default=None, max_length=300)


class InversionObra(_Entrada):
    """Reformas (R6, RE13): si la obra va con inversión del sujeto pasivo (Ley 37/1992, art. 84.Uno.2.º f) y lo que
    comunicó el destinatario (Reglamento del IVA, art. 24 quater)."""
    aplica: bool
    relacion: str | None = Field(default=None, max_length=30)
    objeto: str | None = Field(default=None, max_length=30)
    comunicado_el: str | None = Field(default=None, max_length=10)
    forma: str | None = Field(default=None, max_length=30)
    nota: str | None = Field(default=None, max_length=300)


class PagoObra(_Entrada):
    forma: Literal["efectivo", "tarjeta", "bizum", "transferencia", "cheque"]
    importe_cent: int = Field(gt=0)


class CobroCertificacion(_Entrada):
    """R3 (RE11): cobro de la factura de una certificación. Al 10 %, efectivo o Bizum solo con el aviso aceptado."""
    pagos: list[PagoObra] = Field(min_length=1, max_length=5)
    aviso_aceptado: bool = False
    nota: str | None = Field(default=None, max_length=200)
    ya_vista: int | None = None  # lo que ya iba pagado al abrir la pantalla (`visto.cobro`)


class ParteObra(_Entrada):
    """Reformas (R4, RE3): parte de trabajo del día (lo hecho y las incidencias)."""
    fecha: str | None = Field(default=None, max_length=10)
    trabajo: str | None = Field(default=None, max_length=2000)
    incidencias: str | None = Field(default=None, max_length=1000)


class HorasParte(_Entrada):
    horas_dec: int = Field(ge=1, le=240)  # décimas de hora: 5 = media hora
    persona_id: int | None = None
    operario: str | None = Field(default=None, max_length=120)
    linea_id: int | None = None
    nota: str | None = Field(default=None, max_length=300)


class FotoParte(_Entrada):
    contenido_base64: str = Field(min_length=1, max_length=11_200_000)  # 8 MB en base64
    nota: str | None = Field(default=None, max_length=300)


class CerrarParte(_Entrada):
    firma_png_base64: str | None = Field(default=None, max_length=500_000)
    firmante_nombre: str | None = Field(default=None, max_length=120)
    autorizado: bool = False
    sin_firma_motivo: str | None = Field(default=None, max_length=300)
    huella_vista: str | None = Field(default=None, max_length=64)  # el parte tal como se enseñó a quien firma


class AnularConMotivo(_Entrada):
    nota: str = Field(max_length=300)


class LineaPedidoObra(_Entrada):
    descripcion: str = Field(max_length=200)
    unidad: str = Field(max_length=12)
    cantidad_mil: int = Field(ge=1, le=999_999_999)
    referencia: str | None = Field(default=None, max_length=60)
    linea_id: int | None = None


class PedidoObra(_Entrada):
    """Reformas (R4, RE3): pedido a un proveedor desde la obra."""
    proveedor_id: int
    lineas: list[LineaPedidoObra] = Field(min_length=1, max_length=40)
    entrega: Literal["obra", "almacen"] = "obra"
    entrega_prevista: str | None = Field(default=None, max_length=10)
    nota: str | None = Field(default=None, max_length=500)


class RecibirPedidoObra(_Entrada):
    albaran: str = Field(max_length=60)
    recibido: dict[int, int] | None = Field(default=None, max_length=40)  # número de línea → milésimas
    nota: str | None = Field(default=None, max_length=300)


class FacturaPedidoObra(_Entrada):
    numero: str = Field(max_length=60)
    fecha: str = Field(max_length=10)
    costes: dict[int, int] = Field(max_length=40)  # número de línea → céntimos por unidad, sin IVA


class GastoObra(_Entrada):
    tipo: str = Field(max_length=20)
    concepto: str = Field(max_length=200)
    factura_numero: str = Field(max_length=60)
    factura_fecha: str = Field(max_length=10)
    importe_cent: int
    proveedor_id: int | None = None
    proveedor_nombre: str | None = Field(default=None, max_length=120)
    linea_id: int | None = None
    subcontrata_id: int | None = None


class SubcontrataObra(_Entrada):
    """R7 (RE14): una subcontrata de la obra con su presupuesto aceptado (Ley 32/2006, arts. 3, 5 y 8.1)."""
    forma: str = Field(max_length=20)
    proveedor_id: int | None = None
    nombre: str | None = Field(default=None, max_length=120)
    nif: str | None = Field(default=None, max_length=20)
    objeto: str = Field(max_length=200)
    responsable: str = Field(max_length=120)
    nivel: int | None = None
    excepcional_nota: str | None = Field(default=None, max_length=300)
    excepcional_fecha: str | None = Field(default=None, max_length=10)
    presupuesto_numero: str = Field(max_length=60)
    presupuesto_fecha: str = Field(max_length=10)
    importe_cent: int
    aceptado_el: str = Field(max_length=10)
    inicio: str = Field(max_length=10)
    lineas: list[int] = Field(default_factory=list, max_length=500)


class ReaSubcontrata(_Entrada):
    rea_numero: str = Field(max_length=40)
    solicitada: str = Field(max_length=10)


class LibroSubcontrata(_Entrada):
    fecha: str = Field(max_length=10)


class CosteHoraObra(_Entrada):
    coste_hora_cent: int
    desde: str = Field(max_length=10)
    persona_id: int | None = None


class DesvioObra(_Entrada):
    puntos: int | None = None


class AceptarPresupuestoObra(_Entrada):
    firma_png_base64: str = Field(max_length=500_000)
    firmante_nombre: str = Field(max_length=120)
    autorizado: bool = False
    capitulos: list[int] | None = Field(default=None, max_length=99)  # aceptación por capítulos; sin lista, todo
    empezar_antes: bool | None = None  # si puede desistir: ¿pide que se empiece antes? (RDLeg 1/2007, art. 99.3)


class TrabajoNuevo(_Entrada):
    tipo: Literal["mano_obra", "pieza"] = "mano_obra"
    servicio_id: int | None = None
    producto_id: int | None = None
    descripcion: str | None = Field(default=None, max_length=300)
    mano_obra_decimas: int | None = Field(default=None, ge=1, le=400)
    cantidad: int = Field(default=1, ge=1, le=999)
    precio_unit_cent: int | None = Field(default=None, ge=0, le=100_000_000)


class PresupuestoNuevo(_Entrada):
    firma_taller_png_base64: str = Field(max_length=500_000)
    entrega_dias_habiles: int = Field(ge=0, le=120)
    validez_dias_habiles: int = Field(default=12, ge=1, le=120)
    cliente_domicilio: str | None = Field(default=None, max_length=300)
    huella_vista: str | None = Field(default=None, max_length=64)  # los trabajos que se tienen delante


class AceptarPresupuesto(_Entrada):
    firma_png_base64: str = Field(max_length=500_000)
    firmante_nombre: str = Field(max_length=120)
    autorizado: bool = False
    trabajos: list[int] | None = Field(default=None, max_length=200)  # aceptación por partes (TA8); sin lista, todo


class RechazarPresupuesto(_Entrada):
    nota: str | None = Field(default=None, max_length=300)


class RenunciaPresupuesto(_Entrada):
    encargo: str = Field(max_length=1000)
    firmante_nombre: str = Field(max_length=120)
    autorizado: bool = False
    firma_png_base64: str = Field(max_length=500_000)


class ResguardoNuevo(_Entrada):
    finalidad: Literal["presupuesto", "reparacion"]
    entrega_prevista: str = Field(max_length=16)
    firma_taller_png_base64: str = Field(max_length=500_000)
    cliente_domicilio: str | None = Field(default=None, max_length=300)


class ResponsableOrden(_Entrada):
    persona_id: int | None = None


class NuevoProveedor(_Entrada):
    nombre: str = Field(max_length=120)
    nif: str | None = Field(default=None, max_length=20)
    telefono: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=200)
    nota: str | None = Field(default=None, max_length=300)


class NuevaOculta(_Entrada):
    descripcion: str = Field(max_length=300)
    importe_cent: int = Field(ge=0, le=100_000_000)
    tipo: Literal["mano_obra", "pieza"] = "mano_obra"
    mano_obra_decimas: int | None = Field(default=None, ge=1, le=400)
    cantidad: int = Field(default=1, ge=1, le=999)


class AvisoOculta(_Entrada):
    medio: Literal["en_persona", "telefono", "correo", "mensaje"]
    nota: str | None = Field(default=None, max_length=300)


class RespuestaOculta(_Entrada):
    acepta: bool
    quien: str = Field(max_length=120)
    medio: Literal["en_persona", "telefono", "correo", "mensaje"]
    nota: str | None = Field(default=None, max_length=300)
    firma_base64: str | None = Field(default=None, max_length=2_000_000)


class TrabajoGarantia(_Entrada):
    de_orden_id: int
    descripcion: str = Field(max_length=280)
    motivo: str = Field(max_length=300)
    tipo: Literal["mano_obra", "pieza"] = "mano_obra"
    mano_obra_decimas: int | None = Field(default=None, ge=1, le=400)
    cantidad: int = Field(default=1, ge=1, le=999)


class AvisoCliente(_Entrada):
    motivo: Literal["decidir", "recoger"]
    medio: Literal["en_persona", "telefono", "correo", "mensaje"]
    nota: str | None = Field(default=None, max_length=300)
    bajo_custodia: bool = True  # T10: art. 15.2, la estancia solo con el coche bajo custodia del taller


class GarantiaPieza(_Entrada):
    meses: int | None = Field(default=None, ge=1, le=240)
    km: int | None = Field(default=None, ge=1, le=2_000_000)
    nota: str | None = Field(default=None, max_length=300)


class CargoFactura(_Entrada):
    tipo: Literal["estancia", "otro"] = "otro"
    descripcion: str | None = Field(default=None, max_length=200)
    importe_cent: int | None = Field(default=None, ge=1, le=100_000_000)


class FacturaTaller(_Entrada):
    """T11 (TA12): la factura de la orden. RD 1457/1986, art. 15.1 (firmada y desglosada) y 9.5 (piezas sustituidas)."""
    firma_taller_png_base64: str = Field(max_length=500_000)
    piezas_sustituidas: Literal["entregadas", "no_las_quiere", "no_hay"]
    piezas_quien: str | None = Field(default=None, max_length=120)
    tipo: Literal["simplificada", "completa"] = "simplificada"
    destinatario: "DestinatarioEntrada | None" = None  # definida más abajo, con la factura de la caja
    cargos: list[CargoFactura] = Field(default_factory=list, max_length=10)


class CobroFacturaTaller(_Entrada):
    """T13: el cobro de una factura del taller, en una o varias formas de pago (nunca más de lo que falta)."""
    pagos: list[PagoEntrada] = Field(min_length=1, max_length=5)
    nota: str | None = Field(default=None, max_length=200)
    ya_vista: int | None = None  # lo que ya iba pagado al abrir la pantalla (`visto.cobro`)


class ProcedenciaPieza(_Entrada):
    """T11: conformidad escrita del cliente para una pieza que no es nueva (RD 1457/1986, art. 9.1)."""
    procedencia: Literal["reacondicionada", "reconstruida", "usada", "no_especifica"]
    motivo: Literal["urgencia", "descatalogada", "otra"] | None = None
    afecta_seguridad: bool = False
    origen: str = Field(max_length=300)
    garantia: str | None = Field(default=None, max_length=300)
    registro_especial: str | None = Field(default=None, max_length=60)
    firmante_nombre: str = Field(max_length=120)
    firma_png_base64: str = Field(max_length=500_000)


class AjustesTaller(_Entrada):
    garantia_meses: int | None = Field(default=None, ge=1, le=120)
    garantia_km: int | None = Field(default=None, ge=1, le=1_000_000)
    estancia_dias_habiles: int | None = Field(default=None, ge=1, le=60)
    estancia_precio_dia_cent: int | None = Field(default=None, ge=0, le=10_000_000)


class ProveedorActivo(_Entrada):
    activo: bool


class NuevaAseguradora(_Entrada):
    """T12 (TA3): a quién se le factura su parte del siniestro."""
    nombre: str = Field(max_length=120)
    nif: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=200)
    telefono: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=200)
    nota: str | None = Field(default=None, max_length=300)


class AseguradoraActiva(_Entrada):
    activa: bool


class NuevoSiniestro(_Entrada):
    """T12: la orden es un siniestro. Datos de la aseguradora y del perito, apuntados a mano."""
    aseguradora_id: int
    numero: str = Field(max_length=40)
    poliza: str | None = Field(default=None, max_length=40)
    fecha_siniestro: str | None = Field(default=None, max_length=10)
    perito_nombre: str | None = Field(default=None, max_length=120)
    perito_empresa: str | None = Field(default=None, max_length=120)
    perito_telefono: str | None = Field(default=None, max_length=30)
    perito_email: str | None = Field(default=None, max_length=200)
    nota: str | None = Field(default=None, max_length=300)


class ValoracionPerito(_Entrada):
    """T12: la valoración del perito (IVA incluido) y la franquicia del cliente, a mano."""
    importe_cent: int = Field(ge=1, le=100_000_000)
    franquicia_cent: int = Field(ge=0, le=100_000_000)
    perito_nombre: str | None = Field(default=None, max_length=120)
    fecha: str | None = Field(default=None, max_length=10)
    referencia: str | None = Field(default=None, max_length=60)
    nota: str | None = Field(default=None, max_length=300)


class AjusteSiniestros(_Entrada):
    """T12: cómo se factura un siniestro, según el asesor fiscal."""
    forma: Literal["sin_decidir", "dos_facturas", "una_al_cliente"]
    quien_lo_dijo: str = Field(max_length=200)


class PedirPieza(_Entrada):
    proveedor_id: int
    referencia: str | None = Field(default=None, max_length=60)
    llegada_prevista: str | None = Field(default=None, max_length=10)
    esperar: bool = False


class RecibirPieza(_Entrada):
    factura_numero: str = Field(max_length=60)
    factura_fecha: str = Field(max_length=10)
    coste_unit_cent: int


class AnularPedido(_Entrada):
    nota: str = Field(max_length=300)


class PararReloj(_Entrada):
    persona_id: int | None = None  # None: el mío
    nota: str | None = Field(default=None, max_length=300)
    fin: str | None = Field(default=None, max_length=25)  # hora corregida (jefe de taller)


class FotoTrabajo(_Entrada):
    contenido_base64: str = Field(max_length=12 * 1024 * 1024)
    nota: str | None = Field(default=None, max_length=300)


class EstadoOrden(_Entrada):
    hasta: Literal["esperando_piezas", "en_taller", "listo", "anulada", "entregado", "esperando_aceptacion",
                   "recepcion"]
    nota: str | None = Field(default=None, max_length=300)


class EntregaOrden(_Entrada):
    recoge_nombre: str = Field(max_length=120)
    firma_png_base64: str = Field(max_length=500_000)
    acredita: Literal["documento", "identificacion"] = "documento"
    identificacion: str | None = Field(default=None, max_length=300)
    autorizado: bool = False


class RecuperarTrabajo(_Entrada):
    trabajo_id: int


class PuntoPlantilla(_Entrada):
    grupo: str = Field(max_length=40)
    nombre: str = Field(max_length=80)


class PuntoPlantillaCambio(_Entrada):
    nombre: str | None = Field(default=None, max_length=80)
    activo: bool | None = None


class AnularOrden(_Entrada):
    nota: str = Field(max_length=300)


class DuenoNuevo(_Entrada):
    cliente_id: int
    desde: str | None = Field(default=None, max_length=10)


class PesoNuevo(_Entrada):
    peso_kg: float
    fecha: str | None = Field(default=None, max_length=10)
    nota: str | None = Field(default=None, max_length=300)
    cita_id: int | None = None
    corrige_id: int | None = None


class DosisNueva(_Entrada):
    pauta_id: int
    fecha: str | None = Field(default=None, max_length=10)
    producto: str | None = Field(default=None, max_length=80)
    lote: str | None = Field(default=None, max_length=40)
    proxima: str | None = Field(default=None, max_length=10)  # vacía: la que diga la pauta
    sin_proxima: bool = False
    nota: str | None = Field(default=None, max_length=300)
    cita_id: int | None = None
    corrige_id: int | None = None


class PautaDatos(_Entrada):
    nombre: str | None = Field(default=None, max_length=80)
    tipo: str | None = Field(default=None, max_length=30)
    especies: list[str] | None = Field(default=None, max_length=8)
    intervalo_dias: int | None = None
    activa: bool | None = None


class ObjetivoNutricion(_Entrada):
    peso_kg: float | None = None
    grasa_pct: float | None = None
    cintura_cm: float | None = None
    para_fecha: str | None = Field(default=None, max_length=10)
    texto: str | None = Field(default=None, max_length=300)


class DietaPlantillaDatos(_Entrada):
    titulo: str | None = Field(default=None, max_length=80)
    indicaciones: str | None = Field(default=None, max_length=1500)
    menu: dict[str, dict[str, str]] | None = None
    activa: bool | None = None


class DietaNueva(_Entrada):
    plantilla_id: int | None = None
    titulo: str = Field(min_length=1, max_length=80)
    indicaciones: str | None = Field(default=None, max_length=1500)
    menu: dict[str, dict[str, str]]


class Revocacion(_Entrada):
    motivo: str | None = Field(default=None, max_length=300)


class AvisoConfig(_Entrada):
    activo: bool | None = None
    dias: int | None = Field(default=None, ge=1, le=730)
    enlace: str | None = Field(default=None, max_length=300)  # "" lo quita
    por_correo: bool | None = None
    texto: str | None = Field(default=None, max_length=600)
    texto_del_programa: bool = False  # vuelve al texto que trae el programa


class AvisoEstado(_Entrada):
    estado: Literal["hecho_a_mano", "descartado"]


class CorreoCentro(_Entrada):
    remitente: str | None = Field(default=None, max_length=120)


class ServidorCorreo(_Entrada):
    servidor: str | None = Field(default=None, max_length=253)  # vacío lo quita
    puerto: int | None = Field(default=None, ge=1, le=65535)
    seguridad: Literal["ssl", "starttls", "ninguna"] = "starttls"
    usuario: str | None = Field(default=None, max_length=200)
    contrasena: str | None = Field(default=None, max_length=200)  # None: deja la que hay; "": la quita


class ModoCorreo(_Entrada):
    modo: Literal["prueba", "real"]


class Anotacion(_Entrada):
    pieza: int
    estado: str = Field(min_length=1, max_length=20)
    cara: Literal["", "O", "M", "D", "V", "L"] = ""
    nota: str | None = Field(default=None, max_length=300)


class PlanNuevo(_Entrada):
    titulo: str = Field(min_length=1, max_length=120)


class PlanLinea(_Entrada):
    servicio_id: int
    fase: int = Field(default=1, ge=1, le=20)
    pieza: int | None = None
    cara: Literal["", "O", "M", "D", "V", "L"] = ""
    precio_cent: int | None = Field(default=None, ge=0)


class Presentar(_Entrada):
    validez_dias: int = Field(default=planes.VALIDEZ_DIAS, ge=1, le=365)
    dia: str | None = None
    huella_vista: str | None = Field(default=None, max_length=64)  # el plan que se tiene delante


class Decision(_Entrada):
    aceptadas: list[int] | None = Field(default=None, max_length=200)  # None: todo
    rechazar: bool = False


class Representante(_Entrada):
    nombre: str = Field(min_length=1, max_length=120)
    relacion: str = Field(min_length=1, max_length=40)


class AceptarFirmado(_Entrada):
    representante: Representante | None = None  # quien firma por un paciente menor de 16 años
    aceptadas: list[int] | None = Field(default=None, max_length=200)  # None: todo
    firma_png_base64: str = Field(min_length=1, max_length=420_000)


class Hecha(_Entrada):
    cita_id: int | None = None
    estado_odontograma: str | None = Field(default=None, max_length=20)


class Emisor(_Entrada):
    nif: str = Field(min_length=1, max_length=20)
    direccion: str = Field(min_length=1, max_length=200)


class DestinatarioEntrada(_Entrada):
    nombre: str = Field(min_length=1, max_length=120)
    nif: str = Field(min_length=1, max_length=20)
    direccion: str = Field(min_length=1, max_length=200)


FacturaDelCobro.model_rebuild()
FacturaTaller.model_rebuild()


class FacturaNueva(_Entrada):
    ticket_id: int
    tipo: Literal["simplificada", "completa"] = "simplificada"
    destinatario: DestinatarioEntrada | None = None
    serie: str | None = Field(default=None, max_length=4)
    fecha: str | None = None


class Rectificacion(_Entrada):
    motivo: str = Field(min_length=5, max_length=300)
    fecha: str | None = None


class SerieNueva(_Entrada):
    codigo: str = Field(min_length=1, max_length=4)
    tipo: Literal["simplificada", "completa", "rectificativa"]
    descripcion: str = Field(min_length=1, max_length=120)


class PersonaNueva(_Entrada):
    nombre: str = Field(min_length=1, max_length=120)
    rol: Literal["admin", "recepcion", "profesional"]
    pin: str = Field(min_length=1, max_length=8)
    tiene_agenda: bool = True
    comision_servicios_bp: int = Field(default=0, ge=0, le=10000)
    comision_productos_bp: int = Field(default=0, ge=0, le=10000)


class PersonaCambio(_Entrada):
    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    rol: Literal["admin", "recepcion", "profesional"] | None = None
    tiene_agenda: bool | None = None
    comision_servicios_bp: int | None = Field(default=None, ge=0, le=10000)
    comision_productos_bp: int | None = Field(default=None, ge=0, le=10000)
    activa: bool | None = None


class PinNuevo(_Entrada):
    pin: str = Field(min_length=1, max_length=8)


class Semana(_Entrada):
    tramos: list[perfiles.Tramo] = Field(max_length=28)


class FestivoNuevo(_Entrada):
    desde: str = Field(max_length=10)
    hasta: str | None = Field(default=None, max_length=10)
    motivo: str = Field(min_length=1, max_length=80)
    persona_id: int | None = None


class FestivoQuitar(_Entrada):
    ids: list[int] = Field(min_length=1, max_length=62)


class SalaNueva(_Entrada):
    nombre: str = Field(min_length=1, max_length=60)
    quirofano: bool = False  # veterinaria (VE3)


class SalaCambio(_Entrada):
    nombre: str | None = Field(default=None, min_length=1, max_length=60)
    activa: bool | None = None
    quirofano: bool | None = None


class ServicioNuevo(_Entrada):
    nombre: str = Field(min_length=1, max_length=80)
    duracion_min: int = Field(ge=5, le=600)
    precio_cent: int = Field(ge=0, le=10_000_000)
    necesita_sala: bool = True
    exento_iva: bool = False
    consentimiento: str | None = Field(default=None, max_length=120)
    online: bool = False
    quirofano: bool = False  # veterinaria (VE3): se hace en el quirófano
    mano_obra_decimas: int | None = Field(default=None, ge=1, le=400)  # taller (T1): 5 = media hora


class NotaNueva(_Entrada):
    texto: str = Field(min_length=1, max_length=2000)
    dolor: int | None = Field(default=None, ge=0, le=10)  # escala de dolor de la sesión (fisio)
    cita_id: int | None = None
    zona: str | None = Field(default=None, max_length=60)
    ajustes: str | None = Field(default=None, max_length=300)
    corrige_id: int | None = None


class NotaConfidencialNueva(_Entrada):
    texto: str = Field(min_length=1, max_length=confidencial.MAX_TEXTO)
    cita_id: int | None = None
    corrige_id: int | None = None


class HistoriaNueva(_Entrada):
    version_vista: int | None = Field(default=None, ge=0)  # la versión con la que se abrió la pantalla
    motivo: str | None = Field(default=None, max_length=1000)
    antecedentes: str | None = Field(default=None, max_length=2000)
    alergias: str | None = Field(default=None, max_length=300)
    medicacion: str | None = Field(default=None, max_length=500)
    habitos: str | None = Field(default=None, max_length=1000)
    exploracion: str | None = Field(default=None, max_length=3000)
    objetivos: str | None = Field(default=None, max_length=1000)


class EjercicioDatos(_Entrada):
    nombre: str | None = Field(default=None, max_length=80)
    zona: str | None = Field(default=None, max_length=40)
    descripcion: str | None = Field(default=None, max_length=1000)
    series: int | None = Field(default=None, ge=1, le=20)
    repeticiones: str | None = Field(default=None, max_length=40)
    activo: bool | None = None


class ImagenEjercicio(_Entrada):
    contenido_base64: str = Field(min_length=1, max_length=4_200_000)  # 3 MB en base64


class LineaPlanEjercicios(_Entrada):
    ejercicio_id: int
    series: int | None = Field(default=None, ge=1, le=20)
    repeticiones: str | None = Field(default=None, max_length=40)
    frecuencia: str | None = Field(default=None, max_length=60)
    nota: str | None = Field(default=None, max_length=300)


class PlanEjerciciosNuevo(_Entrada):
    titulo: str = Field(min_length=1, max_length=80)
    indicaciones: str | None = Field(default=None, max_length=1000)
    lineas: list[LineaPlanEjercicios] = Field(min_length=1, max_length=15)


class ServicioCambio(_Entrada):
    nombre: str | None = Field(default=None, min_length=1, max_length=80)
    duracion_min: int | None = Field(default=None, ge=5, le=600)
    precio_cent: int | None = Field(default=None, ge=0, le=10_000_000)
    necesita_sala: bool | None = None
    exento_iva: bool | None = None
    activo: bool | None = None
    consentimiento: str | None = Field(default=None, max_length=120)  # "" para que no pida ninguno
    online: bool | None = None
    quirofano: bool | None = None
    mano_obra_decimas: int | None = Field(default=None, ge=1, le=400)  # taller (T1)


class ProductoNuevo(_Entrada):
    nombre: str = Field(min_length=1, max_length=80)
    precio_cent: int = Field(ge=0, le=10_000_000)
    stock_minimo: int = Field(default=0, ge=0, le=100_000)
    stock_inicial: int = Field(default=0, ge=0, le=100_000)


class ProductoCambio(_Entrada):
    nombre: str | None = Field(default=None, min_length=1, max_length=80)
    precio_cent: int | None = Field(default=None, ge=0, le=10_000_000)
    stock_minimo: int | None = Field(default=None, ge=0, le=100_000)
    activo: bool | None = None


class PlantillaEntrada(_Entrada):
    nombre: str = Field(min_length=1, max_length=80)
    parrafos: list[Annotated[str, Field(max_length=1500)]] = Field(min_length=1, max_length=30)
    pide_explicacion: bool = True


class PlantillaActivar(_Entrada):
    nombre: str = Field(min_length=1, max_length=80)
    activa: bool


class PlantillaNombre(_Entrada):
    nombre: str = Field(min_length=1, max_length=80)


class CopiasConfig(_Entrada):
    carpeta: str | None = Field(default=None, max_length=500)
    dias: int = Field(default=30, ge=7, le=365)


class CarpetaDeCopias(_Entrada):
    carpeta: str | None = Field(default=None, max_length=500)


class RestaurarAlArrancar(_Entrada):
    carpeta: str = Field(min_length=1, max_length=500)
    nombre: str = Field(min_length=1, max_length=120)
    clave: str | None = Field(default=None, max_length=120)


class Restaurar(_Entrada):
    nombre: str = Field(min_length=1, max_length=120)
    confirmo: Literal[True]
    clave: str | None = Field(default=None, max_length=120)  # la clave impresa (copias cifradas, D0)


class ArchivoImportar(_Entrada):
    nombre: str = Field(min_length=1, max_length=200)
    contenido_base64: str = Field(min_length=1, max_length=7_000_000)  # 5 MB en base64
    hoja: str | None = Field(default=None, max_length=120)


class Importacion(ArchivoImportar):
    tipo: Literal["clientes", "servicios", "productos", "bonos", "citas", "ventas", "vehiculos", "partidas",
                  "platos", "ingredientes"]
    columnas: dict[Annotated[str, Field(max_length=60)], Annotated[int, Field(ge=0, le=500)]] = Field(max_length=40)
    con_titulos: bool = True


# --- Ayudas -------------------------------------------------------------------------------------------------


def _ahora() -> str:
    return agenda.a_texto(datetime.now())


def _dia(texto: str | None) -> date:
    if not texto:
        return datetime.now().date()
    try:
        return date.fromisoformat(texto)
    except ValueError:
        raise DatoNoValido(f"Día no válido: «{texto}» (formato AAAA-MM-DD).") from None


# Para cada cita (alias `ci`, servicio `se`): el consentimiento que pide el servicio, si el cliente no lo tiene
# firmado y sin retirar. Sale en la agenda, en «Hoy» y en la ficha.
SQL_FALTA_CONSENTIMIENTO = (
    "CASE WHEN se.consentimiento IS NOT NULL AND NOT EXISTS (SELECT 1 FROM consentimiento co"
    " WHERE co.cliente_id = ci.cliente_id AND co.plantilla IN (se.consentimiento, se.consentimiento || '"
    + consentimientos.SUFIJO_MENORES + "') AND NOT EXISTS"
    " (SELECT 1 FROM consentimiento_revocado r WHERE r.consentimiento_id = co.id)"
    " AND " + consentimientos.sql_vale_por_edad("co", "substr(ci.inicio, 1, 10)") +
    " AND (co.cita_id IS NULL OR co.cita_id = ci.id)) THEN se.consentimiento END"  # VE3: la de esa intervención
    " AS falta_consentimiento")


def _filas(cursor) -> list[dict]:
    return [dict(f) for f in cursor]


def _cliente_existe(conn: sqlite3.Connection, cliente_id: int) -> None:
    if not conn.execute("SELECT 1 FROM cliente WHERE id = ?", (cliente_id,)).fetchone():
        raise NoEncontrado(f"No existe el cliente {cliente_id}.")


def ticket_completo(conn: sqlite3.Connection, ticket_id: int) -> dict:
    t = conn.execute(
        "SELECT t.*, p.nombre AS cobrado_por_nombre, TRIM(c.nombre || ' ' || IFNULL(c.apellidos, '')) AS cliente"
        " FROM ticket t JOIN persona p ON p.id = t.cobrado_por LEFT JOIN cliente c ON c.id = t.cliente_id"
        " WHERE t.id = ?", (ticket_id,)
    ).fetchone()
    if not t:
        raise NoEncontrado(f"No existe el ticket {ticket_id}.")
    centro = dict(conn.execute("SELECT nombre, nif, direccion, telefono FROM centro").fetchone())
    anulado_por = conn.execute("SELECT nombre FROM persona WHERE id = ?", (t["anulado_por"],)).fetchone()
    return {
        **dict(t),
        "anulado_por_nombre": anulado_por["nombre"] if anulado_por else None,
        "facturas": _filas(conn.execute(
            "SELECT f.id, f.codigo, f.tipo, f.fecha, f.total_cent, EXISTS (SELECT 1 FROM factura r"
            " WHERE r.rectifica_id = f.id) AS rectificada FROM factura f WHERE f.ticket_id = ? ORDER BY f.id",
            (ticket_id,))),
        "centro": centro,
        "lineas": _filas(conn.execute(
            "SELECT tipo, descripcion, cantidad, precio_unit_cent, total_cent, bono_id, cita_id, exento_iva"
            " FROM linea_ticket"
            " WHERE ticket_id = ? ORDER BY id", (ticket_id,))),
        "pagos": _filas(conn.execute("SELECT forma, importe_cent FROM cobro WHERE ticket_id = ? ORDER BY id",
                                     (ticket_id,))),
        "aviso": "Justificante interno de caja. No es factura.",
    }


# --- La aplicación ------------------------------------------------------------------------------------------


def preparar_avisos(conn: sqlite3.Connection, perfil, dia: date | None = None) -> int:
    """Prepara los avisos del día y manda los que van por correo (prueba o real). Devuelve cuántos son nuevos.

    Lo llaman la pantalla «Hoy» y el reloj del servidor (`programar_avisos`), así que el recordatorio de la
    víspera sale aunque nadie abra nada. Generar dos veces no duplica.
    """
    if perfil is None or "avisos" not in perfil.modulos:
        return 0
    dia = dia or datetime.now().date()
    nuevos = avisos.generar(conn, dia)
    correo.enviar_automaticos(conn, dia.isoformat())
    return len(nuevos)


def programar_avisos(app: FastAPI, cada_segundos: int = 1800) -> threading.Thread:
    """Hilo del servidor que prepara los avisos del día cada `cada_segundos` (por defecto, media hora)."""
    estado = app.state.centros

    def bucle() -> None:
        while True:
            try:
                with estado.candado:
                    preparar_avisos(estado.conn, estado.perfil())
            except Exception as e:  # noqa: BLE001  (un fallo no tumba el servidor; se reintenta en la siguiente vuelta)
                print(f"No se han podido preparar los avisos: {e}")
            time.sleep(cada_segundos)

    hilo = threading.Thread(target=bucle, name="avisos", daemon=True)
    hilo.start()
    return hilo


def borrar_lo_caducado(app: FastAPI, ahora: datetime | None = None) -> dict:
    """Borra lo que la pantalla dice que «se borra solo»: los datos de las reservas de mesa y las conversaciones del
    recepcionista. Hasta el repaso del 25/12/2026 solo pasaba al abrir su pantalla: en un local que dejaba de usarla,
    las alergias y los teléfonos se quedaban. Va antes de la copia de la noche, para que tampoco salgan en ella."""
    estado = app.state.centros
    ahora = ahora or datetime.now()
    with estado.candado:
        conn = estado.conn
        if conn.execute("SELECT 1 FROM centro").fetchone() is None:
            return {"reservas": 0, "conversaciones": 0}
        return {
            "reservas": sala_mesas.borrar_pasadas(conn, ahora.isoformat(timespec="seconds")),
            "conversaciones": recepcionista.borrar_viejas(conn, ahora) if recepcionista.puesto(conn) else 0,
        }


def copia_si_toca(app: FastAPI, ahora: datetime | None = None) -> dict | None:
    """Hace la copia de la noche si toca (ver `copias.toca_copia_nocturna`). Devuelve la copia o None."""
    estado = app.state.centros
    with estado.candado:
        conn = estado.conn
        if conn.execute("SELECT 1 FROM centro").fetchone() is None:
            return None
        carpeta = copias.carpeta_de(conn)
        if carpeta is None or not copias.toca_copia_nocturna(conn, ahora):
            return None
        return copias.hacer(conn, carpeta, "noche", ahora, app.state.carpeta_archivos,
                            dias=copias.config(conn)["dias"], clave=cifrado.clave_de(conn))


def programar_copias(app: FastAPI, cada_segundos: int = 1800) -> threading.Thread:
    """Hilo del servidor que cada media hora borra lo caducado y mira si toca la copia de la noche."""

    def bucle() -> None:
        while True:
            try:
                borrar_lo_caducado(app)
            except Exception as e:  # noqa: BLE001  (se reintenta en la siguiente vuelta)
                print(f"No se ha podido borrar lo caducado: {e}")
            try:
                copia_si_toca(app)
            except Exception as e:  # noqa: BLE001  (se reintenta en la siguiente vuelta; «Hoy» avisa si no hay copias)
                print(f"No se ha podido hacer la copia de seguridad: {e}")
            time.sleep(cada_segundos)

    hilo = threading.Thread(target=bucle, name="copias", daemon=True)
    hilo.start()
    return hilo


_MOTIVOS_VALIDACION = {
    "missing": "falta",
    "string_too_short": "es demasiado corto",
    "string_too_long": "es demasiado largo",
    "too_short": "tiene muy pocos elementos",
    "too_long": "tiene demasiados elementos",
    "int_parsing": "tiene que ser un número entero",
    "int_type": "tiene que ser un número entero",
    "float_parsing": "tiene que ser un número",
    "bool_parsing": "tiene que ser sí o no",
    "bool_type": "tiene que ser sí o no",
    "string_type": "tiene que ser un texto",
    "greater_than": "es demasiado pequeño",
    "greater_than_equal": "es demasiado pequeño",
    "less_than": "es demasiado grande",
    "less_than_equal": "es demasiado grande",
    "literal_error": "no es una de las opciones",
    "enum": "no es una de las opciones",
    "string_pattern_mismatch": "no tiene el formato esperado",
    "extra_forbidden": "sobra",
    "json_invalid": "no se puede leer",
    "date_from_datetime_parsing": "no es una fecha válida",
    "date_parsing": "no es una fecha válida",
}


def _sin_cent(x):
    """Copia de `x` sin ninguna clave de importe (las que acaban en `_cent`), a cualquier profundidad."""
    if isinstance(x, dict):
        return {k: _sin_cent(v) for k, v in x.items() if not k.endswith("_cent")}
    if isinstance(x, list):
        return [_sin_cent(v) for v in x]
    return x


def _orden_sin_importes(r: dict) -> dict:
    """La orden del taller para el mecánico (T16, F2 de la auditoría del Taller): sin cliente ni importes.

    TA15 y TP1 dicen que el mecánico trabaja sin clientes ni importes, como en «Mi trabajo» (T7) y «Hoy» (T14); la
    orden entera se los daba (nombre, teléfono, precios, total aceptado y borrador de la factura). Se quitan aquí, en
    la API, y no solo en la pantalla."""
    r = _sin_cent(r)
    r["cliente"] = {"id": r["cliente"]["id"]} if r.get("cliente") else None
    r["factura"] = None
    for o in r.get("ocultas") or []:  # el texto del aviso al cliente lleva su nombre y el importe
        o["aviso_texto"] = o["respuesta_quien"] = None
    if r.get("entrega"):
        r["entrega"] = {k: v for k, v in r["entrega"].items() if k not in ("recoge_nombre", "identificacion")}
    # L3 (22/12/2026): el nombre también salía en la nota de la entrega («Recoge …») y en el texto de las averías
    # ocultas que va a la factura.
    r["historia"] = [{**x, "nota": None} if x.get("hasta") == "entregado" else x for x in r.get("historia") or []]
    r["ocultas_para_factura"] = []
    r["sin_importes"] = True
    return r


def _presupuesto_sin_importes(r: dict) -> dict:
    """El presupuesto de la orden para el mecánico (repaso de permisos L3, 22/12/2026): qué hay que hacer y si se puede
    trabajar, sin importes, sin quién firmó y sin su domicilio. Cerrar solo la orden (T16) dejaba esta otra puerta."""
    r = _sin_cent(r)
    for p in r.get("presupuestos") or []:
        p["firmante_nombre"] = p["cliente_domicilio"] = p["nota_decision"] = None
    for x in [r.get("renuncia"), *(r.get("resguardos") or [])]:
        for k in ("firmante_nombre", "cliente_domicilio"):
            if x and k in x:
                x[k] = None
    return {**r, "domicilio_sugerido": None, "sin_importes": True}


def _factura_sin_importes(r: dict) -> dict:
    """La factura de la orden para el mecánico (L3): solo si el trabajo está para facturar y qué lleva. Ni facturas
    emitidas, ni cobros, ni a nombre de quién."""
    b = r.get("borrador")
    if b:
        b = {"puede": b["puede"], "hay_piezas": b["hay_piezas"], "subtotales": _sin_cent(b["subtotales"])}
    return {"vigente": None, "vigentes": [], "facturas": [], "borrador": b, "sin_importes": True}


def _vehiculo_sin_dueno(r: dict) -> dict:
    """La ficha del coche para el mecánico (L3): kilómetros, ITV y órdenes, sin el nombre ni el teléfono del dueño."""
    return {**r, "vehiculo": {**r["vehiculo"], "dueno": None}, "duenos": [],
            "ordenes": [{**o, "cliente": None} for o in r["ordenes"]]}


def explica_validacion(errores: list[dict]) -> str:
    """«Revisa los datos: nombre falta; precio_cent tiene que ser un número entero.» Sin repetir el mismo campo."""
    partes: list[str] = []
    for e in errores:
        loc = [str(x) for x in e.get("loc", ()) if x not in ("body", "query", "path")]
        campo = ".".join(loc)
        texto = (f"{campo} {_MOTIVOS_VALIDACION.get(e.get('type', ''), 'no es válido')}" if loc
                 else "lo que ha llegado no se entiende")
        if texto not in partes:
            partes.append(texto)
    return "Revisa los datos: " + "; ".join(partes[:6]) + "."


def crear_app(conn: sqlite3.Connection, reloj=time.monotonic, carpeta_archivos: Path | None = None,
              direccion_red: str | None = None, autoridad: Path | None = None,
              redactor: presupuestos_ia.Redactor | None = None,
              lector: facturas_recibidas.Lector | None = None) -> FastAPI:
    """Crea la app sobre una conexión ya abierta y migrada (`db.abrir(ruta, hilos=True)`).

    `carpeta_archivos`: dónde se guardan fotos y documentos de las fichas (sin ella, no se pueden subir).
    `redactor`: el modelo que propone líneas de un presupuesto (B4). Nadie lo pasa hoy: está apagado (D-057).
    `lector`: el modelo que lee la factura de un proveedor (E3). Nadie lo pasa hoy: está apagado (D-066).
    """
    estado = Estado(conn=conn, reloj=reloj)
    app = FastAPI(title="Programa de centros", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.centros = estado
    app.state.carpeta_archivos = carpeta_archivos
    app.state.direccion_red = direccion_red  # «https://IP:puerto/» si se arrancó con --red (tablets por la wifi)
    app.state.autoridad = autoridad  # certificado de la autoridad del centro (HTTPS en la wifi, D0)
    with estado.candado:
        cifrado.clave_de(conn)  # la clave del centro se crea al instalar (primer arranque), no en la primera copia
        correo.cifrar_contrasena_guardada(conn)  # contraseñas del correo de antes de D0: se cifran

    @app.exception_handler(RequestValidationError)
    async def _datos_no_validos(request: Request, exc: RequestValidationError):
        """Los datos que no pasan la validación se explican en español, campo por campo (nada de «Field required»)."""
        return JSONResponse({"detalle": explica_validacion(exc.errors())}, status_code=422)

    @app.exception_handler(OverflowError)
    async def _numero_imposible(request: Request, exc: OverflowError):
        """Un identificador o un importe que no cabe en la base (10³⁰): es un dato que no vale, no un fallo."""
        return JSONResponse({"detalle": "Ese número no es válido."}, status_code=400)

    @app.exception_handler(sqlite3.OperationalError)
    @app.exception_handler(OSError)
    async def _disco(request: Request, exc: Exception):
        """El disco lleno o protegido no es un fallo del programa: se dice qué pasa y qué hacer, y no «Error 500»."""
        motivo = disco.motivo(exc)
        if motivo is None:
            raise exc  # otro fallo: que se vea entero en la consola
        return JSONResponse({"detalle": motivo}, status_code=507)

    @app.exception_handler(ErrorCentro)
    async def _error(request: Request, exc: ErrorCentro):
        codigo = 400
        if isinstance(exc, NoEncontrado):
            codigo = 404
        elif isinstance(exc, Solape | CajaCerrada | Conflicto):
            codigo = 409
        elif isinstance(exc, NoAutorizado):
            codigo = 401
        elif isinstance(exc, Prohibido):
            codigo = 403
        elif isinstance(exc, Bloqueado):
            codigo = 429
        cuerpo = {"detalle": str(exc)}
        if isinstance(exc, Solape):
            cuerpo["citas"] = exc.citas
        if isinstance(exc, Cambiado):  # la pantalla de debajo también es vieja: se vuelve a pintar al cerrar
            cuerpo["cambiado"] = True
        return JSONResponse(cuerpo, status_code=codigo)

    @app.middleware("http")
    async def _cabeceras(request: Request, call_next):
        respuesta = await call_next(request)
        for k, v in CABECERAS.items():
            respuesta.headers.setdefault(k, v)
        return respuesta

    # Por fuera de lo demás: si la respuesta se pierde, repetir lo mismo no lo guarda dos veces.
    app.add_middleware(repeticiones.UnaVez, viva=lambda t: t in estado.sesiones, reloj=lambda: estado.reloj())

    def base() -> Iterator[sqlite3.Connection]:
        with estado.candado:
            yield estado.conn

    def sesion(request: Request, authorization: str | None = Header(default=None)) -> Sesion:
        token = (authorization or "").removeprefix("Bearer ").strip()
        s = estado.sesiones.get(token) if token else None
        ahora = estado.reloj()
        if s is None or ahora - s.ultimo_uso > INACTIVIDAD_S:
            estado.sesiones.pop(token, None)
            raise NoAutorizado("Hay que entrar con el PIN.")
        if s.pantalla and (request.method, request.url.path) not in RUTAS_PANTALLA:
            raise Prohibido("Esta es la pantalla del taller: solo enseña el tablero. Para lo demás, entra con tu PIN.")
        p = estado.perfil()
        if p is not None and "presupuestos" in p.modulos:  # B1 (D-057): ni factura ni cobra; el colaborador, su agenda
            motivo = rutas_presupuestos.motivo_prohibido(request.url.path, s.rol, request.method,
                                                         "gestion" in p.modulos)
            if motivo:
                raise Prohibido(motivo)
        if p is not None and "carta" in p.modulos:  # Hostelería (HO1): ni clientes, ni citas, ni caja
            motivo = rutas_hosteleria.motivo_prohibido(request.url.path)
            if motivo:
                raise Prohibido(motivo)
        if p is not None and p.solo_facturas:  # Facturas de proveedores suelto (E3): solo gastos y pagos
            motivo = rutas_gestion.motivo_prohibido_suelto(request.url.path, s.rol)
            if motivo:
                raise Prohibido(motivo)
        s.ultimo_uso = ahora
        return s

    Conn = Annotated[sqlite3.Connection, Depends(base)]
    Ses = Annotated[Sesion, Depends(sesion)]

    def con_perfil() -> perfiles.Perfil:
        p = estado.perfil()
        if p is None:
            raise DatoNoValido("El centro todavía no está dado de alta.")
        return p

    def modulo(nombre: str) -> perfiles.Perfil:
        p = con_perfil()
        if nombre not in p.modulos:
            raise Prohibido(f"El módulo «{nombre}» no está activo en este sector.")
        return p

    def sin_quirofano(pide: bool | None) -> None:
        """Marcar salas o servicios de quirófano solo en los sectores que lo tienen (veterinaria, VE3)."""
        if pide and "quirofano" not in con_perfil().modulos:
            raise DatoNoValido("Este sector no tiene quirófano.")

    def consentimientos_del_centro() -> list[str]:
        """Nombres de los consentimientos que el centro puede pedir en un servicio (ninguno sin el módulo)."""
        perfil = con_perfil()
        if "consentimientos" not in perfil.modulos:
            return []
        return [p["nombre"] for p in gestion_mod.plantillas(estado.conn, perfil, todas=True)]

    def gestion(s: Sesion) -> None:
        if s.rol not in ROLES_GESTION:
            raise Prohibido("Esto lo hace recepción o quien administra el centro.")

    def es_mecanico_taller(s: Sesion) -> bool:
        """T16 (F2 de la auditoría): en el taller, el mecánico no ve clientes ni importes (TA15, TP1)."""
        p = estado.perfil()
        return p is not None and "ordenes" in p.modulos and s.rol not in ROLES_GESTION

    def es_jefe_obra(s: Sesion) -> bool:
        """Reformas (R1): el jefe de obra no ve facturas ni cobros, como el mecánico del taller tras T16. Ve sus obras
        con el cliente, el teléfono y la dirección (los necesita para ir), pero no la lista de clientes ni la caja."""
        p = estado.perfil()
        # B1: el colaborador de un autónomo, igual (y su sesión ni siquiera llega a otras rutas).
        return p is not None and bool({"obras", "presupuestos"} & set(p.modulos)) and s.rol not in ROLES_GESTION

    def es_limpieza(s: Sesion) -> bool:
        """Alojamientos (A1): Limpieza no ve viajeros, titulares ni importes (como el mecánico tras T16). Sus limpiezas,
        con la unidad y cuándo llega el siguiente, van en su propia pantalla (A5)."""
        p = estado.perfil()
        return p is not None and "reservas" in p.modulos and s.rol not in ROLES_GESTION

    def no_lleva_espera(s: Sesion) -> bool:
        """Mecánico, jefe de obra y Limpieza: sin lista de espera ni candidatos (clientes con su teléfono)."""
        return es_mecanico_taller(s) or es_jefe_obra(s) or es_limpieza(s)

    def sin_mecanico(s: Sesion) -> None:
        if es_mecanico_taller(s):
            raise Prohibido("En el taller, los clientes y la caja los llevan recepción y el jefe de taller.")
        if es_jefe_obra(s):
            raise Prohibido("En la empresa de reformas, los clientes y la caja los llevan la oficina y el dueño.")
        if es_limpieza(s):
            raise Prohibido("En el alojamiento, los huéspedes y la caja los llevan recepción y el dueño.")

    def sin_caja(s: Sesion) -> None:
        """Concesionario (K7, F1 de la auditoría K6): el comercial sí ve a los clientes (es quien vende), pero no la
        caja ni los tickets, que dicen lo que cobra la empresa cada día. Las facturas las ve desde K3 (entrega el coche
        con la suya); si debe dejar de ver la lista, lo decide Juan (docs/21, «Pendiente de tu aprobación»)."""
        sin_mecanico(s)
        p = estado.perfil()
        if p is not None and "coches" in p.modulos and s.rol not in ROLES_GESTION:
            raise Prohibido("La caja la llevan administración y el dueño.")

    def carpeta() -> Path:
        if carpeta_archivos is None:
            raise DatoNoValido("Este programa no tiene carpeta de archivos configurada.")
        return Path(carpeta_archivos)

    # --- Arranque y entrada ---

    @app.get("/api/estado")
    def ver_estado(conn: Conn):
        centro = conn.execute("SELECT nombre, sector FROM centro").fetchone()
        sectores = []
        for s in perfiles.sectores():
            p = perfiles.cargar(s)
            sectores.append({"sector": s, "nombre": p.nombre, "familia": p.familia, "roles": p.roles.model_dump(),
                             "sala": p.sala.singular, "salas": p.sala.plural, "salas_por_defecto": p.sala.por_defecto,
                             "sin_citas": "agenda" not in p.modulos})
        return {
            "iniciado": centro is not None,
            "centro": dict(centro) if centro else None,
            "sectores": sectores,
            "equipo": _filas(conn.execute("SELECT id, nombre FROM persona WHERE activa = 1 ORDER BY nombre"))
            if centro else [],
        }

    @app.post("/api/arranque", status_code=201)
    def arrancar(datos: Arranque, conn: Conn):
        if conn.execute("SELECT 1 FROM centro").fetchone():
            raise Prohibido("Este centro ya está dado de alta.")
        if datos.sector not in perfiles.sectores():  # los perfiles en preparación no se instalan
            raise NoEncontrado(f"No hay perfil para el sector «{datos.sector}».")
        perfiles.iniciar_centro(conn, datos.sector, " ".join(datos.nombre.split()), datos.equipo,
                                horario=datos.horario, con_ejemplos=datos.con_ejemplos, salas=datos.salas)
        estado._perfil = None
        return {"ok": True}

    # Ordenador nuevo (N3): sin esto había que inventarse un centro para poder llegar a Gestión › Copias y recuperar el
    # de verdad. Solo mientras no hay centro y solo desde este ordenador: por la wifi se entra con HTTPS.
    def _sin_centro_y_aqui(request: Request, conn: sqlite3.Connection) -> None:
        if conn.execute("SELECT 1 FROM centro").fetchone():
            raise Prohibido("Este centro ya está dado de alta. Las copias están en Gestión › Copias de seguridad.")
        if request.url.scheme != "http":
            raise Prohibido("Las copias se recuperan desde el propio ordenador, no desde una tablet.")

    @app.post("/api/arranque/copias")
    def copias_al_arrancar(datos: CarpetaDeCopias, request: Request, conn: Conn):
        _sin_centro_y_aqui(request, conn)
        if not datos.carpeta:
            return {"sugerencias": copias.sugerencias(), "copias": []}
        try:
            carpeta = Path(datos.carpeta.strip().strip("\"'")).expanduser()
            if carpeta.is_file():  # han copiado la ruta de una copia, y no la de su carpeta
                carpeta = carpeta.parent
            dentro = carpeta / "centro-copias"  # quien señala la carpeta de arriba también la encuentra
            hay = copias.listar(carpeta) or copias.listar(dentro)
        except PermissionError:  # el Mac pregunta antes de dejar mirar el Escritorio, la nube o un pendrive
            raise Prohibido("El ordenador no deja a Esclusa mirar en esa carpeta. En un Mac: Ajustes del Sistema ›"
                            " Privacidad y seguridad › Archivos y carpetas. O copia la carpeta entera a otro sitio de"
                            " este ordenador y elige esa.") from None
        except (OSError, RuntimeError):  # una ruta imposible: demasiado larga, o de un usuario que no existe
            hay = []
        if not hay:
            raise NoEncontrado("En esa carpeta no hay copias de Esclusa. Se llaman «centro-», la fecha y «.cifrada».")
        return {"carpeta": str(carpeta if copias.listar(carpeta) else dentro), "copias": hay[:30], "sugerencias": []}

    @app.post("/api/arranque/restaurar", status_code=201)
    def restaurar_al_arrancar(datos: RestaurarAlArrancar, request: Request, conn: Conn):
        _sin_centro_y_aqui(request, conn)
        clave = cifrado.leer_texto(datos.clave) if datos.clave else None
        try:
            copias.poner_config(conn, datos.carpeta, copias.config(conn)["dias"])  # aquí seguirán yendo las copias
        except DatoNoValido as e:  # un pendrive protegido o una carpeta compartida solo para leer
            raise DatoNoValido(f"{e} Para recuperar tu negocio desde ahí, copia antes esa carpeta entera a este"
                               " ordenador y elige la copiada.") from None
        r = copias.restaurar(conn, datos.nombre, carpeta_archivos, clave=clave, clave_centro=cifrado.clave_de(conn))
        r["correo"] = correo.cifrar_contrasena_guardada(conn, clave)
        estado._perfil = None
        return r

    # Cada fallo se apunta dos veces, contra quién y desde qué dispositivo, y siempre con quién se intentaba. Acertar
    # borra solo los fallos de uno mismo y en ese dispositivo: si borrara todos los del dispositivo, cualquiera con su
    # propio PIN podría probar cuatro veces contra los demás, entrar con el suyo y volver a empezar (repaso del
    # 24/12/2026).

    def _contar_fallo(claves: tuple[str, str], ahora: float) -> None:
        for clave in claves:
            estado.fallos.setdefault(clave, []).append((ahora, claves[0]))

    def _olvidar_fallos(quien: str, claves: tuple[str, str] | None = None) -> None:
        """Al acertar, en `claves` (la persona y ese dispositivo). Con un PIN nuevo, en todos."""
        for clave in set(claves or estado.fallos) & set(estado.fallos):
            quedan = [f for f in estado.fallos[clave] if f[1] != quien]
            if quedan:
                estado.fallos[clave] = quedan
            else:
                del estado.fallos[clave]

    def _bloqueada(clave: str, ahora: float) -> bool:
        recientes = [f for f in estado.fallos.get(clave, []) if ahora - f[0] < BLOQUEO_S]
        if recientes:
            estado.fallos[clave] = recientes
        else:
            estado.fallos.pop(clave, None)
        return len(recientes) >= MAX_INTENTOS

    def persona_con_pin(conn: sqlite3.Connection, persona_id: int, pin: str, request: Request) -> sqlite3.Row:
        """Quien dice ser, con el mismo límite de intentos al entrar que al fichar (Hostelería, HO19)."""
        ahora = estado.reloj()
        claves = (f"persona:{persona_id}", f"equipo:{request.client.host if request.client else '?'}")
        if any(_bloqueada(c, ahora) for c in claves):
            raise Bloqueado("Demasiados intentos. Espera unos minutos y vuelve a probar.")
        p = conn.execute("SELECT id, nombre, rol, pin_hash FROM persona WHERE id = ? AND activa = 1",
                         (persona_id,)).fetchone()
        if not p or not comprobar_pin(pin, p["pin_hash"]):
            _contar_fallo(claves, ahora)
            raise NoAutorizado("PIN incorrecto.")
        _olvidar_fallos(claves[0], claves)
        return p

    @app.post("/api/sesion")
    def entrar(datos: Entrar, request: Request, conn: Conn):
        p = persona_con_pin(conn, datos.persona_id, datos.pin, request)
        token = secrets.token_urlsafe(32)
        estado.sesiones[token] = Sesion(p["id"], p["nombre"], p["rol"], estado.reloj())
        return {"token": token, "persona": {"id": p["id"], "nombre": p["nombre"], "rol": p["rol"]}}

    @app.delete("/api/sesion")
    def salir(authorization: str | None = Header(default=None)):
        estado.sesiones.pop((authorization or "").removeprefix("Bearer ").strip(), None)
        return {"ok": True}

    # --- Catálogo ---

    @app.get("/api/catalogo")
    def catalogo(s: Ses, conn: Conn):
        perfil = con_perfil()
        return {
            "centro": dict(conn.execute(
                "SELECT nombre, sector, nif, direccion, telefono, precio_hora_cent FROM centro").fetchone()),
            "yo": {"id": s.persona_id, "nombre": s.nombre, "rol": s.rol,
                   "notas_confidenciales": "notas_confidenciales" in perfil.modulos
                   and confidencial.puede_escribir(conn, s.persona_id)},
            "inactividad_s": INACTIVIDAD_S,
            "perfil": {
                "nombre": perfil.nombre,
                "familia": perfil.familia,
                "roles": perfil.roles.model_dump(),
                "sala": perfil.sala.model_dump(),
                "agenda_por": perfil.agenda_por,
                "campos_ficha": [c.model_dump() for c in perfil.campos_ficha],
                "modulos": perfil.modulos,
                "consentimientos": perfil.consentimientos,
                # Autorizaciones que se firman para una cita concreta (cirugía y anestesia, VE3).
                "consentimientos_por_cita": [n for n, p in consentimientos.plantillas().items()
                                             if p.get("por_cita") and n in perfil.consentimientos],
                "nota_precios": perfil.nota_precios,
                "nota_iva": perfil.nota_iva,
                "zonas_fotos": perfil.zonas_fotos,
                "hallazgo_tratamiento": {k: v.model_dump() for k, v in perfil.hallazgo_tratamiento.items()},
            },
            "personas": _filas(conn.execute(
                "SELECT id, nombre, rol, tiene_agenda FROM persona WHERE activa = 1 ORDER BY id")),
            "salas": _filas(conn.execute("SELECT id, nombre, quirofano FROM sala WHERE activa = 1 ORDER BY id")),
            "servicios": _filas(conn.execute(
                "SELECT id, nombre, duracion_min, precio_cent, necesita_sala, precio_ejemplo, exento_iva,"
                " consentimiento, online, bono_servicio_id, quirofano, solo_caja, mano_obra_decimas FROM servicio"
                " WHERE activo = 1 ORDER BY nombre")),
            "productos": _filas(conn.execute(
                "SELECT id, nombre, precio_cent, stock, stock_minimo FROM producto WHERE activo = 1 ORDER BY nombre")),
            "formas_pago": list(caja.FORMAS),
        }

    # --- Agenda ---

    @app.get("/api/agenda")
    def ver_agenda(s: Ses, conn: Conn, dia: str | None = None, vista: str = "dia", persona_id: int | None = None,
                   estado: str | None = None, por: str | None = None):
        """Agenda de un día o de la semana (lunes a domingo) que contiene `dia`, con filtro opcional por
        profesional y por estado visible (pendiente, confirmada, en el centro, hecha, no vino, anulada).

        `por` elige las columnas del día: «persona» o «sala» (cabinas, gabinetes); por sala solo en los sectores
        que dan cita por profesional y sala. Sin `por`, lo que diga el perfil."""
        perfil = con_perfil()
        d = _dia(dia)
        if vista not in ("dia", "semana"):
            raise DatoNoValido("La vista tiene que ser «dia» o «semana».")
        if por is not None and por not in ("persona", "sala"):
            raise DatoNoValido("Las columnas van «por» persona o por sala.")
        if por == "sala" and perfil.agenda_por == "profesional":
            raise DatoNoValido(f"En este sector la agenda va por profesional, no por {perfil.sala.singular}.")
        if estado is not None and estado not in agenda.ESTADOS_VISIBLES:
            raise DatoNoValido(f"Estado no válido: «{estado[:30]}».")
        if persona_id is not None and not conn.execute(
                "SELECT 1 FROM persona WHERE id = ? AND tiene_agenda = 1", (persona_id,)).fetchone():
            raise NoEncontrado("Esa persona no existe o no tiene agenda.")
        desde = d - timedelta(days=d.weekday()) if vista == "semana" else d
        hasta = desde + timedelta(days=6 if vista == "semana" else 0)
        citas = _filas(conn.execute(
            "SELECT ci.id, ci.cliente_id, ci.persona_id, ci.sala_id, ci.servicio_id, ci.inicio, ci.fin, ci.estado,"
            " ci.llego_en, ci.confirmada_en, ci.notas, TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente,"
            " ci.animal_id, an.nombre AS animal, an.especie AS especie,"
            " cl.telefono AS telefono, cl.avisos AS avisos, cl.ficha AS ficha,"
            " se.nombre AS servicio, se.precio_cent AS precio_cent, pe.nombre AS persona, sa.nombre AS sala,"
            " se.online AS online, CASE WHEN se.online = 1 THEN pe.enlace_video END AS enlace_video,"
            " " + caja.SQL_CITA_COBRADA + " AS cobrada, " + SQL_FALTA_CONSENTIMIENTO +
            " FROM cita ci JOIN cliente cl ON cl.id = ci.cliente_id JOIN servicio se ON se.id = ci.servicio_id"
            " JOIN persona pe ON pe.id = ci.persona_id LEFT JOIN sala sa ON sa.id = ci.sala_id"
            " LEFT JOIN animal an ON an.id = ci.animal_id"
            " WHERE substr(ci.inicio, 1, 10) BETWEEN ? AND ? AND (? IS NULL OR ci.persona_id = ?)"
            " ORDER BY ci.inicio, ci.id",
            (desde.isoformat(), hasta.isoformat(), persona_id, persona_id)))
        recuento = dict.fromkeys(agenda.ESTADOS_VISIBLES, 0)
        visibles = []
        de_historia = (historia.alertas(conn, sorted({c["cliente_id"] for c in citas}))
                       if "historia_clinica" in perfil.modulos else {})
        de_animal = (animales.alertas(conn, sorted({c["animal_id"] for c in citas if c["animal_id"]}))
                     if "animales" in perfil.modulos else {})
        for cita in citas:  # alergias, anticoagulantes…: lo que el perfil marca como aviso en la cita
            cita["alertas"] = (clientes.alertas(cita.pop("ficha"), perfil.campos_ficha)
                               + de_historia.get(cita["cliente_id"], []) + de_animal.get(cita["animal_id"], []))
            cita["estado_visible"] = agenda.estado_visible(cita["estado"], cita["llego_en"], cita["confirmada_en"])
            recuento[cita["estado_visible"]] += 1
            if cita["estado_visible"] == estado or (estado is None and cita["estado"] != "anulada"):
                visibles.append(cita)
        if es_jefe_obra(s):
            # R11 (F3 de la auditoría R10): el jefe de obra ve sus visitas con el cliente y el teléfono (llama antes de
            # ir) y sin precio; las de los demás, solo que hay una cita a esa hora, sin quién ni su teléfono.
            for cita in visibles:
                cita.pop("precio_cent", None)
                if cita["persona_id"] != s.persona_id:
                    for clave in ("telefono", "avisos", "notas", "alertas"):
                        cita.pop(clave, None)
                    cita["cliente"] = "Cita"
        # Alojamientos (A1): Limpieza ve a qué hora y dónde, no quién es el huésped. El mecánico, igual (T16): la agenda
        # le daba el nombre, el teléfono y el precio (23/12).
        if es_limpieza(s) or es_mecanico_taller(s):
            for cita in visibles:
                for clave in ("precio_cent", "telefono", "avisos", "notas", "alertas"):
                    cita.pop(clave, None)
                cita["cliente"] = "Cita"
        def _tramos(x: date, pid: int | None = None) -> list[dict]:
            return [{"abre": a.strftime("%H:%M"), "cierra": c.strftime("%H:%M")}
                    for a, c in agenda.tramos_del_dia(conn, x, pid)]

        dias = []
        for i in range((hasta - desde).days + 1):
            x = desde + timedelta(days=i)
            dia_info = {"dia": x.isoformat(), "tramos": _tramos(x), "festivo": agenda.cierre_del_dia(conn, x)}
            if persona_id is not None and vista == "semana":  # la semana de una persona: su horario y ausencias
                dia_info["tramos_persona"] = _tramos(x, persona_id)
                dia_info["ausencia"] = None if dia_info["festivo"] else agenda.cierre_del_dia(conn, x, persona_id)
            dias.append(dia_info)
        columnas_por = por or ("sala" if perfil.agenda_por == "sala" else "persona")
        if columnas_por == "sala":
            columnas = _filas(conn.execute("SELECT id, nombre, quirofano FROM sala WHERE activa = 1 ORDER BY id"))
            if vista == "dia" and any(c["sala_id"] is None for c in visibles):  # servicios que no usan cabina
                columnas.append({"id": None, "nombre": f"Sin {perfil.sala.singular}"})
        else:
            columnas = _filas(conn.execute(
                "SELECT id, nombre FROM persona WHERE activa = 1 AND tiene_agenda = 1 AND (? IS NULL OR id = ?)"
                " ORDER BY id", (persona_id, persona_id)))
            if vista == "dia":  # cada profesional con sus horas (horario propio, vacaciones)
                for col in columnas:
                    col["tramos"] = _tramos(d, col["id"])
                    festivo = dias[0]["festivo"]
                    col["ausencia"] = None if festivo else agenda.cierre_del_dia(conn, d, col["id"])
        clases_rango = (clases.del_rango(conn, desde, hasta, _momento().date(), persona_id)  # fit (F3): las clases
                        if "clases" in perfil.modulos else [])  # del monitor, como bloques en su agenda
        return {"dia": d.isoformat(), "vista": vista, "desde": desde.isoformat(), "hasta": hasta.isoformat(),
                "clases": clases_rango,
                "dias": dias, "tramos": dias[0]["tramos"] if vista == "dia" else [],
                "columnas_por": columnas_por, "columnas": columnas,
                "puede_por_sala": perfil.agenda_por != "profesional", "citas": visibles, "recuento": recuento,
                "filtro": {"persona_id": persona_id, "estado": estado},
                "caja_cerrada": caja.caja_cerrada(conn, d.isoformat())}

    @app.post("/api/citas", status_code=201)
    def nueva_cita(datos: CitaNueva, s: Ses, conn: Conn):
        perfil = con_perfil()
        if "animales" in perfil.modulos:  # veterinaria: cada cita es de un animal del cliente, que esté de alta
            if datos.animal_id is None:
                raise DatoNoValido("Elige el animal de la cita (o dalo de alta en la ficha del cliente).")
            animales.para_cita(conn, datos.cliente_id, datos.animal_id)
        elif datos.animal_id is not None:
            raise DatoNoValido("En este centro las citas no llevan animal.")
        cita_id = agenda.crear_cita(conn, datos.cliente_id, datos.persona_id, datos.servicio_id, datos.inicio,
                                    sala_id=datos.sala_id, notas=datos.notas, animal_id=datos.animal_id)
        return {"id": cita_id, "aviso": agenda.coincide_cliente(conn, cita_id)}

    @app.patch("/api/citas/{cita_id}")
    def mover(cita_id: int, datos: CitaMover, s: Ses, conn: Conn):
        agenda.mover_cita(conn, cita_id, datos.inicio, persona_id=datos.persona_id, sala_id=datos.sala_id,
                          quitar_sala="sala_id" in datos.model_fields_set and datos.sala_id is None)
        return {"ok": True, "aviso": agenda.coincide_cliente(conn, cita_id)}

    @app.post("/api/citas/{cita_id}/anular")
    def anular(cita_id: int, s: Ses, conn: Conn):
        """Anula la cita y dice a quién de la lista de espera le cabe el hueco que queda libre (N6)."""
        agenda.anular_cita(conn, cita_id)
        c = conn.execute("SELECT inicio, fin, persona_id, sala_id FROM cita WHERE id = ?", (cita_id,)).fetchone()
        ticket = conn.execute(f"SELECT {caja.SQL_TICKET_CITA} FROM cita ci WHERE ci.id = ?",  # noqa: S608
                              (cita_id,)).fetchone()[0]
        # A11 (F1 de la auditoría A10): quien no lleva la lista de espera (Limpieza, el jefe de obra) no recibe sus
        # candidatos con el teléfono al anular una cita.
        candidatos = [] if no_lleva_espera(s) else espera.candidatos(
            conn, c["inicio"], c["persona_id"], c["sala_id"])
        return {"ok": True, "hueco": dict(c), "espera": candidatos,
                "aviso": f"Estaba cobrada por adelantado (ticket {ticket}): falta devolver el dinero o darle otra cita."
                if ticket else None}

    # --- Lista de espera (C2, N6) ---

    @app.get("/api/espera")
    def ver_espera(s: Ses, conn: Conn):
        if no_lleva_espera(s):  # L3, R11 (F3 de R10) y A11 (F1 de A10): es de la oficina o la recepción
            return {"espera": []}
        return {"espera": espera.lista(conn, datetime.now().date().isoformat())}

    def sin_lista_espera(s: Sesion) -> None:
        """R11 (F3): la lista de espera (clientes con su teléfono) la lleva la oficina, no el jefe de obra."""
        if es_mecanico_taller(s):  # L3 (22/12): el mecánico no ve clientes (T16) y la espera seguía abierta
            raise Prohibido("En el taller, la lista de espera la llevan recepción y el jefe de taller.")
        if es_jefe_obra(s):
            raise Prohibido("La lista de espera la llevan la oficina y quien dirige la empresa.")
        if es_limpieza(s):  # A11 (F1 de la auditoría A10): Limpieza no ve huéspedes ni sus teléfonos (A1)
            raise Prohibido("En el alojamiento, la lista de espera la llevan recepción y el dueño.")

    def _animal_espera(conn: sqlite3.Connection, cliente_id: int, animal_id: int | None) -> int | None:
        """Veterinaria: la cita que sale de la lista de espera también es de un animal del cliente, de alta
        (repaso del 07/12: antes salía sin animal, sin sus alergias ni su autorización de cirugía)."""
        if "animales" in con_perfil().modulos:
            return animales.para_cita(conn, cliente_id, animal_id)
        if animal_id is not None:
            raise DatoNoValido("En este centro las citas no llevan animal.")
        return None

    @app.post("/api/espera", status_code=201)
    def apuntar_espera(datos: EsperaNueva, s: Ses, conn: Conn):
        sin_lista_espera(s)
        animal_id = _animal_espera(conn, datos.cliente_id, datos.animal_id)
        eid = espera.apuntar(conn, datos.cliente_id, datos.servicio_id, s.persona_id, datos.desde, datos.hasta,
                             datos.persona_id, datos.franja, datos.nota, animal_id=animal_id)
        return {"id": eid}

    @app.get("/api/espera/candidatos")
    def candidatos_espera(inicio: str, persona_id: int, s: Ses, conn: Conn, sala_id: int | None = None):
        """A quién avisar para un hueco libre concreto (por ejemplo, uno que se ve libre en la agenda)."""
        if no_lleva_espera(s):  # L3 y repaso del 19/12: el mismo hueco que F1 de A10, por esta otra puerta
            return {"espera": []}
        return {"espera": espera.candidatos(conn, inicio[:16], persona_id, sala_id)}

    @app.post("/api/espera/{espera_id}/avisado")
    def espera_avisado(espera_id: int, s: Ses, conn: Conn):
        sin_lista_espera(s)
        espera.marcar_avisado(conn, espera_id)
        return {"ok": True}

    @app.post("/api/espera/{espera_id}/citar", status_code=201)
    def espera_citar(espera_id: int, datos: EsperaCita, s: Ses, conn: Conn):
        sin_lista_espera(s)
        apunte = conn.execute("SELECT cliente_id, animal_id FROM espera WHERE id = ?", (espera_id,)).fetchone()
        animal_id = None
        if apunte is not None:
            if datos.animal_id is not None and apunte["animal_id"] not in (None, datos.animal_id):
                raise DatoNoValido("El apunte de la lista de espera es de otro animal.")
            animal_id = _animal_espera(conn, apunte["cliente_id"], apunte["animal_id"] or datos.animal_id)
        cita_id = espera.citar(conn, espera_id, datos.inicio, datos.persona_id, datos.sala_id, animal_id=animal_id)
        return {"id": cita_id, "aviso": agenda.coincide_cliente(conn, cita_id)}

    @app.post("/api/espera/{espera_id}/quitar")
    def espera_quitar(espera_id: int, s: Ses, conn: Conn):
        sin_lista_espera(s)
        espera.quitar(conn, espera_id)
        return {"ok": True}

    # --- Tablets y móviles por la wifi (C2, N21) ---

    @app.get("/api/red")
    def ver_red(s: Ses):
        """Dirección para entrar desde otra pantalla de la wifi y su QR (solo si se arrancó con --red)."""
        url = app.state.direccion_red
        autoridad = url + "autoridad.crt" if url and app.state.autoridad else None
        return {"activa": url is not None, "url": url, "qr_svg": qr.svg(url) if url else None,
                "autoridad_url": autoridad, "autoridad_qr_svg": qr.svg(autoridad) if autoridad else None,
                "autoridad_huella": certificados.huella(app.state.autoridad) if autoridad else None}

    @app.get("/autoridad.crt")
    def certificado_autoridad():
        """Certificado (público) de la autoridad del centro, para instalarlo en las tablets. Sin sesión: la tablet
        aún no confía en el programa. La clave privada nunca sale."""
        if not app.state.autoridad:
            raise NoEncontrado("Este programa no se ha arrancado con HTTPS en la wifi.")
        return Response(Path(app.state.autoridad).read_bytes(), media_type="application/x-x509-ca-cert",
                        headers={"Content-Disposition": 'attachment; filename="autoridad-del-centro.crt"'})

    @app.post("/api/citas/{cita_id}/llegada")
    def llegada(cita_id: int, s: Ses, conn: Conn):
        agenda.marcar_llegada(conn, cita_id, _ahora())
        return {"ok": True}

    @app.post("/api/citas/{cita_id}/al_final_vino")
    def al_final_vino(cita_id: int, s: Ses, conn: Conn):
        agenda.al_final_vino(conn, cita_id, _ahora())
        return {"ok": True}

    @app.post("/api/citas/{cita_id}/confirmar")
    def confirmar(cita_id: int, s: Ses, conn: Conn):
        agenda.marcar_confirmada(conn, cita_id, _ahora())
        return {"ok": True}

    @app.post("/api/citas/{cita_id}/no_vino")
    def no_vino(cita_id: int, s: Ses, conn: Conn):
        agenda.marcar_no_vino(conn, cita_id)
        return {"ok": True}

    @app.get("/api/hoy")
    def ver_hoy(s: Ses, conn: Conn, dia: str | None = None):
        """Resumen para la pantalla de inicio: citas del día, cobros, caja y avisos."""
        d = _dia(dia)
        di = d.isoformat()
        if (p := estado.perfil()) is not None and "carta" in p.modulos:  # Hostelería: la cocina y la carta, sin citas
            return rutas_hosteleria.hoy(conn, _ahora(), s.rol, s.persona_id)
        if p is not None and p.solo_facturas:  # Facturas de proveedores suelto (E3)
            ve = s.rol in ROLES_GESTION
            return {"dia": di, "facturas": facturas_recibidas.hoy(conn, d) if ve else None,
                    "copias": copias.resumen(conn) if ve else None}
        citas = _filas(conn.execute(
            "SELECT ci.id, ci.cliente_id, ci.persona_id, ci.servicio_id, ci.inicio, ci.fin, ci.estado, ci.llego_en,"
            " ci.confirmada_en, TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente, cl.telefono, cl.avisos,"
            " ci.animal_id, an.nombre AS animal, an.especie AS especie,"
            " se.nombre AS servicio, se.precio_cent, pe.nombre AS persona, se.online,"
            " CASE WHEN se.online = 1 THEN pe.enlace_video END AS enlace_video,"
            " " + caja.SQL_CITA_COBRADA + " AS cobrada, " + SQL_FALTA_CONSENTIMIENTO +
            " FROM cita ci JOIN cliente cl ON cl.id = ci.cliente_id JOIN servicio se ON se.id = ci.servicio_id"
            " JOIN persona pe ON pe.id = ci.persona_id LEFT JOIN animal an ON an.id = ci.animal_id"
            " WHERE substr(ci.inicio, 1, 10) = ? AND ci.estado != 'anulada' ORDER BY ci.inicio", (di,)))
        for c in citas:
            c["estado_visible"] = agenda.estado_visible(c["estado"], c["llego_en"], c["confirmada_en"])
        sin_cobrar = [c for c in citas if not c["cobrada"] and c["estado"] != "no_vino"
                      and (c["estado"] == "hecha" or c["llego_en"])]
        cumple = [dict(f) for f in conn.execute(
            "SELECT id, TRIM(nombre || ' ' || IFNULL(apellidos, '')) AS nombre, telefono FROM cliente"
            " WHERE fecha_nacimiento IS NOT NULL AND substr(fecha_nacimiento, 6, 5) = ? ORDER BY nombre",
            (di[5:],))]
        # Avisos del día: se preparan solos al abrir «Hoy» (recepción o dirección), y los que van por correo
        # salen en modo de prueba. Así el recordatorio de la víspera no depende de acordarse de pulsar nada.
        perfil = estado.perfil()
        por_mandar = None
        if perfil and "avisos" in perfil.modulos and s.rol in ROLES_GESTION:
            if d == datetime.now().date():
                preparar_avisos(conn, perfil, d)
            por_mandar = [a for a in avisos.del_dia(conn, di) if a["estado"] == "preparado"]
        vacunas_mes = None  # veterinaria: lo que toca de la cartilla este mes (y lo vencido), con su WhatsApp
        if perfil and "cartilla" in perfil.modulos:
            centro_nombre = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
            vacunas_mes = animales.por_animal(animales.del_mes(conn, d), centro_nombre, d)
        clases_hoy = subidas = libres_espera = None  # fit: clases del día, quién subió sin avisar y plazas libres
        # con lista de espera a última hora (G1)
        if perfil and "clases" in perfil.modulos:
            momento = datetime.fromisoformat(_ahora())
            clases_hoy = clases.del_dia(conn, d, momento)
            if s.rol in ROLES_GESTION:
                libres_espera = clases.libres_con_espera(conn, momento) if d == momento.date() else []
                subidas = clases.subidas_sin_avisar(conn, momento, conn.execute("SELECT nombre FROM centro")
                                                    .fetchone()["nombre"])
        deudas = None  # fit (F3): socios con recibos devueltos sin cobrar, con su WhatsApp escrito
        if perfil and "cuotas" in perfil.modulos and s.rol in ROLES_GESTION:
            deudas = cuotas.deudas(conn, conn.execute("SELECT nombre FROM centro").fetchone()["nombre"])
        anteriores = [{k: v[k] for k in ("cita_id", "cliente_id", "cliente", "dia", "inicio", "servicio_id",
                                         "servicio", "precio_cent", "persona")}
                      for v in ({**x, "cliente_id": x["id"]} for x in avisos.visitas_sin_cobrar(conn, d))]
        resumen_caja = caja.resumen_dia(conn, di)
        semana = conn.execute(
            "SELECT COUNT(*) AS n FROM cita WHERE estado != 'anulada' AND substr(inicio, 1, 10) > ?"
            " AND substr(inicio, 1, 10) <= date(?, '+7 days')", (di, di)).fetchone()["n"]
        # Taller (T14, TP1): coches dentro por estado, entregas de hoy, averías ocultas con su cuenta atrás, pendiente
        # de cobrar y caja. Es lo de ahora: solo para el día de hoy. El mecánico, sin clientes ni importes (T7).
        taller = None
        if perfil and "ordenes" in perfil.modulos and (dia is None or d == datetime.fromisoformat(_ahora()).date()):
            taller = hoy_taller.resumen(conn, datetime.fromisoformat(_ahora()), con_importes=s.rol in ROLES_GESTION)
        # Reformas (R9, RP1): obras por estado, partes de hoy y los que faltan, certificaciones por emitir este mes,
        # obras con desvío, pendiente de cobrar y caja. El jefe de obra, sin importes de facturas ni de cobros.
        reformas = None
        if perfil and "obras" in perfil.modulos and (dia is None or d == datetime.fromisoformat(_ahora()).date()):
            reformas = hoy_obras.resumen(conn, datetime.fromisoformat(_ahora()), con_importes=s.rol in ROLES_GESTION,
                                         persona_id=s.persona_id)
        # Alojamientos (A9, AP1): llegadas y salidas de hoy por unidad, estado de las unidades, limpiezas, partes y
        # firmas, ocupación y lo vendido del mes. Limpieza, sin viajeros ni importes (AL15).
        alojamiento = None
        if perfil and "reservas" in perfil.modulos and (dia is None or d == datetime.fromisoformat(_ahora()).date()):
            alojamiento = hoy_alojamientos.resumen(conn, datetime.fromisoformat(_ahora()), s.rol, s.persona_id)
        # Concesionario (K5, CP1): lotes por decidir, coches parados, el año para vender, papeles, señales y entregas.
        # El comercial, sin compra, margen, lotes ni caja.
        de_coches = None
        if perfil and "coches" in perfil.modulos and (dia is None or d == datetime.fromisoformat(_ahora()).date()):
            de_coches = hoy_coches.resumen(conn, datetime.fromisoformat(_ahora()), con_importes=s.rol in ROLES_GESTION)
        salida = {
            "dia": di,
            "citas": citas,
            "total_citas": len(citas),
            "atendidas": sum(1 for c in citas if c["estado"] == "hecha"),
            "no_vinieron": sum(1 for c in citas if c["estado"] == "no_vino"),
            # Ahora en el centro: llegó y su cita aún no ha terminado. Una visita ya terminada sin cobrar no sigue
            # «en el centro» horas después (G1): sale en «Sin cobrar».
            "en_centro": [c for c in citas if c["llego_en"] and c["estado"] == "pendiente" and c["fin"] > _ahora()],
            "sin_cobrar": sin_cobrar,
            "caja": resumen_caja,
            # Sin cobros todavía (de madrugada, antes de abrir o un día cerrado): lo del último día con caja.
            "caja_anterior": None if resumen_caja["tickets"] else caja.ultimo_dia_con_cobros(conn, di),
            "caja_cerrada": caja.caja_cerrada(conn, di),
            "stock_bajo": _filas(conn.execute(
                "SELECT id, nombre, stock, stock_minimo FROM producto WHERE activo = 1 AND stock <= stock_minimo"
                " ORDER BY nombre")),
            "cumpleanos": cumple,
            "citas_proximos_7_dias": semana,
            # Citas de hoy que aún no se han hecho y piden un consentimiento que el cliente no ha firmado.
            "consentimientos_que_faltan": [c for c in citas if c["falta_consentimiento"]
                                           and c["estado"] == "pendiente"],
            "avisos_por_mandar": por_mandar,
            "sin_cobrar_anteriores": anteriores,
            # Recepción y dirección ven si la última copia es vieja; solo dirección puede arreglarlo.
            "copias": copias.resumen(conn) if s.rol in ROLES_GESTION else None,
            "vacunas_mes": vacunas_mes,
            "clases": clases_hoy,
            "subidas_sin_avisar": subidas,
            "libres_con_espera": libres_espera,
            "recibos_devueltos": deudas,
            "taller": taller,
            "reformas": reformas,
            "alojamiento": alojamiento,
            # Presupuestos (B3, PRP1): lo que espera respuesta, lo que toca recordar y lo aceptado. Sin importes ni
            # clientes para el colaborador: a él no le llega.
            "presupuestos": presupuestos_seguimiento.hoy(conn, d)
            if perfil and "presupuestos" in perfil.modulos and s.rol in ROLES_GESTION else None,
            # Gestión (GT3, GEP1): lo que toca facturar, cobrar y pagar. El colaborador no lo recibe.
            "gestion": gestion_cuentas.hoy(conn, d)
            if perfil and "gestion" in perfil.modulos and s.rol in ROLES_GESTION else None,
            # Recepcionista (C1): los recados que esperan a una persona.
            "recepcionista": recepcionista.hoy(conn)
            if perfil and "recepcionista" in perfil.modulos and s.rol in ROLES_GESTION else None,
        }
        if perfil and "coches" in perfil.modulos:
            # Una visita para ver un coche no se cobra: aquí lo que se cobra es el coche, y va en `coches`.
            salida["coches"], salida["sin_cobrar"], salida["sin_cobrar_anteriores"] = de_coches, [], []
            if s.rol not in ROLES_GESTION:
                salida["caja"] = salida["caja_anterior"] = salida["caja_cerrada"] = None
        if perfil and {"obras", "presupuestos"} & set(perfil.modulos) and s.rol not in ROLES_GESTION:
            # Reformas (R1): el jefe de obra no ve cobros ni caja (sí a quién visita: va a su casa).
            for clave in ("caja", "caja_anterior", "sin_cobrar", "sin_cobrar_anteriores"):
                salida[clave] = None
            # R11 (F3 de la auditoría R10): solo sus visitas (con el cliente y el teléfono, para llamar antes de ir) y
            # sin los cumpleaños de los clientes; las citas del resto del equipo no son cosa suya.
            salida["citas"] = [c for c in salida["citas"] if c["persona_id"] == s.persona_id]
            for c in salida["citas"]:
                c.pop("precio_cent", None)
            salida["total_citas"] = len(salida["citas"])
            salida["atendidas"] = sum(1 for c in salida["citas"] if c["estado"] == "hecha")
            salida["no_vinieron"] = sum(1 for c in salida["citas"] if c["estado"] == "no_vino")
            salida["en_centro"] = [c for c in salida["en_centro"] if c["persona_id"] == s.persona_id]
            salida["consentimientos_que_faltan"] = [c for c in salida["consentimientos_que_faltan"]
                                                    if c["persona_id"] == s.persona_id]
            salida["cumpleanos"] = []
        if perfil and ("ordenes" in perfil.modulos or "reservas" in perfil.modulos) and s.rol not in ROLES_GESTION:
            # El mecánico no ve importes ni cobros (T7): fuera la caja y lo que queda por cobrar. Limpieza en el
            # alojamiento (A1), igual: ni importes ni huéspedes.
            for clave in ("caja", "caja_anterior", "sin_cobrar", "sin_cobrar_anteriores"):
                salida[clave] = None
            # Ni clientes (T16, F2 de la auditoría): las citas sin nombre ni teléfono y sin cumpleaños; la agenda
            # del taller le sirve para saber qué entra y a qué hora, no a quién llamar.
            for c in salida["citas"]:
                for clave in ("precio_cent", "telefono", "avisos"):
                    c.pop(clave, None)
                c["cliente"] = "Cita"
            salida["cumpleanos"] = []
        return salida

    @app.get("/api/hueco")
    def hueco(servicio_id: int, s: Ses, conn: Conn, desde: str | None = None, persona_id: int | None = None,
              sala_id: int | None = None):
        h = agenda.primer_hueco(conn, servicio_id, desde or _ahora(), persona_id=persona_id, sala_id=sala_id)
        return {"hueco": None if h is None else h.__dict__}

    @app.get("/api/huecos")
    def ver_huecos(servicio_id: int, s: Ses, conn: Conn, desde: str | None = None, persona_id: int | None = None,
                   sala_id: int | None = None, cuantos: int = 8):
        """Varios huecos libres repartidos (el primero de cada hora) para elegir desde la agenda."""
        lista = agenda.huecos(conn, servicio_id, desde or _ahora(), persona_id=persona_id, sala_id=sala_id,
                              limite=max(1, min(cuantos, 20)), uno_por_hora=True)
        nombres = {f["id"]: f["nombre"] for f in conn.execute("SELECT id, nombre FROM persona")}
        salas = {f["id"]: f["nombre"] for f in conn.execute("SELECT id, nombre FROM sala")}
        return {"huecos": [{**h.__dict__, "persona": nombres.get(h.persona_id), "sala": salas.get(h.sala_id)}
                           for h in lista]}

    # --- Clientes ---

    @app.get("/api/clientes")
    def lista_clientes(s: Ses, conn: Conn, q: str = ""):
        sin_mecanico(s)
        lista = clientes.buscar(conn, q[:60])
        p = estado.perfil()
        if p is not None and "vehiculos" in p.modulos:  # taller: también por matrícula o bastidor (T2, TA10)
            por_coche = vehiculos.buscar(conn, q[:30])
            vistos = {v["cliente_id"] for v in por_coche}
            arriba = []
            for v in por_coche:
                c = next((x for x in arriba if x["id"] == v["cliente_id"]), None)
                if c is None:
                    f = conn.execute("SELECT id, nombre, apellidos, telefono FROM cliente WHERE id = ?",
                                     (v["cliente_id"],)).fetchone()
                    c = {**dict(f), "vehiculos": []}
                    arriba.append(c)
                c["vehiculos"].append({k: v[k] for k in ("id", "matricula", "bastidor", "marca", "modelo",
                                                         "descripcion", "baja_texto")})
            lista = (arriba + [c for c in lista if c["id"] not in vistos])[:30]
        ahora_txt = datetime.now().strftime("%Y-%m-%dT%H:%M")
        for c in lista:  # última visita y próxima cita, para la lista de Clientes (B6)
            fila = conn.execute(
                "SELECT (SELECT MAX(inicio) FROM cita WHERE cliente_id = :c AND estado = 'hecha') AS ultima,"
                " (SELECT MIN(inicio) FROM cita WHERE cliente_id = :c AND estado = 'pendiente'"
                " AND inicio >= :a) AS proxima",
                {"c": c["id"], "a": ahora_txt}).fetchone()
            c["ultima_visita"], c["proxima_cita"] = fila["ultima"], fila["proxima"]
        return {"clientes": lista}

    @app.post("/api/clientes", status_code=201)
    def nuevo_cliente(datos: ClienteNuevo, s: Ses, conn: Conn):
        sin_mecanico(s)  # repaso del 19/12: quien no ve los clientes (A1, R1, T16) tampoco los da de alta a ciegas
        perfil = con_perfil()
        with db.transaccion(conn):
            cliente_id = clientes.crear_cliente(conn, campos=perfil.campos_ficha, **datos.model_dump())
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "crear")
        return {"id": cliente_id}

    @app.get("/api/clientes/{cliente_id}")
    def ficha(cliente_id: int, s: Ses, conn: Conn):
        sin_mecanico(s)
        fila = conn.execute("SELECT * FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
        if not fila:
            raise NoEncontrado(f"No existe el cliente {cliente_id}.")
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        datos = dict(fila)
        del datos["socio_pin_hash"]  # la huella del PIN no sale: con seis cifras, se adivina probando
        datos["ficha"] = json.loads(datos["ficha"] or "{}")
        datos["acepta_comunicaciones"] = bool(datos["acepta_comunicaciones"])
        citas = _filas(conn.execute(
            "SELECT ci.id, ci.inicio, ci.fin, ci.estado, ci.llego_en, ci.confirmada_en, ci.persona_id, ci.servicio_id,"
            " ci.notas, se.nombre AS servicio, se.precio_cent, pe.nombre AS persona, sa.nombre AS sala,"
            " se.online, CASE WHEN se.online = 1 THEN pe.enlace_video END AS enlace_video,"
            " ci.animal_id, (SELECT an.nombre FROM animal an WHERE an.id = ci.animal_id) AS animal,"
            " " + caja.SQL_TICKET_CITA + " AS ticket_numero, " + SQL_FALTA_CONSENTIMIENTO +
            " FROM cita ci JOIN servicio se ON se.id = ci.servicio_id JOIN persona pe ON pe.id = ci.persona_id"
            " LEFT JOIN sala sa ON sa.id = ci.sala_id"
            " WHERE ci.cliente_id = ? ORDER BY ci.inicio DESC LIMIT 100", (cliente_id,)))
        for c in citas:
            c["estado_visible"] = agenda.estado_visible(c["estado"], c["llego_en"], c["confirmada_en"])
        documentos = []  # lo firmado, facturado y presupuestado de este cliente, lo más nuevo primero
        documentos += [{"tipo": "factura", "id": f["id"], "titulo": f"Factura {f['codigo']}",
                        "detalle": {"simplificada": "Simplificada", "completa": "Completa",
                                    "rectificativa": "Rectificativa"}[f["tipo"]],
                        "fecha": f["fecha"], "importe_cent": f["total_cent"]}
                       for f in conn.execute("SELECT id, codigo, tipo, fecha, total_cent FROM factura"
                                             " WHERE cliente_id = ? ORDER BY fecha DESC, id DESC LIMIT 50",
                                             (cliente_id,))]
        documentos += [{"tipo": "consentimiento", "id": f["id"], "titulo": f["plantilla"],
                        "detalle": "Retirado" if f["retirado"] else "Firmado", "fecha": f["firmado_en"],
                        "importe_cent": None}
                       for f in conn.execute(
                           "SELECT c.id, c.plantilla, c.firmado_en, EXISTS (SELECT 1 FROM consentimiento_revocado r"
                           " WHERE r.consentimiento_id = c.id) AS retirado FROM consentimiento c"
                           " WHERE c.cliente_id = ? ORDER BY c.firmado_en DESC", (cliente_id,))]
        documentos += [{"tipo": "presupuesto", "id": f["id"], "titulo": f"Presupuesto {f['presupuesto_numero']}",
                        "detalle": f["titulo"], "fecha": f["presupuestado_en"], "importe_cent": f["total_cent"],
                        "estado": f["estado"]}
                       for f in conn.execute(
                           "SELECT id, titulo, estado, presupuesto_numero, presupuestado_en, total_cent"
                           " FROM plan_tratamiento WHERE cliente_id = ? AND presupuesto_numero IS NOT NULL"
                           " ORDER BY presupuestado_en DESC", (cliente_id,))]
        documentos.sort(key=lambda x: x["fecha"] or "", reverse=True)
        return {
            "cliente": datos, "huella": clientes.huella_ficha(conn, cliente_id),
            "citas": citas,
            "documentos": documentos,
            "bonos": _filas(conn.execute(
                "SELECT b.id, b.servicio_id, se.nombre AS servicio, b.sesiones_total, b.sesiones_usadas, b.caduca"
                " FROM bono b JOIN servicio se ON se.id = b.servicio_id WHERE b.cliente_id = ? AND b.anulado = 0"
                " ORDER BY b.id DESC",
                (cliente_id,))),
            # Historial del programa anterior (importado, D5): solo consulta, no son tickets de esta caja.
            "ventas_importadas": _filas(conn.execute(
                "SELECT fecha, concepto, importe_cent, profesional, forma_pago, documento FROM venta_importada"
                " WHERE cliente_id = ? ORDER BY fecha DESC, id DESC LIMIT 500", (cliente_id,))),
            "tickets": _filas(conn.execute(
                "SELECT t.id, t.numero, t.fecha, t.total_cent, (SELECT GROUP_CONCAT(l.descripcion, ' · ')"
                " FROM linea_ticket l WHERE l.ticket_id = t.id) AS concepto,"
                " (SELECT GROUP_CONCAT(DISTINCT co.forma) FROM cobro co WHERE co.ticket_id = t.id) AS formas"
                " FROM ticket t WHERE t.cliente_id = ? AND t.anulado = 0"
                " ORDER BY t.fecha DESC LIMIT 100", (cliente_id,))),
        }

    @app.patch("/api/clientes/{cliente_id}")
    def cambiar_cliente(cliente_id: int, datos: ClienteCambio, s: Ses, conn: Conn):
        sin_mecanico(s)  # repaso del 19/12: ni los cambia (el teléfono de un huésped, por ejemplo)
        perfil = con_perfil()
        cambios = datos.model_dump(exclude_unset=True)
        ficha_nueva = cambios.pop("ficha", None)
        huella_vista = cambios.pop("huella_vista", None)
        with db.transaccion(conn):
            clientes.actualizar_cliente(conn, cliente_id, cambios, ficha=ficha_nueva, campos=perfil.campos_ficha,
                                        huella_vista=huella_vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"ok": True}

    @app.get("/api/clientes/{cliente_id}/accesos")
    def accesos(cliente_id: int, s: Ses, conn: Conn, desde: int = Query(default=0, ge=0),
                limite: int = Query(default=200, ge=1, le=1000)):
        if s.rol != "admin":
            raise Prohibido("Solo quien administra el centro ve el registro de accesos.")
        _cliente_existe(conn, cliente_id)
        total = conn.execute("SELECT COUNT(*) FROM acceso_ficha WHERE cliente_id = ?", (cliente_id,)).fetchone()[0]
        return {"total": total, "accesos": _filas(conn.execute(
            "SELECT a.momento, a.accion, p.nombre AS persona FROM acceso_ficha a JOIN persona p"
            " ON p.id = a.persona_id WHERE a.cliente_id = ? ORDER BY a.id DESC LIMIT ? OFFSET ?",
            (cliente_id, limite, desde)))}

    # --- Caja ---

    @app.post("/api/cobros", status_code=201)
    def cobrar(datos: Cobro, s: Ses, conn: Conn):
        """Cobra y, si se pide, emite la factura del ticket en la misma operación: o las dos cosas o ninguna."""
        sin_caja(s)
        p = estado.perfil()
        if p is not None and "ordenes" in p.modulos and any(ln.tipo != "producto" for ln in datos.lineas):
            # T16 (F5 de la auditoría): en el taller la mano de obra no se cobra con un ticket de caja, sin
            # presupuesto, resguardo ni factura desglosada (RD 1457/1986, arts. 14 y 15.1): va en la factura de la
            # orden. En la caja solo se venden productos (venta de mostrador) y no hay bonos.
            raise DatoNoValido("En el taller, los trabajos se cobran en la factura de su orden (art. 15.1). "
                               "En la caja solo se venden productos.")
        if p is not None and "obras" in p.modulos and any(ln.tipo != "producto" for ln in datos.lineas):
            # R11 (F4 de la auditoría R10): en Reformas una obra se cobra por certificación, con su factura completa
            # (`certificacion_obra.py`); la caja no vende visitas de la agenda ni bonos de sesiones. No hay norma que
            # lo prohíba: es del producto, como el Taller (T16, F5). Si un cliente paga una visita, va con factura.
            raise DatoNoValido("En la empresa de reformas, las obras se cobran por certificación, con su factura. "
                               "En la caja solo se venden productos.")
        if p is not None and "reservas" in p.modulos and any(ln.tipo != "producto" for ln in datos.lineas):
            # A11 (F4 de la auditoría A10): en un alojamiento la estancia se factura desde su reserva
            # (`alojamientos_factura.py`, A7); la caja no vende servicios de agenda ni bonos de sesiones. Los extras
            # (leña, desayuno…) se dan de alta como productos sueltos. No hay norma que lo pida: es del producto, como
            # el Taller (T16, F5) y Reformas (R11, F4).
            raise DatoNoValido("En el alojamiento, las estancias se facturan desde su reserva. "
                               "En la caja solo se venden productos (los extras, como leña o desayuno).")
        if p is not None and "coches" in p.modulos and any(ln.tipo != "producto" for ln in datos.lineas):
            # K7 (F4 de la auditoría K6): un coche se cobra en su ficha (`venta_coches.py`), con su factura y su régimen
            # de IVA; la caja no vende visitas ni bonos. No hay norma que lo pida: es del producto, como los otros.
            raise DatoNoValido("Los coches se cobran en su ficha, con su factura. En la caja solo se venden productos.")
        lineas = [caja.Linea(**ln.model_dump()) for ln in datos.lineas]
        pagos = [caja.Pago(**p.model_dump()) for p in datos.pagos]
        f = datos.factura
        if f is not None:
            gestion(s)
            if f.guardar_en_ficha and (datos.cliente_id is None or f.destinatario is None):
                raise DatoNoValido("Para guardar los datos fiscales en la ficha hacen falta el cliente y los datos.")
        with db.transaccion(conn):
            ticket_id = caja.cobrar(conn, datos.momento or _ahora(), s.persona_id, lineas, pagos,
                                    cliente_id=datos.cliente_id)
            factura = None
            if f is not None:
                dest = facturacion.Destinatario(**f.destinatario.model_dump()) if f.destinatario else None
                fid = facturacion.emitir(conn, ticket_id, s.persona_id, f.tipo, dest)
                if f.guardar_en_ficha:
                    clientes.actualizar_cliente(conn, datos.cliente_id, {
                        "fiscal_nombre": f.destinatario.nombre, "fiscal_nif": f.destinatario.nif,
                        "fiscal_direccion": f.destinatario.direccion})
                    clientes.registrar_acceso(conn, s.persona_id, datos.cliente_id, "cambiar")
                factura = facturacion.factura_completa(conn, fid)
        return {**ticket_completo(conn, ticket_id), "factura": factura}

    @app.post("/api/tickets/{ticket_id}/anular", status_code=201)
    def anular_ticket(ticket_id: int, datos: Anulacion, s: Ses, conn: Conn):
        """Anula un ticket con su motivo (recepción o dirección). Si tenía factura, emite la rectificativa."""
        if s.rol not in ROLES_CIERRE:
            raise Prohibido("Un ticket lo anula recepción o quien administra el centro.")
        hecho = caja.anular(conn, ticket_id, datos.motivo, s.persona_id, _ahora())
        return {**hecho, "detalle": ticket_completo(conn, ticket_id)}

    @app.get("/api/tickets/{ticket_id}")
    def ver_ticket(ticket_id: int, s: Ses, conn: Conn):
        sin_caja(s)  # repaso 15/12: lleva importes y el cliente (T16 F2, R1)
        return ticket_completo(conn, ticket_id)

    @app.get("/api/caja")
    def ver_caja(s: Ses, conn: Conn, dia: str | None = None):
        sin_caja(s)  # repaso 15/12: el mecánico del taller y el jefe de obra no tienen Caja (T16 F2, R1)
        d = _dia(dia).isoformat()
        cierre = conn.execute("SELECT * FROM cierre_caja WHERE fecha = ?", (d,)).fetchone()
        return {
            "dia": d,
            **caja.resumen_dia(conn, d),
            "cerrada": cierre is not None,
            "cierre": dict(cierre) if cierre else None,
            "tickets_dia": _filas(conn.execute(
                "SELECT t.id, t.numero, t.fecha, t.total_cent, t.anulado, t.motivo_anulacion,"
                " TRIM(IFNULL(c.nombre, '') || ' ' || IFNULL(c.apellidos, '')) AS cliente,"
                " (SELECT GROUP_CONCAT(l.descripcion, ' · ') FROM linea_ticket l WHERE l.ticket_id = t.id) AS concepto,"
                " (SELECT GROUP_CONCAT(DISTINCT co.forma) FROM cobro co WHERE co.ticket_id = t.id) AS formas,"
                " (SELECT f.codigo FROM factura f WHERE f.ticket_id = t.id AND f.tipo <> 'rectificativa'"
                "  AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id)) AS factura"
                " FROM ticket t LEFT JOIN cliente c ON c.id = t.cliente_id"
                " WHERE substr(t.fecha, 1, 10) = ? ORDER BY t.fecha DESC, t.id DESC", (d,))),
            "stock_bajo": _filas(conn.execute(
                "SELECT id, nombre, stock, stock_minimo FROM producto WHERE activo = 1 AND stock <= stock_minimo"
                " ORDER BY nombre")),
        }

    @app.post("/api/caja/cierre", status_code=201)
    def cerrar(datos: Cierre, s: Ses, conn: Conn):
        if s.rol not in ROLES_CIERRE:
            raise Prohibido("El cierre de caja lo hace recepción o quien administra el centro.")
        return caja.cerrar_caja(conn, datos.dia, datos.efectivo_contado_cent, s.persona_id,
                                fondo_inicial_cent=datos.fondo_inicial_cent)

    # --- Facturación (C5) ---

    @app.get("/api/facturacion")
    def ver_facturacion(s: Ses, conn: Conn):
        centro = conn.execute("SELECT nif, direccion FROM centro").fetchone()
        return {
            "emisor": dict(centro) if centro else None,
            "series": _filas(conn.execute("SELECT * FROM serie ORDER BY codigo")),
            "verifactu": verifactu.estado(conn),
        }

    @app.put("/api/facturacion/emisor")
    def poner_emisor(datos: Emisor, s: Ses, conn: Conn):
        if s.rol != "admin":
            raise Prohibido("Los datos fiscales del centro los cambia quien lo administra.")
        with db.transaccion(conn):
            facturacion.datos_emisor(conn, datos.nif, datos.direccion)
        return {"ok": True}

    @app.post("/api/facturacion/series", status_code=201)
    def nueva_serie(datos: SerieNueva, s: Ses, conn: Conn):
        if s.rol != "admin":
            raise Prohibido("Las series las crea quien administra el centro.")
        if "cuotas" in con_perfil().modulos and datos.codigo.strip().upper() == cuotas.SERIE:
            raise DatoNoValido(f"La serie «{cuotas.SERIE}» es la de las cuotas de los socios: se crea sola al generar"
                               " el primer mes. Elige otras letras.")
        with db.transaccion(conn):
            facturacion.crear_serie(conn, datos.codigo, datos.tipo, datos.descripcion)
        return {"ok": True}

    @app.post("/api/facturacion/verifactu/activar")
    def activar_verifactu(s: Ses, conn: Conn):
        if s.rol != "admin":
            raise Prohibido("Esto lo hace quien administra el centro.")
        verifactu.activar(conn)

    @app.get("/api/facturas/libro.csv")
    def libro(s: Ses, conn: Conn, desde: str, hasta: str):
        gestion(s)
        cuerpo = "\ufeff" + facturacion.libro_csv(conn, desde, hasta)  # BOM: la hoja de cálculo lo abre en UTF-8
        return PlainTextResponse(cuerpo, media_type="text/csv; charset=utf-8", headers={
            "Content-Disposition": f'attachment; filename="libro-facturas-{desde}-{hasta}.csv"'})

    @app.get("/api/facturas")
    def listar_facturas(s: Ses, conn: Conn, desde: str | None = None, hasta: str | None = None):
        """Facturas entre dos fechas (incluidas), lo más nuevo primero, con los totales del periodo."""
        sin_mecanico(s)  # repaso 15/12: importes y NIF de clientes (T16 F2, R1)
        d, h = _dia(desde).isoformat(), _dia(hasta).isoformat()
        if d > h:
            raise DatoNoValido("La fecha de inicio va después de la de fin.")
        lista = _filas(conn.execute(
            "SELECT f.id, f.codigo, f.serie, f.tipo, f.fecha, f.ticket_id, f.rectifica_id, f.destinatario_nombre,"
            " f.destinatario_nif, CASE f.rebu WHEN 1 THEN 0 ELSE f.base_cent END AS base_cent, f.cuota_cent,"
            " f.exento_cent, f.total_cent, f.rebu,"  # K3: en REBU, `base_cent` es el precio, no la base
            " TRIM(IFNULL(c.nombre, '') || ' ' || IFNULL(c.apellidos, '')) AS cliente,"
            " (SELECT r.codigo FROM factura r WHERE r.rectifica_id = f.id) AS rectificada_por,"
            " (SELECT o.codigo FROM factura o WHERE o.id = f.rectifica_id) AS rectifica"
            " FROM factura f LEFT JOIN cliente c ON c.id = f.cliente_id"
            " WHERE f.fecha BETWEEN ? AND ? ORDER BY f.fecha DESC, f.id DESC", (d, h)))
        totales = {k: sum(x[k] for x in lista) for k in ("base_cent", "cuota_cent", "exento_cent", "total_cent")}
        return {"desde": d, "hasta": h, "facturas": lista, "totales": {**totales, "numero": len(lista)},
                "sin_factura": facturacion.sin_factura(conn, d, h)}

    @app.post("/api/facturas", status_code=201)
    def emitir_factura(datos: FacturaNueva, s: Ses, conn: Conn):
        gestion(s)
        dest = facturacion.Destinatario(**datos.destinatario.model_dump()) if datos.destinatario else None
        fid = facturacion.emitir(conn, datos.ticket_id, s.persona_id, datos.tipo, dest, datos.serie, datos.fecha)
        return facturacion.factura_completa(conn, fid)

    @app.get("/api/facturas/{factura_id}")
    def ver_factura(factura_id: int, s: Ses, conn: Conn):
        sin_mecanico(s)  # repaso 15/12: importes, nombre, NIF y domicilio del cliente (T16 F2, R1)
        return facturacion.factura_completa(conn, factura_id)

    @app.post("/api/facturas/{factura_id}/rectificar", status_code=201)
    def rectificar_factura(factura_id: int, datos: Rectificacion, s: Ses, conn: Conn):
        gestion(s)
        # Con una fecha futura, la serie no admitiría otra hasta ese día. Solo en coches: en los demás sectores hay
        # pruebas que rectifican con fechas de 2027 y cambiarlas lo aprueba un socio (docs/21, repaso del 22/12).
        if (datos.fecha and datos.fecha[:10] > _ahora()[:10]
                and venta_coches.de_factura_id(conn, factura_id) is not None):
            raise DatoNoValido("La rectificativa no puede llevar una fecha que todavía no ha llegado.")
        fid = facturacion.rectificar(conn, factura_id, datos.motivo, s.persona_id, datos.fecha)
        return facturacion.factura_completa(conn, fid)

    # --- Fórmula de color (peluquería) ---

    @app.get("/api/clientes/{cliente_id}/formulas")
    def ver_formulas(cliente_id: int, s: Ses, conn: Conn):
        modulo("formula_color")
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"formulas": formulas.de_cliente(conn, cliente_id)}

    @app.post("/api/clientes/{cliente_id}/formulas", status_code=201)
    def nueva_formula(cliente_id: int, datos: FormulaNueva, s: Ses, conn: Conn):
        modulo("formula_color")
        with db.transaccion(conn):
            formula_id = formulas.registrar(conn, cliente_id, s.persona_id, **datos.model_dump())
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": formula_id}

    # --- Stock ---

    @app.get("/api/stock")
    def ver_stock(s: Ses, conn: Conn):
        modulo("stock")
        return {
            "productos": _filas(conn.execute(
                "SELECT id, nombre, precio_cent, stock, stock_minimo, stock <= stock_minimo AND stock_minimo > 0"
                " AS bajo FROM producto WHERE activo = 1 ORDER BY nombre")),
            "bajo_minimo": stock.bajo_minimo(conn),
        }

    @app.get("/api/stock/{producto_id}/movimientos")
    def ver_movimientos(producto_id: int, s: Ses, conn: Conn):
        modulo("stock")
        return {"movimientos": stock.movimientos(conn, producto_id)}

    @app.post("/api/stock/{producto_id}/entrada", status_code=201)
    def entrada_stock(producto_id: int, datos: EntradaStock, s: Ses, conn: Conn):
        modulo("stock")
        gestion(s)
        return {"stock": stock.entrada(conn, producto_id, datos.cantidad, s.persona_id, datos.nota)}

    @app.post("/api/stock/{producto_id}/ajuste", status_code=201)
    def ajuste_stock(producto_id: int, datos: AjusteStock, s: Ses, conn: Conn):
        modulo("stock")
        gestion(s)
        return {"diferencia": stock.ajuste(conn, producto_id, datos.contado, s.persona_id, datos.nota)}

    # --- Comisiones ---

    @app.get("/api/comisiones")
    def ver_comisiones(desde: str, hasta: str, s: Ses, conn: Conn):
        modulo("comisiones")
        # Lo que cobra cada persona es dato de nómina: admin ve a todos; el resto, solo lo suyo.
        solo = None if s.rol == "admin" else s.persona_id
        return {"desde": desde, "hasta": hasta, "comisiones": comisiones.calcular(conn, desde, hasta, solo),
                "sin_persona_cent": comisiones.sin_persona(conn, desde, hasta) if s.rol == "admin" else None}

    @app.get("/api/comisiones/{persona_id}")
    def ver_detalle_comisiones(persona_id: int, desde: str, hasta: str, s: Ses, conn: Conn):
        modulo("comisiones")
        if s.rol != "admin" and persona_id != s.persona_id:
            raise Prohibido("Cada persona ve solo sus comisiones; las de todos, dirección.")
        p = conn.execute("SELECT nombre FROM persona WHERE id = ?", (persona_id,)).fetchone()
        if p is None:
            raise NoEncontrado(f"No existe la persona {persona_id}.")
        resumen = comisiones.calcular(conn, desde, hasta, persona_id)
        return {"desde": desde, "hasta": hasta, "persona_id": persona_id, "persona": p["nombre"],
                "resumen": resumen[0] if resumen else None,
                "lineas": comisiones.detalle(conn, desde, hasta, persona_id)}

    # --- Archivos de la ficha (fotos antes y después) ---

    def fotos_clinicas(perfil: perfiles.Perfil, s: Sesion) -> None:
        """En dental las fotos son clínicas (historia del paciente): solo profesionales y dirección."""
        if "odontograma" in perfil.modulos:
            clinico(s)

    @app.get("/api/clientes/{cliente_id}/archivos")
    def ver_archivos(cliente_id: int, s: Ses, conn: Conn):
        fotos_clinicas(modulo("fotos"), s)
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"archivos": archivos.de_cliente(conn, cliente_id)}

    @app.post("/api/clientes/{cliente_id}/archivos", status_code=201)
    def subir_archivo(cliente_id: int, datos: ArchivoNuevo, s: Ses, conn: Conn):
        perfil = modulo("fotos")
        fotos_clinicas(perfil, s)
        _cliente_existe(conn, cliente_id)
        if (datos.tipo != "documento" and archivos.CONSENTIMIENTO_FOTOS in perfil.consentimientos
                and not consentimientos.vigente(conn, cliente_id, archivos.CONSENTIMIENTO_FOTOS)):
            raise Prohibido(f"Antes de hacer fotos, el cliente tiene que firmar «{archivos.CONSENTIMIENTO_FOTOS}».")
        with db.transaccion(conn):
            archivo_id = archivos.guardar(conn, carpeta(), cliente_id, datos.tipo, datos.contenido_base64,
                                          s.persona_id, zona=datos.zona, cita_id=datos.cita_id, nota=datos.nota)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": archivo_id}

    @app.get("/api/archivos/{archivo_id}")
    def bajar_archivo(archivo_id: int, s: Ses, conn: Conn):
        fotos_clinicas(modulo("fotos"), s)
        fila, datos = archivos.leer(conn, carpeta(), archivo_id)
        clientes.registrar_acceso(conn, s.persona_id, fila["cliente_id"], "ver")
        return Response(datos, media_type=fila["mime"],
                        headers={"Content-Disposition": f'inline; filename="archivo-{archivo_id}"'})

    # --- Notas de sesión (estética) ---

    @app.get("/api/clientes/{cliente_id}/notas")
    def ver_notas(cliente_id: int, s: Ses, conn: Conn):
        modulo("notas_sesion")
        clinico(s)  # como el odontograma: profesionales y dirección (recepción no: pueden llevar datos de salud)
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"notas": sesiones.de_cliente(conn, cliente_id),
                "citas": sesiones.citas_para_nota(conn, cliente_id, _ahora()[:10] + "T23:59")}

    @app.post("/api/clientes/{cliente_id}/notas", status_code=201)
    def nueva_nota(cliente_id: int, datos: NotaNueva, s: Ses, conn: Conn):
        modulo("notas_sesion")
        clinico(s)
        if datos.cita_id is not None:
            inicio = conn.execute("SELECT inicio FROM cita WHERE id = ?", (datos.cita_id,)).fetchone()
            if inicio and inicio["inicio"][:10] > _ahora()[:10]:
                raise DatoNoValido("Esa cita todavía no ha llegado: la nota se escribe el día de la sesión.")
        with db.transaccion(conn):
            if datos.dolor is not None and "escala_dolor" not in con_perfil().modulos:
                raise DatoNoValido("La escala de dolor no está activa en este sector.")
            nota_id = sesiones.escribir(conn, cliente_id, s.persona_id, datos.texto, cita_id=datos.cita_id,
                                        zona=datos.zona, ajustes=datos.ajustes, corrige_id=datos.corrige_id,
                                        momento=datetime.fromisoformat(_ahora()), dolor=datos.dolor)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": nota_id, "notas": sesiones.de_cliente(conn, cliente_id)}

    # --- Notas confidenciales (psicología, PS1): solo las lee quien las escribe ---

    def confidencial_propio(s: Sesion, conn: sqlite3.Connection) -> None:
        modulo("notas_confidenciales")
        if not confidencial.puede_escribir(conn, s.persona_id):
            raise Prohibido("Las notas confidenciales solo las ve el profesional que las escribe: ni dirección ni"
                            " recepción.")

    @app.get("/api/clientes/{cliente_id}/confidenciales")
    def ver_confidenciales(cliente_id: int, s: Ses, conn: Conn):
        confidencial_propio(s, conn)
        _cliente_existe(conn, cliente_id)
        with db.transaccion(conn):
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
            datos = confidencial.mias(conn, cliente_id, s.persona_id)
        return {**datos, "citas": sesiones.citas_para_nota(conn, cliente_id, _ahora()[:10] + "T23:59")}

    @app.get("/api/confidenciales/{nota_id}")
    def ver_confidencial(nota_id: int, s: Ses, conn: Conn):
        confidencial_propio(s, conn)
        autora = confidencial.autora(conn, nota_id)
        if autora is None:
            raise NoEncontrado("No existe esa nota.")
        if autora != s.persona_id:
            raise Prohibido("Esta nota confidencial es de otro profesional: solo la lee quien la escribe.")
        nota = confidencial.una(conn, nota_id, s.persona_id)
        clientes.registrar_acceso(conn, s.persona_id, nota["cliente_id"], "ver")
        return nota

    @app.post("/api/clientes/{cliente_id}/confidenciales", status_code=201)
    def nueva_confidencial(cliente_id: int, datos: NotaConfidencialNueva, s: Ses, conn: Conn):
        confidencial_propio(s, conn)
        if datos.cita_id is not None:
            inicio = conn.execute("SELECT inicio FROM cita WHERE id = ?", (datos.cita_id,)).fetchone()
            if inicio and inicio["inicio"][:10] > _ahora()[:10]:
                raise DatoNoValido("Esa cita todavía no ha llegado: la nota se escribe el día de la sesión.")
        with db.transaccion(conn):
            nota_id = confidencial.escribir(conn, cliente_id, s.persona_id, datos.texto, cita_id=datos.cita_id,
                                            corrige_id=datos.corrige_id, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": nota_id, **confidencial.mias(conn, cliente_id, s.persona_id)}

    # --- Historia clínica común (fisio; después psicología y nutrición) ---

    @app.get("/api/clientes/{cliente_id}/historia")
    def ver_historia(cliente_id: int, s: Ses, conn: Conn):
        perfil = modulo("historia_clinica")
        clinico(s)  # datos de salud: profesionales y dirección; recepción solo ve los avisos en la cita
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"actual": historia.actual(conn, cliente_id), "versiones": historia.versiones(conn, cliente_id),
                "campos": [{"clave": c, "etiqueta": e, "maximo": m} for c, e, m in historia.CAMPOS],
                "dolor": historia.evolucion_dolor(conn, cliente_id) if "escala_dolor" in perfil.modulos else None}

    @app.post("/api/clientes/{cliente_id}/historia", status_code=201)
    def guardar_historia(cliente_id: int, datos: HistoriaNueva, s: Ses, conn: Conn):
        modulo("historia_clinica")
        clinico(s)
        with db.transaccion(conn):
            hid = historia.guardar(conn, cliente_id, s.persona_id, datos.model_dump(exclude={"version_vista"}),
                                   momento=datetime.fromisoformat(_ahora()), version_vista=datos.version_vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": hid, "actual": historia.actual(conn, cliente_id)}

    # --- Ejercicios (fisio): biblioteca del centro y planes para casa ---

    @app.get("/api/ejercicios")
    def ver_ejercicios(s: Ses, conn: Conn, todos: bool = False):
        modulo("ejercicios")
        clinico(s)
        return {"ejercicios": ejercicios.biblioteca(conn, todos=todos)}

    @app.post("/api/ejercicios", status_code=201)
    def crear_ejercicio(datos: EjercicioDatos, s: Ses, conn: Conn):
        modulo("ejercicios")
        clinico(s)
        with db.transaccion(conn):
            eid = ejercicios.crear(conn, datos.nombre or "", datos.descripcion or "", s.persona_id, zona=datos.zona,
                                   series=datos.series, repeticiones=datos.repeticiones,
                                   momento=datetime.fromisoformat(_ahora()))
        return {"id": eid}

    @app.patch("/api/ejercicios/{ejercicio_id}")
    def cambiar_ejercicio(ejercicio_id: int, datos: EjercicioDatos, s: Ses, conn: Conn):
        modulo("ejercicios")
        clinico(s)
        with db.transaccion(conn):
            ejercicios.cambiar(conn, ejercicio_id, **datos.model_dump(exclude_unset=True))
        return {"ok": True}

    @app.put("/api/ejercicios/{ejercicio_id}/imagen")
    def poner_imagen_ejercicio(ejercicio_id: int, datos: ImagenEjercicio, s: Ses, conn: Conn):
        modulo("ejercicios")
        clinico(s)
        with db.transaccion(conn):
            ejercicios.poner_imagen(conn, carpeta(), ejercicio_id, datos.contenido_base64)
        return {"ok": True}

    @app.delete("/api/ejercicios/{ejercicio_id}/imagen")
    def quitar_imagen_ejercicio(ejercicio_id: int, s: Ses, conn: Conn):
        modulo("ejercicios")
        clinico(s)
        with db.transaccion(conn):
            ejercicios.poner_imagen(conn, carpeta_archivos, ejercicio_id, None)
        return {"ok": True}

    @app.get("/api/ejercicios/{ejercicio_id}/imagen")
    def ver_imagen_ejercicio(ejercicio_id: int, s: Ses, conn: Conn):
        modulo("ejercicios")
        clinico(s)
        mime, contenido = ejercicios.imagen(conn, carpeta_archivos, ejercicio_id)
        return Response(contenido, media_type=mime, headers={"Cache-Control": "no-store"})

    @app.get("/api/planes-ejercicios/{plan_id}/imagenes/{orden}")
    def ver_imagen_plan(plan_id: int, orden: int, s: Ses, conn: Conn):
        """La imagen de un ejercicio tal como se entregó en el plan (para la hoja impresa)."""
        modulo("ejercicios")
        clinico(s)
        mime, contenido = ejercicios.imagen_de_plan(conn, carpeta_archivos, plan_id, orden)
        return Response(contenido, media_type=mime, headers={"Cache-Control": "no-store"})

    @app.get("/api/clientes/{cliente_id}/ejercicios")
    def ver_planes_ejercicios(cliente_id: int, s: Ses, conn: Conn):
        modulo("ejercicios")
        clinico(s)
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        centro = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
        return {"planes": [{**p, "whatsapp": ejercicios.texto_whatsapp(p, centro)}
                           for p in ejercicios.de_cliente(conn, cliente_id)]}

    @app.post("/api/clientes/{cliente_id}/ejercicios", status_code=201)
    def entregar_plan_ejercicios(cliente_id: int, datos: PlanEjerciciosNuevo, s: Ses, conn: Conn):
        modulo("ejercicios")
        clinico(s)
        with db.transaccion(conn):
            pid = ejercicios.entregar(conn, cliente_id, s.persona_id, datos.titulo,
                                      [x.model_dump() for x in datos.lineas], indicaciones=datos.indicaciones,
                                      momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": pid}

    @app.get("/api/planes-ejercicios/{plan_id}/documento")
    def documento_plan_ejercicios(plan_id: int, s: Ses, conn: Conn):
        """El plan para imprimir y el texto para WhatsApp (lo abre la persona: nada se envía solo)."""
        modulo("ejercicios")
        clinico(s)
        datos = ejercicios.plan(conn, plan_id)
        clientes.registrar_acceso(conn, s.persona_id, datos["cliente_id"], "ver")
        centro = dict(conn.execute("SELECT nombre, direccion, telefono FROM centro").fetchone())
        return {**datos, "centro": centro, "whatsapp": ejercicios.texto_whatsapp(datos, centro["nombre"])}

    # --- Tareas para el paciente (psicología, PS3): plantillas del centro y tareas entregadas ---

    @app.get("/api/tareas/plantillas")
    def ver_plantillas_tareas(s: Ses, conn: Conn, todas: bool = False):
        modulo("tareas")
        clinico(s)
        return {"plantillas": tareas.plantillas(conn, todas=todas)}

    @app.post("/api/tareas/plantillas", status_code=201)
    def crear_plantilla_tarea(datos: TareaPlantillaDatos, s: Ses, conn: Conn):
        modulo("tareas")
        clinico(s)
        with db.transaccion(conn):
            pid = tareas.crear_plantilla(conn, datos.titulo or "", datos.instrucciones or "", s.persona_id,
                                         momento=datetime.fromisoformat(_ahora()))
        return {"id": pid}

    @app.patch("/api/tareas/plantillas/{plantilla_id}")
    def cambiar_plantilla_tarea(plantilla_id: int, datos: TareaPlantillaDatos, s: Ses, conn: Conn):
        modulo("tareas")
        clinico(s)
        with db.transaccion(conn):
            tareas.cambiar_plantilla(conn, plantilla_id, **datos.model_dump(exclude_none=True))
        return {"plantillas": tareas.plantillas(conn, todas=True)}

    @app.get("/api/clientes/{cliente_id}/tareas")
    def ver_tareas(cliente_id: int, s: Ses, conn: Conn):
        modulo("tareas")
        clinico(s)
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        centro = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
        return {"tareas": [{**t, "whatsapp": tareas.texto_whatsapp(t, centro)}
                           for t in tareas.de_cliente(conn, cliente_id)]}

    @app.post("/api/clientes/{cliente_id}/tareas", status_code=201)
    def entregar_tarea(cliente_id: int, datos: TareaNueva, s: Ses, conn: Conn):
        modulo("tareas")
        clinico(s)
        with db.transaccion(conn):
            tid = tareas.entregar(conn, cliente_id, s.persona_id, titulo=datos.titulo,
                                  instrucciones=datos.instrucciones, plantilla_id=datos.plantilla_id,
                                  para_cuando=datos.para_cuando, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": tid}

    @app.get("/api/tareas/{tarea_id}/documento")
    def documento_tarea(tarea_id: int, s: Ses, conn: Conn):
        """La tarea para imprimir y el texto para WhatsApp (lo abre la persona: nada se envía solo)."""
        modulo("tareas")
        clinico(s)
        datos = tareas.una(conn, tarea_id)
        clientes.registrar_acceso(conn, s.persona_id, datos["cliente_id"], "ver")
        centro = dict(conn.execute("SELECT nombre, direccion, telefono FROM centro").fetchone())
        return {**datos, "centro": centro, "whatsapp": tareas.texto_whatsapp(datos, centro["nombre"])}

    # --- Próxima revisión (NU4): la ven y la apuntan todos (recepción da la cita); no lleva datos de salud ---

    @app.get("/api/clientes/{cliente_id}/revision")
    def ver_revision(cliente_id: int, s: Ses, conn: Conn):
        modulo("revisiones")
        _cliente_existe(conn, cliente_id)
        return {"revision": revisiones.actual(conn, cliente_id), "semanas": list(revisiones.SEMANAS)}

    @app.post("/api/clientes/{cliente_id}/revision", status_code=201)
    def apuntar_revision(cliente_id: int, datos: RevisionNueva, s: Ses, conn: Conn):
        modulo("revisiones")
        _cliente_existe(conn, cliente_id)
        ahora = datetime.fromisoformat(_ahora())
        para_dia = datos.para_dia
        if datos.semanas is not None:
            if para_dia:
                raise DatoNoValido("Di la fecha o las semanas, no las dos.")
            para_dia = (ahora.date() + timedelta(weeks=datos.semanas)).isoformat()
        with db.transaccion(conn):
            rid = revisiones.apuntar(conn, cliente_id, s.persona_id, para_dia, con_persona_id=datos.con_persona_id,
                                     nota=datos.nota, momento=ahora)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": rid, "revision": revisiones.actual(conn, cliente_id), "semanas": list(revisiones.SEMANAS)}

    # --- Veterinaria (V1, VE1 y VE2): animales de cada cliente, peso, historia y cartilla ---
    # Los datos del animal y su cartilla los ve todo el equipo (recepción da de alta y avisa al dueño); el peso,
    # las dosis y la historia los apuntan profesionales y dirección. Todo deja rastro en los accesos del dueño.

    def _animal_de(conn: sqlite3.Connection, animal_id: int) -> int:
        f = conn.execute("SELECT cliente_id FROM animal WHERE id = ?", (animal_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe el animal {animal_id}.")
        return f["cliente_id"]

    def _hoy() -> date:
        return datetime.fromisoformat(_ahora()).date()

    def _animal_completo(conn: sqlite3.Connection, animal_id: int) -> dict:
        hoy = _hoy()
        citas = _filas(conn.execute(
            "SELECT ci.id, ci.inicio, ci.estado, se.nombre AS servicio, pe.nombre AS persona FROM cita ci"
            " JOIN servicio se ON se.id = ci.servicio_id JOIN persona pe ON pe.id = ci.persona_id"
            " WHERE ci.animal_id = ? AND ci.estado != 'anulada' ORDER BY ci.inicio DESC LIMIT 100", (animal_id,)))
        return {"animal": animales.ficha(conn, animal_id, hoy), "pesos": animales.pesos(conn, animal_id),
                "cartilla": animales.cartilla(conn, animal_id, hoy), "citas": citas,
                "alertas": animales.alertas(conn, [animal_id]).get(animal_id, []),
                "especies": animales.ESPECIES, "bajas": animales.BAJAS}

    @app.get("/api/clientes/{cliente_id}/animales")
    def ver_animales(cliente_id: int, s: Ses, conn: Conn):
        modulo("animales")
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"animales": animales.de_cliente(conn, cliente_id, _hoy()), "especies": animales.ESPECIES,
                "bajas": animales.BAJAS}

    @app.post("/api/clientes/{cliente_id}/animales", status_code=201)
    def nuevo_animal(cliente_id: int, datos: AnimalDatos, s: Ses, conn: Conn):
        modulo("animales")
        if datos.peso_kg is not None:
            clinico(s)  # el peso lo apunta quien pesa; recepción da de alta sin peso
        with db.transaccion(conn):
            aid = animales.crear(conn, cliente_id,
                                 datos.model_dump(exclude_unset=True, exclude={"baja", "huella_vista"}),
                                 persona_id=s.persona_id, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": aid, "animales": animales.de_cliente(conn, cliente_id, _hoy())}

    @app.get("/api/animales/{animal_id}")
    def ver_animal(animal_id: int, s: Ses, conn: Conn):
        modulo("animales")
        cliente_id = _animal_de(conn, animal_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return _animal_completo(conn, animal_id)

    @app.patch("/api/animales/{animal_id}")
    def cambiar_animal(animal_id: int, datos: AnimalDatos, s: Ses, conn: Conn):
        modulo("animales")
        cliente_id = _animal_de(conn, animal_id)
        cambios = datos.model_dump(exclude_unset=True)
        if "peso_kg" in cambios:
            raise DatoNoValido("El peso se apunta con «Apuntar peso»: así queda su evolución.")
        with db.transaccion(conn):
            animales.cambiar(conn, animal_id, cambios, hoy=_hoy())
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        r = _animal_completo(conn, animal_id)
        # De baja con citas por venir: no se anulan solas (puede ser un error), pero se dice cuáles quedan (D6).
        r["citas_pendientes"] = [dict(f) for f in conn.execute(
            "SELECT id, inicio FROM cita WHERE animal_id = ? AND estado = 'pendiente' AND inicio >= ? ORDER BY inicio",
            (animal_id, _ahora()))] if cambios.get("baja") else []
        return r

    @app.post("/api/animales/{animal_id}/pesos", status_code=201)
    def nuevo_peso(animal_id: int, datos: PesoNuevo, s: Ses, conn: Conn):
        modulo("animales")
        clinico(s)
        cliente_id = _animal_de(conn, animal_id)
        with db.transaccion(conn):
            pid = animales.pesar(conn, animal_id, s.persona_id, datos.peso_kg, fecha=datos.fecha, nota=datos.nota,
                                 cita_id=datos.cita_id, corrige_id=datos.corrige_id,
                                 momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": pid, **_animal_completo(conn, animal_id)}

    @app.post("/api/animales/{animal_id}/dosis", status_code=201)
    def nueva_dosis(animal_id: int, datos: DosisNueva, s: Ses, conn: Conn):
        modulo("cartilla")
        clinico(s)
        cliente_id = _animal_de(conn, animal_id)
        with db.transaccion(conn):
            did = animales.aplicar(conn, animal_id, datos.pauta_id, s.persona_id,
                                   momento=datetime.fromisoformat(_ahora()),
                                   **datos.model_dump(exclude={"pauta_id"}))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": did, **_animal_completo(conn, animal_id)}

    @app.post("/api/dosis/{dosis_id}/avisado")
    def dosis_avisada(dosis_id: int, s: Ses, conn: Conn):
        """Apunta que se ha abierto el WhatsApp al dueño para la próxima dosis (lo manda la persona)."""
        modulo("cartilla")
        with db.transaccion(conn):
            animales.marcar_avisado(conn, dosis_id, s.persona_id, momento=datetime.fromisoformat(_ahora()))
        return {"ok": True}

    @app.get("/api/pautas")
    def ver_pautas(s: Ses, conn: Conn, todas: bool = False):
        perfil = modulo("cartilla")
        return {"pautas": animales.pautas(conn, todas=todas), "tipos": animales.TIPOS_DOSIS,
                "especies": animales.ESPECIES, "nota": perfil.nota_pautas}

    @app.post("/api/pautas", status_code=201)
    def nueva_pauta(datos: PautaDatos, s: Ses, conn: Conn):
        modulo("cartilla")
        if s.rol != "admin":
            raise Prohibido("Las pautas de la cartilla las cambia quien dirige la clínica.")
        if None in (datos.nombre, datos.tipo, datos.especies, datos.intervalo_dias):
            raise DatoNoValido("Pon el nombre, el tipo, las especies y cada cuántos días.")
        with db.transaccion(conn):
            pid = animales.crear_pauta(conn, datos.nombre, datos.tipo, datos.especies, datos.intervalo_dias)
        return {"id": pid, "pautas": animales.pautas(conn, todas=True)}

    @app.patch("/api/pautas/{pauta_id}")
    def cambiar_pauta(pauta_id: int, datos: PautaDatos, s: Ses, conn: Conn):
        modulo("cartilla")
        if s.rol != "admin":
            raise Prohibido("Las pautas de la cartilla las cambia quien dirige la clínica.")
        with db.transaccion(conn):
            animales.cambiar_pauta(conn, pauta_id, **datos.model_dump(exclude_unset=True))
        return {"pautas": animales.pautas(conn, todas=True)}

    @app.get("/api/animales/{animal_id}/historia")
    def ver_historia_animal(animal_id: int, s: Ses, conn: Conn):
        modulo("animales")
        clinico(s)  # historia clínica: profesionales y dirección; recepción ve los avisos en la cita
        cliente_id = _animal_de(conn, animal_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"actual": historia.actual(conn, animal_id, animal=True),
                "versiones": historia.versiones(conn, animal_id, animal=True),
                "campos": [{"clave": c, "etiqueta": e, "maximo": m} for c, e, m in historia.CAMPOS], "dolor": None}

    @app.post("/api/animales/{animal_id}/historia", status_code=201)
    def guardar_historia_animal(animal_id: int, datos: HistoriaNueva, s: Ses, conn: Conn):
        modulo("animales")
        clinico(s)
        cliente_id = _animal_de(conn, animal_id)
        with db.transaccion(conn):
            hid = historia.guardar(conn, animal_id, s.persona_id, datos.model_dump(exclude={"version_vista"}),
                                   momento=datetime.fromisoformat(_ahora()), animal=True,
                                   version_vista=datos.version_vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": hid, "actual": historia.actual(conn, animal_id, animal=True)}

    # --- Nutrición (NU1 y NU2): mediciones con IMC y objetivo, y planes de dieta con menú semanal ---

    @app.get("/api/clientes/{cliente_id}/mediciones")
    def ver_mediciones(cliente_id: int, s: Ses, conn: Conn):
        modulo("mediciones")
        clinico(s)  # datos de salud: profesionales y dirección
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return nutricion.evolucion(conn, cliente_id)

    @app.post("/api/clientes/{cliente_id}/mediciones", status_code=201)
    def nueva_medicion(cliente_id: int, datos: MedicionNueva, s: Ses, conn: Conn):
        modulo("mediciones")
        clinico(s)
        medidas = datos.model_dump(exclude={"fecha", "cita_id", "corrige_id", "nota"})
        with db.transaccion(conn):
            mid = nutricion.medir(conn, cliente_id, s.persona_id, medidas, fecha=datos.fecha,
                                  cita_id=datos.cita_id, nota=datos.nota, corrige_id=datos.corrige_id,
                                  momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": mid, **nutricion.evolucion(conn, cliente_id)}

    @app.post("/api/clientes/{cliente_id}/objetivo", status_code=201)
    def nuevo_objetivo(cliente_id: int, datos: ObjetivoNutricion, s: Ses, conn: Conn):
        modulo("mediciones")
        clinico(s)
        with db.transaccion(conn):
            oid = nutricion.poner_objetivo(conn, cliente_id, s.persona_id, momento=datetime.fromisoformat(_ahora()),
                                           **datos.model_dump())
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": oid, **nutricion.evolucion(conn, cliente_id)}

    @app.get("/api/dietas/plantillas")
    def ver_plantillas_dieta(s: Ses, conn: Conn, todas: bool = False):
        modulo("dietas")
        clinico(s)
        return {"plantillas": nutricion.plantillas(conn, todas=todas), "dias": nutricion.DIAS,
                "comidas": nutricion.COMIDAS}

    @app.post("/api/dietas/plantillas", status_code=201)
    def crear_plantilla_dieta(datos: DietaPlantillaDatos, s: Ses, conn: Conn):
        modulo("dietas")
        clinico(s)
        with db.transaccion(conn):
            pid = nutricion.crear_plantilla(conn, datos.titulo or "", datos.menu or {}, datos.indicaciones,
                                            s.persona_id, momento=datetime.fromisoformat(_ahora()))
        return {"id": pid}

    @app.patch("/api/dietas/plantillas/{plantilla_id}")
    def cambiar_plantilla_dieta(plantilla_id: int, datos: DietaPlantillaDatos, s: Ses, conn: Conn):
        modulo("dietas")
        clinico(s)
        with db.transaccion(conn):
            nutricion.cambiar_plantilla(conn, plantilla_id, **datos.model_dump(exclude_unset=True))
        return {"plantillas": nutricion.plantillas(conn, todas=True)}

    @app.get("/api/clientes/{cliente_id}/dietas")
    def ver_dietas(cliente_id: int, s: Ses, conn: Conn):
        modulo("dietas")
        clinico(s)
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        centro = conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]
        return {"planes": [{**p, "whatsapp": nutricion.texto_whatsapp(p, centro)}
                           for p in nutricion.de_cliente(conn, cliente_id)],
                "dias": nutricion.DIAS, "comidas": nutricion.COMIDAS}

    @app.post("/api/clientes/{cliente_id}/dietas", status_code=201)
    def entregar_dieta(cliente_id: int, datos: DietaNueva, s: Ses, conn: Conn):
        modulo("dietas")
        clinico(s)
        with db.transaccion(conn):
            pid = nutricion.entregar(conn, cliente_id, s.persona_id, datos.titulo, datos.menu,
                                     indicaciones=datos.indicaciones, plantilla_id=datos.plantilla_id,
                                     momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": pid}

    @app.get("/api/dietas/{plan_id}/documento")
    def documento_dieta(plan_id: int, s: Ses, conn: Conn):
        """El menú para imprimir y el texto para WhatsApp (lo abre la persona: nada se envía solo)."""
        modulo("dietas")
        clinico(s)
        datos = nutricion.plan(conn, plan_id)
        clientes.registrar_acceso(conn, s.persona_id, datos["cliente_id"], "ver")
        centro = dict(conn.execute("SELECT nombre, direccion, telefono FROM centro").fetchone())
        return {**datos, "centro": centro, "whatsapp": nutricion.texto_whatsapp(datos, centro["nombre"]),
                "dias": nutricion.DIAS, "comidas": nutricion.COMIDAS}

    # --- Videollamada (psicología, PS2): el enlace de la sala de cada profesional ---

    @app.get("/api/yo/videollamada")
    def ver_mi_videollamada(s: Ses, conn: Conn):
        modulo("videollamada")
        return {"enlace": videollamada.de_persona(conn, s.persona_id)}

    @app.put("/api/yo/videollamada")
    def cambiar_mi_videollamada(datos: Videollamada, s: Ses, conn: Conn):
        modulo("videollamada")
        if s.rol != "profesional":
            raise Prohibido("Cada profesional pone su enlace; dirección lo cambia en Gestión › Equipo.")
        with db.transaccion(conn):
            enlace = videollamada.cambiar(conn, s.persona_id, datos.enlace)
        return {"enlace": enlace}

    # --- Consentimientos ---

    @app.get("/api/consentimientos/plantillas")
    def ver_plantillas(s: Ses, conn: Conn, cliente_id: int | None = None):
        perfil = modulo("consentimientos")
        nacido = conn.execute("SELECT fecha_nacimiento FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
        anos = consentimientos.edad(nacido["fecha_nacimiento"], date.fromisoformat(_ahora()[:10])) if nacido else None
        disponibles = gestion_mod.plantillas(conn, perfil)
        todas = {d["nombre"] for d in gestion_mod.plantillas(conn, perfil, todas=True)}
        return {"plantillas": disponibles, "firman_otros": anos is not None and anos < consentimientos.EDAD_PROPIA,
                "sin_texto": [n for n in perfil.consentimientos if n not in todas],
                "aviso": consentimientos.AVISO_BORRADOR}

    @app.get("/api/clientes/{cliente_id}/consentimientos")
    def ver_consentimientos(cliente_id: int, s: Ses, conn: Conn):
        modulo("consentimientos")
        sin_mecanico(s)  # L3: lo firmado lleva el nombre y el documento del cliente
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"consentimientos": consentimientos.de_cliente(conn, cliente_id)}

    @app.post("/api/clientes/{cliente_id}/consentimientos", status_code=201)
    def firmar(cliente_id: int, datos: Firma, s: Ses, conn: Conn):
        perfil = modulo("consentimientos")
        sin_mecanico(s)
        with db.transaccion(conn):
            cid = consentimientos.firmar(
                conn, cliente_id, datos.plantilla, datos.firma_png_base64 or "", s.persona_id,
                perfil.consentimientos, explicacion=datos.explicacion,
                disponibles_centro=gestion_mod.plantillas(conn, perfil),
                firmantes=[f.model_dump() for f in datos.firmantes] if datos.firmantes else None,
                motivo_un_firmante=datos.motivo_un_firmante, momento=datetime.fromisoformat(_ahora()),
                cita_id=datos.cita_id, huella_vista=datos.huella_vista,
                cita_vista=datos.cita_vista.model_dump(exclude_unset=True) if datos.cita_vista else None)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return consentimientos.ver(conn, cid)

    @app.get("/api/consentimientos/{consentimiento_id}")
    def ver_consentimiento(consentimiento_id: int, s: Ses, conn: Conn):
        modulo("consentimientos")
        sin_mecanico(s)
        datos = consentimientos.ver(conn, consentimiento_id)
        clientes.registrar_acceso(conn, s.persona_id, datos["cliente_id"], "ver")
        return datos

    @app.post("/api/consentimientos/{consentimiento_id}/retirar", status_code=201)
    def retirar(consentimiento_id: int, datos: Revocacion, s: Ses, conn: Conn):
        modulo("consentimientos")
        gestion(s)
        with db.transaccion(conn):
            consentimientos.revocar(conn, consentimiento_id, s.persona_id, datos.motivo)
            cliente_id = conn.execute("SELECT cliente_id FROM consentimiento WHERE id = ?",
                                      (consentimiento_id,)).fetchone()["cliente_id"]
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"ok": True}

    # --- Avisos (se preparan; por correo solo salen si el centro ha encendido el envío real) ---

    @app.get("/api/avisos/config")
    def ver_config_avisos(s: Ses, conn: Conn):
        modulo("avisos")
        conf = correo.config(conn)
        if s.rol not in ROLES_GESTION:  # le basta saber si los correos salen; el servidor y el usuario, no
            conf |= dict.fromkeys(("remitente", "servidor", "puerto", "usuario"))
        return {"tipos": avisos.config(conn, taller="ordenes" in con_perfil().modulos,
                                        obras="obras" in con_perfil().modulos), "correo": conf,
                "aviso": ("El programa prepara los avisos; los de correo salen con el servidor del centro."
                          if conf["modo"] == "real" else "El programa prepara los avisos; no envía nada.")}

    @app.patch("/api/avisos/config/{tipo}")
    def cambiar_config_avisos(tipo: str, datos: AvisoConfig, s: Ses, conn: Conn):
        modulo("avisos")
        if s.rol != "admin":
            raise Prohibido("Los interruptores de avisos los cambia quien administra el centro.")
        with db.transaccion(conn):
            if datos.texto_del_programa:
                avisos.cambiar_texto(conn, tipo, None)
            elif datos.texto is not None:
                avisos.cambiar_texto(conn, tipo, datos.texto)
            if (tipo in avisos.TIPOS_TALLER and "ordenes" not in con_perfil().modulos) \
                    or (tipo in avisos.TIPOS_OBRA and "obras" not in con_perfil().modulos):
                raise NoEncontrado(f"No hay avisos de tipo «{tipo}».")
            avisos.cambiar_config(conn, tipo, activo=datos.activo, dias=datos.dias, enlace=datos.enlace,
                                  por_correo=datos.por_correo)
        return {"tipos": avisos.config(conn, taller="ordenes" in con_perfil().modulos,
                                        obras="obras" in con_perfil().modulos)}

    @app.post("/api/avisos/generar", status_code=201)
    def generar_avisos(s: Ses, conn: Conn, dia: str | None = None):
        modulo("avisos")
        gestion(s)
        d = _dia(dia)
        nuevos = avisos.generar(conn, d)
        correos = correo.enviar_automaticos(conn, d.isoformat())
        return {"dia": d.isoformat(), "nuevos": len(nuevos), "por_correo": len(correos),
                "avisos": avisos.del_dia(conn, d.isoformat())}

    @app.get("/api/avisos")
    def ver_avisos(s: Ses, conn: Conn, dia: str | None = None, estado: str | None = None):
        modulo("avisos")
        gestion(s)
        d = _dia(dia).isoformat()
        return {"dia": d, "avisos": avisos.del_dia(conn, d, estado)}

    @app.post("/api/avisos/{aviso_id}/estado")
    def marcar_aviso(aviso_id: int, datos: AvisoEstado, s: Ses, conn: Conn):
        modulo("avisos")
        gestion(s)
        avisos.marcar(conn, aviso_id, datos.estado)
        return {"ok": True}

    @app.post("/api/avisos/{aviso_id}/deshacer")
    def deshacer_aviso(aviso_id: int, s: Ses, conn: Conn):
        """Vuelve a «por mandar» un aviso marcado como hecho o descartado por error."""
        modulo("avisos")
        gestion(s)
        avisos.deshacer(conn, aviso_id)
        return {"ok": True}

    @app.post("/api/avisos/{aviso_id}/correo", status_code=201)
    def aviso_por_correo(aviso_id: int, s: Ses, conn: Conn):
        """Prueba: compone el correo y lo guarda en la bandeja. Real: lo manda con el servidor del centro."""
        modulo("avisos")
        gestion(s)
        modo = correo.config(conn)["modo"]
        return {"correo_id": correo.enviar_aviso(conn, aviso_id, s.persona_id), "modo": modo}

    def admin_correo(s: Sesion) -> None:
        modulo("avisos")
        if s.rol != "admin":
            raise Prohibido("El correo del centro lo cambia quien administra el centro.")

    @app.put("/api/correo")
    def cambiar_correo(datos: CorreoCentro, s: Ses, conn: Conn):
        admin_correo(s)
        correo.cambiar_remitente(conn, datos.remitente)
        return correo.config(conn)

    @app.put("/api/correo/servidor")
    def cambiar_servidor_correo(datos: ServidorCorreo, s: Ses, conn: Conn):
        """Servidor de salida del centro. Guardarlo vuelve al modo de prueba hasta que se pruebe."""
        admin_correo(s)
        correo.cambiar_servidor(conn, datos.servidor, datos.puerto, datos.seguridad, datos.usuario, datos.contrasena)
        return correo.config(conn)

    @app.post("/api/correo/probar", status_code=201)
    def probar_correo(s: Ses, conn: Conn):
        """Manda un correo de prueba a la dirección del centro con su servidor."""
        admin_correo(s)
        correo_id = correo.probar(conn, s.persona_id)
        return {"correo_id": correo_id, **correo.config(conn)}

    @app.put("/api/correo/modo")
    def cambiar_modo_correo(datos: ModoCorreo, s: Ses, conn: Conn):
        """Enciende o apaga el envío real (encenderlo pide una prueba que haya salido bien)."""
        admin_correo(s)
        correo.cambiar_modo(conn, datos.modo)
        return correo.config(conn)

    @app.get("/api/correo")
    def ver_bandeja(s: Ses, conn: Conn):
        modulo("avisos")
        gestion(s)
        return {**correo.config(conn), "correos": correo.bandeja(conn)}

    @app.get("/api/correo/{correo_id}")
    def ver_correo(correo_id: int, s: Ses, conn: Conn):
        """El mensaje entero (cabeceras y cuerpo), como se guardó."""
        modulo("avisos")
        gestion(s)
        return PlainTextResponse(correo.mensaje(conn, correo_id))

    # --- Odontograma (dental) ---

    def clinico(s: Sesion) -> None:
        if s.rol not in ROLES_CLINICOS:
            raise Prohibido("Esto lo hace un profesional o quien administra el centro.")

    @app.get("/api/odontograma/leyenda")
    def leyenda_odontograma(s: Ses):
        modulo("odontograma")
        return odontograma.leyenda()

    @app.get("/api/clientes/{cliente_id}/odontograma")
    def ver_odontograma(cliente_id: int, s: Ses, conn: Conn, pieza: int | None = None):
        modulo("odontograma")
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"piezas": {str(k): v for k, v in odontograma.actual(conn, cliente_id).items()},
                "historial": odontograma.historial(conn, cliente_id, pieza)}

    @app.post("/api/clientes/{cliente_id}/odontograma", status_code=201)
    def anotar_odontograma(cliente_id: int, datos: Anotacion, s: Ses, conn: Conn):
        modulo("odontograma")
        clinico(s)
        with db.transaccion(conn):
            anotacion = odontograma.anotar(conn, cliente_id, s.persona_id, datos.pieza, datos.estado,
                                           cara=datos.cara, nota=datos.nota)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": anotacion}

    # --- Plan de tratamiento y presupuesto (dental) ---

    def _plan_de(conn: sqlite3.Connection, plan_id: int) -> int:
        fila = conn.execute("SELECT cliente_id FROM plan_tratamiento WHERE id = ?", (plan_id,)).fetchone()
        if not fila:
            raise NoEncontrado(f"No existe el plan {plan_id}.")
        return fila["cliente_id"]

    def _plan_de_linea(conn: sqlite3.Connection, linea_id: int) -> int:
        fila = conn.execute("SELECT plan_id FROM plan_linea WHERE id = ?", (linea_id,)).fetchone()
        if not fila:
            raise NoEncontrado(f"No existe la línea {linea_id}.")
        return fila["plan_id"]

    @app.get("/api/clientes/{cliente_id}/planes")
    def ver_planes(cliente_id: int, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"planes": planes.de_cliente(conn, cliente_id)}

    @app.post("/api/clientes/{cliente_id}/planes", status_code=201)
    def nuevo_plan(cliente_id: int, datos: PlanNuevo, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        clinico(s)
        with db.transaccion(conn):
            plan_id = planes.crear(conn, cliente_id, s.persona_id, datos.titulo)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return planes.ver(conn, plan_id)

    @app.get("/api/planes/{plan_id}")
    def ver_plan(plan_id: int, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        clientes.registrar_acceso(conn, s.persona_id, _plan_de(conn, plan_id), "ver")
        return planes.ver(conn, plan_id)

    @app.post("/api/planes/{plan_id}/lineas", status_code=201)
    def nueva_linea(plan_id: int, datos: PlanLinea, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        clinico(s)
        with db.transaccion(conn):
            planes.anadir_linea(conn, plan_id, **datos.model_dump())
            clientes.registrar_acceso(conn, s.persona_id, _plan_de(conn, plan_id), "cambiar")
        return planes.ver(conn, plan_id)

    @app.delete("/api/planes/lineas/{linea_id}")
    def quitar_linea(linea_id: int, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        clinico(s)
        plan_id = _plan_de_linea(conn, linea_id)
        with db.transaccion(conn):
            planes.quitar_linea(conn, linea_id)
            clientes.registrar_acceso(conn, s.persona_id, _plan_de(conn, plan_id), "cambiar")
        return planes.ver(conn, plan_id)

    @app.post("/api/planes/{plan_id}/presentar", status_code=201)
    def presentar_plan(plan_id: int, datos: Presentar, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        cliente_id = _plan_de(conn, plan_id)
        with db.transaccion(conn):
            planes.presentar(conn, plan_id, s.persona_id, dia=datos.dia, validez_dias=datos.validez_dias,
                             huella_vista=datos.huella_vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return planes.ver(conn, plan_id)

    @app.post("/api/planes/{plan_id}/decidir", status_code=201)
    def decidir_plan(plan_id: int, datos: Decision, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        cliente_id = _plan_de(conn, plan_id)
        if datos.rechazar and datos.aceptadas:
            raise DatoNoValido("O se rechaza o se aceptan líneas, no las dos cosas.")
        with db.transaccion(conn):
            planes.decidir(conn, plan_id, s.persona_id, aceptadas=[] if datos.rechazar else datos.aceptadas)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return planes.ver(conn, plan_id)

    @app.post("/api/planes/{plan_id}/desde_odontograma", status_code=201)
    def plan_desde_odontograma(plan_id: int, s: Ses, conn: Conn):
        perfil = modulo("plan_tratamiento")
        clinico(s)
        cliente_id = _plan_de(conn, plan_id)
        propuestas = {k: v.model_dump() for k, v in perfil.hallazgo_tratamiento.items()}
        with db.transaccion(conn):
            anadidas = planes.desde_odontograma(conn, plan_id, propuestas)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"anadidas": anadidas, "plan": planes.ver(conn, plan_id)}

    @app.post("/api/planes/{plan_id}/aceptar_firmado", status_code=201)
    def plan_aceptar_firmado(plan_id: int, datos: AceptarFirmado, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        cliente_id = _plan_de(conn, plan_id)
        with db.transaccion(conn):
            planes.aceptar_firmado(conn, plan_id, s.persona_id, datos.aceptadas, datos.firma_png_base64,
                                   representante=datos.representante.model_dump() if datos.representante else None)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return planes.ver(conn, plan_id)

    @app.get("/api/planes/{plan_id}/documento")
    def plan_documento(plan_id: int, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        clientes.registrar_acceso(conn, s.persona_id, _plan_de(conn, plan_id), "ver")
        return planes.documento(conn, plan_id)

    @app.get("/api/clientes/{cliente_id}/tratamientos")
    def ver_tratamientos(cliente_id: int, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return planes.tratamientos(conn, cliente_id)

    @app.post("/api/planes/lineas/{linea_id}/hecha", status_code=201)
    def linea_hecha(linea_id: int, datos: Hecha, s: Ses, conn: Conn):
        modulo("plan_tratamiento")
        clinico(s)
        plan_id = _plan_de_linea(conn, linea_id)
        with db.transaccion(conn):
            planes.marcar_hecha(conn, linea_id, s.persona_id, cita_id=datos.cita_id,
                                estado_odontograma=datos.estado_odontograma)
            clientes.registrar_acceso(conn, s.persona_id, _plan_de(conn, plan_id), "cambiar")
        return planes.ver(conn, plan_id)

    # --- Gestión del centro (B2): solo dirección ---

    def direccion(s: Sesion) -> None:
        if s.rol != "admin":
            raise Prohibido("La gestión del centro es solo para dirección.")

    def cerrar_sesiones(persona_id: int, excepto: Sesion | None = None) -> None:
        """Tras una baja, un cambio de rol o de PIN, esa persona vuelve a entrar (salvo la sesión de quien lo hace)."""
        for token, ses in list(estado.sesiones.items()):
            if ses.persona_id == persona_id and ses is not excepto:
                estado.sesiones.pop(token, None)

    @app.get("/api/gestion")
    def ver_gestion(s: Ses, conn: Conn):
        perfil = con_perfil()
        direccion(s)
        return {
            "centro": dict(conn.execute("SELECT nombre, sector, nif, direccion, telefono FROM centro").fetchone()),
            "sala": perfil.sala.model_dump(),
            "modulos": perfil.modulos,
            "equipo": gestion_mod.equipo(conn),
            "servicios": gestion_mod.servicios(conn),
            "productos": gestion_mod.productos(conn),
            "salas": gestion_mod.salas(conn),
            "horario": gestion_mod.horario_centro(conn),
            "festivos": gestion_mod.festivos(conn),
            "nota_iva": perfil.nota_iva,
            "consentimientos": consentimientos_del_centro(),
        }

    @app.post("/api/gestion/personas", status_code=201)
    def alta_persona(datos: PersonaNueva, s: Ses, conn: Conn):
        direccion(s)
        return {"id": gestion_mod.alta_persona(conn, **datos.model_dump())}

    @app.patch("/api/gestion/personas/{persona_id}")
    def cambia_persona(persona_id: int, datos: PersonaCambio, s: Ses, conn: Conn):
        direccion(s)
        cambios = datos.model_dump(exclude_none=True)
        activa = cambios.pop("activa", None)
        rol_antes = conn.execute("SELECT rol FROM persona WHERE id = ?", (persona_id,)).fetchone()
        with db.transaccion(conn):
            gestion_mod.cambiar_persona(conn, persona_id, s.persona_id, **cambios)
            if activa is not None:
                gestion_mod.activar_persona(conn, persona_id, activa, s.persona_id)
        if activa is False or (rol_antes and "rol" in cambios and cambios["rol"] != rol_antes["rol"]):
            cerrar_sesiones(persona_id)
        return {"equipo": gestion_mod.equipo(conn)}

    @app.put("/api/gestion/personas/{persona_id}/videollamada")
    def cambia_videollamada(persona_id: int, datos: Videollamada, s: Ses, conn: Conn):
        modulo("videollamada")
        direccion(s)
        with db.transaccion(conn):
            videollamada.cambiar(conn, persona_id, datos.enlace)
        return {"equipo": gestion_mod.equipo(conn)}

    @app.post("/api/gestion/personas/{persona_id}/pin")
    def cambia_pin(persona_id: int, datos: PinNuevo, s: Ses, conn: Conn):
        direccion(s)
        gestion_mod.cambiar_pin(conn, persona_id, datos.pin)
        cerrar_sesiones(persona_id, excepto=s)
        _olvidar_fallos(f"persona:{persona_id}")  # con el PIN nuevo se entra ya, sin esperar al bloqueo del olvidado
        return {"ok": True}

    @app.put("/api/gestion/personas/{persona_id}/horario")
    def horario_de_persona(persona_id: int, datos: Semana, s: Ses, conn: Conn):
        direccion(s)
        fuera = gestion_mod.guardar_horario_persona(conn, persona_id, [t.model_dump() for t in datos.tramos])
        return {"horario": gestion_mod.horario_persona(conn, persona_id), "citas_fuera": fuera}

    @app.put("/api/gestion/horario")
    def horario_del_centro(datos: Semana, s: Ses, conn: Conn):
        direccion(s)
        fuera = gestion_mod.guardar_horario_centro(conn, [t.model_dump() for t in datos.tramos])
        return {"horario": gestion_mod.horario_centro(conn), "citas_fuera": fuera}

    @app.post("/api/gestion/festivos", status_code=201)
    def nuevo_festivo(datos: FestivoNuevo, s: Ses, conn: Conn):
        direccion(s)
        r = gestion_mod.anadir_festivo(conn, datos.desde, datos.hasta, datos.motivo, s.persona_id,
                                       persona_id=datos.persona_id)
        return {**r, "festivos": gestion_mod.festivos(conn)}

    @app.post("/api/gestion/festivos/quitar")
    def quita_festivo(datos: FestivoQuitar, s: Ses, conn: Conn):
        direccion(s)
        gestion_mod.quitar_festivo(conn, datos.ids)
        return {"festivos": gestion_mod.festivos(conn)}

    @app.post("/api/gestion/salas", status_code=201)
    def nueva_sala(datos: SalaNueva, s: Ses, conn: Conn):
        direccion(s)
        sin_quirofano(datos.quirofano)
        return {"id": gestion_mod.alta_sala(conn, datos.nombre, quirofano=datos.quirofano)}

    @app.patch("/api/gestion/salas/{sala_id}")
    def cambia_sala(sala_id: int, datos: SalaCambio, s: Ses, conn: Conn):
        direccion(s)
        sin_quirofano(datos.quirofano)
        gestion_mod.cambiar_sala(conn, sala_id, nombre=datos.nombre, activa=datos.activa, quirofano=datos.quirofano)
        return {"salas": gestion_mod.salas(conn)}

    @app.post("/api/gestion/servicios", status_code=201)
    def nuevo_servicio(datos: ServicioNuevo, s: Ses, conn: Conn):
        direccion(s)
        sin_quirofano(datos.quirofano)
        return {"id": gestion_mod.alta_servicio(conn, **datos.model_dump(),
                                                consentimientos_validos=consentimientos_del_centro(),
                                                con_ordenes="ordenes" in con_perfil().modulos)}

    @app.patch("/api/gestion/servicios/{servicio_id}")
    def cambia_servicio(servicio_id: int, datos: ServicioCambio, s: Ses, conn: Conn):
        direccion(s)
        sin_quirofano(datos.quirofano)
        gestion_mod.cambiar_servicio(conn, servicio_id, **datos.model_dump(exclude_none=True),
                                     consentimientos_validos=consentimientos_del_centro(),
                                     con_ordenes="ordenes" in con_perfil().modulos)
        return {"servicios": gestion_mod.servicios(conn)}

    @app.post("/api/gestion/productos", status_code=201)
    def nuevo_producto(datos: ProductoNuevo, s: Ses, conn: Conn):
        direccion(s)
        return {"id": gestion_mod.alta_producto(conn, datos.nombre, datos.precio_cent, datos.stock_minimo,
                                                s.persona_id, stock_inicial=datos.stock_inicial)}

    @app.patch("/api/gestion/productos/{producto_id}")
    def cambia_producto(producto_id: int, datos: ProductoCambio, s: Ses, conn: Conn):
        direccion(s)
        gestion_mod.cambiar_producto(conn, producto_id, **datos.model_dump(exclude_none=True))
        return {"productos": gestion_mod.productos(conn)}

    @app.get("/api/gestion/plantillas")
    def ver_plantillas_gestion(s: Ses, conn: Conn):
        perfil = modulo("consentimientos")
        direccion(s)
        return {"plantillas": gestion_mod.plantillas(conn, perfil, todas=True), "aviso": consentimientos.AVISO_BORRADOR}

    @app.put("/api/gestion/plantillas")
    def guarda_plantilla(datos: PlantillaEntrada, s: Ses, conn: Conn):
        perfil = modulo("consentimientos")
        direccion(s)
        r = gestion_mod.guardar_plantilla(conn, datos.nombre, datos.parrafos, datos.pide_explicacion, s.persona_id)
        return {**r, "plantillas": gestion_mod.plantillas(conn, perfil, todas=True)}

    @app.post("/api/gestion/plantillas/activar")
    def activa_plantilla(datos: PlantillaActivar, s: Ses, conn: Conn):
        perfil = modulo("consentimientos")
        direccion(s)
        gestion_mod.activar_plantilla(conn, perfil, datos.nombre, datos.activa, s.persona_id)
        return {"plantillas": gestion_mod.plantillas(conn, perfil, todas=True)}

    @app.post("/api/gestion/plantillas/restablecer")
    def restablece_plantilla(datos: PlantillaNombre, s: Ses, conn: Conn):
        perfil = modulo("consentimientos")
        direccion(s)
        gestion_mod.volver_a_la_del_programa(conn, datos.nombre)
        return {"plantillas": gestion_mod.plantillas(conn, perfil, todas=True)}

    # --- Copias de seguridad (C0): solo dirección ---

    @app.get("/api/copias")
    def ver_copias(s: Ses, conn: Conn):
        direccion(s)
        carpeta = copias.carpeta_de(conn)
        return {
            **copias.config(conn),
            "carpeta_en_uso": str(carpeta) if carpeta else None,
            "resumen": copias.resumen(conn),
            "copias": copias.listar(carpeta),
            "sugerencias": copias.sugerencias(),
        }

    @app.put("/api/copias/config")
    def config_copias(datos: CopiasConfig, s: Ses, conn: Conn):
        direccion(s)
        return copias.poner_config(conn, datos.carpeta, datos.dias)

    @app.post("/api/copias", status_code=201)
    def copia_ahora(s: Ses, conn: Conn):
        direccion(s)
        carpeta = copias.carpeta_de(conn)
        if carpeta is None:
            raise DatoNoValido("Elige primero la carpeta donde guardar las copias.")
        return copias.hacer(conn, carpeta, "manual", carpeta_archivos=carpeta_archivos, quien=s.nombre,
                            dias=copias.config(conn)["dias"], clave=cifrado.clave_de(conn))

    @app.get("/api/copias/clave")
    def clave_copias(s: Ses, conn: Conn):
        """La clave de las copias, para imprimirla. Solo dirección; queda apuntado en el registro de copias."""
        direccion(s)
        carpeta = copias.carpeta_de(conn)
        if carpeta and carpeta.is_dir():
            copias.apuntar(carpeta, f"Clave de las copias vista para imprimir · {s.nombre}")
        return {"clave": cifrado.texto_de(cifrado.clave_de(conn)),
                "aviso": "Imprímela y guárdala fuera del ordenador. Sin ella no se puede restaurar una copia cifrada."}

    @app.post("/api/copias/restaurar", status_code=201)
    def restaurar_copia(datos: Restaurar, s: Ses, conn: Conn):
        direccion(s)
        clave = cifrado.leer_texto(datos.clave) if datos.clave else None
        clave_centro = cifrado.clave_de(conn)
        r = copias.restaurar(conn, datos.nombre, carpeta_archivos, quien=s.nombre, clave=clave,
                             clave_centro=clave_centro)
        r["correo"] = correo.cifrar_contrasena_guardada(conn, clave)
        # La base es otra: el sector puede cambiar y las personas o sus PIN también. Todos vuelven a entrar.
        estado._perfil = None
        estado.sesiones.clear()
        estado.socios.clear()  # guardan un número de cliente que en la base restaurada puede ser de otra persona
        return r

    # --- Reformas (R1, RE10 y RE8): obras y banco de precios ---
    # Obras: el dueño y la oficina las dan de alta y las cambian; el jefe de obra ve todas (con cliente, teléfono y
    # dirección, que necesita para ir) y las mueve en el día a día (empezar, parar, seguir, terminar: `obras.PASOS`).
    # Ver una obra deja rastro en los accesos de la ficha del cliente. Banco de precios: solo el dueño y la oficina
    # (son importes; el jefe de obra no ve importes). Importarlo, solo el dueño (como toda importación, C1).

    def _obra_cliente(conn: sqlite3.Connection, obra_id: int) -> int:
        return obras.cliente_de(conn, obra_id)

    def _obra_completa(conn: sqlite3.Connection, obra_id: int, s: Sesion) -> dict:
        return {**obras.ficha(conn, obra_id, s.rol, _hoy()), "tipos": obras.TIPOS, "estados": obras.ESTADOS}

    @app.get("/api/obras")
    def ver_obras(s: Ses, conn: Conn, estado_obra: str = Query(default="abiertas", alias="estado"), q: str = ""):
        modulo("obras")
        return {"obras": obras.lista(conn, estado_obra or None, q[:60], _hoy()), "tipos": obras.TIPOS,
                "estados": obras.ESTADOS,
                # R5 (RE4): obras con desvío de coste, solo para el dueño y la oficina (el jefe de obra no ve costes)
                "desvios": coste_obra.con_desvio(conn) if s.rol in ROLES_GESTION else [],
                "jefes": _filas(conn.execute("SELECT id, nombre FROM persona WHERE activa = 1 AND rol = 'profesional'"
                                             " ORDER BY nombre"))}

    @app.get("/api/clientes/{cliente_id}/obras")
    def ver_obras_cliente(cliente_id: int, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"obras": obras.de_cliente(conn, cliente_id, _hoy()), "tipos": obras.TIPOS, "estados": obras.ESTADOS}

    @app.post("/api/clientes/{cliente_id}/obras", status_code=201)
    def nueva_obra(cliente_id: int, datos: ObraDatos, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        with db.transaccion(conn):
            oid = obras.crear(conn, cliente_id, datos.model_dump(exclude_unset=True, exclude={"huella_vista"}),
                              s.persona_id, hoy=_hoy(), momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": oid, **_obra_completa(conn, oid, s)}

    @app.get("/api/obras/{obra_id}")
    def ver_obra(obra_id: int, s: Ses, conn: Conn):
        modulo("obras")
        cliente_id = _obra_cliente(conn, obra_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return _obra_completa(conn, obra_id, s)

    @app.patch("/api/obras/{obra_id}")
    def cambiar_obra(obra_id: int, datos: ObraDatos, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        cliente_id = _obra_cliente(conn, obra_id)
        with db.transaccion(conn):
            obras.cambiar(conn, obra_id, datos.model_dump(exclude_unset=True, exclude={"huella_vista"}), hoy=_hoy(),
                          huella_vista=datos.huella_vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _obra_completa(conn, obra_id, s)

    @app.post("/api/obras/{obra_id}/estado", status_code=201)
    def estado_de_obra(obra_id: int, datos: EstadoObra, s: Ses, conn: Conn):
        modulo("obras")
        cliente_id = _obra_cliente(conn, obra_id)
        actual = conn.execute("SELECT estado FROM obra WHERE id = ?", (obra_id,)).fetchone()["estado"]
        if datos.estado in obras.PASOS.get(actual, {}) and datos.estado not in obras.pasos(actual, s.rol):
            raise Prohibido("Ese cambio de la obra lo hacen el dueño o la oficina.")
        with db.transaccion(conn):
            obras.cambiar_estado(conn, obra_id, datos.estado, s.persona_id, nota=datos.nota, fecha=datos.fecha,
                                 hoy=_hoy(), momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _obra_completa(conn, obra_id, s)

    def tarifas() -> None:
        """El banco de precios lo usan Reformas (R1) y, con el nombre de «Tarifas», Presupuestos (B1)."""
        if "presupuestos" not in con_perfil().modulos:
            modulo("obras")

    @app.get("/api/partidas")
    def ver_partidas(s: Ses, conn: Conn, q: str = "", capitulo: str | None = None, bajas: bool = False):
        tarifas()
        gestion(s)
        return {"partidas": banco_precios.lista(conn, q[:60], capitulo, con_bajas=bajas),
                "capitulos": banco_precios.capitulos(conn), "resumen": banco_precios.resumen(conn),
                "unidades": banco_precios.UNIDADES}

    @app.post("/api/partidas", status_code=201)
    def nueva_partida(datos: PartidaDatos, s: Ses, conn: Conn):
        tarifas()
        gestion(s)
        with db.transaccion(conn):
            d = datos.model_dump(exclude={"activa", "huella_vista"})
            if "presupuestos" in con_perfil().modulos and not (d["codigo"] or "").strip():
                d["codigo"] = banco_precios.codigo_libre(conn)  # B1: un autónomo no suele usar códigos
            pid = banco_precios.crear(conn, d,
                                      momento=datetime.fromisoformat(_ahora()))
        return banco_precios.ver(conn, pid)

    @app.patch("/api/partidas/{partida_id}")
    def cambiar_partida(partida_id: int, datos: PartidaDatos, s: Ses, conn: Conn):
        tarifas()
        gestion(s)
        with db.transaccion(conn):
            banco_precios.cambiar(conn, partida_id, datos.model_dump(exclude_unset=True, exclude={"huella_vista"}),
                                  momento=datetime.fromisoformat(_ahora()), huella_vista=datos.huella_vista)
        return banco_precios.ver(conn, partida_id)

    @app.get("/api/partidas.csv")
    def partidas_csv(s: Ses, conn: Conn):
        tarifas()
        gestion(s)
        return _csv(exportar.hoja_partidas(conn).decode("utf-8").lstrip("\ufeff"),
                    "tarifas.csv" if "presupuestos" in con_perfil().modulos else "banco-de-precios.csv")

    # --- Presupuestos para autónomos (B1 a B5, D-057) ---

    rutas_presupuestos.montar(app, Ses, Conn, modulo, gestion, lambda: _ahora(), estado.candado, estado.conn, redactor)
    rutas_gestion.montar(app, Ses, Conn, modulo, gestion, lambda: _ahora(), carpeta_archivos, lector)

    # --- Hostelería (HO1 a HO7 y HO12 a HO17): carta con alérgenos, coste por plato y registros de cocina ---

    def pin_para_fichar(conn: sqlite3.Connection, persona_id: int, pin: str, request: Request) -> None:
        try:
            persona_con_pin(conn, persona_id, pin, request)
        except NoAutorizado as e:  # un 401 cerraría la sesión de quien tiene la tablet abierta
            raise DatoNoValido(str(e)) from e

    rutas_hosteleria.montar(app, Ses, Conn, modulo, gestion, direccion, lambda: _ahora(), pin_para_fichar)

    # --- Reformas (R2, RE9): presupuesto de obra por capítulos, partidas y mediciones ---
    # Lo montan, lo presentan y recogen la firma el dueño y la oficina. El jefe de obra ve qué se hace (partidas y
    # mediciones del presupuesto aceptado) sin ningún importe. Todo deja rastro en los accesos de la ficha del cliente.

    def _vista_presupuesto_obra(conn: sqlite3.Connection, obra_id: int) -> dict:
        return presupuesto_obra.ver(conn, obra_id, _hoy())

    def _cambia_presupuesto_obra(conn: sqlite3.Connection, obra_id: int, s: Sesion, hacer) -> dict:
        with db.transaccion(conn):
            r = hacer()
            clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "cambiar")
        return {"id": r, **_vista_presupuesto_obra(conn, obra_id)} if isinstance(r, int) else \
            _vista_presupuesto_obra(conn, obra_id)

    @app.get("/api/obras/{obra_id}/presupuesto")
    def ver_presupuesto_obra(obra_id: int, s: Ses, conn: Conn):
        modulo("obras")
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "ver")
        if s.rol not in ROLES_GESTION:
            return presupuesto_obra.para_jefe(conn, obra_id)
        return _vista_presupuesto_obra(conn, obra_id)

    @app.post("/api/obras/{obra_id}/capitulos", status_code=201)
    def nuevo_capitulo_obra(obra_id: int, datos: CapituloObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        return _cambia_presupuesto_obra(conn, obra_id, s,
                                        lambda: presupuesto_obra.nuevo_capitulo(conn, obra_id, datos.nombre))

    @app.patch("/api/capitulos-obra/{capitulo_id}")
    def cambiar_capitulo_obra(capitulo_id: int, datos: CapituloObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = presupuesto_obra.obra_de_capitulo(conn, capitulo_id)
        return _cambia_presupuesto_obra(conn, obra_id, s, lambda: presupuesto_obra.cambiar_capitulo(
            conn, capitulo_id, datos.nombre, datos.mover))

    @app.delete("/api/capitulos-obra/{capitulo_id}")
    def quitar_capitulo_obra(capitulo_id: int, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = presupuesto_obra.obra_de_capitulo(conn, capitulo_id)
        return _cambia_presupuesto_obra(conn, obra_id, s,
                                        lambda: presupuesto_obra.quitar_capitulo(conn, capitulo_id))

    @app.post("/api/obras/{obra_id}/lineas", status_code=201)
    def nueva_linea_obra(obra_id: int, datos: LineaObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        return _cambia_presupuesto_obra(conn, obra_id, s, lambda: presupuesto_obra.anadir_linea(
            conn, obra_id, momento=datetime.fromisoformat(_ahora()),
            **datos.model_dump(exclude_unset=True, exclude={"huella_vista"})))

    @app.patch("/api/lineas-obra/{linea_id}")
    def cambiar_linea_obra(linea_id: int, datos: LineaObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = presupuesto_obra.obra_de_linea(conn, linea_id)
        cambios = datos.model_dump(exclude_unset=True, exclude={"partida_id", "codigo", "huella_vista"})
        return _cambia_presupuesto_obra(conn, obra_id, s,
                                        lambda: presupuesto_obra.cambiar_linea(conn, linea_id, cambios,
                                                                               datos.huella_vista))

    @app.delete("/api/lineas-obra/{linea_id}")
    def quitar_linea_obra(linea_id: int, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = presupuesto_obra.obra_de_linea(conn, linea_id)
        return _cambia_presupuesto_obra(conn, obra_id, s, lambda: presupuesto_obra.quitar_linea(conn, linea_id))

    @app.post("/api/lineas-obra/{linea_id}/mediciones", status_code=201)
    def nueva_medicion_obra(linea_id: int, datos: MedicionObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = presupuesto_obra.obra_de_linea(conn, linea_id)
        return _cambia_presupuesto_obra(conn, obra_id, s, lambda: presupuesto_obra.anadir_medicion(
            conn, linea_id, **datos.model_dump()))

    @app.delete("/api/mediciones-obra/{medicion_id}")
    def quitar_medicion_obra(medicion_id: int, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = presupuesto_obra.obra_de_medicion(conn, medicion_id)
        return _cambia_presupuesto_obra(conn, obra_id, s,
                                        lambda: presupuesto_obra.quitar_medicion(conn, medicion_id))

    @app.post("/api/obras/{obra_id}/presupuestos", status_code=201)
    def presentar_presupuesto_obra(obra_id: int, datos: PresupuestoObraNuevo, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        cliente_id = _obra_cliente(conn, obra_id)
        with db.transaccion(conn):
            pid = presupuesto_obra.presentar(conn, obra_id, s.persona_id, datos.tipo_iva_bp, datos.validez_dias,
                                             datos.motivo_iva, momento=datetime.fromisoformat(_ahora()),
                                             contrato=datos.contrato, huella_vista=datos.huella_vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": pid, "documento": presupuesto_obra.documento(conn, pid, _hoy()),
                **_vista_presupuesto_obra(conn, obra_id)}

    @app.post("/api/presupuestos-obra/{presupuesto_id}/aceptar")
    def aceptar_presupuesto_obra(presupuesto_id: int, datos: AceptarPresupuestoObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = presupuesto_obra.obra_de_presupuesto(conn, presupuesto_id)
        with db.transaccion(conn):
            presupuesto_obra.aceptar(conn, presupuesto_id, s.persona_id, datos.firma_png_base64, datos.firmante_nombre,
                                     datos.autorizado, datos.capitulos, momento=datetime.fromisoformat(_ahora()),
                                     empezar_antes=datos.empezar_antes)
            clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "cambiar")
        return {"documento": presupuesto_obra.documento(conn, presupuesto_id, _hoy()),
                **_vista_presupuesto_obra(conn, obra_id)}

    @app.post("/api/presupuestos-obra/{presupuesto_id}/rechazar")
    def rechazar_presupuesto_obra(presupuesto_id: int, datos: RechazarPresupuesto, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = presupuesto_obra.obra_de_presupuesto(conn, presupuesto_id)
        with db.transaccion(conn):
            presupuesto_obra.rechazar(conn, presupuesto_id, s.persona_id, datos.nota,
                                      momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "cambiar")
        return _vista_presupuesto_obra(conn, obra_id)

    @app.get("/api/presupuestos-obra/{presupuesto_id}/documento")
    def documento_presupuesto_obra(presupuesto_id: int, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = presupuesto_obra.obra_de_presupuesto(conn, presupuesto_id)
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "ver")
        return presupuesto_obra.documento(conn, presupuesto_id, _hoy())

    # --- Reformas (R3, RE2, RE11 y RE12): certificaciones a origen con su factura y sus cobros ---
    # Son facturas y cobros: solo el dueño y la oficina (el jefe de obra no ve importes de facturas ni cobros, R1).
    # Todo deja rastro en los accesos de la ficha del cliente.

    def _vista_certificaciones(conn: sqlite3.Connection, obra_id: int) -> dict:
        return certificacion_obra.ver(conn, obra_id, _hoy())

    @app.get("/api/obras/{obra_id}/certificaciones")
    def ver_certificaciones_obra(obra_id: int, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "ver")
        return _vista_certificaciones(conn, obra_id)

    @app.post("/api/obras/{obra_id}/certificaciones/calcular")
    def calcular_certificacion_obra(obra_id: int, datos: CertificacionObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        _obra_cliente(conn, obra_id)
        return certificacion_obra.calcular(conn, obra_id, datos.hasta, datos.origen, _hoy())

    @app.post("/api/obras/{obra_id}/certificaciones", status_code=201)
    def emitir_certificacion_obra(obra_id: int, datos: CertificacionObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        cliente_id = _obra_cliente(conn, obra_id)
        if datos.tipo_iva_bp is None:
            raise DatoNoValido("Elige el tipo de IVA de la factura (10 % o 21 %).")
        with db.transaccion(conn):
            cid = certificacion_obra.emitir(conn, obra_id, s.persona_id, datos.tipo_iva_bp, datos.hasta, datos.origen,
                                            datos.motivo_iva, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": cid, "documento": certificacion_obra.documento(conn, cid),
                **_vista_certificaciones(conn, obra_id)}

    @app.post("/api/obras/{obra_id}/inversion-sujeto-pasivo", status_code=201)
    def apuntar_inversion_obra(obra_id: int, datos: InversionObra, s: Ses, conn: Conn):
        """R6 (RE13): dueño y oficina apuntan si la obra va con inversión del sujeto pasivo. Vale para las
        certificaciones siguientes; lo ya emitido no cambia."""
        modulo("obras")
        gestion(s)
        cliente_id = _obra_cliente(conn, obra_id)
        with db.transaccion(conn):
            r = certificacion_obra.apuntar_isp(conn, obra_id, s.persona_id, datos.aplica, datos.relacion,
                                               datos.objeto, datos.comunicado_el, datos.forma, datos.nota,
                                               momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"avisos": r["avisos"], **_vista_certificaciones(conn, obra_id)}

    @app.get("/api/certificaciones-obra/{certificacion_id}")
    def documento_certificacion_obra(certificacion_id: int, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = certificacion_obra.obra_de(conn, certificacion_id)
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "ver")
        return certificacion_obra.documento(conn, certificacion_id)

    @app.post("/api/certificaciones-obra/{certificacion_id}/cobros", status_code=201)
    def cobrar_certificacion_obra(certificacion_id: int, datos: CobroCertificacion, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = certificacion_obra.obra_de(conn, certificacion_id)
        with db.transaccion(conn):
            visto.cobro(datos.ya_vista, certificacion_obra.documento(conn, certificacion_id)["cobrado_cent"])
            certificacion_obra.cobrar(conn, certificacion_id, s.persona_id,
                                      [caja.Pago(**p.model_dump()) for p in datos.pagos], datos.aviso_aceptado,
                                      datos.nota, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "cambiar")
        return certificacion_obra.documento(conn, certificacion_id)

    @app.post("/api/cobros-obra/{cobro_id}/anular")
    def anular_cobro_obra(cobro_id: int, datos: Anulacion, s: Ses, conn: Conn):
        """Repaso (15/12): un cobro apuntado por error se anula con el motivo, como un ticket (dueño y oficina)."""
        modulo("obras")
        gestion(s)
        with db.transaccion(conn):
            cid = certificacion_obra.anular_cobro(conn, cobro_id, s.persona_id, datos.motivo,
                                                  momento=datetime.fromisoformat(_ahora()))
            obra_id = certificacion_obra.obra_de(conn, cid)
            clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "cambiar")
        return certificacion_obra.documento(conn, cid)

    @app.post("/api/certificaciones-obra/{certificacion_id}/rectificar", status_code=201)
    def anular_certificacion_obra(certificacion_id: int, datos: Rectificacion, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = certificacion_obra.obra_de(conn, certificacion_id)
        with db.transaccion(conn):
            certificacion_obra.rectificar(conn, certificacion_id, datos.motivo, s.persona_id, datos.fecha,
                                          momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "cambiar")
        return {"documento": certificacion_obra.documento(conn, certificacion_id),
                **_vista_certificaciones(conn, obra_id)}

    # --- Reformas (R4, RE3): partes de trabajo diarios y pedidos a proveedores desde la obra ---
    # Partes: todo el equipo los ve, los hace y los cierra con la firma del cliente (el jefe de obra es quien suele
    # hacerlo; en el parte no hay importes). Anularlos, el dueño y la oficina. Pedidos: el jefe de obra pide y
    # recibe con el albarán, sin ver costes; la factura del proveedor y sus costes, el dueño y la oficina; anular, ellos
    # o quien lo pidió. Todo deja rastro en los accesos de la ficha del cliente.

    def _parte_de(conn: sqlite3.Connection, parte_id: int) -> int:
        return partes_obra.obra_de(conn, parte_id)

    def _vista_parte(conn: sqlite3.Connection, parte_id: int, s: Sesion, cambia: bool = False) -> dict:
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, _parte_de(conn, parte_id)),
                                  "cambiar" if cambia else "ver")
        return partes_obra.ver(conn, parte_id)

    @app.get("/api/obras/{obra_id}/partes")
    def ver_partes_obra(obra_id: int, s: Ses, conn: Conn):
        modulo("obras")
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "ver")
        return partes_obra.de_obra(conn, obra_id, _hoy())

    @app.post("/api/obras/{obra_id}/partes", status_code=201)
    def nuevo_parte_obra(obra_id: int, datos: ParteObra, s: Ses, conn: Conn):
        modulo("obras")
        cliente_id = _obra_cliente(conn, obra_id)
        with db.transaccion(conn):
            pid = partes_obra.crear(conn, obra_id, s.persona_id, datos.trabajo, datos.fecha, datos.incidencias,
                                    hoy=_hoy(), momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": pid, **partes_obra.ver(conn, pid)}

    @app.get("/api/partes-obra/{parte_id}")
    def ver_parte_obra(parte_id: int, s: Ses, conn: Conn):
        modulo("obras")
        return _vista_parte(conn, parte_id, s)

    @app.patch("/api/partes-obra/{parte_id}")
    def cambiar_parte_obra(parte_id: int, datos: ParteObra, s: Ses, conn: Conn):
        modulo("obras")
        with db.transaccion(conn):
            partes_obra.cambiar(conn, parte_id, datos.trabajo, datos.incidencias)
            return _vista_parte(conn, parte_id, s, True)

    @app.post("/api/partes-obra/{parte_id}/horas", status_code=201)
    def horas_parte_obra(parte_id: int, datos: HorasParte, s: Ses, conn: Conn):
        modulo("obras")
        with db.transaccion(conn):
            partes_obra.anadir_horas(conn, parte_id, datos.horas_dec, datos.persona_id, datos.operario, datos.linea_id,
                                     datos.nota)
            return _vista_parte(conn, parte_id, s, True)

    @app.delete("/api/partes-obra/horas/{horas_id}")
    def quitar_horas_parte_obra(horas_id: int, s: Ses, conn: Conn):
        modulo("obras")
        f = conn.execute("SELECT parte_id FROM obra_parte_horas WHERE id = ?", (horas_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existen esas horas ({horas_id}).")
        with db.transaccion(conn):
            partes_obra.quitar_horas(conn, horas_id)
            return _vista_parte(conn, f["parte_id"], s, True)

    @app.post("/api/partes-obra/{parte_id}/fotos", status_code=201)
    def foto_parte_obra(parte_id: int, datos: FotoParte, s: Ses, conn: Conn):
        modulo("obras")
        with db.transaccion(conn):
            partes_obra.anadir_foto(conn, carpeta(), parte_id, datos.contenido_base64, s.persona_id, datos.nota,
                                    momento=datetime.fromisoformat(_ahora()))
            return _vista_parte(conn, parte_id, s, True)

    @app.delete("/api/partes-obra/fotos/{foto_id}")
    def quitar_foto_parte_obra(foto_id: int, s: Ses, conn: Conn):
        modulo("obras")
        f = conn.execute("SELECT parte_id FROM obra_parte_foto WHERE id = ?", (foto_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe la foto {foto_id}.")
        with db.transaccion(conn):
            partes_obra.quitar_foto(conn, foto_id)
            return _vista_parte(conn, f["parte_id"], s, True)

    @app.get("/api/partes-obra/fotos/{foto_id}")
    def bajar_foto_parte_obra(foto_id: int, s: Ses, conn: Conn):
        modulo("obras")
        fila, datos = partes_obra.leer_foto(conn, carpeta(), foto_id)
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, fila["obra_id"]), "ver")
        return Response(datos, media_type=fila["mime"],
                        headers={"Content-Disposition": f'inline; filename="parte-foto-{foto_id}"'})

    @app.post("/api/partes-obra/{parte_id}/cerrar")
    def cerrar_parte_obra(parte_id: int, datos: CerrarParte, s: Ses, conn: Conn):
        modulo("obras")
        with db.transaccion(conn):
            partes_obra.cerrar(conn, parte_id, s.persona_id, datos.firma_png_base64, datos.firmante_nombre,
                               datos.autorizado, datos.sin_firma_motivo, momento=datetime.fromisoformat(_ahora()),
                               huella_vista=datos.huella_vista)
            return _vista_parte(conn, parte_id, s, True)

    @app.post("/api/partes-obra/{parte_id}/anular")
    def anular_parte_obra(parte_id: int, datos: AnularConMotivo, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        with db.transaccion(conn):
            partes_obra.anular(conn, parte_id, s.persona_id, datos.nota, momento=datetime.fromisoformat(_ahora()))
            return _vista_parte(conn, parte_id, s, True)

    @app.get("/api/reformas/proveedores")
    def ver_proveedores_obra(s: Ses, conn: Conn):
        modulo("obras")
        lista = recambios_taller.proveedores(conn)
        if es_jefe_obra(s):  # para pedir le basta el nombre y el teléfono
            lista = [{k: p[k] for k in ("id", "nombre", "telefono", "activo")} for p in lista]
        return {"proveedores": lista}

    @app.post("/api/reformas/proveedores", status_code=201)
    def nuevo_proveedor_obra(datos: NuevoProveedor, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        pid = recambios_taller.crear_proveedor(conn, datos.nombre, s.persona_id, datos.nif, datos.telefono,
                                               datos.email, datos.nota, momento=datetime.fromisoformat(_ahora()))
        return {"id": pid, "proveedores": recambios_taller.proveedores(conn)}

    @app.post("/api/reformas/proveedores/{proveedor_id}/activo")
    def activar_proveedor_obra(proveedor_id: int, datos: ProveedorActivo, s: Ses, conn: Conn):
        modulo("obras")
        if s.rol != "admin":
            raise Prohibido("Dar de baja o de alta un proveedor lo hace el dueño.")
        recambios_taller.cambiar_proveedor(conn, proveedor_id, datos.activo)
        return {"proveedores": recambios_taller.proveedores(conn)}

    @app.get("/api/obras/{obra_id}/pedidos")
    def ver_pedidos_obra(obra_id: int, s: Ses, conn: Conn):
        modulo("obras")
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "ver")
        return pedidos_obra.de_obra(conn, obra_id, not es_jefe_obra(s))

    @app.post("/api/obras/{obra_id}/pedidos", status_code=201)
    def nuevo_pedido_obra(obra_id: int, datos: PedidoObra, s: Ses, conn: Conn):
        modulo("obras")
        cliente_id = _obra_cliente(conn, obra_id)
        with db.transaccion(conn):
            pid = pedidos_obra.pedir(conn, obra_id, datos.proveedor_id, s.persona_id,
                                     [x.model_dump() for x in datos.lineas], datos.entrega, datos.entrega_prevista,
                                     datos.nota, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": pid, **pedidos_obra.ver(conn, pid, not es_jefe_obra(s))}

    def _cambia_pedido(conn: sqlite3.Connection, pedido_id: int, s: Sesion, hacer) -> dict:
        obra_id = pedidos_obra.obra_de(conn, pedido_id)
        with db.transaccion(conn):
            hacer()
            clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "cambiar")
        return pedidos_obra.ver(conn, pedido_id, not es_jefe_obra(s))

    @app.get("/api/pedidos-obra/{pedido_id}")
    def ver_pedido_obra(pedido_id: int, s: Ses, conn: Conn):
        modulo("obras")
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, pedidos_obra.obra_de(conn, pedido_id)), "ver")
        return pedidos_obra.ver(conn, pedido_id, not es_jefe_obra(s))

    @app.post("/api/pedidos-obra/{pedido_id}/recibir")
    def recibir_pedido_obra(pedido_id: int, datos: RecibirPedidoObra, s: Ses, conn: Conn):
        modulo("obras")
        return _cambia_pedido(conn, pedido_id, s, lambda: pedidos_obra.recibir(
            conn, pedido_id, s.persona_id, datos.albaran, datos.recibido, datos.nota,
            momento=datetime.fromisoformat(_ahora())))

    @app.post("/api/pedidos-obra/{pedido_id}/factura")
    def factura_pedido_obra(pedido_id: int, datos: FacturaPedidoObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        return _cambia_pedido(conn, pedido_id, s, lambda: pedidos_obra.apuntar_factura(
            conn, pedido_id, s.persona_id, datos.numero, datos.fecha, datos.costes,
            momento=datetime.fromisoformat(_ahora())))

    @app.post("/api/pedidos-obra/{pedido_id}/anular")
    def anular_pedido_obra(pedido_id: int, datos: AnularConMotivo, s: Ses, conn: Conn):
        modulo("obras")
        f = conn.execute("SELECT pedido_por FROM obra_pedido WHERE id = ?", (pedido_id,)).fetchone()
        if f and s.rol not in ROLES_GESTION and f["pedido_por"] != s.persona_id:
            raise Prohibido("Un pedido lo anulan el dueño, la oficina o quien lo pidió.")
        return _cambia_pedido(conn, pedido_id, s, lambda: pedidos_obra.anular(
            conn, pedido_id, s.persona_id, datos.nota, momento=datetime.fromisoformat(_ahora())))

    # --- Reformas (R5, RE4): coste real de la obra frente a lo presupuestado ---
    # Solo el dueño y la oficina (el jefe de obra no ve costes). El coste por hora y el margen del aviso, el dueño.

    @app.get("/api/obras/{obra_id}/coste")
    def ver_coste_obra(obra_id: int, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "ver")
        return coste_obra.ver(conn, obra_id)

    @app.post("/api/obras/{obra_id}/gastos", status_code=201)
    def nuevo_gasto_obra(obra_id: int, datos: GastoObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        cliente_id = _obra_cliente(conn, obra_id)
        with db.transaccion(conn):
            coste_obra.apuntar_gasto(conn, obra_id, s.persona_id, datos.tipo, datos.concepto, datos.factura_numero,
                                     datos.factura_fecha, datos.importe_cent, datos.proveedor_id,
                                     datos.proveedor_nombre, datos.linea_id, momento=datetime.fromisoformat(_ahora()),
                                     subcontrata_id=datos.subcontrata_id)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return coste_obra.ver(conn, obra_id)

    @app.post("/api/gastos-obra/{gasto_id}/anular")
    def anular_gasto_obra(gasto_id: int, datos: AnularConMotivo, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        obra_id = coste_obra.obra_de_gasto(conn, gasto_id)
        with db.transaccion(conn):
            coste_obra.anular_gasto(conn, gasto_id, s.persona_id, datos.nota, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "cambiar")
        return coste_obra.ver(conn, obra_id)

    # --- Reformas (R7, RE14): subcontratas por obra (Ley 32/2006 y RD 1109/2007) ---
    # El dueño y la oficina apuntan y ven importes. El jefe de obra ve quién hace qué, quién lo dirige y si falta el
    # REA o el Libro, sin importes (los necesita en la obra), y apunta el día de la anotación en el Libro, que está
    # en la obra (Ley 32/2006, art. 8.1).

    @app.get("/api/obras/{obra_id}/subcontratas")
    def ver_subcontratas_obra(obra_id: int, s: Ses, conn: Conn):
        modulo("obras")
        clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "ver")
        return subcontratas_obra.ver(conn, obra_id, _hoy(), con_importes=not es_jefe_obra(s))

    @app.post("/api/obras/{obra_id}/subcontratas", status_code=201)
    def nueva_subcontrata_obra(obra_id: int, datos: SubcontrataObra, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        cliente_id = _obra_cliente(conn, obra_id)
        with db.transaccion(conn):
            subcontratas_obra.apuntar(conn, obra_id, s.persona_id, datos.model_dump(), _hoy(),
                                      momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return subcontratas_obra.ver(conn, obra_id, _hoy())

    def _cambia_subcontrata(conn: sqlite3.Connection, sub_id: int, s: Sesion, hacer) -> dict:
        obra_id = subcontratas_obra.obra_de(conn, sub_id)
        with db.transaccion(conn):
            hacer()
            clientes.registrar_acceso(conn, s.persona_id, _obra_cliente(conn, obra_id), "cambiar")
        return subcontratas_obra.ver(conn, obra_id, _hoy(), con_importes=not es_jefe_obra(s))

    @app.post("/api/subcontratas-obra/{sub_id}/rea")
    def rea_subcontrata_obra(sub_id: int, datos: ReaSubcontrata, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        return _cambia_subcontrata(conn, sub_id, s, lambda: subcontratas_obra.apuntar_rea(
            conn, sub_id, datos.rea_numero, datos.solicitada, _hoy()))

    @app.post("/api/subcontratas-obra/{sub_id}/libro")
    def libro_subcontrata_obra(sub_id: int, datos: LibroSubcontrata, s: Ses, conn: Conn):
        modulo("obras")
        return _cambia_subcontrata(conn, sub_id, s, lambda: subcontratas_obra.apuntar_libro(
            conn, sub_id, datos.fecha, _hoy()))

    @app.post("/api/subcontratas-obra/{sub_id}/anular")
    def anular_subcontrata_obra(sub_id: int, datos: AnularConMotivo, s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        return _cambia_subcontrata(conn, sub_id, s, lambda: subcontratas_obra.anular(
            conn, sub_id, s.persona_id, datos.nota, momento=datetime.fromisoformat(_ahora())))

    @app.get("/api/reformas/coste-hora")
    def ver_coste_hora(s: Ses, conn: Conn):
        modulo("obras")
        gestion(s)
        return {"costes": coste_obra.costes_hora(conn), "desvio_puntos": coste_obra.desvio_puntos(conn),
                "equipo": _filas(conn.execute("SELECT id, nombre FROM persona WHERE activa = 1 ORDER BY nombre"))}

    @app.post("/api/reformas/coste-hora", status_code=201)
    def nuevo_coste_hora(datos: CosteHoraObra, s: Ses, conn: Conn):
        modulo("obras")
        if s.rol != "admin":
            raise Prohibido("El coste por hora lo apunta el dueño.")
        coste_obra.apuntar_coste_hora(conn, datos.coste_hora_cent, datos.desde, s.persona_id, datos.persona_id,
                                      momento=datetime.fromisoformat(_ahora()))
        return ver_coste_hora(s, conn)

    @app.patch("/api/reformas/desvio")
    def cambiar_desvio(datos: DesvioObra, s: Ses, conn: Conn):
        modulo("obras")
        if s.rol != "admin":
            raise Prohibido("El margen del aviso de desvío lo cambia el dueño.")
        with db.transaccion(conn):
            coste_obra.cambiar_desvio_puntos(conn, datos.puntos)
        return ver_coste_hora(s, conn)

    # --- Taller (T2, TA10): ficha del vehículo, dueños y kilómetros ---
    # Todo el equipo ve los vehículos, los da de alta, cambia sus datos y apunta kilómetros (el mecánico los lee
    # en el foso); el cambio de dueño lo hacen recepción y el jefe de taller. Todo deja rastro en los accesos de la
    # ficha del dueño (de los dos, al cambiar de dueño).

    def _vehiculo_de(conn: sqlite3.Connection, vehiculo_id: int) -> int:
        f = conn.execute("SELECT cliente_id FROM vehiculo WHERE id = ?", (vehiculo_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe el vehículo {vehiculo_id}.")
        return f["cliente_id"]

    def _vehiculo_completo(conn: sqlite3.Connection, vehiculo_id: int, s: Sesion) -> dict:
        r = {**vehiculos.ficha(conn, vehiculo_id, _hoy()), "combustibles": vehiculos.COMBUSTIBLES,
             "bajas": vehiculos.BAJAS, "origenes_km": vehiculos.ORIGEN_KM}
        return _vehiculo_sin_dueno(r) if es_mecanico_taller(s) else r

    @app.get("/api/clientes/{cliente_id}/vehiculos")
    def ver_vehiculos(cliente_id: int, s: Ses, conn: Conn):
        modulo("vehiculos")
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"vehiculos": vehiculos.de_cliente(conn, cliente_id, _hoy()), "combustibles": vehiculos.COMBUSTIBLES,
                "bajas": vehiculos.BAJAS}

    @app.post("/api/clientes/{cliente_id}/vehiculos", status_code=201)
    def nuevo_vehiculo(cliente_id: int, datos: VehiculoDatos, s: Ses, conn: Conn):
        modulo("vehiculos")
        with db.transaccion(conn):
            vid = vehiculos.crear(conn, cliente_id,
                                  datos.model_dump(exclude_unset=True, exclude={"baja", "huella_vista"}),
                                  s.persona_id, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": vid, "vehiculos": vehiculos.de_cliente(conn, cliente_id, _hoy())}

    @app.get("/api/vehiculos")
    def buscar_vehiculos(s: Ses, conn: Conn, q: str = ""):
        """Búsqueda por matrícula o bastidor (la del buscador de arriba). No apunta acceso: solo da la matrícula,
        el coche y el nombre del dueño; abrir la ficha sí lo apunta."""
        modulo("vehiculos")
        return {"vehiculos": vehiculos.buscar(conn, q[:30])}

    @app.get("/api/vehiculos/{vehiculo_id}")
    def ver_vehiculo(vehiculo_id: int, s: Ses, conn: Conn):
        modulo("vehiculos")
        cliente_id = _vehiculo_de(conn, vehiculo_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return _vehiculo_completo(conn, vehiculo_id, s)

    @app.patch("/api/vehiculos/{vehiculo_id}")
    def cambiar_vehiculo(vehiculo_id: int, datos: VehiculoDatos, s: Ses, conn: Conn):
        modulo("vehiculos")
        cliente_id = _vehiculo_de(conn, vehiculo_id)
        with db.transaccion(conn):
            vehiculos.cambiar(conn, vehiculo_id, datos.model_dump(exclude_unset=True), hoy=_hoy())
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vehiculo_completo(conn, vehiculo_id, s)

    @app.post("/api/vehiculos/{vehiculo_id}/km", status_code=201)
    def nuevo_km(vehiculo_id: int, datos: KmNuevo, s: Ses, conn: Conn):
        modulo("vehiculos")
        cliente_id = _vehiculo_de(conn, vehiculo_id)
        with db.transaccion(conn):
            kid = vehiculos.apuntar_km(conn, vehiculo_id, s.persona_id, datos.km, fecha=datos.fecha, nota=datos.nota,
                                       corrige_id=datos.corrige_id, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": kid, **_vehiculo_completo(conn, vehiculo_id, s)}

    @app.post("/api/vehiculos/{vehiculo_id}/dueno", status_code=201)
    def nuevo_dueno(vehiculo_id: int, datos: DuenoNuevo, s: Ses, conn: Conn):
        modulo("vehiculos")
        gestion(s)
        anterior = _vehiculo_de(conn, vehiculo_id)
        with db.transaccion(conn):
            vehiculos.cambiar_dueno(conn, vehiculo_id, datos.cliente_id, s.persona_id, desde=datos.desde,
                                    momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, anterior, "cambiar")
            clientes.registrar_acceso(conn, s.persona_id, datos.cliente_id, "cambiar")
        return _vehiculo_completo(conn, vehiculo_id, s)

    # --- Taller (T3, TA2 y TA11): recepción del coche en la tablet ---
    # Todo el equipo recibe coches (recepción, jefe de taller y el mecánico que sale a por él): abre la orden, hace la
    # inspección, las fotos y recoge la firma. La plantilla de inspección la cambia el jefe de taller (dirección).
    # Todo deja rastro en los accesos de la ficha del dueño.

    def _orden_de(conn: sqlite3.Connection, orden_id: int) -> int:
        f = conn.execute("SELECT cliente_id FROM orden WHERE id = ?", (orden_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe la orden {orden_id}.")
        return f["cliente_id"]

    def _recepcion_vista(conn: sqlite3.Connection, orden_id: int, s: Sesion) -> dict:
        """L3: el mecánico también recibe coches (T3) con el cliente delante, así que ve su nombre, pero no su teléfono
        ni los precios."""
        r = {**recepcion.ver(conn, orden_id), "servicios": [dict(f) for f in conn.execute(
            "SELECT id, nombre, mano_obra_decimas, precio_cent FROM servicio WHERE activo = 1 ORDER BY nombre")]}
        if es_mecanico_taller(s):
            r = {**_sin_cent(r), "sin_importes": True}
            r["cliente"] = {**r["cliente"], "telefono": None}
        return r

    @app.get("/api/recepcion/plantilla")
    def ver_plantilla_inspeccion(s: Ses, conn: Conn, todos: bool = False):
        perfil = modulo("ordenes")
        with db.transaccion(conn):
            recepcion.asegurar_plantilla(conn, perfil, datetime.fromisoformat(_ahora()))
        return {"puntos": recepcion.puntos(conn, todos=todos and s.rol == "admin"),
                "nota": perfil.nota_inspeccion}

    @app.post("/api/recepcion/plantilla", status_code=201)
    def nuevo_punto_inspeccion(datos: PuntoPlantilla, s: Ses, conn: Conn):
        perfil = modulo("ordenes")
        direccion(s)
        with db.transaccion(conn):
            recepcion.asegurar_plantilla(conn, perfil, datetime.fromisoformat(_ahora()))
            pid = recepcion.nuevo_punto(conn, datos.grupo, datos.nombre, datetime.fromisoformat(_ahora()))
        return {"id": pid, "puntos": recepcion.puntos(conn, todos=True)}

    @app.patch("/api/recepcion/plantilla/{punto_id}")
    def cambiar_punto_inspeccion(punto_id: int, datos: PuntoPlantillaCambio, s: Ses, conn: Conn):
        modulo("ordenes")
        direccion(s)
        with db.transaccion(conn):
            recepcion.cambiar_punto(conn, punto_id, nombre=datos.nombre, activo=datos.activo)
        return {"puntos": recepcion.puntos(conn, todos=True)}

    @app.get("/api/recepciones")
    def ver_recepciones(s: Ses, conn: Conn):
        """Coches que siguen en recepción (para retomarlos desde la tablet). Solo matrícula, coche y dueño."""
        modulo("ordenes")
        return {"recepciones": recepcion.en_recepcion(conn)}

    @app.post("/api/vehiculos/{vehiculo_id}/recepcion", status_code=201)
    def nueva_recepcion(vehiculo_id: int, datos: RecepcionNueva, s: Ses, conn: Conn):
        perfil = modulo("ordenes")
        cliente_id = _vehiculo_de(conn, vehiculo_id)
        with db.transaccion(conn):
            oid = recepcion.abrir(conn, vehiculo_id, s.persona_id, perfil, datos.km, datos.combustible, datos.motivo,
                                  datos.entrega_prevista, datos.nota_km, datos.cita_id,
                                  momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": oid, **_recepcion_vista(conn, oid, s)}

    @app.get("/api/ordenes/{orden_id}/recepcion")
    def ver_recepcion(orden_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "ver")
        return _recepcion_vista(conn, orden_id, s)

    @app.patch("/api/ordenes/{orden_id}/recepcion")
    def cambiar_recepcion(orden_id: int, datos: RecepcionCambio, s: Ses, conn: Conn):
        modulo("ordenes")
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            recepcion.cambiar(conn, orden_id, s.persona_id, datos.model_dump(exclude_unset=True),
                              momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _recepcion_vista(conn, orden_id, s)

    @app.put("/api/ordenes/{orden_id}/recepcion/puntos/{punto_id}")
    def marcar_punto(orden_id: int, punto_id: int, datos: PuntoMarca, s: Ses, conn: Conn):
        modulo("ordenes")
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            recepcion.marcar(conn, orden_id, punto_id, datos.resultado, s.persona_id, datos.nota,
                             momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _recepcion_vista(conn, orden_id, s)

    @app.post("/api/ordenes/{orden_id}/recepcion/puntos/{punto_id}/presupuesto", status_code=201)
    def punto_al_presupuesto(orden_id: int, punto_id: int, datos: PuntoAlPresupuesto, s: Ses, conn: Conn):
        modulo("ordenes")
        if es_mecanico_taller(s) and datos.precio_cent is not None:
            raise Prohibido("El precio lo pone recepción o el jefe de taller: elige un servicio o escribe las horas.")
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            tid = recepcion.al_presupuesto(conn, orden_id, punto_id, s.persona_id, datos.servicio_id,
                                           datos.descripcion, datos.mano_obra_decimas, datos.precio_cent,
                                           momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": tid, **_recepcion_vista(conn, orden_id, s)}

    @app.post("/api/ordenes/{orden_id}/fotos", status_code=201)
    def subir_foto_orden(orden_id: int, datos: FotoOrden, s: Ses, conn: Conn):
        modulo("ordenes")
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            fid = recepcion.foto(conn, carpeta(), orden_id, datos.contenido_base64, s.persona_id, datos.zona,
                                 datos.nota, datos.recepcion_punto_id, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": fid, **_recepcion_vista(conn, orden_id, s)}

    @app.get("/api/ordenes/{orden_id}/fotos/{foto_id}")
    def bajar_foto_orden(orden_id: int, foto_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        cliente_id = _orden_de(conn, orden_id)
        fila, contenido = recepcion.leer_foto(conn, carpeta(), orden_id, foto_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return Response(contenido, media_type=fila["mime"],
                        headers={"Content-Disposition": f'inline; filename="orden-{orden_id}-foto-{foto_id}"'})

    @app.delete("/api/ordenes/{orden_id}/fotos/{foto_id}")
    def quitar_foto_orden(orden_id: int, foto_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            recepcion.quitar_foto(conn, orden_id, foto_id)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _recepcion_vista(conn, orden_id, s)

    @app.post("/api/ordenes/{orden_id}/recepcion/firma", status_code=201)
    def firmar_recepcion(orden_id: int, datos: FirmaRecepcion, s: Ses, conn: Conn):
        modulo("ordenes")
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            recepcion.firmar(conn, orden_id, s.persona_id, datos.firma_png_base64, datos.sin_firma_motivo,
                             momento=datetime.fromisoformat(_ahora()), huella_vista=datos.huella_vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return recepcion.documento(conn, orden_id, carpeta_archivos and Path(carpeta_archivos))

    @app.get("/api/ordenes/{orden_id}/recepcion/documento")
    def documento_recepcion(orden_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "ver")
        return recepcion.documento(conn, orden_id, carpeta_archivos and Path(carpeta_archivos))

    @app.post("/api/ordenes/{orden_id}/anular")
    def anular_orden(orden_id: int, datos: AnularOrden, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            recepcion.anular(conn, orden_id, s.persona_id, datos.nota, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _recepcion_vista(conn, orden_id, s)

    # --- Taller (T4, TA6 y TA7): presupuesto, renuncia y resguardo de depósito (RD 1457/1986, art. 14) ---
    # Lo prepara y lo presenta recepción o el jefe de taller (firman por el taller); el cliente firma en la tablet.
    # El mecánico lo ve pero no presenta ni recoge firmas. Todo deja rastro en los accesos de la ficha del dueño.

    def _presupuesto_vista(conn: sqlite3.Connection, orden_id: int) -> dict:
        return {**presupuesto_taller.ver(conn, orden_id, _hoy()),
                "servicios": [dict(f) for f in conn.execute(
                    "SELECT id, nombre, mano_obra_decimas, precio_cent FROM servicio WHERE activo = 1"
                    " ORDER BY nombre")],
                "productos": [dict(f) for f in conn.execute(
                    "SELECT id, nombre, precio_cent FROM producto WHERE activo = 1 ORDER BY nombre")]}

    def _presupuesto_de(conn: sqlite3.Connection, presupuesto_id: int) -> int:
        f = conn.execute("SELECT orden_id FROM orden_presupuesto WHERE id = ?", (presupuesto_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe el presupuesto {presupuesto_id}.")
        return f["orden_id"]

    @app.get("/api/ordenes/{orden_id}/presupuesto")
    def ver_presupuesto_orden(orden_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "ver")
        r = _presupuesto_vista(conn, orden_id)
        return _presupuesto_sin_importes(r) if es_mecanico_taller(s) else r

    @app.post("/api/ordenes/{orden_id}/trabajos", status_code=201)
    def nuevo_trabajo_orden(orden_id: int, datos: TrabajoNuevo, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            tid = presupuesto_taller.anadir_trabajo(conn, orden_id, s.persona_id, momento=datetime.fromisoformat(
                _ahora()), **datos.model_dump())
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": tid, **_presupuesto_vista(conn, orden_id)}

    @app.delete("/api/ordenes/{orden_id}/trabajos/{trabajo_id}")
    def quitar_trabajo_orden(orden_id: int, trabajo_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            presupuesto_taller.retirar_trabajo(conn, orden_id, trabajo_id)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _presupuesto_vista(conn, orden_id)

    @app.post("/api/ordenes/{orden_id}/presupuestos", status_code=201)
    def presentar_presupuesto(orden_id: int, datos: PresupuestoNuevo, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            pid = presupuesto_taller.presentar(conn, orden_id, s.persona_id, datos.firma_taller_png_base64,
                                               datos.entrega_dias_habiles, datos.validez_dias_habiles,
                                               datos.cliente_domicilio, momento=datetime.fromisoformat(_ahora()),
                                               huella_vista=datos.huella_vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": pid, "documento": presupuesto_taller.documento(conn, orden_id, "presupuesto", pid),
                **_presupuesto_vista(conn, orden_id)}

    @app.post("/api/presupuestos-taller/{presupuesto_id}/aceptar")
    def aceptar_presupuesto_taller(presupuesto_id: int, datos: AceptarPresupuesto, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        orden_id = _presupuesto_de(conn, presupuesto_id)
        with db.transaccion(conn):
            presupuesto_taller.aceptar(conn, presupuesto_id, s.persona_id, datos.firma_png_base64,
                                       datos.firmante_nombre, datos.autorizado,
                                       momento=datetime.fromisoformat(_ahora()), trabajos=datos.trabajos)
            clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "cambiar")
        return {"documento": presupuesto_taller.documento(conn, orden_id, "presupuesto", presupuesto_id),
                **_presupuesto_vista(conn, orden_id)}

    @app.post("/api/presupuestos-taller/{presupuesto_id}/rechazar")
    def rechazar_presupuesto_taller(presupuesto_id: int, datos: RechazarPresupuesto, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        orden_id = _presupuesto_de(conn, presupuesto_id)
        with db.transaccion(conn):
            presupuesto_taller.rechazar(conn, presupuesto_id, s.persona_id, datos.nota,
                                        momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "cambiar")
        return _presupuesto_vista(conn, orden_id)

    @app.post("/api/ordenes/{orden_id}/renuncia", status_code=201)
    def renuncia_presupuesto(orden_id: int, datos: RenunciaPresupuesto, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            presupuesto_taller.renunciar(conn, orden_id, s.persona_id, datos.encargo, datos.firmante_nombre,
                                         datos.firma_png_base64, datos.autorizado,
                                         momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"documento": presupuesto_taller.documento(conn, orden_id, "renuncia"),
                **_presupuesto_vista(conn, orden_id)}

    @app.post("/api/ordenes/{orden_id}/resguardos", status_code=201)
    def nuevo_resguardo(orden_id: int, datos: ResguardoNuevo, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            rid = presupuesto_taller.emitir_resguardo(conn, orden_id, s.persona_id, datos.finalidad,
                                                      datos.entrega_prevista, datos.firma_taller_png_base64,
                                                      datos.cliente_domicilio, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": rid, "documento": presupuesto_taller.documento(conn, orden_id, "resguardo", rid),
                **_presupuesto_vista(conn, orden_id)}

    @app.post("/api/ordenes/{orden_id}/trabajos/recuperar", status_code=201)
    def recuperar_trabajo_orden(orden_id: int, datos: RecuperarTrabajo, s: Ses, conn: Conn):
        """TA8: vuelve a proponer lo que el cliente rechazó en otra visita de este coche."""
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            tid = presupuesto_taller.recuperar(conn, orden_id, datos.trabajo_id, s.persona_id,
                                               momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": tid, **_presupuesto_vista(conn, orden_id)}

    # --- Taller (T5, TA1 primera versión): la orden con sus estados y la entrega (RD 1457/1986, art. 14.7) ---
    # Todo el equipo ve la orden y mueve el trabajo (en el taller, esperando piezas, listo): el mecánico también.
    # Anular y entregar el coche lo hacen recepción o el jefe de taller. Todo deja rastro en los accesos del dueño.

    def _vista_orden(conn: sqlite3.Connection, orden_id: int, s: Sesion) -> dict:
        """La orden para la tablet; los costes y márgenes de los recambios, solo al jefe de taller (T8)."""
        r = orden_taller.ver(conn, orden_id, datetime.fromisoformat(_ahora()), con_costes=s.rol == "admin")
        if r.get("siniestro") and s.rol not in ROLES_GESTION:
            # T12: el mecánico ve que es un siniestro y quién es el perito, no la valoración ni la franquicia.
            x = r["siniestro"]["siniestro"]
            r["siniestro"] = {"solo_datos": True, "siniestro": {k: x[k] for k in (
                "numero", "aseguradora", "perito_nombre", "perito_empresa", "perito_telefono")}}
            if (r.get("factura") or {}).get("borrador"):
                r["factura"]["borrador"]["siniestro"] = None
        if es_mecanico_taller(s):
            r = _orden_sin_importes(r)
        return r

    @app.get("/api/ordenes/{orden_id}")
    def ver_orden_taller(orden_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "ver")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/ordenes/{orden_id}/estado")
    def cambiar_estado_orden(orden_id: int, datos: EstadoOrden, s: Ses, conn: Conn):
        modulo("ordenes")
        if datos.hasta == "anulada":
            gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            orden_taller.cambiar_estado(conn, orden_id, datos.hasta, s.persona_id, datos.nota,
                                        momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/ordenes/{orden_id}/entrega", status_code=201)
    def entregar_orden(orden_id: int, datos: EntregaOrden, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            orden_taller.entregar(conn, orden_id, s.persona_id, datos.recoge_nombre, datos.firma_png_base64,
                                  datos.acredita, datos.identificacion, datos.autorizado,
                                  momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"documento": orden_taller.documento_entrega(conn, orden_id), **_vista_orden(conn, orden_id, s)}

    # --- Taller (T6, TA1 completo): el tablero, quién lleva cada coche, las fotos del trabajo y la pantalla grande ---
    # Todo el equipo ve el tablero y fotografía el trabajo. Recepción y el jefe de taller dicen quién lleva cada coche;
    # un mecánico solo se queda uno que no lleva nadie o suelta uno suyo. La pantalla grande la abre recepción o el
    # jefe de taller: su sesión solo lee el tablero sin nombres, importes ni fotos (`RUTAS_PANTALLA`).

    @app.get("/api/taller/tablero")
    def ver_tablero(s: Ses, conn: Conn, responsable: str | None = None, texto: str | None = None,
                    retraso: bool = False, dias: int = tablero_taller.DIAS_ENTREGADOS):
        modulo("ordenes")
        quien: int | str | None = None
        if responsable == "yo":
            quien = s.persona_id
        elif responsable == "sin":
            quien = "sin"
        elif responsable:
            if not responsable.isdecimal():
                raise DatoNoValido("Elige a quién filtrar: una persona, «sin nadie» o todos.")
            quien = int(responsable)
        return tablero_taller.tablero(conn, datetime.fromisoformat(_ahora()), quien, texto, retraso, dias,
                                      sin_cliente=es_mecanico_taller(s))

    @app.post("/api/ordenes/{orden_id}/responsable")
    def asignar_orden(orden_id: int, datos: ResponsableOrden, s: Ses, conn: Conn):
        modulo("ordenes")
        cliente_id = _orden_de(conn, orden_id)
        if s.rol not in ROLES_GESTION:
            actual = conn.execute("SELECT responsable_id FROM orden WHERE id = ?", (orden_id,)).fetchone()[0]
            if not ((actual is None and datos.persona_id == s.persona_id)
                    or (actual == s.persona_id and datos.persona_id is None)):
                raise Prohibido("Un mecánico se queda un coche que no lleva nadie o suelta uno suyo; lo demás lo "
                                "decide recepción o el jefe de taller.")
        with db.transaccion(conn):
            tablero_taller.asignar(conn, orden_id, datos.persona_id, s.persona_id,
                                   momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/ordenes/{orden_id}/fotos-trabajo", status_code=201)
    def subir_foto_trabajo(orden_id: int, datos: FotoTrabajo, s: Ses, conn: Conn):
        modulo("ordenes")
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            fid = tablero_taller.foto_trabajo(conn, carpeta(), orden_id, datos.contenido_base64, s.persona_id,
                                              datos.nota, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": fid, **_vista_orden(conn, orden_id, s)}

    @app.post("/api/taller/pantalla", status_code=201)
    def abrir_pantalla(s: Ses, conn: Conn, authorization: str | None = Header(default=None)):
        """Convierte este aparato en la pantalla grande del taller: se cierra la sesión de quien la abre y queda una
        que solo lee el tablero. Para salir, se vuelve a entrar con el PIN."""
        modulo("ordenes")
        gestion(s)
        estado.sesiones.pop((authorization or "").removeprefix("Bearer ").strip(), None)
        token = secrets.token_urlsafe(32)
        estado.sesiones[token] = Sesion(s.persona_id, s.nombre, s.rol, estado.reloj(), pantalla=True)
        return {"token": token}

    @app.get("/api/taller/pantalla")
    def ver_pantalla(s: Ses, conn: Conn):
        modulo("ordenes")
        return {"centro": conn.execute("SELECT nombre FROM centro").fetchone()[0],
                **tablero_taller.tablero(conn, datetime.fromisoformat(_ahora()), pantalla=True, dias_entregados=1)}

    # --- Taller (T7, TA15): el tablero del mecánico y las horas a la vista del jefe de taller ---
    # Cada mecánico ve y mueve su reloj (empezar, parar, terminar); recepción y el jefe de taller paran el de otro (con
    # nota) y corrigen la hora si alguien se olvidó. Las horas por mecánico y lo que se pierde, solo el jefe de taller
    # (quien administra el centro). El tablero del mecánico no enseña nombres de clientes ni importes.

    def _trabajo_de(conn: sqlite3.Connection, trabajo_id: int) -> tuple[int, int]:
        f = conn.execute("SELECT t.orden_id, o.cliente_id FROM orden_trabajo t JOIN orden o ON o.id = t.orden_id"
                         " WHERE t.id = ?", (trabajo_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe el trabajo {trabajo_id}.")
        return f["orden_id"], f["cliente_id"]

    @app.get("/api/taller/mecanico")
    def ver_mecanico(s: Ses, conn: Conn, persona_id: int | None = None):
        modulo("ordenes")
        if persona_id is not None and persona_id != s.persona_id and s.rol not in ROLES_GESTION:
            raise Prohibido("Cada mecánico ve su tablero; el de otro lo ve recepción o el jefe de taller.")
        return mecanico_taller.tablero_mecanico(conn, persona_id or s.persona_id, datetime.fromisoformat(_ahora()))

    @app.post("/api/taller/trabajos/{trabajo_id}/empezar", status_code=201)
    def empezar_trabajo(trabajo_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        orden_id, cliente_id = _trabajo_de(conn, trabajo_id)
        with db.transaccion(conn):
            mecanico_taller.empezar(conn, trabajo_id, s.persona_id, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return mecanico_taller.tablero_mecanico(conn, s.persona_id, datetime.fromisoformat(_ahora()))

    @app.post("/api/taller/trabajos/{trabajo_id}/terminar")
    def terminar_trabajo(trabajo_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        orden_id, cliente_id = _trabajo_de(conn, trabajo_id)
        if s.rol not in ROLES_GESTION:
            r = conn.execute("SELECT responsable_id FROM orden WHERE id = ?", (orden_id,)).fetchone()[0]
            suyo = conn.execute("SELECT 1 FROM trabajo_tiempo WHERE trabajo_id = ? AND persona_id = ?",
                                (trabajo_id, s.persona_id)).fetchone()
            if r != s.persona_id and not suyo:
                raise Prohibido("Termina el trabajo quien lleva el coche o lo ha hecho; si no, el jefe de taller.")
        with db.transaccion(conn):
            mecanico_taller.terminar(conn, trabajo_id, s.persona_id, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return mecanico_taller.tablero_mecanico(conn, s.persona_id, datetime.fromisoformat(_ahora()))

    @app.post("/api/taller/parar")
    def parar_reloj(datos: PararReloj, s: Ses, conn: Conn):
        modulo("ordenes")
        quien = datos.persona_id or s.persona_id
        if (quien != s.persona_id or datos.fin) and s.rol not in ROLES_GESTION:
            raise Prohibido("Cada uno para su reloj; el de otro, o corregir la hora, lo hace el jefe de taller.")
        fin = None
        if datos.fin:
            try:
                fin = datetime.fromisoformat(datos.fin)
            except ValueError:
                raise DatoNoValido("La hora de parar no es válida.") from None
        mecanico_taller.parar(conn, quien, s.persona_id, "corregido" if fin else "pausa", datos.nota, fin,
                              momento=datetime.fromisoformat(_ahora()))
        return mecanico_taller.tablero_mecanico(conn, s.persona_id, datetime.fromisoformat(_ahora()))

    @app.get("/api/ordenes/{orden_id}/tiempos")
    def tiempos_orden(orden_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        _orden_de(conn, orden_id)
        return mecanico_taller.trabajos_de_orden(conn, orden_id, datetime.fromisoformat(_ahora()))

    @app.get("/api/taller/horas")
    def horas_taller(s: Ses, conn: Conn, desde: str | None = None, hasta: str | None = None):
        modulo("ordenes")
        if s.rol != "admin":
            raise Prohibido("Las horas por mecánico las ve el jefe de taller.")
        hoy = _hoy()
        try:
            d = date.fromisoformat(desde) if desde else hoy - timedelta(days=hoy.weekday())
            h = date.fromisoformat(hasta) if hasta else hoy
        except ValueError:
            raise DatoNoValido("Las fechas van como AAAA-MM-DD.") from None
        return mecanico_taller.horas(conn, d, h, datetime.fromisoformat(_ahora()))

    # --- Taller (T8, TA14): recambios. Proveedores, pedir la pieza desde la orden, la entrada con su factura y el
    # margen. Piden y reciben recepción y el jefe de taller; el mecánico ve en la orden si la pieza está pedida y
    # cuándo llega. Los costes y los márgenes, solo el jefe de taller (quien administra el centro).

    def _pedido_de(conn: sqlite3.Connection, pedido_id: int) -> tuple[int, int]:
        f = conn.execute("SELECT x.orden_id, o.cliente_id FROM pedido_pieza x JOIN orden o ON o.id = x.orden_id"
                         " WHERE x.id = ?", (pedido_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe el pedido {pedido_id}.")
        return f["orden_id"], f["cliente_id"]

    def _gestion_recambios(s: Sesion) -> None:
        modulo("ordenes")
        if s.rol not in ROLES_GESTION:
            raise Prohibido("Las piezas las piden y las reciben recepción o el jefe de taller.")

    @app.get("/api/taller/proveedores")
    def ver_proveedores(s: Ses, conn: Conn):
        _gestion_recambios(s)
        return recambios_taller.proveedores(conn)

    @app.post("/api/taller/proveedores", status_code=201)
    def nuevo_proveedor(datos: NuevoProveedor, s: Ses, conn: Conn):
        _gestion_recambios(s)
        pid = recambios_taller.crear_proveedor(conn, datos.nombre, s.persona_id, datos.nif, datos.telefono,
                                               datos.email, datos.nota, momento=datetime.fromisoformat(_ahora()))
        return {"id": pid, "proveedores": recambios_taller.proveedores(conn)}

    @app.post("/api/taller/proveedores/{proveedor_id}/activo")
    def activar_proveedor(proveedor_id: int, datos: ProveedorActivo, s: Ses, conn: Conn):
        modulo("ordenes")
        if s.rol != "admin":
            raise Prohibido("Dar de baja o de alta un proveedor lo hace el jefe de taller.")
        recambios_taller.cambiar_proveedor(conn, proveedor_id, datos.activo)
        return recambios_taller.proveedores(conn)

    @app.post("/api/taller/piezas/{trabajo_id}/pedir", status_code=201)
    def pedir_pieza(trabajo_id: int, datos: PedirPieza, s: Ses, conn: Conn):
        _gestion_recambios(s)
        orden_id, cliente_id = _trabajo_de(conn, trabajo_id)
        with db.transaccion(conn):
            recambios_taller.pedir(conn, trabajo_id, datos.proveedor_id, s.persona_id, datos.referencia,
                                   datos.llegada_prevista, datos.esperar, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/taller/pedidos/{pedido_id}/recibir")
    def recibir_pieza(pedido_id: int, datos: RecibirPieza, s: Ses, conn: Conn):
        _gestion_recambios(s)
        orden_id, cliente_id = _pedido_de(conn, pedido_id)
        with db.transaccion(conn):
            recambios_taller.recibir(conn, pedido_id, s.persona_id, datos.factura_numero, datos.factura_fecha,
                                     datos.coste_unit_cent, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/taller/pedidos/{pedido_id}/anular")
    def anular_pedido_pieza(pedido_id: int, datos: AnularPedido, s: Ses, conn: Conn):
        _gestion_recambios(s)
        orden_id, cliente_id = _pedido_de(conn, pedido_id)
        with db.transaccion(conn):
            recambios_taller.anular(conn, pedido_id, s.persona_id, datos.nota, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.get("/api/taller/recambios")
    def ver_recambios(s: Ses, conn: Conn, desde: str | None = None, hasta: str | None = None):
        _gestion_recambios(s)
        hoy = _hoy()
        try:
            d = date.fromisoformat(desde) if desde else hoy.replace(day=1)
            h = date.fromisoformat(hasta) if hasta else hoy
        except ValueError:
            raise DatoNoValido("Las fechas van como AAAA-MM-DD.") from None
        informe = recambios_taller.recambios(conn, d, h, hoy)
        return {**informe, "con_costes": True} if s.rol == "admin" else recambios_taller.sin_costes(informe)

    @app.get("/api/ordenes/{orden_id}/entrega/documento")
    def documento_entrega_orden(orden_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "ver")
        return orden_taller.documento_entrega(conn, orden_id)

    # --- Taller (T9): averías ocultas (RD 1457/1986, art. 14.6), garantía y estancia. Quien encuentra la avería la
    # apunta (también el mecánico); avisar al cliente y apuntar su respuesta lo hacen recepción o el jefe de taller.
    # Los plazos de garantía y estancia los escribe dirección; desde T10 no bajan de la ley (arts. 15.2 y 16.2).

    def _oculta_de(conn: sqlite3.Connection, oculta_id: int) -> tuple[int, int]:
        f = conn.execute("SELECT a.orden_id, o.cliente_id FROM averia_oculta a JOIN orden o ON o.id = a.orden_id"
                         " WHERE a.id = ?", (oculta_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe la avería oculta {oculta_id}.")
        return f["orden_id"], f["cliente_id"]

    @app.post("/api/ordenes/{orden_id}/ocultas", status_code=201)
    def nueva_oculta(orden_id: int, datos: NuevaOculta, s: Ses, conn: Conn):
        modulo("ordenes")
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            ocultas_taller.detectar(conn, orden_id, s.persona_id, datos.descripcion, datos.importe_cent, datos.tipo,
                                    datos.mano_obra_decimas, datos.cantidad, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/taller/ocultas/{oculta_id}/aviso")
    def avisar_oculta(oculta_id: int, datos: AvisoOculta, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        orden_id, cliente_id = _oculta_de(conn, oculta_id)
        with db.transaccion(conn):
            ocultas_taller.avisar(conn, oculta_id, s.persona_id, datos.medio, datos.nota,
                                  momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/taller/ocultas/{oculta_id}/respuesta")
    def responder_oculta(oculta_id: int, datos: RespuestaOculta, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        orden_id, cliente_id = _oculta_de(conn, oculta_id)
        with db.transaccion(conn):
            ocultas_taller.responder(conn, oculta_id, s.persona_id, datos.acepta, datos.quien, datos.medio,
                                     datos.nota, datos.firma_base64, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/ordenes/{orden_id}/garantia", status_code=201)
    def trabajo_en_garantia(orden_id: int, datos: TrabajoGarantia, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            garantia_taller.anadir_en_garantia(conn, orden_id, datos.de_orden_id, s.persona_id, datos.descripcion,
                                               datos.motivo, datos.tipo, datos.mano_obra_decimas, datos.cantidad,
                                               momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/ordenes/{orden_id}/avisos", status_code=201)
    def avisar_cliente_orden(orden_id: int, datos: AvisoCliente, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            garantia_taller.avisar(conn, orden_id, datos.motivo, s.persona_id, datos.medio, datos.nota,
                                   momento=datetime.fromisoformat(_ahora()), bajo_custodia=datos.bajo_custodia)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/ordenes/{orden_id}/trabajos/{trabajo_id}/garantia-pieza", status_code=201)
    def garantia_de_pieza(orden_id: int, trabajo_id: int, datos: GarantiaPieza, s: Ses, conn: Conn):
        """T10: el plazo de garantía de una pieza que tiene más que la reparación (RD 1457/1986, art. 16.2)."""
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        if not conn.execute("SELECT 1 FROM orden_trabajo WHERE id = ? AND orden_id = ?",
                            (trabajo_id, orden_id)).fetchone():
            raise NoEncontrado("Esa pieza no es de esta orden.")
        with db.transaccion(conn):
            garantia_taller.apuntar_pieza(conn, trabajo_id, s.persona_id, datos.meses, datos.km, datos.nota,
                                          momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.get("/api/ordenes/{orden_id}/recambios/justificacion")
    def justificacion_recambios(orden_id: int, s: Ses, conn: Conn):
        """T10: el origen y la factura de cada repuesto de la orden (RD 1457/1986, art. 9.6). El coste, solo al jefe
        de taller, como en el resto de recambios (T8)."""
        modulo("ordenes")
        clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "ver")
        r = recambios_taller.justificacion(conn, orden_id, con_costes=s.rol == "admin")
        return _sin_cent(r) if es_mecanico_taller(s) else r  # L3: tampoco el precio de venta

    # --- Taller (T11, TA12): la factura de la orden y las piezas que no son nuevas ---
    # La emiten recepción o el jefe de taller, como el resto de facturas (N13). La conformidad de una pieza que no es
    # nueva la recogen ellos también (el cliente firma en la tablet). Todo deja rastro en los accesos del dueño.

    @app.get("/api/ordenes/{orden_id}/factura")
    def factura_de_orden(orden_id: int, s: Ses, conn: Conn):
        """La factura vigente de la orden, las rectificadas y el borrador de lo que llevará (RD 1457/1986, 15.1)."""
        modulo("ordenes")
        clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "ver")
        r = factura_taller.de_orden(conn, orden_id, datetime.fromisoformat(_ahora()))
        if r["borrador"] and s.rol not in ROLES_GESTION:
            r["borrador"]["siniestro"] = None  # T12: la valoración y la franquicia, solo recepción y jefe de taller
        return _factura_sin_importes(r) if es_mecanico_taller(s) else r

    @app.post("/api/ordenes/{orden_id}/factura", status_code=201)
    def emitir_factura_taller(orden_id: int, datos: FacturaTaller, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        dest = facturacion.Destinatario(**datos.destinatario.model_dump()) if datos.destinatario else None
        with db.transaccion(conn):
            fid = factura_taller.emitir(conn, orden_id, s.persona_id, datos.firma_taller_png_base64,
                                        datos.piezas_sustituidas, datos.piezas_quien, datos.tipo, dest,
                                        [c.model_dump() for c in datos.cargos],
                                        momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        # T12: en un siniestro con dos facturas, también la de la aseguradora
        otras = [x[0] for x in conn.execute("SELECT x.factura_id FROM siniestro_factura x JOIN siniestro_factura y"
                                            " ON y.orden_id = x.orden_id WHERE y.factura_id = ? AND x.factura_id != ?"
                                            " AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id ="
                                            " x.factura_id)", (fid, fid))]
        return {**facturacion.factura_completa(conn, fid),
                "otras": [facturacion.factura_completa(conn, x)["codigo"] for x in otras]}

    @app.post("/api/ordenes/{orden_id}/facturas/{factura_id}/cobro", status_code=201)
    def cobrar_factura_taller(orden_id: int, factura_id: int, datos: CobroFacturaTaller, s: Ses, conn: Conn):
        """T13: cobrar una factura del taller (entra en la caja del día). Recepción o el jefe de taller."""
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        if not conn.execute("SELECT 1 FROM orden_factura WHERE factura_id = ? AND orden_id = ?",
                            (factura_id, orden_id)).fetchone():
            raise NoEncontrado("Esa factura no es de esta orden.")
        with db.transaccion(conn):
            visto.cobro(datos.ya_vista, factura_taller.cobrado(conn, factura_id))
            factura_taller.cobrar(conn, factura_id, s.persona_id, [caja.Pago(**p.model_dump()) for p in datos.pagos],
                                  datos.nota, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/cobros-taller/{cobro_id}/anular")
    def anular_cobro_taller(cobro_id: int, datos: Anulacion, s: Ses, conn: Conn):
        """Repaso (22/12): un cobro apuntado por error se anula con el motivo, como en Reformas y como un ticket."""
        modulo("ordenes")
        gestion(s)
        with db.transaccion(conn):
            orden_id = factura_taller.anular_cobro(conn, cobro_id, s.persona_id, datos.motivo,
                                                   momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/ordenes/{orden_id}/trabajos/{trabajo_id}/procedencia", status_code=201)
    def procedencia_de_pieza(orden_id: int, trabajo_id: int, datos: ProcedenciaPieza, s: Ses, conn: Conn):
        """T11: conformidad escrita del cliente para montar una pieza que no es nueva (RD 1457/1986, art. 9.1)."""
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        if not conn.execute("SELECT 1 FROM orden_trabajo WHERE id = ? AND orden_id = ?",
                            (trabajo_id, orden_id)).fetchone():
            raise NoEncontrado("Esa pieza no es de esta orden.")
        with db.transaccion(conn):
            factura_taller.apuntar_procedencia(conn, trabajo_id, s.persona_id, datos.procedencia, datos.origen,
                                               datos.firmante_nombre, datos.firma_png_base64, datos.motivo,
                                               datos.afecta_seguridad, datos.garantia, datos.registro_especial,
                                               momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.get("/api/ordenes/{orden_id}/trabajos/{trabajo_id}/procedencia/documento")
    def documento_procedencia(orden_id: int, trabajo_id: int, s: Ses, conn: Conn):
        modulo("ordenes")
        clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "ver")
        if not conn.execute("SELECT 1 FROM orden_trabajo WHERE id = ? AND orden_id = ?",
                            (trabajo_id, orden_id)).fetchone():
            raise NoEncontrado("Esa pieza no es de esta orden.")
        return factura_taller.documento_procedencia(conn, trabajo_id)

    # --- Taller (T12, TA3): siniestros. Aseguradoras, el siniestro de la orden, la valoración y el reparto ---
    # Los apuntan recepción o el jefe de taller; cómo se factura (lo dice el asesor fiscal) solo lo cambia dirección.
    # El mecánico ve en la orden que es un siniestro y su perito, sin la valoración ni la franquicia (`_vista_orden`).

    @app.get("/api/taller/aseguradoras")
    def ver_aseguradoras(s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        return siniestro_taller.aseguradoras(conn)

    @app.post("/api/taller/aseguradoras", status_code=201)
    def nueva_aseguradora(datos: NuevaAseguradora, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        aid = siniestro_taller.crear_aseguradora(conn, datos.nombre, s.persona_id, datos.nif, datos.direccion,
                                                 datos.telefono, datos.email, datos.nota,
                                                 momento=datetime.fromisoformat(_ahora()))
        return {"id": aid, "aseguradoras": siniestro_taller.aseguradoras(conn)}

    @app.post("/api/taller/aseguradoras/{aseguradora_id}/activa")
    def activar_aseguradora(aseguradora_id: int, datos: AseguradoraActiva, s: Ses, conn: Conn):
        modulo("ordenes")
        direccion(s)
        siniestro_taller.cambiar_aseguradora(conn, aseguradora_id, datos.activa)
        return siniestro_taller.aseguradoras(conn)

    @app.post("/api/ordenes/{orden_id}/siniestro", status_code=201)
    def abrir_siniestro(orden_id: int, datos: NuevoSiniestro, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            siniestro_taller.abrir(conn, orden_id, s.persona_id, datos.aseguradora_id, datos.numero, datos.poliza,
                                   datos.fecha_siniestro, datos.perito_nombre, datos.perito_empresa,
                                   datos.perito_telefono, datos.perito_email, datos.nota,
                                   momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.post("/api/ordenes/{orden_id}/siniestro/valoracion", status_code=201)
    def valorar_siniestro(orden_id: int, datos: ValoracionPerito, s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        cliente_id = _orden_de(conn, orden_id)
        with db.transaccion(conn):
            siniestro_taller.valorar(conn, orden_id, s.persona_id, datos.importe_cent, datos.franquicia_cent,
                                     datos.perito_nombre, datos.fecha, datos.referencia, datos.nota,
                                     momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _vista_orden(conn, orden_id, s)

    @app.get("/api/taller/siniestros/ajuste")
    def ver_ajuste_siniestros(s: Ses, conn: Conn):
        modulo("ordenes")
        gestion(s)
        return siniestro_taller.ajuste(conn)

    @app.put("/api/taller/siniestros/ajuste")
    def guardar_ajuste_siniestros(datos: AjusteSiniestros, s: Ses, conn: Conn):
        modulo("ordenes")
        direccion(s)
        return siniestro_taller.guardar_forma(conn, datos.forma, datos.quien_lo_dijo, s.persona_id,
                                              momento=datetime.fromisoformat(_ahora()))

    @app.get("/api/taller/ajustes")
    def ver_ajustes_taller(s: Ses, conn: Conn):
        modulo("ordenes")
        return garantia_taller.ajustes(conn)

    @app.put("/api/taller/ajustes")
    def guardar_ajustes_taller(datos: AjustesTaller, s: Ses, conn: Conn):
        modulo("ordenes")
        direccion(s)
        return garantia_taller.guardar_ajustes(conn, datos.garantia_meses, datos.garantia_km,
                                               datos.estancia_dias_habiles, datos.estancia_precio_dia_cent)

    @app.get("/api/ordenes/{orden_id}/documentos/{tipo}")
    def documento_taller(orden_id: int, tipo: Literal["presupuesto", "renuncia", "resguardo"], s: Ses, conn: Conn,
                         id: int | None = None):
        modulo("ordenes")
        clientes.registrar_acceso(conn, s.persona_id, _orden_de(conn, orden_id), "ver")
        return presupuesto_taller.documento(conn, orden_id, tipo, id)

    # --- Importar y exportar (C1): solo dirección ---

    def _perfil_o_nada():
        return estado.perfil()

    @app.post("/api/importar/analizar")
    def analizar_importacion(datos: ArchivoImportar, s: Ses, conn: Conn):
        direccion(s)
        return importar.analizar(datos.contenido_base64, datos.nombre, datos.hoja, _perfil_o_nada())

    @app.post("/api/importar/vista")
    def vista_importacion(datos: Importacion, s: Ses, conn: Conn):
        direccion(s)
        leido = importar.leer(datos.contenido_base64, datos.nombre, datos.hoja)
        v = importar.vista(conn, datos.tipo, leido["filas"], datos.columnas, datos.con_titulos, _perfil_o_nada(),
                           _ahora())
        return importar.resumen_vista(v)

    @app.post("/api/importar", status_code=201)
    def hacer_importacion(datos: Importacion, s: Ses, conn: Conn):
        direccion(s)
        leido = importar.leer(datos.contenido_base64, datos.nombre, datos.hoja)
        return importar.importar(conn, datos.tipo, leido["filas"], datos.columnas, datos.nombre, s.persona_id,
                                 leido["hoja"], datos.con_titulos, _perfil_o_nada(), _ahora())

    @app.get("/api/importaciones")
    def ver_importaciones(s: Ses, conn: Conn):
        direccion(s)
        return {"importaciones": importar.historial(conn), "exportaciones": exportar.historial(conn)}

    @app.post("/api/importaciones/{importacion_id}/deshacer", status_code=201)
    def deshacer_importacion(importacion_id: int, s: Ses, conn: Conn):
        direccion(s)
        return importar.deshacer(conn, importacion_id, s.persona_id)

    @app.get("/api/exportar.zip")
    def exportar_centro(s: Ses, conn: Conn):
        direccion(s)
        perfil = _perfil_o_nada()
        etiquetas = {c.clave: c.etiqueta for c in perfil.campos_ficha} if perfil else {}
        sensibles = bool(perfil and any(c.sensible for c in perfil.campos_ficha))
        nombre, contenido = exportar.exportar(conn, s.persona_id, carpeta_archivos, etiquetas, sensibles,
                                              con_animales=bool(perfil and "animales" in perfil.modulos),
                                              con_vehiculos=bool(perfil and "vehiculos" in perfil.modulos),
                                              con_obras=bool(perfil and "obras" in perfil.modulos),
                                              con_coches=bool(perfil and "coches" in perfil.modulos),
                                              modulos=set(perfil.modulos) if perfil else None)
        return Response(contenido, media_type="application/zip", headers={
            "Content-Disposition": f'attachment; filename="{nombre}"', "Cache-Control": "no-store"})

    # --- Informes, gastos e impuestos (C3): solo dirección ---

    def _csv(cuerpo: str, nombre: str) -> PlainTextResponse:
        return PlainTextResponse("\ufeff" + cuerpo, media_type="text/csv; charset=utf-8", headers={
            "Content-Disposition": f'attachment; filename="{nombre}"', "Cache-Control": "no-store"})

    @app.get("/api/informes")
    def ver_informes(desde: str, hasta: str, s: Ses, conn: Conn):
        if s.rol != "admin":
            raise Prohibido("Los informes del centro son solo para dirección.")
        return informes.resumen(conn, desde, hasta)

    @app.get("/api/informes/{tabla}.csv")
    def informe_csv(tabla: str, desde: str, hasta: str, s: Ses, conn: Conn):
        if s.rol != "admin":
            raise Prohibido("Los informes del centro son solo para dirección.")
        return _csv(informes.informe_csv(conn, desde, hasta, tabla), f"informe-{tabla}-{desde}-{hasta}.csv")

    def _solo_direccion_gastos(s: Sesion) -> None:
        if s.rol != "admin":
            raise Prohibido("Los gastos y los impuestos del centro son solo para dirección.")

    @app.get("/api/gastos")
    def ver_gastos(desde: str, hasta: str, s: Ses, conn: Conn, borrados: bool = False):
        _solo_direccion_gastos(s)
        return {**gastos.lista(conn, desde, hasta, borrados),
                "categorias": [{"codigo": c, "nombre": n, "tipo_iva_bp": t} for c, n, t in gastos.CATEGORIAS],
                "puede_adjuntar": carpeta_archivos is not None}

    @app.get("/api/gastos.csv")
    def gastos_csv(desde: str, hasta: str, s: Ses, conn: Conn):
        _solo_direccion_gastos(s)
        return _csv(gastos.lista_csv(conn, desde, hasta), f"libro-gastos-{desde}-{hasta}.csv")

    @app.post("/api/gastos", status_code=201)
    def nuevo_gasto(datos: GastoNuevo, s: Ses, conn: Conn):
        _solo_direccion_gastos(s)
        gid = gastos.apuntar(conn, s.persona_id, carpeta=carpeta_archivos, **datos.model_dump())
        return {"id": gid}

    @app.post("/api/gastos/{gasto_id}/corregir", status_code=201)
    def corregir_gasto(gasto_id: int, datos: GastoNuevo, s: Ses, conn: Conn):
        _solo_direccion_gastos(s)
        gid = gastos.apuntar(conn, s.persona_id, carpeta=carpeta_archivos, corrige_id=gasto_id, **datos.model_dump())
        return {"id": gid}

    @app.post("/api/gastos/{gasto_id}/borrar")
    def borrar_gasto(gasto_id: int, datos: GastoBorrar, s: Ses, conn: Conn):
        _solo_direccion_gastos(s)
        gastos.borrar(conn, gasto_id, s.persona_id, datos.motivo)
        return {"ok": True}

    @app.get("/api/gastos/{gasto_id}/documento")
    def documento_gasto(gasto_id: int, s: Ses, conn: Conn):
        _solo_direccion_gastos(s)
        mime, contenido = gastos.adjunto(conn, carpeta_archivos, gasto_id)
        return Response(contenido, media_type=mime, headers={
            "Content-Disposition": f'inline; filename="gasto-{gasto_id}"', "Cache-Control": "no-store"})

    @app.get("/api/impuestos")
    def ver_impuestos(anio: int, trimestre: int, s: Ses, conn: Conn):
        _solo_direccion_gastos(s)
        return gastos.resumen_trimestre(conn, anio, trimestre)

    @app.get("/api/impuestos.csv")
    def impuestos_csv(anio: int, trimestre: int, s: Ses, conn: Conn):
        _solo_direccion_gastos(s)
        return _csv(gastos.resumen_csv(conn, anio, trimestre), f"resumen-{anio}-{trimestre}T.csv")

    # --- Alojamientos (A1, AL7 y AL8): datos del alojamiento, unidades y reservas a mano ---
    # Lo que pide el RD 933/2021 (art. 5.4 y anexo I, incisos A.1, A.2, A.4 y B.1, B.2) está en `alojamientos.py`.
    # Recepción y el dueño ven y apuntan las reservas; los datos del alojamiento y las unidades los cambia el dueño
    # (el número de documento del titular no profesional, B.1.e, solo lo ve él). Limpieza no ve nada de esto: ni
    # huéspedes ni importes (`es_limpieza`); sus limpiezas van en su pantalla (A5). Ver una reserva deja rastro en los
    # accesos de la ficha del titular, como una obra o un coche.

    def _reserva_cliente(conn: sqlite3.Connection, reserva_id: int) -> int:
        f = conn.execute("SELECT cliente_id FROM reserva WHERE id = ?", (reserva_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe la reserva {reserva_id}.")
        return f["cliente_id"]

    def _reserva_completa(conn: sqlite3.Connection, reserva_id: int) -> dict:
        ahora = datetime.fromisoformat(_ahora())
        return {**alojamientos.reserva(conn, reserva_id),
                "llegada_apuntada": alojamientos.llegada_apuntada(conn, reserva_id) is not None,
                # A2 (art. 6.3): las dos comunicaciones de 24 horas, para verlas desde la ficha de la reserva.
                "plazos": alojamientos_parte.plazos(conn, reserva_id, ahora),
                # A3: lo que choca con un calendario de Airbnb, Booking o Vrbo importado (se avisa, no se impide).
                "solapes": alojamientos_calendario.solapes_de_reserva(conn, reserva_id, ahora.date())}

    def _alojamiento_visto(s: Sesion, conn: sqlite3.Connection) -> dict:
        r = alojamientos.presenta(conn)
        if r["alojamiento"] and s.rol != "admin":
            r["alojamiento"]["documento"] = None  # B.1.e: el documento del titular, solo el dueño
        return {**r, "tipos_documento": alojamientos.TIPOS_DOCUMENTO, "sexos": alojamientos.SEXOS}

    @app.get("/api/alojamiento")
    def ver_alojamiento(s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        return _alojamiento_visto(s, conn)

    @app.put("/api/alojamiento")
    def guardar_alojamiento(datos: AlojamientoDatos, s: Ses, conn: Conn):
        modulo("reservas")
        direccion(s)
        with db.transaccion(conn):
            alojamientos.guardar_alojamiento(conn, datos.model_dump(exclude_unset=True), s.persona_id,
                                             datetime.fromisoformat(_ahora()))
        return _alojamiento_visto(s, conn)

    @app.get("/api/unidades")
    def ver_unidades(s: Ses, conn: Conn, bajas: bool = False):
        modulo("reservas")
        gestion(s)
        return {"unidades": alojamientos.unidades(conn, con_bajas=bajas), "tipos": alojamientos.TIPOS_UNIDAD,
                "profesional": alojamientos.es_profesional(conn)}

    @app.post("/api/unidades", status_code=201)
    def nueva_unidad(datos: UnidadDatos, s: Ses, conn: Conn):
        modulo("reservas")
        direccion(s)
        with db.transaccion(conn):
            uid = alojamientos.crear_unidad(conn, datos.model_dump(exclude_none=True), datetime.fromisoformat(_ahora()))
        return alojamientos.unidad(conn, uid)

    @app.patch("/api/unidades/{unidad_id}")
    def cambiar_unidad(unidad_id: int, datos: UnidadDatos, s: Ses, conn: Conn):
        modulo("reservas")
        direccion(s)
        cambios = datos.model_dump(exclude_unset=True)
        for c in ("hora_llegada", "hora_salida", "nombre", "tipo", "plazas"):  # obligatorios: no se vacían
            if c in cambios and cambios[c] is None:
                cambios.pop(c)
        with db.transaccion(conn):
            alojamientos.cambiar_unidad(conn, unidad_id, cambios, _hoy())
        return alojamientos.unidad(conn, unidad_id)

    @app.post("/api/unidades/{unidad_id}/baja")
    def baja_unidad(unidad_id: int, datos: Motivo, s: Ses, conn: Conn):
        modulo("reservas")
        direccion(s)
        with db.transaccion(conn):
            alojamientos.baja_unidad(conn, unidad_id, datos.motivo, _hoy())
        return alojamientos.unidad(conn, unidad_id)

    @app.get("/api/reservas")
    def ver_reservas(s: Ses, conn: Conn, desde: str | None = None, dias: int = 14):
        """El calendario por unidad: unidades de alta y reservas confirmadas que tocan alguna noche del tramo."""
        modulo("reservas")
        gestion(s)
        r = alojamientos.calendario(conn, _dia(desde), dias)
        return {**r, "origenes": alojamientos.ORIGENES, "tipos": alojamientos.TIPOS_UNIDAD,
                "profesional": alojamientos.es_profesional(conn)}

    @app.get("/api/clientes/{cliente_id}/reservas")
    def ver_reservas_cliente(cliente_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        _cliente_existe(conn, cliente_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return {"reservas": alojamientos.de_cliente(conn, cliente_id), "origenes": alojamientos.ORIGENES}

    @app.post("/api/clientes/{cliente_id}/reservas", status_code=201)
    def nueva_reserva(cliente_id: int, datos: ReservaDatos, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        d = datos.model_dump(exclude_none=True)
        d.pop("motivo", None)
        with db.transaccion(conn):
            rid = alojamientos.crear_reserva(conn, cliente_id, d, s.persona_id, datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"id": rid, **_reserva_completa(conn, rid)}

    @app.get("/api/reservas/{reserva_id}")
    def ver_reserva(reserva_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        clientes.registrar_acceso(conn, s.persona_id, _reserva_cliente(conn, reserva_id), "ver")
        return _reserva_completa(conn, reserva_id)

    @app.patch("/api/reservas/{reserva_id}")
    def cambiar_reserva(reserva_id: int, datos: ReservaDatos, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        cambios = datos.model_dump(exclude_unset=True)
        motivo, vista = cambios.pop("motivo", None), cambios.pop("version_vista", None)
        with db.transaccion(conn):
            alojamientos.cambiar_reserva(conn, reserva_id, cambios, s.persona_id, motivo,
                                         datetime.fromisoformat(_ahora()), version_vista=vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _reserva_completa(conn, reserva_id)

    @app.post("/api/reservas/{reserva_id}/anular")
    def anular_reserva(reserva_id: int, datos: AnulacionReserva, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        if datos.llegada_por_error:
            direccion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        with db.transaccion(conn):
            alojamientos.anular_reserva(conn, reserva_id, datos.motivo, s.persona_id, datetime.fromisoformat(_ahora()),
                                        llegada_por_error=datos.llegada_por_error)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _reserva_completa(conn, reserva_id)

    # --- Alojamientos (A7, AL6 y AL16): la factura de la estancia con el IVA de cada reserva ---
    # Lo que piden las normas está en `alojamientos_factura.py` con su artículo (Ley 37/1992, arts. 20.Uno.23.º e',
    # 75.Uno.7.º y 91.Uno.2.2.º; RD 1619/2012, arts. 4.1, 6.1 y 7). Recepción y el dueño ven la propuesta y facturan
    # con ella; lo que se dice de cada unidad y elegir otro IVA (o facturar sin propuesta) es del dueño. Limpieza, nada.
    # Todo deja rastro en los accesos de la ficha del titular.

    @app.get("/api/reservas/{reserva_id}/factura")
    def ver_factura_estancia(reserva_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        clientes.registrar_acceso(conn, s.persona_id, _reserva_cliente(conn, reserva_id), "ver")
        return alojamientos_factura.de_reserva(conn, reserva_id)

    @app.post("/api/reservas/{reserva_id}/factura", status_code=201)
    def emitir_factura_estancia(reserva_id: int, datos: FacturaEstancia, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        with db.transaccion(conn):
            fid = alojamientos_factura.emitir(
                conn, reserva_id, s.persona_id, datos.regimen, datos.tipo,
                datos.destinatario.model_dump() if datos.destinatario else None, datos.motivo,
                puede_elegir=s.rol == "admin", momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"factura_id": fid, "documento": alojamientos_factura.documento(conn, fid),
                **alojamientos_factura.de_reserva(conn, reserva_id)}

    @app.get("/api/facturas-estancia/{factura_id}")
    def documento_factura_estancia(factura_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        d = alojamientos_factura.documento(conn, factura_id)
        clientes.registrar_acceso(conn, s.persona_id, _reserva_cliente(conn, d["reserva_id"]), "ver")
        return d

    @app.post("/api/facturas-estancia/{factura_id}/rectificar", status_code=201)
    def rectificar_factura_estancia(factura_id: int, datos: Anulacion, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        d = alojamientos_factura.documento(conn, factura_id)
        with db.transaccion(conn):
            alojamientos_factura.rectificar(conn, factura_id, datos.motivo, s.persona_id,
                                            momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, _reserva_cliente(conn, d["reserva_id"]), "cambiar")
        return alojamientos_factura.de_reserva(conn, d["reserva_id"])

    @app.put("/api/unidades/{unidad_id}/iva")
    def guardar_iva_unidad(unidad_id: int, datos: UnidadIva, s: Ses, conn: Conn):
        modulo("reservas")
        direccion(s)
        with db.transaccion(conn):
            return alojamientos_factura.guardar_iva_unidad(conn, unidad_id, datos.model_dump(), s.persona_id,
                                                           datetime.fromisoformat(_ahora()))

    # --- Alojamientos (A5): parte de viajeros, calendarios de las plataformas y limpiezas, en pantalla ---
    # Todo lo que piden las normas ya está en los módulos, con su artículo: el parte en `alojamientos_parte.py` (RD
    # 933/2021, arts. 4.2, 4.3, 6.3 y anexo I A.3, A.4, B.3 y B.4), los calendarios en `alojamientos_calendario.py`
    # (RFC 5545) y las limpiezas en `alojamientos_salida.py`. Aquí solo se ponen detrás de la sesión y del rol:
    # - El parte (con el documento descifrado) lo ven y lo rellenan recepción y el dueño; ver o cambiar un parte deja
    #   rastro en los accesos de la ficha del titular. Limpieza nunca lo ve (`gestion`).
    # - **Nada se envía a SES.Hospedajes**: el formato del servicio web no se ha leído (AL1 ◐). El parte sale como
    #   resumen para copiar a mano y se apunta cuándo se comunicó (art. 6.3). Pedir el envío devuelve el porqué.
    # - El enlace .ics de las plataformas no se lee (D-044 sin escribir): se importa el archivo descargado.
    # - Limpieza ve sus limpiezas y las libres, con la unidad y no los viajeros (`alojamientos_salida._presenta`).

    def _parte_meta(conn: sqlite3.Connection) -> dict:
        profesional = alojamientos.es_profesional(conn)
        return {"campos": [{"campo": c, "texto": t, "inciso": (a if profesional else b)}
                           for c, t, a, b in alojamientos_parte.CAMPOS_VIAJERO if (a if profesional else b)],
                "puede_no_constar": sorted(alojamientos_parte.PUEDE_NO_CONSTAR),
                "tipos_pago": alojamientos_parte.TIPOS_PAGO, "tipos_documento": alojamientos.TIPOS_DOCUMENTO,
                "sexos": alojamientos.SEXOS, "edad_firma": alojamientos_parte.EDAD_FIRMA}

    def _parte_completo(conn: sqlite3.Connection, reserva_id: int) -> dict:
        ahora = datetime.fromisoformat(_ahora())
        return {**alojamientos_parte.parte(conn, reserva_id), **_parte_meta(conn),
                "estancia": alojamientos.reserva(conn, reserva_id),
                "plazos": alojamientos_parte.plazos(conn, reserva_id, ahora),
                "llegada_apuntada": alojamientos.llegada_apuntada(conn, reserva_id) is not None}

    @app.get("/api/reservas/{reserva_id}/parte")
    def ver_parte(reserva_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        clientes.registrar_acceso(conn, s.persona_id, _reserva_cliente(conn, reserva_id), "ver")
        return _parte_completo(conn, reserva_id)

    @app.post("/api/reservas/{reserva_id}/viajeros", status_code=201)
    def nuevo_viajero(reserva_id: int, datos: ViajeroDatos, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        with db.transaccion(conn):
            alojamientos_parte.guardar_viajero(conn, reserva_id,
                                               datos.model_dump(exclude_none=True, exclude={"huella_vista"}),
                                               s.persona_id, momento=datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _parte_completo(conn, reserva_id)

    @app.patch("/api/reservas/{reserva_id}/viajeros/{viajero_id}")
    def cambiar_viajero(reserva_id: int, viajero_id: int, datos: ViajeroDatos, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        with db.transaccion(conn):
            alojamientos_parte.guardar_viajero(conn, reserva_id,
                                               datos.model_dump(exclude_unset=True, exclude={"huella_vista"}),
                                               s.persona_id, viajero_id=viajero_id,
                                               momento=datetime.fromisoformat(_ahora()),
                                               huella_vista=datos.huella_vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _parte_completo(conn, reserva_id)

    @app.post("/api/reservas/{reserva_id}/viajeros/{viajero_id}/documento-visto")
    def viajero_documento_visto(reserva_id: int, viajero_id: int, s: Ses, conn: Conn,
                                datos: DocumentoVisto | None = None):
        """Art. 4.3: recepción ha visto el documento y los datos coinciden."""
        modulo("reservas")
        gestion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        f = conn.execute("SELECT reserva_id FROM viajero WHERE id = ?", (viajero_id,)).fetchone()
        if not f or f["reserva_id"] != reserva_id:
            raise NoEncontrado("Ese viajero no es de esta reserva.")
        with db.transaccion(conn):
            alojamientos_parte.documento_visto(conn, viajero_id, s.persona_id, datetime.fromisoformat(_ahora()),
                                               datos.huella_vista if datos else None)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _parte_completo(conn, reserva_id)

    # AL11 (A8): firma del parte en la tablet (`alojamientos_firma.py`, RD 933/2021, art. 4.2). Recepción y el dueño;
    # el texto que se firma lleva el documento y se guarda cifrado. Firmar o ver una firma deja rastro en el titular.
    def _viajero_de(conn: sqlite3.Connection, reserva_id: int, viajero_id: int) -> None:
        f = conn.execute("SELECT reserva_id FROM viajero WHERE id = ?", (viajero_id,)).fetchone()
        if not f or f["reserva_id"] != reserva_id:
            raise NoEncontrado("Ese viajero no es de esta reserva.")

    @app.get("/api/reservas/{reserva_id}/viajeros/{viajero_id}/texto-firma")
    def texto_firma_viajero(reserva_id: int, viajero_id: int, s: Ses, conn: Conn):
        """Lo que va a firmar el viajero, para leerlo antes en la tablet."""
        modulo("reservas")
        gestion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        _viajero_de(conn, reserva_id, viajero_id)
        clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        texto = alojamientos_firma.cuerpo(conn, reserva_id, viajero_id)
        return {"texto": texto, "huella": visto.huella(texto)}

    @app.post("/api/reservas/{reserva_id}/viajeros/{viajero_id}/firma", status_code=201)
    def firmar_parte_viajero(reserva_id: int, viajero_id: int, datos: FirmaParte, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        _viajero_de(conn, reserva_id, viajero_id)
        with db.transaccion(conn):
            alojamientos_firma.firmar(conn, reserva_id, viajero_id, datos.firma_png_base64, s.persona_id,
                                      datetime.fromisoformat(_ahora()), datos.huella_vista)
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _parte_completo(conn, reserva_id)

    @app.get("/api/reservas/{reserva_id}/firmas/{firma_id}")
    def ver_firma_parte(reserva_id: int, firma_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        clientes.registrar_acceso(conn, s.persona_id, _reserva_cliente(conn, reserva_id), "ver")
        return alojamientos_firma.ver(conn, reserva_id, firma_id)

    @app.put("/api/reservas/{reserva_id}/pago")
    def guardar_pago_estancia(reserva_id: int, datos: PagoEstancia, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        with db.transaccion(conn):
            alojamientos_parte.guardar_pago(conn, reserva_id, datos.model_dump(), s.persona_id,
                                            datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return _parte_completo(conn, reserva_id)

    @app.post("/api/reservas/{reserva_id}/llegada")
    def llegada_estancia(reserva_id: int, s: Ses, conn: Conn, datos: LlegadaEstancia | None = None):
        """Art. 6.3 b): han llegado (ahora, o cuando se diga); empieza el plazo de 24 horas para comunicarlo."""
        modulo("reservas")
        gestion(s)
        _reserva_cliente(conn, reserva_id)
        try:
            cuando = datetime.fromisoformat(datos.cuando) if datos and datos.cuando else None
        except ValueError:
            raise DatoNoValido("Esa fecha y hora de llegada no existen.") from None
        with db.transaccion(conn):
            alojamientos_parte.registrar_llegada(conn, reserva_id, s.persona_id, datetime.fromisoformat(_ahora()),
                                                 cuando)
        return _parte_completo(conn, reserva_id)

    @app.post("/api/reservas/{reserva_id}/comunicado")
    def comunicado_estancia(reserva_id: int, datos: Comunicado, s: Ses, conn: Conn):
        """Art. 6.3: apunta que ese momento ya se comunicó a mano en SES.Hospedajes, con su justificante."""
        modulo("reservas")
        gestion(s)
        _reserva_cliente(conn, reserva_id)
        with db.transaccion(conn):
            alojamientos_parte.apuntar_comunicado(conn, reserva_id, datos.version, s.persona_id, datos.justificante,
                                                  datetime.fromisoformat(_ahora()))
        return _parte_completo(conn, reserva_id)

    @app.post("/api/reservas/{reserva_id}/enviar-parte")
    def enviar_parte(reserva_id: int, s: Ses, conn: Conn):
        """Apagado (AL1 ◐): sin el formato oficial de SES.Hospedajes no se envía nada. Responde con el porqué."""
        modulo("reservas")
        gestion(s)
        _reserva_cliente(conn, reserva_id)
        alojamientos_parte.enviar(conn, reserva_id)

    # --- Alojamientos (A6, AL12): conservación del parte ---
    # Las normas están en `alojamientos_conservacion.py` (RD 933/2021, art. 5.3 y 5.4; Código Civil, art. 5.1; RGPD,
    # art. 5.1.e; LO 3/2018, arts. 32 y 72.1). Solo el dueño: el programa **propone** y él confirma; nada se bloquea ni
    # se destruye solo. Un parte bloqueado ya no se ve en el programa y solo se abre para una autoridad, apuntando cuál
    # y por qué, con rastro en los accesos del titular.

    @app.get("/api/alojamiento/conservacion")
    def conservacion_partes(s: Ses, conn: Conn):
        modulo("reservas")
        direccion(s)
        hoy = _hoy()
        return {"propuestas": alojamientos_conservacion.propuestas(conn, hoy),
                "bloqueados": alojamientos_conservacion.bloqueados(conn, hoy),
                "profesional": alojamientos.es_profesional(conn), "anios": alojamientos_conservacion.ANIOS_CONSERVAR,
                "anios_bloqueo": alojamientos_conservacion.ANIOS_BLOQUEO}

    @app.post("/api/reservas/{reserva_id}/bloquear-parte")
    def bloquear_parte(reserva_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        direccion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        with db.transaccion(conn):
            b = alojamientos_conservacion.bloquear(conn, reserva_id, s.persona_id, _hoy(),
                                                   datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return b

    @app.post("/api/reservas/{reserva_id}/destruir-parte")
    def destruir_parte(reserva_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        direccion(s)
        _reserva_cliente(conn, reserva_id)
        with db.transaccion(conn):
            return alojamientos_conservacion.destruir(conn, reserva_id, s.persona_id, _hoy(),
                                                      datetime.fromisoformat(_ahora()))

    @app.post("/api/reservas/{reserva_id}/parte-bloqueado")
    def parte_bloqueado_autoridad(reserva_id: int, datos: PeticionAutoridad, s: Ses, conn: Conn):
        """LO 3/2018, art. 32.2: solo para jueces, Fiscalía o autoridades, con cuál y por qué. Queda apuntado."""
        modulo("reservas")
        direccion(s)
        cliente_id = _reserva_cliente(conn, reserva_id)
        with db.transaccion(conn):
            d = alojamientos_conservacion.abrir_para_autoridad(conn, reserva_id, datos.autoridad, datos.motivo,
                                                                s.persona_id, datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "ver")
        return d

    @app.get("/api/alojamiento/avisos")
    def avisos_alojamiento(s: Ses, conn: Conn):
        """Lo que vence (art. 6.3), las llegadas con el parte incompleto (AL2) y los solapes con las plataformas."""
        modulo("reservas")
        gestion(s)
        ahora = datetime.fromisoformat(_ahora())
        solapes = []
        for u in alojamientos.unidades(conn):
            solapes += [{**x, "unidad": u["nombre"], "unidad_id": u["id"]}
                        for x in alojamientos_calendario.solapes(conn, u["id"], ahora.date())]
        return {"comunicar": alojamientos_parte.pendientes(conn, ahora),
                "llegadas": alojamientos_parte.avisos_llegada(conn, ahora.date()), "solapes": solapes}

    # Calendarios de Airbnb, Booking.com y Vrbo (A3, AL3 y AL14)

    def _ics(datos: ArchivoIcs) -> bytes:
        try:
            contenido = base64.b64decode(datos.contenido_base64, validate=True)
        except (binascii.Error, ValueError):
            raise DatoNoValido("El archivo no llega bien (base64 no válido).") from None
        if len(contenido) > alojamientos_calendario.MAX_BYTES:
            raise DatoNoValido("El archivo pasa de 2 MB: no parece un calendario de una sola unidad.")
        return contenido

    def _calendarios_unidad(conn: sqlite3.Connection, unidad_id: int) -> dict:
        hoy = datetime.fromisoformat(_ahora()).date()
        return {"unidad": alojamientos.unidad(conn, unidad_id),
                "calendarios": alojamientos_calendario.calendarios(conn, unidad_id),
                "bloqueos": alojamientos_calendario.bloqueos(conn, unidad_id, hoy, con_retirados=True),
                "solapes": alojamientos_calendario.solapes(conn, unidad_id, hoy),
                "origenes": alojamientos_calendario.ORIGENES,
                "enlace_encendido": alojamientos_calendario.ENLACE_ENCENDIDO}

    def _calendario_unidad(conn: sqlite3.Connection, calendario_id: int) -> int:
        f = conn.execute("SELECT unidad_id FROM calendario_externo WHERE id = ?", (calendario_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe el calendario {calendario_id}.")
        return f["unidad_id"]

    def _bloqueo_unidad(conn: sqlite3.Connection, bloqueo_id: int) -> int:
        f = conn.execute("SELECT c.unidad_id FROM bloqueo_externo b JOIN calendario_externo c"
                         " ON c.id = b.calendario_id WHERE b.id = ?", (bloqueo_id,)).fetchone()
        if not f:
            raise NoEncontrado(f"No existe el bloqueo {bloqueo_id}.")
        return f["unidad_id"]

    @app.get("/api/unidades/{unidad_id}/calendarios")
    def ver_calendarios(unidad_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        return _calendarios_unidad(conn, unidad_id)

    @app.post("/api/unidades/{unidad_id}/calendarios", status_code=201)
    def nuevo_calendario(unidad_id: int, datos: CalendarioNuevo, s: Ses, conn: Conn):
        modulo("reservas")
        direccion(s)
        with db.transaccion(conn):
            alojamientos_calendario.crear_calendario(conn, unidad_id, datos.origen, s.persona_id, datos.nombre,
                                                     datos.enlace, datetime.fromisoformat(_ahora()))
        return _calendarios_unidad(conn, unidad_id)

    @app.post("/api/calendarios/{calendario_id}/vista-previa")
    def vista_previa_calendario(calendario_id: int, datos: ArchivoIcs, s: Ses, conn: Conn):
        """Lo que haría importar el archivo, sin tocar nada."""
        modulo("reservas")
        gestion(s)
        return alojamientos_calendario.vista_previa(conn, calendario_id, _ics(datos),
                                                    datetime.fromisoformat(_ahora()).date())

    @app.post("/api/calendarios/{calendario_id}/importar")
    def importar_calendario(calendario_id: int, datos: ArchivoIcs, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        unidad_id = _calendario_unidad(conn, calendario_id)
        with db.transaccion(conn):
            resultado = alojamientos_calendario.importar(conn, calendario_id, _ics(datos), s.persona_id,
                                                         datos.archivo, datetime.fromisoformat(_ahora()))
        return {"resultado": resultado, **_calendarios_unidad(conn, unidad_id)}

    @app.post("/api/calendarios/{calendario_id}/actualizar")
    def actualizar_calendario(calendario_id: int, s: Ses, conn: Conn):
        """Leer el enlace es salir a internet: apagado hasta D-044. Responde con el porqué."""
        modulo("reservas")
        gestion(s)
        return alojamientos_calendario.actualizar_desde_enlace(conn, calendario_id, s.persona_id)

    @app.get("/api/unidades/{unidad_id}/calendario.ics")
    def exportar_calendario(unidad_id: int, s: Ses, conn: Conn, para: str | None = None):
        """RFC 5545: cada noche ocupada sale «Ocupado», sin ningún dato del huésped."""
        modulo("reservas")
        gestion(s)
        momento = datetime.fromisoformat(_ahora()).astimezone()
        cuerpo = alojamientos_calendario.exportar_ics(conn, unidad_id, para or None, momento)
        nombre = alojamientos_calendario.nombre_archivo(conn, unidad_id)
        return Response(cuerpo, media_type="text/calendar; charset=utf-8", headers={
            "Content-Disposition": f'attachment; filename="{nombre}"', "Cache-Control": "no-store"})

    @app.post("/api/bloqueos/{bloqueo_id}/completar", status_code=201)
    def completar_bloqueo(bloqueo_id: int, datos: CompletarBloqueo, s: Ses, conn: Conn):
        """Crea la reserva de un bloqueo de plataforma con quién viene (para el parte)."""
        modulo("reservas")
        gestion(s)
        unidad_id = _bloqueo_unidad(conn, bloqueo_id)
        _cliente_existe(conn, datos.cliente_id)
        d = datos.model_dump(exclude_none=True)
        cliente_id = d.pop("cliente_id")
        with db.transaccion(conn):
            rid = alojamientos_calendario.completar(conn, bloqueo_id, cliente_id, d, s.persona_id,
                                                    datetime.fromisoformat(_ahora()))
            clientes.registrar_acceso(conn, s.persona_id, cliente_id, "cambiar")
        return {"reserva_id": rid, **_calendarios_unidad(conn, unidad_id)}

    @app.post("/api/bloqueos/{bloqueo_id}/enlazar")
    def enlazar_bloqueo(bloqueo_id: int, datos: EnlazarBloqueo, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        unidad_id = _bloqueo_unidad(conn, bloqueo_id)
        with db.transaccion(conn):
            alojamientos_calendario.enlazar(conn, bloqueo_id, datos.reserva_id, s.persona_id,
                                            datetime.fromisoformat(_ahora()))
        return _calendarios_unidad(conn, unidad_id)

    @app.post("/api/bloqueos/{bloqueo_id}/no-es-problema")
    def bloqueo_no_es_problema(bloqueo_id: int, datos: Motivo, s: Ses, conn: Conn):
        modulo("reservas")
        gestion(s)
        unidad_id = _bloqueo_unidad(conn, bloqueo_id)
        with db.transaccion(conn):
            alojamientos_calendario.no_es_problema(conn, bloqueo_id, datos.motivo, s.persona_id,
                                                   datetime.fromisoformat(_ahora()))
        return _calendarios_unidad(conn, unidad_id)

    # Limpiezas (A4, AL4 y AL15) y peticiones de reseña (AL5). Quién puede qué lo dice `alojamientos_salida`.

    @app.get("/api/limpiezas")
    def ver_limpiezas(s: Ses, conn: Conn, desde: str | None = None, dias: int = 7):
        """Limpieza: las suyas y las libres (sin viajeros). Dueño y recepción: todas, el estado de cada unidad, quién
        limpia, la lista de comprobación y las peticiones de reseña preparadas."""
        modulo("reservas")
        ahora = datetime.fromisoformat(_ahora())
        if es_limpieza(s):
            return {"mias": alojamientos_salida.para_mi(conn, s.persona_id, ahora.date(), max(1, min(dias, 14)))}
        inicio = _dia(desde) if desde else ahora.date()
        equipo = _filas(conn.execute("SELECT id, nombre FROM persona WHERE rol = ? AND activa = 1 ORDER BY nombre",
                                     (alojamientos_salida.ROL_LIMPIEZA,)))
        return {"limpiezas": alojamientos_salida.lista(conn, inicio, inicio + timedelta(days=max(1, dias) - 1),
                                                       s.persona_id),
                "desde": inicio.isoformat(), "dias": dias, "unidades": alojamientos_salida.estado_unidades(conn, ahora),
                "equipo": equipo, "plantilla": alojamientos_salida.plantilla(conn),
                "resenas": alojamientos_salida.resenas(conn), "config_resena": alojamientos_salida.config_resena(conn)}

    @app.get("/api/limpiezas/{limpieza_id}")
    def ver_limpieza(limpieza_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        return alojamientos_salida.ficha(conn, limpieza_id, s.persona_id)

    @app.post("/api/limpiezas", status_code=201)
    def pedir_limpieza(datos: LimpiezaNueva, s: Ses, conn: Conn):
        modulo("reservas")
        with db.transaccion(conn):
            lid = alojamientos_salida.pedir(conn, datos.unidad_id, datos.dia, datos.encargo, s.persona_id,
                                            datetime.fromisoformat(_ahora()))
        return alojamientos_salida.ficha(conn, lid, s.persona_id)

    def _limpieza(limpieza_id: int, s: Sesion, conn: sqlite3.Connection, hacer: Callable[[], object]) -> dict:
        modulo("reservas")
        with db.transaccion(conn):
            hacer()
        return alojamientos_salida.ficha(conn, limpieza_id, s.persona_id)

    @app.post("/api/limpiezas/{limpieza_id}/asignar")
    def asignar_limpieza(limpieza_id: int, datos: AsignarLimpieza, s: Ses, conn: Conn):
        return _limpieza(limpieza_id, s, conn, lambda: alojamientos_salida.asignar(
            conn, limpieza_id, datos.persona_id, s.persona_id))

    @app.post("/api/limpiezas/{limpieza_id}/quedarme")
    def quedarse_limpieza(limpieza_id: int, s: Ses, conn: Conn):
        return _limpieza(limpieza_id, s, conn, lambda: alojamientos_salida.quedarse(conn, limpieza_id, s.persona_id))

    @app.post("/api/limpiezas/{limpieza_id}/empezar")
    def empezar_limpieza(limpieza_id: int, s: Ses, conn: Conn):
        return _limpieza(limpieza_id, s, conn, lambda: alojamientos_salida.empezar(
            conn, limpieza_id, s.persona_id, datetime.fromisoformat(_ahora())))

    @app.post("/api/limpiezas/{limpieza_id}/puntos/{punto_id}")
    def marcar_punto_limpieza(limpieza_id: int, punto_id: int, datos: PuntoLimpieza, s: Ses, conn: Conn):
        return _limpieza(limpieza_id, s, conn, lambda: alojamientos_salida.marcar_punto(
            conn, limpieza_id, punto_id, datos.hecho, s.persona_id, datetime.fromisoformat(_ahora())))

    @app.post("/api/limpiezas/{limpieza_id}/fotos", status_code=201)
    def foto_limpieza(limpieza_id: int, datos: FotoLimpieza, s: Ses, conn: Conn):
        return _limpieza(limpieza_id, s, conn, lambda: alojamientos_salida.anadir_foto(
            conn, carpeta(), limpieza_id, datos.contenido_base64, s.persona_id, datos.nota,
            datetime.fromisoformat(_ahora())))

    @app.get("/api/limpiezas/fotos/{foto_id}")
    def bajar_foto_limpieza(foto_id: int, s: Ses, conn: Conn):
        modulo("reservas")
        fila, contenido = alojamientos_salida.leer_foto(conn, carpeta(), foto_id, s.persona_id)
        return Response(contenido, media_type=fila["mime"], headers={
            "Content-Disposition": f'inline; filename="limpieza-foto-{foto_id}"', "Cache-Control": "no-store"})

    @app.post("/api/limpiezas/{limpieza_id}/terminar")
    def terminar_limpieza(limpieza_id: int, datos: TerminarLimpieza, s: Ses, conn: Conn):
        return _limpieza(limpieza_id, s, conn, lambda: alojamientos_salida.terminar(
            conn, limpieza_id, s.persona_id, datos.incidencia, datos.sin_hacer_motivo,
            datetime.fromisoformat(_ahora())))

    @app.post("/api/limpiezas/{limpieza_id}/anular")
    def anular_limpieza(limpieza_id: int, datos: Motivo, s: Ses, conn: Conn):
        return _limpieza(limpieza_id, s, conn, lambda: alojamientos_salida.anular(
            conn, limpieza_id, datos.motivo, s.persona_id))

    @app.put("/api/limpiezas-plantilla")
    def cambiar_plantilla_limpieza(datos: PlantillaLimpieza, s: Ses, conn: Conn):
        modulo("reservas")
        with db.transaccion(conn):
            alojamientos_salida.cambiar_plantilla(conn, datos.puntos, s.persona_id)
        return {"plantilla": alojamientos_salida.plantilla(conn)}

    @app.post("/api/resenas-estancia/{resena_id}")
    def marcar_resena_estancia(resena_id: int, datos: ResenaEstancia, s: Ses, conn: Conn):
        """AL5: se prepara, no sale sola. Recepción la manda a mano desde su teléfono y la marca (o la descarta)."""
        modulo("reservas")
        with db.transaccion(conn):
            alojamientos_salida.marcar_resena(conn, resena_id, datos.estado, s.persona_id,
                                              datetime.fromisoformat(_ahora()))
        return {"resenas": alojamientos_salida.resenas(conn)}

    # --- Fit (F1, FT1): horario de clases, reservas, lista de espera y asistencia ---
    # Todo el equipo ve las clases; un monitor pasa lista en las suyas. El horario y los tipos de clase los cambia
    # dirección; recepción y dirección apuntan, anulan reservas y anulan clases.

    def _momento() -> datetime:
        return datetime.fromisoformat(_ahora())

    def _solo_direccion(s: Sesion) -> None:
        if s.rol != "admin":
            raise Prohibido("El horario de clases lo cambia quien dirige el centro.")

    def _centro_nombre(conn: sqlite3.Connection) -> str:
        return conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]

    @app.get("/api/clases")
    def ver_clases(s: Ses, conn: Conn, desde: str | None = None, mias: bool = False):
        modulo("clases")
        ahora = _momento()
        d = _dia(desde) if desde else ahora.date()
        lunes = d - timedelta(days=d.weekday())
        return clases.semana(conn, lunes, ahora, persona_id=s.persona_id if mias else None)

    @app.get("/api/clases/{clase_id}")
    def ver_clase(clase_id: int, s: Ses, conn: Conn):
        modulo("clases")
        d = clases.detalle(conn, clase_id, _momento())
        d["puede_pasar_lista"] = d["pasa_lista"] and (s.rol in ROLES_GESTION or d["persona_id"] == s.persona_id)
        d["avisar_anulada"] = clases.anuladas_por_avisar(conn, clase_id, _centro_nombre(conn)) if d["anulada"] else []
        centro = _centro_nombre(conn)
        for r in d["reservas"]:
            if s.rol not in ROLES_GESTION:  # el monitor ve si paga con cuota, bono o suelta, no lo que debe (F3)
                r.pop("debe_cent", None)
            if r["subio"] and not r["avisado"]:
                r["whatsapp"] = clases.texto_subio(r["cliente"].split(" ")[0], d["tipo"], d["inicio"], centro)
        return d

    @app.post("/api/clases/{clase_id}/reservas", status_code=201)
    def reservar_clase(clase_id: int, datos: ReservaCentro, s: Ses, conn: Conn):
        modulo("clases")
        return clases.reservar(conn, clase_id, datos.cliente_id, _momento(), origen="centro",
                               persona_id=s.persona_id)

    @app.post("/api/clases/{clase_id}/anular")
    def anular_clase(clase_id: int, datos: AnularClase, s: Ses, conn: Conn):
        modulo("clases")
        gestion(s)
        return clases.anular_clase(conn, clase_id, datos.motivo, s.persona_id, _momento())

    @app.post("/api/reservas-clase/{reserva_id}/anular")
    def anular_reserva_clase(reserva_id: int, s: Ses, conn: Conn):
        modulo("clases")
        gestion(s)
        return clases.anular_reserva(conn, reserva_id, _momento(), por="centro")

    @app.post("/api/reservas-clase/{reserva_id}/asistencia")
    def pasar_lista(reserva_id: int, datos: Asistencia, s: Ses, conn: Conn):
        modulo("clases")
        try:
            clases.marcar_asistencia(conn, reserva_id, datos.asistencia, s.persona_id, s.rol, _momento())
        except PermissionError as e:
            raise Prohibido(str(e)) from None
        return {"ok": True}

    @app.post("/api/reservas-clase/{reserva_id}/avisado")
    def avisado_clase(reserva_id: int, s: Ses, conn: Conn):
        modulo("clases")
        clases.marcar_avisado(conn, reserva_id, s.persona_id, _momento())
        return {"ok": True}

    @app.get("/api/clases-horario")
    def ver_horario_clases(s: Ses, conn: Conn):
        perfil = modulo("clases")
        return {"horario": clases.horario(conn), "tipos": clases.tipos(conn, todas=True), "dias": clases.DIAS,
                "nota": perfil.nota_clases}

    @app.post("/api/clases-horario", status_code=201)
    def nuevo_horario(datos: HorarioNuevo, s: Ses, conn: Conn):
        modulo("clases")
        _solo_direccion(s)
        ahora = _momento()
        hid = clases.crear_horario(conn, datos.tipo_id, datos.dia_semana, datos.hora, datos.sala_id,
                                   datos.persona_id, ahora.date(), plazas=datos.plazas,
                                   duracion_min=datos.duracion_min, momento=ahora)
        return {"id": hid, "citas_que_pisa": clases.citas_que_pisa(conn, hid, ahora.date())}

    @app.patch("/api/clases-horario/{horario_id}")
    def cambiar_horario(horario_id: int, datos: HorarioCambio, s: Ses, conn: Conn):
        modulo("clases")
        _solo_direccion(s)
        r = clases.cambiar_horario(conn, horario_id, datos.model_dump(exclude_none=True), _momento())
        return {**r, "citas_que_pisa": clases.citas_que_pisa(conn, horario_id, _momento().date())}

    @app.post("/api/clases-horario/{horario_id}/quitar")
    def quitar_horario(horario_id: int, s: Ses, conn: Conn):
        modulo("clases")
        _solo_direccion(s)
        return clases.quitar_horario(conn, horario_id, s.persona_id, _momento())

    @app.post("/api/clases-tipos", status_code=201)
    def nuevo_tipo_clase(datos: ClaseTipoNuevo, s: Ses, conn: Conn):
        modulo("clases")
        _solo_direccion(s)
        return {"id": clases.crear_tipo(conn, datos.nombre, datos.duracion_min, datos.plazas)}

    @app.patch("/api/clases-tipos/{tipo_id}")
    def cambiar_tipo_clase(tipo_id: int, datos: ClaseTipoCambio, s: Ses, conn: Conn):
        modulo("clases")
        _solo_direccion(s)
        clases.cambiar_tipo(conn, tipo_id, datos.model_dump(exclude_none=True))
        return {"ok": True}

    @app.get("/api/clientes/{cliente_id}/clases")
    def clases_del_cliente(cliente_id: int, s: Ses, conn: Conn):
        perfil = modulo("clases")
        d = clases.de_cliente(conn, cliente_id, _momento())
        d["reserva_socios"] = "reserva_socios" in perfil.modulos
        return d

    def _cerrar_sesiones_socio(cliente_id: int) -> None:
        for token, ss in list(estado.socios.items()):
            if ss.cliente_id == cliente_id:
                estado.socios.pop(token, None)

    @app.post("/api/clientes/{cliente_id}/acceso-socio")
    def dar_acceso_socio(cliente_id: int, s: Ses, conn: Conn):
        modulo("reserva_socios")
        gestion(s)
        acceso = clases.dar_acceso(conn, cliente_id)
        _cerrar_sesiones_socio(cliente_id)  # quien entró con el PIN anterior tiene que volver a entrar
        _olvidar_fallos(f"socio:{acceso['codigo']}")
        return {**acceso, "direccion": app.state.direccion_red}

    @app.post("/api/clientes/{cliente_id}/acceso-socio/quitar")
    def quitar_acceso_socio(cliente_id: int, s: Ses, conn: Conn):
        modulo("reserva_socios")
        gestion(s)
        clases.quitar_acceso(conn, cliente_id)
        _cerrar_sesiones_socio(cliente_id)
        return {"ok": True}

    # --- Fit (F2, FT3): cuotas mensuales con factura, mandatos SEPA y remesa de adeudos (fichero para el banco) ---
    # Recepción y dirección; las tarifas y los datos de cobro del centro, solo dirección. El monitor no ve cuentas.
    # El IBAN de los socios sale siempre tapado: completo solo va dentro del fichero de la remesa.

    def _solo_direccion_cuotas(s: Sesion) -> None:
        if s.rol != "admin":
            raise Prohibido("Las tarifas y los datos de cobro del centro los cambia quien dirige el centro.")

    @app.get("/api/cuotas")
    def ver_cuotas(s: Ses, conn: Conn, periodo: str | None = None):
        modulo("cuotas")
        gestion(s)
        hoy = _momento().date()
        r = cuotas.resumen_mes(conn, periodo or hoy.strftime("%Y-%m"), hoy)
        r["tarifas"] = cuotas.tarifas(conn, todas=True)
        r["acreedor"] = cuotas.acreedor(conn)
        r["remesas"] = cuotas.remesas(conn)
        r["deudas"] = cuotas.deudas(conn, _centro_nombre(conn))
        r["motivos_devolucion"] = cuotas.MOTIVOS_DEVOLUCION
        r["validacion_sepa"] = {k: v for k, v in sepa_esquema.estado().items() if k != "xsd"}
        return r

    @app.post("/api/cuotas/generar")
    def generar_cuotas(datos: Periodo, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        return cuotas.generar_mes(conn, datos.periodo, s.persona_id, _momento().date())

    @app.post("/api/tarifas", status_code=201)
    def nueva_tarifa(datos: TarifaNueva, s: Ses, conn: Conn):
        modulo("cuotas")
        _solo_direccion_cuotas(s)
        return {"id": cuotas.crear_tarifa(conn, datos.nombre, datos.importe_cent)}

    @app.patch("/api/tarifas/{tarifa_id}")
    def cambiar_tarifa(tarifa_id: int, datos: TarifaCambio, s: Ses, conn: Conn):
        modulo("cuotas")
        _solo_direccion_cuotas(s)
        cuotas.cambiar_tarifa(conn, tarifa_id, datos.importe_cent, datos.activa)
        return {"ok": True}

    @app.put("/api/sepa/acreedor")
    def guardar_acreedor(datos: Acreedor, s: Ses, conn: Conn):
        modulo("cuotas")
        _solo_direccion_cuotas(s)
        cuotas.guardar_acreedor(conn, datos.identificador, datos.iban, datos.bic)
        return cuotas.acreedor(conn)

    @app.get("/api/clientes/{cliente_id}/cuota")
    def cuota_del_cliente(cliente_id: int, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        return {**cuotas.de_cliente(conn, cliente_id), "tarifas": cuotas.tarifas(conn),
                "motivos_devolucion": cuotas.MOTIVOS_DEVOLUCION, "puede_precio_especial": s.rol == "admin"}

    @app.post("/api/clientes/{cliente_id}/mandato", status_code=201)
    def nuevo_mandato(cliente_id: int, datos: MandatoNuevo, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        return cuotas.crear_mandato(conn, cliente_id, datos.titular, datos.iban, datos.fecha_firma, s.persona_id,
                                    _momento().date(), referencia=datos.referencia, bic=datos.bic)

    @app.post("/api/clientes/{cliente_id}/mandato/revocar")
    def revocar_mandato(cliente_id: int, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        return cuotas.revocar_mandato(conn, cliente_id, s.persona_id, _momento())

    @app.post("/api/clientes/{cliente_id}/cuota", status_code=201)
    def alta_cuota(cliente_id: int, datos: CuotaAlta, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        if datos.importe_cent is not None:
            _solo_direccion_cuotas(s)  # el precio especial lo pone dirección (F3)
        return {"id": cuotas.alta_cuota(conn, cliente_id, datos.tarifa_id, datos.desde, s.persona_id,
                                        _momento().date(), importe_cent=datos.importe_cent,
                                        motivo_especial=datos.motivo_especial)}

    @app.post("/api/clientes/{cliente_id}/cuota/baja")
    def baja_cuota(cliente_id: int, datos: CuotaBaja, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        return cuotas.baja_cuota(conn, cliente_id, datos.ultimo_mes, _momento().date())

    @app.post("/api/remesas", status_code=201)
    def nueva_remesa(datos: RemesaNueva, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        return cuotas.crear_remesa(conn, datos.fecha_cobro, s.persona_id, _momento())

    @app.get("/api/remesas/{remesa_id}.xml")
    def descargar_remesa(remesa_id: int, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        xml, nombre, v = cuotas.xml_para_descargar(conn, remesa_id)  # G2: validada con el esquema oficial si está
        return Response(xml, media_type="application/xml; charset=utf-8", headers={
            "Content-Disposition": f'attachment; filename="{nombre}"', "Cache-Control": "no-store",
            "X-Validacion-Sepa": v.estado.replace("_", "-")})

    # F3 (FT4): recibos devueltos por el banco del socio y su cobro en recepción.
    @app.post("/api/recibos/{recibo_id}/devuelto")
    def recibo_devuelto(recibo_id: int, datos: ReciboDevuelto, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        return cuotas.marcar_devuelto(conn, recibo_id, datos.motivo, s.persona_id, _momento(), nota=datos.nota)

    @app.post("/api/recibos/{recibo_id}/deshacer-devolucion")
    def deshacer_devolucion(recibo_id: int, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        cuotas.deshacer_devolucion(conn, recibo_id, s.persona_id)
        return {"ok": True}

    @app.post("/api/recibos/{recibo_id}/cobrar")
    def cobrar_recibo_devuelto(recibo_id: int, datos: CobroDeuda, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        return cuotas.cobrar_deuda(conn, recibo_id, datos.forma, s.persona_id, _momento())

    @app.post("/api/remesas/{remesa_id}/anular")
    def anular_remesa(remesa_id: int, datos: AnularRemesa, s: Ses, conn: Conn):
        modulo("cuotas")
        gestion(s)
        return cuotas.anular_remesa(conn, remesa_id, datos.motivo, s.persona_id, _momento())

    # --- Fit (FT2): página de reservas de los socios (en la wifi del centro) ---
    # Sesión aparte de la del equipo: un token de socio no abre ninguna ruta del equipo y el cliente sale siempre
    # de la sesión, nunca de lo que manda el móvil. Intentos limitados por código y por dispositivo.

    def socio(authorization: str | None = Header(default=None)) -> SesionSocio:
        token = (authorization or "").removeprefix("Bearer ").strip()
        ss = estado.socios.get(token) if token else None
        ahora = estado.reloj()
        if ss is None or ahora - ss.ultimo_uso > INACTIVIDAD_SOCIO_S:
            estado.socios.pop(token, None)
            raise NoAutorizado("Entra con tu código de socio y tu PIN.")
        ss.ultimo_uso = ahora
        return ss

    def socio_activo(ss: SesionSocio, conn: sqlite3.Connection) -> int:
        """El cliente de la sesión, si el centro no le ha quitado el acceso entretanto (se mira con la base)."""
        modulo("reserva_socios")
        if not conn.execute("SELECT 1 FROM cliente WHERE id = ? AND socio_pin_hash IS NOT NULL",
                            (ss.cliente_id,)).fetchone():
            estado.socios = {t: x for t, x in estado.socios.items() if x is not ss}
            raise NoAutorizado("Tu acceso ya no está activo: pregunta en recepción.")
        return ss.cliente_id

    Soc = Annotated[SesionSocio, Depends(socio)]

    @app.post("/api/socio/sesion")
    def entrar_socio(datos: EntrarSocio, request: Request, conn: Conn):
        modulo("reserva_socios")
        ahora = estado.reloj()
        codigo = "".join(datos.codigo.split())
        claves = (f"socio:{codigo}", f"socio-equipo:{request.client.host if request.client else '?'}")
        if any(_bloqueada(c, ahora) for c in claves):
            raise Bloqueado("Demasiados intentos. Espera unos minutos y vuelve a probar.")
        cl = conn.execute("SELECT id, nombre, socio_pin_hash FROM cliente WHERE socio_codigo = ?",
                          (codigo,)).fetchone()
        if not cl or not cl["socio_pin_hash"] or not comprobar_pin(datos.pin, cl["socio_pin_hash"]):
            _contar_fallo(claves, ahora)
            raise NoAutorizado("Código o PIN incorrectos.")
        _olvidar_fallos(claves[0], claves)
        token = secrets.token_urlsafe(32)
        estado.socios[token] = SesionSocio(cl["id"], ahora)
        return {"token": token, "nombre": cl["nombre"],
                "centro": conn.execute("SELECT nombre FROM centro").fetchone()["nombre"]}

    @app.delete("/api/socio/sesion")
    def salir_socio(authorization: str | None = Header(default=None)):
        estado.socios.pop((authorization or "").removeprefix("Bearer ").strip(), None)
        return {"ok": True}

    @app.get("/api/socio/clases")
    def clases_socio(ss: Soc, conn: Conn):
        d = clases.clases_para_socio(conn, socio_activo(ss, conn), _momento())
        d["centro"] = _centro_nombre(conn)
        return d

    @app.post("/api/socio/reservas", status_code=201)
    def reservar_socio(datos: ReservaSocio, ss: Soc, conn: Conn):
        return clases.reservar(conn, datos.clase_id, socio_activo(ss, conn), _momento(), origen="socio")

    @app.post("/api/socio/reservas/{reserva_id}/anular")
    def anular_socio(reserva_id: int, ss: Soc, conn: Conn):
        r = clases.anular_reserva(conn, reserva_id, _momento(), por="socio", cliente_id=socio_activo(ss, conn))
        return {"ok": True, "subieron": len(r["subidos"])}  # sin nombres de otros socios

    @app.get("/socios", include_in_schema=False)
    def pagina_socios():
        return FileResponse(CARPETA_WEB / "socios.html")

    # --- Recepcionista por escrito (C1, complemento), en `rutas_recepcionista.py` ---
    rutas_recepcionista.registrar(app, Ses=Ses, Conn=Conn, modulo=modulo, gestion=gestion, direccion=direccion,
                                  momento=lambda: datetime.fromisoformat(_ahora()))

    # --- Concesionario (K1 a K5, D-051): stock, mesa de compra, venta y lotes, en `rutas_coches.py` ---
    rutas_coches.registrar(app, Ses=Ses, Conn=Conn, modulo=modulo, gestion=gestion, direccion=direccion,
                           momento=_momento, carpeta=carpeta)

    # --- Interfaz ---

    @app.get("/", include_in_schema=False)
    def inicio():
        return FileResponse(CARPETA_WEB / "index.html")

    app.mount("/web", StaticFiles(directory=CARPETA_WEB), name="web")
    return app

