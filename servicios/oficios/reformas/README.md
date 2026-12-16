# Reformas

Programa para empresas de reformas y pequeñas constructoras. Familia: [Oficios](../README.md).

- **Estado:** en construcción. R1 (14/12/2026): perfil `reformas` (Dueño, Oficina, Jefe de obra), obras (RE10) y banco de precios con descompuesto (RE8). R2 (14/12/2026): presupuesto por capítulos, partidas y mediciones con aceptación firmada e imprimible (RE9). R3 (15/12/2026): certificaciones a origen con su factura completa, su IVA y sus cobros, con el aviso del efectivo al 10 % (RE2, RE11 ◐ y RE12). R4 (15/12/2026): partes de trabajo diarios con horas, fotos y firma del cliente, y pedidos a proveedores desde la obra con su albarán y la factura del proveedor (RE3). R5 (15/12/2026): coste real de cada obra frente a lo presupuestado con aviso de desvío (RE4), facturas de subcontratas y otros gastos por obra (RE14 ◐) y aviso de certificación sin cobrar preparado, que se manda a mano (RE5). R6 (15/12/2026): inversión del sujeto pasivo en las certificaciones de obras de otra constructora o de un promotor, con lo que comunica el destinatario (RE13 ◐, pendiente del asesor en el tipo de la factura). R7 (16/12/2026): subcontratas por obra con su presupuesto aceptado, sus facturas, su margen y su peso en el coste real y el coste comprometido, con el nivel y los avisos del REA y del Libro de Subcontratación de la Ley 32/2006 y el RD 1109/2007 (RE14). R8 (16/12/2026): VERI*FACTU enchufado en las facturas de obra como en centros (RE7 ◐, apagado; pregunta 19.h al asesor sobre la fecha de operación); BC3 (RE15) sin construir porque no se pudo leer la especificación FIEBDC-3 en su fuente. R9 (16/12/2026): pantalla «Hoy» por rol (RP1) y demo rica con su [GUIA.md](GUIA.md) (RP3 ✔ desde el 16/12, con las dos certificaciones sin cuota de la obra con inversión del sujeto pasivo). **Estado de RE1 a RE7:** RE2, RE3, RE4 y RE5 hechos; RE1 y RE6 (con IA) en la fase de complementos; RE7 (VERI*FACTU) enchufado y desactivado como en centros. R10 (16/12/2026): auditoría de un día por papeles y del presupuesto de un baño medido (RP2 y RP4 ◐), con 14 fallos para R11 en [AUDITORIA.md](AUDITORIA.md). Falta RE15 (cuando se lea el formato), los arreglos de la auditoría (R11) y la revisión de un dueño (RP5).
- **Referencia del mercado:** el competidor analizado lo vende a 990 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Prioridad:** 3 (1 = primero).
- **Datos sensibles:** Baja.

## Qué lleva
**Común:** Facturación con VERI*FACTU del núcleo cuando emita facturas.

**Propio del sector:**
- Presupuesto por capítulos, partidas y mediciones (con IA para el primer borrador)
- Certificaciones a origen que generan su factura; IVA reducido en vivienda cuando corresponde
- Partes de trabajo con fotos y firma del cliente
- Pedidos a proveedores y coste real por obra

## Nota
Se apoya en Presupuestos.

## Plan de R0 (14/12/2026)
Reformas es un **perfil del programa de centros**, como el Taller (D-051). Lista completa (RE1 a RE15 y RP1 a RP5) en [TERMINADO.md](../TERMINADO.md#reformas-empresas-de-reformas-y-pequeñas-constructoras); norma leída en el BOE en [normativa.md](normativa.md); noches en [PLAN-NOCHES.md](../../PLAN-NOCHES.md#reformas-detallado-en-r0-el-14122026).

**Tres cosas que cambian el diseño (salen de leer la ley, no de los competidores):**
1. **El 10 % depende del descompuesto.** El 91.Uno.2.10.º c) pide que los materiales que aporta la empresa no pasen del 40 % de la base. Sin saber cuánto de cada partida es material, el programa no puede comprobarlo: el banco de precios (R1) lleva el descompuesto desde el primer día.
2. **El 10 % depende de cómo se cobra** (desde el 1/12/2026, RDL 29/2026): tarjeta, transferencia, cheque nominativo o ingreso en cuenta. La factura sale antes del cobro, así que el programa avisa al emitirla y la caja avisa si se intenta cobrar en efectivo. Qué pasa si aun así se cobra en efectivo lo dice el asesor (pregunta 19.a de docs/21).
3. **La facturación de centros no basta.** Trabaja con precios con IVA incluido y un solo tipo por centro; una factura de obra lleva precio unitario sin IVA, tipo por factura (10 % o 21 %), a veces inversión del sujeto pasivo, y la fecha del periodo certificado (RD 1619/2012, art. 6). Hay que ampliarla sin romper centros ni el Taller.

## Qué se reutiliza del Taller y de centros
| Pieza | Para qué sirve en Reformas | Qué le falta |
|---|---|---|
| Perfiles, primer arranque, PIN, roles y sesiones (`perfiles.py`, `seguridad.py`, `sesiones.py`) | Perfil `reformas` con roles dueño, jefe de obra y oficina | Los roles y su permiso de ver importes (el jefe de obra no ve facturas ni cobros, como el mecánico del Taller tras T16) |
| Clientes y búsqueda (`clientes.py`); vehículos del Taller como patrón (varios a nombre de un cliente, baja sin borrar) | Clientes con sus obras | Tabla de obras con dirección, tipo, estado, fechas y año de fin de construcción de la vivienda (RE10, RE11 b) |
| Presupuesto con aceptación por partes y firma (`presupuesto_taller.py`, `planes.py`, `consentimientos.py`) | Presupuesto por capítulos, aceptación y firma (RE9) | Capítulos y líneas de medición; las líneas no cambian una vez presentado (ya lo hace el del Taller); el contenido del art. 14 del RD 1457/1986 **no** aplica a obras |
| Orden con estados e historia (`orden_taller.py`, `tablero_taller.py`) | Estados de la obra y tablero | Estados propios (presupuestada, aceptada, en obra, parada, terminada, cerrada) |
| Fotos y firma con huella (`archivos.py`, `consentimientos.py`) | Partes diarios con fotos y firma del cliente (RE3) | Fotos por parte y por obra |
| Tablero del mecánico con horas (`mecanico_taller.py`) | Horas de cada operario en el parte (RE3, RE4) | Horas por obra y partida, no por trabajo de taller |
| Recambios, proveedor y pedido (`recambios_taller.py`, `stock.py`, `gastos.py`) | Pedidos a proveedores desde la obra y facturas de proveedor (RE3, RE4) | Pedido por obra (no por orden) y material que va directo a la obra sin pasar por almacén |
| Factura desglosada en la serie de la caja (`factura_taller.py`, `facturacion.py`, `caja.py`) | Factura de cada certificación (RE2, RE12) | Precio sin IVA, tipo por factura, inversión del sujeto pasivo y periodo (ver arriba) |
| VERI*FACTU listo para enchufar (`verifactu.py`) | RE7 tal cual | Lo mismo que centros (CIERRE.md) |
| Avisos sin envío solo (`avisos.py`) y facturas sin cobrar del Taller (T13) | Avisos de cobro (RE5) | Vencimiento por certificación |
| Importar CSV (`importar.py`), informes (`informes.py`), «Hoy» del Taller (`hoy_taller.py`) | Banco de precios desde CSV (RE8), coste real (RE4), «Hoy» (RP1) | Columnas del banco de precios; informe presupuesto frente a real por capítulo |
| Siniestros, garantía de 3 meses, averías ocultas y estancia del Taller | **No se reutilizan**: son del RD 1457/1986 | — |

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
