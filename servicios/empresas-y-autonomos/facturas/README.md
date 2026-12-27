# Facturas

Programa para cualquier empresa que recibe facturas de proveedores. Familia: [Empresas y autónomos](../README.md).

- **Estado (E3, 25/12/2026):** funciona de dos maneras, las dos en preparación (D-066 y D-067, propuestas): como módulo de Gestión y **suelto**, con su perfil ([perfil.json](perfil.json)), sin presupuestos, clientes ni agenda. Los documentos entran arrastrados o desde una carpeta vigilada, una persona los revisa con el papel al lado, y solo se apuntan si cuadran.
- **La factura electrónica se lee sola, sin IA** (Facturae 3.2, 3.2.1 y 3.2.2, y UBL 2.1): el archivo ya trae los datos y el programa los copia al formulario. Avisa si va a nombre de otro, si es rectificativa, si lleva algo que no sabe apuntar o si pide pagar otra cosa. Qué se leyó para hacerlo y qué no: [normativa.md](normativa.md).
- **Código:** `facturas_recibidas.py`, `factura_electronica.py`, `facturas_demo.py` y la migración `facturas_recibidas`. Pruebas: `test_facturas_recibidas_e3.py` y `test_factura_electronica_e3.py`.
- **Lo que hay que saber antes de venderlo:** de un **PDF o una foto** los datos los sigue copiando una persona, porque el lector con IA está apagado, y es justo lo que vende el competidor. Se puede decir «las electrónicas se leen solas»; «todas se leen solas», no.
- **Falta:** probarlo con facturas electrónicas de verdad, de varios emisores; enseñar el PDF que algunas llevan dentro; y archivos con varias facturas juntas (hoy se rechazan y se dice).
- **Antes de encender un lector:** tiene que leer fuera del candado del programa y con un tiempo máximo (hoy, mientras lee, espera todo el mundo; el de Presupuestos ya lo hace bien).
- **Límites de la carpeta:** se lee entera cada vez que se abre la bandeja, así que con miles de archivos o en una carpeta de la nube irá lenta: conviene vaciarla de vez en cuando. Dos bases en la misma carpeta comparten la suya.
- **El PDF se abre en otra pestaña**, no dentro: la política de seguridad del programa no deja incrustarlo, y cambiarla afecta a todos los programas.
- **Referencia del mercado:** el competidor analizado lo vende a 450 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Prioridad:** 2 (1 = primero).
- **Datos sensibles:** Media.

## Qué lleva
**Común:** Facturación con VERI*FACTU del núcleo cuando emita facturas.

**Propio del sector:**
- Lectura con IA de PDF o fotos: proveedor, NIF, fecha, base, IVA, IRPF y total (apagada)
- Lectura sin IA de la factura electrónica
- Comprobación de que los importes cuadran
- Envío a un programa contable (el competidor usa Holded)
- Carpeta vigilada

## Nota
Encaja con lo que ya sabemos hacer en la oficina de agentes.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
