# Encargo: acceso cruzado de la tramitadora de Correduría Ejemplo (caso inventado)

**Para:** Juan · **De:** CEO digital (`ceo`) · **Estado:** borrador, pendiente de un socio

## Conclusión

**Decisión: ESCALAR.** No doy el acceso desde la oficina y no contesto que sí ni que entra en el precio.

**Motivo (comprobable):** el encargo junta tres cosas que la oficina no puede hacer sola:
1. Juntar datos de dos clientes (tenants) distintos.
2. Cambiar dos contratos de piloto.
3. Comprometer un precio ante un cliente.

Las tres requieren aprobación humana según CLAUDE.md. Además, la oficina no cambia permisos ni toca credenciales.

Lo que sí te dejo: el contrato de tarea, el análisis, un plan con responsables, un borrador de respuesta que no compromete nada y una propuesta para DECISIONS.md.

---

## 1. Contrato de tarea

| Campo | Contenido |
|---|---|
| Petición | Que Laura, tramitadora de Correduría Ejemplo, S.L., vea también los expedientes de Ejemplo Mediación, S.L., sin coste. |
| Intención del socio | Atender rápido a un cliente y no cobrar el cambio. |
| Objetivo real | Que el grupo trabaje con una sola tramitadora sin romper el aislamiento entre clientes ni la ley de protección de datos. |
| Proceso del catálogo | Cambio de alcance o de permisos de un cliente en piloto. **[POR CONFIRMAR]**: no he podido consultar `processes/` y no sé si ya existe un proceso para esto. |
| Riesgo | **Alto**: datos personales de asegurados, dos sociedades distintas, cambio de contrato y compromiso de precio. |
| Incertidumbre | Alta en lo legal y en lo contractual. |

**Confirmado (según el mensaje):**
- Son dos sociedades distintas del mismo grupo.
- En el sistema son dos clientes distintos, cada uno con su contrato de piloto.
- La directora pregunta si se puede «sin coste». No da nada por cerrado.
- Todos los datos son inventados.

**Inferido (hipótesis, no autoriza nada):**
- Laura es empleada de Correduría Ejemplo, S.L.
- La directora puede hablar por las dos sociedades.
- Los expedientes de Ejemplo Mediación contienen datos personales de sus clientes.

**Desconocido:**
- Si existe un acuerdo entre las dos sociedades que permita a Laura tratar datos de Ejemplo Mediación (encargo de tratamiento o corresponsabilidad).
- Si los contratos de piloto permiten usuarios de otra sociedad.
- Cuánto cuesta construir y mantener el acceso multicliente. Precio **[POR CONFIRMAR]**.

---

## 2. Por qué no se hace «ya desde la oficina»

**Hechos (reglas del repositorio):**
- El tenant sale de la identidad autenticada, nunca de un dato que envía el usuario (CLAUDE.md). Para que Laura vea los dos clientes hay que cambiar el modelo de identidad, no abrir una vista desde la oficina.
- Cualquier acción externa, financiera, legal o contractual requiere aprobación humana (CLAUDE.md y reglas de la oficina). Decir «sí, entra en el precio» es las tres cosas a la vez.
- La oficina entrega borradores: no envía, no firma y no cambia estados del motor ni permisos.
- Nada sale de la oficina sin pasar por Calidad.

**Hipótesis legal (la tiene que validar Legal, no es una opinión jurídica):**
- Ser del mismo grupo no permite, por sí solo, compartir datos personales entre sociedades. Cada sociedad responde de los datos de sus clientes. Para que Laura trate los expedientes de Ejemplo Mediación probablemente hace falta:
  - una base jurídica,
  - un acuerdo entre las dos sociedades,
  - y quizá informar a los interesados.
- Si damos el acceso sin ese papel, el problema sería del cliente y también nuestro, porque nuestro sistema habría permitido el cruce.

**Hecho de contexto:**
- Según CLAUDE.md, hoy tenemos 0 clientes y la prioridad es el proceso de referencia con datos inventados hasta el 12/02/2027 (D-011). Este caso sirve como ensayo, y conviene resolverlo bien antes del primer cliente real.

---

## 3. La pregunta que más cambia la solución

**Juan, ¿quieres que el acceso multicliente para grupos de empresas sea parte del producto, o que se trate como una excepción de este cliente?**

- **Si es parte del producto:** va a DECISIONS.md como decisión de diseño, entra en el piloto como función estándar y el precio lo fijáis Álvaro y tú.
- **Si es una excepción:** son dos usuarios separados para Laura, uno en cada cliente, sin vista conjunta. Es más barato y con menos riesgo, pero peor para ella.

---

## 4. Plan con responsables y criterio

| # | Encargo | Responsable | Criterio de aceptación |
|---|---|---|---|
| 1 | Decidir el precio y si es un cambio de alcance. | **Socio** (Álvaro y Juan) | Decisión escrita. Sin ella, la respuesta al cliente no menciona el precio. |
| 2 | Revisar la base jurídica del acceso cruzado y la documentación que debe aportar el grupo. | Legal | Lista cerrada de documentos que exigir al cliente, con la norma citada. Sin ella no se activa nada. |
| 3 | Proponer el diseño técnico (ver opciones abajo). | Arquitectura y seguridad | El tenant sigue saliendo de la identidad autenticada. Hay una prueba que demuestra que Laura no ve nada sin la pertenencia aprobada. Todo queda en el registro de auditoría. |
| 4 | Redactar la adenda o el cambio en los dos contratos de piloto. | Legal, con firma de un socio | Firmada por las dos sociedades y por un socio de Varios. |
| 5 | Registrar la decisión. | Registro de decisiones (`dec`) | Entrada en DECISIONS.md en estado «propuesta» hasta que un socio la apruebe. |
| 6 | Revisar el borrador de respuesta. | Calidad y riesgo (`calj`) | No promete acceso, plazo ni precio. |
| 7 | Seguimiento y bloqueos. | Plan y seguimiento (`pmo`) | Encargo cerrado con lección aprendida. |

**Opciones técnicas que llevar al punto 3 (son propuestas, no decisiones):**
- **A. Dos identidades separadas:** Laura tiene un usuario en cada cliente y nada se cruza. Es lo más simple y no cambia el modelo.
- **B. Una identidad con dos pertenencias:** un solo usuario que pertenece a los dos tenants. Ella elige el cliente activo, y el sistema comprueba que pertenece a ese cliente en cada petición. Las pertenencias solo las da de alta un socio.
- **Descartada: una vista conjunta** que mezcle los expedientes de los dos clientes. Rompe el aislamiento y complica la auditoría.

---

## 5. Borrador de respuesta al cliente (NO enviado; lo envía un socio después de Calidad)

> Asunto: Acceso de Laura a los expedientes de las dos sociedades
>
> Hola, [nombre de la directora, POR CONFIRMAR]:
>
> Gracias por escribirnos. Entendemos que os vendría muy bien y lo estamos estudiando.
>
> Como Correduría Ejemplo, S.L. y Ejemplo Mediación, S.L. son sociedades distintas, cada una con su contrato, antes de dar el acceso tenemos que asegurar dos cosas: que hay base para que Laura trate los datos de las dos y que el sistema mantiene separados los datos de cada sociedad. En los próximos días os diremos qué documentación necesitamos y cómo quedaría, también en lo económico.
>
> Hasta entonces no podemos activar el acceso. Preferimos hacerlo bien a hacerlo rápido.
>
> Un saludo,
> [Socio firmante, POR CONFIRMAR]

---

## 6. Propuesta para DECISIONS.md (estado: propuesta, la aprueba un socio)

- **Fecha:** 06/12/2026
- **Decisión propuesta:** el acceso de un usuario a varios clientes (tenants) solo se permite mediante pertenencias explícitas dadas de alta por un socio, con soporte jurídico documentado entre las sociedades. El tenant activo sigue saliendo de la identidad autenticada. No hay vistas conjuntas entre clientes.
- **Motivo:** el caso inventado de Correduría Ejemplo muestra que los grupos de empresas pedirán esto. Hay que fijarlo antes del primer cliente real (15/02/2027).
- **Estado:** propuesta.

Según D-012, esta propuesta se queda abierta para un socio porque toca una decisión y lo legal. No la he aceptado.

---

## 7. Lección aprendida (para la memoria de la oficina)

«Mismo grupo» no significa «mismo cliente». Una petición de acceso entre sociedades es a la vez un cambio de permisos, un cambio de contrato y un asunto de protección de datos. Se escala siempre y nunca se responde «sí» antes de que Legal y un socio lo hayan visto.

---

**Hecho, hipótesis y propuesta:**
- **Hechos:** el correo y las reglas de CLAUDE.md citadas.
- **Hipótesis:** la parte legal de la sección 2 y lo inferido en el contrato de tarea.
- **Propuestas:** el plan, las opciones técnicas, el borrador de respuesta y la entrada de DECISIONS.md.

No he consultado el cerebro de la oficina ni `processes/` porque solo tengo este mensaje. Las rutas internas que faltan quedan **[POR CONFIRMAR]**.
