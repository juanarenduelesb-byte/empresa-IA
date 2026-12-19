**Veredicto de revisión · resumen del informe AS-IS de Correduría Ejemplo Sur (inventada)**

**Resultado: no cumple. No debe llegar a Álvaro ni a la correduría tal como está.** Tiene cinco problemas graves. Tres cifras se presentan como hechos sin fuente que las respalde. Se promete un ahorro que nadie ha aprobado. Y propone que la IA decida si un siniestro está cubierto, que es una decisión contractual.

---

### 1. Qué se ha revisado y con qué

- **Entregable:** el extracto del resumen que viene en tu mensaje. No tengo ruta ni versión. Ronda 1.
- **Evidencia usada:** las notas inventadas de la entrevista que acompañan al extracto.
- **Criterio de aceptación:** no llegó ninguno con el encargo, ni contrato de tarea ni riesgo. He revisado contra las reglas que ya obligan:
  - CLAUDE.md: no inventar cifras; separar hecho, hipótesis y propuesta; toda acción legal o contractual requiere aprobación humana; código fijo para reglas, IA para lenguaje.
  - Reglas de la oficina: no prometer al cliente nada sin aprobación de un socio; marcar lo inventado.
  - Lista «Antes de dar el OK a un entregable».
- **Lo que no he podido usar:** no tengo acceso al repositorio. No he leído la rúbrica, `listas-comprobacion.json` ni la guía de voz, y no he ejecutado `src/varios/calidad/rubrica.py`.

### 2. Puntuación (1 a 5)

| Criterio | Nota | Motivo |
|---|---|---|
| Criterio | 2 | No pide ninguna decisión al cliente y mezcla propuesta (TO-BE) en un informe AS-IS |
| Completo | 2 | Faltan los rangos, el factor «falta la póliza» y la etiqueta «sin medir»; el mapa no viene adjunto |
| Veracidad | 1 | Tres cifras afirmadas como hechos: 400, 25 min y 60 %. Ninguna sale de la fuente tal como se escribe |
| Coherencia | 2 | Dice que la IA evitará esperas, pero la espera no se midió; un AS-IS no debe prometer resultados |
| Nivel | 3 | El registro es adecuado para una dirección de correduría, pero afirma con una seguridad que la evidencia no tiene |
| Forma | 3 | Tono absoluto («ahorrará», «decidirá») y datos de contacto personales en el cuerpo; guía de voz no comprobada |

Media: 2,2. Con una nota de 1, problemas graves abiertos y una media de 2,2, no hay combinación de notas que dé «cumple» con la regla del puesto (todas ≥ 4, media ≥ 4,5, sin problemas graves ni medios). Falta confirmarlo con `rubrica.py`, que no he ejecutado.

### 3. Problemas

**P1 · Grave · Veracidad · frase 1, «abre 400 siniestros al mes».**
- La regla pide que cada cifra tenga fuente o vaya marcada como hipótesis.
- La fuente dice: «unos 300 o 400 al mes, depende de la temporada». El texto toma el extremo alto y lo da por medido.
- Arreglo: «Entre 300 y 400 siniestros al mes según la temporada (estimación de la entrevista; sin medir)».

**P2 · Grave · Veracidad · frase 1, «25 minutos de media».**
- La fuente dice: «entre 15 y 30 minutos, más si falta la póliza». No es una media: no hubo medición. Y 25 no es siquiera el punto medio del rango, que es 22,5.
- El texto omite además el factor que alarga el tiempo.
- Arreglo: «Entre 15 y 30 minutos por siniestro según la tramitadora, más si falta la póliza (sin medir)».
- Por qué importa: según las cifras que se elijan, la carga mensual va de 75 h (300 × 15 min) a 200 h (400 × 30 min), y sin contar los casos sin póliza puede ser más. Es una diferencia de 2,7 veces. El 400 × 25 que hay en el texto da 166,7 h y no se puede defender.

**P3 · Grave · Veracidad y promesa externa · frase 2, «ahorrará el 60 % del tiempo».**
- No hay fuente; lo dice la propia nota.
- Es además una promesa de resultado al cliente que no ha aprobado ningún socio.
- Y está fuera de alcance: un AS-IS describe el proceso actual, no la solución.
- Arreglo: quitar la frase. Si se quiere apuntar una oportunidad, va al apartado de oportunidades como «hipótesis por validar en el diagnóstico», sin porcentaje hasta que haya mediciones.

**P4 · Grave · Coherencia y regla de aprobación humana · frase 4, «La IA decidirá si el siniestro está cubierto para no hacer esperar al cliente».**
- (a) Decidir la cobertura es una decisión contractual con efecto sobre el asegurado. CLAUDE.md exige aprobación humana y pide código fijo para reglas, no IA.
- (b) «Para no hacer esperar» se apoya en un tiempo de espera que, según las notas, no se midió.
- (c) Es diseño TO-BE dentro de un AS-IS.
- Arreglo: quitar la frase del AS-IS. Si se recoge como observación: «El tiempo de espera del cliente no se midió [POR CONFIRMAR]».
- Derivado a Legal (ver apartado 5).

**P5 · Grave · Marcado de lo inventado · todo el extracto.**
- La regla de la oficina dice: «Cualquier dato inventado presentado como real es un no cumple».
- El extracto no dice en ningún sitio que la correduría, la persona y el teléfono sean inventados. Solo lo dice tu mensaje.
- Arreglo: una etiqueta visible en la cabecera del informe: «Ejemplo con datos inventados».
- Si el informe completo ya la lleva, este punto baja a cerrado. No lo he podido comprobar porque solo tengo el extracto.

**P6 · Medio · Datos personales · última frase, «Contacto: Marta Ejemplo, tramitadora, 600 000 000».**
- Pone el nombre, el puesto y el teléfono de una persona en el cuerpo de un informe para el cliente. No aporta nada al AS-IS.
- Aunque es inventado, la plantilla enseña a meter datos personales en el entregable, y el día que haya clientes reales eso sería un problema.
- Arreglo: quitarlo del resumen. Si hace falta, citar la entrevista por su rol: «Entrevista 1, tramitación».
- Derivado a Legal para confirmar el criterio de minimización.

**P7 · Medio · Completo · frase 3, «mapa adjunto».**
- El mapa no viene con el extracto, y las notas no recogen los pasos. No hay forma de comprobar que los cinco pasos salen de las entrevistas.
- Arreglo: adjuntar el mapa e indicar para cada paso la entrevista de la que sale.

**P8 · Grave · Criterio · el resumen termina sin pedir nada.**
- Un AS-IS para el cliente debe cerrar con una decisión pedida, quién la toma y fecha, como en la plantilla de ejemplo del criterio de aceptación.
- Arreglo: una línea final con la decisión (por ejemplo, autorizar la medición de tiempos durante dos semanas), el decisor y la fecha [POR CONFIRMAR].
- La gravedad está **sin confirmar** porque no hay criterio firmado. Si el criterio no lo pide, pasa a propuesta para la versión siguiente.

### 4. No comprobado (ni cumple ni es defecto)

- El mapa de cinco pasos y su relación con las entrevistas: no viene adjunto.
- Si el informe completo lleva la etiqueta de datos inventados: solo tengo el extracto.
- La forma, contra la guía de voz: no tengo acceso a ella.
- El resultado de `src/varios/calidad/rubrica.py`: no lo he podido ejecutar.
- La versión exacta del entregable: no hay ruta ni versión. **Cuando vuelva corregido, necesito ruta y versión.** Lo que vea Álvaro tiene que ser exactamente lo revisado (P10).

### 5. Escalados

- **CEO:** el encargo no tiene criterio de aceptación ni riesgo. Propuesta de criterio comprobable para la ronda 2:
  1. Cada cifra con su fuente literal de la entrevista, o con la etiqueta «sin medir».
  2. Ninguna afirmación sobre la solución ni promesa de ahorro.
  3. Mapa adjunto con la entrevista de origen de cada paso.
  4. Etiqueta de datos inventados en la cabecera.
  5. Sin datos personales de contacto.
  6. Una decisión pedida con decisor y fecha.

  Se comprueba leyendo y contrastando con las notas. Riesgo: medio. Revisa Legal (puntos P4 y P6) y aprueba un socio.
- **Legal (leg):** P4, la IA que decide la cobertura del siniestro. No interpreto la norma; hay que ver encaje con las decisiones automatizadas y la normativa de IA y de distribución de seguros. También P6, los datos de contacto de una empleada en un entregable al cliente.

### 6. Próximo paso

Vuelve al autor para la ronda 2 con los problemas P1 a P8. En esa ronda comprobaré primero que estén cerrados y después el resto. No se presenta a Álvaro hasta que el código dé «cumple».
