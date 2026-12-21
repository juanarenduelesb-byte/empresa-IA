---
tipo: "fuente"
id: "BRANDUR-IDEMPOTENCIA"
titulo: "Implementing Stripe-like Idempotency Keys in Postgres"
organismo: "Brandur Leach (blog personal; trabajaba en Stripe)"
fuente_tipo: "buena-practica"
version: "27/10/2017"
autoridad: "media"
vigencia: "vigente"
estado: "draft"
citada: 2
tags:
  - "fuente"
  - "vigencia/vigente"
---
<!-- Generado por tools/obsidian_gen.py. No editar a mano: se regenera con tools/brain_build.py. -->
# BRANDUR-IDEMPOTENCIA · Implementing Stripe-like Idempotency Keys in Postgres

- Origen: <https://brandur.org/idempotency-keys>
- Registro: [[knowledge/fuentes/registro|registro de fuentes]]
- Nota: «Foreign state mutations»: «once we make our first foreign state mutation, we’re committed one way or another». «Atomic phases should be safely committed *before* initiating any foreign state mutation.» Para lo externo no idempotente: «Indeterminate errors like a connection reset or timeout will have to be marked as failed.» Base de que la puerta confirme el intento en una transacción propia antes de llamar con una aprobación y no repita sin una persona (repaso del 20/12).

## Citada en

- [[docs/21-trabajo-nocturno|Trabajo nocturno de Claude]]
- [[docs/39-proceso-referencia|Proceso de referencia: estado y plan hasta el Control B]]
