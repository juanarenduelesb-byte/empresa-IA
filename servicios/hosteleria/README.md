# Hostelería

Programa para bares, cafeterías, restaurantes y grupos pequeños (varios locales del mismo dueño).

**Estado (25/12/2026):** construidas la carta con alérgenos, el coste por plato, las compras y el almacén, los turnos con el registro de jornada, las reservas y el plano de mesas y los registros de cocina, como perfil del programa de centros **sin activar** ([perfil.json](perfil.json); lo activa un socio). Falta que lo mire un dueño de verdad y decidir si una instalación lleva varios locales ([TERMINADO.md](TERMINADO.md); para enseñarlo, la [guía](GUIA.md)). Precio enseñado en la web, 1.190 € más IVA: propuesta de Claude, por confirmar con Álvaro.

**Antes (13/12/2026):** análisis y lista, **sin construir nada** (H1, tanda hostelería de las 02:08), y maquetas estáticas de seis pantallas (H2, tanda de las 02:37). Plan de noches (cinco, sin número ni lanzar) y lo que tenéis que decidir antes, en [PLAN-NOCHES.md](../PLAN-NOCHES.md#fase-hostelería-planificada-el-13122026-h3-sin-lanzar) (H3, tanda de las 04:07). Propuesta de decisión D-054 en [DECISIONS.md](../../DECISIONS.md). Ninguna noche de hostelería se lanza hasta que Juan lo diga. Lista de terminado en [TERMINADO.md](TERMINADO.md); normas leídas, con citas, en [normativa.md](normativa.md).

## Cómo quedaría (maquetas, H2)

Seis pantallas en HTML estático, sin programa detrás y con datos inventados, en [maquetas/](maquetas/index.html), con el estilo de [ESTILO.md](../clinicas-y-centros/ESTILO.md). Sirven para enseñarlas a dueños de bar o restaurante y preguntar antes de construir. Capturas en 1440 y 820 (tablet):

| Pantalla | Qué enseña | Capturas |
|---|---|---|
| [«Hoy» del encargado](maquetas/hoy.html) | APPCC pendiente y fuera de rango, quién falta, reservas, pedidos y platos con margen bajo (HP1) | [1440](../../docs/informes/capturas/2026-12-13/hosteleria/hoy-1440.png) · [820](../../docs/informes/capturas/2026-12-13/hosteleria/hoy-820.png) |
| [APPCC del día](maquetas/appcc.html) | Tablet de cocina con objetivos de 48 px, límite y artículo en cada punto, medida correctora, enfriado con cuenta atrás, limpieza (HO12 a HO15, HP2) | [1440](../../docs/informes/capturas/2026-12-13/hosteleria/appcc-1440.png) · [820](../../docs/informes/capturas/2026-12-13/hosteleria/appcc-820.png) |
| [Carta con alérgenos](maquetas/carta.html) | Versión vigente con lo que hereda cada receta, «sin revisar» y «puede contener», consulta para una mesa (HO3, HO5) | [1440](../../docs/informes/capturas/2026-12-13/hosteleria/carta-1440.png) · [820](../../docs/informes/capturas/2026-12-13/hosteleria/carta-820.png) |
| [Escandallo y pedido](maquetas/escandallo.html) | Coste por ración con merma y último albarán, margen frente al objetivo, pedido sugerido que envía una persona (HO6 a HO8) | [1440](../../docs/informes/capturas/2026-12-13/hosteleria/escandallo-1440.png) · [820](../../docs/informes/capturas/2026-12-13/hosteleria/escandallo-820.png) |
| [Turnos y jornada](maquetas/turnos.html) | Cuadrante con aviso de menos de 12 horas entre jornadas, fichaje con PIN y corrección con rastro, previsto frente a hecho (HO18 a HO20) | [1440](../../docs/informes/capturas/2026-12-13/hosteleria/turnos-1440.png) · [820](../../docs/informes/capturas/2026-12-13/hosteleria/turnos-820.png) |
| [Reservas y mesas](maquetas/reservas.html) | Reservas por teléfono por servicio, plano por zona con mesas juntas, grupos y lista de espera; sin reservas online (HO21 a HO23) | [1440](../../docs/informes/capturas/2026-12-13/hosteleria/reservas-1440.png) · [820](../../docs/informes/capturas/2026-12-13/hosteleria/reservas-820.png) |

Límites de las maquetas: los nombres de alérgenos de la carta siguen el anexo II del Reglamento 1169/2011, copiado literal en [normativa.md](normativa.md) el 13/12/2026 (L1, que también rehízo las capturas de la carta); el IVA del 10 % del escandallo es un ejemplo, no una norma leída; los límites de temperatura citan el art. 4.1 del RD 1021/2022 y el art. 30 del RD 1086/2020 tal como están en [normativa.md](normativa.md).

## La mirada honesta: por qué esto puede salir mal

- **Márgenes estrechos y mucha rotación.** Un bar mira cada euro de cuota y cambia de encargado y de camareros a menudo. Un programa que hay que aprender no sobrevive a la tercera persona nueva. Hipótesis, sin cifras propias: no tenemos ningún dato del sector medido por nosotros.
- **El TPV ya está instalado y manda.** Los cinco programas leídos (tabla de abajo) hacen caja, comandas, mesas, cocina, cobro y, varios, VERI*FACTU. Cambiar de TPV en un bar es caro (hardware, datáfono, cocina, delivery) y arriesgado (un sábado sin caja). **No competimos como TPV**: no tenemos comandero, pantalla de cocina, integración con Glovo o Uber Eats, ni modo sin conexión en varios terminales, y no tiene sentido hacerlo.
- **Lo que piden los grupos del estudio de Álvaro es online.** En el [estudio de prospectos](../../knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/README.md) hay 15 grupos de restauración (prospectos, no clientes) y casi todos piden «reservas, reseñas, eventos y preguntas por WhatsApp». Las **reservas desde la web o Google** necesitan un puente a internet que el programa instalado no tiene (fase E, D-044, sin decidir). Si vendemos «reservas» sin eso, perdemos contra CoverManager o TheFork Manager el primer día.
- **No hay competidor que copiar.** El [análisis del competidor](../00-analisis-competidor.md) no recoge ningún programa de hostelería suyo. Aquí no copiamos un modelo probado: lo inventamos, y eso es más riesgo.
- **Choca con D-011 y D-051.** La prioridad sigue siendo el proceso de referencia hasta el 12/02/2027, y el orden de Oficios está aprobado (Taller → Reformas → Alojamientos → Concesionario). Meter Hostelería es cambiar un orden aprobado: lo decide un socio (D-054).

## Dónde ganamos: lo que el TPV no hace

Leído el 13/12/2026 en las webs de los programas (detalle y fuentes en TERMINADO.md). Ninguna de las páginas leídas dice llevar **APPCC** ni **alérgenos de la carta**; los **escandallos** solo aparecen en Last.app (como «Nuevo») y en Gstock (que es de compras, no TPV); **turnos** y **fichaje** van en otro programa (Cegid enlaza su gestión de turnos como producto aparte; Factorial y Skello son de personal).

Eso es justo lo que la ley obliga a tener por escrito y que hoy suele estar en papel, en una hoja de cálculo o en la cabeza del cocinero:

1. **Carta con alérgenos** que se lleva como registro (RD 126/2015, art. 6.5.a.2.º: «se registre de forma escrita o electrónica»). Cambia un ingrediente del escandallo y cambia el alérgeno en la carta.
2. **APPCC del día**: temperaturas de cámaras y de comidas preparadas, enfriado, recalentado, limpieza y recepción de mercancía, con sus límites del RD 1021/2022 y del RD 1086/2020 en código y con quién lo apuntó. Son las «pruebas» del art. 5.4 del Reglamento 852/2004.
3. **Escandallo y pedido a proveedor**: cuánto cuesta cada plato con el último precio del albarán, qué margen deja y qué pedir mañana.
4. **Turnos y registro de jornada**: cuadrante que avisa de las 12 horas entre jornadas y las 9 diarias (ET art. 34.3) y registro de inicio y fin de cada persona, guardado cuatro años y listo para la Inspección (ET art. 34.9).
5. **«Hoy» del encargado**: lo que falta por apuntar del APPCC, quién entra y quién falta, reservas del día por teléfono, pedidos que llegan y avisos de cámaras fuera de rango.

**El momento de los 10.000 €** (hipótesis, para comprobar con dueños): llega una inspección de Sanidad o de Trabajo y el encargado enseña en la tablet, en dos toques, los registros de temperaturas del último mes, la carta con alérgenos vigente y el registro de jornada, cada uno con quién y cuándo. Y el lunes el dueño ve cuánto le costó cada plato la semana pasada sin abrir una hoja de cálculo.

## Qué NO hacemos (y por qué)

| No hacemos | Por qué |
|---|---|
| TPV, comandas, pantalla de cocina, cobro en mesa | Ya los tienen, cambiar es caro y arriesgado y no aportamos nada |
| Delivery (Glovo, Uber Eats, Just Eat) | Lo integran los TPV; nosotros no tenemos ni el acceso ni el motivo |
| Reservas online desde la web, Google o TheFork | Necesitan la fase E (D-044, sin decidir). Mientras, solo reservas por teléfono y en el local |
| Facturar las ventas del bar | Lo hace el TPV con su VERI*FACTU. Nuestra caja de centros queda apagada en este perfil salvo que el local no tenga TPV (decisión de producto pendiente) |
| Leer las ventas del TPV en directo | No se ha leído la documentación de ninguna API de TPV. Se importa el informe de ventas del día (CSV o Excel) para el escandallo |
| Propinas, hojas de reclamaciones, licencias, aforo, horarios | Son del convenio, del asesor o autonómicos y municipales; no los hemos leído ([normativa.md](normativa.md#lo-que-no-se-ha-leído-y-no-se-promete)) |
| Prometer que el APPCC «cumple» | El plan lo firma el responsable del local (RD 1021/2022, art. 20); el programa lleva los registros, no sustituye al técnico |

## Programas del sector leídos

Leídos el 13/12/2026. Solo lo que dice su web o su ficha; precios solo si aparecen literalmente.

| Programa | Qué es | Lo que dice hacer | Lo que no dice hacer | Fuente |
|---|---|---|---|---|
| CoverManager | Reservas | Depósitos al reservar, recordatorios, reservas desde web, Google y redes, base de comensales (con sus alergias), integraciones; «fixed monthly subscription», sin cifras | TPV, escandallos, APPCC, turnos | [covermanager.com](https://www.covermanager.com/en/customers/restaurants/) |
| TheFork Manager | Reservas | Centraliza reservas de TheFork, Google, TripAdvisor y la web; mesas y comensales; CRM e informes | TPV, carta, APPCC, turnos, inventario | [Capterra](https://www.capterra.es/software/1085063/TheFork-Manager) |
| Last.app | TPV | Comanderos, pantalla de cocina, QR, delivery, reservas, stock, fichaje y «Escandallos» (marcado como nuevo); dice ser compatible con Verifactu | APPCC, alérgenos, pedidos a proveedores, turnos | [last.app](https://www.last.app/en/product/pos-software) |
| Cegid Revo XEF | TPV | Plano de salas, comandas a cocina con descuento de stock, QR, propinas, modo sin conexión, multilocal; Revo Flow para reservas; dice cumplir Verifactu | Escandallos, APPCC, alérgenos, fichaje; turnos e inventario completo son otros productos (Visualtime, Revo Stock) | [cegid.com](https://www.cegid.com/ib/es/productos/tpv-hosteleria-software-restaurantes/), [Revo Control](https://www.cegid.com/ib/es/productos/tpv-hosteleria-software-restaurantes/control-analitica/) |
| Gstock | Compras e inventario | Compras, inventario, pedidos, recetas; integración con varios TPV; planes mensuales de suscripción según su ficha | APPCC, alérgenos, turnos | [Capterra](https://www.capterra.es/software/1019904/gstock) |
| Factorial | Personal | Turnos de todo el equipo «desde un único lugar» (artículo de su blog, interesado) | Nada de cocina ni sala | [factorial.es](https://factorial.es/blog/gestionar-turnos-en-restaurantes/) |

**Lectura de la tabla:** hoy un restaurante que lo quiera todo paga un TPV, un programa de reservas, uno de compras y uno de personal, y el APPCC y los alérgenos siguen en papel. Todos son suscripción. Un programa instalado, de pago único, que junte lo que va en papel (alérgenos, APPCC, jornada) con el escandallo, **al lado** del TPV que ya tienen, es un hueco real. Que el dueño pague por ello es hipótesis: hay que preguntarlo (kit de [primera conversación](../../knowledge/comercial/primera-conversacion/)).

No se pudo leer: la página de Skello (redirige a otro dominio) ni la segunda página de opiniones de Gstock.

## Qué se reutiliza del programa de centros y del Taller

Propuesta: **otro perfil del mismo programa** (como el Taller, D-051 y D-041), porque se lleva el núcleo. Lo propio del sector va en módulos nuevos.

| Pieza que ya existe | Para qué sirve en Hostelería | Qué le falta |
|---|---|---|
| Primer arranque, PIN, roles y sesiones (`seguridad.py`, `sesiones.py`) y nombres de rol por sector (Taller T1) | Entrar en la tablet de cocina y de sala | Roles: dueño, encargado, cocina, sala |
| Pantalla «Hoy» (P1) | «Hoy» del encargado | Su contenido (APPCC pendiente, turnos, reservas, pedidos) |
| Agenda con salas y lista de espera (N4, N6) | Reservas por teléfono por zona o mesa, lista de espera | Plano de mesas y número de comensales; sin reservas online (fase E) |
| Recordatorio de la víspera y WhatsApp con un toque (N7) | Confirmar la reserva | Texto del sector |
| Avisos y reseñas en Google (N8) | Pedir reseña tras la visita | Nada |
| Firma con el dedo y huella que no cambia (`consentimientos.py`, Taller T3 y T4) | Firmar el registro del día y la recepción de mercancía | Las plantillas del APPCC |
| Plantilla propia del negocio copiada en cada uso (inspección del Taller, T3) | Plantillas del APPCC (puntos de control, límites) y de limpieza | Límites numéricos con su artículo y aviso fuera de rango |
| Stock con mínimo y movimientos que no se borran (N16) | Almacén de materia prima | Unidades de compra frente a unidades de receta, mermas |
| Recambios a proveedor (Taller TA14, **aún sin hacer**) | Pedido a proveedor | Se construye una vez y lo usan los dos |
| Gastos con su documento (N15) | Albaranes y facturas de proveedor, último precio | Precio por ingrediente |
| Lectura IA (complemento, [complementos-ia](../complementos-ia/README.md)) | Leer albaranes en foto (IA para lenguaje y ambigüedad; el cálculo, en código) | Todo: es otra familia |
| Comisiones e informes (N17, N19) | Coste por plato, margen, horas por persona | Escandallo |
| Copias, importar y exportar, tablets con QR, cifrado | Tal cual | Importar las ventas del TPV |
| Caja y VERI*FACTU (N12 a N14) | Solo si el local no tiene TPV | Apagado por defecto en el perfil |

**No existe en ningún sitio y es nuevo:** escandallo (receta, ingredientes, coste y alérgenos que se heredan), carta con alérgenos, registros del APPCC con límites, cuadrante de turnos y **registro de jornada**. Este último sirve también a peluquerías, clínicas y talleres con empleados (ET art. 34.9 aplica a cualquier empresa): sería una pieza común, no solo de hostelería.

## Preguntas abiertas (para los socios)

Recogidas como pregunta 18 en [docs/21](../../docs/21-trabajo-nocturno.md#preguntas-para-los-socios):

1. ¿Aprobáis D-054 (familia nueva y su lugar en el orden) o Hostelería espera a cerrar Oficios?
2. ¿Perfil del programa de centros (propuesta) o programa aparte?
3. ¿Qué hacemos con la caja: apagada siempre, o encendida para el bar sin TPV?
4. ¿Conocéis a dos o tres dueños de bar o restaurante para preguntarles antes de construir (kit de primera conversación)? Sin eso, toda esta lista es hipótesis.
5. Precio: [POR CONFIRMAR] (Álvaro). No hay referencia del competidor.
