---
tipo: ficha-negocio
autor: Álvaro
fecha: 2026-12-06
estado: revisado
---
# Selección de mercado y plan de negocio de los programas (v4)

**Archivo:** [`2026-12-06-seleccion-mercado-y-plan.xlsx`](2026-12-06-seleccion-mercado-y-plan.xlsx) · **Área:** finanzas y comercial · **Decisión relacionada:** ninguna todavía (precios pendientes en [`../precios/`](../precios/README.md)).

**Historial:** la v3 de Álvaro (6/12/2026) llegó el 18/12/2026 y está en el primer commit de este archivo, tal como llegó. La v4 es la revisión de Claude del 18/12/2026, a petición de Juan. **No cambia ningún supuesto de negocio** (precios, volúmenes ni pesos). Corrige fórmulas, marca datos dudosos y añade lo que ya está construido. Cada cambio está en la hoja `Cambios_v4`.

## Qué es y para qué sirve

Responde a tres preguntas:

1. Cuáles de los 16 programas del catálogo conviene vender primero.
2. Qué tamaño tiene el mercado de cada uno.
3. Qué cuentas salen a 24 meses vendiendo licencias de pago único. Las da con PyG, balance y caja que cuadran.

También trae la lista de empresas objetivo y el embudo comercial.

## Cómo está hecho

| Sección | Hojas | Qué hace |
|---|---|---|
| Selección | `Ponderacion`, `Mercados_interesantes` | Cuatro filtros eliminatorios (F1 a F4) y siete criterios con su peso (C1 a C7). Con eso sale una nota de 0 a 100, un ranking y los tres programas elegidos. |
| Mercado | `Mercado_Datos`, `Mercado_Sizing` | Datos públicos de España con su fuente: el universo de cada programa, los precios de la competencia y el calendario legal. Con ellos calcula el TAM de España, el SAM de Madrid y los clientes del año 3. |
| Plan | `Oferta_Programas`, `UE_Programas`, `BP`, `Fin_Supuestos`, `PyG`, `Balance`, `Cash_Flow` | Trae el catálogo con precio, horas y lanzamiento, y las cuentas por licencia (CAC y LTV). Proyecta 24 meses en tres escenarios, con IVA, Impuesto de Sociedades y cobros y pagos. |
| Clientes | `Clientes`, `Embudo`, `Ficha_Plantilla`, `Emp_01` a `Emp_05` | 92 negocios reales de directorios públicos, con su puntuación y prioridad. Incluye el embudo por estado y la ficha de cada reunión. |

Las entradas van en **azul** y las fórmulas en negro. Los resultados se leen en el BP (filas 81 a 105) y en los estados financieros. El escenario se elige en `BP!F11`: 1 es conservador, 2 base y 3 optimista.

## Supuestos

| Supuesto | Valor | Tipo | Fuente o motivo |
|---|---|---|---|
| Precio de cada licencia | De 350 € a 1.690 € | Supuesto | Copiados de Saasophy, el competidor ([análisis](../../../servicios/00-analisis-competidor.md)). Varios no tiene precios propios. |
| Mantenimiento | 20 % de la licencia al año, desde el año 2 | Supuesto | Opcional. Lo contrata el 50 % el año 2 y lo renueva el 70 % el año 3. |
| Licencias al mes de un programa | 1 en los meses 1 a 6 y 2 desde el 7 | Supuesto | Sin medir. |
| Coste hora interno | 35 €/h | Supuesto | Solo para imputar tiempo: los socios no cobran sueldo. |
| Desarrollo subcontratado | 40 €/h, para lo que pasa de 86 h/mes de Juan | Supuesto | |
| Horas comerciales por licencia | 3 h, más 40 € de marketing | Supuesto | |
| Capital inicial | 4.000 € | Supuesto | |
| Costes fijos | 525 €/mes | Supuesto | Web, software, seguro de RC, gestoría, marketing y otros. |
| IVA e Impuesto de Sociedades | 21 % y 15 % | Hecho | Ley 37/1992. El 15 % es el tipo de las entidades de nueva creación. |
| Universo de cada programa | Por ejemplo, 23.000 clínicas dentales y 30.000 talleres | Hecho | Fuentes públicas citadas en `Fuentes` (INE, DBK, colegios…). |
| % construido de cada programa | De 0 % a 91 % | Hecho (v4) | Listas de terminado del repositorio a 18/12/2026, contando solo las líneas en ✔. |

## Resultados principales (v4, escenario base)

| Cifra | v3 | v4 |
|---|---|---|
| Programas elegidos | Recepcionista, Gestión, Reformas | Igual |
| Licencias vendidas en 24 meses | 211 | 211 |
| Horas de desarrollo que cuenta el BP | 2.510 | ~1.036 (se descuenta lo hecho) |
| EBITDA de caja, año 1 / año 2 | 10.540 € / 95.115 € | 13.110 € / 124.454 € |
| Resultado neto, año 1 / año 2 | 8.130 € / 80.529 € | 10.315 € / 105.467 € |
| Caja mínima | −17 € (mes 4) | −17 € (mes 4) |
| Meses en los que Juan pasa de su capacidad (año 1 / año 2) | 4 / 11 | 2 / 6 |

El balance cuadra todos los meses y la PyG concilia con el BP en las dos versiones.

## Revisión de Claude (18/12/2026)

### Corregido en la v4

1. **Ficha de empresa (`Ficha_Plantilla` y `Emp_01` a `Emp_05`, E53 y E55).** El coste del año 1 sumaba 12 veces el mantenimiento anual, como si fuera mensual. En Reformas salía 3.366 € en lugar de 990 €. El payback restaba ese importe anual al ahorro de un mes. Con eso, cualquier cliente salía «No recupera».
2. **Ranking de mercados (`Mercados_interesantes`, AF).** Veterinaria y Fit empataban a 73 puntos y compartían el puesto 8, así que no había puesto 9. Ahora desempata el ID más bajo. La selección no cambia.
3. **Precio de la competencia (`Mercados_interesantes`, AH).** Donde no hay competidor salía «0 €». Ahora sale vacío.
4. **Lo ya construido (`Oferta_Programas`, W y X, con el interruptor G20, y `BP`, filas 59 a 76).** La v3 suponía empezar cada programa de cero. En el repositorio ya están casi hechos los ocho de centros, que son un solo programa. Taller y Reformas van a medias. El BP cuenta ahora solo las horas pendientes. Con `G20 = 0` se vuelve a la v3.
5. **Fuentes de `Clientes`.** Diez empresas tienen un enlace que no es suyo. Tres de ellas apuntan al perfil de Karpa (C-009). Entre las diez están las tres primeras de la lista, que son las que tienen ficha.
   - Comprobado el 18/12/2026: los enlaces de C-001, C-002 y C-003 llevan a un listado genérico de Habitissimo.
   - Konservo (C-001) existe, pero tiene 18 opiniones, no las 114 que justifican su nota de Dolor 5.
   - Tecnobrax (C-003) tiene 100 opiniones y Garre (C-002), 119.
   - Se corrigen los enlaces de C-001 y C-003 y se marcan las diez en la columna Notas. Las puntuaciones no se tocan: las decide Álvaro.

### No corregido: decisiones para los socios

- **Los precios son los del competidor, uno a uno.** El modelo no prueba ningún precio propio. Es lo primero que hay que trabajar ([diagnóstico](../../../docs/38-diagnostico-empresa.md), §6).
- **La selección choca con lo que hay construido.** Los tres programas elegidos son Recepcionista y Gestión, que no están empezados, y Reformas, a medias. Lo casi terminado (centros) queda fuera por el filtro F4 de datos de salud o sale en los meses 25 a 28. Además, la propia hoja dice que Recepcionista pierde dinero con pago único (LTV/CAC negativo en `UE_Programas`).
  - **Propuesta:** adelantar el lanzamiento de los sectores de centros que ya pasan el umbral y no tratan datos de salud (Estética, Veterinaria y Fit, puestos 5, 8 y 9). Peluquería queda fuera porque su coste del problema (C1) es 2.
- **Mantenimiento opcional.** Con VERI*FACTU, cada cambio de ley obliga a actualizar el programa, y un 50 % de clientes sin mantenimiento no recibe esas actualizaciones.
  - **Propuesta:** que sea obligatorio el primer año, o subir la licencia y meterlo dentro.
- **Faltan costes.**
  - La revisión del abogado y del asesor fiscal (preguntas 19 y 20 de [docs/21](../../../docs/21-trabajo-nocturno.md)).
  - La declaración responsable de VERI*FACTU por versión.
  - El certificado de firma del instalador puede que esté dentro de los 180 €/mes de software. Hay que confirmarlo.
  - No se ponen cifras hasta tener presupuesto.
- **Universos de salud.** Fisio, Psicología y Nutrición cuentan colegiados, no centros. El «% en perfil» lo corrige en parte, pero es una hipótesis.
- **Caja sin colchón.** Con 4.000 € de capital, la caja toca −17 € en el mes 4. Un mes de retraso en las ventas obliga a poner más dinero.
- **Capacidad comercial.** Se suponen 3 horas de Álvaro por licencia, sin medir. Con 175 licencias el año 2, son 525 horas.

### Datos de empresas reales

`Clientes` y las fichas llevan nombres de negocios públicos, como el [estudio de 75 pymes](../../../knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/README.md). Lo que identifica a una persona no va en el repositorio. Cuando empiecen los contactos, tampoco van aquí los estados, las fechas de contacto ni las notas de reunión: van al CRM (M-014), igual que dice [`comercial/pipeline/`](../../comercial/pipeline/README.md).

## Qué falta o qué no sé

- Ningún precio, volumen ni ritmo de venta está validado con un cliente: todos tienen evidencia H.
- No se han comprobado una a una las 92 empresas. Solo se revisaron las diez con el enlace cambiado y se confirmaron tres.
- El «% construido» mide lo hecho con datos inventados. No incluye VERI*FACTU, el instalador firmado ni la revisión legal, que son lo que falta para vender.
