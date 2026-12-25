# Auditoría: un día de un autónomo, de presupuesto a cobro (GT4)

Recorrido con un navegador sobre la demo de `gestion` el 24/12/2026, a 1440, 820 y 390 píxeles, en claro y oscuro. Todo inventado. **Lo hizo un programa, no un electricista:** los toques y los fallos son de verdad; el tiempo de una persona, no.

## El recorrido

| Paso | Qué se comprueba | Resultado |
|---|---|---|
| Hoy | Sin facturar, lo que deben, los pagos de la semana y los gastos incompletos | Cada tarjeta lleva a su sitio ([captura](../../../docs/informes/capturas/2026-12-24/gt4-hoy-1440.png)) |
| Factura | De un presupuesto aceptado de un particular que nunca dio su NIF | **7 toques** con el NIF y la dirección; 4 si ya están ([captura](../../../docs/informes/capturas/2026-12-24/gt4-falta-el-nif-1440.png)) |
| Cobro | El importe pendiente ya está escrito | 2 toques |
| Aviso | Mensaje escrito para una factura vencida hace 69 días | Lo manda una persona; no pide intereses |
| Pago | El resto de un gasto pagado a medias | 2 toques |
| Libros | Ingresos y gastos del trimestre en CSV | Bajan y suman lo mismo que las pantallas |

**GEP2, «menos de un minuto»:** al navegador le cuesta cinco segundos y al programa casi nada. Eso no dice cuánto tarda una persona: **la hipótesis sigue sin medir** hasta que lo haga alguien con un cronómetro.

## Lo que salió y se arregló

| # | Gravedad | Qué pasaba | Arreglo |
|---|---|---|---|
| A1 | Alta | Si faltaba el NIF, había que ir a la ficha, abrir un apartado cerrado, guardar y volver a buscar el presupuesto | Se pide en el mismo sitio y queda guardado en la ficha |
| A2 | Media | El aviso de cobro a una empresa empezaba «Hola, Cafetería:» | A una empresa o a una comunidad, «Hola:» |
| A3 | Media | La lista de facturas decía «Vigente», que no le dice nada a quien espera cobrar | Cobrada, a medias, vencida o por cobrar, con lo pendiente |
| A4 | Media | En el móvil, el importe de facturas y gastos y los botones de cobrar quedaban fuera de la pantalla | Fichas en «Cobros y pagos» y columnas de menos en las listas |
| A5 | Baja | En el móvil, el documento de la factura cortaba el importe. **También pasaba en Presupuestos** | Cabe entero en los dos |

## Revisión del código por otro agente

Otro agente que no lo había escrito leyó GT1 a GT4 y probó 300 presupuestos al azar. **Ni un céntimo mal**, y las facturas de los demás perfiles salen idénticas (118 inventadas; faltó la inversión del sujeto pasivo en su muestra). Encontró esto, ya arreglado y con prueba:

| Gravedad | Qué pasaba |
|---|---|
| Alta | Se podía devolver en efectivo un trabajo de 1.000 € o más, y corregir un gasto pagado en efectivo hasta pasar ese importe (Ley 7/2012, art. 7.Uno) |
| Alta | Un trabajo **no sujeto** (art. 69 de la Ley del IVA) salía como «exento». Ahora solo se admite la exención del art. 20 |
| Media | La misma factura con el nombre del proveedor escrito de otra manera no avisaba: ahora se mira también el NIF |
| Media | Se admitían fechas de 1900, y la base dejaba anular por detrás un gasto pagado o sustituir una fila entera |
| Media | «Hoy» contaba los gastos incompletos de un año y la lista abría el trimestre |
| Baja | Un número enorme o un carácter invisible daban un error interno. Lo primero pasaba en todos los programas |

**También en los demás programas:** un `INSERT OR REPLACE` sustituía una fila que no se puede borrar (facturas, tickets, consentimientos…) sin que la base avisara. Arreglado en el repaso de esa misma noche para todos. Ningún código del programa lo usaba. Quien pueda abrir el archivo con otra herramienta puede quitar los avisos: contra eso están el cifrado y las copias, no esto.

## Lo que sigue mal o no se ha probado

1. **No sirve para facturar de verdad.** VERI\*FACTU está apagado. Lo dice la pantalla, el PDF y la demo.
2. **Se factura el presupuesto entero.** Si se hace la mitad, si hay un extra o si el cliente paga una señal, no hay forma. En los oficios es lo normal, no la excepción: **es lo primero que habría que añadir.** La demo de Presupuestos dice «la mitad al empezar», y Gestión no sabe facturar esa mitad.
3. **El NIF no se comprueba**, solo que esté. Uno mal copiado sale en la factura y obliga a rectificar.
4. **No lee la foto del recibo** y no funciona fuera del ordenador del negocio ([README](README.md#lo-que-se-deja-fuera-y-conviene-saberlo-antes-de-venderlo)).
5. No se puede repartir un cobro entre varias facturas de golpe ni cruzarlo con el banco.
6. Ninguna gestoría ha visto los libros. Si su programa no los importa, no ahorran nada.
7. Las pestañas de «Presupuestos» ya son ocho. Con Gestión activada, el menú debería separar presupuestos y dinero; hoy todo cuelga de «Presupuestos».
