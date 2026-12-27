# Guía de uso · Peluquería

La que ve quien lo usa está dentro del programa, en el botón **Guía** (N4): cambia según quién entra.

Cómo se usa el programa en una peluquería o barbería, de la mañana al cierre. Lo que se ve en las capturas son **datos inventados** de la demo (`python3 -m centros --demo`, ver el [programa](../programa/README.md)). Estado y lo que falta para venderlo: [ficha](README.md) y [lista de terminado](../TERMINADO.md).

## Al abrir por la mañana
1. **Entrar:** toca tu nombre y teclea tu PIN. Tras cinco fallos seguidos, cinco minutos de espera.
2. **Hoy** ([captura](../../../docs/informes/capturas/2026-12-04/peluqueria-hoy-avisos-1440.png)): citas del día, quién está en el centro, lo cobrado, lo que falta por cobrar (también visitas de días anteriores que se quedaron sin pagar) y los avisos: cumpleaños, stock bajo y **avisos para mandar**.
3. **Avisos para mandar:** el programa los prepara solo cada mañana. Pulsa «Mandar por WhatsApp o correo»:
   - **WhatsApp** abre el mensaje ya escrito en el WhatsApp del centro; lo mandas tú y pulsas **Hecho**.
   - **Correo** lo compone y lo guarda en la bandeja. Hoy está en **modo de prueba**: no sale del ordenador.
   - **Descartar** si no quieres mandarlo.

## Durante el día
- **Agenda:** toca un hueco para dar cita, o «Buscar hueco». Toca una cita para confirmarla, marcar que ha llegado, «No vino», moverla o cobrarla. Atajos: `/` buscar cliente, `N` nueva cita, `C` caja, `H` hoy, `A` agenda.
- **Fórmula de color** (ficha del cliente, pestaña «Color y documentos», [captura](../../../docs/informes/capturas/2026-12-04/peluqueria-ficha-formulas-1440.png)):
  - La última fórmula sale arriba, con quién la aplicó.
  - **Repetir** copia esa fórmula al formulario: ajusta lo que cambie (tono, tiempo…), apunta el resultado y guarda.
  - **Comparar:** marca dos o tres visitas y se ven lado a lado; lo que cambia respecto a la más reciente sale resaltado.
- **Cobrar:** desde la cita o desde Caja. Servicios, productos y bonos con un toque; una o varias formas de pago; ticket, factura o factura con datos.

## Lo que configura dirección (Gestión)
- **Avisos** ([captura](../../../docs/informes/capturas/2026-12-04/peluqueria-gestion-avisos-1440.png)): cada aviso tiene su interruptor, su texto (con huecos como `{nombre}`) y la vista previa.
  - *Recordatorio la víspera*: a todas las citas de mañana. Si mañana está cerrado, también a las del próximo día abierto, y el mensaje dice qué día es. Si la cita se anula o se mueve después, el aviso desaparece.
  - *Petición de reseña*: el día después de la visita, con el **enlace de tu ficha de Google** (en Google, «Pedir reseñas»). Sin enlace no se enciende.
  - *Cumpleaños* y *Clientes sin venir*: solo a quien acepta comunicaciones.
  - *Visitas sin cobrar*: a quien vino y no pagó, el día después y cada 7 días.
  - **También por correo**: manda ese aviso por correo a quien tiene correo (modo de prueba). Hace falta poner arriba el **correo del centro**.
- **Comisiones** ([captura](../../../docs/informes/capturas/2026-12-04/peluqueria-comisiones-1440.png)): elige el periodo y verás lo de cada persona en servicios y producto. Toca una persona para su **liquidación** línea a línea, que se imprime o se guarda como PDF. Cada profesional ve solo las suyas en «Mis comisiones».
- **Productos y stock:** mínimo por producto; cuando se llega, sale «Pedir» aquí y en «Hoy».
- Equipo, servicios y precios, horario y festivos, puestos y plantillas de consentimiento: ver el [programa](../programa/README.md#horario-festivos-y-ausencias-b2).

## Al cerrar
Caja, «Tickets y cierre»: cuenta el efectivo, el programa dice si cuadra, sobra o falta, y confirma el cierre. El cierre se puede imprimir.

## Lo que todavía no hace
- **VERI*FACTU**: listo para enchufar y apagado (común, N14): faltan el XSD, la firma y el servicio web de la AEAT y la declaración responsable.
- **Correo de verdad**: hoy solo modo de prueba; falta conectar la cuenta de correo del centro.
- Las plantillas de consentimiento son **borradores** para revisar con un abogado.
