# Veredicto de Calidad · Resumen AS-IS, Correduría Ejemplo Sur (caso inventado)

**Ronda 1 de 4 · Revisa:** Calidad y riesgo (`calj`) · **Para:** Juan · **Fecha:** 06/12/2026

## Conclusión

**No pasa. Se devuelve.** No puede llegar a Álvaro tal como está. Tiene tres problemas graves:

1. Hay una cifra sin fuente presentada como real: el ahorro del 60 %. Por la regla del puesto, eso ya basta para que no cumpla.
2. Propone que la IA decida la cobertura. Es una decisión legal y contractual que nuestras reglas reservan a una persona. Además, probablemente no la toma la correduría.
3. Da como datos medidos unas cifras que la entrevista solo da como rangos aproximados.

El arreglo es sencillo: un AS-IS describe lo que hay hoy. Ni promete ni propone soluciones.

> Alcance: solo he visto el extracto y las notas del mensaje. No he podido contrastarlo con la plantilla AS-IS de `processes/`, con el mapa adjunto ni con la guía de diseño. Lo que dependa de eso va marcado [POR CONFIRMAR].

## Criterio de aceptación aplicado

No venía ninguno, así que he fijado este para un resumen AS-IS:

- Describe el proceso actual, no la solución.
- Cada cifra trae su fuente y su grado de certeza (medido, estimado o sin dato).
- Separa hecho, hipótesis y propuesta.
- No promete resultados al cliente.
- No incluye datos personales innecesarios.
- Dice que los datos son inventados.

## Puntuación (1–5)

| Criterio | Nota | Motivo |
|---|---|---|
| Criterio | 2 | Mezcla el AS-IS con la propuesta y con una promesa de ahorro |
| Completo | 2 | Falta la excepción «falta la póliza», la estacionalidad y lo que no se midió |
| Veracidad | 1 | Un 60 % sin fuente y rangos convertidos en cifras exactas |
| Coherencia | 2 | Dice «para no hacer esperar» cuando la espera no se midió |
| Nivel | 2 | Un diagnóstico serio no promete nada antes de medir |
| Forma | 3 | Es claro y breve, pero incluye un teléfono de contacto |
| **Media** | **2,0** | **No cumple.** Exige todo ≥ 4, media ≥ 4,5 y ningún problema grave ni medio |

## Problemas y cómo arreglarlos

### Graves

**G1. «Ahorrará el 60 % del tiempo».**
- Qué falla: la cifra no tiene fuente. Es un dato inventado presentado como real y, además, una promesa a un cliente.
- Cómo arreglarlo: eliminar la frase. Si se quiere hablar de mejora, que sea en la fase Diseñar y como hipótesis a validar con la métrica que se firme para el piloto. Nunca como porcentaje prometido.

**G2. «La IA decidirá si el siniestro está cubierto».**
- Qué falla:
  - Choca con CLAUDE.md, que pide código fijo para las reglas e IA solo para el lenguaje.
  - Choca también con la regla de que toda acción legal o contractual la aprueba una persona.
  - Una decisión automatizada con efecto significativo sobre el asegurado puede entrar en el art. 22 del RGPD. Hay que valorar también su encaje en el Reglamento de IA [POR CONFIRMAR con Legal].
  - Probablemente quien decide la cobertura es la aseguradora y no la correduría, que es mediadora [POR CONFIRMAR con Legal].
- Cómo arreglarlo: quitarlo del AS-IS. Como mucho, en Diseñar puede proponerse que el sistema prepare una comprobación preliminar con reglas fijas y que la valide una persona.

**G3. «400 siniestros al mes» y «25 minutos de media».**
- Qué falla: la entrevista dice «unos 300 o 400, depende de la temporada» y «entre 15 y 30 minutos, más si falta la póliza». Ninguna de las dos cifras se midió.
- Cómo arreglarlo: dar los rangos y su origen. Propuesta de texto:
  - «Volumen declarado en entrevista: 300–400 siniestros/mes, con variación estacional (sin medir).»
  - «Tiempo declarado: 15–30 min por siniestro, más cuando falta la póliza (sin medir).»
  - Si se quiere dar la carga, hay que dar un rango: entre 4.500 y 12.000 min/mes, es decir, entre 75 y 200 h/mes. Es una estimación a partir de lo declarado, no un dato medido.

### Medios

**M1. «Para no hacer esperar al cliente».** El tiempo de espera no se midió. Hay que quitar la frase o pasarla a «Datos pendientes: tiempo de espera del cliente (no medido)».

**M2. Falta la excepción.** «Más si falta la póliza» es un camino alternativo y el mapa de cinco pasos no lo recoge. Hay que añadir la rama «póliza no disponible» y lo que ocurre en ella [POR CONFIRMAR con la tramitadora].

**M3. El mapa no se puede verificar.** Las notas que he recibido no mencionan los cinco pasos (recepción, identificación, comprobación, parte, registro). Hay que indicar de qué entrevista o documento salen [POR CONFIRMAR].

**M4. Dato de contacto.** Nombre, cargo y teléfono de una persona no aportan nada a un resumen AS-IS. Aunque sean inventados, acostumbran a meter datos personales en entregables. Basta con poner el rol: «Fuente: entrevista con tramitación».

**M5. No separa hecho, hipótesis y propuesta.** Hay que estructurarlo en tres bloques:
- **Hecho:** lo declarado en la entrevista.
- **Hipótesis:** lo que aún hay que medir.
- **Propuesta:** fuera del AS-IS o en un apartado final claramente marcado.

**M6. No avisa de que es inventado.** El documento debe decirlo en cabecera: «Caso inventado para el proceso de referencia (D-011). No contiene datos reales».

### Leves

- Añadir un apartado «Qué falta medir»: volumen real por mes, tiempo por siniestro con muestra, % de casos sin póliza y tiempo de espera del cliente.

## Qué tiene que traer la ronda 2

Compruebo que estén corregidos G1–G3 y M1–M6, además del mapa con la excepción y su fuente. Si en la ronda 4 sigue sin cumplir, te lo escalo como atasco y no pasa a Álvaro.

## Para Legal (`leg`)

Que confirme dos puntos antes de que este caso sirva como referencia:

1. Quién decide la cobertura de un siniestro cuando interviene una correduría.
2. Qué encaje tendría una ayuda automatizada a esa decisión en el RGPD (art. 22) y en el Reglamento de IA.

No he consultado fuentes. Lo dejo como [POR CONFIRMAR].
