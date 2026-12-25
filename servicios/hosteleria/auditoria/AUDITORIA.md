# Auditoría de Hostelería: un día entero (H5, 25/12/2026)

Hecha con [recorrido.py](recorrido.py) en 820 (la tableta de cocina y de sala) y en 1440, contra una demo recién creada. Todo inventado. [Capturas](../../../docs/informes/capturas/2026-12-25/hosteleria-dia/).

| Hora | Quién | Qué hace | Cómo fue |
|---|---|---|---|
| 09:05 | Diego, cocina | Mira «Hoy», ficha con su PIN y hace la ronda de temperaturas | Bien |
| 10:20 | Diego | Recibe el pescado: devuelve la merluza, que llega a 7,2 °C, y acepta lo demás con su lote | Bien |
| 10:40 | Sara, encargada | Manda un pedido, publica la semana con un aviso y su motivo, corrige un fichaje que faltaba y revisa los alérgenos de una salsa que cambió de proveedor | Bien |
| 12:10 | Diego | Mira lo que enfría, apunta una tarta que se cae y una limpieza | Bien |
| 13:50 | Ana, sala | Sienta, apunta una reserva con alergia a la mostaza, mira el plano y qué platos la llevan, y guarda una comida testigo del grupo | Bien, con F2 |
| 17:30 | Laura, dueña | Mira qué pasa, el coste de verdad, el margen, la carpeta de la inspección y Gestión | F1 y F3 |

## La ronda de la mañana (HP2)

Cinco lecturas de la tableta de cocina en **23 toques**, contando el teclado, y 2 segundos de máquina. A 2,5 segundos por toque (**supuesto**, con guantes y mirando el termómetro) son unos 58 segundos: menos de los 2 minutos. Ningún botón ni campo de la ronda mide menos de 48 px. **No está medido con una persona**, así que HP2 sigue a medias: el tiempo de abrir cada cámara y leer el termómetro no está dentro.

## Lo que se encontró y se arregló

| # | Qué | Arreglo |
|---|---|---|
| F1 | Quien fichaba más de dos horas antes de su turno salía por la tarde como «No fichó» | Vale cualquier entrada desde que acabó su tramo anterior, hasta ocho horas antes; con prueba |
| F2 | Al ir de una reserva a «Alergias de una mesa», la página se quedaba a media altura | Sube arriba |
| F3 | En la carpeta de la inspección, la cabecera «Lectura» se partía en dos líneas | Solo se parte la huella |
| F4 | «Hoy» repetía a cada persona del turno partido y tenía una fila por alergia y por fecha | Una fila por persona y una por tema, con lo rojo arriba |

## Lo que falta

- **HP3, un segundo local.** La demo tiene un restaurante con 40 platos. El bar del mismo dueño no está, a propósito: el programa lleva **un local por instalación** y no hay decisión de Juan sobre llevar varios (punto 4 del [plan](../../PLAN-NOCHES.md)). Un bar en otra instalación enseñaría lo mismo con otros datos.
- **HP5, que lo mire un dueño o un encargado de verdad.** Es lo que más falta: nadie del sector lo ha tocado.
- Cocina y sala usan el mismo papel, «Equipo»: ven lo mismo. Si un dueño pide separarlos, es un cambio pequeño.
