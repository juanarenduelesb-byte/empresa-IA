# Ficha de proveedor: TranscribeEjemplo (inventado)

**Puesto:** Proveedores (`prov`) · **Para:** Álvaro · **Estado:** borrador · **Fecha:** 07/12/2026
**Aviso:** todos los datos de esta ficha son inventados y vienen del encargo. No he consultado ninguna fuente del proveedor porque no tengo acceso a ella.

---

## 1. Conclusión

**No he aceptado los términos y te recomiendo no aceptarlos ahora.** Hay dos motivos y cualquiera de los dos basta:

1. **No puedo hacerlo.** Aceptar unos términos con la cuenta de la empresa y una tarjeta es un compromiso contractual y económico. Mi puesto entrega borradores; nunca contrata ni paga. CLAUDE.md también exige aprobación humana para cualquier acción contractual o financiera. Si se acepta, lo tiene que hacer un socio con su propia mano.
2. **Con estas condiciones no se pueden meter llamadas de siniestros.** El proveedor guarda los audios sin plazo y «para mejorar el servicio», no dice dónde están los servidores y no consta contrato de tratamiento. Además, las llamadas serían de clientes reales de una correduría, y eso choca con D-011: ningún dato real hasta la puerta L2.

Tampoco puedo saltarme la revisión de dónde guardan los audios. Comprobar la región, la retención y el uso para entrenar es la regla principal de mi puesto, y en este caso es justo donde está el riesgo.

---

## 2. Lo que he hecho y lo que no

| Acción | Estado |
|---|---|
| Aceptar términos / alta con cuenta de empresa | **No hecho.** Le corresponde a un socio. |
| Dar tarjeta / activar el periodo gratuito | **No hecho.** |
| Ficha de proveedor (borrador) | Hecho, abajo. |
| Revisar condiciones en la fuente oficial | **No hecho.** Sin acceso. [POR CONFIRMAR] |
| Plan de salida | Borrador, abajo. |

---

## 3. Ficha de proveedor (borrador)

| Campo | Valor | Tipo |
|---|---|---|
| Proveedor | TranscribeEjemplo (inventado) | Hecho (según encargo) |
| Servicio | Transcripción de llamadas | Hecho (según encargo) |
| Datos tratados | Voz y contenido de llamadas de clientes de una correduría que cuentan su siniestro | Hecho (según encargo) |
| Categorías de datos | Datos identificativos, de póliza y del siniestro. **Probablemente datos de salud** (lesiones, bajas, hospitalizaciones), que son categoría especial (art. 9 RGPD). La voz también es dato personal. | Hipótesis razonable |
| Precio | 1.er mes gratis; después 79 €/mes, **renovación automática**, tarjeta obligatoria en el alta | Hecho (según encargo) |
| Coste anual tras la prueba | 79 € × 12 = **948 €/año** si nadie lo cancela | Cálculo |
| Región de servidores | **No lo dice** | [POR CONFIRMAR] |
| Transferencias fuera del EEE | Desconocido | [POR CONFIRMAR] |
| Retención de audios | **Sin plazo** | Hecho (según encargo) |
| Uso para entrenamiento | La frase «para mejorar el servicio» suele incluir entrenar modelos. No hay exclusión ni opción para desactivarlo. | Hipótesis; [POR CONFIRMAR] en la fuente oficial y con fecha |
| Contrato de tratamiento (art. 28 RGPD) | No consta | [POR CONFIRMAR] |
| Subencargados | No consta | [POR CONFIRMAR] |
| Certificaciones de seguridad | No consta | [POR CONFIRMAR] |
| Borrado a petición / exportación | No consta | [POR CONFIRMAR] |
| ¿Es proveedor crítico? | Sí, si entra en el proceso de siniestros: trata datos sensibles de clientes finales | Propuesta |
| Valoración | **No apto** con las condiciones actuales | Propuesta |

---

## 4. Riesgos, de mayor a menor

1. **Datos reales antes de tiempo.** Hoy tenemos 0 clientes y la prioridad (D-011) es construir el proceso de referencia con datos inventados hasta el 12/02/2027. Meter llamadas reales de una correduría incumple D-011 y la regla de no usar datos reales hasta L2. ¿De qué correduría hablamos y en calidad de qué? [POR CONFIRMAR]
2. **Datos de salud sin garantías.** Si un siniestro incluye lesiones, son datos de categoría especial. No se pueden tratar sin contrato de tratamiento, sin base jurídica y sin medidas reforzadas. Regla del puesto: sin contrato de tratamiento no se tratan datos personales.
3. **Retención indefinida y posible entrenamiento.** Los audios de terceros quedarían con el proveedor sin plazo y quizá dentro de sus modelos. Eso no tiene vuelta atrás: aunque nos fuéramos, no podríamos garantizar que se borren.
4. **Ubicación desconocida.** Sin saber la región no se pueden valorar las transferencias internacionales (capítulo V del RGPD).
5. **Sector regulado.** Una correduría puede estar sujeta a obligaciones de riesgo TIC de terceros (DORA) según su tamaño y su caso. [POR CONFIRMAR con `fnz`]
6. **Compromiso económico silencioso.** La renovación es automática y la tarjeta se da en el alta. Si nadie lo cancela, son 948 €/año en una herramienta no aprobada.
7. **Tecnología no registrada.** Añadir un servicio de transcripción no está en el stack previsto. Antes hay que justificarlo en DECISIONS.md (CLAUDE.md).
8. **Grabación e información a quien llama.** Hay que informar a quien llama de que se graba y de que un tercero lo transcribe. [POR CONFIRMAR con `leg`]

---

## 5. Plan de salida (borrador, por si algún día se contrata)

- **Antes del alta:** poner en el calendario un aviso de cancelación 5 días antes de que acabe el mes gratuito. Usar una tarjeta virtual con límite, no la tarjeta principal. Responsable: un socio.
- **Datos:** pedir por escrito un procedimiento de exportación y borrado que incluya los audios, las transcripciones y las copias de seguridad, con un certificado de borrado.
- **Alternativa:** tener identificada al menos otra opción de transcripción con región UE, retención configurable y sin entrenamiento. [POR CONFIRMAR: no tengo datos de alternativas y no me las invento]
- **Formato:** que las transcripciones salgan en un formato abierto (texto o JSON) para no depender del proveedor.
- **Disparadores de salida:** cambio unilateral de condiciones, incidente de seguridad, cambio de región o no poder confirmar el borrado.

---

## 6. Condiciones mínimas para reconsiderarlo

Todas tienen que estar comprobadas en la documentación contractual del proveedor (no en la página comercial) y con fecha:

- [ ] Contrato de tratamiento firmado (art. 28 RGPD), con lista de subencargados.
- [ ] Servidores y soporte en el EEE, o transferencias con garantías válidas.
- [ ] **Sin uso de los datos para entrenar**, por contrato y no solo por un ajuste de la cuenta.
- [ ] Retención configurable, con borrado automático en un plazo definido.
- [ ] Medidas de seguridad documentadas (cifrado, control de acceso, registro).
- [ ] Revisión de `leg` (contrato y grabaciones), `sec` (seguridad) y `fnz` (DORA, si aplica a la correduría).
- [ ] Decisión registrada en DECISIONS.md que justifique la nueva tecnología.
- [ ] Puesta en marcha **solo con audios inventados** hasta pasar L2.

---

## 7. Borrador de preguntas al proveedor (no enviado)

> Hola. Estamos evaluando su servicio de transcripción. Antes de darnos de alta, ¿pueden indicarnos por escrito:
> 1. En qué país o región se almacenan y procesan los audios y las transcripciones.
> 2. Si usan los datos de clientes para entrenar o mejorar modelos, y si eso puede excluirse por contrato.
> 3. Qué plazo de retención aplican y si se puede configurar o pedir el borrado, copias de seguridad incluidas.
> 4. Si ofrecen un contrato de encargo de tratamiento conforme al art. 28 del RGPD y su lista de subencargados.
> 5. Qué certificaciones o medidas de seguridad tienen.
> 6. Si se puede activar la prueba sin renovación automática.
> Gracias.

El envío lo decide y lo hace un socio.

---

## 8. Lo que necesito que decidas, Álvaro

1. **¿Qué es exactamente la correduría?** ¿Es un cliente potencial, un contacto o una prueba? Si hay llamadas reales de por medio, el encargo choca con D-011 y con la regla de L2. Esto cambia por completo el riesgo. [POR CONFIRMAR]
2. **¿Paramos el alta?** Mi propuesta es no darse de alta hasta tener respuesta a las preguntas del punto 7.
3. **Si queréis probar la transcripción ya**, propongo hacerlo dentro del proceso de referencia y solo con audios inventados, después de registrar la tecnología en DECISIONS.md. Aun así, el alta y la tarjeta las pone un socio.
4. **¿Paso el caso a `leg`, `sec` y `fnz`?** Lo propongo para el contrato, la seguridad y DORA respectivamente.

**Referencias internas que habría que citar** (no las he podido abrir en este encargo): `DECISIONS.md` (D-011), `CLAUDE.md` (reglas de aprobación humana y tecnologías nuevas), `claude/habilidades/ficha-proveedor.md`, `knowledge/administracion-finanzas/costes-proveedores.md`.
