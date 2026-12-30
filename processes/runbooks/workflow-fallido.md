# Siniestro parado o a medias

**Proceso:** P22, P35 · **Estado:** draft · **Ensayado el 30/12/2026** por Claude, en Docker sobre Linux y con datos inventados: el programa matado a mitad de una lectura (siguió solo a los 3 minutos) y la conexión cortada justo al abrir un parte (no lo repitió). Sin ensayar: con una persona y con una aseguradora de verdad, que hoy es simulada.

Se arregla desde la pantalla de Siniestros. **Nunca hace falta tocar la base de datos.**

## Qué ves y qué haces
| Qué ves | Qué ha pasado | Qué haces |
|---|---|---|
| Lleva un rato sin moverse, sin aviso | El programa se cayó mientras trabajaba | **Espera tres o cuatro minutos.** Lo retoma él y cuenta como un intento. Si no, mira que `/health` conteste y que no haya una parada puesta |
| «Parado», y la IA no contestó o contestó mal | Se acabaron los intentos | «Que siga» si crees que ya funciona, o «Leerlo yo». Si son varios, [caída](caida-proveedor-ia.md) |
| «Parado», «Tope de gasto de IA» | Otra llamada podía pasarse del tope | [Coste anómalo](coste-anomalo.md) |
| «Se llamó con una aprobación y no consta que saliera bien» | Se cortó al hablar con la aseguradora. **Puede estar abierto o no** | Lo de abajo |
| Otro motivo | Un permiso, una regla o un error del programa | Lee el motivo. Si no lo entiendes, no pulses «Que siga»: avisa a quien lleve el código |

## No sabes si el parte se abrió
1. Pregunta a la aseguradora por el canal de siempre.
2. Contesta en la pantalla si se abrió y, si te lo dan, con qué número. Lo hace alguien con permiso para aprobar; al resto no le deja.
3. Si se abrió, el programa sigue y lo termina. **No lo abre otra vez:** ni solo, ni aunque alguien diga que siga.

## Al acabar
Comprueba que el siniestro ya no pone «Parado». Si se repite en varios, apúntalo en la [plantilla de incidente](../../precedents/plantilla-incidente.md).

## No hacer
- Cambiar el estado en la base de datos.
- Abrir el parte por otro lado sin preguntar antes a la aseguradora.
