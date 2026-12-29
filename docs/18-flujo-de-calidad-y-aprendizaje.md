# 18 · Flujo de calidad y aprendizaje continuo en la oficina

Cómo pasa un encargo de la oficina de agentes de pedido a entregado y qué aprende la oficina en cada vuelta (D-019, cambiada por D-063). Vale para la oficina interna; la matriz de aprobaciones por riesgo del producto (docs/14) no cambia.

## El flujo (D-063, 24/12/2026)

```mermaid
flowchart TD
  A[Encargo] --> B[CEO: contrato de tarea y agente]
  B -->|vídeo o imagen| V[Producción lo monta y lo deja en Comercial, Redes] --> H
  B -->|lo normal| C[Agente trabaja con su ficha, el cerebro y lo ya entregado]
  B -->|imposible empezar sin un dato| P[Pregunta al socio] --> C
  C --> Q{Calidad repasa una vez}
  Q -->|bien| H[Entregado]
  Q -->|algo grave o media menor de 4| R[Agente lo corrige una vez] --> H
  H -->|el socio pide un cambio| C
```

| Paso | Quién | Regla fija |
|---|---|---|
| Repaso | Calidad | Seis criterios de 1 a 5 y como mucho cinco problemas, solo de los que se arreglan reescribiendo. No pide permisos ni discute el encargo. |
| Corrección | Agente | Una, solo si hay algo grave o la media baja de 4 (lo calcula el código). Una corrección mucho más corta que el original se descarta: es un corte. |
| Entrega | — | Siempre, con la nota de Calidad a la vista. No espera el OK de nadie. |
| Cambio | Socio | Lo pide desde la entrega; el agente la rehace y aprende. |
| Dependencias | Orquestador del plan | Un encargo empieza cuando los que necesita están entregados. Si uno cambia, los que dependían de él se actualizan solos. |

Hasta el 24/12/2026 (D-019) se exigía un 4,5 sin fallos medios en cuatro rondas y, si no se llegaba, el encargo se paraba.

## Lo que recibe cada agente (EN2, 28/12/2026)

Diez encargos de prueba, de principio a fin, enseñaron qué hacía flojas las entregas. Desde entonces:

- **Sabe qué día es**, en qué semana del plan está y los próximos lunes y festivos. Antes, «esta semana» salía por la primera del plan.
- **Si se pide algo sobre una norma, lee la vigente.** La búsqueda junta «VERI\*FACTU» y «Verifactu», quita las palabras de cómo se pide («hazme un informe de dos páginas») y añade las fichas de las normas más preguntadas (`NORMAS`, en `index.html`). Un plazo que no esté en el cerebro no se da de memoria.
- **Lo que es para el socio no va en el archivo.** «Usado del cerebro» y «Necesita aprobación» se guardan aparte (`pie`) y se ven debajo de la entrega. Tampoco salen rutas de nuestras carpetas en las fuentes.
- **Las reglas comunes mandan sobre la ficha del puesto.** Algunas fichas aún piden cuatro rondas de Calidad o dicen «Varios».
- **Un documento corto no lleva portada**, para que un resumen de una página ocupe una página.

Desde el 29/12 (NV1, [informe](informes/2026-12-30-puestos-nuevos.md)):

- **En equipo firma quien recibió el encargo** si es un experto de Sectores (`equipoDe`), con compañeros de otros departamentos; en los demás, el jefe.
- **Calidad recibe las claves del sector** y lo que el puesto tenía delante sobre cada norma que cita (`respaldo`, código).
- **Lo que decide el puesto por su cuenta** va en «Elegido por el puesto», en el pie, no en el documento.

Pruebas: `tests/test_oficina_encargos.py`.

Para los entregables al cliente, los descriptores de cada nivel y las listas de comprobación por tipo están en [knowledge/plantillas/entregables/rubrica.md](../knowledge/plantillas/entregables/rubrica.md). La misma regla está en código en `src/varios/calidad/rubrica.py` (C3).

## Qué aprende y dónde queda
- **Cada rechazo** queda en la memoria como corrección. Si el CEO lo clasifica como general, se convierte en una regla fija del agente.
- **Fallos repetidos:** si Calidad devuelve a un agente el mismo tipo de fallo en dos encargos distintos, se añade una regla fija suya marcada «aprendida de Calidad». Se puede editar o borrar en su ficha.
- **Cada versión entregada** deja un precedente y una lección.
- Todo eso se vuelca cada noche al repositorio (D-017) y entra en el cerebro.

## Cuánto lee Claude en cada encargo (NV2, 30/12/2026)

Letras que se mandan a Claude, sumando todos los pasos: CEO, puesto (y claves del sector en `prop`), Calidad, archivo y lección. Los mismos seis encargos inventados, con Claude simulado: `node tools/medir_encargos.mjs`.

| Puesto | Antes de la #27 | Con la #27 y NV1 | Ahora |
|---|---|---|---|
| Comercial (`comj`) | 90.700 | 102.695 | 88.432 |
| Dirección financiera (`cfo`) | 79.478 | 97.345 | 81.256 |
| Procesos (`proj`) | 87.049 | 100.980 | 86.717 |
| Legal (`leg`) | 91.590 | 105.907 | 91.644 |
| Propuestas, con experto (`prop`) | 119.259 | 132.913 | 118.650 |
| Plan (`pmo`) | 82.790 | 94.835 | 80.572 |

- **Qué se ha quitado:** a Calidad, lo de su ficha que contradecía su encargo (cuatro rondas, vetos, escalados, plantillas de otros trabajos); al CEO, la misión entera de cada puesto: elige con una frase.
- **Quien hace el trabajo lee lo mismo que antes.** Se probó a quitarle también lo repetido (resumen fijo, claves más cortas, reparto sin ficha, secciones del cerebro limpias). **Se ha deshecho:** en las comparaciones a ciegas perdió.
- **Las pruebas.** Con todo recortado, dos rondas de dos encargos (`sal` y `fnz`) y dos correctores que no sabían cuál era cuál: 8 de 8 a favor de la versión sin recortar. Con un recorte menor: 2 a favor y 2 en contra. Lo que ha quedado se probó por separado: a Calidad se le dieron tres entregas con tres fallos metidos a propósito en cada una y encontró los nueve, con la ficha entera y con la recortada; el CEO, con la lista corta, eligió un puesto razonable en los siete encargos de NV1, y en dos de ellos al experto del sector, que antes solo salía de apoyo.
- **Son pocas pruebas,** con subagentes y no con el Claude de la página. La combinación exacta que ha quedado no se ha repetido de principio a fin.

## Límites conocidos
- Cada corrección cuesta tokens: un encargo que Calidad devuelve cuesta más o menos el doble.
- Calidad es otro modelo: es exigente, pero no infalible. Por eso lo que sale de la empresa (publicar, enviar, firmar) lo decide siempre un socio.
- El flujo avanza solo con la oficina abierta.
