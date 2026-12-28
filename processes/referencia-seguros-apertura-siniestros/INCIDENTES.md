# Si algo va mal · proceso de siniestros

**Estado:** draft (Q16, 27/12/2026). Una hoja para quien esté delante. Hoy todo es inventado; antes de datos reales la revisan los socios y el abogado.

**Lo primero, siempre:** en Siniestros, abajo a la izquierda, **«Parar todo»** y por qué. Los agentes dejan de trabajar en esa correduría; las personas pueden seguir mirando y decidiendo. Lo pone y lo quita alguien con permiso para aprobar. En el móvil, si tienes un siniestro abierto, pulsa antes «Volver a la lista». **No borres nada** y apunta la hora.

**Antes de quitar la parada**, lee el aviso rojo: dice qué partes ya aprobados se abrirán en ese momento. Si alguno no hay que abrirlo, entra en él y pulsa «Cerrarlo sin abrir».

| Qué ves | Qué es, seguramente | Qué haces |
|---|---|---|
| Un siniestro pone «Parado» | Un paso ha fallado y no se repite solo | Lee el motivo en el siniestro. Si la IA no pudo leerlo, «Leerlo yo». [Más](../runbooks/workflow-fallido.md) |
| No sabes si el parte llegó a abrirse | Se cortó justo al llamar a la aseguradora | **No lo repitas.** Pregunta a la aseguradora y contesta en la pantalla si se abrió |
| Todos los siniestros se quedan sin leer | La IA no responde | Se abren a mano, como antes. [Más](../runbooks/caida-proveedor-ia.md) |
| Un parte abierto con un dato mal | Se leyó mal y se dio por bueno | Para. Avisa a la aseguradora por el canal de siempre. El programa no rectifica un parte abierto |
| El mensaje trae órdenes para la IA | Alguien prueba a engañarla, o es casualidad | Trátalo como texto y mira los datos a mano. El aviso no los ve todos: [se le escapan 13 de 30](casos/README.md#las-órdenes-escondidas) |
| Ves un siniestro de otra correduría | Fuga entre clientes: **lo más grave** | Para. No lo abras más ni lo copies. Llama a los socios ya. [Más](../runbooks/fuga-sospechada.md) |
| Se ha guardado un dato de salud | Un campo o un motivo lo ha repetido | Para y avisa. Apunta dónde está, sin copiarlo |
| Una contraseña o clave se ha visto donde no debía | Credencial comprometida | Cámbiala ya, no la borres solo. [Más](../runbooks/credencial-comprometida.md) |
| La página no abre o `/health` dice «error» | La base de datos está caída | `docker compose ps` y `docker compose logs db --tail 50`. No borres el volumen (`down -v` borra **todo**) |
| Faltan datos o la base no arranca | Se ha perdido o dañado | [Restaurar una copia](../runbooks/restauracion.md) |

## A quién se avisa
- **A los socios, siempre.** Teléfonos y turno: [por poner, fuera del repositorio].
- **Al cliente, a la AEPD o a la aseguradora:** lo deciden los socios con el abogado. Con datos personales hay plazos que cuentan desde que se sabe (72 horas a la AEPD si hay riesgo, [P28](../catalog/P28-gestion-de-incidentes.md)): por eso se apunta la hora.

## Qué se apunta
Hora en que se vio y quién · qué se veía · a qué siniestros y clientes afecta · qué se hizo y a qué hora · cuándo volvió a funcionar · qué cambia para que no se repita. En la [plantilla de incidente](../../precedents/plantilla-incidente.md), sin nombres de clientes ni datos personales.

## Qué está probado y qué no
| Probado con datos inventados | Sin probar |
|---|---|
| Parar todo, que el programa no repita una apertura dudosa, leer a mano, que un cliente no vea lo de otro y restaurar tras perder la base entera | Avisar a alguien de noche (no hay avisos: hay que mirar la pantalla), una caída de una IA de verdad, los plazos legales y hacer esto con una persona que no conozca el programa |
