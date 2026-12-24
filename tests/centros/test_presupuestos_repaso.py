"""Repaso crítico de Presupuestos (22/12/2026): lo que se encontró después de B5, cada cosa con su prueba.

1. Con más de 2.000 presupuestos, la lista se cortaba y con ella los recuentos, el seguimiento y «Cómo van»: había
   presupuestos esperando respuesta que no salían en ningún sitio.
2. Retención de IRPF a un particular, que no está obligado a retener (RD 439/2007, art. 76.1; copia en
   `servicios/empresas-y-autonomos/presupuestos/normativa.md`).
3. Una comunidad de vecinos o una asociación también son consumidores (RDLeg 1/2007, art. 3.1): las opciones decían
   «particular» y la demo presentaba a la comunidad como empresa, sin su información de desistimiento.
"""

from datetime import date, datetime

import pytest
from centros import db, demo
from centros import presupuestos as pr
from centros import presupuestos_seguimiento as seg

HOY = date.fromisoformat("2027-01-11")
AHORA = datetime.fromisoformat("2027-01-11T09:00")


@pytest.fixture
def conn():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "autonomo", hoy=HOY)
    pr.guardar_datos(c, "Ejemplo Instalaciones", "00000000T", "Calle Inventada 1, Ciudad Demo", "600000100")
    yield c
    c.close()


def test_con_miles_de_presupuestos_no_se_pierde_ninguno(conn):
    with db.transaccion(conn):
        conn.executemany("INSERT INTO pres (cliente_id, titulo, persona_id, creado, cambiado)"
                         " VALUES (1, 'Uno', 1, ?, ?)", [("2026-01-01T09:00:00",) * 2] * 2100)
        # El más antiguo de todos, presentado y sin respuesta: era el primero en desaparecer.
        viejo = pr.crear(conn, 1, {"titulo": "Viejo", "contrato": "empresa"}, 1, AHORA)
        pr.anadir_linea(conn, viejo, {"descripcion": "x", "cantidad_mil": 1000, "precio_cent": 100}, AHORA)
        pr.presentar(conn, viejo, 1, AHORA)
        conn.execute("UPDATE pres SET cambiado = '2020-01-01T00:00:00' WHERE id = ?", (viejo,))
    assert pr.recuento(conn, HOY) == {"borrador": 2100, "presentado": 1, "caducado": 0, "aceptado": 0, "rechazado": 0}
    assert [p["titulo"] for p in seg.vista(conn, HOY)["esperan"]] == ["Viejo"]
    assert seg.como_van(conn, HOY, HOY, HOY)["presentados"] == 1
    assert len(pr.lista(conn, HOY, limite=500)) == 500
    # Con filtro, el límite cuenta los que salen, no los que se miran.
    assert [p["titulo"] for p in pr.lista(conn, HOY, "presentado", limite=500)] == ["Viejo"]


@pytest.mark.parametrize("contrato, retencion, avisa", [("fuera", 1500, True), ("local", 700, True),
                                                        ("empresa", 1500, False), ("fuera", 0, False)])
def test_avisa_de_la_retencion_a_un_particular_sin_impedirla(conn, contrato, retencion, avisa):
    pid = pr.crear(conn, 1, {"titulo": "Uno", "contrato": contrato, "retencion_bp": retencion}, 1, AHORA)
    pr.anadir_linea(conn, pid, {"descripcion": "x", "cantidad_mil": 1000, "precio_cent": 100}, AHORA)
    assert pr.ver(conn, pid, HOY)["aviso_retencion"] is avisa
    assert pr.presentar(conn, pid, 1, AHORA)


def test_una_comunidad_de_vecinos_tambien_puede_desistir():
    assert all("particular" not in v.lower() for v in pr.CONTRATOS.values())
    assert [k for k, v in pr.CONTRATOS.items() if "consumidor" not in v] == ["empresa"]
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "autonomo", ahora=AHORA)
    docs = [f[0] for f in c.execute("SELECT documento FROM pres_version WHERE documento LIKE '%Comunidad de Prop%'")]
    assert len(docs) == 2 and all("DERECHO DE DESISTIMIENTO" in d for d in docs)
