"""Auditoría de Concesionario (K6): qué contesta cada ruta GET a cada rol, con la demo, y si al comercial le llega algún
dato de compra o de margen. No escribe nada en el programa.

    python3 servicios/oficios/concesionario/auditoria/permisos.py            # resumen y avisos
    python3 servicios/oficios/concesionario/auditoria/permisos.py --tabla    # la tabla entera, en Markdown

Cómo busca: pide cada ruta con los identificadores que existen en la demo y mira en la respuesta (1) claves que solo
son de gestión y (2) los importes de compra, coste y margen de cada coche, también escritos «9.850,00». Es un filtro
grueso: un importe puede coincidir por casualidad, así que cada aviso se mira a mano.
"""
import re
import shutil
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(RAIZ / "servicios" / "clinicas-y-centros" / "programa"))

from centros import app, coches, db, demo, perfiles  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

ROLES = {"Dueño": ("Laura Méndez", "2580"), "Administración": ("Sara Pons", "3691"),
         "Comercial": ("Marta Ruiz", "4826")}
CLAVES = re.compile(r'"(coste\w*|compra|compras|gastos|margen\w*|puja\w*|resultado|vendedor\w*)"\s*:')
CONSULTA = {"desde": "2026-01-01", "hasta": "2027-12-31", "q": "a", "marca": "Norvia", "modelo": "Lince", "anio": 2026,
            "trimestre": 4, "mes": "2026-12", "dia": None, "servicio_id": 1, "periodo": "2026-12"}


def importes(conn) -> dict[str, str]:
    """Texto que delataría una compra o un margen -> de qué coche es."""
    salida = {}
    for c in coches.lista(conn, "todos"):
        compra = coches.compra_vigente(conn, c["id"])
        r = c["resultado"] or {}
        for nombre, cent in (("compra", compra["precio_cent"]), ("coste", c["coste_cent"]),
                             ("margen", r.get("margen_neto_cent"))):
            if cent and cent != c["precio_cent"]:
                es = f"{abs(cent) // 100:,}".replace(",", ".") + f",{abs(cent) % 100:02d}"
                for t in (str(cent), es):
                    salida[t] = f"{nombre} de {c['referencia']}"
    return salida


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        aparte = Path(tmp) / "perfiles"
        shutil.copytree(perfiles.CARPETA_PERFILES, aparte)
        shutil.copy(RAIZ / "servicios" / "oficios" / "concesionario" / "perfil.json", aparte / "concesionario.json")
        perfiles.CARPETA_PERFILES = aparte
        conn = db.abrir(":memory:", hilos=True)
        demo.crear_demo_completa(conn, "concesionario", carpeta_archivos=Path(tmp) / "archivos")
        web = app.crear_app(conn, carpeta_archivos=Path(tmp) / "archivos")
        http = TestClient(web, raise_server_exceptions=False)
        cab = {}
        for rol, (nombre, pin) in ROLES.items():
            pid = conn.execute("SELECT id FROM persona WHERE nombre = ?", (nombre,)).fetchone()[0]
            r = http.post("/api/sesion", json={"persona_id": pid, "pin": pin}).json()
            cab[rol] = {"Authorization": "Bearer " + r["token"]}
        delata = importes(conn)
        ids = {"coche_id": [f[0] for f in conn.execute("SELECT id FROM coche")],
               "lote_id": [f[0] for f in conn.execute("SELECT id FROM lote")],
               "cliente_id": [f[0] for f in conn.execute("SELECT DISTINCT cliente_id FROM coche_venta")] + [1],
               "factura_id": [f[0] for f in conn.execute("SELECT id FROM factura")],
               "gasto_id": [f[0] for f in conn.execute("SELECT id FROM gasto LIMIT 3")] or [1]}
        tabla, avisos = [], []
        rutas = web.openapi()["paths"]
        for ruta, metodos in sorted(rutas.items()):
            if "get" not in metodos or not ruta.startswith("/api/"):
                continue
            params = metodos["get"].get("parameters", [])
            consulta = {p["name"]: CONSULTA.get(p["name"], 1) for p in params if p["in"] == "query" and (
                p.get("required") or p["name"] in ("desde", "hasta"))}
            variables = [p["name"] for p in params if p["in"] == "path"]
            casos = [{}] if not variables else [{v: x for v in variables} for x in ids.get(variables[0], [1, 2, 3])]
            fila = {}
            for rol in ROLES:
                codigos = set()
                for caso in casos:
                    r = http.get(ruta.format(**caso), params=consulta, headers=cab[rol])
                    codigos.add(r.status_code)
                    if rol == "Comercial" and r.status_code == 200:
                        t = r.content.decode("utf-8", "ignore")
                        for m in sorted(set(CLAVES.findall(t))):
                            avisos.append(f"{ruta} {caso}: clave «{m}»")
                        for texto, que in delata.items():
                            if re.search(rf"(?<![\d.]){re.escape(texto)}(?!\d)", t):
                                avisos.append(f"{ruta} {caso}: «{texto}» ({que})")
                fila[rol] = "/".join(str(c) for c in sorted(codigos))
            tabla.append((ruta, fila))
        if "--tabla" in sys.argv:
            print("| Ruta (GET) | " + " | ".join(ROLES) + " |\n|---|" + "---|" * len(ROLES))
            for ruta, fila in tabla:
                print(f"| `{ruta}` | " + " | ".join(fila[r] for r in ROLES) + " |")
        print(f"\n{len(tabla)} rutas GET. Errores 500: {[r for r, f in tabla if '500' in ''.join(f.values())]}")
        print("Avisos del comercial:", *(sorted(set(avisos)) or ["ninguno"]), sep="\n- ")


if __name__ == "__main__":
    main()
