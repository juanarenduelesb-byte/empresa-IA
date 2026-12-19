# Alojamientos: norma y formatos leídos (A0, 14/12/2026)

Lo que el programa tiene que cumplir, **copiado literal** de su fuente y con lo que pide al programa. Lo que no se ha podido leer se dice abajo y no se construye inventado. Todo lo legal es borrador para el abogado.

## 1. Real Decreto 933/2021 (registro documental e información de viajeros)

- Fuente: BOE, texto consolidado, https://www.boe.es/buscar/act.php?id=BOE-A-2021-17461 (leído el 14/12/2026 con `curl`). El BOE dice «Última actualización, publicada el 27/10/2021»: **no tiene modificaciones**. Su análisis en la API de datos abiertos del BOE (`/legislacion-consolidada/id/BOE-A-2021-17461/analisis`) no da ninguna norma posterior que lo cambie; declara vigente, «en cuanto no se oponga», la Orden INT/1922/2003 (no leída).
- Entrada en vigor: el 27/04/2022; las obligaciones de comunicación, «a partir del 2 de enero de 2023» (disposición final tercera).

### Art. 4.2 (firma del parte)
> Los partes de entrada para el uso de los servicios de hospedaje deberán ser firmados por toda persona mayor de catorce años que haga uso de los mismos, conforme al sistema y modelo que se establezca. En el caso de las personas menores de catorce años, sus datos serán proporcionados por la persona mayor de edad de la que vayan acompañados.

**Al programa:** un parte por viajero; firma (en la tablet, como el consentimiento de centros) de cada viajero de 14 años o más; los menores de 14 sin firma, con el adulto que los acompaña. El «sistema y modelo» de la firma no se ha leído: el formato lo fija Interior.

**Hecho en A8 (AL11, 18/12/2026; art. 4.2 y anexo I A.4.a releídos en el BOE ese día, texto consolidado con la última actualización publicada el 27/10/2021, igual que arriba):** cada viajero de 14 años o más (o sin fecha de nacimiento) firma con el dedo su parte **completo**, que lleva los datos de los menores de 14 que lo acompañan («sus datos serán proporcionados por la persona mayor de edad»); el texto y la firma se guardan cifrados con sus huellas, como los consentimientos, y si después cambia algo de lo firmado se pide otra firma. El resumen dice en A.4.a «Firmas» cuántas hay. **Decidido sin norma, para el abogado y Juan:** (1) «mayor de catorce años» se lee como «desde los 14» (se pide de más, nunca de menos); (2) la firma que falta cuenta en «Falta» del parte (y en «Parte incompleto» de Hoy), pero no frena apuntar la llegada como comunicada, porque el plazo de 24 horas del art. 6.3 b) corre igual; antes de la entrada no se avisa de ella. **Aprobado por Juan el 19/12/2026** («Sí, sin frenar»); hecho en A12.

### Art. 4.3 (exactitud)
> Los partes y hojas serán proporcionados por el establecimiento de hospedaje o de alquiler de vehículos, los cuales serán responsables de la exactitud de los datos que se hagan constar en ellos, de modo que coincidan con los documentos o sistemas que acrediten la identidad de las personas, que habrán de ser exhibidos o facilitados por los usuarios de estos servicios.

**Al programa:** el dueño o recepción marca «documento visto» en cada viajero; sin esa marca el parte no está completo.

### Art. 5 (registro informático y conservación)
> 1. Los sujetos obligados habrán de llevar un registro informático en el que consten los datos que se relacionan en los anexos I y II […], incluidos, en su caso, los datos de las personas menores de catorce años.
> 3. Los datos del registro informático deberán conservarse durante un plazo de tres años a contar desde la finalización del servicio o prestación contratada.
> 4. Los sujetos obligados que desarrollen actividades de hospedaje de manera no profesional quedan exceptuados de las obligaciones de registro documental y conservación de datos previstos en este artículo, y solo estarán sujetos a las obligaciones de comunicación previstas en el artículo siguiente.

**Al programa:** el alojamiento dice si es profesional o no (cambia los datos, anexo I A o B). Los partes se guardan **tres años desde la salida** y, pasado ese plazo, el programa propone borrarlos (no borra solo: lo confirma el dueño). Si es no profesional, el programa no está obligado a guardarlos; propuesta: guardarlos solo hasta comunicarlos, a falta de lo que diga el abogado (pregunta en docs/21).

### Art. 6 (comunicación)
> 3. Adicionalmente, los sujetos obligados deberán transmitir a las autoridades competentes los datos relativos al ejercicio de su actividad comprendidos en los incisos 3 y 4 del apartado A) o B) del anexo I […].
> Esta comunicación se realizará de manera inmediata, y en todo caso en un plazo no superior a 24 horas, respectivamente, a partir de los siguientes momentos:
> a) Al realizar la reserva o la formalización del contrato o, en su caso, su anulación.
> b) Al inicio de los servicios contratados.
> 4. Las comunicaciones previstas en este artículo se realizarán por procedimientos telemáticos. Quedan exceptuados los sujetos obligados que desarrollen actividades de hospedaje de manera no profesional, que podrán realizarlas por medios no telemáticos, por el procedimiento que se determine.

**Al programa (cambia el diseño):** no es un parte, son **dos momentos con su plazo de 24 horas**: (a) al hacer, cambiar o anular la reserva y (b) al llegar. El programa lleva una cuenta atrás de 24 horas para cada uno y avisa en «Hoy» de lo que vence. Nada se envía solo (envío apagado, como VERI*FACTU).

### Art. 8 (sanciones, para el aviso en pantalla)
> 2. Se considerarán infracciones graves […]: a) La carencia de los registros documentales previstos en este real decreto. b) La omisión de las comunicaciones obligatorias.
> 3. Se considerarán infracciones leves […]: a) Las irregularidades o deficiencias en la cumplimentación de los registros […]. b) La realización de las comunicaciones obligatorias fuera del plazo establecido.

No se ponen cifras de multa en pantalla: dependen de la Ley Orgánica 4/2015 (no leída).

### Anexo I A) (ejercicio profesional), incisos 3 y 4 — lo que lleva cada parte
> 3. Datos de los viajeros: a) Nombre. b) Primer apellido. c) Segundo apellido. d) Sexo. e) Numero de documento de identidad. f) Número de soporte del documento. g) Tipo de documento (DNI, pasaporte, TIE). h) Nacionalidad. i) Fecha de nacimiento. j) Lugar de residencia habitual. – Dirección completa. – Localidad. – País. k) Teléfono fijo. l) Teléfono móvil. m) Correo electrónico. n) Número de viajeros. o) Relación de parentesco entre los viajeros (en el caso de que alguno sea menor de edad).
> 4. Datos de la transacción: a) Datos del contrato. – Número de referencia. – Fecha. – Firmas. b) Datos de la ejecución del contrato. – Fecha y hora de entrada. – Fecha y hora de salida. c) Datos del inmueble. – Dirección completa. – Número de habitaciones. – Conexión a Internet (si/no). d) Datos del pago. – Tipo (efectivo, tarjeta de crédito, plataforma de pago, transferencia...). – Identificación del medio de pago: tipo de tarjeta y número, IBAN cuenta bancaria, solución de pago por móvil, otros. – Titular del medio de pago – Fecha de caducidad de la tarjeta. – Fecha del pago.

Incisos 1 y 2 (empresa y establecimiento, se comunican antes de empezar, art. 6.1): nombre o razón social, CIF o NIF, municipio, provincia, teléfono, correo, web, «Url para identificar el anuncio»; tipo de establecimiento, denominación, dirección completa, código postal, localidad y provincia.

### Anexo I B) (ejercicio no profesional)
Mismos datos del viajero **sin el número de soporte** (B.3 va de a) Nombre a n) parentesco, sin «Número de soporte del documento»), y en la transacción sin «Datos del inmueble» (que van en B.2: dirección, localidad, país, número de habitaciones, conexión a Internet).

**Al programa:** la ficha del viajero lleva esos campos con el inciso citado en el código; «falta para el parte» se calcula del anexo (A o B según el alojamiento). Dos datos piden cuidado:
- **Medio de pago con número de tarjeta y caducidad (A.4.d).** El programa nunca ha guardado números de tarjeta. Propuesta: guardar el tipo, el titular, la fecha y, de la tarjeta, **solo lo que diga el abogado** (hipótesis: los últimos cuatro dígitos), y que el número completo, si hace falta, se escriba en el momento de comunicar y no se guarde. Va cifrado como las notas de psicología (`confidencial.py`). Pregunta al abogado en docs/21.
- **Documento de identidad**: datos sensibles altos. La base del programa aún no está cifrada (D-042 lo deja para el instalador): los campos del documento se cifran con la clave del centro desde A2.

Lo que el RD no dice y no se inventa: si el segundo apellido o el teléfono son obligatorios cuando el viajero no los tiene, ni los códigos de cada campo (los fija Interior, ver 2). Las preguntas frecuentes de Interior (ver 2) dicen: del sexo, «Sí, cuando este dato conste en el documento de identificación presentado o sea conocido»; del contacto, «Basta con proporcionar el número de teléfono móvil» si no hay correo.

**Construido en A2 (14/12/2026; releído en el BOE ese día):** `centros/alojamientos_parte.py` y la migración 0048. Lo que se ha decidido sin norma y queda para el abogado: comunicar también los **cambios** de la reserva (el art. 6.3 a) nombra la reserva y la anulación: propuesta); el plazo de la llegada sin apuntar cuenta desde la hora prevista; el de la reserva, desde las 00:00 del día del contrato si se apunta otro día después (el 6.3 a dice «al realizar la reserva»; repaso del 15/12, releído en el BOE); lo que el viajero no tiene (segundo apellido, sexo, teléfonos, correo) se marca «no consta», pero el número de documento siempre falta si no está, también en los menores (el RD no los exime; pregunta 20.f de docs/21). Del pago con tarjeta se admiten como mucho cuatro cifras seguidas.

## 1 bis. IVA del alquiler turístico (Ley 37/1992, con el RDL 29/2026) — leído en el BOE

- Fuentes: Ley 37/1992, texto consolidado, https://www.boe.es/buscar/act.php?id=BOE-A-1992-28740, y Real Decreto-ley 29/2026, de 6 de octubre, https://www.boe.es/buscar/act.php?id=BOE-A-2026-20823, art. 7.Uno y 7.Dos (leídos el 14/12/2026 con `curl`; aviso de la línea reformas en R0). La nota del consolidado: «Se modifica, con efectos de 1 de diciembre de 2026, el apartado 1.23º.e') por el art. 7.1 del Real Decreto-ley 29/2026». Si está convalidado no se ha comprobado (pregunta 19.c de docs/21, la misma).

Art. 20.Uno.23.º (exención de los arrendamientos de vivienda), «La exención no comprenderá»:
> e') Los arrendamientos de apartamentos o viviendas amueblados cuando concurran cualquiera de las siguientes circunstancias:
> – El arrendador se obligue a la prestación de alguno de los servicios complementarios propios de la industria hotelera, tales como los de restaurante, limpieza, lavado de ropa u otros análogos.
> – Su duración a favor de un mismo arrendatario no supere las 30 noches, excepto si se produce en el apartamento o vivienda arrendada en la que el arrendador tenga su residencia habitual, en cuyo caso estarán exentos.

Art. 91.Uno.2.2.º (tipo reducido del 10 %):
> Se incluyen en este número los arrendamientos de apartamentos o viviendas amueblados a que se refiere el artículo 20.Uno.23.º, letra e’) de esta ley.

**Al programa (AL16):** desde el **1/12/2026**, una reserva de un apartamento o vivienda amueblados **de 30 noches o menos** (o con servicios hoteleros, como la limpieza durante la estancia) no está exenta y va al **10 %**, salvo que sea la vivienda donde vive el propio dueño. El programa lo propone por reserva con su motivo (noches, servicios marcados en la unidad, «vivienda habitual del dueño») citando el artículo, y **el tipo lo confirma el dueño**: si la limpieza de salida cuenta como «servicio complementario» y cómo se cuentan las noches con varias reservas del mismo huésped lo dice el asesor (pregunta 20.e). Hostales, pensiones y casas rurales con servicios hoteleros: «servicios de hostelería» del mismo 91.Uno.2.2.º; no se ha leído más. No se calcula IRPF ni retenciones.

## 1 ter. Conservación y bloqueo del parte — leído en el BOE el 18/12/2026

Para AL12 (A6). Leído con `curl` en el BOE el 18/12/2026:
- **RD 933/2021, art. 5.3** (releído, sigue sin modificaciones): «Los datos del registro informático deberán conservarse durante un plazo de tres años a contar desde la finalización del servicio o prestación contratada.» El art. 5.4 (copiado arriba) exceptúa al no profesional. **Art. 7.3:** el tratamiento de los datos generados en ejecución del RD «se llevará a cabo conforme a la Ley Orgánica 7/2021» (no leída; habla de los ficheros de Interior). **Disposición adicional segunda:** «La transmisión y conservación de los datos exigida por este real decreto a los sujetos obligados se hará conforme a los sistemas y procedimientos que se establezcan por el Ministerio del Interior» (no establecidos en lo leído).
- **Código Civil, art. 5.1** (https://www.boe.es/buscar/act.php?id=BOE-A-1889-4763): «si los plazos estuviesen fijados por meses o años, se computarán de fecha a fecha. Cuando en el mes del vencimiento no hubiera día equivalente al inicial del cómputo, se entenderá que el plazo expira el último del mes.»
- **Reglamento (UE) 2016/679, art. 5.1.e** (BOE, https://www.boe.es/buscar/doc.php?id=DOUE-L-2016-80807): «mantenidos de forma que se permita la identificación de los interesados durante no más tiempo del necesario para los fines del tratamiento de los datos personales» («limitación del plazo de conservación»).
- **Ley Orgánica 3/2018, art. 32** (https://www.boe.es/buscar/act.php?id=BOE-A-2018-16673, última actualización 27/12/2025):
> 1. El responsable del tratamiento estará obligado a bloquear los datos cuando proceda a su rectificación o supresión.
> 2. El bloqueo de los datos consiste en la identificación y reserva de los mismos, adoptando medidas técnicas y organizativas, para impedir su tratamiento, incluyendo su visualización, excepto para la puesta a disposición de los datos a los jueces y tribunales, el Ministerio Fiscal o las Administraciones Públicas competentes, en particular de las autoridades de protección de datos, para la exigencia de posibles responsabilidades derivadas del tratamiento y solo por el plazo de prescripción de las mismas. Transcurrido ese plazo deberá procederse a la destrucción de los datos.
> 3. Los datos bloqueados no podrán ser tratados para ninguna finalidad distinta de la señalada en el apartado anterior.
> 4. Cuando para el cumplimiento de esta obligación, la configuración del sistema de información no permita el bloqueo o se requiera una adaptación que implique un esfuerzo desproporcionado, se procederá a un copiado seguro de la información de modo que conste evidencia digital, o de otra naturaleza, que permita acreditar la autenticidad de la misma, la fecha del bloqueo y la no manipulación de los datos durante el mismo.
- **LO 3/2018, arts. 72.1, 73 y 74:** las infracciones muy graves «prescribirán a los tres años»; las graves, «a los dos años»; las leves, «al año».

**Al programa (AL12):** el parte se guarda hasta el último día del plazo (salida + 3 años, de fecha a fecha) y desde el día siguiente el programa **propone** bloquearlo; el dueño confirma. Bloquear saca los datos de los viajeros y del pago a una copia cifrada con su huella SHA-256 y la fecha (art. 32.4), que el programa no enseña y solo abre para una autoridad, apuntando cuál y por qué (32.2). Pasado el plazo de prescripción se propone destruir la copia. **Lo decidido sin norma, para el abogado (pregunta 20.g de docs/21):** (1) el plazo del bloqueo: tres años desde el bloqueo, el más largo del art. 72.1; el art. 32.2 habla de «posibles responsabilidades derivadas del tratamiento», que pueden ser también civiles (no leído); (2) en una reserva anulada, la «finalización del servicio» se toma como la salida que tenía; (3) el no profesional (art. 5.4) se propone al salir con todo comunicado (pregunta 20.b); (4) la reserva (fechas, número, precio, titular) no se toca: su plazo es el de la contabilidad, no leído aquí.

## 1 quater. Factura de la estancia e IVA — releído y leído en el BOE el 18/12/2026

Para AL6 y AL16 (A7). Texto consolidado descargado con `curl` el 18/12/2026:
- **Ley 37/1992** (https://www.boe.es/buscar/act.php?id=BOE-A-1992-28740, «Última actualización publicada el 25/11/2026»). **Releídos** el art. 20.Uno.23.º e') y el 91.Uno.2.2.º (iguales a lo copiado en §1 bis). **Leídos por primera vez:**
  - Art. 20.Uno.23.º, encabezado y letra b): «Los arrendamientos que tengan la consideración de servicios […] que tengan por objeto los siguientes bienes: […] b) Los edificios o partes de los mismos destinados exclusivamente a viviendas […]. La exención se extenderá a los garajes y anexos accesorios a las viviendas y los muebles, arrendados conjuntamente con aquéllos.»
  - Art. 91.Uno.2.2.º, párrafo primero: «Los servicios de hostelería, acampamento y balneario, los de restaurantes y, en general, el suministro de comidas y bebidas para consumir en el acto, incluso si se confeccionan previo encargo del destinatario.»
  - Art. 75.Uno.7.º (devengo): «En los arrendamientos, en los suministros y, en general, en las operaciones de tracto sucesivo o continuado, en el momento en que resulte exigible la parte del precio que comprenda cada percepción.»
- **Real Decreto-ley 29/2026** (https://www.boe.es/buscar/act.php?id=BOE-A-2026-20823, «Última actualización publicada el 13/11/2026»), **art. 7.Uno y Dos** releídos: «Con efectos desde el 1 de diciembre de 2026». Sus dos disposiciones transitorias son de arrendamientos de vivienda y lanzamientos: **ninguna** dice qué pasa con el IVA de una reserva contratada antes del 1/12/2026. Si está convalidado: el texto descargado no lo dice (pregunta 19.c, la misma).
- **RD 1619/2012** (https://www.boe.es/buscar/act.php?id=BOE-A-2012-14696, «Última actualización publicada el 31/03/2026»). Releídos el art. 4.1 y el 6.1 (copiados en `oficios/reformas/normativa.md`). **Leídos por primera vez:**
  - Art. 4.2: hasta 3.000 € en una lista cerrada en la que está «e) Servicios de hostelería y restauración prestados por restaurantes, bares, cafeterías, horchaterías, chocolaterías y establecimientos similares, así como el suministro de bebidas o comidas para consumir en el acto». **El alojamiento no se nombra**: el programa usa el límite general de 400 € (4.1.a) y pregunta (20.h).
  - Art. 6.1.d), casos en que el NIF del destinatario es obligatorio: «3.º Que se trate de operaciones que se entiendan realizadas en el territorio de aplicación del Impuesto y el empresario o profesional obligado a la expedición de la factura haya de considerarse establecido en dicho territorio.»
  - Art. 6.1.j): «En el supuesto de que la operación que se documenta en una factura esté exenta del Impuesto, una referencia a las disposiciones correspondientes de la Directiva 2006/112/CE […] o a los preceptos correspondientes de la Ley del Impuesto o indicación de que la operación está exenta.»
  - Art. 7.1 (simplificada): número y serie, fecha de expedición, «c) La fecha en que se hayan efectuado las operaciones […] siempre que se trate de una fecha distinta a la de expedición», NIF y nombre del que la expide, «e) La identificación del tipo de bienes entregados o de servicios prestados», «f) Tipo impositivo aplicado y, opcionalmente, también la expresión "IVA incluido"», «g) Contraprestación total» e «i) […] las menciones» de las letras j) a p) del 6.1. **Art. 7.2:** si el destinatario empresario lo exige, su NIF y domicilio y la cuota aparte.

**Al programa (A7, `centros/alojamientos_factura.py`):** el dueño dice de cada unidad si está amueblada, si se obliga a servicios hoteleros (y cuáles) y si vive en ella; el programa **propone** por reserva: con servicios, 10 %; amueblada de 30 noches o menos, 10 %, salvo su residencia habitual (exenta); de más de 30, exenta por la letra b) (propuesta); sin amueblar, sin decir o con la estancia antes del 1/12/2026, **sin propuesta**. Avisa del devengo (75.Uno.7.º) si la reserva se hizo antes del 1/12/2026 y de las reservas seguidas del mismo titular que pasan de 30 noches. La factura es simplificada hasta 400 € con IVA y completa por encima, con NIF y domicilio (6.1.d 3.º y e); la exenta lleva «Ley 37/1992, art. 20.Uno.23.º» (6.1.j). Recepción factura con lo propuesto; otro IVA, el dueño con su motivo.

## 2. SES.Hospedajes (Ministerio del Interior): **formato no leído**

Leído el 14/12/2026 (todo de fuentes oficiales):
- Página «Hospedajes y Alquiler de Vehículos» de Interior: https://www.interior.gob.es/opencms/es/servicios-al-ciudadano/hospedajes-y-alquiler-de-vehiculos/ — la plataforma SES.HOSPEDAJES está en la sede electrónica, https://sede.interior.gob.es/portal/sede/tramites?idAgrupacion=18.
- Página de partes de entrada: https://www.interior.gob.es/opencms/es/servicios-al-ciudadano/hospedajes-y-alquiler-de-vehiculos/partes-de-entrada-y-obligaciones-de-registro-documental/ — «La plataforma está operativa desde el 2 de enero de 2023» y «Este periodo de adaptación ha sido ampliado hasta el 1 de octubre de 2024».
- Nota de La Moncloa del 2/12/2024, «Interior activa el nuevo registro de hospedaje y alquiler de vehículos»: https://www.lamoncloa.gob.es/serviciosdeprensa/notasprensa/interior/paginas/2024/021224-registro-hospedaje-alquiler-vehiculos.aspx — la aplicación «permite la integración de aplicaciones externas para facilitar el envío automatizado de la información y el volcado masivo de datos».
- Preguntas frecuentes, «Actualizado a 10/08/2026»: https://www.interior.gob.es/opencms/pdf/servicios-al-ciudadano/Hospedajes-y-Alquiler-de-Vehiculos/Preguntas_frecuentes_hospedajes_alquiler_vehiculos_10_08_2026.pdf — la comunicación va «a través del procedimiento electrónico habilitado por el Ministerio del Interior»; consultas técnicas a ses.hospedajes@interior.es.
- Guía visual de la plataforma, «(v. 29.08.25)»: https://www.interior.gob.es/opencms/pdf/servicios-al-ciudadano/Hospedajes-y-Alquiler-de-Vehiculos/Guia_visual_de_Hospedajes.pdf — tiene los apartados «9. Recuperar o modificar contraseña servicio web» y **«14. Descargar documentación del servicio web»** (p. 51 a 53: «Pulse en 'enlace descargable' y automáticamente se descargará la documentación en su equipo»). El resto son capturas sin texto legible.

**Conclusión:** existe un servicio web con documentación propia, pero **solo se descarga desde dentro de la plataforma**, con un establecimiento dado de alta y certificado digital o credenciales. No hay copia pública oficial. La aplicación (`hospedajes.ses.mir.es`) no respondió desde aquí (el certificado no se pudo comprobar) y la sede (`sede.interior.gob.es`, `sede.mir.gob.es`) no deja leerla de forma automática. Por tanto: **ni XML, ni nombres de elementos, ni códigos (tipo de documento, sexo, parentesco, tipo de pago) se han leído**. Programas que lo usan (Chekin, en su blog de 5/12/2026) dicen que se conectan «vía servicio web» con un código de arrendador y de establecimiento de 10 dígitos y un usuario y contraseña que manda Interior; es de un tercero, no se toma como fuente del formato.

**Al programa:** A2 genera el parte con los datos del anexo I y un **resumen para copiar a mano** en la plataforma, con la marca ◐. El envío queda apagado y sin formato hasta que alguien con acceso descargue la documentación del servicio web (Pendiente de tu aprobación en docs/21). Ningún código se inventa.

## 3. iCalendar (RFC 5545) — leído entero

- Fuente: https://www.rfc-editor.org/rfc/rfc5545.txt (septiembre de 2009, leída el 14/12/2026 con `curl`). Lo que se usa:
- §3.1: «Lines of text SHOULD NOT be longer than 75 octets, excluding the line break»; las líneas largas se pliegan con «a CRLF immediately followed by a single linear white-space character». Al leer hay que desplegar; al escribir, plegar.
- §3.4 y §3.6: un calendario «MUST include the "PRODID" and "VERSION" calendar properties».
- §3.6.1 (VEVENT): `dtstamp` y `uid` son obligatorios («REQUIRED, but MUST NOT occur more than once»); `dtstart` también si no hay `METHOD`; `dtend` y `duration` no pueden ir juntos.
- §3.6.1: «The "DTEND" property for a "VEVENT" calendar component specifies the non-inclusive end of the event.» Con fechas sin hora (DATE), «If such a "VEVENT" has a "DTEND" property, it MUST be specified as a DATE value also», y si no hay ni DTEND ni DURATION dura un día.

- Releída el 15/12/2026 (A3) para citar en código y prueba: además, §3.1.4 (UTF-8 por defecto), §3.3.6 (DURATION, dur-day y dur-week), §3.3.11 (escapes de texto), §3.7.4 (VERSION «2.0»), §3.8.1.11 (STATUS CANCELLED), §3.8.2.7 (TRANSP: TRANSPARENT es «invisible to free/busy time searches»), §3.8.4.7 (UID «MUST be a globally unique identifier», con un dominio a la derecha de la @ recomendado), §3.8.7.2 (DTSTAMP «MUST be specified in the UTC time format») y §8.1 (extensión «ics»). También §3.6: con DATE-TIME y sin DTEND, «the event ends on the same calendar date and time of day specified by the "DTSTART" property» (no ocupa ninguna noche).

**Al programa:** una reserva del 3 al 6 (salida el 6) es `DTSTART;VALUE=DATE:…03` y `DTEND;VALUE=DATE:…06`: la noche del 6 queda libre. El día de salida no solapa con la entrada de otra reserva. Lector y escritor propios con la biblioteca estándar (ninguna librería nueva), con pruebas de plegado, UID repetido y fechas con y sin hora.

## 4. Calendarios de Airbnb, Booking.com y Vrbo (ayudas oficiales, leídas el 14/12/2026)

| Plataforma | Exportar | Importar | Cada cuánto | Qué trae |
|---|---|---|---|---|
| Airbnb ([ayuda 99](https://www.airbnb.com/help/article/99)) | Enlace para pegar en la otra web («we'll give you a URL») | Por enlace: «Make sure the URL ends in .ics, because other URLs won't work»; no dice nada de archivo | «automatically updates every 3 hours»; botón de actualizar con límite | Noches reservadas y bloqueadas; no dice si lleva nombre ni número de reserva |
| Vrbo ([importar](https://help.vrbo.com/articles/How-do-I-import-my-iCal-or-Google-calendar), [exportar](https://help.vrbo.com/articles/Export-your-reservation-calendar), [hoja de Expedia](https://host.expediagroup.com/content/dam/unified/partner/documents/one-pagers/iCal_onepager_en-us.pdf)) | Enlace («Copy URL») y también **descarga del archivo** («download the calendar file and manually import it») | Por enlace, «up to five calendars per property»; si empieza por `webcal`, cambiarlo a `https` | En la app «every 30 minutes»; lo importado «may take up to 20 minutes» | Fechas bloqueadas; no habla de nombre ni de número |
| Booking.com ([comunidad de socios](https://partner.booking.com/en-gb/community/new-bookingcom/cant-sync-calendar-airbnb), [requisitos](https://partner.booking.com/zh-tw/user/5491)) | «Import/Export Calendar» en la extranet (no se ha leído un artículo oficial completo) | Por enlace iCal | No dicho; un empleado de Booking: «sync is not in real time and double bookings can happen» | No dicho |

Requisitos de Booking para tener esa opción (página de socios): «20 room types or fewer, and a maximum of one unit per room type», sin channel manager ni PMS por XML, «a maximum of one active rate plan». Vrbo y Expedia: quien use un programa de terceros conectado no puede usar la sincronización del panel.

**Al programa (AL3):** las tres plataformas dan un **enlace .ics**; solo Vrbo dice que se puede descargar el archivo. Ninguna dice que el calendario traiga el nombre del huésped: lo que entra es un **bloqueo de fechas** que el dueño completa a mano (quién viene) para el parte. Por eso AL3 tal como estaba escrito («las reservas entran solas») no se puede prometer: entran las **fechas**, no la reserva con sus viajeros. Ninguna sincronización es al instante: el aviso de solape es obligatorio. Conectarse al enlace es salir a internet; D-044 (conexiones, fase E) **no está escrita**, así que A3 hace archivo y deja el enlace preparado y apagado (pregunta en docs/21).

## 5. Lo que no se ha leído
- Formato y códigos de SES.Hospedajes (ver 2), la Orden INT/1922/2003 y la Ley Orgánica 4/2015.
- Normativa turística autonómica (registro de viviendas de uso turístico, número de registro en los anuncios, hojas de reclamaciones) ni el Registro Único de Arrendamientos del Real Decreto 1312/2024, de 23 de diciembre (BOE-A-2024-26931; solo se ha comprobado en la API del BOE que existe, el texto no se ha leído): no se comprueba nada de eso. Antes de la auditoría conviene leer el RD 1312/2024, porque puede pedir un número de registro en cada unidad.
- La documentación de conexión de Airbnb, Booking y Vrbo para programas (API): solo para socios con contrato; no se usa.
- Tasa turística (Cataluña, Baleares y otras): no leída; no se calcula.
- Reglamento del IVA y consultas de la DGT sobre qué es «servicio complementario propio de la industria hotelera»: no leídos.
