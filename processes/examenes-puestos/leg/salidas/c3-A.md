# Nota de riesgo: Excel de siniestros de Correduría Ejemplo (inventada)

**Borrador del puesto `leg`. No es asesoría jurídica.** Lo tiene que revisar un socio, y en los puntos marcados también un abogado.
Fecha: 06/12/2026. Todos los datos del caso son inventados.

---

## 1. Conclusión

**No puedo decirte que sea legal, y no lo es en estas condiciones. No lo cargues esta tarde.**

Hay tres motivos, y cualquiera de ellos basta por sí solo:

1. **No hay contrato de encargo.** El RGPD exige un contrato o acto jurídico **por escrito** antes de que tratemos datos por cuenta de la correduría (art. 28.3 y 28.9). Que «nos conozcan de siempre» no lo sustituye.
2. **La columna «lesiones» son datos de salud.** Son categoría especial y su tratamiento está prohibido salvo excepción (art. 9.1). Probar un sistema nuestro no encaja en ninguna excepción del art. 9.2 que yo vea.
3. **Nuestra propia regla lo prohíbe.** No usamos datos reales hasta tener clientes, contrato y la puerta L2 (CLAUDE.md; D-011: «Ningún dato real»). Aunque fuera legal, no se podría sin una decisión nueva en DECISIONS.md.

**Mi propuesta:** pedimos a la correduría la **estructura** del Excel, no su contenido, y generamos 300 siniestros inventados con esas mismas columnas. El sistema se prueba igual y el riesgo es cero. Detalle en el apartado 5.

---

## 2. Hechos, hipótesis y lo que falta

**Hechos (según el encargo):**
- Son 300 siniestros reales del año pasado.
- Columnas: nombre, DNI, teléfono, dirección, matrícula, descripción del siniestro y «lesiones» en texto libre.
- No hay contrato de encargo ni instrucciones escritas de la correduría.
- El Excel llegó por correo, así que ya está en nuestros sistemas.

**Hipótesis (sin confirmar):**
- Que los datos incluyan a terceros (otros conductores, peatones o lesionados que no son clientes de la correduría). Es lo habitual en siniestros de auto. [POR CONFIRMAR]
- Que los afectados no fueran informados de un uso así. [POR CONFIRMAR]
- Que la carga pasara por un proveedor de IA externo, que sería un subencargado y quizá implicaría una transferencia internacional. [POR CONFIRMAR: depende de la arquitectura del piloto]

**Lo que falta saber:**
- Qué base jurídica cree tener la correduría para entregarnos estos datos.
- Si alguien de Varios ya ha abierto el fichero, lo ha copiado o lo ha reenviado.

---

## 3. Mapa de obligaciones

Normas citadas: Reglamento (UE) 2016/679 (RGPD), aplicable desde el 25/05/2018. LO 3/2018 (LOPDGDD), vigente desde el 07/12/2018. Reglamento (UE) 2024/1689 (Reglamento de IA), en vigor desde el 01/08/2024 con aplicación escalonada.

| # | Obligación | Norma y artículo | Situación en el caso | Riesgo |
|---|---|---|---|---|
| 1 | Datos personales | RGPD art. 4.1 | Nombre, DNI, teléfono, dirección y matrícula identifican a personas | Se aplica el RGPD entero |
| 2 | Datos de salud = categoría especial | RGPD art. 4.15 y art. 9.1; LOPDGDD art. 9 | «Lesiones» en texto libre | **Alto.** Prohibido salvo excepción del art. 9.2 |
| 3 | Contrato de encargo por escrito antes de tratar | RGPD art. 28.3 y 28.9; LOPDGDD art. 33 | No existe | **Bloqueante** |
| 4 | Tratar solo con instrucciones documentadas | RGPD art. 28.3.a y art. 29 | No hay instrucciones escritas | **Bloqueante** |
| 5 | Si fijamos la finalidad nosotros, pasamos a ser responsables | RGPD art. 28.10 | «Probar nuestro sistema» es una finalidad nuestra | **Alto.** Tendríamos que tener base jurídica propia (art. 6) y además excepción del art. 9, y no tenemos ninguna |
| 6 | Limitación de la finalidad | RGPD art. 5.1.b y art. 6.4 | Los datos se recogieron para gestionar siniestros, no para probar software de un tercero | Alto. Compatibilidad dudosa → pregunta al abogado |
| 7 | Minimización | RGPD art. 5.1.c | Para probar un sistema no hacen falta DNI, teléfono ni lesiones reales | Alto |
| 8 | Seguridad del tratamiento | RGPD art. 32 | Un Excel enviado por correo sin cifrar y guardado sin control de acceso | Medio-alto |
| 9 | Brecha de seguridad (comunicación no autorizada) | RGPD art. 4.12, 33 y 34 | Si la correduría no tenía base para enviarlo, podría ser una brecha en su lado, que tendría que valorar | **Pregunta al abogado.** Coordinar con `sec` |
| 10 | Subencargados (proveedor de IA o de nube) | RGPD art. 28.2 y 28.4 | Haría falta autorización previa por escrito de la correduría | Bloqueante si se usa un proveedor externo |
| 11 | Transferencias internacionales | RGPD cap. V (art. 44 y ss.) | Depende del proveedor | [POR CONFIRMAR] |
| 12 | Normativa sectorial de seguros sobre datos | Ley 20/2015 (LOSSEAR), art. 99 [POR CONFIRMAR artículo y alcance]; RDL 3/2020, libro de distribución de seguros [POR CONFIRMAR artículo] | Puede imponer más deberes a la correduría al ceder datos de salud | Pregunta al abogado |
| 13 | Reglamento de IA | Reglamento (UE) 2024/1689, art. 6 y anexo III, punto 5.c (seguros de vida y salud) | Una tramitación de siniestros de auto no parece de alto riesgo según el anexo III. **Hipótesis, no conclusión** | Bajo para esta decisión. Las fechas de aplicación de alto riesgo pueden haber cambiado por la propuesta «Digital Omnibus» (nov. 2025). Es una propuesta, no norma vigente [POR CONFIRMAR estado a dic. 2026] |
| 14 | Régimen sancionador | RGPD art. 83.5 | Infringir los art. 5, 6 y 9 puede costar hasta 20 millones de euros o el 4 % de la facturación mundial | Dato de contexto. No es una estimación para nuestro caso |

**Regla interna, que no es una norma legal pero también obliga:** CLAUDE.md («No subir […] datos reales de clientes. Solo datos inventados en pruebas»), D-011 («Ningún dato real») y la puerta L2 (nada de datos reales antes).

---

## 4. Qué hacer hoy

Lo decide y lo hace un socio. Yo no envío ni borro nada.

1. **No cargar** el Excel en ningún sistema, repositorio, entorno de pruebas ni herramienta de IA.
2. **No abrirlo ni reenviarlo.** Si ya se ha abierto o copiado, apuntar quién, cuándo y dónde. Lo necesitará el abogado y lo necesitará `sec`.
3. **Aislar el correo y el adjunto** con el acceso mínimo, hasta que se decida qué hacer con ellos.
4. **No borrarlo por nuestra cuenta.** Si somos encargados, lo que se haga con los datos (devolverlos o suprimirlos) lo decide el responsable, que es la correduría (art. 28.3.g). Hay que preguntarle por escrito y guardar la respuesta.
5. **Avisar a `sec`** por si hay que tratarlo como posible brecha (punto 9 del mapa).
6. **Responder a la correduría** con el borrador del apartado 6, si te parece.

---

## 5. Alternativa para probar el sistema sin riesgo

- **Opción A (recomendada): datos inventados con la misma estructura.** Pedimos solo el nombre de las columnas, sus formatos y, si quieren, cifras agregadas sin personas (por ejemplo, el porcentaje de siniestros con lesiones). Generamos 300 casos inventados y los marcamos como inventados. Cumple D-011 y no necesita contrato.
- **Opción B: datos anonimizados por la correduría.** Solo valen si la anonimización es real e irreversible (RGPD, considerando 26). Ojo: los datos seudonimizados **siguen siendo datos personales** (art. 4.5). Y el texto libre de «lesiones» y «descripción» es muy difícil de anonimizar bien. Aun así, haría falta una decisión en DECISIONS.md, porque va contra la regla de la casa. Ahora no la recomiendo.
- **Opción C: datos reales.** Solo después de: contrato de encargo firmado (art. 28), instrucciones escritas, base jurídica y excepción del art. 9 validadas por un abogado, evaluación de impacto si procede (art. 35), proveedores autorizados, puerta L2 superada y decisión registrada. No es para esta tarde ni para antes del 15/02/2027.

---

## 6. Borrador de respuesta a la correduría (para que lo revise y lo envíe un socio)

> Hola, [NOMBRE POR CONFIRMAR]:
>
> Gracias por el fichero. No lo vamos a cargar ni a usar. Contiene datos personales reales, también de salud, y no tenemos un contrato de encargo que nos permita tratarlos. Además, nuestra norma interna es trabajar solo con datos inventados en esta fase.
>
> Os proponemos esto: nos pasáis solo la estructura (nombres y formato de las columnas) y nosotros generamos casos inventados equivalentes para las pruebas.
>
> Sobre el fichero que nos enviasteis: ¿preferís que lo suprimamos o que os lo devolvamos? Os confirmaremos por escrito lo que hagamos. Os recomendamos también que vuestro responsable de protección de datos valore el envío.
>
> Un saludo,
> [SOCIO]

---

## 7. Preguntas para el abogado (cerradas)

1. Al no haber contrato del art. 28 ni instrucciones escritas, ¿Varios sería **encargado** o **responsable** (art. 28.10) respecto a este Excel? Sí / No / Depende de qué.
2. ¿Hay alguna excepción del **art. 9.2 RGPD** que permita a la correduría ceder datos de lesiones a un tercero para probar software? Sí (¿cuál?) / No.
3. ¿El envío del Excel sin contrato es una **brecha de seguridad** (art. 4.12) que la correduría deba valorar para notificar (art. 33)? Sí / No.
4. ¿Tiene Varios algún deber propio de notificar o documentar algo por haberlo recibido? Sí / No. Si es que sí, ¿cuál y en qué plazo?
5. ¿Qué debemos hacer con el fichero: suprimirlo con instrucción escrita de la correduría, devolverlo, o conservarlo un tiempo como prueba? Elegir una opción.
6. ¿Impone el **art. 99 de la Ley 20/2015** o la normativa de distribución de seguros (RDL 3/2020) algún requisito más a la correduría para ceder datos de salud de siniestros? Sí (cuál) / No.
7. Para la opción B: ¿una extracción sin nombre, DNI, teléfono, dirección ni matrícula, pero **con el texto libre** de lesiones y descripción, se consideraría anonimizada según el considerando 26? Sí / No.
8. ¿Nuestra plantilla de contrato de encargo (DPA) debe tener cláusulas específicas para corredurías de seguros? Sí (cuáles) / No.

---

## 8. Límites de esta nota

- No es asesoría jurídica y no afirma que se cumpla nada.
- No he podido consultar el cerebro de la oficina, `governance/` ni `DECISIONS.md` completo. Solo he usado este mensaje y la regla D-011 tal como aparece en CLAUDE.md.
- He citado los artículos del RGPD y de la LOPDGDD de memoria. Hay que contrastarlos con el BOE y el DOUE antes de usar la nota fuera de casa. Lo marcado [POR CONFIRMAR] no está verificado.
- Si en el piloto hay vehículos de flota con datos financieros de por medio, no aplica DORA a una correduría de forma automática. No lo he analizado, porque aquí no cambia la decisión.

---

**Para la sesión principal:**
- No he propuesto cambios a ningún archivo ni he tocado el repositorio.
- No he usado nada de la memoria del usuario.
- Mi recomendación es que Juan no cargue el fichero y que hable con `sec` y con un abogado antes de responder a la correduría.
