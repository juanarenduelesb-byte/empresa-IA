# Taller

Programa para talleres mecánicos. Familia: [Oficios](../README.md).

- **Estado:** en construcción desde el 11/12/2026 como **perfil `taller` del programa de centros** (D-051). Hecho en T1: perfil con roles del taller (jefe de taller, recepción, mecánico), servicios con horas de mano de obra y base de vehículos y órdenes; detalle en el [README del programa](../../clinicas-y-centros/programa/README.md#taller-i--base-t1-1112). Hecho en T2 (12/12): ficha del vehículo con dueños y kilómetros, búsqueda por matrícula e importar vehículos ([detalle](../../clinicas-y-centros/programa/README.md#taller-ii--vehículos-t2-1212)). Hecho en T3 (12/12): recepción en la tablet con inspección, fotos, kilómetros, combustible y firma ([detalle](../../clinicas-y-centros/programa/README.md#taller-iii--recepción-en-la-tablet-t3-1212)). Hecho en T4 (12/12): presupuesto previo escrito, renuncia y resguardo de depósito del RD 1457/1986, art. 14 ([detalle](../../clinicas-y-centros/programa/README.md#taller-iv--presupuesto-renuncia-y-resguardo-t4-1212); texto del artículo en [normativa.md](normativa.md)). Hecho en T5 (13/12): orden con sus estados, aceptación por partes y entrega con el resguardo ([detalle](../../clinicas-y-centros/programa/README.md#taller-v--orden-de-reparación-y-entrega-t5-1312)). Hecho en T6 (13/12): tablero con todos los coches por estado, quién lleva cada uno, fotos del trabajo, filtros y pantalla grande ([detalle](../../clinicas-y-centros/programa/README.md#taller-vi--tablero-del-taller-t6-1312)). De T7 a T10 (13/12): reloj del mecánico, recambios, averías ocultas, garantía, estancia y los arts. 9, 15 y 16 leídos del BOE. Hecho en T11 (14/12): factura del taller desglosada, firmada, con las piezas sustituidas y la conformidad para piezas que no son nuevas ([detalle](../../clinicas-y-centros/programa/README.md#taller-xi--factura-del-taller-t11-1412)). Hecho en T12 (14/12): siniestros con aseguradora, perito, valoración a mano y el reparto con la franquicia; la factura espera al asesor fiscal ([detalle](../../clinicas-y-centros/programa/README.md#taller-xii--siniestros-t12-1412)). Hecho en T13 (14/12): avisos de ITV, revisión, coche listo y facturas sin cobrar, con el cobro de la factura. Hecho en T14 (14/12): pantalla «Hoy» del taller y demo con semanas de trabajo ([detalle](../../clinicas-y-centros/programa/README.md#taller-xiv--hoy-del-taller-y-demo-rica-t14-1412)); para probarlo, la [guía rápida](GUIA.md). T15 (14/12): auditoría de un día con Playwright y recepción medida, con 16 fallos para T16 en [AUDITORIA.md](AUDITORIA.md). Lista de terminado: TA1–TA16 y TP1–TP5 en [TERMINADO.md](../TERMINADO.md#taller-talleres-mecánicos); noches en [PLAN-NOCHES.md](../../PLAN-NOCHES.md#fase-b--oficios-planificada-el-10122026-g5).
- **Referencia del mercado:** el competidor analizado lo vende a 1.490 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Prioridad:** primero de Oficios (D-051, aprobada por Juan el 11/12: Taller → Reformas → Alojamientos → Concesionario).
- **Datos sensibles:** Baja.

## Qué lleva
**Común:** Facturación con VERI*FACTU del núcleo cuando emita facturas.

**Propio del sector:**
- Órdenes de reparación con tablero de estados y fotos
- Recepción del coche en la tablet con firma
- Siniestros: factura a la aseguradora y franquicia al cliente
- Avisos de ITV, revisión y coche listo

## Nota
Interesante por cercanía al sector asegurador.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).

## Qué se reutiliza del programa de centros

Revisado el 10/12/2026 leyendo los módulos de `servicios/clinicas-y-centros/programa/centros/`. Decidido por Juan el 11/12 (D-051): el Taller es **otro perfil del mismo programa** (como los ocho de centros, D-041) y no un programa aparte, porque se lleva casi todo el núcleo. El coste: la orden de reparación dura días y no encaja en la «cita» de la agenda; va en tablas propias. Desde T1, la cita de la agenda reserva al mecánico y el elevador el tiempo del trabajo (en el perfil de ejemplo, el de sus horas de mano de obra; cada taller lo cambia), y la orden lleva la entrada y la entrega del coche.

| Pieza de centros | Para qué sirve en el Taller | Qué le falta |
|---|---|---|
| Primer arranque, PIN, roles, sesiones, cierre por inactividad (`seguridad.py`, `sesiones.py`) | Entrar en recepción y en la tablet del foso | Roles con nombres del taller: dirección, recepción (asesor de servicio) y mecánico |
| Clientes y búsqueda global (`clientes.py`) | Dueños de los coches, búsqueda por nombre | Buscar también por matrícula (hecho en T2) |
| Clientes con sus animales (`animales.py`) | El **patrón** de «varios a nombre de un cliente, se dan de baja sin borrar, cambian de dueño con su historia» sirve para los vehículos | Tabla de vehículos propia (matrícula, bastidor, kilómetros por entrada) |
| Plan que pasa a presupuesto con aceptación por líneas (`planes.py`, dental) | Presupuesto con número, validez, líneas que no cambian una vez presentado y aceptación total o parcial (TA6, TA8) | Contenido del art. 14.2 y validez en días hábiles (hechos en T4) y aceptación por partes (T5, `presupuesto_taller.py`); ampliación por avería oculta (TA9) |
| Firma en la tablet con huella SHA-256 que no se puede cambiar (`consentimientos.py`) | Firma del presupuesto, de la renuncia, del resguardo y de la recepción (TA2, TA6, TA7) | Hecho en T3 y T4 con `leer_firma` y `huella` |
| Fotos y documentos por huella (`archivos.py`) | Fotos de la recepción, de la inspección y de los daños (TA1, TA11) | Fotos por orden (hecho en T3, `orden_foto`); por vehículo, todas juntas, falta |
| Caja y facturación con series, rectificativa y libro (`caja.py`, `facturacion.py`) | Cobro y factura | Líneas con horas de mano de obra (hecho en T11, `factura_taller.py`), factura a un tercero (aseguradora) y la franquicia al cliente (TA3), reparación en garantía a 0 € (TA13) |
| VERI*FACTU listo para enchufar (`verifactu.py`) | TA5 tal cual | Lo mismo que en centros (CIERRE.md); las facturas del taller ya entran en la cadena (T13) |
| Stock con mínimo y movimientos que no se borran (`stock.py`) y gastos con su documento (`gastos.py`) | Almacén de recambios y facturas de proveedor (TA14) | Proveedor, pedido y recambio asignado a una orden |
| Avisos con interruptor, correo y WhatsApp con un toque (`avisos.py`, `correo.py`) y próxima revisión (`revisiones.py`) | ITV, revisión, coche listo y facturas sin cobrar (TA4) | Hecho en T13: aviso «coche listo» al cambiar de estado, ITV y revisión por vehículo, facturas sin cobrar con el cobro de la factura; ninguno sale solo |
| Comisiones e informes (`comisiones.py`, `informes.py`) | Productividad del mecánico (TA15) | Horas trabajadas frente a facturadas |
| Copias cifradas, importar y exportar, tablets con QR, cifrado (`copias.py`, `importar.py`, `exportar.py`, `qr.py`, `cifrado.py`) | Tal cual | Importar vehículos (hecho en T2) |
| Estilo, estados de espera y error, pantalla «Hoy» (ESTILO.md, P1 a P4) | Tal cual | La «Hoy» del taller (hecha en T14, `hoy_taller.py`) |

**No se reutiliza:** odontograma, historia clínica, notas confidenciales, mediciones, clases y cuotas, remesas SEPA, videollamada, cartilla de vacunas, quirófano.

## Preguntas abiertas de TA3 (siniestros, construido en T12)
- **A quién va la factura** cuando paga la aseguradora: si se hace una factura a la aseguradora y otra al cliente por la franquicia, o una al cliente con el pago de la aseguradora, y cómo va el IVA. Sin confirmar: lo dice el asesor fiscal. **Hecho en T12:** las dos formas están construidas detrás de un ajuste (Gestión › Siniestros) que viene «sin decidir»; así, una orden con siniestro no se factura hasta que dirección apunte lo que diga el asesor. También para el asesor: si en «dos facturas» el cliente, cuando no paga nada, necesita igualmente una factura (el art. 15.1 dice que se le entrega), y si la parte de la aseguradora lleva el IVA desglosado como hoy.
- Si los talleres de la zona de los socios trabajan con plataformas de peritación concretas, para saber si merece la pena leer su documentación (hoy no se promete conexión).
