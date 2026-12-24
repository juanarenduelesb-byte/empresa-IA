# Página del panel de control

`index.html` es la página del artefacto «Esclusa · Panel de control» (claude.ai). Sus datos salen de `tools/panel_datos.py`, que lee el repositorio y escribe `data.json`. La página usa las capacidades del artefacto: `sample` (la IA, con la cuenta de Claude de quien la abre), `db` (los encargos) y `downloads` (el informe en PDF).

Para actualizar el panel: `python3 tools/panel_datos.py data.json --agentes <copia de fase-1-mejoras> --rama fase-1-mejoras` y subir solo `data.json` al artefacto. Si cambia la página, se sube también `index.html` y se guarda aquí.
