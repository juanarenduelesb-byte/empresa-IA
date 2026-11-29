# precio-y-caja.xlsx

> Generado por `tools/negocio_texto.py` a partir del Excel. No editar: cambia el original.

Original: [`knowledge/administracion-finanzas/hojas/precio-y-caja.xlsx`](../../../../../knowledge/administracion-finanzas/hojas/precio-y-caja.xlsx)

Hojas: «Léeme», «Parámetros», «Precio por fase», «Caja», «Fuentes».

## Hoja «Léeme»

|   | A |
|---|---|
| 1 | Modelo de precio y previsión de caja · BORRADOR (D2, docs/27-finanzas.md) |
| 2 |  |
| 3 | Celdas AMARILLAS: parámetros que deciden los socios. Están vacías a propósito: no hay cifras inventadas. |
| 4 | Celdas GRISES: cálculos. No se tocan. |
| 5 | Mientras los parámetros estén vacíos, los resultados salen a cero. |
| 6 |  |
| 7 | Hojas: |
| 8 | · Parámetros: tarifa, horas por fase, costes directos, margen, IVA, probabilidad de éxito del piloto, plazo de cobro. |
| 9 | · Precio por fase: precio de diagnóstico, diseño, piloto (50/50) y cuota de operación, con y sin IVA, y lo que se cobra de media en el piloto. |
| 10 | · Caja: 18 meses (dic. 2026 – may. 2028) en tres escenarios. Se rellenan los diagnósticos que empiezan cada mes; el resto se calcula con las tasas de paso. |
| 11 | · Fuentes: de dónde sale cada regla fija (IVA, plazos de pago, 50/50). |
| 12 |  |
| 13 | Simplificaciones: el IVA no se modela en la caja (se cobra y se ingresa en Hacienda); los impuestos sobre el beneficio tampoco. |
| 14 | Cada fase se cobra al terminar, más el plazo de cobro. El piloto se cobra la mitad al empezar y la otra mitad al terminar si hay éxito. |
| 15 | Fechas de facturación: Verifactu y factura electrónica entre empresas, antes del 06/10/2028 (RDL 43/2026, pendiente de convalidación). |

## Hoja «Parámetros»

|   | A | B | C |
|---|---|---|---|
| 1 | Parámetro | Valor | Nota |
| 2 | Tarifa por hora de socio (€) |  | Decisión de los socios antes del 29/01/2027 |
| 3 | Horas de socio · diagnóstico (3 semanas) |  | Medir en el primer diagnóstico |
| 4 | Horas de socio · diseño (2 semanas) |  |  |
| 5 | Horas de socio · piloto (4–8 semanas) |  |  |
| 6 | Horas de socio al mes · operación |  |  |
| 7 | Costes directos · diagnóstico (€) |  | Desplazamientos, herramientas |
| 8 | Costes directos · diseño (€) |  |  |
| 9 | Costes directos · piloto (€) |  | Modelo de IA, alojamiento, pruebas |
| 10 | Costes directos al mes · operación (€) |  | Modelo de IA por ejecución × volumen, alojamiento, copias |
| 11 | Margen sobre coste (%) |  | Por ejemplo 0,30 = 30 %. Decisión de los socios |
| 12 | IVA (%) |  | Tipo general del IVA: comprobar con el gestor (Ley 37/1992) |
| 13 | Probabilidad de que el piloto alcance la métrica (%) |  | Para la previsión; no se promete al cliente |
| 14 | Plazo de cobro pactado (días) |  | Por pacto, nunca más de 60 (Ley 3/2004, art. 4) |
| 15 | Gastos fijos al mes (€) |  | Gestor, seguro de RC, herramientas, dominio |
| 16 | Cotizaciones de los socios al mes (€) |  | Depende de la forma jurídica (docs/27) |
| 17 | Saldo inicial de caja (€) |  | Aportación de los socios |

## Hoja «Precio por fase»

|   | A | B | C | D | E |
|---|---|---|---|---|---|
| 1 | Fase | Coste (€) | Precio sin IVA (€) | Precio con IVA (€) | Cómo se cobra |
| 2 | Diagnosticar | None | None | None | Al entregar el informe |
| 3 | Diseñar | None | None | None | Al aprobar el diseño |
| 4 | Construir (piloto) | None | None | None | 50 % al empezar y 50 % si se cumple la métrica firmada |
| 5 | Operar (al mes) | None | None | None | Cuota mensual |
| 6 |  |  |  |  |  |
| 7 | Piloto · cobro esperado sin IVA (€) |  | None |  |  |
| 8 | Piloto · margen si no hay éxito (€) |  | None |  |  |
| 9 | Aviso: si la fila 8 es negativa, un piloto fallido pierde dinero. Decidid si es aceptable. |  |  |  |  |

**Fórmulas** (14)

- `B2` = `Parámetros!$B$3*Parámetros!$B$2+Parámetros!$B$7`
- `C2` = `B2*(1+Parámetros!$B$11)`
- `D2` = `C2*(1+Parámetros!$B$12)`
- `B3` = `Parámetros!$B$4*Parámetros!$B$2+Parámetros!$B$8`
- `C3` = `B3*(1+Parámetros!$B$11)`
- `D3` = `C3*(1+Parámetros!$B$12)`
- `B4` = `Parámetros!$B$5*Parámetros!$B$2+Parámetros!$B$9`
- `C4` = `B4*(1+Parámetros!$B$11)`
- `D4` = `C4*(1+Parámetros!$B$12)`
- `B5` = `Parámetros!$B$6*Parámetros!$B$2+Parámetros!$B$10`
- `C5` = `B5*(1+Parámetros!$B$11)`
- `D5` = `C5*(1+Parámetros!$B$12)`
- `C7` = `C4*0.5+C4*0.5*Parámetros!$B$13`
- `C8` = `C4*0.5-B4`

## Hoja «Caja»

|   | A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Previsión de caja por escenarios · rellenar las filas amarillas |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 | Escenario pesimista |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 | Tasa diagnóstico → diseño (%) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 | Tasa diseño → piloto (%) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 | Mes | dic-26 | ene-27 | feb-27 | mar-27 | abr-27 | may-27 | jun-27 | jul-27 | ago-27 | sep-27 | oct-27 | nov-27 | dic-27 | ene-28 | feb-28 | mar-28 | abr-28 |
| 7 | Diagnósticos que empiezan (rellenar) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 | Diseños que empiezan | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 9 | Pilotos que empiezan | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 10 | Clientes en operación | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 11 | Cobros sin IVA (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 12 | Pagos (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 13 | Neto del mes (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 14 | Saldo acumulado (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 15 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 16 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 17 | Escenario base |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 18 | Tasa diagnóstico → diseño (%) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 19 | Tasa diseño → piloto (%) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 20 | Mes | dic-26 | ene-27 | feb-27 | mar-27 | abr-27 | may-27 | jun-27 | jul-27 | ago-27 | sep-27 | oct-27 | nov-27 | dic-27 | ene-28 | feb-28 | mar-28 | abr-28 |
| 21 | Diagnósticos que empiezan (rellenar) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 22 | Diseños que empiezan | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 23 | Pilotos que empiezan | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 24 | Clientes en operación | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 25 | Cobros sin IVA (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 26 | Pagos (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 27 | Neto del mes (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 28 | Saldo acumulado (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 29 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 30 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 31 | Escenario optimista |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 32 | Tasa diagnóstico → diseño (%) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 33 | Tasa diseño → piloto (%) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 34 | Mes | dic-26 | ene-27 | feb-27 | mar-27 | abr-27 | may-27 | jun-27 | jul-27 | ago-27 | sep-27 | oct-27 | nov-27 | dic-27 | ene-28 | feb-28 | mar-28 | abr-28 |
| 35 | Diagnósticos que empiezan (rellenar) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 36 | Diseños que empiezan | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 37 | Pilotos que empiezan | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 38 | Clientes en operación | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 39 | Cobros sin IVA (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 40 | Pagos (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 41 | Neto del mes (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 42 | Saldo acumulado (€) | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 43 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 44 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 45 | Duraciones supuestas: diagnóstico 1 mes, diseño 1 mes, piloto 2 meses. Operación: pilotos con éxito que terminaron. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

_Se muestran 45 de 45 filas y 18 de 19 columnas._

**Fórmulas** (378, se muestran 120)

- `B8` = `IF(2-1<2,0,INDEX($B7:$S7,1,1-1))*$B$4`
- `C8` = `IF(3-1<2,0,INDEX($B7:$S7,1,2-1))*$B$4`
- `D8` = `IF(4-1<2,0,INDEX($B7:$S7,1,3-1))*$B$4`
- `E8` = `IF(5-1<2,0,INDEX($B7:$S7,1,4-1))*$B$4`
- `F8` = `IF(6-1<2,0,INDEX($B7:$S7,1,5-1))*$B$4`
- `G8` = `IF(7-1<2,0,INDEX($B7:$S7,1,6-1))*$B$4`
- `H8` = `IF(8-1<2,0,INDEX($B7:$S7,1,7-1))*$B$4`
- `I8` = `IF(9-1<2,0,INDEX($B7:$S7,1,8-1))*$B$4`
- `J8` = `IF(10-1<2,0,INDEX($B7:$S7,1,9-1))*$B$4`
- `K8` = `IF(11-1<2,0,INDEX($B7:$S7,1,10-1))*$B$4`
- `L8` = `IF(12-1<2,0,INDEX($B7:$S7,1,11-1))*$B$4`
- `M8` = `IF(13-1<2,0,INDEX($B7:$S7,1,12-1))*$B$4`
- `N8` = `IF(14-1<2,0,INDEX($B7:$S7,1,13-1))*$B$4`
- `O8` = `IF(15-1<2,0,INDEX($B7:$S7,1,14-1))*$B$4`
- `P8` = `IF(16-1<2,0,INDEX($B7:$S7,1,15-1))*$B$4`
- `Q8` = `IF(17-1<2,0,INDEX($B7:$S7,1,16-1))*$B$4`
- `R8` = `IF(18-1<2,0,INDEX($B7:$S7,1,17-1))*$B$4`
- `S8` = `IF(19-1<2,0,INDEX($B7:$S7,1,18-1))*$B$4`
- `B9` = `IF(2-1<2,0,INDEX($B8:$S8,1,1-1))*$B$5`
- `C9` = `IF(3-1<2,0,INDEX($B8:$S8,1,2-1))*$B$5`
- `D9` = `IF(4-1<2,0,INDEX($B8:$S8,1,3-1))*$B$5`
- `E9` = `IF(5-1<2,0,INDEX($B8:$S8,1,4-1))*$B$5`
- `F9` = `IF(6-1<2,0,INDEX($B8:$S8,1,5-1))*$B$5`
- `G9` = `IF(7-1<2,0,INDEX($B8:$S8,1,6-1))*$B$5`
- `H9` = `IF(8-1<2,0,INDEX($B8:$S8,1,7-1))*$B$5`
- `I9` = `IF(9-1<2,0,INDEX($B8:$S8,1,8-1))*$B$5`
- `J9` = `IF(10-1<2,0,INDEX($B8:$S8,1,9-1))*$B$5`
- `K9` = `IF(11-1<2,0,INDEX($B8:$S8,1,10-1))*$B$5`
- `L9` = `IF(12-1<2,0,INDEX($B8:$S8,1,11-1))*$B$5`
- `M9` = `IF(13-1<2,0,INDEX($B8:$S8,1,12-1))*$B$5`
- `N9` = `IF(14-1<2,0,INDEX($B8:$S8,1,13-1))*$B$5`
- `O9` = `IF(15-1<2,0,INDEX($B8:$S8,1,14-1))*$B$5`
- `P9` = `IF(16-1<2,0,INDEX($B8:$S8,1,15-1))*$B$5`
- `Q9` = `IF(17-1<2,0,INDEX($B8:$S8,1,16-1))*$B$5`
- `R9` = `IF(18-1<2,0,INDEX($B8:$S8,1,17-1))*$B$5`
- `S9` = `IF(19-1<2,0,INDEX($B8:$S8,1,18-1))*$B$5`
- `B10` = `IF(2-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,1-2))))*Parámetros!$B$13`
- `C10` = `IF(3-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,2-2))))*Parámetros!$B$13`
- `D10` = `IF(4-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,3-2))))*Parámetros!$B$13`
- `E10` = `IF(5-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,4-2))))*Parámetros!$B$13`
- `F10` = `IF(6-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,5-2))))*Parámetros!$B$13`
- `G10` = `IF(7-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,6-2))))*Parámetros!$B$13`
- `H10` = `IF(8-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,7-2))))*Parámetros!$B$13`
- `I10` = `IF(9-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,8-2))))*Parámetros!$B$13`
- `J10` = `IF(10-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,9-2))))*Parámetros!$B$13`
- `K10` = `IF(11-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,10-2))))*Parámetros!$B$13`
- `L10` = `IF(12-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,11-2))))*Parámetros!$B$13`
- `M10` = `IF(13-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,12-2))))*Parámetros!$B$13`
- `N10` = `IF(14-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,13-2))))*Parámetros!$B$13`
- `O10` = `IF(15-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,14-2))))*Parámetros!$B$13`
- `P10` = `IF(16-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,15-2))))*Parámetros!$B$13`
- `Q10` = `IF(17-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,16-2))))*Parámetros!$B$13`
- `R10` = `IF(18-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,17-2))))*Parámetros!$B$13`
- `S10` = `IF(19-2<2,0,SUM(INDEX($B9:$S9,1,1):INDEX($B9:$S9,1,MAX(1,18-2))))*Parámetros!$B$13`
- `B11` = `(IF(2-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,1-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(2-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,1-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(2-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,1-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(2-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,1-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `C11` = `(IF(3-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,2-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(3-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,2-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(3-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(3-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,2-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(3-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,2-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `D11` = `(IF(4-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,3-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(4-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,3-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(4-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,3-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(4-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,3-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(4-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,3-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `E11` = `(IF(5-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,4-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(5-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,4-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(5-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,4-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(5-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,4-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(5-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,4-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `F11` = `(IF(6-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,5-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(6-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,5-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(6-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,5-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(6-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,5-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(6-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,5-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `G11` = `(IF(7-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,6-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(7-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,6-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(7-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,6-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(7-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,6-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(7-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,6-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `H11` = `(IF(8-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,7-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(8-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,7-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(8-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,7-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(8-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,7-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(8-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,7-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `I11` = `(IF(9-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,8-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(9-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,8-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(9-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,8-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(9-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,8-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(9-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,8-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `J11` = `(IF(10-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,9-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(10-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,9-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(10-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,9-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(10-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,9-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(10-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,9-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `K11` = `(IF(11-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,10-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(11-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,10-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(11-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,10-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(11-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,10-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(11-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,10-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `L11` = `(IF(12-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,11-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(12-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,11-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(12-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,11-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(12-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,11-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(12-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,11-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `M11` = `(IF(13-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,12-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(13-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,12-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(13-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,12-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(13-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,12-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(13-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,12-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `N11` = `(IF(14-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,13-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(14-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,13-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(14-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,13-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(14-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,13-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(14-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,13-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `O11` = `(IF(15-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,14-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(15-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,14-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(15-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,14-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(15-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,14-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(15-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,14-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `P11` = `(IF(16-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,15-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(16-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,15-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(16-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,15-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(16-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,15-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(16-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,15-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `Q11` = `(IF(17-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,16-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(17-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,16-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(17-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,16-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(17-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,16-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(17-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,16-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `R11` = `(IF(18-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,17-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(18-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,17-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(18-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,17-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(18-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,17-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(18-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,17-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `S11` = `(IF(19-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B7:$S7,1,18-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$2+(IF(19-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B8:$S8,1,18-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$3+(IF(19-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,18-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5+(IF(19-2-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B9:$S9,1,18-2-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$4*0.5*Parámetros!$B$13+(IF(19-1-ROUNDUP(Parámetros!$B$14/30,0)<2,0,INDEX($B10:$S10,1,18-1-ROUNDUP(Parámetros!$B$14/30,0))))*'Precio por fase'!$C$5`
- `B12` = `Parámetros!$B$15+Parámetros!$B$16+B7*Parámetros!$B$7+B8*Parámetros!$B$8+B9*Parámetros!$B$9+B10*Parámetros!$B$10`
- `C12` = `Parámetros!$B$15+Parámetros!$B$16+C7*Parámetros!$B$7+C8*Parámetros!$B$8+C9*Parámetros!$B$9+C10*Parámetros!$B$10`
- `D12` = `Parámetros!$B$15+Parámetros!$B$16+D7*Parámetros!$B$7+D8*Parámetros!$B$8+D9*Parámetros!$B$9+D10*Parámetros!$B$10`
- `E12` = `Parámetros!$B$15+Parámetros!$B$16+E7*Parámetros!$B$7+E8*Parámetros!$B$8+E9*Parámetros!$B$9+E10*Parámetros!$B$10`
- `F12` = `Parámetros!$B$15+Parámetros!$B$16+F7*Parámetros!$B$7+F8*Parámetros!$B$8+F9*Parámetros!$B$9+F10*Parámetros!$B$10`
- `G12` = `Parámetros!$B$15+Parámetros!$B$16+G7*Parámetros!$B$7+G8*Parámetros!$B$8+G9*Parámetros!$B$9+G10*Parámetros!$B$10`
- `H12` = `Parámetros!$B$15+Parámetros!$B$16+H7*Parámetros!$B$7+H8*Parámetros!$B$8+H9*Parámetros!$B$9+H10*Parámetros!$B$10`
- `I12` = `Parámetros!$B$15+Parámetros!$B$16+I7*Parámetros!$B$7+I8*Parámetros!$B$8+I9*Parámetros!$B$9+I10*Parámetros!$B$10`
- `J12` = `Parámetros!$B$15+Parámetros!$B$16+J7*Parámetros!$B$7+J8*Parámetros!$B$8+J9*Parámetros!$B$9+J10*Parámetros!$B$10`
- `K12` = `Parámetros!$B$15+Parámetros!$B$16+K7*Parámetros!$B$7+K8*Parámetros!$B$8+K9*Parámetros!$B$9+K10*Parámetros!$B$10`
- `L12` = `Parámetros!$B$15+Parámetros!$B$16+L7*Parámetros!$B$7+L8*Parámetros!$B$8+L9*Parámetros!$B$9+L10*Parámetros!$B$10`
- `M12` = `Parámetros!$B$15+Parámetros!$B$16+M7*Parámetros!$B$7+M8*Parámetros!$B$8+M9*Parámetros!$B$9+M10*Parámetros!$B$10`
- `N12` = `Parámetros!$B$15+Parámetros!$B$16+N7*Parámetros!$B$7+N8*Parámetros!$B$8+N9*Parámetros!$B$9+N10*Parámetros!$B$10`
- `O12` = `Parámetros!$B$15+Parámetros!$B$16+O7*Parámetros!$B$7+O8*Parámetros!$B$8+O9*Parámetros!$B$9+O10*Parámetros!$B$10`
- `P12` = `Parámetros!$B$15+Parámetros!$B$16+P7*Parámetros!$B$7+P8*Parámetros!$B$8+P9*Parámetros!$B$9+P10*Parámetros!$B$10`
- `Q12` = `Parámetros!$B$15+Parámetros!$B$16+Q7*Parámetros!$B$7+Q8*Parámetros!$B$8+Q9*Parámetros!$B$9+Q10*Parámetros!$B$10`
- `R12` = `Parámetros!$B$15+Parámetros!$B$16+R7*Parámetros!$B$7+R8*Parámetros!$B$8+R9*Parámetros!$B$9+R10*Parámetros!$B$10`
- `S12` = `Parámetros!$B$15+Parámetros!$B$16+S7*Parámetros!$B$7+S8*Parámetros!$B$8+S9*Parámetros!$B$9+S10*Parámetros!$B$10`
- `B13` = `B11-B12`
- `C13` = `C11-C12`
- `D13` = `D11-D12`
- `E13` = `E11-E12`
- `F13` = `F11-F12`
- `G13` = `G11-G12`
- `H13` = `H11-H12`
- `I13` = `I11-I12`
- `J13` = `J11-J12`
- `K13` = `K11-K12`
- `L13` = `L11-L12`
- `M13` = `M11-M12`
- `N13` = `N11-N12`
- `O13` = `O11-O12`
- `P13` = `P11-P12`
- `Q13` = `Q11-Q12`
- `R13` = `R11-R12`
- `S13` = `S11-S12`
- `B14` = `Parámetros!$B$17+SUM($B13:B13)`
- `C14` = `Parámetros!$B$17+SUM($B13:C13)`
- `D14` = `Parámetros!$B$17+SUM($B13:D13)`
- `E14` = `Parámetros!$B$17+SUM($B13:E13)`
- `F14` = `Parámetros!$B$17+SUM($B13:F13)`
- `G14` = `Parámetros!$B$17+SUM($B13:G13)`
- `H14` = `Parámetros!$B$17+SUM($B13:H13)`
- `I14` = `Parámetros!$B$17+SUM($B13:I13)`
- `J14` = `Parámetros!$B$17+SUM($B13:J13)`
- `K14` = `Parámetros!$B$17+SUM($B13:K13)`
- `L14` = `Parámetros!$B$17+SUM($B13:L13)`
- `M14` = `Parámetros!$B$17+SUM($B13:M13)`

## Hoja «Fuentes»

|   | A | B |
|---|---|---|
| 1 | Regla | Fuente |
| 2 | Plazo de cobro máximo de 60 días por pacto | Ley 3/2004, art. 4 · https://www.boe.es/eli/es/l/2004/12/29/3/con |
| 3 | IVA | Ley 37/1992 · https://www.boe.es/eli/es/l/1992/12/28/37/con (tipo a confirmar con el gestor) |
| 4 | Piloto 50/50 según métrica firmada | Modelo de negocio · docs/00-negocio.md |
| 5 | Verifactu antes del 06/10/2028 | RDL 43/2026 · https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-24701 |
| 6 | Factura electrónica entre empresas: 06/10/2028 si se factura menos de 8 M€ | Orden HAC/1028/2026 y RD 238/2026 · sede de la AEAT |
