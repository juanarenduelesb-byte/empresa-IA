# Lista de terminado: Complementos con IA

Todo lo que promete el competidor para cada programa (su web, 03/12/2026), con nuestras palabras. Un programa está terminado cuando cada línea está en ✔ con prueba y captura, con la estética de [ESTILO.md](../clinicas-y-centros/ESTILO.md) y el listón de producto de [clinicas-y-centros/TERMINADO.md](../clinicas-y-centros/TERMINADO.md). Esta familia se empieza cuando la anterior esté terminada ([PLAN-NOCHES.md](../PLAN-NOCHES.md)). Se pueden añadir cosas; quitar, no.

Estados: ✘ no hecho · ◐ a medias · ✔ hecho, con pantalla y prueba.

## Recepcionista (contesta el teléfono 24 horas)

| # | Qué tiene que hacer | Estado |
|---|---|---|
| RC1 | Contesta con voz natural en español a cualquier hora (y dice que es una IA) | ◐ |
| RC2 | Da, cambia y anula citas en la agenda, y recibe reservas online 24 horas | ◐ |
| RC3 | En talleres, dice a cada cliente cómo va su coche | ◐ |
| RC4 | Toma recados y pasa la llamada a una persona cuando hace falta | ◐ |
| RC5 | Complemento de cualquier programa de centros, de Taller o de Reformas | ◐ |

**Por qué todo está en ◐ (25/12/2026, C1).** El asistente está hecho por escrito, con reglas y sin IA, con pantallas y pruebas, pero **ningún cliente puede escribirle todavía**: solo se le habla desde el simulador del programa. Falta en cada línea: RC1, la voz (proveedor de pago); RC2, un canal abierto al público (D-044, sin decidir); RC3, lo mismo; RC4, pasar una llamada, porque pasa la conversación y deja el recado; RC5, Alojamientos, Concesionario, Hostelería, Presupuestos y Gestión. Qué hace y qué no: [recepcionista/README.md](recepcionista/README.md).

## Lectura IA (complemento de Gestión)

| # | Qué tiene que hacer | Estado |
|---|---|---|
| LI1 | Adjuntar el PDF o la foto de la factura del proveedor | ✔ E3 (25/12): la bandeja de [Facturas](../empresas-y-autonomos/facturas/README.md) |
| LI2 | Proveedor, NIF, número, fechas, IVA, retención y total, rellenos solos | ◐ E3 (25/12): de un PDF o una foto, hecho y **apagado**, probado con un lector simulado. De una factura electrónica, sí se rellenan solos y sin IA (FA5) |
| LI3 | Comprueba que los importes cuadran | ✔ E3 (25/12) |
| LI4 | Con la clave de IA del propio cliente (el competidor dice unos 2 céntimos por factura) | ✘ |
