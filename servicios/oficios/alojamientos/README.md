# Alojamientos

Programa para apartamentos turísticos, casas rurales y hostales. Familia: [Oficios](../README.md).

- **Estado:** en construcción. A1 a A4 (14 y 15/12/2026) hechos **en el módulo y la base**, con pruebas: alojamiento, unidades y reservas (`alojamientos.py`), parte de viajeros (`alojamientos_parte.py`), calendarios .ics (`alojamientos_calendario.py`), limpiezas y reseña (`alojamientos_salida.py`) y demo (`alojamientos_demo.py`). El perfil, la API y la pantalla esperan a Juan ([abajo](#perfil-preparado-sin-activar-a1)). Estado de cada línea en [TERMINADO.md](../TERMINADO.md#alojamientos-apartamentos-turísticos-casas-rurales-hostales-y-pensiones).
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
| Importar y exportar (`importar.py`, `exportar.py`) | Patrón de vista previa para el .ics (AL14) | Lector y escritor de RFC 5545 (biblioteca estándar): hecho en A3, `alojamientos_calendario.py` (sin «deshacer»: lo que la plataforma quita queda retirado y cada importación guarda su antes y después) |
| Tablero del mecánico del Taller (`mecanico_taller.py`) | Patrón de la lista de limpieza en el móvil (AL15) | Checklist y fotos por limpieza |
| Facturación, caja y VERI*FACTU (`facturacion.py`, `caja.py`, `verifactu.py`) | Factura de la estancia (AL6) con el tipo de AL16 | El 10 % de los alquileres de 30 noches o menos (leído, AL16); tasa turística: no leída |

## Parte de viajeros (A2, 14/12/2026)
En `centros/alojamientos_parte.py` (migración 0048, 19 pruebas en `tests/centros/test_alojamientos_a2.py`), sin pantalla hasta que se active el perfil: parte de cada viajero con el anexo I A.3 o B.3 y lo que falta con su inciso, documento y soporte cifrados, menores con su adulto y parentesco, «documento visto», pago sin número de tarjeta, los dos plazos de 24 horas del art. 6.3 con cuándo se comunicó, aviso de lo que falta antes de la entrada y el **resumen para copiar** en SES.Hospedajes (no es el formato oficial; `enviar` está apagado). Falta la firma en la tablet (AL11), que pide pantalla.

## Calendarios de Airbnb, Booking y Vrbo (A3, 15/12/2026)
En `centros/alojamientos_calendario.py` (migración 0050, 20 pruebas en `tests/centros/test_alojamientos_a3.py`), sin pantalla hasta que se active el perfil. Cada unidad tiene sus calendarios de plataforma; se **importa el archivo .ics** (vista previa primero) y lo que entra son **bloqueos de fechas** por su UID, no reservas: reimportar no duplica, lo que la plataforma quita o anula queda «retirado» y lo pasado no entra. Los **solapes se avisan** (con reservas y entre plataformas), no se impiden, porque la copia de la plataforma va con retraso. El dueño **completa** cada bloqueo (crea la reserva para el parte), lo **enlaza** con una reserva que ya tenía o lo marca «no es un problema» con su motivo; si la plataforma cambia o retira una enlazada, se avisa y la reserva no se toca. **Exportar** da el .ics de una unidad con «Ocupado» y ningún dato del huésped, con todo lo que sigue cerrado en otra plataforma (también lo marcado «no es un problema» y lo enlazado con una reserva anulada; repaso del 15/12); con `para=` quita lo que vino de esa plataforma, y nuestro propio calendario devuelto (eco) se reconoce por la marca del UID. El enlace se guarda, pero **leerlo está apagado** hasta que exista D-044 (pregunta 20.c de docs/21).

Para la pantalla (cuando se active el perfil): Limpieza no ve calendarios ni bloqueos (llevan el SUMMARY de la plataforma); el aviso de solape sale en «Hoy», en el calendario de la unidad y en la ficha de la reserva (`solapes_de_reserva`).

## Limpiezas, reseña y demo (A4, 15/12/2026)
En `centros/alojamientos_salida.py` (migración 0051, 21 pruebas en `tests/centros/test_alojamientos_a4.py`), sin pantalla hasta que se active el perfil. Un bloqueo de plataforma **sin completar** cuenta como huésped en el estado de la unidad y en la siguiente llegada que ve Limpieza, y se avisa de que sin reserva no hay limpieza ni parte (repaso del 15/12).
- **Una limpieza con cada salida (AL4):** la crea la base al dar de alta la reserva, para el día de la salida; si la reserva cambia de fechas o de unidad se mueve con ella, si se alarga una estancia ya limpiada se crea otra y si se anula la reserva se anula. Se piden más a mano (a mitad de estancia, una avería) con su encargo.
- **Desde el móvil (AL15):** el dueño o recepción la asignan (o Limpieza coge una libre). Limpieza ve sus limpiezas y las libres con la unidad, su dirección, cuándo sale la reserva y cuándo llega la siguiente y para cuántas personas; **ni nombres, ni teléfonos, ni importes, ni notas de la reserva, ni la plataforma**. Empieza (no antes del día), marca la lista del alojamiento (la cambia el dueño; las limpiezas ya creadas guardan la suya), añade fotos y termina; con algo sin marcar, dice por qué. Lo encontrado va en «incidencia». Lo hecho no cambia ni se borra.
- **Estado de cada unidad** para «Hoy» (AP1): limpiando, sucia, ocupada o lista, con aviso si llega alguien hoy y está sin limpiar (`estado_unidades`).
- **Reseña (AL5), preparada y no enviada:** apagada hasta poner el enlace; del día siguiente a la salida a tres días después, una por reserva y una cada 180 días por persona, solo a quien aceptó comunicaciones y solo de reservas directas u «otra». Las de Airbnb, Booking y Vrbo no: la plataforma pide su propia reseña y el contacto que da es para esa estancia (**decisión de producto, hipótesis**: sus condiciones sobre contactar fuera de la plataforma no se han leído). Va en su tabla, no en `aviso`, para que nunca salga sola por correo.
- **Demo (AP3):** `centros/alojamientos_demo.py` deja seis unidades (cinco apartamentos y una casa rural), unos dos meses de reservas de todos los orígenes, una salida y una llegada hoy en el Ático, una anulada, un .ics de Booking.com con un solape, partes comunicados, uno con datos por rellenar y otro vencido, limpiezas hechas, una a medias y las próximas asignadas, y reseñas preparadas. `demo.py` la llama cuando el perfil tiene «reservas»: `python3 -m centros --demo --sector alojamientos` funcionará al activar el perfil.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).

## Perfil preparado, sin activar (A1)
Este es el `perfiles/alojamientos.json` del programa de centros. **No está en la carpeta de perfiles** porque, al ponerlo, falla `test_los_demas_sectores_siguen_siendo_centros_con_sus_roles_de_siempre` (`tests/centros/test_taller_t1.py`), que solo deja al taller tener roles propios; cambiar esa prueba lo aprueba Juan (Pendiente de tu aprobación en docs/21). Con el perfil, `tests/centros/test_centros_auditoria_d6.py` ya pasaba con la demo genérica. Los roles cambian solo el nombre que se ve: Dueño (admin), Recepción y Limpieza (profesional).

```json
{
  "sector": "alojamientos",
  "nombre": "Apartamentos turísticos y casas rurales",
  "familia": "oficios",
  "roles": {"admin": "Dueño", "recepcion": "Recepción", "profesional": "Limpieza"},
  "sala": {"singular": "recepción", "plural": "recepciones", "por_defecto": 1},
  "agenda_por": "profesional",
  "nota_precios": "Precios de los servicios inventados para la demo. Cada alojamiento pone los suyos. El precio de cada estancia se apunta en la reserva.",
  "nota_iva": "El IVA de las estancias y de los servicios lo confirma cada alojamiento con su asesor fiscal. Desde el 1/12/2026, el alquiler de un apartamento o vivienda amueblados de 30 noches o menos (o con servicios hoteleros) va al 10 % (Ley 37/1992, arts. 20.Uno.23.º e') y 91.Uno.2.2.º): el programa todavía no lo propone por reserva (AL16).",
  "servicios": [
    {"nombre": "Entrega de llaves y bienvenida", "duracion_min": 15, "precio_cent": 0, "precio_ejemplo": true, "necesita_sala": false},
    {"nombre": "Limpieza a mitad de estancia", "duracion_min": 90, "precio_cent": 4000, "precio_ejemplo": true, "necesita_sala": false},
    {"nombre": "Cambio de ropa de cama y toallas", "duracion_min": 30, "precio_cent": 1500, "precio_ejemplo": true, "necesita_sala": false}
  ],
  "productos": [],
  "campos_ficha": [
    {"clave": "idioma", "etiqueta": "Idioma para hablarle", "tipo": "opcion", "opciones": ["Español", "Inglés", "Francés", "Alemán", "Otro"]},
    {"clave": "contacto_preferido", "etiqueta": "Cómo prefiere que le avisemos", "tipo": "opcion", "opciones": ["Llamada", "WhatsApp", "Correo"]},
    {"clave": "como_nos_conocio", "etiqueta": "Cómo nos conoció", "tipo": "opcion", "opciones": ["Repite", "Recomendación", "Airbnb", "Booking.com", "Vrbo", "Nuestra web", "Otro"]}
  ],
  "modulos": ["agenda", "clientes", "caja", "consentimientos", "unidades", "reservas"],
  "consentimientos": ["Comunicaciones comerciales"]
}
```
