FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./
# processes: definiciones y casos inventados de la semilla (A5); tools/org_data: registro de fuentes de la semilla.
COPY processes ./processes
COPY tools/org_data ./tools/org_data
# dominio.json: plazos y listas que leen las reglas de seguros (D-024). Sin él, la API no arranca (Q7).
COPY knowledge/sectores ./knowledge/sectores
COPY oficina ./oficina
RUN pip install --no-cache-dir .
# Sin privilegios (DOCKER-IMAGEN): «If a service can run without privileges, use USER to change to a non-root user».
RUN groupadd --gid 10001 varios && useradd --no-log-init --uid 10001 --gid varios --no-create-home varios
USER varios
EXPOSE 8000
# Las migraciones usan la cuenta del administrador; la API arranca sin ella en su entorno (OWASP-BD, mínimo privilegio).
CMD ["sh", "-c", "alembic upgrade head && exec env -u VARIOS_DATABASE_URL_ADMIN uvicorn varios.api.app:app --host 0.0.0.0 --port 8000"]
