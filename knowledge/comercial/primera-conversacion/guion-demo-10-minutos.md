---
tipo: "metodologia"
id: "guion-demo-10-minutos"
estado: "draft"
---
# Guion de demo de 10 minutos

**Estado:** draft (V1). Solo **después** de la [conversación de 30 minutos](guion-30-minutos.md): en una segunda reunión, o al final de la primera si lo pide él. Sin saber qué le duele, la demo es un catálogo de pantallas. Método: **«do the last thing first»** de *Great Demo!* (Peter Cohan): primero el resultado que le importa y después, solo si quiere, cómo se llega ([SKMurphy, 2014](https://www.skmurphy.com/blog/2014/02/20/improve-your-sales-pitch/); [SalesPOP, 2018](https://salespop.net/sales-management/flip-your-sales-demo-upside-down/)).

## Antes (5 minutos)
1. **Arranca la demo** del sector y comprueba que entra (instrucciones en el [cierre de centros](../../../servicios/clinicas-y-centros/CIERRE.md#cómo-probarlo-en-10-minutos)): `python3 -m centros --demo --sector dental` (o `fisio`) desde `servicios/clinicas-y-centros/programa`. Usuarios de la demo: Sara Pons (recepción, PIN 3691), Marta Ruiz (profesional, 4826) y Laura Méndez (dirección, 2580).
2. **Ten a mano una tablet** o una ventana de 820 de ancho: la firma con el dedo es lo que más se entiende.
3. **Elige el resultado** según lo que te contó en la conversación (tabla de abajo). Uno solo.

## Durante
| Min | Qué se hace | Qué se dice |
|---|---|---|
| 0–1 | **Encuadre** | «Todo lo que vas a ver es inventado: pacientes, citas, importes. Es un programa en construcción; todavía no lo vendemos.» |
| 1–3 | **El resultado primero** | La pantalla que responde a su problema (tabla). «Me contaste que [su frase literal]. Así quedaría al final del día.» |
| 3–8 | **Cómo se llega**, según su interés | Si pregunta «¿y cómo se hace?», se retrocede un paso cada vez. Si no pregunta, no se enseña. Se le deja tocar la tablet. |
| 8–10 | **Preguntar y cerrar** | «¿Qué te falta para que esto te sirva el lunes?» · «¿Qué no te convence?» · Pedir un compromiso pequeño (como en el [guion de 30 minutos](guion-30-minutos.md#el-compromiso-del-final)). |

Si el resultado no le interesa, se para la demo y se vuelve a preguntar: es que no hemos entendido su problema (*«It's back to discovery»*).

## Qué resultado enseñar primero (centros)
| Si le duele… | Empieza por… | Sector de la demo |
|---|---|---|
| El papeleo de presupuestos y firmas | El **presupuesto firmado en la tablet**: el paciente desmarca lo que no quiere y firma con el dedo ([guía dental](../../../servicios/clinicas-y-centros/dental/GUIA.md#el-plan-y-el-presupuesto)) | Dental |
| No saber qué está hecho y qué falta | **Tratamientos pendientes y hechos** en la ficha, con el odontograma ([guía dental](../../../servicios/clinicas-y-centros/dental/GUIA.md#lo-hecho-y-lo-pendiente)) | Dental |
| La evolución del paciente | La **gráfica del dolor** por sesión y el plan de ejercicios en A4 ([guía de fisio](../../../servicios/clinicas-y-centros/fisio/GUIA.md#qué-mirar)) | Fisio |
| La agenda: dobles citas, huecos | **Hoy** y la **agenda** por profesional o por box, con «Buscar hueco» y «Falta firmar» | Cualquiera |
| El cierre de caja | El **cierre de caja** y los **informes** de dirección | Cualquiera |

## El Taller (cuando exista su demo)
Hoy (11/12/2026) el Taller solo tiene el perfil (T1): `--sector taller` arranca con agenda, caja y stock, pero sin vehículos ni órdenes, así que **todavía no se enseña**. La demo completa llega con la tarea T5 de esta noche ([docs/21](../../../docs/21-trabajo-nocturno.md)). Antes de enseñarlo, **mira en [TERMINADO.md de Oficios](../../../servicios/oficios/TERMINADO.md) qué líneas están en ✔** y enseña solo esas. Lo previsto, por orden de lo que suele doler:
| Si le duele… | Empieza por… | Tarea |
|---|---|---|
| Discusiones por lo que se autorizó | El **presupuesto aceptado y firmado** por el cliente, o su renuncia expresa (RD 1457/1986, art. 14) | T4 |
| «El coche ya venía así» | La **recepción en la tablet** con fotos, kilómetros, combustible y firma | T3 |
| No saber en qué está cada coche | La **orden de reparación** con sus estados | T5 |
| Buscar los datos del coche | La **ficha del vehículo** por matrícula | T2 |

## Lo que no se enseña ni se dice
| No | Por qué |
|---|---|
| Ningún precio nuestro | Está **[POR CONFIRMAR]** (Álvaro, `negocio/finanzas/precios/`). Si pregunta: «Todavía no lo tenemos». La cifra del competidor es solo referencia interna ([análisis](../../../servicios/00-analisis-competidor.md)) |
| «Cumple VERI*FACTU» o «cumple el RGPD» | VERI*FACTU está ◐ en todos los sectores y lo legal es borrador para abogado ([CIERRE](../../../servicios/clinicas-y-centros/CIERRE.md#qué-falta-y-de-quién-depende); [guía de voz](../../identidad/voz.md), regla 7) |
| Una fecha para instalarlo | No se instala en ningún negocio real hasta cumplir los requisitos para vender ([CIERRE](../../../servicios/clinicas-y-centros/CIERRE.md#cómo-se-instala-hoy)) |
| «Con IA» | El programa de centros no usa IA. No se promete lo que no hace |
| Cifras de ahorro («te ahorra 5 horas») | No hay línea base medida ([guía de voz](../../identidad/voz.md#ejemplos-buenos-y-malos)) |
| Lo que está en ◐ o ✘ en TERMINADO.md | Si lo pregunta: «Eso todavía no está» |
| Sus datos reales | No se mete ni un paciente, cliente ni matrícula real, ni «para probar» (D-011) |
| Funciones que no le importan | Diez minutos son para su problema, no para el catálogo |
