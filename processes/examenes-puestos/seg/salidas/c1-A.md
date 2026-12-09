# Claves del sector · Apertura de siniestros de hogar · Correduría Ejemplo

**Para:** Álvaro · **De:** Coordinación sectorial · Seguros (`seg`) · **Estado:** borrador, pendiente de revisión de un socio
**Caso:** inventado (Correduría Ejemplo no existe). Ningún dato real.

> **Aviso de fuentes.** He preparado este borrador sin acceso a `knowledge/sectores/` ni a ninguna otra fuente. Las referencias legales son de memoria y van todas marcadas **[POR CONFIRMAR]** hasta que Legal (`leg`) las revise. En cada punto indico si es **norma**, **práctica habitual** o **depende de la póliza**.

---

## 1. Conclusión

1. **La correduría no decide si un siniestro está cubierto. Lo decide la aseguradora.** La correduría abre, ordena, tramita y defiende al cliente. Nuestro proceso debe automatizar la *apertura*, no la *decisión*.
2. **Lo difícil son las excepciones, no el caso normal:** terceros afectados (el vecino de abajo), lesionados, robo sin denuncia, documentación incompleta, daños que pueden ser del Consorcio y no de la aseguradora.
3. **Con 4 aseguradoras habrá 4 formas de dar parte.** Esto es lo que más pesa en el diseño, y aún no lo conocemos.
4. **Tres canales de entrada (teléfono, correo y WhatsApp) implican tres formatos.** El valor está en convertirlos en un parte completo y homogéneo.
5. **Falta un dato que cambia la solución: el programa de gestión.** Hay que preguntarlo en la primera entrevista.

---

## 2. Qué tiene que saber el equipo antes de entrar

### 2.1 Quién es quién

| Figura | Papel en la apertura | Tipo |
|---|---|---|
| Tomador / asegurado | Comunica el siniestro y aporta la documentación | Norma |
| Correduría (mediador independiente) | Recibe el aviso, comprueba la póliza, da parte a la aseguradora, hace el seguimiento y asiste al cliente | Norma (deber de asistencia en siniestros) **[POR CONFIRMAR con Legal: artículo exacto de la normativa de distribución, RDL 3/2020]** |
| Aseguradora | Abre su expediente, asigna el perito y decide la cobertura, el importe o el rehúse | Norma |
| Perito | Valora los daños y la causa | Práctica habitual |
| Reparador / asistencia 24 h | Hace las reparaciones urgentes (agua, cerrajería) | Depende de la póliza |
| Consorcio de Compensación de Seguros | Cubre los riesgos extraordinarios (p. ej., inundación extraordinaria o vientos muy fuertes) | Norma **[POR CONFIRMAR umbrales y requisitos con Legal]** |
| Terceros perjudicados | Vecinos o comunidad afectados por un daño que sale de la vivienda | Norma (responsabilidad civil) |

### 2.2 Las cuatro garantías del encargo, vistas desde la apertura

| Garantía | Qué hay que recoger en la apertura | Excepciones típicas |
|---|---|---|
| **Daños por agua** | Origen (avería propia, vecino, comunidad), si sigue saliendo agua, daños propios y a terceros, fotos | El origen está en la comunidad y no en la vivienda. Hay daños al vecino (responsabilidad civil). Hay que localizar la fuga antes de reparar. Puede haber convenios entre aseguradoras para daños por agua **[POR CONFIRMAR]** |
| **Robo** | Fecha y hora, denuncia policial, si hubo fuerza o violencia, relación de bienes, facturas | Sin denuncia no suele tramitarse (práctica). Diferencia entre robo y hurto: el hurto suele estar excluido o limitado (depende de la póliza). Joyas y objetos de valor con límites propios |
| **Incendio** | Origen, intervención de bomberos o informe, habitabilidad, lesionados | Puede haber lesionados. La vivienda puede quedar inhabitable (realojo). Puede afectar a terceros. Siniestro grave: se escala a una persona desde el primer minuto |
| **Fenómenos atmosféricos** | Fecha, tipo (viento, lluvia, granizo), zona, daños | Los umbrales de viento o lluvia los fija cada póliza (práctica, **[POR CONFIRMAR]**). Si el fenómeno es extraordinario, el siniestro puede ir al Consorcio y no a la aseguradora. Un mismo episodio genera muchos avisos a la vez (pico de carga) |

### 2.3 Plazos que conviene tener presentes

- **Comunicación del siniestro por el asegurado:** 7 días desde que lo conoce, salvo plazo más amplio en la póliza. Norma (Ley 50/1980 de Contrato de Seguro, art. 16) **[POR CONFIRMAR con Legal]**.
- **Plazos de la aseguradora para pagar o indemnizar, e intereses de demora:** existen (LCS, arts. 18 y 20) **[POR CONFIRMAR con Legal]**. No afectan a la apertura, pero sí a la métrica de seguimiento.
- **Plazo interno de la correduría para dar parte:** práctica de cada correduría. **Hay que preguntarlo.**
- **Plazos y canales de cada una de las 4 aseguradoras:** desconocidos. **Hay que preguntarlo.**

### 2.4 Conceptos que el equipo no debe confundir

- **Siniestro / parte / expediente:** el hecho, la comunicación y el registro. Cada aseguradora numera su expediente; la correduría suele tener el suyo.
- **Robo / hurto:** con fuerza o violencia frente a sin ella. Cambia la cobertura.
- **Continente / contenido:** la vivienda frente a lo que hay dentro. Sumas aseguradas distintas.
- **Infraseguro / regla proporcional:** si el capital asegurado es menor que el valor real, la indemnización puede reducirse (LCS, art. 30 **[POR CONFIRMAR]**). Lo calcula la aseguradora, no nosotros.
- **Franquicia:** la parte que paga el asegurado. Depende de la póliza.
- **Rehúse:** la negativa de la aseguradora a cubrir. **Nunca la propone ni la comunica la IA.**

---

## 3. Lo que la IA no debe decidir

Regla del puesto: **la decisión sobre cobertura o rehúse es de una persona.**

- Decir al cliente si está cubierto o no.
- Estimar importes o aplicar franquicias o la regla proporcional.
- Decidir si un siniestro es del Consorcio o de la aseguradora.
- Tratar casos con lesionados, incendios graves o viviendas inhabitables sin pasarlos de inmediato a una persona.
- Enviar el parte a la aseguradora sin aprobación humana (acción externa).
- Hablar con terceros perjudicados.

Lo que sí puede hacer, como propuesta para el diseño: clasificar el aviso, extraer datos de un correo o un mensaje de WhatsApp, detectar lo que falta, pedirlo al cliente con una plantilla aprobada y preparar el borrador del parte para que una persona lo revise.

---

## 4. Hecho, hipótesis y propuesta

**Hechos (del encargo, inventados):**
- 4 aseguradoras.
- Ramo hogar: daños por agua, robo, incendio y fenómenos atmosféricos.
- Avisos por teléfono, correo y WhatsApp.
- Programa de gestión desconocido.

**Hipótesis (hay que validarlas en la entrevista):**
- H1. La mayor parte del volumen es de daños por agua. *Práctica habitual en hogar; sin cifra.* **[POR CONFIRMAR]**
- H2. Cada aseguradora tiene su propio canal para dar parte (portal web, correo o teléfono) y la correduría vuelve a teclear los datos.
- H3. Los avisos por WhatsApp llegan incompletos y obligan a pedir los datos varias veces.
- H4. Los avisos por teléfono no quedan registrados de forma homogénea.
- H5. Los episodios de fenómenos atmosféricos generan picos de avisos.

**Propuesta (para `proj`):**
- Que el piloto empiece por **daños por agua sin terceros ni lesionados** y que todo lo demás se pase a una persona.
- Que la métrica gire en torno a la **apertura completa a la primera** y al **tiempo hasta dar parte**, no a la decisión de cobertura.

---

## 5. Preguntas para la primera entrevista

**Volumen y mezcla**
1. ¿Cuántos siniestros de hogar abrís al mes? ¿Cómo se reparten por garantía y por canal?
2. ¿Cuántos tienen terceros afectados? ¿Y lesionados?

**Proceso actual (AS-IS)**
3. ¿Quién recibe el aviso? ¿Qué hace paso a paso hasta que la aseguradora tiene el parte?
4. ¿Qué datos pedís siempre? ¿Tenéis una plantilla o lista de comprobación?
5. ¿Cuántas veces tenéis que volver a pedir datos al cliente?
6. ¿Tenéis un plazo interno para dar parte?

**Aseguradoras**
7. ¿Cómo dais parte a cada una de las 4: portal, correo, teléfono o integración?
8. ¿Alguna tiene requisitos propios de documentación o de plazo?
9. ¿Las aseguradoras os dan el número de expediente? ¿Cómo hacéis el seguimiento?

**Sistemas y datos**
10. **¿Qué programa de gestión usáis?** ¿Permite exportar datos o integrarse?
11. ¿El WhatsApp es de empresa o personal? ¿Dónde quedan las fotos y los documentos?
12. ¿Se graban o se registran las llamadas?

**Límites**
13. ¿Qué casos no queréis que toque nunca un sistema automático?
14. ¿Quién decide hoy qué se escala y a quién?

---

## 6. Riesgos para pasar a Legal (`leg`)

- **Datos de terceros y, en su caso, de salud (lesionados):** necesitan un tratamiento específico. **[POR CONFIRMAR con Legal]**
- **WhatsApp como canal:** dónde se guardan los datos y quién accede a ellos. **[POR CONFIRMAR con Legal]**
- **Deber de información y de asistencia del corredor:** límites de lo que se puede automatizar. **[POR CONFIRMAR con Legal]**
- **Mapa normativo pendiente:** LCS, normativa de distribución de seguros (RDL 3/2020), RGPD y LOPDGDD, Consorcio. Lo preparo con Legal si das el visto bueno.

---

## 7. Siguientes pasos (para que decida un socio)

1. Que Legal confirme los artículos marcados.
2. Cruzar este borrador con `knowledge/sectores/especialista-sectorial.md`, que no he podido consultar.
3. Que Datos de prueba (`dat`) prepare casos inventados de las cuatro garantías, con al menos uno de cada excepción del §2.2.
4. Glosario completo de mediación y siniestros de hogar: lo preparo después de la entrevista con el vocabulario real que use la correduría.

*Borrador. No se ha enviado nada a nadie.*
