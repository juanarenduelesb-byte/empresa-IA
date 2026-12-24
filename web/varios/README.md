# Web de Esclusa para clientes (en construcción)

Web nueva de la empresa: HTML, CSS y JavaScript estáticos, sin librerías. Se hace en cinco tandas (W1 a W5 de [docs/21](../../docs/21-trabajo-nocturno.md#línea-web-las-tandas-web-cogen-de-aquí-publicada-antes-de-las-0730)).

- [MARCA.md](MARCA.md): referencias, dirección, tipografía, colores con su contraste, retícula, movimiento y reglas de texto (W1).
- [MAPA.md](MAPA.md): páginas, menú, pie y el texto de cada sección, con su fuente (W1).
- `index.html` y `metodo.html`: portada completa y «Cómo trabajamos» (W2).
- `servicios.html`, `sectores.html`, `seguridad.html`, `nosotros.html`, `contacto.html`, `programas.html`, `aviso-legal.html`, `privacidad.html`, `cookies.html` y `404.html`: el resto del mapa (W3). El formulario de contacto comprueba los campos y no envía nada: sin JavaScript el botón está desactivado y con JavaScript solo dice que esta versión no envía. Las tres páginas legales llevan la franja de borrador y «Pendiente» en cada dato que depende de la forma jurídica.
- `css/sitio.css`: el sistema de diseño (colores claro y oscuro, escala, retícula, componentes y movimiento). `js/sitio.js`: nombre de la marca, selector de modo, menú en móvil, entradas al hacer scroll, el expediente (en la portada al cargar; en Sectores, al llegar a cada uno), las pestañas y el formulario. `img/favicon.svg`: las dos ondas.
- `comprobar_contraste.py`: comprueba que los colores de la paleta pasan el nivel AA (`python3 web/varios/comprobar_contraste.py`).

## Móvil, accesibilidad y rendimiento (W4)

- Medidas comprobadas: 390, 820 y 1.440 px, en claro y oscuro, sin desplazamiento horizontal. Por debajo de 1.024 px el menú es el de pantalla completa (a 820 no cabía en una línea).
- Teclado: todo se alcanza con el tabulador y tiene foco visible; «Saltar al contenido» al principio; con el menú abierto el resto de la página queda inerte y Escape lo cierra y devuelve el foco; pestañas con flechas, Inicio y Fin; «Aprobar» con Intro.
- Sin errores de axe-core (WCAG 2.1 A y AA y buenas prácticas) en las 12 páginas. Bordes de los campos con 3:1 de contraste (WCAG 1.4.11) en los dos modos. Objetivos táctiles de 24 px o más en móvil. No hay imágenes de contenido: las marcas y los dibujos son decorativos y van con `aria-hidden`.
- Peso de cada página entre 90 y 125 KB con las fuentes; la principal se precarga en todas. Con red lenta simulada y la CPU a un cuarto, el contenido principal aparece antes de 1 s y nada se mueve al cargar (CLS 0).
- Con «reducir movimiento» no hay desplazamientos: el expediente aparece completo y el menú solo se funde.

## Pulido y publicación (W5)

- Repaso contra la lista de señales de una web hecha por IA (la de la habilidad `unslop`) y contra lo que pide Juan en las 12 páginas: sin guiones largos, puntos medios ni puntos suspensivos, sin texto justificado, sin exclamaciones, sin mayúsculas espaciadas ni cursiva, sin degradados de color ni sombras de color, sin emojis, una sola curva de movimiento y nada que se repita en bucle. Los únicos `gradient` del CSS dibujan líneas (retícula de las fases, trazo discontinuo y la flecha del desplegable), no colores.
- Cambiado: el titular de la portada era «La IA hace el trabajo. Una persona decide.», dos frases cortas con punto, que es el titular que más delata una web hecha por IA. Ahora es «La IA hace el trabajo y una persona decide», sin punto, y desde 700 px corta por el sentido («La IA hace el trabajo» / «y una persona decide»); en móvil fluye en tres líneas. Mismo cambio en `muestra-marca.html` y en MAPA.
- Capturas finales en claro y oscuro a 390, 820 y 1.440 (primera pantalla de las ocho páginas principales y la portada entera): `w5-*` en [docs/informes/capturas/2026-12-09/web/](../../docs/informes/capturas/2026-12-09/web/). Sin desplazamiento horizontal ni errores de consola en ninguna.
- Publicada como artifact privado (solo la ve su dueño hasta que la comparta): https://claude.ai/artifact/P9xeBAVjkn3G6CiidxNe9S. Es una copia de esta carpeta sin los `.md`, el script de contraste ni la muestra de marca; para volver a publicarla tras un cambio hay que subir la carpeta otra vez a esa misma dirección.

## Repaso de la última tanda web (10/12, 04:20)

- Portada a partir de 1.024 px: el titular ocupaba solo cinco de doce columnas y salía en cuatro líneas con «decide» suelto. Ahora va a todo el ancho en dos líneas que cortan por el sentido («La IA hace el trabajo» / «y una persona decide»), un poco más grande, y debajo quedan el texto y los botones a la izquierda y el expediente a la derecha. En móvil y tableta no cambia.
- Nosotros: los dos huecos con borde discontinuo y «Pendiente de los socios» parecían una web a medio hacer. Ahora son los dos papeles en dos líneas (producto y construcción; clientes y relación) y una nota discreta «Nombres y biografías, cuando los socios lo decidan». Sin nombres ni fotos, que siguen siendo cosa de los socios.
- Comprobadas otra vez las 12 páginas en 390, 820 y 1.440, claro y oscuro: sin desplazamiento horizontal ni errores de consola. Capturas `repaso-*` en [docs/informes/capturas/2026-12-09/web/](../../docs/informes/capturas/2026-12-09/web/).
- Vuelta a publicar en la misma dirección (versión 2): https://claude.ai/artifact/P9xeBAVjkn3G6CiidxNe9S.

## Fuentes

Servida desde `fuentes/`, sin cargar nada de fuera: **Instrument Sans** (variable), de `@fontsource-variable/instrument-sans` 5.3.1, con licencia SIL Open Font License 1.1 ([OFL-instrument-sans.txt](fuentes/OFL-instrument-sans.txt)).

## Una página por programa (ES6, 24/12)

`python3 web/varios/generar_programas.py` escribe `programa-<nombre>.html` para los trece programas construidos y pone sus enlaces en `programas.html`. Los textos están en ese archivo: en «hace» solo entra lo que TERMINADO da por hecho, y lo que falta se dice al lado. La cabecera y el pie salen de `programas.html`. Las fotos (`img/programas/`) son de cada demo con el diseño del 24/12. `muestra-marca.html`, que enseñaba la marca anterior, se ha borrado (está en el historial).

Todas las rutas son relativas: la carpeta funciona igual en la raíz que dentro de `/servicios/`.

## Antes de publicar

**Lee [PUBLICAR.md](PUBLICAR.md): en esclusa.eu ya hay una sección Servicios.**

La marca es Esclusa (D-059), pero falta decidir dónde se publica y quién es el titular; el aviso legal depende de la forma jurídica (M-003) y los textos los aprueban los socios. Los ejemplos llevan datos inventados y lo dicen.

## Verla en local

Desde la raíz del repositorio: `python3 -m http.server 8765 -d web/varios` y abrir `http://localhost:8765/`. También se abre con doble clic en `index.html`, aunque algunos navegadores no cargan las fuentes desde `file://`.

## Modo claro y oscuro

Sigue la preferencia del sistema. El selector del pie (Sistema, Claro, Oscuro) pone `data-theme` en `<html>` y lo guarda en el navegador; un script de una línea en el `<head>` lo aplica antes de pintar. Sin JavaScript se ve en el modo del sistema.

## Cambiar el nombre

El nombre está en `js/sitio.js` (`const MARCA`) y escrito en el HTML para que se lea sin JavaScript. Para cambiarlo en todo, con el nombre nuevo en minúscula y en mayúscula inicial:

```bash
sed -i 's/>esclusa</>nuevo</g; s/| Esclusa</| Nuevo</g; s/const MARCA = "Esclusa"/const MARCA = "Nuevo"/' web/varios/*.html web/varios/js/sitio.js
```
