# Lista para usar datos reales (puerta L2)

**Hoy no se puede meter ningún dato real de un cliente.** De los 16 puntos, 2 están, 7 a medias y 7 sin empezar. Mirado el 30/12/2026 en el código, probando, y no en lo que dicen los documentos. Vale para el [proceso de referencia](39-proceso-referencia.md); los programas que se instalan en el ordenador de un negocio necesitan la suya.

**Fecha propuesta para revisar la puerta: 12/03/2027.** No es un compromiso: la [Guía v1.4](fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md) (§15) dice que una puerta no se pasa por calendario y que, si falla una prueba crítica, no se avanza. Antes tienen que estar aceptadas L0 (con datos inventados) y L1 (con datos nuestros). Las fechas de abajo son propuestas de Claude, menos las dos que ya estaban en [DECISIONS.md](../DECISIONS.md).

## Papeles

| # | Qué tiene que ser verdad | Hoy | Qué falta | Quién | Fecha |
|---|---|---|---|---|---|
| 1 | Hay una empresa que pueda firmar | 🔴 No consta | Forma jurídica | Álvaro y gestor | 08/01 (ya fijada) |
| 2 | Contrato y encargo del tratamiento firmados | 🟡 [Borradores](../governance/legal/borradores/README.md) sin revisar | Revisarlos y firmarlos con el cliente. **Para el abogado** | Álvaro y abogado | 26/02 |
| 3 | Está escrito quién responde de los datos, para qué, con qué base y cuánto se guardan | 🟡 Una propuesta en el [encargo](../governance/legal/borradores/02-encargo-tratamiento.md); los plazos, en blanco | Ficha del tratamiento y plazos. **Para el abogado** | Los dos y abogado | 26/02 |
| 4 | Se ha decidido si hace falta una evaluación de impacto | 🔴 Es una pregunta sin contestar | Contestarla y, si toca, hacerla. **Para el abogado** | Abogado | 26/02 |
| 5 | La IA y el alojamiento están elegidos, con contrato, región y condiciones de uso de los datos | 🔴 Solo hay una IA simulada y ningún servidor | Elegir los dos y firmar con cada uno | Juan; condiciones, abogado | 05/02 el alojamiento (ya fijada); 26/02 la IA |

## Sistema

| # | Qué tiene que ser verdad | Hoy | Qué falta | Quién | Fecha |
|---|---|---|---|---|---|
| 6 | Un cliente nunca ve lo de otro | 🟢 [Probado](../tests/db/test_aislamiento.py) en la base, la API, la búsqueda y la copia restaurada | Repetirlo en el servidor de verdad | Claude | 05/03 |
| 7 | Nada sale sin el sí de una persona, y se puede parar todo | 🟢 [Probado](../tests/db/test_aprobacion_y_parada.py) | — | — | — |
| 8 | Se entra con contraseña y segundo factor | 🔴 La entrada es simulada, sin contraseña | Poner Keycloak (D-033, aprobada) y limitar los intentos | Claude; Juan, el servidor | 26/02 |
| 9 | **Se pueden borrar o devolver los datos de un cliente** | 🔴 **No se puede.** Se borra el texto de un mensaje o de un documento, uno a uno; los hechos leídos, las cartas y el libro se quedan. Probado hoy: ni el administrador puede borrar un cliente, porque la auditoría lo impide | Decidir qué se borra, qué se conserva y cuánto (**para el abogado**); después, construirlo, también para las copias | Abogado y Claude | 19/02 |
| 10 | Todo va cifrado, al viajar y guardado | 🔴 Ni la página, ni la base, ni las copias | HTTPS, base y copias cifradas, y dónde se guarda la clave | Claude; Juan, el servidor | 26/02 |
| 11 | Hay copias fuera del ordenador y se sabe volver | 🟡 [Restaurar está probado](../processes/runbooks/restauracion.md); la copia es a mano y no sale del ordenador | Que se haga sola, y fijar cuánto se puede perder y tardar | Claude; los dos, las cifras | 05/03 |
| 12 | Sin entrar no se ve nada | 🟡 Los encargos piden entrar. La oficina, su cerebro y la lista de la API se abren sin entrar | Cerrarlos o quitarlos del servidor | Claude | 05/02 |
| 13 | A la IA solo va lo necesario | 🟡 No se guarda lo que se le manda, pero recibe el mensaje entero, con nombres y lo que traiga | Decidir si se tapan nombres y qué hacer si trae datos de salud. **Para el abogado** | Claude y abogado | 19/02 |
| 14 | Sabemos cuánto acierta | 🟡 50 casos escritos; ninguna IA los ha leído y no hay umbral | [Medir](../processes/referencia-seguros-apertura-siniestros/casos/GUIA-MEDIR.md) y fijar el umbral | Juan y Álvaro | 22/01 |

## Personas

| # | Qué tiene que ser verdad | Hoy | Qué falta | Quién | Fecha |
|---|---|---|---|---|---|
| 15 | Si algo va mal, alguien se entera y sabe qué hacer | 🟡 Hay [seis hojas](../processes/runbooks/README.md), ensayadas por Claude y no por una persona. No hay avisos, ni queda escrito quién lee cada siniestro | Avisos, registro de lecturas, teléfonos y un simulacro con los dos | Los dos y Claude | 05/03 |
| 16 | Los dos socios lo aceptan por escrito, con lo que queda por resolver | 🔴 | Reunión con esta lista delante | Juan y Álvaro | 12/03 |

## Lo que más puede retrasarlo
1. **El abogado.** De él dependen seis puntos (2, 3, 4, 5, 9 y 13). Si no se le llama en enero, la fecha no vale.
2. **El borrado (9).** No consta como pendiente en ninguna lista anterior. Toca la auditoría, que está hecha para que nadie la cambie: hay que pensarlo antes de construir.
3. **El servidor (5).** Sin elegirlo no se pueden cerrar el 6, el 8, el 10 ni el 11.

## Mientras tanto
Solo casos inventados, también en las demos y al medir la IA. Quitar los nombres a un siniestro real no basta: puede seguir reconociéndose a la persona. Si alguien manda uno, no se carga y se avisa a los dos socios.

## No comprobado
Lo que hayáis firmado o hablado fuera del repositorio. No hay una prueba de seguridad hecha por alguien de fuera ni un repaso automático de fallos conocidos en las bibliotecas: el [marco legal](fuentes/Marco_Integral_Legal_Ciberseguridad_IA_Espana_UE_2026-11-16.md) (§13) los pide antes de producción, según el riesgo. Esto no es asesoría jurídica.
