# Guía rápida: Fit

Programa de [Clínicas y centros](../README.md) con el perfil de gimnasio o estudio de pilates y yoga. Todo lo que sale en la demo es inventado: estudio, socios, monitores, horario, tarifas, precios, IBAN (de una entidad que no existe, la 9999) e identificador de acreedor (calculado de un NIF inventado).

## Probarlo
```bash
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector fit
```
Abre http://127.0.0.1:8765/ y entra como Marta Ruiz (PIN 4826), Diego Soler (PIN 7395) o Irene Calvo (PIN 5162, solo por las mañanas), los tres monitores; Sara Pons (recepción, PIN 3691) o Laura Méndez (dirección, PIN 2580). La página de reservas de los socios está en http://127.0.0.1:8765/socios con el socio de prueba que se imprime al arrancar (código 100001, PIN 246810). En el Mac, «Probar programa de centros.command», opción 8; con la opción de la wifi, los socios abren `/socios` desde su móvil.

La demo es el **Estudio Fit Demo (inventado)**: dos salas, tres monitores, diez líneas de horario semanal, 48 socios, tres semanas de clases con su asistencia, la semana que viene a medio reservar, y entrenamientos personales en la agenda de cada monitor.

## Qué mirar
1. **Hoy** (recepción o dirección):
   - **Clases de hoy** con sus plazas: alguna llena y otra con lista de espera.
   - **Tiene plaza:** un socio que subió solo de la lista de espera al anular otro, con el WhatsApp escrito para avisarle (nada se envía solo).
   - **Recibo devuelto:** dos socios cuyo banco devolvió la cuota del mes pasado (uno sin saldo; otro con la cuenta cancelada, «pídele otra cuenta»), con lo que deben, el WhatsApp escrito y «Cobrar en recepción».
2. **Clases:** la semana con plazas, reservas y lista de espera. Abre una clase:
   - **Pase de lista** con botones grandes «Vino» / «No vino» (el monitor, en sus clases, desde 15 minutos antes).
   - **Cómo paga cada socio:** sin marca si va con cuota; «Bono de clases · quedan N»; «Pagada con su bono de clases» cuando el pase de lista ya gastó la sesión (vuelve al bono si se quita la marca o se cambia a «No vino»); o «Sin cuota ni bono: cobrar la clase suelta». Recepción y dirección ven además «Debe … de cuotas»; el monitor, no.
   - **Última hora:** a partir de una hora antes de la clase la lista ya no sube sola (nadie se enteraría a tiempo). Si alguien anula, la plaza queda libre, sale en «Hoy» («Plaza libre a última hora») y en la clase, y recepción la da con «Darle la plaza»; el socio de la lista también la puede coger desde su móvil. Quien anula con plaza a menos de una hora queda como «anuló a última hora» en la clase y en su ficha, sin coste: si el centro quiere cobrarlo o gastar la sesión del bono, lo pone en sus normas con su abogado.
   - **Festivos y ausencias** (Gestión › Horario y festivos): en un festivo no hay clases ni se reservan. Si ya había gente apuntada, el programa dice en cuáles y salen como «Día cerrado» hasta que las anulas y avisas. Si quien falta es un monitor, sale la lista de sus clases esos días: no se anulan solas.
   - **Horario** (dirección): líneas semanales que no chocan de sala ni de monitor. Si una clase nueva cae encima de un entrenamiento personal ya dado, se guarda y avisa para mover la cita.
3. **Agenda › Día:** los **entrenamientos personales** y valoraciones de cada monitor, y sus **clases como bloques rayados** en su columna (tocarlos abre la clase). La agenda no deja dar una cita a la hora de una clase del monitor ni en la sala de una clase, tampoco al mover una cita o al buscar hueco. «Clase suelta» no sale para dar cita: se cobra en la caja.
4. **Caja:**
   - **Cobrar:** la clase suelta (10 €) o el **bono de 10 clases** (80 €) del servicio «Clase suelta», como cualquier bono. Tres socios sin cuota lo compraron hace unos días.
   - **Cuotas:** elige «Mes pasado». Los recibos con su factura de la serie C y su estado; arriba, los socios que deben recibos devueltos (con su WhatsApp y «Cobrar»). En un recibo cargado, «El banco lo devolvió» pide el motivo que da el banco. Cobrar la deuda entra en la caja del día por su forma de pago (el efectivo, en el arqueo) sin hacer otro ticket: la factura del mes ya existe. «Este mes»: generar las cuotas y preparar la remesa (fichero pain.008 que se descarga; **de prueba** mientras la tarjeta diga «Remesa sin validar con el esquema oficial»).
5. **Ficha del socio › Clases y cuota:** próximas clases y asistencia de 90 días, acceso a la página de reservas, mandato SEPA (IBAN tapado), cuota, recibos y, si debe, el aviso con «Cobrar en recepción». Un recibo devuelto por error se puede deshacer mientras no se haya cobrado. Claudia Blanco Pardo tiene un **precio especial** (39 € en la tarifa Ilimitada de 49 €, «Familiar de otro socio»): lo pone solo dirección, al dar de alta la cuota, y siempre con su motivo.
6. **Página de los socios** (`/socios`): el socio ve sus clases de los próximos 14 días con plazas libres (nunca quién más va), reserva, entra en lista de espera o anula (a menos de una hora, con aviso de anulación de última hora); en la lista, si queda una plaza a última hora, «Coger la plaza».

## Antes de vender
- **Remesa SEPA:** la validación contra el esquema XSD oficial de ISO 20022 (pain.008.001.02) está lista para enchufar: falta poner el archivo oficial en `docs/fuentes/sepa/` y aprobar D-049 (ver su README). Después, probar un fichero con el banco del centro en su entorno de pruebas. Hasta entonces, FT3 queda ◐ y el fichero no se sube a un banco de verdad.
- **Motivos de devolución:** comprobados el 09/12/2026 con la guía oficial de la EPC para las devoluciones de adeudos directos (EPC173-14 v8.0, del 28/11/2024; enlace en `docs/fuentes/sepa/README.md`). Antes de usarlo con un banco de verdad, mira si hay una versión más nueva y lo que manda el banco del centro.
- **Revisión** por el abogado: el mandato SEPA y su texto, los plazos de devolución que se explican al socio, y si el centro puede repercutir al socio los gastos que le cobra el banco por un recibo devuelto (el programa no los repercute). Todo lo legal es borrador.
- **IVA** de cuotas, clases y entrenamientos: propuesta (IVA general) para confirmar con el asesor fiscal de cada centro.
- VERI*FACTU (común, N14; FT5 ◐: listo para enchufar y apagado, faltan el XSD, la firma y el servicio web de la AEAT y la declaración responsable).

## Lo que no está
- Cobrar en recepción un recibo que nunca llegó al banco (el socio revocó el mandato y no firma otro): sale «Sin mandato» en su mes y no se suma a lo que debe.
- Volver a generar el recibo de un mes cuya factura se rectificó: ese mes ya no se cobra por la remesa.
- Conexión con el banco: el programa no manda remesas ni lee las devoluciones; el centro sube el fichero y apunta las devoluciones que le dice su banco.
- Recargo por devolución, reintento automático del cobro o baja automática por impago.
- Multas por anular a última hora o por no venir, y avisos automáticos a la lista de espera: el programa no manda nada solo (los programas de fuera mandan SMS; aquí recepción llama o escribe).
- Poner un monitor sustituto un solo día: el cambio de monitor vale para todas las clases de esa línea del horario desde hoy.
- Control de acceso (tornos, pulseras) y cobro con tarjeta guardada.
- Pagos online desde la página de los socios: reservan, no pagan.
