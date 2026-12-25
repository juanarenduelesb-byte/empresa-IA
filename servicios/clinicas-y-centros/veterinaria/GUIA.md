# Guía rápida: Veterinaria

Programa de [Clínicas y centros](../README.md) con el perfil de clínica veterinaria. Todo lo que sale en la demo es inventado: clínica, dueños, animales, chips (empiezan por 999, el prefijo que la norma ISO 11784 reserva para pruebas), vacunas, lotes y precios.

## Probarlo
```bash
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector veterinaria
```
Abre http://127.0.0.1:8765/ y entra como Marta Ruiz (PIN 4826), Diego Soler (PIN 7395) o Irene Calvo (PIN 5162, solo trabaja por las mañanas), los tres veterinarios; Sara Pons (recepción, PIN 3691) o Laura Méndez (dirección, PIN 2580). En el Mac, «Probar programa de centros.command», opción 7.

La demo es la **Clínica Veterinaria Demo (inventada)**: 48 clientes con 60 animales (sobre todo perros y gatos, y algún conejo, hurón y agapornis), tres semanas de consultas atendidas y cobradas, el día de hoy en marcha y la semana que viene a medio llenar.

## Qué mirar
1. **Hoy** (recepción o dirección):
   - **La cirugía de hoy:** una esterilización en el quirófano (o la cirugía que ya tocara ese día). Si todavía no ha empezado, sale en «Falta firmar» porque el dueño aún no ha firmado la autorización de cirugía y anestesia. Si abres la demo de noche, ya está hecha, firmada antes de entrar y cobrada.
   - **Vacunas de este mes:** una línea por animal con lo vencido (rabia, polivalente, trivalente felina, desparasitaciones) y lo que toca hasta fin de mes, si ya tiene cita y el botón de WhatsApp con todo lo que le toca escrito (abre el mensaje; nada se envía solo). Una ya está avisada por recepción. Hay cachorros y gatitos a mitad de la primovacunación: primera dosis hace unas tres semanas y la segunda este mes.
   - **Stock bajo:** el pienso de perro está por debajo del mínimo («Pedir»).
2. **Agenda › Día › «Consultas y quirófano»:** las consultas en sus dos salas y las cirugías solo en el quirófano, que nunca se reserva dos veces. Cada cita dice el animal y su dueño. Al crear una cita, la clínica solo ofrece las salas que valen para el servicio (una esterilización, solo el quirófano). En la **lista de espera** cada apunte es de un animal y «Dar la cita» se la da a ese animal (dos animales del mismo dueño pueden esperar el mismo servicio).
3. **Detalle de la cirugía:** «Falta firmar» con el botón para firmar en la tablet. El documento firmado lleva el animal (especie, raza, sexo, chip, último peso y alergias), la intervención, el día, el veterinario y el quirófano, y solo vale para esa cita.
4. **Ficha del cliente › Animales:** sus animales con especie, raza, edad en palabras, chip y alergias. En cada animal:
   - **Peso** con gráfica de evolución (los cachorros crecen; los adultos varían poco).
   - **Cartilla** de vacunas y desparasitaciones con la próxima dosis calculada y su estado (vencida, pronto, al día).
   - **Historia** del animal por versiones (solo veterinarios y dirección); sus alergias salen como aviso en cada cita.
   - Un animal de un cliente está de baja (fallecido): su historia y sus dosis se quedan, pero la cartilla ya no anuncia lo que «toca», no se le apunta peso y no tiene citas después de la baja (su dueño viene con su otro animal). Si das de baja un animal con citas pendientes, el programa te dice cuáles quedan para que las anules y no le recuerda ninguna al dueño. Si ha **cambiado de dueño**, dalo de baja con ese motivo y de alta con el nuevo: puede llevar el mismo chip.
5. **Caja:** consultas, vacunas y cirugías con el IVA general, y venta de pienso y antiparasitarios que descuenta stock.
6. **Gestión** (dirección): **Vacunas y desparasitaciones** (las pautas de la demo son ejemplos y lo dicen), **Consultas y quirófano**, **Servicios** («se hace en el quirófano») y **Productos y stock**.

## Antes de vender
- **Revisión** de la autorización «Cirugía y anestesia» por el abogado y por un veterinario, y del IVA general de servicios y productos por el asesor fiscal. Todo lo legal es borrador.
- **Pautas de vacunación:** las de la demo son intervalos de ejemplo, no una recomendación; cada clínica pone las suyas (la periodicidad de la rabia la fija cada comunidad autónoma).
- Que el abogado confirme que el aviso de vacunas, como el recordatorio, no necesita el permiso de comunicaciones comerciales.
- VERI*FACTU (común, N14).

## Lo que no está
- Recetas veterinarias ni su comunicación a las bases de datos oficiales de prescripción.
- Alta del chip en el registro de identificación de animales de cada comunidad: el programa guarda el número, no lo registra.
- Hospitalización, laboratorio, radiografías o lector de chip conectados al programa.
- Las vacunas, pesos, historias y lotes de la demo son inventados: no son pautas clínicas.
