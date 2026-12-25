"""Recorrido de auditoría de Hostelería (H5, 25/12/2026): HP2 (la ronda de temperaturas de la mañana en la tablet, medida)
y HP4 (un día entero como cocina, encargado, sala y dueño), con capturas.

No es una prueba de CI ni una dependencia del programa: usa Playwright, la herramienta de capturas de ESTILO.md. El
perfil está sin activar, así que el servidor se arranca aquí con una copia de los perfiles y el de Hostelería dentro:

    python3 servicios/hosteleria/auditoria/recorrido.py 820 docs/informes/capturas/AAAA-MM-DD/hosteleria-dia/
    (y otra vez con 1440; cada vez arranca una demo nueva, porque el recorrido cambia datos)

Imprime cada paso, los toques de HP2, las páginas más anchas que la pantalla y los errores de la consola. Lo que se ve
y lo que falla se apunta a mano en AUDITORIA.md.
"""
# ruff: noqa: E501, E701, E702
import shutil
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "servicios" / "clinicas-y-centros" / "programa"))

import uvicorn  # noqa: E402
from centros import app as app_mod  # noqa: E402
from centros import db, demo, perfiles  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PUERTO = 8779
URL = f"http://127.0.0.1:{PUERTO}/"
W = int(sys.argv[1]) if len(sys.argv) > 1 else 820
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "capturas")
SEGUNDOS_POR_TOQUE = 2.5  # con guantes y mirando el termómetro: supuesto, no medido con una persona
errores: list[str] = []
reloj = {"ahora": datetime.now().replace(hour=9, minute=5, second=0, microsecond=0)}


def servidor():
    aparte = Path(tempfile.mkdtemp()) / "perfiles"
    shutil.copytree(perfiles.CARPETA_PERFILES, aparte)
    shutil.copy(RAIZ / "servicios" / "hosteleria" / "perfil.json", aparte / "hosteleria.json")
    perfiles.CARPETA_PERFILES = aparte
    conn = db.abrir(Path(tempfile.mkdtemp()) / "demo.sqlite", hilos=True)
    demo.crear_demo_completa(conn, "hosteleria", reloj["ahora"])
    # La mañana empieza sin nada apuntado: la demo deja el día a medias y aquí se hace entero.
    for t in ("cocina_lectura", "cocina_medida"):
        conn.execute(f"DROP TRIGGER {t}_sin_borrar")
    conn.execute("DELETE FROM cocina_medida WHERE lectura_id IN (SELECT id FROM cocina_lectura WHERE fecha = ?)", (reloj["ahora"].date().isoformat(),))
    conn.execute("DELETE FROM cocina_lectura WHERE fecha = ?", (reloj["ahora"].date().isoformat(),))
    app_mod._ahora = lambda: reloj["ahora"].isoformat(timespec="seconds")
    s = uvicorn.Server(uvicorn.Config(app_mod.crear_app(conn), host="127.0.0.1", port=PUERTO, log_level="warning"))
    threading.Thread(target=s.run, daemon=True).start()
    while not s.started: time.sleep(0.1)
    return s


def a_las(hora): h, m = hora.split(":"); reloj["ahora"] = reloj["ahora"].replace(hour=int(h), minute=int(m))


def cap(pg, nombre, entera=False):
    pg.wait_for_timeout(400)
    pg.screenshot(path=OUT / f"{nombre}-{W}.png", full_page=entera)
    ancho = pg.evaluate("Math.max(document.documentElement.scrollWidth - innerWidth, (d => d.open ? d.scrollWidth - d.clientWidth : 0)(document.getElementById('dialogo')))")
    if ancho > 1: errores.append(f"{nombre}: se sale {ancho} px")
    print("OK", reloj["ahora"].strftime("%H:%M"), nombre)


def entra(nav, nombre, pin):
    pg = nav.new_page(viewport={"width": W, "height": 900 if W > 1000 else 1180}); pg.set_default_timeout(8000)
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None); pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(URL); pg.get_by_role("button", name=nombre).click()
    for d in pin: pg.keyboard.press(d)
    pg.keyboard.press("Enter"); pg.wait_for_selector("#cabecera:not([hidden])"); pg.wait_for_timeout(400)
    return pg


def vista(pg, v, pestana=None):
    pg.click(f'#pestanas button[data-vista="{v}"]'); pg.wait_for_timeout(400)
    if pestana: pg.get_by_role("tab", name=pestana, exact=True).click(); pg.wait_for_timeout(400)


def dlg(pg): return pg.locator("dialog")
def boton(donde, nombre, **k): return donde.get_by_role("button", name=nombre, **k).first
def aviso(pg): pg.wait_for_timeout(350); return pg.locator("#aviso").inner_text()


def hp2(pg):
    """La ronda de la mañana: entrar en Cocina y apuntar las cinco lecturas de antes de las 10:00."""
    pequenos = "[...document.querySelectorAll('.punto-cocina button:not(.enlace), .punto-cocina input')].filter(b => b.getBoundingClientRect().height < 48).length"
    t0, toques, lecturas = time.time(), 0, {"Cámara de pescado": "2,1", "Cámara de carne": "3", "Cámara de comida preparada": "3,4", "Congelador": "19", "Cámara de verdura": "5,5"}
    pg.click('#pestanas button[data-vista="cocina"]'); toques += 1; pg.wait_for_selector(".punto-cocina")
    print("HP2: objetivos de menos de 48 px:", pg.evaluate(pequenos))
    for nombre, valor in lecturas.items():
        t = pg.locator(".punto-cocina", has_text="antes de las 10:00").filter(has=pg.get_by_role("heading", name=nombre, exact=True)).first
        t.locator("input").first.click(); pg.keyboard.type(valor); boton(t, "Apuntar", exact=True).click(); toques += 2 + len(valor); pg.wait_for_timeout(250)
    hechas = pg.locator(".cabecera-vista p").inner_text()
    print(f"HP2: {hechas}; {toques} toques, {time.time() - t0:.0f} s de máquina y unos {toques * SEGUNDOS_POR_TOQUE:.0f} s de persona a {SEGUNDOS_POR_TOQUE} s por toque")


def cocina(nav):
    a_las("09:05"); pg = entra(nav, "Diego Soler", "7395"); cap(pg, "01-cocina-hoy", True)
    vista(pg, "turnos", "Fichar"); boton(pg, "Diego Soler").click(); pg.keyboard.type("7395"); pg.keyboard.press("Enter"); pg.wait_for_selector(".botones-fichar"); cap(pg, "02-cocina-fichar"); boton(dlg(pg), "Entrar", exact=True).click(); print("  ", aviso(pg))
    hp2(pg); cap(pg, "03-cocina-temperaturas", True)
    a_las("10:20"); vista(pg, "almacen", "Recibir"); boton(pg.locator(".punto-cocina", has_text="Mejillones"), "Ha llegado").click(); pg.wait_for_selector(".linea-recibir")
    ls = pg.locator(".linea-recibir")
    for i, v in enumerate(("7,2", "2,2", "4,5")): ls.nth(i).locator(".campo-temp input").fill(v); ls.nth(i).get_by_label("Lote de").fill(f"L-{i + 301}")
    ls.nth(0).get_by_text("Se devuelve").click(); ls.nth(0).locator(".motivo-recibir input").fill("Llega a 7,2 °C"); dlg(pg).evaluate("d => { d.scrollTop = 0; }"); cap(pg, "04-cocina-recibir"); boton(dlg(pg), "Guardar lo recibido").click(); print("  ", aviso(pg))
    a_las("12:10"); vista(pg, "cocina", "Enfriar y calentar"); cap(pg, "05-cocina-enfriar")
    vista(pg, "almacen", "Lo que se tira"); pg.get_by_label("Qué se tira").select_option(label="Tarta de queso"); pg.get_by_label("Cuánto", exact=True).fill("1"); boton(pg, "Se cayó o se rompió").click(); boton(pg, "Apuntar", exact=True).click(); print("  ", aviso(pg))
    vista(pg, "cocina", "Limpieza"); boton(pg, "La he limpiado yo").click(); print("  ", aviso(pg)); cap(pg, "06-cocina-limpieza"); pg.close()


def encargado(nav):
    a_las("10:40"); pg = entra(nav, "Sara Pons", "3691"); cap(pg, "10-encargado-hoy", True)
    vista(pg, "almacen", "Pedidos"); boton(pg, "Preparar este pedido").click(); pg.wait_for_selector(".texto-pedido"); cap(pg, "11-encargado-pedido"); boton(dlg(pg), "Ya lo he mandado").click(); print("  ", aviso(pg))
    vista(pg, "turnos", "La semana"); boton(pg, "Semana siguiente").click(); pg.wait_for_timeout(400); cap(pg, "12-encargado-cuadrante", True); boton(pg, "Publicar").click(); dlg(pg).locator("input[name=motivo]").fill("Irene lo cambia con Ana ese día"); boton(dlg(pg), "Publicar").click(); print("  ", aviso(pg))
    vista(pg, "turnos", "Horas del equipo"); boton(pg, "Ver ese día").click(); boton(dlg(pg), "Añadir uno que falta").click(); dlg(pg).get_by_label("Hora: hora", exact=True).select_option("23"); dlg(pg).get_by_label("Hora: minutos", exact=True).select_option("40"); dlg(pg).locator("input[name=motivo]").fill("Se le olvidó; lo confirma Diego"); boton(dlg(pg), "Guardar la corrección").click(); print("  ", aviso(pg)); cap(pg, "13-encargado-horas", True)
    vista(pg, "carta", "Ingredientes"); boton(pg, "Sin revisar").click(); pg.wait_for_timeout(300); cap(pg, "14-encargado-sin-revisar"); pg.locator(".tabla-tickets tbody tr").first.click(); boton(dlg(pg), "He mirado la etiqueta").click(); print("  ", aviso(pg)); pg.close()


def sala(nav):
    a_las("13:50"); pg = entra(nav, "Ana Vidal", "9173"); vista(pg, "sala", "Reservas"); pg.locator(".fila-sala .chip", has_text="Comida").click(); pg.wait_for_timeout(300); cap(pg, "20-sala-reservas", True)
    pg.locator(".reserva-sala", has_text="Carmen").locator("button").click(); print("  ", aviso(pg)); boton(pg, "Nueva reserva").click(); d = dlg(pg); d.get_by_label("Cuántos son").fill("4"); d.get_by_label("A qué hora: hora").select_option("15"); d.get_by_label("A nombre de").fill("Vera Ficticia"); d.get_by_label("Teléfono").fill("600000999"); d.locator(".chip", has_text="Mostaza").click(); pg.wait_for_timeout(500); cap(pg, "21-sala-nueva"); boton(d, "Guardar").click(); print("  ", aviso(pg))
    vista(pg, "sala", "Plano"); cap(pg, "22-sala-plano", True)
    vista(pg, "sala", "Reservas"); pg.locator(".fila-sala .chip", has_text="Comida").click(); pg.locator(".reserva-sala", has_text="Vera").click(); boton(d, "Ver qué platos").click(); pg.wait_for_timeout(500); cap(pg, "23-sala-alergias", True)
    vista(pg, "sala", "Reservas"); boton(pg, "Apuntar una", exact=True).click(); boton(d, "Guardar siete días").click(); print("  ", aviso(pg)); pg.close()


def dueno(nav):
    a_las("17:30"); pg = entra(nav, "Laura Méndez", "2580"); cap(pg, "30-dueno-hoy", True)
    vista(pg, "almacen", "Ventas y coste"); cap(pg, "31-dueno-coste", True); vista(pg, "almacen", "Lo que hay"); cap(pg, "32-dueno-almacen")
    vista(pg, "carta", "Platos y costes"); boton(pg, "Dejan poco").click(); cap(pg, "33-dueno-margen"); vista(pg, "cocina", "Inspección"); cap(pg, "34-dueno-inspeccion", True); boton(pg, "Ver e imprimir").click(); cap(pg, "35-dueno-carpeta"); boton(dlg(pg), "Cerrar").click()
    vista(pg, "sala", "El local"); cap(pg, "36-dueno-local", True); vista(pg, "gestion")
    for p in pg.locator(".pestanas button").all_inner_texts(): pg.get_by_role("tab", name=p, exact=True).click(); cap(pg, "37-dueno-gestion-" + p.split()[0].lower(), True)
    pg.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    s = servidor()
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for papel in (cocina, encargado, sala, dueno): papel(nav)
        nav.close()
    s.should_exit = True
    print("Errores:", errores or "ninguno")
