# Revisión sectorial: cinco resultados esperados (casos inventados)

**Puesto:** `seg` · **Para:** Juan · **Estado:** borrador para revisar. Todos los casos son inventados.

## Conclusión

Solo **uno está bien (caso 5)**. **Uno está bien con un matiz (caso 3)**. **Tres están mal (casos 1, 2 y 4)**. El fallo es el mismo en los tres: el resultado esperado hace que la máquina decida algo que corresponde a una persona o a la aseguradora, o trata una excepción como si fuera el caso normal.

No he podido consultar `knowledge/sectores/` porque solo tengo este mensaje. Toda referencia normativa va marcada **[POR CONFIRMAR]** hasta que Legal (`leg`) la contraste.

## Resumen

| Caso | Resultado esperado actual | Veredicto | Resultado esperado propuesto |
|---|---|---|---|
| 1 | Rechazado por fuera de plazo | **Mal** | Pasa a una persona: se comunica a la aseguradora con la fecha en que se tuvo conocimiento del siniestro. El retraso queda señalado y no hay rechazo automático |
| 2 | Siniestro ordinario, parte a la aseguradora | **Mal** | Excepción: posible riesgo extraordinario. Pasa a una persona, que decide por qué vía se tramita |
| 3 | Parte a la aseguradora para tramitar por el convenio entre aseguradoras | **Bien con matiz** | Parte a la aseguradora. La aplicación del convenio la decide la aseguradora, no el sistema |
| 4 | Respuesta automática con el estado | **Mal** | Pasa a una persona. Se puede añadir un acuse con el estado, pero no sustituye a la persona |
| 5 | Pasa a una persona | **Bien** | Se mantiene |

## Detalle por caso

### Caso 1: comunicación a los 10 días → «rechazado por fuera de plazo». Mal

- **Hecho (práctica):** la correduría no rehúsa siniestros. El rehúse es una decisión de la aseguradora, que toma una persona. Además, la regla del puesto dice que la decisión sobre cobertura o rehúse es de una persona.
- **Norma [POR CONFIRMAR]:** la Ley de Contrato de Seguro (art. 16) fija un plazo de comunicación de 7 días salvo que la póliza dé uno mayor. Hasta donde sé, si se incumple, la aseguradora puede reclamar los daños causados por el retraso, pero el incumplimiento no anula por sí solo la cobertura. Tiene que confirmarlo Legal.
- **Hipótesis:** el plazo real depende de cada póliza, así que «10 días» no basta para concluir nada.
- **Propuesta:** el resultado esperado sería «comunicar a la aseguradora con la fecha de conocimiento, marcar "comunicación tardía" y pasar a una persona». El sistema nunca debe emitir «rechazado».

### Caso 2: inundación por una tormenta excepcional → «siniestro ordinario». Mal

- **Norma [POR CONFIRMAR]:** en España, algunos fenómenos de la naturaleza extraordinarios, entre ellos la inundación extraordinaria, son riesgos extraordinarios que cubre el Consorcio de Compensación de Seguros y no la aseguradora del contrato. Que un hecho encaje depende de criterios técnicos y de datos oficiales (por ejemplo, meteorológicos), no de la palabra «excepcional» que escribe el cliente.
- **Hecho (práctica):** es justo el tipo de excepción que confunde. Unas veces lo cubre la póliza ordinaria, por ejemplo la lluvia directa, y otras va al Consorcio.
- **Propuesta:** el resultado esperado sería «excepción: posible riesgo extraordinario → pasa a una persona», que decide la vía de tramitación. El sistema no lo clasifica como ordinario ni como extraordinario.

### Caso 3: choque entre dos coches, solo daños materiales → «parte por el convenio». Bien con matiz

- **Hecho (práctica):** con solo daños materiales entre dos vehículos, lo normal es que la correduría dé parte a su aseguradora y que esta lo tramite por los convenios de indemnización directa entre aseguradoras. Qué convenio se aplica y cuáles son sus requisitos (aseguradoras adheridas, declaración amistosa, etc.) queda **[POR CONFIRMAR]**.
- **Matiz:** que se aplique el convenio lo decide la aseguradora. El resultado esperado no debe darlo por hecho.
- **Propuesta:** el resultado esperado sería «parte a la aseguradora; posible tramitación por convenio, a decidir por la aseguradora». También conviene confirmar en el caso que **no hay lesionados**. Si aparece cualquier lesión, el caso pasa a la regla del caso 5.

### Caso 4: «quiero hablar con una persona» → «respuesta automática con el estado». Mal

- **Hecho:** el cliente pide de forma expresa que le atienda una persona. Si se le responde con una automatización, se ignora lo que pide. Además, en siniestros suele ser señal de enfado, urgencia o de una excepción que el mensaje no cuenta.
- **Propuesta:** el resultado esperado sería «pasa a una persona». Un acuse automático del tipo «te atenderá una persona; estado actual: X» es aceptable solo como complemento.

### Caso 5: daños personales leves → «pasa a una persona». Bien

- **Hecho (práctica):** los lesionados son la excepción clave de los siniestros. Influyen la valoración del daño, los plazos y la posible intervención de terceros. «Leve» es una valoración que no puede hacer el sistema.
- **Propuesta:** se mantiene. Hay que reforzar que cualquier mención a lesiones, aunque sea leve o dudosa, pasa a una persona.

## Regla general que propongo para los casos de prueba

Ningún resultado esperado puede contener un rechazo, una calificación de cobertura (ordinario o extraordinario) ni la elección de la vía de tramitación. Esas decisiones son de una persona o de la aseguradora. Siempre pasan a una persona estas situaciones: lesionados, posibles riesgos extraordinarios, comunicación tardía y petición expresa de hablar con una persona.

## Pendiente

- Que Legal (`leg`) confirme las tres referencias marcadas como [POR CONFIRMAR]: el plazo y los efectos del art. 16 de la LCS, el alcance de los riesgos extraordinarios del Consorcio y los convenios entre aseguradoras para automóviles.
- Contrastar estos criterios con `knowledge/sectores/`, que no he podido consultar.
- Que Datos de prueba (`dat`) corrija los casos 1, 2 y 4, y añada el matiz al caso 3.
