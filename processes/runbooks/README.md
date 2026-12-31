# Runbooks

Procedimientos para cuando algo falla. Los pide la Guía v1.4 §11. Estado: draft. **Los seis se han ensayado** con el sistema de referencia, en Docker sobre Linux y con datos inventados, siguiendo cada hoja al pie de la letra. **Ninguno con una persona que no conozca el programa, ni en el Mac:** falta antes de L2. La hoja corta para quien esté delante, en [siniestros](../referencia-seguros-apertura-siniestros/INCIDENTES.md).

| Runbook | Proceso | Ensayado | Qué se tarda |
|---|---|---|---|
| [Caída del proveedor de IA](caida-proveedor-ia.md) | P26 | 30/12/2026 | 11 s para parar y retomar cuatro siniestros |
| [Fuga de datos sospechada](fuga-sospechada.md) | P28 | 30/12/2026 | 3 s para guardar pruebas y apagar |
| [Credencial comprometida](credencial-comprometida.md) | P30 | 30/12/2026 | 23 s las tres claves |
| [Siniestro parado o a medias](workflow-fallido.md) | P22, P35 | 30/12/2026 | 3 min en retomarse solo |
| [Coste anómalo](coste-anomalo.md) | P29 | 30/12/2026 | 6 s para cortar el gasto |
| [Restauración de copias](restauracion.md) | P26 | 27/12/2026 | 2 s |

Son los tiempos de Claude lanzando los pasos, con pocos datos. Una persona leyendo la hoja por primera vez tardará minutos.

El 31/12 se repitieron la de credencial y la de coste, una detrás de otra, y se corrigió un paso que hacía fallar la segunda.

## Lo que los ensayos han enseñado y falta en el programa
- Nadie avisa: ni de una caída, ni del gasto, ni de una fuga. Hay que mirar la pantalla.
- No queda escrito quién **lee** cada siniestro, solo quién lo cambia.
- Una caída con un modelo caro se anuncia como «Tope de gasto», que confunde.
- El tope de gasto es por siniestro: no hay ninguno por mes ni por cliente.
- «Cómo va» puede salir sin coste aunque se haya gastado.
