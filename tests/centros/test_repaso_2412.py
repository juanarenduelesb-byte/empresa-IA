"""Repaso del 24/12/2026 de lo que nadie había repasado: citas y planes, clases y bonos de Fit, lista de espera,
recepción del Taller, importación, copias, exportación y dosis. Dos agentes que no lo habían escrito reprodujeron cada
fallo; aquí está cada uno con su prueba. Todo inventado.
"""

import base64
import io
import sqlite3
import zipfile
from datetime import date, datetime, timedelta

import pytest
import test_taller_t4 as t4
from centros import (
    agenda,
    animales,
    archivos,
    bonos,
    caja,
    cifrado,
    clases,
    copias,
    db,
    demo,
    ejercicios,
    espera,
    exportar,
    facturacion,
    importar,
    orden_taller,
    perfiles,
    planes,
    recepcion,
)
from centros import app as app_mod
from centros import avisos as avisos_mod
from centros import presupuesto_taller as pt
from centros.caja import Linea, Pago
from centros.clientes import crear_cliente
from centros.errores import DatoNoValido
from fastapi.testclient import TestClient

HOY = date(2027, 1, 11)  # lunes
AHORA = datetime(2027, 1, 11, 9, 0)
PINES = {p["nombre"]: p["pin"] for p in demo.EQUIPO_DEMO}


def centro(sector):
    c = db.abrir(":memory:", hilos=True)
    demo.crear_demo(c, sector, hoy=HOY)
    return c


def persona(c, rol="profesional"):
    return c.execute("SELECT id FROM persona WHERE rol = ? ORDER BY id", (rol,)).fetchone()[0]


# --- Dental: la cita y el tratamiento del plan son el mismo trabajo ------------------------------------------------

def _empaste(c, cliente, precio=6000):
    servicio = c.execute("SELECT id FROM servicio WHERE nombre = 'Empaste'").fetchone()[0]
    plan = planes.crear(c, cliente, persona(c), "Plan inventado")
    linea = planes.anadir_linea(c, plan, servicio, pieza=16, precio_cent=precio)
    planes.presentar(c, plan, persona(c), HOY.isoformat())
    planes.decidir(c, plan, persona(c), dia=HOY.isoformat())
    return servicio, linea


def _cita(c, cliente, servicio):
    h = agenda.primer_hueco(c, servicio, "2027-01-11T09:00")
    cita = agenda.crear_cita(c, cliente, h.persona_id, servicio, h.inicio, sala_id=h.sala_id)
    agenda.marcar_llegada(c, cita, h.inicio)
    return cita


def _cobra(c, cliente, *lineas, importe=6000):
    return caja.cobrar(c, "2027-01-11T12:00", persona(c, "admin"), list(lineas), [Pago("tarjeta", importe)], cliente)


def test_un_empaste_no_se_cobra_por_la_cita_y_por_el_plan():
    c = centro("dental")
    p = crear_cliente(c, "Pac", "Inventado", telefono="600111222")
    servicio, linea = _empaste(c, p)
    cita = _cita(c, p, servicio)
    planes.marcar_hecha(c, linea, persona(c), momento="2027-01-11T10:00:00")  # la pantalla no dice la cita: la busca
    assert c.execute("SELECT cita_id FROM plan_linea WHERE id = ?", (linea,)).fetchone()[0] == cita
    assert [v["cita_id"] for v in avisos_mod.visitas_sin_cobrar(c, HOY + timedelta(days=1)) if v["id"] == p] == [cita]
    ticket = _cobra(c, p, Linea("servicio", servicio, plan_linea_id=linea))
    assert [v for v in avisos_mod.visitas_sin_cobrar(c, HOY + timedelta(days=1)) if v["id"] == p] == []
    with pytest.raises(DatoNoValido, match="ya está cobrada"):
        _cobra(c, p, Linea("servicio", servicio, cita_id=cita))
    caja.anular(c, ticket, "Por probar", persona(c, "admin"), "2027-01-11T12:30")
    _cobra(c, p, Linea("servicio", servicio, cita_id=cita))  # y al revés
    with pytest.raises(DatoNoValido, match="ya está cobrada"):
        _cobra(c, p, Linea("servicio", servicio, plan_linea_id=linea))


def test_si_en_la_cita_se_hizo_otra_cosa_se_cobran_las_dos():
    c = centro("dental")
    p = crear_cliente(c, "Pac", "Inventado", telefono="600111222")
    servicio, linea = _empaste(c, p)
    otro = c.execute("SELECT id, precio_cent FROM servicio WHERE nombre != 'Empaste' AND activo = 1 AND precio_cent > 0"
                     " ORDER BY id LIMIT 1").fetchone()
    cita = _cita(c, p, otro["id"])
    planes.marcar_hecha(c, linea, persona(c), cita_id=cita, momento="2027-01-11T10:00:00")
    _cobra(c, p, Linea("servicio", servicio, plan_linea_id=linea))
    _cobra(c, p, Linea("servicio", otro["id"], cita_id=cita), importe=otro["precio_cent"])


def test_lo_cobrado_del_plan_es_lo_que_se_cobro():
    c = centro("dental")
    p = crear_cliente(c, "Pac", "Inventado", telefono="600111222")
    servicio, linea = _empaste(c, p, 10000)
    planes.marcar_hecha(c, linea, persona(c))
    _cobra(c, p, Linea("servicio", servicio, plan_linea_id=linea, precio_unit_cent=1000), importe=1000)
    assert planes.tratamientos(c, p)["cobrado_cent"] == 1000


def test_la_misma_cita_dos_veces_y_la_hora_mal_escrita():
    c = centro("dental")
    p = crear_cliente(c, "Pac", "Inventado", telefono="600111222")
    servicio = c.execute("SELECT id FROM servicio WHERE nombre = 'Empaste'").fetchone()[0]
    cita = _cita(c, p, servicio)
    with pytest.raises(DatoNoValido, match="dos veces en el ticket"):
        _cobra(c, p, *[Linea("servicio", servicio, cita_id=cita)] * 2, importe=12000)
    precio = c.execute("SELECT precio_cent FROM servicio WHERE id = ?", (servicio,)).fetchone()[0]
    t = caja.cobrar(c, "2027-1-9T9:00", persona(c, "admin"), [Linea("servicio", servicio)],
                    [Pago("tarjeta", precio)], p)
    assert c.execute("SELECT fecha FROM ticket WHERE id = ?", (t,)).fetchone()[0] == "2027-01-09T09:00"


# --- Fit ----------------------------------------------------------------------------------------------------------

@pytest.fixture
def fit():
    c = centro("fit")
    socios = [crear_cliente(c, f"Socio{i}", "Inventado", telefono=f"60000{i:04d}") for i in range(4)]
    return c, socios


def _clase(c, inicio, fin, plazas=5, sala=1):
    tipo = c.execute("SELECT id FROM clase_tipo").fetchone()[0]
    return c.execute("INSERT INTO clase (tipo_id, inicio, fin, sala_id, persona_id, plazas) VALUES (?, ?, ?, ?, ?, ?)",
                     (tipo, inicio, fin, sala, persona(c), plazas)).lastrowid


def _bono(c, socio):
    suelta = c.execute("SELECT id FROM servicio WHERE solo_caja = 1").fetchone()[0]
    return suelta, bonos.crear_bono(c, socio, suelta, 10, 8000, "2027-01-10")


@pytest.mark.parametrize("anula_la_clase", [True, False])
def test_vino_antes_de_empezar_y_luego_se_anula(fit, anula_la_clase):
    c, (socio, *_) = fit
    _, bono = _bono(c, socio)
    clase = _clase(c, "2027-01-11T10:00", "2027-01-11T11:00")
    r = clases.reservar(c, clase, socio, AHORA)["id"]
    casi = AHORA + timedelta(minutes=50)
    clases.marcar_asistencia(c, r, "vino", persona(c), "admin", casi)
    assert bonos.restantes(c, bono) == 9
    if anula_la_clase:
        clases.anular_clase(c, clase, "Avería", persona(c, "admin"), casi)
    else:
        clases.anular_reserva(c, r, casi)
    assert bonos.restantes(c, bono) == 10  # la sesión vuelve
    assert tuple(c.execute("SELECT estado, asistencia FROM reserva_clase WHERE id = ?", (r,)).fetchone()) == (
        "anulada", None)


def test_la_lista_de_espera_no_da_dos_plazas_a_la_misma_hora(fit):
    c, (uno, dos, tres, _) = fit
    a = _clase(c, "2027-01-12T18:00", "2027-01-12T19:00", 1)
    b = _clase(c, "2027-01-12T18:30", "2027-01-12T19:30", 5, 2)
    primera = clases.reservar(c, a, uno, AHORA)["id"]
    clases.reservar(c, a, dos, AHORA)
    clases.reservar(c, a, tres, AHORA)
    clases.reservar(c, b, dos, AHORA)
    subidos = clases.anular_reserva(c, primera, AHORA)["subidos"]
    assert [x["cliente_id"] for x in subidos] == [tres]  # el segundo ya tiene plaza en la otra: sube el siguiente


def test_una_clase_gasta_una_sesion_aunque_se_apunte_en_los_dos_sitios(fit):
    c, (uno, dos, *_) = fit
    clase = _clase(c, "2027-01-11T10:00", "2027-01-11T11:00")
    casi = AHORA + timedelta(minutes=50)
    for socio, lista_primero in ((uno, True), (dos, False)):
        suelta, bono = _bono(c, socio)
        r = clases.reservar(c, clase, socio, AHORA)["id"]
        linea = Linea("servicio", suelta, bono_id=bono)
        if lista_primero:
            clases.marcar_asistencia(c, r, "vino", persona(c), "admin", casi)
            with pytest.raises(DatoNoValido, match="al pasar lista"):
                caja.cobrar(c, "2027-01-11T10:05", persona(c, "admin"), [linea], [], socio)
        else:
            caja.cobrar(c, "2027-01-11T09:45", persona(c, "admin"), [linea], [], socio)
            clases.marcar_asistencia(c, r, "vino", persona(c), "admin", casi)
        assert bonos.restantes(c, bono) == 9


def test_un_festivo_no_tiene_clases(fit):
    c, _ = fit
    tipo = c.execute("SELECT id FROM clase_tipo").fetchone()[0]
    dia = HOY + timedelta(days=3)
    c.execute("INSERT INTO clase_horario (tipo_id, dia_semana, hora, duracion_min, sala_id, persona_id, plazas, desde,"
              " creado) VALUES (?, ?, '10:00', 60, 1, ?, 5, ?, ?)",
              (tipo, dia.weekday(), persona(c), HOY.isoformat(), HOY.isoformat()))
    c.execute("INSERT INTO festivo (fecha, motivo, creado_por, creado_en) VALUES (?, 'Festivo local', 1, ?)",
              (dia.isoformat(), HOY.isoformat()))
    clases.asegurar(c, dia, dia + timedelta(days=7), HOY)
    hay = {f[0] for f in c.execute("SELECT DISTINCT substr(inicio, 1, 10) FROM clase")}
    assert dia.isoformat() not in hay and (dia + timedelta(days=7)).isoformat() in hay


def test_un_pin_nuevo_cierra_la_sesion_del_socio(fit, monkeypatch):
    c, (socio, *_) = fit
    monkeypatch.setattr(app_mod, "_ahora", lambda: AHORA.isoformat(timespec="minutes"))
    http = TestClient(app_mod.crear_app(c))
    p = c.execute("SELECT id, nombre FROM persona WHERE rol = 'admin'").fetchone()
    tok = http.post("/api/sesion", json={"persona_id": p["id"], "pin": PINES[p["nombre"]]}).json()["token"]
    jefe = {"Authorization": "Bearer " + tok}
    k = http.post(f"/api/clientes/{socio}/acceso-socio", headers=jefe).json()
    s = http.post("/api/socio/sesion", json={"codigo": k["codigo"], "pin": k["pin"]}).json()["token"]
    suyo = {"Authorization": "Bearer " + s}
    assert http.get("/api/socio/clases", headers=suyo).status_code == 200
    http.post(f"/api/clientes/{socio}/acceso-socio", headers=jefe)
    assert http.get("/api/socio/clases", headers=suyo).status_code == 401


@pytest.mark.parametrize("caduca", ["hola", ""])
def test_la_caducidad_de_un_bono(fit, caduca):
    c, (socio, *_) = fit
    suelta, _ = _bono(c, socio)
    with pytest.raises(DatoNoValido, match="no es una fecha"):
        bonos.crear_bono(c, socio, suelta, 3, 100, "2027-01-10", caduca)
    b = bonos.crear_bono(c, socio, suelta, 3, 100, "2027-01-10", "20270201")
    assert c.execute("SELECT caduca FROM bono WHERE id = ?", (b,)).fetchone()[0] == "2027-02-01"


@pytest.mark.parametrize("hora", [" 9:00", "+9:00", "24:00", "1٣:00", "9:00", None])
def test_horas_que_no_valen(hora):
    with pytest.raises(DatoNoValido, match="10:30"):
        clases._hora(hora)
    assert clases._hora("09:05") == "09:05"


def test_quitar_las_series_de_un_ejercicio():
    c = centro("fisio")
    e = ejercicios.crear(c, "Puente inventado", "Sube y baja", persona(c), series=3)
    ejercicios.cambiar(c, e, nombre="Puente")
    assert c.execute("SELECT series FROM ejercicio WHERE id = ?", (e,)).fetchone()[0] == 3
    ejercicios.cambiar(c, e, series=None)
    assert c.execute("SELECT series FROM ejercicio WHERE id = ?", (e,)).fetchone()[0] is None


# --- Veterinaria ---------------------------------------------------------------------------------------------------

def test_la_lista_de_espera_distingue_el_quirofano():
    c = centro("veterinaria")
    salas = {q: c.execute("SELECT id FROM sala WHERE quirofano = ? AND activa = 1", (q,)).fetchone()[0] for q in (0, 1)}
    for q in (0, 1):
        servicio = c.execute("SELECT id FROM servicio WHERE quirofano = ? AND necesita_sala = 1 AND activo = 1 ORDER BY"
                             " duracion_min LIMIT 1", (q,)).fetchone()[0]
        espera.apuntar(c, 1, servicio, persona(c), desde=HOY.isoformat())
    for liberada in salas.values():
        for x in espera.candidatos(c, "2027-01-12T10:00", persona(c), liberada, ahora="2027-01-11T09:00"):
            q = c.execute("SELECT quirofano FROM servicio WHERE id = ?", (x["servicio_id"],)).fetchone()[0]
            assert x["sala_id_hueco"] == salas[q]


def test_dosis_repetidas_y_de_dias_imposibles():
    c = centro("veterinaria")
    u = persona(c)
    a = animales.crear(c, 1, {"nombre": "Prueba", "especie": "perro", "fecha_nacimiento": "2026-12-01"}, u,
                       momento=AHORA)
    pauta = animales.pautas(c, "perro")[0]["id"]
    d = animales.aplicar(c, a, pauta, u, momento=AHORA)
    with pytest.raises(DatoNoValido, match="ya está apuntada ese día"):
        animales.aplicar(c, a, pauta, u, momento=AHORA)
    animales.aplicar(c, a, pauta, u, lote="L-2", corrige_id=d, momento=AHORA)  # corregirla, sí
    with pytest.raises(DatoNoValido, match="antes de que naciera"):
        animales.aplicar(c, a, pauta, u, fecha="2020-01-01", momento=AHORA)
    with pytest.raises(DatoNoValido, match="cartilla"):
        animales.cambiar_pauta(c, pauta, tipo="desparasitacion_externa")
    animales.cambiar_pauta(c, pauta, intervalo_dias=200)
    animales.cambiar(c, a, {"baja": "fallecido"}, hoy=HOY)
    with pytest.raises(DatoNoValido, match="dado de baja"):
        animales.aplicar(c, a, animales.pautas(c, "perro")[1]["id"], u, momento=AHORA + timedelta(days=30))


# --- Taller: recepción y resguardo ---------------------------------------------------------------------------------

@pytest.fixture
def taller():
    c = db.abrir(":memory:")
    demo.crear_demo(c, "taller", hoy=t4.HOY)
    facturacion.datos_emisor(c, "B00000000", "Calle Inventada 12, bajo · 28000 Ciudad Demo")
    return c


def test_lo_que_dice_el_presupuesto_aceptado_no_se_cambia_en_la_recepcion(taller):
    c = taller
    o = t4._con_trabajos(c, t4._orden(c))
    pt.aceptar(c, t4._presentar(c, o), t4._persona(c), t4.FIRMA_CLIENTE, "Cliente Uno", momento=t4.MOMENTO)
    antes = c.execute("SELECT entrega_prevista, km_entrada FROM orden WHERE id = ?", (o,)).fetchone()
    for datos in ({"entrega_prevista": "2027-03-31"}, {"km": antes["km_entrada"] + 500}):
        with pytest.raises(DatoNoValido, match="14.2"):
            recepcion.cambiar(c, o, t4._persona(c, "profesional"), datos, momento=t4.MOMENTO)
    recepcion.cambiar(c, o, t4._persona(c), {"observaciones": "Rayón en la puerta", "km": antes["km_entrada"],
                                             "entrega_prevista": antes["entrega_prevista"]}, momento=t4.MOMENTO)
    ahora = c.execute("SELECT entrega_prevista, km_entrada FROM orden WHERE id = ?", (o,)).fetchone()
    assert tuple(ahora) == tuple(antes)


def test_entregado_sin_firmar_la_recepcion_no_dice_que_se_firmo(taller):
    c, u = taller, t4._persona(taller)
    o = t4._con_trabajos(c, t4._orden(c))
    pt.emitir_resguardo(c, o, u, "presupuesto", "2027-01-13", t4.FIRMA, t4.DOMICILIO, momento=t4.MOMENTO)
    with pytest.raises(DatoNoValido, match="resguardo de depósito"):
        recepcion.anular(c, o, u, "El cliente se lo lleva", momento=t4.MOMENTO)
    pt.rechazar(c, t4._presentar(c, o), u, momento=t4.MOMENTO)
    orden_taller.entregar(c, o, u, "Cliente Uno", t4.FIRMA_CLIENTE, momento=t4.MOMENTO)
    texto = orden_taller.documento_entrega(c, o)["documento"]
    assert "La recepción no se firmó" in texto and "según la recepción firmada" not in texto
    with pytest.raises(DatoNoValido, match="ya no cambia"):
        recepcion.cambiar(c, o, u, {"observaciones": "Tarde"}, momento=t4.MOMENTO)


def test_la_exportacion_lleva_las_fotos_de_las_ordenes(taller, tmp_path):
    c, u = taller, t4._persona(taller)
    foto = demo.foto_coche_demo(3, True)
    recepcion.foto(c, tmp_path, t4._orden(c), base64.b64encode(foto).decode(), u, momento=t4.MOMENTO)
    z = zipfile.ZipFile(io.BytesIO(exportar.exportar(c, u, tmp_path, con_vehiculos=True)[1]))
    assert [z.read(n) for n in z.namelist() if n.startswith("archivos/")] == [foto]


# --- Importar ------------------------------------------------------------------------------------------------------

def test_las_comillas_dobladas_que_llegan_tarde_no_pierden_texto():
    csv = "Nombre;Teléfono;Notas;NIF\n" + "".join(f'N{i};{600200000 + i};"nota; {i}";\n' for i in range(600))
    filas = importar._csv((csv + 'Zoe;600999888;"dice ""hola""; y ya";00000000T\n').encode())
    assert filas[-1] == ["Zoe", "600999888", 'dice "hola"; y ya', "00000000T"]


def test_un_csv_que_no_se_puede_leer_lo_dice():
    malo = 'Nombre;Teléfono;Notas\n"Ana;600111222;x\n' + "Pepe;600111333;nota larga\n" * 8000
    with pytest.raises(DatoNoValido, match="comillas sin cerrar"):
        importar._csv(malo.encode())


def test_los_decimales_de_excel_no_son_millares():
    for celda, euros in (("24.793", 2479), ("0.125", 12), ("1234.5", 123450), ("12", 1200), ("-0.5", None)):
        texto = importar._numero_excel(celda, False)
        if euros is not None:
            assert importar.centimos(texto, "Precio") == euros
    assert importar.centimos("1.234,50", "Precio") == 123450 and importar.centimos("24.793", "Precio") == 2479300


def test_fechas_de_dos_cifras_y_numeros_raros():
    assert importar.fecha("15/03/85", "Fecha de nacimiento") == "1985-03-15"
    assert importar.fecha("15/03/31", "Próxima ITV", futura=True) == "2031-03-15"
    for v in ("nan", "inf", "1e400"):
        with pytest.raises(DatoNoValido):
            importar.entero(v, "Stock")
        with pytest.raises(DatoNoValido):
            importar.centimos(v, "Precio")


def test_importar_dos_veces_los_mismos_bonos_no_los_duplica():
    c = centro("fisio")
    perfil = perfiles.cargar("fisio")
    cliente = c.execute("SELECT TRIM(nombre || ' ' || IFNULL(apellidos, '')) FROM cliente").fetchone()[0]
    servicio = c.execute("SELECT nombre FROM servicio").fetchone()[0]
    filas = [["Cliente", "Servicio", "Sesiones", "Usadas", "Precio", "Fecha"],
             [cliente, servicio, "10", "3", "300", "01/12/2026"]]
    columnas = {"cliente": 0, "servicio": 1, "sesiones": 2, "usadas": 3, "precio": 4, "vendido": 5}
    v = importar.vista(c, "bonos", filas, columnas, perfil=perfil)
    assert v["filas"][0]["estado"] == "nueva", v
    c.execute("INSERT INTO bono (cliente_id, servicio_id, sesiones_total, sesiones_usadas, precio_cent, vendido)"
              " SELECT 1, id, 10, 4, 30000, '2026-12-01' FROM servicio LIMIT 1")  # ya importado, y gastó una más
    assert importar.vista(c, "bonos", filas, columnas, perfil=perfil)["filas"][0]["estado"] == "repetida"


# --- Copias --------------------------------------------------------------------------------------------------------

def _ordenador(tmp_path, nombre, nube, sector="estetica"):
    carpeta = tmp_path / nombre
    carpeta.mkdir()
    c = db.abrir(carpeta / "centro.sqlite")
    demo.crear_demo(c, sector)
    copias.poner_config(c, str(nube), 30)
    return c, carpeta / "archivos", cifrado.clave_de(c)


def test_las_fotos_se_recuperan_despues_de_cambiar_dos_veces_de_ordenador(tmp_path):
    nube = tmp_path / "nube"
    nube.mkdir()
    a, fotos_a, clave_a = _ordenador(tmp_path, "a", nube)
    foto = archivos.escribir(fotos_a, b"\xff\xd8\xffUNA FOTO")
    t = datetime(2026, 12, 1, 21)
    uno = copias.hacer(a, nube, "noche", t, fotos_a, clave=clave_a)
    b, fotos_b, clave_b = _ordenador(tmp_path, "b", nube)
    r = copias.restaurar(b, uno["nombre"], fotos_b, t + timedelta(days=1), clave=clave_a, clave_centro=clave_b)
    assert r["archivos_sin_traer"] == 0
    dos = copias.hacer(b, nube, "noche", t + timedelta(days=2), fotos_b, clave=clave_b)
    d, fotos_d, clave_d = _ordenador(tmp_path, "d", nube)  # el tercero solo tiene la clave del segundo
    r = copias.restaurar(d, dos["nombre"], fotos_d, t + timedelta(days=3), clave=clave_b, clave_centro=clave_d)
    assert archivos.leer_huella(fotos_d, foto) == b"\xff\xd8\xffUNA FOTO" and r["aviso"] is None
    for c in (a, b, d):
        c.close()


def test_si_faltan_fotos_por_la_clave_se_avisa(tmp_path):
    nube = tmp_path / "nube"
    nube.mkdir()
    a, fotos_a, clave_a = _ordenador(tmp_path, "a", nube)
    archivos.escribir(fotos_a, b"\xff\xd8\xffUNA FOTO")
    copias.hacer(a, nube, "noche", datetime(2026, 12, 1, 21), fotos_a, clave=clave_a)
    b, fotos_b, clave_b = _ordenador(tmp_path, "b", nube)
    suya = copias.hacer(b, nube, "manual", datetime(2026, 12, 2, 21), fotos_b, clave=clave_b)
    r = copias.restaurar(b, suya["nombre"], fotos_b, datetime(2026, 12, 3), clave=clave_b, clave_centro=clave_b)
    assert r["archivos_sin_traer"] == 1 and "otra clave" in r["aviso"]
    a.close(), b.close()


def test_dos_centros_en_la_misma_carpeta_no_se_borran_las_copias(tmp_path):
    nube = tmp_path / "nube"
    nube.mkdir()
    x, _, clave_x = _ordenador(tmp_path, "x", nube)
    y, _, clave_y = _ordenador(tmp_path, "y", nube, "veterinaria")
    t = datetime(2026, 10, 1, 21)
    suyas = [copias.hacer(x, nube, "noche", t + timedelta(days=i), clave=clave_x, dias=30)["nombre"] for i in range(3)]
    for i in range(6):
        copias.hacer(y, nube, "noche", t + timedelta(days=40 + i), clave=clave_y, dias=30)
    assert set(suyas) <= {c["nombre"] for c in copias.listar(nube)}
    # Que el otro haya hecho la suya esta noche no cuenta como mía.
    assert copias.toca_copia_nocturna(x, t + timedelta(days=45, hours=1))
    assert not copias.toca_copia_nocturna(y, t + timedelta(days=45, hours=1))
    assert copias.resumen(x, t + timedelta(days=45))["aviso"]
    x.close(), y.close()


def test_una_copia_que_no_se_puede_poner_al_dia_no_toca_la_base(tmp_path):
    nube = tmp_path / "nube"
    nube.mkdir()
    c, _, _ = _ordenador(tmp_path, "a", nube)
    hecha = copias.hacer(c, nube, "manual")["nombre"]
    rota = sqlite3.connect(nube / hecha)
    rota.execute("PRAGMA user_version = 73")  # volvería a crear tablas que ya están
    rota.commit()
    rota.close()
    crear_cliente(c, "Nuevo", "Inventado", telefono="600111222")
    version = c.execute("PRAGMA user_version").fetchone()[0]
    with pytest.raises(DatoNoValido, match="No se ha tocado nada"):
        copias.restaurar(c, hecha)
    assert c.execute("PRAGMA user_version").fetchone()[0] == version
    assert c.execute("SELECT 1 FROM cliente WHERE nombre = 'Nuevo'").fetchone()
    c.close()
    db.abrir(tmp_path / "a" / "centro.sqlite").close()


def test_la_carpeta_de_copias_con_un_caracter_invisible():
    with pytest.raises(DatoNoValido, match="no se ve"):
        copias.comprobar_carpeta("/tmp/co\x00pias")


def test_firmar_la_proteccion_de_datos_no_es_aceptar_publicidad():
    s = importar.sugerir("clientes", ["Nombre", "Teléfono", "LOPD"])
    assert "acepta_comunicaciones" not in s and s["nombre"] == 0
