# Guía de uso · Estética

Cómo se usa el programa en un centro de estética, uñas o medicina estética, de la mañana al cierre. Lo que se ve en las capturas son **datos inventados** de la demo (`python3 -m centros --demo --sector estetica`, ver el [programa](../programa/README.md)). Lo común con Peluquería (avisos, caja, cierre, comisiones) está en la [guía de Peluquería](../peluqueria/GUIA.md). Estado y lo que falta para venderlo: [ficha](README.md) y [lista de terminado](../TERMINADO.md).

## Al abrir por la mañana
1. **Entrar:** toca tu nombre y teclea tu PIN.
2. **Hoy** ([captura](../../../docs/informes/capturas/2026-12-04/estetica-hoy-1440.png)): citas del día, quién está en el centro, lo cobrado y los avisos. En estética sale además **«Falta firmar»**: clientas que vienen hoy a un tratamiento que pide consentimiento y aún no lo han firmado. «Firmar ahora en la tablet» abre el documento.

## La agenda
- **Equipo o Cabinas** ([por cabina](../../../docs/informes/capturas/2026-12-04/estetica-agenda-cabinas-1440.png), [por equipo](../../../docs/informes/capturas/2026-12-04/estetica-agenda-equipo-1440.png)): en la vista de día eliges ver una columna por profesional o una por cabina. Lo que no usa cabina (manicura) va en «Sin cabina». No se dan dos citas a la vez en la misma cabina ni a la misma persona.
- **Lo que hay que saber antes de empezar sale en la cita:** contraindicaciones y alergias en rojo (se apuntan en la ficha, pestaña «Datos») y, en ámbar, «Falta firmar» si el tratamiento pide un consentimiento que no está firmado ([detalle](../../../docs/informes/capturas/2026-12-04/estetica-detalle-cita-falta-firma-1440.png)).
- Toca una cita para confirmarla, marcar que ha llegado, firmar lo que falta, escribir la **nota de la sesión**, moverla o cobrarla.

## En la cabina
- **Consentimiento en la tablet** ([firma](../../../docs/informes/capturas/2026-12-04/estetica-firma-tablet-820.png)): elige el documento (fotodepilación, peeling, micropigmentación o fotos), escribe lo que has explicado y la clienta firma con el dedo. Al guardar se apuntan la fecha, la hora y quién lo recoge. Lo firmado no se cambia; si la clienta cambia de opinión, se **retira** con su motivo.
- **Documento firmado** ([documento](../../../docs/informes/capturas/2026-12-04/estetica-consentimiento-1440.png), [PDF de ejemplo](../../../docs/informes/capturas/2026-12-04/estetica-consentimiento-ejemplo.pdf)): «Imprimir o guardar como PDF» da una hoja A4 con el centro, el texto exacto firmado, la firma, la fecha y la hora, y la comprobación de que nada ha cambiado desde entonces.
- **Nota de la sesión** ([nota](../../../docs/informes/capturas/2026-12-04/estetica-nota-sesion-1440.png)): desde la cita o desde la ficha. Zona, ajustes del equipo o producto y qué se hizo y cómo respondió la piel. Arriba ves las últimas notas para seguir donde se quedó. Si te equivocas, «Corregir» escribe otra nota y la anterior queda tachada, sin borrarse. **Recepción no ve las notas**: pueden llevar datos de salud.
- **Fotos antes y después** ([comparar](../../../docs/informes/capturas/2026-12-04/estetica-ficha-fotos-1440.png), [tableta](../../../docs/informes/capturas/2026-12-04/estetica-ficha-fotos-820.png)): ficha, pestaña «Tratamientos y fotos». En la tablet, «Añadir foto» abre la cámara. Por zona, la primera de antes a la izquierda y la última de después a la derecha, con los días que han pasado; con más fotos, toca «Izq.» o «Der.» para elegir. Antes de la primera foto, la clienta firma «Fotos antes y después».

## Cobrar
- **Bonos** ([caja](../../../docs/informes/capturas/2026-12-04/estetica-caja-bono-producto-1440.png)): se venden en la caja («Vender un bono de sesiones») y, con la clienta elegida, sus bonos salen en verde con «Gastar una sesión» y lo que queda.
- **Productos:** con un toque; el stock baja solo y, en el mínimo, sale «Pedir» en Gestión y en Hoy. La venta da comisión a quien la hace ([comisiones](../../../docs/informes/capturas/2026-12-04/estetica-comisiones-1440.png)).

## Lo que configura dirección (Gestión)
- **Servicios** ([servicios](../../../docs/informes/capturas/2026-12-04/estetica-gestion-servicios-1440.png), [un servicio](../../../docs/informes/capturas/2026-12-04/estetica-gestion-servicio-consentimiento-1440.png)): además de duración, precio y cabina, **qué consentimiento pide** cada tratamiento. Los precios de ejemplo son inventados: pon los tuyos.
- **Consentimientos:** los textos son tuyos; se cambian en Gestión › Consentimientos y lo ya firmado no cambia.
- Cabinas, horario, equipo, avisos y comisiones, como en Peluquería.

## Lo que todavía no hace
- **VERI*FACTU**: listo para enchufar y apagado (común, N14): faltan el XSD, la firma y el servicio web de la AEAT y la declaración responsable.
- Las plantillas de consentimiento son **borradores** para revisar con un abogado y con el profesional sanitario que corresponda; no describen riesgos clínicos.
- Borrar fotos de una ficha (derecho de supresión) y cifrar las fotos y la base: pendiente en el núcleo.
- El aviso «Falta firmar» avisa, no impide empezar el tratamiento.
