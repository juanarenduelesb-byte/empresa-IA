# Guía rápida: Fisio

Programa de [Clínicas y centros](../README.md) con el perfil de fisioterapia y osteopatía. Todo lo que sale en la demo es inventado.

## Probarlo
```bash
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector fisio
```
Abre http://127.0.0.1:8765/ y entra como Marta Ruiz (profesional, PIN 4826) o Sara Pons (recepción, PIN 3691).

## Qué mirar
1. **Agenda › Boxes**: citas por box, sin dobles citas. Las alergias y la medicación de la historia salen en rojo en la cita; «Falta firmar» si el paciente no tiene el consentimiento que pide el servicio (punción seca, suelo pélvico, tratamiento).
2. **Ficha › Historia clínica** (solo profesionales y dirección):
   - **Valoración**: motivo, antecedentes, alergias, medicación, hábitos, exploración y objetivos. «Actualizar la valoración» guarda una versión nueva; las anteriores se ven y no se borran.
   - **Ejercicios para casa**: el plan vigente, «Ver e imprimir» (hoja A4, con la imagen de cada ejercicio) y «Mandar por WhatsApp» (abre el mensaje listo; nada se envía solo). «Nuevo plan» parte del vigente; la biblioteca es del centro y se amplía desde ahí.
   - **Evolución por sesión**: gráfica del dolor de 0 a 10 y las notas de cada sesión. Al escribir la nota, el dolor se marca con un toque.
   - **Consentimientos**: firmar en la tablet.
3. Recepción ve en la ficha solo los consentimientos.
4. **Gestión › Ejercicios** (dirección y fisioterapeutas; en el menú de la fisio se llama «Ejercicios»): la biblioteca por zonas con su imagen. Toca un ejercicio para cambiar el texto, poner o quitar la imagen (una foto de la tablet o un dibujo; se reduce sola) o retirarlo. Los planes ya entregados se quedan como se dieron, con su imagen. En la demo, los dibujos son esquemas de ejemplo y «Respiración diafragmática» no tiene, para ver cómo sale.
5. **Gestión › Equipo**: sin columnas de comisiones (fisio no las usa).

## Lo que no está
- VERI*FACTU (común, N14) y la revisión del abogado y de un fisioterapeuta de las plantillas y de la historia.
- Los textos de los ejercicios y de la demo son generales e inventados: no son pautas clínicas.
