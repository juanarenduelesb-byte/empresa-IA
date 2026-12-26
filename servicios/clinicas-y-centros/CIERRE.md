# Cierre de Clínicas y centros

Cierre de la fase A de [PLAN-NOCHES.md](../PLAN-NOCHES.md) según **D-050** (aprobada por Juan el 09/12/2026): la familia se da por terminada y se pasa a Oficios. Lo que depende de fuera queda apuntado abajo y no bloquea. Escrito el 10/12/2026 (tarea G4) a partir de [TERMINADO.md](TERMINADO.md), del código y de arrancar las ocho demos. **Terminado no quiere decir vendible:** para vender faltan los requisitos de [01-por-donde-empezar.md](../01-por-donde-empezar.md), que no son código.

## Qué hay

Un solo programa ([código](programa/README.md), D-041) con un perfil por sector. Funciona en local con datos inventados; nada se envía de verdad (correo en modo de prueba, WhatsApp con un toque, remesas y registros de facturación que solo se descargan).

**Estado de [TERMINADO.md](TERMINADO.md) a 10/12/2026:** 71 líneas, **60 en ✔, 11 en ◐ y ninguna en ✘**. De las 11 en ◐, nueve son VERI*FACTU (N14 y su línea en cada sector), una es la remesa SEPA sin validar con el esquema oficial (FT3) y otra la revisión humana P5. Ninguna depende ya de una noche de código: todas esperan un documento, una decisión o a una persona.

| Sector | Lo propio del sector | Guía | Demo | Estado |
|---|---|---|---|---|
| Común a los ocho | Primer arranque, PIN y roles, agenda, lista de espera, avisos, fichas, consentimientos firmados en la tablet, bonos, caja, facturación, gastos e impuestos orientativos, stock, comisiones, informes, copias cifradas, tablets por la wifi con HTTPS, importar y exportar | [programa](programa/README.md) | — | 22 de 23 en ✔; N14 VERI*FACTU ◐ |
| Listón de producto | Pantalla Hoy, búsqueda global, estados de espera y error, demo rica | — | — | 4 de 5 en ✔; P5 ◐ (falta que lo mire una persona) |
| Peluquería | Fórmula de color comparable, caja táctil, comisiones | [GUIA](peluqueria/GUIA.md) | `--sector peluqueria` | 5 de 6; PE6 ◐ (VERI*FACTU) |
| Estética | Agenda por cabina, contraindicaciones, fotos antes y después, consentimientos de láser, peeling y micropigmentación | [GUIA](estetica/GUIA.md) | `--sector estetica` | 5 de 6; ES6 ◐ (VERI*FACTU) |
| Dental | Odontograma por pieza y cara, plan que pasa a presupuesto con firma, fotos clínicas, facturación exenta | [GUIA](dental/GUIA.md) | `--sector dental` | 6 de 7; DE6 ◐ (VERI*FACTU) |
| Fisio | Historia clínica común con escala de dolor y gráfica, planes de ejercicios, punción seca | [GUIA](fisio/GUIA.md) | `--sector fisio` | 5 de 6; FI6 ◐ (VERI*FACTU) |
| Psicología | Notas confidenciales cifradas, videollamada, tareas, consentimientos de menores | [GUIA](psicologia/GUIA.md) | `--sector psicologia` | 4 de 5; PS5 ◐ (VERI*FACTU) |
| Nutrición | Mediciones con IMC y gráfica, planes de dieta, consulta online, próxima revisión con aviso | [GUIA](nutricion/GUIA.md) | `--sector nutricion` | 3 de 4; NU4 ◐ (VERI*FACTU) |
| Veterinaria | Clientes con sus animales, cartilla de vacunas con aviso, quirófano y autorización de cirugía, pienso con IVA | [GUIA](veterinaria/GUIA.md) | `--sector veterinaria` | 3 de 4; VE4 ◐ (VERI*FACTU) |
| Fit | Clases con plazas, lista de espera y pase de lista, reservas de los socios en `/socios`, cuotas con remesa SEPA, recibos devueltos, entrenamientos personales | [GUIA](fit/GUIA.md) | `--sector fit` | 3 de 5; FT3 ◐ (SEPA) y FT5 ◐ (VERI*FACTU) |

Comprobado el 10/12/2026: las ocho demos arrancan (unos 3 segundos cada una) y todas las pruebas y capturas que cita TERMINADO.md existen (31 archivos de prueba, 245 enlaces sin ninguno roto).

## Qué falta y de quién depende

| Qué falta | Para qué línea | De quién depende | Qué hay que hacer |
|---|---|---|---|
| XSD oficial de pain.008.001.02 | FT3 | Juan | Bajarlo desde su ordenador (iso20022.org da 403 a las tandas) y ponerlo donde dice [docs/fuentes/sepa/README.md](../../docs/fuentes/sepa/README.md) |
| Aprobar D-049 (`xmlschema`, validador del XSD) | FT3 | Un socio | Aprobarla en DECISIONS.md; después `pip install -e ".[sepa]"` |
| XSD, firma y servicio web de la AEAT | N14 y las ocho líneas de VERI*FACTU | Juan | Bajarlos de la sede y ponerlos con el nombre que dice [docs/fuentes/aeat/README.md](../../docs/fuentes/aeat/README.md); una tanda implementa después cada hueco con su prueba |
| Elegir remitir a la AEAT o no (D-052) | N14 | Un socio | Aprobar o cambiar D-052 |
| Sociedad que produce y vende (productor de VERI*FACTU) | N14 y vender | Los dos, con gestor (M-003) | Constituirla; sin ella no hay datos del productor ni registros |
| Declaración responsable del productor | N14 y vender | Productor con asesor fiscal | Firmarla por versión (RRSIF art. 13) |
| Pintar el QR en factura y ticket | N14 | Una tanda, cuando se encienda | Ya hay URL y SVG; se pinta al activar VERI*FACTU |
| Claves fiscales (R1 a R5, exención E1, régimen 01) e IVA de cuotas y clases | N13, N14, FT3 | Asesor fiscal | Confirmar las propuestas del programa |
| Revisión humana «¿parece un producto de 10.000 €?» | P5 | Juan | Probarlo como cliente exigente (D-050: se vende sin esa mirada hasta que la haga) |
| Revisión legal: consentimientos, mandato SEPA, licencia, privacidad, avisos sin permiso comercial | Todas las de salud, FT3 y vender | Abogado | Hasta entonces los documentos dicen «borrador» |
| Revisión de un profesional de cada sector (dentista, veterinario, dietista-nutricionista…) | Sectores de salud | Socios | Buscar a alguien que lo mire |
| Firma del [paquete instalable](instalador/README.md) (Windows y Mac) y base cifrada en el ordenador (`apsw-sqlite3mc`, D-042) | Vender | Socios pagan el certificado de firma y la cuenta de Apple; Claude hace el cifrado | Aprobar o cambiar D-068 y probar el paquete en un Mac y en un Windows de verdad |
| Borrar fotos y documentos de una ficha (derecho de supresión) y devoluciones parciales | Núcleo | Claude, con criterio del abogado para lo primero | Tareas de una noche cuando se pidan |
| Precio de cada programa | Vender | Álvaro | `negocio/finanzas/precios/` |
| Centro piloto real | Vender | Socios | Un centro amigo que lo use antes de vender |
| Cómo convive esta línea con el proceso de referencia (D-040 frente a D-011) | Prioridades | Los dos | Escribirlo en DECISIONS.md |

## Cómo probarlo en 10 minutos

1. **Arrancar (1 minuto).** En el Mac: doble clic en `Probar programa de centros.command` (raíz del repositorio), elegir sector del 1 al 8 y Enter. Con terminal, desde `servicios/clinicas-y-centros/programa`: `python3 -m centros --demo --sector dental` (o cualquiera de los ocho) y abrir http://127.0.0.1:8765/. La primera vez, antes, `pip install -e ".[dev]"` desde la raíz.
2. **Recepción (3 minutos).** Entra como Sara Pons (PIN 3691). En **Hoy**: citas del día, llegadas y lo que falta por cobrar. En **Agenda**: arrastra una cita a otro hueco y prueba «Buscar hueco». Cobra una cita en **Caja** con «Factura» y ábrela.
3. **Profesional (3 minutos).** Sal y entra como Marta Ruiz (PIN 4826). Abre una cita y mira lo del sector: el odontograma en dental, la escala de dolor en fisio, las notas confidenciales en psicología, la cartilla de vacunas en veterinaria, el pase de lista en una clase de fit. La guía del sector (tabla de arriba) dice qué mirar.
4. **Dirección (2 minutos).** Entra como Laura Méndez (PIN 2580): **Informes**, **Gestión** (equipo, servicios, avisos, copias) y el cierre de caja.
5. **Tablet (1 minuto).** Abre la misma dirección en una ventana de 820 de ancho, o arranca con `--red` y entra desde una tablet con el QR de Gestión › Tablets y móviles. En fit, además, `/socios` con el código 100001 y PIN 246810.

Todo es inventado y la base de la demo va a una carpeta temporal: se puede romper sin miedo.

## Cómo se instala hoy

**Desde el 27/12/2026 hay un [paquete que se abre con doble clic](instalador/README.md)**, sin firmar, para Mac con chip de Apple y Windows. Está probado en Linux y, el de Windows, en Wine; falta probarlo en un Mac y en un Windows de verdad. Mientras tanto, también se puede usar como lo usan las demos:

- **En el Mac de Juan o Álvaro:** con el repositorio clonado (GitHub Desktop), doble clic en `Probar programa de centros.command`. La primera vez prepara Python (1 o 2 minutos) y cada vez se actualiza solo desde GitHub.
- **En cualquier ordenador con Python 3.11 o más:** clonar el repositorio, `pip install -e ".[dev]"` desde la raíz y, desde `servicios/clinicas-y-centros/programa`, `python3 -m centros --base centro.sqlite`. La primera vez enseña el primer arranque (sector, centro, equipo con PIN, horario y salas) y crea la clave de las copias, que hay que imprimir. Con `--red` sirve HTTPS en la wifi con la autoridad propia del centro.

Lo que eso **no** resuelve y hace falta para un centro de verdad: la firma del paquete, que arranque solo al encender el ordenador, la base cifrada en el disco (hoy solo van cifradas las copias y la wifi), que el navegador del ordenador de recepción confíe en la autoridad del centro sin avisar, y todos los requisitos legales y fiscales de la tabla anterior. Por eso **no se instala en ningún centro real** hasta tenerlos.
