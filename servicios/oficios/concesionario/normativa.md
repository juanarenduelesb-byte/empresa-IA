# Normativa del Concesionario: IVA de los coches usados, factura, libro y garantía

Copia literal de lo que el programa usa. Lo que no está aquí no se ha leído y no está en el programa.

- **Fuentes (textos consolidados del BOE, descargados y leídos el 22/12/2026, tanda concesionario, K0):**
  - Ley 37/1992, del Impuesto sobre el Valor Añadido, [BOE-A-1992-28740](https://www.boe.es/buscar/act.php?id=BOE-A-1992-28740), «Última actualización, publicada el 25/11/2026». Leídos los arts. 75.Uno.1.º y Dos, 78.Uno y Dos.1.º, 82 y 135 a 139.
  - Reglamento del IVA, Real Decreto 1624/1992, [BOE-A-1992-28925](https://www.boe.es/buscar/act.php?id=BOE-A-1992-28925), «publicada el 25/11/2026». Leídos los arts. 50, 51, 62, 63.1 a 3 y 64.
  - Reglamento de facturación, Real Decreto 1619/2012, [BOE-A-2012-14696](https://www.boe.es/buscar/act.php?id=BOE-A-2012-14696), «publicada el 31/03/2026». Leídos los arts. 2.1, 4, 6 y 15.1 y 2.
  - Orden HAC/1177/2024 (VERI*FACTU), [BOE-A-2024-22138](https://www.boe.es/buscar/act.php?id=BOE-A-2024-22138), «publicada el 28/10/2024». Leída la lista L8A del anexo.
  - Ley de consumidores, Real Decreto Legislativo 1/2007, [BOE-A-2007-20555](https://www.boe.es/buscar/act.php?id=BOE-A-2007-20555), «publicada el 25/11/2026». Leídos los arts. 59, 114, 115 a 115 ter, 117 a 124 y 127.
  - Ley del ITP y AJD, Real Decreto Legislativo 1/1993, [BOE-A-1993-25359](https://www.boe.es/buscar/act.php?id=BOE-A-1993-25359), «publicada el 25/11/2026». Leído el art. 45.I.B).17.
  - Ley 7/2012, de lucha contra el fraude, [BOE-A-2012-13416](https://www.boe.es/buscar/act.php?id=BOE-A-2012-13416), «publicada el 10/03/2022». Leído el art. 7.Uno y Dos (K3).
  - DGT, [Notificación de venta](https://sede.dgt.gob.es/es/vehiculos/notificacion-de-venta/) (página de ayuda, no es norma; leída el 22/12/2026 en una copia sin fecha). Al entregar el coche a un compraventa: «El vehículo pasará a situación de baja temporal y será la empresa de compraventa la que quedará identificada como depositario del vehículo», «por lo que no podrá circular hasta que no se tramite su alta»; y «Si en el plazo de un año desde que realices la entrega, la empresa de compraventa no ha conseguido vender el vehículo, ésta deberá solicitar el cambio de titularidad para poner el vehículo a su nombre».
- **No leído:** la página de la DGT «Entrega de un vehículo a un compraventa» (no se dejó leer), el Reglamento General de Vehículos, la norma de la ITV, los documentos técnicos de VERI*FACTU para la clave 03, las consultas de la DGT de Hacienda sobre el REBU, las adquisiciones intracomunitarias e importaciones de coches, el impuesto de matriculación, el IGIC y la normativa autonómica de consumo. Nada de eso está en el programa.
- **Borrador sin revisión fiscal ni legal.** Las preguntas están en `docs/21-trabajo-nocturno.md`, pregunta 22.

## Ley 37/1992, art. 135 (cuándo se aplica el REBU)

```text
Artículo 135. Régimen especial de los bienes usados, objetos de arte, antigüedades y objetos de colección.
Uno. Los sujetos pasivos revendedores de bienes usados o de bienes muebles que tengan la consideración de objetos de arte, antigüedades u objetos de colección aplicarán el régimen especial regulado en este Capítulo a las siguientes entregas de bienes:
1.º Entregas de bienes usados, objetos de arte, antigüedades y objetos de colección adquiridos por el revendedor a:
a) Una persona que no tenga la condición de empresario o profesional.
b) Un empresario o profesional que se beneficie del régimen de franquicia del Impuesto en el Estado miembro de inicio de la expedición o transporte del bien, siempre que dicho bien tuviera para el referido empresario o profesional la consideración de bien de inversión.
c) Un empresario o profesional en virtud de una entrega exenta del Impuesto, por aplicación de lo dispuesto en el artículo 20, apartado uno, números 24º o 25º de esta Ley.
d) Otro sujeto pasivo revendedor que haya aplicado a su entrega el régimen especial de los bienes usados, objetos de arte, antigüedades y objetos de colección.
2.º Entregas de objetos de arte, antigüedades u objetos de colección que hayan sido importados por el propio sujeto pasivo revendedor.
3.º Entregas de objetos de arte adquiridos a empresarios o profesionales en virtud de las operaciones a las que haya sido de aplicación el tipo impositivo reducido establecido en el artículo 91, apartado uno, números 4 y 5, de esta Ley.
Dos. No obstante lo dispuesto en el apartado anterior, los sujetos pasivos revendedores podrán aplicar a cualquiera de las operaciones enumeradas en el mismo el régimen general del impuesto, en cuyo caso tendrán derecho a deducir las cuotas del impuesto soportadas o satisfechas en la adquisición o importación de los bienes objeto de reventa, con sujeción a las reglas establecidas en el Título VIII de esta Ley.
Tres. No será de aplicación el régimen especial regulado en este capítulo a las entregas de los medios de transporte nuevos definidos en el número 2.º del artículo 13 cuando dichas entregas se realicen en las condiciones previstas en el artículo 25, apartados uno, dos y tres de la presente Ley.
```

**Consecuencia para el programa:** el régimen de la venta depende de **cómo se compró** el coche. Comprado a un particular (a), exento (c) o a otro revendedor que aplicó el REBU (d): se puede vender en REBU, o en régimen general si el dueño quiere (Dos). Comprado con factura que desglosa el IVA: no está en la lista, así que va por el régimen general. El caso b) (empresario en franquicia con bien de inversión) lleva dos condiciones que el programa no puede ver: pide el papel y avisa.

## Ley 37/1992, art. 136.Uno.1.º y 5.º (qué es un bien usado y quién es revendedor)

```text
Uno. A los efectos de lo dispuesto en esta Ley se considerarán:
1.º Bienes usados, los bienes muebles corporales susceptibles de uso duradero que, habiendo sido utilizados con anterioridad por un tercero, sean susceptibles de nueva utilización para sus fines específicos.
No tienen la consideración de bienes usados:
a) Los materiales de recuperación, los envases, los embalajes, el oro, el platino y las piedras preciosas.
b) Los bienes que hayan sido utilizados, renovados o transformados por el propio sujeto pasivo transmitente o por su cuenta. A efectos de lo establecido en este capítulo se considerarán de renovación las operaciones que tengan por finalidad el mantenimiento de las características originales de los bienes cuando su coste exceda del precio de adquisición de los mismos.
[…]
5.º Revendedor de bienes, el empresario que realice con carácter habitual entregas de los bienes comprendidos en los números anteriores, que hubiesen sido adquiridos o importados para su posterior reventa.
También tiene la condición de revendedor el organizador de ventas en subasta pública de los bienes citados en el párrafo anterior, cuando actúe en nombre propio en virtud de un contrato de comisión de venta.
```

**Consecuencia (la que casi nadie mira):** si la puesta a punto cuesta **más que el precio de compra**, el coche deja de ser «bien usado» y no cabe el REBU; tampoco si el propio concesionario lo ha **utilizado** (coche de cortesía o de empresa). El programa lo comprueba con los gastos apuntados y con una casilla.

## Ley 37/1992, art. 137.Uno (la base es el margen, sin su IVA)

```text
Uno. La base imponible de las entregas de bienes a las que se aplique el régimen especial de los bienes usados, objetos de arte, antigüedades y objetos de colección estará constituida por el margen de beneficio de cada operación aplicado por el sujeto pasivo revendedor, minorado en la cuota del Impuesto sobre el Valor Añadido correspondiente a dicho margen.
A estos efectos, se considerará margen de beneficio la diferencia entre el precio de venta y el precio de compra del bien.
El precio de venta estará constituido por el importe total de la contraprestación de la transmisión, determinada de conformidad con lo establecido en los artículos 78 y 79 de esta Ley, más la cuota del Impuesto sobre el Valor Añadido que grave la operación.
El precio de compra estará constituido por el importe total de la contraprestación correspondiente a la adquisición del bien transmitido, determinada de acuerdo con lo dispuesto por los artículos 78, 79 y 82 de esta Ley, más el importe del Impuesto sobre el Valor Añadido que, en su caso, haya gravado la operación.
```

**La cuenta (hecho, sale del texto):** margen = precio de venta (IVA dentro) − precio de compra (IVA dentro); base = margen ÷ 1,21; cuota = margen − base, al tipo general. Transporte, taller y gestoría **no** restan del margen: son gastos aparte, con su IVA deducible por las reglas generales. **No lo dice el texto:** qué pasa con un margen negativo operación a operación (la regla de arrastrarlo, Dos.3.ª, es solo del margen global, que para coches pide autorización). El programa pone base cero y no compensa con otro coche (hipótesis, pregunta 22.a).

## Ley 37/1992, art. 138 (la cuota no se desglosa) y art. 139 (la de la compra no se deduce)

```text
Artículo 138. Repercusión del Impuesto.
En las facturas que documenten las operaciones a que resulte aplicable este régimen especial, los sujetos pasivos no podrán consignar separadamente la cuota repercutida, debiendo entenderse ésta comprendida en el precio total de la operación.
No serán deducibles las cuotas soportadas por los adquirentes de bienes usados, objetos de arte, antigüedades u objetos de colección que les hayan sido entregados por sujetos pasivos revendedores con aplicación del régimen especial regulado en este capítulo.
Artículo 139. Deducciones.
Los sujetos pasivos revendedores no podrán deducir las cuotas del Impuesto soportadas o satisfechas por la adquisición o importación de bienes que sean a su vez transmitidos por aquéllos en virtud de entregas sometidas a este régimen especial.
```

## Ley 37/1992, art. 78.Uno y Dos.1.º, primer párrafo (qué entra en el precio)

```text
Uno. La base imponible del impuesto estará constituida por el importe total de la contraprestación de las operaciones sujetas al mismo procedente del destinatario o de terceras personas.
Dos. En particular, se incluyen en el concepto de contraprestación:
1.º Los gastos de comisiones, portes y transporte, seguros, primas por prestaciones anticipadas y cualquier otro crédito efectivo a favor de quien realice la entrega o preste el servicio, derivado de la prestación principal o de las accesorias a la misma.
```

**Consecuencia (hipótesis, pregunta 22.b):** la comisión que cobra **el mismo** que vende el coche y en la misma operación es parte del precio de compra; la que factura otro por su servicio, con IVA desglosado, es un gasto. El programa pregunta cuál de las dos es.

## Ley 37/1992, art. 75.Dos (los pagos a cuenta devengan)

```text
Dos. No obstante lo dispuesto en el apartado anterior, en las operaciones sujetas a gravamen que originen pagos anticipados anteriores a la realización del hecho imponible el impuesto se devengará en el momento del cobro total o parcial del precio por los importes efectivamente percibidos.
Lo dispuesto en el párrafo anterior no será aplicable a las entregas de bienes comprendidas en el artículo 25 de esta Ley.
```

**Consecuencia:** una señal que es parte del precio devenga IVA al cobrarla. El programa la apunta y lo avisa, pero **no emite la factura del anticipo** (cómo se calcula en REBU lo dice el asesor, pregunta 22.c).

## Real Decreto 1624/1992 (Reglamento del IVA), art. 51.a) (libro registro del REBU)

```text
Además de las establecidas con carácter general, los sujetos pasivos que apliquen el régimen especial de los bienes usados, objetos de arte, antigüedades y objetos de colección deberán cumplir, respecto de las operaciones afectadas por el referido régimen especial, las siguientes obligaciones específicas:
a) Llevar un libro registro específico en el que se anotarán, de manera individualizada y con la debida separación, cada una de las adquisiciones, importaciones y entregas, realizadas por el sujeto pasivo, a las que resulte aplicable la determinación de la base imponible mediante el margen de beneficio de cada operación.
Dicho libro deberá reflejar los siguientes datos:
1.º Descripción del bien adquirido o importado.
2.º Número de factura, documento de compra o documento de importación de dicho bien.
3.º Precio de compra.
4.º Número de la factura expedido por el sujeto pasivo con ocasión de la transmisión de dicho bien.
5.º Precio de venta.
6.º Impuesto sobre el Valor Añadido correspondiente a la venta o, en su caso, indicación de la exención aplicada.
7.º Indicación, en su caso, de la aplicación del régimen general en la entrega de los bienes.
```

Siete datos por coche. El programa los saca de la compra y de la factura, y descarga el libro en CSV.

## Real Decreto 1619/2012, art. 2.1 (hay factura siempre, también de los anticipos)

```text
1. De acuerdo con el artículo 164.Uno.3.º de la Ley 37/1992, de 28 de diciembre, del Impuesto sobre el Valor Añadido, los empresarios o profesionales están obligados a expedir factura y copia de esta por las entregas de bienes y prestaciones de servicios que realicen en el desarrollo de su actividad, incluidas las no sujetas y las sujetas pero exentas del Impuesto, en los términos establecidos en este Reglamento y sin más excepciones que las previstas en él. Esta obligación incumbe asimismo a los empresarios o profesionales acogidos a los regímenes especiales del Impuesto sobre el Valor Añadido.
También deberá expedirse factura y copia de esta por los pagos recibidos con anterioridad a la realización de las entregas de bienes o prestaciones de servicios por las que deba asimismo cumplirse esta obligación conforme al párrafo anterior, a excepción de las entregas de bienes exentas del Impuesto sobre el Valor Añadido por aplicación de lo dispuesto en el artículo 25 de la Ley del Impuesto.
```

## Real Decreto 1619/2012, art. 6.1 (menciones), letras a) (primer párrafo), b) a h) y o)

```text
1. Toda factura y sus copias contendrán los datos o requisitos que se citan a continuación, sin perjuicio de los que puedan resultar obligatorios a otros efectos y de la posibilidad de incluir cualesquiera otras menciones:
a) Número y, en su caso, serie. La numeración de las facturas dentro de cada serie será correlativa.
[…]
b) La fecha de su expedición.
c) Nombre y apellidos, razón o denominación social completa, tanto del obligado a expedir factura como del destinatario de las operaciones.
d) Número de Identificación Fiscal atribuido por la Administración tributaria española o, en su caso, por la de otro Estado miembro de la Unión Europea, con el que ha realizado la operación el obligado a expedir la factura.
Asimismo, será obligatoria la consignación del Número de Identificación Fiscal del destinatario en los siguientes casos:
1.º Que se trate de una entrega de bienes destinados a otro Estado miembro que se encuentre exenta conforme al artículo 25 de la Ley del Impuesto.
2.º Que se trate de una operación cuyo destinatario sea el sujeto pasivo del Impuesto correspondiente a aquélla.
3.º Que se trate de operaciones que se entiendan realizadas en el territorio de aplicación del Impuesto y el empresario o profesional obligado a la expedición de la factura haya de considerarse establecido en dicho territorio.
e) Domicilio, tanto del obligado a expedir factura como del destinatario de las operaciones.
Cuando el obligado a expedir factura o el destinatario de las operaciones dispongan de varios lugares fijos de negocio, deberá indicarse la ubicación de la sede de actividad o establecimiento al que se refieran aquéllas en los casos en que dicha referencia sea relevante para la determinación del régimen de tributación correspondiente a las citadas operaciones.
f) Descripción de las operaciones, consignándose todos los datos necesarios para la determinación de la base imponible del Impuesto, tal y como ésta se define por los artículos 78 y 79 de la Ley del Impuesto, correspondiente a aquéllas y su importe, incluyendo el precio unitario sin Impuesto de dichas operaciones, así como cualquier descuento o rebaja que no esté incluido en dicho precio unitario.
g) El tipo impositivo o tipos impositivos, en su caso, aplicados a las operaciones.
h) La cuota tributaria que, en su caso, se repercuta, que deberá consignarse por separado.
[…]
o) En caso de aplicación del régimen especial de los bienes usados, objetos de arte, antigüedades y objetos de colección, la mención «régimen especial de los bienes usados», «régimen especial de los objetos de arte» o «régimen especial de las antigüedades y objetos de colección».
```

En REBU la factura lleva la mención **«régimen especial de los bienes usados»** y **no** consigna aparte la cuota (Ley 37/1992, art. 138, norma con rango de ley y especial para este régimen). El coche va siempre en **factura completa**: el límite de la simplificada es de 400 €, o de 3.000 € en ventas al por menor (art. 4.1 y 4.2.a, leídos); el programa no apura ese caso.

## Orden HAC/1177/2024, anexo, lista L8A (clave de régimen en VERI*FACTU), claves 01 a 03

```text
L8A
Valores
Descripción de la clave de régimen para desgloses donde el impuesto de aplicación es el IVA
01
Operación de régimen general.
02
Exportación.
03
Operaciones a las que se aplique el régimen especial de bienes usados, objetos de arte, antigüedades y objetos de colección.
```

La venta en REBU va con la clave **03**; la de régimen general, con la **01**. Qué importe va en la base y la cuota de un registro con clave 03 está en los documentos técnicos de la AEAT, **no leídos**: CO5 se queda en ◐.

## Real Decreto Legislativo 1/2007, art. 120.1 (plazo de garantía; segunda mano)

```text
1. En el caso de contrato de compraventa de bienes o de suministro de contenidos o servicios digitales suministrados en un acto único o en una serie de actos individuales, el empresario será responsable de las faltas de conformidad que existan en el momento de la entrega o del suministro y se manifiesten en un plazo de tres años desde la entrega en el caso de bienes o de dos años en el caso de contenidos o servicios digitales, sin perjuicio de lo dispuesto en el artículo 115 ter, apartado 2, letras a) y b).
En los bienes de segunda mano, el empresario y el consumidor o usuario podrán pactar un plazo menor al indicado en el párrafo anterior, que no podrá ser inferior a un año desde la entrega.
```

**Consecuencia:** a un **consumidor**, tres años desde la entrega salvo que se **pacte** menos, y nunca menos de **un año**. Sin pacto por escrito son tres. Entre empresas este título no se aplica (art. 59.1).

## Real Decreto Legislativo 1/2007, art. 121.1 (quién prueba el fallo)

```text
1. Salvo prueba en contrario, se presumirá que las faltas de conformidad que se manifiesten en los dos años siguientes a la entrega del bien o en el año siguiente al suministro del contenido o servicio digital suministrado en un acto único o en una serie de actos individuales, ya existían cuando el bien se entregó o el contenido o servicio digital se suministró, excepto cuando para los bienes esta presunción sea incompatible con su naturaleza o la índole de la falta de conformidad.
En los bienes de segunda mano, el empresario y el consumidor y usuario podrán pactar un plazo de presunción menor al indicado en el párrafo anterior, que no podrá ser inferior al período de responsabilidad pactado por la falta de conformidad, de acuerdo con lo previsto en el artículo 120.1.
```

## Real Decreto Legislativo 1/2007, art. 122 (la reparación para el plazo)

```text
Artículo 122. Suspensión del cómputo de plazos.
1. Las medidas correctoras para poner el bien o el contenido o servicio digital en conformidad suspenden el cómputo de los plazos a que se refieren los artículos 120 y 121.
2. El período de suspensión comenzará en el momento en que el consumidor o usuario ponga el bien o el contenido o servicio digital a disposición del empresario y concluirá en el momento en que se produzca la entrega del bien o el suministro del contenido o servicio digital, ya conforme, al consumidor o usuario.
3. Durante el año posterior a la entrega del bien o el suministro del contenido o servicio digital ya conforme, el empresario responderá de las faltas de conformidad que motivaron la puesta en conformidad, presumiéndose que se trata de la misma falta de conformidad cuando se reproduzcan los defectos del mismo origen que los inicialmente manifestados.
```

## Real Decreto Legislativo 1/2007, art. 115 ter.5 (defectos conocidos)

```text
5. No habrá lugar a responsabilidad por faltas de conformidad en el sentido de lo dispuesto en los apartados 1 o 2 cuando, en el momento de la celebración del contrato, el consumidor o usuario hubiese sido informado de manera específica de que una determinada característica de los bienes o de los contenidos o servicios digitales se apartaba de los requisitos objetivos de conformidad establecidos en los apartados 1 o 2 y el consumidor o usuario hubiese aceptado de forma expresa y por separado dicha divergencia.
```

**Consecuencia:** lo que el coche tiene mal se dice **antes de firmar** y el comprador lo acepta «de forma expresa y por separado». El programa lo pide como lista aparte del resto del contrato.

## Real Decreto Legislativo 1/2007, art. 123.1 (qué día cuenta como entrega)

```text
1. Salvo prueba en contrario, la entrega o el suministro se entienden hechos en el día que figure en la factura o tique de compra, o en el albarán de entrega correspondiente si este fuera posterior.
```

## Real Decreto Legislativo 1/1993 (Ley del ITP y AJD), art. 45.I.B).17 (exención para revender en un año)

```text
17. Las transmisiones de vehículos usados con motor mecánico para circular por carretera, cuando el adquirente sea un empresario dedicado habitualmente a la compraventa de los mismos y los adquiera para su reventa.
La exención se entenderá concedida con carácter provisional y para elevarse a definitiva deberá justificarse la venta del vehículo adquirido dentro del año siguiente a la fecha de su adquisición.
```

**Consecuencia:** quien compra a un particular para revender no paga ITP, pero la exención es **provisional**: hay que vender el coche en **un año** desde la compra. El programa cuenta ese año y avisa.

## Ley 7/2012, art. 7.Uno.1, 2 y 4 (límite de los pagos en efectivo)

```text
1. No podrán pagarse en efectivo las operaciones, en las que alguna de las partes intervinientes actúe en calidad de empresario o profesional, con un importe igual o superior a 1.000 euros o su contravalor en moneda extranjera.
No obstante, el citado importe será de 10.000 euros o su contravalor en moneda extranjera cuando el pagador sea una persona física que justifique que no tiene su domicilio fiscal en España y no actúe en calidad de empresario o profesional.
2. A efectos del cálculo de las cuantías señaladas en el apartado anterior, se sumarán los importes de todas las operaciones o pagos en que se haya podido fraccionar la entrega de bienes o la prestación de servicios.
[…]
4. A efectos de lo dispuesto en esta Ley, y respecto de las operaciones que no puedan pagarse en efectivo, los intervinientes en las operaciones deberán conservar los justificantes del pago, durante el plazo de cinco años desde la fecha del mismo, para acreditar que se efectuó a través de alguno de los medios de pago distintos al efectivo. Asimismo, están obligados a aportar estos justificantes a requerimiento de la Agencia Estatal de Administración Tributaria.
```

**Consecuencia:** una venta de 1.000 € o más no se cobra en efectivo, **ni la señal ni una parte**, porque los pagos fraccionados se suman. Multa del 25 % de lo pagado en efectivo, y responden los dos (apartado Dos.2, 4 y 5, leídos). El programa no deja apuntarlo, salvo a una persona física que justifique que no tiene su domicilio fiscal en España y por debajo de 10.000 €, con la justificación escrita. Al facturar vuelve a mirar el efectivo ya cobrado, porque el precio o el comprador pueden haber cambiado desde la señal; el límite de 10.000 € no se aplica si compra una empresa. **Criterio nuestro (pregunta 22.i):** si la venta se deshace, solo se devuelve en efectivo lo que entró en efectivo.
