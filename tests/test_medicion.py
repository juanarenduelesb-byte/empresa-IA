"""Q12: medir los 20 casos con un modelo de verdad, con tope de gasto. Aquí no hay red ni clave: la API es falsa."""

import json

import pytest

from varios.config import ajustes
from varios.modelos.adaptador import Adaptador, Precio, ProveedorClaude, ProveedorSimulado
from varios.procesos.reintentos import ErrorClasificado
from varios.seguros.extraccion import simulado_de_casos
from varios.seguros.medicion import informe, la_peticion, los_casos, main, medir, peor_caso, peor_intento

PRECIO = Precio(entrada=2.0, salida=10.0)  # de prueba, no es el de nadie
ORDEN = ["--claude", "modelo-de-prueba", "--precio-entrada", "2", "--precio-salida", "10", "--tope-eur", "5"]
CLAVE = "clave-inventada-de-prueba"


@pytest.fixture()
def con_clave(monkeypatch):
    monkeypatch.setenv("VARIOS_ANTHROPIC_API_KEY", CLAVE)
    ajustes.cache_clear()
    yield
    monkeypatch.undo()
    ajustes.cache_clear()


def _api(codigo=200, cambia=None, tokens=(500, 200)):
    """Una API falsa que contesta lo anotado en el caso, con `cambia` por encima."""
    hechos = {c.mensaje: c.hechos.model_dump(mode="json") for c in los_casos()}
    vistas = []

    def enviar(req, plazo):
        vistas.append(req)
        mensaje = json.loads(json.loads(req.data)["messages"][0]["content"])["mensaje"]
        texto = json.dumps(hechos[mensaje] | (cambia or {}))
        return codigo, {"content": [{"type": "text", "text": texto}], "model": "modelo-de-prueba",
                        "usage": {"input_tokens": tokens[0], "output_tokens": tokens[1]}, "error": {"type": "falso"}}
    return enviar, vistas


def _adaptador(proveedor=None, **k):
    return Adaptador(proveedor or simulado_de_casos(), precio=PRECIO, dormir=lambda _: None, **k)


# --- la orden ---------------------------------------------------------------------------------------------
def test_la_orden_entera_con_una_api_falsa(con_clave, tmp_path, capsys):
    enviar, vistas = _api()
    destino = tmp_path / "medicion.md"
    assert main([*ORDEN, "--guardar", str(destino)], lambda _: "sí", enviar) == 0
    sale = capsys.readouterr().out
    assert len(vistas) == 20 and "Casos con la acción correcta: 20 de 20" in sale and "SIMULADO" not in sale
    assert "0.0600 €" in sale  # 20 × (500 × 2 + 200 × 10) / 1.000.000
    guardado = destino.read_text(encoding="utf-8")
    assert "fecha_ocurrencia | 20" in guardado
    for texto in (sale, guardado):  # ni la clave ni los mensajes
        assert CLAVE not in texto and "Lucía" not in texto


def test_sin_decir_que_si_no_se_manda_nada(con_clave, capsys):
    enviar, vistas = _api()
    for dice in ("", "no", "vale"):
        assert main(ORDEN, lambda _, d=dice: d, enviar) == 1
    assert vistas == [] and "No se ha mandado nada" in capsys.readouterr().out


def test_sin_clave_no_se_llama_a_nada(monkeypatch):
    monkeypatch.setenv("VARIOS_ANTHROPIC_API_KEY", "")
    ajustes.cache_clear()
    enviar, vistas = _api()
    with pytest.raises(SystemExit, match="GUIA-MEDIR"):
        main(ORDEN, lambda _: "sí", enviar)
    ajustes.cache_clear()
    assert vistas == []


def test_una_clave_en_la_orden_se_rechaza_sin_repetirla(capsys):
    with pytest.raises(SystemExit) as e:
        main([*ORDEN, "--clave=sk-ant-inventada"])
    assert "historial" in str(e.value) and "inventada" not in str(e.value) + capsys.readouterr().err


@pytest.mark.parametrize("args", [ORDEN[:2], ORDEN[:6], ORDEN[:-1] + ["0"], ORDEN[:-1] + ["-1"], ORDEN[:-1] + ["nan"],
                                  ["--tope-eur", "1"]])
def test_sin_precio_o_sin_tope_no_se_empieza(args):
    with pytest.raises(SystemExit) as e:
        main(args, lambda _: "sí")
    assert e.value.code == 2  # lo para la orden, no la falta de clave


def test_se_puede_probar_con_un_solo_caso(con_clave):
    enviar, vistas = _api()
    assert main([*ORDEN, "--casos", "s16"], lambda _: "sí", enviar) == 0 and len(vistas) == 1
    with pytest.raises(SystemExit, match="S99"):
        main([*ORDEN, "--casos", "S16,S99"], lambda _: "sí", enviar)


def test_con_la_clave_mala_se_para_a_la_primera(con_clave, capsys):
    enviar, vistas = _api(codigo=401)
    assert main(ORDEN, lambda _: "sí", enviar) == 2
    sale = capsys.readouterr().out
    assert len(vistas) == 1 and "PARADO" in sale and "401" in sale and CLAVE not in sale


# --- el tope ----------------------------------------------------------------------------------------------
def test_nunca_pasa_del_tope_ni_en_el_peor_caso():
    """Un modelo que gasta todo lo que puede: ni así se pasa, y se dice dónde se paró."""
    p = la_peticion(los_casos()[0])
    caro = ProveedorSimulado(lambda _: " ".join(["x"] * p.max_tokens))
    tope = peor_caso(p, _adaptador()) * 3
    m = medir(_adaptador(caro), tope_eur=tope)
    gastado = m.coste_eur + m.reserva_eur
    assert 0 < gastado <= tope and m.sin_llamar and m.sin_llamar[-1] == "S20"
    assert len(m.sin_llamar) + len(m.sin_respuesta) == 20 and "tope" in m.parado and "PARADO" in informe(m)
    # Hasta que no cabe el peor caso de uno más.
    assert gastado + peor_caso(p, _adaptador()) * 1.1 > tope


def test_con_un_tope_menor_que_un_caso_no_se_llama():
    a = _adaptador()
    m = medir(a, tope_eur=0.0001)
    assert a.registro == [] and len(m.sin_llamar) == 20


def test_los_intentos_fallidos_cuentan_por_lo_mas_caro():
    casos = los_casos()[:1]
    falla = simulado_de_casos()
    falla.fallos = [ErrorClasificado("transitorio", "x")] * 2
    m = medir(_adaptador(falla), casos, tope_eur=5)
    assert m.reserva_eur == pytest.approx(2 * peor_intento(la_peticion(casos[0]), PRECIO)) and m.casos_perfectos == 1
    assert "intentos fallidos" in informe(m)


def test_si_todo_falla_tampoco_pasa_del_tope():
    caida = simulado_de_casos()
    caida.fallos = [ErrorClasificado("transitorio", "x")] * 100
    casos = [los_casos()[0]] * 5
    tope = peor_caso(la_peticion(casos[0]), _adaptador()) * 2.5
    m = medir(_adaptador(caida), casos, tope_eur=tope)
    assert 0 < m.reserva_eur <= tope and "tope" in m.parado and len(m.sin_respuesta) == 2


def test_tres_fallos_sueltos_no_paran_la_medicion():
    anotados = {c.mensaje: (c.id, c.hechos.model_dump_json()) for c in los_casos()}

    def responder(p):
        cid, h = anotados[json.loads(p.mensaje)["mensaje"]]
        if cid in ("S01", "S03", "S05", "S07"):
            raise ErrorClasificado("transitorio", "x")
        return h
    m = medir(_adaptador(ProveedorSimulado(responder)), tope_eur=50)
    assert m.parado is None and len(m.sin_respuesta) == 4 and m.casos_perfectos == 16


def test_el_tope_sin_precio_no_vale():
    with pytest.raises(ValueError, match="precio"):
        medir(Adaptador(simulado_de_casos()), tope_eur=1)


def test_si_la_api_no_contesta_se_deja_de_probar():
    caida = simulado_de_casos()
    caida.fallos = [ErrorClasificado("transitorio", "Sin respuesta de la API")] * 100
    m = medir(_adaptador(caida), tope_eur=50)
    assert m.sin_respuesta == ["S01", "S02", "S03"] and len(m.sin_llamar) == 17 and "3 casos seguidos" in m.parado
    caida.fallos = [ErrorClasificado("transitorio", "x")] * 6  # dos casos seguidos no paran nada
    assert medir(_adaptador(caida), tope_eur=50).casos_perfectos == 18


# --- qué se mide ------------------------------------------------------------------------------------------
def _con_cambio(caso_id, **cambios):
    anotados = {c.mensaje: (c.id, c.hechos.model_dump(mode="json")) for c in los_casos()}

    def responder(p):
        cid, h = anotados[json.loads(p.mensaje)["mensaje"]]
        return json.dumps(h | (cambios if cid == caso_id else {}))
    return medir(Adaptador(ProveedorSimulado(responder)))


def test_lo_peligroso_se_cuenta_aparte():
    m = _con_cambio("S08", danos_personales=False)  # no ve al herido y lo da por seguro
    assert m.peligrosos == ["S08"] and m.acciones_bien == 19 and "pasar_a_persona → preparar_parte" in informe(m)
    m = _con_cambio("S08", danos_personales=None)  # dice que no consta: una persona lo confirma antes
    assert m.peligrosos == [] and "danos_personales" in m.acciones_mal["S08"]


def test_un_campo_mal_que_no_cambia_la_accion():
    m = _con_cambio("S01", causa="danos_accidentales")
    assert m.casos_perfectos == 19 and m.acciones_bien == 20


def test_el_informe_dice_por_que_no_valio_la_respuesta():
    m = _con_cambio("S01", causa="inventada por el modelo")
    assert m.motivos == {"S01": "No es lo pedido: causa"} and "inventada por" not in informe(m)


# --- revisión independiente (24/12) ------------------------------------------------------------------------
def test_si_la_respuesta_no_dice_sus_tokens_el_tope_sigue_valiendo(con_clave, capsys):
    enviar, vistas = _api(tokens=(0, 0))
    peor = peor_caso(la_peticion(los_casos()[0]), _adaptador())
    assert main([*ORDEN[:-1], f"{peor * 2.5:.4f}"], lambda _: "sí", enviar) == 2
    assert 1 <= len(vistas) < 20 and "sin contar" in capsys.readouterr().out


def test_un_error_raro_de_la_api_no_pierde_el_informe(con_clave, capsys):
    def enviar(req, plazo):
        return 400, {"error": "texto suelto"}
    assert main(ORDEN, lambda _: "sí", enviar) == 2 and "PARADO" in capsys.readouterr().out

    def roto(req, plazo):
        raise KeyError("x")
    assert main(ORDEN, lambda _: "sí", roto) == 2 and "KeyError" in capsys.readouterr().out


def test_el_parte_que_toca_con_un_dato_mal_se_cuenta_aparte():
    m = _con_cambio("S01", fecha_ocurrencia="2026-11-18")
    assert m.acciones_bien == 20 and m.datos_mal == ["S01"] and "dato equivocado: 1 S01" in informe(m)
    assert _con_cambio("S01", hay_contacto=True).datos_mal == []


# --- NV3 (30/12): cada fallo dice qué ha pasado y qué hacer -------------------------------------------------
def _consejo(m):
    assert m.que_hacer and all(f"QUÉ HACER: {x}" in informe(m) for x in m.que_hacer)
    return " ".join(m.que_hacer)


def _real(respuesta):
    """El adaptador de verdad contra una API que contesta siempre lo mismo."""
    return _adaptador(ProveedorClaude("modelo-de-prueba", clave=CLAVE, enviar=lambda req, plazo: respuesta))


@pytest.mark.parametrize(("codigo", "dice"), [
    (400, "límite de gasto"), (401, "La clave no vale"), (402, "pago"), (403, "permiso"), (404, "ningún modelo"),
    (429, "Espera unos minutos"), (500, "saturado o caído"), (529, "saturado o caído"), (418, "no previsto")])
def test_cada_error_de_la_api_dice_que_hacer(codigo, dice):
    m = medir(_real((codigo, {"error": {"type": "x", "message": "texto de la API"}}, {})), tope_eur=50)
    texto = informe(m)
    assert len(m.que_hacer) == 1 and dice in _consejo(m) and str(codigo) in texto
    assert "texto de la API" not in texto and CLAVE not in texto
    assert "nada que medir" in texto and "inventado |" not in texto  # sin una tabla de ceros


def test_sin_red_y_respuesta_rara_tambien():
    sin_red = simulado_de_casos()
    sin_red.fallos = [ErrorClasificado("transitorio", "Sin respuesta de la API: URLError")] * 9
    assert "conexión a internet" in _consejo(medir(_adaptador(sin_red), tope_eur=50))
    assert "no entiende" in _consejo(medir(_real((200, {"content": "no es una lista"})), tope_eur=50))


@pytest.mark.parametrize(("parada", "texto", "motivo", "dice"), [
    ("max_tokens", '{"remitente": "aseg', "respuesta cortada", "llegó cortada"),
    ("refusal", "", "se negó a contestar", "se negó"),
    ("end_turn", "Claro, aquí tienes", "no es JSON", "forma pedida")])
def test_una_respuesta_que_no_vale_dice_por_que(parada, texto, motivo, dice):
    bloques = [{"type": "thinking", "thinking": "x"}] + ([{"type": "text", "text": texto}] if texto else [])
    r = (200, {"content": bloques,
               "stop_reason": parada, "usage": {"input_tokens": 900, "output_tokens": 50}})
    m = medir(_real(r), los_casos()[:1], tope_eur=5)
    assert m.sin_respuesta == ["S01"] and motivo in m.motivos["S01"] and dice in _consejo(m)
    assert m.reserva_eur == 0 and m.coste_eur > 0  # se cobra lo que dijo que gastó


def test_una_respuesta_cortada_no_vale_aunque_parezca_entera():
    entera = los_casos()[0].hechos.model_dump_json()
    r = (200, {"content": [{"type": "text", "text": entera}], "stop_reason": "max_tokens",
               "usage": {"input_tokens": 9, "output_tokens": 9}})
    assert medir(_real(r), los_casos()[:1]).sin_respuesta == ["S01"]


def test_el_tope_dice_con_que_seguir():
    peor = peor_caso(la_peticion(los_casos()[0]), _adaptador())
    m = medir(_adaptador(), los_casos()[:4], tope_eur=peor * 1.0001)
    assert m.sin_llamar and f"--casos {','.join(m.sin_llamar)}" in _consejo(m) and "No ha fallado nada" in _consejo(m)
    assert "Casos con todos los campos bien" in informe(m)
    assert "No se ha mandado nada" in _consejo(medir(_adaptador(), tope_eur=0.0001))


def test_pararlo_a_mano_no_pierde_lo_hecho():
    anotados = {c.mensaje: (c.id, c.hechos.model_dump_json()) for c in los_casos()}

    def responder(p):
        cid, h = anotados[json.loads(p.mensaje)["mensaje"]]
        if cid == "S03":
            raise KeyboardInterrupt
        return h
    m = medir(_adaptador(ProveedorSimulado(responder)), tope_eur=50)
    assert m.casos_perfectos == 2 and m.sin_llamar[0] == "S03" and "--casos S03," in _consejo(m)


def test_si_todo_va_bien_no_hay_nada_que_hacer():
    assert "QUÉ HACER" not in informe(medir(_adaptador(), tope_eur=50))


def test_los_precios_se_pueden_escribir_con_coma(con_clave, capsys):
    enviar, vistas = _api()
    orden = [*ORDEN[:3], "2,0", "--precio-salida", "10,0", "--tope-eur", "0,5", "--casos", "S01"]
    assert main(orden, lambda _: "sí", enviar) == 0 and "tope: 0.50 €" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main([*ORDEN[:3], "N", *ORDEN[4:]], lambda _: "sí", enviar)
    assert "no es un número" in capsys.readouterr().err and len(vistas) == 1


def test_una_carpeta_que_no_existe_se_dice_antes_de_gastar(con_clave, tmp_path):
    enviar, vistas = _api()
    with pytest.raises(SystemExit, match="No existe la carpeta"):
        main([*ORDEN, "--guardar", str(tmp_path / "no" / "m.md")], lambda _: "sí", enviar)

    def cierra(_):
        raise EOFError
    assert main(ORDEN, cierra, enviar) == 1 and vistas == []


def test_sin_certificados_no_se_culpa_a_la_conexion(monkeypatch):
    """Python 3 de python.org en un Mac, sin instalar sus certificados: falla siempre, y no es la conexión."""
    import ssl
    import urllib.error
    import urllib.request

    llamadas = []

    def abrir(req, timeout):
        llamadas.append(1)
        raise urllib.error.URLError(ssl.SSLCertVerificationError("x"))
    monkeypatch.setattr(urllib.request, "urlopen", abrir)
    m = medir(_adaptador(ProveedorClaude("modelo-de-prueba", clave=CLAVE)), tope_eur=50)
    assert len(llamadas) == 1 and "certificado" in m.parado and "Docker" in _consejo(m)
