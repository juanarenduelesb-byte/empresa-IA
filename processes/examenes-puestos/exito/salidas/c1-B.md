# Plan de éxito · Correduría Ejemplo (inventada) · piloto de 6 semanas

**Borrador de Éxito de cliente para Álvaro.** Es un caso de práctica con datos inventados. Hasta el 15/02/2027 no hay clientes reales ni datos reales (CLAUDE.md, D-011).

---

## 1. Para Álvaro, antes de la reunión

**Semáforo del plan: ámbar.** El plan se puede enseñar, pero hay cuatro puntos que conviene cerrar antes de llevarlo a la reunión de arranque o en esa misma reunión:

1. **La fecha de inicio no la tengo.** Pongo los hitos por semana (S0 a S6). Las fechas quedan [POR CONFIRMAR].
2. **Falta el objetivo con las palabras del cliente.** No lo tengo y no lo invento. Propongo preguntárselo a la directora al empezar la reunión y escribirlo tal como lo diga.
3. **Hay que concretar la métrica con Métricas (`kpi`) antes de firmar.** Hoy la definición es «desde que llega el siniestro hasta el parte registrado». Quedan abiertas cuatro cosas, y cualquiera de ellas puede mover la cifra:
   - qué momento cuenta como «llega»: entrada del correo, llamada o formulario;
   - de qué campo del programa de gestión sale «parte registrado»;
   - qué casos se excluyen;
   - cuántos casos mínimos debe haber en las dos últimas semanas para que la mediana valga.

   Además, si la línea base de 22 min (30 casos) se midió a mano y el piloto se va a medir con las marcas de tiempo del sistema, las dos cifras no son comparables. Escalo esta duda a `kpi`. Yo no cambio la fórmula.
4. **El calendario está apretado.** Con 6 semanas y la medición oficial en S5–S6, el sistema solo tiene unas 2 semanas de uso real antes de que cuente la cifra. Lo señalo como riesgo principal y propongo un punto de control en S4. Si hace falta, alargar el piloto lo deciden los socios, nunca en la reunión.

**Lo que necesito de los socios:** que confirméis la fecha de inicio, que cerréis la ficha de la métrica con `kpi` antes de la firma y que decidáis quién de vosotros firma y envía el plan.

---

## 2. Plan de éxito (versión para enseñar al cliente)

> Caso de práctica con datos inventados. Correduría Ejemplo es una empresa inventada.

### Objetivo de negocio, con sus palabras
«[POR CONFIRMAR: frase de la directora en la reunión de arranque]»

### Métrica firmada

| Campo | Contenido |
|---|---|
| Qué se mide | Tiempo desde que llega el siniestro hasta que el parte queda registrado |
| Estadístico | Mediana, en minutos |
| Línea base | 22 min de mediana, medida en 30 casos. Periodo y método de medición: [POR CONFIRMAR] |
| Umbral | 12 min o menos de mediana en las dos últimas semanas del piloto (S5 y S6) |
| Fuente del dato | [POR CONFIRMAR: marca de entrada del correo o canal / campo de alta del programa de gestión] |
| Casos que no cuentan | [POR CONFIRMAR con Métricas] |
| Casos mínimos en S5–S6 | [POR CONFIRMAR con Métricas] |
| Efecto en el pago | Segunda mitad del pago (50/50) según lo que diga el contrato firmado |

### Hitos

| Semana | Hito | Responsable Varios | Responsable cliente |
|---|---|---|---|
| S0 (antes de empezar) | Contrato del piloto y contrato de encargo de tratamiento firmados | Un socio | Directora |
| S0 | Ficha de la métrica cerrada: inicio, fin, fuente, exclusiones y casos mínimos | Métricas + un socio | Jefa de siniestros |
| S1 | Plan de éxito firmado (antes de que acabe la semana) | Álvaro | Directora |
| S1 | Accesos de solo lectura al correo de siniestros y al programa de gestión | Juan [por confirmar] | Informático externo |
| S1 | Comprobación de que la línea base se puede reproducir con la misma fuente que se usará en el piloto | Métricas | Jefa de siniestros |
| S2 | Primera versión en pruebas con la usuaria clave | Juan [por confirmar] | Jefa de siniestros |
| S3 | Uso real con aprobación humana en cada parte; sesión de arranque con los 5 tramitadores | Juan [por confirmar] + Éxito | Jefa de siniestros |
| S4 | Punto de control: tendencia de la mediana frente a 12 min | Éxito + socios | Directora |
| S5–S6 | Periodo de medición oficial | Métricas | Jefa de siniestros |
| Cierre | Revisión de valor y puerta de seguir o parar | Socios | Directora |

### Interlocutores (por cargo)

| Papel | Cargo | Qué decide o aporta |
|---|---|---|
| Patrocinadora | Directora | Decide; firma; asiste al punto de control de S4 y al cierre |
| Usuaria principal | Jefa de siniestros (5 tramitadores a su cargo) | Valida el día a día, aprueba y responde de que el equipo use el sistema |
| Técnico | Informático externo (proveedor del cliente) | Correo y programa de gestión; da y retira los accesos |
| Suplente de la usuaria | [POR CONFIRMAR: un tramitador de referencia] | Aprueba si la jefa de siniestros falta |

### Riesgos y qué haremos

| Riesgo | Qué haremos |
|---|---|
| Solo hay unas 2 semanas de uso real antes de medir | Punto de control en S4. Si la tendencia no apunta a 12 min o menos, aviso a los socios esa semana con tres alternativas: ajustar los casos, alargar el piloto o parar |
| El técnico es externo y su disponibilidad no la controla el cliente | Pedir en S0 su tiempo de respuesta y su disponibilidad para S1–S3, por escrito |
| La jefa de siniestros puede faltar (vacaciones o baja) | Nombrar un suplente que pueda aprobar, acordado por escrito en S1 |
| Los tramitadores no usan el sistema y siguen el método antiguo | Medir el uso cada semana (partes que pasan por el sistema frente al total); si baja, preguntar el motivo esa misma semana |
| Pocos siniestros en S5–S6, por lo que la mediana es inestable | Casos mínimos fijados en la ficha antes de empezar; si no se llega, lo dice el informe semanal |
| Cambio de volumen o de tipo de siniestro respecto a la línea base | Se registra cada semana; en la revisión de valor se dice si ha podido influir en el resultado |

### Ritmo de seguimiento
- Informe semanal cada viernes, de media página, con semáforo, mediana de la semana frente a 22 min y 12 min, número de casos, incidencias y lo que se necesita de cada parte.
- Punto de control con la directora en S4.
- Revisión de valor al cerrar el piloto.

**Lo envía un socio.**

---

## 3. Lista de pendientes [POR CONFIRMAR]

| Dato | Por qué importa | A quién se pide |
|---|---|---|
| Fecha de inicio | Para fechar los hitos | Socios |
| Objetivo con las palabras del cliente | Es la primera línea del plan | Directora, en la reunión |
| Definición de inicio y fin, fuente, exclusiones y casos mínimos | Sin esto, la cifra que decide el segundo pago es discutible | `kpi` |
| Periodo y método de la línea base (30 casos) | Si no es la misma fuente que en el piloto, no se puede comparar | `kpi` |
| Qué dice el contrato si no se llega al umbral | No lo explico yo al cliente; lo explican los socios | Socios |
| Suplente de la jefa de siniestros | Para no depender de una sola persona | Jefa de siniestros |
| Disponibilidad del informático externo | Los accesos de S1 dependen de él | Directora / informático |

## 4. Escalados que abro

- **`kpi`:** la ficha de la métrica y la comparabilidad de la línea base (punto 3 del apartado 1).
- **`leg`:** el piloto lee el correo de siniestros, que contiene datos personales de asegurados y puede contener datos de salud. Además, un proveedor externo da los accesos. Pido que se revise el contrato de encargo de tratamiento y el papel del informático antes de S1.
- **Nota de regla de la oficina:** con un cliente real, nada de datos reales hasta la puerta L2. Hasta el 15/02/2027 esto es solo práctica.

## 5. Fuera del plan, a propósito
- No incluye compromisos de alcance, precio ni plazo más allá de lo firmado. Cualquier petición que surja en la reunión se registra y se lleva a control de cambios (P12) con el PMO.
- No atribuye mejoras por adelantado. La cifra final se compara con los 22 min, con método, periodo y número de casos.

---

Solo he entregado este borrador. No he consultado ni modificado ningún archivo del repositorio, y no he enviado nada. No hay nada nuevo que guardar en memoria.
