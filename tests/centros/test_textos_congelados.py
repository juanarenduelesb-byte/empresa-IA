"""Repaso del 22/12/2026: los documentos ya entregados se siguen reconociendo.

Presupuestos (autónomo, Reformas y Taller) comprueban un documento volviéndolo a componer con lo guardado. Tiene dos
peligros, los dos encontrados en el repaso:

1. **Cambiar la redacción** (por ejemplo, cuando el abogado la mire, o la del anexo I del RDLeg 1/2007 el 25/01/2027)
   haría que todo lo firmado antes saliera como «no coincide», y sin PDF. Las huellas de aquí son de textos compuestos
   el 22/12/2026. **Si esta prueba falla, no cambies la huella:** deja la redacción anterior para los documentos que ya
   la llevan (en `presupuestos.py`, mirando `d["plantilla"]`) y añade aquí la huella de la nueva.
2. **Cambiar el nombre de una persona del equipo** hacía lo mismo en Reformas y en Taller.
"""

from datetime import datetime

import pytest
from centros import db, demo, gestion, presupuesto_obra, presupuesto_taller
from centros import presupuestos as pr
from centros import presupuestos_firma as pf
from centros.consentimientos import entre, huella

AHORA = datetime.fromisoformat("2027-01-11T09:00")


# --- 1. La redacción ---

def _autonomo(contrato: str, version: int = 1) -> tuple[dict, list[dict]]:
    base = {"unidad": "ud", "partida_id": None, "elegida": None}
    lineas = [{**base, "numero": 1, "descripcion": "Cuadro", "cantidad_mil": 1500, "precio_cent": 40000,
               "descuento_bp": 1000, "iva_bp": 2100, "opcional": False, "importe_cent": 54000},
              {**base, "numero": 2, "descripcion": "Clase", "cantidad_mil": 1000, "precio_cent": 5000,
               "descuento_bp": 0, "iva_bp": 0, "opcional": False, "importe_cent": 5000},
              {**base, "numero": 3, "descripcion": "Plano", "cantidad_mil": 1000, "precio_cent": 6000,
               "descuento_bp": 0, "iva_bp": 1000, "opcional": True, "importe_cent": 6000, "elegida": 1},
              {**base, "numero": 4, "descripcion": "Foto", "cantidad_mil": 1000, "precio_cent": 700,
               "descuento_bp": 0, "iva_bp": 2100, "opcional": True, "importe_cent": 700, "elegida": 0}]
    d = {"numero": "P-2027-0001", "version": version, "titulo": "Cuadro eléctrico", "lugar": "Calle Inventada 3",
         "emisor": {"nombre": "Ejemplo", "nif": "00000000T", "direccion": "Calle Inventada 1", "telefono": "600000100",
                    "correo": "hola@ejemplo.invalid"},
         "cliente": {"nombre": "Ana Inventada", "nif": "11111111H", "direccion": "Calle Inventada 2"},
         "descuento_bp": 500, "retencion_bp": 1500, "validez_dias": 30, "condiciones":
         "La mitad al empezar\nY el resto", "contrato": contrato,
         "sin_iva_motivo": "Exento, por ejemplo", "plantilla": 1,
         "totales": pr.totales(lineas[:2], 500, 1500), "presentado_en": "2027-01-11T09:00:00",
         "valido_hasta": "2027-02-10"}
    return d, lineas


def _aceptacion(contrato: str, medio: str, empezar: int | None) -> str:
    d, lineas = _autonomo(contrato, 2)
    return pf.componer_aceptacion(d, lineas, {
        "documento_sha256": "a" * 64, "firmante_nombre": "Luis Inventado", "firmante_autorizado": 1,
        "decidido_en": "2027-01-12T10:30:00", "aceptado_medio": medio, "empezar_antes": empezar})


OBRA = {"empresa_nombre": "Obras Ejemplo", "empresa_nif": "00000000T", "empresa_domicilio": "Calle Inventada 1",
        "numero": "PO-2027-0001", "obra_numero": "OB-2027-0001", "cliente_nombre": "Ana Inventada",
        "cliente_nif": "11111111H", "obra_nombre": "Baño", "obra_lugar": "Calle Inventada 2", "tipo_iva_bp": 1000,
        "base_cent": 20000, "cuota_cent": 2000, "total_cent": 22000, "iva_motivo": "Vivienda de más de dos años",
        "validez_dias": 30, "valido_hasta": "2027-02-10", "presentado_en": "2027-01-11T09:00:00",
        "documento_sha256": "a" * 64}
CAPITULOS = [{"numero": n, "nombre": nombre, "base_cent": 10000, "lineas": [
    {"numero": 1, "codigo": "D01", "descripcion": "Trabajo", "mediciones": [], "cantidad_mil": 2000, "unidad": "m2",
     "precio_cent": 5000, "importe_cent": 10000}]} for n, nombre in ((1, "Demolición"), (2, "Alicatado"))]
TALLER = {"taller_nombre": "Taller Ejemplo", "taller_nif": "00000000T", "taller_domicilio": "Calle Inventada 1",
          "numero": "PT-2027-0001", "orden_numero": "OR-2027-0001", "cliente_nombre": "Ana Inventada",
          "cliente_domicilio": "Calle Inventada 2", "marca": "Marca", "modelo": "Modelo", "matricula": "0000 BBB",
          "km": 90000, "total_cent": 12100, "tipo_iva_bp": 2100, "entrega_dias_habiles": 2, "validez_dias_habiles": 12,
          "valido_hasta": "2027-01-27", "presentado_en": "2027-01-11T09:00:00", "documento_sha256": "a" * 64}

TEXTOS = {
    **{f"autonomo {c}": lambda c=c: pr.componer(*_autonomo(c)) for c in pr.CONTRATOS},
    "autonomo versión 2": lambda: pr.componer(*_autonomo("empresa", 2)),
    "aceptar firma, sin plazo": lambda: _aceptacion("empresa", "firma", None),
    "aceptar firma, empieza ya": lambda: _aceptacion("fuera", "firma", 1),
    "aceptar firma, espera": lambda: _aceptacion("fuera", "firma", 0),
    "aceptar papel, empieza ya": lambda: _aceptacion("visita", "papel", 1),
    "obra": lambda: presupuesto_obra.componer_presupuesto(OBRA, CAPITULOS, "Marta Inventada"),
    "obra, aceptar": lambda: presupuesto_obra.componer_aceptacion(
        OBRA, CAPITULOS, {1}, "Ana Inventada", True, "2027-01-12T10:30:00", 10000, 11000),
    "taller": lambda: presupuesto_taller.componer_presupuesto(TALLER, [], "Marta Inventada"),
    "taller, aceptar": lambda: presupuesto_taller.componer_aceptacion(
        TALLER, "Ana Inventada", True, "2027-01-12T10:30:00", "2027-01-14", [], None),
}
HUELLAS = {
    "autonomo empresa": "54fa9d7767628dbbafe480a18a2d34353af5fa43c545c443e4edfe499f02bfc0",
    "autonomo local": "54fa9d7767628dbbafe480a18a2d34353af5fa43c545c443e4edfe499f02bfc0",
    "autonomo fuera": "9aec1b5d76f0790f04f9905ee4c93bda6be0c6d0808fcbd975c4250fe1d12b35",
    "autonomo visita": "2d169b7d526ff3797fa001f6d44a377b3c7393209f14dec1beb6859ad4e811d6",
    "autonomo distancia": "9aec1b5d76f0790f04f9905ee4c93bda6be0c6d0808fcbd975c4250fe1d12b35",
    "autonomo urgente": "1d910cd8c2ffdd8601e1a109d05dd2f4b4eb0529dade57167a5e86b6c4babced",
    "autonomo versión 2": "4b8e20cd140b73a5ee248e4ebf0e543fa2d23ee44f1b95ab2ef3aa057a55e6e0",
    "aceptar firma, sin plazo": "e612a4969392252f0a438e57f90b7c2ad9ca2b2b496949e37948c35675c66d8e",
    "aceptar firma, empieza ya": "299b613faf48a923380fa2a68d83b9f6282e99bb82f0c4346d0a19e60d85a52b",
    "aceptar firma, espera": "2c3871b42118a47469f7caaf05fe8c69922335d34e93c868680676907b9fc1ce",
    "aceptar papel, empieza ya": "2f778479f5380140a7c02550cf2acb56b7a8d504b9d83ff8fe5dbcc7685aacc6",
    "obra": "f14893f527caae75d8d0fc561e873c76fd2516abf42dbb1711cb6c9dcb421d39",
    "obra, aceptar": "5a6bb26febf130301f9f82f0c1eb5ca0bf67bb1ac44285db640ba9dc6e57d3e2",
    "taller": "638b8c0221e6e688db7aa6fffd4c62c1e558e3146aa38ea4070ad84c98495fd6",
    "taller, aceptar": "6f6b11b5b187c1141c4c0032d11436c492c8b8fba804b1e1110822a15618a8c7",
}


@pytest.mark.parametrize("cual", TEXTOS)
def test_lo_ya_entregado_se_compone_igual(cual):
    assert huella(TEXTOS[cual]().encode("utf-8")) == HUELLAS[cual], (
        f"Ha cambiado la redacción de «{cual}»: los documentos ya firmados dejarían de cuadrar. Lee la cabecera.")


def test_cada_presupuesto_guarda_su_plantilla():
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, "autonomo", ahora=AHORA)
    assert {f[0] for f in c.execute("SELECT json_extract(datos, '$.plantilla') FROM pres_version")} == {pr.PLANTILLA}


# --- 2. El nombre de quien lo presentó ---

@pytest.mark.parametrize("sector, tabla, verifica", [
    ("reformas", "obra_presupuesto", presupuesto_obra.verificar),
    ("taller", "orden_presupuesto", presupuesto_taller.verificar_presupuesto)])
def test_cambiar_el_nombre_de_alguien_no_rompe_lo_firmado(sector, tabla, verifica):
    c = db.abrir(":memory:")
    demo.crear_demo_completa(c, sector, ahora=AHORA)
    ids = [f[0] for f in c.execute(f"SELECT id FROM {tabla}")]
    assert len(ids) > 3 and all(verifica(c, i) for i in ids)
    admin = c.execute("SELECT id FROM persona WHERE rol = 'admin'").fetchone()[0]
    for f in c.execute("SELECT id, nombre FROM persona").fetchall():
        gestion.cambiar_persona(c, f["id"], admin, nombre=f"{f['nombre']} de Prueba")
    assert all(verifica(c, i) for i in ids)
    # Y sigue notándose si se toca el documento sin rehacer su huella.
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type = 'trigger' AND tbl_name = ?",
                          (tabla,)).fetchall():
        c.execute(f"DROP TRIGGER {t}")
    c.execute(f"UPDATE {tabla} SET documento = documento || ' ' WHERE id = ?", (ids[0],))
    assert not verifica(c, ids[0])


def test_entre():
    assert entre("a [b] c [d]", "[", "]") == "b" and entre("sin nada", "[", "]") == "" and entre("a [b", "[", "]") == ""
