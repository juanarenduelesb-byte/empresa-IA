# Recepcionista

Complemento del programa de centros: un asistente automático que contesta **por escrito**, da, cambia y anula citas, dice cómo va el coche en un taller y deja los recados a una persona. Familia: [Complementos con IA](../README.md).

- **Estado (25/12/2026):** hecho por escrito y **con reglas, sin IA** ([lista](../TERMINADO.md)). Solo se habla con él desde el simulador del programa: **no hay ningún canal conectado** (ni WhatsApp, ni web, ni teléfono), así que un cliente de verdad todavía no puede escribirle.
- **Referencia del mercado:** el competidor analizado lo vende a 690 € + IVA, pago único, **con voz** (03/12/2026). El nuestro no tiene voz: no es lo mismo ni debería costar lo mismo. Lo decide Álvaro.
- **Normas leídas:** [normativa.md](normativa.md).
- **Código:** `recepcionista.py` (la conversación), `recepcionista_lengua.py` (lo que entiende), `rutas_recepcionista.py`, `recepcionista_demo.py` y `web/recepcionista.js`, en el [programa de centros](../../clinicas-y-centros/programa/README.md). Pruebas: `tests/centros/test_recepcionista.py`.

## Verlo

```
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector peluqueria --complemento recepcionista
python3 -m centros --demo --sector taller --complemento recepcionista
```

En un centro de verdad se pone igual, sin `--demo`, y se queda puesto. Sin eso, el programa es el de siempre.

## Qué hace

| Le escriben | Contesta |
|---|---|
| «Corte de pelo el jueves por la tarde» | Tres horas libres de la agenda de verdad; pregunta solo lo que falte y confirma antes de dar la cita |
| «Quiero cambiar la del viernes al lunes a las 5» | Comprueba quién es, dice qué cita es y la mueve si lo confirma |
| «¿Cómo va mi coche?» (Taller) | En qué punto está y para cuándo; nunca un importe ni una avería |
| «¿Cuánto cuesta el tinte?», «¿a qué hora abrís?» | El precio, el horario, cuánto dura y hasta cuándo se puede anular, según el programa |
| «¿Se paga con tarjeta?», «¿trabajáis con mi seguro?», «¿hay lista de espera?» | Que de eso no tiene el dato, y ofrece pasárselo al equipo |
| «Quiero dejar la terapia», «no me mandéis más mensajes», «quiero mi historial» | Lo pasa a una persona |
| Una queja, dinero, un síntoma, un coche que no frena o con un testigo encendido | Lo pasa a una persona, con su recado |
| Una urgencia o alguien que se quiere hacer daño | El 112, el 024 o el 016 antes que nada, y recado urgente |

**Cómo sabe quién es:** por el teléfono desde el que escribe, si es de una sola ficha. Si no, pide nombre y apellido, el teléfono de la ficha y el día de la cita (en el Taller, la matrícula y el número del resguardo), y con eso solo enseña esa cita o ese coche. Al segundo fallo pasa a una persona, y con cuatro en un día desde el mismo teléfono ya no comprueba nada más, aunque se abra otra conversación. Lo mismo con cuatro fallos en un día buscando la misma ficha o la misma matrícula, aunque se cambie de teléfono; al cliente que escribe desde el suyo no le afecta. La respuesta es la misma exista o no la ficha.

**Lo decide siempre una persona:** cambiar o anular con menos de 24 horas (se ajusta), anular una cita ya cobrada, cirugías, los servicios que quite dirección, una segunda cita a la misma hora y la primera visita de un animal.

**También en la web (27/12/2026):** en las demos de Peluquería y Taller de esclusa.eu se le escribe como un cliente, desde «Qué probar» o desde la ficha. Dice que no está conectado y que no se puede comprar.

[Capturas](../../../docs/informes/capturas/2026-12-25/recepcionista/) de la peluquería y el taller en 1440, 820 y 390.

## Lo que no hace, y hay que decirlo

- **No habla por teléfono.** Voz y teléfono necesitan un proveedor de pago.
- **No está conectado a WhatsApp ni a la web.** Pide una decisión de Juan (reservas desde fuera, D-044) y, para WhatsApp, la cuenta de empresa del cliente.
- **Entiende frases normales, no cualquier cosa.** Son reglas. A la segunda que no entiende, pasa a una persona.
- **Comprobar por nombre, teléfono y día no es infalible:** alguien muy cercano puede saber los tres.
- **Da las horas que dice la agenda.** Si nadie ha puesto los festivos en Gestión, ofrecerá el día 1 de enero.
- Todavía no trabaja en Alojamientos, Concesionario, Hostelería, Presupuestos ni Gestión.

## Antes de venderlo
Decidir el canal, que lo mire un abogado (pregunta 28 de [docs/21](../../../docs/21-trabajo-nocturno.md)) y los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
