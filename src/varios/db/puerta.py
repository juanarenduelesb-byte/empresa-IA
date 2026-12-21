"""Puerta de herramientas (P3, S6a; P21; D-056 propuesta).

Toda capacidad pasa por aquí. En cada llamada, y sin guardar nada en memoria, se revalida en el servidor (Guía v1.4
§5: «revalidar permisos en servidor en cada llamada»):

1. que la capacidad exista en el catálogo y esté en «tested» o «approved»;
2. que la tarea sea del cliente de la identidad y esté en marcha;
3. que el paso de la definición de su plan pida esa capacidad (lista cerrada por tarea);
4. que el cliente la tenga permitida en `permiso_capacidad` (lista cerrada por cliente; denegar por defecto);
5. que los parámetros cumplan las entradas declaradas.

Antes de todo, el botón de parada (P4): con una parada puesta para el cliente o para la capacidad, se bloquea.

Todo intento queda en `uso_herramienta` y en la auditoría, también lo bloqueado, con los parámetros redactados. La
puerta no lanza excepciones por un bloqueo: si lo hiciera, la transacción se desharía y el intento no quedaría escrito.

Lo que necesita aprobación (P4, S6b): la primera vez, la puerta pide la aprobación ligada a la tarea y a la huella de
los parámetros exactos, pone la tarea en pausa (`needs_approval`) y devuelve «pendiente» sin ejecutar. Cuando una
persona la aprueba, la tarea vuelve a marcha y la siguiente llamada con los mismos parámetros ejecuta, una sola vez:
las siguientes devuelven lo que salió entonces. Con otros parámetros, la aprobación no vale y se pide otra.

Antes de llamar con una aprobación, el intento se escribe en la auditoría en una transacción propia, ya confirmada
(repaso del 20/12). La marca de «usada» va en la transacción de la puerta y un corte de verdad (el proceso cae, o falla
el guardado después de que lo externo se hiciera) la deshace con todo lo demás; el intento confirmado no se deshace, y
con él la siguiente llamada no repite: una persona comprueba qué pasó (patrón de claves de idempotencia en dos fases,
`BRANDUR-IDEMPOTENCIA`).
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import select

from varios.procesos.capacidades import (
    ESTADOS_USABLES,
    ParametrosNoValidos,
    catalogo,
    redactar,
    validar_parametros,
)
from varios.procesos.definiciones import DefinicionNoValida, cambio_desde_el_plan, cargar_definicion
from varios.procesos.reintentos import ErrorClasificado

from .modelos import EventoAuditoria, PermisoCapacidad, Plan, Tarea, UsoHerramienta
from .repositorio import ESTADOS_CON_TAREAS, PREFIJO_PLAN, NoEncontrado, Repositorio
from .sesion import sesion_de_cliente


def _leer_simulado(p: dict) -> dict:
    return {"longitud": 0, "simulada": True}


def _extraer_simulado(p: dict) -> dict:
    return {"hechos": None, "simulada": True}  # la extracción de verdad llega en S8


def _abrir_parte_simulado(p: dict) -> dict:
    """SIMULADA: un número inventado que depende solo de los parámetros. No sale a la red."""
    huella = hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:10].upper()
    return {"numero_parte": f"SIM-{huella}", "simulada": True}


def huella_parametros(parametros: dict) -> str:
    """SHA-256 de los parámetros ya validados y normalizados, en JSON canónico (claves ordenadas, sin espacios)."""
    canon = json.dumps(parametros, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


IMPLEMENTACIONES: dict[str, Callable[[dict], dict]] = {
    "documento.leer": _leer_simulado,
    "modelo.extraer_hechos": _extraer_simulado,
    "aseguradora.abrir_parte": _abrir_parte_simulado,
}


@dataclass(frozen=True)
class Uso:
    resultado: str  # ok, error, bloqueado o pendiente (RESULTADOS_HERRAMIENTA)
    motivo: str
    uso_id: uuid.UUID
    salida: dict | None = None
    error: ErrorClasificado | None = None


@dataclass
class Puerta:
    repo: Repositorio
    implementaciones: dict[str, Callable[[dict], dict]] | None = None

    def usar(self, tarea_id: uuid.UUID, capacidad: str, parametros: object) -> Uso:
        cap = catalogo().get(capacidad)
        tarea = None
        try:
            # Repaso del 20/12: un identificador que no es UUID hacía fallar la consulta y se deshacía la transacción
            # sin dejar el intento escrito. Ahora es «Tarea no encontrada», como la de otro cliente.
            tarea_id = uuid.UUID(str(tarea_id))
        except ValueError:
            tarea_id = None
        try:
            # Primero el bloqueo y después las comprobaciones (repaso P5): si no, entre mirar y ejecutar otra
            # transacción podía parar el cliente, bloquear la tarea o pasar el encargo a QA, y se ejecutaba igual.
            if tarea_id is not None:
                _, tarea = self.repo.bloquear_tarea(tarea_id)
        except NoEncontrado:
            pass
        self.repo.cerrojo_parada()
        parada = self.repo.parada_activa(str(capacidad)[:100])
        if parada is not None:  # antes que nada: con la parada puesta no se mira ni la tarea
            alcance = "todo el cliente" if parada.capacidad is None else "esta capacidad"
            return self._anotar(None, capacidad, cap, parametros, "bloqueado",
                                f"Parada puesta para {alcance}: {parada.motivo}"[:300])
        motivo = self._motivo_bloqueo(cap, capacidad, tarea)
        limpios = None
        if motivo is None:
            try:
                limpios = validar_parametros(cap, parametros)
            except ParametrosNoValidos as e:
                motivo = f"Parámetros no válidos: {e}"
        if motivo is not None:
            return self._anotar(tarea, capacidad, cap, parametros, "bloqueado", motivo)
        aprobacion = None
        huella = huella_parametros(limpios)
        if cap["requiere_aprobacion"]:
            aprobacion = self.repo.aprobacion_de_capacidad(tarea.id, capacidad, huella)
            if aprobacion is None:
                nueva = self.repo.pedir_aprobacion_capacidad(
                    tarea.id, capacidad, huella, "Necesita la aprobación de una persona con estos parámetros exactos")
                return self._anotar(tarea, capacidad, cap, limpios, "pendiente",
                                    "En pausa: necesita la aprobación de una persona con estos parámetros exactos",
                                    aprobacion_id=nueva.id, huella=huella)
            if aprobacion.usada_en is not None or self._hubo_intento(aprobacion.id):  # una sola vez por aprobación
                previo = self.repo.sesion.scalar(
                    select(UsoHerramienta).where(UsoHerramienta.cliente_id == self.repo.cliente_id,
                                                 UsoHerramienta.aprobacion_id == aprobacion.id,
                                                 UsoHerramienta.resultado == "ok")
                    .order_by(UsoHerramienta.creado_en).limit(1))
                if previo is None:  # se intentó y falló o no se sabe cómo acabó: no se repite sin una persona
                    return self._anotar(tarea, capacidad, cap, limpios, "bloqueado",
                                        "Con esta aprobación ya se intentó y no consta que saliera bien: una persona "
                                        "comprueba lo que pasó antes de repetir", aprobacion_id=aprobacion.id,
                                        huella=huella)
                salida = previo.salida
                return self._anotar(tarea, capacidad, cap, limpios, "ok",
                                    "Ya se hizo con esta aprobación: no se ejecuta otra vez", salida=salida,
                                    aprobacion_id=aprobacion.id, huella=huella, repetido=True)
        impl = (self.implementaciones or IMPLEMENTACIONES).get(capacidad)
        if aprobacion is not None:
            self.repo.marcar_usada(aprobacion)  # antes de llamar: pase lo que pase, con ella no se llama otra vez
            self._anotar_intento(aprobacion.id, tarea, capacidad)  # y queda escrito aunque esta transacción se deshaga
        try:
            if impl is None:
                raise ErrorClasificado("permanente", "Capacidad sin implementación")
            salida = impl(limpios)
        except ErrorClasificado as e:
            return self._anotar(tarea, capacidad, cap, limpios, "error", f"Error {e.tipo}", error=e,
                                aprobacion_id=aprobacion.id if aprobacion else None, huella=huella)
        except Exception:  # cualquier otro fallo es permanente y no enseña su texto
            e = ErrorClasificado("permanente", "Fallo no clasificado de la capacidad")
            return self._anotar(tarea, capacidad, cap, limpios, "error", "Error permanente", error=e,
                                aprobacion_id=aprobacion.id if aprobacion else None, huella=huella)
        return self._anotar(tarea, capacidad, cap, limpios, "ok", "Hecho", salida=salida,
                            aprobacion_id=aprobacion.id if aprobacion else None, huella=huella)

    def _hubo_intento(self, aprobacion_id: uuid.UUID) -> bool:
        return self.repo.sesion.scalar(select(EventoAuditoria.id).where(
            EventoAuditoria.cliente_id == self.repo.cliente_id, EventoAuditoria.accion == "herramienta_intento",
            EventoAuditoria.objeto == f"intento:{aprobacion_id}").limit(1)) is not None

    def _anotar_intento(self, aprobacion_id: uuid.UUID, tarea, capacidad: str) -> None:
        """Escribe y confirma, en otra transacción del mismo cliente, que se va a llamar con esta aprobación. Solo toca
        `evento_auditoria`, que no lleva cerrojos de la puerta: no espera a la transacción que la llama."""
        with sesion_de_cliente(self.repo.sesion.get_bind(), self.repo.cliente_id) as s:
            Repositorio(s, self.repo.quien).registrar(
                "herramienta_intento", f"intento:{aprobacion_id}", None, "en_curso",
                "Se llama con esta aprobación: si no consta el resultado, no se repite sin una persona",
                herramienta=str(capacidad)[:100], tarea=str(tarea.id), solicitud=str(tarea.solicitud_id),
                aprobacion=str(aprobacion_id))

    def _motivo_bloqueo(self, cap: dict | None, capacidad: str, tarea) -> str | None:
        if cap is None:
            return "Capacidad fuera del catálogo"
        if cap.get("estado") not in ESTADOS_USABLES:
            return f"Capacidad en estado {cap.get('estado')}: no se usa"
        if tarea is None:
            return "Tarea no encontrada"  # mismo motivo si no existe o es de otro cliente
        if tarea.estado != "running":
            return f"La tarea está en {tarea.estado}, no en marcha"
        if not (tarea.clave_idempotencia or "").startswith(PREFIJO_PLAN) or tarea.plan_id is None:
            return "La tarea no es de un plan: no tiene capacidades"
        # Repaso del 19/12: también el encargo tiene que estar trabajando (no en QA ni esperando una aprobación) y
        # los pasos de los que depende, hechos.
        sol = self.repo.solicitud(tarea.solicitud_id)
        if sol.estado not in ESTADOS_CON_TAREAS:
            return f"El encargo está en {sol.estado}: sus tareas no usan capacidades"
        if tarea.depende_de:
            hechas = set(self.repo.sesion.scalars(select(Tarea.id).where(
                Tarea.cliente_id == self.repo.cliente_id, Tarea.estado == "succeeded",
                Tarea.id.in_([uuid.UUID(x) for x in tarea.depende_de]))))
            if len(hechas) < len(tarea.depende_de):
                return "Faltan pasos anteriores del plan por terminar"
        plan = self._plan(tarea)
        if plan is not None:
            try:
                defn = cargar_definicion(plan.contenido["definicion"])
            except (DefinicionNoValida, OSError, KeyError):
                # Repaso del 20/12 (02:15): antes la excepción salía de la puerta y el intento no quedaba escrito.
                return "La definición del proceso del plan no se puede cargar: una persona lo revisa"
            if cambio_desde_el_plan(plan.contenido, defn):
                # Repaso del 20/12: la puerta leía la definición vigente y no la del plan. Si cambió después de crear
                # el plan (con o sin versión nueva), sus pasos pueden pedir otras capacidades: no se usa ninguna hasta
                # que una persona decida.
                return "La definición del proceso cambió después de crear el plan: una persona lo revisa"
        if capacidad not in self._capacidades_del_paso(tarea):
            return "El paso de esta tarea no pide esta capacidad"
        permitida = self.repo.sesion.scalar(select(PermisoCapacidad.id).where(
            PermisoCapacidad.cliente_id == self.repo.cliente_id, PermisoCapacidad.capacidad == capacidad,
            PermisoCapacidad.activo.is_(True)))
        if permitida is None:
            return "El cliente no tiene permitida esta capacidad"
        return None

    def _plan(self, tarea) -> Plan | None:
        return self.repo.sesion.scalar(select(Plan).where(Plan.id == tarea.plan_id,
                                                          Plan.cliente_id == self.repo.cliente_id))

    def _capacidades_del_paso(self, tarea) -> list[str]:
        plan = self._plan(tarea)
        if plan is None:
            return []
        defn = cargar_definicion(plan.contenido["definicion"])
        paso = tarea.clave_idempotencia.rsplit(":", 1)[-1]
        return next((t.get("capacidades", []) for t in defn["tareas"] if t["id"] == paso), [])

    def _anotar(self, tarea, capacidad: str, cap: dict | None, parametros: object, resultado: str, motivo: str,
                salida: dict | None = None, error: ErrorClasificado | None = None,
                aprobacion_id: uuid.UUID | None = None, huella: str | None = None, repetido: bool = False) -> Uso:
        # La salida solo se guarda en lo que va con aprobación (para devolverla sin ejecutar otra vez): la de otras
        # capacidades puede llevar datos personales del mensaje y no se copia al registro de uso.
        capacidad = str(capacidad)[:100]
        uso = UsoHerramienta(cliente_id=self.repo.cliente_id, tarea_id=tarea.id if tarea is not None else None,
                             herramienta=capacidad, parametros=redactar(cap, parametros),
                             # Repaso del 20/12: «pendiente» no está autorizado (espera a una persona); antes
                             # contaba como autorizado y quien sumara los usos autorizados contaba de más.
                             autorizado=resultado in ("ok", "error"),
                             requiere_aprobacion=bool(cap and cap.get("requiere_aprobacion")), resultado=resultado,
                             aprobacion_id=aprobacion_id, huella_parametros=huella,
                             salida=salida if aprobacion_id is not None and resultado == "ok" else None)
        self.repo.sesion.add(uso)
        self.repo.sesion.flush()
        datos = {"herramienta": capacidad, "tarea": str(tarea.id) if tarea is not None else None}
        if aprobacion_id is not None:
            datos["aprobacion"] = str(aprobacion_id)
        if repetido:
            datos["repetido"] = True
        if tarea is not None:
            datos["solicitud"] = str(tarea.solicitud_id)
        self.repo.registrar("herramienta", f"uso:{uso.id}", None, resultado, motivo, **datos)
        return Uso(resultado, motivo, uso.id, salida, error)
