import json

from varios.procesos.definiciones import procesos_catalogo, validar, validar_archivo
from varios.procesos.estados import DEFINICIONES


def base():
    return json.loads((DEFINICIONES / "ciclo-encargo.json").read_text(encoding="utf-8"))


def test_ciclo_encargo_valido():
    assert validar_archivo() == []


def test_catalogo_tiene_38_procesos():
    assert procesos_catalogo() == {f"P{i:02d}" for i in range(1, 39)}


def test_detecta_proceso_inexistente_y_tipo():
    d = base()
    d["tareas"][0]["proceso"] = "P99"
    d["tareas"][1]["tipo"] = "magia"
    err = validar(d, procesos_catalogo())
    assert any("P99" in e for e in err) and any("magia" in e for e in err)


def test_detecta_tarea_inalcanzable():
    d = base()
    d["tareas"].append(dict(d["tareas"][0], id="suelta"))
    assert any("inalcanzables" in e for e in validar(d, procesos_catalogo()))


def test_exige_no_reintentar_seguridad():
    d = base()
    d["errores"]["no_reintentar"] = ["permanente"]
    assert any("no reintentables" in e for e in validar(d, procesos_catalogo()))


def test_aprobaciones_declaradas_con_rol():
    d = base()
    aprob = {t["id"]: t.get("aprobacion") for t in d["tareas"]}
    assert aprob["aprobar"]["rol"] and "alto" in aprob["aprobar"]["si_riesgo"]


def test_ninguna_tarea_reintenta_lo_no_reintentable():
    # Repaso del 29/11: `no_reintentar` global no servía si una tarea ponía «autorizacion» en su `reintentar_solo`.
    d = base()
    d["tareas"][0]["reintentar_solo"] = ["transitorio", "autorizacion"]
    d["tareas"][1]["reintentar_solo"] = ["Transitorio"]
    err = validar(d, procesos_catalogo())
    assert any("alta: reintentar_solo" in e and "autorizacion" in e for e in err)
    assert any("clasificar: reintentar_solo" in e for e in err)


def test_aprobacion_con_riesgo_desconocido_y_numeros_que_no_son_numeros():
    d = base()
    planificar = next(t for t in d["tareas"] if t["id"] == "planificar")
    planificar["aprobacion"]["si_riesgo"] = ["Alto"]
    d["tareas"][0]["timeout_s"] = True
    err = validar(d, procesos_catalogo())
    assert any("planificar: aprobación con riesgos" in e for e in err)
    assert any("alta: timeout_s" in e for e in err)


def test_apertura_siniestro_valida_y_con_los_pasos_del_control_b():
    # P1: el proceso de referencia tiene su definición; los pasos son los del Control B (docs/10, docs/39).
    from varios.procesos.definiciones import cargar_definicion

    d = cargar_definicion("apertura-siniestro")
    assert [t["id"] for t in d["tareas"]] == ["leer", "extraer", "reglas", "revisar", "abrir", "registrar"]
    assert next(t for t in d["tareas"] if t["id"] == "abrir")["aprobacion"]["si_riesgo"] == ["bajo", "medio", "alto",
                                                                                               "critico"]
