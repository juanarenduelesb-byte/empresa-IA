import json

from varios.procesos.estados import DEFINICIONES, cargar


def test_carga_coincide_con_el_json():
    m = cargar()
    datos = json.loads((DEFINICIONES / "encargo.json").read_text(encoding="utf-8"))
    for t in datos["transiciones"]:
        for a in t["a"]:
            assert m.permitida(t["de"], a)


def test_finales_sin_salida_salvo_reabrir():
    m = cargar()
    for f in m.finales:
        assert m.siguientes(f) <= {"REABIERTO"}


def test_todo_estado_no_final_tiene_salida():
    m = cargar()
    for e in m.estados - m.finales:
        assert m.siguientes(e), e


def test_transicion_no_declarada_no_permitida():
    m = cargar()
    assert not m.permitida("RECIBIDO", "ENTREGADO")
    assert not m.permitida("EN_EJECUCION", "CERRADO")


def test_inicial_o_final_no_declarado_no_carga(tmp_path):
    # Repaso del 29/11: un `inicial` o un final mal escrito cargaba sin error.
    import pytest

    from varios.procesos.estados import cargar_objeto

    datos = json.loads((DEFINICIONES / "encargo.json").read_text(encoding="utf-8"))
    for campo, valor in (("inicial", "RECIBIDA"), ("finales", ["CERRADO", "CERADO"])):
        malo = dict(datos, **{campo: valor})
        (tmp_path / "encargo.json").write_text(json.dumps(malo), encoding="utf-8")
        with pytest.raises(ValueError, match="no declarado"):
            cargar("encargo", tmp_path)
    objetos = json.loads((DEFINICIONES / "objetos.json").read_text(encoding="utf-8"))
    next(o for o in objetos["objetos"] if o["id"] == "tarea")["inicial"] = "queue"
    (tmp_path / "objetos.json").write_text(json.dumps(objetos), encoding="utf-8")
    with pytest.raises(ValueError, match="inicial no declarado"):
        cargar_objeto("tarea", tmp_path)
