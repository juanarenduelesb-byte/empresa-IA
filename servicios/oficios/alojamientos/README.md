# Alojamientos

Programa para apartamentos turísticos, casas rurales y hostales. Familia: [Oficios](../README.md).

- **Estado:** planificado (A0, 14/12/2026). No hay código todavía.
- **Referencia del mercado:** el competidor analizado lo vende a 790 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Prioridad:** 4 (1 = primero).
- **Datos sensibles:** Alta: documentos de identidad de huéspedes.

## Qué lleva
**Común:** Facturación con VERI*FACTU del núcleo cuando emita facturas.

**Propio del sector:**
- Parte de viajeros al Ministerio del Interior (SES.Hospedajes)
- Lectura del DNI o pasaporte con una foto
- Reservas de Airbnb, Booking y Vrbo en un calendario
- Limpiezas y reseñas

## Nota
Obligación legal con Interior y conexiones con plataformas: mucho riesgo.

## Plan de A0 (14/12/2026)
Alojamientos es un **perfil del programa de centros**, como el Taller y Reformas (D-051). Lista completa (AL1 a AL16 y AP1 a AP5) en [TERMINADO.md](../TERMINADO.md#alojamientos-apartamentos-turísticos-casas-rurales-hostales-y-pensiones); norma y formatos leídos en [normativa.md](normativa.md); noches en [PLAN-NOCHES.md](../../PLAN-NOCHES.md#alojamientos-detallado-en-a0-el-14122026).

**Cinco cosas que cambian el diseño (salen de leer la norma y las ayudas, no de los competidores):**
1. **Son dos comunicaciones, no una.** El RD 933/2021, art. 6.3, pide comunicar en 24 horas al reservar (o cambiar o anular) **y** al llegar. El programa lleva las dos cuentas atrás por reserva y avisa de lo que vence; no basta con un parte el día de entrada.
2. **El formato de Interior no es público.** La documentación del servicio web de SES.Hospedajes solo se descarga desde dentro de la plataforma (guía visual de Interior, apartado 14). Sin ella, el parte se prepara completo y se copia a mano en la plataforma (◐), como SEPA y VERI*FACTU antes de tener sus formatos.
3. **El anexo I pide el número de la tarjeta.** El programa no guarda números de tarjeta: se guarda tipo, titular y fecha, y el resto espera al abogado (AL13). Los datos del documento de identidad van cifrados desde el primer día, porque la base aún no lo está (D-042).
4. **Airbnb, Booking y Vrbo dan fechas, no reservas.** Su .ics bloquea noches, no dice que traiga el huésped y se actualiza cada 30 minutos a 3 horas: entra un bloqueo que el dueño completa, y el solape se avisa siempre. Leer el enlace es salir a internet y D-044 no está escrita: primero archivo.
5. **El IVA cambió el 1/12/2026.** Con el RDL 29/2026, el alquiler de un apartamento amueblado de 30 noches o menos (o con servicios hoteleros) deja de estar exento y va al 10 % (Ley 37/1992, arts. 20.Uno.23.º e') y 91.Uno.2.2.º). El tipo se decide por reserva (AL16), no por alojamiento.

## Qué se reutiliza de centros, el Taller y Reformas
| Pieza | Para qué sirve en Alojamientos | Qué le falta |
|---|---|---|
| Perfiles, primer arranque, PIN, roles y sesiones (`perfiles.py`, `seguridad.py`) | Perfil `alojamientos` con roles dueño, recepción y limpieza | El rol de limpieza sin datos de viajeros ni importes (como el mecánico tras T16) |
| Clientes (`clientes.py`) y vehículos del Taller como patrón (varios a nombre de un cliente, baja sin borrar) | Titular de la reserva; unidades del alojamiento | Viajeros por reserva (no son clientes con ficha comercial) y unidades con los datos del anexo I A.4.c |
| Agenda sin solapes (`agenda.py`) | La regla de solapes por sala sirve de patrón | Reservas por noches (fecha de salida no inclusiva), no por horas |
| Firma en la tablet con huella (`consentimientos.py`, `archivos.py`) | Firma del parte de cada viajero de 14 años o más (AL11) | Firma por viajero dentro de la reserva |
| Cifrado (`cifrado.py`) y notas cifradas (`confidencial.py`) | Campos del documento de identidad y del pago (AL9, AL13) | Cifrar por campo con la clave del centro |
| Avisos sin envío solo (`avisos.py`) y «Hoy» del Taller (`hoy_taller.py`) | Plazos de 24 horas, limpiezas, reseña preparada (AL5, AL10, AP1) | Cuenta atrás por reserva |
| Importar y exportar (`importar.py`, `exportar.py`) | Patrón de vista previa y deshacer para el .ics (AL14) | Lector y escritor de RFC 5545 (biblioteca estándar) |
| Tablero del mecánico del Taller (`mecanico_taller.py`) | Patrón de la lista de limpieza en el móvil (AL15) | Checklist y fotos por limpieza |
| Facturación, caja y VERI*FACTU (`facturacion.py`, `caja.py`, `verifactu.py`) | Factura de la estancia (AL6) con el tipo de AL16 | El 10 % de los alquileres de 30 noches o menos (leído, AL16); tasa turística: no leída |

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
