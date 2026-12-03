# Programa de Clínicas y centros

Código del núcleo común de los ocho programas de la familia ([arquitectura](../../02-arquitectura-centros.md), D-040 y D-041, **propuestas**). Paquete Python `centros`; pruebas en `tests/centros/`. **Solo datos inventados.**

**Estado (03/12/2026):** hecho el núcleo de datos y reglas (tarea C1). Todavía no hay interfaz ni servidor (C2), módulos de sector (C3 y C4) ni facturación (C5). No se puede vender: ver [01-por-donde-empezar.md](../../01-por-donde-empezar.md).

## Qué hay

| Archivo | Qué hace |
|---|---|
| `centros/migraciones/0001_inicial.sql` | Tablas: centro, horario, personas, salas, servicios, productos, clientes, citas, bonos y su uso, tickets con líneas y cobros, cierres de caja |
| `centros/db.py` | Abre el archivo SQLite con claves ajenas activas y aplica las migraciones pendientes (versión en `PRAGMA user_version`) |
| `centros/seguridad.py` | PIN de 4 a 8 cifras guardado con scrypt y sal; rechaza PIN triviales (1111, 1234) |
| `centros/perfiles/*.json` y `perfiles.py` | Perfiles de peluquería, estética y dental (nombre de la sala, servicios y productos con `"precio_ejemplo": true`, campos de ficha, módulos, consentimientos) y alta del centro a partir de uno |
| `centros/agenda.py` | Crear, mover y anular citas sin solapes por persona ni por sala y dentro del horario; primer hueco libre para un servicio |
| `centros/bonos.py` | Bonos de N sesiones: una sesión por cita, del mismo cliente y servicio, sin caducar |
| `centros/caja.py` | Cobro de servicios, productos y bonos con ticket correlativo por año; cierre del día por forma de pago con descuadre de efectivo |

## Reglas que conviene saber
- **Un archivo = un centro.** El programa se instala en el ordenador del centro y no hay varios clientes en la misma base, así que no hace falta separar por cliente dentro de ella.
- **Dinero en céntimos enteros**; horas locales del centro en texto `AAAA-MM-DDTHH:MM`.
- Dos citas se solapan si una empieza antes de que acabe la otra; la que empieza justo cuando acaba otra no solapa. Las anuladas no ocupan.
- El primer hueco prueba en pasos de 15 minutos desde la apertura de cada tramo y nunca parte un servicio entre la mañana y la tarde.
- Cada cobro es todo o nada: si falta stock, el bono no vale o los pagos no suman el total, no queda ticket, ni stock descontado, ni sesión gastada.
- Con la caja del día cerrada no se cobra en ese día ni se vuelve a cerrar.
- El ticket es el justificante interno. La factura con series, rectificativas y VERI*FACTU es la tarea C5.

## Probarlo
Desde la raíz del repositorio:

```bash
python3 -m pytest -q tests/centros
```

## Lo que falta en el núcleo (además de C2 a C5)
- **Cifrar la base y las copias.** El PIN va con hash, pero un PIN de 4 cifras se adivina en poco tiempo si alguien se lleva el archivo. Hay que cifrar el archivo (SQLCipher u otra opción) y eso es tecnología nueva: necesita decisión antes.
- Limitar los intentos de PIN en la interfaz (C2) y registrar quién abre cada ficha (área «Seguridad» de la arquitectura).
- Lista de espera, festivos y horario por profesional.
- Anular un ticket (hoy solo existe la marca `anulado`; la rectificativa llega con C5).
