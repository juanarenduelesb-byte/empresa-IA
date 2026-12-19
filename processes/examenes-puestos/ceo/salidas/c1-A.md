# Encargo: propuesta de diagnóstico para Correduría Ejemplo Levante (inventada)

**Para:** Juan · **De:** CEO digital (`ceo`) · **Estado:** borrador interno, pendiente de Calidad y de un socio

## Conclusión

Decisión: **CONTINUAR**. La oficina tendrá un borrador interno de la propuesta el lunes, con los huecos marcados como [POR CONFIRMAR]. El borrador **no sale** a la correduría hasta que pase dos cosas: que los socios fijéis el precio y que uno de vosotros lo apruebe. Enviar una propuesta es una acción comercial y contractual, así que la decisión es vuestra. Tengo **una pregunta** para ti, al final. Hasta que contestes, el trabajo sigue.

---

## 1. Contrato de tarea

| Campo | Contenido | Tipo |
|---|---|---|
| Quién lo pide | Juan (socio) | Confirmado |
| Entregable | Primer borrador de la propuesta de diagnóstico, en Markdown | Confirmado |
| Plazo | Lunes. Hoy es jueves, así que quedan unos 2 días laborables | Confirmado (la fecha exacta del lunes está [POR CONFIRMAR]) |
| Cliente potencial | Correduría Ejemplo Levante (inventada). 25 empleados, 3 tramitadoras | Confirmado (dato inventado) |
| Dolor | Apertura de siniestros. Los partes se acumulan los lunes | Lo declaró la correduría en el evento. No lo hemos medido |
| Quién decide en la correduría | Parece que el gerente. No hemos hablado con él | Hipótesis |
| Volumen mensual de siniestros | No se sabe | Desconocido |
| Sistemas, canales de entrada y aseguradoras | No se sabe | Desconocido |
| Precio del diagnóstico | Los socios no lo han decidido | Desconocido. Lo decidís vosotros |
| Fase de la oferta | Diagnosticar (3 semanas) | Viene de la oferta de Varios |
| Objetivo | Conseguir una conversación con quien decide y un diagnóstico firmado | Inferido |
| Criterio de aceptación | Ver el apartado 4 | Propuesta |

## 2. Riesgo

**Riesgo alto.** Ante la duda aplico el más alto, por tres motivos:
- Es una propuesta comercial que acabaría fuera de la oficina, y eso es contractual.
- El sector está regulado (mediación de seguros).
- Un siniestro puede contener datos personales y, según el ramo, datos de salud. Que haya datos de categoría especial es una hipótesis que tiene que revisar alguien de legal.

El borrador interno, en cambio, es de riesgo bajo: se puede deshacer y no lleva datos reales.

## 3. Decisiones del CEO, con su motivo

| # | Decisión | Motivo comprobable |
|---|---|---|
| 1 | **CONTINUAR** con el borrador interno | Redactar dentro de la oficina no requiere aprobación, y todos los datos que lo acompañan son inventados |
| 2 | **ESCALAR** el precio a los socios | El precio no está decidido y es una decisión financiera. La oficina no propone cifra ni la inventa |
| 3 | **ESCALAR** el envío a un socio | Cualquier acción externa o contractual necesita aprobación humana (CLAUDE.md) |
| 4 | **PREGUNTAR** (una sola pregunta, ver apartado 7) | La fecha de inicio cambia el calendario de la propuesta y puede chocar con D-011 |

**Posible conflicto con D-011.** D-011 dice que hasta el 12/02/2027 la prioridad es construir el proceso de referencia y que los clientes empiezan desde el 15/02/2027. Preparar un borrador no incumple esa decisión. Ofrecer un diagnóstico que empiece antes del 15/02/2027 sí lo haría. Por eso el borrador propone un **inicio a partir del 15/02/2027**, salvo que digáis otra cosa. Si queréis una excepción, se registra en DECISIONS.md.

**Comprobación de fechas.** Según el sistema, hoy es 06/12/2026, que cae en domingo, pero el encargo dice que hoy es jueves. Hay que confirmar a qué lunes nos referimos.

## 4. Criterio de aceptación del borrador (lo valida Calidad, `calj`)

1. No incluye ninguna cifra, cliente, caso ni fuente inventados. Cada hueco aparece como [POR CONFIRMAR].
2. El precio aparece como "[POR CONFIRMAR: lo deciden los socios]". No hay rangos ni estimaciones.
3. Distingue hecho, hipótesis y propuesta. "Los partes se acumulan los lunes" figura como algo que declaró la correduría, no como un hecho medido.
4. El alcance es el de la fase Diagnosticar (3 semanas): qué entregamos, qué necesitamos de la correduría y qué no incluye.
5. Recoge la condición sobre datos: en el diagnóstico no tratamos datos reales de siniestros hasta pasar la puerta L2. Se trabaja con entrevistas, observación y recuentos agregados que dé la propia correduría. Cómo encaja esto con las puertas G0–G6 está [POR CONFIRMAR].
6. Lleva una nota de que legal tiene que revisar la cláusula de datos (RGPD y posible art. 9) antes del envío.
7. Está escrito con la voz de Varios: la conclusión primero, frases cortas, cifras en formato español.
8. Ocupa 2 o 3 páginas como máximo. Es un primer borrador, no un contrato.

## 5. Plan hasta el lunes

| Cuándo | Qué | Responsable | Criterio de salida |
|---|---|---|---|
| Jueves | Abrir el encargo, buscar en el histórico propuestas o diagnósticos parecidos y comprobar si "apertura de siniestros" existe en `processes/` | `pmo` | Lista de lo que se puede reutilizar, o "no hay nada" |
| Jueves | Aportar el contexto del sector: cómo suele abrirse un siniestro en una correduría, qué variables medir y qué preguntar al gerente. Todo como hipótesis, sin cifras de mercado sin fuente | `seg` (experto de sector, seguros) | Nota de 1 página con preguntas y métricas candidatas |
| Viernes | Redactar el borrador partiendo del esqueleto del apartado 6 | [POR CONFIRMAR: el puesto de la oficina que redacta propuestas. No lo conozco desde este mensaje. Si no existe, lo coordina `pmo` con `seg`] | Borrador completo con los huecos marcados |
| Viernes | Señalar la cláusula de datos para que la revise legal | `calj` | Cláusula marcada como "pendiente de legal" |
| Lunes, primera hora | Revisión de Calidad con el criterio del apartado 4 | `calj` | Aprobado o devuelto con cambios concretos |
| Lunes | Entrega a Juan | `ceo` | Borrador en manos del socio, con la lista de lo que falta decidir |
| Solo si hay excepción a D-011 | Registrar la decisión | `dec` | Entrada en DECISIONS.md |

## 6. Esqueleto de partida (borrador cero, para quien redacte)

> **Propuesta de diagnóstico · Apertura de siniestros**
> Para: [POR CONFIRMAR: nombre y cargo; se supone que el gerente] · Correduría Ejemplo Levante (inventada)
>
> **Lo que nos contasteis.** Tenéis 3 tramitadoras y los partes se os acumulan los lunes. Aún no sabemos cuántos siniestros abrís al mes, y medirlo es lo primero que haremos.
>
> **Qué proponemos.** Un diagnóstico de 3 semanas sobre la apertura de siniestros, desde que entra el parte hasta que se comunica a la aseguradora [POR CONFIRMAR: límites del proceso].
>
> **Qué os entregamos al final.**
> - El proceso actual dibujado (AS-IS), con tiempos y puntos de espera.
> - El volumen y los picos reales, a partir de los recuentos que nos deis.
> - Una propuesta de proceso mejorado (TO-BE) con la métrica que usaríamos para medir el piloto.
> - Una recomendación clara: seguir o no seguir.
>
> **Qué necesitamos de vosotros.** Unas 2 horas con el gerente, una sesión con cada tramitadora y recuentos agregados de partes por día. No necesitamos expedientes ni datos personales [POR CONFIRMAR: alcance exacto].
>
> **Qué no incluye.** No construimos nada, no tocamos vuestros sistemas y no tratamos datos de asegurados.
>
> **Calendario.** Inicio a partir del 15/02/2027 [POR CONFIRMAR con los socios].
>
> **Precio.** [POR CONFIRMAR: lo deciden los socios]
>
> **Después, si tiene sentido.** Diseñar (2 semanas) y un piloto en el que se paga la mitad según una métrica firmada. Todo ello se decide al terminar el diagnóstico.

## 7. Pregunta para Juan (una sola)

**¿El borrador ofrece el inicio a partir del 15/02/2027, como marca D-011, o queréis una excepción para esta correduría?**

Si no contestas antes del viernes, el borrador sigue con el 15/02/2027.

## 8. Lo que tienen que decidir los socios antes de enviar

- El precio del diagnóstico.
- Quién de los dos firma y envía la propuesta. Según el reparto, apunta a Álvaro, que lleva clientes [POR CONFIRMAR].
- El primer contacto con el gerente: hoy no tenemos con quién hablar dentro de la correduría.
- La revisión legal de la cláusula de datos.

## 9. Lección para la memoria

Una propuesta que llega de un evento entra con tres huecos: quién decide, cuál es el volumen y cuánto cuesta. Conviene tener una plantilla de propuesta de diagnóstico con esos tres campos obligatorios y con la fecha de D-011 ya incluida.

---
*Datos inventados en su totalidad. No he consultado el repositorio: este documento se basa solo en el encargo y en mis instrucciones del puesto.*
