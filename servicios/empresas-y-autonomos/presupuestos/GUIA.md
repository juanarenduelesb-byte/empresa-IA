# Guía rápida: Presupuestos

Perfil `autonomo` del programa de [Clínicas y centros](../../clinicas-y-centros/programa/README.md) (D-057, propuesta). Está **preparado y sin activar**: se prueba con la demo, pero el primer arranque no lo ofrece ([por qué](README.md#perfil-autonomo-preparado-y-sin-activar)). Todo lo de la demo es inventado: el negocio, los clientes, las direcciones, los NIF y los precios.

## Probarlo
```bash
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector autonomo
```
Abre http://127.0.0.1:8765/ y entra como Laura Méndez (titular, PIN 2580), Sara Pons (administración, PIN 3691) o Diego Soler (colaborador, PIN 7395).

La demo es **Instalaciones Ejemplo (inventada)**, una electricista con 16 clientes, 41 tarifas y 25 presupuestos de los últimos cuatro meses en todos los estados.

## Qué mirar
1. **Hoy:** cuánto hay en el aire, a quién toca recordar, qué caduca y lo aceptado. En «Termostato y termo», el aviso «No empieces hasta después del…»: el cliente firmó en su casa y no ha pedido que se empiece antes.
2. **Un presupuesto nuevo** (tecla P): cliente, para qué es, y a escribir. Las líneas se buscan en las tarifas con dos letras de cada palabra; Intro añade, se pone la cantidad e Intro otra vez.
3. **Quién contrata y dónde firma:** cambia lo que el documento dice del derecho a echarse atrás. Prueba «firma en su casa» y mira la última página.
4. **Presentar, descargar el PDF, enviar y firmar.** El mensaje sale escrito; WhatsApp o el correo se abren y lo mandas tú. El PDF se adjunta a mano.
5. **Terraza de la cafetería:** dos versiones, con «Qué cambió», una línea opcional y una nota.
6. **Seguimiento** y **Cómo van:** a quién insistir, y por qué se pierden los que se pierden.
7. **«Placa de inducción y horno»:** aceptado y anulado después, porque la clienta se echó atrás en sus 14 días. Se apunta en «Más… › Al final no se hace»; lo que firmó se conserva.
8. **Como Diego:** solo su agenda, sin clientes, tarifas ni importes, y sin poder cambiarla.

## Antes de vender
- **Abogado:** el texto de desistimiento, si la firma en la tablet y el PDF valen como copia en «soporte duradero», y si un presupuesto aceptado por correo es un contrato a distancia ([normativa.md](normativa.md)).
- **Abogado, también:** confirmar que una comunidad de propietarios es consumidora, y si el plazo para desistir se alarga cuando acaba en festivo (el programa cuenta días naturales, sin alargarlo).
- **Asesor fiscal:** nada bloquea (no factura), pero conviene que mire los textos de IVA y retención.
- **Álvaro:** precio, y si se vende suelto o como entrada a Gestión ([lo que dicen las fuentes](../TERMINADO.md#fuentes-de-presupuestos-leídas-el-22122026-b0)).
- Que lo use un autónomo de verdad con cronómetro (PRP2 y PRP5).

## Lo que no está
Facturar o pasar el presupuesto a factura, aceptar por internet, saber si el cliente lo ha abierto, mandar solo, descuentos de importe fijo y la IA encendida. El porqué, en [TERMINADO.md](../TERMINADO.md#lo-que-presupuestos-no-promete-y-por-qué).
