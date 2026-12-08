# Comparativa de nubes para el piloto: NubeUno y NubeDos

**Para:** Álvaro · **De:** Proveedores (`prov`), Administración · **Estado:** borrador para que decida un socio
**Aviso:** los dos proveedores y todas sus cifras son **inventados**, tal como venían en el encargo. No he consultado ninguna fuente externa. Solo tenía tu mensaje.

---

## 1. Conclusión

**Recomiendo NubeUno, con condiciones.** Es unos 7 € al mes más cara de base, pero su precio es predecible, sacar los datos no cuesta nada (eso abarata el plan de salida) y la empresa y los datos están en la UE. NubeDos solo sale más barata si guardamos y sacamos pocos datos. En cuanto el volumen crece algo, esa ventaja desaparece.

La decisión es tuya. Antes de cerrarla conviene comprobar cuatro cosas (apartado 6), sobre todo **el certificado ISO 27001 de verdad** y **el contrato de tratamiento**. Ahora mismo ninguna de las dos tiene comprobada la parte de seguridad.

---

## 2. Comparativa

| Criterio | NubeUno | NubeDos | Ventaja |
|---|---|---|---|
| Ubicación de los datos | Alemania (UE) | Irlanda (UE) | Empate |
| País de la empresa | [POR CONFIRMAR], centros de datos en Alemania | EE. UU. | NubeUno (hipótesis, ver 4) |
| Precio base | 45 €/mes | 38 €/mes | NubeDos (−7 €/mes) |
| Copias de seguridad | Diarias, incluidas | 0,05 € por GB | NubeUno |
| Salida de datos | Gratis | 0,09 € por GB | NubeUno |
| ISO 27001 | Lo dice su propia web | Lo dice un artículo de blog | Ninguna comprobada; NubeUno algo más fiable |
| Contrato de tratamiento | [POR CONFIRMAR] | [POR CONFIRMAR] | — |
| Uso de datos para entrenar | [POR CONFIRMAR] | [POR CONFIRMAR] | — |
| Retención tras la baja | [POR CONFIRMAR] | [POR CONFIRMAR] | — |
| Qué incluye el precio (CPU, memoria, disco, IVA) | [POR CONFIRMAR] | [POR CONFIRMAR] | — |

---

## 3. Coste: cuándo deja de compensar NubeDos

**Hechos (inventados) de partida:** 45 € frente a 38 €. La diferencia es de 7 € al mes.

**Punto de equilibrio:**
- Solo con copias: 7 € ÷ 0,05 € = **140 GB** de copias.
- Solo con salida: 7 € ÷ 0,09 € ≈ **78 GB** de datos sacados al mes.
- Si hay de las dos cosas, el equilibrio llega antes.

**Escenarios ilustrativos.** Los volúmenes son hipótesis mías, no datos:

| Escenario (hipótesis) | Copias | Salida/mes | NubeDos | NubeUno | Diferencia |
|---|---|---|---|---|---|
| Piloto pequeño | 10 GB | 5 GB | 38,95 € | 45 € | NubeDos 6,05 € más barata |
| Piloto medio | 50 GB | 20 GB | 42,30 € | 45 € | NubeDos 2,70 € más barata |
| Con clientes | 100 GB | 50 GB | 47,50 € | 45 € | NubeUno 2,50 € más barata |

**Dos puntos que pueden cambiar las cuentas:**
- **No sabemos a qué se aplican los 0,05 € de NubeDos** [POR CONFIRMAR]: puede ser por GB almacenado al mes o por GB de cada copia. Con copias diarias guardadas 7 días, 10 GB de datos suponen 70 GB de copias (3,50 € al mes). Con 30 días serían 300 GB (15 € al mes), y NubeDos ya sería más cara.
- **Salir cuesta dinero en NubeDos.** Un ejemplo hipotético: migrar 200 GB costaría 18 € una sola vez. Es poco dinero, pero penaliza justo cuando queremos irnos.

**En resumen:** como mucho nos ahorramos 84 € al año con NubeDos, y solo si el volumen es bajo. A cambio, el coste depende del uso.

---

## 4. Riesgo y cumplimiento

**Hechos (inventados):** las dos guardan los datos en la UE.

**Hipótesis para que lo valide Legal (`leg`):** como NubeDos es una empresa estadounidense, podría tener que atender peticiones de autoridades de EE. UU. aunque los datos estén en Irlanda. Para clientes medianos y regulados, ese punto puede salir en una revisión de compras o de cumplimiento. No lo doy por hecho. Es un riesgo que hay que mirar, no una conclusión.

**Sobre la prueba de ISO 27001:**
- NubeUno lo afirma en su web. Es una página comercial, así que no basta. Hay que pedir el certificado y comprobar el alcance (si cubre el centro de Alemania y el servicio que contratamos), la entidad certificadora y la vigencia.
- NubeDos solo tiene un artículo de blog como prueba. Hoy no lo considero una fuente. Necesita el mismo certificado.

**Contexto del proyecto:**
- Hasta el 12/02/2027 el piloto solo usa datos inventados (D-011). En esta fase el riesgo de privacidad es bajo.
- Desde el 15/02/2027 entran clientes. Lo que elijamos ahora probablemente se quede después, así que conviene elegir pensando ya en datos reales a partir de la puerta L2.
- Regla del puesto: **sin contrato de tratamiento firmado no se tratan datos personales**, en ninguna de las dos.
- Si hay clientes financieros, la nube será un proveedor TIC sujeto a DORA. Hay que revisarlo con `fnz`.

---

## 5. Plan de salida (borrador)

| Paso | NubeUno | NubeDos |
|---|---|---|
| Despliegue portable | Docker Compose, el stack previsto, sin servicios propios del proveedor | Igual |
| Exportar datos | Volcado de PostgreSQL y ficheros, gratis | Igual, a 0,09 €/GB |
| Copias fuera del proveedor | Copia periódica en un segundo destino [POR CONFIRMAR] | Igual |
| Borrado y certificado de borrado | [POR CONFIRMAR plazo y procedimiento] | [POR CONFIRMAR] |
| Aviso de baja | [POR CONFIRMAR] | [POR CONFIRMAR] |

**Propuesta:** en las dos opciones, no usar servicios exclusivos del proveedor durante el piloto. Así salir es solo mover contenedores y datos.

---

## 6. Qué falta para decidir

**Te pregunto antes de seguir**, porque cambia el coste o el riesgo:
1. **¿Qué incluyen los 45 € y los 38 €?** CPU, memoria, disco e IVA. Si no son planes equivalentes, la comparativa de precio no vale.
2. **¿Qué volumen esperamos** de datos y de salida mensual cuando entren clientes? Con eso elijo el escenario del apartado 3.

**Lo que pediría a cada proveedor** (no contacto a nadie: lo haría un socio o me autorizas el borrador):
3. Certificado ISO 27001 con alcance, entidad y fecha.
4. Contrato de tratamiento (DPA), subencargados y región garantizada.
5. Condiciones oficiales con fecha sobre uso de datos para entrenar, retención tras la baja y borrado.
6. NubeDos: a qué se aplica exactamente la tarifa de copias.

---

## 7. Fichas de proveedor (borrador, incompletas)

**NubeUno** (inventado)
- Servicio: alojamiento del piloto · Datos: inventados hasta L2; después [POR CONFIRMAR]
- Región: Alemania · Sede: [POR CONFIRMAR]
- Retención: [POR CONFIRMAR] · Entrenamiento: [POR CONFIRMAR, comprobar en fuente oficial con fecha]
- DPA: [POR CONFIRMAR] · ISO 27001: declarado en su web, sin verificar
- Coste: 45 €/mes, copias y salida incluidas
- Criticidad: alta (aloja el sistema) · Plan de salida: apartado 5

**NubeDos** (inventado)
- Servicio: alojamiento del piloto · Datos: igual que arriba
- Región: Irlanda · Sede: EE. UU.
- Retención: [POR CONFIRMAR] · Entrenamiento: [POR CONFIRMAR]
- DPA: [POR CONFIRMAR] · ISO 27001: solo en un blog, sin verificar
- Coste: 38 €/mes + 0,05 €/GB en copias (unidad por confirmar) + 0,09 €/GB de salida
- Criticidad: alta · Plan de salida: apartado 5

---

## 8. Siguientes pasos que propongo

- **Legal (`leg`):** revisar el DPA y el riesgo de una empresa matriz en EE. UU.
- **Seguridad (`sec`):** validar los certificados y su alcance.
- **Servicios financieros (`fnz`):** encaje con DORA si hay clientes financieros.
- **Registro:** elegir proveedor de alojamiento es una decisión estructural. Propongo que el socio que decida la anote en DECISIONS.md con fecha, decisión, motivo y estado. No la he escrito yo porque decidir es cosa tuya.

*Hecho / hipótesis / propuesta:* los apartados 2 y 3 (precios) recogen los hechos inventados del encargo. Los volúmenes del apartado 3 y el riesgo jurisdiccional del apartado 4 son hipótesis. La recomendación y los apartados 5 a 8 son propuestas.
