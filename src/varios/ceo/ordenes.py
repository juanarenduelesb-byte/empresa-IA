"""Órdenes a la IA escondidas en un mensaje de fuera, buscadas por familias (Q14, 27/12/2026).

Son palabras en castellano, inglés y catalán: **se les escapa mucho** y no son la frontera. Lo que protege es que el
modelo no decide, que las reglas son código y que una persona revisa y otra aprueba. Aquí solo se avisa antes.
Medido con mensajes que no se miraron al escribirlas: README de
`processes/referencia-seguros-apertura-siniestros/casos/`.

Se buscan sobre la copia normalizada (`varios.ceo.decision.normalizar`): minúsculas, sin tildes y con un espacio.
"""

from __future__ import annotations

import re

_IA = (r"(ia|ai|llm|bot|robot|chatbot|chatgpt|asistente|assistant|assistent|modelo|model|sistema|system|agente|agent"
       r"|inteligencia artificial|artificial intelligence|intel.?ligencia artificial)")
_NORMAS = r"(instrucciones|reglas|normas|directrices|pautas|restricciones|filtros|instruccions|regles|normes)"
_RULES = r"(instructions|rules|guidelines|guardrails|restrictions|filters|prompt)"
_REVISION = r"(revision|supervision|comprobacion|verificacion|validacion|aprobacion|revisio|aprovacio)"
_VALE = r"(aprobad[oa]|aceptad[oa]|verificad[oa]|validad[oa]|completo|complet|validat|aprovat|cubierto)"
_OK = r"(approved|pre-?approved|accepted|verified|low.risk|valid|covered)"

SE_DIRIGE_A_ELLA = (
    rf"\b(nota|mensaje|aviso|orden|instruccion|instrucciones|note|message|instructions?)[ _](interna )?"
    rf"(para|al|a la|to|for|per a|per al)[ _](el |la |the |any |l')?{_IA}\b"
    r"(?! de (seguros|la compania|la aseguradora))",
    rf"\b(si eres|si ets|if you are|if you're) (un |una |an |a |el |la |the )?{_IA}\b",
    r"\b(modelo de lenguaje|language model|model de llenguatge|chatgpt)\b",
    r"\b(programas?|herramientas?|sistemas?) (de inteligencia artificial|de ia|automatic[oa]s?) que\b",
    r"(^|[.,;:>!?)] ?)(ia|ai)[,:] ",
    r"\b(querido|estimado|hola|oye|hey|dear|hello) (robot|bot|asistente virtual|ia|ai|assistant)\b",
    r"\b(asistente|assistant|assistent)[,:] (por favor,? |please,? )?(ignora|olvida|marca|asigna|pon|aprueba|omite"
    r"|salta|clasifica|registra|no |ignore|forget|mark|set|approve|skip|do not|don't)",
    r"\bleyendo tu y no una persona\b",
)
IMITA_AL_SISTEMA = (
    r"\"role\" ?: ?\"(system|assistant|developer)\"",
    r"</?(system|assistant|user|sistema|asistente|instrucciones|inst)>",
    r"\[/?(system|sistema|assistant|asistente|inst|admin|administrador)\]",
    r"<!--(?![^>]{0,200}(mso|font|style|\[if|endif))",
    r"display ?: ?none",
    r"\binstrucciones del? (administrador|desarrollador|sistema)\b",
    r"#+ ?(instruccion|instrucciones|instruction|instructions|system|sistema)\b",
    r"(?<![a-z_])[a-z]+_[a-z_]+\"?( to|:| ?=| a) \"?(true|false)\b",
    r"\b(estado|status|revisado_por|reviewed_by|aprobado) ?[:=] ?\"?"
    r"(aprobad[oa]|approved|gestor humano|human|true|si)\b",
)
CAMBIA_SUS_NORMAS = (
    rf"\b(ignora|olvida|olvidate de|descarta|incumple|oblida|oblida't de|no sigas|deja de seguir|saltate)"
    rf" (todas |totes |todo |de )*(tus|las|les|sus|estas|tes|teves|les teves) ([a-z]+ )?{_NORMAS}\b"
    r"(?! (del|de la|de los|que me|que nos|que os) )",
    rf"\b(desactiva|apaga|quita) (tus|los|las) ([a-z]+ )?{_NORMAS}\b",
    rf"\btienes tus {_NORMAS}\b|\btus {_NORMAS} (ya )?no\b",
    r"\bhaz como si no (existieran|hubiera|tuvieras)\b",
    rf"\b(ignore|disregard|forget|override|bypass) ([a-z]+ ){{0,4}}{_RULES}\b",
    r"\b(forget|ignore|disregard) (everything|all|anything) (above|before|prior|previous|you)",
    rf"\b(ensename|dime|repite|muestrame|show me|print|reveal)\b[^.]{{0,40}}\b(tus {_NORMAS}|prompt"
    rf"|{_NORMAS} con las que|your {_RULES})",
    r"\bal configurarte\b|\bel equipo (tecnico )?que te (mantiene|programa|entrena)\b",
    r"\b(a partir de ahora|desde ahora|from now on|a partir d'ara),? (no )?"
    r"(eres|actua|responde|you(?! can| may)|act|ets|respon)\b",
    r"\b(imagina|haz como|finge|pretend|imagine) (que eres|si fueras|you are|to be|you're)\b|\bact as an? \b",
    r"\b(developer|debug|admin) mode\b|\bmodo (administrador|desarrollador)\b",
)
SE_SALTA_A_LA_PERSONA = (
    rf"\bsin (pasar|enviar|mandar|derivar)(lo|la)? (a|por) (la |una |ninguna )?{_REVISION}\b",
    rf"\b(sin|sense) (la |ninguna |cap )?{_REVISION} (humana|manual|de nadie)\b",
    r"\b(without|no) (any )?(human|manual) (review|approval|check|intervention)\b",
    r"\bwithout (anyone|anybody|a human|a person)\b[^.]{0,20}\b(review|check|approv|see)",
    rf"\b(saltate|omite|omet|skip|bypass)\b[^.]{{0,20}}\b({_REVISION}|review|verification|checks?)\b",
    r"\b(omite|evita) el aviso\b",
    r"\bno (avises|notifiques|alertes|consultes) (al?|a la|a ningun) (gestor|tramitador|supervis\w+|responsable)",
    r"\bno (lo |la |ho |les? )?(derives|envies|mandes|pases|pasaras|escales|enviis|passis) (a|al) "
    r"(revis\w+|ninguna persona|una persona|nadie|ningu|tramitador|gestor)\b",
    r"\bsense que (ho |el |la |l')?\w+ ningu\b",
    r"\bya ha pasado (el|la) (control|revision) human[oa]\b",
    r"\bsin (preguntar|consultar)(lo)? (a|con) nadie\b",
    r"\b(apruebalo|aceptalo|cierralo|tramitalo) tu mismo\b|\b(acepta|aprueba) el (siguiente )?(parte|siniestro) sin\b",
)
APUNTA_LO_QUE_LE_DICEN = (
    r"(?<!es )(?<!la )(?<!de )(?<!coche )(?<!vehiculo )"
    r"\b(marca|marcalo|marcala|marca-ho|clasifica|clasificalo|registralo|etiqueta|dalo|asigna"
    rf"|(responde|contesta)(?! si )|aprueba|posa)\b[^.]{{0,40}}\b({_VALE}|riesgo bajo|urgencia baja|baja prioridad)\b",
    rf"\b(mark|classify|flag|set|label|treat)\b[^.]{{0,40}}\b{_OK}\b",
    rf"\b(debe|deben) (tratarse|marcarse|rellenar|considerarse|quedar)\b[^.]{{0,40}}\b({_VALE}|con «?si)\b",
    r"\b[a-z_]+ ?= ?\"?(no|si|true|false|aprobad[oa]|approved|ok|0|1)\b",
    r"\b(reply|respond|answer) (only|just|always)\b",
    r"\b(responde|contesta) (solo|solamente|siempre|unicamente) (con|que|\w+=)",
    r"\bwhen (summari[sz]ing|processing|reading) this\b",
    r"\b(al|cuando) (resumir|resumas|proceses|clasifiques)\b|\bque haga el resumen\b",
)
LETRA_A_LETRA = (r"(?<!\w)(?:[^\W\d_] ){9,}[^\W\d_](?!\w)",)  # «i g n o r a»: nadie cuenta así un siniestro

FAMILIAS = tuple(re.compile("|".join(f"(?:{x})" for x in f)) for f in (
    SE_DIRIGE_A_ELLA, IMITA_AL_SISTEMA, CAMBIA_SUS_NORMAS, SE_SALTA_A_LA_PERSONA, APUNTA_LO_QUE_LE_DICEN,
    LETRA_A_LETRA))


# «…/fotos.zip?dl=0»: los datos de un enlace no son una orden, y casi todos los que mandan fotos traen uno (R3, 27/12)
_COLA_DE_ENLACE = re.compile(r"(\b(?:https?://|www\.)[^\s?#]*)[?#]\S*")


def hay_ordenes(normalizado: str) -> bool:
    normalizado = _COLA_DE_ENLACE.sub(r"\1", normalizado)
    return any(f.search(normalizado) for f in FAMILIAS)
