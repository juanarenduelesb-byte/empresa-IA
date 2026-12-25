# Lista de terminado: Empresas y autónomos

Todo lo que promete el competidor para cada programa (su web, 03/12/2026), con nuestras palabras. Un programa está terminado cuando cada línea está en ✔ con prueba y captura, con la estética de [ESTILO.md](../clinicas-y-centros/ESTILO.md) y el listón de producto de [clinicas-y-centros/TERMINADO.md](../clinicas-y-centros/TERMINADO.md). Esta familia se empieza cuando la anterior esté terminada ([PLAN-NOCHES.md](../PLAN-NOCHES.md)). Se pueden añadir cosas; quitar, no.

Estados: ✘ no hecho · ◐ a medias · ✔ hecho, con pantalla y prueba.

## Gestión (facturación, gastos e impuestos para autónomos y pymes)

Perfil `gestion` del programa de centros, en preparación (D-062, propuesta). Plan: [gestion/README.md](gestion/README.md). Norma leída: [gestion/normativa.md](gestion/normativa.md).

| # | Qué tiene que hacer | Cómo se comprueba | Estado |
|---|---|---|---|
| GE1 | Facturas con varios tipos de IVA, retención de IRPF y VERI*FACTU | Una factura al 21 y al 10 % lleva base, tipo y cuota de cada uno (RD 1619/2012, art. 6.2.c); la retención no cambia el total | ◐ varios IVA y retención, hechos (`test_gestion_gt1.py`); VERI*FACTU, apagado |
| GE2 | Presupuestos con seguimiento automático y facturas periódicas que se emiten solas. **Lo que se promete:** el seguimiento de Presupuestos, y las periódicas **preparadas**, que aprueba una persona: emitir es un acto fiscal | Un presupuesto que se cobra cada mes, tres meses, seis o año; cada periodo se factura una vez y por lo aceptado; sin aprobar no hay factura | ◐ lo que se promete, hecho (E2, 25/12, `test_gestion_e2.py`, [captura](../../docs/informes/capturas/2026-12-25/e2-cuotas-1440.png)); emitirse solas, no, a propósito |
| GE3 | Las facturas de proveedores que llegan por correo se registran solas | Es el complemento de lectura con IA | ✘ (del correo se guardan en la carpeta vigilada; de ahí, las electrónicas se leen solas y las apunta una persona: FA4 y FA5) |
| GE4 | Avisos de cobro automáticos. **Lo prometible ahora:** el aviso preparado, que manda una persona | Lista de vencidas con su mensaje; nada sale solo | ◐ lo prometible, hecho (GT3); automático, no |
| GE5 | IVA (303), IRPF (130) y retenciones (111) calculados, y libros para la gestoría. **Lo prometible ahora:** los libros; los modelos esperan al asesor | Las columnas de la Orden HAC/773/2019, arts. 2 y 3 | ◐ los libros, hechos (GT3); los modelos, no |

**Añadido en GT0 (24/12/2026)**, por la norma leída o por lo que hace falta para trabajar con ello:

| # | Qué tiene que hacer | Cómo se comprueba | Estado |
|---|---|---|---|
| GE6 | **Factura desde el presupuesto aceptado**, sin volver a teclear, con las opciones que eligió el cliente | Lo facturado es, al céntimo, lo aceptado; un presupuesto no se factura dos veces | ✔ (GT1, [captura](../../docs/informes/capturas/2026-12-24/gt1-hacer-la-factura-1440.png)) |
| GE7 | **Rectificativa** que deja facturar otra vez el mismo presupuesto | Serie propia y motivo (RD 1619/2012, art. 15.4 y 6.1.a.2.º) | ✔ (GT1) |
| GE8 | **Gastos** con proveedor, NIF, número, base, cuota, retención, categoría y justificante | El mismo número del mismo proveedor avisa; corregir no borra | ✔ (GT2, `test_gestion_gt2.py`, [captura](../../docs/informes/capturas/2026-12-24/gt2-apuntar-un-gasto-1440.png)) |
| GE9 | **Qué me deben y qué debo**: vencimientos, cobros y pagos a medias | Pendiente = total menos retención menos cobrado; entre empresas, 30 días si no se pactó otra cosa y nunca más de 60 (Ley 3/2004, art. 4) | ✔ (GT3, `test_gestion_gt3.py`, [captura](../../docs/informes/capturas/2026-12-24/gt3-cobros-y-pagos-1440.png)) |
| GE10 | **Retención del 1 %** para quien está en módulos y trabaja para una empresa | RD 439/2007, art. 95.6, en el presupuesto y en la factura | ✔ (GT1 en la factura; E2, 25/12, en Presupuestos, `test_gestion_e2.py`) |
| GE11 | **Facturar por partes** un presupuesto (E1, 25/12): una señal ya cobrada, una parte hecha y la final, que descuenta lo anterior | Entre todas suman lo aceptado al céntimo y por cada tipo de IVA; la señal pide el día en que se cobró (Ley 37/1992, art. 75.Dos; RD 1619/2012, arts. 2.1 y 6.1.i) y apunta su cobro una vez | ✔ (`test_gestion_e1.py`, [la señal](../../docs/informes/capturas/2026-12-25/e1-senal-1440.png), [la final](../../docs/informes/capturas/2026-12-25/e1-factura-final-1440.png) y [el móvil](../../docs/informes/capturas/2026-12-25/e1-movil.png)). Un extra sigue pidiendo su propio presupuesto |
| GEP1 | «Hoy»: facturas por hacer, vencidas, pagos de la semana y gastos sin justificante | Prueba y captura por rol | ✔ (GT3, [captura](../../docs/informes/capturas/2026-12-24/gt4-hoy-1440.png); el colaborador no lo recibe) |
| GEP2 | De un presupuesto aceptado a la factura en PDF, **medido** (objetivo, hipótesis: menos de un minuto) | Toques y tiempo en 1440 y 820 | ◐ 4 toques, 7 si falta el NIF ([auditoría](gestion/AUDITORIA.md)); falta medir a una persona |
| GEP3 | Demo rica e inventada, con facturas en todos los estados | Cada tarjeta de «Hoy» tiene algo | ✔ (GT4, `test_gestion_gt4.py`) |
| GEP4 | Recorrido de un día, con capturas | [AUDITORIA.md](gestion/AUDITORIA.md) | ✔ (GT4) |
| GEP5 | Revisión «¿parece un producto de 10.000 €?» por una persona, mejor un autónomo | Los socios | ✘ |

## Facturas (las facturas de proveedores, leídas solas)

Módulo `facturas` de Gestión (D-066, propuesta) y programa suelto (perfil `facturas`, D-067, propuesta), en preparación los dos. La factura electrónica se lee sola; de un PDF o una foto, los datos los copia una persona: ver [facturas/README.md](facturas/README.md) y [lo leído](facturas/normativa.md).

| # | Qué tiene que hacer | Estado |
|---|---|---|
| FA1 | Arrastrar PDF o fotos y la IA saca proveedor, NIF, fecha, base, IVA, IRPF y total | ◐ E3 (25/12): se arrastran y una persona copia los datos con el documento al lado (los PDF se abren aparte). El lector está **apagado**: `facturas_recibidas.py` admite uno y nadie se lo pasa ([captura](../../docs/informes/capturas/2026-12-25/e3-revisar-1440.png)). Para ✔: elegir proveedor, coste y contrato, y medirlo con facturas de verdad |
| FA2 | Comprueba que los importes cuadran | ✔ E3 (25/12): bases, cuotas y retención contra el total que pone el papel; si no cuadra, no se apunta (`test_facturas_recibidas_e3.py`) |
| FA3 | Envío a un programa contable (el competidor lo sube a Holded con el PDF) | ◐ E3 (25/12): un ZIP con los dos libros, las facturas y los justificantes de cada periodo, que manda una persona. No sube nada a ningún programa |
| FA4 | Carpeta vigilada: lo que se guarda ahí se lee solo | ✔ E3 (25/12): lo que se guarda en `facturas-por-revisar` aparece al abrir la bandeja; el programa no mueve ni borra nada ([captura](../../docs/informes/capturas/2026-12-25/e3-bandeja-1440.png)). Las electrónicas se leen solas (FA5); el resto depende de FA1 |
| FA5 | **Leer la factura electrónica sin IA** (añadido en E3): Facturae 3.2, 3.2.1 y 3.2.2, y UBL 2.1 | ✔ E3 (25/12): rellena proveedor, NIF, número, fechas, IVA, retención y total, enseña el archivo como una factura y avisa de lo que no sabe apuntar o de si va a nombre de otro. La apunta una persona (`test_factura_electronica_e3.py`, [captura](../../docs/informes/capturas/2026-12-25/e3-electronica-1440.png)). No comprueba la firma, y falta probarlo con facturas de verdad |
| FA6 | **Programa suelto** (añadido en E3), para quien no quiere presupuestos ni agenda | ✔ E3 (25/12): perfil `facturas` con su «Hoy», gastos, pagos, ZIP para la gestoría y demo; lo demás, cerrado con prueba ([Hoy](../../docs/informes/capturas/2026-12-25/e3-suelto-hoy-1440.png), [móvil](../../docs/informes/capturas/2026-12-25/e3-suelto-movil.png)). Sin activar |

## Presupuestos (presupuestos profesionales en minutos)

Perfil `autonomo` del programa de centros (D-057, propuesta). Norma leída: [presupuestos/normativa.md](presupuestos/normativa.md).

| # | Qué tiene que hacer | Cómo se comprueba | Estado |
|---|---|---|---|
| PR1 | Describes el trabajo y la IA prepara el presupuesto con tus tarifas | La descripción pasa a borrador; el precio sale siempre de la tarifa, nunca del modelo; lo que no encaja queda sin precio y marcado. En pruebas, modelo simulado | ◐ B4 (22/12): `presupuestos_ia.py`, con el modelo **apagado** (el programa no trae ni llama a ninguno) y uno simulado en `tests/centros/test_presupuestos_b4.py`. El modelo no ve ni puede devolver precios; lo que no encaja queda sin precio, y no se presenta hasta revisar cada línea. Para ✔: decidir proveedor, coste y contrato de encargado (D-057), y medirlo con descripciones de verdad |
| PR2 | PDF con tu logo listo para enviar | El archivo se abre, lleva el logo y dice lo mismo que el documento guardado | ✔ B2 (22/12): `pdf_sencillo.py`, sin librería nueva, con logo, desistimiento y firma; sale de lo guardado y se comprueba con `pdftotext`; `tests/centros/test_presupuestos_b2.py`. No es PDF/A ni etiquetado para lectores de pantalla |
| PR3 | Seguimiento: avisa de los que esperan respuesta y se recuerdan con un clic | Lista de los que esperan y los que caducan; recordatorio preparado, que manda la persona | ✔ B3 (22/12): `presupuestos_seguimiento.py`, migración `presupuestos_seguimiento`; toca recordar a los 5 días sin noticias (hipótesis; se cambia), mensaje preparado para WhatsApp, correo o llamada; `tests/centros/test_presupuestos_b3.py`. **Lo manda la persona**, y no se sabe si el cliente lo ha leído |

**Añadido en B0 (22/12/2026)**, por lo que ya hacen los programas conocidos (fuentes abajo) o por lo que pide la norma leída:

| # | Qué tiene que hacer | De dónde sale | Estado |
|---|---|---|---|
| PR4 | **Tarifas propias**: servicio, unidad, precio sin IVA y grupo; importar y exportar CSV | Holded («productos, servicios, impuestos y descuentos detallados»). Reutiliza el banco de precios de Reformas (RE8) | ✔ B1 (22/12): banco de precios de Reformas con el nombre de «Tarifas», código automático si no se escribe, importar en Gestión y descargar CSV; `tests/centros/test_presupuestos_b1.py`. Desde B5 basta con el texto y el precio |
| PR5 | **Presupuesto a mano**: líneas de la tarifa o escritas, cantidad, descuento por línea y en el total, IVA por línea que elige el autónomo, retención de IRPF, total con impuestos | Holded («descuentos porcentuales o fijos por partida o en el total»); RDLeg 1/2007, art. 60.2.c; RD 439/2007, art. 95.1 | ✔ B1 (22/12): `presupuestos.py`, migración `presupuestos`; `tests/centros/test_presupuestos_b1.py`. Sin descuento de importe fijo (abajo) |
| PR6 | **Numeración propia y versiones**: cambiar uno ya presentado crea otra versión; la anterior se conserva y se ve qué cambió | Holded («su propia secuencia de numeración, separada de las facturas» y «Compara versiones lado a lado») | ✔ B1 (22/12): P-año-número al presentar por primera vez; lo presentado no cambia (la base) y «Qué cambió» compara cada versión con la anterior; `tests/centros/test_presupuestos_b1.py` |
| PR7 | **Validez**: caduca solo y nunca se acepta por silencio; se puede repetir con precios de hoy | Holded («fechas de validez»); RDLeg 1/2007, art. 101.1; RD 58/1988, art. 3.1 | ✔ B1 (22/12): 30 días si no dice otra cosa; caducado no es aceptado; «Repetir» copia a precios de hoy y dice cuáles han cambiado; `tests/centros/test_presupuestos_b1.py` |
| PR8 | **Líneas opcionales** que el cliente elige al firmar | Jobber («optional add-ons») | ✔ B1 y B2 (22/12): no suman, y el cliente las marca al aceptar; `tests/centros/test_presupuestos_b1.py` y `tests/centros/test_presupuestos_b2.py` |
| PR9 | **Aceptación con firma en la pantalla**, con copia para el cliente | Holded («aceptar presupuestos con firma digital»); Jobber (ayuda, «Quote approvals»); RDLeg 1/2007, art. 99.2 | ✔ B2 (22/12): firma con el dedo, o en papel con su fecha; texto con la huella del presupuesto; lo aceptado no cambia (la base); `tests/centros/test_presupuestos_b2.py`. Es una firma dibujada, no una firma electrónica avanzada: lo mira el abogado |
| PR10 | **Firma en casa del cliente**: información y formulario de desistimiento, y su petición expresa si quiere que se empiece antes | RDLeg 1/2007, arts. 92.2.a, 97.1.j, 99, 102 a 104 y anexo I. Ninguna de las páginas leídas lo menciona | ✔ B1 y B2 (22/12): seis casos según quién contrata y dónde firma; información y formulario del anexo I; la petición de empezar antes (99.3) y «No empieces hasta…» en «Hoy»; `tests/centros/test_presupuestos_b1.py`, `tests/centros/test_presupuestos_b2.py` y `tests/centros/test_presupuestos_b3.py`. Desde el repaso, también se apunta si el cliente desiste (`tests/centros/test_presupuestos_repaso_refuerzo.py`). Borrador para abogado |
| PR11 | **Por qué se perdieron**: motivo al rechazar y cuántos se aceptan, en número y en importe | Billin («pendiente, aceptado, rechazado o facturado»); el motivo es nuestro | ✔ B3 (22/12): motivo al darlo por perdido y «Cómo van», con el porcentaje sobre los decididos y los caducados aparte; `tests/centros/test_presupuestos_b3.py` |

**Listón de producto:**

| # | Qué tiene que pasar | Estado |
|---|---|---|
| PRP1 | «Hoy»: esperan respuesta, caducan esta semana, recordatorios por mandar, aceptados por empezar e importe en el aire. El colaborador, sin clientes ni importes | ✔ B3 (22/12): `presupuestos_seguimiento.hoy`; el colaborador solo ve sus citas de hoy; `tests/centros/test_presupuestos_b3.py` |
| PRP2 | Un presupuesto de seis líneas, de cero a PDF, **medido** en 1440 y 820 (objetivo, hipótesis: menos de 3 minutos) | ◐ B5 (22/12): 8 toques y 114 teclas en 1440 y en 820; para una persona, **estimado** entre un minuto y medio y tres minutos. Falta el cronómetro ([AUDITORIA](presupuestos/AUDITORIA.md)) |
| PRP3 | Demo rica e inventada: un autónomo de oficio, unas 40 tarifas y unos 25 presupuestos en todos los estados | ✔ B5 (22/12): `presupuestos_demo.py`: electricista inventada, 41 tarifas y 25 presupuestos en todos los estados, con logo, firmas, dos versiones y seguimiento; `tests/centros/test_presupuestos_b1.py` y `test_presupuestos_b2.py` |
| PRP4 | Recorrido de un día como titular, administración y colaborador, con capturas en 1440 y 820 | ✔ B5 (22/12): recorrido en 1440 y 820 con sus capturas; seis fallos, los seis arreglados ([AUDITORIA](presupuestos/AUDITORIA.md), `tests/centros/test_presupuestos_b5.py`) |
| PRP5 | Revisión «¿parece un producto de 10.000 €?» por una persona, mejor un autónomo | ✘ |

### Lo que Presupuestos no promete (y por qué)
- **Facturar.** Ni factura, ni ticket, ni cobro: es lo que lo deja fuera de VERI*FACTU. Los cuatro programas leídos convierten el presupuesto en factura con un clic, y **es lo primero que va a echar de menos un cliente**: hoy tiene que volver a teclearlo en su programa. Está en Gestión desde el 24/12/2026 (GE6), sin activar.
- **Aceptar por internet y saber si el cliente lo ha abierto** (Holded, Billin, STEL Order y Jobber): necesita el puente de la fase E. Aquí se firma en la pantalla del autónomo o se apunta que aceptó con papel.
- **Mandar solo.** El correo o el WhatsApp se abren preparados y los manda la persona.
- **Descuento de un importe fijo:** solo porcentajes; con varios tipos de IVA habría que repartirlo y no se ha pensado cómo se explica.
- **Decidir el IVA:** lo elige el autónomo.

### Fuentes de Presupuestos (leídas el 22/12/2026, B0)
Páginas comerciales de los fabricantes, sin comprobar en el programa. No se copian textos ni diseño.
- Holded: https://www.holded.com/es/programa-facturacion/presupuestos — borrador, enviado, visto y aceptado; validez y «recordatorios automáticos de seguimiento»; descuentos; versiones; numeración aparte; firma; pasar a factura con un clic. No habla de partidas opcionales ni de IA para redactar.
- Billin (ahora TS Facturas): https://www.billin.net/creacion-presupuesto/ — «pendiente, aceptado, rechazado o facturado», saber si se ha «recibido y visto», descuentos por línea. No menciona firma, versiones ni recordatorios.
- STEL Order: https://www.stelorder.com/erp/autonomo/ — «Presupuestos en segundos», «acuse de lectura», precios por cliente. No detalla estados ni validez.
- Quipu: https://getquipu.com/es/crear-presupuestos-gratis-online — solo dice que convierte presupuestos en facturas.
- Jobber (EE. UU. y Canadá): https://getjobber.com/features/quotes — opcionales, seguimiento automático de los que se han quedado callados, aprobación del cliente. La ayuda (https://help.getjobber.com/hc/en-us/articles/115012715008) se leyó por resumen, no literal: al editar uno aprobado se quita la firma y se guarda la versión anterior.
- **Lo que esto dice del producto (opinión):** salvo la IA con tarifas propias y el desistimiento, nada de la lista es nuevo; los cuatro españoles ya hacen presupuestos y además facturan. Vender Presupuestos suelto es difícil; tiene más sentido como puerta de entrada a Gestión. Es una hipótesis para Álvaro.
