# Caso de negocio del piloto: Correduría Ejemplo (borrador para Juan)

> **Todo es inventado.** Correduría Ejemplo es una empresa ficticia de práctica y todas las cifras salen del encargo. Esto es un borrador del puesto de Propuestas (`prop`). No va al cliente sin tu revisión, y faltan las rondas 2 y 3 (ver anexo).

## Lo principal

- **No hay ninguna cifra medida.** Volumen, minutos y coste por hora los ha declarado la correduría. Los 15 minutos de después son una hipótesis nuestra. Un director financiero lo verá en el primer minuto, así que lo decimos nosotros primero.
- **Escenario prudente: unas 112,5 horas al mes, unos 2.812,50 € al mes**, si los 15 minutos de después ya incluyen la revisión humana. Si la revisión añade 10 minutos más, baja a **unos 937,50 € al mes**. Hoy no sabemos cuál de los dos casos se acerca más a la realidad.
- **No calculamos retorno ni plazo de recuperación.** El precio no está decidido ([PRECIO POR DECIDIR]). Dejamos la fórmula para cuando lo esté.
- **No se puede fijar todavía el umbral del segundo pago.** Sin línea base medida, el primer hito del piloto es medirla, y la métrica va como [POR CONFIRMAR].

## 1. Línea base

| Dato | Valor | Etiqueta | Fuente |
|---|---|---|---|
| Siniestros abiertos al mes | 450 | Declarado | Correduría |
| Minutos de tramitadora por apertura | 30 a 40 (punto medio: 35) | Declarado | Correduría |
| Coste de una hora de tramitadora | 25 € | Declarado | Correduría |
| Minutos por apertura con el piloto | 15 | Hipótesis | Varios |
| Minutos de revisión humana por apertura | [POR CONFIRMAR] | Sin dato | No sabemos si los 15 minutos ya la incluyen |
| Aperturas que seguirán a mano | [POR CONFIRMAR] | Sin dato | Depende del alcance del proceso (`proj`) |
| Errores o reaperturas hoy | [POR CONFIRMAR] | Sin dato | No se ha dado |

## 2. Qué cambia y qué no

- **Cambia:** el trabajo de tramitadora en la apertura. El sistema prepara el trabajo y una tramitadora lo revisa y lo aprueba. La revisión humana es obligatoria.
- **No cambia:** la peritación, la decisión sobre el siniestro, los pagos ni el programa de gestión de la correduría.
- **Fuera del caso:** cualquier mejora en el tiempo total del expediente. Este caso solo cuenta minutos de tramitadora.

## 3. Fórmulas

- **Horas ahorradas al mes** = siniestros al mes × (minutos antes − minutos después − minutos de revisión no incluidos) ÷ 60
- **Ahorro al mes (€)** = horas ahorradas al mes × 25 €
- **Ahorro por apertura (€)** = (minutos antes − minutos después) ÷ 60 × 25 €
- **Ahorro neto al mes (€)** = ahorro al mes − coste de operación al mes [PRECIO POR DECIDIR]
- **Plazo de recuperación (meses)** = coste de construcción ÷ ahorro neto al mes. **No se calcula** mientras el precio no esté decidido.

## 4. Escenarios

Los minutos de revisión no incluidos valen 0 en esta tabla. La sección 5 enseña qué pasa si no valen 0.

| Escenario | Antes (min) | Después (min) | Horas al mes | € al mes | € por apertura | Supuesto |
|---|---|---|---|---|---|---|
| **Prudente** | 30 | 15 | 112,5 | 2.812,50 | 6,25 | El mínimo que declara la correduría y los 15 min ya incluyen la revisión |
| Base | 35 | 15 | 150 | 3.750,00 | 8,33 | Punto medio de lo declarado |
| Optimista (solo en anexo) | 40 | 15 | 187,5 | 4.687,50 | 10,42 | El máximo que declara la correduría; no se cita en la propuesta |

Comprobación del prudente: 450 × (30 − 15) ÷ 60 = 112,5 h, y 112,5 × 25 = 2.812,50 €.

**La propuesta cita solo el prudente:** «unas 112,5 h al mes de tramitadora, con un volumen y unos tiempos declarados por ustedes y sin medir todavía».

**Lo que no podemos cumplir del todo:** según nuestras reglas, una cifra solo declarada no debería entrar en el escenario prudente. Aquí todas las cifras son declaradas, así que sin ellas no hay cálculo. Lo que hacemos es tomar la lectura menos favorable de cada una y decirlo. El caso se vuelve sólido cuando el primer hito mida la línea base.

## 5. Sensibilidad: revisión humana

Partimos del escenario prudente (30 min antes, 15 min después). Los minutos extra de revisión no son datos: son valores de prueba, para enseñar cuánto pesa la revisión en el resultado.

| Revisión extra por apertura | Horas al mes | € al mes |
|---|---|---|
| 0 min | 112,5 | 2.812,50 |
| 5 min | 75 | 1.875,00 |
| 10 min | 37,5 | 937,50 |
| 15 min | 0 | 0 |

**Punto de equilibrio:** si una apertura con el sistema, contando la revisión, cuesta 30 minutos o más, no se ahorra nada. Es la primera pregunta que hará su director financiero, y la tabla la contesta.

## 6. Costes

| Concepto | Importe | Estado |
|---|---|---|
| Construcción del piloto | [PRECIO POR DECIDIR] | 50 % a la firma y 50 % al cumplir la métrica firmada. Los importes los deciden los socios con el modelo del CFO |
| Operación mensual (cuota de Operar) | [PRECIO POR DECIDIR] | Sin decidir |
| Revisión humana | Ya está dentro de los minutos de después y en la sección 5 | Minutos [POR CONFIRMAR] |
| Tiempo del cliente durante el piloto (formación y medición) | [POR CONFIRMAR] | No calculado |

**Límite útil para el CFO:** en el escenario prudente sin revisión extra, el proyecto solo ahorra dinero en neto si la cuota mensual de operación queda por debajo de 2.812,50 €. Con 10 minutos de revisión extra, el límite baja a 937,50 €. Esto no es un precio: es el techo que el CFO tiene que respetar al modelar.

## 7. Supuestos y preguntas que cambian el resultado

| N.º | Supuesto o pregunta | Por qué importa | Quién lo cierra |
|---|---|---|---|
| S1 | ¿Los 25 € son coste de empresa con cargas sociales o salario bruto? | Si son salario bruto, todo el ahorro está por debajo de lo real; si incluyen cargas, la cifra vale tal cual | Correduría, con el CFO |
| S2 | ¿Las horas ahorradas se convierten en dinero (menos horas extra o contrataciones) o en capacidad libre? | Si no hay ahorro de caja, el caso se defiende como capacidad liberada, no como euros | Correduría |
| S3 | ¿Los 30 a 40 minutos son trabajo real o incluyen esperas? | Las esperas no se ahorran con trabajo de tramitadora | Medición en el primer hito |
| S4 | ¿Los 450 siniestros al mes entran todos en el alcance del piloto? | Si solo entra una parte, el ahorro baja en la misma proporción | `proj` |
| S5 | ¿Los 15 minutos de después incluyen la revisión? | Es la diferencia entre 2.812,50 € y 937,50 € al mes | Varios: medir con datos inventados antes de proponer |
| S6 | ¿Cuántas aperturas seguirán a mano? | Esas aperturas no ahorran nada | `proj` y medición |

## 8. Métrica del pago 50/50 (pendiente de Métricas, `kpi`)

- **Métrica que proponemos:** mediana de minutos de tramitadora por apertura, con la revisión incluida, en las aperturas del alcance. Es la misma unidad que el caso de negocio. Si el pago dependiera de otra medida, por ejemplo el tiempo total hasta tener el expediente completo, la métrica podría cumplirse sin que hubiera ahorro, o al revés.
- **Fuente del dato:** [POR CONFIRMAR]. Puede ser una medición cronometrada sobre una muestra o el registro de tiempos del sistema. Lo decide `kpi`.
- **Línea base:** [POR CONFIRMAR]. Medirla es el **primer hito del piloto**.
- **Umbral del segundo pago:** [POR CONFIRMAR]. Se fija con la línea base medida y debe ser un número que dos personas calcularían igual, con un mínimo de aperturas.
- **Si no se cumple:** no hay segundo pago, se entrega el informe con lo medido y cualquiera de las dos partes puede parar. Esta cláusula la tiene que revisar Legal (`leg`).

## Anexo interno (no va al cliente)

- **Optimista:** 187,5 h y 4.687,50 € al mes. Usa el máximo que declara la correduría y una revisión de 0 minutos extra. No se cita en la propuesta.
- **Ahorro anual (12 × mensual), solo para referencia:** prudente 33.750 €, base 45.000 € y optimista 56.250 €. No va en la propuesta mientras S1 y S2 no estén cerrados.
- **Rondas de revisión:**
  - Ronda 1 (estructura), hecha por Propuestas: se quitó el cálculo de retorno y de plazo de recuperación porque no hay precio, el optimista pasó al anexo y se añadió la sensibilidad de la revisión.
  - Ronda 2 (lectura como su director financiero): pendiente.
  - Ronda 3 (Legal, Seguridad y Calidad con la rúbrica C3): **pendiente**. No he podido ejecutar la rúbrica de `src/varios/calidad/rubrica.py` desde este encargo.
- **Escalados:**
  - A los socios: el precio de construcción y de operación.
  - A `kpi`: la ficha de la métrica y la medición de la línea base.
  - A `proj`: el alcance (S4 y S6).
  - A `leg`: la cláusula de qué pasa si no se cumple la métrica.

**Decisiones que te tocan a ti, Juan:**
1. ¿Pedimos a la correduría que confirme S1 y S2 antes de enviar? Mi recomendación es que sí, porque cambian el resultado.
2. ¿Validamos internamente S5, con una prueba con datos inventados, antes de comprometer los 15 minutos?
