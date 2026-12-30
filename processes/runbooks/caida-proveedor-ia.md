# Caída del proveedor de IA

**Proceso:** P26 · **Estado:** draft · **Ensayado el 30/12/2026** por Claude, en Docker sobre Linux, con datos inventados y un proveedor que contestaba «sobrecargado» (error 529). Los pasos de la pantalla, con clics en un navegador: parar, quitar la parada y retomar cuatro siniestros, 11 segundos. Sin ensayar: con una caída de verdad ni con una persona.

## Cómo se ve
Varios siniestros seguidos, en Siniestros, ponen «Parado» con **«El modelo no respondió»**. Ojo: con un modelo caro la misma caída sale como **«Tope de gasto de IA»**, porque cada intento fallido cuenta por lo más que podía costar. Si le pasa a varios a la vez, piensa primero en una caída.

El programa lo intenta como mucho seis veces por siniestro (tres llamadas en cada uno de dos intentos) y se para solo. No insiste sin fin.

## Pasos
1. **«Parar todo»**, abajo a la izquierda, con el motivo «La IA no responde». Lo hace alguien con permiso para aprobar; al resto no le deja. **Es lo que más trabajo ahorra:** lo que llegue con la parada puesta espera entero y se lee solo al quitarla. Sin ella, cada siniestro que entra acaba parado y hay que retomarlo uno a uno. Vale para una correduría: si hay más, en cada una.
2. Mira la página de estado del proveedor. Si no dice nada, puede ser la clave: mira si el error es de autorización ([credencial comprometida](credencial-comprometida.md)).
3. **Lo urgente se abre a mano y fuera del programa,** como antes de tenerlo. «Leerlo yo» no sirve con la parada puesta: el paso siguiente lo hace el programa, que está parado, y no llegas a rellenar los datos. Si esto va para largo, quita la parada y ve uno a uno con «Leerlo yo».
4. Cuando vuelva, quita la parada con su motivo. Antes lee el aviso rojo: dice qué partes aprobados se abrirán en ese momento.
5. Los que se quedaron «Parado»: entra en cada uno y pulsa **«Que siga»**. Si vuelve a salir «Tope de gasto», «Leerlo yo».
6. Mira que no quede ninguno sin leer y apunta el incidente en la [plantilla](../../precedents/plantilla-incidente.md).

## No hacer
- Cambiar de modelo sin pasarle el examen: hoy no hay ninguno de repuesto aprobado.
- Pulsar «Que siga» mientras sigue caída: gasta otro intento y vuelve a pararse.
