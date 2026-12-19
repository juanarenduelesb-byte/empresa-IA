"""Recorrido de auditoría de Alojamientos (A10, 19/12/2026): AP4 (un día como dueña, recepción y limpieza) y AP2
(llegada de una familia de cuatro, medida en toques y teclas), con capturas.

No es una prueba de CI ni una dependencia del programa: usa Playwright, la herramienta de capturas que pide
ESTILO.md (Playwright y Chrome), como los del Taller y Reformas. Contra la demo, en un servidor recién arrancado (el
recorrido cambia datos):

    cd servicios/clinicas-y-centros/programa && python3 -m centros --demo --sector alojamientos --puerto 8765
    python3 servicios/oficios/alojamientos/auditoria/recorrido.py 1440 docs/informes/capturas/AAAA-MM-DD/
    (otra vez con el servidor nuevo y 820)

Orden del día: dueña (Hoy, reservas, calendarios de plataformas, conservación, unidades, limpiezas, informes,
impuestos, gestión, clientes, agenda y caja), recepción (Hoy, la llegada del Ático firmada y comunicada, una factura
de estancia, asignar una limpieza, una reseña, la agenda y la caja), limpieza (Hoy, «Mis limpiezas», quedarse una,
empezarla, la lista, una foto y terminar, y la agenda) y al final AP2. Además, por la API, qué recibe Limpieza en
cada `GET`. Imprime cada paso (OK, FALLO o INFO), los toques y teclas de AP2 y los errores de la consola. Lo que se
ve y lo que falla se apunta a mano en AUDITORIA.md. Datos de la demo y de la familia, todos inventados.
"""
# ruff: noqa: E501, E701, E702
import json
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8765/"
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1440
OUT = (sys.argv[2] if len(sys.argv) > 2 else "capturas/").rstrip("/") + "/"
LOG = []
PERSONAS = {"Laura Méndez": "2580", "Sara Pons": "3691", "Marta Ruiz": "4826"}


# ---------- la API, para preparar AP2 y mirar qué recibe Limpieza ----------
def api(metodo, ruta, cuerpo=None, token=None):
    cab = {"Content-Type": "application/json"}
    if token: cab["Authorization"] = "Bearer " + token
    pet = urllib.request.Request(URL.rstrip("/") + ruta, method=metodo, headers=cab,
                                 data=json.dumps(cuerpo).encode() if cuerpo is not None else None)
    try:
        with urllib.request.urlopen(pet) as r: return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"null")


def token(nombre):
    _, e = api("GET", "/api/estado")
    pid = next(p["id"] for p in e["equipo"] if p["nombre"] == nombre)
    return api("POST", "/api/sesion", {"persona_id": pid, "pin": PERSONAS[nombre]})[1]["token"]


SENSIBLE = re.compile(r'"(cliente|titular|nombre|apellidos|apellido1|telefono\w*|correo|documento\w*|[a-z_]*_cent|precio\w*)"\s*:\s*("[^"]+"|[1-9][0-9]*)')


def fugas_limpieza():
    """Cada GET de la API con la sesión de Limpieza: qué claves de personas o importes trae (A1: ninguna)."""
    t = token("Marta Ruiz")
    rutas = re.findall(r'@app.get\("(/api/[^"{]*)"\)', (Path(__file__).resolve().parents[3] / "clinicas-y-centros/programa/centros/app.py").read_text())
    for ruta in rutas:
        s, d = api("GET", ruta, token=t)
        if s != 200: continue
        claves = sorted({m.group(1) for m in SENSIBLE.finditer(json.dumps(d, ensure_ascii=False)) if not (m.group(1) == "cliente" and m.group(2) == '"Cita"')})
        LOG.append(("INFO", f"API limpieza {ruta}", ", ".join(claves) or "nada de personas ni importes"))
    s, d = api("POST", "/api/espera", {"cliente_id": 1, "servicio_id": 2, "desde": date.today().isoformat()}, token=t)
    LOG.append(("INFO", "API limpieza POST /api/espera", f"{s} {d}"))


# ---------- el navegador ----------
def entra(pg, nombre):
    pg.goto(URL); pg.wait_for_timeout(500)
    pg.get_by_role("button", name=nombre).click()
    for d in PERSONAS[nombre]:
        pg.get_by_role("button", name=d, exact=True).click()
    ok = pg.get_by_role("button", name="OK", exact=True)
    if ok.is_visible():
        try: ok.click(timeout=1000)
        except Exception: pass
    pg.wait_for_timeout(1200)


def cap(pg, nombre, loc=None, entera=False):
    if loc is not None:
        loc.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path=f"{OUT}a10-{nombre}-{pg.viewport_size['width']}.png", full_page=entera)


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


def txt(loc, n=900): return loc.inner_text()[:n].replace("\n", " | ")
def nav(pg, vista): pg.locator(f'#pestanas button[data-vista="{vista}"]').click(); pg.wait_for_timeout(900)
def dlg(pg): return pg.locator("#dialogo")
def boton(pg, t, exacto=True): return dlg(pg).get_by_role("button", name=t, exact=exacto)
def pestana(pg, t): pg.locator("main").get_by_role("tab", name=t).click(); pg.wait_for_timeout(900)


def cierra(pg):
    for _ in range(3):
        if pg.locator("#dialogo").evaluate("e=>e.open"):
            pg.evaluate("document.getElementById('dialogo').close()"); pg.wait_for_timeout(300)


def foto_inventada(pg):
    """Una foto de prueba inventada (una cama hecha), dibujada en el propio navegador."""
    from base64 import b64decode
    datos = pg.evaluate("""() => { const c = document.createElement('canvas'); c.width = 1600; c.height = 1200;
        const x = c.getContext('2d'); x.fillStyle = '#e9e4da'; x.fillRect(0, 0, 1600, 1200); x.fillStyle = '#ffffff';
        x.fillRect(300, 500, 1000, 500); x.fillStyle = '#8aa1b1'; x.fillRect(300, 420, 1000, 120); return c.toDataURL('image/jpeg', 0.85).split(',')[1]; }""")
    ruta = Path(tempfile.gettempdir()) / "a10-foto.jpg"
    ruta.write_bytes(b64decode(datos))
    return str(ruta)


def reserva(pg, unidad, texto_titular=None):
    """Abre la ficha de una reserva desde el calendario de Reservas (la primera barra de esa unidad que case)."""
    nav(pg, "reservas")
    fila = pg.locator("table.calendario-reservas tbody tr").filter(has=pg.locator("th", has_text=unidad)).first
    barra = fila.locator("button.reserva-barra")
    if texto_titular: barra = barra.filter(has_text=texto_titular)
    barra.first.click(); pg.wait_for_timeout(900)


# ---------- dueña (Laura Méndez) ----------
@paso("hoy")
def d_hoy(pg):
    nav(pg, "hoy"); cap(pg, "d-hoy"); cap(pg, "d-hoy-entera", entera=True); LOG.append(("INFO", "hoy dueña", txt(pg.locator("main"), 2500)))
@paso("reservas")
def d_reservas(pg):
    nav(pg, "reservas"); cap(pg, "d-reservas"); LOG.append(("INFO", "reservas", txt(pg.locator("main"), 900)))
@paso("ficha de la anulada")
def d_anulada(pg):
    s, r = api("GET", f"/api/reservas?desde={(date.today() - timedelta(days=30)).isoformat()}&dias=60", token=token("Laura Méndez"))
    LOG.append(("INFO", "reservas en la API", f"{s} {len(r['reservas']) if s == 200 else r} (¿salen las anuladas en el calendario? {s == 200 and any(x.get('estado') == 'anulada' for x in r['reservas'])})"))
@paso("calendarios de plataformas")
def d_calendarios(pg):
    nav(pg, "reservas"); pestana(pg, "Calendarios de plataformas"); cap(pg, "d-calendarios"); cap(pg, "d-calendarios-entera", entera=True); LOG.append(("INFO", "calendarios", txt(pg.locator("main"), 1500)))
@paso("conservacion")
def d_conservacion(pg):
    nav(pg, "reservas"); pestana(pg, "Conservación de partes"); cap(pg, "d-conservacion"); LOG.append(("INFO", "conservación", txt(pg.locator("main"), 900)))
@paso("unidades")
def d_unidades(pg):
    nav(pg, "reservas"); pestana(pg, "Unidades"); cap(pg, "d-unidades"); LOG.append(("INFO", "unidades", txt(pg.locator("main"), 900)))
@paso("datos del alojamiento")
def d_datos(pg):
    nav(pg, "reservas"); pestana(pg, "Datos del alojamiento"); cap(pg, "d-datos-alojamiento")
    pg.evaluate("estado.subReservas = 'calendario'")
@paso("limpiezas")
def d_limpiezas(pg):
    nav(pg, "limpiezas"); cap(pg, "d-limpiezas"); cap(pg, "d-limpiezas-entera", entera=True); LOG.append(("INFO", "limpiezas dueña", txt(pg.locator("main"), 1500)))
@paso("informes")
def d_informes(pg):
    nav(pg, "informes"); cap(pg, "d-informes"); cap(pg, "d-informes-entera", entera=True); LOG.append(("INFO", "informes", txt(pg.locator("main"), 1500)))
@paso("impuestos")
def d_impuestos(pg):
    _, d = api("GET", f"/api/impuestos?anio={date.today().year}&trimestre={(date.today().month - 1) // 3 + 1}", token=token("Laura Méndez"))
    LOG.append(("INFO", "impuestos (API)", json.dumps(d["ventas"], ensure_ascii=False)))
@paso("gestion")
def d_gestion(pg):
    nav(pg, "gestion"); cap(pg, "d-gestion"); cap(pg, "d-gestion-entera", entera=True); LOG.append(("INFO", "gestión", txt(pg.locator("main"), 1500)))
@paso("clientes")
def d_clientes(pg):
    nav(pg, "clientes"); cap(pg, "d-clientes"); LOG.append(("INFO", "clientes", txt(pg.locator("main"), 900)))
    pg.locator("main .lista-clientes > *").first.click(); pg.wait_for_timeout(900)
    cap(pg, "d-ficha-cliente", entera=True); LOG.append(("INFO", "ficha cliente", txt(pg.locator("main"), 1500)))
@paso("agenda")
def d_agenda(pg):
    nav(pg, "agenda"); cap(pg, "d-agenda"); LOG.append(("INFO", "agenda dueña", txt(pg.locator("main"), 900)))
@paso("caja")
def d_caja(pg):
    nav(pg, "caja"); cap(pg, "d-caja"); LOG.append(("INFO", "caja", txt(pg.locator("main"), 1200)))


# ---------- recepción (Sara Pons) ----------
@paso("hoy")
def r_hoy(pg):
    nav(pg, "hoy"); cap(pg, "r-hoy"); cap(pg, "r-hoy-entera", entera=True)
@paso("llegada del Atico")
def r_atico(pg):
    """La llegada de hoy del Ático: parte completo y sin firmar. Firmar, «Han llegado» y apuntar lo comunicado."""
    nav(pg, "hoy")
    sec = pg.locator("main section").filter(has=pg.locator("h2", has_text="Llegadas de hoy")).first
    sec.scroll_into_view_if_needed(); cap(pg, "r-llegadas", sec)
    sec.locator("button, tr, li").filter(has_text="Ático").first.click(); pg.wait_for_timeout(900)
    if boton(pg, "Parte de viajeros").count():
        boton(pg, "Parte de viajeros").click(); pg.wait_for_timeout(900)
    cap(pg, "r-parte-atico"); LOG.append(("INFO", "parte Ático", txt(dlg(pg), 1500)))
    while boton(pg, "Firmar en la tablet").count():
        boton(pg, "Firmar en la tablet").first.click(); pg.wait_for_timeout(900)
        cap(pg, "r-firma-atico")
        firma(pg, dlg(pg).locator("canvas")); boton(pg, "Firmar").click(); pg.wait_for_timeout(900)
    if boton(pg, "Han llegado").count():
        boton(pg, "Han llegado").click(); pg.wait_for_timeout(900)
    for _ in range(3):
        b = dlg(pg).get_by_role("button", name="Apuntar que ya está comunicado")
        if not b.count(): break
        b.first.click(); pg.wait_for_timeout(500)
        dlg(pg).locator("input[name=justificante]").fill("SES-DEMO-0001"); boton(pg, "Apuntar").click(); pg.wait_for_timeout(900)
    cap(pg, "r-parte-atico-hecho"); LOG.append(("INFO", "parte Ático después", txt(dlg(pg), 1500)))
    cierra(pg)
@paso("factura de una salida")
def r_factura(pg):
    nav(pg, "hoy")
    sec = pg.locator("main section").filter(has_text="sin factura").first
    sec.scroll_into_view_if_needed(); LOG.append(("INFO", "salidas sin factura", txt(sec, 900)))
    sec.locator("button").first.click(); pg.wait_for_timeout(900)
    if not boton(pg, "Emitir la factura").count():
        b = boton(pg, "Factura de la estancia")
        if b.count(): b.click(); pg.wait_for_timeout(900)
    cap(pg, "r-factura"); LOG.append(("INFO", "factura (antes)", txt(dlg(pg), 1800)))
    if boton(pg, "Emitir la factura").count():
        boton(pg, "Emitir la factura").click(); pg.wait_for_timeout(900)
        cap(pg, "r-factura-emitida"); LOG.append(("INFO", "factura (después)", dlg(pg).locator("textarea").input_value()[:1800].replace("\n", " | ")))
    cierra(pg)
@paso("asignar limpieza")
def r_limpieza(pg):
    nav(pg, "limpiezas")
    sel = pg.locator("main select[aria-label^='Quién limpia']").first
    sel.select_option(label="Marta Ruiz"); pg.wait_for_timeout(900)
    cap(pg, "r-limpiezas"); LOG.append(("INFO", "limpiezas recepción", txt(pg.locator("main"), 1500)))
@paso("reseña")
def r_resena(pg):
    nav(pg, "limpiezas")
    sec = pg.locator("main section").filter(has_text="Peticiones de reseña").first
    sec.scroll_into_view_if_needed(); cap(pg, "r-resenas", sec); LOG.append(("INFO", "reseñas", txt(sec, 900)))
    b = sec.get_by_role("button", name="Ya la he mandado")
    if b.count(): b.first.click(); pg.wait_for_timeout(800)
@paso("agenda")
def r_agenda(pg):
    nav(pg, "agenda"); cap(pg, "r-agenda"); LOG.append(("INFO", "agenda recepción", txt(pg.locator("main"), 900)))
@paso("caja")
def r_caja(pg):
    nav(pg, "caja"); cap(pg, "r-caja"); LOG.append(("INFO", "caja recepción", txt(pg.locator("main"), 1200)))
@paso("hoy al final")
def r_hoy_fin(pg):
    nav(pg, "hoy"); cap(pg, "r-hoy-fin", entera=True); LOG.append(("INFO", "hoy recepción al final", txt(pg.locator("main"), 2000)))


# ---------- limpieza (Marta Ruiz) ----------
@paso("hoy")
def l_hoy(pg):
    nav(pg, "hoy"); cap(pg, "l-hoy"); cap(pg, "l-hoy-entera", entera=True); LOG.append(("INFO", "hoy limpieza", txt(pg.locator("main"), 1500)))
@paso("mis limpiezas")
def l_mis(pg):
    nav(pg, "limpiezas"); cap(pg, "l-mis"); LOG.append(("INFO", "mis limpiezas", txt(pg.locator("main"), 1500)))
@paso("limpiar una")
def l_limpiar(pg):
    nav(pg, "limpiezas")
    tarjetas = pg.locator("main .tarjeta-limpieza")
    t = tarjetas.filter(has_text="Ático").first if tarjetas.filter(has_text="Ático").count() else tarjetas.first
    t.click(); pg.wait_for_timeout(900); cap(pg, "l-ficha")
    if boton(pg, "Me la quedo").count(): boton(pg, "Me la quedo").click(); pg.wait_for_timeout(800)
    boton(pg, "Empezar").click(); pg.wait_for_timeout(900)
    casillas = dlg(pg).locator("input[type=checkbox]")
    for i in range(max(0, casillas.count() - 1)):  # una se deja sin marcar, con su motivo
        dlg(pg).locator("input[type=checkbox]").nth(i).check(); pg.wait_for_timeout(500)
    dlg(pg).locator("input[type=file]").set_input_files(foto_inventada(pg)); pg.wait_for_timeout(1500)
    dlg(pg).locator("textarea[name=incidencia]").fill("Se ha fundido la bombilla del baño.")
    m = dlg(pg).locator("input[name=sin_hacer_motivo]")
    if m.count(): m.fill("No queda papel higiénico en el carro.")
    cap(pg, "l-limpiando", entera=True)
    boton(pg, "Terminar").click(); pg.wait_for_timeout(900)
    cap(pg, "l-terminada"); LOG.append(("INFO", "aviso", pg.locator("#aviso").inner_text() if pg.locator("#aviso").is_visible() else ""))
@paso("agenda")
def l_agenda(pg):
    nav(pg, "agenda"); cap(pg, "l-agenda"); LOG.append(("INFO", "agenda limpieza", txt(pg.locator("main"), 900)))


# ---------- AP2: llegada de una familia de cuatro, como recepción ----------
CUENTA = {"toques": 0, "teclas": 0, "firmas": 0}
TRAMOS = []


def toca(loc, n=1):
    loc.click(); CUENTA["toques"] += n


def escribe(loc, texto):
    loc.click(); loc.fill(texto); CUENTA["toques"] += 1; CUENTA["teclas"] += len(texto)


def elige(loc, **k):
    loc.select_option(**k); CUENTA["toques"] += 2  # abrir la lista y elegir


def tramo(nombre):
    TRAMOS.append((nombre, CUENTA["toques"], CUENTA["teclas"], CUENTA["firmas"], time.time()))


HOY = date.today()
FAMILIA = [  # inventada: dos adultos, una hija de 15 (firma) y un hijo de 9 (sin firma, con su madre)
    dict(nombre="Andrés", apellido1="Gil", apellido2="Navas", sexo="hombre", documento="DEMO90001", soporte="DEM900001", tipo="dni", nac=f"{HOY.year - 45}-03-14", movil="600000901", correo="andres.gil@ejemplo.invalid"),
    dict(nombre="Paula", apellido1="Ortega", apellido2="Ruiz", sexo="mujer", documento="DEMO90002", soporte="DEM900002", tipo="dni", nac=f"{HOY.year - 43}-07-02", movil="600000902", correo=None),
    dict(nombre="Lucía", apellido1="Gil", apellido2="Ortega", sexo="mujer", documento="DEMO90003", soporte="DEM900003", tipo="dni", nac=f"{HOY.year - 15}-01-20", movil=None, correo=None, parentesco="Hija", acompana="Paula"),
    dict(nombre="Hugo", apellido1="Gil", apellido2="Ortega", sexo="hombre", documento="DEMO90004", soporte="DEM900004", tipo="dni", nac=f"{HOY.year - 9}-09-30", movil=None, correo=None, parentesco="Hijo", acompana="Paula"),
]


def rellena_viajero(pg, v):
    f = dlg(pg).locator("form")
    for campo in ("nombre", "apellido1", "apellido2"): escribe(f.locator(f"input[name={campo}]"), v[campo])
    elige(f.locator("select[name=sexo]"), value=v["sexo"])
    escribe(f.locator("input[name=documento]"), v["documento"]); escribe(f.locator("input[name=soporte]"), v["soporte"])
    elige(f.locator("select[name=tipo_documento]"), value=v["tipo"])
    escribe(f.locator("input[name=nacionalidad]"), "España")
    f.locator("input[name=fecha_nacimiento]").fill(v["nac"]); CUENTA["toques"] += 1; CUENTA["teclas"] += 8  # dd mm aaaa en el teclado
    escribe(f.locator("input[name=residencia_direccion]"), "Calle Inventada 40, 2.º B, 28000")
    escribe(f.locator("input[name=residencia_localidad]"), "Ciudad Demo")
    escribe(f.locator("input[name=residencia_pais]"), "España")
    toca(f.locator("input[name=nc_telefono_fijo]"))
    if v["movil"]: escribe(f.locator("input[name=telefono_movil]"), v["movil"])
    else: toca(f.locator("input[name=nc_telefono_movil]"))
    if v["correo"]: escribe(f.locator("input[name=correo]"), v["correo"])
    else: toca(f.locator("input[name=nc_correo]"))
    if v.get("acompana"):
        elige(f.locator("select[name=acompanante_id]"), label=next(o for o in f.locator("select[name=acompanante_id] option").all_inner_texts() if o.startswith(v["acompana"])))
        escribe(f.locator("input[name=parentesco]"), v["parentesco"])
    toca(f.get_by_role("button", name="Guardar", exact=True)); pg.wait_for_timeout(900)


@paso("AP2 familia de cuatro")
def ap2(pg):
    # Preparación (no se mide): la demo tiene todas las unidades ocupadas esta noche; la dueña da de alta una más.
    t = token("Laura Méndez")
    s, u = api("POST", "/api/unidades", {"nombre": "Segundo", "tipo": "apartamento", "plazas": 4, "habitaciones": 2, "internet": True,
                                          "hora_llegada": "16:00", "hora_salida": "11:00", "direccion": "Calle Inventada 12, 2.º", "codigo_postal": "28000", "localidad": "Ciudad Demo", "pais": "España"}, token=t)
    LOG.append(("INFO", "AP2 unidad de la prueba", f"{s} {u.get('nombre') if isinstance(u, dict) else u}"))
    entra(pg, "Sara Pons"); nav(pg, "reservas")
    t0 = time.time(); tramo("inicio")
    # 1. La reserva, hecha por teléfono unos días antes (directa); se apunta hoy para que hoy sea la llegada.
    toca(pg.locator("main").get_by_role("button", name="Nueva reserva"))
    f = dlg(pg).locator("form")
    escribe(f.locator("input[placeholder^='Buscar por nombre']"), "Andrés Gil Navas")
    toca(f.get_by_role("button", name="Cliente nuevo")); pg.wait_for_timeout(600)
    elige(f.locator("select[name=unidad_id]"), label=next(o for o in f.locator("select[name=unidad_id] option").all_inner_texts() if o.startswith("Segundo")))
    salida = HOY + timedelta(days=3)
    sel = f.locator(".f-dia").nth(1); elige(sel, value=str(salida.day))
    if salida.month != HOY.month: elige(f.locator(".f-mes").nth(1), value=str(salida.month))
    if salida.year != HOY.year: elige(f.locator(".f-anio").nth(1), value=str(salida.year))
    v = f.locator("input[name=viajeros]"); v.click(); v.fill("4"); CUENTA["toques"] += 1; CUENTA["teclas"] += 2  # borrar el 2 y escribir 4
    escribe(f.locator("input[name=precio]"), "390")
    toca(f.get_by_role("button", name="Apuntar la reserva")); pg.wait_for_timeout(1200)
    cap(pg, "ap2-1-reserva"); tramo("reserva")
    # 2. Llegan: los cuatro partes.
    toca(boton(pg, "Parte de viajeros")); pg.wait_for_timeout(900)
    for v in FAMILIA:
        toca(boton(pg, "Añadir viajero")); pg.wait_for_timeout(500)
        rellena_viajero(pg, v)
        if v is FAMILIA[0]: cap(pg, "ap2-2-primer-viajero")
    cap(pg, "ap2-3-cuatro-partes"); tramo("cuatro partes")
    # 3. Documento visto (art. 4.3), uno por uno.
    while boton(pg, "He visto el documento").count():
        toca(boton(pg, "He visto el documento").first); pg.wait_for_timeout(700)
    tramo("documentos vistos")
    # 4. El pago (A.4.d): transferencia hecha al reservar.
    toca(boton(pg, "Apuntar el pago")); pg.wait_for_timeout(500)
    escribe(dlg(pg).locator("input[name=medio]"), "Transferencia")
    dlg(pg).locator("input[name=fecha]").fill(HOY.isoformat()); CUENTA["toques"] += 1; CUENTA["teclas"] += 8
    toca(boton(pg, "Guardar")); pg.wait_for_timeout(900)
    tramo("pago")
    # 5. Firman los tres de 14 años o más (art. 4.2).
    while boton(pg, "Firmar en la tablet").count():
        toca(boton(pg, "Firmar en la tablet").first); pg.wait_for_timeout(900)
        if CUENTA["firmas"] == 0: cap(pg, "ap2-4-firma")
        firma(pg, dlg(pg).locator("canvas")); CUENTA["firmas"] += 1
        toca(boton(pg, "Firmar")); pg.wait_for_timeout(900)
    tramo("firmas")
    # 6. Han llegado (empiezan las 24 horas del art. 6.3 b).
    toca(boton(pg, "Han llegado")); pg.wait_for_timeout(900)
    tramo("han llegado")
    cap(pg, "ap2-5-parte-completo"); LOG.append(("INFO", "AP2 parte", txt(dlg(pg), 2500)))
    LOG.append(("INFO", "AP2 cuenta", f"{CUENTA} en {time.time() - t0:.0f} s de máquina"))
    ant = TRAMOS[0]
    for nombre, to, te, fi, _ in TRAMOS[1:]:
        LOG.append(("INFO", f"AP2 tramo {nombre}", f"toques {to - ant[1]}, teclas {te - ant[2]}, firmas {fi - ant[3]}")); ant = (nombre, to, te, fi)
    _, p = api("GET", f"/api/reservas?desde={HOY.isoformat()}&dias=1", token=t)


def corre(pg, pasos):
    for f in pasos: f(pg)


with sync_playwright() as p:
    nav_ = p.chromium.launch()
    errores = []
    def pagina():
        ctx = nav_.new_context(viewport={"width": W, "height": 900 if W >= 1200 else 1180}, device_scale_factor=1, locale="es-ES", permissions=["clipboard-read", "clipboard-write"])
        pg = ctx.new_page()
        pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errores.append(str(e)))
        return pg
    fugas_limpieza()
    for nombre, pasos in (("Laura Méndez", [d_hoy, d_reservas, d_anulada, d_calendarios, d_conservacion, d_unidades, d_datos, d_limpiezas, d_informes, d_impuestos, d_gestion, d_clientes, d_agenda, d_caja]),
                          ("Sara Pons", [r_hoy, r_atico, r_factura, r_limpieza, r_resena, r_agenda, r_caja, r_hoy_fin]),
                          ("Marta Ruiz", [l_hoy, l_mis, l_limpiar, l_agenda])):
        pg = pagina(); entra(pg, nombre); LOG.append(("INFO", "entra", nombre)); corre(pg, pasos)
        ancho = pg.evaluate("document.documentElement.scrollWidth"); LOG.append(("INFO", f"ancho de página {nombre}", f"{ancho} (pantalla {W})"))
        pg.context.close()
    pg = pagina(); ap2(pg); pg.context.close()
    nav_.close()
for e in LOG: print(" · ".join(x for x in e if x))
print("ERRORES DE CONSOLA:", errores or "ninguno")
