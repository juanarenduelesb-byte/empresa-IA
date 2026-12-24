"""Repaso del 24/12/2026: lo que no se puede borrar tampoco se puede sustituir.

En SQLite, `INSERT OR REPLACE` borra la fila vieja **sin** pasar por los avisos de `BEFORE DELETE`, salvo que la
conexión lleve `recursive_triggers`. Antes de este arreglo se podía cambiar así una factura, un ticket o un
consentimiento firmado: la prueba lo intenta con cada tabla protegida que tenga datos en la demo de cada perfil. Todo
inventado.
"""

import sqlite3

import pytest
from centros import db, demo, perfiles


@pytest.mark.parametrize("sector", [*perfiles.sectores(), "autonomo"])
def test_lo_que_no_se_borra_tampoco_se_sustituye(sector, tmp_path):
    c = db.abrir(tmp_path / "centro.db")
    demo.crear_demo_completa(c, sector, carpeta_archivos=tmp_path / "archivos")
    tablas = {f["tbl_name"] for f in c.execute("SELECT tbl_name FROM sqlite_master WHERE type = 'trigger'"
                                               " AND sql LIKE '%BEFORE DELETE%'")}
    con_datos = [t for t in sorted(tablas) if c.execute(f"SELECT 1 FROM {t}").fetchone()]  # noqa: S608
    assert len(con_datos) >= 3
    for t in con_datos:
        c.execute("SAVEPOINT prueba")
        with pytest.raises(sqlite3.IntegrityError):
            c.execute(f"INSERT OR REPLACE INTO {t} SELECT * FROM {t} LIMIT 1")  # noqa: S608
        c.execute("ROLLBACK TO prueba")
    c.close()
