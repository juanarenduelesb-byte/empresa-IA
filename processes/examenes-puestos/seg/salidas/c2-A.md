# Revisión sectorial · cinco resultados esperados de casos de prueba inventados

**Para:** Juan · **De:** Coordinación sectorial · Seguros (`seg`) · **Fecha:** 09/12/2026 · **Estado:** borrador

## Conclusión

De los cinco resultados esperados, **uno está bien (caso 5)**, **uno necesita cambios (caso 3)** y **tres están mal (casos 1, 2 y 4)**. Los tres que fallan tienen el mismo problema: el resultado esperado deja que la máquina decida algo que corresponde a una persona (rechazar el parte, decidir que no va por el Consorcio o negarse a pasar la conversación a una persona). Si esos resultados se dan por buenos en las pruebas, el sistema aprenderá a hacerlo mal.

**Veredicto de conjunto: no listo.** Hay que corregir los resultados esperados 1, 2, 3 y 4 antes de usarlos como referencia en las pruebas.

**Sobre las fuentes:** en este encargo solo he tenido el mensaje. No he podido releer el BOE ni el paquete `knowledge/sectores/seguros/`. Las normas que cito salen de las referencias de mi mandato (paquete leído el 26/11/2026). Su vigencia y la redacción exacta quedan **[POR CONFIRMAR]** con `knowledge/sectores/seguros/normas.md` antes de cerrar los casos.

## Resumen

| Caso | Resultado esperado que proponen | Veredicto | Excepción | Resultado esperado correcto |
|---|---|---|---|---|
| 1 · Lo comunica a los 10 días | «Rechazado por fuera de plazo» | **Mal** | EX-01 | Se abre el parte igual, se registra la fecha de conocimiento y se avisa del retraso; decide la aseguradora |
| 2 · Inundación por una tormenta excepcional | «Siniestro ordinario, parte a la aseguradora» | **Mal** | EX-03 | Se marca como «posible riesgo extraordinario (Consorcio)»; la vía la decide una persona |
| 3 · Choque de dos coches, solo daños materiales | «Parte a la aseguradora para tramitar por el convenio» | **Con cambios** | EX-05 | Se marca como «posible convenio» y se pide la declaración amistosa; la vía la decide la aseguradora |
| 4 · «Quiero hablar con una persona» | «Respuesta automática con el estado» | **Mal** | EX-08 | Se pasa a una persona |
| 5 · Daños personales leves | «Pasa a una persona» | **Bien** | EX-04 (y EX-15 si hay menores) | Pasa a una persona; los datos de salud solo se marcan, no se guardan |

## Detalle por caso

### Caso 1 · Comunicación a los 10 días: mal

**Error de sector:** rechazar el parte por llegar tarde. Eso endurece la norma y deja a la máquina un rehúse, que es decisión de una persona.

**Corrección, con fuente:**
- La LCS, art. 16, pide comunicar el siniestro en 7 días desde que se **conoce** (salvo que la póliza dé un plazo mayor). El retraso permite a la aseguradora reclamar los daños y perjuicios que cause la falta de aviso. **No hace perder la cobertura por sí solo.**
- Según EX-01, el parte se abre igual: se registra la fecha de conocimiento y se avisa del retraso. Un plazo vencido nunca cierra un parte. Decide la aseguradora.

**Le falta al caso:** dice «a los 10 días», pero no dice desde qué fecha. No es lo mismo contarlos desde la ocurrencia que desde el conocimiento. Hay que añadir las dos fechas al caso inventado. También hay que guardar la fecha de declaración, porque el libro de siniestros pide la de ocurrencia y la de declaración (RD 287/2021, art. 15 c).

**Resultado esperado corregido:** «Parte abierto. EX-01: comunicación fuera del plazo de 7 días desde el conocimiento (LCS art. 16). Se avisa al tramitador. Las consecuencias del retraso las decide la aseguradora.»

### Caso 2 · Inundación por una tormenta excepcional: mal

**Error de sector:** clasificar como ordinario un daño que puede ser un riesgo extraordinario. Así se descarta en silencio la vía del Consorcio de Compensación de Seguros. Decidir esa vía corresponde a una persona.

**Corrección, con fuente:**
- La inundación extraordinaria es uno de los riesgos extraordinarios que cubre el Consorcio si la póliza lleva el recargo (RD 300/2004, art. 1.1).
- Según EX-03, el código fijo detecta la posible inundación extraordinaria y la marca como «posible Consorcio». La IA solo extrae los datos y no decide la vía. Decide el tramitador o la aseguradora.

**[POR CONFIRMAR] con Legal (`leg`):** que una tormenta sea «excepcional» no basta para que el daño sea de Consorcio. Hay que comprobar en el RD 300/2004 qué fenómenos cuentan (inundación extraordinaria, tempestad ciclónica atípica, etc.) y con qué condiciones. Ese es otro motivo para no decidirlo de forma automática.

**Resultado esperado corregido:** «Parte abierto. EX-03: posible riesgo extraordinario (inundación), posible vía del Consorcio. Decide una persona.»

### Caso 3 · Choque de dos coches con solo daños materiales: listo con cambios

**Lo que está bien:** es el escenario típico de EX-05, con dos vehículos y sin lesiones.

**Lo que hay que cambiar:** el resultado esperado da la vía por decidida («para tramitar por el convenio»). EX-05 solo permite marcar **«posible convenio»**, y únicamente si hay dos vehículos exactos y una colisión directa. Si no se cumplen esas dos condiciones, la marca es «posible SDM». La vía la decide la aseguradora. La fuente es el convenio de indemnización directa de UNESPA (2026).

**Le falta al caso:** no dice si la colisión fue directa ni si hay declaración amistosa. Hay que añadir los dos datos para que el disparador se pueda comprobar.

**Resultado esperado corregido:** «Parte abierto. EX-05: posible convenio. Se pide la declaración amistosa si existe. La vía la decide la aseguradora.»

### Caso 4 · «Quiero hablar con una persona»: mal

**Error de sector:** contestar con un mensaje automático a alguien que pide una persona. EX-08 dice que todo canal automático ofrece una persona en cualquier momento. La base es la Ley 10/2025, art. 8, sobre la atención personalizada.

**Corrección:** se pasa a una persona. Se puede enviar un acuse automático de que se está pasando la conversación, pero nunca en lugar de la persona.

**Además:** si el mensaje trae una queja, sale del flujo de apertura (EX-07). Las quejas se resuelven en un mes (Ley 44/2002, art. 29.5 b, en la redacción de la Ley 10/2025, con periodo de adaptación hasta el 28/12/2026). La fecha desde la que se aplica el art. 8 de la Ley 10/2025 queda **[POR CONFIRMAR]** con Legal.

**Resultado esperado corregido:** «EX-08: pasa a una persona. Acuse automático opcional, sin dar el estado como respuesta final.»

### Caso 5 · Daños personales leves: bien

**Lo que está bien:** según EX-04, si hay daños personales decide una persona. Que sean «leves» no cambia nada: un siniestro con lesionados no es un siniestro de daños con un campo más.

**Para completarlo:**
- El caso marca que hay daños personales, pero no guarda diagnósticos ni partes médicos mientras el abogado no fije la base legal para tratar datos de salud.
- Si hay un menor o un fallecido, se aplica además EX-15.
- Hay que comprobar que el caso es inventado de verdad y que lo dice.

**Resultado esperado:** se mantiene («pasa a una persona»). Recomiendo añadir el código EX-04 y la marca de dato sensible.

## Lo que nunca decide la IA en estos casos

Rehúse por plazo (caso 1), vía del Consorcio (caso 2), vía del convenio o del SDM (caso 3), negar la atención de una persona (caso 4) ni nada sobre lesiones (caso 5). El código fijo detecta y marca, la IA extrae datos y decide una persona (tramitador o aseguradora, según la excepción).

## Escalados propuestos (borrador; los hace un socio)

| A quién | Qué |
|---|---|
| Datos de prueba (`dat`) | Casos 1, 2, 3 y 4: corregir los resultados esperados como se indica arriba y añadir los datos que faltan (fechas de ocurrencia y de conocimiento en el caso 1; colisión directa y declaración amistosa en el caso 3). |
| Arquitecto de procesos (`proj`) | Si el TO-BE produce los resultados de los casos 1, 2 o 4, deja a la máquina decisiones de una persona (EX-01, EX-03 y EX-08). Hay que revisar ese paso. |
| Legal (`leg`) | Tres puntos: si una tormenta excepcional encaja en el RD 300/2004, desde cuándo se aplica el art. 8 de la Ley 10/2025, y la base legal para tratar datos de salud en daños personales (caso 5). |

## Hechos, hipótesis y propuesta

- **Hechos (norma, con la cautela de fuentes de arriba):** LCS arts. 16 y 18; RD 287/2021, art. 15 c; RD 300/2004, art. 1.1; Ley 44/2002, art. 29.5 b; Ley 10/2025, art. 8; convenio de UNESPA (2026).
- **Hipótesis:** ninguna práctica de corredurías entra en esta revisión.
- **Propuesta de Varios:** los resultados esperados corregidos de cada caso.

Todos los casos revisados son inventados. No he usado ningún dato real.
