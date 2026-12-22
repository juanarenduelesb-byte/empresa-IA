"""Demostración del proceso de referencia en la oficina (Q7). TODO INVENTADO: los 20 siniestros de los casos.

Uso, después de la semilla (`python -m varios.db.semilla`):
    python -m varios.seguros.demo

Con la conexión de administrador da a Atalaya y al señuelo un agente y sus capacidades; con la de la aplicación recibe
los mensajes, repartidos como en la semilla, y da la primera vuelta con el modelo SIMULADO. Repetirlo no duplica.
"""

from __future__ import annotations

import json
import uuid

from sqlalchemy import Engine, create_engine, text

from varios.config import ajustes
from varios.db.repositorio import Repositorio
from varios.db.semilla import _id, ejemplos
from varios.db.sesion import motor, sesion_de_cliente
from varios.modelos.adaptador import Adaptador
from varios.procesos.capacidades import catalogo
from varios.procesos.reglas import Identidad

from .apertura import Caso
from .extraccion import CASOS, simulado_de_casos
from .proceso import CeoSinSenales, ProcesoSiniestro, vuelta

SLUGS = ("atalaya", "senuelo")


def agente(slug: str) -> uuid.UUID:
    return _id("usuario", slug, "agente")


def preparar(url_admin: str) -> None:
    e = create_engine(url_admin)
    with e.begin() as c:
        for slug in SLUGS:
            cid = _id("cliente", slug)
            c.execute(text("SELECT set_config('varios.cliente_id', :c, true)"), {"c": str(cid)})
            c.execute(text("INSERT INTO usuario (id, cliente_id, email, nombre, roles, es_persona) VALUES (:u, :c, :e, "
                           "'Agente de siniestros (inventado)', '[]', false) ON CONFLICT DO NOTHING"),
                      {"u": agente(slug), "c": cid, "e": f"agente@{slug}.invalid"})
            for cap in catalogo():
                c.execute(text("INSERT INTO permiso_capacidad (id, cliente_id, capacidad) VALUES (:i, :c, :p) "
                               "ON CONFLICT DO NOTHING"), {"i": _id("permiso", slug, cap), "c": cid, "p": cap})
    e.dispose()


def recibir(engine: Engine) -> dict[str, int]:
    casos = {c["id"]: Caso(**c) for c in json.loads(CASOS.read_text(encoding="utf-8"))["casos"]}
    cuenta = {}
    for slug in SLUGS:
        quien = Identidad(str(agente(slug)), str(_id("cliente", slug)), persona=False)
        nuevos = 0
        for x in (y for y in ejemplos()["siniestros"] if y["cliente"] == slug):
            caso = casos[x["id"]]
            with sesion_de_cliente(engine, quien.tenant) as s:
                nuevos += Repositorio(s, quien).recibir_mensaje(caso.mensaje, caso.canal, caso.fecha_recepcion)[1]
        vuelta(engine, quien, ProcesoSiniestro(Adaptador(simulado_de_casos())), CeoSinSenales())
        cuenta[slug] = nuevos
    return cuenta


if __name__ == "__main__":
    a = ajustes()
    if not a.database_url_admin or not a.database_url:
        raise SystemExit("Faltan VARIOS_DATABASE_URL_ADMIN y VARIOS_DATABASE_URL")
    preparar(a.database_url_admin)
    print("Mensajes nuevos por cliente (inventados, modelo SIMULADO):", recibir(motor()))
