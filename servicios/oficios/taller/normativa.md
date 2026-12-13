# Normativa del Taller: RD 1457/1986, artículo 14

Copia literal del **artículo 14** del Real Decreto 1457/1986, de 10 de enero, por el que se regulan la actividad industrial y la prestación de servicios en los talleres de reparación de vehículos automóviles, de sus equipos y componentes.

- **Fuente:** texto consolidado del BOE, [BOE-A-1986-18896](https://www.boe.es/buscar/act.php?id=BOE-A-1986-18896) ([PDF consolidado](https://www.boe.es/buscar/pdf/1986/BOE-A-1986-18896-consolidado.pdf)). «Última modificación: 20 de junio de 2020».
- **Leído:** 12/12/2026, tanda taller de las 03:47 (T4), del PDF consolidado.
- **Para qué:** el presupuesto, la renuncia y el resguardo de depósito del programa (`servicios/clinicas-y-centros/programa/centros/presupuesto_taller.py`, pruebas en `tests/centros/test_taller_t4.py`) citan cada apartado; desde T5, la orden y la entrega (`orden_taller.py`, pruebas en `tests/centros/test_taller_t5.py`) citan el 14.4, el 14.5, el 14.7.2 y el 14.7.3; desde T6, los avisos del tablero (`tablero_taller.py`, pruebas en `tests/centros/test_taller_t6.py`) citan el 14.1, el 14.2.f, el 14.7 y el 14.7.1.e. Desde T7, el reloj del mecánico (`mecanico_taller.py`, pruebas en `tests/centros/test_taller_t7.py`) cita el 14.5: solo se empieza un trabajo aceptado o con la renuncia firmada. Lo que está aquí es lo único leído de esta norma para T4; los artículos 15 (factura y gastos de estancia) y 16 (garantía) se leerán con su tarea. Desde T8, los recambios (`recambios_taller.py`, pruebas en `tests/centros/test_taller_t8.py`) citan el 14.5 para pedir una pieza. Desde T9, las averías ocultas (`ocultas_taller.py`, pruebas en `tests/centros/test_taller_t9.py`) citan el **14.6** (48 horas, importe y conformidad expresa) y el tablero lo repite en su aviso.
- **No leído:** normativa autonómica de talleres y de consumo, normas de desarrollo del 14.3 (coste del presupuesto) y del 14.8 (plazo de entrega). Nada de eso está en el programa. Tampoco el **art. 9.6** (justificación del origen y precio de los recambios, que cita TA14): esta copia es solo del art. 14 y la lectura del 13/12 pidió un permiso que nadie podía dar de noche. Tampoco los **arts. 15** (factura y estancia) **y 16** (garantía): T9 volvió a pedirlos el 13/12 a las 05:30 y el BOE pidió el mismo permiso. Por eso la garantía y la estancia de T9 (`garantia_taller.py`) usan solo los plazos que escribe el taller y no citan esos artículos; el resumen de G5 (10/12) en `TERMINADO.md` no es una copia literal y no se usa como norma.
- **Borrador sin revisión legal.** Cómo contar los «días hábiles» lo decide el abogado (el RD no lo define; el programa salta sábados, domingos y festivos del taller).

El texto va tal cual sale en el BOE, con sus erratas («reguardo» en el título y las comillas de cierre del apartado 6).

```text
Artículo 14. Presupuesto y reguardo de depósito.
1. Todo usuario o quien actúe en su nombre tiene derecho a un presupuesto escrito.
Este presupuesto tendrá una validez mínima de doce días hábiles.
2. En el presupuesto debe figurar:
a) El número de identificación fiscal y el domicilio del taller.
b) El nombre y domicilio del usuario.
c) La identificación del vehículo, con expresión de marca, modelo, matrícula y número de
kilómetros recorridos.
d) Reparaciones a efectuar, elementos a reparar o sustituir y/o cualquier otra actividad,
con indicación del precio total desglosado a satisfacer por el usuario.
e) La fecha y la firma del prestador del servicio.
f) La fecha prevista de entrega del vehículo ya reparado, a partir de la aceptación del
presupuesto.
g) Indicación del tiempo de validez del presupuesto.
h) Espacio reservado para la fecha y la firma de aceptación por el usuario.
3. Las normas de desarrollo del presente Real Decreto determinarán los índices,
módulos o criterios para la fijación del coste del presupuesto para el usuario.

4. En el caso de que el presupuesto no sea aceptado por el usuario, el vehículo deberá
devolvérsele en análogas condiciones a las que fue entregado antes de la realización del
presupuesto.
5. Únicamente podrá procederse a la prestación del servicio una vez el usuario, o
persona autorizada, haya concedido su conformidad mediante la firma del presupuesto o
haya renunciado de forma fehaciente a la elaboración del mismo.
6. Las averías o defectos ocultos que eventualmente puedan aparecer durante la
reparación del vehículo deberán ser puestos en conocimiento del usuario en el plazo máximo
de cuarenta y ocho horas, con expresión de su importe, y solamente previa conformidad
expresa del mismo podrá realizarse la reparación.».
7. En todos los casos en que el vehículo quede depositado en el taller, tanto para la
elaboración de un presupuesto como para llevar a cabo una reparación previamente
aceptada el taller entregará al usuario un resguardo acreditativo del depósito del vehículo.
En los casos en que exista presupuesto, éste, debidamente firmado por el taller y el usuario,
hará las veces de resguardo de depósito.
7.1 En el resguardo de depósito deberán constar, al menos, los siguientes datos:
a) El número de identificación fiscal y el domicilio del taller.
b) El nombre y domicilio del usuario.
c) La identificación del vehículo, con expresión de marca, modelo, matrícula y número de
kilómetros recorridos, así como si el depósito del vehículo se efectúa para la confección del
presupuesto o para la reparación del vehículo.
d) Descripción sucinta de la reparación y/o servicios a prestar, con sus importes, si
fueran ya conocidos, en el caso de que el vehículo se entregue para reparación.
e) Fecha prevista de entrega, bien del presupuesto solicitado, bien del vehículo
reparado.
f) Fecha y firma del prestador del servicio.
7.2 La presentación del resguardo será necesaria tanto para la recogida del presupuesto,
como para la retirada del vehículo.
7.3 En caso de pérdida del resguardo, el usuario deberá identificarse a plena satisfacción
del taller.
8. El plazo de entrega, bien del presupuesto solicitado, bien del vehículo reparado
deberá guardar, de acuerdo con lo que reglamentariamente se determine, la adecuada
relación con la entidad de la avería y/o las operaciones a realizar.
9. El usuario podrá desistir del encargo realizado en cualquier momento, abonando al
taller el importe por los trabajos efectuados hasta la retirada del vehículo.
```
