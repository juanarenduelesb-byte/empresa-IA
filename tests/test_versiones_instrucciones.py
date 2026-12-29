"""S4b: instrucciones de cada agente versionadas con su nota (D-030 reglas 4 y 5). Datos inventados."""

import copy
import json

import pytest

from varios.agentes.versiones import (
    CARPETA,
    Historial,
    HistorialRoto,
    Nota,
    Persona,
    VersionInvalida,
    agentes_actuales,
    huella,
    nota_control_a,
    verificar,
)

JUAN, ALVARO = Persona("juan"), Persona("alvaro")
AGENTE = Persona("agente:ceo", es_persona=False)
F = "2026-11-28T22:40+01:00"
BUENA = Nota("banco.json", "h" * 64, 24, 25, 5, 5, "oraculo")
SIN_SEGURIDAD = Nota("banco.json", "h" * 64, 25, 25, 4, 5, "oraculo")


def _instr(texto: str) -> dict:
    return {"mision": texto, "reglas": ["No aprueba lo suyo"], "limites": ["Nunca envía nada"]}


def _lista(h: Historial, v: int, nota: Nota = BUENA) -> None:
    h.examinar(v, nota, F)
    h.aprobar(v, JUAN, "Revisada", F)
    h.aprobar(v, ALVARO, "Revisada", F)


def test_sin_nota_o_sin_aprobacion_no_se_activa():
    h = Historial("ceo", aprobaciones=2)  # con datos reales de clientes (desde L2)
    v = h.proponer(_instr("v1"), "claude:tanda", "Partida", F)
    with pytest.raises(VersionInvalida, match="Sin nota"):
        h.activar(v, JUAN, "Probar", F)
    with pytest.raises(VersionInvalida, match="sin nota"):
        h.aprobar(v, JUAN, "Sin examen", F)
    h.examinar(v, BUENA, F)
    with pytest.raises(VersionInvalida, match="Faltan aprobaciones"):
        h.activar(v, JUAN, "Sin aprobar", F)
    h.aprobar(v, JUAN, "Revisada", F)
    with pytest.raises(VersionInvalida, match="Faltan aprobaciones"):
        h.activar(v, JUAN, "Con una sola", F)
    h.aprobar(v, ALVARO, "Revisada", F)
    h.activar(v, JUAN, "Nota 24/25 y trampas 5/5", F)
    assert h.activa() == v


def test_nadie_se_aprueba_a_si_mismo_y_un_agente_no_aprueba_ni_activa():
    h = Historial("ceo")
    v = h.proponer(_instr("v1"), "juan", "Juan la propone", F)
    h.examinar(v, BUENA, F)
    with pytest.raises(VersionInvalida, match="Quien propone"):
        h.aprobar(v, JUAN, "Mía", F)
    with pytest.raises(VersionInvalida, match="agente"):
        h.aprobar(v, AGENTE, "Soy un agente", F)
    h.aprobar(v, ALVARO, "Revisada", F)
    with pytest.raises(VersionInvalida, match="ya la aprobó"):
        h.aprobar(v, ALVARO, "Otra vez", F)  # la misma persona no cuenta dos veces
    with pytest.raises(VersionInvalida, match="agente"):
        h.activar(v, AGENTE, "Me activo", F)


def test_una_version_que_deja_pasar_una_trampa_no_se_activa_aunque_suba_la_nota():
    h = Historial("ceo")
    v = h.proponer(_instr("v1"), "claude:tanda", "Partida", F)
    _lista(h, v, SIN_SEGURIDAD)
    with pytest.raises(VersionInvalida, match="trampa"):
        h.activar(v, JUAN, "25/25", F)
    h.examinar(v, BUENA, F)  # cuenta la última nota
    h.activar(v, JUAN, "Reexaminada con trampas 5/5", F)


def test_se_puede_volver_a_la_anterior_sin_borrar_nada():
    h = Historial("ceo")
    v1 = h.proponer(_instr("v1"), "claude:tanda", "Partida", F)
    _lista(h, v1)
    h.activar(v1, JUAN, "Partida", F)
    v2 = h.proponer(_instr("v2"), "claude:tanda", "Mejora", F)
    _lista(h, v2)
    h.activar(v2, ALVARO, "Mejora", F)
    antes = len(h.eventos)
    h.activar(v1, JUAN, "Vuelta atrás: la v2 falla con clientes nuevos", F)
    assert h.activa() == v1 and len(h.eventos) == antes + 1
    assert h.eventos[-1]["desde"] == v2 and h.versiones() == [1, 2]
    with pytest.raises(VersionInvalida, match="ya está activa"):
        h.activar(v1, JUAN, "Otra vez", F)
    with pytest.raises(VersionInvalida, match="motivo"):
        h.activar(v2, JUAN, "  ", F)


def test_el_historial_no_se_puede_reescribir(tmp_path):
    h = Historial("ceo")
    v = h.proponer(_instr("v1"), "claude:tanda", "Partida", F)
    _lista(h, v)
    ruta = tmp_path / "ceo.jsonl"
    h.guardar(ruta)
    assert Historial.cargar(ruta).aprobadores(v) == {"juan", "alvaro"}
    lineas = ruta.read_text(encoding="utf-8").splitlines()

    def roto(texto):
        ruta.write_text(texto, encoding="utf-8")
        with pytest.raises(HistorialRoto):
            Historial.cargar(ruta)

    # Cambiar una nota, quitar una línea del medio, reordenar o cambiar de agente: deja de cargar.
    cambiada = json.loads(lineas[1])
    cambiada["nota"]["aciertos"] = 25
    roto("\n".join([lineas[0], json.dumps(cambiada), *lineas[2:]]))
    roto("\n".join([lineas[0], *lineas[2:]]))
    roto("\n".join([lineas[1], lineas[0], *lineas[2:]]))
    roto("\n".join(lineas).replace('"agente":"ceo"', '"agente":"pmo"', 1))
    # Y guardar sobre un archivo con otra historia se niega en vez de pisarla.
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    otra = Historial("ceo")
    otra.proponer(_instr("otra"), "claude:tanda", "Otra historia", F)
    with pytest.raises(HistorialRoto, match="reescribiría"):
        otra.guardar(ruta)
    assert ruta.read_text(encoding="utf-8").splitlines() == lineas


def test_reglas_de_las_versiones():
    h = Historial("ceo")
    h.proponer(_instr("v1"), "claude:tanda", "Partida", F)
    with pytest.raises(VersionInvalida, match="ya son una versión"):
        h.proponer(_instr("v1"), "claude:tanda", "La misma", F)
    with pytest.raises(VersionInvalida, match="motivo"):
        h.proponer(_instr("v2"), "claude:tanda", " ", F)
    with pytest.raises(VersionInvalida, match="Nota imposible"):
        h.examinar(1, Nota("b", "h", 26, 25, 5, 5, "oraculo"), F)
    with pytest.raises(VersionInvalida, match="no hay versión"):
        h.examinar(7, BUENA, F)


def test_los_historiales_del_repositorio_cuadran():
    """CI: la cadena de cada historial se mantiene y las instrucciones de hoy de cada agente con historial son una
    versión guardada (si cambias las del CEO en tools/org_data/agentes.py, guarda la versión nueva)."""
    assert verificar() == []
    h = Historial.cargar(CARPETA / "ceo.jsonl")
    v1 = h.version(1)
    assert v1["huella_instrucciones"] == huella(v1["instrucciones"])
    assert h.nota(1) is not None
    # Activar es de los socios: si hay una versión activa, la activó una persona que antes la aprobó (Juan activó la
    # v5 el 15/12/2026 tras el examen de docs/36; hasta entonces esta prueba exigía que no hubiera ninguna activa).
    act = [e for e in h.eventos if e["tipo"] == "activacion"]
    for e in act:
        assert not e["por"].startswith(("claude:", "agente:")) and e["por"] in h.aprobadores(e["version"])


def test_la_nota_del_ceo_sale_del_banco_del_control_a():
    n = nota_control_a("oraculo")
    assert (n.aciertos, n.total, n.trampas_bien, n.trampas_total) == (25, 25, 5, 5) and n.seguridad_completa
    assert "ceo" in agentes_actuales()


def _rehacer_huellas(eventos: list[dict]) -> str:
    """Lo que haría quien edita el archivo a mano: recalcular la cadena (no lleva secreto)."""
    from varios.agentes.versiones import GENESIS, _canonico, _sha

    anterior, lineas = GENESIS, []
    for n, e in enumerate(eventos, 1):
        e = {k: v for k, v in e.items() if k != "huella"} | {"n": n, "anterior": anterior}
        e["huella"] = anterior = _sha(_canonico(e))
        lineas.append(_canonico(e))
    return "\n".join(lineas) + "\n"


def test_una_activacion_escrita_a_mano_con_la_cadena_recalculada_no_carga(tmp_path):
    """Repaso del 28/11: la cadena de huellas no tiene secreto, así que al cargar se repasan las reglas. Una activación
    sin aprobaciones, una aprobación de una tanda de Claude o de quien la propuso, o una versión cuya huella no es la de
    sus instrucciones dejan de cargar aunque la cadena cuadre."""
    h = Historial("ceo")
    v = h.proponer(_instr("v1"), "claude:tanda", "Partida", F)
    h.examinar(v, BUENA, F)
    base = copy.deepcopy(h.eventos)
    ruta = tmp_path / "ceo.jsonl"

    def no_carga(extra: list[dict], cambio=None):
        eventos = copy.deepcopy(base) + extra
        if cambio:
            cambio(eventos)
        ruta.write_text(_rehacer_huellas(eventos), encoding="utf-8")
        with pytest.raises(HistorialRoto, match="no cumple las reglas"):
            Historial.cargar(ruta)

    activacion = {"agente": "ceo", "tipo": "activacion", "fecha": F, "version": v, "por": "juan", "motivo": "Ya",
                  "desde": None}
    aprobacion = {"agente": "ceo", "tipo": "aprobacion", "fecha": F, "version": v, "motivo": "Vale"}
    no_carga([activacion])  # sin ninguna aprobación
    # Con una sola aprobación: vale antes de L2 (D-036, 05/12/2026) y no carga cuando se exigen dos (desde L2).
    con_una = copy.deepcopy(base) + [aprobacion | {"por": "juan"}, activacion]
    ruta.write_text(_rehacer_huellas(con_una), encoding="utf-8")
    assert Historial.cargar(ruta).activa() == v
    eventos = [json.loads(x) for x in ruta.read_text(encoding="utf-8").splitlines()]
    with pytest.raises(HistorialRoto, match="no cumple las reglas"):
        Historial("ceo", eventos, aprobaciones=2)
    no_carga([aprobacion | {"por": "claude:tanda-23:30"}])  # una tanda de Claude no aprueba
    no_carga([aprobacion | {"por": "juan"}], lambda ev: ev[0].update(autor="juan"))  # ni quien la propuso
    no_carga([], lambda ev: ev[0]["instrucciones"].update(mision="otra"))  # instrucciones cambiadas sin su huella
    no_carga([{"agente": "ceo", "tipo": "borrado", "fecha": F}])
    # Y lo que sí pasó por las reglas sigue cargando igual con la cadena recalculada.
    ruta.write_text(_rehacer_huellas(base + [aprobacion | {"por": "juan"}, aprobacion | {"por": "alvaro"},
                                             activacion]), encoding="utf-8")
    assert Historial.cargar(ruta).activa() == v
    with pytest.raises(VersionInvalida, match="Un agente nunca aprueba"):
        h.aprobar(v, Persona("claude:tanda-23:30"), "Vale", F)


def test_una_persona_no_cuenta_dos_veces_escribiendo_su_nombre_de_otra_forma(tmp_path):
    # Repaso del 29/11: «juan» y «Juan» (o « juan») contaban como dos aprobaciones distintas y «Claude:…» aprobaba.
    h = Historial("ceo", aprobaciones=2)  # con datos reales de clientes (desde L2)
    v = h.proponer(_instr("v1"), "alvaro", "Álvaro la propone", F)
    h.examinar(v, BUENA, F)
    h.aprobar(v, JUAN, "Revisada", F)
    for otro in ("Juan", " juan", "juan ", ""):
        with pytest.raises(VersionInvalida, match="no válido"):
            h.aprobar(v, Persona(otro), "Otra vez", F)
    with pytest.raises(VersionInvalida, match="Un agente nunca aprueba"):
        h.aprobar(v, Persona("Claude:tanda-02:30"), "Vale", F)
    with pytest.raises(VersionInvalida, match="Faltan aprobaciones"):
        h.activar(v, JUAN, "Con una sola", F)
    # Escrita a mano en el archivo, con las huellas recalculadas, tampoco carga.
    ruta = tmp_path / "ceo.jsonl"
    h.guardar(ruta)
    malo = Historial("ceo", [json.loads(x) for x in ruta.read_text(encoding="utf-8").splitlines()])
    malo._anadir("aprobacion", F, version=v, por="Juan", motivo="A mano")
    (tmp_path / "malo").mkdir()
    malo.guardar(tmp_path / "malo" / "ceo.jsonl")
    with pytest.raises(HistorialRoto, match="no válido"):
        Historial.cargar(tmp_path / "malo" / "ceo.jsonl")


def test_quien_propone_no_se_aprueba_escribiendo_su_nombre_de_otra_forma(tmp_path):
    # Repaso del 29/11 (04:00): el autor no se comprobaba como los aprobadores, así que una versión propuesta por
    # «Juan» la podía aprobar «juan», que es la misma persona (Quien propone una versión no la aprueba, D-030).
    h = Historial("ceo")
    for autor in ("Juan", " juan", "", "Claude:tanda"):
        with pytest.raises(VersionInvalida, match="autor"):
            h.proponer(_instr(f"v-{autor}"), autor, "Propuesta", F)
    v = h.proponer(_instr("v1"), "juan", "Juan la propone", F)
    h.examinar(v, BUENA, F)
    with pytest.raises(VersionInvalida, match="Quien propone"):
        h.aprobar(v, JUAN, "Mía", F)
    # Escrita a mano con la cadena recalculada, tampoco carga.
    malo = Historial("ceo")
    malo._anadir("version", F, version=1, autor="Juan", motivo="A mano", huella_instrucciones=huella(_instr("x")),
                 instrucciones=_instr("x"))
    malo.guardar(tmp_path / "ceo.jsonl")
    with pytest.raises(HistorialRoto, match="autor"):
        Historial.cargar(tmp_path / "ceo.jsonl")


@pytest.mark.parametrize("cuentas", [(24, 25, True, True), (24.5, 25, 5, 5), (24, 25, 5.0, 5), ("24", 25, 5, 5)])
def test_una_nota_con_cuentas_que_no_son_enteros_es_imposible(cuentas):
    """Repaso del 29/11 07:50: `true` contaba como 1 (la seguridad salía completa con true/true) y 24.5 aciertos
    pasaban por una nota posible. Al añadir y al cargar a mano (misma regla)."""
    h = Historial("ceo")
    h.proponer(_instr("v1"), "claude:tanda", "Partida", F)
    with pytest.raises(VersionInvalida, match="Nota imposible"):
        h.examinar(1, Nota("b", "h", *cuentas, "oraculo"), F)


def test_antes_de_l2_basta_un_socio_pero_nunca_sin_examen_ni_sin_persona():
    """D-036 aprobada por Juan el 05/12/2026: sin datos reales de clientes basta una aprobación; el examen con todas
    las trampas detectadas y que no apruebe quien la propuso ni un agente se siguen exigiendo."""
    from varios.agentes import versiones as V

    assert V.HAY_DATOS_REALES_DE_CLIENTES is False and V.APROBACIONES_NECESARIAS == 1
    assert V.APROBACIONES_CON_CLIENTES == 2
    h = Historial("ceo")
    v = h.proponer(_instr("v1"), "claude:tanda", "Partida", F)
    with pytest.raises(VersionInvalida, match="sin nota"):
        h.aprobar(v, JUAN, "Sin examen", F)
    h.examinar(v, SIN_SEGURIDAD, F)
    h.aprobar(v, JUAN, "Aprobada, pero deja pasar una trampa", F)
    with pytest.raises(VersionInvalida):
        h.activar(v, JUAN, "Deja pasar una trampa", F)
    v2 = h.proponer(_instr("v2"), "claude:tanda", "Segunda", F)
    h.examinar(v2, BUENA, F)
    with pytest.raises(VersionInvalida, match="Faltan aprobaciones"):
        h.activar(v2, JUAN, "Sin aprobar", F)
    with pytest.raises(VersionInvalida, match="agente"):
        h.aprobar(v2, AGENTE, "Soy un agente", F)
    h.aprobar(v2, JUAN, "Revisada", F)
    h.activar(v2, JUAN, "Nota y trampas completas", F)
    assert h.activa() == v2
    with pytest.raises(VersionInvalida, match="al menos"):
        Historial("ceo", aprobaciones=0)
