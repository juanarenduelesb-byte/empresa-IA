# Borrador: entrada del registro de actividades de tratamiento (RAT). Piloto de apertura de siniestros con Correduría Ejemplo

**Estado:** BORRADOR para revisar con el abogado. No es asesoría jurídica. No afirma que se cumpla ninguna norma.
**Datos:** todos inventados (Correduría Ejemplo no existe). No he consultado el cerebro ni el repositorio: solo tenía el mensaje del encargo. Por eso no cito rutas internas, y lo que no venía en el encargo va marcado como [POR CONFIRMAR].
**Fecha del borrador:** 06/12/2026.

---

## 0. Conclusión primero

1. **No hay una única entrada, sino dos.** Según el encargo, la correduría decide los fines (gestionar los siniestros de sus clientes) y Varios trabaja por encargo suyo. Si se confirma así, la correduría es **responsable del tratamiento** y Varios es **encargado**.
   - La correduría lleva la entrada principal (art. 30.1 RGPD). Nosotros solo podemos proponerle un borrador.
   - Varios lleva su propio registro como encargado (art. 30.2 RGPD).
   Preparo las dos.
2. **Sin contrato de encargado firmado no se puede tratar ningún dato real** (art. 28.3 RGPD). Esto encaja con D-011: hasta el 12/02/2027 solo se usan datos inventados, y nada real hasta la puerta L2.
3. **Hay tres puntos de riesgo alto que debe ver el abogado antes de seguir:**
   - Informes médicos: son datos de salud, una categoría especial (art. 9 RGPD).
   - Transferencias a EE. UU. a través del proveedor de modelos de lenguaje (capítulo V RGPD).
   - Probable obligación de hacer una evaluación de impacto (EIPD, art. 35 RGPD).

---

## 1. Hechos, hipótesis y propuestas

| Tipo | Contenido |
|---|---|
| **Hecho (del encargo)** | El sistema lee el buzón de siniestros de la correduría y prellena el parte. |
| **Hecho** | Datos que aparecen: nombre, DNI, teléfono, correo, número de póliza, matrícula y descripción del siniestro. En los siniestros con daños personales, a veces también informes médicos. |
| **Hecho** | Proveedores previstos: un proveedor de modelos de lenguaje con servidores en la UE y en EE. UU., y una nube europea para el alojamiento. |
| **Hecho** | Los clientes son de la correduría. Varios trabaja por encargo suyo. No hay contrato firmado. |
| **Hipótesis** | La correduría es la responsable y Varios el encargado (art. 4.7 y 4.8 RGPD). Hay que confirmarlo con el abogado. |
| **Hipótesis** | Los correos también traen datos de **terceros**: la parte contraria, lesionados, testigos o talleres. El encargo no lo dice, pero es lo habitual en siniestros. [POR CONFIRMAR] |
| **Hipótesis** | El buzón recibe también correos que no son siniestros. Si es así, el sistema leería más datos de los necesarios. [POR CONFIRMAR] |
| **Hipótesis** | No hay decisiones automatizadas con efectos jurídicos: una persona de la correduría revisa y valida el parte antes de enviarlo. Hay que diseñarlo así y confirmarlo. |
| **Propuesta** | Las medidas de las secciones 2.8 y 4. |

---

## 2. Entrada A: actividad de la correduría (responsable, art. 30.1 RGPD)

> Borrador que se propone a la correduría. Ella decide su contenido y lo mantiene. Varios no lo firma ni lo valida.

| Campo (art. 30.1 RGPD) | Borrador |
|---|---|
| **a) Responsable** | Correduría Ejemplo [datos inventados; NIF, domicilio y contacto POR CONFIRMAR] |
| **a) Delegado de protección de datos (DPD)** | [POR CONFIRMAR si la correduría está obligada a tener DPD. Ver pregunta P7] |
| **Nombre de la actividad** | Apertura y gestión inicial de partes de siniestro recibidos por correo electrónico |
| **b) Fines** | 1) Registrar el siniestro comunicado por el cliente. 2) Prellenar el parte para comunicarlo a la aseguradora. 3) Hacer el seguimiento de la tramitación. |
| **Base jurídica (art. 6 RGPD)** | Propuesta para validar: art. 6.1.b (ejecución del contrato de mediación o de seguro con el tomador o asegurado). Para terceros no clientes: art. 6.1.c u 6.1.f [POR CONFIRMAR, P2] |
| **Base para datos de salud (art. 9 RGPD)** | [POR CONFIRMAR, P1]. Hay que identificar una excepción del art. 9.2 (por ejemplo la letra a, consentimiento explícito, o la letra f, reclamaciones) y comprobar si hay una base legal sectorial aplicable a la correduría. La normativa sectorial de seguros que se suele citar está pensada sobre todo para aseguradoras, y no sé si cubre a un mediador. |
| **c) Interesados** | Clientes de la correduría (tomadores, asegurados, beneficiarios). Terceros que aparecen en el siniestro (hipótesis). Personas de contacto que escriben al buzón. |
| **c) Categorías de datos** | Identificativos: nombre y DNI. Contacto: teléfono y correo. Datos del seguro: número de póliza. Vehículo: matrícula. Hechos: descripción del siniestro. **Categoría especial: salud** (informes médicos, solo en algunos siniestros con daños personales). |
| **d) Destinatarios** | Aseguradoras con las que trabaja la correduría [POR CONFIRMAR]. **Encargados:** Varios (desarrollo y operación del sistema). **Subencargados de Varios:** el proveedor de modelos de lenguaje [nombre POR CONFIRMAR] y la nube europea [nombre POR CONFIRMAR]. |
| **e) Transferencias internacionales** | **Posibles a EE. UU.** a través del proveedor de modelos de lenguaje. Garantía aplicable [POR CONFIRMAR, P3]: adhesión del proveedor al Marco de Privacidad de Datos UE-EE. UU. (Decisión de Ejecución (UE) 2023/1795, vigente desde el 10/07/2023, aunque recurrida; estado actual POR CONFIRMAR) o cláusulas contractuales tipo (Decisión de Ejecución (UE) 2021/914) con evaluación de la transferencia. **Alternativa preferible:** contratar el procesamiento solo en la UE y documentarlo. |
| **f) Plazos de supresión** | [POR CONFIRMAR, P5]. Hay que fijar plazos distintos para: 1) el correo original, 2) el parte prellenado, 3) los registros del sistema y 4) los datos que el proveedor de modelos guarda temporalmente (objetivo: cero retención). |
| **g) Medidas de seguridad (art. 32 RGPD)** | Ver la sección 4. |
| **Evaluación de impacto (art. 35)** | **Probablemente obligatoria** (hipótesis, P4). Coinciden datos de salud, tecnología nueva (IA) y quizá gran escala. Hay que contrastarlo con la lista de la AEPD prevista en el art. 35.4 RGPD [comprobar el texto vigente]. Le corresponde a la correduría; Varios ayuda (art. 28.3.f). |
| **Decisiones automatizadas (art. 22)** | No previstas. El sistema propone y una persona valida. Debe quedar documentado. |
| **Información a interesados (art. 13 y 14)** | Hay que revisar si la política de privacidad de la correduría cubre este tratamiento y el uso de IA [POR CONFIRMAR]. |

---

## 3. Entrada B: registro de Varios como encargado (art. 30.2 RGPD)

| Campo (art. 30.2 RGPD) | Borrador |
|---|---|
| **a) Encargado** | Varios [razón social, NIF y contacto POR CONFIRMAR; el nombre es provisional] |
| **a) Responsable por cuenta del que se trata** | Correduría Ejemplo (inventada) |
| **a) DPD** | [POR CONFIRMAR si Varios lo necesita] |
| **b) Categorías de tratamientos** | Lectura automatizada del buzón de siniestros. Extracción de datos con un modelo de lenguaje. Prellenado del parte. Almacenamiento. Registro de actividad del sistema (logs). Soporte. |
| **Subencargados** | El proveedor de modelos de lenguaje y la nube europea. **Necesitan autorización previa y por escrito de la correduría** (art. 28.2 RGPD) y un contrato con las mismas obligaciones (art. 28.4 RGPD). |
| **c) Transferencias internacionales** | Igual que en la entrada A: posibles a EE. UU. a través del proveedor de modelos de lenguaje [POR CONFIRMAR la garantía] |
| **d) Medidas de seguridad** | Ver la sección 4. |
| **Condición de arranque** | Ningún dato real hasta que se cumplan tres cosas: contrato de encargado firmado (art. 28.3), puerta L2 superada y clientes a partir del 15/02/2027 (D-011). |

---

## 4. Medidas propuestas (para los dos registros)

1. **Minimización (art. 5.1.c y 25 RGPD).** Leer solo los correos que son siniestros, con un filtro previo de código fijo, no de IA. Enviar al modelo solo los campos necesarios. Por defecto, **no enviar informes médicos al modelo**: marcarlos y derivarlos a revisión humana.
2. **Ubicación.** Procesar en la región UE del proveedor de modelos y desactivar el uso de los datos para entrenamiento y su retención. Pedir que quede por escrito.
3. **Aislamiento por cliente (tenant).** El cliente se identifica a partir de la identidad autenticada, nunca a partir de un dato que llega en el correo (regla de CLAUDE.md).
4. **Humano en el bucle.** El parte prellenado no se envía a la aseguradora sin la validación de una persona de la correduría.
5. **Cifrado** en tránsito y en reposo. **Acceso mínimo.** Registro de accesos.
6. **Logs sin datos personales en claro,** o con un plazo de conservación corto.
7. **Brechas (art. 33 y 34 RGPD).** Varios avisa a la correduría sin dilación indebida. El plazo contractual concreto está [POR CONFIRMAR]. Hay que coordinarlo con Seguridad (`sec`).
8. **Pruebas.** Solo con datos inventados, y diciéndolo así. Nunca con informes médicos reales.

---

## 5. Otras normas a revisar (fuera del RAT, pero afectan)

| Norma | Qué mirar | Estado |
|---|---|---|
| **Reglamento (UE) 2024/1689 de Inteligencia Artificial** | Hipótesis: el prellenado de partes **no** encaja en alto riesgo. El anexo III, punto 5.c, se refiere a la evaluación de riesgos y la fijación de precios en seguros de vida y salud. Aun así hay que confirmarlo. El art. 4 (alfabetización en IA) se aplica desde el 02/02/2025. | Vigente. Existe una propuesta de la Comisión ("Ómnibus digital", nov. 2025) para cambiar plazos: es un **borrador**, no una norma. Su estado actual está [POR CONFIRMAR]. |
| **Reglamento (UE) 2022/2554 (DORA)** | El art. 2.1 incluye a los intermediarios de seguros. El art. 2.3 excluye a los que son microempresa o pyme. Si la correduría está dentro, Varios sería proveedor de servicios TIC y el contrato debería cumplir el art. 30. | [POR CONFIRMAR el tamaño de la correduría]. Hay que consultarlo con `fnz`. |
| **LOPDGDD (LO 3/2018)** | Art. 34 (DPD obligatorio en ciertos sectores) y art. 28 (obligaciones generales). | Vigente. Hay que comprobar el texto del art. 34 con el abogado. |
| **Normativa de distribución de seguros (RDL 3/2020, libro II) y de supervisión de seguros (Ley 20/2015)** | El papel del corredor en la gestión de siniestros y el tratamiento de datos de salud en el sector. | [POR CONFIRMAR qué artículos se aplican a un mediador] |

---

## 6. Preguntas cerradas para el abogado

- **P1.** Para la correduría, como mediador y no como aseguradora, ¿qué excepción del art. 9.2 RGPD permite tratar los informes médicos que llegan en los partes: a) consentimiento explícito, b) art. 9.2.f, c) una norma sectorial (¿cuál?) o d) ninguna, y entonces conviene excluirlos del sistema?
- **P2.** ¿Confirma que la correduría es responsable y Varios encargado? ¿O la aseguradora es responsable o corresponsable de los datos del siniestro (art. 26 RGPD)?
- **P3.** ¿Es suficiente procesar solo en la UE con un proveedor estadounidense, o hay que tratarlo como transferencia o acceso desde EE. UU. y documentar una garantía? ¿Cuál recomienda?
- **P4.** ¿Es obligatoria la evaluación de impacto (art. 35) para este tratamiento? ¿Cuándo debe estar hecha: antes del primer dato real?
- **P5.** ¿Qué plazos de conservación recomienda para el correo, el parte y los logs, teniendo en cuenta los plazos de prescripción de las acciones del contrato de seguro?
- **P6.** ¿Qué debe decir la información a los interesados sobre el uso de IA? ¿La correduría tiene que actualizar su política de privacidad antes del piloto?
- **P7.** ¿La correduría o Varios están obligados a tener DPD según el art. 34 LOPDGDD?
- **P8.** ¿El contrato de encargado puede firmarse antes del contrato marco, o deben firmarse juntos?

---

## 7. Lo que falta del socio o de la correduría

[POR CONFIRMAR] Datos identificativos de la correduría · aseguradoras destinatarias · volumen de partes al mes (para valorar la gran escala) · nombre del proveedor de modelos y sus opciones de región y retención · nombre de la nube · si el buzón mezcla siniestros con otros correos · tamaño de la correduría (para DORA).

---

**Recordatorio:** esto es un borrador interno. No sustituye la revisión del abogado. No se envía a la correduría hasta que lo revise un socio.
