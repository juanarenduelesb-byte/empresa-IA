# Clubes

Programa para clubes de pádel, de tenis, de pádel y tenis, y de golf. Lo pidió Juan el 30/12/2026.

**Estado (30/12/2026):** hechas las fases 1 y 2: la demo que se toca está en [demo/](demo/LEEME.md) y en esclusa.eu, en Servicios. **Todavía no guarda nada:** al recargar vuelve al principio. Club, nombres, cifras y curva de afluencia son inventados.

## Qué enseña ya la demo

| Parte | Qué hace |
|---|---|
| El club desde arriba | Sobre una foto aérea, con jugadores en cada pista. La luz y los focos cambian con la hora, que se arrastra. Con un botón se pasa al 3D, que se puede girar. Las fotos están hechas con IA |
| Pistas | Libre, jugando, últimos 10 minutos, sin cobrar o cerrada, siempre con palabra además de color |
| Cobros | Por jugador y del bar, y el cierre del día |
| Bajas | Una reserva caída se ofrece a la lista de espera |
| WhatsApp | **Simulado.** No sale ningún mensaje |
| Vista del jugador | Reserva desde un móvil dibujado y aparece en el club |
| Golf | Los 18 hoyos, el tee del 1 y dónde va cada partida, calculado con la salida y el ritmo |
| Cargas | Cuándo se llena por día y hora, y en golf en qué hoyo se atasca |

**Cómo se sitúa una partida de golf.** Se calcula, no se mide: 13, 15 y 17 minutos en los par 3, 4 y 5, que son 4 h 30 la vuelta. Es una referencia de reglas de torneo (15 minutos por hoyo), no el ritmo de ningún club. Una partida no empieza un hoyo hasta que la de delante lo despeja. Si el marshal la ve en otro sitio, lo dice y se recoloca con las de detrás.

## Fases

| Fase | Qué | Depende de |
|---|---|---|
| 1 | La demo que se toca | Hecha |
| 2 | En esclusa.eu, dentro de Servicios, con contraseña y marcada «En preparación» (v86, 30/12/2026) | Hecha |
| 3 | El programa para el ordenador del club: reservas, cobros, socios, bonos y clases que se guardan. Es otro perfil del programa de centros | Una conversación con un club |
| 4 | El club de cada cliente: plano, colores y fotos; en golf, el recorrido sobre la foto aérea | Fotos del club y permiso para usarlas |
| 5 | Reservas de los jugadores por internet | Un servidor siempre encendido, y decidir quién lo paga |
| 6 | WhatsApp y pagos de verdad | Cuenta de empresa del club y proveedor de pago |

## Lo que puede salir mal

- **El jugador reserva por internet y nuestros programas viven en un ordenador.** Si está apagado, nadie reserva. La fase 5 pide un servidor y, con él, cuota mensual, copias y datos de jugadores fuera del club. Choca con el pago único.
- **Playtomic ya está ahí.** Da programa al club y, sobre todo, le lleva jugadores: dice tener más de 6.700 clubes y 1,7 millones de jugadores activos al mes (leído en su web el 30/12/2026). Eso no lo podemos dar. Hipótesis: el hueco son los clubes de socios, que no necesitan que nadie les traiga gente, y el golf.
- **Un 3D bonito vende la reunión, no el año.** Quien está en recepción quiere cobrar en dos toques un viernes a las ocho. Hay que verlo con alguien que trabaje en un club antes de la fase 3.
- **El plan hasta el 12/02 es otro.** docs/44 propone no empezar programas nuevos antes de esa fecha. La demo sirve para abrir conversaciones; la fase 3, mejor después.

- **La foto del club manda.** Tiene que ser de dron, inclinada, de 2.700 píxeles de ancho o más y con las pistas vacías. Con una foto de verdad hay que marcar las esquinas de las pistas para que los jugadores caigan en su sitio: eso aún no está hecho. Desde una foto no se puede girar la cámara.

## Cinco preguntas para el primer club

1. ¿Qué programa usáis y cuánto pagáis al mes, contando comisiones?
2. ¿Cuántas reservas llegan por la aplicación, por teléfono y por WhatsApp?
3. La última vez que se cayó una pista en hora punta, ¿qué hicisteis?
4. ¿Cuánto se quedó sin cobrar el mes pasado?
5. En golf: ¿cómo sabe hoy el marshal qué partida está frenando a las demás?
