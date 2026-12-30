---
tipo: "fuente"
id: "OWASP-IDOR"
titulo: "Insecure Direct Object Reference Prevention Cheat Sheet"
organismo: "OWASP Cheat Sheet Series"
fuente_tipo: "recomendacion-tecnica"
version: "sin fecha visible (leída el 26/11/2026)"
autoridad: "media"
vigencia: "vigente"
estado: "draft"
citada: 1
tags:
  - "fuente"
  - "vigencia/vigente"
---
<!-- Generado por tools/obsidian_gen.py. No editar a mano: se regenera con tools/brain_build.py. -->
# OWASP-IDOR · Insecure Direct Object Reference Prevention Cheat Sheet

- Origen: <https://cheatsheetseries.owasp.org/cheatsheets/Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.html>
- Registro: [[knowledge/fuentes/registro|registro de fuentes]]
- Nota: «Verify the user's permission every time an access attempt is made»; buscar acotando por el usuario o propietario, no solo por la clave; los UUID son defensa en profundidad, no control de acceso; si la existencia es sensible, la misma respuesta (404) en ambos casos. Probar con dos usuarios de permisos distintos.

## Citada en

- [[knowledge/seguridad-legal/test-automation-engineer|Test Automation Engineer]]
