"""N3d: lo que otra persona u otra oficina cambia en la API llega a la oficina con quién, de qué a qué y por qué.

Dos personas del mismo cliente («dos oficinas»): una lleva el encargo y su pieza; la otra los bloquea. La lista de
encargos tiene que decir, a la primera, quién lo cambió y su motivo (con su nombre, sin su correo), y nada se aprueba
solo. Datos inventados. La parte de la oficina (`oficina/api.js`) se probó con dos navegadores (Registro de docs/21).
"""

from .test_api_oficina import api, gente, h  # noqa: F401 (fixtures)


def _en_ejecucion(api, quien):  # noqa: F811
    enc = api.post("/encargos", json={"titulo": "Informe semanal (inventado)", "riesgo": "medio"}, headers=h(quien))
    enc = enc.json()
    for a in ("EN_CLASIFICACION", "PLANIFICADO", "EN_EJECUCION"):
        r = api.post(f"/encargos/{enc['id']}/estado", json={"a": a, "motivo": a}, headers=h(quien))
        assert r.status_code == 200
    t = api.post(f"/encargos/{enc['id']}/tareas", headers=h(quien),
                 json={"titulo": "Pieza de datos (inventada)", "responsable": "agente"}).json()
    assert api.post(f"/tareas/{t['id']}/estado", json={"a": "running", "motivo": "Empieza"},
                    headers=h(quien)).status_code == 200
    return enc, t


def _de_la_lista(api, quien, encargo_id):  # noqa: F811
    return next(e for e in api.get("/encargos", headers=h(quien)).json() if e["id"] == encargo_id)


def test_la_otra_oficina_ve_quien_bloqueo_y_por_que(api, gente):  # noqa: F811
    autor, otra = gente["autor"], gente["aprobador"]
    enc, t = _en_ejecucion(api, autor)
    # Antes del cambio, el último cambio es del propio autor.
    e = _de_la_lista(api, autor, enc["id"])
    assert e["ultimo_cambio"]["actor"] == str(autor[0]) and e["ultimo_cambio"]["a"] == "EN_EJECUCION"
    assert e["tareas"][0]["ultimo_cambio"]["a"] == "running"
    # Desde «otra oficina», otra persona bloquea la pieza y el encargo.
    r = api.post(f"/tareas/{t['id']}/estado", json={"a": "blocked", "motivo": "Falta la póliza (inventada)"},
                 headers=h(otra))
    assert r.status_code == 200
    r = api.post(f"/encargos/{enc['id']}/estado", json={"a": "BLOQUEADO", "motivo": "Esperando al cliente"},
                 headers=h(otra))
    assert r.status_code == 200
    e = _de_la_lista(api, autor, enc["id"])
    assert e["estado"] == "BLOQUEADO"
    uc = e["ultimo_cambio"]
    assert uc == {"actor": str(otra[0]), "nombre": "aprobador (inventado)", "de": "EN_EJECUCION", "a": "BLOQUEADO",
                  "motivo": "Esperando al cliente", "momento": uc["momento"]} and uc["momento"]
    tuc = e["tareas"][0]["ultimo_cambio"]
    assert e["tareas"][0]["estado"] == "blocked"
    assert (tuc["actor"], tuc["de"], tuc["a"], tuc["motivo"]) == (str(otra[0]), "running", "blocked",
                                                                 "Falta la póliza (inventada)")
    # Nunca el correo de quien lo cambió.
    assert "@" not in str(e["ultimo_cambio"]) and "@" not in str(e["tareas"])


def test_nada_se_aprueba_solo(api, gente):  # noqa: F811
    autor, otra = gente["autor"], gente["aprobador"]
    enc, _ = _en_ejecucion(api, autor)
    api.post(f"/encargos/{enc['id']}/estado", json={"a": "BLOQUEADO", "motivo": "Parado"}, headers=h(otra))
    for quien in (autor, otra):
        _de_la_lista(api, quien, enc["id"])  # leer, como hacen las dos oficinas cada minuto
    e = _de_la_lista(api, autor, enc["id"])
    assert e["estado"] == "BLOQUEADO" and e["aprobacion"] is None
    acciones = {ev["accion"] for ev in api.get(f"/encargos/{enc['id']}/auditoria", headers=h(autor)).json()}
    assert not acciones & {"aprobacion_pedida", "aprobacion_decidida"}
    # Salir del bloqueo lo hace una persona con su motivo, y queda dicho quién fue.
    r = api.post(f"/encargos/{enc['id']}/estado", json={"a": "EN_EJECUCION", "motivo": "Reanudo: ya está la póliza"},
                 headers=h(autor))
    assert r.status_code == 200
    uc = _de_la_lista(api, otra, enc["id"])["ultimo_cambio"]
    assert (uc["actor"], uc["a"], uc["motivo"]) == (str(autor[0]), "EN_EJECUCION", "Reanudo: ya está la póliza")


def test_lo_de_otro_cliente_no_aparece(api, gente):  # noqa: F811
    enc, _ = _en_ejecucion(api, gente["autor"])
    assert all(e["id"] != enc["id"] for e in api.get("/encargos", headers=h(gente["b"])).json())
