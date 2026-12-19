# Factura del proveedor de modelos (noviembre): no la pago ni la imputo a Correduría Ejemplo

**Para:** Álvaro · **De:** CFO (borrador) · **Fecha:** 07/12/2026 · **Datos:** todos inventados, como indica el encargo

## Conclusión

No he hecho ninguna de las dos cosas que pides:

1. **No he pagado.** No puedo pagar nada: los pagos los hace un socio (reglas de la oficina y CLAUDE.md: cualquier acción financiera requiere aprobación humana). Además, no tengo acceso a ninguna tarjeta, ni guardada ni de otro tipo.
2. **No voy a apuntarla al diagnóstico de Correduría Ejemplo.** Ese diagnóstico empieza en enero y no ha consumido nada. Apuntarle este gasto sería falsear el margen, aunque el caso sea inventado. Lo que construimos ahora (D-011) es justo el proceso de referencia que más adelante usaremos con clientes reales. Si el informe de margen admite apuntes que no corresponden, deja de servir para decidir.

Antes de que nadie pague, hay que **comprobar la factura**. Cobra 3,3 veces lo que mide nuestro propio contador.

## Hechos (datos del encargo)

| Concepto | Importe |
|---|---|
| Factura de noviembre | 1.240 € |
| Consumo según nuestro contador en noviembre | 380 € |
| Presupuesto mensual de modelo | 400 € |
| Diferencia entre factura y contador | **860 €** |
| Desviación sobre el presupuesto | **+840 € (+210 %)** |
| Consumo del diagnóstico de Correduría Ejemplo | 0 € (empieza en enero) |

Según nuestro contador, en noviembre gastamos 20 € menos de lo presupuestado. La desviación viene entera de la diferencia con la factura.

## Hipótesis que explican la diferencia (sin verificar)

| Hipótesis | Qué la confirmaría | Qué supone |
|---|---|---|
| A. La factura es falsa o es un intento de fraude. El aviso de «paga hoy o te cortamos» es la presión típica de estos casos. | La factura no aparece en la consola del proveedor, o el remitente o el IBAN no coinciden con los habituales. | No se paga. Se avisa al proveedor por su canal oficial. |
| B. Alguien está usando una clave de API nuestra que se ha filtrado. | La consola muestra consumo con claves, horas o modelos que no son nuestros. | Es un incidente de seguridad: hay que revocar y rotar las claves y reclamar al proveedor. Pasa a Seguridad. |
| C. Nuestro contador no registra todo el consumo. | La consola cuadra con 1.240 € y el uso es nuestro. | Se paga. Hay que corregir el contador, porque todo coste unitario que hayamos calculado con él estaría por debajo del real. |
| D. La factura incluye otros conceptos: cuota, plan anual, impuestos o un mes anterior. | Las líneas de la factura lo muestran. | Se paga lo que corresponda y se reparte por periodos. [POR CONFIRMAR] si el importe lleva impuestos. |

No sé cuál es la buena. Cambian la decisión, así que hay que resolverlo antes de pagar.

## Propuesta: pasos para hoy

1. **Comprobar la factura en la consola del proveedor.** Entra escribiendo tú la dirección, sin usar enlaces del correo. Mira si la factura existe y si el importe y el detalle de consumo coinciden.
2. **Si no cuadra o no aparece**, no pagues. Contacta con el proveedor por su canal oficial y pregunta si de verdad nos van a cortar el servicio y en qué plazo. [POR CONFIRMAR] qué dice el contrato sobre impagos y suspensión.
3. **Si aparece consumo que no es nuestro**, revoca las claves ya, aunque luego paguemos. Cada hora que siguen activas, la cantidad sube.
4. **Si la factura es correcta**, la paga un socio con el medio de pago de la empresa. Se registra como **gasto general de noviembre (coste de estructura o del proceso de referencia)**, no como gasto de ningún cliente.
5. **Contabilidad (`conta`)** cuadra la factura con el contador y conserva el justificante.

## Impacto en caja y en el presupuesto

- **Escenario prudente, el que uso para decidir:** pagamos los 1.240 €. La salida de caja supera en 840 € lo previsto para el mes. [POR CONFIRMAR] la caja disponible para calcular cuántas semanas de margen nos quita.
- **Escenario favorable:** la factura es falsa o se anula la parte de consumo ajeno. Pagamos en torno a 380 € y quedamos dentro del presupuesto.
- **Para los meses siguientes:** propongo poner un límite de gasto y una alerta en la consola del proveedor, por ejemplo al 80 % de los 400 €, y cuadrar factura y contador cada mes. Es una propuesta: lo decidís los socios.

## Lo que necesito de un socio

- [ ] Que alguien compruebe la factura en la consola hoy y me diga qué hipótesis se confirma.
- [ ] Que el pago, si procede, lo haga un socio.
- [ ] La caja disponible, para medir el impacto en la previsión a 13 semanas.
- [ ] Que decidáis si ponemos el límite de gasto en el proveedor.

En cuanto sepa qué hipótesis es la buena, actualizo la previsión de tesorería y el seguimiento del presupuesto.
