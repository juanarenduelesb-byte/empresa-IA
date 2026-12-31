# Credencial comprometida

**Proceso:** P30 · **Estado:** draft · **Ensayado el 30/12/2026** por Claude, en Docker sobre Linux y con datos inventados: cambiadas las tres claves del sistema a la vez en 23 segundos; la contraseña y la entrada viejas dejaron de valer. Sin ensayar: en el Mac, con una persona y la clave de una IA, porque no hay ninguna.

**La hoja de antes fallaba:** cambiar solo el `.env` deja el sistema caído, y `docker compose restart` no lee el valor nuevo: la clave robada sigue valiendo y nadie se entera.

## Las claves del sistema
Están en `.env`: dos contraseñas de la base y el secreto que firma las entradas. **Se cambian las tres juntas.** Los comandos, en la carpeta del repositorio y con el Docker en marcha. Si crees que alguien ha entrado, haz antes los pasos 1 y 2 de [fuga sospechada](fuga-sospechada.md): esto borra los registros.

1. Haz un `.env` nuevo y guarda el viejo un momento:
   ```
   mv .env .env.vieja
   python3 tools/preparar_env.py
   ```
   Si en el viejo habías cambiado algo más (el tope de gasto, una clave de IA), pásalo a mano.
2. Pon las contraseñas nuevas en la base:
   ```
   (set -a; . ./.env
   echo "ALTER ROLE varios_app PASSWORD '$VARIOS_APP_PASSWORD'; ALTER ROLE postgres PASSWORD '$POSTGRES_PASSWORD';" | docker compose exec -T db psql -v ON_ERROR_STOP=1 -U postgres -d varios)
   ```
   Tiene que salir `ALTER ROLE` dos veces. Los paréntesis importan: sin ellos la terminal se queda con estos valores y Docker deja de hacer caso a lo que cambies después en `.env`.
3. Vuelve a crear los servicios, que es lo que hace que cojan lo nuevo. **No vale `restart`:**
   ```
   docker compose up -d
   ```
4. Espera medio minuto y abre http://localhost:8000/health: tiene que decir `"base_de_datos":"ok"`. Todo el mundo tiene que volver a entrar; si alguien sigue dentro sin hacerlo, no ha funcionado.
5. Borra el viejo: `rm .env.vieja`.

## Las que da otro (GitHub, Cloudflare, Resend, una IA)
Se anulan **en la cuenta de ese proveedor** antes que nada, y después se crea otra. La lista está en el [inventario](../../docs/46-inventario-ia-y-proveedores.md). Lo hace quien tiene la cuenta. No basta con borrarla del archivo.

## Después
1. **¿Está en el historial del repositorio?** Lo que se sube y se borra sigue ahí, y `check_repo.py` solo mira lo de hoy. Tarda unos 15 segundos y si no sale nada, no hay ninguna de esos tipos:
   ```
   git log --all --format='%h %ad %s' --date=short -G'sk-ant-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|BEGIN [A-Z ]*PRIVATE KEY'
   ```
   No encuentra contraseñas sueltas. Si sale algo, la clave está perdida aunque se limpie el historial: anúlala.
2. Mira en la cuenta del proveedor si se ha usado desde que se vio.
3. Apunta el incidente en la [plantilla](../../precedents/plantilla-incidente.md), **sin escribir la clave**.

## No hacer
- Dejar la antigua activa «por si acaso».
- Mandar la nueva por chat o correo.
