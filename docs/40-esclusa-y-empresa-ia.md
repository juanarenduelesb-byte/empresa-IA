# Esclusa y empresa-IA: cómo encaja todo

Decisión: [D-059](../DECISIONS.md) (23/12/2026). Este documento dice qué es cada cosa, qué diseño usa y qué falta por alinear.

## Qué es cada cosa

**Esclusa tiene tres partes: aprender, los proyectos de Juan y los servicios.** Las dos primeras son la web de hoy. La de servicios es todo lo que hay en este repositorio, y esta es su oficina oficial.

| Pieza | Qué es | Quién la ve | Dónde vive |
|---|---|---|---|
| **Esclusa** | La marca | Todos | esclusa.eu |
| **esclusa.eu** | Web personal y para aprender: guías, cursos, noticias y proyectos. Sigue igual | Público | Repositorio `esclusa.eu` |
| **La oficina de Esclusa** (empresa-IA por dentro) | Los servicios, los programas, el proceso de referencia y los agentes | Los socios | Este repositorio |
| **Web de servicios** | La parte de servicios, lista para enseñarse: servicios, programas, oficina de agentes, método y seguridad. Sin publicar | Los socios | `web/varios/` |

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
| Instrucciones de los agentes | Dicen «Varios». Cambiarlas crea versiones nuevas que hay que examinar: se estudia antes de tocarlas |

## Lo que tienen que decidir los socios

1. **De quién es la marca.** El dominio y las páginas legales de esclusa.eu están a nombre de Juan. Si el negocio de los dos se llama Esclusa, conviene escribirlo antes del primer contrato: titular, uso y qué pasa si uno se va (preguntas de [02-acuerdo-de-socios-puntos](../governance/socios/02-acuerdo-de-socios-puntos.md)).
2. **Cuándo se publica la web de servicios.** Propuesta: en `esclusa.eu/servicios/`, con su entrada en el menú, sin tocar aprender ni proyectos. Antes hace falta que un socio diga que sí, quitar de esclusa.eu la frase «no se ofrecen servicios» y revisar el aviso legal, la privacidad y el formulario, que hoy es un borrador.
3. **Si la marca está libre.** Buscar «Esclusa» en la OEPM y la EUIPO antes de registrar o de facturar con ese nombre.
