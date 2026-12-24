# 18 · Flujo de calidad y aprendizaje continuo en la oficina

Cómo pasa un encargo de la oficina de agentes de pedido a entregado y qué aprende la oficina en cada vuelta (D-019, cambiada por D-062). Vale para la oficina interna; la matriz de aprobaciones por riesgo del producto (docs/14) no cambia.

## El flujo (D-062, 24/12/2026)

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

Para los entregables al cliente, los descriptores de cada nivel y las listas de comprobación por tipo están en [knowledge/plantillas/entregables/rubrica.md](../knowledge/plantillas/entregables/rubrica.md). La misma regla está en código en `src/varios/calidad/rubrica.py` (C3).

## Qué aprende y dónde queda
- **Cada rechazo** queda en la memoria como corrección. Si el CEO lo clasifica como general, se convierte en una regla fija del agente.
- **Fallos repetidos:** si Calidad devuelve a un agente el mismo tipo de fallo en dos encargos distintos, se añade una regla fija suya marcada «aprendida de Calidad». Se puede editar o borrar en su ficha.
- **Cada versión entregada** deja un precedente y una lección.
- Todo eso se vuelca cada noche al repositorio (D-017) y entra en el cerebro.

## Límites conocidos
- Más rondas son más tokens: un encargo puede costar hasta cinco veces más si Calidad lo devuelve cuatro veces.
- Calidad es otro modelo: es exigente, pero no infalible. Por eso lo que sale de la empresa (publicar, enviar, firmar) lo decide siempre un socio.
- El flujo avanza solo con la oficina abierta.
