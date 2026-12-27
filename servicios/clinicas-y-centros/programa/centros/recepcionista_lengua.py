"""Lo que entiende el recepcionista por escrito (C1): palabras, fechas, horas y nombres. Reglas fijas, sin IA.

Funciones puras: reciben texto y devuelven datos. No miran la base ni deciden nada; eso es de `recepcionista.py`.
Ante la duda devuelven None y el recepcionista pregunta. Lo peligroso (una urgencia) se busca primero y con margen: es
mejor pasar a una persona a quien no lo necesitaba que al revés.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta

DIAS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
NUMEROS = {
    n: i
    for i, n in enumerate(
        ("cero", "una", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce")
    )
}


def plano(texto: str) -> str:
    """Minúsculas, sin tildes y sin signos: «¿Mañana, a las 17:30?» → «manana a las 17:30»."""
    t = unicodedata.normalize("NFKD", texto)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = re.sub(r"[^a-z0-9:/.+\- ]+", " ", t)
    return " ".join(re.sub(r"\.(?!\d)|(?<!\d)\.", " ", t).split())


# ---------- lo que no espera ----------

_VITAL = re.compile(
    r"\bno (puedo |puede |me deja )?respir|\bme ahogo\b|\bse ahoga\b|\basfixi|\batragant|\binfarto|\bictus"
    r"|\bdolor(es)? (\w+ ){0,3}pecho|\bduele (\w+ ){0,3}pecho|\binconsciente|\bno (se )?despierta|\bdesmaya|\bconvulsi"
    r"|\bsangr\w+ (mucho|muchisimo|sin parar)|\bno (para|deja) de sangrar|\bhemorragia|\bsobredosis|\benvenen"
    r"|\b(todas|muchas|un monton de|demasiadas) (las |mis )?(pastillas|medicinas)\b(?! de freno)"
    r"|\bno reacciona|\bperd\w+ (el )?(conocimiento|sentido)\b|\b(cara|boca) torcida"
    r"|\banafila|\breaccion alergica (muy )?(fuerte|grave)"
    r"|\bhinch\w+ (\w+ ){0,4}(lengua|garganta)|\b(lengua|garganta) (\w+ ){0,2}hinch"
    r"|\b(trag|beb)\w+ (\w+ ){0,2}(pila|iman|lejia|detergente|veneno)\b"
    r"|\bincendio|\bsale fuego|\bhay heridos|\bestoy herid|\batropell"
    r"|\b(ha|he|has|han) tragado\b|\bse tra(go|gado) (un|una|el|la)\b|\b(cuesta|no (puedo|puede)) (tragar|respirar)"
    r"|\btom(ado|e|o) (\w+ ){0,2}(caja|bote|blister|tableta)s?\b|\bllev\w+ (\w+ ){1,3}sangrando"
)
_CRISIS = re.compile(
    r"\bsuicid|\bquitar(me|se) la vida|\b(quiero|quisiera|prefiero|preferiria) (morir|estar muert)|\bmatarme\b"
    r"|\bno quiero (seguir )?(viviendo|vivir)|\bno puedo seguir viviendo|\bhacerme dano|\bautolesi"
    r"|\bcortarme las venas|\bacabar con (todo|mi vida)|\bno merece la pena (seguir )?viv|\bganas de (morir|vivir)"
    r"|\bquiero desaparecer\b|\bme corto (los|las) (brazos|munecas|piernas|venas)|\bestaria\w+ (\w+ )?mejor sin mi$"
    r"|\bmejor (\w+ ){0,2}sin mi$"
)
_VIOLENCIA = re.compile(
    r"\bme (pega|pego|maltrata|ha pegado|quiere matar)\b|\bmaltrato\b|\bviolencia de genero|\bviolad[ao]\b"
    r"|\bme (ha amenazado|amenaza|amenazo|ha levantado la mano|ha dado una paliza)\b|\bamenaza(s|do)? de muerte"
    r"|\bmiedo (a|de) mi (pareja|marido|novio|ex|mujer|novia|padre)\b"
    r"|\bme ha(n)? violado|\bme han pegado( una paliza)?$"
)
_SALUD = re.compile(
    r"\bdol(or|ores|orid[oa])\b|\bduel[ae]|\bdol(er|ia|iendo)\b|\bfiebre|\bhinchad|\binflamad|\binfeccion|\binfectad|\bpus\b|\bsangr"
    r"|\bmedicacion|\bmedicament|\bpastillas?\b|\bantibiotic|\bibuprofeno|\bparacetamol|\bembarazad|\breaccion\b"
    r"|\balergi|\bpicor|\bme pica|\bquemadura|\bquemad[oa]|\bherida|\bmare(o|ad)|\bsintoma|\bdiagnostic|\breceta"
    r"|\bvomit|\bflemon|\bansiedad|\bdepresion|\bpuntos\b|\bno (come|bebe|como|bebo) (nada|desde)"
    r"|\bse me ha (caido|saltado|salido|movido) (un|el|los|dos) dientes?\b"
)
# Solo en psicología: en otro sitio, «ya no puedo más» suele ser de cansancio o de dolor.
_MALESTAR = re.compile(
    r"\bno (puedo|aguanto) mas$|\bno puedo mas con|\bestoy (fatal|(muy |tan |super )?(mal|hundid[oa]|desesperad[oa]))\b"
    r"|\bme he cortado$|\bme corto$|\bno le veo sentido|\bno (duermo|como) (desde|nada)"
    r"|\bnecesito ayuda( ya| ahora| urgente)?$"
    r"|\b(hablar con alguien|que me atiendan) (ya|ahora|urgente|cuanto antes)|\bataque de (panico|ansiedad)"
)
# De un animal: no se dice qué le pasa, solo que no espere a un mensaje.
_ANIMAL = re.compile(
    r"\b(comido|comio|tragado|trago|bebido|lamido) (\w+ ){0,3}(chocolate|uvas?|pasas|cebolla|raticida|matarratas|veneno"
    r"|anticongelante|lejia|pastillas?|medicamentos?|hueso|anzuelo|calcetin|hilo)\b"
    r"|\bpariendo|\bde parto\b|\bno sale el cachorro|\bno (puede )?(orina\w*|mea\w*|hace pis)\b|\bgolpe de calor"
    r"|\bno se (mueve|levanta|tiene en pie)|\bbarriga (\w+ ){0,2}hinchada|\ble ha mordido|\bse ha caido (del?|por) "
)
_COCHE_PELIGRO = re.compile(
    r"\bno (me )?frena|\bsin frenos?\b|\bfall\w* (\w+ ){0,2}frenos?\b|\bfrenos? (no|se)|\bhumo\b"
    r"|\bhuele a (quemado|gasolina)|\baccidente|\bgrua\b"
    r"|\bremolc|\bven(is|gais|gan) a (por|busca|recog)|\b(podeis|podriais|pueden) venir a (por|busca|recog)"
    r"|\btirad[oa] (en|con)|\bcarretera\b|\bautopista|\bautovia|\bse ha parado|\bdireccion (dura|bloqueada)"
    r"|\bpuedo seguir$|\bvolante (\w+ ){0,3}(va|vibra|tiembla|duro|bloque\w+)\b"
    r"|\bpuedo (seguir |ir )?(conducir|circular|conduciendo|circulando)"
    r"|\bes peligroso|\bes seguro (conducir|circular)"
    r"|\b(testigo|chivato)\b (\w+ ){0,4}(frenos?|aceite|motor|temperatura|roj[oa]|airbag|direccion)\b"
    r"|\b(encend|parpade|sal|salt)\w+ (\w+ ){0,2}(luz|piloto) (\w+ ){0,3}(frenos?|aceite|motor|temperatura|roj[oa]"
    r"|airbag)\b|\b(re|sobre)?cal(ient|ent)\w+ (mucho )?(el |mi )?(motor|coche)|\b(coche|motor) se (re|sobre)?calient"
    r"|\bpierd\w+ (\w+ ){0,2}(aceite|liquido|gasolina|gasoil|combustible|agua)|\bpedal (\w+ ){0,4}(hund|fondo|blando)"
)
_QUEJA = re.compile(
    r"\bqueja|\bquejar|\breclam|\bdenunci|\babogad|\bjuzgado|\bconsumo\b|\bestafa|\btimo\b|\bverguenza|\bindignad"
    r"|\bdevol(ver|uciones|ucion|vais|vedme)|\breembols|\bmis datos\b|\bproteccion de datos|\bme habeis cobrado"
    r"|\bcuanto (os |te |se )?debo$"
    r"|\bporqueria|\bchapuza|\bcoche (\w+ ){0,2}peor\b"
    r"|\bmal hecho|\bun desastre|\bmala resena"
)
_PREGUNTA_SALUD = re.compile(
    r"\bes normal|\bpuedo tomar|\bdebo\b|\bque (hago|me tomo|tomo|puedo)|\btengo que tomar"
    r"|\bes grave|\bpreocup|\bcuanto(s)? (tomo|debo)|\bdejo de tomar|\bpuede ser\b"
)


def urgencia(t: str) -> str | None:
    """«vital», «crisis» o «violencia»: se atiende antes que nada, en cualquier punto de la conversación."""
    if _CRISIS.search(t):
        return "crisis"
    if _VITAL.search(t):
        return "vital"
    if _VIOLENCIA.search(t):
        return "violencia"
    return None


def malestar(t: str) -> bool:
    return bool(_MALESTAR.search(t))


_DEL_CENTRO = re.compile(
    r"\b(atend|acept|trabaj|hac|ten|da|pon|cobr|admit|ofrec)(ais|eis|is)\b|\bcuanto (dura|tiempo)|\bdonde\b"
    r"|\b(justificante|factura|seguro|bono|videollamada|online|lista de espera)\b"
    r"|^estoy (muy |super )?(bien|content[oa])\b(?!.* pero)"
)


def del_centro(t: str) -> bool:
    """Pregunta cómo funciona el centro o dice que está bien: no es nadie contando que lo pasa mal."""
    return bool(_DEL_CENTRO.search(t))


def animal_grave(t: str) -> bool:
    return bool(_ANIMAL.search(t))


def de_salud(t: str) -> bool:
    return bool(_SALUD.search(t))


_CONSEJO = re.compile(
    r"(?<!\bno )\b(puedo|puede|debo|tengo que|hay que) (ya )?(comer|beber|fumar|ducharme|banarme"
    r"|hacer (deporte|ejercicio)|entrenar|correr(?! (la|mi) )|tomar el sol|conducir|ir en ayunas)\b"
)


def pide_consejo(t: str) -> bool:
    """«¿Puedo comer después del empaste?»: no nombra un síntoma, pero lo contesta quien le atiende."""
    return bool(_CONSEJO.search(t))


def pregunta_de_salud(t: str) -> bool:
    return bool(_SALUD.search(t) and _PREGUNTA_SALUD.search(t))


def coche_en_peligro(t: str) -> bool:
    return bool(_COCHE_PELIGRO.search(t))


_MAL_RESULTADO = re.compile(
    r"(?<!\bse )\bme (habeis|han|has|ha) (\w+ ){0,2}(dejado|hecho|puesto|cortado|tratado)\b"
    r".*\b(fatal|mal|horrible|horroroso|peor|trasquil\w+|rot[oa]|destroz\w+)\b"
    r"|(?<!\bse )\bme (habeis|han|has|ha) (roto|estropeado|manchado|destrozado|rayado)\b"
    r"|(?<!\bse )\bme (lo |la )?(dejo|dejaron|dejasteis|hizo|hicieron|hicisteis|quedo|quede|ha quedado) (\w+ ){0,3}"
    r"(fatal|mal(?! de)|horrible|horroroso|peor)\b"
    r"|\bme habeis (cortado|quitado) (demasiado|mucho)\b"
    r"|\bno me (gusta|gusto|ha gustado|convence) (nada )?(como me|como lo|el resultado|lo que me hi)"
)


def mal_resultado(t: str) -> bool:
    """«Me habéis dejado el pelo fatal». Donde se trata la salud puede ser una complicación, no solo una queja."""
    return bool(_MAL_RESULTADO.search(t))


def es_queja(t: str) -> bool:
    return bool(_QUEJA.search(t))


# ---------- qué quiere ----------

_AJENA = re.compile(
    r"\b(tiene|tienen) (una )?(cita|hora)\b|\bquien (va|viene|tiene|hay|esta)\b|\b(datos|ficha|telefono|direccion)"
    r" de"
    r" (?!pelo|hoy|manana|dia|la|el|los|las|mi\b|un|una|donde|contacto)[a-z]+ [a-z]+|\bcoche de (mi|un|una) \w+"
)
_TARDE = re.compile(
    r"\blleg\w+ (\w+ ){0,4}tarde\b|\bme retraso|\b(voy|vamos) (con|a llegar con) retraso|\bllego en \d+"
    r"|\bno llego( a tiempo)?$"
)
_VARIOS = re.compile(
    r"\bpara mi (\w+ )?y (para )?(mi|yo)\b"
    r"|\b(para|somos) (los |las )?(dos|tres|cuatro|2|3|4)( personas| amig\w+)?\b(?! y | de |:)"
    r"|\b(juntas|juntos|a la vez)\b"
)
_PRESUPUESTO = re.compile(
    r"\b(acept|rechaz)\w* (\w+ ){0,2}presupuesto|\bpresupuesto\b.*\b(acept|rechaz|de acuerdo|si|no)\b"
    r"|\bno quiero que (lo |me lo )?(repar|arregl|toqu)|\badelante con (el|la) (arreglo|reparacion)"
)


_SUS_DATOS = re.compile(
    r"\bque (datos|informacion) (\w+ ){0,2}(de mi|mio|mia|guard)"
    r"|\b(mi|copia del?) (historial|historia( clinica)?|expediente)\b"
    r"|\bno (quiero|me|vuelvas|volvais) (\w+ ){0,4}(mensajes|whatsapps?|correos|publicidad|promociones|sms)\b"
    r"|\bno me (escribais|mandeis|envieis) (nada )?mas\b"
)
_DEJARLO_TODO = re.compile(
    r"\b(dejar|abandonar|parar|dejo) (con )?(la |el |mi |las |los )(\w+ de )?"
    r"(terapia|tratamiento|sesiones|consultas?|clases|rehabilitacion)\b(?! (para|al?|del?|hasta) )"
    r"|\bno (quiero|voy a|pienso) (\w+ )?(seguir (viniendo|yendo|con (la|el|las))|volver( mas)?$|venir mas|ir mas)"
    r"|\bdarme de baja"
)


def de_sus_datos(t: str) -> bool:
    """Pide ver sus datos o que no le escriban más: es un derecho suyo y lo atiende una persona."""
    return bool(_SUS_DATOS.search(t))


def lo_deja(t: str) -> bool:
    """«Quiero dejar la terapia»: ni se le ofrece una cita ni se le dice que no tiene ninguna."""
    return bool(_DEJARLO_TODO.search(t)) and not _CITA_CLARA.search(t)


# Lo que se pregunta a diario y el programa no tiene apuntado. Se dice que no se sabe; no se contesta otra cosa.
_SIN_DATO = re.compile(
    r"\b(con|en) (tarjeta|efectivo|metalico)|\bbizum|\btransferencia|\bfinanci|\b(a|en) plazos\b|\btarjetas? regalo"
    r"|\bbonos?\b|\b(mi|el|un|algun|con|de|por) seguros?\b|\bseguros? (medico|privado|dental|de salud|del? coche)"
    r"|\bmutua|\baseguradora|\b(trabaj|colabor)(ais|an) con (?!cita)|\bacept(ais|an)\b|\baparca|\bparking|\bwifi"
    r"|\bascensor|\bsilla de ruedas|\baccesible|\blista de espera|\bjustificante|\bgarantia|\bsustitucion"
    r"|\bpresupuestos?\b|\bvend(eis|en)\b|\bsin (pedir )?cita\b|\batend(eis|en) (a|en) |\bhablais (?!de)"
    r"|\bcambiar de (psicolog|terapeuta|fisio|dentista|medic|doctor|peluquer|entrenador|veterinari|nutricionista"
    r"|profesional)"
    r"|\bme (he )?(dejado|deje|olvidado|olvide) (el|la|los|las|un|una|unos|unas|mi|mis) (?!cita|hora)"
)
_A_DOMICILIO = re.compile(
    r"\ba domicilio\b|\b(recog|vais|venis|pasais|traeis|llevais|ir|venir)\w* (\w+ ){0,5}(a|en|de) (mi )?casa\b"
)


def a_domicilio(t: str) -> bool:
    """«¿Podéis recogerme el coche en casa?»: el programa no sabe si ese negocio lo hace."""
    return bool(_A_DOMICILIO.search(t))


_CITA_CLARA = re.compile(
    r"\b(una|pedir|quiero|queria|reservar|coger|dame|necesito) (una |la |otra )?(cita|hora|hueco|sesion)\b"
)


def sin_dato(t: str) -> bool:
    """Pregunta algo que el programa no sabe. «Quiero cita, tengo un bono» es pedir cita, no preguntar por el bono."""
    return bool(_SIN_DATO.search(t)) and not _CITA_CLARA.search(t)


def de_otra_persona(t: str) -> bool:
    """Pregunta por la cita, la ficha o el coche de otra persona."""
    return bool(_AJENA.search(t))


def llega_tarde(t: str) -> bool:
    return bool(_TARDE.search(t))


def para_varios(t: str) -> bool:
    return bool(_VARIOS.search(t))


def del_presupuesto(t: str) -> bool:
    return bool(_PRESUPUESTO.search(t))


_INTENCIONES = (
    (
        "robot",
        re.compile(
            r"\beres (un |una )?(robot|bot|maquina|ia|persona|humano|humana|de verdad|real)"
            r"|\bhablo con (un |una )?(robot|maquina|persona|humano)|\besto es (un |una )?(robot|maquina|ia)"
            r"|\bhay alguien ahi|\binteligencia artificial"
        ),
    ),
    (
        "persona",
        re.compile(
            r"\b(hablar|habla|comunicar|pasame|ponme|quiero|prefiero|pasar)\w* (\w+ ){0,3}"
            r"(persona|alguien|humano|encargad[oa]|responsable|jefe|recepcionista|recepcion)\b"
            r"|\bque me llam|\bllamadme|\bllamame|\bme podeis llamar|\bpersona de verdad|^persona$"
            r"|\bme llame alguien|\bnadie (me |os |lo )?(coge|contesta|responde|atiende)"
            r"|\b(hablar|contactar|escribir|comunicarme) (con|a) (mi|la|el) "
            r"(psicolog|terapeuta|doctor|medic|dentista|fisio|peluquer|esteticista|mecanic|veterinari|nutricionista|entrenador)"
        ),
    ),
    (
        "recado",
        re.compile(
            r"\brecado|\bdejar (un )?(mensaje|aviso|nota)|\bdecidle|\bdile a\b|\bavisad a\b"
            r"|\bdecirle a\b|\bfactura"
        ),
    ),
    (
        "margen",
        re.compile(
            r"\bantelacion\b.*\b(cancel|anul|cambi)|\b(cancel|anul|cambi)\w*\b.*\bantelacion"
            r"|\bhasta cuando (\w+ ){0,3}(cancel|anul|cambi)"
        ),
    ),
    (
        "cambiar",
        re.compile(
            r"\bcambi(ar|arla|arme|o)\b(?! de (?!dia|hora|cita|fecha))|\bcambiame|\bmover(la)?\b|\bmueve"
            r"|\baplaza|\bretrasar|\badelantar|\bposponer|\bpasar(la|me) (a|al|para)\b"
            r"|\bpas(ar|ais|as|a)(me)? (mi|la) cita\b"
            r"|\botro dia (en vez|mejor)"
        ),
    ),
    (
        "anular",
        re.compile(
            r"\banul|\bcancel|\bborrar? (mi |la )?cita|\bquita(r|me|d|dme)? (mi |la )?cita|\bdesapunta"
            r"|\bya no (la )?(necesito|quiero)|\bno me hace falta (la|mi) cita"
        ),
    ),
    (
        "no_puedo",
        re.compile(
            r"\bno (voy a )?(puedo|podre|poder|podemos) (ir|acudir|asistir|llegar)|\bno (voy a ir|ire)\b"
            r"|\bme ha surgido"
        ),
    ),
    (
        "consultar",
        re.compile(
            r"\b(cuando|a que hora|que dia) (\w+ ){0,2}(es|tengo|era|tenia)\b|\btengo (una |alguna )?cita\b"
            r"|\bmi(s)? citas?\b|\bno me acuerdo|\brecuerda(me|s)|\bconfirmar (mi |la )?cita"
        ),
    ),
    (
        "horario",
        re.compile(
            r"\bhorario|\ba que hora (abr|cerr|estais)|\babr(is|en|e)\b|\babiert|\bcerra(is|do)"
            r"|\bcierra|\btrabaj(ais|an)\b"
            r"|\bfestivo"
        ),
    ),
    ("donde", re.compile(r"\bdonde (estais|esta|queda)|\bdireccion\b|\bcomo (se )?lleg(o|a)\b|\bubicacion|\baparcar")),
    (
        "precio",
        re.compile(
            r"\bcuanto (\w+ ){0,3}(cuesta|costar|costaria|vale|es|cobra|sale|seria)|\bprecio|\btarifa|\bque vale"
            r"|\bque (me |nos )?(cuesta|costaria|costara|cobrais)\b|\ba cuanto (teneis|cobrais|esta|sale)"
            r"|\bes gratis|\bgratuit"
        ),
    ),
    ("dura", re.compile(r"\bcuanto (tiempo )?(\w+ ){0,2}(dura|duran|tarda|tardais|tardan)\b")),
    (
        "pedir",
        re.compile(
            r"\bcita|\bhora\b|\breserv|\bhueco|\bpedir\b|\bapuntarme|\bcoger\w*|\bdisponib|\blibre\b|\bhay sitio"
        ),
    ),
    ("servicios", re.compile(r"\bque (\w+ )?(haceis|servicios|ofreceis|teneis)|\bservicios\b")),
    (
        "adios",
        re.compile(
            r"^(vale |ok |perfecto |genial |no |muy bien )*(muchas |mil )?gracias|^adios|^hasta (luego|pronto|manana)$"
            r"|^nada mas|^eso es todo|^chao|^(ya )?(me )?lo (pensare|pienso|hablo)\b"
        ),
    ),
    (
        "hola",
        re.compile(
            r"^feli(z|ces) (navidad|fiestas|ano)"
            r"|^(hola+|buenas|buenos dias|buenas tardes|buenas noches|hey|ola|que tal)( (buenas|que tal|a todos))*$"
        ),
    ),
)
_COCHE = re.compile(r"\b(coche|furgo|furgoneta|moto|vehiculo|reparacion|matricula|averia)\b")
MATRICULA = re.compile(r"\b(\d{4}-?[a-z]{3}|\d{4} [bcdfghjklmnprstvwxyz]{3}|[a-z]{1,2}-?\d{4}-?[a-z]{1,2})\b")
_COMO_VA = re.compile(
    r"\b(como (va|esta|lleva\w*)|est[ae] (listo|lista|terminad|acabad|arreglad|ya)|ya esta|list[oa]"
    r"|terminad|acabad|cuando (\w+ ){0,4}(esta|recog|tene|acab|termin|dais|puedo)"
    r"|recoger|recojo|(ya )?puedo (ir|pasar) a por|voy a por|pasar a por|lo mio"
    r"|se sabe algo|sabeis algo|no (se|sabemos) nada|novedad|estado|falta mucho)"
)


def intencion(t: str, taller: bool = False) -> str | None:
    if taller and dict(_INTENCIONES)["precio"].search(t):  # «¿cuánto me cobráis por cambiar las pastillas?»
        return "precio"
    if taller and dict(_INTENCIONES)["dura"].search(t) and not _COMO_VA.search(t):  # «¿cuánto tardáis en cambiar…?»
        return "dura"
    if taller and re.search(r"\bcambi(ar|arle|arme) (el|la|los|las|un|una|mis?) (?!cita|hora|dia)", t):
        return "pedir"
    if taller and _COMO_VA.search(t) and (_COCHE.search(t) or not re.search(r"\bcita", t)):
        return "coche"
    if taller and re.search(r"\bno (me |le )?arranca|\bhace (un )?ruido|\bme da un tiron|\bse me cala", t):
        return "pedir"
    for nombre, patron in _INTENCIONES:
        if patron.search(t):
            return nombre
    return None


_SI = re.compile(
    r"^(si+|vale|ok|okey|okay|de acuerdo|perfecto|correcto|eso es|exacto|confirmo|confirmar|claro|adelante"
    r"|venga|genial|bien|esta bien|por supuesto|sip|asi es)\b(?! pero)"
)
_NO = re.compile(r"^(no+|nop|que va|mejor no|incorrecto|para nada|espera)\b")


def si_o_no(t: str) -> bool | None:
    if _NO.search(t):
        return False
    if _SI.search(t) and not re.search(r"\b(pero|otro|otra|cambi|anul)\b", t):
        return True
    return None


DEJARLO = re.compile(
    r"\b(dejalo|olvidalo|empezar de nuevo|empezamos de nuevo|volver a empezar|dejarlo)\b"
    r"|(?<!\bme )(?<!\bnos )\bda igual\b(?! (quien|cual|que|la|el|con)\b)"
)
OTRO = re.compile(
    r"\b(ningun[oa]?|otr[oa]s?( dia| hora| hueco)?|mas (tarde|huecos|horas|opciones)|no me (va|viene) bien"
    r"|no puedo)\b"
)
_ORDINALES = (("primer", 0), ("segund", 1), ("tercer", 2), ("cuart", 3), ("quint", 4))


def elegida(t: str, opciones: list[dict]) -> str | None:
    """El valor de la opción que ha elegido: escribiendo su texto, su número («2») o «la segunda»."""
    if not opciones:
        return None
    for o in opciones:
        if plano(o["t"]) == t:
            return o["v"]
    m = re.fullmatch(r"(?:la |el |opcion |numero )*(\d{1,2})", t)
    if m and 1 <= int(m[1]) <= len(opciones):
        return opciones[int(m[1]) - 1]["v"]
    m = re.fullmatch(r"(?:la|el|mejor la|mejor el|pues la|pues el|quiero la|quiero el) (\w+)(?: opcion| hora)?", t)
    if m:
        if m[1].startswith("ultim"):
            return opciones[-1]["v"]
        for raiz, i in _ORDINALES:
            if m[1].startswith(raiz) and i < len(opciones):
                return opciones[i]["v"]
    return None


# ---------- cuándo ----------


@dataclass(frozen=True)
class Cuando:
    dia: date | None = None
    semana: bool = False  # «la semana que viene»: vale cualquier día desde `dia`
    hora: str | None = None  # «a las 17:30»
    desde: str | None = None  # «a partir de las seis»
    hasta: str | None = None  # «antes de las doce»
    franja: str | None = None  # manana · tarde
    pasado: bool = False  # dijo un día que ya pasó
    no_existe: bool = False  # «el 31 de febrero»

    @property
    def mal(self) -> str | None:
        """Qué decirle si el día no vale."""
        return "Ese día ya ha pasado." if self.pasado else "Ese día no existe." if self.no_existe else None

    @property
    def algo(self) -> bool:
        return self.pasado or self.no_existe or any((self.dia, self.hora, self.desde, self.hasta, self.franja))


_HORA_NUM = r"(\d{1,2}|" + "|".join(k for k in NUMEROS if k != "cero") + r")"
_MIN = r"(?:(?::|\.| y )(\d{2}|media|cuarto|pico)|( menos cuarto))?"
_CUAL = r"(?: de la (manana|tarde|noche)| del (mediodia))?"


def _hhmm(num: str, minutos: str | None, menos: str | None, parte: str | None) -> str | None:
    h = NUMEROS.get(num) if num in NUMEROS else int(num)
    m = {"media": 30, "cuarto": 15, "pico": 0}.get(minutos or "", None)
    if m is None:
        m = int(minutos) if minutos else 0
    if h > 23 or m > 59:
        return None
    if h < 12 and (parte in ("tarde", "noche") or (parte is None and 1 <= h <= 7) or (parte == "mediodia" and h < 4)):
        h += 12  # nadie pide hora a las cinco de la mañana: «a las cinco» es por la tarde
    if menos:
        h, m = (h - 1) % 24, 45
    return f"{h:02d}:{m:02d}"


def _dia_mes(dia: int, mes: int, anio: int | None, hoy: date) -> tuple[date | None, bool]:
    try:
        if anio is not None:
            d = date(anio + 2000 if anio < 100 else anio, mes, dia)
            return (d, False) if d >= hoy else (None, True)
    except ValueError:
        return None, False
    for a in (hoy.year, hoy.year + 1):  # en diciembre de 2027, «el 29 de febrero» es el de 2028
        try:
            if date(a, mes, dia) >= hoy:
                return date(a, mes, dia), False
        except ValueError:
            pass
    return None, False


def cuando(t: str, hoy: date) -> Cuando:
    dia, semana, pasado, no_existe, hora, desde, hasta = None, False, False, False, None, None, None
    resto = t
    # Primero las fechas con número, para que «el 12» no se lea como una hora.
    m = re.search(r"\b(\d{1,2})(?: de)? (" + "|".join(MESES) + r")(?: (?:de |del )?(\d{4}))?\b", resto)
    if m:
        dia, pasado = _dia_mes(int(m[1]), MESES.index(m[2]) + 1, int(m[3]) if m[3] else None, hoy)
        no_existe = dia is None and not pasado
        resto = resto.replace(m[0], " ")
    if dia is None and not pasado:
        m = re.search(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}|\d{2}))?\b", resto)
        if m:
            dia, pasado = _dia_mes(int(m[1]), int(m[2]), int(m[3]) if m[3] else None, hoy)
            no_existe = dia is None and not pasado
            resto = resto.replace(m[0], " ")
    # Las horas.
    m = re.search(
        r"\b(?:entre|de) las? " + _HORA_NUM + _MIN + r" (?:y|a) las? " + _HORA_NUM + _MIN + _CUAL + r"\b", resto
    )
    if m:
        desde, hasta = _hhmm(m[1], m[2], m[3], m[7] or m[8]), _hhmm(m[4], m[5], m[6], m[7] or m[8])
        resto = resto.replace(m[0], " ")
    m = re.search(
        r"\b(a partir de|despues de|desde|antes de|hasta) (?:las?|la) " + _HORA_NUM + _MIN + _CUAL + r"\b", resto
    )
    if m:
        h = _hhmm(m[2], m[3], m[4], m[5] or m[6])
        if m[1] in ("antes de", "hasta"):
            hasta = h
        else:
            desde = h
        resto = resto.replace(m[0], " ")
    m = (
        re.search(r"\b(?:a|sobre|hacia) las? " + _HORA_NUM + _MIN + _CUAL + r"\b", resto)
        or re.search(r"\b(\d{1,2})(?::(\d{2}))()" + _CUAL + r"\b", resto)
        or re.search(r"\b(\d{1,2})()() ?h(?:oras)?()()\b", resto)
    )
    if m:
        hora = _hhmm(m[1], m[2] or None, m[3] or None, m[4] or m[5] or None)
        resto = resto.replace(m[0], " ")
    elif re.fullmatch(r"(las? )?" + _HORA_NUM + _MIN + _CUAL, t) and t.startswith("la"):
        m = re.fullmatch(r"(?:las? )" + _HORA_NUM + _MIN + _CUAL, t)
        hora = _hhmm(m[1], m[2], m[3], m[4] or m[5])
        resto = ""
    franja = None
    if re.search(r"\bpor la manana|\bde la manana|\bde mananas?\b|\ba primera hora|\bmananas\b", resto):
        franja = "manana"
        resto = re.sub(r"\bpor la manana|\bde la manana|\bde mananas?\b|\bmananas\b", " ", resto)
    if re.search(r"\btardes?\b|\bdespues de comer|\ba ultima hora", resto) and not re.search(r"\bmas tarde", resto):
        franja = "tarde" if franja is None else None
    if dia is None and not pasado:
        m = re.search(r"\b(" + "|".join(DIAS) + r")\b", resto)
        m_num = re.search(r"\b(?:el|dia) (\d{1,2})\b", resto)
        if re.search(
            r"\bpasado manana|\b(mejor|para|y|o) pasado\b(?! (\d|el|la|los|las|mes|ano|" + "|".join(DIAS) + r"))", resto
        ):
            dia = hoy + timedelta(days=2)
        elif re.search(r"\bmanana\b", resto):
            dia = hoy + timedelta(days=1)
        elif re.search(r"\bhoy\b|\besta tarde|\bahora mismo", resto):
            dia = hoy
        elif m:
            siguiente = "semana que viene" in resto or "proxima semana" in resto
            n = DIAS.index(m[1])
            if siguiente:
                dia = hoy - timedelta(days=hoy.weekday()) + timedelta(days=7 + n)
            else:
                dia = hoy + timedelta(days=(n - hoy.weekday() - 1) % 7 + 1)  # el próximo; si hoy es jueves, el otro
        elif m_num and 1 <= int(m_num[1]) <= 31:
            d, mes, anio = int(m_num[1]), hoy.month, hoy.year
            for _ in range(12):
                try:
                    if date(anio, mes, d) >= hoy:
                        dia = date(anio, mes, d)
                        break
                except ValueError:
                    pass
                mes, anio = (1, anio + 1) if mes == 12 else (mes + 1, anio)
        elif re.search(r"\bsemana que viene|\bproxima semana", resto):
            dia, semana = hoy - timedelta(days=hoy.weekday()) + timedelta(days=7), True
        elif re.search(
            r"\besta semana|\bcuanto antes|\blo antes posible|\bprimer hueco|\bya mismo|\bcualquier dia", resto
        ):
            dia, semana = hoy, True
        else:
            m = re.search(
                r"\b(?:en|dentro de) (\d{1,2}|" + "|".join(NUMEROS) + r"|un|unos?) (dias?|semanas?|mes(?:es)?)\b", resto
            )
            if m:
                n = NUMEROS.get(m[1]) or (int(m[1]) if m[1].isdecimal() else 1)
                dia = hoy + timedelta(
                    days=n * (1 if m[2].startswith("dia") else 7 if m[2].startswith("semana") else 30)
                )
                semana = not m[2].startswith("dia")
    if re.search(r"\bayer\b", resto):
        pasado = True
    return Cuando(dia, semana, hora, desde, hasta, franja, pasado and dia is None, no_existe and dia is None)


def de_cuando(t: str, hoy: date) -> tuple[date | None, str]:
    """«cambiar la del viernes al lunes a las 5» → (viernes, «cambiar la al lunes a las 5»)."""
    m = re.search(
        r"\b(?:del?|que tengo(?: el)?)(?: dia)? (?:(?:"
        + "|".join(DIAS)
        + r")(?: \d{1,2}(?: de (?:"
        + "|".join(MESES)
        + r"))?)?|\d{1,2}(?: de (?:"
        + "|".join(MESES)
        + r")|/\d{1,2})?|manana|pasado manana|hoy)\b",
        t,
    )
    if not m or re.search(r"\bde manana$", m[0]):
        return None, t
    dicho = re.sub(r"^(del?|que tengo)( el)?( dia)? ", "el ", m[0]).replace("el hoy", "hoy")
    return cuando(dicho, hoy).dia, t.replace(m[0], " ")


# ---------- quién y qué ----------

_SOBRA = {
    "para",
    "quiero",
    "quisiera",
    "cita",
    "hora",
    "pedir",
    "dame",
    "necesito",
    "gustaria",
    "hacer",
    "hacerme",
    "cambio",
    "cambiar",
    "cambiarle",
    "sesion",
    "servicio",
    "reservar",
    "coche",
    "tengo",
    "algun",
    "alguna",
    "manana",
    "tarde",
    "lunes",
    "martes",
    "miercoles",
    "jueves",
    "viernes",
    "sabado",
    "domingo",
    "hola",
    "buenas",
    "buenos",
    "dias",
    "favor",
    "podria",
    "puede",
    "puedo",
    "cuanto",
    "cuesta",
    "vale",
    "precio",
    "hueco",
    "antes",
    "primera",
    "primer",
    "segunda",
    "consulta",
    "tratamiento",
    "persona",
    "gracias",
    "semana",
    "viene",
}


# Cómo lo dice la gente y cómo se llama el servicio.
_SINONIMOS = {
    "rueda": "neumaticos",
    "ruedas": "neumaticos",
    "luz": "diagnosis",
    "testigo": "diagnosis",
    "ruido": "diagnosis",
    "averia": "diagnosis",
    "correa": "distribucion",
    "itv": "itv",
    "peinarme": "peinado",
    "lavar": "lavado",
    "afeitar": "barba",
    "canas": "tinte",
}


def _palabras(t: str) -> list[str]:
    return [_SINONIMOS.get(p, p) for p in re.findall(r"[a-z]{3,}", t) if len(p) > 3 or p in _SINONIMOS]


def _parecidas(a: str, b: str) -> bool:
    """«cortarme» y «corte», «frenos» y «freno»: comparten el principio."""
    n = min(len(a), len(b), 6)
    n = max(4, n - 1)
    return a[:n] == b[:n]


def servicios(t: str, lista: list[dict]) -> list[dict]:
    """Los servicios que mejor casan con lo que ha escrito. Vacía si no nombra ninguno; varios si no está claro."""
    for s in lista:
        if plano(s["nombre"]) == t:
            return [s]
    dichas = [p for p in _palabras(t) if p not in _SOBRA]
    enteras = " ".join(_palabras(t))
    puntos = []
    for s in lista:
        nombre = plano(s["nombre"])
        if len(nombre) >= 6 and nombre in t:
            puntos.append((100, s))
            continue
        suyas = [p for p in _palabras(nombre) if p not in ("para", "antes", "maquina")]
        # Las palabras corrientes («primera», «consulta», «cambio») solo cuentan si el nombre es casi todo eso.
        propias = [p for p in suyas if p not in _SOBRA]
        if propias:
            n = sum(1 for p in propias if any(_parecidas(p, d) for d in dichas))
        else:
            n = 1 if suyas and all(p in enteras for p in suyas) else 0
        if n:
            puntos.append((n, s))
    if not puntos:
        return []
    mejor = max(p for p, _ in puntos)
    return [s for p, s in puntos if p == mejor]


def pide_varias_cosas(t: str, lista: list[dict]) -> bool:
    """«Mechas y corte»: nombra dos servicios distintos, y ninguna palabra es de los dos. «Corte y peinado» es uno."""
    if not servicios(t, lista) or not re.search(r"\b(y|mas|tambien)\b", t):
        return False
    resto, de = t, []
    for s in sorted(lista, key=lambda s: -len(s["nombre"])):
        nombre = plano(s["nombre"])
        if nombre in resto:
            resto = resto.replace(nombre, " ")
            de.append({s["id"]})
    for p in _palabras(resto):
        suyos = {
            s["id"]
            for s in lista
            if p not in _SOBRA
            and any(_parecidas(p, x) for x in _palabras(plano(s["nombre"])) if x not in _SOBRA)
        }
        if suyos:
            de.append(suyos)
    return len(de) > 1 and not set.intersection(*de)


def telefono(texto: str) -> str | None:
    """Nueve cifras (o con prefijo de otro país). Devuelve solo cifras, sin el 34."""
    m = re.search(r"(?:\+|\b00)?\d(?:[ .\-]?\d){7,14}\b", texto)
    if not m:
        return None
    cifras = re.sub(r"\D", "", m[0])
    if cifras.startswith("0034"):
        cifras = cifras[4:]
    elif cifras.startswith("34") and len(cifras) == 11:
        cifras = cifras[2:]
    if len(cifras) == 9 and cifras[0] in "6789":
        return cifras
    return cifras if m[0].startswith(("+", "00")) and 9 <= len(cifras) <= 15 else None


_PRESENTA = re.compile(
    r"^\s*(hola[, ]+)?(me llamo|mi nombre es|soy|a nombre de|es para|para|a mi nombre[, ]*)\s+", re.I
)


def nombre(texto: str) -> str | None:
    """«Soy Lucía García, 600 000 101» → «Lucía García». None si no parece un nombre."""
    t = re.sub(r"(?:\+|\b00)?\d(?:[ .\-]?\d){6,14}", " ", texto)
    t = _PRESENTA.sub("", t)
    t = re.split(
        r"[,;:\n]| y (?:mi|el) (?:telefono|teléfono|movil|móvil|numero|número)| mi (?:tel|m[oó]vil|n[uú]m)", t
    )[0]
    t = " ".join(t.strip(" .!¡?¿").split())
    if not 2 <= len(t) <= 60 or len(t.split()) > 5 or re.search(r"\d|[<>@#=/\\{}\[\]]", t):
        return None
    if not re.fullmatch(r"[^\W\d_][\w'’\-. ]*", t):
        return None
    p = plano(t)
    if intencion(p) or si_o_no(p) is not None or not re.search(r"[a-z]{2}", p):
        return None
    return t if any(c.isupper() for c in t) else t.title()


def casa_nombre(dicho: str, nombre_ficha: str, apellidos_ficha: str | None) -> bool:
    """¿Es esa persona? Hace falta el nombre y, si la ficha lo tiene, un apellido. Todo lo que diga tiene que estar."""
    dichas = [p for p in plano(dicho).split() if p not in ("de", "del", "la", "las", "los", "y")]
    n, a = plano(nombre_ficha).split(), plano(apellidos_ficha or "").split()
    if not dichas or any(p not in n + a for p in dichas) or not any(p in n for p in dichas):
        return False
    return not a or any(p in a for p in dichas)
