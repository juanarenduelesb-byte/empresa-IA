"""Gestión para autónomos: facturar un presupuesto por partes (E1; GE11 de
`servicios/empresas-y-autonomos/TERMINADO.md`; D-062, propuesta). Aquí, las cuentas y el texto; numerar y guardar, en
`gestion_factura.py`.

- **Señal:** dinero que el cliente ya ha pagado antes de hacer el trabajo. El IVA se devenga al cobrarlo y «por los
  importes efectivamente percibidos» (Ley 37/1992, art. 75.Dos), y pide su factura (RD 1619/2012, art. 2.1) con el día
  en que se recibió (art. 6.1.i). Por eso no se hace sin decir qué día llegó, y su cobro queda apuntado con ella.
- **Parte:** una parte del trabajo ya hecha. Dice cuál es (art. 6.1.f).
- **Final:** el trabajo entero, con sus líneas, menos lo ya facturado, factura por factura. Nunca se calcula aparte: es
  lo aceptado menos lo anterior, así que entre todas suman lo aceptado, al céntimo y por cada tipo de IVA.
- Un importe se reparte entre los tipos de IVA en proporción a lo que queda de cada uno. **Que sea esa la forma de
  repartir una señal de un trabajo con varios tipos es una hipótesis: lo dice el asesor fiscal.**
Copia literal de la norma: `servicios/empresas-y-autonomos/gestion/normativa.md`. Borrador sin asesor fiscal.
"""

from __future__ import annotations

from . import presupuestos as pr
from .errores import DatoNoValido
from .facturacion import base_y_cuota
from .presupuesto_obra import _dia, _eur, num

CLASES = {"senal": "Señal", "parte": "Parte del trabajo", "final": "Factura final"}
PLANTILLA = 2  # redacción de `componer`: si cambia, sube y conserva esta (lo guardado se recompone con la suya)
MINIMO = 100  # céntimos: menos de un euro no es una señal, es un error al teclear


def cuentas(por_tipo: list[dict], retencion_bp: int) -> dict:
    """Los totales de unas bases y cuotas ya hechas, con la misma forma que `presupuestos.totales`."""
    base, cuota = (sum(x[k] for x in por_tipo) for k in ("base_cent", "cuota_cent"))
    retencion = pr._redondea(base * retencion_bp, 10000)
    return {"por_tipo": por_tipo, "suma_cent": base, "descuento_cent": 0, "base_cent": base, "cuota_cent": cuota,
            "total_cent": base + cuota, "retencion_cent": retencion, "a_cobrar_cent": base + cuota - retencion}


def _tipo(bp: int, base: int, cuota: int) -> dict:
    return {"iva_bp": bp, "bruta_cent": base, "base_cent": base, "cuota_cent": cuota}


def resto(completo: dict, anteriores: list[dict]) -> list[dict]:
    """Lo que queda de cada tipo de IVA: lo aceptado menos lo ya facturado."""
    queda = {x["iva_bp"]: [x["base_cent"], x["cuota_cent"]] for x in completo["por_tipo"]}
    for a in anteriores:
        for x in a["por_tipo"]:
            queda[x["iva_bp"]][0] -= x["base_cent"]
            queda[x["iva_bp"]][1] -= x["cuota_cent"]
    return [_tipo(bp, base, cuota) for bp, (base, cuota) in queda.items() if base or cuota]


def repartir(queda: list[dict], importe_cent: int) -> list[dict]:
    """Un importe con IVA, entre los tipos y en proporción a lo que queda de cada uno. Suma el importe exacto y deja
    siempre algo que cuadre para la final."""
    totales = [x["base_cent"] + x["cuota_cent"] for x in queda]
    suma = sum(totales)
    if importe_cent == suma:
        return queda
    trozos = [importe_cent * t // suma for t in totales]
    # Los céntimos que faltan, al que más resto deja (y nunca más de lo que le queda).
    for i in sorted(range(len(queda)), key=lambda i: -(importe_cent * totales[i] % suma)):
        if sum(trozos) < importe_cent and trozos[i] < totales[i]:
            trozos[i] += 1
    salida = []
    for x, total, trozo in zip(queda, totales, trozos, strict=True):
        if not trozo:
            continue
        base = base_y_cuota(trozo, x["iva_bp"])[0] if x["iva_bp"] else trozo
        # Ni más base ni más cuota de la que queda; y si queda algo de ese tipo, que le quede base.
        base = min(max(base, trozo - x["cuota_cent"], 1), x["base_cent"] - (trozo < total))
        if base <= 0 or not 0 <= trozo - base <= x["cuota_cent"]:
            raise DatoNoValido("Con ese importe no salen las cuentas al céntimo: prueba con otro parecido.")
        salida.append(_tipo(x["iva_bp"], base, trozo - base))
    return salida


def lineas(concepto: str, por_tipo: list[dict]) -> list[dict]:
    """Una señal o una parte lleva una línea por tipo de IVA: el concepto y su importe sin IVA."""
    return [{"descripcion": concepto, "cantidad_mil": 1000, "unidad": "ud", "precio_cent": x["base_cent"],
             "descuento_bp": 0, "importe_cent": x["base_cent"], "iva_bp": x["iva_bp"], "opcional": False}
            for x in por_tipo]


def linea_texto(n: int, ln: dict) -> str:
    dto = f" − {pr._pct(ln['descuento_bp'])}" if ln["descuento_bp"] else ""
    return (f"{n}. {ln['descripcion']}: {num(ln['cantidad_mil'])} {ln['unidad']} × {_eur(ln['precio_cent'])}{dto}"
            f" = {_eur(ln['importe_cent'])} ({pr.TIPOS_IVA[ln['iva_bp']]}"
            + (" de IVA)" if ln["iva_bp"] else ", exento)"))


def cuando(d: dict) -> str:
    que = {"senal": "Pago recibido el", "parte": "Esta parte, terminada el", "final": "Trabajo terminado el"}
    return f"{que[d['clase']]} {_dia(d['fecha_operacion'])}"


def _tipo_texto(x: dict, signo: int) -> str:
    return (f"Base al {pr.TIPOS_IVA[x['iva_bp']]}, {_eur(signo * x['base_cent'])}; IVA, {_eur(signo * x['cuota_cent'])}"
            if x["iva_bp"] else f"Exento de IVA, {_eur(signo * x['base_cent'])}")


def como_va(d: dict) -> str:
    """Al pie de una señal o de una parte: cuánto del presupuesto va facturado con ella."""
    ya = d["facturado_antes_cent"] + d["totales"]["total_cent"]
    return (f"Presupuesto aceptado: {_eur(d['aceptado_cent'])} con impuestos. Facturado hasta aquí, con esta:"
            f" {_eur(ya)}. Queda por facturar: {_eur(d['aceptado_cent'] - ya)}.")


def filas_final(d: dict, signo: int) -> list[tuple[str, str]]:
    """Del trabajo entero a lo que se factura ahora: lo comparten el texto y el PDF."""
    c, filas = d["completo"], []
    if c["descuento_cent"]:
        filas += [("Suma", _eur(signo * c["suma_cent"])),
                  (f"Descuento del {pr._pct(d['descuento_bp'])}", _eur(-signo * c["descuento_cent"]))]
    filas += [("Trabajo entero, sin impuestos", _eur(signo * c["base_cent"])),
              ("Trabajo entero, con impuestos", _eur(signo * c["total_cent"]))]
    for a in d["deducido"]:
        filas.append((f"Ya facturado en {a['codigo']} del {_dia(a['fecha'])} ({CLASES[a['clase']].lower()}), con"
                      " impuestos", _eur(-signo * sum(x["base_cent"] + x["cuota_cent"] for x in a["por_tipo"]))))
    return filas


def componer(d: dict, lineas_doc: list[dict]) -> str:
    """El texto exacto de una señal, una parte, una final o sus rectificativas. Cambiar una coma cambia la huella."""
    e, c, t, signo = d["emisor"], d["cliente"], d["totales"], -1 if d["rectifica"] else 1
    texto = [f"{e['nombre']} · NIF {e['nif']} · {e['direccion']} · {e['telefono']}"
             + (f" · {e['correo']}" if e["correo"] else ""),
             f"{'FACTURA RECTIFICATIVA' if d['rectifica'] else 'FACTURA'} {d['codigo']}",
             f"Fecha: {_dia(d['fecha'])} · {cuando(d)}"]
    if d["rectifica"]:
        texto.append(f"Rectifica la factura {d['rectifica']['codigo']} del {_dia(d['rectifica']['fecha'])}:"
                     f" {d['rectifica']['motivo']}")
    texto += ["", f"Cliente: {c['nombre']} · NIF {c['nif']} · {c['direccion']}",
              f"Trabajo: {d['titulo']}" + (f" · {d['lugar']}" if d["lugar"] else "") + f" (presupuesto"
              f" {d['presupuesto']})", f"Es: {CLASES[d['clase']].lower()}", "", "Precios por unidad sin IVA:"]
    texto += [linea_texto(n, ln) for n, ln in enumerate(lineas_doc, 1)]
    if d["rectifica"]:
        texto.append("Todo lo anterior se descuenta: los importes que siguen van al revés.")
    texto.append("")
    if d["clase"] == "final":
        texto += [f"{nombre}: {cifra}" for nombre, cifra in filas_final(d, signo)]
        texto += [f"De {a['codigo']} se descuenta: {_tipo_texto(x, -signo)}" for a in d["deducido"]
                  for x in a["por_tipo"]]
        texto.append("Lo que se factura ahora:")
    texto += [_tipo_texto(x, signo) for x in t["por_tipo"]]
    texto.append(f"TOTAL: {_eur(signo * t['total_cent'])}")
    if d["exencion"]:
        texto.append(f"Exento de IVA: {d['exencion']}")
    if d["retencion_bp"]:
        texto.append(f"Retención de IRPF del {pr._pct(d['retencion_bp'])}: {_eur(-signo * t['retencion_cent'])}. A"
                     f" pagar: {_eur(signo * t['a_cobrar_cent'])}")
    if d["clase"] != "final" and not d["rectifica"]:
        texto.append(como_va(d))
    if d["vencimiento"] and d["clase"] != "senal":
        texto.append(f"Vence el {_dia(d['vencimiento'])}.")
    return "\n".join(texto)
