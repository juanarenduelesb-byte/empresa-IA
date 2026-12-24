"""Recorrido de auditoría de Presupuestos (B5, 22/12/2026): PRP2 (seis líneas, de cero a PDF, medido) y PRP4 (un día
como titular, administración y colaborador), con capturas.

No es una prueba de CI ni una dependencia del programa: usa Playwright, la herramienta de capturas de ESTILO.md. Va
contra la demo, en un servidor recién arrancado (el recorrido cambia datos), todo inventado:

    cd servicios/clinicas-y-centros/programa && python3 -m centros --demo --sector autonomo --puerto 8765
    python3 servicios/empresas-y-autonomos/presupuestos/auditoria/recorrido.py 1440 docs/informes/capturas/AAAA-MM-DD/
    (otra vez con el servidor nuevo y 820)

Imprime cada paso, los toques y las teclas de PRP2, las páginas más anchas que la pantalla y los errores de la consola.
Lo que se ve y lo que falla se apunta a mano en AUDITORIA.md.
"""
# ruff: noqa: E501, E701, E702
import sys
import time

from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8765/"
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1440
OUT = (sys.argv[2] if len(sys.argv) > 2 else "capturas/").rstrip("/") + "/"
errores: list[str] = []
cuenta = {"toques": 0, "teclas": 0}


def cap(pg, nombre, entera=False):
    pg.wait_for_timeout(350)
    pg.screenshot(path=f"{OUT}b5-{nombre}-{W}.png", full_page=entera)
    de_mas = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
    if de_mas > 0: errores.append(f"{nombre}: la página es {de_mas} px más ancha que la pantalla")
    print("OK", nombre)


def entra(pg, nombre, pin):
    pg.goto(URL); pg.get_by_role("button", name=nombre).click()
    for d in pin: pg.keyboard.press(d)
    pg.keyboard.press("Enter"); pg.wait_for_selector("#cabecera:not([hidden])"); pg.wait_for_timeout(500)


def vista(pg, nombre): pg.click(f'#pestanas button[data-vista="{nombre}"]'); pg.wait_for_timeout(500)
def boton(pg, nombre, **k): return pg.get_by_role("button", name=nombre, **k).first


def toca(loc): cuenta["toques"] += 1; loc.click()
def teclea(pg, texto): cuenta["teclas"] += len(texto); pg.keyboard.type(texto)
def pulsa(pg, tecla): cuenta["teclas"] += 1; pg.keyboard.press(tecla)


def firma(pg):
    c = pg.locator("canvas.firma"); c.scroll_into_view_if_needed(); b = c.bounding_box()
    pg.mouse.move(b["x"] + 40, b["y"] + 60); pg.mouse.down()
    for i in range(30): pg.mouse.move(b["x"] + 40 + i * 8, b["y"] + 60 + (i % 6) * 10)
    pg.mouse.up(); cuenta["toques"] += 1


LINEAS = [("enchufe 16", "8"), ("conmutado", "2"), ("cuadro 8", "1"), ("diferencial", "1"), ("2,5 mm", "35"), ("certificado", "1")]


def prp2(pg):
    """Cliente nuevo, seis líneas de la tarifa, quién contrata, presentar y descargar el PDF."""
    vista(pg, "hoy"); cuenta.update(toques=0, teclas=0); t0 = time.time()
    toca(boton(pg, "Nuevo presupuesto"))
    teclea(pg, "Nora Ficticia"); toca(boton(pg, "Cliente nuevo")); pg.get_by_text("Cliente nuevo: Nora Ficticia").wait_for()
    toca(pg.locator("dialog input[name=titulo]")); teclea(pg, "Reforma eléctrica del piso"); pulsa(pg, "Enter")
    pg.wait_for_selector("#anadir-linea-pres"); toca(pg.locator("#anadir-linea-pres"))
    for n, (busca, cantidad) in enumerate(LINEAS, 1):
        teclea(pg, busca); pulsa(pg, "Enter"); pg.wait_for_selector("dialog[open] input[name=cantidad]")
        teclea(pg, cantidad); pulsa(pg, "Enter")
        pg.locator(".tabla-lineas-pres tbody tr").nth(n - 1).wait_for(); pg.locator("#anadir-linea-pres:focus").wait_for()
    toca(pg.locator("select[name=contrato]")); pg.select_option("select[name=contrato]", "fuera"); cuenta["toques"] += 1; pg.wait_for_timeout(300)
    cap(pg, "prp2-seis-lineas")
    toca(boton(pg, "Presentar", exact=True)); pg.wait_for_selector(".documento-pres")
    with pg.expect_download() as d: toca(boton(pg, "Descargar PDF"))
    d.value.save_as(f"{OUT}b5-prp2-{W}.pdf")
    print(f"PRP2: {cuenta['toques']} toques y {cuenta['teclas']} teclas; {time.time() - t0:.0f} s de máquina")
    cap(pg, "prp2-documento")


def titular(pg):
    entra(pg, "Laura Méndez", "2580"); cap(pg, "titular-hoy", entera=True)
    boton(pg, "Recordar", exact=True).click(); pg.wait_for_selector(".botones-mandar"); cap(pg, "recordar"); boton(pg, "Cancelar").click()
    vista(pg, "presupuestos"); cap(pg, "lista")
    pg.get_by_role("tab", name="Seguimiento").click(); cap(pg, "seguimiento", entera=True)
    pg.get_by_role("tab", name="Cómo van").click(); cap(pg, "como-van")
    pg.get_by_role("tab", name="Tarifas").click(); cap(pg, "tarifas"); boton(pg, "Nueva tarifa").click(); cap(pg, "nueva-tarifa"); boton(pg, "Cancelar").click()
    pg.get_by_role("tab", name="Mis datos").click(); cap(pg, "mis-datos")
    pg.get_by_role("tab", name="Presupuestos").click(); pg.get_by_text("Terraza de la cafetería").click(); pg.wait_for_selector(".tabla-lineas-pres"); cap(pg, "presupuesto", entera=True)
    boton(pg, "Qué cambió").click(); cap(pg, "que-cambio"); boton(pg, "Cerrar").click()
    boton(pg, "Más…").click(); cap(pg, "mas"); boton(pg, "Se ha perdido").click(); cap(pg, "perdido"); boton(pg, "Cancelar").click()
    prp2(pg)
    boton(pg, "Aceptar y firmar").click(); pg.get_by_label("Sí, pide que").check(); firma(pg); cap(pg, "aceptar"); boton(pg, "Guardar aceptado").click(); pg.wait_for_selector(".aviso-ok"); pg.locator(".aviso-ok").scroll_into_view_if_needed(); cap(pg, "aceptado")
    boton(pg, "Cerrar", exact=True).click(); vista(pg, "gestion")
    for p in pg.locator(".pestanas button").all_inner_texts():
        pg.get_by_role("tab", name=p, exact=True).click(); pg.wait_for_timeout(500); cap(pg, "gestion-" + p.split()[0].lower(), entera=True)


def administracion(pg):
    entra(pg, "Sara Pons", "3691"); cap(pg, "admin-hoy")
    vista(pg, "clientes"); cap(pg, "clientes"); pg.get_by_text("Carmen Navarro").first.click(); pg.wait_for_timeout(600); cap(pg, "ficha-presupuestos")
    pg.get_by_role("tab", name="Citas").click(); cap(pg, "ficha-citas")
    vista(pg, "agenda"); cap(pg, "admin-agenda"); pg.locator(".cita").first.click(); cap(pg, "cita"); pg.keyboard.press("Escape")
    vista(pg, "gestion"); cap(pg, "admin-gestion")


def colaborador(pg):
    entra(pg, "Diego Soler", "7395"); cap(pg, "colaborador-hoy")
    vista(pg, "agenda"); cap(pg, "colaborador-agenda"); pg.locator(".cita", has_text="Lucía").first.click(); cap(pg, "colaborador-cita"); boton(pg, "Cerrar").click()


with sync_playwright() as pw:
    nav = pw.chromium.launch()
    for papel in (titular, administracion, colaborador):
        pg = nav.new_page(viewport={"width": W, "height": 900 if W > 1000 else 1180})
        pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errores.append(str(e)))
        papel(pg); pg.close()
    nav.close()
print("Errores:", errores or "ninguno")
