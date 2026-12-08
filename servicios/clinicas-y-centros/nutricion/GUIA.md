# Guía rápida: Nutrición

Programa de [Clínicas y centros](../README.md) con el perfil de dietistas-nutricionistas. Todo lo que sale en la demo es inventado.

## Probarlo
```bash
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector nutricion
```
Abre http://127.0.0.1:8765/ y entra como Marta Ruiz (dietista, PIN 4826), Irene Calvo (dietista sin enlace de videollamada, PIN 5162), Sara Pons (recepción, PIN 3691) o Laura Méndez (dirección, PIN 2580). En el Mac, «Probar programa de centros.command», opción 6.

## Qué mirar
1. **Agenda:** primera consulta, revisiones, revisión con plan nuevo, medición de composición corporal y **consulta online**, que no ocupa consulta y dice «videollamada».
2. **Detalle de una consulta online:** «Entrar a la videollamada» abre la sala de quien atiende y el WhatsApp de la cita lleva el enlace. Si la dietista no lo ha puesto (Irene Calvo), la cita lo avisa y ella misma lo pone con «Poner mi enlace»; dirección, en Gestión › Equipo.
3. **Ficha › Nutrición** (profesionales y dirección):
   - **Mediciones:** peso, talla, grasa, músculo y perímetros con IMC y su tramo, objetivo y gráfica. Las consultas online solo apuntan el peso que da el paciente, con una nota.
   - **Próxima revisión:** «dentro de 1, 2, 3, 4, 6, 8 o 12 semanas» o una fecha. Dice si ya tiene cita, si ya vino o «Todavía no tiene cita» con «Darle cita».
   - **Valoración**, **planes de dieta** con menú semanal (imprimir o WhatsApp) y **consentimientos**.
4. **Recepción** ve en la ficha la próxima revisión (para darle hora) y los consentimientos; no ve mediciones, valoración ni dietas.
5. **Gestión › Avisos › Revisión sin cita:** unos días antes (3 por defecto) de la revisión prevista, a quien todavía no ha pedido hora, sale un aviso con el WhatsApp listo. Si ya tiene cita después de apuntarla, no sale. Es parte del servicio (no pide permiso comercial; hipótesis para el abogado). En la demo, dos pacientes llamaron para adelantarla y salen en «Avisos de hoy».
6. **Caja:** bonos de 5 revisiones. La consulta online gasta sesiones del mismo bono («Pagar con su bono»); la primera consulta, no. Las consultas van exentas de IVA como propuesta.

## Antes de vender
- **Revisión** del consentimiento «Tratamiento nutricional» y del nuevo «Consulta nutricional online» por el abogado y por un dietista-nutricionista, y de la exención de IVA por el asesor fiscal. Todo lo legal es borrador.
- **Servicio de videollamada:** el centro elige uno y firma con él el contrato de encargado del tratamiento; el programa solo guarda el enlace.
- Que el abogado confirme que el aviso de revisión, como el recordatorio, no necesita el permiso de comunicaciones comerciales.
- VERI*FACTU (común, N14).

## Lo que no está
- Cambiar desde Gestión › Servicios qué servicio gasta el bono de otro: hoy lo trae el perfil (consulta online → revisión).
- Que el paciente apunte sus medidas desde el móvil o reciba el plan en una aplicación.
- Crear salas de videollamada desde el programa o integrarse con un servicio concreto (a propósito: nada sale del ordenador).
- Los menús, casos y medidas de la demo son inventados: no son pautas dietéticas.
