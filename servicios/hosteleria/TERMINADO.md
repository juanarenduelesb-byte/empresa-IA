# Lista de terminado: Hostelería

Lo que tiene que hacer el programa de Hostelería para darse por terminado, con el mismo listón que [Clínicas y centros](../clinicas-y-centros/TERMINADO.md) y [Oficios](../oficios/TERMINADO.md): cada línea en ✔ con prueba y captura, con la estética de [ESTILO.md](../clinicas-y-centros/ESTILO.md). Escrita el 13/12/2026 (H1).

**Construido el 24/12/2026** (Juan pidió terminar más servicios), como perfil sin activar: carta con alérgenos, coste por plato y registros de cocina. Código en `carta.py`, `cocina.py` y `rutas_hosteleria.py`; pantallas en `web/hosteleria.js`; pruebas en `tests/centros/test_hosteleria.py`; [capturas](../../docs/informes/capturas/2026-12-24/hosteleria/). Lo que queda a medias: **HP2**, 23 toques y botones de 48 px medidos, pero el tiempo (unos 58 segundos) sale de un supuesto de 2,5 segundos por toque y falta una persona con guantes; **HP3**, un solo local, porque el programa lleva uno por instalación y no hay decisión de Juan sobre llevar varios. **HP5** no lo puede hacer Claude ([auditoría](auditoria/AUDITORIA.md)). HO7 se adelantó de la noche III porque sale de las mismas recetas que HO2. La parada del plan (enseñarlo antes a dos o tres dueños) la levantó Juan el 25/12.

**Construido el 25/12/2026 (H1):** compras y almacén. Código en `almacen.py`, pantallas en `web/almacen.js`, pruebas en `tests/centros/test_hosteleria_almacen.py`, [capturas](../../docs/informes/capturas/2026-12-25/hosteleria-almacen/). HO8, HO9 y HO17 en ✔. **HO11 queda en ◐**: se cuenta, se compara y se apuntan las mermas, pero hasta que entren las ventas (HO10) la diferencia junta lo que gastó la cocina con lo que falta sin explicación, y la pantalla lo dice. El límite de temperatura sale del RD 1021/2022 solo en las cuatro filas leídas; en lo demás lo pone el local con lo que diga la etiqueta.

**Construido el 25/12/2026 (H2):** turnos y registro de jornada. Código en `turnos.py`, pantallas en `web/turnos.js`, pruebas en `tests/centros/test_hosteleria_turnos.py`, [capturas](../../docs/informes/capturas/2026-12-25/hosteleria-turnos/). HO18 y HO20 en ✔. **HO19 queda en ◐** aunque funciona entero (fichar con PIN, corregir con rastro, contestar, exportar): cómo se organiza el registro lo tiene que confirmar el asesor laboral (punto 5 del [plan](../PLAN-NOCHES.md), pregunta 26 de docs/21). El cuadrante no avisa del descanso semanal, de los festivos ni de lo que diga el convenio: no se han leído.

**Construido el 25/12/2026 (H3):** reservas y sala. Código en `sala.py`, pantallas en `web/sala.js`, pruebas en `tests/centros/test_hosteleria_sala.py`, [capturas](../../docs/informes/capturas/2026-12-25/hosteleria-sala/). HO21 a HO23 en ✔. La alergia que avisa una mesa es un dato de salud: se guarda solo cuál de las 14 es y se borra con el nombre, el teléfono y la nota a los siete días (lo cambia el dueño). **Antes de usarlo con clientes de verdad** el abogado tiene que decir con qué base y qué plazo (pregunta 27 de docs/21).

**Construido el 25/12/2026 (H4):** ventas del TPV desde un CSV o un Excel. Código en `ventas_tpv.py`, pantalla «Ventas y coste» en `web/almacen.js`, pruebas en `tests/centros/test_hosteleria_ventas.py`, [capturas](../../docs/informes/capturas/2026-12-25/hosteleria-ventas/). HO10 en ✔ y, con las ventas dentro, **HO11 también**: la diferencia de un recuento se reparte entre receta, tirado y sin explicar. Límite: de un día solo se sabe el total, así que un recuento a mitad del servicio engaña; la pantalla pide contar antes de abrir. No se ha probado con el archivo de ningún TPV de verdad. **Repaso del 26/12/2026:** también lee los cierres con el nombre del local encima de los títulos, con títulos de familia entre los platos y con tres decimales («1.500» es ración y media, no mil quinientas). Sigue sin probarse con el archivo de un TPV de verdad.

**El primer día (N2, 27/12/2026):** la carta y los ingredientes entran desde un Excel o un CSV (Gestión › Importar y exportar), con el apartado en su columna o en una línea encima de sus platos. Las recetas y los alérgenos los sigue poniendo una persona.

**Remate del 25/12/2026 (H5):** «Hoy» repasado, demo de 40 platos y un día entero recorrido como dueño, encargado, cocina y sala, con lo que falló y se arregló en la [auditoría](auditoria/AUDITORIA.md). Para enseñarlo, la [guía](GUIA.md).

A diferencia de las otras familias, aquí no hay competidor que copiar (README). Cada línea sale de una norma leída ([normativa.md](normativa.md)) o de lo que hacen los programas del sector leídos el 13/12/2026 (fuentes al final). Lo común del núcleo (arranque, PIN, roles, copias, importar, tablets, estilo; N1 a N3, N18, N20 a N23 de centros) se da por heredado y no se repite.

Estados: ✘ no hecho · ◐ a medias · ✔ hecho, con pantalla y prueba.

## Carta y alérgenos

| # | Qué tiene que hacer | De dónde sale | Estado |
|---|---|---|---|
| HO1 | **Ingredientes con sus alérgenos** marcados a mano contra los 14 puntos del anexo II del Reglamento 1169/2011, con su nombre del anexo y sus excepciones como nota (copiado literal en [normativa.md](normativa.md) el 13/12/2026, L1). El nombre se escribe siempre; un icono va solo además (art. 9.2). Un ingrediente nuevo sin revisar sale «sin revisar», nunca «sin alérgenos» | Reglamento 1169/2011, art. 9.1.c, 9.2, 44 y anexo II; RD 126/2015, art. 4.1.b | ✔ |
| HO2 | **Platos con su receta** (escandallo, HO7): los alérgenos del plato se heredan de sus ingredientes y subrecetas; quitar o cambiar un ingrediente los recalcula. El cocinero puede añadir «puede contener» con su motivo, nunca quitar uno heredado sin dejar nota | RD 126/2015, art. 4.1.b; Reglamento 852/2004, anexo II, cap. IX, punto 9 (equipo usado con alérgenos) | ✔ |
| HO3 | **Carta con alérgenos** para sala: en pantalla (tablet del camarero) y en papel, en castellano como mínimo, con fecha de versión; cada cambio queda (quién, cuándo, qué). La versión vigente es el «registro escrito o electrónico» del art. 6.5.a.2.º, a dos toques para el inspector | RD 126/2015, arts. 6.2, 6.5.a y 10 | ✔ |
| HO4 | **Cartel y frases obligatorias** listos para imprimir: dónde se consulta la información de alérgenos o que se pregunte al personal (en cada zona de venta), y que el cliente puede llevarse lo que no ha consumido (salvo bufé libre) | RD 126/2015, art. 6.5.b; Ley 1/2025, art. 8 | ✔ |
| HO5 | **Consulta rápida en sala**: el camarero marca las alergias de la mesa y ve qué platos puede tomar y cuáles no, con el motivo | RD 126/2015, art. 6.5.a.1.º (información «cuando sea solicitada, antes de finalizar el acto de compra») | ✔ |

## Escandallo, compras y almacén

| # | Qué tiene que hacer | De dónde sale | Estado |
|---|---|---|---|
| HO6 | **Proveedores y productos** con unidad de compra y de receta (caja de 6 kg frente a gramos), precio del último albarán e historial de precios | Gstock (compras y recetas); N15 y N16 de centros | ✔ |
| HO7 | **Escandallo** de cada plato: ingredientes con cantidad y merma, coste por ración con el último precio, precio de carta y margen; aviso si el margen baja de lo que pone el dueño | Last.app («Escandallos»), Gstock («Gestión de recetas») | ✔ |
| HO8 | **Pedido a proveedor** sugerido desde el mínimo y lo previsto; se envía por correo o WhatsApp con un toque (nada sale solo) | Gstock (pedidos); Taller TA14 (se construye una vez para los dos); N7 de centros | ✔ |
| HO9 | **Recepción de mercancía**: lo que llega frente a lo pedido, temperatura de llegada de refrigerados y congelados con aviso fuera de rango, lote y caducidad, y entrada en el almacén | Reglamento 852/2004, art. 5 (registros); RD 1021/2022, art. 4.1 | ✔ |
| HO10 | **Ventas del TPV importadas** (CSV o Excel del cierre del día) para descontar ingredientes y calcular el coste real de la semana. Sin conexión en directo con ningún TPV | Lo que no hace el TPV (README); importar de centros (N22) | ✔ |
| HO11 | **Inventario y mermas**: recuento con la tablet, diferencia con lo teórico y mermas con motivo | Gstock (inventario); Cegid (Revo Stock aparte) | ✔ |

## APPCC del día

| # | Qué tiene que hacer | De dónde sale | Estado |
|---|---|---|---|
| HO12 | **Plan del local**: puntos de control propios (cámaras, abatidor, baño maría, freidoras…) con su límite, la persona responsable y la frecuencia. Límites de ejemplo con su artículo: tabla del art. 4.1 del RD 1021/2022, ≥ 63 °C en caliente, 4 °C u 8 °C en frío según vida útil, –18 °C congelado (RD 1086/2020, art. 30.2 a 30.4). El plan lo firma el responsable; el programa no dice que «cumple» | Reglamento 852/2004, art. 5.1 y 5.2; RD 1021/2022, art. 20 | ✔ |
| HO13 | **Registro del día** en la tablet de cocina: cada punto con su lectura, quién y cuándo; fuera de límite pide la medida correctora; lo apuntado no se cambia (se corrige con otra lectura con nota) | Reglamento 852/2004, art. 5.2.e y 5.2.g y 5.4 | ✔ |
| HO14 | **Enfriado y recalentado**: de 60 °C a 10 °C en menos de dos horas y 74 °C durante 15 segundos en menos de una hora desde la cámara, con cuenta atrás y aviso | RD 1086/2020, art. 30.6 y 30.7 | ✔ |
| HO15 | **Limpieza y desinfección** por zonas con su plantilla y firma de quien la hace | Reglamento 852/2004, art. 5 y anexo II, cap. I y V (copiado literal) | ✔ |
| HO16 | **Comidas testigo** solo cuando tocan (eventos de más de 40 personas por encargo, colectividades, comedores con menú común): etiqueta con fecha, 100 g, siete días, y aviso al tirarla | RD 1086/2020, art. 30.8 a 30.10 | ✔ |
| HO17 | **Carpeta para la inspección**: registros de temperaturas, limpieza, recepción y carta con alérgenos de un periodo, en PDF con su huella, a dos toques | Reglamento 852/2004, art. 5.4.a («pruebas … cuando la autoridad lo pida») | ✔ |

## Personal: turnos y registro de jornada

| # | Qué tiene que hacer | De dónde sale | Estado |
|---|---|---|---|
| HO18 | **Cuadrante semanal** por puesto (cocina, sala, barra), con turnos partidos, copiar semana y aviso si hay menos de 12 horas entre jornadas, más de 9 horas de trabajo efectivo en un día o un menor con más de 8. Los límites del convenio los pone el dueño | ET, art. 34.3 y 34.4; Factorial (turnos partidos en restaurantes) | ✔ |
| HO19 | **Registro de jornada**: cada persona apunta inicio y fin (y pausas) en la tablet con su PIN; corregir deja rastro; se guarda cuatro años y se exporta para la persona, sus representantes o la Inspección | ET, art. 34.9 | ◐ |
| HO20 | **Previsto frente a hecho**: horas del cuadrante frente a horas registradas por persona y semana; nunca calcula nóminas | Last.app (fichaje); N17 y N19 de centros | ✔ |

## Sala y reservas (sin online)

| # | Qué tiene que hacer | De dónde sale | Estado |
|---|---|---|---|
| HO21 | **Reservas por teléfono y en el local** por servicio (comida, cena) y zona, con comensales, alergias avisadas y nota; confirmación por WhatsApp con un toque la víspera; lista de espera | CoverManager y TheFork Manager (reservas); N4, N6 y N7 de centros | ✔ |
| HO22 | **Plano de mesas** sencillo por zona, con mesas que se juntan, y ocupación del servicio | Cegid Revo XEF (plano de salas), Revo Flow | ✔ |
| HO23 | **Grupos y eventos**: menú cerrado con sus alérgenos, señal y número de personas; si son más de 40 por encargo, pide la comida testigo (HO16) | Estudio de Álvaro (grupos piden eventos); RD 1086/2020, art. 30.8.e | ✔ |

## Listón de producto de Hostelería (como P1 a P5 de centros)

| # | Qué tiene que hacer | Estado |
|---|---|---|
| HP1 | Pantalla «Hoy» del encargado: APPCC pendiente y fuera de rango, quién entra y quién falta, reservas del día, pedidos que llegan, platos con margen bajo | ✔ |
| HP2 | El registro de temperaturas de la mañana se hace en menos de 2 minutos en la tablet de cocina, con guantes (propuesta: objetivos de 48 px, más que los 40 de ESTILO.md), medido en la prueba de extremo a extremo | ◐ |
| HP3 | Demo rica e inventada: un restaurante y un bar del mismo dueño, unos 40 platos con escandallo y alérgenos, un mes de registros del APPCC con algún fuera de rango corregido, cuadrantes, jornada y reservas | ◐ |
| HP4 | Recorrido de un día entero como dueño, encargado, cocina y sala, con capturas en 1440 y 820 | ✔ |
| HP5 | Revisión «¿parece un producto de 10.000 €?» por una persona, mejor un dueño o encargado de restaurante | ✘ |

## Lo que este programa no promete (y por qué)

- **TPV, comandas, cocina, delivery y cobro**: los tienen ya y no los mejoramos (README).
- **Reservas online** (web, Google, TheFork): necesitan la fase E (D-044, sin decidir).
- **Conexión en directo con el TPV**: no se ha leído la documentación de ninguna API. Se importa el cierre del día.
- **Que el APPCC «cumple»**: el programa lleva los registros; el plan y su validez son del responsable del local y de la autoridad (RD 1021/2022, art. 20).
- **Propinas, hojas de reclamaciones, licencias, aforo, horarios y precios a la vista**: convenio, asesor y normas autonómicas o municipales no leídas ([normativa.md](normativa.md#lo-que-no-se-ha-leído-y-no-se-promete)).
- **Registro de jornada «digital» de un real decreto nuevo**: no está en el BOE a 12/12/2026 (sumarios del 01/01 al 12/12/2026 revisados en L1); si se publica, se lee y se ajusta HO19.
- **Nóminas**: ni las calcula ni las sustituye.

## Fuentes (leídas el 13/12/2026)

Normas: ver [normativa.md](normativa.md) (BOE: RD 126/2015, RD 1021/2022, RD 1086/2020, ET art. 34, Ley 1/2025; EUR-Lex: Reglamento 1169/2011, art. 9, 12 y 44 y anexo II, y Reglamento 852/2004, art. 5 y anexo II entero, literales).

Programas del sector:
- CoverManager, restaurantes: https://www.covermanager.com/en/customers/restaurants/
- TheFork Manager, ficha en Capterra: https://www.capterra.es/software/1085063/TheFork-Manager
- Last.app, TPV: https://www.last.app/en/product/pos-software
- Cegid Revo XEF: https://www.cegid.com/ib/es/productos/tpv-hosteleria-software-restaurantes/ (leída en parte) y Revo Control: https://www.cegid.com/ib/es/productos/tpv-hosteleria-software-restaurantes/control-analitica/
- Gstock, ficha en Capterra (página 1 de 2): https://www.capterra.es/software/1019904/gstock
- Factorial, turnos en restaurantes (blog del proveedor, publicado el 06/03/2024 y cambiado el 06/09/2026): https://factorial.es/blog/gestionar-turnos-en-restaurantes/
- No se pudo leer: Skello (https://www.skello.es/blog/software-horarios-hosteleria redirige a otro dominio).
