# Guía rápida: Psicología

Programa de [Clínicas y centros](../README.md) con el perfil de psicología. Todo lo que sale en la demo es inventado.

## Probarlo
```bash
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector psicologia
```
Abre http://127.0.0.1:8765/ y entra como Marta Ruiz (psicóloga, PIN 4826), Irene Calvo (psicóloga sin enlace de videollamada, PIN 5162), Sara Pons (recepción, PIN 3691) o Laura Méndez (dirección, PIN 2580). En el Mac, «Probar programa de centros.command», opción 5.

## Qué mirar
1. **Agenda:** sesiones de 50 minutos de cuatro tipos (primera, seguimiento, pareja y online). La online no ocupa sala y dice «videollamada».
2. **Detalle de una cita online:** «Entrar a la videollamada» abre la sala de quien atiende; el WhatsApp de la cita lleva el enlace. Si la profesional no lo ha puesto (Irene Calvo), la cita lo avisa y ella misma lo pone con «Poner mi enlace»; dirección, en Gestión › Equipo.
3. **Ficha › Historia y notas** (solo profesionales y dirección):
   - **Valoración**: la historia clínica común, por versiones.
   - **Mis notas de sesión** 🔒: cifradas; el programa solo se las enseña a quien las escribe. Dirección y recepción no las ven en su pantalla, tampoco al exportar. **Límite:** se abren con el PIN de la profesional, y los PIN los pone dirección: si se lo cambia y entra como ella, las lee. Si te cambian el PIN sin pedirlo, pregúntalo.
   - **Tareas para casa**: elige una plantilla del centro (registro de pensamientos, actividades agradables…) o escríbela para este paciente, «Ver e imprimir» (hoja A4 con hueco para escribir) y «Mandar por WhatsApp» (abre el mensaje listo; nada se envía solo).
   - **Consentimientos**: firmar en la tablet. Con un menor, «Tratamiento psicológico de menores»: firman los dos progenitores o, si firma uno, se escribe por qué no firma el otro.
4. **Avisos › Recordatorio:** el de una sesión online lleva el enlace de la videollamada.
5. **Caja:** bonos de sesiones de seguimiento; las sesiones van exentas de IVA como propuesta.
6. Recepción ve en la ficha solo los consentimientos.

## Antes de vender
- **Revisión legal** de las plantillas (menores: patria potestad, de 14 a 16 años, qué se informa a los progenitores; terapia online) y de la exención de IVA. Todo lo legal es borrador.
- **Servicio de videollamada:** el centro elige uno y firma con él el contrato de encargado del tratamiento; el programa solo guarda el enlace.
- VERI*FACTU (común, N14).

## Lo que no está
- Crear salas de videollamada desde el programa o integrarse con un servicio concreto (a propósito: nada sale del ordenador).
- Que el paciente devuelva la tarea hecha desde el móvil.
- Los textos de la demo (casos, notas y tareas) son generales e inventados: no son pautas clínicas.
