# Facturas

Programa para cualquier empresa que recibe facturas de proveedores. Familia: [Empresas y autónomos](../README.md).

- **Estado (E3, 25/12/2026):** funciona como módulo de Gestión, en preparación (D-066, propuesta). Los documentos entran arrastrados o desde una carpeta vigilada, una persona los revisa con el papel al lado, y solo se apuntan si cuadran. Código: `facturas_recibidas.py`, migración `facturas_recibidas`, `test_facturas_recibidas_e3.py`.
- **Lo que falta para venderlo suelto:** (1) un perfil propio, sin presupuestos ni agenda: hoy cuelga de Gestión; (2) **leer factura electrónica** (Facturae y UBL): la especificación no se dejó leer el 25/12 y no se inventa, así que un XML no entra y se dice; (3) el lector con IA, apagado: sin él, quien lo use sigue tecleando, y **eso es justo lo que vende el competidor**. Sin (2) o (3) no vale 450 €.
- **Antes de encender un lector:** tiene que leer fuera del candado del programa y con un tiempo máximo (hoy, mientras lee, espera todo el mundo; el de Presupuestos ya lo hace bien).
- **Límites de la carpeta:** se lee entera cada vez que se abre la bandeja, así que con miles de archivos o en una carpeta de la nube irá lenta: conviene vaciarla de vez en cuando. Dos bases en la misma carpeta comparten la suya.
- **El PDF se abre en otra pestaña**, no dentro: la política de seguridad del programa no deja incrustarlo, y cambiarla afecta a todos los programas.
- **Referencia del mercado:** el competidor analizado lo vende a 450 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Prioridad:** 2 (1 = primero).
- **Datos sensibles:** Media.

## Qué lleva
**Común:** Facturación con VERI*FACTU del núcleo cuando emita facturas.

**Propio del sector:**
- Lectura con IA de PDF o fotos: proveedor, NIF, fecha, base, IVA, IRPF y total
- Comprobación de que los importes cuadran
- Envío a un programa contable (el competidor usa Holded)
- Carpeta vigilada

## Nota
Encaja con lo que ya sabemos hacer en la oficina de agentes.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
