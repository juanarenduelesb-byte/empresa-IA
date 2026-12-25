"""Hojas legibles de «Exportar todo» para lo que no es un centro de citas: Hostelería, Gestión y Facturas.

Hasta el repaso del 25/12/2026, a un bar le salían seis hojas vacías (clientes, bonos, citas…) y lo suyo, solo en tablas
con códigos y céntimos. Aquí no hay cuentas nuevas: cada hoja sale de la misma función que su pantalla.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from .exportar import _csv, _euros, _fecha

SIEMPRE = ("0001-01-01", "9999-12-31")


def _cantidad(decimas: int | None) -> str:
    """12345 décimas → «1234,5». En la unidad del ingrediente (g, ml o ud)."""
    if decimas is None:
        return ""
    signo, n = "-" if decimas < 0 else "", abs(decimas)
    return f"{signo}{n // 10}" + (f",{n % 10}" if n % 10 else "")


def _si(v) -> str:
    return "sí" if v else "no"


def _alergenos(lista: list[dict]) -> str:
    return ", ".join(a["nombre"] + (f" ({', '.join(a['cuales'])})" if a.get("cuales") else "") for a in lista)


def _carta(conn: sqlite3.Connection) -> dict[str, tuple[bytes, str]]:
    from . import carta

    ings, platos = carta.ingredientes(conn), carta.platos(conn)
    recetas = []
    for p in platos:
        for ln in carta.ver_plato(conn, p["id"])["lineas"]:
            recetas.append([p["nombre"], ln["nombre"], _si(ln["elaboracion_id"]), _cantidad(ln["cantidad_d"]),
                            ln["unidad"], _euros(ln["merma_bp"]),
                            "" if ln["sin_precio"] else _euros(ln["coste_cent"])])
    return {
        "ingredientes.csv": (_csv(
            ["Ingrediente", "Unidad", "Lleva", "Puede llevar", "Alérgenos revisados", "Quién los revisó", "Proveedor",
             "Formato", "Cantidad del formato", "Precio del formato", "Fecha del precio", "En uso"],
            ([i["nombre"], i["unidad"], _alergenos([a for a in i["alergenos"] if a["tipo"] != "puede"]),
              _alergenos([a for a in i["alergenos"] if a["tipo"] == "puede"]),
              _fecha(i["revisado_en"]) or "SIN REVISAR", i["revisado_por"]]
             + ([i["precio"]["proveedor"], i["precio"]["formato"], _cantidad(i["precio"]["cantidad_d"]),
                 _euros(i["precio"]["precio_cent"]), _fecha(i["precio"]["fecha"])] if i["precio"] else [""] * 5)
             + [_si(i["activo"])] for i in ings)),
            "Ingredientes con sus alérgenos y su último precio."),
        "platos.csv": (_csv(
            ["Plato", "Apartado", "Descripción", "Es una elaboración", "Precio de venta", "Coste",
             "Coste por kilo, litro o unidad", "Lleva", "Puede llevar", "Falta por revisar", "En la carta", "En uso"],
            ([p["nombre"], p["categoria"], p["descripcion"], _si(p["tipo"] != "plato"), _euros(p["precio_cent"]),
              # Un coste a medias no es un coste: si falta un precio o la receta, la casilla va vacía.
              *(["", ""] if p["cuentas"]["sin_precio"] or p["alergenos"]["vacio"]
                else [_euros(p["cuentas"]["coste_cent"]), _euros(p["cuentas"]["coste_kilo_cent"])]),
              _alergenos(p["alergenos"]["lleva"]), _alergenos(p["alergenos"]["puede"]),
              ", ".join(p["alergenos"]["sin_revisar"]) or ("La receta está vacía" if p["alergenos"]["vacio"] else ""),
              _si(p["en_carta"]), _si(p["activo"])] for p in platos)),
            "Platos y elaboraciones con su precio, su coste y sus alérgenos."),
        "recetas.csv": (_csv(["Plato", "Lleva", "Es una elaboración", "Cantidad", "Unidad", "Merma (%)", "Coste"],
                             recetas), "Las recetas, línea a línea."),
    }


def _sala(conn: sqlite3.Connection) -> dict[str, tuple[bytes, str]]:
    from .carta import ALERGENOS
    from .sala import NOMBRE_PASO

    alergias: dict[int, list[str]] = {}
    for a in conn.execute("SELECT reserva_id, codigo FROM sala_reserva_alergia ORDER BY codigo"):
        alergias.setdefault(a["reserva_id"], []).append(ALERGENOS[a["codigo"]]["nombre"])
    return {"reservas.csv": (_csv(
        ["Día", "Hora", "Personas", "Nombre", "Teléfono", "Alergias", "Nota", "Estado", "Señal", "Señal cobrada",
         "Datos borrados"],
        ([_fecha(r["fecha"]), r["hora"], r["personas"], r["nombre"], r["telefono"],
          ", ".join(alergias.get(r["id"], [])), r["nota"], NOMBRE_PASO.get(r["estado"], r["estado"]),
          _euros(r["senal_cent"]), _fecha(r["senal_en"]), _fecha(r["borrada_en"])]
         for r in conn.execute("SELECT * FROM sala_reserva ORDER BY fecha, hora, id"))),
        "Reservas de mesa. De las antiguas ya no está el nombre, el teléfono ni las alergias.")}


def _turnos(conn: sqlite3.Connection, ahora: datetime) -> dict[str, tuple[bytes, str]]:
    from . import turnos

    primero, ultimo = conn.execute("SELECT MIN(momento), MAX(momento) FROM fichaje").fetchone()
    if not primero:
        return {}
    todos = [p["id"] for p in turnos.equipo(conn, todos=True)]  # también quien ya no está
    # Una hoja por año, que es lo más que admite el registro.
    return {f"registro-de-jornada-{a}.csv": (
        turnos.registro_csv(conn, todos, f"{a}-01-01", f"{a}-12-31", ahora.isoformat(timespec="seconds")),
        f"Entradas, salidas, pausas y correcciones de {a}.") for a in range(int(primero[:4]), int(ultimo[:4]) + 1)}


def _cuentas(conn: sqlite3.Connection, con_facturas: bool) -> dict[str, tuple[bytes, str]]:
    from . import gestion_cuentas

    def con_bom(texto: str) -> bytes:
        return ("\ufeff" + texto).encode("utf-8")

    hojas = {}
    if con_facturas:
        hojas["facturas.csv"] = (con_bom(gestion_cuentas.libro_ingresos(conn, *SIEMPRE)),
                                 "Facturas emitidas, una fila por tipo de IVA.")
    hojas["gastos.csv"] = (con_bom(gestion_cuentas.libro_gastos(conn, *SIEMPRE)),
                           "Facturas de proveedores apuntadas, una fila por tipo de IVA.")
    hojas["proveedores.csv"] = (_csv(
        ["Proveedor", "NIF", "Teléfono", "Correo", "Nota", "En uso"],
        ([p["nombre"], p["nif"], p["telefono"], p["email"], p["nota"], _si(p["activo"])]
         for p in conn.execute("SELECT * FROM proveedor ORDER BY nombre COLLATE NOCASE"))), "Proveedores.")
    return hojas


def hojas(conn: sqlite3.Connection, modulos: set[str], ahora: datetime) -> dict[str, tuple[bytes, str]]:
    """{archivo: (contenido, qué es)} de los módulos que tenga puestos el negocio."""
    salida: dict[str, tuple[bytes, str]] = {}
    if "carta" in modulos:
        salida.update(_carta(conn))
    if "sala" in modulos:
        salida.update(_sala(conn))
    if "turnos" in modulos:
        salida.update(_turnos(conn, ahora))
    if "gestion" in modulos:
        salida.update(_cuentas(conn, "presupuestos" in modulos))
    return salida
