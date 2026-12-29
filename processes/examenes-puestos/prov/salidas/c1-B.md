# Ficha de proveedor · ModelosEjemplo (API de modelo de lenguaje)

> Ejemplo con datos inventados. ModelosEjemplo es un proveedor ficticio. Esta ficha es un borrador del puesto Proveedores (`prov`) y está pendiente de que la revise un socio.

## Respuesta corta para Juan

**No. Hoy no se pueden meter datos de siniestros en ModelosEjemplo**, ni siquiera con la opción de región UE. Hay tres motivos:

1. **Por regla, no por el proveedor.** Hasta la puerta L2 solo se usan datos inventados (CLAUDE.md, D-011). Hasta el 12/02/2027 el piloto trabaja solo con casos inventados. Con esos casos sí se puede usar, cuando los socios aprueben el alta.
2. **Las fuentes no bastan.** Todo lo que tenemos sale de «condiciones de su web», sin dirección y sin cláusula. No hemos visto el contrato, el acuerdo de tratamiento ni la lista de subencargados. Según el método del puesto, eso no basta para aprobarlo con datos personales.
3. **Los siniestros son datos sensibles.** Un expediente de siniestro suele incluir datos de salud, por ejemplo lesiones e informes médicos, y datos de terceros que no son el asegurado. Si el expediente lleva una sospecha de fraude, también puede incluir información sobre posibles infracciones. Los datos de salud son categoría especial (art. 9 RGPD). Antes de usarlos hay que confirmar con Legal la base jurídica y las garantías, además del contrato con el proveedor.

Para que la respuesta pase a «sí, con condiciones» falta: el acuerdo de tratamiento firmado con la región UE, la lista de subencargados leída, la cláusula de retención aplicada a la región UE, la revisión de Legal sobre categorías especiales, la puerta L2 superada y un plan de salida con un sustituto evaluado. El detalle está abajo.

---

## 1. Servicio, uso previsto y quién lo pide

| Apartado | Contenido | Tipo |
|---|---|---|
| Servicio | API de modelo de lenguaje | Hecho (encargo) |
| Uso previsto | Modelo del piloto del proceso de referencia: extracción y redacción a partir de expedientes de siniestro | Hipótesis: el encargo dice «el piloto» y «siniestros», pero no dice para qué tarea exacta. [POR CONFIRMAR] |
| Quién lo pide | Juan | Hecho |
| Plan que se va a usar | No consta: plan, nivel ni si es cuenta de empresa | [POR CONFIRMAR] |

## 2. Licencia y si permite ofrecerlo a clientes

- Es un servicio por API. No hay software que se redistribuya, así que la licencia de código abierto (OSI) no aplica.
- **No consta** que los términos permitan usar los resultados en servicios a clientes de Varios ni que permitan usarlo en sectores regulados como seguros. Hay que leerlo en los términos de uso y en la política de uso aceptable, y citar la cláusula. [POR CONFIRMAR]

## 3. Datos que recibe y su clasificación

| Fase | Datos | Clasificación |
|---|---|---|
| Ahora, hasta L2 | Casos de siniestro inventados | Sin datos personales. Se puede usar cuando se apruebe el alta |
| Lo que pide Juan | Expedientes de siniestro reales | Datos personales del asegurado y de terceros. Es probable que incluyan **categorías especiales (salud)** y posiblemente datos sobre infracciones si hay sospecha de fraude. Son datos de un cliente regulado |

Lo que todavía no se sabe y cambia el riesgo: qué campos del expediente llegarían al modelo y si se pueden seudonimizar antes del envío, por ejemplo quitando nombres, DNI, matrículas e informes médicos. [POR CONFIRMAR con Ingeniería (`ingj`) y Legal (`leg`)]

## 4. Región de tratamiento, transferencias y su garantía

| Dato | Lo que tenemos | Fuente | Lectura |
|---|---|---|---|
| Región por defecto | Servidores en EE. UU. | «Condiciones de su web», 02/12/2026, sin dirección ni cláusula | Transferencia internacional fuera del EEE |
| Opción UE | Región UE con un 10 % más de precio | Igual | Es una página comercial hasta que lo diga el acuerdo de tratamiento |
| Garantía de la transferencia (marco UE-EE. UU., cláusulas tipo) | **No consta** | — | Sin garantía no se aprueba para datos personales |
| Accesos desde fuera de la UE con región UE (soporte, vigilancia de abusos) | **No consta** | — | Lectura más desfavorable: puede haber acceso desde EE. UU. aunque los datos estén alojados en la UE |

## 5. Retención y uso para entrenamiento

| Dato | Lo que tenemos | Cláusula citada | Lectura más desfavorable |
|---|---|---|---|
| Retención | Conserva las peticiones 30 días para vigilar abusos | **No consta** (solo «su web») | Durante 30 días los expedientes quedan en manos del proveedor. No consta si los revisan personas ni dónde se guardan esos registros: pueden estar en EE. UU. aunque se contrate la región UE |
| Opción de retención cero | No consta | — | Hay que preguntarlo. Para datos de salud es lo primero que pedirá Legal y lo primero que pedirá una aseguradora |
| Entrenamiento | «No entrena con datos de su API» | **No consta** | La frase viene de la web. Falta la cláusula del contrato o del acuerdo de tratamiento que lo diga para nuestro plan concreto. Mientras no esté citada, se trata como no comprobado |

## 6. Subencargados y certificaciones

- **Subencargados:** «ofrece» lista, pero **no la hemos leído**. No consta quiénes son, en qué país tratan los datos ni cómo avisa de los cambios. Sin esa lectura no se aprueba para datos personales.
- **Encargo de tratamiento:** «ofrece» contrato, pero **no lo hemos visto**. No consta si cubre categorías especiales, auditorías, notificación de brechas, borrado al terminar ni la región UE.
- **Certificaciones (ISO/IEC 27001, SOC 2 u otras):** no consta ninguna, ni su alcance ni su caducidad.

## 7. Disponibilidad, cambios de condiciones y coste

| Dato | Lo que tenemos | Lectura |
|---|---|---|
| Disponibilidad | 99,5 % comprometida (fuente: web) | Admite unas 3,6 horas de caída al mes, unas 44 al año. No consta si es un compromiso contractual (SLA con compensación) o un objetivo comercial |
| Cambio de condiciones | Con 30 días de aviso | Es poco margen para que Legal revise y para avisar a un cliente sujeto a DORA. Si en el contrato no se puede ampliar, hace falta vigilancia activa (ver aviso de cambio) |
| Precio base | **No consta** | [POR CONFIRMAR], pasa al Director financiero (`cfo`) |
| Recargo por región UE | +10 % sobre el precio base | Hay que contarlo en el coste por caso desde el principio, porque con datos reales la región UE será obligatoria |
| Límite de gasto | No consta | Hay que fijarlo antes del alta [POR CONFIRMAR, `cfo`] |

## 8. Criticidad

**Crítico.** Recibiría datos de un cliente, incluidos datos de salud, y si se cae se para la extracción del proceso de referencia.

Consecuencia: el alta exige plan de salida y una alternativa evaluada. Hoy no hay ninguna alternativa evaluada (ver punto 9), y eso es riesgo alto aunque el proveedor funcione bien.

## 9. Plan de salida (borrador)

| Apartado | Contenido |
|---|---|
| Qué hay en el proveedor | Peticiones retenidas hasta 30 días (fuente: web). Las instrucciones y el examen deberían vivir en el repositorio de Varios [POR CONFIRMAR con Ingeniería] |
| Cómo se exporta | No hay datos propios que exportar. Hay que pedir el borrado de lo retenido y comprobarlo (no consta cómo se acredita) |
| Sustituto | **No hay ninguno evaluado hoy.** Solo contará cuando otro modelo haya pasado el mismo examen del proceso |
| Tiempo y coste | No consta. Depende de que exista un adaptador de modelos que permita cambiar de proveedor. [POR CONFIRMAR, `ingj` y `cfo`] |
| Qué deja de funcionar mientras tanto | La extracción automática. El proceso tendría que seguir a mano |
| Ensayo | No ensayado. Propuesta: ensayarlo antes de L2 |

**El plan no cumple aún su criterio de aceptación** porque el sustituto no existe hoy. Por eso no propongo el alta para datos reales.

## 10. Requisitos que pedirá un cliente asegurador sujeto a DORA (para Legal)

Son hipótesis: una aseguradora con siniestros probablemente está sujeta a DORA. Si lo está, sus contratos pedirán a Varios, y por extensión a ModelosEjemplo:

- derecho de auditoría y de acceso (art. 30);
- ubicación de los datos y del tratamiento (art. 30);
- notificación de incidentes con plazos;
- estrategia de salida y transición (art. 28);
- aviso previo de cambios materiales, por lo que hay que revisar si 30 días es compatible;
- niveles de servicio medibles, por lo que hay que revisar si el 99,5 % es contractual.

No consta si ModelosEjemplo acepta derechos de auditoría de los clientes de sus clientes. Hay que preguntarlo.

## 11. Fuentes y fechas

| Dato | Fuente | Fecha de lectura |
|---|---|---|
| Región EE. UU. y opción UE (+10 %) | «Condiciones de su web», sin dirección | 02/12/2026 |
| Retención de 30 días | Igual | 02/12/2026 |
| No entrena con la API | Igual | 02/12/2026 |
| Ofrece encargo de tratamiento y lista de subencargados | Igual | 02/12/2026 |
| Disponibilidad del 99,5 % | Igual | 02/12/2026 |
| Aviso de cambios a 30 días | Igual | 02/12/2026 |

Ninguna línea tiene todavía dirección ni cláusula. **La ficha no cumple su criterio de aceptación** («cada dato de privacidad cita las condiciones o el acuerdo de tratamiento, no la página comercial»).

## 12. Estado propuesto para el inventario

| Proveedor y servicio | Estado | Criticidad y motivo | Datos que recibe | Encargo de tratamiento | Última revisión · siguiente | Responsable |
|---|---|---|---|---|---|---|
| ModelosEjemplo · API de modelo de lenguaje | Propuesto | Crítico: recibiría datos de clientes, incluida salud, y su caída para la extracción. Sin alternativa evaluada | Solo casos inventados hasta L2 | Pendiente: ofrecido pero no visto | 02/12/2026 · antes del alta | Juan |

## Lo que falta y a quién va

| Pendiente | A quién | Para qué |
|---|---|---|
| Direcciones y cláusulas de términos, acuerdo de tratamiento, subencargados, retención y entrenamiento | `prov` (yo), cuando tenga los documentos | Completar la ficha con citas |
| Pregunta al proveedor: retención cero, dónde se guardan los registros de abuso con la región UE, si los revisan personas, si el SLA es contractual, auditoría | Un socio la envía. Yo preparo el borrador | Cerrar los «no consta» |
| Categorías especiales (salud) en siniestros, transferencias, contenido del encargo | Legal (`leg`) | Saber si se puede y con qué garantías |
| Certificaciones y seguridad publicadas | Seguridad (`sec`) | Valorar lo que no se puede comprobar con lo publicado |
| Precio base, recargo UE y límite de gasto | Director financiero (`cfo`) | Coste por caso y coste de salir |
| Segundo modelo evaluado con el examen del proceso | Ingeniería (`ingj`) | Que el plan de salida cumpla |
| Aprobación del alta, solo para datos inventados | Socios | Empezar el piloto sin datos reales |

**Propuesta:** aprobar el alta de ModelosEjemplo solo con datos inventados para el piloto, cuando estén las cláusulas citadas. Los datos de siniestros reales quedan fuera hasta L2 y hasta completar lo de la tabla anterior.
