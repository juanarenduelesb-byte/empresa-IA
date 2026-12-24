# Auditoría de Concesionario (K6, 22/12/2026)

Un día con la demo de Concesionario (todo inventado) como dueña, administración y comercial, el paso de un lote a su puja máxima medido (CP2 y CP4 de [TERMINADO.md](../TERMINADO.md#concesionario-compraventas-que-compran-en-subastas)) y los permisos de cada ruta por rol. Los fallos se apuntan aquí para K7. Guía de la demo: [GUIA.md](GUIA.md).

## Cómo se hizo
- Demo recién arrancada (`python3 -m centros --demo --sector concesionario`; el perfil sigue sin activar), una vez en 1440×900 y otra en 820×1180, con el mismo guion: [auditoria/recorrido.py](auditoria/recorrido.py) (Playwright y Chrome; no es una prueba de CI ni una dependencia).
- **Dueña** (Laura): Hoy, un lote nuevo, un lote ganado que pasa al stock, Informes, Gestión, Clientes, una ficha, Caja y Agenda. **Administración** (Sara): vende el coche reservado con su factura, cobra lo que falta de otro y lo entrega, Hoy, Caja y Gestión. **Comercial** (Marta): Hoy, el stock, una ficha, Agenda, Clientes y Caja.
- [auditoria/permisos.py](auditoria/permisos.py): las 154 rutas `GET` con los tres roles y, en lo que recibe el comercial, las claves de compra y margen y el importe exacto de la compra, el coste y el margen de cada coche. Las rutas que escriben se han revisado leyendo el código de cada una, no llamándolas.
- Capturas `k6-*` en [docs/informes/capturas/2026-12-22/](../../../docs/informes/capturas/2026-12-22/).
- **Resultado:** todos los pasos salen bien en los dos anchos y sin errores de JavaScript. La única página más ancha que la pantalla es la ficha del cliente (F9).

## CP2: de un lote a su puja máxima
Con lo que trae una ficha de subasta: subasta, n.º de lote, marca, modelo, kilómetros, combustible, salida y a cuánto se vendería.

- **11 toques y 46 teclas** en 1440 y en 820. La puja máxima sale al guardar.
- **Estimación para una persona (hipótesis, no medida):** con el *Keystroke-Level Model* de las otras auditorías (1,2 s por toque, de 0,5 a 1,2 s por tecla, 1,35 s de pensar por cada paso): **entre unos 48 y 81 segundos**. El objetivo es menos de un minuto: **solo lo cumple quien teclea rápido**.
- No cuenta lo que cuesta decidir a cuánto se venderá el coche, que es lo difícil.
- **Para ✔ falta** que lo haga una persona con cronómetro (con CP5). Ver F6.

## CP4: el día por papeles
- **Dueña:** «Hoy» abre con los lotes, su máxima y los parados; de un lote ganado al stock se pasa sin volver a escribir el coche. Fallos: F2, F3, F5, F6, F7, F9, F10.
- **Administración:** vender, cobrar y entregar van seguidos; la factura en REBU lleva su mención y no enseña el margen. Fallos: F4, F5, F7.
- **Comercial:** no recibe compra, gastos, margen ni lotes en ninguna ruta. Fallos: **F1**, F4.

## Permisos
- **Compra y margen:** ninguna de las rutas `GET` se los da al comercial. Los cuatro avisos del guion son los textos de los desplegables («compra», «pujado»), sin datos de ningún coche.
- **Rutas que escriben, de coches:** comprar, gastar, papeles, precio, vender, cobrar, devolver y la mesa entera piden dueño o administración; las reglas de compra y pasarse de la máxima, solo el dueño. El comercial puede reservar con su señal (sin rebajar el precio), apuntar la entrega y abrir un arreglo en garantía.
- **Lo que sobra:** la caja y las facturas (F1).

## Fallos (para K7)
Importancia: **alta** (dinero, datos o ley), **media** (la empresa lo notaría el primer día), **baja** (aspecto o texto).

| # | Importancia | Qué pasa | Dónde | Propuesta |
|---|---|---|---|---|
| F1 | Alta | **El comercial ve la caja de la empresa y todas las facturas, y puede cobrar tickets.** Ve lo cobrado hoy (15.400 €) y por la API la lista de facturas con el NIF y el domicilio de cada comprador. «Hoy» ya se lo quitaba y la Caja no | `k6-c-caja` | Como el mecánico (T16) y el jefe de obra (R1): sin Caja, 403 en caja, tickets y facturas. Clientes y agenda, sí: es quien vende |
| F2 | Media | **Informes habla de un centro.** «Ticket medio 0,00 €», «Ocupación de la agenda 1 %», «Clientes atendidos 0» y «Por profesional» y «Servicios» vacíos, con 40.870 € facturados. No dice cuántos coches ni qué dejan | `k6-d-informes` | Coches vendidos, lo que dejan de media y días en casa, desde sus ventas; fuera lo vacío |
| F3 | Media | **El ZIP con todos los datos no trae los papeles escaneados de los coches**, y los coches, las ventas y los lotes solo van como tablas internas, con claves y céntimos: no hay una hoja que abra una persona | Gestión › Importar y exportar | Los archivos de los papeles y tres hojas para Excel, solo para el dueño |
| F4 | Media | **La caja vende visitas y bonos:** «Prueba de conducción 0,00 €» y «Vender un bono de sesiones» | `k6-c-caja` | Solo productos sueltos, y decir que un coche se cobra en su ficha |
| F5 | Media | **La ficha del cliente no enseña sus coches.** Quien compró uno sale con «0 visitas» y «0,00 € en total» | `k6-d-ficha-cliente` | Sus coches (reservado, comprado, en garantía) arriba y sin esas dos cifras |
| F6 | Media | **CP2 se queda en el límite.** 16 de las 46 teclas son el nombre de la subasta, que casi siempre es la misma | `k6-d-cp2` | Traer puesta la última subasta |
| F7 | Baja | Textos de centro: «Cómo va el centro», «textos del centro», «Díselo a quien dirige el centro», «ya está en el centro» | `k6-d-informes`, `k6-d-gestion` | «La empresa», como Reformas |
| F8 | Baja | La nota de Impuestos no dice de dónde salen los coches ni que el IVA del REBU es solo el del margen | Informes › Impuestos | Decirlo con su artículo |
| F9 | Baja | La fecha de nacimiento se sale de la ficha del cliente (5 px de más en 1440 y 21 en 820) y en Informes el día 22 se lee «2». **Pasa en todos los sectores** | `k6-d-ficha-cliente`, `k6-d-informes` | Dar su sitio al campo |
| F10 | Media | **Un coche recién ganado parece dejar más de lo que se calculó.** El Lince A-104 dejaba 1.278,35 € en la mesa (con 1.779,50 € de gastos previstos) y su ficha dice 3.057,85 €: aún no tiene gastos apuntados y no se avisa | `k6-d-ganado-coche` | En la ficha, lo previsto en la mesa al lado de lo de hoy |

## Lo que queda fuera
- Que lo mire un compraventa (CP5): socios.
- El cronómetro de CP2 con una persona.
- Las preguntas 22.a a 22.h, para el asesor y el abogado.
- No se ha leído norma nueva.

## Arreglos de K7 (22/12/2026)
Cada uno con su prueba en `tests/centros/test_concesionario_k7.py`, salvo F9, que es solo de aspecto. El mismo recorrido, repetido en 1440 y 820: sin fallos, sin errores de consola y sin páginas más anchas que la pantalla. Capturas `k7-*`.

| # | Estado | Qué cambia |
|---|---|---|
| F1 | **A medias** | El comercial ya no tiene Caja: ni la pestaña, ni el atajo, ni la API (caja, tickets y cobrar dan 403). **Queda:** por la API sigue recibiendo la lista de facturas, que no sale en ninguna pantalla suya. K3 lo dejó así con una prueba, y una tanda no cambia pruebas: lo decide Juan |
| F2 | Hecho | Informes con coches vendidos, lo que han dejado, días hasta venderlos y la lista de más a menos |
| F3 | Hecho | `coches.csv`, `ventas_coches.csv` y `lotes.csv` en el ZIP, y los archivos de los papeles. Un importe negativo sale como número y no como texto, en todos los sectores |
| F4 | Hecho | La caja solo vende productos, también por la API |
| F5 | Hecho | Pestaña «Coches» en la ficha del cliente: reservado, comprado, lo que debe y hasta cuándo tiene garantía |
| F6 | Hecho | La última subasta viene puesta |
| F7 | Hecho | «La empresa» en Hoy, Informes y Gestión. Quedan textos comunes con «centro» en pantallas de configuración (tablets, copias, correo) |
| F8 | Hecho | La nota de Impuestos explica de dónde salen los coches y cita el art. 137.Uno de la Ley 37/1992 |
| F9 | Hecho | La fecha cabe en la ficha y el día se lee entero, en todos los sectores |
| F10 | Hecho | La ficha del coche que vino de la mesa dice lo que se calculó allí y los gastos que faltan por apuntar |

**CP2 otra vez:** de 46 a **30 teclas** y de 11 a **10 toques**. Con el mismo modelo, **entre unos 38 y 59 segundos**: ya cabe en el minuto, pero sigue siendo una estimación, no una medida con una persona.
