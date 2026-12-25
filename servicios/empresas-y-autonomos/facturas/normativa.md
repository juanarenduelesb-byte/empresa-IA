# Lo leído para la factura electrónica

Formatos que lee `factura_electronica.py`, tomados de sus páginas oficiales el **25/12/2026** (E3, tanda de las 16:20). Aquí va la estructura que se usa, no una copia de los esquemas. Lo que no está aquí no se ha leído y el programa no lo afirma. Los libros y el gasto siguen lo de [gestion/normativa.md](../gestion/normativa.md).

## Facturae 3.2, 3.2.1 y 3.2.2

Fuente: [últimas versiones de Facturae](https://www.facturae.gob.es/formato/ultima-version) y sus esquemas [3.2.2](https://www.facturae.gob.es/content/dam/facturae/formato/versiones/Facturaev3_2_2.xml), [3.2.1](https://www.facturae.gob.es/content/dam/facturae/formato/versiones/Facturaev3_2_1.xml) y [3.2](https://www.facturae.gob.es/content/dam/facturae/formato/versiones/Facturaev3_2.xml).

| Qué | Dónde está | Qué hace el programa |
|---|---|---|
| Versión | Espacio de nombres de la raíz, distinto en cada una | Solo lee esas tres; de otra, lo dice |
| Hijos sin espacio de nombres | El esquema no declara `elementFormDefault`: por defecto, solo la raíz lo lleva | Los busca sin él |
| Quién la emite y a quién | `Parties/SellerParty` y `BuyerParty`: `LegalEntity/CorporateName` o `Individual` | Avisa si el NIF del cliente no es el del negocio |
| Número | `InvoiceSeriesCode` e `InvoiceNumber`, de hasta 20 cada uno | Serie, guion y número |
| Clase | `InvoiceClass`: OO original, OR rectificativa, OC recapitulativa; CO, CR y CC, sus copias | Avisa de rectificativas y copias |
| Impuestos | `TaxesOutputs/Tax`, con `TaxTypeCode`: 01 IVA, 02 IPSI, 03 IGIC, 04 IRPF, hasta el 29 | Copia el 01; de los demás, avisa |
| Recargo de equivalencia | `EquivalenceSurchargeAmount` | Avisa: el gasto no lo admite |
| Retención | `TaxesWithheld/Tax` | Copia una de IRPF sobre toda la base; de lo demás, avisa |
| Total | `InvoiceTotal` = base + impuestos − retenciones: **ya va sin la retención** | Comprueba que cuadra |
| Lo que se paga | `TotalExecutableAmount`: descuenta anticipos y garantías y suma suplidos | Si no es el total, avisa |
| Vencimientos | `PaymentDetails/Installment/InstallmentDueDate` | Pone el primero |
| Cesión del cobro | `FileHeader/FactoringAssignmentData` | Avisa: se paga a otro |
| Decimales | Hasta ocho en 3.2.1 y 3.2.2 | Redondea al céntimo |

## UBL 2.1, solo facturas

Fuente: espacios de nombres en [UBL 2.1](https://docs.oasis-open.org/ubl/os-UBL-2.1/UBL-2.1.html) (OASIS) y estructura en [Peppol BIS Billing 3.0](https://docs.peppol.eu/poacc/billing/3.0/syntax/ubl-invoice/tree/), edición de mayo de 2026, leída entera.

- Total con IVA, `LegalMonetaryTotal/TaxInclusiveAmount`; lo que se pide pagar, `PayableAmount`; lo ya pagado, `PrepaidAmount`.
- Desglose, `TaxTotal/TaxSubtotal`. Con dos monedas hay dos `TaxTotal` y solo uno lleva desglose.
- Esa estructura **no tiene sitio para una retención de IRPF**. Si el archivo trae `WithholdingTaxTotal`, el programa avisa y no la copia.

## No leído, y el programa no lo afirma

- Los códigos de tipo de factura que no son el 380 y los de categoría de IVA que no son «S»: avisa con el código, sin decir qué es.
- El abono de UBL (`CreditNote`): no entra, y se dice.
- La parte final de los esquemas 3.2 y 3.2.1 (tipos de impuestos y de medios de pago) se leyó solo en resumen; la de 3.2.2, al pie de la letra.
- **Nada valida contra el esquema ni comprueba la firma electrónica:** harían falta librerías que no están en el programa. La pantalla lo dice.
- **No se ha probado con una factura de verdad**, de ningún emisor: los archivos de prueba están escritos a mano desde estas fuentes.
