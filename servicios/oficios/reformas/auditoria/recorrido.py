"""Recorrido de auditoría de Reformas (R10, 16/12/2026): RP2 (presupuesto de un baño medido) y RP4 (un día como
dueña, jefe de obra y oficina), con capturas.

No es una prueba de CI ni una dependencia del programa: usa Playwright, la herramienta de capturas que pide
ESTILO.md (Playwright y Chrome), como el del Taller. Contra la demo, en un servidor recién arrancado (el recorrido
cambia datos):

    cd servicios/clinicas-y-centros/programa && python3 -m centros --demo --sector reformas --puerto 8765
    python3 servicios/oficios/reformas/auditoria/recorrido.py 1440 docs/informes/capturas/AAAA-MM-DD/
    (otra vez con el servidor nuevo y 820)

Orden del día: dueña (mañana: Hoy, desvíos, coste real, banco, informes, gestión), jefe de obra (el parte de hoy con
horas, foto y firma, un pedido, «Qué se hace», la agenda), oficina (una certificación al 10 % cobrada en efectivo,
la certificación sin cuota de la promoción, subcontratas, caja y avisos) y al final RP2: un baño de 20 partidas en 5
capítulos desde el banco, medido, presentado, aceptado y firmado. Imprime cada paso (OK, FALLO o INFO), los toques y
teclas de RP2 y los errores de la consola. Lo que se ve y lo que falla se apunta a mano en AUDITORIA.md.
Datos de la demo, todos inventados.
"""
# ruff: noqa: E501, E701, E702
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8765/"
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1440
OUT = (sys.argv[2] if len(sys.argv) > 2 else "capturas/").rstrip("/") + "/"
LOG = []


def entra(pg, nombre, pin):
    pg.goto(URL); pg.wait_for_timeout(500)
    pg.get_by_role("button", name=nombre).click()
    for d in pin:
        pg.get_by_role("button", name=d, exact=True).click()
    ok = pg.get_by_role("button", name="OK", exact=True)
    if ok.is_visible():
        try: ok.click(timeout=1000)
        except Exception: pass
    pg.wait_for_timeout(1200)


def cap(pg, nombre, loc=None, entera=False):
    if loc is not None:
        loc.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path=f"{OUT}r10-{nombre}-{pg.viewport_size['width']}.png", full_page=entera)


def firma(pg, canvas):
    canvas.scroll_into_view_if_needed()
    bb = canvas.bounding_box(); x, y = bb["x"] + 20, bb["y"] + bb["height"] / 2
    pg.mouse.move(x, y); pg.mouse.down()
    for i in range(30):
        pg.mouse.move(x + i * 8, y + (15 if i % 2 else -15))
    pg.mouse.up()


def paso(nombre):
    def deco(f):
        def g(pg):
            try:
                f(pg); LOG.append(("OK", nombre, ""))
            except Exception as e:
                LOG.append(("FALLO", nombre, str(e).splitlines()[0][:200])); cap(pg, "fallo-" + nombre.replace(" ", "-"))
                cierra(pg)
        return g
    return deco


def aviso(pg):
    a = pg.locator("#aviso")
    return a.inner_text() if a.is_visible() else ""


def txt(loc, n=900): return loc.inner_text()[:n].replace("\n", " | ")
def nav(pg, t): pg.locator("nav button, nav a").filter(has_text=t).first.click(); pg.wait_for_timeout(800)
def dlg(pg): return pg.locator("#dialogo")
def boton(pg, t, exacto=True): return dlg(pg).get_by_role("button", name=t, exact=exacto)


def obra(pg, nombre):
    """Abre la ficha de una obra desde la lista de Obras (todas)."""
    nav(pg, "Obras")
    chip = pg.locator("main .chips button").filter(has_text="Todas")
    if chip.count(): chip.first.click(); pg.wait_for_timeout(600)
    pg.locator("main tr").filter(has_text=nombre).first.click(); pg.wait_for_timeout(900)


def cierra(pg):
    for _ in range(3):
        if pg.locator("#dialogo").evaluate("e=>e.open"):
            pg.evaluate("document.getElementById('dialogo').close()"); pg.wait_for_timeout(300)


def foto_inventada(pg):
    """Una foto de prueba inventada (una pared con un hueco), dibujada en el propio navegador."""
    from base64 import b64decode
    datos = pg.evaluate("""() => { const c = document.createElement('canvas'); c.width = 1600; c.height = 1200;
        const x = c.getContext('2d'); x.fillStyle = '#c8c3b9'; x.fillRect(0, 0, 1600, 1200); x.fillStyle = '#7d7468';
        x.fillRect(500, 300, 600, 700); return c.toDataURL('image/jpeg', 0.85).split(',')[1]; }""")
    ruta = Path(tempfile.gettempdir()) / "r10-foto.jpg"
    ruta.write_bytes(b64decode(datos))
    return str(ruta)


# ---------- dueña (Laura Méndez), por la mañana ----------
@paso("hoy")
def d_hoy(pg):
    nav(pg, "Hoy"); cap(pg, "d-hoy"); cap(pg, "d-hoy-entera", entera=True); LOG.append(("INFO", "hoy dueña", txt(pg.locator("main"), 1500)))
@paso("obras")
def d_obras(pg):
    nav(pg, "Obras"); cap(pg, "d-obras"); LOG.append(("INFO", "obras", txt(pg.locator("main"), 1200)))
@paso("coste real integral")
def d_coste(pg):
    obra(pg, "Reforma integral del piso"); cap(pg, "d-ficha-integral")
    boton(pg, "Coste real").click(); pg.wait_for_timeout(900)
    cap(pg, "d-coste-integral"); LOG.append(("INFO", "coste integral", txt(dlg(pg), 1800)))
    cierra(pg)
@paso("coste real baño")
def d_coste_bano(pg):
    obra(pg, "Reforma de baño")
    boton(pg, "Coste real").click(); pg.wait_for_timeout(900)
    cap(pg, "d-coste-bano"); LOG.append(("INFO", "coste baño", txt(dlg(pg), 1500)))
    cierra(pg)
@paso("banco de precios")
def d_banco(pg):
    nav(pg, "Obras"); pg.locator("main").get_by_role("tab", name="Banco de precios").click(); pg.wait_for_timeout(900)
    cap(pg, "d-banco"); LOG.append(("INFO", "banco", txt(pg.locator("main"), 700)))
@paso("informes")
def d_informes(pg):
    nav(pg, "Informes"); cap(pg, "d-informes"); LOG.append(("INFO", "informes", txt(pg.locator("main"), 1200)))
@paso("gestion")
def d_gestion(pg):
    nav(pg, "Gestión"); cap(pg, "d-gestion"); LOG.append(("INFO", "gestion", txt(pg.locator("main"), 900)))
@paso("clientes")
def d_clientes(pg):
    nav(pg, "Clientes"); cap(pg, "d-clientes")
    pg.locator("main input").first.fill("Javier Romero"); pg.wait_for_timeout(800)
    pg.locator("main").get_by_text("Javier Romero Lago").first.click(); pg.wait_for_timeout(900)
    cap(pg, "d-ficha-cliente", entera=True); LOG.append(("INFO", "ficha cliente", txt(pg.locator("main"), 1200)))


# ---------- jefe de obra (Marta Ruiz) ----------
@paso("hoy")
def j_hoy(pg):
    nav(pg, "Hoy"); cap(pg, "j-hoy"); cap(pg, "j-hoy-entera", entera=True)
@paso("parte de hoy")
def j_parte(pg):
    nav(pg, "Hoy"); pg.locator("main").get_by_text("Reforma de baño").first.click(); pg.wait_for_timeout(900)
    LOG.append(("INFO", "ficha baño jefe", txt(dlg(pg), 700), "€" in dlg(pg).inner_text()))
    cap(pg, "j-ficha-bano")
    boton(pg, "Partes de trabajo").click(); pg.wait_for_timeout(800)
    cap(pg, "j-partes")
    dlg(pg).locator("tr").filter(has_text="Abierto").first.click(); pg.wait_for_timeout(800)
    f = dlg(pg).locator("form").filter(has_text="Añadir horas")
    f.locator("input[name=horas]").fill("3,5"); f.locator("select[name=linea]").select_option(index=1)
    f.get_by_role("button", name="Añadir horas").click(); pg.wait_for_timeout(800)
    dlg(pg).locator("input[type=file]").set_input_files(foto_inventada(pg)); pg.wait_for_timeout(1500)
    LOG.append(("INFO", "parte con horas y foto", aviso(pg), txt(dlg(pg), 700)))
    cap(pg, "j-parte-abierto")
    boton(pg, "Cerrar y firmar").click(); pg.wait_for_timeout(600)
    dlg(pg).locator("input[placeholder='Nombre de quien firma']").fill("Javier Romero Lago")
    firma(pg, dlg(pg).locator("canvas").first); cap(pg, "j-parte-firma")
    boton(pg, "Guardar firmado").click(); pg.wait_for_timeout(900)
    LOG.append(("INFO", "parte firmado", aviso(pg))); cap(pg, "j-parte-firmado")
    cierra(pg)
@paso("pedido")
def j_pedido(pg):
    obra(pg, "Reforma de baño")
    boton(pg, "Pedidos").click(); pg.wait_for_timeout(800)
    f = dlg(pg).locator("form").filter(has_text="Pedido nuevo")
    f.locator("input[name=descripcion]").first.fill("Cemento cola gris C2TE, saco de 25 kg")
    f.locator("input[name=cantidad]").first.fill("6"); f.locator("input[name=unidad]").first.fill("saco")
    cap(pg, "j-pedido-form", f)
    f.get_by_role("button", name="Hacer el pedido").click(); pg.wait_for_timeout(900)
    LOG.append(("INFO", "pedido", aviso(pg), txt(dlg(pg), 900), "€" in dlg(pg).inner_text())); cap(pg, "j-pedido-hecho")
    cierra(pg)
@paso("que se hace")
def j_quesehace(pg):
    obra(pg, "Reforma de baño")
    boton(pg, "Qué se hace").click(); pg.wait_for_timeout(800)
    LOG.append(("INFO", "qué se hace", txt(dlg(pg), 600), "€" in dlg(pg).inner_text())); cap(pg, "j-que-se-hace")
    cierra(pg)
@paso("subcontratas jefe")
def j_subcontratas(pg):
    obra(pg, "Reforma de baño")
    boton(pg, "Subcontratas").click(); pg.wait_for_timeout(800)
    LOG.append(("INFO", "subcontratas jefe", txt(dlg(pg), 800), "€" in dlg(pg).inner_text())); cap(pg, "j-subcontratas")
    cierra(pg)
@paso("obra sin parte de hoy")
def j_cocina(pg):
    obra(pg, "Cocina con electrodomésticos")
    boton(pg, "Partes de trabajo").click(); pg.wait_for_timeout(800)
    LOG.append(("INFO", "partes cocina (de otro jefe)", txt(dlg(pg), 500))); cap(pg, "j-partes-cocina")
    cierra(pg)
@paso("agenda")
def j_agenda(pg):
    nav(pg, "Agenda"); cap(pg, "j-agenda"); LOG.append(("INFO", "agenda jefe", txt(pg.locator("main"), 600)))


# ---------- oficina (Sara Pons) ----------
@paso("hoy")
def o_hoy(pg):
    nav(pg, "Hoy"); cap(pg, "o-hoy")
@paso("certificacion integral")
def o_cert(pg):
    obra(pg, "Reforma integral del piso")
    boton(pg, "Certificaciones").click(); pg.wait_for_timeout(900)
    cap(pg, "o-certificaciones"); LOG.append(("INFO", "certificaciones integral", txt(dlg(pg), 1500)))
    todos = dlg(pg).get_by_role("button", name="Todo", exact=True)
    for i in range(min(3, todos.count())): todos.nth(i).click()
    boton(pg, "Calcular").click(); pg.wait_for_timeout(900)
    LOG.append(("INFO", "calculada", txt(dlg(pg).locator(".caja-iva").last, 900)))
    cap(pg, "o-cert-calculada", dlg(pg).get_by_role("button", name="Emitir certificación y factura"))
    boton(pg, "Emitir certificación y factura").click(); pg.wait_for_timeout(600)
    LOG.append(("INFO", "confirmar emitir", txt(dlg(pg), 500)))
    dlg(pg).get_by_role("button", name="Emitir").last.click(); pg.wait_for_timeout(1000)
    LOG.append(("INFO", "emitida", aviso(pg))); cap(pg, "o-cert-factura", entera=True)
    boton(pg, "Apuntar cobro").click(); pg.wait_for_timeout(600)
    dlg(pg).locator("select").first.select_option(label="Efectivo"); pg.wait_for_timeout(300)
    cap(pg, "o-cobro-efectivo"); LOG.append(("INFO", "cobro efectivo al 10 %", txt(dlg(pg), 600)))
    dlg(pg).locator("label.casilla input").check()
    boton(pg, "Apuntar cobro").click(); pg.wait_for_timeout(900)
    LOG.append(("INFO", "cobrada", aviso(pg))); cap(pg, "o-cert-cobrada")
    cierra(pg)
@paso("certificacion sin cuota")
def o_isp(pg):
    obra(pg, "Albañilería de una promoción de viviendas")
    boton(pg, "Certificaciones").click(); pg.wait_for_timeout(900)
    LOG.append(("INFO", "certificaciones promoción", txt(dlg(pg), 1500)))
    todos = dlg(pg).get_by_role("button", name="Todo", exact=True)
    for i in range(min(2, todos.count())): todos.nth(i).click()
    boton(pg, "Calcular").click(); pg.wait_for_timeout(900)
    LOG.append(("INFO", "calculada isp", txt(dlg(pg).locator(".caja-iva").last, 900)))
    boton(pg, "Emitir certificación y factura").click(); pg.wait_for_timeout(600)
    dlg(pg).get_by_role("button", name="Emitir").last.click(); pg.wait_for_timeout(1000)
    LOG.append(("INFO", "emitida isp", aviso(pg), txt(dlg(pg), 1500))); cap(pg, "o-cert-isp", entera=True)
    cierra(pg)
@paso("subcontratas local")
def o_subcontratas(pg):
    obra(pg, "Reforma de local comercial")
    boton(pg, "Subcontratas").click(); pg.wait_for_timeout(800)
    LOG.append(("INFO", "subcontratas local", txt(dlg(pg), 1200))); cap(pg, "o-subcontratas-local")
    cierra(pg)
@paso("caja")
def o_caja(pg):
    nav(pg, "Caja"); cap(pg, "o-caja"); LOG.append(("INFO", "caja", txt(pg.locator("main"), 900)))
    t = pg.locator("main").get_by_text("Tickets y cierre", exact=True)
    if t.count():
        t.first.click(); pg.wait_for_timeout(800); cap(pg, "o-caja-cierre"); LOG.append(("INFO", "cierre", txt(pg.locator("main"), 900)))
@paso("avisos")
def o_avisos(pg):
    nav(pg, "Gestión"); LOG.append(("INFO", "gestion oficina", txt(pg.locator("main"), 900))); cap(pg, "o-gestion")
@paso("hoy tarde")
def o_hoy2(pg):
    nav(pg, "Hoy"); cap(pg, "o-hoy-tarde"); LOG.append(("INFO", "hoy tras el día", txt(pg.locator("main"), 900)))


# ---------- RP2: presupuesto de un baño, medido ----------
ACC = {"toques": 0, "teclas": 0}
def toca(loc): loc.click(); ACC["toques"] += 1
def escribe(loc, t): loc.fill(t); ACC["toques"] += 1; ACC["teclas"] += len(t)

PARED = [("Paredes largas", "2", "2", None, "2,5"), ("Paredes cortas", "2", "1,6", None, "2,5"), ("Puerta", "-1", "0,72", None, "2,03")]
SUELO = [("Suelo", None, "2", "1,6", None)]
# Código, cantidad (sin mediciones) o mediciones (comentario, uds, largo, ancho, alto). 20 partidas en 5 capítulos.
BANO = [
    ("DEM-001", PARED), ("DEM-002", SUELO), ("DEM-003", "3"), ("DEM-012", "1"), ("DEM-013", "2"),
    ("FON-001", "1"), ("FON-002", "1"), ("FON-003", "1"), ("FON-004", "1"), ("FON-005", "1"), ("FON-008", "1"), ("FON-018", "1"),
    ("ALI-001", PARED), ("ALI-002", SUELO), ("ALI-009", "6"), ("ALI-014", [("Hornacina de la ducha", None, "0,6", None, "0,4")]),
    ("ELE-010", "1"), ("ELE-008", "4"), ("ELE-002", "2"),
    ("TEC-002", SUELO),
]
TIEMPOS = {}


def rp2(pg):
    t0 = time.time(); marca = t0
    def tramo(n):
        nonlocal marca
        TIEMPOS[n] = (dict(ACC), round(time.time() - marca, 1)); marca = time.time()
    toca(pg.locator("nav button, nav a").filter(has_text="Obras").first); pg.wait_for_timeout(500)
    toca(pg.locator("main").get_by_role("button", name="Nueva obra"))
    escribe(dlg(pg).locator("input[placeholder='Buscar por nombre o teléfono']"), "Lorena Prueba Recorrido")
    toca(boton(pg, "Cliente nuevo")); pg.wait_for_timeout(500)
    escribe(dlg(pg).locator("input[name=nombre]"), "Reforma de baño")
    escribe(dlg(pg).locator("input[name=direccion]"), "Calle Inventada 99, 2.º B")
    escribe(dlg(pg).locator("input[name=codigo_postal]"), "28000")
    escribe(dlg(pg).locator("input[name=municipio]"), "Ciudad Demo")
    escribe(dlg(pg).locator("input[name=vivienda_terminada]"), "1995")
    dlg(pg).locator("select[name=jefe_id]").select_option(label="Marta Ruiz"); ACC["toques"] += 2
    cap(pg, "rp2-1-alta-obra")
    toca(boton(pg, "Dar de alta")); pg.wait_for_timeout(900)
    tramo("Alta de la obra con cliente nuevo")
    toca(boton(pg, "Presupuesto")); pg.wait_for_timeout(800)
    for cod, que in BANO:
        toca(boton(pg, "Añadir partida del banco")); pg.wait_for_timeout(500)
        escribe(dlg(pg).locator("input[type=search]"), cod); pg.wait_for_timeout(600)
        toca(dlg(pg).get_by_role("button", name=cod).first); pg.wait_for_timeout(700)
        if isinstance(que, str):
            escribe(dlg(pg).locator("input[name=cantidad]"), que)
            toca(boton(pg, "Guardar")); pg.wait_for_timeout(700)
        else:
            for com, uds, largo, ancho, alto in que:
                mf = dlg(pg).locator("form.form-medicion")
                escribe(mf.locator("input[name=comentario]"), com)
                for k, v in (("uds", uds), ("largo", largo), ("ancho", ancho), ("alto", alto)):
                    if v: escribe(mf.locator(f"input[name={k}]"), v)
                toca(mf.get_by_role("button", name="Añadir medición")); pg.wait_for_timeout(700)
            if cod == "ALI-001": cap(pg, "rp2-3-mediciones")
            toca(boton(pg, "Volver")); pg.wait_for_timeout(700)
        if cod == "DEM-003": cap(pg, "rp2-2-primeras")
    tramo("20 partidas medidas")
    cap(pg, "rp2-4-presupuesto", entera=True)
    LOG.append(("INFO", "RP2 presupuesto", txt(dlg(pg), 2500)))
    toca(boton(pg, "Presentar presupuesto")); pg.wait_for_timeout(500)
    toca(dlg(pg).get_by_role("button", name="Presentar", exact=True).last); pg.wait_for_timeout(1000)
    cap(pg, "rp2-5-presentado", entera=True)
    tramo("Presentar")
    toca(boton(pg, "Aceptar y firmar en la tablet")); pg.wait_for_timeout(600)
    firma(pg, dlg(pg).locator("canvas").first); ACC["toques"] += 1
    cap(pg, "rp2-6-aceptar")
    toca(boton(pg, "Guardar firmado")); pg.wait_for_timeout(1000)
    tramo("Aceptar y firmar")
    LOG.append(("INFO", "RP2", f"{round(time.time() - t0, 1)} s de máquina (con capturas y esperas)", ACC, TIEMPOS, aviso(pg)))
    cap(pg, "rp2-7-aceptado", entera=True)
    LOG.append(("INFO", "RP2 aceptado", txt(dlg(pg), 600)))
    cierra(pg)


def sesion(navegador, nombre, pin, pasos):
    pg = navegador.new_page(viewport={"width": W, "height": 900 if W >= 1200 else 1180})
    pg.set_default_timeout(6000)
    errores = []
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errores.append(str(e)))
    entra(pg, nombre, pin)
    for f in pasos:
        f(pg)
    LOG.append(("INFO", f"{nombre}: errores de la consola", errores, "ancho", pg.evaluate("document.documentElement.scrollWidth")))
    pg.close()


if __name__ == "__main__":
    Path(OUT).mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        nav_ = p.chromium.launch()
        sesion(nav_, "Laura Méndez", "2580", [d_hoy, d_obras, d_coste, d_coste_bano, d_banco, d_informes, d_gestion, d_clientes])
        sesion(nav_, "Marta Ruiz", "4826", [j_hoy, j_parte, j_pedido, j_quesehace, j_subcontratas, j_cocina, j_agenda])
        sesion(nav_, "Sara Pons", "3691", [o_hoy, o_cert, o_isp, o_subcontratas, o_caja, o_avisos, o_hoy2])
        sesion(nav_, "Sara Pons", "3691", [paso("rp2")(rp2)])
    for linea in LOG:
        print(*linea, sep=" | ")
