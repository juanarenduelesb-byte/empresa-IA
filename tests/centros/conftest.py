"""Centro inventado para las pruebas del núcleo de centros: una peluquería con tres puestos.

Lunes 11/01/2027 (día 0). Horario habitual del perfil: 09:30–14:00 y 16:00–20:00 de lunes a viernes,
sábado 09:30–14:00. Todo inventado.
"""

from datetime import date, datetime

import pytest
from centros import app, db, espera, gestion, perfiles, planes
from centros.clientes import crear_cliente

LUNES = "2027-01-11"


class _DiaFijo(date):
    @classmethod
    def today(cls):
        return cls.fromisoformat(LUNES)


class _HoraFija(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls.fromisoformat(f"{LUNES}T08:00").replace(tzinfo=tz)


@pytest.fixture
def lunes_a_las_ocho(monkeypatch):
    """Para el programa son las 8:00 del lunes 11/01/2027. Sin esto, las pruebas con citas escritas para esos días
    dejan de valer cuando esos días pasan (T1, 28/12/2026)."""
    for modulo in (app, espera, gestion, planes):
        monkeypatch.setattr(modulo, "datetime", _HoraFija)
        monkeypatch.setattr(modulo, "date", _DiaFijo)


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    perfiles.iniciar_centro(
        c,
        "peluqueria",
        "Peluquería Ficticia Ejemplo",
        [
            perfiles.PersonaAlta(nombre="Admin Prueba", rol="admin", pin="4821", tiene_agenda=False),
            perfiles.PersonaAlta(nombre="Profesional Uno", rol="profesional", pin="5937"),
            perfiles.PersonaAlta(nombre="Profesional Dos", rol="profesional", pin="7264"),
        ],
    )
    yield c
    c.close()


@pytest.fixture
def ids(conn):
    """Ids útiles: personas con agenda, salas, servicios por nombre y dos clientes inventados."""
    personas = [f["id"] for f in conn.execute("SELECT id FROM persona WHERE tiene_agenda = 1 ORDER BY id")]
    admin = conn.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()["id"]
    salas = [f["id"] for f in conn.execute("SELECT id FROM sala ORDER BY id")]
    servicios = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM servicio")}
    productos = {f["nombre"]: f["id"] for f in conn.execute("SELECT id, nombre FROM producto")}
    clientes = [crear_cliente(conn, "Cliente A", "Inventado"), crear_cliente(conn, "Cliente B", "Inventado")]
    return {"p": personas, "admin": admin, "s": salas, "serv": servicios, "prod": productos, "c": clientes}


@pytest.fixture
def con_gestion(monkeypatch, tmp_path):
    """El perfil `gestion` (GT1, D-062 en propuesta), preparado y sin activar: se prueba en una carpeta aparte."""
    import shutil
    from pathlib import Path

    preparado = Path(__file__).resolve().parents[2] / "servicios" / "empresas-y-autonomos" / "gestion" / "perfil.json"
    aparte = tmp_path / "perfiles"
    shutil.copytree(perfiles.CARPETA_PERFILES, aparte)
    shutil.copy(preparado, aparte / "gestion.json")
    monkeypatch.setattr(perfiles, "CARPETA_PERFILES", aparte)
    return aparte


@pytest.fixture
def con_concesionario(monkeypatch, tmp_path):
    """El perfil `concesionario`, preparado y sin activar (docs/21, «Pendiente de tu aprobación», 22/12): se prueba en
    una carpeta de perfiles aparte, con los de siempre y el suyo. No lo activa en el programa."""
    import shutil
    from pathlib import Path

    preparado = Path(__file__).resolve().parents[2] / "servicios" / "oficios" / "concesionario" / "perfil.json"
    aparte = tmp_path / "perfiles"
    shutil.copytree(perfiles.CARPETA_PERFILES, aparte)
    if preparado.exists():
        shutil.copy(preparado, aparte / "concesionario.json")
    monkeypatch.setattr(perfiles, "CARPETA_PERFILES", aparte)
    return aparte


@pytest.fixture
def con_hosteleria(monkeypatch, tmp_path):
    """El perfil `hosteleria` (D-054), preparado y sin activar: se prueba en una carpeta aparte."""
    import shutil
    from pathlib import Path

    aparte = tmp_path / "perfiles"
    shutil.copytree(perfiles.CARPETA_PERFILES, aparte)
    shutil.copy(Path(__file__).resolve().parents[2] / "servicios" / "hosteleria" / "perfil.json",
                aparte / "hosteleria.json")
    monkeypatch.setattr(perfiles, "CARPETA_PERFILES", aparte)
    return aparte


@pytest.fixture
def con_facturas(monkeypatch, tmp_path):
    """El perfil `facturas` (E3, D-066 en propuesta), preparado y sin activar: se prueba en una carpeta aparte."""
    import shutil
    from pathlib import Path

    aparte = tmp_path / "perfiles"
    shutil.copytree(perfiles.CARPETA_PERFILES, aparte)
    shutil.copy(Path(__file__).resolve().parents[2] / "servicios" / "empresas-y-autonomos" / "facturas" / "perfil.json",
                aparte / "facturas.json")
    monkeypatch.setattr(perfiles, "CARPETA_PERFILES", aparte)
    return aparte
