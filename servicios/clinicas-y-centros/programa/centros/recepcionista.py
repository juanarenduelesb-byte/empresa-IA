"""Recepcionista por escrito (C1; RC1 a RC5): un asistente automático que da, cambia y anula citas. Reglas, sin IA.

Qué hace: ofrece huecos de verdad de la agenda (`agenda.huecos`, las mismas reglas que en recepción), da la cita, la
cambia o la anula cuando sabe quién es, dice cómo va el coche en el Taller y toma recados. Lo que no entiende, lo
delicado (salud, seguridad, quejas, dinero) y lo que pide el cliente pasa a una persona, con su recado.

**Dice que es automático** en su primer mensaje y siempre que se lo preguntan. El Reglamento (UE) 2024/1689, art. 50.1 y
50.5, manda avisar de que se habla con una IA, de forma clara y como muy tarde en la primera interacción. Este asistente
son reglas fijas y puede que ni sea una IA a efectos del Reglamento; se avisa igual, porque la persona tiene derecho a
saberlo. Las Directrices de la Comisión (C/2026/6005) aceptan un aviso único y destacado al empezar.

**Quién es** (nadie ve ni toca lo de otra persona):
- Escribe desde el teléfono de una sola ficha → es esa persona. Si el teléfono es de varias (una familia), se pregunta
  el nombre.
- Desde otro teléfono → nombre y apellido, el teléfono de la ficha y el día de la cita; en el Taller, la matrícula y el
  número del resguardo. Con eso solo se ve esa cita o ese coche. Al segundo fallo pasa a una persona, y con cuatro en un
  día desde el mismo teléfono ya no se comprueba nada más: si no, bastaría con abrir otra conversación para seguir.
  También con cuatro buscando la misma ficha o la misma matrícula, aunque cada vez se escriba desde un teléfono.
- Cuando no casa, la respuesta es siempre la misma: no dice si existe la ficha ni qué dato falla.

**Lo que no hace:** no aconseja sobre salud ni dice si un coche es seguro, no da importes de una reparación, no devuelve
dinero, no manda nada y no sabe hablar por teléfono (voz y teléfono necesitan un proveedor de pago). Hoy solo se habla
con él desde el simulador del programa: no hay ningún canal conectado (D-044, sin decidir).

El motor es una máquina de pasos (`paso` y `datos` en la conversación). `empieza` y `recibe` son la única puerta: un
canal futuro llamaría a las dos.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date, datetime, timedelta

from . import agenda, clientes, orden_taller, vehiculos
from . import recepcionista_lengua as lengua
from .caja import SQL_TICKET_CITA
from .db import transaccion
from .errores import DatoNoValido, ErrorCentro, FueraDeHorario, NoEncontrado, Solape

# Sin la agenda de citas de siempre (reservas de alojamiento, hostelería…) todavía no sabe trabajar.
SIN_RECEPCIONISTA = {"reservas", "coches", "carta", "presupuestos"}
CLINICOS = {"historia_clinica", "odontograma"}
DE_CUERPO = {"animales", "notas_sesion"}  # aquí «me habéis dejado fatal» puede ser una complicación
# Con otra intención («quiero cambiar la cita, he olvidado las llaves») manda lo que pide.
SE_PUEDE_NO_SABER = (None, "pedir", "horario", "donde", "precio", "servicios", "dura")
MAX_TEXTO, MAX_MENSAJES, MAX_FALLOS_QUIEN, MAX_CITAS, MAX_PENDIENTES = 500, 40, 2, 2, 3
MAX_FALLOS_DIA = 4  # desde un mismo teléfono, o buscando la misma ficha o matrícula: después, solo una persona
LIMITES = {"horas_antes": (0, 168), "dias_max": (1, 180), "horas_cambio": (0, 168), "dias_guardar": (7, 365)}
MOTIVOS = {
    "urgencia": "Urgencia",
    "salud": "Salud",
    "seguridad": "Seguridad del coche",
    "queja": "Queja o dinero",
    "persona": "Quiere hablar con alguien",
    "coche": "Su coche",
    "cita": "Una cita",
    "no_entiende": "No lo ha entendido",
    "recado": "Recado",
}
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
AHORA_NO = (
    "Si estás en peligro o no puedes esperar, llama al 112. El 024 atiende a cualquier hora a quien piensa en el"
    " suicidio."
)
NO_CASA = "Con esos datos no puedo comprobarlo."


# ---------- complemento ----------


def puesto(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT 1 FROM recepcionista_ajuste WHERE id = 1").fetchone() is not None


def poner(conn: sqlite3.Connection, modulos: list[str], momento: datetime | None = None) -> None:
    """Pone el complemento en este centro (lo hace quien instala el programa: `--complemento recepcionista`)."""
    if "agenda" not in modulos or SIN_RECEPCIONISTA & set(modulos):
        raise DatoNoValido("El recepcionista trabaja con la agenda de citas: este sector todavía no lo admite.")
    conn.execute(
        "INSERT INTO recepcionista_ajuste (id, puesto_en) VALUES (1, ?) ON CONFLICT (id) DO NOTHING",
        ((momento or datetime.now()).isoformat(timespec="seconds"),),
    )


def _ajuste(conn: sqlite3.Connection) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM recepcionista_ajuste WHERE id = 1").fetchone()
    if not f:
        raise DatoNoValido("Este centro no tiene puesto el recepcionista.")
    return f


def ajustes(conn: sqlite3.Connection) -> dict:
    a = _ajuste(conn)
    quitados = {f[0] for f in conn.execute("SELECT servicio_id FROM recepcionista_sin_servicio")}
    return {
        **{k: a[k] for k in LIMITES},
        "limites": LIMITES,
        "servicios": [
            {
                "id": s["id"],
                "nombre": s["nombre"],
                "lo_da": s["id"] not in quitados and not s["quirofano"],
                "por_que_no": "Es una cirugía: la da siempre una persona." if s["quirofano"] else None,
            }
            for s in conn.execute(
                "SELECT id, nombre, quirofano FROM servicio WHERE activo = 1 AND solo_caja = 0 ORDER BY id"
            )
        ],
    }


def cambiar_ajustes(conn: sqlite3.Connection, cambios: dict, sin_servicio: list[int] | None = None) -> None:
    _ajuste(conn)
    with transaccion(conn):
        for clave, v in cambios.items():
            if clave not in LIMITES:
                raise DatoNoValido(f"No se puede cambiar «{clave}».")
            bajo, alto = LIMITES[clave]
            if not isinstance(v, int) or not bajo <= v <= alto:
                raise DatoNoValido(f"Pon un número entre {bajo} y {alto}.")
            conn.execute(f"UPDATE recepcionista_ajuste SET {clave} = ? WHERE id = 1", (v,))  # clave de LIMITES
        if sin_servicio is not None:
            conocidos = {f[0] for f in conn.execute("SELECT id FROM servicio")}
            if set(sin_servicio) - conocidos:
                raise NoEncontrado("Uno de esos servicios no existe.")
            conn.execute("DELETE FROM recepcionista_sin_servicio")
            conn.executemany(
                "INSERT INTO recepcionista_sin_servicio (servicio_id) VALUES (?)",
                [(i,) for i in sorted(set(sin_servicio))],
            )


def borrar_viejas(conn: sqlite3.Connection, ahora: datetime) -> int:
    """Borra lo que se habló cuando pasan los días de guardar. Lo que hizo en la agenda se queda, sin los mensajes; un
    recado sin atender no se borra hasta que alguien lo atienda."""
    limite = (ahora - timedelta(days=_ajuste(conn)["dias_guardar"])).isoformat(timespec="seconds")
    with transaccion(conn):
        viejas = [
            f[0]
            for f in conn.execute(
                "SELECT id FROM recepcionista_conversacion c WHERE ultimo_en < ? AND NOT EXISTS (SELECT 1 FROM"
                " recepcionista_recado r WHERE r.conversacion_id = c.id AND r.atendido_en IS NULL)",
                (limite,),
            )
        ]
        for i in viejas:
            conn.execute("DELETE FROM recepcionista_recado WHERE conversacion_id = ?", (i,))
            conn.execute("DELETE FROM recepcionista_mensaje WHERE conversacion_id = ?", (i,))
            conn.execute("DELETE FROM recepcionista_conversacion WHERE id = ?", (i,))
    return len(viejas)


# ---------- palabras ----------


def _dia_texto(d: date, hoy: date) -> str:
    base = f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]}"
    return f"hoy, {base}" if d == hoy else f"mañana, {base}" if d == hoy + timedelta(days=1) else f"el {base}"


def _cuando_texto(iso: str, hoy: date) -> str:
    m = agenda.a_fecha(iso)
    return f"{_dia_texto(m.date(), hoy)}, a las {m:%H:%M}"


def _corto(iso: str) -> str:
    m = agenda.a_fecha(iso)
    return f"{DIAS[m.weekday()].capitalize()} {m.day} de {MESES[m.month - 1]}, {m:%H:%M}"


def _euros(cent: int) -> str:
    return f"{cent // 100},{cent % 100:02d} €"


def _op(texto: str, valor: str) -> dict:
    return {"t": texto, "v": valor}


SI_NO = [_op("Sí", "si"), _op("No", "no")]
PERSONA = _op("Hablar con una persona", "persona")


# ---------- la conversación ----------


class _Charla:
    """Una conversación en marcha: lo que se sabe (`d`), por dónde va (`paso`) y lo que se contesta (`dice`)."""

    def __init__(self, conn: sqlite3.Connection, fila: sqlite3.Row, modulos: list[str], ahora: datetime):
        self.conn, self.id, self.ahora, self.modulos = conn, fila["id"], ahora, set(modulos)
        self.hoy = ahora.date()
        self.paso, self.estado, self.telefono = fila["paso"], fila["estado"], fila["telefono"]
        self.d: dict = json.loads(fila["datos"])
        self.dice: list[str] = []
        self.opciones: list[dict] = []
        self.ajuste = _ajuste(conn)
        self.centro = conn.execute("SELECT nombre, direccion, telefono FROM centro").fetchone()
        self.taller = "ordenes" in self.modulos
        self.psicologia = "notas_confidenciales" in self.modulos

    # --- ayudas ---

    def di(self, *textos: str, opciones: list[dict] | None = None, paso: str | None = None) -> None:
        self.dice.extend(textos)
        if opciones is not None:
            self.opciones = opciones
        if paso is not None:
            self.paso = paso

    def menu(self) -> list[dict]:
        ops = [_op("Pedir cita", "pedir"), _op("Cambiar una cita", "cambiar"), _op("Anular una cita", "anular")]
        if self.taller:
            ops.insert(1, _op("Cómo va mi coche", "coche"))
        return ops + [_op("Horario", "horario"), PERSONA]

    def al_principio(self) -> None:
        """Olvida lo que estaba haciendo, pero no quién es ni lo que lleva hecho."""
        for k in (
            "objetivo",
            "servicio_id",
            "persona_id",
            "animal_id",
            "cuando",
            "hueco",
            "nota",
            "cita_id",
            "para_otro",
            "nombre_cita",
            "telefono_cita",
            "matricula",
            "origen",
            "recado",
            "recado_de",
            "duda_servicio",
        ):
            self.d.pop(k, None)
        self.paso, self.opciones = "inicio", []

    def cliente_del_telefono(self) -> list[sqlite3.Row]:
        if not self.telefono:
            return []
        return [
            f
            for f in self.conn.execute(
                "SELECT id, nombre, apellidos, telefono FROM cliente WHERE telefono IS NOT NULL ORDER BY id"
            )
            if lengua.telefono(f["telefono"]) == self.telefono
        ]

    def reconoce(self) -> int | None:
        """El cliente, si escribe desde el teléfono de una sola ficha."""
        if "cliente_id" not in self.d:
            suyas = self.cliente_del_telefono()
            if len(suyas) == 1:
                self.d["cliente_id"] = suyas[0]["id"]
        return self.d.get("cliente_id")

    def servicios(self) -> list[dict]:
        quitados = {f[0] for f in self.conn.execute("SELECT servicio_id FROM recepcionista_sin_servicio")}
        return [
            dict(f)
            for f in self.conn.execute(
                "SELECT id, nombre, precio_cent, duracion_min, consentimiento, quirofano FROM servicio WHERE activo = 1"
                " AND solo_caja = 0 ORDER BY id"
            )
            if f["id"] not in quitados and not f["quirofano"]
        ]

    def servicio(self, sid: int) -> sqlite3.Row:
        return self.conn.execute("SELECT * FROM servicio WHERE id = ?", (sid,)).fetchone()

    def quien_atiende(self, t: str) -> int | None:
        """«con Marta»: solo si hay una persona con ese nombre y tiene agenda."""
        dichas = set(t.split())
        lista = [
            f["id"]
            for f in self.conn.execute("SELECT id, nombre FROM persona WHERE activa = 1 AND tiene_agenda = 1")
            if lengua.plano(f["nombre"]).split()[0] in dichas
        ]
        return lista[0] if len(lista) == 1 and "con" in dichas else None

    # --- recados y paso a una persona ---

    def recado(self, motivo: str, texto: str, urgente: bool = False) -> int:
        """Deja el recado ya, aunque falte cómo llamarle: si se va a medias, no se pierde."""
        cid = self.reconoce()
        c = (
            self.conn.execute("SELECT nombre, apellidos, telefono FROM cliente WHERE id = ?", (cid,)).fetchone()
            if cid
            else None
        )
        nombre = f"{c['nombre']} {c['apellidos'] or ''}".strip()[:80] if c else self.d.get("nombre")
        tel = self.telefono or self.d.get("telefono")
        cur = self.conn.execute(
            "INSERT INTO recepcionista_recado (conversacion_id, motivo, urgente, cliente_id, nombre, telefono, texto,"
            " creado_en) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (self.id, motivo, int(urgente), cid, nombre, tel, texto[:2000], self.ahora.isoformat(timespec="seconds")),
        )
        self.d["recado_id"] = cur.lastrowid
        return cur.lastrowid

    def a_persona(self, motivo: str, texto: str, *antes: str, urgente: bool = False) -> None:
        """Pasa la conversación a una persona. Desde aquí el asistente solo recoge cómo llamarle."""
        self.di(*antes)
        self.recado(motivo, texto, urgente)
        self.estado, self.opciones = "persona", []
        self.pide_contacto()

    def pide_contacto(self) -> None:
        r = self.conn.execute(
            "SELECT nombre, telefono FROM recepcionista_recado WHERE id = ?", (self.d["recado_id"],)
        ).fetchone()
        if not r["telefono"]:
            self.di("¿Cómo te llamas y a qué teléfono te llamamos?", paso="contacto")
        elif not r["nombre"]:
            self.di("¿Cómo te llamas?", paso="contacto")
        else:
            self.di(f"Se lo he dejado al equipo. {self.cuando_llaman()}", paso="avisado")

    def cuando_llaman(self) -> str:
        """Sin prometer una hora: dice cuándo hay alguien, que es lo que se sabe."""
        abierto = any(a <= self.ahora < c for a, c in agenda.tramos_del_dia(self.conn, self.hoy))
        if abierto:
            return "Te llamará una persona. Ahora mismo estamos abiertos."
        for i in range(15):
            for abre, _ in agenda.tramos_del_dia(self.conn, self.hoy + timedelta(days=i)):
                if abre > self.ahora:
                    return (
                        "Te llamará una persona. Ahora está cerrado; abrimos "
                        f"{_dia_texto(abre.date(), self.hoy)}, a las {abre:%H:%M}."
                    )
        return "Te llamará una persona cuando abramos."

    def contacto(self, texto: str) -> None:
        rid = self.d["recado_id"]
        r = self.conn.execute(
            "SELECT nombre, telefono, texto FROM recepcionista_recado WHERE id = ?", (rid,)
        ).fetchone()
        n, tel = lengua.nombre(texto), lengua.telefono(texto)
        if (n and not r["nombre"]) or (tel and not r["telefono"]):
            self.conn.execute(
                "UPDATE recepcionista_recado SET nombre = COALESCE(nombre, ?), telefono = COALESCE("
                "telefono, ?) WHERE id = ?",
                (n[:80] if n else None, tel, rid),
            )
            self.d["nombre"], self.d["telefono"] = r["nombre"] or n, r["telefono"] or tel
            return self.pide_contacto()
        self.suma_al_recado(texto)
        if self.paso == "avisado":
            self.di("Lo añado al recado.")
        elif self.d.get("insiste"):  # no insiste más: el recado ya está con lo que haya
            tel_centro = f" También puedes llamar al {self.centro['telefono']}." if self.centro["telefono"] else ""
            self.di(f"Lo añado al recado. Sin un teléfono no podremos llamarte.{tel_centro}")
        else:
            self.d["insiste"] = True
            self.di("Lo añado al recado. Para llamarte necesito tu nombre y un teléfono de nueve cifras.")

    def suma_al_recado(self, texto: str) -> None:
        self.conn.execute(
            "UPDATE recepcionista_recado SET texto = substr(texto || char(10) || ?, 1, 2000) WHERE id = ?",
            (texto, self.d["recado_id"]),
        )

    # --- urgencias ---

    def urgencia(self, cual: str, texto: str) -> None:
        tel = self.centro["telefono"]
        if cual == "crisis":
            frases = [
                "Siento mucho que estés pasando por esto. Yo soy un asistente automático y no puedo ayudarte como"
                " mereces, pero hay personas que sí, ahora mismo.",
                "Llama al 024, la línea de atención a la conducta suicida, a cualquier hora. Si estás en peligro,"
                " llama al 112. Si puedes, no te quedes a solas: avisa a alguien de confianza.",
            ]
        elif cual == "malestar":
            frases = [
                "Siento que lo estés pasando mal. Yo soy un asistente automático y esto es para una persona.",
                AHORA_NO,
            ]
        elif cual == "violencia":
            frases = [
                "Siento lo que me cuentas. Yo soy un asistente automático y esto necesita a una persona.",
                "Si estás en peligro, llama al 112. El 016 atiende la violencia contra las mujeres las 24 horas.",
            ]
        elif "animales" in self.modulos:
            frases = [
                "Si es tu animal, no esperes a que te contesten por aquí: llama por teléfono"
                + (f" al {tel}." if tel else " a la clínica."),
                "Si quien está mal es una persona, llama ahora al 112.",
            ]
        else:
            frases = [
                "Esto puede ser una urgencia. Llama ahora al 112.",
                "Yo soy un asistente automático: no puedo valorar lo que te pasa ni pedir ayuda por ti.",
            ]
        self.di(*frases)
        if self.estado == "persona":  # ya había un recado: se suma y se marca
            self.suma_al_recado(texto)
            self.conn.execute(
                "UPDATE recepcionista_recado SET urgente = 1, motivo = 'urgencia' WHERE id = ?", (self.d["recado_id"],)
            )
            return
        self.recado("urgencia", texto, urgente=True)
        self.estado, self.opciones, self.paso = "persona", [], "avisado"
        if not self.conn.execute(
            "SELECT telefono FROM recepcionista_recado WHERE id = ?", (self.d["recado_id"],)
        ).fetchone()[0]:
            self.paso = "contacto"
        self.di("También se lo he dejado al equipo, marcado como urgente.")

    # --- entrada ---

    def recibe(self, texto: str) -> None:
        t = lengua.plano(texto)
        cual = lengua.urgencia(t)
        if not cual and self.psicologia and lengua.malestar(t):
            cual = "malestar"
        if not cual and "animales" in self.modulos and lengua.animal_grave(t):
            cual = "vital"
        if cual:
            return self.urgencia(cual, texto)
        antes = self.opciones_de_antes()
        if lengua.intencion(t) == "robot":
            self.di(
                "Soy un asistente automático, no una persona. Puedo darte cita, cambiarla o anularla, y pasarte con"
                " una persona cuando quieras."
            )
            if self.estado == "persona" and self.paso == "contacto":
                return self.di("¿Cómo te llamas y a qué teléfono te llamamos?")
            return self.repite(antes)
        if self.estado == "persona":
            return self.contacto(texto)
        if self.d.get("mensajes", 0) >= MAX_MENSAJES:
            return self.a_persona(
                "no_entiende", texto, "Llevamos muchos mensajes y no quiero hacerte perder el tiempo."
            )
        valor = lengua.elegida(t, antes)
        if valor == "persona":
            return self.pide_persona(texto)
        if valor is None and self.paso not in ("recado", "nombre", "quien_nombre"):
            clinico = bool((CLINICOS | DE_CUERPO) & self.modulos)
            if lengua.es_queja(t) or (lengua.mal_resultado(t) and not clinico):
                return self.a_persona("queja", texto, "Esto lo tiene que ver una persona del equipo.")
            if self.taller and lengua.coche_en_peligro(t):
                return self.a_persona(
                    "seguridad",
                    texto,
                    "No puedo decirte si es seguro circular así: eso lo tiene que"
                    " ver un mecánico. Ante la duda, no muevas el coche. Si hay peligro o estás en la"
                    " carretera, llama al 112.",
                    urgente=True,
                )
            if not self.taller and lengua.de_salud(t) and not self.pasa_salud(t, texto):
                return self.a_persona(
                    "salud",
                    texto,
                    "Esto lo tiene que valorar quien te atiende: yo no puedo aconsejarte"
                    " sobre salud. Si te encuentras muy mal, llama al 112.",
                    urgente=True,
                )
            if self.lo_ve_una_persona(t, texto):
                return
        if valor == "dejarlo" or lengua.DEJARLO.search(t):
            self.al_principio()
            return self.di("De acuerdo, lo dejamos. ¿Necesitas algo más?", opciones=self.menu())
        paso = getattr(self, f"en_{self.paso}")
        if paso(t, texto, valor):
            self.d.pop("no_entiende", None)
            return
        # En mitad de algo puede pedir otra cosa.
        que = lengua.intencion(t, self.taller)
        if self.paso != "inicio" and que and que not in ("hola", "pedir", "no_puedo", "servicios"):
            self.d.pop("no_entiende", None)
            if que in ("horario", "donde", "precio", "dura", "margen"):
                self.duda(que, t)
                return self.repite(antes)
            if que != "adios":
                self.al_principio()
            return self.atiende(que, t, texto)
        if self.paso not in ("inicio", "equipo") and lengua.sin_dato(t):
            self.di("De eso no tengo el dato. Cuando acabemos, pregúntamelo otra vez y se lo paso al equipo.")
            return self.repite(antes)
        self.no_entiende(texto, antes)

    def lo_ve_una_persona(self, t: str, texto: str) -> bool:
        """Frases normales que una regla contestaría mal: mejor una persona que una respuesta que no viene a cuento."""
        if lengua.de_sus_datos(t):
            self.a_persona("persona", texto, "Eso lo tiene que ver una persona del equipo.")
        elif lengua.lo_deja(t):
            self.a_persona(
                "persona",
                texto,
                "Entendido. Para eso, mejor que hables con una persona del equipo.",
                *((AHORA_NO,) if self.psicologia else ()),
            )
        elif (CLINICOS | DE_CUERPO) & self.modulos and (lengua.pide_consejo(t) or lengua.mal_resultado(t)):
            self.a_persona(
                "salud",
                texto,
                "Esto lo tiene que contestar quien te atiende: yo no puedo aconsejarte sobre salud. Si te encuentras"
                " muy mal, llama al 112.",
                urgente=True,
            )
        elif lengua.llega_tarde(t):
            self.a_persona("cita", texto, "Gracias por avisar. Se lo digo al equipo.", urgente=True)
        elif self.taller and lengua.del_presupuesto(t):
            self.a_persona(
                "coche",
                texto,
                "El presupuesto se acepta o se rechaza por escrito con el taller, así que esto lo ve una persona.",
                urgente=True,
            )
        elif self.paso == "inicio" and lengua.de_otra_persona(t):
            self.di(
                "No puedo darte datos de otra persona. Si la cita o el coche son tuyos, te lo miro.",
                opciones=self.menu(),
            )
        elif (
            self.paso in ("inicio", "servicio")
            and lengua.intencion(t) in (None, "pedir")
            and (lengua.para_varios(t) or lengua.pide_varias_cosas(t, self.servicios()))
        ):
            self.a_persona(
                "cita",
                texto,
                "Para varias personas o varias cosas a la vez hay que juntar los tiempos, y eso lo hace una persona.",
            )
        else:
            return False
        return True

    def opciones_de_antes(self) -> list[dict]:
        return self.d.pop("opciones", [])

    def repite(self, antes: list[dict]) -> None:
        """Contesta a la duda y vuelve a donde estaba, con los mismos botones."""
        self.opciones = antes
        if self.paso != "inicio" and self.d.get("pregunta"):
            self.di(self.d["pregunta"])

    def pasa_salud(self, t: str, texto: str) -> bool:
        """En un centro de salud, «quiero cita, me duele la espalda» es una petición de cita normal: se da y se
        le cuenta a quien atiende. Una pregunta («¿es normal que…?») no."""
        if lengua.pregunta_de_salud(t):
            return False
        pidiendo = lengua.intencion(t) == "pedir" or self.d.get("objetivo") == "pedir"
        if pidiendo or lengua.servicios(t, self.servicios()):
            if CLINICOS & self.modulos or "animales" in self.modulos:
                self.d["nota"] = texto[:200]
                if not self.d.get("dicho_salud"):
                    self.d["dicho_salud"] = True
                    self.di("Yo no puedo valorar síntomas, pero se lo apunto a quien te atienda.")
                return True
        return False

    def no_entiende(self, texto: str, antes: list[dict]) -> None:
        largo = len(lengua.plano(texto).split()) > 2
        if self.psicologia and largo and self.paso == "inicio" and not lengua.del_centro(lengua.plano(texto)):
            # Aquí no se hace repetir a nadie lo que ha contado.
            return self.a_persona(
                "no_entiende", texto, "No te he entendido bien y prefiero que lo lea una persona.", AHORA_NO
            )
        n = self.d["no_entiende"] = self.d.get("no_entiende", 0) + 1
        if n >= 2:
            self.d.pop("no_entiende")
            return self.a_persona(
                "no_entiende", texto, "No te estoy entendiendo y prefiero que te atienda una persona."
            )
        self.di("Perdona, no te he entendido.", opciones=antes or self.menu())
        if self.paso != "inicio" and self.d.get("pregunta"):
            self.di(self.d["pregunta"])
        else:
            if largo and "animales" in self.modulos:
                tel = self.centro["telefono"]
                self.di("Si tu animal está mal, no esperes: llama por teléfono" + (f" al {tel}." if tel else "."))
            elif largo and CLINICOS & self.modulos:
                self.di("Si es algo de salud que no puede esperar, llama al 112.")
            self.di("Puedo ayudarte con esto:")

    def pregunta(self, texto: str, paso: str, opciones: list[dict] | None = None, otra_vez: str | None = None) -> bool:
        """Pregunta y recuerda la pregunta (o cómo decirla la segunda vez), por si hay que repetirla."""
        self.d["pregunta"] = otra_vez or texto
        self.di(texto, opciones=opciones or [], paso=paso)
        return True

    # --- inicio ---

    def en_inicio(self, t: str, texto: str, valor: str | None) -> bool:
        que = valor or lengua.intencion(t, self.taller)
        if not valor and (
            (que in SE_PUEDE_NO_SABER and lengua.sin_dato(t))
            or (que in (*SE_PUEDE_NO_SABER, "coche") and lengua.a_domicilio(t))
        ):
            return self.no_lo_se(texto)
        casa = lengua.servicios(t, self.servicios())
        # «Quiero cambiar el aceite» es pedir un trabajo, no cambiar una cita.
        if casa and (que is None or que == "pedir" or (que == "cambiar" and "cita" not in t.split())):
            que = "pedir"
        c = lengua.cuando(t, self.hoy)
        if que is None and c.algo and not c.mal:
            que = "pedir"
        # «ok», «sí», un emoji: no hay nada que entender. Pero «no como nada desde ayer» no es un «no».
        if que is None and (not t or (len(t.split()) <= 4 and lengua.si_o_no(t) is not None)):
            que = "hola"
        if que is None and self.taller and lengua.MATRICULA.search(t):  # escribe solo la matrícula
            que = "coche"
        if que is None:
            return False
        self.atiende(que, t, texto)
        return True

    def no_lo_se(self, texto: str) -> bool:
        """Una pregunta normal de la que el programa no tiene el dato: lo dice y ofrece preguntarlo, sin cerrar nada."""
        self.d["recado_de"] = texto
        return self.pregunta(
            "De eso no tengo el dato, y prefiero no inventármelo. ¿Se lo paso al equipo?",
            "equipo",
            [_op("Sí, pasádselo", "equipo"), *self.menu()[:-1]],
        )

    def en_equipo(self, t: str, texto: str, valor: str | None) -> bool:
        if valor == "equipo" or (valor is None and lengua.si_o_no(t)):
            self.a_persona("recado", self.d.pop("recado_de"), "Apuntado.")
            return True
        self.al_principio()
        if valor is None and lengua.si_o_no(t) is False and len(t.split()) <= 3:
            self.di("De acuerdo. ¿Necesitas algo más?", opciones=self.menu())
            return True
        return self.en_inicio(t, texto, valor)

    def atiende(self, que: str, t: str, texto: str) -> None:
        if que == "hola":
            self.di("¡Hola! ¿En qué te ayudo?", opciones=self.menu(), paso="inicio")
        elif que == "adios":
            self.al_principio()
            self.di("A ti. Si necesitas algo más, escríbeme.")
        elif que in ("horario", "donde", "precio", "servicios", "dura", "margen"):
            self.duda(que, t)
            self.opciones = self.menu()
        elif que == "persona":
            self.pide_persona(texto)
        elif que == "recado" and len(t.split()) > 4:  # «necesito la factura de mi última visita»: ya está dicho
            self.a_persona("recado", texto, "Apuntado.")
        elif que == "recado":
            self.pregunta("¿Qué les digo?", "recado")
        elif que == "coche":
            self.d["objetivo"] = "coche"
            self.coche(t)
        elif que == "no_puedo":
            dia = lengua.cuando(t, self.hoy).dia
            self.d["origen"] = dia.isoformat() if dia else None
            self.pregunta(
                "¿Quieres cambiar la cita a otro momento o anularla?",
                "cambiar_o_anular",
                [_op("Cambiarla", "cambiar"), _op("Anularla", "anular"), PERSONA],
            )
        elif que in ("cambiar", "anular", "consultar"):
            self.d["objetivo"] = que
            # «La del viernes al lunes»: lo de «del viernes» dice cuál; el resto, adónde.
            cual, resto = lengua.de_cuando(t, self.hoy) if que == "cambiar" else (lengua.cuando(t, self.hoy).dia, "")
            if cual:
                self.d["origen"] = cual.isoformat()
            c = lengua.cuando(resto, self.hoy)
            if c.algo and not c.mal:
                self.guarda_cuando(c)
            self.busca_cita()
        else:
            self.d["objetivo"] = "pedir"
            self.pide(t)

    def pide_persona(self, texto: str) -> None:
        t = lengua.plano(texto)
        if len(t.split()) > 8:  # ya ha contado para qué
            return self.a_persona("persona", texto, "Claro.")
        self.pregunta("Claro. ¿Sobre qué es? Así ya lo saben cuando te llamen.", "recado")
        self.d["recado"] = "persona"

    def en_recado(self, t: str, texto: str, valor: str | None) -> bool:
        motivo = self.d.pop("recado", None) or "recado"
        if lengua.es_queja(t):
            motivo = "queja"
        self.a_persona(motivo, texto, "Apuntado.")
        return True

    def en_cambiar_o_anular(self, t: str, texto: str, valor: str | None) -> bool:
        if valor in ("cambiar", "anular"):
            self.atiende(valor, t, texto)
            return True
        return False

    def duda(self, que: str, t: str) -> None:
        if que == "horario":
            c = lengua.cuando(t, self.hoy)
            if c.dia and not c.semana:
                tramos = agenda.tramos_del_dia(self.conn, c.dia)
                cuando = _dia_texto(c.dia, self.hoy).capitalize()
                return self.di(
                    f"{cuando}, abrimos " + " y ".join(f"de {a:%H:%M} a {b:%H:%M}" for a, b in tramos) + "."
                    if tramos
                    else f"{cuando} está cerrado."
                )
            self.di(*self.horario())
            if "festivo" in t:
                self.di("De un festivo, dime el día y te digo si está apuntado como cerrado.")
        elif que == "margen":
            n = self.ajuste["horas_cambio"]
            self.di(
                (f"Por aquí puedes cambiarla o anularla hasta {n} {'hora' if n == 1 else 'horas'} antes." if n else
                 "Por aquí puedes cambiarla o anularla hasta que empiece.")
                + " Con menos tiempo, lo ve una persona."
            )
        elif que == "dura":
            casa = lengua.servicios(t, self.servicios()) or ([] if self.taller else self.servicios())
            self.di(
                " · ".join(f"{s['nombre']}: {s['duracion_min']} minutos" for s in casa[:6]) + "."
                if casa and not self.taller
                else "Cuánto se tarda en un coche lo dice el taller cuando lo ve."
            )
        elif que == "donde":
            self.di(
                f"Estamos en {self.centro['direccion']}."
                if self.centro["direccion"]
                else "No tengo apuntada la dirección. Si quieres, te llama una persona y te lo dice."
            )
        elif que == "servicios":
            lista = self.servicios()
            self.di(
                "Puedo darte cita para: " + ", ".join(s["nombre"] for s in lista) + "."
                if lista
                else "Las citas las da una persona."
            )
        elif self.taller:
            self.di("El precio te lo da el taller en un presupuesto por escrito, antes de empezar.")
        else:
            casa = lengua.servicios(t, self.servicios())
            if casa:
                self.di(" · ".join(f"{s['nombre']}: {_euros(s['precio_cent'])}" for s in casa[:4]) + ".")
            else:
                self.di(
                    "Dime de qué servicio y te digo el precio. Tenemos: "
                    + ", ".join(s["nombre"] for s in self.servicios())
                    + "."
                )

    def horario(self) -> list[str]:
        por_dia: list[tuple[str, str]] = []
        for i, nombre in enumerate(DIAS):
            tramos = " y ".join(
                f"de {f['abre']} a {f['cierra']}"
                for f in self.conn.execute("SELECT abre, cierra FROM horario WHERE dia_semana = ? ORDER BY abre", (i,))
            )
            por_dia.append((nombre, tramos))
        grupos: list[list] = []
        for nombre, tramos in por_dia:
            if grupos and grupos[-1][2] == tramos:
                grupos[-1][1] = nombre
            else:
                grupos.append([nombre, nombre, tramos])
        frase = "; ".join(
            (a if a == b else f"de {a} a {b}" if DIAS.index(b) - DIAS.index(a) > 1 else f"{a} y {b}") + f", {t}"
            for a, b, t in grupos
            if t
        )
        salida = [f"Abrimos {frase}."]
        for i in range(8):
            d = self.hoy + timedelta(days=i)
            motivo = agenda.cierre_del_dia(self.conn, d)
            if motivo:
                salida.append(f"{_dia_texto(d, self.hoy).capitalize()} está cerrado.")
        return salida

    # --- pedir cita ---

    def pide(self, t: str) -> None:
        """Saca de la frase todo lo que diga (servicio, día, hora, con quién) y pregunta solo lo que falte."""
        if "servicio_id" not in self.d:
            casa = lengua.servicios(t, self.servicios())
            if len(casa) == 1:
                self.d["servicio_id"] = casa[0]["id"]
        else:
            casa = []
        p = self.quien_atiende(t)
        if p:
            self.d["persona_id"] = p
        c = lengua.cuando(t, self.hoy)
        if c.algo and not c.mal:
            self.guarda_cuando(c)
        if "servicio_id" not in self.d:
            lista = casa or self.servicios()
            if not lista:
                return self.a_persona("cita", t, "Las citas las da una persona del equipo.")
            self.pregunta(
                "¿Cuál de estos?" if casa else "¿Para qué es la cita?",
                "servicio",
                [_op(s["nombre"], f"s{s['id']}") for s in lista],
            )
            return
        if c.mal:
            self.di(c.mal)
        self.ofrece()

    def en_servicio(self, t: str, texto: str, valor: str | None) -> bool:
        if valor and valor[0] == "s":
            self.d["servicio_id"] = int(valor[1:])
        elif not lengua.servicios(t, self.servicios()):
            c = lengua.cuando(t, self.hoy)
            if not c.algo or c.mal:
                return False
        self.pide(t)
        return True

    def guarda_cuando(self, c: lengua.Cuando) -> None:
        """Suma lo que acaba de decir a lo que ya había dicho: «el jueves» y después «por la tarde»."""
        antes = self.d.get("cuando") or {}
        nuevo = {
            "dia": c.dia.isoformat() if c.dia else None,
            "semana": c.semana,
            "hora": c.hora,
            "desde": c.desde,
            "hasta": c.hasta,
            "franja": c.franja,
        }
        if not c.dia:
            nuevo["dia"], nuevo["semana"] = antes.get("dia"), antes.get("semana", False)
        elif not any((c.hora, c.desde, c.hasta, c.franja)):
            nuevo.update({k: antes.get(k) for k in ("hora", "desde", "hasta", "franja")})
        self.d["cuando"] = nuevo

    def _busca(self, desde: datetime, dias: int, cada_hora: bool, limite: int = 400) -> list[agenda.Hueco]:
        """Huecos de la agenda que cumplen la franja y las horas que ha dicho."""
        if dias <= 0:
            return []
        q = self.d.get("cuando") or {}
        lista = agenda.huecos(
            self.conn,
            self.d["servicio_id"],
            agenda.a_texto(desde),
            persona_id=self.d.get("persona_id"),
            dias=dias,
            limite=limite,
            uno_por_hora=cada_hora,
        )

        def vale(h: str) -> bool:
            return (
                (q.get("franja") != "manana" or h < "14:00")
                and (q.get("franja") != "tarde" or h >= "14:00")
                and (not q.get("desde") or h >= q["desde"])
                and (not q.get("hasta") or h < q["hasta"])
            )

        return [h for h in lista if vale(h.inicio[11:16])]

    def _primero(self) -> datetime:
        """Desde cuándo puede dar cita: ahora más las horas de margen, en un cuarto de hora en punto."""
        m = self.ahora + timedelta(hours=self.ajuste["horas_antes"])
        return (m + timedelta(minutes=-m.minute % 15)).replace(second=0, microsecond=0)

    def tarde_para(self, inicio: str) -> bool:
        """Contestó horas o días después de que se la ofreciera: esa hora ya no vale. Media hora de cortesía, para no
        quitársela a quien solo ha tardado un poco en decir que sí."""
        cuando = agenda.a_fecha(inicio)
        return cuando <= self.ahora or cuando < self._primero() - timedelta(minutes=30)

    @staticmethod
    def _reparte(lista: list[agenda.Hueco], cuantos: int = 3) -> list[agenda.Hueco]:
        """El primero y otros dos distintos (otra parte del día u otro día), para que haya donde elegir."""
        elegidos, vistos = [], set()
        for h in lista:
            clave = (h.inicio[:10], h.inicio[11:13] >= "14")
            if clave not in vistos:
                elegidos.append(h)
                vistos.add(clave)
        for h in lista:
            if len(elegidos) >= cuantos:
                break
            if h not in elegidos:
                elegidos.append(h)
        return sorted(elegidos[:cuantos], key=lambda h: h.inicio)

    def ofrece(self) -> bool:
        q = self.d.get("cuando") or {}
        primero = self._primero()
        tope = self.hoy + timedelta(days=self.ajuste["dias_max"])
        dia = date.fromisoformat(q["dia"]) if q.get("dia") else None
        if dia and dia > tope:
            self.di(f"Por aquí doy citas hasta {_dia_texto(tope, self.hoy)}.")
            self.d["cuando"] = None
            return self.pregunta(
                "¿Te busco antes o prefieres que te llame una persona?",
                "cuando",
                [_op("Lo antes posible", "antes"), PERSONA],
            )
        desde = max(primero, datetime.combine(dia, datetime.min.time())) if dia else primero
        lista: list[agenda.Hueco] = []
        frase = ""
        if dia and not q.get("semana"):
            del_dia = self._busca(desde, 1, not q.get("hora")) if desde.date() == dia else []
            if q.get("hora"):
                pedida = datetime.combine(dia, datetime.strptime(q["hora"], "%H:%M").time())
                cerca = sorted(del_dia, key=lambda h: abs(agenda.a_fecha(h.inicio) - pedida))
                if cerca and cerca[0].inicio[11:16] == q["hora"]:
                    return self.elige(cerca[0], directo=True)
                separados: list[agenda.Hueco] = []
                for h in cerca:  # las más cercanas, con media hora al menos entre ellas
                    if all(
                        abs(agenda.a_fecha(h.inicio) - agenda.a_fecha(x.inicio)) >= timedelta(minutes=30)
                        for x in separados
                    ):
                        separados.append(h)
                lista = sorted(separados[:3], key=lambda h: h.inicio)
                frase = f"A las {q['hora']} no hay sitio. Lo más cercano ese día:"
            else:
                lista = self._reparte(del_dia)
                frase = f"Para {_dia_texto(dia, self.hoy)} tengo:"
            if not lista:
                cierre = agenda.cierre_del_dia(self.conn, dia) or not agenda.tramos_del_dia(self.conn, dia)
                self.di(
                    f"{_dia_texto(dia, self.hoy).capitalize()} "
                    + ("está cerrado." if cierre else "no me queda ningún hueco así.")
                )
                desde = max(primero, datetime.combine(dia + timedelta(days=1), datetime.min.time()))
        if not lista:
            dias = (tope - desde.date()).days + 1
            varios = self._busca(desde, dias, not q.get("hora"), 400 if q.get("hora") else 60)
            if q.get("hora"):
                varios = [h for h in varios if h.inicio[11:16] == q["hora"]] or varios
            lista = self._reparte(varios)
            frase = "Lo primero que tengo es:" if not dia or q.get("semana") else "Después, lo primero es:"
            if q.get("semana") and lista and dia and lista[0].inicio[:10] > (dia + timedelta(days=6)).isoformat():
                self.di("Esa semana está completa.")
        if not lista:
            if q:  # sin las condiciones puede que sí haya
                self.d["cuando"] = None
                self.di("No encuentro ningún hueco así.")
                return self.ofrece()
            servicio = self.servicio(self.d["servicio_id"])["nombre"]
            self.a_persona(
                "cita",
                f"Quiere cita para {servicio} y no hay huecos.",
                "Ahora mismo no me queda ningún hueco. Le dejo el recado a una persona para que te busque uno.",
            )
            return True
        self.d["huecos"] = [[h.inicio, h.persona_id, h.sala_id] for h in lista]
        ops = [_op(_corto(h.inicio), f"h{i}") for i, h in enumerate(lista)] + [_op("Otro día u otra hora", "otro")]
        servicio = self.servicio(self.d["servicio_id"])
        if not self.d.get("cita_id") and not self.d.get("dicho_servicio") == servicio["id"]:
            self.d["dicho_servicio"] = servicio["id"]
            self.di(f"{servicio['nombre']}, {servicio['duracion_min']} minutos.")
        return self.pregunta(frase, "hueco", ops, "Elige una de estas horas o dime otro día:")

    def en_hueco(self, t: str, texto: str, valor: str | None) -> bool:
        if valor and valor[0] == "h":
            i, p, s = self.d["huecos"][int(valor[1:])]
            return self.elige(agenda.Hueco(i, i, p, s))
        c = lengua.cuando(t, self.hoy)
        if c.mal:
            self.di(c.mal)
            return self.ofrece()
        # «A las 12:30» eligiendo entre lo ofrecido, sin decir otro día.
        if c.hora and not c.dia:
            iguales = [h for h in self.d["huecos"] if h[0][11:16] == c.hora]
            if len(iguales) == 1:
                return self.elige(agenda.Hueco(iguales[0][0], iguales[0][0], iguales[0][1], iguales[0][2]))
        p = self.quien_atiende(t)
        if p:
            self.d["persona_id"] = p
        casa = [] if self.d.get("cita_id") else lengua.servicios(t, self.servicios())
        if len(casa) == 1:
            self.d["servicio_id"] = casa[0]["id"]
        if c.algo:
            if c.hora and not c.dia and len({h[0][:10] for h in self.d["huecos"]}) == 1:
                self.d["cuando"] = {**(self.d.get("cuando") or {}), "dia": self.d["huecos"][0][0][:10], "semana": False}
            self.guarda_cuando(c)
        if c.algo or p or len(casa) == 1:
            return self.ofrece()
        dicho = [h for h in self.d["huecos"] if lengua.plano(_corto(h[0]).split(",")[0]) in t]
        if len(dicho) == 1:
            return self.elige(agenda.Hueco(dicho[0][0], dicho[0][0], dicho[0][1], dicho[0][2]))
        if valor == "otro" or lengua.OTRO.search(t) or lengua.si_o_no(t) is False:
            self.d["cuando"] = None
            return self.pregunta(
                "¿Qué día te viene bien? Puedes decirme «el jueves por la tarde» o «el 12 a las 17:00».",
                "cuando",
                [_op("Lo antes posible", "antes"), PERSONA],
            )
        if lengua.si_o_no(t) and len(self.d["huecos"]) == 1:
            i, p, s = self.d["huecos"][0]
            return self.elige(agenda.Hueco(i, i, p, s))
        return False

    def en_cuando(self, t: str, texto: str, valor: str | None) -> bool:
        c = lengua.cuando(t, self.hoy)
        if valor == "antes":
            self.d["cuando"] = None
            return self.ofrece()
        if c.mal:
            return self.pregunta(
                f"{c.mal} ¿Qué otro te viene bien?", "cuando", [_op("Lo antes posible", "antes"), PERSONA]
            )
        if not c.algo:
            return False
        p = self.quien_atiende(t)
        if p:
            self.d["persona_id"] = p
        self.guarda_cuando(c)
        return self.ofrece()

    def elige(self, h: agenda.Hueco, directo: bool = False) -> bool:
        self.d["hueco"] = [h.inicio, h.persona_id, h.sala_id]
        if directo:
            self.di("Sí, hay sitio.")
        return self.confirma_cambio() if self.d.get("cita_id") else self.para_quien()

    def para_quien(self) -> bool:
        if self.reconoce() and not self.d.get("para_otro"):
            return self.que_animal()
        if not self.d.get("nombre_cita"):
            return self.pregunta("¿A nombre de quién la pongo? Dime nombre y apellido.", "nombre")
        if not self.d.get("telefono_cita"):
            if not self.telefono:
                return self.pregunta("¿Y un teléfono, por si hay algún cambio?", "telefono")
            self.d["telefono_cita"] = self.telefono
        return self.que_animal()

    def en_nombre(self, t: str, texto: str, valor: str | None) -> bool:
        n = lengua.nombre(texto)
        if not n:
            return False
        self.d["nombre_cita"] = n
        tel = lengua.telefono(texto)
        if tel:
            self.d["telefono_cita"] = tel
        return self.para_quien()

    def en_telefono(self, t: str, texto: str, valor: str | None) -> bool:
        tel = lengua.telefono(texto)
        if not tel:
            return False
        self.d["telefono_cita"] = tel
        return self.para_quien()

    def que_animal(self) -> bool:
        """Veterinaria: cada cita es de un animal de alta. A quien no se conoce, le da la cita una persona."""
        if "animales" not in self.modulos or self.d.get("animal_id"):
            return self.confirma_cita()
        cid = None if self.d.get("para_otro") else self.d.get("cliente_id")
        vivos = (
            [
                dict(f)
                for f in self.conn.execute(
                    "SELECT id, nombre FROM animal WHERE cliente_id = ? AND baja IS NULL ORDER BY id", (cid,)
                )
            ]
            if cid
            else []
        )
        if not vivos:
            self.d["nombre"] = self.d.get("nombre_cita") or self.d.get("nombre")
            self.d["telefono"] = self.d.get("telefono_cita") or self.d.get("telefono")
            servicio = self.servicio(self.d["servicio_id"])["nombre"]
            self.a_persona(
                "cita",
                f"Quiere cita para {servicio}, {_corto(self.d['hueco'][0])}, y hay que dar de alta a su animal.",
                "La primera vez hay que abrir la ficha de tu animal, y eso lo hace una persona. La"
                " hora todavía no está reservada.",
            )
            return True
        if len(vivos) == 1:
            self.d["animal_id"] = vivos[0]["id"]
            return self.confirma_cita()
        return self.pregunta("¿Para quién es?", "animal", [_op(a["nombre"], f"a{a['id']}") for a in vivos])

    def en_animal(self, t: str, texto: str, valor: str | None) -> bool:
        if not valor or valor[0] != "a":
            return False
        self.d["animal_id"] = int(valor[1:])
        return self.confirma_cita()

    def confirma_cita(self) -> bool:
        s = self.servicio(self.d["servicio_id"])
        inicio, persona_id, _ = self.d["hueco"]
        con = self.conn.execute("SELECT nombre FROM persona WHERE id = ?", (persona_id,)).fetchone()["nombre"]
        otra = []
        if self.d.get("nombre_cita"):
            para = f"A nombre de {self.d['nombre_cita']}."
        elif self.d.get("animal_id"):
            a = self.conn.execute("SELECT nombre FROM animal WHERE id = ?", (self.d["animal_id"],)).fetchone()["nombre"]
            para = f"Para {a}."
        else:
            c = self.conn.execute("SELECT nombre FROM cliente WHERE id = ?", (self.d["cliente_id"],)).fetchone()
            para = f"A nombre de {c['nombre']}."
            otra = [_op("Es para otra persona", "otra")]
        precio = "" if self.taller else f" Precio: {_euros(s['precio_cent'])}."
        # En el taller, quién repara no se promete: lo reparte el jefe de taller.
        tocayos = self.conn.execute(
            "SELECT COUNT(*) FROM persona WHERE activa = 1 AND nombre LIKE ? || '%'", (con.split()[0],)
        ).fetchone()[0]
        quien = "" if self.taller else f", con {con if tocayos > 1 else con.split()[0]}"
        return self.pregunta(
            f"{s['nombre']}, {_cuando_texto(inicio, self.hoy)}{quien}. {para}{precio} ¿La confirmo?",
            "confirmar",
            [_op("Sí, confirmar", "si"), *otra, _op("Cambiar algo", "no")],
        )

    def en_confirmar(self, t: str, texto: str, valor: str | None) -> bool:
        if valor == "otra":
            self.d["para_otro"] = True
            return self.para_quien()
        r = {"si": True, "no": False}.get(valor or "", lengua.si_o_no(t))
        c = lengua.cuando(t, self.hoy)
        if r is None or (r is False and c.algo):
            if c.algo and not c.mal:
                self.guarda_cuando(c)
                return self.ofrece()
            return False
        if r is False:
            self.d["cuando"] = None
            return self.pregunta(
                "¿Qué cambiamos? Dime otro día u otra hora.",
                "cuando",
                [_op("Lo antes posible", "antes"), _op("Dejarlo", "dejarlo"), PERSONA],
            )
        return self.da_cita()

    def _cliente_para_la_cita(self) -> tuple[int, str, bool]:
        """(cliente, cómo se ha comprobado, si es nuevo). Con el nombre y el teléfono de una ficha, la cita va a esa
        ficha; si no casa, ficha nueva. En ningún caso se le dice si ya existía."""
        if self.d.get("cliente_id") and not self.d.get("para_otro"):
            return self.d["cliente_id"], self.d.get("comprobado", "telefono"), False
        n, tel = self.d["nombre_cita"], self.d["telefono_cita"]
        for f in self.conn.execute(
            "SELECT id, nombre, apellidos, telefono FROM cliente WHERE telefono IS NOT NULL ORDER BY id"
        ).fetchall():
            if lengua.telefono(f["telefono"]) == tel and lengua.casa_nombre(n, f["nombre"], f["apellidos"]):
                return f["id"], "datos", False
        nombre, _, apellidos = n.partition(" ")
        cid = clientes.crear_cliente(
            self.conn,
            nombre,
            apellidos or None,
            telefono=tel,
            notas="Ficha abierta por el recepcionista automático. Sin comprobar.",
        )
        return cid, "nuevo", True

    def da_cita(self) -> bool:
        inicio, persona_id, sala_id = self.d["hueco"]
        s = self.servicio(self.d["servicio_id"])
        que = f"{s['nombre']}, {_corto(inicio)}"
        self.d["nombre"] = self.d.get("nombre_cita") or self.d.get("nombre")
        self.d["telefono"] = self.d.get("telefono_cita") or self.d.get("telefono")
        if self.d.get("dadas", 0) >= MAX_CITAS:
            self.a_persona(
                "cita",
                f"Quiere otra cita más: {que}.",
                "Ya te he dado varias citas en esta conversación. Para"
                " más, prefiero que te atienda una persona. Esta última no está reservada.",
            )
            return True
        if self.tarde_para(inicio):
            self.di("Esa hora ya no te la puedo dar.")
            self.d["cuando"] = None
            return self.ofrece()
        try:
            with transaccion(self.conn):
                cid, comprobado, nuevo = self._cliente_para_la_cita()
                ahora = agenda.a_texto(self.ahora)
                fin = agenda.a_texto(agenda.a_fecha(inicio) + timedelta(minutes=s["duracion_min"]))
                pendientes = self.conn.execute(
                    "SELECT COUNT(*) AS n, IFNULL(SUM(inicio < ? AND fin > ? AND animal_id IS ?), 0) AS a_la_vez"
                    " FROM cita WHERE cliente_id = ? AND estado = 'pendiente' AND inicio > ?",
                    (fin, inicio, self.d.get("animal_id"), cid, ahora),
                ).fetchone()
                if pendientes["a_la_vez"] or pendientes["n"] >= MAX_PENDIENTES:
                    raise _LoVeUnaPersona
                cita = agenda.crear_cita(
                    self.conn,
                    cid,
                    persona_id,
                    s["id"],
                    inicio,
                    sala_id=sala_id,
                    notas=(f"Al pedirla escribió: «{self.d['nota']}»" if self.d.get("nota") else None),
                    animal_id=self.d.get("animal_id"),
                )
                self.accion("dada", cita, None, inicio, comprobado, nuevo)
        except _LoVeUnaPersona:
            self.a_persona(
                "cita",
                f"Quiere cita: {que}. Ya tiene otras pendientes.",
                "Esta cita la tiene que revisar una persona. Todavía no está reservada.",
            )
            return True
        except (Solape, FueraDeHorario):
            self.di("Vaya, esa hora se acaba de ocupar.")
            return self.ofrece()
        self.d["dadas"] = self.d.get("dadas", 0) + 1
        self.di(f"Hecho. {s['nombre']}, {_cuando_texto(inicio, self.hoy)}.")
        if s["consentimiento"]:  # lo haya firmado ya o no: no se le dice nada de su ficha
            self.di("Si todavía no has firmado el consentimiento, llega cinco minutos antes para leerlo con calma.")
        self.di(f"Si no puedes venir, avisa con {self.horas_texto()}. ¿Algo más?")
        self.al_principio()
        self.opciones = self.menu()
        return True

    def horas_texto(self) -> str:
        n = self.ajuste["horas_cambio"]
        return "tiempo" if n < 2 else f"{n} horas de antelación"

    def accion(
        self, que: str, cita_id: int, antes: str | None, despues: str | None, comprobado: str, nuevo: bool = False
    ) -> None:
        self.conn.execute(
            "INSERT INTO recepcionista_accion (conversacion_id, que, cita_id, antes, despues, comprobado,"
            " cliente_nuevo, momento) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (self.id, que, cita_id, antes, despues, comprobado, int(nuevo), self.ahora.isoformat(timespec="seconds")),
        )

    # --- quién es ---

    def fallo_quien(self, texto: str) -> bool:
        n = self.d["fallos"] = self.d.get("fallos", 0) + 1
        if de := self.d.get("matricula") or self.d.get("quien_telefono"):
            self.d["probados"] = [*self.d.get("probados", []), de]
        for k in ("quien_nombre", "quien_telefono", "matricula"):
            self.d.pop(k, None)
        if n >= MAX_FALLOS_QUIEN:
            que = {
                "cambiar": "Quiere cambiar una cita",
                "anular": "Quiere anular una cita",
                "coche": "Pregunta por su coche",
            }.get(self.d.get("objetivo", ""), "Pregunta por su cita")
            self.a_persona(
                "coche" if self.d.get("objetivo") == "coche" else "cita",
                f"{que}. No se ha podido comprobar quién es: compruébalo antes de decirle nada.",
                NO_CASA + " Se lo paso a una persona.",
            )
            return True
        self.di(NO_CASA + " Vamos a probar otra vez.")
        return self.coche("") if self.d.get("objetivo") == "coche" else self.busca_cita()

    def demasiados_fallos(self) -> bool:
        """Este teléfono ha probado datos que no casan en varias conversaciones: ni el dato bueno abre ya nada."""
        if not self.telefono:  # el simulador sin teléfono; un canal de verdad siempre lo da
            return False
        desde = (self.ahora - timedelta(days=1)).isoformat(timespec="seconds")
        n = self.conn.execute(
            "SELECT IFNULL(SUM(json_extract(datos, '$.fallos')), 0) FROM recepcionista_conversacion WHERE telefono = ?"
            " AND id <> ? AND ultimo_en > ?",
            (self.telefono, self.id, desde),
        ).fetchone()[0]
        if n + self.d.get("fallos", 0) < MAX_FALLOS_DIA:
            return False
        return self.para_por_fallos("Desde este teléfono se han probado hoy varios datos que no casan.")

    def muy_probado(self, de: str) -> bool:
        """Lo mismo, mirando a quién se busca: el teléfono de la ficha o la matrícula. Sin esto, bastaría con escribir
        cada vez desde un teléfono distinto. Se cuenta exista o no la ficha, para que la respuesta no lo diga."""
        desde = (self.ahora - timedelta(days=1)).isoformat(timespec="seconds")
        n = self.conn.execute(
            "SELECT COUNT(*) FROM recepcionista_conversacion c, json_each(c.datos, '$.probados') p WHERE p.value = ?"
            " AND c.id <> ? AND c.ultimo_en > ?",
            (de, self.id, desde),
        ).fetchone()[0]
        if n + self.d.get("probados", []).count(de) < MAX_FALLOS_DIA:
            return False
        que = "esta matrícula" if self.d.get("objetivo") == "coche" else f"la ficha del {de}"
        return self.para_por_fallos(f"Hoy se han probado varios datos que no casan para entrar en {que}.")

    def para_por_fallos(self, que: str) -> bool:
        self.a_persona(
            "coche" if self.d.get("objetivo") == "coche" else "cita",
            f"{que} Comprueba quién es antes de decirle nada.",
            "Esto lo tiene que mirar una persona.",
        )
        return True

    def busca_cita(self) -> bool:
        """Primero saber quién es; después, qué cita."""
        if self.reconoce():
            return self.sus_citas(self.d["cliente_id"])
        if self.demasiados_fallos():
            return True
        if self.cliente_del_telefono():
            return self.pregunta(
                "Este teléfono es de varias personas. ¿Cómo te llamas? Nombre y apellido.", "quien_nombre"
            )
        return self.pregunta("Para tu seguridad, primero compruebo quién eres. ¿Nombre y apellido?", "quien_nombre")

    def en_quien_nombre(self, t: str, texto: str, valor: str | None) -> bool:
        n = lengua.nombre(texto)
        if not n:
            return False
        suyas = self.cliente_del_telefono()
        if suyas:
            casan = [f["id"] for f in suyas if lengua.casa_nombre(n, f["nombre"], f["apellidos"])]
            if len(casan) != 1:
                return self.fallo_quien(texto)
            self.d["cliente_id"] = casan[0]
            return self.sus_citas(casan[0])
        self.d["quien_nombre"] = n
        tel = lengua.telefono(texto)
        if tel:
            self.d["quien_telefono"] = tel
            return self.pregunta("¿Qué día es la cita?", "quien_dia")
        return self.pregunta("¿Qué teléfono nos diste?", "quien_telefono")

    def en_quien_telefono(self, t: str, texto: str, valor: str | None) -> bool:
        tel = lengua.telefono(texto)
        if not tel:
            return False
        self.d["quien_telefono"] = tel
        return self.pregunta("¿Qué día es la cita?", "quien_dia")

    def en_quien_dia(self, t: str, texto: str, valor: str | None) -> bool:
        c = lengua.cuando(t, self.hoy)
        if not c.dia or c.semana:
            if re_no_se(t):
                return self.fallo_quien(texto)
            return False
        if self.muy_probado(self.d["quien_telefono"]):
            return True
        citas = [
            f
            for f in self.conn.execute(
                "SELECT ci.id, cl.nombre, cl.apellidos, cl.telefono FROM cita ci JOIN cliente cl"
                " ON cl.id = ci.cliente_id WHERE ci.estado = 'pendiente' AND ci.inicio > ?"
                " AND substr(ci.inicio, 1, 10) = ? ORDER BY ci.inicio",
                (agenda.a_texto(self.ahora), c.dia.isoformat()),
            )
            if f["telefono"]
            and lengua.telefono(f["telefono"]) == self.d["quien_telefono"]
            and lengua.casa_nombre(self.d["quien_nombre"], f["nombre"], f["apellidos"])
        ]
        if not citas:
            return self.fallo_quien(texto)
        self.d["nombre"], self.d["telefono"] = self.d["quien_nombre"], self.d["quien_telefono"]
        self.d["comprobado"] = "datos"
        return self.elige_cita([f["id"] for f in citas])  # solo ve las de ese día

    # --- cambiar, anular y consultar ---

    def sus_citas(self, cliente_id: int) -> bool:
        return self.elige_cita(
            [
                f["id"]
                for f in self.conn.execute(
                    "SELECT id FROM cita WHERE cliente_id = ? AND estado = 'pendiente' AND inicio > ? ORDER BY inicio"
                    " LIMIT 6",
                    (cliente_id, agenda.a_texto(self.ahora)),
                )
            ]
        )

    def cita(self, cita_id: int) -> sqlite3.Row:
        return self.conn.execute(
            f"SELECT ci.*, se.nombre AS servicio, se.solo_caja, se.activo AS se_da, pe.nombre AS persona, an.nombre AS"  # noqa: S608
            f" animal, {SQL_TICKET_CITA} AS ticket FROM cita ci JOIN servicio se ON se.id = ci.servicio_id JOIN"
            " persona pe ON pe.id = ci.persona_id LEFT JOIN animal an ON an.id = ci.animal_id WHERE ci.id = ?",
            (cita_id,),
        ).fetchone()

    def cita_texto(self, c: sqlite3.Row) -> str:
        de = f" ({c['animal']})" if c["animal"] else ""
        return f"{c['servicio']}{de}, {_cuando_texto(c['inicio'], self.hoy)}"

    def elige_cita(self, ids: list[int]) -> bool:
        que = self.d.get("objetivo")
        ese_dia = [i for i in ids if self.cita(i)["inicio"][:10] == self.d.get("origen")]
        ids = ese_dia or ids
        if not ids:
            self.al_principio()
            self.di("No tienes ninguna cita pendiente.", opciones=self.menu())
            return True
        if que == "consultar":
            self.al_principio()
            frase = ["Tu próxima cita: " if len(ids) == 1 else "Tus próximas citas: "]
            self.di(
                frase[0] + "; ".join(self.cita_texto(self.cita(i)) for i in ids) + ".",
                opciones=[
                    _op("Cambiar una cita", "cambiar"),
                    _op("Anular una cita", "anular"),
                    _op("Nada más, gracias", "adios"),
                ],
            )
            return True
        self.d["citas_ok"] = ids
        if len(ids) == 1:
            return self.con_cita(ids[0])
        return self.pregunta(
            "¿Cuál?",
            "cual",
            [_op(self.cita(i)["servicio"] + ", " + _corto(self.cita(i)["inicio"]).lower(), f"c{i}") for i in ids],
        )

    def en_cual(self, t: str, texto: str, valor: str | None) -> bool:
        if not valor or valor[0] != "c" or int(valor[1:]) not in self.d["citas_ok"]:
            return False
        return self.con_cita(int(valor[1:]))

    def con_poco_tiempo(self, c: sqlite3.Row) -> bool:
        """Con menos tiempo del que pide el centro, la cambia o la anula una persona. Se mira al elegirla y otra vez al
        confirmar: entre una cosa y la otra pueden pasar horas."""
        verbo = "cambiar" if self.d["objetivo"] == "cambiar" else "anular"
        falta = agenda.a_fecha(c["inicio"]) - self.ahora
        if falta <= timedelta(0):
            return self.ya_no_esta()
        if falta < timedelta(hours=self.ajuste["horas_cambio"]):
            self.a_persona(
                "cita",
                f"Quiere {verbo} su cita: {c['servicio']}, {_corto(c['inicio'])}.",
                f"Tu cita es {_cuando_texto(c['inicio'], self.hoy)}. Con tan poco tiempo la tiene que {verbo} una"
                " persona. De momento sigue como está.",
                urgente=True,
            )
            return True
        return False

    def con_cita(self, cita_id: int) -> bool:
        c = self.cita(cita_id)
        que = self.d["objetivo"]
        if self.con_poco_tiempo(c):
            return True
        if que == "anular" and c["ticket"]:
            self.a_persona(
                "queja",
                f"Quiere anular una cita que ya está cobrada (ticket {c['ticket']}): {c['servicio']},"
                f" {_corto(c['inicio'])}.",
                "Esa cita ya está pagada, así que la anula una persona. De momento sigue como está.",
            )
            return True
        self.d["cita_id"] = cita_id
        if que == "anular":
            return self.pregunta(
                f"{self.cita_texto(c)}. ¿La anulo?",
                "anular",
                [_op("Sí, anularla", "si"), _op("Mejor cambiarla", "cambiar"), _op("No, la dejo", "no")],
            )
        if (
            not c["se_da"]
            or self.conn.execute(
                "SELECT 1 FROM recepcionista_sin_servicio WHERE servicio_id = ?", (c["servicio_id"],)
            ).fetchone()
            or c["servicio_id"] not in [s["id"] for s in self.servicios()]
        ):
            self.a_persona(
                "cita",
                f"Quiere cambiar su cita: {c['servicio']}, {_corto(c['inicio'])}.",
                "Esa cita la cambia una persona. De momento sigue como está.",
            )
            return True
        self.d["servicio_id"] = c["servicio_id"]
        activa = self.conn.execute(
            "SELECT 1 FROM persona WHERE id = ? AND activa = 1 AND tiene_agenda = 1", (c["persona_id"],)
        ).fetchone()
        self.d["persona_id"] = c["persona_id"] if activa else None  # con quien ya la tenía
        self.di(f"Ahora la tienes {_cuando_texto(c['inicio'], self.hoy)}.")
        if self.d.get("cuando"):
            return self.ofrece()
        return self.pregunta(
            "¿A qué día la paso?", "cuando", [_op("Lo antes posible", "antes"), _op("Dejarla como está", "dejarlo")]
        )

    def confirma_cambio(self) -> bool:
        c = self.cita(self.d["cita_id"])
        return self.pregunta(
            f"Paso tu cita de {c['servicio']} de {_corto(c['inicio']).lower()} a"
            f" {_corto(self.d['hueco'][0]).lower()}. ¿Lo confirmo?",
            "confirmar_cambio",
            [_op("Sí, cambiarla", "si"), _op("Otro día u otra hora", "otro"), _op("Dejarla como está", "dejarlo")],
        )

    def en_confirmar_cambio(self, t: str, texto: str, valor: str | None) -> bool:
        r = {"si": True, "otro": False}.get(valor or "", lengua.si_o_no(t))
        c = lengua.cuando(t, self.hoy)
        if r is not True and c.algo and not c.mal:
            self.guarda_cuando(c)
            return self.ofrece()
        if r is None:
            return False
        if r is False:
            self.d["cuando"] = None
            return self.pregunta(
                "¿Qué día te viene bien?",
                "cuando",
                [_op("Lo antes posible", "antes"), _op("Dejarla como está", "dejarlo")],
            )
        inicio, persona_id, sala_id = self.d["hueco"]
        antes = self.cita(self.d["cita_id"])
        if self.d["cita_id"] not in self.d.get("citas_ok", []) or antes["estado"] != "pendiente":
            return self.ya_no_esta()
        if self.con_poco_tiempo(antes):
            return True
        if self.tarde_para(inicio):
            self.di("Esa hora ya no te la puedo dar. Tu cita sigue como estaba.")
            self.d["cuando"] = None
            return self.ofrece()
        try:
            agenda.mover_cita(self.conn, antes["id"], inicio, persona_id=persona_id, sala_id=sala_id)
        except (Solape, FueraDeHorario):
            self.di("Vaya, esa hora se acaba de ocupar. Tu cita sigue como estaba.")
            return self.ofrece()
        self.accion("cambiada", antes["id"], antes["inicio"], inicio, self.d.get("comprobado", "telefono"))
        self.al_principio()
        self.di(f"Cambiada. Te esperamos {_cuando_texto(inicio, self.hoy)}. ¿Algo más?", opciones=self.menu())
        return True

    def ya_no_esta(self) -> bool:
        self.al_principio()
        self.di("Esa cita ha cambiado o ya ha pasado. Dime otra vez qué necesitas.", opciones=self.menu())
        return True

    def en_anular(self, t: str, texto: str, valor: str | None) -> bool:
        if valor == "cambiar" or (valor is None and lengua.intencion(t) == "cambiar"):
            self.d["objetivo"] = "cambiar"
            return self.con_cita(self.d["cita_id"])
        r = {"si": True, "no": False}.get(valor or "", lengua.si_o_no(t))
        if r is None:
            r = True if lengua.intencion(t) == "anular" else None
        if r is None:
            return False
        if r is False:
            self.al_principio()
            self.di("De acuerdo, tu cita sigue como está. ¿Algo más?", opciones=self.menu())
            return True
        c = self.cita(self.d["cita_id"])
        if self.d["cita_id"] not in self.d.get("citas_ok", []) or c["estado"] != "pendiente" or c["ticket"]:
            return self.ya_no_esta()
        if self.con_poco_tiempo(c):
            return True
        agenda.anular_cita(self.conn, c["id"])
        self.accion("anulada", c["id"], c["inicio"], None, self.d.get("comprobado", "telefono"))
        self.al_principio()
        self.di(f"Anulada: {self.cita_texto(c)}. Gracias por avisar.", opciones=self.menu())
        return True

    # --- el coche ---

    def coche(self, t: str) -> bool:
        if self.reconoce():
            return self.coches_de("o.cliente_id = ?", (self.d["cliente_id"],))
        if self.demasiados_fallos():
            return True
        dicha = lengua.MATRICULA.search(t)  # «soy el del 1234 BCD, ¿está ya?»: no se le vuelve a preguntar
        if dicha and self.en_matricula(dicha[0], dicha[0], None):
            return True
        return self.pregunta("Dime la matrícula del coche.", "matricula")

    def en_matricula(self, t: str, texto: str, valor: str | None) -> bool:
        trozo = next(
            (m for m in re.findall(r"[a-z0-9][a-z0-9 \-]{3,10}[a-z0-9]", t) if any(c.isdigit() for c in m)), None
        )
        if not trozo:
            return False
        try:
            self.d["matricula"] = vehiculos.limpiar(trozo)
        except DatoNoValido:
            return False
        return self.pregunta(
            "¿Y el número de orden? Está en tu resguardo o en tu presupuesto y empieza por OR.", "resguardo"
        )

    def en_resguardo(self, t: str, texto: str, valor: str | None) -> bool:
        m = re.search(r"\b(?:or[ \-]?)?(\d{4})[ \-](\d{1,6})\b", t)
        if not m:
            return self.fallo_quien(texto) if re_no_se(t) else False
        if self.muy_probado(self.d["matricula"]):
            return True
        numero = self.conn.execute(
            "SELECT o.id, o.numero FROM orden o JOIN vehiculo v ON v.id = o.vehiculo_id WHERE"
            " v.matricula = ? AND CAST(substr(o.numero, 4, 4) AS INTEGER) = ? AND"
            " CAST(substr(o.numero, 9) AS INTEGER) = ?",
            (self.d["matricula"], int(m[1]), int(m[2])),
        ).fetchone()
        if not numero:
            return self.fallo_quien(texto)
        return self.coches_de("o.id = ?", (numero["id"],))

    def coches_de(self, condicion: str, valores: tuple) -> bool:
        ordenes = self.conn.execute(
            "SELECT o.*, v.matricula, v.marca, v.modelo FROM orden o JOIN vehiculo v ON v.id = o.vehiculo_id WHERE "
            + condicion
            + " AND o.estado NOT IN ('entregado', 'anulada') ORDER BY o.entrada",
            valores,
        ).fetchall()
        self.d["nota_coche"] = None
        if not ordenes:
            self.al_principio()
            self.di("Ahora mismo no tengo ningún coche tuyo en el taller.", opciones=self.menu())
            return True
        avisar = []
        for o in ordenes[:4]:
            frase, llama = self.como_va(o)
            self.di(frase)
            if llama:
                avisar.append(f"{o['numero']} ({o['matricula']}): {llama}")
        if avisar:
            self.a_persona("coche", "Pregunta por su coche. " + " ".join(avisar))
            return True
        self.al_principio()
        self.opciones = self.menu()
        return True

    def como_va(self, o: sqlite3.Row) -> tuple[str, str | None]:
        """(qué se le dice, qué tiene que hacer una persona). Nunca importes ni averías: eso se lo cuenta el taller."""
        coche = f"Tu {o['marca']} {o['modelo']} ({o['matricula']})"
        previsto = orden_taller.tablero_taller._prevista(self.conn, o)[0]
        cuando = (
            f" La entrega está prevista para {_dia_texto(date.fromisoformat(previsto), self.hoy)}." if previsto else ""
        )
        oculta = self.conn.execute(
            "SELECT 1 FROM averia_oculta WHERE orden_id = ? AND estado IN ('detectada', 'avisada')", (o["id"],)
        ).fetchone()
        if oculta and o["estado"] in ("en_taller", "esperando_piezas"):
            return f"{coche} está en el taller y necesitan hablar contigo.", "hay una avería oculta sin su respuesta."
        if o["estado"] == "listo":
            if not orden_taller.puede_entregarse(self.conn, o["id"], self.hoy)[0]:
                return f"{coche} está terminado.", "está listo, pero la orden no deja entregarlo todavía: míralo."
            return (f"{coche} está listo. Puedes recogerlo en nuestro horario; trae el resguardo.", None)
        if previsto and previsto < self.hoy.isoformat() and o["estado"] in ("en_taller", "esperando_piezas"):
            return (
                f"{coche} todavía está en el taller. La fecha que te dimos ya ha pasado y no tengo una nueva.",
                f"va con retraso (previsto el {previsto[8:10]}/{previsto[5:7]}): dale una fecha nueva.",
            )
        if o["estado"] == "esperando_aceptacion":
            return f"{coche}: el taller espera tu respuesta al presupuesto.", "espera su respuesta al presupuesto."
        return {
            "recepcion": f"{coche} está recibido; el taller lo está revisando para hacerte el presupuesto.",
            "en_taller": f"{coche} está en reparación.{cuando}",
            "esperando_piezas": f"{coche} está esperando una pieza.{cuando}",
        }[o["estado"]], None


class _LoVeUnaPersona(Exception):
    """La cita no se da sola (ya tiene otra a esa hora o demasiadas pendientes)."""


def re_no_se(t: str) -> bool:
    return any(
        x in f" {t} "
        for x in (
            " no se ",
            " no lo se ",
            " ni idea ",
            " no me acuerdo ",
            " no lo recuerdo ",
            " no lo tengo ",
            " no recuerdo ",
            " lo he perdido ",
        )
    )


# ---------- la puerta ----------


def _fila(conn: sqlite3.Connection, conversacion_id: int) -> sqlite3.Row:
    f = conn.execute("SELECT * FROM recepcionista_conversacion WHERE id = ?", (conversacion_id,)).fetchone()
    if not f:
        raise NoEncontrado("Esa conversación no existe o ya se ha borrado.")
    return f


def _apunta(
    conn: sqlite3.Connection,
    conversacion_id: int,
    quien: str,
    textos: list[str],
    ahora: datetime,
    ofrece: list[str] | None = None,
) -> None:
    """Guarda lo dicho. Lo que daba a elegir va con el último mensaje: sin ello, un «la 2» no se entiende al releer."""
    for i, t in enumerate(textos, 1):
        conn.execute(
            "INSERT INTO recepcionista_mensaje (conversacion_id, quien, texto, ofrece, momento) VALUES (?, ?, ?, ?, ?)",
            (
                conversacion_id,
                quien,
                t[:2000],
                json.dumps(ofrece, ensure_ascii=False) if ofrece and i == len(textos) else None,
                ahora.isoformat(timespec="seconds"),
            ),
        )


def empieza(
    conn: sqlite3.Connection, modulos: list[str], telefono: str | None = None, ahora: datetime | None = None
) -> int:
    """Abre una conversación. `telefono` es el que da el canal (el de quien escribe), no uno que diga la persona."""
    ahora = ahora or datetime.now()
    _ajuste(conn)
    tel = lengua.telefono(telefono) if telefono else None
    if telefono and not tel:
        raise DatoNoValido("Pon un teléfono de nueve cifras o déjalo vacío.")
    with transaccion(conn):
        momento = ahora.isoformat(timespec="seconds")
        cid = conn.execute(
            "INSERT INTO recepcionista_conversacion (canal, telefono, empezada_en, ultimo_en)"
            " VALUES ('prueba', ?, ?, ?)",
            (tel, momento, momento),
        ).lastrowid
        ch = _Charla(conn, _fila(conn, cid), modulos, ahora)
        ch.di(
            f"Hola. Soy el asistente automático de {ch.centro['nombre']}: no soy una persona. Puedo darte cita,"
            " cambiarla" + (", anularla o decirte cómo va tu coche." if ch.taller else " o anularla."),
            "¿Qué necesitas? Si prefieres hablar con alguien, dímelo.",
            opciones=ch.menu(),
        )
        _guarda(conn, ch)
        _apunta(conn, cid, "asistente", ch.dice, ahora)
    return cid


def _guarda(conn: sqlite3.Connection, ch: _Charla) -> None:
    ch.d["opciones"] = ch.opciones
    conn.execute(
        "UPDATE recepcionista_conversacion SET ultimo_en = ?, estado = ?, paso = ?, datos = ? WHERE id = ?",
        (ch.ahora.isoformat(timespec="seconds"), ch.estado, ch.paso, json.dumps(ch.d, ensure_ascii=False), ch.id),
    )


def recibe(
    conn: sqlite3.Connection, conversacion_id: int, texto: str, modulos: list[str], ahora: datetime | None = None
) -> dict:
    """Un mensaje de quien escribe. Contesta, guarda lo dicho y devuelve la conversación."""
    ahora = ahora or datetime.now()
    texto = " ".join((texto or "").split())
    if not texto:
        raise DatoNoValido("Escribe algo.")
    if len(texto) > MAX_TEXTO:
        raise DatoNoValido(f"El mensaje es muy largo: hasta {MAX_TEXTO} letras.")
    with transaccion(conn):
        f = _fila(conn, conversacion_id)
        if f["estado"] == "terminada":
            raise DatoNoValido("Esta conversación ya está cerrada: empieza otra.")
        _apunta(conn, conversacion_id, "cliente", [texto], ahora)
        ch = _Charla(conn, f, modulos, ahora)
        ch.d["mensajes"] = ch.d.get("mensajes", 0) + 1
        try:
            with transaccion(conn):
                ch.recibe(texto)
        except ErrorCentro as e:  # una regla del centro que no esperaba: que lo vea una persona, no un error
            ch = _Charla(conn, _fila(conn, conversacion_id), modulos, ahora)
            if ch.estado != "persona":
                ch.a_persona(
                    "no_entiende",
                    f"{texto}\n(El programa no le dejó: {e})",
                    "Esto no lo puedo hacer yo. Se lo paso a una persona.",
                )
        if not ch.dice:
            ch.di("Perdona, no te he entendido.")
        _guarda(conn, ch)
        elegir = ch.paso in ("hueco", "servicio", "cual", "animal")
        _apunta(conn, conversacion_id, "asistente", ch.dice, ahora, [o["t"] for o in ch.opciones] if elegir else None)
    return ver(conn, conversacion_id)


# ---------- lo que ve el equipo ----------


def ver(conn: sqlite3.Connection, conversacion_id: int) -> dict:
    f = _fila(conn, conversacion_id)
    return {
        "id": f["id"],
        "canal": f["canal"],
        "telefono": f["telefono"],
        "empezada_en": f["empezada_en"],
        "ultimo_en": f["ultimo_en"],
        "estado": f["estado"],
        "opciones": [o["t"] for o in json.loads(f["datos"]).get("opciones", [])],
        "mensajes": [
            {**dict(m), "ofrece": json.loads(m["ofrece"] or "[]")}
            for m in conn.execute(
                "SELECT id, quien, texto, ofrece, momento FROM recepcionista_mensaje WHERE conversacion_id = ?"
                " ORDER BY id",
                (conversacion_id,),
            )
        ],
        "recados": [
            dict(r)
            for r in conn.execute(
                "SELECT id, motivo, urgente, atendido_en FROM recepcionista_recado WHERE conversacion_id = ?"
                " ORDER BY id",
                (conversacion_id,),
            )
        ],
        "hecho": _hecho(conn, "a.conversacion_id = ?", (conversacion_id,)),
    }


def _hecho(conn: sqlite3.Connection, condicion: str, valores: tuple, limite: int = 100) -> list[dict]:
    return [
        dict(f)
        for f in conn.execute(
            "SELECT a.id, a.que, a.antes, a.despues, a.comprobado, a.cliente_nuevo, a.momento, a.conversacion_id,"
            " a.cita_id, ci.cliente_id, ci.estado AS cita_estado, ci.inicio AS cita_inicio, se.nombre AS servicio,"
            " pe.nombre AS persona, TRIM(cl.nombre || ' ' || IFNULL(cl.apellidos, '')) AS cliente"
            " FROM recepcionista_accion a JOIN cita ci ON ci.id = a.cita_id JOIN cliente cl"
            " ON cl.id = ci.cliente_id JOIN servicio se ON se.id = ci.servicio_id"
            f" JOIN persona pe ON pe.id = ci.persona_id WHERE {condicion} ORDER BY a.id DESC LIMIT ?",  # noqa: S608
            (*valores, limite),
        )
    ]


def recados(conn: sqlite3.Connection, atendidos: bool = False, limite: int = 100) -> list[dict]:
    return [
        {**dict(r), "motivo_texto": MOTIVOS[r["motivo"]]}
        for r in conn.execute(
            "SELECT r.*, p.nombre AS atendido_por_nombre FROM recepcionista_recado r LEFT JOIN persona p ON p.id ="
            f" r.atendido_por WHERE r.atendido_en IS {'NOT ' if atendidos else ''}NULL"  # noqa: S608
            f" ORDER BY {'r.atendido_en DESC' if atendidos else 'r.urgente DESC, r.id'} LIMIT ?",
            (limite,),
        )
    ]


def resumen(conn: sqlite3.Connection, ahora: datetime) -> dict:
    borrar_viejas(conn, ahora)
    desde = (ahora - timedelta(days=30)).isoformat(timespec="seconds")
    n = dict(conn.execute("SELECT que, COUNT(*) FROM recepcionista_accion WHERE momento >= ? GROUP BY que", (desde,)))
    charlas = conn.execute(
        "SELECT COUNT(*) AS n, IFNULL(SUM(estado = 'persona'), 0) AS a_persona FROM"
        " recepcionista_conversacion WHERE empezada_en >= ?",
        (desde,),
    ).fetchone()
    return {
        "recados": recados(conn),
        "atendidos": recados(conn, True, 20),
        "hecho": _hecho(conn, "a.momento >= ?", (desde,)),
        "conversaciones": [
            dict(f)
            for f in conn.execute(
                "SELECT c.id, c.telefono, c.empezada_en, c.ultimo_en, c.estado, (SELECT COUNT(*) FROM"
                " recepcionista_mensaje m WHERE m.conversacion_id = c.id AND m.quien = 'cliente') AS mensajes,"
                " (SELECT texto FROM recepcionista_mensaje m WHERE m.conversacion_id = c.id AND m.quien = 'cliente'"
                " ORDER BY id LIMIT 1) AS primero FROM recepcionista_conversacion c"
                " ORDER BY c.ultimo_en DESC, c.id DESC LIMIT 60"
            )
        ],
        "cifras": {
            "conversaciones": charlas["n"],
            "a_persona": charlas["a_persona"],
            "dadas": n.get("dada", 0),
            "cambiadas": n.get("cambiada", 0),
            "anuladas": n.get("anulada", 0),
        },
    }


def hoy(conn: sqlite3.Connection) -> dict:
    f = conn.execute(
        "SELECT COUNT(*) AS n, IFNULL(SUM(urgente), 0) AS urgentes FROM recepcionista_recado WHERE atendido_en IS NULL"
    ).fetchone()
    return {"recados": f["n"], "urgentes": f["urgentes"]}


def atender(
    conn: sqlite3.Connection, recado_id: int, persona_id: int, nota: str | None = None, ahora: datetime | None = None
) -> None:
    nota = " ".join((nota or "").split()) or None
    if nota and len(nota) > 300:
        raise DatoNoValido("La nota puede tener hasta 300 letras.")
    with transaccion(conn):
        r = conn.execute("SELECT atendido_en FROM recepcionista_recado WHERE id = ?", (recado_id,)).fetchone()
        if not r:
            raise NoEncontrado("Ese recado no existe o ya se ha borrado.")
        if r["atendido_en"]:
            raise DatoNoValido("Ese recado ya lo atendió alguien.")
        conn.execute(
            "UPDATE recepcionista_recado SET atendido_en = ?, atendido_por = ?, nota = ? WHERE id = ?",
            ((ahora or datetime.now()).isoformat(timespec="seconds"), persona_id, nota, recado_id),
        )
