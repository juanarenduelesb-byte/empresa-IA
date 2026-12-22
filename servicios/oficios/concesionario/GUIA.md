# Guía rápida: Concesionario

Perfil `concesionario` del programa de [Clínicas y centros](../../clinicas-y-centros/programa/README.md) (D-051). **Está preparado y sin activar:** espera la aprobación de Juan ([docs/21](../../../docs/21-trabajo-nocturno.md), «Pendiente de tu aprobación»). Todo lo que sale en la demo es inventado: marcas y modelos que no existen, matrículas «0001 XXA» (las españolas no llevan vocales), bastidores «INVENTADO…», NIF 00000000T y B00000000 y precios a ojo, que no son de mercado. La norma está copiada del BOE en [normativa.md](normativa.md). Todo lo legal y fiscal es borrador para el asesor y el abogado (pregunta 22 de docs/21).

## Probarlo
Mientras el perfil no esté activado, con el servidor de la auditoría, que lo carga en una carpeta aparte y borra todo al cerrar:
```bash
python3 servicios/oficios/concesionario/auditoria/servidor.py 8765
```
Cuando se active: `cd servicios/clinicas-y-centros/programa && python3 -m centros --demo --sector concesionario`.

Abre http://127.0.0.1:8765/ y entra como Laura Méndez (dueña, PIN 2580), Sara Pons (administración, PIN 3691) o un comercial: Marta Ruiz (PIN 4826), Diego Soler (PIN 7395) o Irene Calvo (PIN 5162).

La demo es **Coches Ejemplo (inventada)**: 7 coches en stock, 4 vendidos, 6 lotes en la mesa de compra, unas reglas de compra y las visitas de hoy y de los días siguientes.

## Qué mirar
1. **Hoy.** Cada uno abre con lo suyo:
   - **Dueña:** lotes por decidir con su puja máxima, coches parados 90 días o más, el que se acerca al año para venderse y el dinero metido en el stock.
   - **Administración:** papeles que faltan, vendidos sin entregar con lo que falta por cobrar y reservados. Debajo, lo mismo que la dueña.
   - **Comercial:** sus visitas, entregas, reservados y los coches a la venta con su precio. No recibe precio de compra, gastos, margen, lotes ni caja.
2. **Coches › Mesa de compra** (dueña y administración):
   - **Norvia Lince, lote A-104:** cierra hoy. Prueba otra puja y mira cómo cambia lo que queda. Debajo está la cuenta entera.
   - **Tarsis Uno, lote B-007:** la subasta sale por encima de la puja máxima.
   - **Norvia Ibis, lote B-031:** sin precio de venta no hay puja máxima. El programa no se lo inventa.
   - **Aldera Terral, lote A-118:** con IVA desglosado. Se puja sin IVA y la cuenta es la del régimen general.
   - **Lotes desde un archivo**, **búsquedas** y **previsto contra real** de los que ya se vendieron.
3. **Coches › Stock.** Los casos:
   - **Tarsis Furgón L2** (C2026-0006): 322 días, le quedan pocos para el año y le falta la ITV.
   - **Aldera Bora Cabrio** (C2026-0005): parado y ya rebajado.
   - **Aldera Terral** (C2026-0002): comprado con IVA; no puede ir en REBU.
   - **Tarsis Uno** (C2026-0003): reservado con 300 € de señal.
4. **Coches › Ventas:**
   - **Aldera Bora** (C2026-0010): vendido con pérdida. En REBU se paga IVA sobre 150 € de margen aunque el taller se comió 1.240 €: pierde 1.116,03 €.
   - **Norvia Lince** (C2026-0008): con un arreglo en garantía abierto. Los días en el taller se suman a la garantía.
   - **Tarsis Furgón L1** (C2026-0009): vendido a una empresa en régimen general, con el IVA desglosado.
   - **Norvia Ibis** (C2026-0011): facturado, a medio cobrar y sin entregar.
   - **El libro del REBU**, con sus siete datos y descarga en CSV.
5. **Una factura en REBU** (Gestión › Facturas): lleva la mención «régimen especial de los bienes usados» y no desglosa el IVA. El margen no sale en ella.

## Antes de vender
- **Juan:** activar el perfil.
- **Asesor fiscal y abogado:** la pregunta 22 de docs/21, de la a a la h (REBU, un año para vender, señales, garantía, renovación).
- **Un compraventa de verdad** que lo mire (CP5): los plazos de 90 días y las reglas de partida son nuestros.
- VERI*FACTU, común a todo el programa.

## Lo que no está
- Los lotes no entran solos y los avisos no se mandan: es la fase E (D-044). El aviso se copia.
- El programa **no conoce el precio de mercado**: la puja máxima vale lo que valga el precio de venta que escribe el dueño.
- No tramita nada en la DGT ni consulta sus informes.
