# Programa de Clínicas y centros

Código del núcleo común de los ocho programas de la familia ([arquitectura](../../02-arquitectura-centros.md), D-040 y D-041, **propuestas**). Paquete Python `centros`; pruebas en `tests/centros/`. **Solo datos inventados.**

**Estado (03/12/2026):** hecho el núcleo de datos y reglas (tarea C1), el programa que se abre en el navegador: primer arranque, entrada con PIN, agenda, fichas de cliente y caja con ticket (tarea C2), y los módulos de Peluquería y Estética (tarea C3). Faltan Dental (C4) y la facturación (C5). No se puede vender: ver [01-por-donde-empezar.md](../../01-por-donde-empezar.md).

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
| `centros/clientes.py` | Alta, cambios y búsqueda de clientes; la ficha solo admite los campos del perfil con su tipo; registro de quién crea, ve o cambia cada ficha |
| `centros/migraciones/0002_acceso_ficha.sql` | Registro de accesos a las fichas, que no se puede cambiar ni borrar (disparadores) |
| `centros/app.py` | Servidor FastAPI: API JSON y la interfaz en la misma app, entrada con PIN, sesiones y límite de intentos |
| `centros/web/` | Interfaz: `index.html`, `app.css` y `app.js`, sin librerías |
| `centros/migraciones/0003_peluqueria_estetica.sql` | Fórmulas de color, movimientos de stock, archivos de la ficha, consentimientos y sus retiradas (sin cambios ni borrado), avisos y sus interruptores; porcentaje de comisión guardado en cada línea de ticket |
| `centros/formulas.py` | Fórmula de color de cada visita (marca, tono, oxidante, proporción, tiempo, zona y resultado) |
| `centros/comisiones.py` | Comisiones por persona sobre servicios y producto entre dos fechas |
| `centros/stock.py` | Entradas, ajustes por recuento con nota y productos bajo mínimo; las ventas apuntan su movimiento desde la caja |
| `centros/archivos.py` | Fotos antes y después y documentos de la ficha, guardados por su huella SHA-256 en una carpeta junto a la base |
| `centros/consentimientos.py` y `consentimientos.json` | Consentimientos firmados en la tablet (documento, imagen de la firma, fecha, hora y huellas SHA-256) y plantillas en **borrador** |
| `centros/avisos.py` | Recordatorio la víspera, cumpleaños, clientes sin venir y petición de reseña, cada uno con su interruptor. **Solo se preparan; no se envía nada** |
| `centros/demo.py` y `centros/__main__.py` | Centro inventado para enseñar el programa y arranque con `python -m centros` |

## Reglas que conviene saber
- **Un archivo = un centro.** El programa se instala en el ordenador del centro y no hay varios clientes en la misma base, así que no hace falta separar por cliente dentro de ella.
- **Dinero en céntimos enteros**; horas locales del centro en texto `AAAA-MM-DDTHH:MM`.
- Dos citas se solapan si una empieza antes de que acabe la otra; la que empieza justo cuando acaba otra no solapa. Las anuladas no ocupan.
- El primer hueco prueba en pasos de 15 minutos desde la apertura de cada tramo y nunca parte un servicio entre la mañana y la tarde.
- Cada cobro es todo o nada: si falta stock, el bono no vale o los pagos no suman el total, no queda ticket, ni stock descontado, ni sesión gastada.
- Con la caja del día cerrada no se cobra en ese día ni se vuelve a cerrar.
- El ticket es el justificante interno. La factura con series, rectificativas y VERI*FACTU es la tarea C5.

## Módulos de Peluquería y Estética (C3)
Cada módulo se enciende por el perfil del sector (`modulos`); si no está, la API responde 403.

| Módulo | Peluquería | Estética | Reglas |
|---|---|---|---|
| Fórmula de color | sí | no | Marca y tono obligatorios; si va con una cita, la cita es del mismo cliente y la fecha es la suya. La última sale primero |
| Comisiones | sí | sí | Cada línea guarda el porcentaje de su persona al cobrar, así que cambiarlo después no reescribe lo cobrado. Los bonos vendidos cuentan como servicio; la sesión gastada vale 0 € y no da comisión otra vez. Sin ticket anulado. Se redondea una vez por persona, tipo y porcentaje. El producto, si no se dice quién lo vende, es de quien cobra. **Admin ve las de todos; cada persona, solo las suyas** |
| Stock | sí | sí | Ventas, entradas y ajustes quedan apuntados con el stock que dejan y no se cambian ni se borran; un ajuste pide nota. Aviso de los productos en el mínimo o por debajo. Entradas y ajustes, solo recepción o admin |
| Fotos antes y después | no | sí | JPEG, PNG o WebP (y PDF como documento), de hasta 8 MB, comprobados por sus primeros bytes. Se guardan con el nombre de su huella en `centro-archivos/` junto a la base; al abrirlas se recalcula la huella y, si el archivo se ha tocado, no se enseña. **Piden que el cliente tenga firmado y sin retirar «Fotos antes y después»** |
| Consentimientos | sí | sí | El documento se compone con centro, cliente, plantilla y la explicación del profesional (obligatoria en los tratamientos); se guarda el texto exacto, su huella SHA-256, la firma PNG dibujada en la tablet, su huella y la fecha y hora. No se cambian ni se borran (disparadores); se retiran con otra fila (solo recepción o admin). Al abrirlo se recalculan las huellas |
| Avisos | sí | sí | Todos apagados al empezar; los enciende admin. Recordatorio de las citas de mañana (sin pedir permiso comercial, hipótesis a confirmar con el abogado); cumpleaños (29/02 → 28/02 en años no bisiestos), sin venir (60 días por defecto, sin cita pendiente) y reseña (el día después, una vez cada 180 días) solo a quien acepta comunicaciones. Sin teléfono ni correo, no hay aviso. Generar dos veces no duplica. Recepción los manda a mano y los marca como hechos o descartados |

**Las plantillas de consentimiento (`consentimientos.json`) son borradores inventados, sin revisión legal ni sanitaria**, y no describen riesgos clínicos: los escribe el profesional en la explicación. Dental tiene sus propias plantillas pendientes (C4).

## Probarlo

Hace falta Python 3.11 o más con las dependencias del repositorio (`pip install -e ".[dev]"` desde la raíz).

**Pruebas** (desde la raíz del repositorio):

```bash
python3 -m pytest -q tests/centros
```

**El programa con un centro inventado** (desde esta carpeta, `servicios/clinicas-y-centros/programa`):

```bash
python3 -m centros --demo                    # peluquería; o --sector estetica / --sector dental
```

Abre http://127.0.0.1:8765/ en el navegador. La consola imprime las cuatro personas de la demo con su PIN (inventados): admin, recepción y dos profesionales. Las citas de ejemplo están en el primer día abierto desde hoy. La base de la demo va a una carpeta temporal y se puede tirar.

**Desde una tablet o un móvil en la misma wifi:**

```bash
python3 -m centros --demo --red
```

La consola dice la dirección (`http://IP-del-ordenador:8765/`). Sin `--red` solo escucha en el propio ordenador (127.0.0.1). Si el ordenador tiene cortafuegos, hay que dejar pasar ese puerto.

**Con una base propia** (sin demo): `python3 -m centros --base centro.sqlite`. La primera vez enseña el primer arranque: sector, nombre del centro y equipo con PIN.

**Qué se puede hacer en la interfaz:**
- Primer arranque: elegir sector, nombre del centro y dar de alta al equipo con su rol y PIN.
- Entrar: cada persona toca su nombre y teclea su PIN (en pantalla o con el teclado).
- Agenda: un día, en columnas por profesional (o por sala si el perfil lo dice); tocar un hueco para crear cita, con «Primer hueco»; tocar una cita para moverla, anularla, ver la ficha o cobrarla; en el ordenador, arrastrar una cita a otro hueco.
- Clientes: buscar, crear y editar la ficha con los campos del sector; avisos que salen en la agenda; historial de citas, bonos y tickets.
- Caja: ticket con servicios, productos, citas y bonos (vender y gastar sesiones), cobro con una forma de pago, ticket para imprimir, resumen del día, stock bajo y cierre de caja (solo recepción o admin).
- En la ficha, según el sector: fórmula de color; consentimientos («Firmar en la tablet»: se lee el documento, el cliente firma con el dedo y se guarda; se puede abrir, imprimir y retirar); fotos antes y después (en la tablet abre la cámara).
- Gestión: comisiones entre dos fechas, stock con entradas y ajustes por recuento, y avisos de hoy con sus interruptores («Preparar los avisos de hoy», copiar el texto y marcarlo como hecho o descartado).

## Seguridad del programa (C2)
- **PIN por persona** con hash (C1). Tras 5 PIN incorrectos seguidos, esa persona y ese dispositivo quedan 5 minutos sin poder entrar.
- **Sesión** con un token aleatorio que vive en memoria del servidor (al reiniciar hay que volver a entrar) y caduca a los 30 minutos sin uso. Se guarda en `sessionStorage` de la pestaña, no en `localStorage`.
- **Permisos:** cualquiera del equipo ve agenda, clientes y caja; el cierre de caja es de recepción o admin; el registro de accesos a una ficha solo lo ve admin.
- **Primer arranque una sola vez:** con el centro dado de alta, la API no deja volver a darlo de alta (ni cambiar el equipo por ahí).
- **Cabeceras:** política de contenido que solo deja cargar lo del propio programa (sin scripts en línea; las imágenes, también `data:` para la firma y `blob:` para las fotos, que se piden con la sesión), sin incrustar en otras webs, `nosniff` y sin caché. La interfaz pone todo el texto con `textContent`, nunca como HTML. No se publica la documentación automática de la API.
- **Entradas:** la API rechaza campos que no conoce (por ejemplo, no se puede pedir `forzar_horario` desde fuera) y pone longitudes máximas.
- **Red local sin cifrar:** con `--red` el tráfico va por HTTP. Vale para probar en la wifi privada del centro; para venderlo hace falta HTTPS en la red local o que solo se use en el propio ordenador (pendiente, ver abajo).

## Lo que falta en el núcleo (además de C4 y C5)
- **Revisión legal de las plantillas de consentimiento** y de si el recordatorio de cita necesita permiso; hasta entonces el documento dice «borrador, no usar con clientes reales».
- Borrar fotos o documentos de una ficha (derecho de supresión) y qué pasa con los consentimientos al borrar un cliente: hoy no se borra nada.
- Las fotos van sin cifrar en la carpeta, igual que la base (ver abajo).
- **Cifrar la base y las copias.** El PIN va con hash, pero un PIN de 4 cifras se adivina en poco tiempo si alguien se lleva el archivo. Hay que cifrar el archivo (SQLCipher u otra opción) y eso es tecnología nueva: necesita decisión antes.
- **HTTPS en la red local** para usar tablets con datos reales (sobre todo en dental): necesita decidir cómo se crea y se instala el certificado en cada centro.
- Gestión del equipo, servicios, productos y horario desde la interfaz (hoy solo en el primer arranque y con los ejemplos del perfil); entrada de stock.
- Cobro repartido entre varias formas de pago desde la interfaz (la API ya lo admite) y estados «no vino» de una cita.
- Lista de espera, festivos y horario por profesional.
- Anular un ticket (hoy solo existe la marca `anulado`; la rectificativa llega con C5).
