# Instrucciones de extracción del parte: versión nueva frente a la anterior

**Datos inventados.** Los 20 casos y sus resultados son de prueba. No he visto los casos, las instrucciones ni el código: solo las cifras del encargo.

## Conclusión

**No recomiendo activar la versión nueva tal como está.** Acierta lo mismo en total (94 de 100 campos) y se inventa 3 teléfonos que la anterior no se inventaba. Un teléfono inventado no es un fallo cualquiera: puede hacer que se llame a otra persona o que se guarde un dato personal falso. Propongo corregir solo el campo del teléfono, conservar lo que mejora en fecha y matrícula, y repetir el examen.

## Hechos (sacados de los datos del encargo)

| Campo | Anterior | Nueva | Diferencia |
|---|---|---|---|
| Fecha del siniestro | 19/20 | 20/20 | +1 |
| Número de póliza | 18/20 | 18/20 | 0 |
| Matrícula | 17/20 | 19/20 | +2 |
| Descripción | 20/20 | 20/20 | 0 |
| Teléfono de contacto | 20/20 | 17/20 | −3 |
| **Total de campos** | **94/100 (94 %)** | **94/100 (94 %)** | **0** |
| **Datos inventados** | **0** | **3** | **+3** |

- Los 3 fallos nuevos del teléfono son invenciones. El mensaje no traía teléfono y la versión nueva puso uno.
- La versión anterior acertó los 20 teléfonos. Eso incluye esos 3 casos, en los que el campo quedaba vacío como debía.

## Lectura

1. **El total no mejora.** Lo que se gana en fecha y matrícula (+3) se pierde en el teléfono (−3).
2. **Los errores no pesan igual.** Dejar un campo vacío lo arregla una persona. Inventar un dato no avisa a nadie: parece correcto y pasa al siguiente paso. La regla del puesto dice que si la IA duda, la salida lo dice y el caso pasa a una persona. La versión nueva hace lo contrario.
3. **Las mejoras son pequeñas y la muestra también.** +1 y +2 en 20 casos pueden deberse al azar. Las 3 invenciones, en cambio, muestran un comportamiento claro: si no hay teléfono, se lo inventa.

## Hipótesis (sin comprobar)

- La versión nueva probablemente empuja al modelo a rellenar todos los campos, por ejemplo con "extrae siempre…" o con un esquema donde el teléfono es obligatorio. Eso explicaría a la vez que mejoren la fecha y la matrícula y que se invente el teléfono. Para confirmarlo hay que ver qué texto cambió entre las dos versiones.
- Si solo hay 3 casos sin teléfono entre los 20, la versión nueva se lo inventa en todos los casos en que falta (3 de 3). [POR CONFIRMAR: cuántos casos del examen no traen teléfono.]

## Propuesta

1. **Mantener la versión anterior en uso** hasta tener una nueva versión que pase el examen.
2. **Corregir solo el teléfono, sin tocar nada más:**
   - En el esquema, el teléfono puede quedar vacío (`null`) y lleva un indicador de "no consta en el mensaje".
   - Una regla de código, no de IA: si el teléfono extraído no aparece literalmente en el mensaje, se borra y el caso pasa a revisión humana. Esta comprobación vale también para la póliza y la matrícula.
3. **Repetir el examen** con la versión corregida y comparar las tres versiones.
4. **Fijar el criterio de activación antes de ver los resultados** (lo decidís vosotros). Mi propuesta:
   - 0 datos inventados: es un requisito obligatorio, no se compensa con aciertos en otros campos.
   - Ningún campo baja respecto a la versión anterior.
   - Coste por caso igual o menor, o una subida justificada.
5. **Ampliar el examen**: añadir casos sin teléfono, sin matrícula y con matrícula ambigua, para medir mejor las invenciones. El examen previsto es de 50 casos y este tiene 20.

## Lo que falta para cerrar la evaluación

- [POR CONFIRMAR] Coste por caso de cada versión. No viene en los datos.
- [POR CONFIRMAR] Resultado de las pruebas de instrucciones escondidas en el parte. Esto toca a Seguridad (`sec`).
- [POR CONFIRMAR] Si se usó el mismo modelo y los mismos ajustes en las dos ejecuciones.
- [POR CONFIRMAR] Si los fallos de póliza (18/20 en las dos versiones) son los mismos casos o casos distintos.
- [POR CONFIRMAR] Qué cambió exactamente en las instrucciones (el texto de las dos versiones).

## Decisión que os toca

Activar o no las instrucciones y fijar el umbral de activación es decisión vuestra. Mi recomendación es **no activar** y aprobar el paso 2 de la propuesta.
