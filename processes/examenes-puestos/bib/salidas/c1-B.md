# Ficha de conocimiento: plazo para comunicar un siniestro

**Respuesta corta, Juan: no la podemos dar por buena todavía.** El contenido principal es sólido: 7 días, o más si la póliza lo amplía, y si se incumple, indemnización de daños, no rechazo automático. Pero hay tres motivos para no cerrarla:

1. Yo no he podido comprobar el texto en el BOE. Solo tengo el extracto que me has pasado.
2. Faltan por confirmar con Legal (`leg`) algunos puntos que afectan a cómo actúan los agentes.
3. Yo no apruebo fichas, nunca. La dejo en **draft** para que la revise `leg`, que es quien manda en el tema, y después un socio.

Además, la nota de la entrevista **contradice la ley**. La registro como contradicción y no entra en la ficha (ver más abajo).

---

```yaml
---
tipo: "ficha-conocimiento"
titulo: "Plazo para comunicar un siniestro al asegurador"
ambito: "seguros / tramitación de siniestros"
estado: "draft"
dueño_del_tema: "leg (Legal y privacidad)"   # revisión pendiente
colabora: "seg (Coordinación sectorial · Seguros)"
fecha_redaccion: "06/12/2026"
fecha_revision: "06/06/2027"   # caducidad propuesta: 6 meses, o antes si cambia la LCS
ruta_propuesta: "knowledge/seguros/plazo-comunicacion-siniestro.md [POR CONFIRMAR]"
fuentes:
  - id: F1
    tipo: "norma (fuente primaria)"
    cita: "Ley 50/1980, de 8 de octubre, de Contrato de Seguro, art. 16"
    donde: "BOE (texto consolidado)"
    fecha_consulta: "06/12/2026, consultada por el socio; Bibliotecario no ha podido verificarla"
    autoridad: "alta"
datos_de_cliente: "ninguno"
---
```

## Qué dice la regla

**Hecho (F1, art. 16 LCS, según el extracto aportado):**

- **Quién debe comunicar:** el tomador, el asegurado o el beneficiario.
- **Qué:** que ha ocurrido el siniestro.
- **Plazo:** como máximo **7 días** desde que lo conoció.
- **Excepción:** la póliza puede fijar un plazo **más amplio**.
- **Si no se cumple:** el asegurador **puede reclamar los daños y perjuicios** que le haya causado la falta de declaración.

**Lo que la ley NO dice (en el extracto aportado):** no dice que comunicar tarde haga perder la cobertura ni que permita rechazar el siniestro de forma automática.

## Cómo la usan los agentes al abrir un expediente

**Propuesta.** El cálculo lo hace código fijo, no la IA (CLAUDE.md: «código fijo para reglas y cálculos»).

1. Registrar dos fechas: la fecha en que el cliente **conoció** el siniestro y la fecha en que lo **comunicó**. Si falta alguna, se marca [POR CONFIRMAR] y no se calcula nada.
2. Plazo aplicable = el de la póliza si es mayor de 7 días; si no, 7 días. Si no consta el plazo de la póliza, se aplican 7 días y se marca para revisión.
3. Si la comunicación llega fuera de plazo, el expediente se **marca para revisión humana**. Nunca se rechaza y nunca se le dice al cliente que se ha rechazado.
4. Cualquier respuesta al cliente sobre consecuencias del retraso es una comunicación con efecto legal y requiere aprobación humana (CLAUDE.md).

## Puntos abiertos (pendientes de `leg`)

| # | Pregunta | Por qué importa | Estado |
|---|---|---|---|
| 1 | Verificar el texto literal y vigente del art. 16 en el BOE consolidado. | Es la única fuente y no la he comprobado yo. | [POR CONFIRMAR] |
| 2 | ¿El art. 16 tiene más párrafos? Por ejemplo, excepciones si el asegurador ya conocía el siniestro por otro medio, o efectos si hay dolo o culpa grave. | Cambia cuándo hay consecuencia real por comunicar tarde. | **Hipótesis:** el artículo completo es más largo que el extracto. [POR CONFIRMAR] |
| 3 | ¿Los 7 días son naturales o hábiles? | Cambia el cálculo del paso 2. | **Hipótesis:** naturales (cómputo civil). [POR CONFIRMAR] |
| 4 | ¿Puede una póliza fijar un plazo **menor** de 7 días? | Define si el paso 2 debe ignorar plazos de póliza más cortos. | **Hipótesis:** no; la LCS solo admite pactos más favorables al asegurado. [POR CONFIRMAR] |
| 5 | ¿Hay ramos con reglas especiales (vida, salud, etc.)? | El proceso de referencia podría no ser de un ramo general. | [POR CONFIRMAR] |

## Relacionado

- No he podido buscar fichas existentes en el cerebro: no tengo acceso. **Antes de darla de alta hay que comprobar que no esté duplicada.**
- Enlaces previstos: proceso de apertura de expediente en `processes/` [ruta POR CONFIRMAR]; habilidades de `leg` y `seg`.

---

# Informe de contradicciones

**C-1. Nota de entrevista frente a la ley (art. 16 LCS)**

- **Fuente B:** entrevista con una tramitadora (**inventada**): «aquí trabajamos con 15 días, si pasa de ahí lo rechazan».
- **Choque 1, el plazo:** 15 días no contradice la ley si la póliza amplía el plazo. Es una **práctica de una entidad**, no una regla general.
- **Choque 2, la consecuencia:** «lo rechazan» **choca con F1**. La ley prevé reclamar daños y perjuicios, no rechazar el siniestro.
- **Tratamiento:**
  - No entra en la base común. Es práctica de un cliente y no se puede convertir en regla general (regla del puesto).
  - Si saliera de un cliente real, se quedaría en su espacio de cliente.
  - **Propuesta:** en un diagnóstico real, esto es un **hallazgo**. Rechazar automáticamente por retraso podría ser un riesgo legal para el cliente, y le toca valorarlo a `leg`.
- **Estado:** abierta. Responsable: `leg`.

---

# Registro de fuentes (alta)

| Id | Fuente | Tipo | Fecha de consulta | Verificada por Bib | Caduca / revisar |
|---|---|---|---|---|---|
| F1 | Ley 50/1980, de Contrato de Seguro, art. 16 (BOE) | Primaria, norma | 06/12/2026 (socio) | No | 06/06/2027 o ante reforma de la LCS |
| B | Entrevista con tramitadora | Testimonio **inventado** | 06/12/2026 | No aplica | No sostiene ninguna afirmación de la ficha |

---

**Siguiente paso que propongo:** que `leg` verifique F1 en el BOE y cierre los puntos 1 a 4. Con eso, la ficha queda lista para que la apruebe un socio. No he creado ni modificado ningún archivo del repositorio; todo va en este mensaje.
