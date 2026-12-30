# Esclusa · empresa-IA

Oficina oficial de **Esclusa** (esclusa.eu, D-059): la parte de servicios, con sus programas y sus agentes. Es una consultora de IA para empresas medianas y reguladas. Socios: Juan (producto y construcción) y Álvaro (clientes y relación); reparto pendiente de confirmar.

Contiene visión, arquitectura, procesos, decisiones, el plan de 12 semanas y una web visual en `site/`. Contiene también código, siempre con datos inventados: el sistema del proceso de referencia (`src/varios`), la oficina de agentes (`oficina/`) y los programas de `servicios/`.

## Contexto rápido
- Oferta en cuatro fases: Diagnosticar (3 semanas) · Diseñar (2) · Construir (4–8, piloto con pago 50/50 según métrica firmada) · Operar (cuota mensual).
- Prioridad actual (D-011): construir hasta el 12/02/2027 el proceso de referencia con datos inventados, siguiendo `docs/10-plan-12-semanas.md`. Clientes desde el 15/02/2027. Ningún dato real.
- Estado: 0 clientes; código solo con datos inventados. No construir el "CEO digital" generalista: solo el CEO limitado que necesita el proceso de referencia (D-006).

## Documentos base (por orden de autoridad)
1. `DECISIONS.md`
2. `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` (línea base de diseño)
3. `docs/fuentes/Atlas_Evolucion_v1.1_Modelo_Operativo_Procesos_y_Despliegue.md` (procesos y despliegue)
4. `docs/fuentes/Marco_Integral_Legal_Ciberseguridad_IA_Espana_UE_2026-11-16.md` (legal)
5. `docs/atlas/` (diagramas corregidos) y `docs/16-correcciones.md`
Puertas: G0–G6 = cliente; L0–L4 = técnicas. No confundirlas.

## Reglas
- No subir secretos, credenciales ni datos reales de clientes. Solo datos inventados en pruebas.
- No inventar datos, clientes, cifras ni fuentes. Separar hecho, hipótesis y propuesta.
- Toda decisión estructural se registra en DECISIONS.md (fecha, decisión, motivo, estado).
- Propuestas de cambios (D-012): al terminar, abre la propuesta y acéptala tú mismo si no tiene conflictos ni pruebas fallidas, y resume en el chat qué has aceptado. Déjala abierta para un socio si marca como aprobada una decisión, cambia CLAUDE.md, toca documentos legales o lleva datos reales o secretos.
- Proceso antes que agente. Código fijo para reglas y cálculos; IA para lenguaje y ambigüedad.
- El cliente (tenant) se obtiene de la identidad autenticada, nunca de un dato que envía el usuario.
- Cualquier acción externa, financiera, legal o contractual requiere aprobación humana.
- Antes de añadir una tecnología nueva, justificar por qué en DECISIONS.md.
- Marca (D-059): lo que se vea se llama Esclusa y usa los colores, la letra y el símbolo de `docs/40-esclusa-y-empresa-ia.md`. «Varios» solo queda en nombres internos del código y en documentos históricos. La web esclusa.eu no se cambia desde este repositorio.
- Oficina al día (D-061): al empezar, avanzar y acabar un trabajo de Esclusa, apúntalo en la oficina como dice `docs/41-oficina-al-dia.md`.
- Si cambias algo de `docs/`, revisa si la web de `site/` dice lo mismo.
- Los diagramas se editan solo en `tools/atlas_data.py` y se regeneran con `python3 tools/gen.py site/js/atlas-data.js docs/atlas`.
- Antes de cualquier trabajo, sigue `knowledge/metodologias-transversales/consultar-historico.md`.
- Las fichas de especialistas, fuentes y procesos se editan en `tools/org_data/` y se regeneran con `python3 tools/org_gen.py`.
- Las políticas de `governance/` están aprobadas (30/12/2026). Si una choca con una decisión posterior, manda DECISIONS.md.
- Si cambias documentos, regenera el cerebro de la oficina con `python3 tools/brain_build.py oficina/brain.json`.

## Estructura
- `docs/` documentación funcional y técnica (empieza por `00-negocio.md`)
- `site/` web visual del proyecto, HTML estático
- `claude/` instrucciones del proyecto de Claude y habilidades previstas
- `knowledge/` especialistas por departamento, fuentes, protocolos y plantillas (generado con `tools/org_gen.py`, D-013)
- `processes/` catálogo P01–P38 (`catalog/`), definiciones, runbooks y una carpeta por proceso de cliente
- `integrations/` catálogo de conectores y contratos de datos
- `precedents/` proyectos, soluciones, incidentes y lecciones
- `src/` y `tests/` sistema del proceso de referencia y pruebas (`bash tools/comprobar.sh`)
- `oficina/` la oficina de agentes; `servicios/` los programas por sector
- `governance/` seguridad, calidad, legal y políticas
- `negocio/` modelos financieros, precios y materiales comerciales, con Álvaro como responsable (D-039)
- `archive/` versiones antiguas y contexto

## Stack previsto para el piloto
Python, FastAPI, Pydantic, PostgreSQL, Docker Compose, pytest, Ruff, Alembic. Nada más sin una decisión registrada.
