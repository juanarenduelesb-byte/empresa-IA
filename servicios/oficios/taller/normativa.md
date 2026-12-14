# Normativa del Taller: RD 1457/1986, artículos 9, 14, 15 y 16

Copia literal de los **artículos 9, 14, 15 y 16** del Real Decreto 1457/1986, de 10 de enero, por el que se regulan la actividad industrial y la prestación de servicios en los talleres de reparación de vehículos automóviles, de sus equipos y componentes.

- **Fuente:** texto consolidado del BOE, [BOE-A-1986-18896](https://www.boe.es/buscar/act.php?id=BOE-A-1986-18896) ([PDF consolidado](https://www.boe.es/buscar/pdf/1986/BOE-A-1986-18896-consolidado.pdf)). «Última modificación: 20 de junio de 2020».
- **Leído:** el art. 14, el 12/12/2026, tanda taller de las 03:47 (T4); los arts. 9, 15 y 16, el 13/12/2026, tanda taller de las 23:37 (T10). Los dos, del PDF consolidado con la misma «última modificación».
- **Para qué:** el presupuesto, la renuncia y el resguardo de depósito del programa (`servicios/clinicas-y-centros/programa/centros/presupuesto_taller.py`, pruebas en `tests/centros/test_taller_t4.py`) citan cada apartado; desde T5, la orden y la entrega (`orden_taller.py`, pruebas en `tests/centros/test_taller_t5.py`) citan el 14.4, el 14.5, el 14.7.2 y el 14.7.3; desde T6, los avisos del tablero (`tablero_taller.py`, pruebas en `tests/centros/test_taller_t6.py`) citan el 14.1, el 14.2.f, el 14.7 y el 14.7.1.e. Desde T7, el reloj del mecánico (`mecanico_taller.py`, pruebas en `tests/centros/test_taller_t7.py`) cita el 14.5: solo se empieza un trabajo aceptado o con la renuncia firmada. Lo que está aquí es lo único leído de esta norma para T4; los artículos 15 (factura y gastos de estancia) y 16 (garantía) se leerán con su tarea. Desde T8, los recambios (`recambios_taller.py`, pruebas en `tests/centros/test_taller_t8.py`) citan el 14.5 para pedir una pieza. Desde T9, las averías ocultas (`ocultas_taller.py`, pruebas en `tests/centros/test_taller_t9.py`) citan el **14.6** (48 horas, importe y conformidad expresa) y el tablero lo repite en su aviso.
- **Desde T10** (13/12, arts. 9, 15 y 16): los recambios (`recambios_taller.py`, pruebas en `tests/centros/test_taller_t10.py`) citan el **9.6** (justificación del origen y precio de cada repuesto); la garantía (`garantia_taller.py`) cita el **16.1 y 16.2** (al menos tres meses o 2.000 km, quince días o 2.000 km en industriales, y la pieza con más garantía manda para ella) y la estancia el **15.2** (tres días hábiles desde el aviso, solo con el coche bajo custodia del taller y por los días que pasen); las averías ocultas (`ocultas_taller.py`) citan el **16.6** (lo no aceptado tiene que constar en la factura con la necesidad de repararlo).
- **Desde T13** (14/12): el aviso «coche listo» (`avisos.py`, pruebas en `tests/centros/test_taller_t13.py`) cita el **14.7.2** (el resguardo hace falta para retirar el vehículo: el aviso pide que lo traiga) y el **15.2** (la estancia corre desde que se pone en conocimiento del usuario: preparar el aviso no lo apunta; se apunta en la orden).
- **Desde T11** (14/12): la factura del taller (`factura_taller.py`, pruebas en `tests/centros/test_taller_t11.py`) cita el **15.1** (factura firmada y desglosada: operaciones con sus horas, piezas y otros cargos, cada uno con su importe), el **9.5** (piezas sustituidas entregadas o el cliente dice que no las quiere), el **9.1** (piezas reacondicionadas, usadas o no específicas solo con la conformidad escrita del cliente, y en la 9.1.c los tres casos) y lleva el texto del **16.6**. Cómo se lee el «siempre y cuando» del 9.1.c (si vale solo para «otra razón», como hace el programa, o para los tres casos) lo dirá el abogado.
- **Desde T12** (14/12): los siniestros (`siniestro_taller.py`, pruebas en `tests/centros/test_taller_t12.py`) citan el **16.7** (entre la aseguradora y el cliente nunca se factura más de lo aceptado), el **14.5** (la valoración del perito no sustituye al presupuesto firmado; lo que no cubre lo paga el cliente porque lo aceptó) y el **15.1** (con dos facturas, el cliente recibe el desglose entero). Este RD no habla de aseguradoras ni de peritos; la Ley 50/1980 de contrato de seguro no se ha leído y nada del programa sale de ella.
- **No leído:** normativa autonómica de talleres y de consumo, normas de desarrollo del 14.3 (coste del presupuesto) y del 14.8 (plazo de entrega), los arts. 12 (al que remite el 15.1) y 17, y el capítulo VIII de la Ley 26/1984 que cita el 16.10. Nada de eso está en el programa. El RD no dice qué es un «vehículo industrial» (16.2): lo marca el taller en la ficha del coche. El resumen de G5 (10/12) en `TERMINADO.md` no es una copia literal y no se usa como norma.
- **Borrador sin revisión legal.** Cómo contar los «días hábiles» lo decide el abogado (el RD no lo define; el programa salta sábados, domingos y festivos del taller).

Los textos van tal cual salen en el BOE, con sus erratas (en el art. 14, «reguardo» en el título y las comillas de cierre del apartado 6; en el 16.8, «servidos» por «servicios»). Solo se han quitado las cabeceras y los números de página del PDF.

## Artículo 14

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

## Artículo 9

```text
Artículo 9. Piezas de repuesto.
1. Todos los elementos, piezas o conjuntos que los talleres utilicen en sus reparaciones
deberán ser nuevos y adecuados al modelo de vehículo objeto de reparación con las
excepciones que se enuncian:
a) Previa conformidad escrita del cliente, los talleres podrán instalar elementos, equipos
o conjuntos reacondicionados o reconstruidos por los fabricantes de los mismos, por los
servicios autorizados por éstos, o por industrias especializadas autorizadas expresamente
por el Ministerio de Industria y Energía.
El taller facilitará al cliente información de la procedencia de los elementos, equipos o
conjuntos y de la garantía de los mismos. En el caso de industrias especializadas
autorizadas por el Ministerio de Industria y Energía deberá constar además,
fehacientemente, dicha circunstancia y el número de Registro Especial de Fabricantes de
Partes, Piezas y Equipos para Vehículos Automóviles que les correspondan.
b) Podrán ser instalados determinados elementos o conjuntos usados, reconstruidos por
talleres especialistas, expresamente autorizados por el Ministerio de Industria y Energía,
para la utilización exclusiva de éstos en las reparaciones que ellos efectúen en vehículos,
cuyos modelos incorporen el conjunto reconstruido, previa conformidad escrita del cliente y
siempre que el taller se responsabilice también por escrito de que tales conjuntos se hallan
en buen estado y ofrecen suficiente garantía.
c) Previa conformidad escrita del cliente, podrán utilizarse piezas usadas o no
específicas del modelo de vehículo a reparar, siempre que el taller se responsabilice por
escrito de que las piezas usadas se encuentran en buen estado o de que las piezas no
específicas permiten una adaptación con garantía suficiente en el modelo de vehículo que se
repara, en los casos siguientes:
– Por razón de urgencia justificada.
– Por tratarse de elementos de modelos que se han dejado de fabricar y de figurar en las
existencias normales de los almacenes de repuestos.
– Por cualquier otra razón aceptada por el usuario; siempre y cuando no afecte a
elementos activos o conjuntos de los sistemas de frenado, suspensión y dirección del
vehículo.
2. Queda prohibido a todos los talleres, sea cual fuere su clasificación, instalar en los
vehículos automóviles, piezas, elementos o conjuntos cuya utilización no esté permitida por
lo dispuesto en el Código de la Circulación.
3. Las piezas, elementos o conjuntos que los talleres utilicen en sus reparaciones
deberán llevar fijada de manera legible e indeleble la marca del fabricante, si este requisito
es exigido por la legislación específica. Asimismo deberán llevar además la contraseña de
homologación en el caso que por disposición del Ministerio de Industria y Energía sea
obligatoria.
4. El pequeño material (arandelas, pasadores, etc.), que por su configuración o tamaño
no permita fijar sobre él la marca del fabricante, deberá poder identificarse por la marca del
mismo fijada en etiquetas, marchamos o en el estuche o paquete que lo contenga.
5. El taller que efectúe la reparación está obligado a presentar al cliente, y a entregarle al
término de la misma, salvo manifestación expresa de éste, las piezas, elementos o conjuntos
que hayan sido sustituidos.
6. Todos los talleres están obligados a tener a disposición del público justificación
documental que acredite el origen y precio de los repuestos utilizados en las reparaciones.
7. Queda prohibida toda sustitución innecesaria de piezas, cuando ello suponga un
incremento de costo para el usuario o una posible degradación del vehículo.
```

## Artículo 15

```text
Artículo 15. Factura y gastos de estancia.
1. Todos los talleres están obligados a entregar al cliente factura escrita, firmada y
sellada, debidamente desglosada y en la que se especifiquen cualquier tipo de cargos
devengados, las operaciones realizadas, piezas o elementos utilizados y horas de trabajo
empleadas, señalando para cada concepto su importe, de acuerdo con lo que se indica en
los artículos 12 y 14 del presente Real Decreto.
2. Únicamente podrán devengarse gastos de estancia cuando, confeccionado el
presupuesto o reparado el vehículo, y puesto en conocimiento del usuario este hecho, no
proceda dicho usuario al pronunciamiento sobre la aceptación o no del presupuesto o a la
retirada del vehículo en el plazo de tres días hábiles. En todo caso, dichos gastos de
estancia sólo procederán cuando el vehículo se encuentre en locales bajo custodia del taller
y por los días que excedan del citado plazo.
```

## Artículo 16

```text
Artículo 16. Garantía de las reparaciones.
1. Todas las reparaciones o instalaciones efectuadas en cualquier taller quedarán
garantizadas, al menos, en las condiciones que establece este artículo.
2. La garantía que otorgue el taller al respecto caducará a los tres meses o 2.000
kilómetros recorridos. La garantía relativa a la reparación de vehículos industriales caducará
a los quince días o 2.000 kilómetros recorridos. Todo ello salvo que las piezas incluidas en la
reparación tengan un plazo de garantía superior, en cuyo caso y para éstas regirá el de
mayor duración. El período de garantía se entenderá desde la fecha de entrega del vehículo
y tendrá validez siempre que el vehículo no sea manipulado o reparado por terceros.
3. La garantía se entiende total, incluyendo materiales aportados y mano de obra, y
afectará a todos los gastos que se puedan ocasionar, tales como los del transporte que la
reparación exija, el desplazamiento de los operarios que hubieran de efectuarla cuando el
vehículo averiado no pueda desplazarse, el valor de la mano de obra y material de cualquier
clase, así como la imposición fiscal que grave esa nueva operación.
4. Producida una avería durante el período de garantía en la parte o partes reparadas, el
taller garante, previa comunicación del usuario, deberá reparar gratuitamente dicha avería. A
tal objeto indicará al usuario si la nueva reparación será efectuada por el propio taller garante
o por otro taller que actúe en su nombre.
5. La eventual aportación de piezas por el usuario, para la reparación de su vehículo, no
afectará en ningún supuesto a la seguridad vial, y, en todo caso, el taller que las montó no
garantizará las mismas.
6. El taller no se responsabilizará de la avería sobrevenida en relación con la o las
reparaciones anteriores efectuadas, cuando el fallo mecánico se derive de la no aceptación
por parte del usuario de la reparación de anomalías o de averías ocultas, previamente
comunicadas conforme a lo previsto en el punto 6 del artículo 14, siempre y cuando la
referida falta de aceptación se haya hecho constar en la factura, así como la necesidad de
su reparación.
7. El taller quedará obligado a devolver al cliente de forma inmediata las cantidades
percibidas en exceso sobre los precios reglamentarios, sobre los anunciados o sobre los
presupuestos aceptados.
8. Cuando de la tramitación de un expediente se desprenda la existencia de negligencia
o fraude en la calidad de los servidos efectuados o en la aceptación de garantías, en la
resolución del mismo se acordará la expedición a favor del usuario de testimonio bastante
sobre los extremos que resulten oportunos, para que el usuario, si lo desea, deduzca las
acciones que le correspondan ante la jurisdicción competente.
9. El taller no podrá, bajo ningún concepto, utilizar para usos propios o de terceros
ningún vehículo que haya sido dejado en reparación, sin permiso expreso del propietario.
10. Todo lo anterior se entiende sin perjuicio de lo dispuesto en el capítulo VIII, de la Ley
26/1984, de 19 de julio, General para la Defensa de los Consumidores y Usuarios por el que
se regula el régimen de garantías y responsabilidades.
```
