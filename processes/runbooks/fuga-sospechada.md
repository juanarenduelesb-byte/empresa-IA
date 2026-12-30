# Fuga de datos sospechada

**Proceso:** P28 · **Estado:** draft · **Ensayado el 30/12/2026** por Claude, en Docker sobre Linux y con datos inventados: una persona dada de alta en la correduría equivocada, que veía sus 24 siniestros. Guardar pruebas y apagar, 3 segundos; echarla, menos de uno. Sin ensayar: con una persona, con más de un servidor y los avisos legales.

**«Parar todo» no sirve para esto:** para a los agentes, pero las personas siguen viéndolo todo.

Los comandos se lanzan en la carpeta del repositorio, con el Docker en marcha.

## Pasos
1. **Apunta la hora.** Los plazos legales cuentan desde que se sabe.
2. **Guarda las pruebas antes de tocar nada.** Los registros de quién entra se pierden al volver a crear la API, por ejemplo al cambiar una clave:
   ```
   mkdir -p ~/incidente
   docker compose logs --no-color -t api db > ~/incidente/registros.txt
   python3 tools/copia_bd.py hacer ~/incidente
   ```
   Esa carpeta lleva todos los datos y no va cifrada.
3. **Corta.** Si no sabes por dónde se ha escapado, apágalo para todos:
   ```
   docker compose stop api
   ```
4. **Mira quién puede ver qué.** Busca a alguien en una correduría que no es la suya:
   ```
   docker compose exec -T db psql -U postgres -d varios -c "SELECT c.nombre AS correduria, u.nombre, u.email, u.activo, u.roles, u.creado_en::date AS alta FROM usuario u JOIN cliente c ON c.id = u.cliente_id WHERE u.es_persona ORDER BY 1, 6"
   ```
   Si sobra alguien, dale de baja. Deja de entrar en el momento, aunque tuviera la página abierta:
   ```
   docker compose exec -T db psql -U postgres -d varios -c "UPDATE usuario SET activo = false WHERE email = 'EL-CORREO'"
   ```
   Tiene que decir `UPDATE 1`. Con `UPDATE 0` no has dado de baja a nadie; con más de uno, está en varias corredurías.
5. **Mira que la separación siga puesta:**
   ```
   docker compose exec -T db psql -U postgres -d varios -At -c "SELECT relname FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind = 'r' AND NOT (relrowsecurity AND relforcerowsecurity)"
   ```
   Solo puede salir `alembic_version`. Si sale otra tabla, esa está abierta: no enciendas nada y llama a quien lleve el código.
6. **Si alguien ha podido ver una clave,** sigue también [credencial comprometida](credencial-comprometida.md).
7. **Di a los socios qué datos eran y de quién.** Ellos, con el abogado, deciden si se avisa a los clientes, a la AEPD (72 horas si hay riesgo) y a los afectados.
8. Enciende cuando sepas la causa y esté arreglada: `docker compose start api`. Apunta el incidente en la [plantilla](../../precedents/plantilla-incidente.md), sin datos personales.

## Lo que hoy no se puede saber
**Quién miró qué.** El programa apunta lo que cada persona cambia, no lo que lee. El registro de la API dice la hora, la dirección y el siniestro que se abrió, pero no el usuario. Hay que suponer que quien pudo verlo lo vio, y decirlo así.

## No hacer
- Borrar registros, ni a la persona: se le da de baja.
- `docker compose down` ni `up` antes del paso 2.
- Avisar fuera sin los socios.
