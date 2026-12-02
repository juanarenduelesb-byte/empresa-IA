# Arquitectura del programa de centros (propuesta)

**Un núcleo y un perfil por sector**, como el competidor. Estado: propuesta (D-040 y D-041).

## Piezas

1. **Servidor local** en el ordenador de recepción: Python con FastAPI y Pydantic, que ya son nuestro stack.
2. **Base de datos local en un archivo** (SQLite, que va dentro de Python). PostgreSQL es demasiado para instalar en el ordenador de una peluquería. Es tecnología nueva respecto al stack del piloto: se justifica en D-041.
3. **Interfaz web** servida por ese servidor. Se usa en el propio ordenador y, por la wifi del centro, en tablets y móviles, que entran escaneando un QR y con un PIN por persona.
4. **Perfil de sector**: un archivo de datos por sector con servicios habituales (precio marcado como orientativo), nombre de las salas (gabinete, cabina, box, puesto, quirófano, sala), campos de la ficha, módulos activados, consentimientos y textos de los avisos.
5. **Módulos de sector**: odontograma (dental), fórmula de color (peluquería), fotos antes y después (estética), escala de dolor y ejercicios (fisio), notas confidenciales (psicología), mediciones (nutrición), animales y vacunas (veterinaria), clases y remesas SEPA (fit).
6. **Facturación con VERI*FACTU** común a todos: series, ticket o factura, exención sanitaria cuando toque, registro de facturación con huella encadenada y QR, y envío a la AEAT con el certificado del cliente. **No se activa para clientes hasta tener la declaración responsable.**
7. **Copias cifradas** cada noche a una carpeta que elija el cliente (Drive, OneDrive o Dropbox).
8. **Licencia**: una clave que fija el sector y el número de ordenadores, con prueba de 14 días.
9. **Empaquetado**: instalador firmado para Windows y Mac. Tecnología por decidir (D-041).

## Núcleo común (lo que comparten los ocho)

| Área | Qué hace |
|---|---|
| Centro y equipo | Datos del centro, personas con PIN, rol, comisión y si tienen agenda |
| Salas | Gabinetes, cabinas, boxes, puestos o quirófanos, según el perfil |
| Servicios y stock | Servicios con duración y precio; productos con stock mínimo |
| Clientes | Ficha con contacto, consentimiento de comunicaciones, alergias y avisos, notas, fotos y documentos |
| Agenda | Columnas por profesional o sala, sin solapes, buscar hueco, mover citas, lista de espera |
| Avisos | Recordatorio la víspera, cumpleaños, clientes que llevan tiempo sin venir, reseña, lista de espera y cobros; cada uno con su interruptor |
| Bonos | Venta de bonos de N sesiones y descuento al cobrar |
| Caja | Cobro de servicios y productos, forma de pago, ticket o factura, cierre del día |
| Facturación | Series, rectificativas, exención, VERI*FACTU, libro de facturas para la gestoría |
| Consentimientos | Plantillas por sector, firma en la tablet, documento guardado con fecha y hora |
| Informes | Facturación por profesional, comisiones, servicios más vendidos, ocupación |
| Seguridad | PIN por persona, registro de quién ve cada ficha, cifrado de la base y de las copias |

## Reglas que no cambian
- Código fijo para reglas y cálculos (solapes, importes, impuestos, huella); IA solo para lenguaje (por ejemplo, redactar un aviso).
- Datos inventados en todas las pruebas y demos. Ningún dato real en el repositorio.
- Lo legal (consentimientos, licencia, VERI*FACTU) es borrador hasta que lo revise un profesional.
