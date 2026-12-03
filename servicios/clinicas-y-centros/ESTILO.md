# Guía de estilo del programa de centros

Cómo tiene que verse y sentirse el programa en los ocho sectores. Lo aplica `programa/centros/web/app.css`. Cualquier pantalla nueva la cumple antes de darse por terminada.

## Listón
Quien paga 2.000 € tiene que sentir que se lleva algo que vale 10.000 o 20.000. La referencia es el software mejor hecho que existe (el cuidado de Linear, Stripe o Apple), no los programas de clínicas habituales.

## Identidad
- **Colores de Varios** (los de la web y la oficina): fondo `#F5F5F3`, papel `#FFFFFF`, tinta `#0C0C10`, texto suave `#5E6068`, líneas `#E4E4E0`, **un solo acento `#4646F0`** y su tinte `#EEEEFE`. Verde solo para «hecho o cobrado», rojo solo para «peligro o falta», ámbar solo para «atención». Modo oscuro automático con la paleta oscura de Varios.
- **Letra:** Geist o Inter si están en el ordenador; si no, la del sistema. Títulos en seminegrita con el espaciado un poco cerrado; cifras con números tabulares.
- **Formas:** tarjetas blancas con esquinas de 14 px, borde fino y sombra muy suave; botones y campos de 40 px con esquinas de 10 px; píldoras para etiquetas.

## Reglas de pantalla
1. **Una acción principal por pantalla**, en color acento. Las demás, botones blancos con borde.
2. **Lo de cada día, a un toque:** dar cita, cobrar y abrir la ficha nunca necesitan más de dos clics desde la agenda.
3. **Barra lateral** con Agenda, Clientes, Caja y Gestión (y los módulos del sector) en ordenador; barra arriba en tablet y móvil.
4. **Nada de formularios largos de golpe:** la ficha se organiza en pestañas o bloques plegables (datos, historia del sector, citas, cobros, documentos).
5. **Estados vacíos útiles:** en lugar de «Sin datos», una frase y el botón para crear lo primero.
6. **Fechas y dinero en formato español:** 03/12/2026, 1.234,50 €. Nunca `mm/dd/yyyy` ni `0.00`.
7. **Textos en español claro**, de tú, sin jerga técnica. Nada en inglés en pantalla.
8. **Táctil:** objetivos de al menos 40 px, sin depender del ratón (arrastrar tiene alternativa con botones).
9. **Accesible:** contraste de al menos 4,5:1, foco visible con el teclado y estados que no dependen solo del color.
10. **Rápido:** cada pantalla carga en menos de medio segundo con 5.000 clientes inventados.

## Cómo se comprueba
Captura de cada pantalla con el navegador sin cabeza (Playwright y Chrome) en 1440×900 y en 820×1180 (tablet), revisada contra esta lista. Las capturas van en el informe de la noche.
