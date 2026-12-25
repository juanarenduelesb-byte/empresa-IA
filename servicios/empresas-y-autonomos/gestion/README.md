# Gestión

Facturas, gastos y cobros para autónomos y pymes. Familia: [Empresas y autónomos](../README.md).

- **Estado (24/12/2026, GT0):** lista, norma y plan hechos. **No hay código todavía.** La decisión de arquitectura es la D-062, en propuesta.
- **Referencia del mercado:** el competidor analizado lo vende a 650 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Datos sensibles:** alta, son impuestos.
- **Norma leída:** [normativa.md](normativa.md). **Lista de terminado:** [TERMINADO.md](../TERMINADO.md#gestión-facturación-gastos-e-impuestos-para-autónomos-y-pymes).

## La idea en una frase
Del presupuesto que ya firmó el cliente sale la factura sin volver a teclear, y el autónomo ve en una pantalla qué le deben y qué debe.

## Lo que no se puede hacer sin asesor (dicho antes de construir)

| Qué | Por qué se para |
|---|---|
| Emitir facturas de verdad con el programa | VERI\*FACTU está apagado y falta la declaración responsable del productor. Hasta entonces, solo demo |
| Modelos 303, 130 y 111 | Dependen de qué gasto es deducible, de las amortizaciones, de la prorrata y de cómo tributa cada uno. Se entregan **libros**, no modelos |
| Decir qué gasto es deducible | Lo pone la gestoría; la columna del libro sale vacía y con aviso |
| Facturar sin IVA por algo que no sea una exención con su artículo | Inversión del sujeto pasivo y lo no sujeto se paran con un aviso |
| Reclamar intereses de demora o los 40 € | El programa avisa del retraso; reclamar lo decide una persona |

Las preguntas para el asesor están al final de [normativa.md](normativa.md).

## Qué se reutiliza y qué no

| Pieza que existe | Se usa tal cual | Lo que le falta para Gestión |
|---|---|---|
| Presupuestos (`presupuestos.py`, `presupuestos_firma.py`) | Clientes, tarifas, versiones, firma, PDF, seguimiento | Nada (la retención del 1 %, desde E2) |
| Facturación común (`facturacion.py`, migración 0005) | Series por año sin huecos, factura que no se cambia, rectificativa, enganche con VERI\*FACTU | **Guarda un solo tipo de IVA por factura** y cantidades enteras con el IVA dentro. Un presupuesto lleva varios tipos, decimales, descuentos y precios sin IVA |
| Certificaciones de Reformas (`certificacion_obra.py`) | El modelo a seguir: factura común más un documento propio con sus líneas, su texto y su huella; cobros a medias que se anulan sin borrarse | Es de obras: no se comparte la tabla, se copia el patrón |
| Gastos del centro (`gastos.py`) | Adjunto por su huella, corregir sin borrar, categorías, IVA desglosado | NIF del proveedor, número de recepción, retención soportada, vencimiento y pagos a medias |
| Proveedores del Taller (migración 0039) | La ficha del proveedor | El NIF y el domicilio, si faltan |

## Arquitectura propuesta (D-062)

1. **Un perfil nuevo, `gestion`, en preparación.** Lleva los módulos de Presupuestos y uno propio. El perfil `autonomo` no cambia: sigue sin poder facturar, y quien solo quiera presupuestos no compra una herramienta de facturación.
2. **La factura es la común.** Una factura con un solo tipo se guarda como hoy. Con varios, una tabla nueva (`factura_iva`) guarda base, tipo y cuota de cada uno. Todo lo que hoy lee «el tipo de la factura» (libro de emitidas, resumen trimestral, registro de VERI\*FACTU y lista de facturas) pasa a leerlo de un único sitio que sabe de las dos formas. **Es la parte con más riesgo: la comparten los trece perfiles**, y se hace primero y sola.
3. **Un documento propio** (`gestion_factura` y sus líneas) con precio sin IVA, cantidad con decimales, descuento, retención, fecha del trabajo, vencimiento, texto y huella.
4. **Cobros y pagos** en tablas propias. Se anulan con su motivo; no se borran.
5. **Sin librerías ni tecnología nueva.** El PDF sale con `pdf_sencillo.py`.

## Plan

| Tarea | Qué queda hecho | Lo que la da por buena |
|---|---|---|
| **GT1a** ✔ | Varios tipos de IVA por factura en la facturación común | Las pruebas de los demás perfiles, sin tocar ninguna; el libro y el resumen cuadran con una factura al 21 y al 10 % |
| **GT1b** ✔ | Factura desde el presupuesto aceptado, con retención, PDF y rectificativa | Ningún dato se teclea dos veces; lo facturado es, al céntimo, lo aceptado; no se factura dos veces |
| **GT2** ✔ | Gastos con proveedor, NIF, base, cuota, retención, categoría y justificante | El mismo gasto dos veces avisa (proveedor y número); corregir no borra |
| **GT3** ✔ | «Qué me deben y qué debo», cobros y pagos a medias, libros en CSV | Las columnas de la Orden HAC/773/2019; lo pendiente es siempre total menos cobrado, y nunca negativo |
| **GT4** ✔ | Un día de un autónomo, de presupuesto a cobro, con capturas | Como los demás programas: 1440, 820 y móvil |

**Aviso de tamaño:** la lista de la noche pone GT1 como una tarea. Son dos: GT1a toca lo que usan todos y conviene subirla sola.

**Hecho en GT1 (24/12/2026).** `gestion_factura.py`, `rutas_gestion.py`, `web/gestion.js` y la migración 0073. El perfil está en [perfil.json](perfil.json), sin activar: para probarlo hay que copiarlo a `centros/perfiles/preparacion/gestion.json`. Las líneas no se copian (son las del presupuesto aceptado, que ya no cambian), así que `gestion_factura` guarda solo lo demás. Capturas: [hacer la factura](../../../docs/informes/capturas/2026-12-24/gt1-hacer-la-factura-1440.png), [la factura](../../../docs/informes/capturas/2026-12-24/gt1-factura-1440.png) y [en el móvil](../../../docs/informes/capturas/2026-12-24/gt1-movil.png). **Límites:** no comprueba que el NIF esté bien escrito; se factura el presupuesto entero, no a trozos; sin factura de señal; si el trabajo final no es lo presupuestado hay que hacer otro presupuesto.

**Hecho en GT2 (24/12/2026).** `gestion_gasto.py` y la migración 0074. Tabla propia: la de gastos del centro no tiene NIF, retención ni varios IVA, y cambiarla tocaba los trece perfiles. Capturas: [apuntar](../../../docs/informes/capturas/2026-12-24/gt2-apuntar-un-gasto-1440.png), [lista](../../../docs/informes/capturas/2026-12-24/gt2-gastos-1440.png) y [móvil](../../../docs/informes/capturas/2026-12-24/gt2-movil.png). **Límites:** no admite abonos ni facturas en negativo de un proveedor; se teclea la base y la cuota a mano (la foto se guarda, no se lee).

**Hecho en GT3 y GT4 (24/12/2026).** `gestion_cuentas.py`, `gestion_demo.py` y la migración 0075. Los cobros cuelgan del presupuesto y los pagos del número de recepción: rectificar una factura o corregir un gasto no los pierde. El recorrido completo, lo arreglado y lo que sigue mal están en [AUDITORIA.md](AUDITORIA.md).

**Hecho en E1 (25/12/2026): facturar por partes.** `gestion_parte.py` (las cuentas y el texto) y la migración `gestion_partes`. Al hacer una factura se elige: todo el trabajo, una **señal** que ya se ha cobrado, una **parte** hecha o, si ya hay algo facturado, **lo que queda**. La final lleva el trabajo entero y descuenta cada factura anterior por su número. Reglas:
- La señal pide el día en que llegó el dinero y deja su cobro apuntado. Sin cobrar no se factura: el IVA nace con el cobro (Ley 37/1992, art. 75.Dos).
- Entre todas nunca pasan de lo aceptado. Lo comprueba el programa y también la base de datos.
- Para corregir una señal que ya está descontada, primero se rectifica la final. Si la señal se vuelve a hacer, el programa **pregunta** si es el mismo dinero o es otro pago: no lo adivina.
- Cada cobro queda unido a la factura desde la que se apuntó. Si esa factura se rectifica, el dinero cuenta para lo demás que se deba y lo que sobre sale por devolver.
- Todas van al mismo NIF: si cambia a mitad de trabajo, el programa se para.
- Un envío repetido no hace dos facturas.

**Límites:** no hay extras ni se puede cerrar por menos de lo aceptado (hace falta otro presupuesto). El reparto de una señal entre varios tipos de IVA, en proporción, es una hipótesis para el asesor. Muchas empresas piden una factura antes de pagar la señal: el programa no la hace, y tampoco prepara una proforma.

**Hecho en E2 (25/12/2026): lo que se repite.** `gestion_cuotas.py` y la migración `gestion_cuotas`. El presupuesto dice cada cuánto se cobra (mes, tres meses, seis o año) y el cliente lo acepta así. Después se pone en marcha con su primer día, y cada factura sale **preparada** en «Facturas» y en «Hoy» cuando toca: una persona las mira y aprueba una o varias a la vez. Un periodo se puede saltar con su motivo, y se termina con su último día. **Límites:** el último periodo va entero (no reparte días sueltos), el precio no cambia sin otro presupuesto y no hay domiciliación bancaria. Presupuestos admite ya la retención del 1 %.

## Lo que se deja fuera, y conviene saberlo antes de venderlo

- **Móvil, foto del recibo y nube.** Es lo primero que enseñan [Quipu](https://getquipu.com/blog/mejores-programas-facturacion-autonomos/) (lectura del recibo con la cámara, aplicación para móvil) y [Holded](https://www.holded.com/es/blog/programa-facturacion-autonomos) (en la nube, con aplicación). El nuestro está en un ordenador. Un autónomo que apunta los gastos en la furgoneta lo va a echar en falta el primer día. **Es la mayor debilidad del producto y no la arregla ninguna de estas tareas.** Las dos páginas son de los propios fabricantes (leídas el 24/12/2026).
- Facturas periódicas que se emiten solas (GE2): emitir es un acto fiscal. Salen preparadas y las aprueba una persona (E2).
- Facturas que entran solas desde el correo (GE3): es el complemento de lectura con IA.
- Conexión con el banco, bienes de inversión, provisiones y suplidos.
- Factura electrónica entre empresas: depende del calendario de la norma.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
