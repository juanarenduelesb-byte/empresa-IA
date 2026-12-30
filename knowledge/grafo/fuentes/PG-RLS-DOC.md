---
tipo: "fuente"
id: "PG-RLS-DOC"
titulo: "PostgreSQL 16: Row Security Policies (5.8)"
organismo: "PostgreSQL Global Development Group"
fuente_tipo: "documentacion-producto"
version: "PostgreSQL 16, consultado 29/11/2026"
autoridad: "alta"
vigencia: "vigente"
estado: "draft"
citada: 5
tags:
  - "fuente"
  - "vigencia/vigente"
---
<!-- Generado por tools/obsidian_gen.py. No editar a mano: se regenera con tools/brain_build.py. -->
# PG-RLS-DOC · PostgreSQL 16: Row Security Policies (5.8)

- Origen: <https://www.postgresql.org/docs/16/ddl-rowsecurity.html>
- Registro: [[knowledge/fuentes/registro|registro de fuentes]]
- Nota: Cita: «Superusers and roles with the BYPASSRLS attribute always bypass the row security system when accessing a table.» Por eso la aplicación no se conecta con un usuario así (repaso del 29/11). Y: «Referential integrity checks, such as unique or primary key constraints and foreign key references, always bypass row security to ensure that data integrity is maintained.» Por eso las referencias entre tablas de cliente comprueban también el cliente (migraciones 0006 y 0007, D-038). Otras frases leídas el 29/11: «Table owners normally bypass row security as well, though a table owner can choose to be subject to row security with ALTER TABLE ... FORCE ROW LEVEL SECURITY» y «Enabling and disabling row security, as well as adding policies to a table, is always the privilege of the table owner only.»

## Citada en

- [[docs/21-trabajo-nocturno|Trabajo nocturno de Claude]]
- [[docs/24-base-de-datos|Base de datos (D-023, propuesta)]]
- [[docs/informes/2026-11-29|Informe de la mañana · 29/11/2026]]
- [[knowledge/ingenieria/knowledge-graph-engineer|Knowledge Graph Engineer]]
- [[processes/catalog/P14-gestion-de-permisos-y-aislamiento|P14 · Gestión de permisos y aislamiento]]
