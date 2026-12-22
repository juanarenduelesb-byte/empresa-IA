"""Lo común de las pruebas del proceso del siniestro (Q3 a Q6): cartera, permisos y un agente por cliente.

Todo inventado. Atalaya es el cliente A; B es el señuelo."""

import json
import uuid
from datetime import date

from sqlalchemy import text

from varios.db.ejecutor import Ejecutor
from varios.db.repositorio import Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.modelos.adaptador import Adaptador
from varios.procesos.reglas import Identidad
from varios.seguros.apertura import Caso
from varios.seguros.extraccion import CASOS, simulado_de_casos
from varios.seguros.proceso import ProcesoSiniestro

LISTA = [Caso(**c) for c in json.loads(CASOS.read_text("utf-8"))["casos"]]
CASO = {c.id: c for c in LISTA}
CAPACIDADES = ("documento.leer", "modelo.extraer_hechos", "aseguradora.abrir_parte")


def agente(cliente) -> Identidad:
    return Identidad(str(uuid.uuid5(cliente, "agente")), str(cliente), persona=False)


def persona(cliente, usuario, *roles) -> Identidad:
    return Identidad(str(usuario), str(cliente), frozenset(roles or ("aprobador",)))


def preparar(motor_admin, clientes) -> None:
    """Lo que en la realidad pone el administrador."""
    polizas = json.loads((CASOS.parent / "cartera.json").read_text("utf-8"))["polizas"]
    with motor_admin.begin() as c:
        for cid, _ in clientes.values():
            c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles, es_persona) "
                           "VALUES (:u, :c, 'agente@x.invalid', 'Agente (inventado)', '[]', false)"),
                      {"u": uuid.uuid5(cid, "agente"), "c": cid})
            for cap in CAPACIDADES:
                c.execute(text("INSERT INTO permiso_capacidad (id, cliente_id, capacidad) VALUES (:i, :c, :p)"),
                          {"i": uuid.uuid4(), "c": cid, "p": cap})
            for p in polizas:
                c.execute(text("INSERT INTO poliza (id, cliente_id, numero, ramo, aseguradora, efecto, vencimiento, "
                               "recibo_pagado, plazo_comunicacion_dias) VALUES (:i, :c, :n, :r, :a, :e, :v, :p, :d)"),
                          {"i": uuid.uuid4(), "c": cid, "n": p["numero"], "r": p["ramo"], "a": p["aseguradora"],
                           "e": p["efecto"], "v": p["vencimiento"], "p": p.get("recibo_pagado", True),
                           "d": p.get("plazo_comunicacion_dias")})


def recibir(engine, cliente, mensaje, canal="correo", dia=date(2026, 11, 20)):
    with sesion_de_cliente(engine, cliente) as s:
        return Repositorio(s, agente(cliente)).recibir_mensaje(mensaje, canal, dia)[0]


def planificar(engine, cliente, usuario, solicitud_id) -> None:
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, persona(cliente, usuario))
        for a in ("EN_CLASIFICACION", "PLANIFICADO"):
            repo.mover_solicitud(solicitud_id, a, "Prueba")
        repo.crear_plan(solicitud_id)


def ejecutor(engine, cliente, proveedor=None, **kw) -> Ejecutor:
    p = ProcesoSiniestro(Adaptador(proveedor or simulado_de_casos(), dormir=lambda _: None))
    return Ejecutor(engine, agente(cliente), p.pasos(), p.implementaciones, **kw)
