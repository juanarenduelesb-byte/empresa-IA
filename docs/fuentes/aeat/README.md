# VERI*FACTU: documentos oficiales y qué falta

El programa de centros tiene VERI*FACTU **listo para enchufar y apagado** (tarea G3, 09/12/2026): `servicios/clinicas-y-centros/programa/centros/verifactu.py`, la migración `0031_verifactu.sql` y las pruebas `tests/centros/test_centros_verifactu.py`. Nada se envía a la AEAT y facturar no genera registros: la base solo admite `verifactu_activo = 0` y `envio_activo = 0`. No se puede dar a clientes hasta tener la declaración responsable del productor, y el productor (la sociedad) aún no existe (M-003).

## Lo que ya está leído y hecho

| Fuente oficial | Qué sale de ella | Dónde está en el programa |
|---|---|---|
| [Real Decreto 1007/2023](https://www.boe.es/buscar/act.php?id=BOE-A-2023-24840) (RRSIF), texto consolidado del BOE, última actualización publicada el 25/11/2026 | Arts. 8 (integridad, trazabilidad, conservación, eventos), 9 a 11 (registro de alta y de anulación y sus campos), 12 (huella y firma), 13 (declaración responsable), 16 (VERI*FACTU) | `bloque_alta`, `generar_alta`, `generar_anulacion`, tablas `registro_facturacion` y `registro_evento` |
| [Orden HAC/1177/2024](https://www.boe.es/buscar/act.php?id=BOE-A-2024-22138) y su anexo ([PDF del BOE](https://www.boe.es/boe/dias/2024/10/28/pdfs/BOE-A-2024-22138.pdf)), con la [corrección de errores](https://www.boe.es/buscar/doc.php?id=BOE-A-2024-23180) del 08/11/2024 | Art. 7 (encadenamiento: NIF, número y fecha del anterior y los 64 primeros caracteres de su huella; comprobaciones antes de generar; ir al anterior y al siguiente), art. 8 (exportar por periodo), art. 9 (eventos y resumen cada 6 horas), art. 13.1 (qué campos entran en la huella), art. 16 (cola, 60 segundos, lotes de 1.000), art. 21 (QR de 30 a 40 mm, nivel M); anexo: nombres de campo de los bloques 3 a 6 y listas L1 a L17, L1E a L4E | `_encadenamiento`, `_antes_de_generar`, `verificar_cadena`, `comprobar`, `navegar`, `exportar`, `evento`, `resumen_si_toca`, `siguiente_lote`, `procesar_cola` |
| AEAT, «Detalle de las especificaciones técnicas para generación de la huella o hash de los registros de facturación», v0.1.2 de 27/08/2024 ([PDF](https://www.agenciatributaria.es/static_files/AEAT_Desarrolladores/EEDD/IVA/VERI-FACTU/Veri-Factu_especificaciones_huella_hash_registros.pdf), enlazado desde la [página de la sede](https://sede.agenciatributaria.gob.es/Sede/iva/sistemas-informaticos-facturacion-verifactu/informacion-tecnica/algoritmo-calculo-codificacion-huella-hash.html)); SHA-256 del PDF leído: `f4334c25…2653d7de` | Cadena «nombre=valor&…», UTF-8, SHA-256 en hexadecimal y mayúsculas; los tres ejemplos dan lo mismo en las pruebas | `cadena_huella`, `huella_oficial` |
| AEAT, «Detalle de las especificaciones técnicas del código QR de la factura y de la URL del servicio de cotejo…», v0.5.0 de 10/12/2025 ([PDF](https://www.agenciatributaria.es/static_files/AEAT_Desarrolladores/EEDD/IVA/VERI-FACTU/DetalleEspecificacTecnCodigoQRfactura.pdf), enlazado desde la [página de la sede](https://sede.agenciatributaria.gob.es/Sede/iva/sistemas-informaticos-facturacion-verifactu/informacion-tecnica/caracteristicas-qr-especificaciones-servicio-cotejo-factura.html)); SHA-256: `f86b3c26…501b49eb` | URL de producción y de pruebas, verificable o no, cuatro parámetros con «URL encoding»; texto «QR tributario:» encima del código y 2 mm de margen (6 recomendados) | `url_qr`, `datos_qr`, `qr.svg` (nivel M) |

Leídos el 09/12/2026. Los dos PDF de la AEAT se bajaron sin problema desde el entorno de las tandas (la nota anterior de este archivo decía que no se podía); no se guardan en el repositorio, porque las reglas que salen de ellos están en el código y sus ejemplos en las pruebas. Si la AEAT publica otra versión, se vuelve a leer y se comparan los ejemplos.

**Hechos que cambian el calendario y a quién aplica** (leídos en el BOE el 09/12/2026):
- La disposición final cuarta del RD 1007/2023, en la redacción del [Real Decreto-ley 43/2026](https://www.boe.es/buscar/act.php?id=BOE-A-2026-24701) (24/11/2026), ya no da fechas fijas: los obligados tienen que estar adaptados cuando pase el plazo de la letra b) del apartado 1 de la disposición final cuarta del [Real Decreto 238/2026](https://www.boe.es/buscar/act.php?id=BOE-A-2026-7295) (factura electrónica entre empresas), es decir, **24 meses después de la entrada en vigor de la orden ministerial** de su disposición final tercera. Esa orden es la HAC/1028/2026, en vigor desde el 06/10/2026, así que el plazo acaba el **06/10/2028**, si se convalida el RDL 43/2026 (se vota el 22/12/2026 a las 10:00; sin resultado al escribir esto). Antes (Real Decreto-ley 15/2025) eran el 01/01/2027 para sociedades y el 01/07/2027 para el resto.
- **Ese aplazamiento no es para quien vende el programa.** La misma disposición obliga a los productores (art. 3.2) a ofrecerlo adaptado en nueve meses desde la Orden HAC/1177/2024: el plazo acabó el 29/07/2025. Texto literal en [textos-boe](../../../knowledge/fuentes/textos-boe.md) (leído el 22/12/2026).
- El RRSIF no se aplica a quien lleva los libros por el SII (art. 3.3), así que los centros que estén en el SII no lo necesitan.

## Qué falta y qué subir

| Hueco | Qué falta | Documento de la AEAT | Dónde ponerlo |
|---|---|---|---|
| `xml` | Espacio de nombres y XSD de los registros (Orden arts. 9.4, 10 y 11) y de la remisión (art. 16.1). Hasta entonces se conserva y se exporta en JSON con los nombres del anexo | Los `.xsd` de la página [Esquemas](https://sede.agenciatributaria.gob.es/Sede/iva/sistemas-informaticos-facturacion-verifactu/informacion-tecnica/esquemas.html) de la sede | Carpeta `docs/fuentes/aeat/xsd/`, todos los `.xsd` con el nombre con que bajen |
| `firma` | Política de firma XAdES (Orden art. 14). Solo hace falta si el sistema **no** remite a la AEAT (RRSIF art. 16.3) | PDF de la página [Especificaciones técnicas de la firma electrónica de los registros](https://sede.agenciatributaria.gob.es/Sede/iva/sistemas-informaticos-facturacion-verifactu/informacion-tecnica/especificaciones-tecnicas-firma-electronica-registros-evento.html) | `docs/fuentes/aeat/firma.pdf` |
| `envio` | Servicio web, sus validaciones, el cálculo exacto de «ImporteTotal» y las restricciones del código del sistema (anexo, bloques 3 y 6) | [Descripción del servicio web](https://sede.agenciatributaria.gob.es/static_files/AEAT_Desarrolladores/EEDD/IVA/VERI-FACTU/Veri-Factu_Descripcion_SWeb.pdf) y el PDF de la página [Documento de validaciones y errores](https://sede.agenciatributaria.gob.es/Sede/iva/sistemas-informaticos-facturacion-verifactu/informacion-tecnica/documento-validaciones-errores.html) | `docs/fuentes/aeat/servicio-web.pdf` y `docs/fuentes/aeat/validaciones.pdf` |

Los nombres de la última columna son nuestros (para que las pruebas los encuentren), no los de la AEAT. Los enlaces de las páginas de la sede se leyeron el 09/12/2026; los `.xsd` y los PDF de firma y validaciones no salen como enlace directo en esas páginas, así que hay que bajarlos a mano desde ellas.

## Comando después de subirlos

```bash
python3 -m pytest -q -rs tests/centros/test_centros_verifactu.py
```

Sin un documento, su prueba se salta y dice cuál falta. Con el documento puesto, su prueba **falla** a propósito («Ya está …: implementa el hueco») hasta que una tanda implemente ese hueco (`xml_registro`, `firmar` o `remitir` en `verifactu.py`) con el documento delante y convierta sus ejemplos en la prueba. Así nadie da por hecho un hueco solo por haber subido el archivo.

## Lo que no depende de documentos

- **Datos del productor** (bloque 6): nombre, NIF y código del sistema de dos caracteres. Sin ellos no se genera ningún registro. Los pone `verifactu.datos_sistema` al instalar, cuando exista la sociedad.
- **Declaración responsable** (RRSIF art. 13; Orden art. 15, con el título y el orden de datos que fija): la firma el productor. La AEAT publica [ejemplos](https://sede.agenciatributaria.gob.es/Sede/iva/sistemas-informaticos-facturacion-verifactu/informacion-tecnica/ejemplo-declaracion-responsable.html). Pendiente de M-003 y de abogado.
- **Remitir o no remitir** (D-052, propuesta): con la cola apagada el programa sería un sistema «NO VERI*FACTU», que además tiene que firmar cada registro y llevar el registro de eventos. Remitir (VERI*FACTU) quita la firma y los eventos (RRSIF art. 16.3; Orden art. 3) pero pide el certificado del centro y el servicio web.
- **Claves fiscales** que tiene que confirmar el asesor del centro: rectificativa R4 o R1 a R3 según el motivo (el programa pone R5 si rectifica una simplificada y R4 en el resto), exención E1 (art. 20 de la Ley del IVA) y régimen 01.
