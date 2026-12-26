# Guía de estilo del programa de centros

Cómo tiene que verse y sentirse el programa en los ocho sectores. Lo aplica `programa/centros/web/app.css`. Cualquier pantalla nueva la cumple antes de darse por terminada.

## Listón
Quien paga 2.000 € tiene que sentir que se lleva algo que vale 10.000 o 20.000. La referencia es el software mejor hecho que existe (el cuidado de Linear, Stripe o Apple), no los programas de clínicas habituales.

## Identidad
Es el diseño de Esclusa: los valores salen de [docs/40](../../docs/40-esclusa-y-empresa-ia.md) y están una sola vez, al principio de `app.css`. Si cambian allí, se cambian aquí.

- **Colores, en claro:** fondo `#EDF2F3`, papel `#FAFCFC`, campos y diálogos `#FFFFFF`, tinta `#0C1416`, texto suave `#56646A`, **un solo acento `#0A6B76`** con texto blanco encima y su tinte `#DCECEE`. **En oscuro** (automático, según el ordenador): fondo `#06090A`, papel `#11181A`, tinta `#EDF3F4`, acento `#5ED3C8` con texto `#03201D` encima.
- **Estados:** verde solo para «hecho o cobrado», rojo solo para «peligro o falta», ámbar solo para «atención». El violeta (`#5B3FA0`) es el segundo color y va en datos y cumpleaños, nunca en un botón.
- **Texto sobre un color:** siempre con `--sobre-acento` o `--sobre-estado`, nunca `#fff` a mano: en oscuro el acento es claro y el blanco no se lee (daba 3,4:1 en el botón principal).
- **Colores de las personas en la agenda:** los siete de `COLORES` en `app.js`; el texto encima se oscurece o aclara mezclándolo con la tinta.
- **Letra:** Instrument Sans, incluida en `web/fuentes/` con su licencia (OFL) para que funcione sin internet; si falla, la del sistema. Títulos de peso 600, grandes y muy juntos; cifras con números tabulares; sin antetítulos en mayúsculas.
- **Formas:** diálogos de 30 px, tarjetas de 22, campos y bloques de 14 y botones de píldora de 40 px de alto. Fondo liso y líneas finas: sin sombras en las tarjetas y sin cristal.
- **Símbolo:** las dos ondas de Esclusa, junto al nombre del centro y en el icono de la pestaña.

## Reglas de pantalla
1. **Una acción principal por pantalla**, en color acento. Las demás, botones blancos con borde.
2. **Lo de cada día, a un toque:** dar cita, cobrar y abrir la ficha nunca necesitan más de dos clics desde la agenda.
3. **Barra lateral** con Agenda, Clientes, Caja y Gestión (y los módulos del sector) en ordenador; barra arriba en tablet y móvil.
4. **Nada de formularios largos de golpe:** la ficha se organiza en pestañas o bloques plegables (datos, historia del sector, citas, cobros, documentos).
5. **Estados vacíos útiles:** en lugar de «Sin datos», una frase y el botón para crear lo primero.
6. **Fechas y dinero en formato español:** 03/12/2026, 1.234,50 €. Nunca `mm/dd/yyyy` ni `0.00`.
7. **Textos en español claro**, de tú, sin jerga técnica. Nada en inglés en pantalla.
8. **Táctil:** objetivos de al menos 40 px, sin depender del ratón (arrastrar tiene alternativa con botones).
9. **Accesible:** contraste de al menos 4,5:1, foco visible con el teclado y estados que no dependen solo del color. Un `aria-label` tapa todo lo que hay dentro: si un botón o una fila enseña una alergia, un aviso o un retraso, la etiqueta también lo dice o no se pone. En una fila que se abre con Intro y lleva botones dentro, Intro solo la abre si el foco está en ella (`ev.target === ev.currentTarget`).
10. **Rápido:** cada pantalla carga en menos de medio segundo con 5.000 clientes inventados.

## Cómo se comprueba
Captura de cada pantalla con el navegador sin cabeza (Playwright y Chrome) en 1440×900 y en 820×1180 (tablet), revisada contra esta lista. Las capturas van en el informe de la noche.
