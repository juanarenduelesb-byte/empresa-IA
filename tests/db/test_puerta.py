"""P3 (S6a, D-056 propuesta): puerta de herramientas con lista cerrada por cliente y por tarea. Todo uso, también lo
bloqueado, queda en `uso_herramienta` y en la auditoría. PostgreSQL real; Atalaya y el señuelo son inventados."""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from varios.db.puerta import Puerta
from varios.db.repositorio import Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.procesos.motor import Identidad
from varios.procesos.reintentos import ErrorClasificado

DOC = str(uuid.uuid4())
PARTE = {"poliza_numero": "POL-INVENTADA-1", "fecha_siniestro": "2027-01-10", "descripcion": "Agua en la cocina"}


def _quien(cliente, usuario, persona=False):
    return Identidad(usuario=str(usuario), tenant=str(cliente), roles=frozenset({"aprobador"}), persona=persona)


@pytest.fixture()
def permisos(motor_admin, dos_clientes):
    """A (Atalaya) tiene las tres capacidades; B (el señuelo), solo leer. Los pone el administrador."""
    lista = {"A": ("documento.leer", "modelo.extraer_hechos", "aseguradora.abrir_parte"), "B": ("documento.leer",)}
    with motor_admin.begin() as c:
        for letra, caps in lista.items():
            for cap in caps:
                c.execute(text("INSERT INTO permiso_capacidad (id, cliente_id, capacidad) VALUES (:i, :c, :p)"),
                          {"i": uuid.uuid4(), "c": dos_clientes[letra][0], "p": cap})
    return dos_clientes


def _tarea(engine, cliente, usuario, paso, en_marcha=True):
    with sesion_de_cliente(engine, cliente) as s:
        repo = Repositorio(s, _quien(cliente, usuario, persona=True))
        sol = repo.crear_solicitud(usuario, "Siniestro inventado para la puerta")
        for a in ("EN_CLASIFICACION", "PLANIFICADO", "EN_EJECUCION"):
            repo.mover_solicitud(sol.id, a, a)
        _, tareas = repo.crear_plan(sol.id)
        t = next(x for x in tareas if x.titulo.startswith(f"{paso}:"))
        for anterior in tareas[:tareas.index(t)]:  # los pasos anteriores, hechos (la puerta lo exige)
            repo.mover_tarea(anterior.id, "running", "Empieza")
            repo.mover_tarea(anterior.id, "succeeded", "Hecho")
        if en_marcha:
            repo.mover_tarea(t.id, "running", "Empieza")
        return t.id


def _usar(engine, cliente, usuario, tarea_id, cap, params, **kw):
    with sesion_de_cliente(engine, cliente) as s:
        return Puerta(Repositorio(s, _quien(cliente, usuario)), **kw).usar(tarea_id, cap, params)


def _usos(engine, cliente):
    with sesion_de_cliente(engine, cliente) as s:
        return [dict(f) for f in s.execute(text(
            "SELECT herramienta, tarea_id, autorizado, requiere_aprobacion, resultado, parametros "
            "FROM uso_herramienta ORDER BY creado_en")).mappings()]


def test_lo_permitido_se_ejecuta_y_queda_escrito(motor_app, permisos):
    ca, ua = permisos["A"]
    tid = _tarea(motor_app, ca, ua, "leer")
    uso = _usar(motor_app, ca, ua, tid, "documento.leer", {"documento_id": DOC})
    assert uso.resultado == "ok" and uso.salida["simulada"] is True
    [u] = _usos(motor_app, ca)
    assert (u["herramienta"], u["tarea_id"], u["autorizado"], u["resultado"]) == ("documento.leer", tid, True, "ok")
    with sesion_de_cliente(motor_app, ca) as s:
        assert s.execute(text("SELECT despues FROM evento_auditoria WHERE accion = 'herramienta' AND objeto = :o"),
                         {"o": f"uso:{uso.uso_id}"}).scalar() == "ok"


@pytest.mark.parametrize(("paso", "cap", "params", "motivo"), [
    ("leer", "aseguradora.abrir_parte", PARTE, "no pide esta capacidad"),     # lista cerrada por tarea
    ("leer", "correo.enviar", {"a": "x@y.invalid"}, "fuera del catálogo"),     # no existe
    ("leer", "documento.leer", {"documento_id": "no-es-un-uuid"}, "Parámetros"),
    ("leer", "documento.leer", {"documento_id": DOC, "ruta": "/etc/passwd"}, "Sobran"),
    ("revisar", "documento.leer", {"documento_id": DOC}, "no pide"),          # paso humano: ninguna capacidad
])
def test_lo_que_no_esta_en_la_lista_se_bloquea_y_se_audita(motor_app, permisos, paso, cap, params, motivo):
    ca, ua = permisos["A"]
    tid = _tarea(motor_app, ca, ua, paso)
    uso = _usar(motor_app, ca, ua, tid, cap, params)
    assert uso.resultado == "bloqueado" and motivo in uso.motivo
    [u] = _usos(motor_app, ca)  # escrito aunque se bloqueó: la transacción no se deshace
    assert (u["autorizado"], u["resultado"]) == (False, "bloqueado")
    if cap == "correo.enviar":
        assert u["parametros"] == {"a": "[redactado]"}  # de lo desconocido no se guarda nada


def test_el_cliente_sin_permiso_no_la_usa_aunque_el_paso_la_pida(motor_app, permisos):
    cb, ub = permisos["B"]
    tid = _tarea(motor_app, cb, ub, "extraer")
    uso = _usar(motor_app, cb, ub, tid, "modelo.extraer_hechos", {"texto": "Se me ha roto el cristal"})
    assert uso.resultado == "bloqueado" and "no tiene permitida" in uso.motivo


def test_el_senuelo_no_usa_las_tareas_de_atalaya_ni_ve_sus_usos(motor_app, permisos):
    (ca, ua), (cb, ub) = permisos["A"], permisos["B"]
    tid = _tarea(motor_app, ca, ua, "leer")
    assert _usar(motor_app, ca, ua, tid, "documento.leer", {"documento_id": DOC}).resultado == "ok"
    uso = _usar(motor_app, cb, ub, tid, "documento.leer", {"documento_id": DOC})
    assert uso.resultado == "bloqueado" and uso.motivo == "Tarea no encontrada"
    usos_b = _usos(motor_app, cb)
    assert len(usos_b) == 1 and usos_b[0]["tarea_id"] is None  # el intento queda en el señuelo, sin tocar a Atalaya
    assert len(_usos(motor_app, ca)) == 1


def test_lo_que_necesita_aprobacion_no_se_ejecuta(motor_app, permisos):
    ca, ua = permisos["A"]
    tid = _tarea(motor_app, ca, ua, "abrir")
    llamadas = []
    uso = _usar(motor_app, ca, ua, tid, "aseguradora.abrir_parte", PARTE,
                implementaciones={"aseguradora.abrir_parte": lambda p: llamadas.append(p) or {}})
    assert uso.resultado == "pendiente" and llamadas == []
    [u] = _usos(motor_app, ca)
    assert u["requiere_aprobacion"] is True and u["parametros"]["descripcion"] == "[redactado]"


def test_redacta_el_texto_y_una_tarea_parada_no_usa_nada(motor_app, permisos):
    ca, ua = permisos["A"]
    tid = _tarea(motor_app, ca, ua, "extraer")
    uso = _usar(motor_app, ca, ua, tid, "modelo.extraer_hechos", {"texto": "Lucía García, póliza 1"})
    assert uso.resultado == "ok"
    assert _usos(motor_app, ca)[0]["parametros"] == {"texto": "[redactado]"}
    quieta = _tarea(motor_app, ca, ua, "leer", en_marcha=False)
    assert "no en marcha" in _usar(motor_app, ca, ua, quieta, "documento.leer", {"documento_id": DOC}).motivo


def test_los_fallos_de_la_capacidad_salen_clasificados(motor_app, permisos):
    ca, ua = permisos["A"]
    tid = _tarea(motor_app, ca, ua, "leer")

    def transitorio(_p):
        raise ErrorClasificado("transitorio", "buzón inventado caído")

    def roto(_p):
        raise KeyError("detalle interno")

    uso = _usar(motor_app, ca, ua, tid, "documento.leer", {"documento_id": DOC},
                implementaciones={"documento.leer": transitorio})
    assert (uso.resultado, uso.error.tipo) == ("error", "transitorio")
    uso = _usar(motor_app, ca, ua, tid, "documento.leer", {"documento_id": DOC},
                implementaciones={"documento.leer": roto})
    assert (uso.resultado, uso.error.tipo) == ("error", "permanente") and "interno" not in uso.motivo


def test_el_permiso_se_revalida_en_cada_llamada_y_la_aplicacion_no_se_lo_da(motor_app, motor_admin, permisos):
    ca, ua = permisos["A"]
    tid = _tarea(motor_app, ca, ua, "leer")
    assert _usar(motor_app, ca, ua, tid, "documento.leer", {"documento_id": DOC}).resultado == "ok"
    with motor_admin.begin() as c:
        c.execute(text("UPDATE permiso_capacidad SET activo = false WHERE cliente_id = :c"), {"c": ca})
    assert _usar(motor_app, ca, ua, tid, "documento.leer", {"documento_id": DOC}).resultado == "bloqueado"
    with pytest.raises(DBAPIError, match="permission denied"), sesion_de_cliente(motor_app, ca) as s:
        s.execute(text("INSERT INTO permiso_capacidad (id, cliente_id, capacidad) VALUES (:i, :c, 'correo.enviar')"),
                  {"i": uuid.uuid4(), "c": ca})


def test_cada_cliente_solo_ve_sus_permisos(motor_app, permisos):
    for letra, n in (("A", 3), ("B", 1)):
        cid = permisos[letra][0]
        with sesion_de_cliente(motor_app, cid) as s:
            filas = s.execute(text("SELECT cliente_id FROM permiso_capacidad")).scalars().all()
            assert len(filas) == n and set(filas) == {cid}


# --- Repaso del 19/12 (revisión independiente de P1 a P3) ---------------------------------------------------------


def test_sin_pasos_anteriores_hechos_ni_encargo_trabajando_no_se_usa_nada(motor_app, permisos):
    ca, ua = permisos["A"]
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, _quien(ca, ua, persona=True))
        sol = repo.crear_solicitud(ua, "Siniestro inventado")
        for a in ("EN_CLASIFICACION", "PLANIFICADO", "EN_EJECUCION"):
            repo.mover_solicitud(sol.id, a, a)
        _, tareas = repo.crear_plan(sol.id)
        repo.mover_tarea(tareas[1].id, "running", "Se adelanta")  # extraer, con leer todavía en cola
        sid, extraer, leer = sol.id, tareas[1].id, tareas[0].id
    uso = _usar(motor_app, ca, ua, extraer, "modelo.extraer_hechos", {"texto": "Agua en la cocina"})
    assert uso.resultado == "bloqueado" and "anteriores" in uso.motivo
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, _quien(ca, ua, persona=True))
        repo.mover_tarea(leer, "running", "Lee")
        repo.mover_tarea(leer, "succeeded", "Leído")
        repo.mover_tarea(extraer, "succeeded", "Hecho")
        repo.mover_solicitud(sid, "EN_QA", "A QA")
    uso = _usar(motor_app, ca, ua, leer, "documento.leer", {"documento_id": DOC})
    assert uso.resultado == "bloqueado"  # la tarea ya no está en marcha y el encargo está en QA


def test_una_tarea_suelta_no_tiene_capacidades(motor_app, permisos):
    ca, ua = permisos["A"]
    with sesion_de_cliente(motor_app, ca) as s:
        repo = Repositorio(s, _quien(ca, ua, persona=True))
        sol = repo.crear_solicitud(ua, "Encargo sin plan")
        for a in ("EN_CLASIFICACION", "PLANIFICADO", "EN_EJECUCION"):
            repo.mover_solicitud(sol.id, a, a)
        t, _ = repo.crear_tarea(sol.id, "leer: a mano", "persona", "leer")  # clave parecida, sin plan
        repo.mover_tarea(t.id, "running", "Empieza")
        tid = t.id
    uso = _usar(motor_app, ca, ua, tid, "documento.leer", {"documento_id": DOC})
    assert uso.resultado == "bloqueado" and "no es de un plan" in uso.motivo



# --- Repaso del 20/12: puntos que el repaso de las 21:45 dejó «para P5» y P5 no recogió -------------------------------

def test_un_identificador_que_no_es_uuid_se_bloquea_y_queda_escrito(motor_app, permisos):
    """Antes la consulta fallaba, la transacción se deshacía y el intento no quedaba en ningún sitio."""
    ca, ua = permisos["A"]
    uso = _usar(motor_app, ca, ua, "no-es-un-uuid", "documento.leer", {"documento_id": DOC})
    assert uso.resultado == "bloqueado" and uso.motivo == "Tarea no encontrada"
    [u] = _usos(motor_app, ca)
    assert (u["tarea_id"], u["autorizado"], u["resultado"]) == (None, False, "bloqueado")


def test_lo_pendiente_de_aprobacion_no_cuenta_como_autorizado(motor_app, permisos):
    ca, ua = permisos["A"]
    tid = _tarea(motor_app, ca, ua, "abrir")
    assert _usar(motor_app, ca, ua, tid, "aseguradora.abrir_parte", PARTE).resultado == "pendiente"
    [u] = _usos(motor_app, ca)
    assert (u["resultado"], u["autorizado"]) == ("pendiente", False)


def test_si_la_definicion_cambio_despues_del_plan_no_se_usa_ninguna_capacidad(motor_app, permisos, monkeypatch):
    """La puerta leía la definición vigente: un paso que pasara a pedir otra capacidad la habría dejado usar en un plan
    creado con la versión anterior."""
    import varios.db.puerta as puerta

    ca, ua = permisos["A"]
    tid = _tarea(motor_app, ca, ua, "leer")
    original = puerta.cargar_definicion
    monkeypatch.setattr(puerta, "cargar_definicion", lambda n: {**original(n), "version": "9.9.9-inventada"})
    llamadas = []
    uso = _usar(motor_app, ca, ua, tid, "documento.leer", {"documento_id": DOC},
                implementaciones={"documento.leer": lambda p: llamadas.append(p) or {}})
    assert uso.resultado == "bloqueado" and "definición del proceso cambió" in uso.motivo and llamadas == []
    [u] = _usos(motor_app, ca)
    assert (u["autorizado"], u["resultado"]) == (False, "bloqueado")


def test_el_orden_de_los_pasos_queda_en_la_auditoria_y_el_senuelo_no_lo_ve(motor_app, permisos):
    (ca, ua), (cb, _) = permisos["A"], permisos["B"]
    tid = _tarea(motor_app, ca, ua, "leer", en_marcha=False)
    with sesion_de_cliente(motor_app, ca) as s:
        sol = s.execute(text("SELECT solicitud_id FROM tarea WHERE id = :t"), {"t": tid}).scalar()
        dep = s.execute(text("SELECT datos->'depende_de' FROM evento_auditoria WHERE accion = 'plan_alta' "
                             "AND datos->>'solicitud' = :s"), {"s": str(sol)}).scalar()
    assert dep["leer"] == [] and dep["abrir"] == ["revisar"] and dep["registrar"] == ["abrir"]
    with sesion_de_cliente(motor_app, cb) as s:
        assert s.execute(text("SELECT count(*) FROM evento_auditoria WHERE accion = 'plan_alta' "
                              "AND datos->>'solicitud' = :s"), {"s": str(sol)}).scalar() == 0


# --- Repaso del 20/12 (02:15): el arreglo de la versión del plan, repasado ------------------------------------------

def test_si_la_definicion_cambio_sin_subir_la_version_tampoco_se_usa(motor_app, permisos, monkeypatch):
    """La comprobación de las 01:40 solo miraba `version`: un paso que pasara a pedir otra capacidad sin subir la
    versión la habría dejado usar en un plan creado antes. Ahora el plan guarda la huella de la definición."""
    import varios.db.puerta as puerta

    ca, ua = permisos["A"]
    tid = _tarea(motor_app, ca, ua, "leer")
    original = puerta.cargar_definicion

    def cambiada(nombre):
        d = original(nombre)
        return {**d, "tareas": [{**t, "capacidades": [*t.get("capacidades", []), "aseguradora.abrir_parte"]}
                                if t["id"] == "leer" else t for t in d["tareas"]]}

    monkeypatch.setattr(puerta, "cargar_definicion", cambiada)
    llamadas = []
    uso = _usar(motor_app, ca, ua, tid, "aseguradora.abrir_parte", PARTE,
                implementaciones={"aseguradora.abrir_parte": lambda p: llamadas.append(p) or {}})
    assert uso.resultado == "bloqueado" and "definición del proceso cambió" in uso.motivo and llamadas == []
    with sesion_de_cliente(motor_app, ca) as s:  # tampoco queda pedida una aprobación
        assert s.execute(text("SELECT count(*) FROM aprobacion WHERE tarea_id = :t"), {"t": tid}).scalar() == 0


def test_si_la_definicion_del_plan_ya_no_carga_se_bloquea_y_queda_escrito(motor_app, permisos, monkeypatch):
    """Antes la excepción de `cargar_definicion` salía de la puerta, se deshacía la transacción y el intento no quedaba
    en `uso_herramienta` (el mismo hueco que el del identificador que no es UUID)."""
    import varios.db.puerta as puerta
    from varios.procesos.definiciones import DefinicionNoValida

    ca, ua = permisos["A"]
    tid = _tarea(motor_app, ca, ua, "leer")

    def rota(nombre):
        raise DefinicionNoValida(f"{nombre}: inventada para la prueba")

    monkeypatch.setattr(puerta, "cargar_definicion", rota)
    uso = _usar(motor_app, ca, ua, tid, "documento.leer", {"documento_id": DOC})
    assert uso.resultado == "bloqueado" and "no se puede cargar" in uso.motivo
    [u] = _usos(motor_app, ca)
    assert (u["tarea_id"], u["autorizado"], u["resultado"]) == (tid, False, "bloqueado")
