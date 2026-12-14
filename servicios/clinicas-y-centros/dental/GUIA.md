# Guía de uso · Dental

Cómo se usa el programa en una clínica dental, de la mañana al cierre. Lo que se ve en las capturas son **datos inventados** de la demo (`python3 -m centros --demo --sector dental`, ver el [programa](../programa/README.md)). Lo común (avisos, caja, cierre, comisiones, gestión) está en la [guía de Peluquería](../peluqueria/GUIA.md) y la firma de consentimientos en la [de Estética](../estetica/GUIA.md). Estado y lo que falta para venderlo: [ficha](README.md) y [lista de terminado](../TERMINADO.md).

## La agenda
- **Equipo o Gabinetes** ([gabinetes](../../../docs/informes/capturas/2026-12-04/dental-agenda-gabinetes-1440.png), [tableta](../../../docs/informes/capturas/2026-12-04/dental-agenda-gabinetes-820.png)): una columna por doctor o una por gabinete. No se dan dos citas a la vez al mismo doctor ni en el mismo gabinete.
- En cada cita salen en rojo las **alergias y los anticoagulantes** (se apuntan en la ficha, pestaña «Datos») y, en ámbar, **«Falta firmar»** si el tratamiento (extracción, implante, endodoncia, blanqueamiento) pide un consentimiento que el paciente no ha firmado.

## En el gabinete: el odontograma
Ficha del paciente, pestaña «Odontograma y tratamientos» ([odontograma](../../../docs/informes/capturas/2026-12-04/dental-ficha-odontograma-1440.png)).
- Las dos arcadas como se ven de frente: la derecha del paciente a la izquierda de la pantalla. «Permanente» o «Temporal» arriba a la derecha.
- Cada pieza tiene sus cinco caras. **En rojo o ámbar lo que hay por tratar** (caries, para extraer, fractura); **en azul lo ya tratado** (obturación, sellador, corona, endodoncia, implante, puente); las ausentes, tachadas. Bajo la pieza va una abreviatura (Cor., Endo, Aus.) para que no dependa solo del color.
- **Toca una pieza** ([pieza](../../../docs/informes/capturas/2026-12-04/dental-odontograma-pieza-1440.png), [tableta](../../../docs/informes/capturas/2026-12-04/dental-odontograma-pieza-820.png)): sale grande; toca una cara del dibujo (o «Pieza entera»), elige el estado, escribe una nota si quieres y pulsa **Anotar**. Nada se borra: si te equivocas, anota el estado correcto y el historial de la pieza guarda los dos.
- Si la pieza tiene algo por tratar, **«Añadir «Empaste» al plan»** lo pone en el plan abierto (o abre uno).
- Recepción ve el odontograma, pero no anota.

## El plan y el presupuesto
- **Nuevo plan** ([nuevo plan](../../../docs/informes/capturas/2026-12-04/dental-nuevo-plan-1440.png)): con la casilla marcada, el plan se llena solo con lo que hay por tratar: caries → empaste en su cara, para extraer → extracción, fractura → corona (en la fase 2). No repite lo que el paciente ya tiene propuesto o pendiente.
- **Borrador** ([borrador](../../../docs/informes/capturas/2026-12-04/dental-plan-borrador-1440.png)): quita lo que no vaya, añade a mano (tratamiento, fase, pieza, cara y precio si no es el de la tarifa) y pulsa **Crear presupuesto**. Recibe número y validez de 30 días; desde ese momento no cambia (si hay que cambiar algo, se hace un plan nuevo).
- **Presupuesto para el paciente** ([presupuesto](../../../docs/informes/capturas/2026-12-04/dental-presupuesto-1440.png), [PDF de ejemplo](../../../docs/informes/capturas/2026-12-04/dental-presupuesto-ejemplo.pdf)): hoja A4 con la clínica, el número, la validez, el paciente, los tratamientos por fases con su pieza y lo que va exento o con IVA. «Imprimir o guardar como PDF». Si se lo lleva en papel, tiene huecos para firmar.
- **Aceptar y firmar en la tablet** ([firma](../../../docs/informes/capturas/2026-12-04/dental-aceptar-firma-820.png)): el paciente desmarca lo que no quiere por ahora, ve el importe que acepta y firma con el dedo. Se guardan el documento exacto, la firma, la fecha, la hora y quién lo recoge; el presupuesto firmado ([firmado](../../../docs/informes/capturas/2026-12-04/dental-presupuesto-firmado-1440.png), [PDF](../../../docs/informes/capturas/2026-12-04/dental-presupuesto-firmado-ejemplo.pdf)) comprueba que nada ha cambiado desde entonces. Si no acepta nada, «Rechaza».

## Lo hecho y lo pendiente
- **Tratamientos: pendiente y hecho** ([ficha](../../../docs/informes/capturas/2026-12-04/dental-ficha-tratamientos-1440.png)): lo aceptado que falta, con su fase y presupuesto, y lo hecho, con fecha y doctor. La barra dice cuánto va hecho.
- **Hecho**: elige cómo queda la pieza en el odontograma (empaste → obturación, extracción → ausente…; viene propuesto) y se apunta hoy a tu nombre. Cuando todo lo aceptado está hecho, el plan pasa a «Terminado».
- Cobrar es en la caja, como siempre: los tratamientos sanitarios salen exentos de IVA en la factura ([factura](../../../docs/informes/capturas/2026-12-04/dental-caja-factura-1440.png)); el blanqueamiento, con IVA.

## Fotos clínicas
- Al final de la misma pestaña ([fotos](../../../docs/informes/capturas/2026-12-04/dental-fotos-clinicas-1440.png), [tableta](../../../docs/informes/capturas/2026-12-04/dental-fotos-clinicas-820.png)): por zona (sonrisa, arcadas, laterales, radiografía como imagen), con la de antes y la de después lado a lado. En la tablet, «Añadir foto» abre la cámara.
- Son historia clínica: **solo las ven y suben los doctores y dirección**; recepción no ([vista de recepción](../../../docs/informes/capturas/2026-12-04/dental-ficha-recepcion-1440.png)).

## Lo que todavía no hace
- **VERI*FACTU**: listo para enchufar y apagado (común, N14): faltan el XSD, la firma y el servicio web de la AEAT y la declaración responsable.
- **Financiación en cuotas**, visor de radiografías (DICOM) y la revisión legal y clínica de los consentimientos y del presupuesto.
- Enlazar lo hecho con su cobro: hoy se cobra en la caja aparte.
