# Guía rápida: Taller

La que ve quien lo usa está dentro del programa, en el botón **Guía** (N4): cambia según quién entra.

Perfil `taller` del programa de [Clínicas y centros](../../clinicas-y-centros/programa/README.md) (D-051). Todo lo que sale en la demo es inventado: taller, clientes, matrículas, bastidores (empiezan por DEMO), aseguradoras, peritos, proveedores, NIF (B00000…) y precios. El texto del RD 1457/1986 que usa el programa está copiado del BOE en [normativa.md](normativa.md). Todo lo legal es borrador para el abogado.

## Probarlo
```bash
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector taller
```
Abre http://127.0.0.1:8765/ y entra como Sara Pons (recepción, PIN 3691), Laura Méndez (jefe de taller, PIN 2580) o un mecánico: Marta Ruiz (PIN 4826), Diego Soler (PIN 7395) o Irene Calvo (PIN 5162, solo por las mañanas).

La demo es **Talleres Ejemplo (inventado)**: 48 clientes con 58 coches (uno de cada cinco con dos; uno cambió de dueño y otro está en el desguace), sus kilómetros de los dos últimos años, la ITV y la revisión apuntadas, y unas treinta órdenes de las últimas cuatro semanas: quince entregadas con su factura del taller y casi todas cobradas, y diez coches dentro, al menos uno en cada estado.

## Qué mirar
1. **Hoy** (recepción o jefe de taller):
   - **Coches dentro** por estado: en recepción, esperando aceptación, en el taller, esperando piezas y listos, con los mismos avisos que el tablero (retraso, «vale hasta» del presupuesto, sin resguardo, qué pieza espera, averías ocultas). Tocar un coche abre su orden.
   - **Entregas de hoy:** los coches con la entrega prevista hoy (la del presupuesto aceptado, art. 14.2.f, o la del resguardo, art. 14.7.1.e), primero los listos, y los ya entregados hoy.
   - **Averías ocultas:** una sin avisar con la cuenta atrás de las 48 horas y otra avisada esta mañana que espera la respuesta del cliente (art. 14.6).
   - **Pendiente de cobrar:** facturas del taller con algo por cobrar (dos de clientes que pagan después, una cobrada en parte y la del coche listo de hoy). Se cobra en la orden, en «Factura».
   - **Caja de hoy:** facturas del taller cobradas y ventas de mostrador, por forma de pago. «Cobrado hoy» suma las dos.
   - El **mecánico** ve los coches y las averías ocultas sin nombres de clientes ni importes, y sin caja ni cobros.
2. **Taller › Tablero:** todos los coches por columnas, quién lleva cada uno, filtros y la **pantalla grande** para la tele del taller (sin clientes ni importes).
3. **Una orden:** recepción con inspección, fotos y firma; presupuesto con su validez de doce días hábiles, renuncia y resguardo (art. 14); trabajos con el reloj del mecánico; recambios pedidos y recibidos con su factura de proveedor (justificación del art. 9.6); averías ocultas; garantía (la del taller de ejemplo, 6 meses o 10.000 km, nunca menos que la ley, art. 16); estancia (art. 15.2); factura desglosada y firmada (art. 15.1) con las piezas sustituidas (art. 9.5); entrega con el resguardo.
4. **Los casos de la demo:** un coche que vuelve con un trabajo en garantía a 0 €; uno que espera el kit de distribución, pedido a un proveedor y con la fecha de llegada pasada (va con retraso); uno que no aceptó el presupuesto y se devolvió sin reparar a quien había perdido el resguardo; dos siniestros con su aseguradora (uno esperando al perito y otro con la valoración y la franquicia).
5. **Taller › Mi trabajo** (mecánico): sus trabajos con empezar, parar y terminar. **Taller › Horas** (jefe de taller): trabajadas frente a previstas por mecánico. **Taller › Recambios** (recepción y jefe de taller).
6. **Gestión** (jefe de taller): Inspección, Garantía y estancia, Siniestros (cómo se factura: «sin decidir» hasta que conteste el asesor fiscal), Avisos (ITV, revisión, coche listo y facturas sin cobrar; nada sale solo).

## Antes de vender
- **Abogado:** todos los documentos del RD 1457/1986 (presupuesto, renuncia, resguardo, conformidades, factura, entrega), cómo contar los días hábiles y las 48 horas, y si la ITV y la revisión son avisos comerciales.
- **Asesor fiscal:** a quién va la factura de un siniestro y cómo va el IVA (TA3), y si vale la factura simplificada en un taller.
- VERI*FACTU (común, como en centros).
- Que lo mire un dueño de taller (TP5).

## Lo que no está
- Conexión con plataformas de peritación, catálogos de recambios o la DGT: la ITV es la fecha que se apunta a mano.
- Rectificar una factura ya cobrada no pasa el cobro a la nueva ni apunta la devolución.
- En la demo, las citas de la agenda se cobran con tickets como en un centro; en un taller de verdad lo que se cobra son las facturas de las órdenes (apuntado en la [auditoría](AUDITORIA.md), F4 y F5).
- La auditoría del 14/12 (T15) dejó 16 fallos para T16 en [AUDITORIA.md](AUDITORIA.md); los de importancia alta: cierre de caja (F1), lo que ve el mecánico (F2), entrega sin factura (F3), citas (F4) y caja (F5).
