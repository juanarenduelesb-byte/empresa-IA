---
tipo: "fuente"
id: "CLAUDE-ERRORES"
titulo: "Claude API: Errors"
organismo: "Anthropic (documentación oficial)"
fuente_tipo: "documentacion-producto"
version: "consultado 24/12/2026"
autoridad: "media"
vigencia: "vigente"
estado: "draft"
citada: 0
tags:
  - "fuente"
  - "vigencia/vigente"
---
<!-- Generado por tools/obsidian_gen.py. No editar a mano: se regenera con tools/brain_build.py. -->
# CLAUDE-ERRORES · Claude API: Errors

- Origen: <https://platform.claude.com/docs/en/api/errors>
- Registro: [[knowledge/fuentes/registro|registro de fuentes]]
- Nota: 400, 401, 402, 403, 404, 409, 413, 429, 500, 504 y 529 (sobrecarga). Reintentar: «408, 409, 429, and 500 and above», y «Without the SDK, follow x-should-retry and retry-after in your own code and use backoff and a retry limit.» Un 429 por tope de gasto no trae retry-after y sigue fallando. Base de modelos/adaptador.py. El 30/12/2026: «The API also returns a 400 when usage reaches an organization or workspace spend limit you set». La página Rate limits no se ha leído.

## Citada en

- Ningún documento la cita todavía.
