"""L3 (22/12/2026): quién puede usar cada ruta del programa de centros, en los once perfiles.

`permisos_rutas.csv` dice de cada ruta su módulo y quién la usa. Las pruebas recorren las rutas que de verdad tiene la
aplicación: si alguien añade una sin apuntarla ahí, fallan; y si una deja pasar a quien no debe (o cierra a quien sí),
también. No comprueban que la petición salga bien, solo la puerta. Aparte, buscan en todo lo que pueden leer el
mecánico, el jefe de obra y Limpieza los nombres, teléfonos e importes que no son para ellos. Todo inventado.

Quién:
- `sin sesion`: la entrada y la página de los socios de Fit (que tiene su propia sesión).
- `direccion`: solo quien administra. `gestion`: también recepción. `clinicos`: quien administra y los profesionales.
- `todos`: los tres roles. `profesional`: solo quien escribe sus notas confidenciales o su enlace de videollamada.
- `mostrador`: los tres roles, menos el mecánico del taller, el jefe de obra y Limpieza (clientes, caja, espera).
- `fotos`: los tres roles, menos recepción en dental, donde son parte de la historia.
"""

import csv
import re
from pathlib import Path

import pytest
from centros import app as app_mod
from centros import perfiles
from recorrido_rutas import AHORA, ROLES, Recorrido

TODOS = set(ROLES)
QUIEN = {"direccion": {"admin"}, "gestion": {"admin", "recepcion"}, "clinicos": {"admin", "profesional"},
         "todos": TODOS, "mostrador": TODOS, "fotos": TODOS, "profesional": {"profesional"}}
OFICIOS = {"taller", "reformas", "alojamientos"}
# Alojamientos cierra estas puertas en su módulo con un 400 y el motivo (A5), no con un 403.
CIERRA_CON_400 = re.compile("^(Las limpiezas (a mano las piden|las asignan|las anulan) el dueño o recepción"
                            "|La lista de la limpieza la cambia el dueño|Las peticiones de reseña las manda el dueño)")
# Un 403 que no es por el rol: falta una firma del cliente, o la nota es de otra persona con el mismo rol.
NO_ES_POR_EL_ROL = re.compile("^(Antes de hacer fotos, el cliente tiene que firmar|Esta nota confidencial es de otro)")


CADA_SECTOR = pytest.mark.parametrize("centro", perfiles.sectores(), indirect=True)


def tabla() -> dict[str, tuple[str, str]]:
    with (Path(__file__).parent / "permisos_rutas.csv").open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f, delimiter=";"))
    assert len({f["ruta"] for f in filas}) == len(filas), "hay rutas repetidas en permisos_rutas.csv"
    return {f["ruta"]: (f["modulo"], f["quien"]) for f in filas}


def pueden(sector: str, quien: str) -> set[str]:
    if quien == "mostrador" and sector in OFICIOS:
        return TODOS - {"profesional"}
    if quien == "fotos" and sector == "dental":
        return TODOS - {"recepcion"}
    return QUIEN[quien]


@pytest.fixture(scope="module")
def centro(request):
    """Un centro por perfil, compartido por las pruebas de este archivo; el reloj, el de la demo."""
    with pytest.MonkeyPatch.context() as m:
        m.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="seconds"))
        r = Recorrido(request.param)
        r.sector = request.param
        yield r
        r.cierra()


@CADA_SECTOR
def test_cada_ruta_dice_quien_la_usa(centro):
    rutas, apuntadas = set(centro.rutas()), set(tabla())
    assert not rutas - apuntadas, (
        f"Rutas nuevas sin decir quién las usa. Añádelas a tests/centros/permisos_rutas.csv:"
        f" {sorted(rutas - apuntadas)}")
    assert not apuntadas - rutas, f"Rutas de permisos_rutas.csv que ya no existen: {sorted(apuntadas - rutas)}"


@CADA_SECTOR
def test_cada_ruta_abre_y_cierra_a_quien_dice_la_tabla(centro):
    modulos, fallos = perfiles.cargar(centro.sector).modulos, []
    permisos = tabla()
    for clave, ruta in centro.rutas().items():
        modulo, quien = permisos[clave]
        if quien == "sin sesion":
            continue
        activo = not modulo or modulo in modulos
        for rol in ROLES:
            r = centro.llama(clave, ruta, rol)
            detalle = str(r.json().get("detalle", "")) if r.status_code in (400, 403) else ""
            if r.status_code == 422 or r.status_code >= 500:  # no ha llegado a la puerta, o se ha roto
                fallos.append(f"{clave} como {rol}: {r.status_code} {r.text[:120]} (¿falta en CUERPOS?)")
            elif not activo:
                if r.status_code != 403 or f"«{modulo}»" not in detalle:
                    fallos.append(f"{clave} como {rol}: el módulo «{modulo}» no está en el sector y contesta"
                                  f" {r.status_code}")
            else:
                cerrada = (r.status_code == 403 and not NO_ES_POR_EL_ROL.match(detalle)
                           or r.status_code == 400 and bool(CIERRA_CON_400.match(detalle)))
                if cerrada == (rol in pueden(centro.sector, quien)):
                    fallos.append(f"{clave} como {rol}: {'cerrada' if cerrada else 'abierta'} ({r.status_code}"
                                  f" {detalle[:80]}) y la tabla dice «{quien}»")
    assert not fallos, "\n".join(fallos)


@pytest.mark.parametrize("centro", ["fit"], indirect=True)
def test_sin_sesion_solo_se_entra(centro):
    """Sin entrar con el PIN, todo lo demás contesta 401 (o 422 si ni siquiera llega bien). Un sector basta: la sesión
    es la misma en todos; fit, además, tiene la página de los socios."""
    for clave, ruta in centro.rutas().items():
        dependencias = {d.call.__name__ for d in ruta.dependant.dependencies}
        if tabla()[clave][1] == "sin sesion":
            assert "sesion" not in dependencias, clave
            continue
        assert "sesion" in dependencias, f"{clave} no pide sesión"
        r = centro.http.request(clave.split(" ")[0], re.sub(r"{[^}]+}", "1", ruta.path))
        assert r.status_code == 401, f"{clave} sin sesión: {r.status_code}"


@pytest.mark.parametrize("centro", ["taller"], indirect=True)
def test_la_pantalla_del_taller_solo_ensena_el_tablero(centro):
    abiertas = set()
    for clave, ruta in centro.rutas().items():
        if tabla()[clave][1] != "sin sesion" and centro.llama(clave, ruta, "admin", pantalla=True).status_code != 403:
            abiertas.add(clave)
    assert abiertas == {"GET /api/taller/pantalla"}


# --- Lo que leen el mecánico, el jefe de obra y Limpieza -------------------------------------------------------------

# Rutas que dan nombres de clientes a ese rol a propósito. En el taller, el mecánico también recibe coches (T3).
CON_NOMBRES = {
    "taller": {"/api/recepciones", "/api/ordenes/{orden_id}/recepcion",
               # Lo que firmó el cliente: cerrarlo pide cambiar pruebas de T3, T4 y T5 («Pendiente» de docs/21).
               "/api/ordenes/{orden_id}/recepcion/documento", "/api/ordenes/{orden_id}/entrega/documento",
               "/api/ordenes/{orden_id}/documentos/{tipo}"},
    # El jefe de obra ve en sus obras el cliente, el teléfono y la dirección: los necesita para ir (R1). En la agenda,
    # solo en sus visitas; las de los demás salen sin nombre ni teléfono (R11, `test_reformas_r11.py`).
    "reformas": {"/api/hoy", "/api/agenda", "/api/obras", "/api/obras/{obra_id}", "/api/obras/{obra_id}/partes",
                 "/api/partes-obra/{parte_id}"},
    "alojamientos": set(),
}
# Precios de tarifa del centro (los del cartel), no de lo que paga un cliente.
TARIFAS = {"/api/catalogo", "/api/stock", "/api/taller/ajustes"}


def _importes(dato, ruta=""):
    if isinstance(dato, dict):
        for k, v in dato.items():
            if k.endswith("_cent") and v is not None:
                yield f"{ruta}.{k}"
            yield from _importes(v, f"{ruta}.{k}")
    elif isinstance(dato, list):
        for v in dato:
            yield from _importes(v, f"{ruta}[]")


@pytest.mark.parametrize("centro", sorted(OFICIOS), indirect=True)
def test_mecanico_jefe_de_obra_y_limpieza_sin_clientes_ni_importes(centro):
    """Recorre lo que pueden leer con los 30 primeros números de cada cosa, y lo que contestan los cambios que hacen.
    Antes de L3 el mecánico veía el teléfono del dueño en la ficha del coche, el presupuesto con sus precios, la factura
    con sus cobros y la lista de espera."""
    clientes = centro.conn.execute(
        "SELECT nombre || ' ' || COALESCE(apellidos, '') AS n, telefono FROM cliente").fetchall()
    datos = {c["n"].strip() for c in clientes} | {c["telefono"] for c in clientes if c["telefono"]}
    assert len(datos) > 40, "sin clientes en la demo esta prueba no probaría nada"
    permisos, leidas, fallos = tabla(), 0, set()
    for clave, ruta in centro.rutas().items():
        if permisos[clave][1] in ("sin sesion", "direccion", "gestion"):
            continue
        for numero in range(1, 31 if clave.startswith("GET ") else 6) if "{" in ruta.path else (1,):
            r = centro.llama(clave, ruta, "profesional", numero)
            if r.status_code not in (200, 201):
                continue
            leidas += 1
            if ruta.path not in CON_NOMBRES[centro.sector] and any(d in r.text for d in datos):
                fallos.add(f"{ruta.path}: nombre o teléfono de un cliente")
            if ruta.path not in TARIFAS and "json" in r.headers.get("content-type", ""):
                fallos |= {f"{ruta.path}: importe en {x}" for x in _importes(r.json())}
    assert leidas > 30
    assert not fallos, "\n".join(sorted(fallos))
