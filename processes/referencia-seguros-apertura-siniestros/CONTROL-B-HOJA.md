# Control B · hoja para decidir (viernes 15/01/2027)

**La pregunta** ([plan](../../docs/10-plan-12-semanas.md)): ¿«20 siniestros inventados recorren lectura, extracción, reglas, revisión humana, apertura simulada y registro»? Lo deciden Juan y Álvaro. Para verlo en directo, el [guion](CONTROL-B.md).

**Lo que sale hoy, 30/12/2026:** los 20 recorren todo y acaban como estaba escrito antes de empezar, **con la IA simulada**: devuelve lo que ya está anotado en cada caso, no lee. El circuito está demostrado. **Que una IA entienda los mensajes, no.**

## El criterio, parte por parte

| Parte | ¿Está? | Prueba | Qué falta y quién |
|---|---|---|---|
| 20 siniestros inventados | Sí | [casos.json](casos/casos.json) | Que un tramitador diga si se parecen a los suyos: **Álvaro** |
| Lectura | Sí, solo de texto | `tests/db/test_mensajes.py` | Ni PDF, ni fotos, ni adjuntos. Decidir si hace falta ahora: **Juan y Álvaro** |
| **Extracción** | **Solo con IA simulada** | `tests/test_extraccion.py`: el esquema, los datos raros y los errores | Medirla con una IA de verdad ([guía](casos/GUIA-MEDIR.md)): **Juan**, que pone la clave y el gasto |
| Reglas | Sí | `tests/test_casos_siniestros.py`: 20 de 20 | En los 30 casos de más, tres sin regla (pregunta 33 de docs/21): **Juan y Álvaro**, mejor con un tramitador |
| Revisión humana | Sí | `tests/db/test_revision.py` | Que la haga alguien del oficio: **Álvaro** |
| Apertura simulada | Sí: 6 partes, cada uno con el sí de otra persona | `tests/db/test_apertura_y_libro.py` | Nada para el Control B. El número es inventado y no sale de aquí |
| Registro | Sí: 18 en el libro. Los otros dos no van: reclama un tercero, y falta la póliza | `tests/db/test_apertura_y_libro.py` | Que lo lea un abogado antes de usarlo con datos reales |
| Todo seguido | Sí, también si el programa se corta a mitad | `tests/db/test_ensayo_control_b.py` | Ensayarlo en el Mac: **Juan** |

## Recorrido con la pantalla
El 30/12, los 20 uno a uno y solo con la pantalla, con la cuenta de quien revisa y la de quien aprueba, a 1440 y a 820: acaban como se esperaba y sin errores. Lo hizo Claude en un navegador, **no una persona**. Donde se atascaba, arreglado:

- Si revisaba la gerente, nadie podía aprobar después y el parte se quedaba parado. Ahora se le avisa antes.
- «Te esperan» contaba lo que tiene que aprobar otra persona. Ahora sale aparte, y quien aprueba lo encuentra lo primero.
- Seis tarjetas iguales («FIC-HOG-001») y códigos («EX-03»). Ahora se lee qué pasó y por qué avisa.
- Lo que tiene que seguir una persona salía como «Terminado». Ahora dice que sigue fuera de aquí.
- Al entrar no se veía dónde estaban los siniestros, e Inicio enseñaba los mismos repetidos. Ahora se abre su bandeja.

Capturas: [la lista](../../docs/informes/capturas/2026-12-30/nv4-lista-1440.png) y [lo que ve quien aprueba](../../docs/informes/capturas/2026-12-30/nv4-aprobar-820.png).

## Lo que hay que decidir, en orden

1. **¿Vale con la IA simulada?** Propuesta de Claude: **no del todo.** Medir antes los 20 con una de verdad y mirar una línea del informe: «Se abriría un parte que no toca, sin que nada avise». Tiene que ser 0. Si no da tiempo, dar por bueno «el circuito» y dejar «la extracción» pendiente con fecha, por escrito. (Juan y Álvaro)
2. **El Control A,** que era el 18/12 y va antes: sigue sin darse por bueno. (Juan y Álvaro)
3. **D-056 y D-058:** cómo corre y cómo se guarda el proceso. Siguen como propuesta. (Juan y Álvaro)

No frenan el Control B: los textos de las cartas y cómo se cuentan los tres meses del libro (abogado), ni quién pone en marcha el proceso sin el botón de la demostración (Juan, al desplegar).

**Si sale que no,** el plan ya lo dice: panel y métricas de S10 a lo mínimo, y se termina esto primero.
