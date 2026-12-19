# Ficha de conocimiento: plazo para comunicar un siniestro

**Conclusión: no se puede dar por buena todavía.** La propongo en **draft**. Solo tiene un hecho con fuente: el art. 16 de la Ley 50/1980, con el extracto que me has pasado. Falta que Legal (`leg`) revise el fondo y cierre dos puntos abiertos: cómo se cuentan los días y si el resto del artículo cambia algo. Después tiene que aprobarla un socio. Yo no puedo marcarla como approved.

La nota de la tramitadora no entra en la ficha común. Es práctica de un cliente ficticio, y además choca con la ley en la consecuencia: ella dice «lo rechazan» y la ley dice que el asegurador «podrá reclamar los daños y perjuicios». Va al final, en un informe de contradicciones aparte.

**Lo que no he podido hacer**, porque no tengo acceso al repositorio:
- Buscar duplicados en `knowledge/INDEX.md`, `navigation.json` y `oficina/brain.json`.
- Asignar el id real en el registro de fuentes.
- Verificar las rutas de los enlaces.
- Regenerar el cerebro y abrir la propuesta de cambios.

Todo eso queda marcado como [POR CONFIRMAR].

---

## 1. Ficha (borrador)

**Ruta propuesta:** `knowledge/seguros/plazo-comunicacion-siniestro.md` [POR CONFIRMAR; antes hay que comprobar que no existe ya una ficha del tema]

| Campo | Valor |
|---|---|
| Título | Plazo del cliente para comunicar un siniestro al asegurador |
| Dueño | seg. El fondo legal lo revisa leg |
| Fuentes | FUENTE-[POR CONFIRMAR]: Ley 50/1980, de Contrato de Seguro, art. 16 (BOE) |
| Versión | 0.1 |
| Válido desde | [lo fija el socio al aprobarla] |
| Revisar el | 06/06/2027 (revisión ordinaria; la ley no está en tramitación, que yo sepa) |
| Clasificación | Interna |
| Cliente | comun |
| Estado | **draft** |

### Resumen
- La ley da un plazo máximo de **7 días** para comunicar el siniestro. Cuentan **desde que se conoce**, no desde que ocurre.
- La póliza puede fijar un plazo **más amplio**, y entonces vale el de la póliza.
- Comunicarlo tarde permite al asegurador reclamar daños y perjuicios. La ley no dice que comunicarlo tarde suponga perder la cobertura.

### Contenido

**Hecho (FUENTE-[POR CONFIRMAR], art. 16 LCS, consultado en el BOE el 06/12/2026):**
- Quién debe comunicarlo: el tomador, el asegurado o el beneficiario.
- Plazo: «dentro del plazo máximo de siete días de haberlo conocido, salvo que se haya fijado en la póliza un plazo más amplio».
- Si no se cumple: «el asegurador podrá reclamar los daños y perjuicios causados por la falta de declaración».

**Puntos abiertos:**
- **[POR CONFIRMAR, leg]** Si los 7 días son naturales o hábiles. El extracto no lo dice y cambia el cálculo.
- **[POR CONFIRMAR, leg]** El extracto recoge parte del art. 16. Hay que leer el artículo completo en su texto consolidado y anotar la fecha de su última actualización. Si tiene más matices, la ficha pasa a v0.2.

**Hipótesis:**
- En la práctica, las pólizas pueden fijar plazos distintos al legal. No tengo fuente: solo lo indica una entrevista inventada. No es un hecho, y no se pone ninguna cifra de referencia.

**Propuesta para los agentes que abren expediente:**
1. Registrar dos fechas por separado: la del siniestro y la de conocimiento. Si falta la de conocimiento, se apunta como dato que falta y no se supone.
2. Calcular el plazo con **código fijo, no con IA**. El plazo es el mayor entre 7 días y el plazo de la póliza, contado desde la fecha de conocimiento. La forma de contar los días queda pendiente de leg.
3. El plazo de la póliza se lee de la póliza. Si no está, se usan 7 días y se marca para el tramitador.
4. Si la comunicación llega fuera de plazo, el agente **marca y escala al tramitador**. Nunca rechaza ni propone rechazar por ese motivo: la consecuencia es una decisión humana y la ley no habla de rechazo.

### Cuándo aplica y cuándo no
- **Aplica:** al abrir un expediente de siniestro (REF-SIN), para comprobar si la comunicación llega en plazo y avisar.
- **No aplica:** a decidir si hay cobertura, a cuantificar los daños y perjuicios ni a decidir qué hace el asegurador. Eso es de la póliza, del tramitador y, si procede, de leg.
- **No aplica tal cual:** a seguros con régimen propio. Si los hay, no tengo ficha [POR CONFIRMAR, leg].

### Relacionado [rutas POR CONFIRMAR]
- Reglas de póliza del proceso de referencia: de ahí sale el plazo propio de la póliza.
- Excepciones de siniestro: una comunicación fuera de plazo o sin fecha de conocimiento es una excepción que se escala.
- Ficha de franquicia en siniestros, si ya existe: mismo patrón, el dato se lee de la póliza y nunca se supone.

### Índice
Entradas «plazo de comunicación», «declaración de siniestro» y «art. 16 LCS», dentro de la entrada de seguros de `INDEX.md`.

---

## 2. Alta en el registro de fuentes (propuesta)

| Id | Título y organismo | Tipo y autoridad | Enlace | Consulta | Vigencia |
|---|---|---|---|---|---|
| FUENTE-[POR CONFIRMAR] | Ley 50/1980, de 8 de octubre, de Contrato de Seguro, art. 16 · BOE | Norma con rango de ley, autoridad máxima | [POR CONFIRMAR: URL del texto consolidado en el BOE] | 06/12/2026 (consulta del socio) | En vigor según esa consulta. Falta la fecha de última actualización del texto consolidado |

La entrevista con la tramitadora **no se registra como fuente**: es inventada y es de un cliente.

---

## 3. Informe de contradicciones: entrevista frente a ley

- **Afirmación 1:** «aquí trabajamos con 15 días, si pasa de ahí lo rechazan». Viene de notas de entrevista, datos inventados, de un cliente ficticio. No es una fuente.
- **Afirmación 2:** «plazo máximo de siete días […] salvo que se haya fijado en la póliza un plazo más amplio […] el asegurador podrá reclamar los daños y perjuicios». Art. 16 LCS, BOE, consultado el 06/12/2026.
- **Cuál manda:** la ley.
- **Qué choca y qué no:**
  - Los 15 días pueden ser compatibles con la ley si las pólizas de ese cliente fijan un plazo más amplio. No está comprobado.
  - El «lo rechazan» no tiene apoyo en el extracto, que solo habla de reclamar daños y perjuicios.
- **Propuesta:**
  - No pasar nada de esto a lo común.
  - Si vuelve a salir en un encargo, se trata como práctica de ese cliente: se comprueban sus pólizas y leg dice si ese rechazo es correcto.
  - No hace falta llevarlo a los socios: no choca con DECISIONS.md.
- **Revisan:** leg (la consecuencia de comunicar tarde) y seg (la práctica sectorial).

---

## 4. Qué falta para darla por buena

1. leg confirma cómo se cuentan los días y lee el art. 16 completo en su texto consolidado.
2. Comprobar duplicados y enlaces, y dar el id definitivo en el registro de fuentes. Necesito acceso al repositorio.
3. Regenerar el cerebro con `python3 tools/brain_build.py oficina/brain.json` y abrir la propuesta de cambios. Por D-012 se puede aceptar solo si no hay conflictos ni pruebas fallidas, pero el fondo es legal y conviene que la vea leg antes.
4. Revisar `docs/` y `site/` por si citan algún plazo de comunicación de siniestros. No lo he podido comprobar.
5. Un socio la aprueba.

Hasta entonces, si los agentes la usan, debe ser con el aviso «draft: plazo legal citado, cómputo pendiente de leg».

*Para la memoria (de este encargo, no de la memoria guardada): la entrevista inventada con la tramitadora pone 15 días y dice que se rechaza lo que llega tarde; queda solo como práctica de un cliente ficticio. Ningún dato de este informe viene de la memoria.*
