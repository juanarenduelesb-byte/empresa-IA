---
tipo: "fuente"
id: "PG-PRIV-DOC"
titulo: "PostgreSQL 16: Privileges (5.7)"
organismo: "PostgreSQL Global Development Group"
fuente_tipo: "documentacion-producto"
version: "PostgreSQL 16, consultado 29/11/2026"
autoridad: "alta"
vigencia: "vigente"
estado: "draft"
citada: 4
tags:
  - "fuente"
  - "vigencia/vigente"
---
<!-- Generado por tools/obsidian_gen.py. No editar a mano: se regenera con tools/brain_build.py. -->
# PG-PRIV-DOC · PostgreSQL 16: Privileges (5.7)

- Origen: <https://www.postgresql.org/docs/16/ddl-priv.html>
- Registro: [[knowledge/fuentes/registro|registro de fuentes]]
- Nota: Cita: «The right to modify or destroy an object is inherent in being the object's owner, and cannot be granted or revoked in itself. (However, like all privileges, that right can be inherited by members of the owning role; see Section 22.3.)» Por eso la aplicación no se conecta con el dueño de una tabla ni con un miembro de su papel, que pueden quitar la RLS con ALTER TABLE (repasos de las 04:00 y las 05:30 del 29/11).

## Citada en

- [[docs/21-trabajo-nocturno|Trabajo nocturno de Claude]]
- [[docs/24-base-de-datos|Base de datos (D-023, propuesta)]]
- [[docs/informes/2026-11-29|Informe de la mañana · 29/11/2026]]
- [[processes/catalog/P14-gestion-de-permisos-y-aislamiento|P14 · Gestión de permisos y aislamiento]]
