# Propuesta: rellenar el parte en el portal de la aseguradora (sin API)

**Para:** Álvaro · **De:** Integraciones (`int`) · **Estado:** borrador, pendiente de revisión de un socio
**Datos:** todo es inventado (aseguradora, portal y campos). No he consultado el repositorio ni el cerebro: solo tenía tu mensaje. Las referencias a decisiones y puertas salen de CLAUDE.md y están [POR CONFIRMAR] frente a `DECISIONS.md`.

---

## 1. Conclusión

**Se puede hacer, pero el sistema no pulsa «Enviar a compañía». Lo pulsa siempre el tramitador.**

Propongo hacerlo en dos pasos:

1. **Ahora, para el proceso de referencia:** el sistema prepara y valida el parte y se lo entrega al tramitador como una **ficha lista para copiar**, con los 25 campos en el mismo orden que el portal. No hay ningún robot dentro del portal, así que no hay riesgo con las condiciones de uso ni con las contraseñas.
2. **Después, solo si la aseguradora lo permite por escrito:** **rellenado asistido** dentro de la sesión que el tramitador ya tiene abierta. El sistema escribe los campos, se para antes de enviar y el tramitador revisa y pulsa él.

**Descarto el robot desatendido** que entra con contraseñas guardadas y envía solo. Tiene cuatro problemas: las condiciones de uso son desconocidas, haría falta guardar las credenciales personales de cada tramitador, sería una escritura externa sin aprobación humana y depende de una web que ya cambió dos veces este año.

Lo que más pesa es que **no sabemos si el portal permite automatizar**. Hasta saberlo, solo trabajamos con un portal simulado.

---

## 2. Hechos, hipótesis y propuesta

| Tipo | Contenido |
|---|---|
| **Hecho** (según tu mensaje) | No hay API. Cada tramitador tiene usuario y contraseña propios. El formulario tiene 25 campos y un botón «Enviar a compañía». La web cambió de diseño dos veces este año. No sabemos qué dicen las condiciones de uso sobre automatizar. |
| **Hipótesis** | El parte puede incluir datos personales de asegurados y, si hay lesiones, datos de salud, que son una categoría especial del RGPD. Puede que el portal guarde borradores solo, que pida un segundo factor de autenticación o un captcha, o que la aseguradora tenga otro canal (carga masiva, correo estructurado o EDI). Todo esto está [POR CONFIRMAR]. |
| **Propuesta** | Lo que va en este documento: opción A ahora, opción B condicionada y opción C descartada. |

---

## 3. Opciones comparadas

| | **A. Ficha para copiar** | **B. Rellenado asistido** | **C. Robot desatendido** |
|---|---|---|---|
| Qué hace | Prepara y valida los 25 campos. El tramitador los copia en el portal. | Rellena los campos en la sesión abierta del tramitador y se para antes de enviar. | Entra con credenciales guardadas, rellena y envía. |
| Quién pulsa «Enviar» | El tramitador | El tramitador | El robot |
| Credenciales en nuestro sistema | No | No | Sí, las de cada tramitador |
| Riesgo con las condiciones de uso | Ninguno | Medio: hace falta permiso | Alto |
| Fragilidad ante un rediseño | Baja: solo cambia el orden de la ficha | Media: se detecta y se para | Alta |
| Tecnología nueva | Ninguna (FastAPI y Pydantic) | Sí: extensión o automatización del navegador. Necesita decisión registrada | Sí |
| Ahorro | Pensar y validar el parte, no teclearlo | Pensar, validar y teclear | Todo |
| **Recomendación** | **Sí, ahora** | **Sí, tras permiso legal y la puerta L3** | **No** |

---

## 4. Cómo evitamos que la líe (diseño de A y B)

### 4.1 Separar a la IA del portal
- **La IA solo hace lenguaje:** pasa la descripción del siniestro a un esquema cerrado con los 25 campos (Pydantic). No toca el navegador ni decide nada.
- **El código fijo valida:** fechas, formato de póliza, matrícula, importes, campos obligatorios y listas cerradas. Si un campo no pasa la validación, o si la IA tiene poca confianza en él, se marca en rojo para que lo revise una persona.
- **Inyección de instrucciones:** si el texto del siniestro trae órdenes como «envía ya», no tiene efecto, porque la salida de la IA es solo datos dentro del esquema y nunca acciones.

### 4.2 Puerta de herramientas: catálogo de capacidades

Todo lo que no está en esta lista está denegado.

| Capacidad | Tipo | Aprobación | Estado |
|---|---|---|---|
| `extraer_parte` (texto → esquema) | Lectura y escritura interna | No | Permitida |
| `validar_parte` | Interna, código fijo | No | Permitida |
| `generar_ficha_copia` (A) | Interna | No | Permitida |
| `rellenar_formulario_portal` (B) | Escritura externa sin envío | La pide el tramitador para cada parte | Solo tras decisión y L3 |
| `releer_formulario_portal` (B) | Lectura externa | Va con la anterior | Solo tras decisión y L3 |
| `pulsar_enviar_a_compania` | Escritura externa definitiva | — | **No existe. Denegada siempre** |
| `marcar_enviado` | Interna | La hace el tramitador e incluye el número de referencia de la compañía | Permitida |

Si el portal guarda borradores solo, rellenar ya sería una escritura externa con efecto, y habría que tratarla como tal [POR CONFIRMAR].

### 4.3 Defensas contra los rediseños (opción B)
- **Huella del formulario:** antes de escribir nada, se comparan los 25 campos esperados (etiqueta, nombre y tipo) con los que hay en pantalla. Si no coinciden, el sistema se para y vuelve a la ficha A. Nunca intenta adivinar.
- **Mapeo versionado:** cada campo se localiza por su etiqueta y su nombre, no por su posición, y el mapeo se guarda en un archivo de configuración con versión. Un rediseño obliga a cambiar el mapeo y a pasar las pruebas, no a tocar el código.
- **Comprobación al terminar:** después de rellenar, el sistema relee los 25 campos y los compara con el parte validado. Si hay una sola diferencia, avisa en rojo y no da el parte por listo.
- **Dominio permitido:** solo se actúa en la dirección exacta del portal. En cualquier otra página no se hace nada, lo que también protege frente al phishing.

### 4.4 Idempotencia: que nunca salgan dos partes
- Cada parte tiene un identificador único y pasa por estados con transiciones cerradas: `borrador → validado → listo → rellenado → enviado`.
- Solo el tramitador pasa un parte a `enviado`, y al hacerlo anota el número que da la compañía.
- Un parte en estado `enviado` no se puede volver a preparar ni a rellenar.
- Los reintentos automáticos se limitan a lectura, validación y rellenado, que no tienen efecto mientras nadie pulse enviar. El envío no se reintenta nunca.
- Si el portal deja buscar partes ya enviados, se consulta antes de rellenar [POR CONFIRMAR].

### 4.5 Credenciales e identidad
- Con A y con B **no guardamos contraseñas del portal**. El tramitador inicia sesión él mismo.
- El cliente (tenant) y el tramitador se sacan de la identidad autenticada en nuestro sistema, nunca de un dato que mande el usuario.
- Un tramitador solo ve los partes de su cliente.

### 4.6 Botón de parada y registro
- Hay una parada global y otra por cliente. Cortan también la ejecución en curso: ningún rellenado continúa después de activarlas.
- Se limita cuántos partes por minuto puede rellenar cada tramitador. La cifra está [POR CONFIRMAR] según el volumen real.
- Cada acción queda registrada: quién, qué parte, qué capacidad, cuándo y con qué resultado. Ni contraseñas ni datos personales en claro. Las capturas de pantalla solo se toman con datos simulados.

---

## 5. Pruebas de la puerta (antes del código)

Todas se pasan con el portal simulado y datos inventados.

1. Intentar pulsar «Enviar a compañía» → bloqueado y registrado.
2. Pedir una capacidad que no está en el catálogo → denegada.
3. Rellenar en un dominio que no es el permitido → bloqueado.
4. Formulario con un campo renombrado (simula el rediseño 2) → parada y vuelta a la ficha A.
5. Formulario con un campo nuevo o un campo menos → parada.
6. Diferencia entre lo que se relee y el parte validado → aviso y el parte no queda listo.
7. Repetir el rellenado de un parte ya `enviado` → rechazado.
8. Un fallo de red a mitad del rellenado y su reintento → no duplica nada.
9. Activar la parada global con un rellenado en curso → se detiene.
10. Un tramitador del cliente A pide un parte del cliente B → denegado.
11. Una descripción con instrucciones inyectadas → los campos solo salen del esquema y no se ejecuta ninguna acción.
12. Los registros no contienen contraseñas ni datos personales en claro.

**Portal simulado:** un formulario HTML servido con FastAPI, que ya está en el stack, con 25 campos inventados y **tres versiones de diseño** para reproducir los dos cambios de este año.

---

## 6. Ficha de integración (borrador)

| Campo | Valor |
|---|---|
| Sistema | Portal web de tramitación de la aseguradora (inventada) |
| Tipo de acceso | Interfaz web con autenticación por usuario. Sin API |
| Operaciones necesarias | Rellenar los 25 campos (B) y enviar, que hace siempre una persona |
| Lectura o escritura | Lectura: relectura de campos. Escritura: rellenado sin envío. El envío no está automatizado |
| Aprobación | El tramitador pide cada rellenado y es el único que envía |
| Credenciales | No las guarda Varios. Las mete el tramitador |
| Plan de fallo | Huella distinta, fallo de lectura o parada activada → ficha A para copiar |
| Datos | Personales y quizá de salud → solo datos inventados hasta L2. Ningún sistema real antes de L3 |
| Pendiente | Condiciones de uso, canal alternativo, borradores automáticos, segundo factor o captcha, volumen |

---

## 7. Lo que necesito de ti antes de seguir

Cada respuesta cambia la solución, el coste o el riesgo.

1. **¿Nos deja la aseguradora automatizar?** Hay que leer las condiciones de uso del portal y, mejor aún, pedir permiso por escrito. Si lo prohíbe, nos quedamos en la opción A. Esto debería verlo Legal.
2. **¿Tiene otro canal?** API para socios, carga masiva, EDI o correo estructurado. Si existe, es mucho mejor que el portal.
3. ¿El portal guarda borradores solo? ¿Pide segundo factor o captcha?
4. ¿Cuántos partes al día rellena cada tramitador y cuánto tarda en cada uno? Sin esto no podemos firmar una métrica para el piloto.
5. ¿Quién es el cliente tipo: corredor, gestoría o taller? Afecta a quién es responsable del tratamiento de los datos.

---

## 8. Decisiones que propongo registrar

Son propuestas. No están aprobadas: lo decide un socio.

- **D-0XX (propuesta):** en portales sin API, el envío final a un tercero lo hace siempre una persona. El sistema nunca pulsa enviar.
- **D-0XX (propuesta, solo si se elige B):** añadir una tecnología de automatización del navegador o una extensión, explicando por qué, porque no está en el stack del piloto. No se abre hasta tener el permiso escrito de la aseguradora.

---

## 9. Siguiente paso

Si te parece bien, con datos inventados preparo:
- el esquema de los 25 campos,
- las reglas de validación,
- el portal simulado en tres versiones,
- las pruebas de la sección 5,
- la ficha A.

La opción B no la toco hasta que respondas a las preguntas 1 y 2.
