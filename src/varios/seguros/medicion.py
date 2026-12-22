"""Cuánto se parecen los hechos que saca un modelo a los anotados en los 20 casos, campo por campo (Q3).

Uso: python -m varios.seguros.medicion                 modelo SIMULADO (devuelve lo anotado: no mide nada)
     python -m varios.seguros.medicion --claude MODELO  Claude, con VARIOS_ANTHROPIC_API_KEY (gasta; lo lanza un socio)

Para cada campo se distingue el error que más importa: **inventado** (el mensaje no lo dice y el modelo da un valor).
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field

from varios.modelos.adaptador import Adaptador, ProveedorClaude

from .apertura import Caso
from .extraccion import CAMPOS, CASOS, VERSION, RespuestaNoValida, peticion, simulado_de_casos, validar


@dataclass
class Campo:
    aciertos: int = 0
    distintos: int = 0  # dio otro valor
    perdidos: int = 0  # constaba y dijo que no
    inventados: int = 0  # no constaba y dio uno
    casos_mal: list[str] = field(default_factory=list)


@dataclass
class Medicion:
    modelo: str
    simulado: bool
    casos: int
    campos: dict[str, Campo]
    sin_respuesta: list[str]  # casos en los que no devolvió lo pedido: no cuentan en los campos
    casos_perfectos: int


def _igual(campo: str, dado: object, esperado: object) -> bool:
    if campo == "incoherencias":  # el texto es libre: se compara si las vio
        return bool(dado) == bool(esperado)
    return dado == esperado


def medir(adaptador: Adaptador, casos: list[Caso] | None = None) -> Medicion:
    casos = casos or [Caso(**c) for c in json.loads(CASOS.read_text(encoding="utf-8"))["casos"]]
    m = Medicion(f"{adaptador.proveedor.nombre}/{adaptador.proveedor.modelo}",
                 adaptador.proveedor.nombre == "simulado", len(casos), {c: Campo() for c in CAMPOS}, [], 0)
    for caso in casos:
        r = adaptador.completar(peticion(caso.mensaje, caso.fecha_recepcion, caso.canal, f"medir:{caso.id}"))
        try:
            dado = validar(r.texto, caso.mensaje).valores
        except RespuestaNoValida:
            m.sin_respuesta.append(caso.id)
            continue
        esperado, bien = caso.hechos.model_dump(mode="json"), True
        for nombre, c in m.campos.items():
            d, e = dado[nombre], esperado[nombre]
            if _igual(nombre, d, e):
                c.aciertos += 1
                continue
            bien = False
            c.casos_mal.append(caso.id)
            if e is None:
                c.inventados += 1
            elif d is None:
                c.perdidos += 1
            else:
                c.distintos += 1
        m.casos_perfectos += bien
    return m


def informe(m: Medicion) -> str:
    lineas = [f"Modelo: {m.modelo} · instrucciones {VERSION} · {m.casos} casos inventados"]
    if m.simulado:
        lineas.append("SIMULADO: devuelve lo que se le ha puesto. Estas cifras NO miden el acierto de una IA.")
    lineas += [f"Casos con todos los campos bien: {m.casos_perfectos} de {m.casos}",
               f"Casos sin una respuesta válida: {len(m.sin_respuesta)} {' '.join(m.sin_respuesta)}".rstrip(),
               "", "campo | bien | distinto | perdido | inventado | casos con error"]
    lineas += [f"{n} | {c.aciertos} | {c.distintos} | {c.perdidos} | {c.inventados} | {' '.join(c.casos_mal)}"
               for n, c in m.campos.items()]
    return "\n".join(lineas)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and (args[0] != "--claude" or len(args) != 2):
        raise SystemExit(__doc__)
    proveedor = ProveedorClaude(modelo=args[1]) if args else simulado_de_casos()
    print(informe(medir(Adaptador(proveedor))))
