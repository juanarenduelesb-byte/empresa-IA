# Diagnóstico de Esclusa a 18/12/2026

Para preparar el modelo de precios. Escrito por Claude con lo que hay en el repositorio. Cada punto dice si es **hecho** (está en el repositorio, con dónde), **hipótesis** (deducción sin medir) o **propuesta** (lo que haría Claude). Catálogo de lo construido: [docs/37](37-catalogo-herramientas.md). Los avances de los programas (punto 2 de las cinco líneas y apartado 2) están al día a 24/12/2026; lo demás es del 18/12.

## En cinco líneas

1. **Hecho:** 0 clientes, 0 ingresos, ningún precio propio y la sociedad sin constituir.
2. **Hecho:** hay mucho producto hecho con datos inventados. Clínicas y centros está casi terminado; Taller, Reformas y Alojamientos, por encima de la mitad; Concesionario, Presupuestos y Gestión se pueden ver en pruebas, sin activar; Facturas, los complementos con IA y Hostelería, sin empezar.
3. **Hecho:** lo que falta para vender Centros casi nunca es código. Falta lo de fuera: VERI*FACTU, asesor fiscal, abogado, instalador firmado y la sociedad.
4. **Hipótesis:** el mayor riesgo es la dispersión. Hay dos negocios distintos en marcha (consultoría para empresas medianas reguladas y programas de pago único para pymes pequeñas), con un solo socio construyendo.
5. **Propuesta:** fijad primero el precio de un solo producto que se pueda vender en febrero, y medidlo con clientes reales antes de poner precio al resto.

## 1. Dinero y estructura

| Punto | Estado | Tipo | Dónde |
|---|---|---|---|
| Clientes e ingresos | 0 | Hecho | CLAUDE.md, informes |
| Precios propios | Ninguno. La hoja de precio y caja tiene los parámetros vacíos a propósito | Hecho | `knowledge/administracion-finanzas/hojas/precio-y-caja.xlsx` |
| Modelo de programas de Álvaro | BP a 24 meses de licencias de pago único con los precios del competidor; revisado y corregido el 18/12 (v4) | Hecho | [`negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.md`](../negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.md) |
| Plazo para fijar precios | docs/00 decía «antes del 11/12/2026»: **vencido**. La hoja pone la tarifa de socio antes del 29/01/2027 | Hecho | docs/00, hoja «Parámetros» |
| Forma jurídica | Propuesta: SL de dos socios, a hablar con el gestor antes del 08/01/2027 | Hecho | docs/27 |
| Reparto entre socios | Pendiente de confirmar | Hecho | CLAUDE.md |
| Costes fijos, horas por fase, saldo de caja | Sin datos | Hecho | hoja «Parámetros» |

**Lo que significa:** el modelo de precios no se puede apoyar en costes medidos, porque no hay ninguno. Hoy solo se puede apoyar en el precio del competidor y en hipótesis de horas.

## 2. Producto

| Línea | Avance | Qué falta | Tipo |
|---|---|---|---|
| Clínicas y centros (8 sectores, un solo programa) | 60 de 71 líneas hechas al 10/12; ninguna sin hacer | VERI*FACTU (9 líneas), remesa SEPA validada, revisión humana del producto, instalador firmado y base cifrada en el ordenador | Hecho ([CIERRE](../servicios/clinicas-y-centros/CIERRE.md)) |
| Taller | 14 de 21 hechas, 6 a medias | VERI*FACTU, peritaciones, recorrido completo, revisión por un dueño de taller | Hecho |
| Reformas | 12 de 20 hechas, 4 a medias | Presupuesto con IA, BC3, lectura de facturas, VERI*FACTU | Hecho |
| Alojamientos | 11 de 21 hechas, 9 a medias | Parte a SES.Hospedajes, VERI*FACTU, abogado, revisión por un dueño | Hecho |
| Concesionario | 0 de 18 hechas, 17 a medias | Que los socios lo activen, asesor, abogado, VERI*FACTU, revisión por un compraventa | Hecho |
| Presupuestos | 13 de 16 hechas, 2 a medias | Que los socios lo activen (D-057), un modelo de IA, cronómetro con una persona | Hecho |
| Gestión | 9 de 16 hechas, 5 a medias | Que los socios lo activen (D-062), asesor fiscal, VERI*FACTU, facturar una señal o una parte | Hecho |
| Facturas, Recepcionista, Lectura IA, Hostelería | 0 hechas | Todo | Hecho |
| Consultoría por fases | Oferta definida; el proceso de referencia (D-011) se recorre entero con la IA simulada | Terminarlo antes del 12/02/2027 | Hecho |
| Servicios a medida (10) | Propuesta (D-053), nada construido | Aprobación de los socios | Hecho |

**Lo que significa (hipótesis):** el único producto que podría venderse en febrero es Centros. Taller y Reformas necesitan unas semanas más. Lo demás no se puede poner a la venta en 2027 sin abandonar otra cosa. (Escrito el 18/12. Desde entonces han avanzado Presupuestos, Gestión y Concesionario; los tres siguen sin activar y ninguno lo ha visto un cliente.)

## 3. Mercado y competencia

- **Hecho:** el competidor analizado publica 17 programas de pago único entre 190 € y 1.690 € más IVA, publicados desde el 25/11/2026 ([análisis](../servicios/00-analisis-competidor.md)).
- **Hecho:** sus puntos débiles a la vista son el instalador sin firmar, la falta de declaración responsable de VERI*FACTU, ningún dato sobre cifrado de datos de salud y ninguna devolución.
- **Hecho:** hay un estudio de Álvaro sobre 75 pymes en cinco sectores (`knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/`). No hay entrevistas con precio aceptado ni ninguna disposición a pagar medida.
- **Hipótesis:** sus precios sirven de techo psicológico para pymes pequeñas, no de referencia para la consultoría a empresas medianas reguladas. Son mercados distintos.

## 4. Equipo y forma de trabajar

- **Hecho:** dos socios. Juan construye y Álvaro lleva los clientes. La oficina tiene 34 puestos de agentes: 24 en servicio, 5 en retoque y 5 fusionados. Trabajan en tandas nocturnas programadas.
- **Hecho:** hay 54 decisiones registradas: 23 aprobadas y 25 en propuesta. Hay preguntas abiertas para asesor fiscal y abogado (docs/21).
- **Hipótesis:** el cuello de botella no es construir, porque los agentes producen deprisa. Lo es lo que solo pueden hacer los socios: aprobar, hablar con clientes, contratar al asesor y al abogado, y comprar el certificado de firma.

## 5. Riesgos, de mayor a menor

1. **Dispersión (hipótesis, alta).** Se mantienen a la vez la consultoría (D-011), cinco familias de programas (D-050, D-051) y servicios a medida (D-053). Cada familia nueva retrasa que algo esté listo para vender.
2. **VERI*FACTU (hecho).** Es obligatorio para las sociedades el 1/1/2027 y para el resto el 1/7/2027 (fechas según docs/fuentes y el análisis del competidor). Si un programa factura, lo vende un productor que firma su declaración responsable por versión. Sin sociedad y sin asesor no se puede vender un programa con facturación.
3. **Precio sin validar (hecho).** No hay ninguna conversación con un cliente en la que se haya dicho un precio.
4. **Datos de salud (hecho).** Cuatro sectores de Centros tratan categorías especiales del RGPD. Los documentos legales siguen en borrador, pendientes del abogado.
5. **Mantener el pago único (hipótesis).** Los cambios de ley (VERI*FACTU, IVA, partes de viajeros) cuestan trabajo cada año. Con un precio de pago único, ese coste no tiene quien lo pague.

## 6. Qué haría Claude con los precios (propuesta)

- **Separad los dos negocios en el modelo:** una hoja para la consultoría (por fase, con la tarifa de socio y las horas) y otra para los programas (licencia más mantenimiento). No mezcléis sus márgenes.
- **Programas:** no compitáis por precio con un competidor de dos semanas. Usad su lista como referencia y añadid lo que él no tiene y se puede comprobar: instalador firmado, declaración de VERI*FACTU, cifrado e instalación con migración de datos. Una cuota anual de mantenimiento legal cubre el riesgo 5. Probad dos o tres precios en las primeras conversaciones y apuntad la respuesta.
- **Consultoría:** el precio sale de las horas por fase, y esas horas no se conocen. Poned una tarifa provisional, medid el primer diagnóstico y corregid. El piloto con pago 50/50 exige margen suficiente para absorber la mitad que puede no cobrarse.
- **Antes de fijar nada:** decidid cuál es el producto de febrero. Si es Centros, el precio de Centros es el único urgente.

## Lo que este diagnóstico no sabe

Costes reales, horas reales, disposición a pagar, cuánto tiempo puede dedicar cada socio y cuánto cuesta el modelo de IA por cliente. Todo eso se mide; no se adivina.
