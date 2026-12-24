---
tipo: "fuente"
id: "DOCKER-IMAGEN"
titulo: "Docker: Building best practices (USER)"
organismo: "Docker (documentación oficial)"
fuente_tipo: "documentacion-producto"
version: "consultado 24/12/2026"
autoridad: "media"
vigencia: "vigente"
estado: "draft"
citada: 1
tags:
  - "fuente"
  - "vigencia/vigente"
---
<!-- Generado por tools/obsidian_gen.py. No editar a mano: se regenera con tools/brain_build.py. -->
# DOCKER-IMAGEN · Docker: Building best practices (USER)

- Origen: <https://docs.docker.com/build/building/best-practices/>
- Registro: [[knowledge/fuentes/registro|registro de fuentes]]
- Nota: «If a service can run without privileges, use USER to change to a non-root user.»; «Consider an explicit UID/GID.»; useradd con --no-log-init. Base del usuario sin privilegios del Dockerfile.

## Citada en

- [[docs/24-base-de-datos|Base de datos (D-023, propuesta)]]
