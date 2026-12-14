# Esquema oficial de la remesa SEPA (pain.008.001.02)

Aquí va el esquema XSD oficial con el que el programa de centros valida cada remesa de adeudos directos SEPA antes de dejarla descargar (Fit, FT3; tarea G2 del 09/12/2026). El programa genera el mensaje ISO 20022 **pain.008.001.02** (CustomerDirectDebitInitiationV02). El esquema no se escribe a mano ni se copia de otro sitio: sin el archivo oficial, la remesa se prepara igual y la pantalla dice «Remesa sin validar con el esquema oficial».

## Qué subir

| Qué | Dónde se baja | Nombre en esta carpeta |
|---|---|---|
| XSD del mensaje pain.008.001.02 | Archivo de mensajes de ISO 20022, [página 7 del listado](https://www.iso20022.org/catalogue-messages/iso-20022-messages-archive?page=6): conjunto «Payments Initiation V03» (archivado el 01/03/2009), fila «pain.008.001.02 / CustomerDirectDebitInitiationV02», enlace «XSD» ([descarga directa](https://www.iso20022.org/message/14451/download)) | `pain.008.001.02.xsd` |

Ruta final: `docs/fuentes/sepa/pain.008.001.02.xsd`. Si el archivo que baja tiene otro nombre, cámbiale el nombre a ese. Si baja un .zip, saca de dentro solo el `.xsd` del pain.008.001.02.

Datos leídos en la página del archivo de ISO 20022 el 09/12/2026 (fila, conjunto y enlace). El nombre con que lo baja el servidor no sale en la página. Desde el entorno de las tandas nocturnas iso20022.org devuelve 403, así que lo tiene que bajar una persona desde su ordenador.

**No sirve otra versión** (pain.008.001.08 y siguientes, las de las guías nuevas de la EPC): el programa comprueba el espacio de nombres del archivo (`urn:iso:std:iso:20022:tech:xsd:pain.008.001.02`) y, si no es ese, no valida con él y lo dice. Pasar a otra versión del mensaje es otra tarea, con su decisión.

## Cómo activarlo

1. Pon el archivo en esta carpeta con el nombre de arriba (o, en el ordenador de un centro, en cualquier sitio y apunta a él con la variable de entorno `CENTROS_SEPA_XSD`).
2. Instala el validador. La librería es `xmlschema` (Python puro, licencia MIT), la de **D-049**, que sigue **en propuesta**: está declarada como dependencia opcional y no entra en el núcleo. Cuando un socio apruebe D-049:

   ```bash
   pip install -e ".[sepa]"
   ```

3. Comprueba una remesa descargada del programa:

   ```bash
   python3 tools/sepa_validar.py remesa-00001-cargo-2027-01-20.xml
   ```

   Sale con 0 si cumple el esquema, 1 si no lo cumple (dice dónde) y 2 si no se ha podido validar (falta el esquema, no es el de la 02 o falta la librería).

4. Pasa las pruebas: `python3 -m pytest -q tests/centros/test_centros_sepa_esquema.py`. Sin el esquema o sin la librería, la prueba que valida la remesa de la demo se salta y dice por qué; con los dos, tiene que pasar. Si pasa, FT3 de `servicios/clinicas-y-centros/TERMINADO.md` puede subir a ✔.

## Qué hace el programa con el esquema

- Al **preparar** una remesa la valida: si no cumple el esquema, no se crea y los recibos siguen pendientes.
- Al **descargarla** la valida otra vez (el esquema puede haberse puesto después): si no cumple, no se descarga.
- Caja › Cuotas dice en todo momento si las remesas se validan o no, y por qué.
- Nada se manda a ningún banco: el centro sube el fichero a su banca de empresa.

Aunque valide, el esquema solo comprueba la forma del fichero. Cada banco tiene su guía de adeudos SEPA y suele dar un validador en su banca de empresa: conviene pasar la primera remesa de cada centro también por ahí.

## Motivos de devolución

Los códigos de devolución que ofrece «El banco lo devolvió» (F3, FT4) se han comprobado con la guía oficial de la EPC [«Guidance on reason codes for SDD R-transactions», EPC173-14 versión 8.0](https://europeanpaymentscouncil.eu/sites/default/files/kb/file/2024-11/EPC173-14%20v8.0%20Guidance%20on%20Reason%20Codes%20for%20SDD%20R-transactions.pdf), publicada el 28/11/2024 ([página de la EPC](https://www.europeanpaymentscouncil.eu/document-library/guidance-documents/guidance-reason-codes-sepa-direct-debit-r-transactions)), §3, leída el 09/12/2026. Los nueve que había están en la guía como motivos de devolución o reembolso; se han añadido MD07 (deudor fallecido), AM05 (duplicado) y RR04 (motivo legal). La guía dice que en algunos países el banco no puede usar AM04 ni AC04 y manda MS03. Antes de usarlo con un banco de verdad, mira si hay una versión más nueva de la guía.
