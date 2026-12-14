"""Recorrido de auditoría del Taller (T15, 14/12/2026): TP2 (recepción medida) y TP4 (un día como jefe de taller,
mecánico y recepción), con capturas.

No es una prueba de CI ni una dependencia del programa: usa Playwright, la herramienta de capturas que pide
ESTILO.md (Playwright y Chrome). Contra la demo, en un servidor recién arrancado (el recorrido cambia datos):

    cd servicios/clinicas-y-centros/programa && python3 -m centros --demo --sector taller --puerto 8765
    python3 servicios/oficios/taller/auditoria/recorrido.py 1440 docs/informes/capturas/AAAA-MM-DD/
    (otra vez con el servidor nuevo y 820)

Orden del día: jefe de taller (mañana), mecánico, recepción (tarde) y al final la recepción de un coche nuevo
medida (TP2). Imprime cada paso (OK, FALLO o INFO), los toques y teclas de TP2 y los errores de la consola.
Lo que se ve y lo que falla se apunta a mano en AUDITORIA.md. Datos de la demo, todos inventados.
"""
# ruff: noqa: E501, E701, E702
import random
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


def cap(pg, nombre, loc=None):
    if loc is not None:
        loc.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path=f"{OUT}t15-{nombre}-{pg.viewport_size['width']}.png")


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


def txt(loc): return loc.inner_text()[:700].replace("\n", " | ")
def nav(pg, t): pg.locator("nav button, nav a").filter(has_text=t).first.click(); pg.wait_for_timeout(800)
def dlg(pg): return pg.locator("#dialogo")
def orden(pg, mat): nav(pg, "Taller"); pg.locator("main").get_by_text(mat).first.click(); pg.wait_for_timeout(900)
def bloque(pg, titulo): return dlg(pg).locator(".tarjeta").filter(has=pg.locator("h3", has_text=titulo)).first


def cierra(pg):
    for _ in range(3):
        if pg.locator("#dialogo").evaluate("e=>e.open"):
            pg.evaluate("document.getElementById('dialogo').close()"); pg.wait_for_timeout(300)


# ---------- jefe de taller (Laura Méndez) ----------
@paso("hoy")
def j_hoy(pg):
    nav(pg,"Hoy"); cap(pg,"j-hoy"); LOG.append(("INFO","hoy",txt(pg.locator("main"))))
@paso("tablero y asignar")
def j_asigna(pg):
    nav(pg,"Taller"); cap(pg,"j-tablero")
    pg.locator("main").get_by_text("0274IAA").first.click(); pg.wait_for_timeout(800)
    s=bloque(pg,"Quién lo lleva").locator("select")
    s.select_option(label="Diego Soler"); pg.wait_for_timeout(800)
    LOG.append(("INFO","asignar",aviso(pg))); cap(pg,"j-asignado")
    cierra(pg)
@paso("pedir pieza")
def j_pedir(pg):
    orden(pg,"0685AEA")
    b=bloque(pg,"Recambios"); b.scroll_into_view_if_needed()
    b.locator(".fila-recambio").filter(has_text="Tapón").get_by_role("button", name="Pedir").click(); pg.wait_for_timeout(700)
    dlg(pg).locator("select").first.select_option(index=1)
    dlg(pg).locator("input[placeholder^='La referencia']").fill("TAP-INV-77")
    cap(pg,"j-pedir")
    dlg(pg).get_by_role("button", name="Pedir").last.click(); pg.wait_for_timeout(800)
    LOG.append(("INFO","pedir",aviso(pg))); LOG.append(("INFO","tras pedir", txt(bloque(pg,"Recambios"))))
    cierra(pg)
@paso("recibir pieza")
def j_recibir(pg):
    orden(pg,"0411OAA")
    b=bloque(pg,"Recambios"); b.scroll_into_view_if_needed()
    b.get_by_role("button", name="Ha llegado").first.click(); pg.wait_for_timeout(700)
    dlg(pg).locator("input[placeholder^='Número']").fill("FR-INV-5521")
    dlg(pg).locator("input[placeholder^='Por ejemplo']").fill("186,40")
    cap(pg,"j-recibir")
    dlg(pg).get_by_role("button", name="Dar entrada").click(); pg.wait_for_timeout(900)
    LOG.append(("INFO","recibir",aviso(pg))); LOG.append(("INFO","estado tras recibir", txt(dlg(pg).locator(".cabecera-dialogo, .camino-orden").first)))
    cap(pg,"j-recibida")
    cierra(pg)
@paso("listo con oculta sin responder")
def j_listo(pg):
    orden(pg,"4384IEE")
    dlg(pg).get_by_role("button", name="Está listo").click(); pg.wait_for_timeout(800)
    LOG.append(("INFO","listo bloqueado?",aviso(pg) or txt(dlg(pg))[:300]))
    cap(pg,"j-listo-bloqueado")
    cierra(pg)
@paso("recambios")
def j_recambios(pg):
    nav(pg,"Taller"); pg.locator("main").get_by_text("Recambios", exact=True).first.click(); pg.wait_for_timeout(900)
    cap(pg,"j-recambios"); LOG.append(("INFO","recambios",txt(pg.locator("main"))))
@paso("horas")
def j_horas(pg):
    nav(pg,"Taller"); pg.locator("main").get_by_text("Horas", exact=True).first.click(); pg.wait_for_timeout(900)
    cap(pg,"j-horas"); LOG.append(("INFO","horas",txt(pg.locator("main"))))
@paso("gestion")
def j_gestion(pg):
    nav(pg,"Gestión"); cap(pg,"j-gestion"); LOG.append(("INFO","gestion",txt(pg.locator("main"))))
@paso("informes")
def j_informes(pg):
    nav(pg,"Informes"); cap(pg,"j-informes"); LOG.append(("INFO","informes",txt(pg.locator("main"))))

# ---------- mecánico (Marta Ruiz) ----------
@paso("hoy")
def m_hoy(pg):
    nav(pg,"Hoy"); cap(pg,"m-hoy"); pg.locator("main").get_by_text("Agenda de hoy").scroll_into_view_if_needed(); cap(pg,"m-hoy-agenda")
@paso("mi trabajo empezar")
def m_empezar(pg):
    nav(pg,"Taller"); pg.locator("main").get_by_text("Mi trabajo", exact=True).first.click(); pg.wait_for_timeout(800)
    pg.locator("main").get_by_role("button", name="Empezar").first.click(); pg.wait_for_timeout(900)
    LOG.append(("INFO","empezar",aviso(pg))); cap(pg,"m-mi-trabajo-en-marcha")
    LOG.append(("INFO","mi trabajo",txt(pg.locator("main"))))
@paso("orden como mecanico")
def m_ordenm(pg):
    pg.locator("main").get_by_role("button", name="Ver la orden").first.click(); pg.wait_for_timeout(900)
    t=dlg(pg).inner_text()
    LOG.append(("INFO","orden mecanico tiene euros", "€" in t, [l for l in t.splitlines() if "€" in l][:8]))
    LOG.append(("INFO","orden mecanico cliente", t.splitlines()[:5]))
    cap(pg,"m-orden")
    # apuntar avería oculta
    b=bloque(pg,"Averías ocultas"); b.scroll_into_view_if_needed()
    ap=b.get_by_role("button", name="Apuntar una avería oculta")
    if ap.count():
        ap.click(); pg.wait_for_timeout(500)
    LOG.append(("INFO","bloque ocultas", txt(b)))
    cap(pg,"m-oculta-form", b)
    cierra(pg)
@paso("parar")
def m_parar(pg):
    nav(pg,"Taller"); pg.locator("main").get_by_text("Mi trabajo", exact=True).first.click(); pg.wait_for_timeout(800)
    bt=[x.inner_text() for x in pg.locator("main button").all() if x.is_visible()]
    LOG.append(("INFO","botones mi trabajo", bt))
    pg.locator("main").get_by_role("button", name="Terminar").first.click(); pg.wait_for_timeout(600)
    cap(pg,"m-terminar-confirma"); pg.get_by_role("button", name="Terminar").last.click(); pg.wait_for_timeout(900)
    LOG.append(("INFO","terminar",aviso(pg))); cap(pg,"m-terminado")
@paso("clientes")
def m_clientes(pg):
    nav(pg,"Clientes"); cap(pg,"m-clientes"); LOG.append(("INFO","clientes mecanico",txt(pg.locator("main"))[:300]))
    pg.locator("main").get_by_text("Julia Campos Rivas").first.click(); pg.wait_for_timeout(800)
    LOG.append(("INFO","ficha cliente mecanico",txt(pg.locator("main"))[:500])); cap(pg,"m-ficha-cliente")
@paso("caja")
def m_caja(pg):
    nav(pg,"Caja"); cap(pg,"m-caja"); LOG.append(("INFO","caja mecanico",txt(pg.locator("main"))[:400]))
@paso("agenda")
def m_agenda(pg):
    nav(pg,"Agenda"); cap(pg,"m-agenda")

# ---------- recepción (Sara Pons) ----------
@paso("hoy")
def r_hoy(pg):
    nav(pg,"Hoy"); cap(pg,"r-hoy")
@paso("avisar oculta")
def r_avisar(pg):
    orden(pg,"0685AEA")
    b=bloque(pg,"Averías ocultas"); b.scroll_into_view_if_needed()
    b.locator("select").first.select_option(label="Por teléfono")
    b.get_by_role("button", name="Apuntar que se le ha avisado").click(); pg.wait_for_timeout(800)
    LOG.append(("INFO","aviso",aviso(pg))); cap(pg,"r-oculta-avisada", bloque(pg,"Averías ocultas"))
    cierra(pg)
@paso("respuesta oculta")
def r_responde(pg):
    orden(pg,"4384IEE")
    b=bloque(pg,"Averías ocultas"); b.scroll_into_view_if_needed()
    b.locator("input[type=text], input:not([type])").first.fill("Lucía Campos Rivas")
    b.get_by_role("button", name="Da su conformidad").click(); pg.wait_for_timeout(800)
    LOG.append(("INFO","respuesta",aviso(pg))); cap(pg,"r-oculta-conformidad", bloque(pg,"Averías ocultas"))
    cierra(pg)
@paso("cobrar y entregar")
def r_entrega(pg):
    orden(pg,"4247EEE")
    b=bloque(pg,"Factura"); b.scroll_into_view_if_needed()
    cap(pg,"r-listo-factura", b)
    b.locator("select").first.select_option(label="Tarjeta")
    b.get_by_role("button", name="Cobrar").click(); pg.wait_for_timeout(800)
    LOG.append(("INFO","cobro",aviso(pg)))
    if dlg(pg).get_by_role("button", name="Cobrar").count() and dlg(pg).locator("h2").count():
        LOG.append(("INFO","cobro-dialogo", dlg(pg).inner_text()[:300]))
    cap(pg,"r-cobrada", bloque(pg,"Factura"))
    bloque(pg,"Entrega").get_by_role("button", name="Entregar el coche").click(); pg.wait_for_timeout(800)
    cap(pg,"r-entrega")
    nm=dlg(pg).locator("input[aria-label='Quién lo recoge']")
    firma(pg, dlg(pg).locator("canvas").first)
    dlg(pg).get_by_role("button", name="Entregar y firmar").click(); pg.wait_for_timeout(900)
    LOG.append(("INFO","entrega",aviso(pg))); cap(pg,"r-entrega-firmada")
    cierra(pg)
@paso("entregar sin cobrar")
def r_entrega2(pg):
    # 0959IEA: listo; ¿deja entregar sin factura o sin cobrar?
    orden(pg,"0959IEA")
    LOG.append(("INFO","0959IEA factura", bloque(pg,"Factura").inner_text()[:400].replace("\n"," | ")))
    LOG.append(("INFO","0959IEA entrega", bloque(pg,"Entrega").inner_text()[:300].replace("\n"," | ")))
    bloque(pg,"Entrega").get_by_role("button", name="Entregar el coche").click(); pg.wait_for_timeout(700)
    LOG.append(("INFO","dialogo entrega", dlg(pg).inner_text()[:500].replace("\n"," | ")))
    cap(pg,"r-entrega-sin-factura")
    cierra(pg)
@paso("caja")
def r_caja(pg):
    nav(pg,"Caja"); pg.wait_for_timeout(500); cap(pg,"r-caja")
    pg.locator("main").get_by_text("Tickets y cierre", exact=True).click(); pg.wait_for_timeout(800); cap(pg,"r-caja-cierre")
    LOG.append(("INFO","caja", pg.locator("main").inner_text()[:900].replace("\n"," | ")))
@paso("avisos")
def r_avisos(pg):
    nav(pg,"Gestión"); pg.wait_for_timeout(500)
    LOG.append(("INFO","gestion", pg.locator("main").inner_text()[:500].replace("\n"," | ")))
    cap(pg,"r-gestion")

@paso("cita de la agenda")
def r_cita(pg):
    nav(pg, "Agenda"); pg.locator("main").get_by_text("Lucía Rubio Marín").first.click(); pg.wait_for_timeout(800)
    LOG.append(("INFO", "cita", txt(dlg(pg))[:300])); cap(pg, "r-agenda-cita"); cierra(pg)


# ---------- TP2: recepción de un coche de un cliente nuevo, medida ----------
ACC = {"toques": 0, "teclas": 0}
def toca(loc): loc.click(); ACC["toques"] += 1
def escribe(loc, t): loc.fill(t); ACC["toques"] += 1; ACC["teclas"] += len(t)


def foto_inventada(pg):
    """Una foto de prueba inventada (un rectángulo con una raya), dibujada en el propio navegador."""
    from base64 import b64decode
    datos = pg.evaluate("""() => { const c = document.createElement('canvas'); c.width = 1600; c.height = 1200;
        const x = c.getContext('2d'); x.fillStyle = '#96a0aa'; x.fillRect(0, 0, 1600, 1200); x.fillStyle = '#5a5a6e';
        x.fillRect(300, 400, 1000, 500); x.strokeStyle = '#e6e6e6'; x.lineWidth = 12; x.beginPath(); x.moveTo(500, 600);
        x.lineTo(900, 650); x.stroke(); return c.toDataURL('image/jpeg', 0.85).split(',')[1]; }""")
    ruta = Path(tempfile.gettempdir()) / "t15-foto.jpg"
    ruta.write_bytes(b64decode(datos))
    return str(ruta)


def tp2(pg):
    mat, nom = f"{random.randint(1000, 9999)} ZZY", "Rubén"
    t0 = time.time()
    toca(pg.locator("nav button, nav a").filter(has_text="Clientes").first); pg.wait_for_timeout(300)
    toca(pg.get_by_role("button", name="Cliente nuevo"))
    escribe(pg.locator("input[name=nombre]"), nom)
    escribe(pg.locator("input[name=apellidos]"), "Prueba Recorrido")
    escribe(pg.locator("input[name=telefono]"), "600 000 999")
    cap(pg, "tp2-1-cliente-nuevo")
    toca(pg.get_by_role("button", name="Guardar")); pg.wait_for_timeout(700)
    toca(pg.get_by_role("button", name="Nuevo vehículo"))
    escribe(pg.locator("#dialogo input[name=matricula]"), mat)
    escribe(pg.locator("#dialogo input[name=marca]"), "Seat")
    escribe(pg.locator("#dialogo input[name=modelo]"), "Ibiza")
    escribe(pg.locator("#dialogo input[name=km]"), "84500")
    cap(pg, "tp2-2-vehiculo")
    toca(dlg(pg).get_by_role("button", name="Dar de alta")); pg.wait_for_timeout(700)
    toca(pg.get_by_role("button", name="Recibir el coche"))
    escribe(pg.locator("#dialogo input[name=km]"), "84500")
    toca(pg.locator("#dialogo .nivel-combustible button").nth(2))
    escribe(pg.locator("#dialogo textarea[name=motivo]"), "Ruido al frenar y revisión")
    cap(pg, "tp2-3-recibir")
    toca(dlg(pg).get_by_role("button", name="Abrir la orden y seguir")); pg.wait_for_timeout(900)
    for i in range(pg.locator(".punto-inspeccion").count()):
        n = pg.locator(".punto-inspeccion .nombre-punto").nth(i).inner_text()
        k = "Cambiar" if n.startswith("Pastillas y discos delanteros") else ("Vigilar" if n.startswith("Neumáticos delanteros") else "Bien")
        toca(pg.locator(".punto-inspeccion").nth(i).get_by_role("button", name=k, exact=True)); pg.wait_for_timeout(120)
    pc = pg.locator(".punto-inspeccion").filter(has_text="Pastillas y discos delanteros")
    toca(pc.locator("summary"))
    pc.locator("select").select_option(label=[o for o in pc.locator("select option").all_inner_texts() if o.startswith("Cambio de pastillas")][0]); ACC["toques"] += 2
    toca(pc.get_by_role("button", name="Pasar")); pg.wait_for_timeout(500)
    cap(pg, "tp2-4-inspeccion", pc)
    pg.locator(".subir-foto input[type=file]").set_input_files(foto_inventada(pg)); ACC["toques"] += 2
    escribe(pg.locator(".subir-foto input:not([type=file])"), "Paragolpes trasero")
    toca(pg.get_by_role("button", name="Guardar la foto")); pg.wait_for_timeout(1200)
    firma(pg, pg.locator("#dialogo canvas").first); ACC["toques"] += 1
    cap(pg, "tp2-5-fotos-y-firma", pg.locator("#dialogo .fotos-recepcion"))
    cap(pg, "tp2-6-firma-recepcion", pg.locator("#dialogo canvas").first)
    toca(pg.get_by_role("button", name="Firmar la recepción")); pg.wait_for_timeout(900)
    toca(pg.get_by_role("button", name="Volver a la orden")); pg.wait_for_timeout(700)
    toca(dlg(pg).get_by_role("button", name="Presupuesto y depósito")); pg.wait_for_timeout(900)
    d = dlg(pg)
    escribe(d.locator("label", has_text="Domicilio del cliente").locator("input, textarea").first, "Calle Prueba 1, Ciudad Demo")
    firma(pg, d.locator("canvas").first); ACC["toques"] += 1
    cap(pg, "tp2-7-presentar", d.get_by_role("button", name="Firmar por el taller y presentar"))
    toca(d.get_by_role("button", name="Firmar por el taller y presentar")); pg.wait_for_timeout(900)
    toca(dlg(pg).get_by_role("button", name="Volver").first); pg.wait_for_timeout(800)
    b = dlg(pg).locator(".bloque-recepcion").filter(has=pg.get_by_role("button", name="Acepta y firma")).last
    firma(pg, b.locator("canvas").first); ACC["toques"] += 1
    cap(pg, "tp2-8-acepta", pg.get_by_role("button", name="Acepta y firma"))
    toca(pg.get_by_role("button", name="Acepta y firma")); pg.wait_for_timeout(900)
    LOG.append(("INFO", "TP2", f"{round(time.time() - t0, 1)} s de máquina (con las capturas y esperas)", ACC))
    cap(pg, "tp2-9-aceptado")
    cierra(pg); nav(pg, "Taller"); cap(pg, "tp2-10-tablero")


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
        sesion(nav_, "Laura Méndez", "2580", [j_hoy, j_asigna, j_pedir, j_recibir, j_listo, j_recambios, j_horas, j_gestion, j_informes])
        sesion(nav_, "Marta Ruiz", "4826", [m_hoy, m_empezar, m_ordenm, m_parar, m_clientes, m_caja, m_agenda])
        sesion(nav_, "Sara Pons", "3691", [r_hoy, r_cita, r_avisar, r_responde, r_entrega, r_entrega2, r_caja, r_avisos])
        sesion(nav_, "Sara Pons", "3691", [tp2])
    for linea in LOG:
        print(*linea, sep=" | ")
