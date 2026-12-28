"""La guía dentro del programa (N4, 27/12/2026): lo que nombra tiene que existir en la pantalla con ese nombre."""

import re
from pathlib import Path

import pytest
from centros import db

PROGRAMA = Path(db.__file__).parent
WEB = PROGRAMA / "web"
GUIA = (WEB / "guia.js").read_text(encoding="utf-8")
CODIGO = "\n".join(x for x in GUIA.splitlines() if not x.strip().startswith("//"))
PANTALLAS = "\n".join(p.read_text(encoding="utf-8") for p in [
    *(p for p in sorted(WEB.glob("*.js")) if p.name != "guia.js"), WEB / "index.html",
    PROGRAMA / "perfiles" / "taller.json", PROGRAMA.parents[2] / "hosteleria" / "perfil.json"])
FILAS = re.findall(r'\["([^"]+)", (?:"([^"]+)"|`([^`]+)`), (null|"[a-z/-]+")(?:, "([dre]+)")?(?:, "caja")?\]', CODIGO)
SUBVISTAS = dict(re.findall(r'(\w+): "((?:sub|pestana)\w+)"', CODIGO))


def test_se_carga_y_se_leen_todas_las_filas():
    assert '<script src="/web/guia.js" defer></script>' in (WEB / "index.html").read_text(encoding="utf-8")
    assert len(FILAS) == len(re.findall(r'^\s+\["', CODIGO, re.M)) + 2, "hay una fila que esta prueba no sabe leer"


@pytest.mark.parametrize("nombre", sorted(set(re.findall("«([^»$]+)»", CODIGO))))
def test_lo_que_va_entre_comillas_sale_en_alguna_pantalla(nombre):
    assert nombre in PANTALLAS, f"la guía dice «{nombre}» y ninguna pantalla lo pone así"


@pytest.mark.parametrize("destino", sorted({f[3].strip('"') for f in FILAS} - {"null"}))
def test_abrir_lleva_a_una_pantalla_que_existe(destino):
    vista, _, sub = destino.partition("/")
    assert f'data-vista="{vista}"' in PANTALLAS
    if sub:
        assert vista in SUBVISTAS, f"falta decir cómo se elige la pestaña de «{vista}»"
        assert f'"{sub}"' in PANTALLAS


def test_a_nadie_se_le_manda_a_una_pantalla_que_no_ve():
    solo_direccion = {"gestion/equipo", "gestion/importar", "gestion/copias", "gestion/servicios", "gestion/horario",
                      "gestion/inspeccion", "gestion/ajustes-taller", "taller/horas"}
    sin_equipo = solo_direccion | {"gestion/tablets", "gestion/avisos", "gestion/productos", "caja/tickets",
                                   "almacen/pedidos", "almacen/ventas", "sala/local", "carta/platos",
                                   "carta/ingredientes", "turnos/ajustes", "turnos/horas", "taller/recambios"}
    for titulo, _, _, destino, quien in FILAS:
        d, quien = destino.strip('"'), quien or "d"  # sin decirlo, solo dirección
        assert not (set("re") & set(quien) and d in solo_direccion), titulo
        assert not ("e" in quien and d in sin_equipo), titulo
