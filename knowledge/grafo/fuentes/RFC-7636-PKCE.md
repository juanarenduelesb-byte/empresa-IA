---
tipo: "fuente"
id: "RFC-7636-PKCE"
titulo: "RFC 7636: Proof Key for Code Exchange by OAuth Public Clients"
organismo: "IETF (N. Sakimura, J. Bradley, N. Agarwal)"
fuente_tipo: "estandar-voluntario"
version: "septiembre de 2015 (leída el 28/11/2026)"
autoridad: "alta"
vigencia: "vigente"
estado: "draft"
citada: 4
tags:
  - "fuente"
  - "vigencia/vigente"
---
<!-- Generado por tools/obsidian_gen.py. No editar a mano: se regenera con tools/brain_build.py. -->
# RFC-7636-PKCE · RFC 7636: Proof Key for Code Exchange by OAuth Public Clients

- Origen: <https://www.rfc-editor.org/rfc/rfc7636>
- Registro: [[knowledge/fuentes/registro|registro de fuentes]]
- Nota: §4.1: el verificador, «with a minimum length of 43 characters and a maximum length of 128 characters». §4.2: «code_challenge = BASE64URL-ENCODE(SHA256(ASCII(code_verifier)))»; «If the client is capable of using "S256", it MUST use "S256"». §4.6: el servidor comprueba que «BASE64URL-ENCODE(SHA256(ASCII(code_verifier))) == code_challenge»; si no, error invalid_grant. Base del proveedor simulado y de la entrada de la oficina (S3b).

## Citada en

- [[docs/21-trabajo-nocturno|Trabajo nocturno de Claude]]
- [[docs/24-base-de-datos|Base de datos (D-023, propuesta)]]
- [[docs/31-identidad|Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a)]]
- [[docs/informes/2026-11-29|Informe de la mañana · 29/11/2026]]
