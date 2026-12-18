# 2026-12-06-seleccion-mercado-y-plan.xlsx

> Generado por `tools/negocio_texto.py` a partir del Excel. No editar: cambia el original.

Original: [`negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx`](../../../../finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx)

Ficha con autor, fecha, supuestos y estado: [`negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.md`](../../../../finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.md)

Hojas: «Cover», «Cambios_v4», «Seleccion>>», «Ponderacion», «Mercados_interesantes», «Mercado>>», «Mercado_Datos», «Mercado_Sizing», «BP>>», «Oferta_Programas», «UE_Programas», «BP», «Fin_Supuestos», «PyG», «Balance», «Cash_Flow», «Clientes>>», «Clientes», «Embudo», «Ficha_Plantilla», «Emp_01», «Emp_02», «Emp_03», «Emp_04», «Emp_05», «Fuentes».

**Nombres definidos**

## Hoja «Cover»

|   | A | B | C | D | E |
|---|---|---|---|---|---|
| 1 |  |  |  |  |  |
| 2 |  |  |  |  |  |
| 3 |  |  |  |  |  |
| 4 |  | DB Selección de mercado — Automatización con IA para pymes |  |  |  |
| 5 |  | Versión 4 · 18/12/2026 · Revisión de Claude sobre la v3 de Álvaro: fórmulas corregidas, fuentes revisadas y estado real del producto. Ver Cambios_v4. |  |  |  |
| 6 |  |  |  |  |  |
| 7 |  |  |  |  |  |
| 8 |  |  |  |  |  |
| 9 |  |  |  |  |  |
| 10 |  | x |  | Índice |  |
| 11 |  |  |  | Pestaña | Contenido |
| 12 |  |  |  | Seleccion>> | Sección 1: qué programas priorizamos y por qué |
| 13 |  |  |  | Ponderacion | Pesos, umbrales y escalas de todas las puntuaciones del DB |
| 14 |  |  |  | Mercados_interesantes | Lista de los 16 programas: filtros, puntuación, ranking y selección |
| 15 |  |  |  | Mercado>> | Sección 2: datos de mercado |
| 16 |  |  |  | Mercado_Datos | Datos públicos de España: universo por programa, adopción de IA, regulación y precios de la competencia |
| 17 |  |  |  | Mercado_Sizing | Tamaño de mercado por programa (España y Madrid) y objetivo a 3 años |
| 18 |  |  |  | BP>> | Sección 3: oferta, números y plan de negocio |
| 19 |  |  |  | Oferta_Programas | Catálogo de 16 programas: precio, mantenimiento, lanzamientos, horas y márgenes |
| 20 |  |  |  | UE_Programas | Cuentas por licencia: margen, CAC, LTV y ahorro del cliente frente a un SaaS |
| 21 |  |  |  | BP | Plan de negocio mensual a 24 meses: ventas por programa, desarrollo, escenarios, caja y capacidad del equipo |
| 22 |  |  |  | Fin_Supuestos | Supuestos financieros (IVA, cobros y pagos, capex, sueldos, deuda) y cálculo del Impuesto sobre Sociedades |
| 23 |  |  |  | PyG | Cuenta de resultados mensual a 24 meses, conciliada con el BP |
| 24 |  |  |  | Balance | Balance mensual con check de cuadre |
| 25 |  |  |  | Cash_Flow | Flujos de caja por el método indirecto, conciliados con la caja del BP |
| 26 |  |  |  | Clientes>> | Sección 4: clientes |
| 27 |  |  |  | Clientes | Lista larga de 92 negocios reales por programa, puntuación, prioridad y seguimiento comercial |
| 28 |  |  |  | Embudo | Embudo comercial por estado y programa, y actividad semanal de captación |
| 29 |  |  |  | Ficha_Plantilla | Plantilla de ficha por empresa (copiar para cada cliente nuevo) |
| 30 |  |  |  | Emp_01 a Emp_05 | Fichas preparadas para las 5 empresas con mayor prioridad (se rellenan tras cada reunión) |
| 31 |  |  |  | Fuentes | Fuentes públicas usadas |
| 32 |  |  |  | Cambios_v4 | Qué cambió de la v3 a la v4, dónde y por qué (Claude, 18/12/2026) |
| 33 |  | x |  | Leyenda |  |
| 34 |  |  |  | Texto azul | Input: dato o hipótesis que se puede cambiar |
| 35 |  |  |  | Texto negro | Fórmula: no tocar |
| 36 |  |  |  | Texto verde | Vínculo a otra pestaña |
| 37 |  |  |  | H / E / V | Nivel de evidencia: H = hipótesis · E = estimación con dato público · V = validado con un cliente |
| 38 |  |  |  |  |  |
| 39 |  | x |  | Cómo se usa |  |
| 40 |  |  |  | 1. Las hipótesis (azul) se sustituyen por datos reales a medida que haya entrevistas: todo lo demás se recalcula. |  |
| 41 |  |  |  | 2. Empleados y facturación de cada empresa de Clientes: verificar en eInforma o SABI antes de la primera visita. |  |
| 42 |  |  |  | 3. La priorización es provisional hasta tener evidencia E o V en C1 (coste) y C4 (urgencia). |  |
| 43 |  |  |  | 4. Precios sin IVA. |  |
| 44 |  |  |  |  |  |
| 45 |  | x |  | Fin de página |  |

## Hoja «Cambios_v4»

|   | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |
| 4 |  | Cambios de la v3 a la v4 |  |  |  |  |  |
| 5 |  | Revisión de Claude del 18/12/2026, a petición de Juan. No cambia ningún supuesto de negocio (precios, volúmenes, pesos): corrige fórmulas, marca datos dudosos y añade lo ya construido. |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |
| 10 |  | x |  | Cambios |  |  |  |
| 11 |  |  |  | # | Hoja y celdas | Qué cambia y por qué | Efecto en los resultados |
| 12 |  |  |  | 1 | Ficha_Plantilla y Emp_01 a Emp_05: E53 y E55 | Coste del año 1 = la licencia. Payback = licencia / ahorro mensual. Motivo: E53 sumaba 12 veces el mantenimiento anual, como si fuera mensual, y E55 restaba ese importe anual al ahorro de un mes. El mantenimiento es opcional y empieza el… | Reformas: coste año 1 de 3.366 € a 990 €; Peluquería: de 2.686 € a 790 €. ROI y payback salen bien cuando se rellene la cuantificación. |
| 13 |  |  |  | 2 | Mercados_interesantes: AF12:AF27 | Desempate en el ranking: a igualdad de puntos, va antes el ID más bajo. Motivo: Veterinaria (P-05) y Fit (P-08) sacan 73 y los dos quedaban en el puesto 8: no había puesto 9 y la tabla de selección mostraba solo uno. | Puestos 8 y 9 distintos. La selección (puestos 1 a 3) no cambia. |
| 14 |  |  |  | 3 | Mercados_interesantes: AH12:AH27 | Si no hay precio de competencia, la celda sale vacía en lugar de 0 €. Motivo: Concesionario, Reformas, Facturas, Presupuestos y Recepcionista mostraban «0 €», que se lee como «la competencia es gratis». | Solo cambia lo que se ve; ningún cálculo usaba ese 0. |
| 15 |  |  |  | 4 | Oferta_Programas y BP: Oferta W20:X39 (nuevas), G20 (nuevo interruptor), BP F59:AC74 y F76 | Nueva columna con lo ya construido de cada programa y horas pendientes = horas × (1 − % construido). El BP usa las pendientes. Interruptor G20 para volver a la v3. Motivo: La v3 suponía empezar cada programa de cero, pero el repositorio … | Horas de desarrollo totales de 2.510 a las que dé la columna X. Bajan las horas subcontratadas y sube la caja del BP. Los meses de lanzamiento (columna K) no se tocan: son decisión de los socios. |
| 16 |  |  |  | 5 | Clientes: J12, J14 y AF de 10 filas | Nota «Revisar fuente» en 10 empresas cuyo enlace no es suyo; enlace corregido en 2 (C-001 y C-003) tras comprobarlo. Motivo: Tres empresas (C-001, C-007, C-016) apuntaban al perfil de Karpa (C-009) y otras siete a perfiles o listados de … | No se cambia ninguna puntuación: la decide Álvaro. Hasta revisarlas, la prioridad A de esas empresas no tiene la evidencia que dice. |
| 17 |  |  |  |  |  |  |  |
| 18 |  |  |  | Lo que NO se ha cambiado y conviene decidir (detalle en negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.md): |  |  |  |
| 19 |  |  |  | · | Precios: son los de Saasophy, uno a uno. Varios no tiene precios propios todavía. |  |  |
| 20 |  |  |  | · | Meses de lanzamiento: Dental, Fisio, Psicología y Nutrición salen en los meses 25 a 28 por el filtro de datos de salud, aunque el programa ya está casi hecho. |  |  |
| 21 |  |  |  | · | Selección: los tres elegidos (Recepcionista, Gestión, Reformas) son dos programas sin empezar y uno a medias; y la propia hoja dice que Recepcionista pierde dinero con pago único. |  |  |
| 22 |  |  |  | · | Mantenimiento opcional (50 %): con VERI*FACTU, los cambios de ley son obligatorios cada año. Valorar que el mantenimiento sea obligatorio. |  |  |
| 23 |  |  |  | · | Costes que no están: revisión del abogado y del asesor fiscal (preguntas 19 y 20), declaración responsable de VERI*FACTU por versión. |  |  |
| 24 |  |  |  | · | Universos de Fisio, Psicología y Nutrición: son profesionales colegiados, no centros. El % en perfil ya lo corrige en parte, pero es hipótesis. |  |  |
| 25 |  |  |  | · | Capital de 4.000 €: la caja mínima del BP es de -17 € en el mes 4. Sin colchón. |  |  |
| 26 |  |  |  |  |  |  |  |
| 27 |  | x |  | Fin de página |  |  |  |

## Hoja «Seleccion>>»

|   | A | B | C | D |
|---|---|---|---|---|
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |
| 4 |  | SELECCIÓN DE MERCADOS >> |  |  |
| 5 |  | Ponderacion · Mercados_interesantes |  |  |
| 6 |  |  |  |  |
| 7 |  |  |  |  |
| 8 |  |  |  |  |
| 9 |  |  |  |  |
| 10 |  |  |  |  |
| 11 |  | x |  | Fin de página |

## Hoja «Ponderacion»

|   | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |
| 4 |  | Ponderación y reglas de selección |  |  |  |  |  |  |
| 5 |  |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |
| 10 |  | x |  | 1. Criterios de selección de mercados (notas de 1 a 5) |  |  |  |  |
| 11 |  |  |  | Código | Criterio | Qué mide | Peso |  |
| 12 |  |  |  | C4 | Urgencia y disposición a pagar | Si les duele ahora o es algo que "estaría bien tener" | 0.2 |  |
| 13 |  |  |  | C1 | Coste del problema | Euros al año que el problema le cuesta al cliente (escala en el punto 3) | 0.2 |  |
| 14 |  |  |  | C3 | Comprador con presupuesto | Persona concreta que decide y puede pagar sin comité | 0.15 |  |
| 15 |  |  |  | C5 | Repetibilidad | Cuántas empresas en España tienen el mismo proceso casi igual | 0.15 |  |
| 16 |  |  |  | C7 | Tiempo hasta el primer ingreso | Cuánto tardaríamos en facturar | 0.1 |  |
| 17 |  |  |  | C2 | Frecuencia y volumen | Cuántas veces se repite el proceso | 0.1 |  |
| 18 |  |  |  | C6 | Potencial recurrente | Si justifica una cuota mensual además de la implantación | 0.1 |  |
| 19 |  |  |  | Total |  |  | 1 | OK |
| 20 |  |  |  |  |  |  |  |  |
| 21 |  | x |  | 2. Reglas de selección |  |  |  |  |
| 22 |  |  |  | Umbral para validar (puntos sobre 100) |  |  | 65 |  |
| 23 |  |  |  | Umbral de reserva (puntos) |  |  | 50 |  |
| 24 |  |  |  | Nota mínima en C1 y C4 |  |  | 3 |  |
| 25 |  |  |  | Máximo de mercados en validación a la vez |  |  | 3 |  |
| 26 |  |  |  |  |  |  |  |  |
| 27 |  | x |  | 3. Escala de C1: coste anual del problema por cliente |  |  |  |  |
| 28 |  |  |  | Nota | Desde (€/año) |  |  |  |
| 29 |  |  |  | 1 | 0 |  |  |  |
| 30 |  |  |  | 2 | 3000 |  |  |  |
| 31 |  |  |  | 3 | 6000 |  |  |  |
| 32 |  |  |  | 4 | 12000 |  |  |  |
| 33 |  |  |  | 5 | 25000 |  |  |  |
| 34 |  |  |  |  |  |  |  |  |
| 35 |  | x |  | 4. Puntuación de empresas (pestaña Clientes, notas de 1 a 5) |  |  |  |  |
| 36 |  |  |  | Código | Criterio | Qué mide | Peso |  |
| 37 |  |  |  | K1 | Encaje con el perfil | Negocio independiente (1-20 empleados) del sector del programa | 0.4 |  |
| 38 |  |  |  | K2 | Señal de dolor | Indicio público de volumen: opiniones, citas, socios, coches, huéspedes | 0.4 |  |
| 39 |  |  |  | K3 | Accesibilidad | Facilidad para conseguir una reunión: Madrid, local a pie de calle, canal claro | 0.2 |  |
| 40 |  |  |  | Total |  |  | 1 | OK |
| 41 |  |  |  |  |  |  |  |  |
| 42 |  | x |  | 5. Prioridad de empresas |  |  |  |  |
| 43 |  |  |  | Prioridad A desde (puntos) |  |  | 85 |  |
| 44 |  |  |  | Prioridad B desde (puntos) |  |  | 70 |  |
| 45 |  |  |  | Por debajo: prioridad C |  |  |  |  |
| 46 |  |  |  |  |  |  |  |  |
| 47 |  | x |  | 6. Nivel de evidencia |  |  |  |  |
| 48 |  |  |  | H | Hipótesis: criterio propio sin dato |  |  |  |
| 49 |  |  |  | E | Estimación con dato público (fuente en Fuentes) |  |  |  |
| 50 |  |  |  | V | Validado con al menos un cliente real |  |  |  |
| 51 |  |  |  | Para seleccionar un mercado hace falta E o V en C1 y C4. |  |  |  |  |
| 52 |  |  |  |  |  |  |  |  |
| 53 |  | x |  | Fin de página |  |  |  |  |

**Fórmulas** (4)

- `G19` = `SUM(G12:G18)`
- `H19` = `IF(ROUND(G19,4)=1,"OK","Revisar: los pesos no suman 100%")`
- `G40` = `SUM(G37:G39)`
- `H40` = `IF(ROUND(G40,4)=1,"OK","Revisar: los pesos no suman 100%")`

## Hoja «Mercados_interesantes»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  | Mercados interesantes: cribado, puntuación y selección |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  | Filtros: un "No" descarta. Notas de 1 a 5 con su nivel de evidencia. Pesos y umbrales en Ponderacion. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Matriz de selección de mercados |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  | ID | Sector | Qué hace el programa | Comprador | Base de clientes (España) | F1 Acceso: 5 reuniones en 30 días | F2 Piloto en 4 semanas | F3 Piloto < 1.000 € | F4 Sin barrera regulatoria | Aparcado | Motivo (descarte / aparcado / condición) | C4 Urgencia | Ev. | C1 Coste | Ev. |
| 12 |  |  |  | P-01 | Clínicas dentales | Odontograma, agenda y consentimientos | Director/a de clínica | 23000 | Sí | No | Sí | No | No | F4: historia clínica (datos de salud). F2: odontograma complejo | 4 | H | 3 | H |
| 13 |  |  |  | P-02 | Fisioterapia | Sesiones, bonos y seguimiento de la evolución | Titular del centro | 74990 | Sí | Sí | Sí | No | No | F4: datos de salud | 3 | H | 3 | H |
| 14 |  |  |  | P-03 | Psicología | Historia clínica y videoconsulta | Titular del centro | 47396 | Sí | Sí | Sí | No | No | F4: datos de salud mental | 3 | H | 2 | H |
| 15 |  |  |  | P-04 | Nutrición | Planes alimentarios y seguimiento de medidas | Titular del centro | 8683 | Sí | Sí | Sí | No | No | F4: datos de salud | 3 | H | 2 | H |
| 16 |  |  |  | P-05 | Veterinaria | Fichas de mascotas y registro de vacunas | Veterinario/a titular | 10186 | Sí | Sí | Sí | Sí | No |  | 3 | H | 3 | H |
| 17 |  |  |  | P-06 | Centros de estética | Agenda, bonos y caja | Dueña / gerente | 22300 | Sí | Sí | Sí | Sí | No | Competencia: Booksy desde 34,99 €/mes | 3 | H | 3 | H |
| 18 |  |  |  | P-07 | Peluquerías | Citas, caja y comisiones | Dueño / gerente | 52000 | Sí | Sí | Sí | Sí | No | Competencia: Booksy y apps gratuitas; ticket bajo | 3 | H | 2 | H |
| 19 |  |  |  | P-08 | Gimnasios y deporte | Clases, socios y remesas SEPA | Gerente | 4600 | Sí | Sí | Sí | Sí | No | Remesas SEPA: más trabajo de integración | 3 | H | 4 | H |
| 20 |  |  |  | P-09 | Talleres de automoción | Órdenes de trabajo, peritaciones y fotos | Dueño / jefe de taller | 30000 | Sí | Sí | Sí | Sí | No | Competencia: Vroomly desde 19 €/mes | 3 | H | 3 | H |
| 21 |  |  |  | P-10 | Concesionarios | Puja máxima y margen por vehículo; factura REBU | Gerente | 2143 | Sí | Sí | Sí | Sí | No | Base subestimada: sin dato de compraventas independientes | 3 | H | 4 | H |
| 22 |  |  |  | P-11 | Reformas y obras | Presupuestos y certificaciones de obra | Dueño / gerente | 389146 | Sí | Sí | Sí | Sí | No | Encaja con el estudio previo (O-04) | 4 | H | 4 | E |
| 23 |  |  |  | P-12 | Alojamientos turísticos | Parte de viajeros a Interior y check-in online | Propietario / gestor | 341001 | Sí | Sí | Sí | Sí | No | Competencia: Chekin desde 3,95 €/propiedad/mes | 4 | E | 2 | H |
| 24 |  |  |  | P-13 | Empresas y autónomos | Facturas, gastos e impuestos | Autónomo / gerente | 3419934 | Sí | Sí | Sí | Sí | No | Competencia: Holded desde 15 €/mes | 4 | E | 3 | H |
| 25 |  |  |  | P-14 | Empresas y autónomos | Lectura de facturas con IA y envío a Holded | Gerente / administración | 900000 | Sí | Sí | Sí | Sí | No | Depende de la API de Holded | 3 | H | 3 | H |
| 26 |  |  |  | P-15 | Empresas y autónomos | Presupuestos rápidos | Dueño / gerente | 389146 | Sí | Sí | Sí | Sí | No | Sin competidor de referencia identificado | 3 | H | 3 | H |
| 27 |  |  |  | P-16 | Complemento con IA | Atiende el teléfono del negocio | Dueño / gerente | 900544 | Sí | Sí | Sí | Sí | No | AI Act art. 50: avisar de que es una IA. Coste por uso continuo | 4 | H | 3 | H |
| 28 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 29 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 30 |  | x |  | Selección resultante |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 31 |  |  |  | Puesto | Programa | Qué hace | Total |  |  |  |  |  |  |  |  |  |  |  |
| 32 |  |  |  | 1 | Recepcionista | Atiende el teléfono del negocio | 86 |  |  |  |  |  |  |  |  |  |  |  |
| 33 |  |  |  | 2 | Gestión | Facturas, gastos e impuestos | 84 |  |  |  |  |  |  |  |  |  |  |  |
| 34 |  |  |  | 3 | Reformas | Presupuestos y certificaciones de obra | 81 |  |  |  |  |  |  |  |  |  |  |  |
| 35 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 36 |  |  |  | Casi todas las notas son H: las diferencias de pocos puntos no son significativas hasta tener entrevistas. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 37 |  |  |  | La matriz no ve el modelo de precio: Recepcionista puntúa alto pero con pago único pierde dinero (ver UE_Programas). Los 4 de salud quedan fuera por F4 aunque sigan en el catálogo. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 38 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 39 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 40 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 41 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 42 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 43 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 44 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 45 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 46 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 47 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 48 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 49 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 50 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 51 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 52 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 53 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 54 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 55 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 56 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 57 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 58 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 59 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 60 |  | x |  | Fin de página |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

_Se muestran 60 de 60 filas y 18 de 35 columnas._

**Fórmulas** (169, se muestran 120)

- `E12` = `Oferta_Programas!$E$23`
- `F12` = `Oferta_Programas!$G$23`
- `H12` = `Mercado_Sizing!$F$12`
- `AC12` = `IF(COUNT(O12,Q12,S12,U12,W12,Y12,AA12)<7,"",(O12*Ponderacion!$G$12+Q12*Ponderacion!$G$13+S12*Ponderacion!$G$14+U12*Ponderacion!$G$15+W12*Ponderacion!$G$16+Y12*Ponderacion!$G$17+AA12*Ponderacion!$G$18)/5*100)`
- `AD12` = `IF(AC12="","",IF(AND(O12>=Ponderacion!$G$24,Q12>=Ponderacion!$G$24),"Sí","No"))`
- `AE12` = `IF(COUNTIF(I12:L12,"No")>0,"Descartado (filtro)",IF(M12="Sí","Aparcado",IF(AC12="","Sin puntuar",IF(AND(AC12>=Ponderacion!$G$22,AD12="Sí"),"Pasa umbral",IF(AND(AC12>=Ponderacion!$G$23,AD12="Sí"),"Reserva","Descartado")))))`
- `AF12` = `IF(AE12="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC12)+COUNTIFS($AE$11:AE11,"Pasa umbral",$AC$11:AC11,AC12)+1,"")`
- `AG12` = `IF(AF12="","",IF(AF12<=Ponderacion!$G$25,"Sí",""))`
- `AH12` = `IF(UE_Programas!$P$17="","",UE_Programas!$P$17)`
- `AI12` = `UE_Programas!$Q$17`
- `E13` = `Oferta_Programas!$E$24`
- `F13` = `Oferta_Programas!$G$24`
- `H13` = `Mercado_Sizing!$F$13`
- `AC13` = `IF(COUNT(O13,Q13,S13,U13,W13,Y13,AA13)<7,"",(O13*Ponderacion!$G$12+Q13*Ponderacion!$G$13+S13*Ponderacion!$G$14+U13*Ponderacion!$G$15+W13*Ponderacion!$G$16+Y13*Ponderacion!$G$17+AA13*Ponderacion!$G$18)/5*100)`
- `AD13` = `IF(AC13="","",IF(AND(O13>=Ponderacion!$G$24,Q13>=Ponderacion!$G$24),"Sí","No"))`
- `AE13` = `IF(COUNTIF(I13:L13,"No")>0,"Descartado (filtro)",IF(M13="Sí","Aparcado",IF(AC13="","Sin puntuar",IF(AND(AC13>=Ponderacion!$G$22,AD13="Sí"),"Pasa umbral",IF(AND(AC13>=Ponderacion!$G$23,AD13="Sí"),"Reserva","Descartado")))))`
- `AF13` = `IF(AE13="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC13)+COUNTIFS($AE$11:AE12,"Pasa umbral",$AC$11:AC12,AC13)+1,"")`
- `AG13` = `IF(AF13="","",IF(AF13<=Ponderacion!$G$25,"Sí",""))`
- `AH13` = `IF(UE_Programas!$P$18="","",UE_Programas!$P$18)`
- `AI13` = `UE_Programas!$Q$18`
- `E14` = `Oferta_Programas!$E$25`
- `F14` = `Oferta_Programas!$G$25`
- `H14` = `Mercado_Sizing!$F$14`
- `AC14` = `IF(COUNT(O14,Q14,S14,U14,W14,Y14,AA14)<7,"",(O14*Ponderacion!$G$12+Q14*Ponderacion!$G$13+S14*Ponderacion!$G$14+U14*Ponderacion!$G$15+W14*Ponderacion!$G$16+Y14*Ponderacion!$G$17+AA14*Ponderacion!$G$18)/5*100)`
- `AD14` = `IF(AC14="","",IF(AND(O14>=Ponderacion!$G$24,Q14>=Ponderacion!$G$24),"Sí","No"))`
- `AE14` = `IF(COUNTIF(I14:L14,"No")>0,"Descartado (filtro)",IF(M14="Sí","Aparcado",IF(AC14="","Sin puntuar",IF(AND(AC14>=Ponderacion!$G$22,AD14="Sí"),"Pasa umbral",IF(AND(AC14>=Ponderacion!$G$23,AD14="Sí"),"Reserva","Descartado")))))`
- `AF14` = `IF(AE14="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC14)+COUNTIFS($AE$11:AE13,"Pasa umbral",$AC$11:AC13,AC14)+1,"")`
- `AG14` = `IF(AF14="","",IF(AF14<=Ponderacion!$G$25,"Sí",""))`
- `AH14` = `IF(UE_Programas!$P$19="","",UE_Programas!$P$19)`
- `AI14` = `UE_Programas!$Q$19`
- `E15` = `Oferta_Programas!$E$26`
- `F15` = `Oferta_Programas!$G$26`
- `H15` = `Mercado_Sizing!$F$15`
- `AC15` = `IF(COUNT(O15,Q15,S15,U15,W15,Y15,AA15)<7,"",(O15*Ponderacion!$G$12+Q15*Ponderacion!$G$13+S15*Ponderacion!$G$14+U15*Ponderacion!$G$15+W15*Ponderacion!$G$16+Y15*Ponderacion!$G$17+AA15*Ponderacion!$G$18)/5*100)`
- `AD15` = `IF(AC15="","",IF(AND(O15>=Ponderacion!$G$24,Q15>=Ponderacion!$G$24),"Sí","No"))`
- `AE15` = `IF(COUNTIF(I15:L15,"No")>0,"Descartado (filtro)",IF(M15="Sí","Aparcado",IF(AC15="","Sin puntuar",IF(AND(AC15>=Ponderacion!$G$22,AD15="Sí"),"Pasa umbral",IF(AND(AC15>=Ponderacion!$G$23,AD15="Sí"),"Reserva","Descartado")))))`
- `AF15` = `IF(AE15="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC15)+COUNTIFS($AE$11:AE14,"Pasa umbral",$AC$11:AC14,AC15)+1,"")`
- `AG15` = `IF(AF15="","",IF(AF15<=Ponderacion!$G$25,"Sí",""))`
- `AH15` = `IF(UE_Programas!$P$20="","",UE_Programas!$P$20)`
- `AI15` = `UE_Programas!$Q$20`
- `E16` = `Oferta_Programas!$E$27`
- `F16` = `Oferta_Programas!$G$27`
- `H16` = `Mercado_Sizing!$F$16`
- `AC16` = `IF(COUNT(O16,Q16,S16,U16,W16,Y16,AA16)<7,"",(O16*Ponderacion!$G$12+Q16*Ponderacion!$G$13+S16*Ponderacion!$G$14+U16*Ponderacion!$G$15+W16*Ponderacion!$G$16+Y16*Ponderacion!$G$17+AA16*Ponderacion!$G$18)/5*100)`
- `AD16` = `IF(AC16="","",IF(AND(O16>=Ponderacion!$G$24,Q16>=Ponderacion!$G$24),"Sí","No"))`
- `AE16` = `IF(COUNTIF(I16:L16,"No")>0,"Descartado (filtro)",IF(M16="Sí","Aparcado",IF(AC16="","Sin puntuar",IF(AND(AC16>=Ponderacion!$G$22,AD16="Sí"),"Pasa umbral",IF(AND(AC16>=Ponderacion!$G$23,AD16="Sí"),"Reserva","Descartado")))))`
- `AF16` = `IF(AE16="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC16)+COUNTIFS($AE$11:AE15,"Pasa umbral",$AC$11:AC15,AC16)+1,"")`
- `AG16` = `IF(AF16="","",IF(AF16<=Ponderacion!$G$25,"Sí",""))`
- `AH16` = `IF(UE_Programas!$P$21="","",UE_Programas!$P$21)`
- `AI16` = `UE_Programas!$Q$21`
- `E17` = `Oferta_Programas!$E$28`
- `F17` = `Oferta_Programas!$G$28`
- `H17` = `Mercado_Sizing!$F$17`
- `AC17` = `IF(COUNT(O17,Q17,S17,U17,W17,Y17,AA17)<7,"",(O17*Ponderacion!$G$12+Q17*Ponderacion!$G$13+S17*Ponderacion!$G$14+U17*Ponderacion!$G$15+W17*Ponderacion!$G$16+Y17*Ponderacion!$G$17+AA17*Ponderacion!$G$18)/5*100)`
- `AD17` = `IF(AC17="","",IF(AND(O17>=Ponderacion!$G$24,Q17>=Ponderacion!$G$24),"Sí","No"))`
- `AE17` = `IF(COUNTIF(I17:L17,"No")>0,"Descartado (filtro)",IF(M17="Sí","Aparcado",IF(AC17="","Sin puntuar",IF(AND(AC17>=Ponderacion!$G$22,AD17="Sí"),"Pasa umbral",IF(AND(AC17>=Ponderacion!$G$23,AD17="Sí"),"Reserva","Descartado")))))`
- `AF17` = `IF(AE17="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC17)+COUNTIFS($AE$11:AE16,"Pasa umbral",$AC$11:AC16,AC17)+1,"")`
- `AG17` = `IF(AF17="","",IF(AF17<=Ponderacion!$G$25,"Sí",""))`
- `AH17` = `IF(UE_Programas!$P$22="","",UE_Programas!$P$22)`
- `AI17` = `UE_Programas!$Q$22`
- `E18` = `Oferta_Programas!$E$29`
- `F18` = `Oferta_Programas!$G$29`
- `H18` = `Mercado_Sizing!$F$18`
- `AC18` = `IF(COUNT(O18,Q18,S18,U18,W18,Y18,AA18)<7,"",(O18*Ponderacion!$G$12+Q18*Ponderacion!$G$13+S18*Ponderacion!$G$14+U18*Ponderacion!$G$15+W18*Ponderacion!$G$16+Y18*Ponderacion!$G$17+AA18*Ponderacion!$G$18)/5*100)`
- `AD18` = `IF(AC18="","",IF(AND(O18>=Ponderacion!$G$24,Q18>=Ponderacion!$G$24),"Sí","No"))`
- `AE18` = `IF(COUNTIF(I18:L18,"No")>0,"Descartado (filtro)",IF(M18="Sí","Aparcado",IF(AC18="","Sin puntuar",IF(AND(AC18>=Ponderacion!$G$22,AD18="Sí"),"Pasa umbral",IF(AND(AC18>=Ponderacion!$G$23,AD18="Sí"),"Reserva","Descartado")))))`
- `AF18` = `IF(AE18="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC18)+COUNTIFS($AE$11:AE17,"Pasa umbral",$AC$11:AC17,AC18)+1,"")`
- `AG18` = `IF(AF18="","",IF(AF18<=Ponderacion!$G$25,"Sí",""))`
- `AH18` = `IF(UE_Programas!$P$23="","",UE_Programas!$P$23)`
- `AI18` = `UE_Programas!$Q$23`
- `E19` = `Oferta_Programas!$E$30`
- `F19` = `Oferta_Programas!$G$30`
- `H19` = `Mercado_Sizing!$F$19`
- `AC19` = `IF(COUNT(O19,Q19,S19,U19,W19,Y19,AA19)<7,"",(O19*Ponderacion!$G$12+Q19*Ponderacion!$G$13+S19*Ponderacion!$G$14+U19*Ponderacion!$G$15+W19*Ponderacion!$G$16+Y19*Ponderacion!$G$17+AA19*Ponderacion!$G$18)/5*100)`
- `AD19` = `IF(AC19="","",IF(AND(O19>=Ponderacion!$G$24,Q19>=Ponderacion!$G$24),"Sí","No"))`
- `AE19` = `IF(COUNTIF(I19:L19,"No")>0,"Descartado (filtro)",IF(M19="Sí","Aparcado",IF(AC19="","Sin puntuar",IF(AND(AC19>=Ponderacion!$G$22,AD19="Sí"),"Pasa umbral",IF(AND(AC19>=Ponderacion!$G$23,AD19="Sí"),"Reserva","Descartado")))))`
- `AF19` = `IF(AE19="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC19)+COUNTIFS($AE$11:AE18,"Pasa umbral",$AC$11:AC18,AC19)+1,"")`
- `AG19` = `IF(AF19="","",IF(AF19<=Ponderacion!$G$25,"Sí",""))`
- `AH19` = `IF(UE_Programas!$P$24="","",UE_Programas!$P$24)`
- `AI19` = `UE_Programas!$Q$24`
- `E20` = `Oferta_Programas!$E$31`
- `F20` = `Oferta_Programas!$G$31`
- `H20` = `Mercado_Sizing!$F$20`
- `AC20` = `IF(COUNT(O20,Q20,S20,U20,W20,Y20,AA20)<7,"",(O20*Ponderacion!$G$12+Q20*Ponderacion!$G$13+S20*Ponderacion!$G$14+U20*Ponderacion!$G$15+W20*Ponderacion!$G$16+Y20*Ponderacion!$G$17+AA20*Ponderacion!$G$18)/5*100)`
- `AD20` = `IF(AC20="","",IF(AND(O20>=Ponderacion!$G$24,Q20>=Ponderacion!$G$24),"Sí","No"))`
- `AE20` = `IF(COUNTIF(I20:L20,"No")>0,"Descartado (filtro)",IF(M20="Sí","Aparcado",IF(AC20="","Sin puntuar",IF(AND(AC20>=Ponderacion!$G$22,AD20="Sí"),"Pasa umbral",IF(AND(AC20>=Ponderacion!$G$23,AD20="Sí"),"Reserva","Descartado")))))`
- `AF20` = `IF(AE20="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC20)+COUNTIFS($AE$11:AE19,"Pasa umbral",$AC$11:AC19,AC20)+1,"")`
- `AG20` = `IF(AF20="","",IF(AF20<=Ponderacion!$G$25,"Sí",""))`
- `AH20` = `IF(UE_Programas!$P$25="","",UE_Programas!$P$25)`
- `AI20` = `UE_Programas!$Q$25`
- `E21` = `Oferta_Programas!$E$32`
- `F21` = `Oferta_Programas!$G$32`
- `H21` = `Mercado_Sizing!$F$21`
- `AC21` = `IF(COUNT(O21,Q21,S21,U21,W21,Y21,AA21)<7,"",(O21*Ponderacion!$G$12+Q21*Ponderacion!$G$13+S21*Ponderacion!$G$14+U21*Ponderacion!$G$15+W21*Ponderacion!$G$16+Y21*Ponderacion!$G$17+AA21*Ponderacion!$G$18)/5*100)`
- `AD21` = `IF(AC21="","",IF(AND(O21>=Ponderacion!$G$24,Q21>=Ponderacion!$G$24),"Sí","No"))`
- `AE21` = `IF(COUNTIF(I21:L21,"No")>0,"Descartado (filtro)",IF(M21="Sí","Aparcado",IF(AC21="","Sin puntuar",IF(AND(AC21>=Ponderacion!$G$22,AD21="Sí"),"Pasa umbral",IF(AND(AC21>=Ponderacion!$G$23,AD21="Sí"),"Reserva","Descartado")))))`
- `AF21` = `IF(AE21="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC21)+COUNTIFS($AE$11:AE20,"Pasa umbral",$AC$11:AC20,AC21)+1,"")`
- `AG21` = `IF(AF21="","",IF(AF21<=Ponderacion!$G$25,"Sí",""))`
- `AH21` = `IF(UE_Programas!$P$26="","",UE_Programas!$P$26)`
- `AI21` = `UE_Programas!$Q$26`
- `E22` = `Oferta_Programas!$E$33`
- `F22` = `Oferta_Programas!$G$33`
- `H22` = `Mercado_Sizing!$F$22`
- `AC22` = `IF(COUNT(O22,Q22,S22,U22,W22,Y22,AA22)<7,"",(O22*Ponderacion!$G$12+Q22*Ponderacion!$G$13+S22*Ponderacion!$G$14+U22*Ponderacion!$G$15+W22*Ponderacion!$G$16+Y22*Ponderacion!$G$17+AA22*Ponderacion!$G$18)/5*100)`
- `AD22` = `IF(AC22="","",IF(AND(O22>=Ponderacion!$G$24,Q22>=Ponderacion!$G$24),"Sí","No"))`
- `AE22` = `IF(COUNTIF(I22:L22,"No")>0,"Descartado (filtro)",IF(M22="Sí","Aparcado",IF(AC22="","Sin puntuar",IF(AND(AC22>=Ponderacion!$G$22,AD22="Sí"),"Pasa umbral",IF(AND(AC22>=Ponderacion!$G$23,AD22="Sí"),"Reserva","Descartado")))))`
- `AF22` = `IF(AE22="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC22)+COUNTIFS($AE$11:AE21,"Pasa umbral",$AC$11:AC21,AC22)+1,"")`
- `AG22` = `IF(AF22="","",IF(AF22<=Ponderacion!$G$25,"Sí",""))`
- `AH22` = `IF(UE_Programas!$P$27="","",UE_Programas!$P$27)`
- `AI22` = `UE_Programas!$Q$27`
- `E23` = `Oferta_Programas!$E$34`
- `F23` = `Oferta_Programas!$G$34`
- `H23` = `Mercado_Sizing!$F$23`
- `AC23` = `IF(COUNT(O23,Q23,S23,U23,W23,Y23,AA23)<7,"",(O23*Ponderacion!$G$12+Q23*Ponderacion!$G$13+S23*Ponderacion!$G$14+U23*Ponderacion!$G$15+W23*Ponderacion!$G$16+Y23*Ponderacion!$G$17+AA23*Ponderacion!$G$18)/5*100)`
- `AD23` = `IF(AC23="","",IF(AND(O23>=Ponderacion!$G$24,Q23>=Ponderacion!$G$24),"Sí","No"))`
- `AE23` = `IF(COUNTIF(I23:L23,"No")>0,"Descartado (filtro)",IF(M23="Sí","Aparcado",IF(AC23="","Sin puntuar",IF(AND(AC23>=Ponderacion!$G$22,AD23="Sí"),"Pasa umbral",IF(AND(AC23>=Ponderacion!$G$23,AD23="Sí"),"Reserva","Descartado")))))`
- `AF23` = `IF(AE23="Pasa umbral",COUNTIFS($AE$12:$AE$27,"Pasa umbral",$AC$12:$AC$27,">"&AC23)+COUNTIFS($AE$11:AE22,"Pasa umbral",$AC$11:AC22,AC23)+1,"")`
- `AG23` = `IF(AF23="","",IF(AF23<=Ponderacion!$G$25,"Sí",""))`
- `AH23` = `IF(UE_Programas!$P$28="","",UE_Programas!$P$28)`
- `AI23` = `UE_Programas!$Q$28`

## Hoja «Mercado>>»

|   | A | B | C | D |
|---|---|---|---|---|
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |
| 4 |  | MERCADO >> |  |  |
| 5 |  | Mercado_Datos · Mercado_Sizing |  |  |
| 6 |  |  |  |  |
| 7 |  |  |  |  |
| 8 |  |  |  |  |
| 9 |  |  |  |  |
| 10 |  |  |  |  |
| 11 |  | x |  | Fin de página |

## Hoja «Mercado_Datos»

|   | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |
| 4 |  | Datos de mercado: España |  |  |  |  |  |  |
| 5 |  | Datos públicos con su fuente. Lo marcado como supuesto es criterio propio. |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |
| 10 |  | x |  | A. Tejido empresarial (1/1/2025) |  |  |  |  |
| 11 |  |  |  | Concepto | Valor | Unidad | Fuente | Comentario |
| 12 |  |  |  | Empresas activas | 3310824 | empresas | INE DIRCE 2025 |  |
| 13 |  |  |  | Sin asalariados | 0.544 | % del total | INE DIRCE 2025 |  |
| 14 |  |  |  | Con 1-2 asalariados | 0.272 | % del total | INE DIRCE 2025 |  |
| 15 |  |  |  | Con 3 o más asalariados | 0.184 | % del total | Cálculo | Universo con personal administrativo |
| 16 |  |  |  | Construcción | 389146 | empresas | INE, España en cifras |  |
| 17 |  |  |  | Comercio | 625664 | empresas | INE, España en cifras |  |
| 18 |  |  |  | Industria | 172765 | empresas | INE, España en cifras |  |
| 19 |  |  |  | Resto de servicios | 2123249 | empresas | INE, España en cifras |  |
| 20 |  |  |  | Check: suma de sectores menos total | 0 | empresas | Cálculo | Debe ser 0 |
| 21 |  |  |  |  |  |  |  |  |
| 22 |  | x |  | B. Adopción de IA en empresas (INE, encuesta TIC) |  |  |  |  |
| 23 |  |  |  | Concepto | Valor | Unidad | Fuente | Comentario |
| 24 |  |  |  | Empresas de 10 o más empleados que usan IA, T1 2025 | 0.211 | % | INE ETICCE 2024-2025 |  |
| 25 |  |  |  | Empresas de 10 o más empleados que usan IA, T1 2026 | 0.336 | % | INE ETICCE 2025-2026 |  |
| 26 |  |  |  | Variación en un año | 0.125 | puntos | Cálculo |  |
| 27 |  |  |  | Empresas de menos de 10 empleados que usan IA, T1 2025 | 0.134 | % | INE | Las micro van detrás |
| 28 |  |  |  | Comunidad de Madrid, 10 o más empleados, T1 2025 | 0.301 | % | Comunidad de Madrid / INE | Madrid lidera |
| 29 |  |  |  | Empresas de 10 o más que aún no usan IA (2026) | 0.664 | % | Cálculo | Mercado aún sin captar |
| 30 |  |  |  |  |  |  |  |  |
| 31 |  | x |  | C. Universo por programa (base de clientes) |  |  |  |  |
| 32 |  |  |  | Concepto | Valor | Unidad | Fuente | Comentario |
| 33 |  |  |  | Dentistas colegiados (2025) | 43672 | dentistas | INE vía Redacción Médica (may-2026) |  |
| 34 |  |  |  | Clínicas dentales registradas | 23000 | clínicas | Universidad de Granada (datos INE 2022) | Más de; unas 14.000 usan Gesden (Pabau) |
| 35 |  |  |  | Fisioterapeutas colegiados (2025) | 74990 | colegiados | Lexpress (datos INE) | La Comunidad de Madrid concentra el 20% |
| 36 |  |  |  | Psicólogos con especialidad sanitaria colegiados (2025) | 47396 | colegiados | INE vía Infocop (jun-2026) | +8,6% en un año |
| 37 |  |  |  | Dietistas-nutricionistas colegiados (2025) | 8683 | colegiados | INE (nota Junta de Extremadura) | +7,5% en un año |
| 38 |  |  |  | Empresas de clínicas veterinarias (2025) | 10186 | empresas | DBK (may-2026) | 11.256 centros |
| 39 |  |  |  | Salones de peluquería | 52000 | salones | Stanpa vía Emprendedores | Sector muy atomizado |
| 40 |  |  |  | Centros de belleza y estética | 22300 | centros | Emprendedores (2025) |  |
| 41 |  |  |  | Gimnasios (sep-2025) | 4600 | gimnasios | DBK (ene-2026) | España Activa/Deloitte: 5.806 centros fitness, 69% independientes |
| 42 |  |  |  | Talleres independientes | 30000 | talleres | CETRAA vía Híbridos y Eléctricos (dic-2025) | Cerca de |
| 43 |  |  |  | Concesionarios oficiales (2024) | 2143 | concesionarios | Faconauto vía Autofácil | No incluye compraventas de ocasión independientes (sin dato público) |
| 44 |  |  |  | Viviendas turísticas anunciadas (mayo 2026) | 341001 | viviendas | INE vía Forbes | -10,7% interanual |
| 45 |  |  |  | Viviendas turísticas en Madrid ciudad (mayo 2025) | 15242 | viviendas | INE vía El Debate |  |
| 46 |  |  |  | Autónomos afiliados al RETA (dic-2025) | 3419934 | autónomos | Ministerio de Trabajo (AUT dic-2025) |  |
| 47 |  |  |  | Autónomos sin asalariados | 0.86 | % del total | UPTA (jun-2025) |  |
| 48 |  |  |  | Usuarios de Holded | 900000 | usuarios | holded.com | Más de; incluye otros países |
| 49 |  |  |  |  |  |  |  |  |
| 50 |  | x |  | D. Calendario regulatorio que afecta a los programas |  |  |  |  |
| 51 |  |  |  | Norma | Fecha | A quién afecta | Fuente | Comentario |
| 52 |  |  |  | Factura electrónica B2B obligatoria | 06/10/2027 | Facturación > 8 M€ | Cuatrecasas (oct-2026) | Orden HAC/1028/2026 |
| 53 |  |  |  | Factura electrónica B2B obligatoria | 06/10/2028 | Resto de empresas y profesionales | Cuatrecasas (oct-2026) |  |
| 54 |  |  |  | Verifactu | 01/01/2027 | Sociedades | RDL 15/2025 | Hacienda anuncia prórroga a oct-2028, pendiente de aprobación |
| 55 |  |  |  | Verifactu | 01/07/2027 | Autónomos y resto | RDL 15/2025 | Ídem |
| 56 |  |  |  | AI Act, art. 50 (avisar de que es una IA) | 02/08/2026 | Chatbots y agentes de voz | Reglamento (UE) 2024/1689 | Ya aplicable |
| 57 |  |  |  | Kit Digital y Kit Consulting | Cerrados | Pymes | Factorial (sep-2026) | No contar con subvenciones |
| 58 |  |  |  | 40 M€ para casos de uso de IA en pymes | Sin convocatoria | Pymes vía asociaciones | SEDIA (mar-2026) | Posible canal vía asociaciones sectoriales |
| 59 |  |  |  | Parte de viajeros a SES Hospedajes (RD 933/2021) | Vigente | Todos los alojamientos turísticos | Chekin / BOE | Obligación que resuelve Alojamientos (P-12) |
| 60 |  |  |  | Datos de salud: categoría especial (RGPD, art. 9) | Vigente | Dental, Fisio, Psicología, Nutrición | RGPD | Motivo del filtro F4 |

_Se muestran 60 de 83 filas y 8 de 8 columnas._

**Fórmulas** (5)

- `E15` = `1-E13-E14`
- `E20` = `SUM(E16:E19)-E12`
- `E26` = `E25-E24`
- `E29` = `1-E25`
- `E79` = `E77/E78`

## Hoja «Mercado_Sizing»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  | Tamaño de mercado por programa |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  | Indicativo. Los % en perfil y en Madrid son hipótesis (H) salvo que se indique. Precio de Oferta_Programas. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  | Valor por cliente = licencia + mantenimiento años 2 y 3 (Oferta_Programas, columna U). |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Tamaño de mercado por programa |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  | ID | Programa | Base (nº) | Qué es la base | % en perfil objetivo | Clientes objetivo España | % en Comunidad de Madrid | Clientes objetivo Madrid | Licencia (€) | Mantenimiento anual (€) | TAM España (€, 3 años) | SAM Madrid (€, 3 años) | Penetración año 3 (% de Madrid) | Clientes año 3 | Ingresos 3 años (€) |
| 12 |  |  |  | P-01 | Dental | 23000 | Clínicas dentales registradas | 0.5 | 11500 | 0.16 | 1840 | 1690 | 338 | 22738950 | 3638232 | 0.01 | 18.4 | 36382.3 |
| 13 |  |  |  | P-02 | Fisio | 74990 | Fisioterapeutas colegiados | 0.15 | 11248.5 | 0.2 | 2249.7 | 1290 | 258 | 1.69774e+07 | 3.39547e+06 | 0.01 | 22.5 | 33954.7 |
| 14 |  |  |  | P-03 | Psicología | 47396 | Psicólogos sanitarios colegiados | 0.15 | 7109.4 | 0.16 | 1137.5 | 990 | 198 | 8.23482e+06 | 1.31757e+06 | 0.01 | 11.38 | 13175.7 |
| 15 |  |  |  | P-04 | Nutrición | 8683 | Dietistas-nutricionistas colegiados | 0.3 | 2604.9 | 0.16 | 416.78 | 890 | 178 | 2.71248e+06 | 433997 | 0.01 | 4.17 | 4339.97 |
| 16 |  |  |  | P-05 | Veterinaria | 10186 | Empresas veterinarias | 0.67 | 6824.62 | 0.16 | 1091.94 | 1490 | 298 | 1.18974e+07 | 1.90358e+06 | 0.02 | 21.84 | 38071.6 |
| 17 |  |  |  | P-06 | Estética | 22300 | Centros de belleza y estética | 0.8 | 17840 | 0.16 | 2854.4 | 1190 | 238 | 24838632 | 3.97418e+06 | 0.01 | 28.54 | 39741.8 |
| 18 |  |  |  | P-07 | Peluquería | 52000 | Salones de peluquería | 0.8 | 41600 | 0.16 | 6656 | 790 | 158 | 38450880 | 6.15214e+06 | 0.005 | 33.28 | 30760.7 |
| 19 |  |  |  | P-08 | Fit | 4600 | Gimnasios | 0.69 | 3174 | 0.16 | 507.84 | 1190 | 238 | 4.41916e+06 | 707066 | 0.02 | 10.16 | 14141.3 |
| 20 |  |  |  | P-09 | Taller | 30000 | Talleres independientes | 1 | 30000 | 0.16 | 4800 | 1490 | 298 | 52299000 | 8367840 | 0.01 | 48 | 83678.4 |
| 21 |  |  |  | P-10 | Concesionario | 2143 | Concesionarios oficiales | 0.5 | 1071.5 | 0.16 | 171.44 | 1490 | 298 | 1.86795e+06 | 298871 | 0.02 | 3.43 | 5977.43 |
| 22 |  |  |  | P-11 | Reformas | 389146 | Empresas de construcción (todas) | 0.03 | 11674.4 | 0.16 | 1867.9 | 990 | 198 | 1.35224e+07 | 2.16359e+06 | 0.02 | 37.36 | 43271.8 |
| 23 |  |  |  | P-12 | Alojamientos | 341001 | Viviendas turísticas anunciadas | 0.2 | 68200.2 | 0.0447 | 3048.4 | 790 | 158 | 6.30374e+07 | 2.81764e+06 | 0.01 | 30.48 | 28176.4 |
| 24 |  |  |  | P-13 | Gestión | 3419934 | Autónomos (RETA) | 0.05 | 170997 | 0.16 | 27359.5 | 650 | 130 | 1.30043e+08 | 2.08069e+07 | 0.002 | 54.72 | 41613.8 |
| 25 |  |  |  | P-14 | Facturas | 900000 | Usuarios de Holded | 0.05 | 45000 | 0.16 | 7200 | 450 | 90 | 23692500 | 3790800 | 0.002 | 14.4 | 7581.6 |
| 26 |  |  |  | P-15 | Presupuestos | 389146 | Empresas de construcción (todas) | 0.1 | 38914.6 | 0.16 | 6226.34 | 350 | 70 | 1.59355e+07 | 2.54968e+06 | 0.005 | 31.13 | 12748.4 |
| 27 |  |  |  | P-16 | Recepcionista | 900544 | Empresas con 1-2 asalariados | 0.05 | 45027.2 | 0.16 | 7204.35 | 690 | 138 | 3.63505e+07 | 5.81607e+06 | 0.005 | 36.02 | 29080.4 |
| 28 |  |  |  | Total |  |  |  |  | 512786 |  | 74632.1 |  |  | 4.67018e+08 | 6.81336e+07 |  | 405.8 | 462696 |
| 29 |  |  |  | Programas seleccionados en Mercados_interesantes |  |  |  |  | 227698 |  | 36431.7 |  |  | 1.79916e+08 | 2.87865e+07 |  | 128.1 | 113966 |
| 30 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 31 |  |  |  | Lectura: el mercado no es el límite. Con penetraciones del 0,2-2% en Madrid, el límite son las horas de desarrollo y de venta. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 32 |  |  |  | Check: licencias vendidas en el BP (24 meses) frente a clientes año 3 de todos los programas |  |  |  |  |  |  |  |  |  |  |  |  | 211 | BP dentro del mercado |
| 33 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 34 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 35 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 36 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 37 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 38 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 39 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 40 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 41 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 42 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 43 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 44 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 45 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 46 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 47 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 48 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 49 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 50 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 51 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 52 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 53 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 54 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 55 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 56 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 57 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 58 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 59 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 60 |  | x |  | Fin de página |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

_Se muestran 60 de 60 filas y 18 de 19 columnas._

**Fórmulas** (175, se muestran 120)

- `E12` = `Oferta_Programas!$F$23`
- `F12` = `Mercado_Datos!$E$34`
- `I12` = `F12*H12`
- `K12` = `I12*J12`
- `L12` = `Oferta_Programas!$I$23`
- `M12` = `Oferta_Programas!$J$23`
- `N12` = `I12*Oferta_Programas!$U$23`
- `O12` = `K12*Oferta_Programas!$U$23`
- `Q12` = `K12*P12`
- `R12` = `Q12*Oferta_Programas!$U$23`
- `E13` = `Oferta_Programas!$F$24`
- `F13` = `Mercado_Datos!$E$35`
- `I13` = `F13*H13`
- `K13` = `I13*J13`
- `L13` = `Oferta_Programas!$I$24`
- `M13` = `Oferta_Programas!$J$24`
- `N13` = `I13*Oferta_Programas!$U$24`
- `O13` = `K13*Oferta_Programas!$U$24`
- `Q13` = `K13*P13`
- `R13` = `Q13*Oferta_Programas!$U$24`
- `E14` = `Oferta_Programas!$F$25`
- `F14` = `Mercado_Datos!$E$36`
- `I14` = `F14*H14`
- `K14` = `I14*J14`
- `L14` = `Oferta_Programas!$I$25`
- `M14` = `Oferta_Programas!$J$25`
- `N14` = `I14*Oferta_Programas!$U$25`
- `O14` = `K14*Oferta_Programas!$U$25`
- `Q14` = `K14*P14`
- `R14` = `Q14*Oferta_Programas!$U$25`
- `E15` = `Oferta_Programas!$F$26`
- `F15` = `Mercado_Datos!$E$37`
- `I15` = `F15*H15`
- `K15` = `I15*J15`
- `L15` = `Oferta_Programas!$I$26`
- `M15` = `Oferta_Programas!$J$26`
- `N15` = `I15*Oferta_Programas!$U$26`
- `O15` = `K15*Oferta_Programas!$U$26`
- `Q15` = `K15*P15`
- `R15` = `Q15*Oferta_Programas!$U$26`
- `E16` = `Oferta_Programas!$F$27`
- `F16` = `Mercado_Datos!$E$38`
- `I16` = `F16*H16`
- `K16` = `I16*J16`
- `L16` = `Oferta_Programas!$I$27`
- `M16` = `Oferta_Programas!$J$27`
- `N16` = `I16*Oferta_Programas!$U$27`
- `O16` = `K16*Oferta_Programas!$U$27`
- `Q16` = `K16*P16`
- `R16` = `Q16*Oferta_Programas!$U$27`
- `E17` = `Oferta_Programas!$F$28`
- `F17` = `Mercado_Datos!$E$40`
- `I17` = `F17*H17`
- `K17` = `I17*J17`
- `L17` = `Oferta_Programas!$I$28`
- `M17` = `Oferta_Programas!$J$28`
- `N17` = `I17*Oferta_Programas!$U$28`
- `O17` = `K17*Oferta_Programas!$U$28`
- `Q17` = `K17*P17`
- `R17` = `Q17*Oferta_Programas!$U$28`
- `E18` = `Oferta_Programas!$F$29`
- `F18` = `Mercado_Datos!$E$39`
- `I18` = `F18*H18`
- `K18` = `I18*J18`
- `L18` = `Oferta_Programas!$I$29`
- `M18` = `Oferta_Programas!$J$29`
- `N18` = `I18*Oferta_Programas!$U$29`
- `O18` = `K18*Oferta_Programas!$U$29`
- `Q18` = `K18*P18`
- `R18` = `Q18*Oferta_Programas!$U$29`
- `E19` = `Oferta_Programas!$F$30`
- `F19` = `Mercado_Datos!$E$41`
- `I19` = `F19*H19`
- `K19` = `I19*J19`
- `L19` = `Oferta_Programas!$I$30`
- `M19` = `Oferta_Programas!$J$30`
- `N19` = `I19*Oferta_Programas!$U$30`
- `O19` = `K19*Oferta_Programas!$U$30`
- `Q19` = `K19*P19`
- `R19` = `Q19*Oferta_Programas!$U$30`
- `E20` = `Oferta_Programas!$F$31`
- `F20` = `Mercado_Datos!$E$42`
- `I20` = `F20*H20`
- `K20` = `I20*J20`
- `L20` = `Oferta_Programas!$I$31`
- `M20` = `Oferta_Programas!$J$31`
- `N20` = `I20*Oferta_Programas!$U$31`
- `O20` = `K20*Oferta_Programas!$U$31`
- `Q20` = `K20*P20`
- `R20` = `Q20*Oferta_Programas!$U$31`
- `E21` = `Oferta_Programas!$F$32`
- `F21` = `Mercado_Datos!$E$43`
- `I21` = `F21*H21`
- `K21` = `I21*J21`
- `L21` = `Oferta_Programas!$I$32`
- `M21` = `Oferta_Programas!$J$32`
- `N21` = `I21*Oferta_Programas!$U$32`
- `O21` = `K21*Oferta_Programas!$U$32`
- `Q21` = `K21*P21`
- `R21` = `Q21*Oferta_Programas!$U$32`
- `E22` = `Oferta_Programas!$F$33`
- `F22` = `Mercado_Datos!$E$16`
- `I22` = `F22*H22`
- `K22` = `I22*J22`
- `L22` = `Oferta_Programas!$I$33`
- `M22` = `Oferta_Programas!$J$33`
- `N22` = `I22*Oferta_Programas!$U$33`
- `O22` = `K22*Oferta_Programas!$U$33`
- `Q22` = `K22*P22`
- `R22` = `Q22*Oferta_Programas!$U$33`
- `E23` = `Oferta_Programas!$F$34`
- `F23` = `Mercado_Datos!$E$44`
- `I23` = `F23*H23`
- `J23` = `Mercado_Datos!$E$45/Mercado_Datos!$E$44`
- `K23` = `I23*J23`
- `L23` = `Oferta_Programas!$I$34`
- `M23` = `Oferta_Programas!$J$34`
- `N23` = `I23*Oferta_Programas!$U$34`
- `O23` = `K23*Oferta_Programas!$U$34`
- `Q23` = `K23*P23`

## Hoja «BP>>»

|   | A | B | C | D |
|---|---|---|---|---|
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |
| 4 |  | OFERTA, NÚMEROS Y PLAN DE NEGOCIO >> |  |  |
| 5 |  | Oferta_Programas · UE_Programas · BP · Fin_Supuestos · PyG · Balance · Cash_Flow |  |  |
| 6 |  |  |  |  |
| 7 |  |  |  |  |
| 8 |  |  |  |  |
| 9 |  |  |  |  |
| 10 |  |  |  |  |
| 11 |  | x |  | Fin de página |

## Hoja «Oferta_Programas»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  | Oferta y pricing: catálogo de programas (v2) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  | Precios sin IVA, iguales a los de Saasophy (saasophy.online, consultado el 06/12/2026). Horas, lanzamientos y costes son hipótesis (H) a confirmar con Juan. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Supuestos generales |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  | Coste hora interno de referencia (€/h) |  |  | 35 | Mismo valor que la v1; hoy los fundadores no cobran sueldo |  |  |  |  |  |  |  |  |  |  |
| 12 |  |  |  | Mantenimiento anual (% del precio de la licencia) |  |  | 0.2 | Actualizaciones y soporte desde el año 2. Saasophy no cobra cuotas: es nuestra diferencia (H) |  |  |  |  |  |  |  |  |  |  |
| 13 |  |  |  | Clientes que contratan mantenimiento en el año 2 (%) |  |  | 0.5 | H |  |  |  |  |  |  |  |  |  |  |
| 14 |  |  |  | Clientes que lo renuevan en el año 3 (%) |  |  | 0.7 | H |  |  |  |  |  |  |  |  |  |  |
| 15 |  |  |  | Meses de desarrollo antes de cada lanzamiento |  |  | 2 | Las horas de desarrollo de cada programa se reparten en estos meses |  |  |  |  |  |  |  |  |  |  |
| 16 |  |  |  | Prueba gratuita (días) |  |  | 14 | Como Saasophy: sin tarjeta. Solo informativo, no entra en los cálculos |  |  |  |  |  |  |  |  |  |  |
| 17 |  |  |  | Licencias/mes de un programa medio: meses 1-3 tras el lanzamiento |  |  | 1 | H. Se multiplica por el peso de ventas de cada programa (columna V) |  |  |  |  |  |  |  |  |  |  |
| 18 |  |  |  | Licencias/mes de un programa medio: meses 4-6 |  |  | 1 | H |  |  |  |  |  |  |  |  |  |  |
| 19 |  |  |  | Licencias/mes de un programa medio: desde el mes 7 |  |  | 2 | H |  |  |  |  |  |  |  |  |  |  |
| 20 |  |  |  | Descontar del desarrollo lo ya construido en el repositorio (1 = sí, 0 = no) |  |  | 1 | v4. Con 1, el BP solo cuenta las horas que faltan (columna X). Con 0, vuelve a la v3. |  |  |  |  |  |  |  |  |  |  |
| 21 |  | x |  | Catálogo de programas |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 22 |  |  |  | ID | Sector | Programa | Qué hace | Riesgos y notas | Precio licencia (€) | Mantenimiento anual (€) | Mes de lanzamiento | Horas de desarrollo | Coste de desarrollo imputado (€) | Horas de instalación por licencia | Horas de soporte al mes por cliente activo | Coste variable por licencia instalada (€/mes) | Coste directo licencia año 1 (€) | Margen licencia año 1 (€) |
| 23 |  |  |  | P-01 | Clínicas dentales | Dental | Odontograma, agenda y consentimientos | Datos de salud (historia clínica): categoría especial del RGPD. Falla el filtro F4 de la matriz; análisis legal antes de vender. | 1690 | 338 | 25 | 250 | 8750 | 2 | 0.25 | 0 | 175 | 1515 |
| 24 |  |  |  | P-02 | Fisioterapia | Fisio | Sesiones, bonos y seguimiento de la evolución | Datos de salud (historia clínica): categoría especial del RGPD. Falla el filtro F4 de la matriz; análisis legal antes de vender. | 1290 | 258 | 26 | 160 | 5600 | 1.5 | 0.25 | 0 | 157.5 | 1132.5 |
| 25 |  |  |  | P-03 | Psicología | Psicología | Historia clínica y videoconsulta | Datos de salud (historia clínica): categoría especial del RGPD. Falla el filtro F4 de la matriz; análisis legal antes de vender. La videoconsulta añade coste por uso. | 990 | 198 | 27 | 160 | 5600 | 1.5 | 0.25 | 0 | 157.5 | 832.5 |
| 26 |  |  |  | P-04 | Nutrición | Nutrición | Planes alimentarios y seguimiento de medidas | Datos de salud (historia clínica): categoría especial del RGPD. Falla el filtro F4 de la matriz; análisis legal antes de vender. | 890 | 178 | 28 | 120 | 4200 | 1.5 | 0.25 | 0 | 157.5 | 732.5 |
| 27 |  |  |  | P-05 | Veterinaria | Veterinaria | Fichas de mascotas y registro de vacunas | Emite facturas: como fabricante de software de facturación hay que cumplir Verifactu (declaración responsable). | 1490 | 298 | 24 | 200 | 7000 | 1.5 | 0.25 | 0 | 157.5 | 1332.5 |
| 28 |  |  |  | P-06 | Centros de estética | Estética | Agenda, bonos y caja | Emite facturas: como fabricante de software de facturación hay que cumplir Verifactu (declaración responsable). Reutiliza la base de Peluquería. | 1190 | 238 | 16 | 100 | 3500 | 1.5 | 0.25 | 0 | 157.5 | 1032.5 |
| 29 |  |  |  | P-07 | Peluquerías | Peluquería | Citas, caja y comisiones | Emite facturas: como fabricante de software de facturación hay que cumplir Verifactu (declaración responsable). | 790 | 158 | 15 | 160 | 5600 | 1.5 | 0.25 | 0 | 157.5 | 632.5 |
| 30 |  |  |  | P-08 | Gimnasios y deporte | Fit | Clases, socios y remesas SEPA | Emite facturas: como fabricante de software de facturación hay que cumplir Verifactu (declaración responsable). Remesas SEPA. | 1190 | 238 | 20 | 200 | 7000 | 1.5 | 0.25 | 0 | 157.5 | 1032.5 |
| 31 |  |  |  | P-09 | Talleres de automoción | Taller | Órdenes de trabajo, peritaciones y fotos | Emite facturas: como fabricante de software de facturación hay que cumplir Verifactu (declaración responsable). Reutiliza la base de Gestión. | 1490 | 298 | 13 | 200 | 7000 | 1.5 | 0.25 | 0 | 157.5 | 1332.5 |
| 32 |  |  |  | P-10 | Concesionarios | Concesionario | Puja máxima y margen por vehículo; factura REBU | Emite facturas: como fabricante de software de facturación hay que cumplir Verifactu (declaración responsable). Régimen especial de bienes usados (REBU). | 1490 | 298 | 22 | 180 | 6300 | 1.5 | 0.25 | 0 | 157.5 | 1332.5 |
| 33 |  |  |  | P-11 | Reformas y obras | Reformas | Presupuestos y certificaciones de obra | Encaja con el estudio previo (O-04). Reutiliza la base de Presupuestos. | 990 | 198 | 5 | 120 | 4200 | 1.5 | 0.25 | 0 | 157.5 | 832.5 |
| 34 |  |  |  | P-12 | Alojamientos turísticos | Alojamientos | Parte de viajeros a Interior y check-in online | Integración con el registro de viajeros del Ministerio del Interior. | 790 | 158 | 18 | 160 | 5600 | 1.5 | 0.25 | 0 | 157.5 | 632.5 |
| 35 |  |  |  | P-13 | Empresas y autónomos | Gestión | Facturas, gastos e impuestos | Emite facturas: como fabricante de software de facturación hay que cumplir Verifactu (declaración responsable). Base para los programas sectoriales. | 650 | 130 | 9 | 200 | 7000 | 2 | 0.25 | 0 | 175 | 475 |
| 36 |  |  |  | P-14 | Empresas y autónomos | Facturas | Lectura de facturas con IA y envío a Holded | Depende de la API de Holded. Coste de IA por factura leída. | 450 | 90 | 7 | 100 | 3500 | 1 | 0.25 | 3 | 176 | 274 |
| 37 |  |  |  | P-15 | Empresas y autónomos | Presupuestos | Presupuestos rápidos | Programa más sencillo: primer lanzamiento. | 350 | 70 | 3 | 80 | 2800 | 1 | 0.25 | 0 | 140 | 210 |
| 38 |  |  |  | P-16 | Complemento con IA | Recepcionista | Atiende el teléfono del negocio | Coste por uso continuo (número + minutos de voz IA) con pago único: pierde dinero si el cliente no paga mantenimiento. | 690 | 138 | 11 | 120 | 4200 | 2 | 0.25 | 25 | 475 | 215 |
| 39 |  |  |  | Total | 12 de 16 programas se lanzan dentro del BP |  |  |  |  |  |  | 2510 | 87850 |  |  |  |  |  |
| 40 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 41 |  |  |  | Lectura: el coste no está en vender cada licencia (margen alto) sino en desarrollar 16 programas. Compara el total de horas de desarrollo con la capacidad de Juan en BP. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 42 |  |  |  | Recepcionista y Facturas tienen coste por uso: con pago único, cada cliente sin mantenimiento resta margen todos los meses. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 43 |  |  |  | v4: los ocho programas de centros (P-01 a P-08) son un solo programa con un perfil por sector y está casi hecho; Taller y Reformas, a medias. Las horas de la columna L suponían empezar de cero. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 44 |  | x |  | Condiciones de venta (iguales para todos los programas) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 45 |  |  |  | Licencia |  | Pago único por programa, sin cuotas obligatorias. Pago con tarjeta (Stripe) o transferencia, factura con IVA desglosado. |  |  |  |  |  |  |  |  |  |  |  |  |
| 46 |  |  |  | Incluye |  | Instalación en Windows y Mac, datos en el ordenador del cliente, 12 meses de actualizaciones y soporte. |  |  |  |  |  |  |  |  |  |  |  |  |
| 47 |  |  |  | Mantenimiento |  | Opcional desde el año 2: % del precio indicado arriba, pago anual. Sin mantenimiento el programa sigue funcionando sin actualizaciones. |  |  |  |  |  |  |  |  |  |  |  |  |
| 48 |  |  |  | Prueba |  | 14 días gratis sin tarjeta. |  |  |  |  |  |  |  |  |  |  |  |  |
| 49 |  |  |  | Cumplimiento |  | Programas que facturan: adaptados a Verifactu. Programas de salud: no se venden sin análisis RGPD previo. |  |  |  |  |  |  |  |  |  |  |  |  |
| 50 |  |  |  | Facturación |  | Precios sin IVA (21%). |  |  |  |  |  |  |  |  |  |  |  |  |
| 51 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 52 |  | x |  | Fin de página |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

_Se muestran 52 de 52 filas y 18 de 24 columnas._

**Fórmulas** (148, se muestran 120)

- `J23` = `I23*$G$12`
- `M23` = `L23*$G$11`
- `Q23` = `N23*$G$11+O23*$G$11*12+P23*12`
- `R23` = `I23-Q23`
- `S23` = `IF(I23=0,0,R23/I23)`
- `T23` = `IF(R23<=0,"No recupera",M23/R23)`
- `U23` = `I23+J23*$G$13+J23*$G$13*$G$14`
- `W23` = `32/35`
- `X23` = `L23*(1-W23*$G$20)`
- `J24` = `I24*$G$12`
- `M24` = `L24*$G$11`
- `Q24` = `N24*$G$11+O24*$G$11*12+P24*12`
- `R24` = `I24-Q24`
- `S24` = `IF(I24=0,0,R24/I24)`
- `T24` = `IF(R24<=0,"No recupera",M24/R24)`
- `U24` = `I24+J24*$G$13+J24*$G$13*$G$14`
- `W24` = `31/34`
- `X24` = `L24*(1-W24*$G$20)`
- `J25` = `I25*$G$12`
- `M25` = `L25*$G$11`
- `Q25` = `N25*$G$11+O25*$G$11*12+P25*12`
- `R25` = `I25-Q25`
- `S25` = `IF(I25=0,0,R25/I25)`
- `T25` = `IF(R25<=0,"No recupera",M25/R25)`
- `U25` = `I25+J25*$G$13+J25*$G$13*$G$14`
- `W25` = `30/33`
- `X25` = `L25*(1-W25*$G$20)`
- `J26` = `I26*$G$12`
- `M26` = `L26*$G$11`
- `Q26` = `N26*$G$11+O26*$G$11*12+P26*12`
- `R26` = `I26-Q26`
- `S26` = `IF(I26=0,0,R26/I26)`
- `T26` = `IF(R26<=0,"No recupera",M26/R26)`
- `U26` = `I26+J26*$G$13+J26*$G$13*$G$14`
- `W26` = `29/32`
- `X26` = `L26*(1-W26*$G$20)`
- `J27` = `I27*$G$12`
- `M27` = `L27*$G$11`
- `Q27` = `N27*$G$11+O27*$G$11*12+P27*12`
- `R27` = `I27-Q27`
- `S27` = `IF(I27=0,0,R27/I27)`
- `T27` = `IF(R27<=0,"No recupera",M27/R27)`
- `U27` = `I27+J27*$G$13+J27*$G$13*$G$14`
- `W27` = `29/32`
- `X27` = `L27*(1-W27*$G$20)`
- `J28` = `I28*$G$12`
- `M28` = `L28*$G$11`
- `Q28` = `N28*$G$11+O28*$G$11*12+P28*12`
- `R28` = `I28-Q28`
- `S28` = `IF(I28=0,0,R28/I28)`
- `T28` = `IF(R28<=0,"No recupera",M28/R28)`
- `U28` = `I28+J28*$G$13+J28*$G$13*$G$14`
- `W28` = `31/34`
- `X28` = `L28*(1-W28*$G$20)`
- `J29` = `I29*$G$12`
- `M29` = `L29*$G$11`
- `Q29` = `N29*$G$11+O29*$G$11*12+P29*12`
- `R29` = `I29-Q29`
- `S29` = `IF(I29=0,0,R29/I29)`
- `T29` = `IF(R29<=0,"No recupera",M29/R29)`
- `U29` = `I29+J29*$G$13+J29*$G$13*$G$14`
- `W29` = `31/34`
- `X29` = `L29*(1-W29*$G$20)`
- `J30` = `I30*$G$12`
- `M30` = `L30*$G$11`
- `Q30` = `N30*$G$11+O30*$G$11*12+P30*12`
- `R30` = `I30-Q30`
- `S30` = `IF(I30=0,0,R30/I30)`
- `T30` = `IF(R30<=0,"No recupera",M30/R30)`
- `U30` = `I30+J30*$G$13+J30*$G$13*$G$14`
- `W30` = `29/33`
- `X30` = `L30*(1-W30*$G$20)`
- `J31` = `I31*$G$12`
- `M31` = `L31*$G$11`
- `Q31` = `N31*$G$11+O31*$G$11*12+P31*12`
- `R31` = `I31-Q31`
- `S31` = `IF(I31=0,0,R31/I31)`
- `T31` = `IF(R31<=0,"No recupera",M31/R31)`
- `U31` = `I31+J31*$G$13+J31*$G$13*$G$14`
- `W31` = `14/21`
- `X31` = `L31*(1-W31*$G$20)`
- `J32` = `I32*$G$12`
- `M32` = `L32*$G$11`
- `Q32` = `N32*$G$11+O32*$G$11*12+P32*12`
- `R32` = `I32-Q32`
- `S32` = `IF(I32=0,0,R32/I32)`
- `T32` = `IF(R32<=0,"No recupera",M32/R32)`
- `U32` = `I32+J32*$G$13+J32*$G$13*$G$14`
- `W32` = `0/6`
- `X32` = `L32*(1-W32*$G$20)`
- `J33` = `I33*$G$12`
- `M33` = `L33*$G$11`
- `Q33` = `N33*$G$11+O33*$G$11*12+P33*12`
- `R33` = `I33-Q33`
- `S33` = `IF(I33=0,0,R33/I33)`
- `T33` = `IF(R33<=0,"No recupera",M33/R33)`
- `U33` = `I33+J33*$G$13+J33*$G$13*$G$14`
- `W33` = `12/20`
- `X33` = `L33*(1-W33*$G$20)`
- `J34` = `I34*$G$12`
- `M34` = `L34*$G$11`
- `Q34` = `N34*$G$11+O34*$G$11*12+P34*12`
- `R34` = `I34-Q34`
- `S34` = `IF(I34=0,0,R34/I34)`
- `T34` = `IF(R34<=0,"No recupera",M34/R34)`
- `U34` = `I34+J34*$G$13+J34*$G$13*$G$14`
- `W34` = `6/21`
- `X34` = `L34*(1-W34*$G$20)`
- `J35` = `I35*$G$12`
- `M35` = `L35*$G$11`
- `Q35` = `N35*$G$11+O35*$G$11*12+P35*12`
- `R35` = `I35-Q35`
- `S35` = `IF(I35=0,0,R35/I35)`
- `T35` = `IF(R35<=0,"No recupera",M35/R35)`
- `U35` = `I35+J35*$G$13+J35*$G$13*$G$14`
- `W35` = `0/5`
- `X35` = `L35*(1-W35*$G$20)`
- `J36` = `I36*$G$12`
- `M36` = `L36*$G$11`
- `Q36` = `N36*$G$11+O36*$G$11*12+P36*12`

## Hoja «UE_Programas»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  | Unit economics por programa (v2) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  | Cuentas por licencia vendida. Horas comerciales, marketing y precios de la competencia son hipótesis (H) o datos por rellenar. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Supuestos |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  | Coste hora interno (€/h) |  |  | 35 |  |  |  |  |  |  |  |  |  |  |  |
| 12 |  |  |  | Contratan mantenimiento año 2 (%) |  |  | 0.5 |  |  |  |  |  |  |  |  |  |  |  |
| 13 |  |  |  | Renuevan año 3 (%) |  |  | 0.7 |  |  |  |  |  |  |  |  |  |  |  |
| 14 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 15 |  | x |  | Cuentas por licencia y programa |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 16 |  |  |  | ID | Programa | Precio licencia (€) | Mantenimiento anual (€) | Margen licencia año 1 (€) | Horas comerciales por licencia | Marketing por licencia (€) | CAC (€) | Margen de mantenimiento al año (€) | Coste variable años 2-3 (€) | LTV a 3 años (€) | LTV / CAC (x) | Precio anual de un SaaS de la competencia (€) | Ahorro del cliente a 3 años vs SaaS (€) | Licencias para recuperar el desarrollo |
| 17 |  |  |  | P-01 | Dental | 1690 | 338 | 1515 | 3 | 40 | 145 | 233 | 0 | 1713.05 | 11.81 | 900 | 722.7 | 5.78 |
| 18 |  |  |  | P-02 | Fisio | 1290 | 258 | 1132.5 | 3 | 40 | 145 | 153 | 0 | 1262.55 | 8.71 | 348 | -465.3 | 4.94 |
| 19 |  |  |  | P-03 | Psicología | 990 | 198 | 832.5 | 3 | 40 | 145 | 93 | 0 | 911.55 | 6.29 | 348 | -114.3 | 6.73 |
| 20 |  |  |  | P-04 | Nutrición | 890 | 178 | 732.5 | 3 | 40 | 145 | 73 | 0 | 794.55 | 5.48 | 348 | 2.7 | 5.73 |
| 21 |  |  |  | P-05 | Veterinaria | 1490 | 298 | 1332.5 | 3 | 40 | 145 | 193 | 0 | 1496.55 | 10.32 | 492 | -267.3 | 5.25 |
| 22 |  |  |  | P-06 | Estética | 1190 | 238 | 1032.5 | 3 | 40 | 145 | 133 | 0 | 1145.55 | 7.9 | 419.88 | -132.66 | 3.39 |
| 23 |  |  |  | P-07 | Peluquería | 790 | 158 | 632.5 | 3 | 40 | 145 | 53 | 0 | 677.55 | 4.67 | 419.88 | 335.34 | 8.85 |
| 24 |  |  |  | P-08 | Fit | 1190 | 238 | 1032.5 | 3 | 40 | 145 | 133 | 0 | 1145.55 | 7.9 | 2388 | 5771.7 | 6.78 |
| 25 |  |  |  | P-09 | Taller | 1490 | 298 | 1332.5 | 3 | 40 | 145 | 193 | 0 | 1496.55 | 10.32 | 228 | -1059.3 | 5.25 |
| 26 |  |  |  | P-10 | Concesionario | 1490 | 298 | 1332.5 | 3 | 40 | 145 | 193 | 0 | 1496.55 | 10.32 |  | =IF(P26="","",3*P26-(F26+G26*$G$12+G26*$G$12*$G$13)) | 4.73 |
| 27 |  |  |  | P-11 | Reformas | 990 | 198 | 832.5 | 3 | 40 | 145 | 93 | 0 | 911.55 | 6.29 |  | =IF(P27="","",3*P27-(F27+G27*$G$12+G27*$G$12*$G$13)) | 5.05 |
| 28 |  |  |  | P-12 | Alojamientos | 790 | 158 | 632.5 | 3 | 40 | 145 | 53 | 0 | 677.55 | 4.67 | 47.4 | -782.1 | 8.85 |
| 29 |  |  |  | P-13 | Gestión | 650 | 130 | 475 | 3 | 40 | 145 | 25 | 0 | 496.25 | 3.42 | 180 | -220.5 | 14.74 |
| 30 |  |  |  | P-14 | Facturas | 450 | 90 | 274 | 3 | 40 | 145 | -15 | 72 | 189.25 | 1.31 |  | =IF(P30="","",3*P30-(F30+G30*$G$12+G30*$G$12*$G$13)) | 12.77 |
| 31 |  |  |  | P-15 | Presupuestos | 350 | 70 | 210 | 3 | 40 | 145 | -35 | 0 | 180.25 | 1.24 |  | =IF(P31="","",3*P31-(F31+G31*$G$12+G31*$G$12*$G$13)) | 13.33 |
| 32 |  |  |  | P-16 | Recepcionista | 690 | 138 | 215 | 3 | 40 | 145 | 33 | 600 | -356.95 | -2.46 |  | =IF(P32="","",3*P32-(F32+G32*$G$12+G32*$G$12*$G$13)) | 19.53 |
| 33 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 34 |  |  |  | Reglas de lectura: LTV / CAC > 3x compensa el esfuerzo comercial. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 35 |  |  |  | Con licencias de 350-1.690 € no caben muchas horas de venta por cliente: la venta tiene que ser casi sola (web + prueba gratis), como hace Saasophy. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 36 |  |  |  | El argumento contra el SaaS de la competencia es el ahorro a 3 años (columna Q): se calcula cuando se rellene la columna P. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 37 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 38 |  | x |  | Fin de página |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

_Se muestran 38 de 38 filas y 18 de 19 columnas._

**Fórmulas** (222, se muestran 120)

- `G11` = `Oferta_Programas!G11`
- `G12` = `Oferta_Programas!G13`
- `G13` = `Oferta_Programas!G14`
- `D17` = `Oferta_Programas!$D$23`
- `E17` = `Oferta_Programas!$F$23`
- `F17` = `Oferta_Programas!$I$23`
- `G17` = `Oferta_Programas!$J$23`
- `H17` = `Oferta_Programas!$R$23`
- `K17` = `I17*$G$11+J17`
- `L17` = `G17-Oferta_Programas!$O$23*$G$11*12`
- `M17` = `Oferta_Programas!$P$23*12*2`
- `N17` = `H17+L17*$G$12+L17*$G$12*$G$13-M17`
- `O17` = `IF(K17=0,0,N17/K17)`
- `P17` = `Mercado_Datos!$E$64*12`
- `Q17` = `IF(P17="","",3*P17-(F17+G17*$G$12+G17*$G$12*$G$13))`
- `R17` = `Oferta_Programas!$T$23`
- `S17` = `IF(O17>=3,"Compensa el esfuerzo comercial",IF(O17>=1,"Justo: bajar CAC o subir precio","No compensa"))`
- `D18` = `Oferta_Programas!$D$24`
- `E18` = `Oferta_Programas!$F$24`
- `F18` = `Oferta_Programas!$I$24`
- `G18` = `Oferta_Programas!$J$24`
- `H18` = `Oferta_Programas!$R$24`
- `K18` = `I18*$G$11+J18`
- `L18` = `G18-Oferta_Programas!$O$24*$G$11*12`
- `M18` = `Oferta_Programas!$P$24*12*2`
- `N18` = `H18+L18*$G$12+L18*$G$12*$G$13-M18`
- `O18` = `IF(K18=0,0,N18/K18)`
- `P18` = `Mercado_Datos!$E$65*12`
- `Q18` = `IF(P18="","",3*P18-(F18+G18*$G$12+G18*$G$12*$G$13))`
- `R18` = `Oferta_Programas!$T$24`
- `S18` = `IF(O18>=3,"Compensa el esfuerzo comercial",IF(O18>=1,"Justo: bajar CAC o subir precio","No compensa"))`
- `D19` = `Oferta_Programas!$D$25`
- `E19` = `Oferta_Programas!$F$25`
- `F19` = `Oferta_Programas!$I$25`
- `G19` = `Oferta_Programas!$J$25`
- `H19` = `Oferta_Programas!$R$25`
- `K19` = `I19*$G$11+J19`
- `L19` = `G19-Oferta_Programas!$O$25*$G$11*12`
- `M19` = `Oferta_Programas!$P$25*12*2`
- `N19` = `H19+L19*$G$12+L19*$G$12*$G$13-M19`
- `O19` = `IF(K19=0,0,N19/K19)`
- `P19` = `Mercado_Datos!$E$65*12`
- `Q19` = `IF(P19="","",3*P19-(F19+G19*$G$12+G19*$G$12*$G$13))`
- `R19` = `Oferta_Programas!$T$25`
- `S19` = `IF(O19>=3,"Compensa el esfuerzo comercial",IF(O19>=1,"Justo: bajar CAC o subir precio","No compensa"))`
- `D20` = `Oferta_Programas!$D$26`
- `E20` = `Oferta_Programas!$F$26`
- `F20` = `Oferta_Programas!$I$26`
- `G20` = `Oferta_Programas!$J$26`
- `H20` = `Oferta_Programas!$R$26`
- `K20` = `I20*$G$11+J20`
- `L20` = `G20-Oferta_Programas!$O$26*$G$11*12`
- `M20` = `Oferta_Programas!$P$26*12*2`
- `N20` = `H20+L20*$G$12+L20*$G$12*$G$13-M20`
- `O20` = `IF(K20=0,0,N20/K20)`
- `P20` = `Mercado_Datos!$E$65*12`
- `Q20` = `IF(P20="","",3*P20-(F20+G20*$G$12+G20*$G$12*$G$13))`
- `R20` = `Oferta_Programas!$T$26`
- `S20` = `IF(O20>=3,"Compensa el esfuerzo comercial",IF(O20>=1,"Justo: bajar CAC o subir precio","No compensa"))`
- `D21` = `Oferta_Programas!$D$27`
- `E21` = `Oferta_Programas!$F$27`
- `F21` = `Oferta_Programas!$I$27`
- `G21` = `Oferta_Programas!$J$27`
- `H21` = `Oferta_Programas!$R$27`
- `K21` = `I21*$G$11+J21`
- `L21` = `G21-Oferta_Programas!$O$27*$G$11*12`
- `M21` = `Oferta_Programas!$P$27*12*2`
- `N21` = `H21+L21*$G$12+L21*$G$12*$G$13-M21`
- `O21` = `IF(K21=0,0,N21/K21)`
- `P21` = `Mercado_Datos!$E$69*12`
- `Q21` = `IF(P21="","",3*P21-(F21+G21*$G$12+G21*$G$12*$G$13))`
- `R21` = `Oferta_Programas!$T$27`
- `S21` = `IF(O21>=3,"Compensa el esfuerzo comercial",IF(O21>=1,"Justo: bajar CAC o subir precio","No compensa"))`
- `D22` = `Oferta_Programas!$D$28`
- `E22` = `Oferta_Programas!$F$28`
- `F22` = `Oferta_Programas!$I$28`
- `G22` = `Oferta_Programas!$J$28`
- `H22` = `Oferta_Programas!$R$28`
- `K22` = `I22*$G$11+J22`
- `L22` = `G22-Oferta_Programas!$O$28*$G$11*12`
- `M22` = `Oferta_Programas!$P$28*12*2`
- `N22` = `H22+L22*$G$12+L22*$G$12*$G$13-M22`
- `O22` = `IF(K22=0,0,N22/K22)`
- `P22` = `Mercado_Datos!$E$66*12`
- `Q22` = `IF(P22="","",3*P22-(F22+G22*$G$12+G22*$G$12*$G$13))`
- `R22` = `Oferta_Programas!$T$28`
- `S22` = `IF(O22>=3,"Compensa el esfuerzo comercial",IF(O22>=1,"Justo: bajar CAC o subir precio","No compensa"))`
- `D23` = `Oferta_Programas!$D$29`
- `E23` = `Oferta_Programas!$F$29`
- `F23` = `Oferta_Programas!$I$29`
- `G23` = `Oferta_Programas!$J$29`
- `H23` = `Oferta_Programas!$R$29`
- `K23` = `I23*$G$11+J23`
- `L23` = `G23-Oferta_Programas!$O$29*$G$11*12`
- `M23` = `Oferta_Programas!$P$29*12*2`
- `N23` = `H23+L23*$G$12+L23*$G$12*$G$13-M23`
- `O23` = `IF(K23=0,0,N23/K23)`
- `P23` = `Mercado_Datos!$E$66*12`
- `Q23` = `IF(P23="","",3*P23-(F23+G23*$G$12+G23*$G$12*$G$13))`
- `R23` = `Oferta_Programas!$T$29`
- `S23` = `IF(O23>=3,"Compensa el esfuerzo comercial",IF(O23>=1,"Justo: bajar CAC o subir precio","No compensa"))`
- `D24` = `Oferta_Programas!$D$30`
- `E24` = `Oferta_Programas!$F$30`
- `F24` = `Oferta_Programas!$I$30`
- `G24` = `Oferta_Programas!$J$30`
- `H24` = `Oferta_Programas!$R$30`
- `K24` = `I24*$G$11+J24`
- `L24` = `G24-Oferta_Programas!$O$30*$G$11*12`
- `M24` = `Oferta_Programas!$P$30*12*2`
- `N24` = `H24+L24*$G$12+L24*$G$12*$G$13-M24`
- `O24` = `IF(K24=0,0,N24/K24)`
- `P24` = `Mercado_Datos!$E$70*12`
- `Q24` = `IF(P24="","",3*P24-(F24+G24*$G$12+G24*$G$12*$G$13))`
- `R24` = `Oferta_Programas!$T$30`
- `S24` = `IF(O24>=3,"Compensa el esfuerzo comercial",IF(O24>=1,"Justo: bajar CAC o subir precio","No compensa"))`
- `D25` = `Oferta_Programas!$D$31`
- `E25` = `Oferta_Programas!$F$31`
- `F25` = `Oferta_Programas!$I$31`
- `G25` = `Oferta_Programas!$J$31`
- `H25` = `Oferta_Programas!$R$31`

## Hoja «BP»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  | Plan de negocio: 24 meses (mes 1 = enero 2027) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  | Antes de impuestos. La licencia se cobra en el mes de venta; el mantenimiento se cobra al renovar (año 2). Licencias en unidades equivalentes (admite decimales por escenario). |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Supuestos y resumen |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  | Escenario activo (1 conservador, 2 base, 3 optimista) |  | 2 | Base |  |  |  | Resumen |  |  | Año 1 | Año 2 |  |  |  |
| 12 |  |  |  | Multiplicador de clientes nuevos: conservador |  | 0.5 |  |  |  |  | Ingresos totales (€) |  |  | 21480 | 143598 |  |  |  |
| 13 |  |  |  | Multiplicador de clientes nuevos: base |  | 1 |  |  |  |  | ARR al cierre (MRR × 12, €) |  |  | 0 | 5364 |  |  |  |
| 14 |  |  |  | Multiplicador de clientes nuevos: optimista |  | 1.5 |  |  |  |  | EBITDA de caja (€) |  |  | 13109.8 | 124454 |  |  |  |
| 15 |  |  |  | Multiplicador activo |  | 1 |  |  |  |  | Caja al cierre (€) |  |  | 17109.8 | 141564 |  |  |  |
| 16 |  |  |  | Capital inicial (€) |  | 4000 |  |  |  |  | Clientes activos al cierre |  |  | 36 | 193 |  |  |  |
| 17 |  |  |  | Clientes que contratan mantenimiento en el año 2 (%) |  | 0.5 |  |  |  |  | Clientes nuevos |  |  | 36 | 175 |  |  |  |
| 18 |  |  |  | Capacidad de Juan (h/mes) |  | 86 |  |  |  |  | Utilización máxima de Juan (%) |  |  | 1.24 | 1.76 |  |  |  |
| 19 |  |  |  | Capacidad comercial de Álvaro (h/mes) |  | 140 |  |  |  |  | Meses en que Juan excede su capacidad |  |  | 2 | 6 |  |  |  |
| 20 |  |  |  | Comisión de cobro (% de ingresos) |  | 0.015 |  |  |  |  | Horas subcontratadas |  |  | 40.25 | 163.9 |  |  |  |
| 21 |  |  |  | Meses de desarrollo antes de cada lanzamiento |  | 2 |  |  |  |  | Coste de subcontratación (€) |  |  | 1610 | 6555.92 |  |  |  |
| 22 |  |  |  | Coste hora de desarrollo subcontratado (€/h), para horas que superan la capacidad de Juan |  | 40 |  |  |  |  | Caja mínima en 24 meses (€) |  |  | 2589.5 |  |  |  |  |
| 23 |  |  |  | Coste hora interno (€/h, solo para imputar tiempo) |  | 35 |  |  |  |  | Sin sueldos ni impuestos: el EBITDA es lo disponible para pagarlos. El límite es la capacidad de Juan (subcontratación ya incluida como coste). |  |  |  |  |  |  |  |
| 24 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 25 |  | x |  | Costes fijos mensuales (€) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 26 |  |  |  | Dominio, web y correo |  | 15 |  |  |  |  |  |  |  |  |  |  |  |  |
| 27 |  |  |  | Software y suscripciones (desarrollo, IA, CRM, firma de código, servidor de licencias) |  | 180 |  |  |  |  |  |  |  |  |  |  |  |  |
| 28 |  |  |  | Seguro de responsabilidad civil profesional |  | 40 |  |  |  |  |  |  |  |  |  |  |  |  |
| 29 |  |  |  | Gestoría y gastos societarios |  | 90 |  |  |  |  |  |  |  |  |  |  |  |  |
| 30 |  |  |  | Marketing y prospección |  | 150 |  |  |  |  |  |  |  |  |  |  |  |  |
| 31 |  |  |  | Otros |  | 50 |  |  |  |  |  |  |  |  |  |  |  |  |
| 32 |  |  |  | Total costes fijos mensuales |  | 525 |  |  |  |  |  |  |  |  |  |  |  |  |
| 33 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 34 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 35 |  | x |  | Proyección mensual |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 36 |  |  |  | Mes |  | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
| 37 |  |  |  | Periodo |  | ene-27 | feb-27 | mar-27 | abr-27 | may-27 | jun-27 | jul-27 | ago-27 | sep-27 | oct-27 | nov-27 | dic-27 | ene-28 |
| 38 |  |  |  | Año |  | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 |
| 39 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 40 |  | x |  | Licencias nuevas por programa: base (unidades) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 41 |  |  |  |  | P-01 Dental | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 42 |  |  |  |  | P-02 Fisio | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 43 |  |  |  |  | P-03 Psicología | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 44 |  |  |  |  | P-04 Nutrición | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 45 |  |  |  |  | P-05 Veterinaria | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 46 |  |  |  |  | P-06 Estética | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 47 |  |  |  |  | P-07 Peluquería | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 48 |  |  |  |  | P-08 Fit | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 49 |  |  |  |  | P-09 Taller | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| 50 |  |  |  |  | P-10 Concesionario | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 51 |  |  |  |  | P-11 Reformas | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 2 |
| 52 |  |  |  |  | P-12 Alojamientos | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 53 |  |  |  |  | P-13 Gestión | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| 54 |  |  |  |  | P-14 Facturas | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 2 |
| 55 |  |  |  |  | P-15 Presupuestos | 0 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 2 | 2 | 2 |
| 56 |  |  |  |  | P-16 Recepcionista | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 |
| 57 |  |  |  |  | Total licencias base | 0 | 0 | 1 | 1 | 2 | 2 | 3 | 3 | 5 | 5 | 7 | 7 | 9 |
| 58 |  | x |  | Desarrollo: horas de Juan por programa |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 59 |  |  |  |  | P-01 Dental | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 60 |  |  |  |  | P-02 Fisio | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

_Se muestran 60 de 340 filas y 18 de 32 columnas._

**Fórmulas** (4968, se muestran 120)

- `G11` = `CHOOSE(F11,"Conservador","Base","Optimista")`
- `N12` = `AD85`
- `O12` = `AE85`
- `N13` = `AD86*12`
- `O13` = `AE86*12`
- `N14` = `AD95`
- `O14` = `AE95`
- `F15` = `CHOOSE(F11,F12,F13,F14)`
- `N15` = `AD96`
- `O15` = `AE96`
- `N16` = `AD82`
- `O16` = `AE82`
- `F17` = `Oferta_Programas!G13`
- `N17` = `AD81`
- `O17` = `AE81`
- `N18` = `AD100`
- `O18` = `AE100`
- `N19` = `AD101`
- `O19` = `AE101`
- `N20` = `AD90`
- `O20` = `AE90`
- `F21` = `Oferta_Programas!G15`
- `N21` = `AD91`
- `O21` = `AE91`
- `N22` = `MIN(F96:AC96)`
- `F23` = `Oferta_Programas!G11`
- `F32` = `SUM(F26:F31)`
- `F38` = `IF(F36<=12,1,2)`
- `G38` = `IF(G36<=12,1,2)`
- `H38` = `IF(H36<=12,1,2)`
- `I38` = `IF(I36<=12,1,2)`
- `J38` = `IF(J36<=12,1,2)`
- `K38` = `IF(K36<=12,1,2)`
- `L38` = `IF(L36<=12,1,2)`
- `M38` = `IF(M36<=12,1,2)`
- `N38` = `IF(N36<=12,1,2)`
- `O38` = `IF(O36<=12,1,2)`
- `P38` = `IF(P36<=12,1,2)`
- `Q38` = `IF(Q36<=12,1,2)`
- `R38` = `IF(R36<=12,1,2)`
- `S38` = `IF(S36<=12,1,2)`
- `T38` = `IF(T36<=12,1,2)`
- `U38` = `IF(U36<=12,1,2)`
- `V38` = `IF(V36<=12,1,2)`
- `W38` = `IF(W36<=12,1,2)`
- `X38` = `IF(X36<=12,1,2)`
- `Y38` = `IF(Y36<=12,1,2)`
- `Z38` = `IF(Z36<=12,1,2)`
- `AA38` = `IF(AA36<=12,1,2)`
- `AB38` = `IF(AB36<=12,1,2)`
- `AC38` = `IF(AC36<=12,1,2)`
- `E41` = `Oferta_Programas!$D$23&" "&Oferta_Programas!$F$23`
- `F41` = `IF(F$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(F$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(F$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `G41` = `IF(G$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(G$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(G$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `H41` = `IF(H$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(H$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(H$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `I41` = `IF(I$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(I$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(I$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `J41` = `IF(J$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(J$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(J$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `K41` = `IF(K$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(K$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(K$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `L41` = `IF(L$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(L$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(L$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `M41` = `IF(M$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(M$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(M$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `N41` = `IF(N$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(N$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(N$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `O41` = `IF(O$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(O$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(O$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `P41` = `IF(P$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(P$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(P$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `Q41` = `IF(Q$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(Q$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(Q$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `R41` = `IF(R$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(R$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(R$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `S41` = `IF(S$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(S$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(S$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `T41` = `IF(T$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(T$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(T$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `U41` = `IF(U$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(U$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(U$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `V41` = `IF(V$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(V$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(V$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `W41` = `IF(W$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(W$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(W$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `X41` = `IF(X$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(X$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(X$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `Y41` = `IF(Y$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(Y$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(Y$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `Z41` = `IF(Z$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(Z$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(Z$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `AA41` = `IF(AA$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(AA$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(AA$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `AB41` = `IF(AB$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(AB$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(AB$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `AC41` = `IF(AC$36<Oferta_Programas!$K$23,0,Oferta_Programas!$V$23*IF(AC$36-Oferta_Programas!$K$23<3,Oferta_Programas!$G$17,IF(AC$36-Oferta_Programas!$K$23<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `E42` = `Oferta_Programas!$D$24&" "&Oferta_Programas!$F$24`
- `F42` = `IF(F$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(F$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(F$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `G42` = `IF(G$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(G$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(G$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `H42` = `IF(H$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(H$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(H$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `I42` = `IF(I$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(I$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(I$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `J42` = `IF(J$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(J$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(J$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `K42` = `IF(K$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(K$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(K$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `L42` = `IF(L$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(L$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(L$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `M42` = `IF(M$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(M$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(M$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `N42` = `IF(N$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(N$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(N$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `O42` = `IF(O$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(O$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(O$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `P42` = `IF(P$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(P$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(P$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `Q42` = `IF(Q$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(Q$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(Q$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `R42` = `IF(R$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(R$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(R$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `S42` = `IF(S$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(S$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(S$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `T42` = `IF(T$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(T$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(T$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `U42` = `IF(U$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(U$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(U$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `V42` = `IF(V$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(V$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(V$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `W42` = `IF(W$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(W$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(W$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `X42` = `IF(X$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(X$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(X$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `Y42` = `IF(Y$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(Y$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(Y$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `Z42` = `IF(Z$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(Z$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(Z$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `AA42` = `IF(AA$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(AA$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(AA$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `AB42` = `IF(AB$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(AB$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(AB$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `AC42` = `IF(AC$36<Oferta_Programas!$K$24,0,Oferta_Programas!$V$24*IF(AC$36-Oferta_Programas!$K$24<3,Oferta_Programas!$G$17,IF(AC$36-Oferta_Programas!$K$24<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `E43` = `Oferta_Programas!$D$25&" "&Oferta_Programas!$F$25`
- `F43` = `IF(F$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(F$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(F$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `G43` = `IF(G$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(G$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(G$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `H43` = `IF(H$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(H$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(H$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `I43` = `IF(I$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(I$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(I$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `J43` = `IF(J$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(J$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(J$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `K43` = `IF(K$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(K$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(K$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `L43` = `IF(L$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(L$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(L$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `M43` = `IF(M$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(M$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(M$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `N43` = `IF(N$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(N$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(N$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `O43` = `IF(O$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(O$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(O$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `P43` = `IF(P$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(P$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(P$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `Q43` = `IF(Q$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(Q$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(Q$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `R43` = `IF(R$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(R$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(R$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `S43` = `IF(S$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(S$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(S$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `T43` = `IF(T$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(T$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(T$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `U43` = `IF(U$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(U$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(U$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `V43` = `IF(V$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(V$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(V$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`
- `W43` = `IF(W$36<Oferta_Programas!$K$25,0,Oferta_Programas!$V$25*IF(W$36-Oferta_Programas!$K$25<3,Oferta_Programas!$G$17,IF(W$36-Oferta_Programas!$K$25<6,Oferta_Programas!$G$18,Oferta_Programas!$G$19)))`

## Hoja «Fin_Supuestos»

|   | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |
| 4 |  | Supuestos financieros e Impuesto sobre Sociedades |  |  |  |  |  |  |
| 5 |  | Inputs en azul. Lo que viene del BP en verde. Precios y costes del BP sin IVA. |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Supuestos financieros |  |  |  |  |
| 11 |  |  |  | IVA general |  | 0.21 |  | Tipo general |
| 12 |  |  |  | % de gastos con IVA soportado deducible |  | 0.85 |  | Seguros y comisiones bancarias no llevan IVA |
| 13 |  |  |  | % de la facturación que se cobra el mes siguiente |  | 0.1 |  | Licencias: tarjeta (Stripe) al comprar; ~10% por transferencia que entra el mes siguiente (H) |
| 14 |  |  |  | % de las compras que se pagan el mes siguiente |  | 0.3 |  | Resto con tarjeta en el mes |
| 15 |  |  |  | Capital social aportado en el mes 1 (€) |  | 4000 |  | Capital inicial del BP |
| 16 |  |  |  | Gastos de constitución en el mes 1 (€) |  | 600 |  | Notaría, registro, alta (supuesto) |
| 17 |  |  |  | Inversión inicial en equipos y licencias en el mes 1 (€) |  | 1500 |  | Supuesto |
| 18 |  |  |  | Vida útil del inmovilizado (meses) |  | 48 |  | Amortización lineal |
| 19 |  |  |  | Retribución de los fundadores (coste total, €/mes) |  |  |  | El BP no incluye sueldos. Prueba aquí cuánto aguanta la empresa |
| 20 |  |  |  | Mes de inicio de la retribución |  | 13 |  |  |
| 21 |  |  |  | Préstamo: importe (€) |  | 0 |  | Sin deuda en el caso base |
| 22 |  |  |  | Préstamo: mes de disposición |  | 1 |  |  |
| 23 |  |  |  | Préstamo: plazo de amortización (meses) |  | 36 |  | Amortización lineal de principal |
| 24 |  |  |  | Préstamo: tipo de interés anual |  | 0.06 |  |  |
| 25 |  |  |  | Tipo del Impuesto sobre Sociedades, año 1 |  | 0.15 |  | Entidad de nueva creación: 15% el primer periodo con base positiva y el siguiente |
| 26 |  |  |  | Tipo del Impuesto sobre Sociedades, año 2 |  | 0.15 |  |  |
| 27 |  |  |  | Mes de pago del IS del año 1 |  | 19 |  | Julio del año siguiente (modelo 200) |
| 28 |  |  |  |  |  |  |  |  |
| 29 |  | x |  | Cálculo del Impuesto sobre Sociedades |  |  |  |  |
| 30 |  |  |  | Concepto |  | Año 1 | Año 2 |  |
| 31 |  |  |  | Resultado antes de impuestos (€) |  | 12134.8 | 124079 |  |
| 32 |  |  |  | Bases negativas compensadas (€) |  | 0 | 0 |  |
| 33 |  |  |  | Base imponible (€) |  | 12134.8 | 124079 |  |
| 34 |  |  |  | Bases negativas pendientes al cierre (€) |  | 0 | 0 |  |
| 35 |  |  |  | Tipo aplicable |  | 0.15 | 0.15 |  |
| 36 |  |  |  | Cuota del IS (€) |  | 1820.22 | 18611.9 |  |
| 37 |  |  |  | En la PyG el IS se devenga cada mes sobre el resultado acumulado del año. No se modelizan pagos fraccionados ni tributación mínima. Confirmar con la gestoría el tipo de nueva creación al constituir la sociedad. |  |  |  |  |
| 38 |  |  |  |  |  |  |  |  |
| 39 |  | x |  | Fin de página |  |  |  |  |

**Fórmulas** (12)

- `F15` = `BP!F16`
- `F31` = `PyG!AD34`
- `G31` = `PyG!AE34`
- `G32` = `MIN(F34,MAX(0,G31))`
- `F33` = `F31-F32`
- `G33` = `G31-G32`
- `F34` = `MAX(0,-F33)`
- `G34` = `F34-G32+MAX(0,-G33)`
- `F35` = `Fin_Supuestos!$F$25`
- `G35` = `Fin_Supuestos!$F$26`
- `F36` = `MAX(0,F33)*F35`
- `G36` = `MAX(0,G33)*G35`

## Hoja «PyG»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  | Cuenta de resultados (PyG) mensual |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  | Ingresos y costes operativos desde el BP; retribución, constitución, amortización, intereses e IS desde Fin_Supuestos y Balance. € sin IVA. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Cuenta de resultados (€) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  | Mes |  | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
| 12 |  |  |  | Periodo |  | ene-27 | feb-27 | mar-27 | abr-27 | may-27 | jun-27 | jul-27 | ago-27 | sep-27 | oct-27 | nov-27 | dic-27 | ene-28 |
| 13 |  |  |  | Año |  | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 |
| 14 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 15 |  |  |  | Ingresos por licencias |  | 0 | 0 | 350 | 350 | 1340 | 1340 | 1790 | 1790 | 2790 | 2790 | 4470 | 4470 | 6410 |
| 16 |  |  |  | Ingresos recurrentes (mantenimiento anual) |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 17 |  |  |  | Cifra de negocio |  | 0 | 0 | 350 | 350 | 1340 | 1340 | 1790 | 1790 | 2790 | 2790 | 4470 | 4470 | 6410 |
| 18 |  |  |  | Costes variables por uso (IA, telefonía) |  | 0 | 0 | 0 | 0 | 0 | 0 | -3 | -6 | -9 | -12 | -40 | -68 | -99 |
| 19 |  |  |  | Desarrollo subcontratado |  | 0 | 0 | 0 | 0 | 0 | 0 | -790 | -820 | 0 | 0 | 0 | 0 | 0 |
| 20 |  |  |  | Comisiones de cobro |  | 0 | 0 | -5.25 | -5.25 | -20.1 | -20.1 | -26.85 | -26.85 | -41.85 | -41.85 | -67.05 | -67.05 | -96.15 |
| 21 |  |  |  | Coste de ventas |  | 0 | 0 | -5.25 | -5.25 | -20.1 | -20.1 | -819.85 | -852.85 | -50.85 | -53.85 | -107.05 | -135.05 | -195.15 |
| 22 |  |  |  | Margen bruto |  | 0 | 0 | 344.75 | 344.75 | 1319.9 | 1319.9 | 970.15 | 937.15 | 2739.15 | 2736.15 | 4362.95 | 4334.95 | 6214.85 |
| 23 |  |  |  | Margen bruto (%) |  | 0 | 0 | 0.985 | 0.985 | 0.985 | 0.985 | 0.542 | 0.5235 | 0.9818 | 0.9807 | 0.9761 | 0.9698 | 0.9696 |
| 24 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 25 |  |  |  | Costes fijos de estructura |  | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 |
| 26 |  |  |  | Retribución de los fundadores |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 27 |  |  |  | Gastos de constitución |  | -600 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 28 |  |  |  | Gastos de estructura |  | -1125 | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 | -525 |
| 29 |  |  |  | EBITDA |  | -1125 | -525 | -180.25 | -180.25 | 794.9 | 794.9 | 445.15 | 412.15 | 2214.15 | 2211.15 | 3837.95 | 3809.95 | 5689.85 |
| 30 |  |  |  | Margen EBITDA (%) |  | 0 | 0 | -0.515 | -0.515 | 0.5932 | 0.5932 | 0.2487 | 0.2303 | 0.7936 | 0.7925 | 0.8586 | 0.8523 | 0.8877 |
| 31 |  |  |  | Amortización |  | -31.25 | -31.25 | -31.25 | -31.25 | -31.25 | -31.25 | -31.25 | -31.25 | -31.25 | -31.25 | -31.25 | -31.25 | -31.25 |
| 32 |  |  |  | EBIT (resultado de explotación) |  | -1156.25 | -556.25 | -211.5 | -211.5 | 763.65 | 763.65 | 413.9 | 380.9 | 2182.9 | 2179.9 | 3806.7 | 3778.7 | 5658.6 |
| 33 |  |  |  | Gastos financieros |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 34 |  |  |  | Resultado antes de impuestos |  | -1156.25 | -556.25 | -211.5 | -211.5 | 763.65 | 763.65 | 413.9 | 380.9 | 2182.9 | 2179.9 | 3806.7 | 3778.7 | 5658.6 |
| 35 |  |  |  | Impuesto sobre Sociedades (devengo mensual) |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | -27.99 | -327.44 | -326.99 | -571 | -566.8 | -848.79 |
| 36 |  |  |  | Resultado neto |  | -1156.25 | -556.25 | -211.5 | -211.5 | 763.65 | 763.65 | 413.9 | 352.91 | 1855.46 | 1852.91 | 3235.7 | 3211.89 | 4809.81 |
| 37 |  |  |  | Margen neto (%) |  | 0 | 0 | -0.6043 | -0.6043 | 0.5699 | 0.5699 | 0.2312 | 0.1972 | 0.665 | 0.6641 | 0.7239 | 0.7185 | 0.7504 |
| 38 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 39 |  | x |  | Conciliación con el BP |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 40 |  |  |  | EBITDA de caja del BP |  | -525 | -525 | -180.25 | -180.25 | 794.9 | 794.9 | 445.15 | 412.15 | 2214.15 | 2211.15 | 3837.95 | 3809.95 | 5689.85 |
| 41 |  |  |  | Diferencia EBITDA PyG - BP |  | -600 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 42 |  |  |  | Explicada por retribución y constitución |  | -600 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 43 |  |  |  | Check |  | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK |
| 44 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 45 |  | x |  | Cálculo mensual del Impuesto sobre Sociedades |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 46 |  |  |  | BAI acumulado del año |  | -1156.25 | -1712.5 | -1924 | -2135.5 | -1371.85 | -608.2 | -194.3 | 186.6 | 2369.5 | 4549.4 | 8356.1 | 12134.8 | 5658.6 |
| 47 |  |  |  | Base imponible acumulada del año (tras bases negativas) |  | -1156.25 | -1712.5 | -1924 | -2135.5 | -1371.85 | -608.2 | -194.3 | 186.6 | 2369.5 | 4549.4 | 8356.1 | 12134.8 | 5658.6 |
| 48 |  |  |  | Tipo aplicable |  | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 |
| 49 |  |  |  | Cuota acumulada del año |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 27.99 | 355.43 | 682.41 | 1253.41 | 1820.22 | 848.79 |
| 50 |  |  |  | Check: IS del año = cuota de Fin_Supuestos |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 51 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 52 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 53 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 54 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 55 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 56 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 57 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 58 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 59 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 60 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

_Se muestran 60 de 71 filas y 18 de 31 columnas._

**Fórmulas** (804, se muestran 120)

- `F13` = `IF(F11<=12,1,2)`
- `G13` = `IF(G11<=12,1,2)`
- `H13` = `IF(H11<=12,1,2)`
- `I13` = `IF(I11<=12,1,2)`
- `J13` = `IF(J11<=12,1,2)`
- `K13` = `IF(K11<=12,1,2)`
- `L13` = `IF(L11<=12,1,2)`
- `M13` = `IF(M11<=12,1,2)`
- `N13` = `IF(N11<=12,1,2)`
- `O13` = `IF(O11<=12,1,2)`
- `P13` = `IF(P11<=12,1,2)`
- `Q13` = `IF(Q11<=12,1,2)`
- `R13` = `IF(R11<=12,1,2)`
- `S13` = `IF(S11<=12,1,2)`
- `T13` = `IF(T11<=12,1,2)`
- `U13` = `IF(U11<=12,1,2)`
- `V13` = `IF(V11<=12,1,2)`
- `W13` = `IF(W11<=12,1,2)`
- `X13` = `IF(X11<=12,1,2)`
- `Y13` = `IF(Y11<=12,1,2)`
- `Z13` = `IF(Z11<=12,1,2)`
- `AA13` = `IF(AA11<=12,1,2)`
- `AB13` = `IF(AB11<=12,1,2)`
- `AC13` = `IF(AC11<=12,1,2)`
- `F15` = `BP!F83`
- `G15` = `BP!G83`
- `H15` = `BP!H83`
- `I15` = `BP!I83`
- `J15` = `BP!J83`
- `K15` = `BP!K83`
- `L15` = `BP!L83`
- `M15` = `BP!M83`
- `N15` = `BP!N83`
- `O15` = `BP!O83`
- `P15` = `BP!P83`
- `Q15` = `BP!Q83`
- `R15` = `BP!R83`
- `S15` = `BP!S83`
- `T15` = `BP!T83`
- `U15` = `BP!U83`
- `V15` = `BP!V83`
- `W15` = `BP!W83`
- `X15` = `BP!X83`
- `Y15` = `BP!Y83`
- `Z15` = `BP!Z83`
- `AA15` = `BP!AA83`
- `AB15` = `BP!AB83`
- `AC15` = `BP!AC83`
- `AD15` = `SUMIF($F$13:$AC$13,1,F15:AC15)`
- `AE15` = `SUMIF($F$13:$AC$13,2,F15:AC15)`
- `F16` = `BP!F84`
- `G16` = `BP!G84`
- `H16` = `BP!H84`
- `I16` = `BP!I84`
- `J16` = `BP!J84`
- `K16` = `BP!K84`
- `L16` = `BP!L84`
- `M16` = `BP!M84`
- `N16` = `BP!N84`
- `O16` = `BP!O84`
- `P16` = `BP!P84`
- `Q16` = `BP!Q84`
- `R16` = `BP!R84`
- `S16` = `BP!S84`
- `T16` = `BP!T84`
- `U16` = `BP!U84`
- `V16` = `BP!V84`
- `W16` = `BP!W84`
- `X16` = `BP!X84`
- `Y16` = `BP!Y84`
- `Z16` = `BP!Z84`
- `AA16` = `BP!AA84`
- `AB16` = `BP!AB84`
- `AC16` = `BP!AC84`
- `AD16` = `SUMIF($F$13:$AC$13,1,F16:AC16)`
- `AE16` = `SUMIF($F$13:$AC$13,2,F16:AC16)`
- `F17` = `F15+F16`
- `G17` = `G15+G16`
- `H17` = `H15+H16`
- `I17` = `I15+I16`
- `J17` = `J15+J16`
- `K17` = `K15+K16`
- `L17` = `L15+L16`
- `M17` = `M15+M16`
- `N17` = `N15+N16`
- `O17` = `O15+O16`
- `P17` = `P15+P16`
- `Q17` = `Q15+Q16`
- `R17` = `R15+R16`
- `S17` = `S15+S16`
- `T17` = `T15+T16`
- `U17` = `U15+U16`
- `V17` = `V15+V16`
- `W17` = `W15+W16`
- `X17` = `X15+X16`
- `Y17` = `Y15+Y16`
- `Z17` = `Z15+Z16`
- `AA17` = `AA15+AA16`
- `AB17` = `AB15+AB16`
- `AC17` = `AC15+AC16`
- `AD17` = `SUMIF($F$13:$AC$13,1,F17:AC17)`
- `AE17` = `SUMIF($F$13:$AC$13,2,F17:AC17)`
- `F18` = `-BP!F87`
- `G18` = `-BP!G87`
- `H18` = `-BP!H87`
- `I18` = `-BP!I87`
- `J18` = `-BP!J87`
- `K18` = `-BP!K87`
- `L18` = `-BP!L87`
- `M18` = `-BP!M87`
- `N18` = `-BP!N87`
- `O18` = `-BP!O87`
- `P18` = `-BP!P87`
- `Q18` = `-BP!Q87`
- `R18` = `-BP!R87`
- `S18` = `-BP!S87`
- `T18` = `-BP!T87`
- `U18` = `-BP!U87`
- `V18` = `-BP!V87`
- `W18` = `-BP!W87`

## Hoja «Balance»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  | Balance de situación al cierre de cada mes |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  | Tesorería desde Cash_Flow. Columnas Año 1 y Año 2 = saldo al cierre del año. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Balance (€) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  | Mes |  | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
| 12 |  |  |  | Periodo |  | ene-27 | feb-27 | mar-27 | abr-27 | may-27 | jun-27 | jul-27 | ago-27 | sep-27 | oct-27 | nov-27 | dic-27 | ene-28 |
| 13 |  |  |  | Año |  | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 |
| 14 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 15 |  | x |  | Activo |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 16 |  |  |  | Inmovilizado bruto |  | 1500 | 1500 | 1500 | 1500 | 1500 | 1500 | 1500 | 1500 | 1500 | 1500 | 1500 | 1500 | 1500 |
| 17 |  |  |  | Amortización acumulada |  | -31.25 | -62.5 | -93.75 | -125 | -156.25 | -187.5 | -218.75 | -250 | -281.25 | -312.5 | -343.75 | -375 | -406.25 |
| 18 |  |  |  | Inmovilizado neto |  | 1468.75 | 1437.5 | 1406.25 | 1375 | 1343.75 | 1312.5 | 1281.25 | 1250 | 1218.75 | 1187.5 | 1156.25 | 1125 | 1093.75 |
| 19 |  |  |  | Clientes (cuentas a cobrar) |  | 0 | 0 | 42.35 | 42.35 | 162.14 | 162.14 | 216.59 | 216.59 | 337.59 | 337.59 | 540.87 | 540.87 | 775.61 |
| 20 |  |  |  | Hacienda deudora por IVA |  | 515.81 | 609.52 | 629.74 | 649.95 | 462.26 | 274.57 | 133.94 | 0 | 0 | 0 | 0 | 0 | 0 |
| 21 |  |  |  | Tesorería |  | 1256.93 | 426.09 | 183.28 | -17.19 | 845.61 | 1828.2 | 2639.9 | 3198.46 | 5493.35 | 7704.21 | 12186.6 | 16839.3 | 21379.4 |
| 22 |  |  |  | Total activo |  | 3241.49 | 2473.11 | 2261.61 | 2050.11 | 2813.76 | 3577.41 | 4271.68 | 4665.05 | 7049.69 | 9229.3 | 13883.8 | 18505.2 | 23248.7 |
| 23 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 24 |  | x |  | Patrimonio neto y pasivo |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 25 |  |  |  | Capital social |  | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 | 4000 |
| 26 |  |  |  | Resultados de ejercicios anteriores |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10314.6 |
| 27 |  |  |  | Resultado del ejercicio |  | -1156.25 | -1712.5 | -1924 | -2135.5 | -1371.85 | -608.2 | -194.3 | 158.61 | 2014.08 | 3866.99 | 7102.69 | 10314.6 | 4809.81 |
| 28 |  |  |  | Patrimonio neto |  | 2843.75 | 2287.5 | 2076 | 1864.5 | 2628.15 | 3391.8 | 3805.7 | 4158.61 | 6014.07 | 7866.99 | 11102.7 | 14314.6 | 19124.4 |
| 29 |  |  |  | Deuda financiera |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 30 |  |  |  | Proveedores |  | 397.74 | 185.61 | 185.61 | 185.61 | 185.61 | 185.61 | 465.98 | 477.65 | 188.8 | 189.86 | 199.76 | 209.66 | 220.62 |
| 31 |  |  |  | Hacienda acreedora por IVA |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.8085 | 491.39 | 490.05 | 1327.89 | 2160.74 | 1234.72 |
| 32 |  |  |  | Hacienda acreedora por IS |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 27.99 | 355.43 | 682.41 | 1253.41 | 1820.22 | 2669.01 |
| 33 |  |  |  | Pasivo |  | 397.74 | 185.61 | 185.61 | 185.61 | 185.61 | 185.61 | 465.98 | 506.44 | 1035.61 | 1362.31 | 2781.06 | 4190.62 | 4124.34 |
| 34 |  |  |  | Total patrimonio neto y pasivo |  | 3241.49 | 2473.11 | 2261.61 | 2050.11 | 2813.76 | 3577.41 | 4271.68 | 4665.05 | 7049.69 | 9229.3 | 13883.8 | 18505.2 | 23248.7 |
| 35 |  |  |  | Check: activo = pasivo |  | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK | OK |
| 36 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 37 |  | x |  | Cuentas auxiliares |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 38 |  |  |  | IVA repercutido |  | 0 | 0 | 73.5 | 73.5 | 281.4 | 281.4 | 375.9 | 375.9 | 585.9 | 585.9 | 938.7 | 938.7 | 1346.1 |
| 39 |  |  |  | Compras y gastos sujetos a IVA (sin IVA) |  | 1125 | 525 | 525 | 525 | 525 | 525 | 1318 | 1351 | 534 | 537 | 565 | 593 | 624 |
| 40 |  |  |  | IVA soportado (gastos y capex) |  | 515.81 | 93.71 | 93.71 | 93.71 | 93.71 | 93.71 | 235.26 | 241.15 | 95.32 | 95.85 | 100.85 | 105.85 | 111.38 |
| 41 |  |  |  | Pago trimestral de IVA (abr, jul, oct, ene) |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 491.39 | 0 | 0 | 2160.74 |
| 42 |  |  |  | Saldo de IVA (+ a pagar / - a compensar) |  | -515.81 | -609.52 | -629.74 | -649.95 | -462.26 | -274.57 | -133.94 | 0.8085 | 491.39 | 490.05 | 1327.89 | 2160.74 | 1234.72 |
| 43 |  |  |  | IS devengado |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 27.99 | 327.44 | 326.99 | 571 | 566.8 | 848.79 |
| 44 |  |  |  | Pago del IS |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 45 |  |  |  | IS a pagar (saldo) |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 27.99 | 355.43 | 682.41 | 1253.41 | 1820.22 | 2669.01 |
| 46 |  |  |  | Préstamo: disposición |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 47 |  |  |  | Préstamo: amortización de principal |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 48 |  |  |  | Préstamo: saldo |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 49 |  |  |  | Préstamo: intereses |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 50 |  |  |  | Facturación con IVA |  | 0 | 0 | 423.5 | 423.5 | 1621.4 | 1621.4 | 2165.9 | 2165.9 | 3375.9 | 3375.9 | 5408.7 | 5408.7 | 7756.1 |
| 51 |  |  |  | Compras con IVA (sin capex) |  | 1325.81 | 618.71 | 618.71 | 618.71 | 618.71 | 618.71 | 1553.26 | 1592.15 | 629.32 | 632.85 | 665.85 | 698.85 | 735.38 |
| 52 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 53 |  | x |  | Fin de página |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

_Se muestran 53 de 53 filas y 18 de 31 columnas._

**Fórmulas** (856, se muestran 120)

- `F13` = `IF(F11<=12,1,2)`
- `G13` = `IF(G11<=12,1,2)`
- `H13` = `IF(H11<=12,1,2)`
- `I13` = `IF(I11<=12,1,2)`
- `J13` = `IF(J11<=12,1,2)`
- `K13` = `IF(K11<=12,1,2)`
- `L13` = `IF(L11<=12,1,2)`
- `M13` = `IF(M11<=12,1,2)`
- `N13` = `IF(N11<=12,1,2)`
- `O13` = `IF(O11<=12,1,2)`
- `P13` = `IF(P11<=12,1,2)`
- `Q13` = `IF(Q11<=12,1,2)`
- `R13` = `IF(R11<=12,1,2)`
- `S13` = `IF(S11<=12,1,2)`
- `T13` = `IF(T11<=12,1,2)`
- `U13` = `IF(U11<=12,1,2)`
- `V13` = `IF(V11<=12,1,2)`
- `W13` = `IF(W11<=12,1,2)`
- `X13` = `IF(X11<=12,1,2)`
- `Y13` = `IF(Y11<=12,1,2)`
- `Z13` = `IF(Z11<=12,1,2)`
- `AA13` = `IF(AA11<=12,1,2)`
- `AB13` = `IF(AB11<=12,1,2)`
- `AC13` = `IF(AC11<=12,1,2)`
- `F16` = `IF(F$11>=1,Fin_Supuestos!$F$17,0)`
- `G16` = `IF(G$11>=1,Fin_Supuestos!$F$17,0)`
- `H16` = `IF(H$11>=1,Fin_Supuestos!$F$17,0)`
- `I16` = `IF(I$11>=1,Fin_Supuestos!$F$17,0)`
- `J16` = `IF(J$11>=1,Fin_Supuestos!$F$17,0)`
- `K16` = `IF(K$11>=1,Fin_Supuestos!$F$17,0)`
- `L16` = `IF(L$11>=1,Fin_Supuestos!$F$17,0)`
- `M16` = `IF(M$11>=1,Fin_Supuestos!$F$17,0)`
- `N16` = `IF(N$11>=1,Fin_Supuestos!$F$17,0)`
- `O16` = `IF(O$11>=1,Fin_Supuestos!$F$17,0)`
- `P16` = `IF(P$11>=1,Fin_Supuestos!$F$17,0)`
- `Q16` = `IF(Q$11>=1,Fin_Supuestos!$F$17,0)`
- `R16` = `IF(R$11>=1,Fin_Supuestos!$F$17,0)`
- `S16` = `IF(S$11>=1,Fin_Supuestos!$F$17,0)`
- `T16` = `IF(T$11>=1,Fin_Supuestos!$F$17,0)`
- `U16` = `IF(U$11>=1,Fin_Supuestos!$F$17,0)`
- `V16` = `IF(V$11>=1,Fin_Supuestos!$F$17,0)`
- `W16` = `IF(W$11>=1,Fin_Supuestos!$F$17,0)`
- `X16` = `IF(X$11>=1,Fin_Supuestos!$F$17,0)`
- `Y16` = `IF(Y$11>=1,Fin_Supuestos!$F$17,0)`
- `Z16` = `IF(Z$11>=1,Fin_Supuestos!$F$17,0)`
- `AA16` = `IF(AA$11>=1,Fin_Supuestos!$F$17,0)`
- `AB16` = `IF(AB$11>=1,Fin_Supuestos!$F$17,0)`
- `AC16` = `IF(AC$11>=1,Fin_Supuestos!$F$17,0)`
- `AD16` = `Q16`
- `AE16` = `AC16`
- `F17` = `PyG!F31`
- `G17` = `F17+PyG!G31`
- `H17` = `G17+PyG!H31`
- `I17` = `H17+PyG!I31`
- `J17` = `I17+PyG!J31`
- `K17` = `J17+PyG!K31`
- `L17` = `K17+PyG!L31`
- `M17` = `L17+PyG!M31`
- `N17` = `M17+PyG!N31`
- `O17` = `N17+PyG!O31`
- `P17` = `O17+PyG!P31`
- `Q17` = `P17+PyG!Q31`
- `R17` = `Q17+PyG!R31`
- `S17` = `R17+PyG!S31`
- `T17` = `S17+PyG!T31`
- `U17` = `T17+PyG!U31`
- `V17` = `U17+PyG!V31`
- `W17` = `V17+PyG!W31`
- `X17` = `W17+PyG!X31`
- `Y17` = `X17+PyG!Y31`
- `Z17` = `Y17+PyG!Z31`
- `AA17` = `Z17+PyG!AA31`
- `AB17` = `AA17+PyG!AB31`
- `AC17` = `AB17+PyG!AC31`
- `AD17` = `Q17`
- `AE17` = `AC17`
- `F18` = `F16+F17`
- `G18` = `G16+G17`
- `H18` = `H16+H17`
- `I18` = `I16+I17`
- `J18` = `J16+J17`
- `K18` = `K16+K17`
- `L18` = `L16+L17`
- `M18` = `M16+M17`
- `N18` = `N16+N17`
- `O18` = `O16+O17`
- `P18` = `P16+P17`
- `Q18` = `Q16+Q17`
- `R18` = `R16+R17`
- `S18` = `S16+S17`
- `T18` = `T16+T17`
- `U18` = `U16+U17`
- `V18` = `V16+V17`
- `W18` = `W16+W17`
- `X18` = `X16+X17`
- `Y18` = `Y16+Y17`
- `Z18` = `Z16+Z17`
- `AA18` = `AA16+AA17`
- `AB18` = `AB16+AB17`
- `AC18` = `AC16+AC17`
- `AD18` = `Q18`
- `AE18` = `AC18`
- `F19` = `F50*Fin_Supuestos!$F$13`
- `G19` = `G50*Fin_Supuestos!$F$13`
- `H19` = `H50*Fin_Supuestos!$F$13`
- `I19` = `I50*Fin_Supuestos!$F$13`
- `J19` = `J50*Fin_Supuestos!$F$13`
- `K19` = `K50*Fin_Supuestos!$F$13`
- `L19` = `L50*Fin_Supuestos!$F$13`
- `M19` = `M50*Fin_Supuestos!$F$13`
- `N19` = `N50*Fin_Supuestos!$F$13`
- `O19` = `O50*Fin_Supuestos!$F$13`
- `P19` = `P50*Fin_Supuestos!$F$13`
- `Q19` = `Q50*Fin_Supuestos!$F$13`
- `R19` = `R50*Fin_Supuestos!$F$13`
- `S19` = `S50*Fin_Supuestos!$F$13`
- `T19` = `T50*Fin_Supuestos!$F$13`
- `U19` = `U50*Fin_Supuestos!$F$13`
- `V19` = `V50*Fin_Supuestos!$F$13`
- `W19` = `W50*Fin_Supuestos!$F$13`

## Hoja «Cash_Flow»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  | Estado de flujos de caja (método indirecto) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  | Desde PyG y variaciones del Balance. La caja final alimenta la tesorería del Balance. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Flujos de caja (€) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  | Mes |  | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
| 12 |  |  |  | Periodo |  | ene-27 | feb-27 | mar-27 | abr-27 | may-27 | jun-27 | jul-27 | ago-27 | sep-27 | oct-27 | nov-27 | dic-27 | ene-28 |
| 13 |  |  |  | Año |  | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 |
| 14 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 15 |  |  |  | Resultado neto |  | -1156.25 | -556.25 | -211.5 | -211.5 | 763.65 | 763.65 | 413.9 | 352.91 | 1855.46 | 1852.91 | 3235.7 | 3211.89 | 4809.81 |
| 16 |  |  |  | + Amortización |  | 31.25 | 31.25 | 31.25 | 31.25 | 31.25 | 31.25 | 31.25 | 31.25 | 31.25 | 31.25 | 31.25 | 31.25 | 31.25 |
| 17 |  |  |  | - Aumento de clientes |  | 0 | 0 | -42.35 | 0 | -119.79 | 0 | -54.45 | 0 | -121 | 0 | -203.28 | 0 | -234.74 |
| 18 |  |  |  | - Aumento de Hacienda deudora por IVA |  | -515.81 | -93.71 | -20.21 | -20.21 | 187.69 | 187.69 | 140.64 | 133.94 | 0 | 0 | 0 | 0 | 0 |
| 19 |  |  |  | + Aumento de proveedores |  | 397.74 | -212.13 | 0 | 0 | 0 | 0 | 280.37 | 11.67 | -288.85 | 1.06 | 9.9 | 9.9 | 10.96 |
| 20 |  |  |  | + Aumento de Hacienda acreedora por IVA |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.8085 | 490.58 | -1.34 | 837.85 | 832.85 | -926.03 |
| 21 |  |  |  | + Aumento de IS a pagar |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 27.99 | 327.44 | 326.99 | 571 | 566.8 | 848.79 |
| 22 |  |  |  | Flujo de caja de explotación |  | -1243.07 | -830.84 | -242.81 | -200.46 | 862.8 | 982.59 | 811.7 | 558.56 | 2294.88 | 2210.87 | 4482.42 | 4652.7 | 4540.04 |
| 23 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 24 |  |  |  | Inversión en inmovilizado |  | -1500 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 25 |  |  |  | Flujo de caja de inversión |  | -1500 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 26 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 27 |  |  |  | Aportación de capital |  | 4000 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 28 |  |  |  | Disposición de deuda |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 29 |  |  |  | Devolución de deuda |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 30 |  |  |  | Flujo de caja de financiación |  | 4000 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 31 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 32 |  |  |  | Variación de caja |  | 1256.93 | -830.84 | -242.81 | -200.46 | 862.8 | 982.59 | 811.7 | 558.56 | 2294.88 | 2210.87 | 4482.42 | 4652.7 | 4540.04 |
| 33 |  |  |  | Caja inicial |  | 0 | 1256.93 | 426.09 | 183.28 | -17.19 | 845.61 | 1828.2 | 2639.9 | 3198.46 | 5493.35 | 7704.21 | 12186.6 | 16839.3 |
| 34 |  |  |  | Caja final |  | 1256.93 | 426.09 | 183.28 | -17.19 | 845.61 | 1828.2 | 2639.9 | 3198.46 | 5493.35 | 7704.21 | 12186.6 | 16839.3 | 21379.4 |
| 35 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 36 |  | x |  | Conciliación con la caja del BP |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 37 |  |  |  | Caja acumulada del BP |  | 3475 | 2950 | 2769.75 | 2589.5 | 3384.4 | 4179.3 | 4624.45 | 5036.6 | 7250.75 | 9461.9 | 13299.9 | 17109.8 | 22799.7 |
| 38 |  |  |  | Diferencia (IVA, cobros y pagos aplazados, IS, sueldos, constitución, capex) |  | -2218.07 | -2523.91 | -2586.47 | -2606.69 | -2538.79 | -2351.1 | -1984.55 | -1838.14 | -1757.4 | -1757.69 | -1113.22 | -270.47 | -1420.28 |
| 39 |  |  |  | Caja mínima en 24 meses (€) |  | -17.19 |  |  |  |  |  |  |  |  |  |  |  |  |
| 40 |  |  |  | Mes de la caja mínima |  | 4 |  |  |  |  |  |  |  |  |  |  |  |  |
| 41 |  |  |  | Financiación adicional necesaria (€) |  | 17.19 |  |  |  |  |  |  |  |  |  |  |  |  |
| 42 |  |  |  | Si es mayor que cero, la caja se queda en negativo: hay que subir capital, pedir un préstamo o retrasar sueldos. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 43 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 44 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 45 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 46 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 47 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 48 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 49 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 50 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 51 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 52 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 53 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 54 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 55 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 56 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 57 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 58 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 59 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 60 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

_Se muestran 60 de 63 filas y 18 de 31 columnas._

**Fórmulas** (521, se muestran 120)

- `F13` = `IF(F11<=12,1,2)`
- `G13` = `IF(G11<=12,1,2)`
- `H13` = `IF(H11<=12,1,2)`
- `I13` = `IF(I11<=12,1,2)`
- `J13` = `IF(J11<=12,1,2)`
- `K13` = `IF(K11<=12,1,2)`
- `L13` = `IF(L11<=12,1,2)`
- `M13` = `IF(M11<=12,1,2)`
- `N13` = `IF(N11<=12,1,2)`
- `O13` = `IF(O11<=12,1,2)`
- `P13` = `IF(P11<=12,1,2)`
- `Q13` = `IF(Q11<=12,1,2)`
- `R13` = `IF(R11<=12,1,2)`
- `S13` = `IF(S11<=12,1,2)`
- `T13` = `IF(T11<=12,1,2)`
- `U13` = `IF(U11<=12,1,2)`
- `V13` = `IF(V11<=12,1,2)`
- `W13` = `IF(W11<=12,1,2)`
- `X13` = `IF(X11<=12,1,2)`
- `Y13` = `IF(Y11<=12,1,2)`
- `Z13` = `IF(Z11<=12,1,2)`
- `AA13` = `IF(AA11<=12,1,2)`
- `AB13` = `IF(AB11<=12,1,2)`
- `AC13` = `IF(AC11<=12,1,2)`
- `F15` = `PyG!F36`
- `G15` = `PyG!G36`
- `H15` = `PyG!H36`
- `I15` = `PyG!I36`
- `J15` = `PyG!J36`
- `K15` = `PyG!K36`
- `L15` = `PyG!L36`
- `M15` = `PyG!M36`
- `N15` = `PyG!N36`
- `O15` = `PyG!O36`
- `P15` = `PyG!P36`
- `Q15` = `PyG!Q36`
- `R15` = `PyG!R36`
- `S15` = `PyG!S36`
- `T15` = `PyG!T36`
- `U15` = `PyG!U36`
- `V15` = `PyG!V36`
- `W15` = `PyG!W36`
- `X15` = `PyG!X36`
- `Y15` = `PyG!Y36`
- `Z15` = `PyG!Z36`
- `AA15` = `PyG!AA36`
- `AB15` = `PyG!AB36`
- `AC15` = `PyG!AC36`
- `AD15` = `SUMIF($F$13:$AC$13,1,F15:AC15)`
- `AE15` = `SUMIF($F$13:$AC$13,2,F15:AC15)`
- `F16` = `-PyG!F31`
- `G16` = `-PyG!G31`
- `H16` = `-PyG!H31`
- `I16` = `-PyG!I31`
- `J16` = `-PyG!J31`
- `K16` = `-PyG!K31`
- `L16` = `-PyG!L31`
- `M16` = `-PyG!M31`
- `N16` = `-PyG!N31`
- `O16` = `-PyG!O31`
- `P16` = `-PyG!P31`
- `Q16` = `-PyG!Q31`
- `R16` = `-PyG!R31`
- `S16` = `-PyG!S31`
- `T16` = `-PyG!T31`
- `U16` = `-PyG!U31`
- `V16` = `-PyG!V31`
- `W16` = `-PyG!W31`
- `X16` = `-PyG!X31`
- `Y16` = `-PyG!Y31`
- `Z16` = `-PyG!Z31`
- `AA16` = `-PyG!AA31`
- `AB16` = `-PyG!AB31`
- `AC16` = `-PyG!AC31`
- `AD16` = `SUMIF($F$13:$AC$13,1,F16:AC16)`
- `AE16` = `SUMIF($F$13:$AC$13,2,F16:AC16)`
- `F17` = `-Balance!F19`
- `G17` = `-(Balance!G19-Balance!F19)`
- `H17` = `-(Balance!H19-Balance!G19)`
- `I17` = `-(Balance!I19-Balance!H19)`
- `J17` = `-(Balance!J19-Balance!I19)`
- `K17` = `-(Balance!K19-Balance!J19)`
- `L17` = `-(Balance!L19-Balance!K19)`
- `M17` = `-(Balance!M19-Balance!L19)`
- `N17` = `-(Balance!N19-Balance!M19)`
- `O17` = `-(Balance!O19-Balance!N19)`
- `P17` = `-(Balance!P19-Balance!O19)`
- `Q17` = `-(Balance!Q19-Balance!P19)`
- `R17` = `-(Balance!R19-Balance!Q19)`
- `S17` = `-(Balance!S19-Balance!R19)`
- `T17` = `-(Balance!T19-Balance!S19)`
- `U17` = `-(Balance!U19-Balance!T19)`
- `V17` = `-(Balance!V19-Balance!U19)`
- `W17` = `-(Balance!W19-Balance!V19)`
- `X17` = `-(Balance!X19-Balance!W19)`
- `Y17` = `-(Balance!Y19-Balance!X19)`
- `Z17` = `-(Balance!Z19-Balance!Y19)`
- `AA17` = `-(Balance!AA19-Balance!Z19)`
- `AB17` = `-(Balance!AB19-Balance!AA19)`
- `AC17` = `-(Balance!AC19-Balance!AB19)`
- `AD17` = `SUMIF($F$13:$AC$13,1,F17:AC17)`
- `AE17` = `SUMIF($F$13:$AC$13,2,F17:AC17)`
- `F18` = `-Balance!F20`
- `G18` = `-(Balance!G20-Balance!F20)`
- `H18` = `-(Balance!H20-Balance!G20)`
- `I18` = `-(Balance!I20-Balance!H20)`
- `J18` = `-(Balance!J20-Balance!I20)`
- `K18` = `-(Balance!K20-Balance!J20)`
- `L18` = `-(Balance!L20-Balance!K20)`
- `M18` = `-(Balance!M20-Balance!L20)`
- `N18` = `-(Balance!N20-Balance!M20)`
- `O18` = `-(Balance!O20-Balance!N20)`
- `P18` = `-(Balance!P20-Balance!O20)`
- `Q18` = `-(Balance!Q20-Balance!P20)`
- `R18` = `-(Balance!R20-Balance!Q20)`
- `S18` = `-(Balance!S20-Balance!R20)`
- `T18` = `-(Balance!T20-Balance!S20)`
- `U18` = `-(Balance!U20-Balance!T20)`
- `V18` = `-(Balance!V20-Balance!U20)`
- `W18` = `-(Balance!W20-Balance!V20)`

## Hoja «Clientes>>»

|   | A | B | C | D |
|---|---|---|---|---|
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |
| 4 |  | CLIENTES >> |  |  |
| 5 |  | Clientes · Embudo · Ficha_Plantilla · Emp_01 a Emp_05 |  |  |
| 6 |  |  |  |  |
| 7 |  |  |  |  |
| 8 |  |  |  |  |
| 9 |  |  |  |  |
| 10 |  |  |  |  |
| 11 |  | x |  | Fin de página |

## Hoja «Clientes»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  | Lista larga de negocios objetivo (v2: programas) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  | Negocios reales encontrados en directorios públicos (enlace en "Fuente"). Reformas e instaladoras vienen de la v1. Gestión, Facturas y Recepcionista se ofrecen a todos como complemento. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  | Sin datos personales: solo empresa, cargo del decisor y canal. Las excluidas se mantienen para dejar registro del motivo. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Lista larga de negocios por programa |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  | ID | Empresa | Programa (ID) | Sector | Subsegmento | Municipio | Fuente (URL) | Por qué está en la lista (señal) | Tamaño (dato público) | Empleados (verificar) | Facturación € (verificar) | En perfil | Motivo de exclusión | Encaje (1-5) | Dolor (1-5) |
| 12 |  |  |  | C-001 | Konservo Construcciones y Reformas | P-11 | Reformas y obras | Reformas y construcción | Madrid | https://www.habitissimo.es/pro/konsumo-construcciones-y-reformas | 114 valoraciones en 9 años: volumen alto de presupuestos | Pequeña-mediana (verificar) |  |  | Sí |  | 5 | 5 |
| 13 |  |  |  | C-002 | Reformas y Construcciones Garre S.L.U. | P-11 | Reformas y obras | Reformas integrales | Madrid | https://www.habitissimo.es/pro/jlpuente | 119 opiniones; reseñas citan el presupuesto inicial como factor de decisión | Pequeña-mediana (verificar) |  |  | Sí |  | 5 | 5 |
| 14 |  |  |  | C-003 | Tecnobrax | P-11 | Reformas y obras | Reformas | Madrid | https://www.habitissimo.es/pro/obras-y-reformas-sanchez | 101 opiniones; una reseña indica visita y presupuesto en menos de una semana (proceso de presupuesto crítico) | Pequeña-mediana (verificar) |  |  | Sí |  | 5 | 5 |
| 15 |  |  |  | C-004 | Coolfy Clima | P-15 | Empresas y autónomos | Climatización y aerotermia | Madrid (y 9 provincias) | https://www.habitissimo.es/empresas/aerotermia | Más de 215 opiniones en Habitissimo: muchas solicitudes de presupuesto; reseñas destacan rapidez del presupuesto | Pequeña-mediana (verificar) |  |  | Sí |  | 5 | 5 |
| 16 |  |  |  | C-005 | Civita Construcción | P-11 | Reformas y obras | Reformas integrales y obra general | Madrid (opera en toda España) | https://www.habitissimo.es/pro/guiffrey-reformas | Entre 45 y 70 proyectos al año con equipo propio | Pequeña-mediana (verificar) |  |  | Sí |  | 5 | 4 |
| 17 |  |  |  | C-006 | Activa Energías Renovables | P-15 | Empresas y autónomos | Renovables (aerotermia, FV, suelo radiante) | Madrid | https://www.habitissimo.es/pro/activa-energias-renovables | Instala y mantiene aerotermia, geotermia, FV y recarga: presupuestos técnicos a medida; una reseña critica un presupuesto incompleto | Se presenta como instaladora líder en Madrid |  |  | Sí |  | 4 | 4 |
| 18 |  |  |  | C-007 | Auge Reformas S.L. | P-11 | Reformas y obras | Reformas integrales | Madrid | https://www.habitissimo.es/pro/karpa-reformas-y-limpieza-s-l-u | 52 valoraciones y 14 años; reseñas mencionan seguimiento del responsable desde el primer contacto | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 19 |  |  |  | C-008 | Reformadriz | P-11 | Reformas y obras | Reformas integrales viviendas, locales y oficinas | Comunidad de Madrid | https://www.cronoshare.com/croner-5102735-reformadriz-reformas-en-madrid | Más de 20 años; ofrece presupuesto rápido y gratuito | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 20 |  |  |  | C-009 | Karpa Reformas y Limpieza S.L.U. | P-11 | Reformas y obras | Reformas y limpieza | Madrid | https://www.habitissimo.es/pro/karpa-reformas-y-limpieza-s-l-u | 61 valoraciones y 14 años | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 21 |  |  |  | C-010 | Solar Optima Solutions | P-15 | Empresas y autónomos | Fotovoltaica | Comunidad de Madrid (verificar) | https://trustlocal.es/madrid/alcobendas/instalador-aire-acondicionado/coelsa-sl-electrical-store/ | 56 reseñas en Trustlocal, marcada como muy solicitada | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 22 |  |  |  | C-011 | Aquagas Madrid SL | P-15 | Empresas y autónomos | Fontanería, gas y clima | Comunidad de Madrid (verificar) | https://trustlocal.es/madrid/alcobendas/instalador-aire-acondicionado/coelsa-sl-electrical-store/ | 76 reseñas en Trustlocal, la mejor valorada del listado | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 23 |  |  |  | C-012 | ATECALSA | P-15 | Empresas y autónomos | Calderas, clima, aerotermia y FV | Comunidad de Madrid | https://www.habitissimo.es/pro/atecalsa-sl | 45 años, nave de más de 1.000 m2, almacén y aulas de formación: volumen alto de instalaciones residenciales | Mediana (verificar si supera 50 empleados) |  |  | Sí |  | 3 | 4 |
| 24 |  |  |  | C-013 | EBM Mercurio | P-15 | Empresas y autónomos | Instalaciones mecánicas (clima, ventilación, fontanería, PCI) | Madrid (verificar) | https://www.energias-renovables.com/empresas/ebm-mercurio | Instalaciones mecánicas para empresas: presupuestos largos con mediciones | Pequeña-mediana (verificar) |  |  | Sí |  | 4 | 4 |
| 25 |  |  |  | C-014 | Aerotermia Madrid kWth | P-15 | Empresas y autónomos | Aerotermia residencial | Madrid (C. de Velázquez 27) | https://trustlocal.es/madrid/madrid/instalador-calefaccion/aerotermia-madrid-especialistas-en-instalaciones-de-climatizacion-en-viviendas-calefaccion-refrigeracion-y-suelo-radiante/ | Especialista en climatización residencial con renovables | Pequeña (verificar) |  |  | Sí |  | 4 | 3 |
| 26 |  |  |  | C-015 | Hoy Solar Madrid | P-15 | Empresas y autónomos | Fotovoltaica | Madrid (C. de Lezama 8) | https://tarifasgasluz.com/autoconsumo/provincias/madrid | Instaladora FV con calculadora de presupuesto: volumen de solicitudes | Pequeña (verificar) |  |  | Sí |  | 4 | 3 |
| 27 |  |  |  | C-016 | Reotec Obras y Servicios Técnicos | P-11 | Reformas y obras | Reformas integrales | Madrid | https://www.habitissimo.es/pro/karpa-reformas-y-limpieza-s-l-u | 22 años de experiencia; reformas integrales con seguimiento de obra | Pequeña (verificar) |  |  | Sí |  | 4 | 3 |
| 28 |  |  |  | C-017 | Reformas Sancho | P-11 | Reformas y obras | Reformas integrales | Madrid | https://www.habitissimo.es/pro/taller-1 | 25 años; reseñas destacan presupuesto rápido y ajustado | Pequeña (verificar) |  |  | Sí |  | 3 | 4 |
| 29 |  |  |  | C-018 | Meridional Renovables | P-15 | Empresas y autónomos | Aerotermia y FV | Boadilla del Monte | https://trustlocal.es/madrid/boadilla-del-monte/instalador-aire-acondicionado/meridional-renovables-instalaciones-creamos-espacios-sostenibles-energias-renovables-aerotermia-solar/ | Instalación y mantenimiento de aerotermia y FV con equipo propio | Pequeña (verificar) |  |  | Sí |  | 4 | 3 |
| 30 |  |  |  | C-019 | Bioters | P-15 | Empresas y autónomos | Aerotermia | Alcalá de Henares | https://trustlocal.es/madrid/alcala-de-henares/instalador-aire-acondicionado/bioters-instaladores-de-aerotermia-en-madrid/ | Especialista en sustituir calderas por aerotermia: cada venta exige estudio y presupuesto | Pequeña (verificar) |  |  | Sí |  | 4 | 3 |
| 31 |  |  |  | C-020 | Sunergia Sistemas | P-15 | Empresas y autónomos | Electricidad AT/BT y térmicas | Comunidad de Madrid | https://www.energias-renovables.com/empresas/sunergia-sistemas | Autorizada en alta y baja tensión y mantenedora térmica: obra técnica con presupuestos detallados | Pequeña-mediana (verificar) |  |  | Sí |  | 4 | 3 |
| 32 |  |  |  | C-021 | Perspecta | P-11 | Reformas y obras | Reformas integrales | Madrid | https://www.habitissimo.es/pro/i-d-arquitectos | 25 años de experiencia; buenas valoraciones | Pequeña (verificar) |  |  | Sí |  | 3 | 3 |
| 33 |  |  |  | C-022 | Aquacalclima | P-15 | Empresas y autónomos | Climatización | Comunidad de Madrid (verificar) | https://trustlocal.es/madrid/alcobendas/instalador-aire-acondicionado/coelsa-sl-electrical-store/ | 21 reseñas en Trustlocal | Pequeña (verificar) |  |  | Sí |  | 3 | 3 |
| 34 |  |  |  | C-023 | Reform You | P-11 | Reformas y obras | Reformas integrales | Rivas-Vaciamadrid | https://trustlocal.es/madrid/rivas-vaciamadrid/reformas/reform-you-empresa-de-reformas-integrales-en-madrid/ | Equipo multidisciplinar de reformas | Pequeña (verificar) |  |  | Sí |  | 3 | 3 |
| 35 |  |  |  | C-024 | Powen | P-15 | Empresas y autónomos | Fotovoltaica | Madrid (Chamartín) | https://tarifasgasluz.com/autoconsumo/provincias/madrid | Instaladora FV de ámbito nacional | Grande |  |  | No | Demasiado grande: compra con equipo de IT y comité | 2 | 3 |
| 36 |  |  |  | C-025 | Talleres Paula | P-09 | Talleres de automoción | Taller mecánico independiente | Madrid | https://www.autofacil.es/talleres/2018/03/14/mejor-taller-espana/43186.html | N.º 1 del ranking Tallerator de los 50 mejores talleres (opiniones de clientes): volumen de clientes. Ranking de 2018: verificar actividad | Pequeña (verificar) |  |  | Sí |  | 5 | 4 |
| 37 |  |  |  | C-026 | Taller Marvillauto | P-09 | Talleres de automoción | Taller mecánico independiente | Madrid | https://www.autofacil.es/talleres/2018/03/14/mejor-taller-espana/43186.html | N.º 2 del ranking Tallerator: volumen de clientes. Ranking de 2018: verificar actividad | Pequeña (verificar) |  |  | Sí |  | 5 | 4 |
| 38 |  |  |  | C-027 | Brooklyn Car Service | P-09 | Talleres de automoción | Taller mecánico independiente | Alcobendas | https://www.autofacil.es/talleres/2018/03/14/mejor-taller-espana/43186.html | Top 3 del ranking Tallerator: volumen de clientes. Ranking de 2018: verificar actividad | Pequeña (verificar) |  |  | Sí |  | 5 | 4 |
| 39 |  |  |  | C-028 | Talleres Doran | P-09 | Talleres de automoción | Taller mecánico independiente | Madrid | https://www.autofacil.es/talleres/2018/03/14/mejor-taller-espana/43186.html | Top 5 del ranking Tallerator: volumen de clientes. Ranking de 2018: verificar actividad | Pequeña (verificar) |  |  | Sí |  | 5 | 4 |
| 40 |  |  |  | C-029 | Ruauto | P-09 | Talleres de automoción | Taller mecánico independiente | Madrid | https://www.autofacil.es/talleres/2018/03/14/mejor-taller-espana/43186.html | Top 10 del ranking Tallerator: volumen de clientes. Ranking de 2018: verificar actividad | Pequeña (verificar) |  |  | Sí |  | 5 | 4 |
| 41 |  |  |  | C-030 | Servi Motor Pada | P-09 | Talleres de automoción | Taller mecánico independiente | Madrid | https://www.autofacil.es/talleres/2018/03/14/mejor-taller-espana/43186.html | Top 10 del ranking Tallerator: volumen de clientes. Ranking de 2018: verificar actividad | Pequeña (verificar) |  |  | Sí |  | 5 | 4 |
| 42 |  |  |  | C-031 | Elías Motor | P-09 | Talleres de automoción | Taller mecánico independiente | Madrid (Tetuán) | https://www.motor16.com/noticias/madrid-vacaciones-talleres-revisar-coche/ | Destacado por relación calidad/precio; diagnosis informatizada | Pequeña (verificar) |  |  | Sí |  | 5 | 3 |
| 43 |  |  |  | C-032 | Fermín González Peluquería | P-07 | Peluquerías | Peluquería | Madrid (Chamberí) | https://www.treatwell.es/establecimientos/tipo-peluqueria/en-chamberi-madrid-es/ | 5.358 opiniones en Treatwell: volumen muy alto de citas. Ya reserva por Treatwell: compara con su coste actual | Pequeña (verificar) |  |  | Sí |  | 5 | 5 |
| 44 |  |  |  | C-033 | Peluquería Rocío Fernández | P-07 | Peluquerías | Peluquería | Madrid (Chamberí) | https://www.treatwell.es/establecimientos/tipo-peluqueria/en-chamberi-madrid-es/ | 1.168 opiniones en Treatwell. Ya reserva por Treatwell: compara con su coste actual | Pequeña (verificar) |  |  | Sí |  | 5 | 5 |
| 45 |  |  |  | C-034 | Peluquería Unisex Alain Roma | P-07 | Peluquerías | Peluquería | Madrid (Chamberí) | https://www.treatwell.es/establecimientos/tipo-peluqueria/en-chamberi-madrid-es/ | 1.114 opiniones. Ya reserva por Treatwell: compara con su coste actual | Pequeña (verificar) |  |  | Sí |  | 5 | 4 |
| 46 |  |  |  | C-035 | David Kunzle Fuencarral | P-07 | Peluquerías | Peluquería y estética | Madrid (Chamberí) | https://www.treatwell.es/establecimientos/tipo-peluqueria/en-chamberi-madrid-es/ | 586 opiniones en Treatwell. Ya reserva por Treatwell: compara con su coste actual | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 47 |  |  |  | C-036 | Club de Belleza Odalys | P-07 | Peluquerías | Peluquería, manicura y estética | Madrid (Chamberí) | https://www.treatwell.es/establecimientos/tipo-peluqueria/en-chamberi-madrid-es/ | 432 opiniones en Treatwell. Ya reserva por Treatwell: compara con su coste actual | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 48 |  |  |  | C-037 | B L O U Hair Expert | P-07 | Peluquerías | Coloración y cuidado del cabello | Madrid (Ríos Rosas) | https://www.treatwell.es/establecimientos/tipo-peluqueria/en-chamberi-madrid-es/ | 312 opiniones en Treatwell. Ya reserva por Treatwell: compara con su coste actual | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 49 |  |  |  | C-038 | Carina Beauty Center | P-07 | Peluquerías | Peluquería | Madrid (Gaztambide) | https://www.treatwell.es/establecimientos/tipo-peluqueria/en-chamberi-madrid-es/ | 203 opiniones en Treatwell. Ya reserva por Treatwell: compara con su coste actual | Pequeña (verificar) |  |  | Sí |  | 4 | 3 |
| 50 |  |  |  | C-039 | Coqueta Nails & Beauty | P-06 | Centros de estética | Centro de estética | Madrid (Chamberí) | https://www.treatwell.es/establecimientos/tipo-salon-de-belleza/en-chamberi-madrid-es/pagina-5/ | 2.989 opiniones en Treatwell: volumen muy alto de citas y bonos | Pequeña (verificar) |  |  | Sí |  | 5 | 5 |
| 51 |  |  |  | C-040 | Joyce Beauty Club | P-06 | Centros de estética | Centro de estética | Madrid (Chamberí) | https://www.treatwell.es/establecimiento/maria-jose-fernandez-peluqueria-y-estetica-1/ | 1.413 opiniones | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 52 |  |  |  | C-041 | Velvet Aesthetic Clinic | P-06 | Centros de estética | Centro de estética | Madrid (Lista) | https://www.treatwell.es/establecimientos/tratamiento-terapia-con-luz-led/oferta-tipo-local/en-ciudad-lineal-madrid-es/ | 1.370 opiniones; 8 años en Madrid | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 53 |  |  |  | C-042 | Sukha Centro Estético | P-06 | Centros de estética | Centro de estética | Madrid (Vallehermoso) | https://www.treatwell.es/en/places/at-nail-salon/in-vallehermoso-es/ | Estética avanzada: tratamientos con bonos | Pequeña (verificar) |  |  | Sí |  | 4 | 3 |
| 54 |  |  |  | C-043 | Milita's Estética Avanzada | P-06 | Centros de estética | Centro de estética | Madrid (Salamanca) | https://www.treatwell.es/establecimientos/tratamiento-lifting-facial-no-quirurgico/oferta-tipo-local/en-madrid-es/pagina-4/ | Centro de estética independiente | Pequeña (verificar) |  |  | Sí |  | 4 | 3 |
| 55 |  |  |  | C-044 | Mabel Aguayo Estética | P-06 | Centros de estética | Centro de estética | Madrid (Valdebebas) | https://www.treatwell.es/establecimientos/tratamiento-tratamiento-facial-para-hombre/oferta-tipo-local/en-madrid-es/pagina-6/ | Centro de estética independiente | Pequeña (verificar) |  |  | Sí |  | 4 | 3 |
| 56 |  |  |  | C-045 | Distrito 280 (boutique de entrenamiento) | P-08 | Gimnasios y deporte | Gimnasio / estudio independiente | Madrid (4 centros) | https://www.fresha.com/lp/en/bt/gym-and-fitness/in/es-madrid/almagro | 4 centros en Madrid: socios y cuotas recurrentes | Pequeña (verificar) |  |  | Sí |  | 5 | 5 |
| 57 |  |  |  | C-046 | Winfit Gimnasio | P-08 | Gimnasios y deporte | Gimnasio / estudio independiente | Madrid | https://www.fresha.com/lp/en/bt/gym-and-fitness/in/es-madrid/almagro | Centro de entrenamiento independiente | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 58 |  |  |  | C-047 | Boutique Gym | P-08 | Gimnasios y deporte | Gimnasio / estudio independiente | Madrid (Serrano 50) | https://okdiario.com/coolthelifestyle/wellness/gimnasios-madrid-entrenamiento-funcional-innovador-503552 | Planes de entrenamiento y seguimiento por socio | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 59 |  |  |  | C-048 | Owl Funcional Fitness | P-08 | Gimnasios y deporte | Gimnasio / estudio independiente | Madrid (Centro) | https://urbansportsclub.com/es/sports/functional-training/madrid | Crosstraining y funcional: clases y bonos | Pequeña (verificar) |  |  | Sí |  | 4 | 4 |
| 60 |  |  |  | C-049 | SQUARE Fitness Studio | P-08 | Gimnasios y deporte | Gimnasio / estudio independiente | Madrid (Azca) | https://urbansportsclub.com/es/venues/bikindoor | Estudio de entrenamiento funcional | Pequeña (verificar) |  |  | Sí |  | 4 | 3 |

_Se muestran 60 de 127 filas y 18 de 32 columnas._

**Fórmulas** (798, se muestran 120)

- `G12` = `IF(F12="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F12,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T12` = `IF(OR(F12="",O12="No"),"",(Q12*Ponderacion!$G$37+R12*Ponderacion!$G$38+S12*Ponderacion!$G$39)/5*100)`
- `U12` = `IF(F12="","",IF(O12="No","Excluida",IF(T12>=Ponderacion!$G$43,"A",IF(T12>=Ponderacion!$G$44,"B","C"))))`
- `V12` = `IF(OR(F12="",O12="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F12,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W12` = `IF(OR(F12="",O12="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F12,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X12` = `IF(OR(F12="",O12="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F12,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y12` = `IF(OR(F12="",O12="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F12,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G13` = `IF(F13="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F13,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T13` = `IF(OR(F13="",O13="No"),"",(Q13*Ponderacion!$G$37+R13*Ponderacion!$G$38+S13*Ponderacion!$G$39)/5*100)`
- `U13` = `IF(F13="","",IF(O13="No","Excluida",IF(T13>=Ponderacion!$G$43,"A",IF(T13>=Ponderacion!$G$44,"B","C"))))`
- `V13` = `IF(OR(F13="",O13="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F13,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W13` = `IF(OR(F13="",O13="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F13,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X13` = `IF(OR(F13="",O13="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F13,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y13` = `IF(OR(F13="",O13="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F13,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G14` = `IF(F14="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F14,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T14` = `IF(OR(F14="",O14="No"),"",(Q14*Ponderacion!$G$37+R14*Ponderacion!$G$38+S14*Ponderacion!$G$39)/5*100)`
- `U14` = `IF(F14="","",IF(O14="No","Excluida",IF(T14>=Ponderacion!$G$43,"A",IF(T14>=Ponderacion!$G$44,"B","C"))))`
- `V14` = `IF(OR(F14="",O14="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F14,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W14` = `IF(OR(F14="",O14="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F14,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X14` = `IF(OR(F14="",O14="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F14,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y14` = `IF(OR(F14="",O14="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F14,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G15` = `IF(F15="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F15,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T15` = `IF(OR(F15="",O15="No"),"",(Q15*Ponderacion!$G$37+R15*Ponderacion!$G$38+S15*Ponderacion!$G$39)/5*100)`
- `U15` = `IF(F15="","",IF(O15="No","Excluida",IF(T15>=Ponderacion!$G$43,"A",IF(T15>=Ponderacion!$G$44,"B","C"))))`
- `V15` = `IF(OR(F15="",O15="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F15,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W15` = `IF(OR(F15="",O15="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F15,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X15` = `IF(OR(F15="",O15="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F15,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y15` = `IF(OR(F15="",O15="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F15,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G16` = `IF(F16="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F16,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T16` = `IF(OR(F16="",O16="No"),"",(Q16*Ponderacion!$G$37+R16*Ponderacion!$G$38+S16*Ponderacion!$G$39)/5*100)`
- `U16` = `IF(F16="","",IF(O16="No","Excluida",IF(T16>=Ponderacion!$G$43,"A",IF(T16>=Ponderacion!$G$44,"B","C"))))`
- `V16` = `IF(OR(F16="",O16="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F16,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W16` = `IF(OR(F16="",O16="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F16,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X16` = `IF(OR(F16="",O16="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F16,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y16` = `IF(OR(F16="",O16="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F16,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G17` = `IF(F17="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F17,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T17` = `IF(OR(F17="",O17="No"),"",(Q17*Ponderacion!$G$37+R17*Ponderacion!$G$38+S17*Ponderacion!$G$39)/5*100)`
- `U17` = `IF(F17="","",IF(O17="No","Excluida",IF(T17>=Ponderacion!$G$43,"A",IF(T17>=Ponderacion!$G$44,"B","C"))))`
- `V17` = `IF(OR(F17="",O17="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F17,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W17` = `IF(OR(F17="",O17="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F17,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X17` = `IF(OR(F17="",O17="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F17,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y17` = `IF(OR(F17="",O17="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F17,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G18` = `IF(F18="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F18,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T18` = `IF(OR(F18="",O18="No"),"",(Q18*Ponderacion!$G$37+R18*Ponderacion!$G$38+S18*Ponderacion!$G$39)/5*100)`
- `U18` = `IF(F18="","",IF(O18="No","Excluida",IF(T18>=Ponderacion!$G$43,"A",IF(T18>=Ponderacion!$G$44,"B","C"))))`
- `V18` = `IF(OR(F18="",O18="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F18,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W18` = `IF(OR(F18="",O18="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F18,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X18` = `IF(OR(F18="",O18="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F18,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y18` = `IF(OR(F18="",O18="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F18,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G19` = `IF(F19="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F19,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T19` = `IF(OR(F19="",O19="No"),"",(Q19*Ponderacion!$G$37+R19*Ponderacion!$G$38+S19*Ponderacion!$G$39)/5*100)`
- `U19` = `IF(F19="","",IF(O19="No","Excluida",IF(T19>=Ponderacion!$G$43,"A",IF(T19>=Ponderacion!$G$44,"B","C"))))`
- `V19` = `IF(OR(F19="",O19="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F19,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W19` = `IF(OR(F19="",O19="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F19,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X19` = `IF(OR(F19="",O19="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F19,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y19` = `IF(OR(F19="",O19="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F19,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G20` = `IF(F20="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F20,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T20` = `IF(OR(F20="",O20="No"),"",(Q20*Ponderacion!$G$37+R20*Ponderacion!$G$38+S20*Ponderacion!$G$39)/5*100)`
- `U20` = `IF(F20="","",IF(O20="No","Excluida",IF(T20>=Ponderacion!$G$43,"A",IF(T20>=Ponderacion!$G$44,"B","C"))))`
- `V20` = `IF(OR(F20="",O20="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F20,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W20` = `IF(OR(F20="",O20="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F20,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X20` = `IF(OR(F20="",O20="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F20,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y20` = `IF(OR(F20="",O20="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F20,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G21` = `IF(F21="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F21,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T21` = `IF(OR(F21="",O21="No"),"",(Q21*Ponderacion!$G$37+R21*Ponderacion!$G$38+S21*Ponderacion!$G$39)/5*100)`
- `U21` = `IF(F21="","",IF(O21="No","Excluida",IF(T21>=Ponderacion!$G$43,"A",IF(T21>=Ponderacion!$G$44,"B","C"))))`
- `V21` = `IF(OR(F21="",O21="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F21,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W21` = `IF(OR(F21="",O21="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F21,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X21` = `IF(OR(F21="",O21="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F21,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y21` = `IF(OR(F21="",O21="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F21,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G22` = `IF(F22="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F22,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T22` = `IF(OR(F22="",O22="No"),"",(Q22*Ponderacion!$G$37+R22*Ponderacion!$G$38+S22*Ponderacion!$G$39)/5*100)`
- `U22` = `IF(F22="","",IF(O22="No","Excluida",IF(T22>=Ponderacion!$G$43,"A",IF(T22>=Ponderacion!$G$44,"B","C"))))`
- `V22` = `IF(OR(F22="",O22="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F22,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W22` = `IF(OR(F22="",O22="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F22,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X22` = `IF(OR(F22="",O22="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F22,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y22` = `IF(OR(F22="",O22="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F22,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G23` = `IF(F23="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F23,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T23` = `IF(OR(F23="",O23="No"),"",(Q23*Ponderacion!$G$37+R23*Ponderacion!$G$38+S23*Ponderacion!$G$39)/5*100)`
- `U23` = `IF(F23="","",IF(O23="No","Excluida",IF(T23>=Ponderacion!$G$43,"A",IF(T23>=Ponderacion!$G$44,"B","C"))))`
- `V23` = `IF(OR(F23="",O23="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F23,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W23` = `IF(OR(F23="",O23="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F23,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X23` = `IF(OR(F23="",O23="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F23,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y23` = `IF(OR(F23="",O23="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F23,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G24` = `IF(F24="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F24,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T24` = `IF(OR(F24="",O24="No"),"",(Q24*Ponderacion!$G$37+R24*Ponderacion!$G$38+S24*Ponderacion!$G$39)/5*100)`
- `U24` = `IF(F24="","",IF(O24="No","Excluida",IF(T24>=Ponderacion!$G$43,"A",IF(T24>=Ponderacion!$G$44,"B","C"))))`
- `V24` = `IF(OR(F24="",O24="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F24,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W24` = `IF(OR(F24="",O24="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F24,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X24` = `IF(OR(F24="",O24="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F24,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y24` = `IF(OR(F24="",O24="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F24,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G25` = `IF(F25="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F25,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T25` = `IF(OR(F25="",O25="No"),"",(Q25*Ponderacion!$G$37+R25*Ponderacion!$G$38+S25*Ponderacion!$G$39)/5*100)`
- `U25` = `IF(F25="","",IF(O25="No","Excluida",IF(T25>=Ponderacion!$G$43,"A",IF(T25>=Ponderacion!$G$44,"B","C"))))`
- `V25` = `IF(OR(F25="",O25="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F25,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W25` = `IF(OR(F25="",O25="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F25,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X25` = `IF(OR(F25="",O25="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F25,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y25` = `IF(OR(F25="",O25="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F25,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G26` = `IF(F26="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F26,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T26` = `IF(OR(F26="",O26="No"),"",(Q26*Ponderacion!$G$37+R26*Ponderacion!$G$38+S26*Ponderacion!$G$39)/5*100)`
- `U26` = `IF(F26="","",IF(O26="No","Excluida",IF(T26>=Ponderacion!$G$43,"A",IF(T26>=Ponderacion!$G$44,"B","C"))))`
- `V26` = `IF(OR(F26="",O26="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F26,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W26` = `IF(OR(F26="",O26="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F26,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X26` = `IF(OR(F26="",O26="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F26,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y26` = `IF(OR(F26="",O26="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F26,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G27` = `IF(F27="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F27,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T27` = `IF(OR(F27="",O27="No"),"",(Q27*Ponderacion!$G$37+R27*Ponderacion!$G$38+S27*Ponderacion!$G$39)/5*100)`
- `U27` = `IF(F27="","",IF(O27="No","Excluida",IF(T27>=Ponderacion!$G$43,"A",IF(T27>=Ponderacion!$G$44,"B","C"))))`
- `V27` = `IF(OR(F27="",O27="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F27,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W27` = `IF(OR(F27="",O27="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F27,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X27` = `IF(OR(F27="",O27="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F27,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y27` = `IF(OR(F27="",O27="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F27,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G28` = `IF(F28="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F28,Oferta_Programas!$D$23:$D$38,0)),""))`
- `T28` = `IF(OR(F28="",O28="No"),"",(Q28*Ponderacion!$G$37+R28*Ponderacion!$G$38+S28*Ponderacion!$G$39)/5*100)`
- `U28` = `IF(F28="","",IF(O28="No","Excluida",IF(T28>=Ponderacion!$G$43,"A",IF(T28>=Ponderacion!$G$44,"B","C"))))`
- `V28` = `IF(OR(F28="",O28="No"),"",IFERROR(INDEX(Oferta_Programas!$F$23:$F$38,MATCH(F28,Oferta_Programas!$D$23:$D$38,0)),""))`
- `W28` = `IF(OR(F28="",O28="No"),0,IFERROR(INDEX(Oferta_Programas!$I$23:$I$38,MATCH(F28,Oferta_Programas!$D$23:$D$38,0)),0))`
- `X28` = `IF(OR(F28="",O28="No"),0,IFERROR(INDEX(Oferta_Programas!$J$23:$J$38,MATCH(F28,Oferta_Programas!$D$23:$D$38,0)),0))`
- `Y28` = `IF(OR(F28="",O28="No"),0,IFERROR(INDEX(Oferta_Programas!$U$23:$U$38,MATCH(F28,Oferta_Programas!$D$23:$D$38,0)),0))`
- `G29` = `IF(F29="","",IFERROR(INDEX(Oferta_Programas!$E$23:$E$38,MATCH(F29,Oferta_Programas!$D$23:$D$38,0)),""))`

## Hoja «Embudo»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  | Embudo comercial |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  | Se actualiza solo con la columna "Estado" de Clientes. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  | x |  | Embudo por estado y programa |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  | Estado | Total | P-01 | P-02 | P-03 | P-04 | P-05 | P-06 | P-07 | P-08 | P-09 | P-10 | P-11 | P-12 | P-13 |
| 12 |  |  |  | Sin contactar | 91 | 5 | 6 | 6 | 6 | 6 | 6 | 7 | 7 | 7 | 5 | 11 | 7 | 0 |
| 13 |  |  |  | Contactado | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 14 |  |  |  | Reunión agendada | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 15 |  |  |  | Diagnóstico hecho | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 16 |  |  |  | Propuesta enviada | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 17 |  |  |  | Piloto | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 18 |  |  |  | Ganado | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 19 |  |  |  | Perdido | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 20 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 21 |  |  |  | Empresas en perfil | 91 | 5 | 6 | 6 | 6 | 6 | 6 | 7 | 7 | 7 | 5 | 11 | 7 | 0 |
| 22 |  |  |  | Excluidas | 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 23 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 24 |  | x |  | Empresas en perfil por prioridad |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 25 |  |  |  | Prioridad | Total | P-01 | P-02 | P-03 | P-04 | P-05 | P-06 | P-07 | P-08 | P-09 | P-10 | P-11 | P-12 | P-13 |
| 26 |  |  |  | A | 27 | 0 | 0 | 0 | 0 | 2 | 1 | 3 | 1 | 6 | 2 | 4 | 7 | 0 |
| 27 |  |  |  | B | 59 | 5 | 6 | 6 | 6 | 4 | 5 | 4 | 5 | 1 | 3 | 5 | 0 | 0 |
| 28 |  |  |  | C | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 2 | 0 | 0 |
| 29 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 30 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 31 |  | x |  | Actividad semanal de captación (rellenar cada domingo) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 32 |  |  |  | Semana (lunes) | Canal | Contactos | Respuestas | Reuniones | Tasa de respuesta | Tasa de reunión | Contactos por reunión |  |  |  |  |  |  |  |
| 33 |  |  |  | 46356 |  |  |  |  | 0 | 0 | =IF(N(H33)=0,"",F33/H33) |  |  |  |  |  |  |  |
| 34 |  |  |  | 46363 |  |  |  |  | 0 | 0 | =IF(N(H34)=0,"",F34/H34) |  |  |  |  |  |  |  |
| 35 |  |  |  | 46370 |  |  |  |  | 0 | 0 | =IF(N(H35)=0,"",F35/H35) |  |  |  |  |  |  |  |
| 36 |  |  |  | 46377 |  |  |  |  | 0 | 0 | =IF(N(H36)=0,"",F36/H36) |  |  |  |  |  |  |  |
| 37 |  |  |  | 46384 |  |  |  |  | 0 | 0 | =IF(N(H37)=0,"",F37/H37) |  |  |  |  |  |  |  |
| 38 |  |  |  | 46391 |  |  |  |  | 0 | 0 | =IF(N(H38)=0,"",F38/H38) |  |  |  |  |  |  |  |
| 39 |  |  |  | 46398 |  |  |  |  | 0 | 0 | =IF(N(H39)=0,"",F39/H39) |  |  |  |  |  |  |  |
| 40 |  |  |  | 46405 |  |  |  |  | 0 | 0 | =IF(N(H40)=0,"",F40/H40) |  |  |  |  |  |  |  |
| 41 |  |  |  | 46412 |  |  |  |  | 0 | 0 | =IF(N(H41)=0,"",F41/H41) |  |  |  |  |  |  |  |
| 42 |  |  |  | 46419 |  |  |  |  | 0 | 0 | =IF(N(H42)=0,"",F42/H42) |  |  |  |  |  |  |  |
| 43 |  |  |  | Total |  | 0 | 0 | 0 | 0 | 0 | =IF(H43=0,"",F43/H43) |  |  |  |  |  |  |  |
| 44 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 45 |  | x |  | Fin de página |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

_Se muestran 45 de 45 filas y 18 de 23 columnas._

**Fórmulas** (258, se muestran 120)

- `E12` = `COUNTIF(Clientes!$AB$12:$AB$125,D12)`
- `F12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-01")`
- `G12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-02")`
- `H12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-03")`
- `I12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-04")`
- `J12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-05")`
- `K12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-06")`
- `L12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-07")`
- `M12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-08")`
- `N12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-09")`
- `O12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-10")`
- `P12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-11")`
- `Q12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-12")`
- `R12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-13")`
- `S12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-14")`
- `T12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-15")`
- `U12` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D12,Clientes!$F$12:$F$125,"P-16")`
- `V12` = `SUMIF(Clientes!$AB$12:$AB$125,D12,Clientes!$Y$12:$Y$125)`
- `W12` = `IF($E$21=0,0,E12/$E$21)`
- `E13` = `COUNTIF(Clientes!$AB$12:$AB$125,D13)`
- `F13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-01")`
- `G13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-02")`
- `H13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-03")`
- `I13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-04")`
- `J13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-05")`
- `K13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-06")`
- `L13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-07")`
- `M13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-08")`
- `N13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-09")`
- `O13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-10")`
- `P13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-11")`
- `Q13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-12")`
- `R13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-13")`
- `S13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-14")`
- `T13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-15")`
- `U13` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D13,Clientes!$F$12:$F$125,"P-16")`
- `V13` = `SUMIF(Clientes!$AB$12:$AB$125,D13,Clientes!$Y$12:$Y$125)`
- `W13` = `IF($E$21=0,0,E13/$E$21)`
- `E14` = `COUNTIF(Clientes!$AB$12:$AB$125,D14)`
- `F14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-01")`
- `G14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-02")`
- `H14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-03")`
- `I14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-04")`
- `J14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-05")`
- `K14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-06")`
- `L14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-07")`
- `M14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-08")`
- `N14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-09")`
- `O14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-10")`
- `P14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-11")`
- `Q14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-12")`
- `R14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-13")`
- `S14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-14")`
- `T14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-15")`
- `U14` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D14,Clientes!$F$12:$F$125,"P-16")`
- `V14` = `SUMIF(Clientes!$AB$12:$AB$125,D14,Clientes!$Y$12:$Y$125)`
- `W14` = `IF($E$21=0,0,E14/$E$21)`
- `E15` = `COUNTIF(Clientes!$AB$12:$AB$125,D15)`
- `F15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-01")`
- `G15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-02")`
- `H15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-03")`
- `I15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-04")`
- `J15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-05")`
- `K15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-06")`
- `L15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-07")`
- `M15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-08")`
- `N15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-09")`
- `O15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-10")`
- `P15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-11")`
- `Q15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-12")`
- `R15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-13")`
- `S15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-14")`
- `T15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-15")`
- `U15` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D15,Clientes!$F$12:$F$125,"P-16")`
- `V15` = `SUMIF(Clientes!$AB$12:$AB$125,D15,Clientes!$Y$12:$Y$125)`
- `W15` = `IF($E$21=0,0,E15/$E$21)`
- `E16` = `COUNTIF(Clientes!$AB$12:$AB$125,D16)`
- `F16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-01")`
- `G16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-02")`
- `H16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-03")`
- `I16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-04")`
- `J16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-05")`
- `K16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-06")`
- `L16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-07")`
- `M16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-08")`
- `N16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-09")`
- `O16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-10")`
- `P16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-11")`
- `Q16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-12")`
- `R16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-13")`
- `S16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-14")`
- `T16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-15")`
- `U16` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D16,Clientes!$F$12:$F$125,"P-16")`
- `V16` = `SUMIF(Clientes!$AB$12:$AB$125,D16,Clientes!$Y$12:$Y$125)`
- `W16` = `IF($E$21=0,0,E16/$E$21)`
- `E17` = `COUNTIF(Clientes!$AB$12:$AB$125,D17)`
- `F17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-01")`
- `G17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-02")`
- `H17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-03")`
- `I17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-04")`
- `J17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-05")`
- `K17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-06")`
- `L17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-07")`
- `M17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-08")`
- `N17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-09")`
- `O17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-10")`
- `P17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-11")`
- `Q17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-12")`
- `R17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-13")`
- `S17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-14")`
- `T17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-15")`
- `U17` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D17,Clientes!$F$12:$F$125,"P-16")`
- `V17` = `SUMIF(Clientes!$AB$12:$AB$125,D17,Clientes!$Y$12:$Y$125)`
- `W17` = `IF($E$21=0,0,E17/$E$21)`
- `E18` = `COUNTIF(Clientes!$AB$12:$AB$125,D18)`
- `F18` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D18,Clientes!$F$12:$F$125,"P-01")`
- `G18` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D18,Clientes!$F$12:$F$125,"P-02")`
- `H18` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D18,Clientes!$F$12:$F$125,"P-03")`
- `I18` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D18,Clientes!$F$12:$F$125,"P-04")`
- `J18` = `COUNTIFS(Clientes!$AB$12:$AB$125,$D18,Clientes!$F$12:$F$125,"P-05")`

## Hoja «Ficha_Plantilla»

|   | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |
| 4 |  | Ficha de empresa |  |  |  |  |  |
| 5 |  | Escribe el ID de Clientes en B3: los datos de la sección 1 se rellenan solos. El resto se completa tras cada reunión. |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |
| 10 |  | x |  | Empresa |  |  |  |
| 11 |  |  |  | ID empresa |  |  |  |
| 12 |  |  |  |  |  |  |  |
| 13 |  | x |  | 1. Datos de la lista |  |  |  |
| 14 |  |  |  | Empresa | =IF($E$11="","",IFERROR(INDEX(Clientes!$E$12:$E$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 15 |  |  |  | Programa (ID) | =IF($E$11="","",IFERROR(INDEX(Clientes!$F$12:$F$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 16 |  |  |  | Sector | =IF($E$11="","",IFERROR(INDEX(Clientes!$G$12:$G$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 17 |  |  |  | Municipio | =IF($E$11="","",IFERROR(INDEX(Clientes!$I$12:$I$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 18 |  |  |  | Fuente | =IF($E$11="","",IFERROR(INDEX(Clientes!$J$12:$J$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 19 |  |  |  | Señal de encaje | =IF($E$11="","",IFERROR(INDEX(Clientes!$K$12:$K$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 20 |  |  |  | Tamaño (dato público) | =IF($E$11="","",IFERROR(INDEX(Clientes!$L$12:$L$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 21 |  |  |  | Puntuación | =IF($E$11="","",IFERROR(INDEX(Clientes!$T$12:$T$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 22 |  |  |  | Prioridad | =IF($E$11="","",IFERROR(INDEX(Clientes!$U$12:$U$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 23 |  |  |  | Programa a ofrecer | =IF($E$11="","",IFERROR(INDEX(Clientes!$V$12:$V$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 24 |  |  |  | Licencia (€) | =IF($E$11="","",IFERROR(INDEX(Clientes!$W$12:$W$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 25 |  |  |  | Mantenimiento anual (€) | =IF($E$11="","",IFERROR(INDEX(Clientes!$X$12:$X$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 26 |  |  |  | Estado | =IF($E$11="","",IFERROR(INDEX(Clientes!$AB$12:$AB$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado")) |  |  |
| 27 |  |  |  |  |  |  |  |
| 28 |  | x |  | 2. Datos a completar |  |  |  |
| 29 |  |  |  | Empleados |  |  |  |
| 30 |  |  |  | Facturación (€) |  |  |  |
| 31 |  |  |  | Software de gestión que usan hoy (y cuánto pagan) |  |  |  |
| 32 |  |  |  | Decisor (cargo) |  |  |  |
| 33 |  |  |  | Cómo llegamos (canal) |  |  |  |
| 34 |  |  |  | Fecha de la primera reunión |  |  |  |
| 35 |  |  |  | Quién asistió por nuestra parte |  |  |  |
| 36 |  |  |  |  |  |  |  |
| 37 |  | x |  | 3. Proceso actual |  |  |  |
| 38 |  |  |  | Paso 1 |  |  |  |
| 39 |  |  |  | Paso 2 |  |  |  |
| 40 |  |  |  | Paso 3 |  |  |  |
| 41 |  |  |  | Paso 4 |  |  |  |
| 42 |  |  |  | Paso 5 |  |  |  |
| 43 |  |  |  | Quién lo hace |  |  |  |
| 44 |  |  |  | Herramientas que usa |  |  |  |
| 45 |  |  |  | Qué sale mal y cuánto cuesta |  |  |  |
| 46 |  |  |  |  |  |  |  |
| 47 |  | x |  | 4. Cuantificación |  |  |  |
| 48 |  |  |  | Horas al mes en el proceso |  |  |  |
| 49 |  |  |  | Coste hora (€) |  |  |  |
| 50 |  |  |  | % automatizable |  |  |  |
| 51 |  |  |  | Coste anual del problema (€) | 0 |  |  |
| 52 |  |  |  | Ahorro mensual (€) | 0 |  |  |
| 53 |  |  |  | Coste año 1 de nuestra oferta (€) | 0 |  |  |
| 54 |  |  |  | ROI año 1 (x) | 0 |  |  |
| 55 |  |  |  | Payback (meses) | No recupera |  |  |
| 56 |  |  |  | Nota C1 resultante (escala de Ponderacion) | =IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1)) |  |  |
| 57 |  |  |  |  |  |  |  |
| 58 |  | x |  | 5. Propuesta |  |  |  |
| 59 |  |  |  | Alcance del piloto |  |  |  |
| 60 |  |  |  | Precio del piloto (€) |  |  |  |

_Se muestran 60 de 85 filas y 7 de 7 columnas._

**Fórmulas** (19)

- `E14` = `IF($E$11="","",IFERROR(INDEX(Clientes!$E$12:$E$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E15` = `IF($E$11="","",IFERROR(INDEX(Clientes!$F$12:$F$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E16` = `IF($E$11="","",IFERROR(INDEX(Clientes!$G$12:$G$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E17` = `IF($E$11="","",IFERROR(INDEX(Clientes!$I$12:$I$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E18` = `IF($E$11="","",IFERROR(INDEX(Clientes!$J$12:$J$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E19` = `IF($E$11="","",IFERROR(INDEX(Clientes!$K$12:$K$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E20` = `IF($E$11="","",IFERROR(INDEX(Clientes!$L$12:$L$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E21` = `IF($E$11="","",IFERROR(INDEX(Clientes!$T$12:$T$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E22` = `IF($E$11="","",IFERROR(INDEX(Clientes!$U$12:$U$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E23` = `IF($E$11="","",IFERROR(INDEX(Clientes!$V$12:$V$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E24` = `IF($E$11="","",IFERROR(INDEX(Clientes!$W$12:$W$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E25` = `IF($E$11="","",IFERROR(INDEX(Clientes!$X$12:$X$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E26` = `IF($E$11="","",IFERROR(INDEX(Clientes!$AB$12:$AB$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E51` = `N(E48)*N(E49)*12`
- `E52` = `N(E48)*N(E49)*N(E50)`
- `E53` = `N(E24)`
- `E54` = `IF(E53=0,0,E52*12/E53)`
- `E55` = `IF(N(E52)<=0,"No recupera",N(E24)/E52)`
- `E56` = `IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1))`

## Hoja «Emp_01»

|   | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |
| 4 |  | Ficha de empresa |  |  |  |  |  |
| 5 |  | Escribe el ID de Clientes en B3: los datos de la sección 1 se rellenan solos. El resto se completa tras cada reunión. |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |
| 10 |  | x |  | Empresa |  |  |  |
| 11 |  |  |  | ID empresa | C-001 |  |  |
| 12 |  |  |  |  |  |  |  |
| 13 |  | x |  | 1. Datos de la lista |  |  |  |
| 14 |  |  |  | Empresa | Konservo Construcciones y Reformas |  |  |
| 15 |  |  |  | Programa (ID) | P-11 |  |  |
| 16 |  |  |  | Sector | Reformas y obras |  |  |
| 17 |  |  |  | Municipio | Madrid |  |  |
| 18 |  |  |  | Fuente | https://www.habitissimo.es/pro/konsumo-construcciones-y-reformas |  |  |
| 19 |  |  |  | Señal de encaje | 114 valoraciones en 9 años: volumen alto de presupuestos |  |  |
| 20 |  |  |  | Tamaño (dato público) | Pequeña-mediana (verificar) |  |  |
| 21 |  |  |  | Puntuación | 100 |  |  |
| 22 |  |  |  | Prioridad | A |  |  |
| 23 |  |  |  | Programa a ofrecer | Reformas |  |  |
| 24 |  |  |  | Licencia (€) | 990 |  |  |
| 25 |  |  |  | Mantenimiento anual (€) | 198 |  |  |
| 26 |  |  |  | Estado | Sin contactar |  |  |
| 27 |  |  |  |  |  |  |  |
| 28 |  | x |  | 2. Datos a completar |  |  |  |
| 29 |  |  |  | Empleados |  |  |  |
| 30 |  |  |  | Facturación (€) |  |  |  |
| 31 |  |  |  | Software de gestión que usan hoy (y cuánto pagan) |  |  |  |
| 32 |  |  |  | Decisor (cargo) |  |  |  |
| 33 |  |  |  | Cómo llegamos (canal) |  |  |  |
| 34 |  |  |  | Fecha de la primera reunión |  |  |  |
| 35 |  |  |  | Quién asistió por nuestra parte |  |  |  |
| 36 |  |  |  |  |  |  |  |
| 37 |  | x |  | 3. Proceso actual |  |  |  |
| 38 |  |  |  | Paso 1 |  |  |  |
| 39 |  |  |  | Paso 2 |  |  |  |
| 40 |  |  |  | Paso 3 |  |  |  |
| 41 |  |  |  | Paso 4 |  |  |  |
| 42 |  |  |  | Paso 5 |  |  |  |
| 43 |  |  |  | Quién lo hace |  |  |  |
| 44 |  |  |  | Herramientas que usa |  |  |  |
| 45 |  |  |  | Qué sale mal y cuánto cuesta |  |  |  |
| 46 |  |  |  |  |  |  |  |
| 47 |  | x |  | 4. Cuantificación |  |  |  |
| 48 |  |  |  | Horas al mes en el proceso |  |  |  |
| 49 |  |  |  | Coste hora (€) |  |  |  |
| 50 |  |  |  | % automatizable |  |  |  |
| 51 |  |  |  | Coste anual del problema (€) | 0 |  |  |
| 52 |  |  |  | Ahorro mensual (€) | 0 |  |  |
| 53 |  |  |  | Coste año 1 de nuestra oferta (€) | 990 |  |  |
| 54 |  |  |  | ROI año 1 (x) | 0 |  |  |
| 55 |  |  |  | Payback (meses) | No recupera |  |  |
| 56 |  |  |  | Nota C1 resultante (escala de Ponderacion) | =IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1)) |  |  |
| 57 |  |  |  |  |  |  |  |
| 58 |  | x |  | 5. Propuesta |  |  |  |
| 59 |  |  |  | Alcance del piloto |  |  |  |
| 60 |  |  |  | Precio del piloto (€) |  |  |  |

_Se muestran 60 de 85 filas y 7 de 7 columnas._

**Fórmulas** (19)

- `E14` = `IF($E$11="","",IFERROR(INDEX(Clientes!$E$12:$E$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E15` = `IF($E$11="","",IFERROR(INDEX(Clientes!$F$12:$F$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E16` = `IF($E$11="","",IFERROR(INDEX(Clientes!$G$12:$G$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E17` = `IF($E$11="","",IFERROR(INDEX(Clientes!$I$12:$I$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E18` = `IF($E$11="","",IFERROR(INDEX(Clientes!$J$12:$J$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E19` = `IF($E$11="","",IFERROR(INDEX(Clientes!$K$12:$K$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E20` = `IF($E$11="","",IFERROR(INDEX(Clientes!$L$12:$L$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E21` = `IF($E$11="","",IFERROR(INDEX(Clientes!$T$12:$T$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E22` = `IF($E$11="","",IFERROR(INDEX(Clientes!$U$12:$U$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E23` = `IF($E$11="","",IFERROR(INDEX(Clientes!$V$12:$V$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E24` = `IF($E$11="","",IFERROR(INDEX(Clientes!$W$12:$W$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E25` = `IF($E$11="","",IFERROR(INDEX(Clientes!$X$12:$X$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E26` = `IF($E$11="","",IFERROR(INDEX(Clientes!$AB$12:$AB$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E51` = `N(E48)*N(E49)*12`
- `E52` = `N(E48)*N(E49)*N(E50)`
- `E53` = `N(E24)`
- `E54` = `IF(E53=0,0,E52*12/E53)`
- `E55` = `IF(N(E52)<=0,"No recupera",N(E24)/E52)`
- `E56` = `IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1))`

## Hoja «Emp_02»

|   | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |
| 4 |  | Ficha de empresa |  |  |  |  |  |
| 5 |  | Escribe el ID de Clientes en B3: los datos de la sección 1 se rellenan solos. El resto se completa tras cada reunión. |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |
| 10 |  | x |  | Empresa |  |  |  |
| 11 |  |  |  | ID empresa | C-002 |  |  |
| 12 |  |  |  |  |  |  |  |
| 13 |  | x |  | 1. Datos de la lista |  |  |  |
| 14 |  |  |  | Empresa | Reformas y Construcciones Garre S.L.U. |  |  |
| 15 |  |  |  | Programa (ID) | P-11 |  |  |
| 16 |  |  |  | Sector | Reformas y obras |  |  |
| 17 |  |  |  | Municipio | Madrid |  |  |
| 18 |  |  |  | Fuente | https://www.habitissimo.es/pro/jlpuente |  |  |
| 19 |  |  |  | Señal de encaje | 119 opiniones; reseñas citan el presupuesto inicial como factor de decisión |  |  |
| 20 |  |  |  | Tamaño (dato público) | Pequeña-mediana (verificar) |  |  |
| 21 |  |  |  | Puntuación | 100 |  |  |
| 22 |  |  |  | Prioridad | A |  |  |
| 23 |  |  |  | Programa a ofrecer | Reformas |  |  |
| 24 |  |  |  | Licencia (€) | 990 |  |  |
| 25 |  |  |  | Mantenimiento anual (€) | 198 |  |  |
| 26 |  |  |  | Estado | Sin contactar |  |  |
| 27 |  |  |  |  |  |  |  |
| 28 |  | x |  | 2. Datos a completar |  |  |  |
| 29 |  |  |  | Empleados |  |  |  |
| 30 |  |  |  | Facturación (€) |  |  |  |
| 31 |  |  |  | Software de gestión que usan hoy (y cuánto pagan) |  |  |  |
| 32 |  |  |  | Decisor (cargo) |  |  |  |
| 33 |  |  |  | Cómo llegamos (canal) |  |  |  |
| 34 |  |  |  | Fecha de la primera reunión |  |  |  |
| 35 |  |  |  | Quién asistió por nuestra parte |  |  |  |
| 36 |  |  |  |  |  |  |  |
| 37 |  | x |  | 3. Proceso actual |  |  |  |
| 38 |  |  |  | Paso 1 |  |  |  |
| 39 |  |  |  | Paso 2 |  |  |  |
| 40 |  |  |  | Paso 3 |  |  |  |
| 41 |  |  |  | Paso 4 |  |  |  |
| 42 |  |  |  | Paso 5 |  |  |  |
| 43 |  |  |  | Quién lo hace |  |  |  |
| 44 |  |  |  | Herramientas que usa |  |  |  |
| 45 |  |  |  | Qué sale mal y cuánto cuesta |  |  |  |
| 46 |  |  |  |  |  |  |  |
| 47 |  | x |  | 4. Cuantificación |  |  |  |
| 48 |  |  |  | Horas al mes en el proceso |  |  |  |
| 49 |  |  |  | Coste hora (€) |  |  |  |
| 50 |  |  |  | % automatizable |  |  |  |
| 51 |  |  |  | Coste anual del problema (€) | 0 |  |  |
| 52 |  |  |  | Ahorro mensual (€) | 0 |  |  |
| 53 |  |  |  | Coste año 1 de nuestra oferta (€) | 990 |  |  |
| 54 |  |  |  | ROI año 1 (x) | 0 |  |  |
| 55 |  |  |  | Payback (meses) | No recupera |  |  |
| 56 |  |  |  | Nota C1 resultante (escala de Ponderacion) | =IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1)) |  |  |
| 57 |  |  |  |  |  |  |  |
| 58 |  | x |  | 5. Propuesta |  |  |  |
| 59 |  |  |  | Alcance del piloto |  |  |  |
| 60 |  |  |  | Precio del piloto (€) |  |  |  |

_Se muestran 60 de 85 filas y 7 de 7 columnas._

**Fórmulas** (19)

- `E14` = `IF($E$11="","",IFERROR(INDEX(Clientes!$E$12:$E$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E15` = `IF($E$11="","",IFERROR(INDEX(Clientes!$F$12:$F$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E16` = `IF($E$11="","",IFERROR(INDEX(Clientes!$G$12:$G$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E17` = `IF($E$11="","",IFERROR(INDEX(Clientes!$I$12:$I$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E18` = `IF($E$11="","",IFERROR(INDEX(Clientes!$J$12:$J$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E19` = `IF($E$11="","",IFERROR(INDEX(Clientes!$K$12:$K$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E20` = `IF($E$11="","",IFERROR(INDEX(Clientes!$L$12:$L$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E21` = `IF($E$11="","",IFERROR(INDEX(Clientes!$T$12:$T$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E22` = `IF($E$11="","",IFERROR(INDEX(Clientes!$U$12:$U$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E23` = `IF($E$11="","",IFERROR(INDEX(Clientes!$V$12:$V$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E24` = `IF($E$11="","",IFERROR(INDEX(Clientes!$W$12:$W$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E25` = `IF($E$11="","",IFERROR(INDEX(Clientes!$X$12:$X$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E26` = `IF($E$11="","",IFERROR(INDEX(Clientes!$AB$12:$AB$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E51` = `N(E48)*N(E49)*12`
- `E52` = `N(E48)*N(E49)*N(E50)`
- `E53` = `N(E24)`
- `E54` = `IF(E53=0,0,E52*12/E53)`
- `E55` = `IF(N(E52)<=0,"No recupera",N(E24)/E52)`
- `E56` = `IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1))`

## Hoja «Emp_03»

|   | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |
| 4 |  | Ficha de empresa |  |  |  |  |  |
| 5 |  | Escribe el ID de Clientes en B3: los datos de la sección 1 se rellenan solos. El resto se completa tras cada reunión. |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |
| 10 |  | x |  | Empresa |  |  |  |
| 11 |  |  |  | ID empresa | C-003 |  |  |
| 12 |  |  |  |  |  |  |  |
| 13 |  | x |  | 1. Datos de la lista |  |  |  |
| 14 |  |  |  | Empresa | Tecnobrax |  |  |
| 15 |  |  |  | Programa (ID) | P-11 |  |  |
| 16 |  |  |  | Sector | Reformas y obras |  |  |
| 17 |  |  |  | Municipio | Madrid |  |  |
| 18 |  |  |  | Fuente | https://www.habitissimo.es/pro/obras-y-reformas-sanchez |  |  |
| 19 |  |  |  | Señal de encaje | 101 opiniones; una reseña indica visita y presupuesto en menos de una semana (proceso de presupuesto crítico) |  |  |
| 20 |  |  |  | Tamaño (dato público) | Pequeña-mediana (verificar) |  |  |
| 21 |  |  |  | Puntuación | 100 |  |  |
| 22 |  |  |  | Prioridad | A |  |  |
| 23 |  |  |  | Programa a ofrecer | Reformas |  |  |
| 24 |  |  |  | Licencia (€) | 990 |  |  |
| 25 |  |  |  | Mantenimiento anual (€) | 198 |  |  |
| 26 |  |  |  | Estado | Sin contactar |  |  |
| 27 |  |  |  |  |  |  |  |
| 28 |  | x |  | 2. Datos a completar |  |  |  |
| 29 |  |  |  | Empleados |  |  |  |
| 30 |  |  |  | Facturación (€) |  |  |  |
| 31 |  |  |  | Software de gestión que usan hoy (y cuánto pagan) |  |  |  |
| 32 |  |  |  | Decisor (cargo) |  |  |  |
| 33 |  |  |  | Cómo llegamos (canal) |  |  |  |
| 34 |  |  |  | Fecha de la primera reunión |  |  |  |
| 35 |  |  |  | Quién asistió por nuestra parte |  |  |  |
| 36 |  |  |  |  |  |  |  |
| 37 |  | x |  | 3. Proceso actual |  |  |  |
| 38 |  |  |  | Paso 1 |  |  |  |
| 39 |  |  |  | Paso 2 |  |  |  |
| 40 |  |  |  | Paso 3 |  |  |  |
| 41 |  |  |  | Paso 4 |  |  |  |
| 42 |  |  |  | Paso 5 |  |  |  |
| 43 |  |  |  | Quién lo hace |  |  |  |
| 44 |  |  |  | Herramientas que usa |  |  |  |
| 45 |  |  |  | Qué sale mal y cuánto cuesta |  |  |  |
| 46 |  |  |  |  |  |  |  |
| 47 |  | x |  | 4. Cuantificación |  |  |  |
| 48 |  |  |  | Horas al mes en el proceso |  |  |  |
| 49 |  |  |  | Coste hora (€) |  |  |  |
| 50 |  |  |  | % automatizable |  |  |  |
| 51 |  |  |  | Coste anual del problema (€) | 0 |  |  |
| 52 |  |  |  | Ahorro mensual (€) | 0 |  |  |
| 53 |  |  |  | Coste año 1 de nuestra oferta (€) | 990 |  |  |
| 54 |  |  |  | ROI año 1 (x) | 0 |  |  |
| 55 |  |  |  | Payback (meses) | No recupera |  |  |
| 56 |  |  |  | Nota C1 resultante (escala de Ponderacion) | =IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1)) |  |  |
| 57 |  |  |  |  |  |  |  |
| 58 |  | x |  | 5. Propuesta |  |  |  |
| 59 |  |  |  | Alcance del piloto |  |  |  |
| 60 |  |  |  | Precio del piloto (€) |  |  |  |

_Se muestran 60 de 85 filas y 7 de 7 columnas._

**Fórmulas** (19)

- `E14` = `IF($E$11="","",IFERROR(INDEX(Clientes!$E$12:$E$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E15` = `IF($E$11="","",IFERROR(INDEX(Clientes!$F$12:$F$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E16` = `IF($E$11="","",IFERROR(INDEX(Clientes!$G$12:$G$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E17` = `IF($E$11="","",IFERROR(INDEX(Clientes!$I$12:$I$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E18` = `IF($E$11="","",IFERROR(INDEX(Clientes!$J$12:$J$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E19` = `IF($E$11="","",IFERROR(INDEX(Clientes!$K$12:$K$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E20` = `IF($E$11="","",IFERROR(INDEX(Clientes!$L$12:$L$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E21` = `IF($E$11="","",IFERROR(INDEX(Clientes!$T$12:$T$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E22` = `IF($E$11="","",IFERROR(INDEX(Clientes!$U$12:$U$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E23` = `IF($E$11="","",IFERROR(INDEX(Clientes!$V$12:$V$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E24` = `IF($E$11="","",IFERROR(INDEX(Clientes!$W$12:$W$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E25` = `IF($E$11="","",IFERROR(INDEX(Clientes!$X$12:$X$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E26` = `IF($E$11="","",IFERROR(INDEX(Clientes!$AB$12:$AB$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E51` = `N(E48)*N(E49)*12`
- `E52` = `N(E48)*N(E49)*N(E50)`
- `E53` = `N(E24)`
- `E54` = `IF(E53=0,0,E52*12/E53)`
- `E55` = `IF(N(E52)<=0,"No recupera",N(E24)/E52)`
- `E56` = `IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1))`

## Hoja «Emp_04»

|   | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |
| 4 |  | Ficha de empresa |  |  |  |  |  |
| 5 |  | Escribe el ID de Clientes en B3: los datos de la sección 1 se rellenan solos. El resto se completa tras cada reunión. |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |
| 10 |  | x |  | Empresa |  |  |  |
| 11 |  |  |  | ID empresa | C-032 |  |  |
| 12 |  |  |  |  |  |  |  |
| 13 |  | x |  | 1. Datos de la lista |  |  |  |
| 14 |  |  |  | Empresa | Fermín González Peluquería |  |  |
| 15 |  |  |  | Programa (ID) | P-07 |  |  |
| 16 |  |  |  | Sector | Peluquerías |  |  |
| 17 |  |  |  | Municipio | Madrid (Chamberí) |  |  |
| 18 |  |  |  | Fuente | https://www.treatwell.es/establecimientos/tipo-peluqueria/en-chamberi-madrid-es/ |  |  |
| 19 |  |  |  | Señal de encaje | 5.358 opiniones en Treatwell: volumen muy alto de citas. Ya reserva por Treatwell: compara con su coste actual |  |  |
| 20 |  |  |  | Tamaño (dato público) | Pequeña (verificar) |  |  |
| 21 |  |  |  | Puntuación | 100 |  |  |
| 22 |  |  |  | Prioridad | A |  |  |
| 23 |  |  |  | Programa a ofrecer | Peluquería |  |  |
| 24 |  |  |  | Licencia (€) | 790 |  |  |
| 25 |  |  |  | Mantenimiento anual (€) | 158 |  |  |
| 26 |  |  |  | Estado | Sin contactar |  |  |
| 27 |  |  |  |  |  |  |  |
| 28 |  | x |  | 2. Datos a completar |  |  |  |
| 29 |  |  |  | Empleados |  |  |  |
| 30 |  |  |  | Facturación (€) |  |  |  |
| 31 |  |  |  | Software de gestión que usan hoy (y cuánto pagan) |  |  |  |
| 32 |  |  |  | Decisor (cargo) |  |  |  |
| 33 |  |  |  | Cómo llegamos (canal) |  |  |  |
| 34 |  |  |  | Fecha de la primera reunión |  |  |  |
| 35 |  |  |  | Quién asistió por nuestra parte |  |  |  |
| 36 |  |  |  |  |  |  |  |
| 37 |  | x |  | 3. Proceso actual |  |  |  |
| 38 |  |  |  | Paso 1 |  |  |  |
| 39 |  |  |  | Paso 2 |  |  |  |
| 40 |  |  |  | Paso 3 |  |  |  |
| 41 |  |  |  | Paso 4 |  |  |  |
| 42 |  |  |  | Paso 5 |  |  |  |
| 43 |  |  |  | Quién lo hace |  |  |  |
| 44 |  |  |  | Herramientas que usa |  |  |  |
| 45 |  |  |  | Qué sale mal y cuánto cuesta |  |  |  |
| 46 |  |  |  |  |  |  |  |
| 47 |  | x |  | 4. Cuantificación |  |  |  |
| 48 |  |  |  | Horas al mes en el proceso |  |  |  |
| 49 |  |  |  | Coste hora (€) |  |  |  |
| 50 |  |  |  | % automatizable |  |  |  |
| 51 |  |  |  | Coste anual del problema (€) | 0 |  |  |
| 52 |  |  |  | Ahorro mensual (€) | 0 |  |  |
| 53 |  |  |  | Coste año 1 de nuestra oferta (€) | 790 |  |  |
| 54 |  |  |  | ROI año 1 (x) | 0 |  |  |
| 55 |  |  |  | Payback (meses) | No recupera |  |  |
| 56 |  |  |  | Nota C1 resultante (escala de Ponderacion) | =IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1)) |  |  |
| 57 |  |  |  |  |  |  |  |
| 58 |  | x |  | 5. Propuesta |  |  |  |
| 59 |  |  |  | Alcance del piloto |  |  |  |
| 60 |  |  |  | Precio del piloto (€) |  |  |  |

_Se muestran 60 de 85 filas y 7 de 7 columnas._

**Fórmulas** (19)

- `E14` = `IF($E$11="","",IFERROR(INDEX(Clientes!$E$12:$E$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E15` = `IF($E$11="","",IFERROR(INDEX(Clientes!$F$12:$F$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E16` = `IF($E$11="","",IFERROR(INDEX(Clientes!$G$12:$G$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E17` = `IF($E$11="","",IFERROR(INDEX(Clientes!$I$12:$I$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E18` = `IF($E$11="","",IFERROR(INDEX(Clientes!$J$12:$J$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E19` = `IF($E$11="","",IFERROR(INDEX(Clientes!$K$12:$K$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E20` = `IF($E$11="","",IFERROR(INDEX(Clientes!$L$12:$L$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E21` = `IF($E$11="","",IFERROR(INDEX(Clientes!$T$12:$T$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E22` = `IF($E$11="","",IFERROR(INDEX(Clientes!$U$12:$U$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E23` = `IF($E$11="","",IFERROR(INDEX(Clientes!$V$12:$V$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E24` = `IF($E$11="","",IFERROR(INDEX(Clientes!$W$12:$W$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E25` = `IF($E$11="","",IFERROR(INDEX(Clientes!$X$12:$X$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E26` = `IF($E$11="","",IFERROR(INDEX(Clientes!$AB$12:$AB$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E51` = `N(E48)*N(E49)*12`
- `E52` = `N(E48)*N(E49)*N(E50)`
- `E53` = `N(E24)`
- `E54` = `IF(E53=0,0,E52*12/E53)`
- `E55` = `IF(N(E52)<=0,"No recupera",N(E24)/E52)`
- `E56` = `IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1))`

## Hoja «Emp_05»

|   | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |
| 4 |  | Ficha de empresa |  |  |  |  |  |
| 5 |  | Escribe el ID de Clientes en B3: los datos de la sección 1 se rellenan solos. El resto se completa tras cada reunión. |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |
| 10 |  | x |  | Empresa |  |  |  |
| 11 |  |  |  | ID empresa | C-033 |  |  |
| 12 |  |  |  |  |  |  |  |
| 13 |  | x |  | 1. Datos de la lista |  |  |  |
| 14 |  |  |  | Empresa | Peluquería Rocío Fernández |  |  |
| 15 |  |  |  | Programa (ID) | P-07 |  |  |
| 16 |  |  |  | Sector | Peluquerías |  |  |
| 17 |  |  |  | Municipio | Madrid (Chamberí) |  |  |
| 18 |  |  |  | Fuente | https://www.treatwell.es/establecimientos/tipo-peluqueria/en-chamberi-madrid-es/ |  |  |
| 19 |  |  |  | Señal de encaje | 1.168 opiniones en Treatwell. Ya reserva por Treatwell: compara con su coste actual |  |  |
| 20 |  |  |  | Tamaño (dato público) | Pequeña (verificar) |  |  |
| 21 |  |  |  | Puntuación | 100 |  |  |
| 22 |  |  |  | Prioridad | A |  |  |
| 23 |  |  |  | Programa a ofrecer | Peluquería |  |  |
| 24 |  |  |  | Licencia (€) | 790 |  |  |
| 25 |  |  |  | Mantenimiento anual (€) | 158 |  |  |
| 26 |  |  |  | Estado | Sin contactar |  |  |
| 27 |  |  |  |  |  |  |  |
| 28 |  | x |  | 2. Datos a completar |  |  |  |
| 29 |  |  |  | Empleados |  |  |  |
| 30 |  |  |  | Facturación (€) |  |  |  |
| 31 |  |  |  | Software de gestión que usan hoy (y cuánto pagan) |  |  |  |
| 32 |  |  |  | Decisor (cargo) |  |  |  |
| 33 |  |  |  | Cómo llegamos (canal) |  |  |  |
| 34 |  |  |  | Fecha de la primera reunión |  |  |  |
| 35 |  |  |  | Quién asistió por nuestra parte |  |  |  |
| 36 |  |  |  |  |  |  |  |
| 37 |  | x |  | 3. Proceso actual |  |  |  |
| 38 |  |  |  | Paso 1 |  |  |  |
| 39 |  |  |  | Paso 2 |  |  |  |
| 40 |  |  |  | Paso 3 |  |  |  |
| 41 |  |  |  | Paso 4 |  |  |  |
| 42 |  |  |  | Paso 5 |  |  |  |
| 43 |  |  |  | Quién lo hace |  |  |  |
| 44 |  |  |  | Herramientas que usa |  |  |  |
| 45 |  |  |  | Qué sale mal y cuánto cuesta |  |  |  |
| 46 |  |  |  |  |  |  |  |
| 47 |  | x |  | 4. Cuantificación |  |  |  |
| 48 |  |  |  | Horas al mes en el proceso |  |  |  |
| 49 |  |  |  | Coste hora (€) |  |  |  |
| 50 |  |  |  | % automatizable |  |  |  |
| 51 |  |  |  | Coste anual del problema (€) | 0 |  |  |
| 52 |  |  |  | Ahorro mensual (€) | 0 |  |  |
| 53 |  |  |  | Coste año 1 de nuestra oferta (€) | 790 |  |  |
| 54 |  |  |  | ROI año 1 (x) | 0 |  |  |
| 55 |  |  |  | Payback (meses) | No recupera |  |  |
| 56 |  |  |  | Nota C1 resultante (escala de Ponderacion) | =IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1)) |  |  |
| 57 |  |  |  |  |  |  |  |
| 58 |  | x |  | 5. Propuesta |  |  |  |
| 59 |  |  |  | Alcance del piloto |  |  |  |
| 60 |  |  |  | Precio del piloto (€) |  |  |  |

_Se muestran 60 de 85 filas y 7 de 7 columnas._

**Fórmulas** (19)

- `E14` = `IF($E$11="","",IFERROR(INDEX(Clientes!$E$12:$E$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E15` = `IF($E$11="","",IFERROR(INDEX(Clientes!$F$12:$F$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E16` = `IF($E$11="","",IFERROR(INDEX(Clientes!$G$12:$G$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E17` = `IF($E$11="","",IFERROR(INDEX(Clientes!$I$12:$I$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E18` = `IF($E$11="","",IFERROR(INDEX(Clientes!$J$12:$J$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E19` = `IF($E$11="","",IFERROR(INDEX(Clientes!$K$12:$K$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E20` = `IF($E$11="","",IFERROR(INDEX(Clientes!$L$12:$L$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E21` = `IF($E$11="","",IFERROR(INDEX(Clientes!$T$12:$T$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E22` = `IF($E$11="","",IFERROR(INDEX(Clientes!$U$12:$U$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E23` = `IF($E$11="","",IFERROR(INDEX(Clientes!$V$12:$V$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E24` = `IF($E$11="","",IFERROR(INDEX(Clientes!$W$12:$W$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E25` = `IF($E$11="","",IFERROR(INDEX(Clientes!$X$12:$X$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E26` = `IF($E$11="","",IFERROR(INDEX(Clientes!$AB$12:$AB$125,MATCH($E$11,Clientes!$D$12:$D$125,0)),"ID no encontrado"))`
- `E51` = `N(E48)*N(E49)*12`
- `E52` = `N(E48)*N(E49)*N(E50)`
- `E53` = `N(E24)`
- `E54` = `IF(E53=0,0,E52*12/E53)`
- `E55` = `IF(N(E52)<=0,"No recupera",N(E24)/E52)`
- `E56` = `IF(E51=0,"",MATCH(E51,Ponderacion!$E$29:$E$33,1))`

## Hoja «Fuentes»

|   | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |
| 4 |  | Fuentes |  |  |  |  |  |
| 5 |  | Consultadas el 29/11/2026 (Saasophy: 06/12/2026). Las fuentes de cada empresa están en Clientes, columna G. |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |
| 10 |  | x |  | Fuentes consultadas |  |  |  |
| 11 |  |  |  | # | Fuente | URL | Usada en |
| 12 |  |  |  | 1 | INE: DIRCE 2025 | https://ine.es/dyngs/Prensa/DIRCE2025.htm | Mercado_Datos A |
| 13 |  |  |  | 2 | INE: España en cifras, empresas | https://www.ine.es/prodyser/espa_cifras/10_EMPRESAS.pdf | Mercado_Datos A |
| 14 |  |  |  | 3 | INE: Encuesta TIC en empresas 2024-2025 | https://ine.es/dyngs/Prensa/ETICCE20241T2025.htm | Mercado_Datos B |
| 15 |  |  |  | 4 | INE: Encuesta TIC en empresas 2025-2026 | https://ine.es/dyngs/Prensa/ETICCE20251T2026.pdf | Mercado_Datos B |
| 16 |  |  |  | 5 | INE: indicadores TIC menos de 10 empleados | https://www.ine.es/uc/IpFWc4nE | Mercado_Datos B |
| 17 |  |  |  | 6 | Comunidad de Madrid: uso de IA en empresas | https://www.comunidad.madrid/node/104260 | Mercado_Datos B |
| 18 |  |  |  | 7 | elEconomista / INFORMA: corredurías en Madrid | https://empresite.eleconomista.es/PEDRO-MARTINEZ-QUEL-CORREDURIA-SEGUROS.html | Mercado_Datos C |
| 19 |  |  |  | 8 | Cuatrecasas: factura electrónica B2B | https://www.cuatrecasas.com/es/spain/fiscalidad/art/facturacion-electronica-obligatoria-b2b | Mercado_Datos D |
| 20 |  |  |  | 9 | Infoautónomos: Verifactu | https://www.infoautonomos.com/blog/verifactu-cuando-es-obligatorio-a-quien-afecta/ | Mercado_Datos D |
| 21 |  |  |  | 10 | Economist & Jurist: AI Act art. 50 | https://www.economistjurist.es/articulos-juridicos-destacados/verdades-y-mentiras-del-omnibus-tengo-que-etiquetar-el-contenido-generado-con-ia-a-partir-del-2-de-agosto-de-2026/ | Mercado_Datos D |
| 22 |  |  |  | 11 | Factorial: ayudas IA pymes | https://factorial.es/blog/?p=200752 | Mercado_Datos D |
| 23 |  |  |  | 12 | SEDIA: 40 M€ casos de uso IA | https://digital.gob.es/content/dam/portal-mtdfp/comunicacion/comunicacion_sedia/2026/2026-03-17/260317NPCasosUsoIApymes.pdf | Mercado_Datos D |
| 24 |  |  |  | 13 | Calculadornomina: convenio de oficinas 2026 | https://calculadornomina.es/convenios/oficinas-y-despachos/alicante/ | Mercado_Datos F |
| 25 |  |  |  | 14 | Indeed: salario auxiliar administrativo | https://es.indeed.com/salaries/Auxiliar-administrativo/a-Salaries | Mercado_Datos F |
| 26 |  |  |  | 15 | Saasophy: catálogo y precios de programas | https://saasophy.online/ | Oferta_Programas |
| 27 |  |  |  | 16 | Redacción Médica: dentistas colegiados 2025 | https://www.redaccionmedica.com/profesionales/20260527/espana-registra-dentistas-colegiados-un-mas-que-hace-ano/272349_0.amp.html | Mercado_Datos C |
| 28 |  |  |  | 17 | Universidad de Granada: análisis de dentistas en España | https://odontologia.ugr.es/sites/centros/odontologia/public/ficheros/analisis-dentistas-espa%C3%B1a.pdf | Mercado_Datos C |
| 29 |  |  |  | 18 | Lexpress: fisioterapeutas colegiados 2025 | https://lexpress-franchise.com/es/articulos/montar-clinica-fisioterapia/ | Mercado_Datos C |
| 30 |  |  |  | 19 | Comunidad de Madrid: 20% de los fisioterapeutas | https://www.comunidad.madrid/node/78241 | Mercado_Sizing P-02 |
| 31 |  |  |  | 20 | Infocop: psicólogos sanitarios colegiados 2025 | https://www.infocop.es/?p=73266 | Mercado_Datos C |
| 32 |  |  |  | 21 | Junta de Extremadura: profesionales sanitarios 2025 (INE) | https://www.juntaex.es/documents/77055/46718143/PSC_ND_2025_1.pdf/b85e7413-aac5-71f6-be94-0bde9aa131ae | Mercado_Datos C |
| 33 |  |  |  | 22 | DBK: clínicas veterinarias 2026 | https://www.dbk.es/en/detalle-nota/clinicas-veterinarias-2026 | Mercado_Datos C |
| 34 |  |  |  | 23 | Público: clínicas veterinarias independientes (AMVAC) | https://www.publico.es/sociedad/espana-nuevo-dorado-veterinario-inversores.html | Mercado_Sizing P-05 |
| 35 |  |  |  | 24 | Emprendedores: peluquerías y centros de belleza | https://emprendedores.es/franquicias/analisis-sectoriales/franquicia-belleza-claves-2025/ | Mercado_Datos C |
| 36 |  |  |  | 25 | DBK: gimnasios 2026 | https://www.dbk.es/en/detalle-nota/gimnasios-2026 | Mercado_Datos C |
| 37 |  |  |  | 26 | Deloitte / España Activa: sector fitness 2025 | https://www.deloitte.com/es/es/services/consulting/perspectives/informe-sector-fitness-en-espana.html | Mercado_Sizing P-08 |
| 38 |  |  |  | 27 | Híbridos y Eléctricos: talleres independientes (CETRAA) | https://www.hibridosyelectricos.com/coches/francisco-roca-cetraa-advierte-mas-30000-talleres-espana-si-no-estas-preparado-para-coches-electricos-no-puedes-seguir_84182_102.html | Mercado_Datos C |
| 39 |  |  |  | 28 | Autofácil: red de concesionarios (Faconauto) | https://www.autofacil.es/concesionarios-crecen-marcas-chinas/ | Mercado_Datos C |
| 40 |  |  |  | 29 | Forbes: viviendas turísticas mayo 2026 (INE) | https://forbes.es/forbestravel/964774/la-vivienda-turistica-cae-un-107-y-marca-uno-de-los-mayores-retrocesos-historicos/ | Mercado_Datos C |
| 41 |  |  |  | 30 | El Debate: viviendas turísticas en Madrid (INE) | https://www.eldebate.com/economia/20250719/pisos-turisticos-espana-menos-15-concentrados-madrid-barcelona-costa_318543.html | Mercado_Datos C |
| 42 |  |  |  | 31 | Ministerio de Trabajo: estadística de autónomos dic-2025 | https://www.mites.gob.es/estadisticas/AUT/AUT_12_2025.pdf | Mercado_Datos C |
| 43 |  |  |  | 32 | UPTA: afiliación RETA primer semestre 2025 | https://upta.es/wp-content/uploads/2025/07/UPTA_Informe-afiliacion-autonomos-primer-semestre-2025.pdf | Mercado_Datos C |
| 44 |  |  |  | 33 | Pabau: precios de Infomed (Gesden) | https://pabau.com/es/blog/precios-de-infomed/ | Mercado_Datos E |
| 45 |  |  |  | 34 | Pabau: precio de Clinic Cloud | https://pabau.com/es/blog/clinic-cloud-precio/ | Mercado_Datos E |
| 46 |  |  |  | 35 | Pabau: precio de Booksy | https://pabau.com/es/blog/booksy-precio/ | Mercado_Datos E |
| 47 |  |  |  | 36 | Vroomly: tarifas para talleres | https://www.vroomly.com/es/professionals/tarifs | Mercado_Datos E |
| 48 |  |  |  | 37 | Comparasoftware: Tallerio | https://www.comparasoftware.com/tallerio | Mercado_Datos E |
| 49 |  |  |  | 38 | Capterra: Iberical Vett | https://www.capterra.es/software/127429/iberical-vett | Mercado_Datos E |
| 50 |  |  |  | 39 | Hack'celeration: software de gimnasios | https://hackceleration.com/es/labs/mejor/software-gestion-gimnasios | Mercado_Datos E |
| 51 |  |  |  | 40 | Chekin: precios | https://chekin.com/pricing | Mercado_Datos E |
| 52 |  |  |  | 41 | Conversor CNAE: precios de Holded | https://www.conversoriaecnae.es/alternativas/holded | Mercado_Datos E |
| 53 |  |  |  |  |  |  |  |
| 54 |  | x |  | Fin de página |  |  |  |
