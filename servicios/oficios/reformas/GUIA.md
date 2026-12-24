# Guía rápida: Reformas

Perfil `reformas` del programa de [Clínicas y centros](../../clinicas-y-centros/programa/README.md) (D-051). Todo lo que sale en la demo es inventado: empresa, clientes, constructora, direcciones («Calle Inventada»), NIF (B00000…, «NIF-DEMO-…»), proveedores, subcontratas, números del REA y precios. El texto de la Ley del IVA, del Reglamento de facturación, de la Ley 32/2006 y del RD 1109/2007 que usa el programa está copiado del BOE en [normativa.md](normativa.md). Todo lo legal y fiscal es borrador para el abogado y el asesor (pregunta 19 de [docs/21](../../../docs/21-trabajo-nocturno.md)).

## Probarlo
```bash
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector reformas
```
En el Mac, «Probar programa de centros.command», opción 11. Abre http://127.0.0.1:8765/ y entra como Laura Méndez (dueña, PIN 2580), Sara Pons (oficina, PIN 3691) o un jefe de obra: Marta Ruiz (PIN 4826), Diego Soler (PIN 7395) o Irene Calvo (PIN 5162).

La demo es **Reformas Ejemplo (inventada)**: 48 clientes, 13 obras en todos los estados, un banco de 164 partidas con su descompuesto (una sin él, para ver el aviso), presupuestos con mediciones, certificaciones de los tres últimos meses, 27 partes con horas, fotos y firma, pedidos a proveedores, subcontratas y gastos.

## Qué mirar
1. **Hoy** (dueña u oficina):
   - **Obras abiertas por estado:** en obra, paradas, aceptadas, terminadas sin cerrar y en presupuesto. Tocar una abre su ficha.
   - **Partes de hoy:** los de hoy (abiertos o firmados), las obras en obra que todavía no tienen el de hoy (la cocina) y los abiertos de otros días (el de la promoción, que firma el encargado de la constructora el lunes).
   - **Certificaciones por emitir este mes:** la reforma integral (la última llegó a noviembre) y la promoción, con inversión del sujeto pasivo (dos certificaciones de diciembre, sin cuota).
   - **Obras con desvío**, de la que más dinero se desvía a la que menos (R11): el baño (la fontanería subcontratada no estaba presupuestada como subcontrata: 770 € de más) y la pintura (23,12 € de mano de obra). La reforma integral ya no sale: su pedido llevaba el total de cada línea como coste por unidad (F1 de la auditoría, arreglado en R11).
   - **Pendiente de cobrar:** las certificaciones sin cobrar, con los días que llevan; las del 10 % recuerdan cómo se cobran (Ley 37/1992, art. 91.Uno.2.10.º a, párrafo tercero).
   - **Caja de hoy:** la certificación de la oficina, cobrada hoy por transferencia.
   - El **jefe de obra** ve las obras y los partes, las suyas primero y marcadas, sin certificaciones, desvíos, cobros ni caja; de la agenda, solo sus visitas con el cliente y el teléfono (las de los demás, sin quién), y sin cumpleaños de clientes ni lista de espera (R11).
2. **Obras › Banco de precios** (dueña y oficina): partidas por capítulo con mano de obra, material, maquinaria y subcontrata; importar y exportar CSV.
3. **Una obra** (ficha): presupuesto por capítulos con mediciones y aceptación firmada; certificaciones a origen con su factura y su IVA; partes; pedidos; subcontratas; coste real.
4. **Los casos de la demo:**
   - **Reforma integral del piso** (vivienda de 1979): al 10 %, certificada en tres meses, una certificación cobrada por transferencia, otra con tarjeta y otra por cobrar; subcontrata eléctrica con REA y Libro en regla.
   - **Cocina con electrodomésticos:** vivienda particular de más de dos años, pero los muebles y los electrodomésticos pasan del 40 % de la base: **21 %** (art. 91.Uno.2.10.º c). Mira los tres requisitos en su certificación.
   - **Albañilería de una promoción de viviendas:** obra de otra constructora, que es la cliente. La empresa trabaja para el contratista principal en una construcción y lo comunicó él con su declaración firmada antes de empezar: sus certificaciones salen **sin cuota**, con su NIF y la mención «inversión del sujeto pasivo» (art. 84.Uno.2.º f; RD 1619/2012, art. 6.1.m). Trae dos (una cobrada) y en Gestión › Impuestos van aparte.
   - **Reforma de baño:** en obra, con desvío y el parte de hoy abierto. **Reforma de local comercial:** parada a la espera de la licencia; su subcontrata eléctrica sin REA ni Libro (avisos de la Ley 32/2006). **Reforma de oficina:** local al 21 %, terminada y cobrada entera. **Pintura del piso alquilado:** vivienda alquilada como habitual, al 10 %.
   - **Portal y escalera de la comunidad** (aceptada, empieza pronto), **Rehabilitación de la fachada** y **Baño de la planta baja** (presupuestos esperando respuesta), **Cambio de ventanas** (anulada) y **Alicatado de baños de una promoción** (cerrada).
5. **Gestión › Avisos:** certificaciones sin cobrar preparadas; nada sale solo.

6. **Presentar y firmar** (repaso del 22/12): al presentar se elige quién contrata y dónde firma. Si es un consumidor en su casa, el documento lleva su derecho a desistir y, al firmar, se le pregunta si quiere que se empiece ya. Si no lo pide, la ficha dice hasta qué día no empezar.
7. **Cobrar:** una obra de 1.000 € o más no ofrece efectivo (Ley 7/2012, art. 7.Uno).

## Antes de vender
- **Asesor fiscal:** las preguntas 19.a a 19.h de docs/21 (efectivo y Bizum al 10 %, el 40 % de materiales, el tipo en la factura con inversión, la fecha de operación de VERI*FACTU).
- **Abogado:** si una reforma pequeña lleva Libro de Subcontratación y REA (pregunta 21).
- VERI*FACTU (común, como en centros) y BC3 (RE15, cuando se lea la especificación).
- La auditoría está hecha (R10, [AUDITORIA.md](AUDITORIA.md)): 14 fallos para R11, tres altos. Falta que lo mire un dueño de una empresa de reformas (RP5).

## Lo que no está
- Presupuesto y lectura de facturas con IA (RE1 y RE6), BC3 (RE15), retenciones de garantía, excesos de medición y planificación con diagrama.
