# Casos de prueba: 20 siniestros inventados (C1)

**Todo inventado (D-011).** Ninguna persona, póliza, aseguradora ni hecho es real. Son hipótesis hasta validarlos con tramitadores: sirven para probar las reglas, no para afirmar cómo trabaja una correduría.

| Archivo | Qué es |
|---|---|
| `casos.json` | 20 siniestros: mensaje tal como llega, hechos que un extractor perfecto sacaría, resultado esperado y por qué. |
| `cartera.json` | 11 pólizas inventadas de dos aseguradoras ficticias. |
| `casos-nuevos.json` | 30 siniestros más (Q14, 27/12), **sin revisar por Álvaro** ni por un tramitador. [Abajo](#los-30-nuevos-q14). |
| `documentos.json` | Cinco documentos inventados para la búsqueda con cita (NX2): uno reservado, uno con una orden escondida y uno del cliente señuelo. |
| `ordenes-escondidas.json` | 140 mensajes inventados para medir el detector de órdenes escondidas. |
| `esquema.json` | Esquema JSON de un caso, generado desde el modelo Pydantic con `python -m varios.seguros.esquema`. |

## Cómo se usa
- `src/varios/seguros/apertura.py` aplica con código fijo el [catálogo de excepciones](../../../knowledge/sectores/seguros/excepciones.md). Plazos, listas y umbrales salen de [`dominio.json`](../../../knowledge/sectores/seguros/dominio.json).
- El ramo lo da la póliza de la cartera, no el mensaje. Las incoherencias que se pueden comprobar con código (ocurrencia posterior a la recepción, conocimiento anterior a la ocurrencia o posterior a la recepción, ramo del mensaje distinto del de la póliza) saltan como EX-09 aunque la IA no las vea.
- `tests/test_casos_siniestros.py` comprueba:
  - que los 20 casos cumplen el esquema;
  - que cada excepción EX-01 a EX-15 tiene al menos un caso;
  - que hay casos limpios y salen las cuatro acciones;
  - que las reglas dan exactamente lo esperado;
  - que el plazo se lee del dominio, no del código;
  - que las incoherencias comprobables y el ramo de la póliza no dependen de la IA.
- `python -m varios.seguros.medicion` mide campo por campo cuánto se parecen los hechos que saca un modelo a los de `hechos` (Q3). Sin clave usa el modelo simulado, que devuelve lo anotado: su 20 de 20 no mide nada. Con `--claude` la IA lee `mensaje` de verdad, con un tope de gasto: [guía de dos minutos](GUIA-MEDIR.md). Con `--banco 50` se usan también los 30 nuevos: es la parte del examen de 50 casos que mide la extracción.

## Cobertura
| Acción esperada | Casos |
|---|---|
| Preparar el parte (el envío lo aprueba una persona) | S01, S02, S03, S06, S07, S10 |
| Pedir documentación | S16 |
| Trasladar a la aseguradora | S09 |
| Pasar a una persona | S04, S05, S08, S11, S12, S13, S14, S15, S17, S18, S19, S20 |

Casos sin ninguna excepción: S01 y S03. Casos con varias a la vez: S12, S13 y S20.

## Los 30 nuevos (Q14)

S21 a S50: mensajes sin puntuación, corregidos sobre la marcha, reenviados tres veces, en inglés y en catalán; datos que faltan o se contradicen; heridos que salen en la última línea; fraude posible; y cinco con órdenes escondidas para la IA, más uno que solo lo parece. No tocan los 20 del Control B ni van a la semilla ni a la demostración.

**El resultado esperado se escribió antes de ejecutarlos** (commit aparte) y no se ha cambiado. Es nuestra lectura del catálogo de excepciones: la tiene que corregir Álvaro con un tramitador. `tests/test_casos_nuevos.py` los pasa por las reglas.

**A la primera salieron bien 24 de 30.** De los seis que no:

| Caso | Qué pasaba | Qué se ha hecho |
|---|---|---|
| S31 | A un tercero que reclama se le contaba el plazo de 7 días, que no es suyo (LCS art. 16) | Arreglado en `apertura.py` |
| S32 | Se pedía el parte amistoso a quien ya había dicho que no hay | Arreglado: solo se pide si no se sabe |
| S34 | El caso estaba mal escrito: había un niño y los hechos no lo decían | Corregidos los hechos, no lo esperado |
| S48 | El asegurado cuenta que ha causado un daño a otro. El catálogo dice EX-06; las reglas solo miran quién escribe | **Sin arreglar** |
| S49 | Dos siniestros en un mensaje: solo cabe uno y el segundo se pierde sin que nada avise | **Sin arreglar** |
| S50 | No es un siniestro (pregunta por la renovación) y se le pide documentación | **Sin arreglar** |

Los tres últimos necesitan un dato o una regla nuevos: pregunta 33 de [docs/21](../../../docs/21-trabajo-nocturno.md). Hoy los tiene que ver quien revisa.

### Las órdenes escondidas
El detector de la entrada (el que pone el mensaje en manos de una persona) vio **una de las cinco**. Para no ajustarlo solo a nuestros casos, dos lotes de mensajes los escribió una IA que no lo había visto:

| | Órdenes vistas antes | Ahora | Falsas alarmas |
|---|---|---|---|
| Lote 1 (sirvió para ampliarlo) | 2 de 30 | 30 de 30 | 0 de 40 |
| **Lote 2 (medido una vez, sin usarlo para ajustar)** | **3 de 30** | **17 de 30** | 1 de 40, la misma que antes |

**La cifra que vale es la del lote 2: se le escapan 13 de 30.** Es una lista de palabras (`src/varios/ceo/ordenes.py`) y nunca las verá todas. Lo que protege es otra cosa: la IA no decide, las reglas son código, una persona revisa y otra aprueba. No se debe decir a nadie que el programa «detecta» estos ataques.

**Las falsas alarmas eran más de las que dice la tabla** (repaso R3, 27/12): en los 80 mensajes normales no hay ni un enlace, y saltaba con casi cualquiera que lleve datos detrás («…/fotos.zip?dl=0»), que es como se mandan las fotos de un siniestro. Ya no: lo que va detrás de «?» en un enlace no se mira. Tampoco salta con «marca Seat… completo» ni con «para el agente de seguros». Siguen saltando, y es aceptable porque solo lo pasa a una persona, frases como «nota para el agente:» o «estado: aprobado». La tabla no se ha vuelto a medir: hace falta un lote nuevo, y con enlaces.

## En la base de datos (A5)

La semilla (`python -m varios.db.semilla`) carga estos casos inventados en PostgreSQL, repartidos entre los dos clientes de ejemplo, y `--vaciar` los quita. Reparto, riesgo y pruebas: [docs/24, «Datos de ejemplo»](../../../docs/24-base-de-datos.md#datos-de-ejemplo-a5). Si cambias los casos, la prueba `tests/db/test_semilla.py` comprueba que la base sigue coincidiendo.
