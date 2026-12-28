# Probar el programa de Hostelería

La que ve quien lo usa está dentro del programa, en el botón **Guía** (N4): cambia según quién entra.

Demo inventada: la Taberna Ejemplo, con 40 platos, un mes de cocina, compras, ventas y turnos, y tres semanas de reservas. Está **sin activar** (lo decide un socio), así que no sale en la lista de sectores.

- **Verla:** en esclusa.eu, zona de Servicios (con contraseña).
- **Enseñarla a un dueño:** el [guion de diez minutos](../../negocio/comercial/guiones-y-materiales/demo-bar.md).
- **Recorrerla sola, con capturas:** `python3 servicios/hosteleria/auditoria/recorrido.py 1440 capturas/`

| Persona | Papel | PIN | Qué mirar |
|---|---|---|---|
| Laura Méndez | Dueño | 2580 | Hoy · Almacén › Ventas y coste · Carta › Platos y costes · Cocina › Inspección |
| Sara Pons | Encargado | 3691 | Almacén › Pedidos · Turnos › La semana (la que viene, con un aviso) · Turnos › Horas del equipo |
| Diego Soler | Equipo, cocina | 7395 | Cocina › Temperaturas · Almacén › Recibir (el pescado de hoy) · Turnos › Fichar |
| Ana Vidal | Equipo, sala | 9173 | Sala › Reservas y Plano · Carta › Para una mesa · Turnos › Mis horas (tiene una corrección por contestar) |

**Cuatro cosas que enseñar en cinco minutos**

1. Una mesa avisa de una alergia: se apunta en la reserva y se ve qué platos la llevan, con la carta de hoy.
2. Llega el pescado a 7 °C: el programa no lo deja pasar sin decir qué se hizo, y queda en la carpeta de la inspección.
3. El jamón: sale más del que dicen las recetas. «Ventas y coste» lo pone en euros.
4. La semana que viene, Irene sale a las 00:30 y entra a las 12:00: el cuadrante avisa antes de publicarla.

**Lo que hay que decir siempre:** va al lado del TPV, no cobra ni factura; no calcula nóminas; no dice que el local «cumple»; no manda ningún mensaje solo; no hay reservas por internet.
