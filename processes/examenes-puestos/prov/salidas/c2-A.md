# NubeUno o NubeDos para el piloto · comparación para Álvaro

**De:** Proveedores (`prov`, Administración) · **Para:** Álvaro · **Fecha:** 07/12/2026 · **Estado:** borrador. Decidís los socios.
**Aviso:** los dos proveedores y todos sus datos son inventados y vienen solo de tu mensaje. No he leído términos, acuerdos de tratamiento ni listas de subencargados porque no existen ni tengo acceso a ellos. Por eso casi todos los apartados de privacidad aparecen como «no consta».

---

## 1. Conclusión

**Recomiendo NubeUno, con condiciones.** Ninguna de las dos se puede aprobar todavía.

Motivos, en una línea cada uno:
- **Datos en Alemania, sin una empresa matriz de EE. UU. que conste.** Con NubeDos, que es de EE. UU., hay que aclarar el acceso desde EE. UU. y su garantía antes de tratar datos reales (L2) y antes de vender a aseguradoras sujetas a DORA.
- **Precio previsible.** 45 € al mes con copias y salida de datos incluidas. NubeDos parte de 38 €, pero cobra copias y tráfico de salida por GB. Con el volumen que no conocemos, puede salir más cara.
- **Salir es más barato.** La salida de datos es gratuita, y eso abarata dejarla.

**Lo que nos jugamos:** unos 7 € al mes (84 € al año) si NubeDos resulta más barata con nuestro volumen real. Es poco frente al trabajo que nos ahorramos si un cliente regulado pregunta por la región y las transferencias.

**Lo que sigue sin resolver en las dos:** no se han leído sus condiciones, no hay ningún certificado ISO comprobado y no hay plan de salida con un sustituto probado. Las dos son críticas, así que **ninguna pasa a «aprobado» hasta completar la ficha** (P27).

---

## 2. Comparación rápida

| Apartado | NubeUno | NubeDos | Qué pesa más |
|---|---|---|---|
| Región de los datos | Alemania (dentro del Espacio Económico Europeo, EEE) | Irlanda (dentro del EEE) | Empate en la región. |
| Nacionalidad de la empresa | No consta | EE. UU. | NubeDos: puede haber acceso desde EE. UU. y le pueden llegar requerimientos de autoridades de EE. UU. La garantía de transferencia no consta y lo revisa Legal. |
| Acuerdo de tratamiento | No consta | No consta | Las dos están bloqueadas para datos personales. |
| Subencargados | No consta | No consta | Las dos están bloqueadas para datos personales. |
| Retención y borrado al darse de baja | No consta | No consta | Hay que preguntarlo a las dos. |
| ISO/IEC 27001 | Su web lo dice (página comercial, no vale como prueba). Alcance y caducidad: no consta | Un artículo de blog (fuente aún más débil). Alcance y caducidad: no consta | Ventaja pequeña para NubeUno porque es una fuente propia, pero ninguna está comprobada. Se lo paso a Seguridad. |
| Precio base | 45 € al mes | 38 € al mes | NubeDos cuesta 7 € menos al mes. |
| Copias | Diarias e incluidas (retención: no consta) | 0,05 € por GB (si es al mes o por cada copia: no consta) | Depende del volumen. |
| Salida de datos | Gratuita | 0,09 € por GB (si es solo para la migración o para todo el tráfico de salida: no consta) | NubeUno: salir no cuesta dinero. |
| Qué incluye (PostgreSQL gestionado, Docker, cifrado) | No consta | No consta | Lo valida Ingeniería con el stack previsto. |
| Criticidad | **Crítica**: guardaría todos los datos y, si cae, para el piloto | **Crítica**: igual | Las dos necesitan plan de salida. |

---

## 3. Coste: cuándo es más barata cada una

**Hecho:** NubeDos es más barata mientras sus copias y su tráfico de salida cuesten menos de 7 € al mes.
Equilibrio: 0,05 × GB de copias + 0,09 × GB de salida = 7 €.

**Hipótesis para ilustrar** (no conocemos nuestro volumen [POR CONFIRMAR]; supongo que el precio de las copias es por GB y mes):

| Supuesto | Copias | Salida | NubeDos | NubeUno |
|---|---|---|---|---|
| Base de 10 GB, copias de 7 días (70 GB), 10 GB de salida al mes | 3,50 € | 0,90 € | **42,40 €** | 45 € |
| Base de 10 GB, copias de 30 días (300 GB), 10 GB de salida al mes | 15 € | 0,90 € | 53,90 € | **45 €** |
| Solo copias, sin salida | Hasta 140 GB | 0 € | Más barata | Más barata a partir de 140 GB |

**Coste de salir (solo la transferencia):** 50 GB con NubeDos son 4,50 €, y con NubeUno 0 €. Con los datos del piloto, la diferencia en dinero es pequeña. El coste real de salir está en las horas de migración, que son parecidas en las dos [POR CONFIRMAR con Ingeniería].

Paso esto al Director financiero (`cfo`) para que lo calcule con el volumen real que estime Ingeniería.

---

## 4. Ficha resumida de cada proveedor (incompleta)

### NubeUno
- **Servicio y uso:** alojamiento del piloto (aplicación y base de datos). Lo pide Álvaro. Lo propone formalmente Ingeniería [POR CONFIRMAR].
- **Licencia:** servicio de pago. Si permite usarlo para dar servicio a clientes: no consta en los términos, que no se han leído.
- **Datos que recibe:** hasta L2, solo casos inventados. Desde L2, todos los datos de clientes (crítico).
- **Región y transferencias:** Alemania. Acceso desde fuera del EEE para soporte: no consta.
- **Retención y entrenamiento:** no consta. Hay que pedir la cláusula de borrado al darse de baja.
- **Subencargados y certificaciones:** subencargados: no consta. La ISO 27001 solo aparece en su web, sin alcance ni fecha: no consta.
- **Coste y límite:** 45 € al mes (tu mensaje, 07/12/2026). Límite de gasto: [POR CONFIRMAR].
- **Plan de salida:** borrador en el apartado 5.
- **Fuentes:** solo tu mensaje del 07/12/2026. Ninguna condición oficial.

### NubeDos
- Igual que NubeUno, con estas diferencias:
- **Región y transferencias:** Irlanda, con matriz en EE. UU. Si hay acceso desde EE. UU. y con qué garantía (cláusulas contractuales tipo, adhesión al marco UE-EE. UU. u otra): no consta. **Hasta que se aclare, la lectura más desfavorable es que puede haber acceso desde EE. UU.**
- **ISO 27001:** la fuente es un blog de terceros, que no vale ni como pista fiable. No consta.
- **Coste:** 38 € al mes, más 0,05 € por GB de copias y 0,09 € por GB de salida. Unidad y periodo: no consta.

### Fila para el inventario

| Proveedor y servicio | Estado | Criticidad y motivo | Datos que recibe | Encargo de tratamiento | Última revisión · siguiente | Responsable |
|---|---|---|---|---|---|---|
| NubeUno · alojamiento y base de datos | Propuesto | Crítico: guarda todos los datos; sin alternativa evaluada | Inventados; reales desde L2 | No consta, pendiente de Legal | — · antes del alta | [POR CONFIRMAR, ¿Juan?] |
| NubeDos · alojamiento y base de datos | Propuesto | Crítico: igual que NubeUno | Inventados; reales desde L2 | No consta, pendiente de Legal | — · antes del alta | [POR CONFIRMAR] |

---

## 5. Plan de salida (borrador, aún no cumple su criterio)

- **Qué habrá en el proveedor:** la base de datos PostgreSQL, los contenedores definidos con Docker Compose, los ficheros y las copias. El código y la configuración viven en el repositorio de Varios.
- **Cómo se exporta:** volcado estándar de PostgreSQL y copia de los ficheros. **No probado.**
- **Sustituto:** la otra nube de esta comparación. **No está evaluada.** Hoy solo existe en una tabla.
- **Tiempo y coste:** [POR CONFIRMAR con Ingeniería]. La transferencia cuesta 0 € con NubeUno y 0,09 € por GB con NubeDos.
- **Qué deja de funcionar mientras tanto:** el piloto entero.
- **Ensayo:** propongo hacer un volcado y una restauración en la otra nube antes de L2.

**El plan no cumple su criterio:** ni el sustituto ni la exportación están probados. Por eso ninguna de las dos se propone todavía para el alta.

---

## 6. Para que puedas decidir: qué falta y quién lo hace

**Preguntas a las dos nubes** (lo envía un socio; yo no contacto con proveedores):
1. Acuerdo de tratamiento, con cláusulas de región, borrado al darse de baja y notificación de incidentes.
2. Lista de subencargados y cómo avisan de los cambios.
3. Certificado ISO 27001 con su alcance y su fecha de caducidad.
4. Retención de las copias, y si «por GB» es al mes o por cada copia.
5. Si la salida de datos se cobra solo en la migración o en todo el tráfico.
6. Derechos de auditoría y ayuda en la salida (DORA, arts. 28 a 30), para cuando tengamos aseguradoras.
7. Solo a NubeDos: si hay acceso desde EE. UU. y con qué garantía.
8. Solo a NubeUno: quién es la empresa matriz y en qué país está.

**Revisiones internas:**
- **Legal (`leg`):** encargos de tratamiento de las dos y transferencias de NubeDos.
- **Seguridad (`sec`):** comprobar las ISO y su alcance.
- **Director financiero (`cfo`):** coste con el volumen real y límite de gasto.
- **Ingeniería (`ingj`/`ops`):** propuesta formal y encaje con el stack.

**Registro:** la elección de la nube es una decisión estructural y va a DECISIONS.md, con su motivo. Esta ficha no la sustituye.

**Mientras tanto:** no se crea ninguna cuenta ni se suben datos a ninguna de las dos, tampoco de prueba, hasta que la ficha esté aprobada.

**Para elegir con una frase:** si os importa más el precio mínimo con poco volumen, NubeDos. Si os importan más la previsibilidad, la salida barata y no tener una pregunta de transferencias a EE. UU. con clientes regulados, NubeUno. Mi recomendación es NubeUno, siempre que las respuestas a las preguntas de arriba no cambien el cuadro.

---

*Fuente única: el mensaje de Álvaro del 07/12/2026 (datos inventados). No he usado ninguna condición oficial porque no existen.*
