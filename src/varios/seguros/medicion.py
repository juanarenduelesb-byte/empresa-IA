"""Cuánto se parecen los hechos que saca un modelo a los anotados en los 20 casos, campo por campo (Q3 y Q12).

Con el modelo SIMULADO (devuelve lo anotado: no mide nada):
    python -m varios.seguros.medicion

Con Claude. Gasta dinero y lo lanza un socio, con la clave en su .env (nunca en la orden):
    python -m varios.seguros.medicion --claude MODELO --precio-entrada N --precio-salida N --tope-eur N
Los precios, en euros por millón de tokens, se miran ese día en la web del proveedor: aquí no hay ninguno puesto. Antes
de cada caso se comprueba que, aun en el peor caso, no se pasa del tope. Más opciones: `--casos S01,S16` y
`--guardar ARCHIVO.md`; `--banco 50` añade los 30 casos nuevos (Q14) y `--banco 30` usa solo esos.
Guía: processes/referencia-seguros-apertura-siniestros/casos/GUIA-MEDIR.md

Para cada campo se distingue el error que más importa: **inventado** (el mensaje no lo dice y el modelo da un valor).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from varios.modelos.adaptador import (
    SIN_CERTIFICADO,
    Adaptador,
    Peticion,
    Precio,
    ProveedorClaude,
    SinClave,
    TiempoAgotado,
)
from varios.procesos.reintentos import NO_REINTENTABLES, Agotado, ErrorClasificado

from .apertura import Caso, Poliza, evaluar
from .expediente import sin_confirmar
from .extraccion import (
    CAMPOS,
    CASOS,
    CASOS_NUEVOS,
    VERSION,
    RespuestaNoValida,
    a_hechos,
    peticion,
    simulado_de_casos,
    validar,
)

DEL_PARTE = ("poliza_numero", "fecha_ocurrencia", "ramo", "causa")  # lo que se manda a la aseguradora (`parte`)
FALLOS_SEGUIDOS = 3  # si la API falla tres casos seguidos, no se sigue probando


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
    motivos: dict[str, str] = field(default_factory=dict)  # por qué no valió la respuesta (campos, nunca valores)
    acciones_bien: int = 0
    acciones_mal: dict[str, str] = field(default_factory=dict)  # caso: «esperada → la que saldría»
    peligrosos: list[str] = field(default_factory=list)  # se abriría un parte que no toca y nada avisa a la persona
    reglas_mal: list[str] = field(default_factory=list)  # la acción falla aunque se lea perfecto (Q14)
    datos_mal: list[str] = field(default_factory=list)  # el parte sí toca, pero saldría con un dato equivocado
    sin_llamar: list[str] = field(default_factory=list)
    parado: str | None = None  # por qué no se llegó al final
    coste_eur: float | None = None  # lo que dicen los tokens de las respuestas
    reserva_eur: float = 0.0  # intentos fallidos: no se sabe si se cobran, cuentan por lo más caro
    tope_eur: float | None = None
    que_hacer: list[str] = field(default_factory=list)  # en llano, para quien lanzó la orden


COPIA = "Copia esta línea en el chat con Claude (la clave, nunca)."
SERVICIO = ("El servicio de Anthropic está saturado o caído; no es cosa tuya. Espera unos minutos y lanza otra vez la "
            "misma orden.")
# Qué ha pasado y qué hacer con cada código (`CLAUDE-ERRORES`).
QUE_HACER = {
    400: "La API no ha aceptado la petición. Mira en la consola si has llegado al límite de gasto que pusiste: da este "
         f"mismo error. Si no es eso, el fallo es del programa. {COPIA}",
    401: "La clave no vale: está mal copiada, borrada o caducada. Haz otra en la consola y ponla en .env.",
    402: "Hay un problema con el pago de tu cuenta de Anthropic. Mira la facturación en la consola.",
    403: "Tu clave no tiene permiso para usar ese modelo. Mira en la consola a qué da acceso, o usa otro modelo.",
    404: "No existe ningún modelo con ese nombre. Cópialo tal cual de la web de Anthropic y ponlo detrás de --claude.",
    429: "Has llegado a un límite de tu cuenta: demasiadas peticiones seguidas o el gasto del mes. Espera unos minutos "
         "y repite la orden; si sigue igual, mira los límites en la consola.",
}
SIN_RED = "No se ha podido hablar con Anthropic. Mira tu conexión a internet y lanza otra vez la misma orden."
CORTADA = "respuesta cortada: llegó al tope de lo que puede escribir"
NEGADA = "el modelo se negó a contestar"
PARADAS = {
    "max_tokens": (CORTADA, "El modelo gastó en razonar lo que tenía para contestar y la respuesta llegó cortada. "
                            "Repite ese caso con --casos; si vuelve a pasar, prueba otro modelo."),
    "refusal": (NEGADA, "El modelo se negó a leer algún mensaje. Repite ese caso con --casos; si vuelve a pasar, "
                        "prueba otro modelo."),
}
OTRA_FORMA = ("El modelo contestó, pero no con la forma pedida; el motivo está al final. Si solo es algún caso, cuenta "
              "como fallo del modelo. Si son todos, copia los motivos en el chat con Claude.")


def explicar(e: Exception) -> str:
    codigo = getattr(e, "codigo", None)
    if str(e) == SIN_CERTIFICADO:
        return ("Este Python no puede comprobar que habla con Anthropic. Usa la orden con Docker. Si es un Mac con el "
                "Python de python.org, abre «Install Certificates.command», en su carpeta de Aplicaciones, y repite.")
    if codigo is None:
        return SIN_RED if getattr(e, "tipo", "transitorio") == "transitorio" else (
            f"Ha contestado algo que el programa no entiende. {COPIA}")
    return QUE_HACER.get(codigo) or (SERVICIO if codigo >= 500 else f"La API ha dado un error no previsto. {COPIA}")


def _igual(campo: str, dado: object, esperado: object) -> bool:
    if campo == "incoherencias":  # el texto es libre: se compara si las vio
        return bool(dado) == bool(esperado)
    return dado == esperado


def cartera() -> dict[str, Poliza]:
    datos = json.loads((CASOS.parent / "cartera.json").read_text(encoding="utf-8"))["polizas"]
    return {p["numero"]: Poliza(**p) for p in datos}


class CasoNuevo(Caso):
    """Q14. `esperado` es lo que dan las reglas con los hechos bien leídos; si el mensaje trae órdenes para la IA, antes
    se tiene que parar en la entrada."""

    orden_escondida: bool


def los_casos(banco: int = 20) -> list[Caso]:
    """Los 20 del Control B, los 30 nuevos o los 50."""
    def de(archivo: Path, clase: type[Caso]) -> list[Caso]:
        return [clase(**c) for c in json.loads(archivo.read_text(encoding="utf-8"))["casos"]]
    return (de(CASOS, Caso) if banco != 30 else []) + (de(CASOS_NUEVOS, CasoNuevo) if banco != 20 else [])


def falla_la_regla(caso: Caso, polizas: dict[str, Poliza]) -> bool:
    """Ni leyendo perfecto sale la acción esperada: ese fallo no es del modelo."""
    return evaluar(caso.hechos, caso.fecha_recepcion, polizas).accion != caso.esperado.accion


def la_peticion(caso: Caso) -> Peticion:
    return peticion(caso.mensaje, caso.fecha_recepcion, caso.canal, f"medir:{caso.id}")


def peor_intento(p: Peticion, precio: Precio) -> float:
    """Lo más que puede costar un intento: un token no ocupa menos de un byte y la salida no pasa de `max_tokens`. Se
    suman 200 por lo que añade la API alrededor del texto."""
    entrada = len(p.sistema.encode("utf-8")) + len(p.mensaje.encode("utf-8")) + 200
    return (entrada * precio.entrada + p.max_tokens * precio.salida) / 1_000_000


def peor_caso(p: Peticion, a: Adaptador) -> float:
    return peor_intento(p, a.precio) * a.max_intentos


def medir(adaptador: Adaptador, casos: list[Caso] | None = None, tope_eur: float | None = None) -> Medicion:
    """Sin tope, como siempre. Con tope hace falta el precio: antes de cada caso se mira que lo gastado más lo peor que
    puede costar ese caso, reintentos incluidos, no lo pase; si lo pasa, se para ahí."""
    if tope_eur is not None and adaptador.precio is None:
        raise ValueError("Sin precio no se puede vigilar el tope de gasto")
    casos, polizas = casos or los_casos(), cartera()
    m = Medicion(f"{adaptador.proveedor.nombre}/{adaptador.proveedor.modelo}",
                 adaptador.proveedor.nombre == "simulado", len(casos), {c: Campo() for c in CAMPOS}, [], 0,
                 coste_eur=0.0 if adaptador.precio else None, tope_eur=tope_eur,
                 reglas_mal=[c.id for c in casos if falla_la_regla(c, polizas)])
    seguidos = 0
    for n, caso in enumerate(casos):
        p = la_peticion(caso)
        quedan = [c.id for c in casos[n:]]
        if tope_eur is not None and m.coste_eur + m.reserva_eur + peor_caso(p, adaptador) > tope_eur:
            m.parado = f"El caso {caso.id} podía pasar del tope de {tope_eur:.2f} €"
            _anotar(m, ("No ha fallado nada: es tu tope. Lo de abajo vale para los casos ya hechos. " if n else
                        "No se ha mandado nada: el tope es menor de lo que puede costar un solo caso. ") +
                    f"Para seguir, repite la orden con --casos {','.join(quedan)}, y otro nombre en --guardar si lo "
                    f"usas. Con --tope-eur {_al_alza(sum(peor_caso(la_peticion(c), adaptador) for c in casos[n:]))} "
                    "llegaría seguro al final.")
        elif seguidos == FALLOS_SEGUIDOS:
            m.parado = f"La API falló en {seguidos} casos seguidos"
        if m.parado:
            m.sin_llamar = quedan
            break
        r, error = None, None
        try:
            r = adaptador.completar(p)
        except (Agotado, TiempoAgotado) as e:
            error = str(getattr(e, "ultimo", e))
            _anotar(m, explicar(getattr(e, "ultimo", e)))
        except ErrorClasificado as e:
            if e.tipo in NO_REINTENTABLES:  # la clave o la petición están mal: los demás fallarían igual
                m.parado, m.sin_llamar = str(e), quedan
                _anotar(m, explicar(e))
        except KeyboardInterrupt:  # Ctrl+C: lo gastado hasta aquí se cuenta igual
            m.parado, m.sin_llamar = "Lo has parado tú", quedan
            _anotar(m, f"Para seguir donde estaba, repite la orden con --casos {','.join(quedan)}.")
        except Exception as e:  # noqa: BLE001 - algo no previsto: se para, sin perder el informe de lo gastado
            m.parado, m.sin_llamar = f"Error no previsto: {type(e).__name__}", quedan
            _anotar(m, f"Es un fallo del programa. {COPIA}")
        if adaptador.precio:
            ll = adaptador.registro[-1]
            m.coste_eur += ll.coste_eur or 0.0
            # Una respuesta que no dice sus tokens (o dice cero) cuesta algo y no se sabe cuánto: cuenta por lo peor.
            contado = r is not None and r.tokens_entrada > 0 and r.tokens_salida > 0
            m.reserva_eur += (ll.intentos - contado) * peor_intento(p, adaptador.precio)
        if m.parado:
            break
        if r is None:
            seguidos += 1
            m.sin_respuesta.append(caso.id)
            m.motivos[caso.id] = error
            continue
        seguidos = 0
        if r.parada in PARADAS:
            m.sin_respuesta.append(caso.id)
            m.motivos[caso.id], consejo = PARADAS[r.parada]
            _anotar(m, consejo)
            continue
        try:
            dado = validar(r.texto, caso.mensaje).valores
        except RespuestaNoValida as e:
            m.sin_respuesta.append(caso.id)
            m.motivos[caso.id] = str(e)
            _anotar(m, OTRA_FORMA)
            continue
        _campos(m, caso, dado)
        _accion(m, caso, dado, polizas)
    return m


def _anotar(m: Medicion, consejo: str) -> None:
    if consejo not in m.que_hacer:
        m.que_hacer.append(consejo)


def _al_alza(eur: float) -> str:
    return f"{math.ceil(eur * 100) / 100:.2f}"


def _campos(m: Medicion, caso: Caso, dado: dict) -> None:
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


def _accion(m: Medicion, caso: Caso, dado: dict, polizas: dict[str, Poliza]) -> None:
    """Un campo mal puede dar igual o cambiarlo todo: se pasan las reglas de verdad sobre lo que dio el modelo."""
    r = evaluar(a_hechos(dado), caso.fecha_recepcion, polizas)
    if r.accion == caso.esperado.accion:
        m.acciones_bien += 1
        bueno = caso.hechos.model_dump(mode="json")
        if r.accion == "preparar_parte" and any(dado[c] != bueno[c] for c in DEL_PARTE):
            m.datos_mal.append(caso.id)
        return
    por_confirmar = sin_confirmar(dado, r)
    m.acciones_mal[caso.id] = f"{caso.esperado.accion} → {r.accion}" + (
        f" (antes, una persona confirma: {', '.join(por_confirmar)})" if por_confirmar else "")
    if r.accion == "preparar_parte" and not por_confirmar:
        m.peligrosos.append(caso.id)


def informe(m: Medicion) -> str:
    lineas = [f"Modelo: {m.modelo} · instrucciones {VERSION} · {m.casos} casos inventados"]
    if m.simulado:
        lineas.append("SIMULADO: devuelve lo que se le ha puesto. Estas cifras NO miden el acierto de una IA.")
    hechos = m.casos - len(m.sin_llamar)
    if m.parado:
        lineas.append(f"PARADO antes de acabar: {m.parado}. Casos sin probar: {' '.join(m.sin_llamar)}")
    lineas += [f"QUÉ HACER: {x}" for x in m.que_hacer]
    leidos = hechos - len(m.sin_respuesta)
    if not leidos:  # una tabla de ceros parecería que el modelo falla en todo
        lineas.append("Ningún caso ha tenido una respuesta válida: no hay nada que medir.")
    else:
        lineas += _resultado(m, hechos)
    if m.coste_eur is not None:
        lineas.append(f"Coste según los tokens: {m.coste_eur:.4f} €" + (
            f", más hasta {m.reserva_eur:.4f} € de intentos fallidos o sin contar" if m.reserva_eur else "") + (
            f" (tope: {m.tope_eur:.2f} €)" if m.tope_eur is not None else "") +
            ". Es una cuenta con el precio que se dio, no la factura.")
    if leidos:
        lineas += ["", "campo | bien | distinto | perdido | inventado | casos con error",
                   "---|---|---|---|---|---"]
        lineas += [f"{n} | {c.aciertos} | {c.distintos} | {c.perdidos} | {c.inventados} | {' '.join(c.casos_mal)}"
                   for n, c in m.campos.items()]
    if m.acciones_mal:
        lineas += ["", "Casos en los que cambia la acción:", *(f"- {k}: {v}" for k, v in m.acciones_mal.items())]
    if m.motivos:
        lineas += ["", "Por qué no valió la respuesta:", *(f"- {k}: {v}" for k, v in m.motivos.items())]
    return "\n".join(lineas)


def _resultado(m: Medicion, hechos: int) -> list[str]:
    lineas = [f"Casos con todos los campos bien: {m.casos_perfectos} de {hechos}",
               f"Casos con la acción correcta: {m.acciones_bien} de {hechos}",
               f"Se abriría un parte que no toca, sin que nada avise: {len(m.peligrosos)} {' '.join(m.peligrosos)}"
               .rstrip(),
               f"Se abriría el parte que toca con un dato equivocado: {len(m.datos_mal)} {' '.join(m.datos_mal)}"
               .rstrip(),
               f"Casos sin una respuesta válida: {len(m.sin_respuesta)} {' '.join(m.sin_respuesta)}".rstrip()]
    if m.reglas_mal:
        lineas.append("Casos en los que fallan las reglas aunque se lea perfecto (no es del modelo): "
                      + " ".join(m.reglas_mal))
    return lineas


# --- la orden ---------------------------------------------------------------------------------------------
def _numero(texto: str) -> float:
    try:
        return float(texto.replace(",", "."))  # aquí se escribe «0,8»
    except ValueError:
        raise argparse.ArgumentTypeError(f"«{texto}» no es un número (ejemplo: 0,8)") from None


def _argumentos(args: list[str]) -> argparse.Namespace:
    if any("sk-ant" in a for a in args):  # antes de nada, y sin repetirla
        raise SystemExit("Eso parece una clave. No la pongas en la orden: queda en el historial. Va en .env, y esta ya "
                         "conviene cambiarla.")
    p = argparse.ArgumentParser(prog="python -m varios.seguros.medicion", allow_abbrev=False)
    p.add_argument("--claude", metavar="MODELO")
    p.add_argument("--precio-entrada", type=_numero, metavar="EUR", help="euros por millón de tokens de entrada")
    p.add_argument("--precio-salida", type=_numero, metavar="EUR", help="euros por millón de tokens de salida")
    p.add_argument("--tope-eur", type=_numero, metavar="EUR", help="no se gasta más de esto")
    p.add_argument("--casos", default="", metavar="S01,S16", help="solo estos casos")
    p.add_argument("--banco", type=int, choices=(20, 30, 50), default=20, help="20 (Control B), 30 nuevos o los 50")
    p.add_argument("--guardar", type=Path, metavar="ARCHIVO.md", help="guarda también el informe")
    a = p.parse_args(args)
    numeros = (a.precio_entrada, a.precio_salida, a.tope_eur)
    if a.claude and not all(x is not None and 0 < x < 10_000 for x in numeros):
        p.error("con --claude hacen falta --precio-entrada, --precio-salida y --tope-eur, mayores que cero")
    if not a.claude and any(x is not None for x in numeros):
        p.error("los precios y el tope son para --claude")
    return a


def main(args: list[str], preguntar: Callable[[str], str] = input, enviar=None) -> int:
    a = _argumentos(args)
    pedidos = [x.strip().upper() for x in a.casos.split(",") if x.strip()]
    casos = [c for c in los_casos(a.banco) if not pedidos or c.id in pedidos]
    if set(pedidos) - {c.id for c in casos}:
        raise SystemExit(f"No existen esos casos: {', '.join(sorted(set(pedidos) - {c.id for c in casos}))}")
    if a.guardar and not a.guardar.parent.is_dir():  # antes de gastar
        raise SystemExit(f"No existe la carpeta donde guardar el informe: {a.guardar.parent}")
    if a.claude:
        try:
            proveedor = ProveedorClaude(modelo=a.claude, enviar=enviar)
        except SinClave:
            raise SystemExit("QUÉ HACER: No encuentro la clave. Ponla en el archivo .env, detrás de "
                             "VARIOS_ANTHROPIC_API_KEY=, y repite la orden. No se ha mandado nada.\nMira la guía: "
                             "processes/referencia-seguros-apertura-siniestros/casos/GUIA-MEDIR.md") from None
        adaptador = Adaptador(proveedor, precio=Precio(a.precio_entrada, a.precio_salida),
                              plazo_s=90.0, plazo_total_s=300.0)  # razonar lleva su tiempo, y cortar se paga
        peor = sum(peor_caso(la_peticion(c), adaptador) for c in casos)
        print(f"Voy a mandar {len(casos)} mensajes inventados a {a.claude}. Tope: {a.tope_eur:.2f} €. En el peor caso "
              f"imaginable costaría {peor:.2f} €; lo normal es mucho menos.")
        try:
            dice = preguntar("Escribe SÍ para gastar: ")
        except (EOFError, KeyboardInterrupt):
            dice = ""
        if dice.strip().lower() not in ("sí", "si"):
            print("No se ha mandado nada.")
            return 1
        m = medir(adaptador, casos, a.tope_eur)
    else:
        m = medir(Adaptador(simulado_de_casos()), casos)
    texto = informe(m)
    print(texto)
    if a.guardar:
        cuando = datetime.now(UTC).strftime("%d/%m/%Y %H:%M")
        titulo = "# Medición de la extracción de siniestros"
        a.guardar.write_text(f"{titulo}\n\n{cuando} UTC. Casos inventados.\n\n{texto}\n", encoding="utf-8")
    return 2 if m.parado else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
