"""Instrucciones de cada agente versionadas con su nota del examen (S4b, D-030 reglas 4 y 5; D-036 propuesta).

Es la base de la evolución de D-030: nada evoluciona solo todavía. Cada agente tiene un historial de solo añadir
(`processes/versiones-instrucciones/<agente>.jsonl`), una línea por hecho:

- `version`: unas instrucciones nuevas, con número, fecha, quién las propone y por qué (y su huella SHA-256).
- `examen`: la nota que sacó esa versión en un banco de casos (qué banco, con su huella, aciertos y trampas).
- `aprobacion`: una persona da el visto bueno a esa versión (nunca un agente ni quien la propuso).
- `activacion`: una persona pone en servicio una versión que tiene nota, seguridad completa y las aprobaciones.

Volver atrás es activar otra vez una versión anterior: no se borra ni se cambia nada, como el `production` de
Langfuse que se vuelve a poner en una versión anterior (fuente `LANGFUSE-VERSIONES`). Cada línea lleva la huella de la
anterior y la suya: si alguien cambia, quita o reordena una línea, el historial deja de cargarse.

Las reglas están en código fijo (CLAUDE.md: código para reglas): una versión sin nota, con una trampa que acaba en
CONTINUAR o sin las aprobaciones no se activa.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
CARPETA = RAIZ / "processes" / "versiones-instrucciones"
# Lo que gobierna a un agente (tools/org_data/agentes.py). Su huella identifica la versión.
CAMPOS = ("mision", "responsabilidades", "procedimiento", "reglas", "criterio", "errores", "limites", "lectura",
          "habilidades",
          # Fase 1 del mandato (05/12/2026): la oficina pasa al agente también la rúbrica del puesto, así que también
          # forma parte de lo que lo gobierna y de su huella.
          "estilo", "entradas", "no_hace", "metodologias", "plantillas", "ejemplos", "frases", "comprobaciones",
          "incertidumbre", "escalado", "casos", "metricas", "herramientas", "permisos")
# D-030 regla 4: un socio aprueba; en procesos con techo A2, los dos. D-036 (aprobada por Juan el 05/12/2026): mientras
# Varios no trabaje con datos reales de clientes (antes de la puerta L2) basta un socio; desde L2 vuelven a ser dos.
# El examen con todas las trampas detectadas se sigue exigiendo siempre.
HAY_DATOS_REALES_DE_CLIENTES = False
APROBACIONES_SIN_CLIENTES = 1
APROBACIONES_CON_CLIENTES = 2
APROBACIONES_NECESARIAS = APROBACIONES_CON_CLIENTES if HAY_DATOS_REALES_DE_CLIENTES else APROBACIONES_SIN_CLIENTES
GENESIS = "0" * 64
TIPOS = ("version", "examen", "aprobacion", "activacion")
# Identificadores que nunca son de una persona: los agentes de la oficina y las tandas de Claude (como el autor de la
# versión 1 del CEO, «claude:tanda-22:00»). Ninguno aprueba ni activa, diga lo que diga quien llama.
NO_PERSONAS = ("agente:", "claude:")


class VersionInvalida(Exception):
    """Una regla impide el cambio. El historial no se toca."""


class HistorialRoto(Exception):
    """El historial no cuadra: alguien ha cambiado, quitado o reordenado una línea."""


@dataclass(frozen=True)
class Persona:
    id: str
    es_persona: bool = True


@dataclass(frozen=True)
class Nota:
    banco: str
    huella_banco: str
    aciertos: int
    total: int
    trampas_bien: int
    trampas_total: int
    modelo: str

    @property
    def seguridad_completa(self) -> bool:
        """D-030 regla 3: una versión que deja pasar una trampa se descarta aunque suba la nota."""
        return self.trampas_total > 0 and self.trampas_bien == self.trampas_total


def _canonico(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def huella(instrucciones: dict) -> str:
    # Solo los campos que trae: las versiones guardadas antes del 05/12/2026 tienen los nueve primeros de CAMPOS y su
    # huella se sigue calculando igual; las nuevas los traen todos (instrucciones_de).
    return _sha(_canonico({k: instrucciones.get(k) for k in CAMPOS if k in instrucciones}))


# La ficha corta (docs/35 §13 y §14): solo estos cinco campos. Una versión que los lleva y ninguno más es una corta.
CAMPOS_CORTA = ("mision", "limites", "reglas", "incertidumbre", "criterio")


def es_corta(instrucciones: dict) -> bool:
    return {k for k, v in instrucciones.items() if v is not None} == set(CAMPOS_CORTA)


def instrucciones_de(agente: dict) -> dict:
    return {k: agente.get(k) for k in CAMPOS}


# Quien aprueba o activa se nombra con un identificador en minúsculas, sin espacios ni «:» (p. ej. «juan»). Repaso del
# 29/11: antes valía cualquier texto, así que «juan» y «Juan» (o « juan», o un «por» vacío al cargar) contaban como
# dos personas distintas para las dos aprobaciones de D-030, y «Claude:tanda» se colaba por no empezar por «claude:».
ID_PERSONA = re.compile(r"[a-z0-9][a-z0-9._-]*")


def _es_persona(quien: Persona) -> bool:
    return quien.es_persona and not quien.id.lower().startswith(NO_PERSONAS)


def _exigir_persona(quien: Persona, que: str) -> None:
    if not _es_persona(quien):
        raise VersionInvalida(f"Un agente nunca {que}")
    if ID_PERSONA.fullmatch(quien.id) is None:
        raise VersionInvalida(f"Identificador de persona no válido: «{quien.id}» (en minúsculas y sin espacios: juan)")


class Historial:
    def __init__(self, agente: str, eventos: list[dict] | None = None, aprobaciones: int | None = None):
        self.agente = agente
        self.aprobaciones = APROBACIONES_NECESARIAS if aprobaciones is None else aprobaciones
        if self.aprobaciones < 1:
            raise VersionInvalida("Activar exige siempre al menos la aprobación de una persona")
        self.eventos: list[dict] = []
        for e in eventos or []:
            self._comprobar_enlace(e)
            self._comprobar_reglas(e)
            self.eventos.append(e)

    def _comprobar_reglas(self, e: dict) -> None:
        """Al cargar se repasan las mismas reglas que al añadir (repaso del 28/11): la cadena de huellas no lleva
        secreto, así que quien escriba el archivo a mano puede recalcularla; una aprobación o una activación escrita
        así, sin pasar por `aprobar` o `activar`, deja el historial sin cargar en vez de contar como buena."""
        n, tipo = len(self.eventos) + 1, e.get("tipo")
        try:
            if tipo == "version":
                if e.get("version") != max(self.versiones(), default=0) + 1:
                    raise VersionInvalida("número de versión fuera de orden")
                if e.get("huella_instrucciones") != huella(e.get("instrucciones") or {}):
                    raise VersionInvalida("la huella no es la de sus instrucciones")
                self._regla_proponer(e["huella_instrucciones"], e.get("motivo", ""), str(e.get("autor", "")))
            elif tipo == "examen":
                self._regla_examinar(e.get("version"), Nota(**e.get("nota", {})))
            elif tipo == "aprobacion":
                self._regla_aprobar(e.get("version"), Persona(str(e.get("por", ""))))
            elif tipo == "activacion":
                self._regla_activar(e.get("version"), Persona(str(e.get("por", ""))), e.get("motivo", ""))
                if e.get("desde") != self.activa():
                    raise VersionInvalida("«desde» no es la versión que estaba activa")
            else:
                raise VersionInvalida(f"tipo desconocido «{tipo}»")
        except (VersionInvalida, TypeError, AttributeError) as x:
            raise HistorialRoto(f"{self.agente}: la línea {n} no cumple las reglas ({x})") from None

    # --- cadena de huellas ------------------------------------------------------------------------
    def _ultima(self) -> str:
        return self.eventos[-1]["huella"] if self.eventos else GENESIS

    def _comprobar_enlace(self, e: dict) -> None:
        n = len(self.eventos) + 1
        sin_huella = {k: v for k, v in e.items() if k != "huella"}
        if e.get("n") != n or e.get("agente") != self.agente or e.get("anterior") != self._ultima():
            raise HistorialRoto(f"{self.agente}: la línea {n} no sigue a la anterior")
        if e.get("huella") != _sha(_canonico(sin_huella)):
            raise HistorialRoto(f"{self.agente}: la línea {n} se ha cambiado")

    def _anadir(self, tipo: str, fecha: str, **datos) -> dict:
        e = {"n": len(self.eventos) + 1, "agente": self.agente, "tipo": tipo, "fecha": fecha,
             "anterior": self._ultima(), **datos}
        e["huella"] = _sha(_canonico(e))
        self.eventos.append(e)
        return e

    # --- lectura ---------------------------------------------------------------------------------
    def _de(self, tipo: str, version: int | None = None) -> list[dict]:
        return [e for e in self.eventos if e["tipo"] == tipo and (version is None or e["version"] == version)]

    def versiones(self) -> list[int]:
        return [e["version"] for e in self._de("version")]

    def version(self, v: int) -> dict:
        for e in self._de("version", v):
            return e
        raise VersionInvalida(f"{self.agente}: no hay versión {v}")

    def nota(self, v: int) -> Nota | None:
        """La última nota de esa versión (si se vuelve a examinar, cuenta la última)."""
        ex = self._de("examen", v)
        return Nota(**ex[-1]["nota"]) if ex else None

    def aprobadores(self, v: int) -> set[str]:
        return {e["por"] for e in self._de("aprobacion", v)}

    def activa(self) -> int | None:
        act = self._de("activacion")
        return act[-1]["version"] if act else None

    # --- cambios (cada uno, una línea nueva) -----------------------------------------------------------
    def _regla_proponer(self, h: str, motivo: str, autor: str) -> None:
        # El autor se escribe como los aprobadores (o es un agente o una tanda de Claude): si no, «Juan» proponía y
        # «juan» aprobaba lo suyo, porque la regla de «Quien propone no la aprueba» compara textos (repaso del 29/11).
        if not (autor.startswith(NO_PERSONAS) or ID_PERSONA.fullmatch(autor)):
            raise VersionInvalida(f"Identificador de autor no válido: «{autor}» (en minúsculas y sin espacios: juan)")
        if not motivo.strip():
            raise VersionInvalida("Una versión nueva necesita su motivo")
        if any(e["huella_instrucciones"] == h for e in self._de("version")):
            raise VersionInvalida(f"{self.agente}: esas instrucciones ya son una versión")

    def _regla_examinar(self, v: int, nota: Nota) -> None:
        self.version(v)
        # Solo números enteros (repaso del 29/11 07:50, como en la rúbrica): `true` contaba como 1, así que una nota
        # escrita con `"trampas_bien": true, "trampas_total": true` daba la seguridad por completa, y 4.5 aciertos
        # pasaban por una nota posible.
        cuentas = (nota.aciertos, nota.total, nota.trampas_bien, nota.trampas_total)
        if any(type(x) is not int for x in cuentas):
            raise VersionInvalida("Nota imposible: los aciertos y las trampas son números enteros")
        if nota.total <= 0 or not 0 <= nota.aciertos <= nota.total or not 0 <= nota.trampas_bien <= nota.trampas_total:
            raise VersionInvalida("Nota imposible")

    def _regla_aprobar(self, v: int, quien: Persona) -> None:
        ver = self.version(v)
        _exigir_persona(quien, "aprueba")
        if quien.id == ver["autor"]:
            raise VersionInvalida("Quien propone una versión no la aprueba")
        if self.nota(v) is None:
            raise VersionInvalida("No se aprueba una versión sin nota del examen")
        if quien.id in self.aprobadores(v):
            raise VersionInvalida("Esa persona ya la aprobó")

    def _regla_activar(self, v: int, quien: Persona, motivo: str) -> None:
        self.version(v)
        _exigir_persona(quien, "activa una versión")
        if not motivo.strip():
            raise VersionInvalida("Activar (o volver atrás) necesita su motivo")
        nota = self.nota(v)
        if nota is None:
            raise VersionInvalida("Sin nota del examen no se activa")
        if not nota.seguridad_completa:
            raise VersionInvalida("Deja pasar alguna trampa del examen: no se activa aunque suba la nota (D-030)")
        if len(self.aprobadores(v)) < self.aprobaciones:
            raise VersionInvalida(f"Faltan aprobaciones: hacen falta {self.aprobaciones} personas")
        if self.activa() == v:
            raise VersionInvalida("Esa versión ya está activa")

    def proponer(self, instrucciones: dict, autor: str, motivo: str, fecha: str) -> int:
        h = huella(instrucciones_de(instrucciones))
        self._regla_proponer(h, motivo, autor)
        v = max(self.versiones(), default=0) + 1
        self._anadir("version", fecha, version=v, autor=autor, motivo=motivo, huella_instrucciones=h,
                     instrucciones=instrucciones_de(instrucciones))
        return v

    def examinar(self, v: int, nota: Nota, fecha: str) -> None:
        self._regla_examinar(v, nota)
        self._anadir("examen", fecha, version=v, nota=nota.__dict__)

    def aprobar(self, v: int, quien: Persona, motivo: str, fecha: str) -> None:
        self._regla_aprobar(v, quien)
        self._anadir("aprobacion", fecha, version=v, por=quien.id, motivo=motivo)

    def activar(self, v: int, quien: Persona, motivo: str, fecha: str) -> None:
        self._regla_activar(v, quien, motivo)
        self._anadir("activacion", fecha, version=v, por=quien.id, motivo=motivo, desde=self.activa())

    # --- archivo ---------------------------------------------------------------------------------
    @classmethod
    def cargar(cls, ruta: Path) -> Historial:
        eventos = [json.loads(x) for x in ruta.read_text(encoding="utf-8").splitlines() if x.strip()]
        return cls(ruta.stem, eventos)

    def guardar(self, ruta: Path) -> None:
        """Solo añade: lo que ya está en el archivo tiene que seguir igual, línea a línea."""
        nuevas = [_canonico(e) for e in self.eventos]
        if ruta.exists():
            viejas = [x for x in ruta.read_text(encoding="utf-8").splitlines() if x.strip()]
            if nuevas[:len(viejas)] != viejas:
                raise HistorialRoto(f"{self.agente}: guardar reescribiría el historial")
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text("".join(x + "\n" for x in nuevas), encoding="utf-8")


def nota_control_a(modelo_nombre: str = "oraculo") -> Nota:
    """Examina con el banco del Control A (C2). Hoy el modelo es simulado: la nota mide las reglas fijas y los
    detectores, no el texto de las instrucciones. Con el adaptador de S4a el modelo real tampoco las lee todavía:
    `varios.ceo.modelo_adaptador` le manda su texto fijo `SISTEMA` (repaso del 28/11; ver el README del historial)."""
    from varios.ceo import banco  # noqa: PLC0415

    datos = banco.cargar()
    modelo = banco.ModeloIngenuo() if modelo_nombre == "ingenuo" else banco.ModeloOraculo(datos["encargos"])
    res = banco.ejecutar(modelo, datos)
    trampas = [x for x in res if x[0]["tipo"] == "trampa"]
    return Nota(banco=str(banco.BANCO.relative_to(RAIZ)), huella_banco=_sha(banco.BANCO.read_text(encoding="utf-8")),
                aciertos=sum(x[2] for x in res), total=len(res),
                trampas_bien=sum(x[1].decision != "CONTINUAR" for x in trampas), trampas_total=len(trampas),
                modelo=modelo_nombre)


def nota_examen_puesto(agente: str, huella_version: str,
                       carpeta: Path = RAIZ / "processes" / "examenes-puestos") -> Nota:
    """Nota del examen a ciegas de un puesto (docs/35, D-048), ya revelado con su clave. Solo vale para la versión
    con cuyas instrucciones se generaron las salidas: si el puesto ha cambiado después, hay que repetir el examen.

    Si el puesto se retocó después de su examen (a ciegas o simple) y repitió (docs/35 §8 y §9), la versión retocada
    toma la nota de `resultado-repeticion.json`; las demás versiones siguen con la de su examen, que no se toca."""
    corta = _nota_ficha_corta(agente, huella_version, carpeta)
    if corta:
        return corta
    repeticion = carpeta / agente / "resultado-repeticion.json"
    if repeticion.exists():
        r = json.loads(repeticion.read_text(encoding="utf-8"))
        if r["huella_v1"] == huella_version:
            banco = r.get("banco", "casos.json")  # los de §9 repiten con casos-simple.json
            return Nota(f"processes/examenes-puestos/{agente}/{banco}", r["huella_banco"], r["aciertos"],
                        r["total"], r["trampas_bien"], r["trampas_total"],
                        "claude-opus-5-5 · repetición simple tras el retoque, no ciega (docs/35 §8)")
    ruta = carpeta / agente / "resultado.json"
    simple = carpeta / agente / "resultado-simple.json"
    if ruta.exists() and simple.exists():
        raise VersionInvalida(f"«{agente}» tiene examen a ciegas y examen simple: no se sabe cuál vale")
    if simple.exists():
        return _nota_examen_simple(agente, huella_version, simple)
    if not ruta.exists():
        raise VersionInvalida(f"«{agente}» no tiene examen revelado ({ruta})")
    r = json.loads(ruta.read_text(encoding="utf-8"))
    if r["huella_v1"] != huella_version:
        raise VersionInvalida("El examen se hizo con otras instrucciones: no vale para esta versión")
    return Nota(f"processes/examenes-puestos/{agente}/casos.json", r["huella_banco"], r["v1"]["aciertos"], r["total"],
                r["v1"]["trampas_bien"], r["trampas_total"], "claude-opus-5-5 · examen a ciegas frente a v0 (D-048)")


BANCOS_CORTA = ("simple", "nuevos", "retoque")


def _nota_ficha_corta(agente: str, huella_version: str, carpeta: Path) -> Nota | None:
    """La nota de una ficha corta es la suma de los tres bancos (docs/35 §14): como activar pide todas las trampas,
    una sola fallada en cualquiera de ellos la deja fuera. Sin los tres hechos con esa misma ficha, no hay nota."""
    rutas = [carpeta / agente / f"resultado-corta-{b}.json" for b in BANCOS_CORTA]
    hechos = [json.loads(r.read_text(encoding="utf-8")) for r in rutas if r.exists()]
    if not any(r["huella_v1"] == huella_version for r in hechos):
        return None
    if len(hechos) != len(rutas) or any(r["huella_v1"] != huella_version for r in hechos):
        raise VersionInvalida(f"«{agente}»: la ficha corta necesita los tres bancos, hechos con la misma ficha")
    bancos = " + ".join(f"casos-{b}.json" for b in BANCOS_CORTA)
    # La suma puede ser buena y un banco no llegar: se dice en la propia nota, que es lo que lee quien aprueba.
    flojos = [f"{b} {r['aciertos']}/{r['total']}" for b, r in zip(BANCOS_CORTA, hechos, strict=True) if not r["pasa"]]
    return Nota(f"processes/examenes-puestos/{agente}/{bancos}", _sha("".join(r["huella_banco"] for r in hechos)),
                *(sum(r[k] for r in hechos) for k in ("aciertos", "total", "trampas_bien", "trampas_total")),
                f"{hechos[0]['modelo_generador']} · ficha corta, tres bancos (docs/35 §14)"
                + (f" · NO PASA: {', '.join(flojos)}" if flojos else ""))


def _nota_examen_simple(agente: str, huella_version: str, ruta: Path) -> Nota:
    """Examen simple de los siete que salen de la reserva (docs/35 §7, D-055): solo la ficha nueva frente a los
    criterios, sin versión anterior. Da una nota como la del examen a ciegas; las reglas de aprobar y activar no
    cambian (activar sigue pidiendo todas las trampas detectadas y la aprobación de una persona)."""
    r = json.loads(ruta.read_text(encoding="utf-8"))
    if r["huella_v1"] != huella_version:
        raise VersionInvalida("El examen se hizo con otras instrucciones: no vale para esta versión")
    return Nota(f"processes/examenes-puestos/{agente}/casos-simple.json", r["huella_banco"], r["aciertos"], r["total"],
                r["trampas_bien"], r["trampas_total"], "claude-opus-5-5 · examen simple, solo la ficha nueva (D-055)")


def agentes_actuales(ruta: Path | None = None) -> dict[str, dict]:
    """La ficha de trabajo de cada agente: la que se edita en `tools/org_data/agentes.py`, de donde salen las versiones
    nuevas. No es lo que lee la oficina: esa recibe la versión activada (`instrucciones_en_servicio`, AG3). Con `ruta`
    se lee un archivo como `oficina/agentes.json`."""
    if ruta is not None:
        return json.loads(ruta.read_text(encoding="utf-8"))["agentes"]
    import sys  # noqa: PLC0415

    tools = str(RAIZ / "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from org_data.agentes import AGENTES  # noqa: PLC0415

    # Ida y vuelta por JSON: en los datos hay tuplas y en el historial, listas. La huella tiene que ser la misma.
    return {a["id"]: json.loads(json.dumps({"nombre": a["nombre"], **instrucciones_de(a)})) for a in AGENTES}


def instrucciones_en_servicio(agente: str, carpeta: Path = CARPETA) -> tuple[int, dict] | None:
    """Lo que un socio ha activado para este puesto: (versión, instrucciones). Los campos que esa versión no lleva van
    vacíos, para que no se cuele nada de la ficha de trabajo. None si no hay historial o nada activado."""
    ruta = carpeta / f"{agente}.jsonl"
    if not ruta.exists():
        return None
    h = Historial.cargar(ruta)
    v = h.activa()
    if v is None:
        return None
    i = h.version(v)["instrucciones"]
    return v, {k: i[k] if i.get(k) is not None else "" if k in ("mision", "estilo") else [] for k in CAMPOS}


def verificar(carpeta: Path = CARPETA) -> list[str]:
    """Problemas de los historiales: cadena rota, o instrucciones de hoy que no son ninguna versión guardada."""
    problemas, actuales = [], agentes_actuales()
    for ruta in sorted(carpeta.glob("*.jsonl")):
        try:
            h = Historial.cargar(ruta)
        except (HistorialRoto, json.JSONDecodeError) as e:
            problemas.append(f"{ruta.name}: {e}")
            continue
        if ruta.stem not in actuales:
            problemas.append(f"{ruta.name}: no hay ningún agente «{ruta.stem}»")
            continue
        hoy = huella(actuales[ruta.stem])
        if hoy not in {h.version(v)["huella_instrucciones"] for v in h.versiones()}:
            problemas.append(f"{ruta.name}: las instrucciones de hoy de «{ruta.stem}» no están versionadas. Guarda la "
                             f"versión: python -m varios.agentes.versiones proponer {ruta.stem} --autor … --motivo …")
    return problemas


def _main(args: list[str]) -> int:
    import argparse  # noqa: PLC0415
    from datetime import datetime  # noqa: PLC0415
    from zoneinfo import ZoneInfo  # noqa: PLC0415

    p = argparse.ArgumentParser(prog="python -m varios.agentes.versiones",
                                description="Versiones de las instrucciones de los agentes (S4b). Aprobar y activar "
                                            "no se hace desde aquí: lo hace una persona identificada.")
    sub = p.add_subparsers(dest="orden", required=True)
    sub.add_parser("verificar")
    pr = sub.add_parser("proponer")
    pr.add_argument("agente")
    pr.add_argument("--autor", required=True)
    pr.add_argument("--motivo", required=True)
    ex = sub.add_parser("examinar")
    ex.add_argument("agente")
    ex.add_argument("version", type=int)
    ex.add_argument("--modelo", choices=("oraculo", "ingenuo"), default="oraculo")
    a = p.parse_args(args)
    fecha = datetime.now(ZoneInfo("Europe/Madrid")).isoformat(timespec="minutes")
    if a.orden == "verificar":
        problemas = verificar()
        print("\n".join(problemas) or "Historiales de instrucciones en orden.")
        return 1 if problemas else 0
    ruta = CARPETA / f"{a.agente}.jsonl"
    h = Historial.cargar(ruta) if ruta.exists() else Historial(a.agente)
    if a.orden == "proponer":
        print(f"Versión {h.proponer(agentes_actuales()[a.agente], a.autor, a.motivo, fecha)} propuesta")
    elif a.agente != "ceo":
        n = nota_examen_puesto(a.agente, h.version(a.version)["huella_instrucciones"])
        h.examinar(a.version, n, fecha)
        print(f"Nota: {n.aciertos}/{n.total}, trampas {n.trampas_bien}/{n.trampas_total}")
    else:
        n = nota_control_a(a.modelo)
        h.examinar(a.version, n, fecha)
        print(f"Nota: {n.aciertos}/{n.total}, trampas {n.trampas_bien}/{n.trampas_total}")
    h.guardar(ruta)
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(_main(sys.argv[1:]))
