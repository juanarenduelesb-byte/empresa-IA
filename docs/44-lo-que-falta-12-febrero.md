# Lo que falta para el 12/02/2027

Mirado el 30/12/2026 y puesto al día el 31/12 con lo que se cerró esa noche: cada punto de la [lista maestra](10-plan-12-semanas.md#lista-maestra-a-12022027), en el repositorio y no en lo que dicen los documentos. «No consta» quiere decir que no está apuntado aquí; si está hecho, basta con decirlo.

## En cuatro líneas

- **De 32 puntos: 13 hechos, 12 a medias y 7 sin empezar o que no constan.** El 30/12 eran 9, 14 y 9. Quedan seis semanas y un día.
- **El código no es el problema.** Claude ya ha hecho los cinco encargos que tenía. Los 19 puntos que faltan esperan a Juan, a Álvaro o a un profesional.
- **Lo más urgente no es de programar:** la clave para medir una IA de verdad, el gestor, el abogado y la primera conversación.
- **Tal como va, el 12/02 habrá un sistema que funciona y no una empresa lista para vender.** Todavía se puede cambiar, si esas cuatro cosas empiezan antes del 08/01.

## La lista, punto por punto

### Empresa
| Punto | Estado | Prueba o qué falta | Depende de |
|---|---|---|---|
| Acuerdo de socios | 🔴 No consta | Hay [14 puntos por decidir](../governance/socios/02-acuerdo-de-socios-puntos.md). Era para el 22/11 | Juan y Álvaro |
| Forma jurídica | 🔴 No consta | Preguntas para el gestor en [docs/27](27-finanzas.md). Fecha límite: 08/01 | Álvaro y gestor |
| Forma de facturar | 🔴 No consta | Sale de la anterior | Álvaro y gestor |
| Claude contratado y conectado | 🟢 Hecho | Trabaja aquí cada noche | — |

### Producto
| Punto | Estado | Prueba o qué falta | Depende de |
|---|---|---|---|
| Entorno con CI y escáner de secretos | 🟢 Hecho | `ci.yml` y `check_repo.py`. GitHub vuelve a comprobar desde el 29/12 | — |
| Modelo de datos con auditoría | 🟢 Hecho | `test_migraciones.py`, desde cero | — |
| Autenticación y cliente desde la identidad | 🟡 A medias | El cliente sale siempre de la identidad. La entrada es **simulada, sin contraseña**. El proveedor de verdad (D-033) está aprobado desde el 30/12 y sin construir | Juan, el servidor; Claude lo hace |
| Pruebas de separación | 🟢 Hecho | `test_aislamiento.py` | — |
| CEO con cinco decisiones | 🟡 A medias | 25 de 25 **con una IA simulada**. El Control A, del 18/12, sigue sin darse por bueno. El límite de coste que pedía S4 ya está (`test_tope_de_gasto.py`); la cifra, 0,50 €, es una propuesta (D-070) | Juan y Álvaro |
| Motor con estados, reintentos e idempotencia | 🟢 Hecho | `test_motor_persistente.py`: se corta a mitad y no pierde ni repite | — |
| Puerta de herramientas, aprobaciones y parada | 🟢 Hecho | `test_puerta.py` y `test_aprobacion_y_parada.py` | — |
| Conocimiento con permisos y citas | 🟢 Hecho | Se busca en la pantalla de la oficina con la API, con cita, y un cliente no ve lo de otro (`test_conocimiento_originales.py`). Solo texto: ni PDF ni Word. El proceso del siniestro aún no la usa y nadie de fuera la ha probado | — |
| Proceso de referencia de punta a punta | 🟡 A medias | Los 20 lo recorren (`test_ensayo_control_b.py`). La lectura la hace una **IA simulada** | Juan: la [medición](../processes/referencia-seguros-apertura-siniestros/casos/GUIA-MEDIR.md) |
| Examen de 50 casos superado | 🟡 A medias | Los 50 están escritos. En tres faltan reglas (S48, S49 y S50). Ninguna IA los ha leído y no hay umbral | Álvaro: umbral y reglas, con un tramitador. Juan: medir |
| Pruebas de instrucciones escondidas | 🟡 A medias | Los frenos funcionan; el detector ve 17 de 30 que no conocía. Lo que no ve lo tiene que parar la revisión | Claude, después de medir |
| Panel usable por no técnicos | 🟡 A medias | Existe y se ha recorrido con un navegador. **Ninguna persona de fuera lo ha usado** | Álvaro |
| Métricas | 🟢 Hecho | `test_metricas_siniestro.py`. El coste sale vacío hasta medir | — |
| Copias con restauración probada | 🟢 Hecho | `test_copia_bd.py`, y ensayada el 27/12 en Linux. En el Mac, no | — |
| Demo desplegada con datos inventados | 🔴 Sin empezar | Solo funciona en un ordenador. Falta elegir dónde y cómo se entra | Juan decide y paga; Claude lo hace |
| L0 cerrada | 🟡 A medias | La Guía pide flujo entero, pruebas, estados, registros y **coste estimado**. Falta el coste, y que alguien la acepte por escrito | Juan: medir. Los dos: aceptar |
| Lista para L2 (datos reales) | 🟢 Hecha la lista | [16 puntos](45-lista-para-datos-reales.md) con fecha propuesta: 2 están, 7 a medias y 7 sin empezar. **Hoy no se puede usar ningún dato real** | — |

### Seguridad y legal
| Punto | Estado | Prueba o qué falta | Depende de |
|---|---|---|---|
| Política de uso y aprobaciones | 🟡 A medias | La [de aprobaciones](../governance/politica-aprobaciones.md), aprobada el 30/12. La [de uso](../governance/legal/borradores/06-politica-uso-ia.md) y la [matriz](../governance/legal/borradores/05-matriz-aprobaciones.md) siguen en borrador | Juan y Álvaro |
| Inventario de IA y proveedores | 🟢 Hecho | [Siete usos de IA y siete proveedores](46-inventario-ia-y-proveedores.md). Contratos, planes y dónde se tratan los datos: casi todo «no consta» | Lo que no consta, Juan |
| Runbooks | 🟢 Hecho | [Los seis](../processes/runbooks/README.md), ensayados por Claude en Linux. Falta un simulacro con una persona | — |
| Contrato y DPA revisados | 🟡 Borrador | Escritos el 26/11 y sin revisar. No consta que se haya pedido presupuesto | Álvaro y abogado |
| Ningún dato real usado | 🟢 Hecho | No consta ninguno de un cliente; las pruebas son inventadas | — |

### Comercial
| Punto | Estado | Prueba o qué falta | Depende de |
|---|---|---|---|
| Proceso confirmado con conversaciones | 🔴 No consta ninguna | El plan pedía unas diez | Álvaro |
| Propuesta con precio | 🟡 A medias | Hay [plantilla](../knowledge/plantillas/entregables/01-propuesta-diagnostico.md); no hay precio aprobado | Juan y Álvaro |
| Demo grabada | 🔴 Sin empezar | Hay guion y capturas | Juan |
| Web | 🟡 A medias | La de servicios está hecha y no es pública. Falta decidir cómo se enseña (D-059) | Juan y Álvaro |
| 40 contactos | 🔴 No consta | — | Álvaro |
| Plan comercial | 🟡 Borrador | Hay un modelo sin aprobar | Álvaro |

## Lo que no cabe

Es mi estimación, con las 10–15 horas por semana de cada socio que supone el plan.

- **Las diez conversaciones.** A una por semana salen seis como mucho.
- **El proveedor de identidad de verdad y, además, la demo en la nube.** Las dos cosas llegan a la vez, en la semana S11.
- **El abogado, si no se le llama ya.** Depende de su agenda: pedirlo en febrero es no tenerlo el 12/02.
- **Las 40 empresas de la lista,** si no ha empezado nadie.

## Qué recortaría

| Recorte | A cambio |
|---|---|
| Identidad de verdad: después del 12/02. La demo en la nube, protegida con una sola puerta de entrada y con datos inventados | No se pueden meter datos reales. Ya estaba prohibido |
| 10 conversaciones → **5**, todas con quien abre siniestros | Menos variedad, pero mejor que ninguna |
| 40 contactos → **15** bien elegidos | Menos volumen al empezar en febrero |
| PDF y fotos: fuera hasta el primer cliente | La demo solo lee texto, y hay que decirlo |
| Ningún programa nuevo ni más repasos de la oficina hasta el 12/02 | Es de donde salen las horas: en S5, 95 de 194 cambios fueron a programas que este plan no pide |

**No recortaría** las pruebas, la medición con una IA de verdad ni el abogado.

## Quién hace qué antes del 08/01

| Quién | Qué | Cuánto |
|---|---|---|
| **Juan** | Medir los 20 casos con la [guía](../processes/referencia-seguros-apertura-siniestros/casos/GUIA-MEDIR.md) y abrir la demostración en su Mac | Una tarde |
| **Álvaro** | Cita con el gestor, presupuesto a un abogado y fecha para la primera conversación | Tres llamadas |
| **Los dos** | Sí o no al Control A, y una hora con los 14 puntos del acuerdo | Una reunión |
| **Claude** | Hecho el 30/12: lista para L2, inventario, límite de coste, conocimiento de S7 y los cinco runbooks. Lo siguiente depende de lo de arriba | — |

**La decisión de fondo:** si el 15/01 no hay ni una conversación ni la medición, propongo no seguir construyendo y dedicar S9 a eso. Si no, el 12/02 no sabréis si alguien lo quiere ni si lee bien.

## No comprobado
Lo que hayáis hecho fuera del repositorio, las horas reales de cada uno y cuánto tardan el gestor y el abogado.
