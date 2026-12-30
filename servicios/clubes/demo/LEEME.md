# Demo de clubes

Página sin servidor, con Three.js r170, el mismo que ya usa la oficina (`oficina/vendor/three`). No añade tecnología.

- `datos.js`: clubes, reservas, cobros y la simulación del golf. Todo depende solo de la hora.
- `escena.js`: cámara, luz según la hora, figuras y piezas. `pistas.js`: pádel y tenis. `campo.js`: golf.
- `foto.js`: la vista de foto. La imagen aérea hace de fondo y encima se dibuja solo lo que se mueve, con la misma cámara. La hora, los focos y las nubes cambian la luz de la propia foto. Si la foto no carga, se ve el 3D.
- `fotos/`: cuatro imágenes de clubes que no existen, hechas con IA el 30/12/2026 a partir del 3D de cada club, y avisado en pantalla. En la de golf se taparon con bosque unos hoyos que la IA se había inventado.
- `app.js`: paneles, reservas, mensajes simulados y la línea del día.
- `prueba.js`: recorrido que toca todo; se ejecuta en la consola del navegador y devuelve lo que falla.

Para verla: `bash servicios/clubes/demo/montar.sh /tmp/clubes` y `python3 -m http.server -d /tmp/clubes 8811`. Se abre en `http://localhost:8811/#golf` (o `#padel`, `#tenis`, `#mixto`).
