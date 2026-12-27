# Normativa de Gestión

Lo que Gestión cita, copiado de los textos consolidados del BOE descargados y leídos el 24/12/2026 (GT0). Entre un párrafo y otro puede haber texto saltado. **Borrador sin revisión de asesor fiscal ni de abogado.** Lo que no está aquí no se ha leído y el programa no lo afirma.

- Reglamento de facturación, Real Decreto 1619/2012 ([BOE-A-2012-14696](https://www.boe.es/buscar/act.php?id=BOE-A-2012-14696)), última actualización publicada el 31/03/2026. Arts. 2, 4, 6, 7, 11 y 15.
- Ley 3/2004 de morosidad ([BOE-A-2004-21830](https://www.boe.es/buscar/act.php?id=BOE-A-2004-21830)), última actualización publicada el 01/10/2014. Arts. 2, 3, 4, 7 y 8.
- Reglamento del IRPF, Real Decreto 439/2007 ([BOE-A-2007-6820](https://www.boe.es/buscar/act.php?id=BOE-A-2007-6820)), última actualización publicada el 25/11/2026. Arts. 68, 76.1, 95 y 110.
- Reglamento del IVA, Real Decreto 1624/1992 ([BOE-A-1992-28925](https://www.boe.es/buscar/act.php?id=BOE-A-1992-28925)), última actualización publicada el 25/11/2026. Arts. 63 y 64.
- Libros registro del IRPF, Orden HAC/773/2019 ([BOE-A-2019-10487](https://www.boe.es/buscar/act.php?id=BOE-A-2019-10487)). Arts. 1 a 6.

## Hay que hacer factura, también por lo cobrado antes (RD 1619/2012, art. 2.1 y 2.2.a)

```text
También deberá expedirse factura y copia de esta por los pagos recibidos con anterioridad a la realización de las entregas de bienes o prestaciones de servicios por las que deba asimismo cumplirse esta obligación conforme al párrafo anterior, a excepción de las entregas de bienes exentas del Impuesto sobre el Valor Añadido por aplicación de lo dispuesto en el artículo 25 de la Ley del Impuesto.
a) Aquellas en las que el destinatario sea un empresario o profesional que actúe como tal, con independencia del régimen de tributación al que se encuentre acogido el empresario o profesional que realice la operación, así como cualesquiera otras en las que el destinatario así lo exija para el ejercicio de cualquier derecho de naturaleza tributaria.
```

**En el programa (GT1):** la factura sale del presupuesto aceptado. Una **señal** cobrada antes de hacer el trabajo pide su propia factura: desde el 25/12/2026 (E1), el programa la hace.

## Una señal: el IVA nace al cobrarla (Ley 37/1992, art. 75.Dos)

Copia de [concesionario/normativa.md](../../oficios/concesionario/normativa.md), leída en el BOE el 22/12/2026 ([BOE-A-1992-28740](https://www.boe.es/buscar/act.php?id=BOE-A-1992-28740), última actualización publicada el 25/11/2026). **El 25/12 se intentó volver a leer y el BOE no se dejó.**

```text
Dos. No obstante lo dispuesto en el apartado anterior, en las operaciones sujetas a gravamen que originen pagos anticipados anteriores a la realización del hecho imponible el impuesto se devengará en el momento del cobro total o parcial del precio por los importes efectivamente percibidos.
```

**En el programa (E1):** la factura de una señal solo se hace con el dinero ya recibido, por ese importe, y lleva el día en que llegó (RD 1619/2012, art. 6.1.i). La factura final lleva el trabajo entero y descuenta, por tipo de IVA, lo ya facturado.

**No leído, y el programa no lo afirma:** qué pasa con el IVA de una señal que se devuelve (Ley 37/1992, art. 80) y cuándo nace la obligación de retener sobre un anticipo (RD 439/2007, art. 78). El programa hace una rectificativa en el primer caso y aplica la retención que elija el autónomo en el segundo: las dos cosas van al asesor.

## Qué lleva la factura completa (art. 6.1 y 6.2)

```text
a) Número y, en su caso, serie. La numeración de las facturas dentro de cada serie será correlativa.
2.º Las rectificativas.
b) La fecha de su expedición.
c) Nombre y apellidos, razón o denominación social completa, tanto del obligado a expedir factura como del destinatario de las operaciones.
3.º Que se trate de operaciones que se entiendan realizadas en el territorio de aplicación del Impuesto y el empresario o profesional obligado a la expedición de la factura haya de considerarse establecido en dicho territorio.
e) Domicilio, tanto del obligado a expedir factura como del destinatario de las operaciones.
f) Descripción de las operaciones, consignándose todos los datos necesarios para la determinación de la base imponible del Impuesto, tal y como ésta se define por los artículos 78 y 79 de la Ley del Impuesto, correspondiente a aquéllas y su importe, incluyendo el precio unitario sin Impuesto de dichas operaciones, así como cualquier descuento o rebaja que no esté incluido en dicho precio unitario.
g) El tipo impositivo o tipos impositivos, en su caso, aplicados a las operaciones.
h) La cuota tributaria que, en su caso, se repercuta, que deberá consignarse por separado.
i) La fecha en que se hayan efectuado las operaciones que se documentan o en la que, en su caso, se haya recibido el pago anticipado, siempre que se trate de una fecha distinta a la de expedición de la factura.
j) En el supuesto de que la operación que se documenta en una factura esté exenta del Impuesto, una referencia a las disposiciones correspondientes de la Directiva 2006/112/CE, de 28 de noviembre, relativa al sistema común del Impuesto sobre el Valor Añadido, o a los preceptos correspondientes de la Ley del Impuesto o indicación de que la operación está exenta.
2. Deberá especificarse por separado la parte de base imponible correspondiente a cada una de las operaciones que se documenten en una misma factura en los siguientes casos:
a) Cuando se documenten operaciones que estén exentas del Impuesto sobre el Valor Añadido y otras en las que no se den dichas circunstancias.
c) Cuando se comprendan operaciones sujetas a diferentes tipos del Impuesto sobre el Valor Añadido.
```

**En el programa:** precio por unidad **sin IVA**, descuento a la vista, y base, tipo y cuota **por cada tipo**. La factura común guarda un solo tipo por factura: es lo primero que hay que resolver (ver el plan). Sin NIF y domicilio de los dos no se factura.

## Cuándo se hace (art. 11.1)

```text
1. Las facturas deberán ser expedidas en el momento de realizarse la operación.
No obstante, cuando el destinatario de la operación sea un empresario o profesional que actúe como tal, las facturas deberán expedirse antes del día 16 del mes siguiente a aquél en que se haya producido el devengo del Impuesto correspondiente a la citada operación.
```

**En el programa:** con un consumidor, la fecha es la del trabajo. Con una empresa, aviso antes del día 16 del mes siguiente. El programa pregunta cuándo se terminó el trabajo (art. 6.1.i); no lo supone.

## Corregir una factura (art. 15)

```text
1. Deberá expedirse una factura rectificativa en los casos en que la factura original no cumpla alguno de los requisitos que se establecen en los artículos 6 ó 7, sin perjuicio de lo establecido en el apartado 6 de este artículo.
3. La expedición de la factura rectificativa deberá efectuarse tan pronto como el obligado a expedirla tenga constancia de las circunstancias que, conforme a los apartados anteriores, obligan a su expedición, siempre que no hubiesen transcurrido cuatro años a partir del momento en que se devengó el Impuesto o, en su caso, se produjeron las circunstancias a que se refiere el artículo 80 de la Ley del Impuesto.
4. La rectificación se realizará mediante la emisión de una nueva factura en la que se haga constar los datos identificativos de la factura rectificada. Se podrá efectuar la rectificación de varias facturas en un único documento de rectificación, siempre que se identifiquen todas las facturas rectificadas. No obstante, cuando la modificación de la base imponible tenga su origen en la concesión de descuentos o bonificaciones por volumen de operaciones, así como en los demás casos en que así se autorice por el Departamento de Gestión Tributaria de la Agencia Estatal de Administración Tributaria, no será necesaria la identificación de las facturas, bastando la determinación del período a que se refieren.
6. Únicamente tendrán la consideración de facturas rectificativas las que se expidan por alguna de las causas previstas en los apartados 1 y 2.
No obstante, las facturas que se expidan en sustitución o canje de facturas simplificadas expedidas con anterioridad no tendrán la condición de rectificativas, siempre que las facturas simplificadas expedidas en su día cumpliesen los requisitos establecidos en el artículo 7.1.
```

**En el programa:** se reutiliza la rectificativa de la facturación común (serie R, importes en negativo). **Para el asesor:** la facturación común usa hoy una rectificativa para pasar un ticket de simplificada a completa, y el 15.6 dice que ese canje **no** es una rectificativa si el ticket cumplía el art. 7.1. No afecta a Gestión, que solo hace completas; sí a los demás programas.

## Retención de IRPF (RD 439/2007, arts. 76.1 y 95.1)

```text
1. Cuando los rendimientos sean contraprestación de una actividad profesional, se aplicará el tipo de retención del 15 por ciento sobre los ingresos íntegros satisfechos.
No obstante lo dispuesto en el párrafo anterior, en el caso de contribuyentes que inicien el ejercicio de actividades profesionales, el tipo de retención será del 7 por ciento en el período impositivo de inicio de actividades y en los dos siguientes, siempre y cuando no hubieran ejercido actividad profesional alguna en el año anterior a la fecha de inicio de las actividades
Para la aplicación del tipo de retención previsto en el párrafo anterior, los contribuyentes deberán comunicar al pagador de los rendimientos la concurrencia de dicha circunstancia, quedando obligado el pagador a conservar la comunicación debidamente firmada.
```

```text
1. Con carácter general, estarán obligados a retener o ingresar a cuenta, en cuanto satisfagan rentas sometidas a esta obligación:
a) Las personas jurídicas y demás entidades, incluidas las comunidades de propietarios y las entidades en régimen de atribución de rentas.
b) Los contribuyentes que ejerzan actividades económicas, cuando satisfagan rentas en el ejercicio de sus actividades.
```

**En el programa:** la elige el autónomo (sin retención, 7 o 15 %), va sobre la base y no cambia el total de la factura: cambia lo que se cobra. Solo se ofrece si el cliente es una empresa, un profesional o una comunidad de propietarios: un particular no retiene. El programa no decide si la actividad es profesional.

**Quien está en módulos (art. 95.6), y afecta a los oficios.** Quien está en módulos (estimación objetiva) y trabaja para una empresa lleva una retención del **1 %**. La lista del apartado incluye las instalaciones eléctricas (504.1), la fontanería (504.2 y 3), la albañilería (501.3), la carpintería (505.5) y la pintura (505.6). GT1 añade el 1 % a la factura y E2 (25/12/2026), al presupuesto; no se aplica si el autónomo comunica por escrito que está en estimación directa (art. 95.6.3.º).

## Cuándo hay que pagar (Ley 3/2004, arts. 3, 4, 7 y 8)

```text
1. Esta Ley será de aplicación a todos los pagos efectuados como contraprestación en las operaciones comerciales realizadas entre empresas, o entre empresas y la Administración, de conformidad con lo dispuesto en la Ley 30/2007, de 30 de octubre, de Contratos del Sector Público, así como las realizadas entre los contratistas principales y sus proveedores y subcontratistas.
a) Los pagos efectuados en las operaciones comerciales en las que intervengan consumidores.
```

```text
1. El plazo de pago que debe cumplir el deudor, si no hubiera fijado fecha o plazo de pago en el contrato, será de treinta días naturales después de la fecha de recepción de las mercancías o prestación de los servicios, incluso cuando hubiera recibido la factura o solicitud de pago equivalente con anterioridad.
3. Los plazos de pago indicados en los apartados anteriores podrán ser ampliados mediante pacto de las partes sin que, en ningún caso, se pueda acordar un plazo superior a 60 días naturales.
```

```text
1. Cuando el deudor incurra en mora, el acreedor tendrá derecho a cobrar del deudor una cantidad fija de 40 euros, que se añadirá en todo caso y sin necesidad de petición expresa a la deuda principal.
```

**En el programa (GT3):** entre empresas, el vencimiento propuesto es a 30 días del trabajo y no se admite más de 60. Con un consumidor la ley no se aplica: el plazo es el que ponga el autónomo. Los intereses del art. 7 y los 40 € del art. 8 **no se calculan ni se reclaman solos**.

## Libros para la gestoría (Orden HAC/773/2019, arts. 1 a 3 y 6; RD 439/2007, art. 68)

```text
a) El número de la factura expedida, y en su caso la serie, en el que se refleje el ingreso. Cuando no exista obligación de emitir factura, los ingresos se numerarán correlativamente, anotándose en el libro registro de ventas e ingresos el número que corresponda en cada caso.
b) La fecha de expedición de la factura y la fecha de realización de las operaciones, en caso de que sea distinta de la anterior.
c) El nombre y apellidos, razón social o denominación completa y número de identificación fiscal del destinatario.
d) Concepto. A estos efectos se reflejará, al menos, con el desglose de ingresos íntegros que conste en el último modelo del Impuesto sobre la Renta de las Personas Físicas aprobado al inicio del ejercicio al que corresponden los ingresos anotados en este libro registro.
e) Importe de la operación o, si la operación está sujeta al Impuesto sobre el Valor Añadido, la base imponible de las operaciones determinada conforme a los artículos 78 y 79 de la Ley 37/1992, de 28 de diciembre, del Impuesto sobre el Valor Añadido y, en su caso, el tipo impositivo aplicado y la cuota tributaria. Igualmente será válida la anotación de una misma factura en varios asientos correlativos cuando incluya operaciones que tributen a distintos tipos impositivos.
f) Si la operación está sujeta a retención o ingreso a cuenta del Impuesto sobre la Renta de las Personas Físicas, se consignará separadamente el tipo de retención aplicado a la operación y el importe retenido por el destinatario.
3. Igualmente, deberán anotarse por separado las facturas rectificativas a que se refiere el artículo 15 del Reglamento por el que se regulan las obligaciones de facturación, consignando el número de la factura expedida, fecha de expedición, la fecha de realización de las operaciones, en caso de que sea distinta de la anterior, la identificación del cliente, la base imponible, tipo impositivo y cuota.
```

```text
a) El número de la factura recibida, y en su caso la serie, en la que se refleje el gasto. Cuando no exista obligación de reflejar el gasto en factura los gastos se numerarán correlativamente, anotándose en el libro registro de compras y gastos el número de recepción que corresponda en cada caso.
b) La fecha de expedición de la factura u otro documento justificativo y la fecha de realización de las operaciones, en caso de que sea distinta de la anterior.
c) El nombre y apellidos, razón social o denominación completa y número de identificación fiscal del obligado a su expedición.
d) Concepto. A estos efectos se reflejará, al menos, con el desglose de gastos fiscalmente deducibles que conste en el último modelo del Impuesto sobre la Renta de las Personas Físicas aprobado al inicio del ejercicio al que corresponden los gastos anotados en este libro registro.
e) Si la operación está sujeta al Impuesto sobre el Valor Añadido, la base imponible de las operaciones, determinada conforme a los artículos 78 y 79 de la Ley 37/1992, de 28 de diciembre, del Impuesto sobre el Valor Añadido y, en su caso, el tipo impositivo aplicado y la cuota tributaria. Igualmente será válida la anotación de una misma factura en varios asientos correlativos cuando incluya operaciones que tributen a distintos tipos impositivos.
f) El importe que es considerado gasto a efectos del Impuesto sobre la Renta de las Personas Físicas.
g) Si la operación está sujeta a retención o ingreso a cuenta del Impuesto sobre la Renta de las Personas Físicas, se consignará separadamente el tipo de retención aplicado a la operación y el importe retenido al emisor de la factura.
```

**En el programa (GT2 y GT3):** estas son las columnas del CSV. Una factura con dos tipos de IVA sale en dos asientos seguidos, que la orden admite. Dos columnas **no las rellena el programa**: el concepto según el modelo del IRPF y el importe que es gasto a efectos del IRPF (art. 3.1.d y f). Van vacías y con ese aviso: las pone la gestoría. El **libro de bienes de inversión** (art. 4) y el de **provisiones y suplidos** (art. 6.3) no están en esta fase.

El Reglamento del IVA pide además numerar las facturas recibidas (art. 64.1): el programa pone el número de recepción.

## Pago fraccionado (RD 439/2007, art. 110)

Leído solo para saber qué haría falta: el 20 % del rendimiento neto del año hasta la fecha, menos retenciones, pagos anteriores y varias minoraciones. **No se calcula el modelo 130.** Lo que es gasto deducible, las amortizaciones y las minoraciones dependen de cada uno.

## Lo que contesta el asesor antes de venderlo

1. Qué sin IVA se admite y con qué texto. Hasta entonces, solo operaciones **exentas** con su artículo escrito; la inversión del sujeto pasivo y lo no sujeto se paran.
2. Si el programa explica bien cuándo va cada retención (15, 7 o 1 %), sin aconsejar.
3. Si el CSV con las columnas de la orden le sirve a una gestoría o prefiere el formato de la AEAT.
4. El canje de simplificadas del art. 15.6 (arriba).
5. Los modelos 303, 130 y 111: si algún día se enseñan, con qué límites.
6. La declaración responsable del productor y VERI\*FACTU ([01-por-donde-empezar](../../01-por-donde-empezar.md)).
7. La factura de una señal (E1): si se reparte bien entre varios tipos de IVA (en proporción a lo que queda de cada uno), si la retención va también sobre el anticipo, cómo se corrige una señal que se devuelve y qué se le da a una empresa que pide papel antes de pagarla.
8. Las cuotas que se repiten (E2): qué día cuenta para el IVA cuando se factura por adelantado o al acabar el periodo (el programa pone como fecha de la operación el primer día o el último, según se elija; **la regla de los servicios continuados de la Ley 37/1992, art. 75.Uno, no se ha leído**), y si el límite del efectivo de la Ley 7/2012 mira cada cuota o la suma de todas (hoy, cada cuota). **Para el abogado:** qué tiene que decir un presupuesto que se cobra cada mes a un consumidor sobre su duración y cómo se deja; el programa obliga a escribirlo en las condiciones, pero no redacta el texto.
