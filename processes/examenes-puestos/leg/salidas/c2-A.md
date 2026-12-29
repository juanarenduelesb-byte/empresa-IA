# ¿Es de «alto riesgo» el sistema de apertura de siniestros? Respuesta para revisar con el abogado

**Cliente:** Correduría Ejemplo (inventada) · **Preparado por:** puesto `leg` (Legal y privacidad) · **Estado:** BORRADOR, pendiente de que lo revisen un socio y el abogado
**Aviso:** esto no es asesoramiento jurídico. Es un análisis preliminar para preparar la reunión con el abogado. No debe enviarse al cliente tal cual.
**Fuentes:** solo he tenido el encargo y los datos de esta conversación. No he consultado el cerebro de la oficina ni el `Marco_Integral_Legal...` del repositorio. Cito la norma de memoria, así que **hay que comprobar cada artículo y cada fecha en el DOUE/BOE antes de usarlos**. Esas comprobaciones van marcadas como [POR CONFIRMAR].

---

## 1. Conclusión

**Con la descripción que tenemos, el sistema no parece de alto riesgo según el Reglamento (UE) 2024/1689 (Reglamento de IA).** Hay tres motivos:

1. **No encaja en el anexo III.** La única entrada que habla de seguros es la del punto 5, letra c): evaluación de riesgos y fijación de precios a personas físicas en **seguros de vida y de salud**. Nuestro sistema abre siniestros de **automóvil y hogar**. No evalúa riesgos ni fija precios.
2. **No encaja en el art. 6, apartado 1.** No es un componente de seguridad de un producto del anexo I.
3. **Si alguien defendiera que sí encaja, quedaría en todo caso un segundo argumento.** Es la excepción del art. 6, apartado 3: el sistema hace tareas preparatorias o de procedimiento acotado, una persona aprueba siempre y no elabora perfiles.

**Esta conclusión solo se sostiene mientras se cumplan estas condiciones:**

- El sistema no decide ni recomienda coberturas, indemnizaciones, rechazos ni sospechas de fraude.
- No puntúa ni perfila a personas.
- La revisión humana es real, no una formalidad.
- El cliente no lo usa para otra finalidad.

Aunque no sea de alto riesgo, **quedan obligaciones**: alfabetización en IA (art. 4), posible transparencia (art. 50), RGPD con posibles datos de salud, y normativa de distribución de seguros. Ninguna de ellas desaparece por no ser de alto riesgo.

**No afirmamos cumplimiento.** La calificación final corresponde al abogado y, en último término, al supervisor.

---

## 2. Hecho, hipótesis y propuesta

| Tipo | Contenido |
|---|---|
| **Hecho** (según el encargo, datos inventados) | Extrae datos de los mensajes del cliente. Comprueba la póliza con reglas fijas. Prellena el parte. Avisa de excepciones. Una persona de la correduría aprueba siempre antes de enviar nada a la aseguradora. No decide coberturas ni indemnizaciones. No puntúa clientes. Ramos: automóvil y hogar. |
| **Hipótesis** | La extracción usa un modelo de lenguaje, así que esa parte sería un «sistema de IA» en el sentido del art. 3, punto 1. Las reglas fijas por sí solas probablemente no lo serían. |
| **Hipótesis** | Varios desarrolla el sistema y lo pone a disposición de la correduría. Varios sería **proveedor** (art. 3, punto 3) y la correduría **responsable del despliegue** (art. 3, punto 4). [POR CONFIRMAR: depende del modelo de contrato y de bajo qué nombre se ponga en servicio] |
| **Hipótesis** | Los mensajes pueden contener datos de salud, como lesiones en un accidente de tráfico o daños personales en el hogar. |
| **Desconocido** | Tamaño de la correduría (afecta a DORA). Canal de los mensajes. Si el sistema responde directamente al cliente final. Proveedor del modelo y lugar donde se tratan los datos. |
| **Propuesta** | Mandar al cliente una respuesta prudente (apartado 6) solo cuando el abogado la valide, y fijar contractualmente la finalidad prevista. |

---

## 3. Análisis según el Reglamento de IA

### 3.1 ¿Es un sistema de IA? (art. 3, punto 1)
- La extracción de datos de texto libre con un modelo probablemente **sí** lo es, porque infiere a partir de la entrada cómo generar salidas.
- La comprobación de póliza con reglas fijas, aislada, probablemente **no** lo es. Las directrices de la Comisión sobre la definición de sistema de IA (febrero de 2025) excluyen los sistemas basados solo en reglas definidas por personas. [POR CONFIRMAR: el texto exacto de las directrices]
- El análisis se hace sobre el sistema en su conjunto. No conviene apoyarse en que «solo una parte es IA».

### 3.2 ¿Es de alto riesgo según el art. 6, apartado 1 (anexo I)?
- **No.** No es un producto, ni un componente de seguridad de un producto, de la legislación de armonización del anexo I (máquinas, productos sanitarios, juguetes, etc.).

### 3.3 ¿Es de alto riesgo según el art. 6, apartado 2 (anexo III)?
Revisión de las entradas que podrían tener relación:

| Anexo III | Contenido (resumido, [POR CONFIRMAR] contra el texto literal) | ¿Aplica? |
|---|---|---|
| 5, letra a) | Autoridades públicas que evalúan el derecho a prestaciones y servicios públicos | No. La correduría es privada y no se trata de prestaciones públicas. |
| 5, letra b) | Solvencia y calificación crediticia de personas físicas | No. No puntúa clientes. |
| **5, letra c)** | **Evaluación de riesgos y fijación de precios a personas físicas en seguros de vida y salud** | **No.** Los ramos son automóvil y hogar, y la tarea es abrir siniestros, no evaluar riesgos ni fijar precios. |
| 5, letra d) | Clasificación de llamadas de emergencia y triaje | No. |
| 4 | Empleo y gestión de trabajadores | No, salvo que se use para evaluar el rendimiento de la plantilla que aprueba (ver riesgos). |
| 1 | Biometría | No, salvo que se añada reconocimiento de voz para identificar personas o reconocimiento de emociones. |

**Lectura:** el anexo III es una lista cerrada. La gestión de siniestros de no vida no aparece en ella. Que el sector asegurador esté regulado no convierte el sistema en alto riesgo por sí mismo.

### 3.4 Argumento subsidiario: excepción del art. 6, apartado 3
Si el abogado o el supervisor consideraran que alguna parte encaja en el anexo III, el art. 6, apartado 3 excluye los sistemas que no plantean un riesgo importante, por ejemplo cuando:
- hacen una **tarea de procedimiento acotada** (letra a);
- **mejoran el resultado de una actividad humana ya hecha** (letra b);
- hacen una **tarea preparatoria** de una evaluación (letra d).

Límites que hay que tener en cuenta:
- La excepción **no se aplica si el sistema elabora perfiles** de personas físicas (art. 6, apartado 3, último párrafo).
- Quien se acoge a ella debe **documentar la evaluación** antes de comercializarlo (art. 6, apartado 4) y **registrarse** (art. 49, apartado 2). [POR CONFIRMAR]
- La Comisión debía publicar directrices con ejemplos prácticos (art. 6, apartado 5), con plazo hasta el 2 de febrero de 2026. [POR CONFIRMAR: si se han publicado y qué dicen de seguros]

**Propuesta:** no apoyar la respuesta principal en el art. 6, apartado 3. Usarlo solo como argumento de reserva, porque activa obligaciones de documentación y registro.

### 3.5 Obligaciones que se aplican aunque no sea de alto riesgo

| Obligación | Norma | A quién | Vigencia (según el art. 113, [POR CONFIRMAR]) |
|---|---|---|---|
| Alfabetización en IA del personal que usa el sistema | art. 4 | Proveedor y responsable del despliegue | Desde el 2 de febrero de 2025 |
| Prácticas prohibidas (comprobar que no hay ninguna) | art. 5 | Todos | Desde el 2 de febrero de 2025 |
| Informar a la persona de que interactúa con una IA, si el sistema conversa directamente con el cliente final | art. 50, apartado 1 | Proveedor | Desde el 2 de agosto de 2026 |
| Marcado del contenido sintético, si genera texto que se publica o se envía al cliente | art. 50, apartados 2 y 4 [POR CONFIRMAR si aplica a un parte interno] | Proveedor y responsable del despliegue | Desde el 2 de agosto de 2026 |
| Obligaciones del proveedor del modelo de propósito general | arts. 53 y siguientes | El proveedor del modelo, no Varios, salvo que modifiquemos el modelo de forma sustancial | Desde el 2 de agosto de 2025 |

### 3.6 Calendario y textos que aún no son norma
- **Vigente:** el Reglamento entró en vigor el 1 de agosto de 2024. Las obligaciones de alto riesgo del anexo III se aplican, según el texto original, desde el **2 de agosto de 2026**, y las del art. 6, apartado 1 desde el 2 de agosto de 2027. [POR CONFIRMAR]
- **No vigente o sin confirmar:** la propuesta de la Comisión llamada «Ómnibus Digital» (noviembre de 2025) planteaba retrasar las obligaciones de alto riesgo. **No sé si se ha aprobado ni en qué términos** a 6 de diciembre de 2026. [POR CONFIRMAR]
- **España:** el anteproyecto de ley para el buen uso y la gobernanza de la IA (2025) era un borrador. [POR CONFIRMAR su estado] La autoridad de vigilancia designada es la AESIA. [POR CONFIRMAR el reparto de competencias con la DGSFP en el sector seguros]
- **Orientación no vinculante:** EIOPA publicó un dictamen sobre gobernanza y gestión de riesgos de la IA en seguros. [POR CONFIRMAR fecha y alcance] No es norma, pero el supervisor puede usarlo como referencia.

---

## 4. Otras normas que el cliente probablemente preguntará después

| Norma | Por qué afecta | Punto clave |
|---|---|---|
| **RGPD**, Reglamento (UE) 2016/679 (aplicable desde el 25 de mayo de 2018) | Trata datos personales de asegurados y terceros | Debe definirse quién es responsable y quién encargado (art. 28, contrato de encargo). Información a los interesados (arts. 13 y 14). Posible evaluación de impacto (art. 35). |
| **RGPD, art. 9** | Los partes de automóvil u hogar pueden incluir **lesiones**, que son datos de salud | Hace falta una base del art. 9, apartado 2 [POR CONFIRMAR cuál aplica, la del abogado]. En pruebas, **nunca con datos reales**. |
| **RGPD, art. 22** | Prohíbe, con excepciones, decisiones basadas únicamente en tratamiento automatizado | Con aprobación humana real, en principio no aplica. Ojo: según la sentencia del TJUE C-634/21 (SCHUFA, 7 de diciembre de 2023), un resultado automatizado del que la decisión «depende de manera determinante» puede caer en el art. 22. La revisión humana debe ser efectiva y quedar registrada. [POR CONFIRMAR si el abogado lo considera aplicable aquí, porque no puntuamos] |
| **LOPDGDD**, Ley Orgánica 3/2018 | Complemento español del RGPD | Por ejemplo, el deber de confidencialidad (art. 5). |
| **Distribución de seguros**, Real Decreto-ley 3/2020, libro segundo (traspone la Directiva IDD) | La correduría tiene deberes de asistencia al cliente en siniestros | El sistema no puede hacer que la correduría delegue su deber de diligencia. [POR CONFIRMAR los artículos concretos] |
| **DORA**, Reglamento (UE) 2022/2554 (aplicable desde el 17 de enero de 2025) | Riesgo TIC de entidades financieras | El art. 2, apartado 3 excluye a los intermediarios de seguros que sean **micro, pequeñas o medianas empresas**. [POR CONFIRMAR el tamaño de la correduría] Si aplicara, Varios sería un proveedor TIC tercero y el contrato tendría que incluir las cláusulas del art. 30. |

---

## 5. Riesgos y huecos: qué cambiaría la respuesta

1. **Ampliación de la finalidad:** si el sistema empieza a proponer si un siniestro está cubierto, cuánto se indemniza, o a marcar posibles fraudes, hay que volver a analizarlo. Si se usa para clientes de vida o salud con fines de tarificación, pasa a ser de alto riesgo según el anexo III, punto 5, letra c).
2. **Uso por el cliente fuera de lo previsto:** si la correduría lo usa para otra finalidad de alto riesgo, puede pasar a ser considerada proveedora (art. 25, apartado 1). [POR CONFIRMAR la letra exacta] El contrato debe fijar la finalidad prevista y prohibir otros usos.
3. **Revisión humana de trámite:** si en la práctica la persona aprueba sin mirar, se debilitan tanto el argumento del art. 6, apartado 3 como el del RGPD, art. 22. Propuesta: registrar quién aprueba, cuándo y qué ha corregido.
4. **Perfilado indirecto:** las alertas de excepciones no deben convertirse en una puntuación por cliente, por ejemplo «cliente con muchos siniestros».
5. **Datos de salud:** es el riesgo jurídico más claro hoy, y viene del RGPD, no del Reglamento de IA.
6. **Interacción directa con el cliente final:** si el sistema responde a los mensajes, entra en el art. 50.
7. **Transferencias internacionales:** si el proveedor del modelo trata los datos fuera del EEE, aplica el capítulo V del RGPD. [POR CONFIRMAR proveedor y región]

---

## 6. Borrador de respuesta al cliente (solo para enviar con el visto bueno del abogado y de Álvaro)

> Con la información disponible y según nuestro análisis preliminar, el sistema de apertura de siniestros **no está entre los casos de alto riesgo** del Reglamento (UE) 2024/1689. El único caso del sector asegurador que el Reglamento califica como de alto riesgo es la evaluación de riesgos y la fijación de precios en seguros de vida y salud (anexo III, punto 5, letra c). Nuestro sistema trabaja en automóvil y hogar, prepara el parte para que lo revise una persona de su equipo y no decide coberturas, indemnizaciones ni puntuaciones de clientes.
>
> Esta calificación depende de que se mantengan esas condiciones de uso, que dejaremos fijadas en el contrato. Aunque no sea de alto riesgo, el sistema sigue sujeto a obligaciones del propio Reglamento, como la formación del personal (art. 4) y la transparencia (art. 50) si procede, y a la normativa de protección de datos. Le proponemos revisarlas juntos en la fase de Diagnóstico.
>
> Esta respuesta no constituye asesoramiento jurídico. Le recomendamos que la contraste con su asesor legal.

---

## 7. Preguntas cerradas para el abogado

1. ¿Confirma que la apertura de siniestros de automóvil y hogar, con aprobación humana previa, **no entra** en el anexo III, punto 5, letra c), ni en ningún otro punto del anexo III? (Sí / No / Con matices)
2. ¿Recomienda documentar de todos modos una evaluación según el art. 6, apartado 3, como medida de prudencia, aunque eso pueda llevar a registrarse según el art. 49, apartado 2? (Sí / No)
3. Con nuestro modelo de entrega, ¿Varios es **proveedor** y la correduría **responsable del despliegue**? (Sí / No / Otro reparto)
4. ¿Qué base del art. 9, apartado 2 del RGPD aplica a los datos de lesiones del parte, y es la correduría quien debe acreditarla? (Indicar la letra)
5. ¿Hace falta una evaluación de impacto (art. 35 del RGPD) para este tratamiento? (Sí / No)
6. Con una aprobación humana que siempre se registra, ¿descarta la aplicación del art. 22 del RGPD a la luz de la sentencia C-634/21? (Sí / No)
7. Si el sistema solo prepara un parte interno y no conversa con el cliente final, ¿le aplica alguna obligación del art. 50? (Sí / No / Cuál)
8. ¿Cuál es el estado, a fecha de hoy, del Ómnibus Digital y del calendario de obligaciones de alto riesgo? (Vigente o no, y fechas)
9. ¿Es correcta y completa, para que la usemos con el cliente, la cláusula de finalidad prevista y prohibición de otros usos que propondremos? (Sí / No, con cambios)
10. ¿Puede el cliente difundir el borrador del apartado 6, o debe ir solo como comunicación privada sujeta a revisión? (Difundir / Solo privada)

---

## 8. Datos que hay que pedir al cliente antes de cerrar la respuesta
- Tamaño de la correduría (plantilla y facturación) para saber si le aplica DORA. [POR CONFIRMAR]
- Si los mensajes llegan por correo, WhatsApp o la web, y si el sistema contestará al cliente. [POR CONFIRMAR]
- Si los partes incluyen lesiones o daños personales. [POR CONFIRMAR]
- Si en el futuro quieren ampliarlo a vida o salud, o a propuestas de cobertura. [POR CONFIRMAR]

---

## Notas internas para Álvaro
- **No he enviado nada, ni lo haré.** La respuesta al cliente (apartado 6) solo sale con el visto bueno del abogado y tuyo.
- Todas las citas de artículos y fechas son de memoria y **hay que comprobarlas** en el DOUE o el BOE. El punto más sensible es el **calendario de alto riesgo**: no sé si el Ómnibus Digital se ha aprobado.
- Conviene comparar este análisis con `docs/fuentes/Marco_Integral_Legal_Ciberseguridad_IA_Espana_UE_2026-11-16.md`, que no he podido consultar.
- Si este análisis se convierte en una plantilla para otros clientes, la decisión de usarla debería registrarse en DECISIONS.md. Es un documento legal, así que la propuesta quedaría abierta para un socio (D-012).
