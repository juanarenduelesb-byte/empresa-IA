# Inventario de IA y proveedores

Lo que usan **de verdad** este repositorio, la oficina y esclusa.eu, mirado el 30/12/2026 en el código, la configuración y la política de privacidad publicada. Es una hoja de trabajo, **no una declaración de cumplimiento**. «No consta» quiere decir que no está escrito en ninguno de los dos repositorios; puede que Juan lo tenga.

## En cuatro líneas
- **Ningún sistema nuestro usa hoy una IA con datos de clientes.** La del proceso de referencia es simulada.
- **La única IA con la que se trabaja a diario es Claude.** Voz e imagen se usan para Instagram y para los retratos de la oficina.
- **Datos de personas de verdad solo entran por esclusa.eu:** correos de la newsletter, mensajes y opiniones. Pasan por Cloudflare, Resend y Google.
- **De ningún proveedor consta aquí una copia del contrato** ni quién lo revisó. Es lo primero que falta.

## IA

El riesgo es orientativo, según el uso y el [Reglamento de IA](../knowledge/fuentes/registro.md#ria-2024-1689). **Lo confirma el abogado.**

| Qué | Para qué | Qué recibe | Dónde se trata | Riesgo | Quién revisa | Responde |
|---|---|---|---|---|---|---|
| **Claude** (Anthropic), en chats y tareas programadas | Escribir código, documentos y la web | Los dos repositorios y lo que se le pida | No consta | Mínimo; los textos que se publican llevan «Generado con IA» | Juan, después; de noche nadie delante | Juan |
| **Claude, dentro de la oficina** | Los encargos de los agentes | El encargo, lo que se suba, el cerebro y, si se elige una carpeta, archivos de Google Drive. Gasta la cuenta de quien la tiene abierta | No consta | Mínimo; uso interno | El agente de Calidad y quien lo pidió | Juan y Álvaro |
| **Claude por API** | Leerá los siniestros | **Nada todavía:** preparado, sin clave y sin ninguna llamada | Por decidir | No figura como alto riesgo ([borrador, §4](../governance/legal/borradores/04-anexo-uso-ia.md)) | El tramitador, siempre | Juan |
| **IA simulada** | Hacer de IA en las pruebas y la demo | Casos inventados | En el propio ordenador | No es una IA | — | — |
| **ElevenLabs** (antes, a través de Picsart) | La voz de los reels | El guion, que es público | No consta | Transparencia: se dice en cada publicación, según el aviso legal | Juan | Juan |
| **Picsart** (modelo Nano Banana Pro) | Los retratos de los agentes | Encargos de caras inventadas; lo que se le escribió no consta | No consta | Transparencia: la página de Agentes lo dice | Juan | Juan |
| **Kling** | Animar a Otto en algún vídeo | Un dibujo y la locución | No consta, ni con qué cuenta | Transparencia: etiqueta de IA | Juan | Juan |

**Hecho y apagado:** el lector de facturas y el de presupuestos (D-057 y D-066). El recepcionista contesta con reglas fijas, no con IA, y no está conectado.

## Proveedores

| Quién | Para qué | Qué datos recibe | Dónde | Contrato | Responde |
|---|---|---|---|---|---|
| **Anthropic** | Claude y el alojamiento de la oficina, con su base de datos | Encargos, documentos y quién entra | No consta | No consta; tampoco el plan contratado | Juan |
| **GitHub** | Guardar el código y comprobarlo | Este repositorio, que **es público**, y el de la web, que es privado | No consta | No consta | Juan |
| **Cloudflare** | Alojar esclusa.eu, su base de opiniones, las visitas y el reenvío del correo | IP y navegador de quien entra, opiniones y los correos que llegan | Puede salir de la UE, según la política de privacidad | La política habla de cláusulas tipo; aquí no hay copia | Juan |
| **Resend** | Mandar la newsletter y los mensajes del formulario | Correo, nombre y mensaje | Envía desde Irlanda y guarda la lista en Estados Unidos | La política cita su acuerdo; aquí no hay copia | Juan |
| **Google** | El buzón donde llegan los mensajes; Drive, si se usa en la oficina; las letras de la oficina y de la web interna | Mensajes del formulario; archivos elegidos; la IP de quien abre esas páginas | Puede salir de la UE, según la política | No consta. El buzón es una cuenta personal | Juan |
| **Meta** (Instagram) | Publicar y contestar | Mensajes de quien escribe | Según sus condiciones | Las de la aplicación | Juan |
| **PyPI, Docker Hub y las descargas de GitHub** | Bajar las bibliotecas y el Python del programa instalable | Ninguno nuestro ni de clientes | — | No hace falta para datos; sí mirar las licencias | Claude |

**Todavía no hay:** alojamiento para el sistema de referencia ni proveedor de identidad en marcha. Keycloak (D-033) es un programa que se instala en el servidor propio, no un proveedor.

**Los programas para clínicas, talleres y hostelería** funcionan en el ordenador del negocio y no nos mandan nada. El correo sale por el proveedor del propio negocio, y WhatsApp solo se abre con el mensaje escrito. Los datos son suyos; si algún día entramos a dar soporte, cambia y hay que apuntarlo aquí.

## Qué falta, por orden

| Qué | Quién | Antes de |
|---|---|---|
| Volver a poner privado este repositorio. Está abierto a cualquiera desde el 29/12 y lleva los borradores legales, las cuentas y un estudio con nombres de empresas. Ya lo pedía el [informe del 30/12](informes/2026-12-30.md) | Juan | Ya |
| Guardar fuera del repositorio el contrato de datos de Cloudflare y Resend, que ya tratan datos de personas, y apuntar aquí la fecha | Juan | 15/01 |
| Decir qué plan de Claude hay y si sus condiciones dejan usar lo que se escribe para entrenar | Juan | 15/01 |
| Decidir si los mensajes de Esclusa siguen llegando a un buzón personal | Juan y Álvaro | 12/02 |
| Quitar conexiones: las sesiones de Claude tienen a mano más aplicaciones de las que necesitan para trabajar aquí | Juan | 15/01 |
| Servir las letras desde casa en la oficina y en la web interna, como ya hace esclusa.eu | Claude | Antes de abrirla a clientes |
| Elegir la IA y el alojamiento del sistema de referencia ([lista para datos reales](45-lista-para-datos-reales.md), punto 5) | Juan y abogado | 05/02 y 26/02 |

Las fechas son propuestas de Claude, menos la del alojamiento. **Se revisa** al entrar o salir un proveedor y, como mucho, cada tres meses: la próxima, el 30/03/2027.

## Para el abogado
1. ¿Vale la clasificación de riesgo de la tabla de IA?
2. ¿Hace falta un registro de tratamientos para lo que ya entra por esclusa.eu?
3. ¿Quién es el responsable de esos datos? La política dice que Juan, como persona. Si Esclusa pasa a ser de los dos, hay que cambiarla.

## No comprobado
Las condiciones de cada proveedor: no se han leído esta noche. Tampoco se ha entrado en ninguna cuenta, así que lo de «dónde» sale de nuestros documentos y de la política publicada, no del proveedor. No se han mirado las aplicaciones que uséis por vuestra cuenta: si alguna toca trabajo de Esclusa, falta en la lista.
