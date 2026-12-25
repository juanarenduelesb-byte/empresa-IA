"""Rutas del recepcionista por escrito (C1). Las monta `app.crear_app`. Todas piden sesión: no hay ninguna abierta.

- **Dirección y recepción**: conversaciones, recados y el simulador. Son quienes llevan las citas y ven a los clientes.
- **Dirección**: los ajustes (qué servicios da solo, con cuánto tiempo, cuánto se guarda).
- Quien solo atiende no entra: las conversaciones llevan datos de clientes que no son suyos.
"""

# Sin `from __future__ import annotations`: FastAPI necesita las anotaciones de verdad (`Ses` y `Conn` son locales).
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from . import recepcionista


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Empieza(_Entrada):
    telefono: str | None = Field(default=None, max_length=20)


class Mensaje(_Entrada):
    texto: str = Field(max_length=2000)


class Atendido(_Entrada):
    nota: str | None = Field(default=None, max_length=300)


class Ajustes(_Entrada):
    horas_antes: int | None = None
    dias_max: int | None = None
    horas_cambio: int | None = None
    dias_guardar: int | None = None
    sin_servicio: list[int] | None = Field(default=None, max_length=500)


def registrar(app: FastAPI, *, Ses: Any, Conn: Any, modulo, gestion, direccion, momento) -> None:  # noqa: N803
    def entra(s) -> list[str]:
        perfil = modulo("recepcionista")
        gestion(s)
        return perfil.modulos

    @app.get("/api/recepcionista")
    def resumen(s: Ses, conn: Conn):
        entra(s)
        return recepcionista.resumen(conn, momento())

    @app.post("/api/recepcionista/conversaciones", status_code=201)
    def empieza(datos: Empieza, s: Ses, conn: Conn):
        modulos = entra(s)
        return recepcionista.ver(conn, recepcionista.empieza(conn, modulos, datos.telefono, momento()))

    @app.get("/api/recepcionista/conversaciones/{conversacion_id}")
    def ver(conversacion_id: int, s: Ses, conn: Conn):
        entra(s)
        return recepcionista.ver(conn, conversacion_id)

    @app.post("/api/recepcionista/conversaciones/{conversacion_id}/mensajes", status_code=201)
    def mensaje(conversacion_id: int, datos: Mensaje, s: Ses, conn: Conn):
        return recepcionista.recibe(conn, conversacion_id, datos.texto, entra(s), momento())

    @app.post("/api/recepcionista/recados/{recado_id}/atender")
    def atender(recado_id: int, datos: Atendido, s: Ses, conn: Conn):
        entra(s)
        recepcionista.atender(conn, recado_id, s.persona_id, datos.nota, momento())
        return {"ok": True}

    @app.get("/api/recepcionista/ajustes")
    def ver_ajustes(s: Ses, conn: Conn):
        entra(s)
        direccion(s)
        return recepcionista.ajustes(conn)

    @app.put("/api/recepcionista/ajustes")
    def cambia_ajustes(datos: Ajustes, s: Ses, conn: Conn):
        entra(s)
        direccion(s)
        cambios = datos.model_dump(exclude_none=True)
        recepcionista.cambiar_ajustes(conn, {k: v for k, v in cambios.items() if k != "sin_servicio"},
                                      cambios.get("sin_servicio"))
        return recepcionista.ajustes(conn)
