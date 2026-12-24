"""Recorrido de auditoría de Concesionario (K6, 22/12/2026): CP4 (un día como dueña, administración y comercial) y CP2
(de un lote a su puja máxima, en toques y teclas), con capturas. Como los del Taller, Reformas y Alojamientos: usa
Playwright (la herramienta de capturas de ESTILO.md); no es una prueba de CI ni una dependencia del programa. Cambia
los datos de la demo, así que va contra un servidor recién arrancado:

    cd servicios/clinicas-y-centros/programa && python3 -m centros --demo --sector concesionario --puerto 8765
    python3 servicios/oficios/concesionario/auditoria/recorrido.py 1440 docs/informes/capturas/AAAA-MM-DD/
    (otra vez con el servidor nuevo y 820)

Los datos que se escriben son inventados. Imprime cada paso (OK o FALLO), lo que se lee en cada pantalla y los errores
de la consola; lo que está mal se apunta a mano en AUDITORIA.md. Los permisos, con `permisos.py`.
"""
# ruff: noqa: E501, E701, E702
import sys
import time

from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8765/"
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1440
OUT = (sys.argv[2] if len(sys.argv) > 2 else "capturas/").rstrip("/") + "/"
PIN = {"Laura Méndez": "2580", "Sara Pons": "3691", "Marta Ruiz": "4826"}
PREFIJO = sys.argv[3] if len(sys.argv) > 3 else "k6"
LOG = []


def entra(pg, nombre):
    pg.goto(URL); pg.wait_for_timeout(500)
    pg.get_by_role("button", name=nombre).click()
    for d in PIN[nombre]: pg.get_by_role("button", name=d, exact=True).click()
    ok = pg.get_by_role("button", name="OK", exact=True)
    if ok.is_visible():
        try: ok.click(timeout=1000)
        except Exception: pass
    pg.wait_for_timeout(1000)


def cap(pg, nombre, entera=True): pg.screenshot(path=f"{OUT}{PREFIJO}-{nombre}-{W}.png", full_page=entera)
def txt(pg, sel="main", n=1200): return pg.locator(sel).first.inner_text()[:n].replace("\n", " | ")
def nav(pg, v): pg.locator(f'#pestanas button[data-vista="{v}"]').click(); pg.wait_for_timeout(800)
def tab(pg, t): pg.locator("main").get_by_role("tab", name=t, exact=True).click(); pg.wait_for_timeout(700)
def toca(pg, t, n=0): pg.locator("main").get_by_role("button", name=t).nth(n).click(); pg.wait_for_timeout(700)
def pon(pg, nombre, v): pg.locator(f'#dialogo [name="{nombre}"]').fill(v)
def elige(pg, nombre, v): pg.locator(f'#dialogo select[name="{nombre}"]').evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}))}", v)  # va tapado por el desplegable propio


def envia(pg, abre_otro=False):
    pg.locator('#dialogo button[type="submit"], #dialogo form button:not([type="button"])').last.click(); pg.wait_for_timeout(900)
    if not abre_otro and pg.locator("#dialogo").evaluate("e=>e.open"): raise RuntimeError("El diálogo sigue abierto: " + txt(pg, "#dialogo", 300) + " / " + txt(pg, "body", 0) + pg.evaluate("[...document.querySelectorAll('.aviso-flotante,.toast,[role=status],[role=alert]')].map(e=>e.innerText).join(' / ')"))


def paso(pg, nombre, f):
    try:
        r = f(); LOG.append(("OK", nombre, r or ""))
    except Exception as e:
        LOG.append(("FALLO", nombre, str(e).replace("\n", " ")[:500])); cap(pg, "fallo-" + nombre.replace(" ", "-").replace("/", "-"), False)
        pg.evaluate("document.getElementById('dialogo').open && document.getElementById('dialogo').close()")
    ancho = pg.evaluate("[document.documentElement.scrollWidth,innerWidth]")
    if ancho[0] > ancho[1]: LOG.append(("ANCHO", nombre, str(ancho)))


def mira(pg, vista, foto, n=1200):
    def f():
        nav(pg, vista); cap(pg, foto); return txt(pg, n=n)
    return f


def cp2(pg):
    """Un lote nuevo con lo que trae cualquier ficha de subasta, tecleado, hasta leer la puja máxima."""
    nav(pg, "coches"); tab(pg, "Mesa de compra")
    pg.evaluate("window.__t=0;window.__k=0;document.addEventListener('click',e=>{if(e.isTrusted&&e.detail)window.__t++},true);document.addEventListener('keydown',e=>{if(e.isTrusted)window.__k++},true)")
    t0 = time.time()
    toca(pg, "Nuevo lote")
    for k, v in (("origen", "Subastas Ejemplo"), ("numero", "C-200"), ("marca", "Norvia"), ("modelo", "Lince"), ("km", "58000"), ("salida_cent", "7000"), ("venta_prevista_cent", "12300")):
        c = pg.locator(f'#dialogo [name="{k}"]')
        if c.input_value(): continue  # la subasta, que desde K7 viene puesta con la última
        c.click(); c.press_sequentially(v)
    elige(pg, "combustible", "gasolina")
    envia(pg)
    s = time.time() - t0
    cap(pg, "d-cp2")
    return f"{pg.evaluate('window.__t')} toques, {pg.evaluate('window.__k')} teclas, 2 toques más del desplegable; guion {s:.1f} s · " + txt(pg, n=700)


def ganado_y_al_stock(pg):
    nav(pg, "hoy"); toca(pg, "Norvia Lince"); toca(pg, "Ganado"); pon(pg, "importe", "8.700"); envia(pg)
    toca(pg, "Pasar al stock"); cap(pg, "d-ganado-alta", False)
    pon(pg, "matricula", "0012 XXA"); pon(pg, "documento_numero", "EJ-NUEVO-1"); envia(pg); cap(pg, "d-ganado-coche"); return txt(pg, n=500)


def vende_reservado(pg):
    nav(pg, "coches"); tab(pg, "Stock"); pg.locator("main").get_by_text("Tarsis Uno").first.click(); pg.wait_for_timeout(800)
    toca(pg, "Vender"); cap(pg, "a-vender", False)
    for k, v in (("nif", "00000000T"), ("direccion", "Calle Inventada 7, 00000 Ejemplo")):
        if pg.locator(f'#dialogo [name="{k}"]').count(): pon(pg, k, v)
    c = pg.locator('#dialogo [name="garantia_pactada"]')
    if c.count() and not c.is_checked(): c.check()
    envia(pg, abre_otro=True); cap(pg, "a-factura", False); pg.evaluate("document.getElementById('dialogo').close()"); cap(pg, "a-vendido"); return txt(pg, n=900)


def cobra_y_entrega(pg):
    nav(pg, "hoy"); pg.locator("main section", has_text="Vendidos sin entregar").get_by_text("Norvia Ibis").click(); pg.wait_for_timeout(800)
    toca(pg, "Cobrar"); envia(pg); toca(pg, "Entregar"); cap(pg, "a-entrega", False)
    pon(pg, "km", "66720")
    d = pg.locator('#dialogo [name="defectos_aceptados"]')
    if d.count(): d.check()
    envia(pg); cap(pg, "a-entregado"); return txt(pg, n=900)


def gestion(pg, quien):
    nav(pg, "gestion"); cap(pg, f"{quien}-gestion"); r = []
    for t in pg.locator("main .pestanas button, main [role=tab]").all_inner_texts(): r.append(t)
    return ", ".join(r)


with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": W, "height": 900 if W > 1000 else 1180})
    pg.on("console", lambda m: LOG.append(("CONSOLA", m.type, m.text)) if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: LOG.append(("PAGEERROR", "", str(e))))
    entra(pg, "Laura Méndez")
    paso(pg, "dueña hoy", mira(pg, "hoy", "d-hoy"))
    paso(pg, "CP2", lambda: cp2(pg))
    paso(pg, "dueña ganado y al stock", lambda: ganado_y_al_stock(pg))
    paso(pg, "dueña informes", mira(pg, "informes", "d-informes", 3000))
    paso(pg, "dueña gestión", lambda: gestion(pg, "d"))
    paso(pg, "dueña clientes", mira(pg, "clientes", "d-clientes", 500))
    paso(pg, "dueña ficha cliente", lambda: (pg.evaluate("abreFicha(5)"), pg.wait_for_timeout(900), cap(pg, "d-ficha-cliente"), tab(pg, "Datos"), cap(pg, "d-ficha-datos"), txt(pg))[-1])
    paso(pg, "dueña caja", mira(pg, "caja", "d-caja", 900))
    paso(pg, "dueña agenda", mira(pg, "agenda", "d-agenda", 500))
    pg.locator("#salir").click(); pg.wait_for_timeout(500); entra(pg, "Sara Pons")
    paso(pg, "administración vende", lambda: vende_reservado(pg))
    paso(pg, "administración cobra y entrega", lambda: cobra_y_entrega(pg))
    paso(pg, "administración hoy", mira(pg, "hoy", "a-hoy"))
    paso(pg, "administración caja", mira(pg, "caja", "a-caja", 900))
    paso(pg, "administración gestión", lambda: gestion(pg, "a"))
    pg.locator("#salir").click(); pg.wait_for_timeout(500); entra(pg, "Marta Ruiz")
    paso(pg, "comercial hoy", mira(pg, "hoy", "c-hoy"))
    paso(pg, "comercial stock", mira(pg, "coches", "c-stock"))
    paso(pg, "comercial ficha", lambda: (pg.locator("main").get_by_text("Tarsis Furgón L2").first.click(), pg.wait_for_timeout(800), cap(pg, "c-ficha"), txt(pg))[-1])
    paso(pg, "comercial agenda", mira(pg, "agenda", "c-agenda", 500))
    paso(pg, "comercial clientes", mira(pg, "clientes", "c-clientes", 300))
    if pg.locator('#pestanas button[data-vista="caja"]').is_visible(): paso(pg, "comercial caja", mira(pg, "caja", "c-caja", 900))
    b.close()
for x in LOG: print(*x, sep=" · ")
