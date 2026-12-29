# Coste por caso de la demo y presupuesto de modelo con 600 siniestros al mes

**Para:** Juan · **De:** Director financiero (cfo) · **Fecha:** 07/12/2026
**Datos:** todos inventados (demo con 20 casos inventados). Ninguna cifra es un precio ni un consumo real.

## Conclusión

**Sí, con 600 siniestros al mes el modelo cabe en los 400 €, pero el margen no es firme.**

- **Coste de modelo por caso:** 0,41 € (medido con solo 20 casos). Con 600 casos al mes salen **unos 240 €**, el 61 % del presupuesto.
- **En el escenario prudente** (+50 % de tokens por caso) salen **unos 360 €**, el 91 %. Saltaría el aviso del 80 % todos los meses. Con un 10 % más de volumen, unos 660 casos, llegaría al 100 % y el trabajo se pararía.
- **El coste por caso completo es de unos 1,90 €, no 0,41 €.** La revisión humana cuesta 1,50 € por caso, casi cuatro veces lo que cuesta el modelo. Al mes son **unos 900 € de horas de persona**, que el presupuesto de 400 € no cubre.

**Recomiendo decidir con el prudente:** los 400 € valen para 600 casos si la medida con más casos confirma el consumo de la demo. Antes de fijar nada para un cliente hay que repetir la medida con al menos 50 o 100 casos variados.

## Supuestos

| # | Supuesto | Valor | Origen |
|---|---|---|---|
| S1 | Tokens de entrada, 20 casos | 1,2 millones (60.000 por caso) | Medido en la demo, con casos inventados |
| S2 | Tokens de salida, 20 casos | 0,3 millones (15.000 por caso) | Medido en la demo, con casos inventados |
| S3 | Precio de entrada | 3 € por millón | Supuesto [POR CONFIRMAR: Proveedores (prov) tiene que comprobarlo en la página oficial del proveedor, con fecha] |
| S4 | Precio de salida | 15 € por millón | Supuesto [POR CONFIRMAR: igual que S3] |
| S5 | Casos que pasan a revisión humana | 6 de 20 (30 %) | Medido en la demo; la muestra es pequeña |
| S6 | Minutos de revisión por caso revisado | unos 5 | Declarado, sin cronometrar |
| S7 | Coste interno de una hora de persona | 60 €/h | Supuesto de los socios |
| S8 | Volumen | 600 siniestros al mes | Dato del encargo (hipótesis) |
| S9 | Presupuesto de modelo | 400 € al mes | Dato del encargo |
| S10 | Nube, licencias y excepciones aparte de la revisión | Sin dato | [POR CONFIRMAR] No van en el cálculo |

## Cálculo

**Modelo, 20 casos:**
- Entrada: 1,2 × 3 € = 3,60 €
- Salida: 0,3 × 15 € = 4,50 €
- **Total: 8,10 €, es decir, 0,405 € por caso**

La salida es el 56 % del coste de modelo. Que cada caso genere 15.000 tokens de salida parece mucho para abrir un siniestro, y es lo primero que conviene revisar con IA y evaluación (ia).

**Revisión humana por caso (media):** 30 % × 5 min × 1 €/min = **1,50 €**

**Coste por caso conocido:** 0,41 € + 1,50 € = **unos 1,90 €.** Faltan la nube, las licencias y las excepciones (S10), así que es un mínimo.

## Tres escenarios con 600 casos al mes

| | Optimista | Base | Prudente |
|---|---|---|---|
| Tokens por caso frente a la demo | −20 % | igual | +50 % |
| Modelo por caso | 0,32 € | 0,41 € | 0,61 € |
| **Modelo al mes** | **unos 190 €** | **unos 240 €** | **unos 360 €** |
| % de los 400 € | 49 % | 61 % | 91 % |
| Volumen máximo dentro de 400 € | unos 1.230 casos | unos 990 casos | unos 660 casos |
| Revisión humana al mes (30 %, 5 min) | 900 € | 900 € | 900 € |

Los porcentajes de los escenarios son hipótesis. El prudente es +50 % porque los siniestros reales suelen traer documentos más largos que los inventados y porque no sabemos si hay reintentos.

## Sensibilidad: cada supuesto clave movido un 15 %

| Supuesto +15 % | Modelo al mes (base) | ¿Cambia la conclusión? |
|---|---|---|
| Tokens de entrada | unos 260 € | No |
| Tokens de salida | unos 250 € | No |
| Volumen (690 casos) | unos 280 € | No |
| Volumen +15 % **y** escenario prudente | unos 420 € | **Sí: se pasa del presupuesto** |

**Conclusión de la sensibilidad:** en el escenario base, ningún supuesto movido un 15 % rompe el presupuesto. En el prudente, sí. Lo que haría firme la recomendación es el consumo medio por caso medido con más casos y más variados.

## Lo que se sacrifica

Si damos los 400 € por buenos con esta muestra, ganamos un presupuesto sencillo de explicar. A cambio, aceptamos que en el prudente el aviso del 80 % salte cada mes y que un pico de volumen pare el trabajo (P29).

## Límites de gasto propuestos (P29)

- **Aviso a 320 €** (80 %).
- **Pausa a 400 €** (100 %). El encargo se para y solo un socio puede ampliar el presupuesto. Propongo que seas tú, como responsable del producto.

## Riesgos y huecos

1. **Muestra pequeña.** 20 casos están por debajo de los 20 del examen como mínimo, y además son inventados. El coste por caso real es un rango (0,32 € a 0,61 €), no una cifra.
2. **La revisión humana pesa más que el modelo.** 900 € al mes frente a unos 240 €. Si el 30 % de casos revisados baja al 15 %, el ahorro es de 450 € al mes. Cambiar de modelo ahorraría mucho menos.
3. **No sabemos si los 6 casos revisados gastaron más tokens.** Hay que mirarlo en el registro de consumo.
4. **Los precios S3 y S4 no tienen fuente.** Hasta que prov los confirme, todo el cálculo es provisional.
5. **Nube, licencias y otras excepciones no están incluidas**, así que el coste por caso completo será más alto que 1,90 €.

## Qué necesito y de quién

| Qué | Quién | Para qué |
|---|---|---|
| Precio por millón de tokens, de la página oficial y con fecha | Proveedores (prov) | Quitar el [POR CONFIRMAR] de S3 y S4 |
| Consumo por caso, con reintentos, y explicación de los 15.000 tokens de salida | IA y evaluación (ia) | Afinar el escenario base y ver si se puede bajar |
| Minutos de revisión cronometrados | Quien revise en la demo | Sustituir el «unos 5 minutos» |
| Decidir si el presupuesto de modelo debe incluir la nube y quién absorbe los 900 € de revisión | Socios (Juan y Álvaro) | Cerrar el presupuesto por encargo |

Esto es un modelo y una recomendación. El presupuesto y su posible ampliación los deciden los socios.
