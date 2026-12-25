# Esclusa y empresa-IA: cómo encaja todo

Decisión: [D-059](../DECISIONS.md) (23/12/2026). Este documento dice qué es cada cosa, qué diseño usa y qué falta por alinear.

## Qué es cada cosa

**Esclusa tiene tres partes: aprender, los proyectos de Juan y los servicios.** Las dos primeras son la web de hoy. La de servicios es todo lo que hay en este repositorio, y esta es su oficina oficial.

| Pieza | Qué es | Quién la ve | Dónde vive |
|---|---|---|---|
| **Esclusa** | La marca | Todos | esclusa.eu |
| **esclusa.eu** | Web personal y para aprender: guías, cursos, noticias y proyectos. Sigue igual | Público | Repositorio `esclusa.eu` |
| **La oficina de Esclusa** (empresa-IA por dentro) | Los servicios, los programas, el proceso de referencia y los agentes | Los socios | Este repositorio |
| **Web de servicios** | Otra versión de la parte de servicios, hecha aquí: método, servicios, trece programas, oficina de agentes y seguridad. Sin publicar | Los socios | `web/varios/` |
| **Sección Servicios de esclusa.eu** | La que ya está publicada, con contraseña, desde el 23/12: nueve programas con su demo en el navegador y trabajos a medida | Los socios | Repositorio `esclusa.eu` |

**Qué conecta los dos repositorios:** la marca y el diseño. Las reglas de cada uno mandan en el suyo: lo que se decide sobre la web pública se apunta en `docs/decisiones.md` de `esclusa.eu`, y lo del negocio, en `DECISIONS.md` de aquí. No comparten datos, claves ni código.

## Diseño

Los valores salen del código de esclusa.eu (`web/src/esclusa-web-maestro.html`, 23/12/2026). Si la web cambia, se cambian aquí.

| Papel | Claro | Oscuro |
|---|---|---|
| Fondo | `#EDF2F3` | `#06090A` |
| Superficie | `#FAFCFC` | `#11181A` |
| Superficie elevada | `#FFFFFF` | `#192225` |
| Texto | `#0C1416` | `#EDF3F4` |
| Texto secundario | `#56646A` | `#93A2A7` |
| Acento | `#0A6B76` | `#5ED3C8` |
| Texto sobre acento | `#FFFFFF` | `#03201D` |
| Bajo el agua (bloques oscuros) | `#063A42` | `#0A2C31` |
| Segundo color (la persona, en diagramas) | `#5B3FA0` | `#C3B2F5` |
| Correcto, atención, error | `#166B3B`, `#7E520D`, `#B83232` | `#58D68D`, `#F2C35B`, `#F57A7A` |

- **Letra:** Instrument Sans en todo. Titulares grandes, peso 600, muy juntos.
- **Símbolo:** dos ondas, la de arriba en acento y la de abajo en el color del texto al 55 %, y «esclusa» en minúscula.
- **Forma:** esquinas de 30, 22 y 14 px; botones de píldora; fondo liso y líneas finas.
- **No:** cristal, agua de fondo, antetítulos en mayúsculas ni cifras sueltas de adorno (decisiones de Juan del 22/12 en `esclusa.eu`).

## Qué está alineado

| Pieza | Estado a 24/12/2026 |
|---|---|
| Panel de control | Hecho |
| Web para clientes (`web/varios/`) | Hecho: nombre, colores, letra y símbolo. Los textos legales siguen siendo un borrador |
| Mapa interno (`site/`) | Hecho en el repositorio |
| Oficina de agentes (`oficina/`) y sus Word, PowerPoint y Excel | Hecho en el repositorio |
| CLAUDE.md, README e instrucciones | Hecho |
| Programas de gestión y maquetas de Hostelería | Hecho el 24/12 (ES2), en claro y oscuro, con el contraste medido |
| Documentos vivos | Hecho el 24/12 (ES1). Los registros, informes, decisiones y documentos fechados se quedan como se escribieron |
| Plantillas de la oficina e impresos de los programas | Hecho el 24/12 (ES3). Los archivos de Word, PowerPoint y Excel usan Arial porque se abren en otros ordenadores |
| Diagnóstico en PDF del panel | Pendiente: no está en este repositorio |
| Instrucciones de los agentes | **Siguen diciendo «Varios».** Desde el 25/12 (W14) hay una versión con «Esclusa» guardada para los 18 puestos que lo dicen, sin examinar ni activar. Falta que decida Juan (más abajo) |

## Instrucciones de los agentes: qué dicen y cómo cambiarlas (ES4, 24/12/2026)

**Estado:** estudio y propuesta del 24/12. Las versiones nuevas se guardaron el 25/12 (W14, al final de este apartado). Ninguna ficha ni habilidad en uso ha cambiado.

### Qué hay (contado en el repositorio)

| Dónde | En `main` | En la rama `fase-1-mejoras` |
|---|---|---|
| Fichas: campos que forman la versión (`CAMPOS` de `src/varios/agentes/versiones.py`) | 37 menciones en 12 puestos | 146 en 20 puestos; las que más, `fnz` (43), `leg` (25), `ase` (13) y `prop` (12) |
| Habilidades (`tools/org_data/habilidades.py`) | 8 menciones en 8 habilidades | 8 |
| Regla común («con la voz de Varios», `REGLAS_OFICINA`) | 1, para todos | 1 |
| Texto fijo de la oficina (`oficina/index.html`) | Dice «Esclusa» en todo menos en un título: «CONTEXTO DE VARIOS» | Sin mirar: se actualiza al fusionar `main` |

### Qué pasa hoy

- **Un agente recibe los dos nombres en el mismo mensaje:** la oficina le dice que trabaja en Esclusa y su ficha, que en Varios. Puede escribir «Varios» en un borrador para un cliente. Es un riesgo razonado; no se ha medido.
- **Cambiar una letra de una ficha crea otra versión.** La huella es del texto entero, así que la nota y las aprobaciones de la versión en servicio no valen para la nueva. En la rama hay 28 versiones activas y examinadas, y 17 de ellas dicen «Varios».
- **Hueco encontrado:** la huella solo guarda el **nombre** de las habilidades, no su texto, y tampoco cubre la regla común. Se puede cambiar lo que recibe un agente sin que lo note el control de versiones. Afecta a cualquier cambio, no solo a la marca.

### Opciones

| Opción | Qué se hace | Exámenes que hay que repetir | Pega |
|---|---|---|---|
| **A. Una aclaración común** | La oficina añade a todos: «La empresa se llama Esclusa. Donde tu ficha dice Varios, es Esclusa; escribe siempre Esclusa». Se corrige el título «CONTEXTO DE VARIOS» | Ninguno por norma: las fichas no cambian. Conviene probarlo con tres puestos | Las fichas siguen diciendo Varios por dentro |
| **B. Con el siguiente cambio** | Cada ficha pasa a Esclusa la próxima vez que se cambie por otro motivo y se examine | Ninguno de más | Tarda, y algunas quizá no se toquen nunca |
| **C. Todas de golpe** | Se cambian los 20 puestos y se examinan de nuevo | Los 20 | Mucho gasto para comprobar un nombre |
| **D. Heredar la nota** | El código acepta que una versión igual salvo esa palabra conserve la nota | Ninguno | Abre una excepción en la regla que da valor al examen (D-030, D-036). **No la recomiendo** |

### Propuesta

**A ahora y B después**, en este orden:

1. Esperar a que acabe la prueba de control (W9 a W11). Cambiar el mensaje a mitad haría que las salidas con y sin ficha no se pudieran comparar.
2. Poner la aclaración en la oficina y probarla con `prop`, `leg` y `comj`, que son los que escriben para fuera: tres encargos inventados cada uno, y ninguna salida puede decir «Varios» como nombre.
3. Desde entonces, una versión nueva no se acepta si dice «Varios» como nombre. Es una prueba de código, no un examen.
4. Aparte, meter en la huella el texto de las habilidades y de la regla común. Es una decisión propia, porque daría versión nueva a todos los puestos: conviene hacerla coincidir con el próximo examen general.

**Lo que decide Juan:** si vale A y B, y cuándo se cierra el hueco de las habilidades.

### Qué se ha dejado preparado (W14, 25/12/2026)

- **18 versiones nuevas en el historial**, una por puesto que dice «Varios»: `admj`, `ase`, `cfo`, `comj`, `conta`, `exito`, `fnz`, `ind`, `kpi`, `leg`, `logi`, `proj`, `prop`, `prov`, `sal`, `sec`, `seg` y `ux`. Solo cambia el nombre: 141 menciones contando la regla común y las habilidades aparte. En `ux`, además, la referencia de la marca pasa de D-007 y `site/` a D-059 y este documento.
- **No están examinadas ni activadas.** El código no deja activarlas: no tienen nota, y la de la versión anterior no se hereda.
- **La ficha que recibe hoy el agente es la misma.** La oficina manda la ficha de `tools/org_data/agentes.py`, esté activada su versión o no. Si se cambiara ahí, fusionar la rama pondría en uso textos sin examinar.
- **Cuando un socio lo diga por escrito:** `python3 tools/nombre_esclusa.py aplicar` cambia las fichas, las habilidades y la regla común, y después se regenera. Una prueba comprueba que el resultado es letra por letra la versión guardada.
- **Lo que no cambia:** las rutas (`src/varios`), los códigos como `VARIOS-001-1`, la palabra «varios» y los historiales antiguos.

**Ojo:** guardar las 18 versiones no obliga a la opción C. Sigue valiendo la propuesta de arriba, la aclaración común, que no necesita repetir exámenes. Si Juan elige la ficha corta (W13), lo más barato es escribirla ya con «Esclusa» y examinar una sola vez.

## Lo que tienen que decidir los socios

1. **De quién es la marca.** El dominio y las páginas legales de esclusa.eu están a nombre de Juan. Si el negocio de los dos se llama Esclusa, conviene escribirlo antes del primer contrato: titular, uso y qué pasa si uno se va (preguntas de [02-acuerdo-de-socios-puntos](../governance/socios/02-acuerdo-de-socios-puntos.md)).
2. **Una web de servicios o dos.** Desde el 23/12 esclusa.eu ya tiene la suya en `/servicios/`, con contraseña. La de `web/varios/` se pensó para esa misma dirección. Propuesta: quedarse con la publicada, que tiene demos de verdad, y llevarle de aquí lo que le falta. La comparación y la lista de lo que falta para abrirla están en [web/varios/PUBLICAR.md](../web/varios/PUBLICAR.md).
3. **Si la marca está libre.** Buscar «Esclusa» en la OEPM y la EUIPO antes de registrar o de facturar con ese nombre.
