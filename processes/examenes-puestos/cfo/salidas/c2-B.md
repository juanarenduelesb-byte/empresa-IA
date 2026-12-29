# Coste por caso de la demo y presupuesto de modelo

**Para:** Juan · **De:** CFO (borrador) · **Datos:** todos inventados, de la demo con 20 casos de prueba.

## Conclusión

1. **El modelo cuesta 0,405 € por caso.** Con 600 siniestros al mes son **243 €/mes**, el 61 % de los 400 € de presupuesto. Sobran 157 €.
2. **El margen es menor de lo que parece.** En el escenario prudente (+50 % de tokens) llegamos a 364,50 €/mes, el 91 % del presupuesto. Si además el volumen sube un 30 %, nos pasamos (473,85 €).
3. **La revisión humana cuesta casi cuatro veces más que el modelo.** Con 600 casos son unos 900 €/mes, frente a 243 € de modelo. Ese coste queda fuera de los 400 € y es el que hay que vigilar.

**Decisión que necesito de los socios:** si aceptamos los 400 € con un margen ajustado en el escenario prudente, o si medimos primero con más casos antes de comprometer la cifra (recomendación abajo).

---

## 1. Hechos (datos de la demo, inventados)

| Dato | Valor |
|---|---|
| Casos procesados | 20 |
| Tokens de entrada | 1.200.000 |
| Tokens de salida | 300.000 |
| Precio de entrada (supuesto) | 3 € por millón |
| Precio de salida (supuesto) | 15 € por millón |
| Casos que pasaron a revisión humana | 6 de 20 (30 %) |
| Tiempo de revisión | unos 5 min por caso |
| Coste interno de una hora de persona (supuesto de los socios) | 60 €/h |
| Presupuesto de modelo | 400 €/mes |

## 2. Cálculo

**Modelo, para los 20 casos**
- Entrada: 1,2 M × 3 € = 3,60 €
- Salida: 0,3 M × 15 € = 4,50 €
- **Total: 8,10 €, es decir, 0,405 € por caso**

La salida es el 56 % del coste aunque solo supone el 20 % de los tokens. Recortar la longitud de las respuestas rinde más que recortar la entrada.

**Revisión humana, para los 20 casos**
- 6 casos × 5 min = 30 min = 0,5 h × 60 € = 30 €
- **Por caso, de media: 1,50 €.** Cada caso revisado cuesta 5 €.

**Coste total por caso: 1,905 €** (0,405 € de modelo + 1,50 € de revisión)

**Con 600 siniestros al mes**

| Concepto | Cálculo | €/mes |
|---|---|---|
| Modelo | 600 × 0,405 € | **243,00** |
| Revisión humana | 600 × 30 % = 180 casos × 5 min = 15 h × 60 € | **900,00** |
| **Total** | | **1.143,00** |

**Límites del presupuesto de modelo**
- Coste máximo por caso con 600 casos: 400 / 600 = **0,667 €**. El coste medido puede subir hasta un 64 % antes de que nos pasemos.
- Volumen máximo al coste medido: 400 / 0,405 = **987 casos al mes**.

## 3. Escenarios del coste de modelo

Los porcentajes de desviación son **hipótesis mías** para medir la sensibilidad. No son datos.

| Escenario | Supuesto | Casos/mes | €/caso | €/mes | % de los 400 € |
|---|---|---|---|---|---|
| Favorable | Tokens como en la demo | 600 | 0,405 | 243,00 | 61 % |
| **Prudente** | +50 % de tokens por caso | 600 | 0,6075 | **364,50** | **91 %** |
| Adverso | +50 % de tokens y +30 % de volumen | 780 | 0,6075 | 473,85 | 118 % |

**Por qué el prudente lleva +50 % de tokens.** Los 20 casos son inventados y probablemente más limpios que los reales: menos documentos adjuntos, textos más cortos y sin reintentos. Es una hipótesis. Hay que confirmarla con más casos.

**Por qué el adverso lleva +30 % de volumen.** Los siniestros pueden concentrarse en algunos meses. No tengo dato de estacionalidad: [POR CONFIRMAR].

**Decido con el prudente:** cabemos, pero con solo 35,50 € de margen.

## 4. Lo que la muestra no permite afirmar

- **20 casos son pocos.** La tasa de revisión del 30 % (6 de 20) tiene un intervalo de confianza del 95 % de aproximadamente **15 % a 52 %**. Según dónde caiga, la revisión con 600 casos costaría entre **unos 450 € y 1.560 € al mes**.
- **No sé si los 1,5 M de tokens lo incluyen todo:** instrucciones del sistema, reintentos, llamadas de validación y pruebas. [POR CONFIRMAR]
- **Los precios por millón son supuestos.** Hay que confirmar la tarifa real del proveedor y del modelo elegido, y si factura en dólares, el tipo de cambio que aplicamos. [POR CONFIRMAR]
- **No sé quién hace la revisión,** si el personal del cliente o Varios. Esto decide si los 900 €/mes son coste nuestro, y por tanto cambia el precio de Operar. [POR CONFIRMAR]

## 5. Propuesta

1. **Aceptar provisionalmente que 400 €/mes de modelo bastan para 600 casos**, con la condición de medir antes de comprometer la cifra con un cliente.
2. **Ampliar la prueba a 100 casos inventados o más,** con documentos de tamaño y complejidad más realistas, y registrar los tokens por caso, no solo el total. Así se estrecha la incertidumbre del coste y de la tasa de revisión.
3. **Poner una alerta de gasto al llegar a 300 €/mes** (75 % del presupuesto) y un control del coste por caso con umbral de 0,60 €.
4. **Modelar la cuota de Operar sobre el coste total de 1,905 €/caso,** no sobre 0,405 €. Si la revisión la hace Varios, el coste dominante es el humano.
5. **Palanca principal: la tasa de revisión.** Bajarla del 30 % al 20 % ahorra 300 €/mes con 600 casos, más que todo el margen que queda en el presupuesto de modelo.

## Preguntas para los socios antes de seguir

1. ¿Los 400 € cubren solo el modelo, o también la infraestructura y otros servicios de IA?
2. ¿Quién hace la revisión humana en el servicio real, el cliente o Varios?
3. ¿El consumo de la demo incluye reintentos e instrucciones del sistema?

*Borrador del puesto CFO. Las cifras salen de datos inventados de la demo y de supuestos de los socios. No sirven para presupuestar a un cliente hasta que se validen con datos reales a partir de la puerta L2.*
