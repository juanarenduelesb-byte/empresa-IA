---
tipo: "fuente"
id: "CLAUDE-MENSAJES"
titulo: "Claude API: Create a Message"
organismo: "Anthropic (documentación oficial)"
fuente_tipo: "documentacion-producto"
version: "consultado 30/12/2026"
autoridad: "media"
vigencia: "vigente"
estado: "draft"
citada: 2
tags:
  - "fuente"
  - "vigencia/vigente"
---
<!-- Generado por tools/obsidian_gen.py. No editar a mano: se regenera con tools/brain_build.py. -->
# CLAUDE-MENSAJES · Claude API: Create a Message

- Origen: <https://platform.claude.com/docs/en/api/messages/create>
- Registro: [[knowledge/fuentes/registro|registro de fuentes]]
- Nota: «Thinking tokens count toward your `max_tokens` limit.» La respuesta trae stop_reason y usage (input_tokens, output_tokens). En otras páginas de la misma documentación, leídas el mismo día: varios modelos de ahora razonan aunque no se pida y en algunos no se puede apagar (build-with-claude/thinking); «A refusal is a 200 response with stop_reason: refusal» (refusals-and-fallback); x-api-key sigue valiendo y la llama legacy (manage-claude/api-keys); la versión 2023-06-01 sigue en la lista y la última es 2026-10-21 (api/versioning). Leída por un ayudante con citas, no con una llamada de verdad. Base de modelos/adaptador.py.

## Citada en

- [[docs/21-trabajo-nocturno|Trabajo nocturno de Claude]]
- [[docs/39-proceso-referencia|Proceso de referencia: estado y plan hasta el Control B]]
