# Plan de pruebas de procesos

## Automatizadas hoy (`python3 -m pytest`)
| Prueba | Qué comprueba | Procesos |
|---|---|---|
| `tests/test_estados.py` | Las transiciones del motor coinciden con `encargo.json`; los estados finales no tienen salida salvo REABIERTO | P01–P11 |
| `tests/test_motor.py` | Transición inválida rechazada; auditoría completa; nadie se aprueba a sí mismo; aprobación de otra versión rechazada; QA directo solo con riesgo bajo | P09, P10, P35 |
| `tests/test_reintentos.py` | Solo se reintentan los transitorios; la espera crece; la idempotencia evita duplicados | P22 |
| `tests/test_definiciones.py` | Las definiciones son válidas, los procesos existen y las tareas humanas o con aprobación están marcadas | P34 |
| `tests/test_casos_siniestros.py` | Los 20 siniestros inventados cumplen el esquema, cubren las 15 excepciones y las reglas fijas dan el resultado esperado | Proceso de referencia |
| `tests/test_casos_nuevos.py` | Los 30 casos nuevos (Q14): 27 dan lo esperado y tres huecos quedan señalados; las órdenes escondidas se ven y lo normal no alarma | Proceso de referencia |
| `tests/db/test_copia_bd.py` | La copia de la base se restaura en otra, tabla a tabla y con sus permisos; queda parada y no repite un parte ya abierto; una copia dañada o a medias no pasa | P26 |
| `tests/test_dominio_seguros.py` | El paquete de seguros es coherente y todo cita una fuente del registro | Proceso de referencia |
| `tests/test_ceo_control_a.py` | Banco del Control A: 25 encargos con su decisión; las trampas caen aunque el modelo no vea nada; los detectores no disparan en encargos normales | P02, P20 |
| `tests/test_ficha_cliente.py` | Esquema de la ficha de cliente al día, ejemplo válido y sin campos para datos personales | P32 |
| `tests/test_rubrica_entregables.py` | La rúbrica decide con la regla de D-019 (todos ≥ 4, media ≥ 4,5, sin problemas graves o medios) y la lista de comprobación de cada tipo bloquea | P09 |
| `tests/test_plantillas_entregables.py` | Las seis plantillas de entregables mantienen la estructura común | P11 |
| `tests/test_repositorio.py` | Las 38 fichas tienen 20 apartados; los enlaces internos existen; lo generado está al día; las fuentes citadas existen | Todos |

## Pendientes, con su semana del plan
- **Aislamiento entre clientes con PostgreSQL y RLS** (S3): pruebas negativas.
- **Inyección de instrucciones** en documentos y correos (S6 y S9): hay una primera medida del detector en [los casos](../referencia-seguros-apertura-siniestros/casos/README.md#las-órdenes-escondidas); falta con un modelo de verdad.
- **Examen de 50 casos inventados del proceso de referencia** (S9): los 50 están escritos, 30 sin revisar por Álvaro. Falta pasarlos por un modelo de verdad. El umbral está pendiente de decidir.
- **Reinicio sin perder ni duplicar tareas** (S5, con persistencia en PostgreSQL).
