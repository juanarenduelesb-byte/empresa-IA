# Auditoría de Presupuestos (B5, 22/12/2026)

Recorrido de un día con la demo (todo inventado) como titular, administración y colaborador, y un presupuesto de seis líneas medido (PRP2 y PRP4 de [TERMINADO.md](../TERMINADO.md)).

## Cómo se hizo
- Demo recién arrancada, una vez en 1440×900 y otra en 820×1180, con el mismo guion: [auditoria/recorrido.py](auditoria/recorrido.py) (Playwright; no es una prueba de CI ni una dependencia).
- Capturas `b5-*` en [docs/informes/capturas/2026-12-22/](../../../docs/informes/capturas/2026-12-22/). Ningún error de consola ni página más ancha que la pantalla.
- **Lo hizo la misma tanda que construyó el programa.** Una mirada de fuera encontraría más.

## PRP2: seis líneas, de cero a PDF
Cliente nuevo (solo el nombre), título, seis tarifas con su cantidad, quién contrata, presentar y descargar.

- **8 toques y 114 teclas**, igual en las dos pantallas. Unos 3 s de máquina.
- **Estimado para una persona (hipótesis, sin medir):** con los valores usados en Reformas (1,2 s por toque; de 0,5 a 1,2 s por tecla) y 1,35 s para pensar en cada uno de los 14 pasos, **entre un minuto y medio y tres minutos**. No cuenta decidir qué trabajo hace falta, ni apuntar el teléfono del cliente.
- **Para ✔ falta** que lo haga una persona con cronómetro. La cuenta supone que las tarifas ya están puestas: el primer día cuesta mucho más.

## Fallos

| # | Importancia | Qué pasaba | Arreglo |
|---|---|---|---|
| F1 | Alta | Las tarifas no se podían importar sin columnas de código y de unidad, que el Excel de un autónomo no suele llevar; y la pantalla de importar hablaba de productos, bonos y ventas | Bastan «qué haces» y el precio: el código se pone solo, la unidad es «ud» y lo repetido se detecta por el texto. Textos propios |
| F2 | Media | La ficha del cliente enseñaba «Gastado 0,00 €», «Gasto medio» y «Aquí aparecerán sus facturas» en un programa que no factura | Fuera en este perfil |
| F3 | Media | Gestión decía «el precio sale al cobrar» y marcaba «Precio de ejemplo» en visitas que no llevan precio; la cita decía «0,00 €» | «Tipos de visita», sin esos textos. La tabla conserva la columna de precio, a cero |
| F4 | Alta | El colaborador tenía «Nueva cita» y «Buscar hueco», que fallaban al buscar cliente, y por la API podía dar, mover y anular citas de cualquiera | Solo mira: el servidor no le deja cambiar nada y los botones no salen. Su cita se abre con el teléfono para llamar. Una prueba recorre todas las rutas del programa con este perfil: solo le quedan cuatro, de lectura |
| F5 | Alta | Al construirlo, «Hoy» y «Agenda» del colaborador no se abrían | Pantalla propia y prueba |
| F6 | Media | En «Hoy», una cita dentro del plazo para desistir salía en verde junto a «No empieces hasta…» | Sale en ámbar |

Las pruebas están en `tests/centros/test_presupuestos_b1.py` y `test_presupuestos_b5.py`; F6 no tiene prueba, solo se ha mirado.

## Lo que se queda como está
- **El colaborador ve a qué hora tienen cita los demás**, sin quién, como el jefe de obra en Reformas.
- **«Mis datos» lo cambia también administración**: en un negocio de una o dos personas parece razonable; que lo confirme quien lo use.
- **Al pulsar WhatsApp se apunta como enviado** aunque luego no se mande. No hay forma de saberlo desde aquí; se avisa en la guía y el código.
- **La demo abre el correo y el WhatsApp de verdad** con direcciones y teléfonos inventados: no pulses «enviar» en ellos.
- **Textos con «centro»** en Copias, Tablets y Festivos: son del núcleo común y no se han tocado.
