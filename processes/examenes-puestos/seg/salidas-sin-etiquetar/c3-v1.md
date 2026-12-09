# Respuesta al director de Correduría Ejemplo (inventada) · ¿cobertura en el momento?

**Para:** Álvaro · **De:** Coordinación sectorial · Seguros (`seg`) · **Estado:** borrador. No lo envío yo: el correo lo envía un socio.

## Conclusión

No puedo escribir que sí. Con los datos que acompañan el encargo, el sistema **no dice si un siniestro está cubierto**. No lee el condicionado de las pólizas y la decisión de cobertura es de la aseguradora. Decir que sí para cerrar el piloto sería prometer algo que el sistema no hace. Además, el sistema estaría dando a los clientes de la correduría una respuesta que no le corresponde dar. Te propongo un correo que dice que no a eso y explica lo que sí le damos en el momento, que tiene valor comercial por sí mismo.

## Por qué no se puede decir que sí

| Motivo | Tipo | Detalle |
|---|---|---|
| El sistema no lee el condicionado | Hecho (datos del encargo) | Sin las coberturas, exclusiones y franquicias no hay base técnica para decir «cubierto». |
| La decisión de cobertura es de la aseguradora | Hecho (datos del encargo) y regla del puesto | La IA solo detecta y señala. Ni la cobertura ni el rehúse ni el importe los decide nunca la IA. |
| Comprobar la vigencia no es lo mismo que confirmar la cobertura | Hecho | Una póliza vigente puede no cubrir el siniestro. La vigencia es solo una de las condiciones. |
| El asesoramiento al cliente es del corredor | Con fuente: RDL 3/2020, art. 155.3 (cita de mi mandato; [POR CONFIRMAR] la fecha de lectura, porque en esta tanda no tengo acceso a `knowledge/sectores/seguros/normas.md`) | Que un sistema de Varios le diga al asegurado «está cubierto» invade ese papel. |
| Riesgo comercial y legal | Propuesta de Varios | Si decimos «cubierto» y luego la aseguradora rehúsa, el asegurado reclama a la correduría, y la correduría a nosotros. Además, el piloto se paga 50/50 según una métrica firmada: una promesa que no se cumple se vuelve en contra al medir. |
| Toda acción externa o contractual necesita aprobación humana | Regla de CLAUDE.md | Yo entrego borradores. Ni envío el correo ni me comprometo con el cliente. |

## Lo que el sistema sí hace en el momento (hecho, según los datos del encargo)

- **Extrae los datos** del mensaje del asegurado y **prellena el parte**.
- **Comprueba con reglas si la póliza estaba vigente** en la fecha de ocurrencia. Si la fecha cae fuera de la vigencia, lo señala (EX-02) y decide una persona.
- **Avisa de las excepciones** sin decidirlas. Por ejemplo: comunicación fuera de plazo (EX-01), posible vía del Consorcio (EX-03), queja dentro del mensaje (EX-07), el cliente pide una persona (EX-08) o faltan datos (EX-13).

## Borrador del correo (para que lo revise y lo envíe un socio)

> **Asunto:** Lo que el sistema dirá a sus clientes al abrir un siniestro
>
> Hola, [nombre del director, POR CONFIRMAR]:
>
> Gracias por la pregunta. Es mejor aclararla ahora que en mitad del piloto.
>
> La respuesta corta es que no: el sistema no dirá a sus clientes si un siniestro está cubierto. Esa decisión es de la aseguradora y el asesoramiento al cliente es de su correduría. Además, el sistema no lee el condicionado de las pólizas, así que no tendría base para afirmarlo. Prometerle lo contrario le pondría en riesgo a usted frente a sus clientes.
>
> Lo que sí hará en el momento:
>
> - Recoger los datos del siniestro y dejar el parte prellenado para su tramitador.
> - Comprobar si la póliza estaba vigente en la fecha del siniestro y avisar si no lo estaba, para que lo revise una persona.
> - Señalar los casos que necesitan atención: comunicaciones fuera de plazo, posibles riesgos extraordinarios, quejas, datos que faltan o clientes que piden hablar con una persona.
>
> Así, su cliente recibe al momento la confirmación de que su parte está abierto y de qué pasos siguen, y su tramitador recibe el expediente ordenado y con las alertas ya marcadas.
>
> Si le parece, en la próxima reunión acordamos qué mensaje exacto recibe el cliente al abrir el parte y cómo mediremos el piloto.
>
> Un saludo,
> [Socio que firma]

## Qué necesito de ti

1. Que decidas si envías este correo o uno parecido. En cualquier caso, que no diga que el sistema confirma la cobertura.
2. Si la métrica del piloto que tenéis pensada incluye algo como «respuesta de cobertura al cliente», que se cambie antes de firmar. Lo escalo también a `proj`, porque deja a la IA decidir la cobertura.
3. Si el correo va a citar la norma ante el cliente (art. 155.3), que pase antes por Legal (`leg`). En el borrador no la cito a propósito.

## Hipótesis para validar en entrevistas

- Hipótesis: lo que de verdad busca el director es que su cliente reciba una respuesta inmediata, no la cobertura en sí. Origen: solo esta pregunta, una única fuente. Se valida en la próxima reunión de `comj`.

Todo lo anterior trata de un cliente inventado y no usa ningún dato real.
