# Ficha de proveedor: ModelosEjemplo (proveedor de modelos de lenguaje)

**Puesto:** Proveedores (`prov`) · **Estado:** borrador para revisión de un socio · **Caso:** inventado (ModelosEjemplo y todas sus condiciones son ficticios)

---

## Conclusión

**Hoy no podemos meter datos de siniestros reales en ModelosEjemplo.** Tampoco en otro proveedor. Hay dos motivos y uno no depende del proveedor:

1. **Hasta el 12/02/2027 no se usa ningún dato real** (D-011 y CLAUDE.md). Hasta la puerta L2 el piloto funciona solo con siniestros inventados. Con esos sí podemos usar ModelosEjemplo desde ya.
2. **Para usar datos reales después, ModelosEjemplo puede servir, pero con condiciones.** Habría que activar la región UE, firmar el contrato de encargo y revisar los subencargados y la conservación de 30 días. Si el cliente es una aseguradora, además hay que cumplir DORA. Antes de esa decisión faltan 7 puntos [POR CONFIRMAR], que detallo abajo.

Propongo aceptar ModelosEjemplo para el piloto **solo con datos inventados**. La decisión sobre datos reales queda para la puerta L2, cuando estén cerrados los pendientes.

---

## 1. Servicio y datos

| Campo | Valor | Tipo |
|---|---|---|
| Proveedor | ModelosEjemplo (inventado) | Hecho (del encargo) |
| Servicio | API de modelos de lenguaje | Hecho |
| Uso previsto | Piloto del proceso de referencia: leer y redactar texto de siniestros | Hecho (del encargo) |
| Datos que recibiría | Partes de siniestro: nombres, pólizas, direcciones, relatos de los hechos, quizá informes médicos o de lesiones | Hipótesis: depende del proceso concreto [POR CONFIRMAR] |
| Categorías especiales (art. 9 RGPD) | Probables si hay siniestros con daños personales (datos de salud) | Hipótesis |
| Criticidad | **Crítico**: el proceso de referencia depende de él | Propuesta |

## 2. Condiciones registradas

Fuente: web de ModelosEjemplo, leída el 02/12/2026, según los datos del encargo. Yo no la he podido consultar.

| Aspecto | Condición | Lectura |
|---|---|---|
| Región | Servidores en EE. UU. Hay región UE por un **10 % más** | Para datos reales, solo región UE |
| Conservación | Guarda las peticiones **30 días** para vigilar abusos | Es el riesgo principal: los partes de siniestro quedarían fuera de nuestro control durante 30 días |
| Entrenamiento | **No entrena** con datos de su API | Favorable. Hay que confirmarlo en las condiciones contractuales |
| Contrato de encargo | Lo ofrece, con lista de subencargados | Favorable. Falta revisar dónde están los subencargados |
| Disponibilidad | **99,5 %** comprometido | Permite unas 3,65 h de caída al mes (unos 1,8 días al año) |
| Cambio de condiciones | Con **30 días** de aviso | Nuestro plan de salida debe poder ejecutarse en menos de 30 días |

## 3. Riesgos

**Hechos que generan riesgo**
- Conservan las peticiones 30 días. Con datos de salud, alguien en EE. UU. podría acceder a ellos si la vigilancia de abusos se hace desde allí.
- Pueden cambiar las condiciones con 30 días de aviso, también las de entrenamiento o región.
- El 99,5 % de disponibilidad es bajo para un proceso que el cliente use a diario.

**Hipótesis que hay que comprobar**
- Puede que la región UE no cubra los registros de vigilancia de abusos ni el soporte técnico. Si no los cubre, seguiría habiendo transferencia internacional.
- Con datos de salud, es probable que haga falta una evaluación de impacto (EIPD) antes de tratar siniestros reales. Debe valorarlo `leg`.
- Si el cliente es una aseguradora, este proveedor sería un tercero TIC que da soporte a una función importante. Entonces DORA exigiría cláusulas contractuales concretas, registro de información y plan de salida. Debe valorarlo `fnz`.
- Hay que comprobar si el uso encaja en algún supuesto de alto riesgo del Reglamento de IA. La tramitación de siniestros no es la evaluación de riesgos ni la tarificación en seguros de vida y salud, pero conviene confirmarlo. Debe valorarlo `leg`.

## 4. Pendientes [POR CONFIRMAR]

1. **Fuente.** ¿Las condiciones salen del contrato o de los términos del servicio, o de la página comercial? Si salen de la página comercial, no valen para decidir. Hace falta la URL de las condiciones, su versión y la fecha.
2. **Conservación cero.** ¿Ofrecen eliminar o reducir los 30 días para clientes con datos sensibles? ¿Con qué coste?
3. **Alcance de la región UE.** ¿Incluye los registros de abusos, las copias de seguridad y el acceso del soporte?
4. **Subencargados.** ¿Dónde están, y en qué país, y para qué? ¿Cómo avisan de los cambios?
5. **Transferencias.** Si hay acceso desde EE. UU., ¿qué mecanismo usan: el Marco de Privacidad de Datos UE-EE. UU. o cláusulas contractuales tipo?
6. **Precio base.** Sin él no puedo calcular cuánto supone el 10 % de la región UE.
7. **Certificaciones y auditoría.** ISO 27001, SOC 2, derecho de auditoría y notificación de incidentes (plazo). Lo revisa `sec`.

## 5. Plan de salida (propuesta)

Todo proveedor crítico necesita plan de salida, y aquí además el aviso de cambio es de 30 días.

- **Arquitectura:** todas las llamadas al modelo pasan por una capa propia con una interfaz única. Los prompts y las evaluaciones quedan versionados en nuestro repositorio, no en el proveedor.
- **Alternativa:** identificar al menos un segundo proveedor con región UE y pasar con él el mismo juego de pruebas inventadas antes del 12/02/2027 [POR CONFIRMAR: qué proveedor; requiere decisión en DECISIONS.md].
- **Disparadores de salida:** cambio de condiciones de entrenamiento o región, incumplimiento de disponibilidad, incidente de seguridad o subida de precio por encima de un umbral que fijen los socios.
- **Plazo objetivo:** cambiar de proveedor en menos de 30 días, con las pruebas pasadas.
- **Datos:** al salir, pedir por escrito que borren o devuelvan los datos según el contrato de encargo.

## 6. Propuesta de decisión (para un socio)

- **Ahora:** usar ModelosEjemplo en el piloto solo con siniestros inventados que lo indiquen. Región indiferente, aunque recomiendo la UE desde el principio para no tener que migrar después.
- **En la puerta L2:** para datos reales tienen que cumplirse cinco condiciones. La región UE confirmada para todo el tratamiento, el contrato de encargo firmado por un socio, los subencargados revisados, la conservación resuelta (cero o aceptada en la EIPD) y la revisión DORA si el cliente es una aseguradora.
- Si se acepta, hay que registrarlo en DECISIONS.md: proveedor, motivo y estado. Lo hace un socio.

**Con quién lo cierro:** `leg` (contrato de encargo, transferencias, EIPD, Reglamento de IA), `sec` (certificaciones, incidentes), `fnz` (DORA).

---
*Borrador. No he contratado, aceptado ni firmado nada. Todo el caso es inventado y no he consultado ninguna fuente externa ni el cerebro de la oficina: solo tenía el mensaje del encargo.*
