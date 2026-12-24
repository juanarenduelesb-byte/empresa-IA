"""Configuración por variables de entorno (prefijo VARIOS_) o archivo .env. Nunca secretos en el código."""

from __future__ import annotations

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Ajustes(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="VARIOS_", extra="ignore")

    entorno: str = "local"
    # Conexión de la aplicación: usuario sin privilegios, sujeto a RLS.
    database_url: str | None = None
    # Conexión para migraciones y cargas de conocimiento común (propietario de las tablas).
    database_url_admin: str | None = None
    # Firma de los tokens de acceso (provisional hasta el proveedor de identidad de S3, D-028). Nunca en el código.
    jwt_secreto: str | None = None
    jwt_emisor: str = "varios-local"
    jwt_audiencia: str = "varios-api"
    # S3b: proveedor de identidad simulado para entrar en la oficina en local (apagado por defecto; solo con entorno
    # local o pruebas). Usuarios «cliente/correo» de la semilla y direcciones de vuelta permitidas, separados por comas.
    idp_simulado: bool = False
    idp_simulado_usuarios: str = ""
    idp_simulado_redirecciones: str = "http://localhost:8000/oficina/"
    # N3c: una aprobación sin decidir caduca a las 72 h (plazo propuesto en N4; lo fijan los socios) y un encargo se
    # puede posponer como mucho 7 días (propuesta: que nada quede apartado sin que nadie lo vuelva a ver).
    aprobacion_caduca_h: int = 72
    posponer_max_dias: int = 7
    # Q10: con cuánta antelación se avisa de que un siniestro sigue sin anotar en el libro y se acaba el plazo de tres
    # meses (RD 287/2021, art. 14.2 c). Propuesta: 30 días; lo fijan los socios. El plazo no se configura.
    aviso_libro_dias: int = 30
    # Q7: deja que la oficina haga avanzar los siniestros con el modelo SIMULADO (devuelve lo anotado en los 20 casos).
    # Apagado por defecto; solo con entorno local o pruebas. Con un modelo de verdad se decidirá quién lo lanza.
    siniestros_simulados: bool = False
    # S4a: clave de la API de Claude. Se lee de la variable de entorno o de .env, como el resto (repaso del 29/11: antes
    # el adaptador solo miraba la variable de entorno y una clave puesta en .env no se veía). SecretStr: no sale al
    # imprimir los ajustes.
    anthropic_api_key: SecretStr | None = None


@lru_cache
def ajustes() -> Ajustes:
    return Ajustes()
