# Decisiones propuestas de la semana S5 · 21 al 27/12/2026

Encargo del viernes 25/12, parado desde las 18:37 y hecho el lunes 28/12 por la noche. **Todo es propuesta:** nada de esto está en [DECISIONS.md](../../../DECISIONS.md). Lo que un socio acepte se escribe allí con el siguiente número libre (hoy, D-069).

El encargo de noviembre pedía las entradas D-013 a D-017. Ya existen desde el 17/11, así que aquí van las que esta semana han quedado **sin tomar o sin apuntar**, y qué hacer con las que llevan semanas en propuesta.

## En tres líneas

- Hay cuatro decisiones sin tomar o sin apuntar. La que más pesa: si el Control B vale con la IA simulada.
- Hay 31 decisiones en propuesta. Casi todas llevan semanas funcionando: se pueden cerrar en una sentada.
- Contestando «sí» o «no» a los seis puntos de abajo queda todo al día.

## Cuatro entradas nuevas

### 1. El Control B se da por bueno solo con la lectura medida con una IA de verdad
- **Decisión (propuesta):** el 15/01 se puede enseñar el circuito con la IA simulada, pero el control no se marca como superado hasta medir los 20 casos con un modelo real y escribir el resultado, sea cual sea.
- **Motivo:** el criterio de [docs/10](../../10-plan-12-semanas.md#controles-de-paso) dice «lectura, extracción». La IA simulada devuelve lo ya anotado, así que su 20 de 20 no mide nada.
- **Alternativas descartadas:** darlo por bueno con la simulada (esconde el mayor riesgo técnico); retrasar el control (la medición está preparada y es corta).
- **Riesgo:** que el acierto salga bajo. Es mejor saberlo el 08/01 que delante de un cliente.
- **Quién:** los dos. **Antes de:** 08/01/2027.

### 2. Ningún programa nuevo hasta tener tres visitas con fecha
- **Decisión (propuesta):** se aprueba la regla de la [hoja de la visita](../../../negocio/comercial/guiones-y-materiales/hoja-de-la-visita.md#la-regla-escrita-antes-de-salir) y, hasta tener tres visitas con fecha al mismo tipo de negocio, las noches no construyen programas nuevos. Sí arreglos, la oficina y el proceso de referencia.
- **Motivo:** hay dieciséis demos y no consta que un cliente haya probado ninguna.
- **Alternativas descartadas:** seguir construyendo en paralelo (es lo que se ha hecho, y cada programa añade mantenimiento); parar del todo (los arreglos y el Control B no dependen de las visitas).
- **Riesgo:** tres visitas no demuestran nada; solo ordenan qué se hace primero. La propia hoja lo dice.
- **Quién:** los dos. **Antes de:** la primera visita.

### 3. La oficina publicada lleva el cerebro para invitados
- **Decisión:** el `brain.json` que se publica es siempre el de invitados, sin lo de los socios, el dinero, las empresas reales ni los exámenes. Lo dijo Juan el 28/12 al lanzar la noche; falta escribirlo.
- **Motivo:** la oficina tiene invitados de fuera y el archivo se puede descargar entero.
- **Alternativas descartadas:** dos oficinas (doble mantenimiento); quitar a los invitados (lo decide Juan y no lo ha pedido).
- **Riesgo:** los agentes de cuentas y comercial trabajan sin esos documentos, y sus entregas saldrán más pobres en esos temas.
- **Quién:** Juan.

### 4. El volcado nocturno de la oficina a GitHub se da por suspendido
- **Decisión (propuesta):** D-017 pasa a «suspendida» en la parte del volcado, y la oficina deja de prometerlo. Lo demás de D-017 (regenerar y comprobar con GitHub Actions) sigue.
- **Motivo:** el último fue el 27/11. Volverlo a poner copiaría al repositorio lo que escriba cualquier invitado.
- **Alternativas descartadas:** retomarlo tal cual (por lo anterior); retomarlo filtrando por autor (la base no distingue a un socio de un invitado).
- **Riesgo:** lo que se hable en la oficina no llega al cerebro. Lo que Claude hace fuera sí queda en Git.
- **Quién:** Juan.

## Las que llevan tiempo en propuesta

| Grupo | Cuáles | Qué propongo |
|---|---|---|
| **5. Ya sustituidas por otra** | D-014 (motor en memoria, por D-056), D-016 y D-034 (vistas 3D anteriores, por D-060), D-019 (calidad que frena, por D-063) | Marcarlas como sustituidas, con el número que las sustituye |
| **6. Funcionando desde hace semanas, sin queja** | D-001, D-013, D-015, D-018, D-020, D-021, D-025, D-027 a D-033, D-035, D-037, D-038 | Aprobarlas en bloque. Antes, leer dos: **D-033** (elegir Keycloak es un compromiso, y falta saber si usáis Microsoft 365) y **D-029** (Claude sube directo a `main`, sin que nadie revise antes) |
| Piden pensarlo una a una | D-052 y D-053 (VERI\*FACTU y servicios a medida), D-056 y D-058 (cómo corre el siniestro: hacen falta para el Control B), D-057, D-062, D-066, D-067 y D-068 (programas) | No en bloque. Empezar por D-056 y D-058, antes del 08/01 |
| Pedidas por Juan, a falta de su visto bueno | D-060, D-061, D-063, D-064, D-065 | Darlas por buenas cuando la oficina de esta noche esté probada |

**D-017** es la número 31 y va en el punto 4.

## Una objeción

Con 31 propuestas abiertas, «propuesta» ya no quiere decir nada: se construye encima igual. Si una decisión lleva dos semanas en uso y nadie la discute, conviene aprobarla o quitarla en la revisión del viernes.
