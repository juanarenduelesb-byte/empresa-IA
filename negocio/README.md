# Negocio: finanzas y comercial

Aquí van los modelos financieros, los Excel, las previsiones, los precios y todo el trabajo comercial de los socios. **Responsable: Álvaro** (finanzas y parte comercial). Juan y la oficina de agentes lo leen; no lo cambian sin decírselo a él (D-039).

Todo lo que se sube aquí entra en el cerebro: los agentes de Dirección, Administración y Comercial lo usan como contexto en sus encargos, sale en Obsidian y en el grafo.

**¿Primera vez?** Empieza por [Primeros pasos de Álvaro](PRIMEROS-PASOS.md).

## Dónde va cada cosa

| Carpeta | Qué va | Ejemplos |
|---|---|---|
| [`finanzas/modelos/`](finanzas/modelos/) | Modelos financieros y de negocio | Plan a 3 años, escenarios, *unit economics*, punto de equilibrio |
| [`finanzas/precios/`](finanzas/precios/) | Precio de cada fase y de la cuota | Cálculo de tarifa, márgenes, comparativa con competidores |
| [`finanzas/costes-y-caja/`](finanzas/costes-y-caja/) | Costes, presupuestos y tesorería | Presupuesto anual, previsión de caja, coste de herramientas |
| [`comercial/mercado/`](comercial/mercado/) | Estudios de mercado y de sectores | Tamaño de mercado, competidores, cliente ideal |
| [`comercial/pipeline/`](comercial/pipeline/) | Oportunidades y su estado, **con códigos, sin nombres reales** | Código, sector, fase, siguiente paso, importe estimado |
| [`comercial/propuestas/`](comercial/propuestas/) | Propuestas y ofertas | Propuesta de diagnóstico, respuesta a un pliego |
| [`comercial/guiones-y-materiales/`](comercial/guiones-y-materiales/) | Lo que se usa para vender | Guion de llamada, presentación, preguntas de validación |
| [`plantillas/`](plantillas/) | Plantillas para lo anterior | [Ficha de un modelo o documento](plantillas/ficha.md) |

Los estudios de clientes potenciales que ya existen siguen en [`knowledge/estudios/`](../knowledge/estudios/README.md) (por ejemplo, el de 75 pymes de Álvaro del 26/11).

## Cómo se sube

1. **Desde la web de GitHub (lo más fácil):** entra en la carpeta, pulsa **Add file → Upload files**, arrastra el Excel, Word, PowerPoint o CSV y pulsa **Commit changes**. En un par de minutos GitHub lo convierte a texto y regenera el cerebro solo.
2. **Con Claude:** pídele «sube este Excel a negocio/finanzas/modelos y hazle la ficha». Claude lo deja en su sitio, escribe la ficha y regenera el cerebro.
3. **Con Git en el ordenador:** copia el archivo, `git add`, `git commit` y `git push`.

**Pon nombres claros**, en minúsculas y con guiones, empezando por la fecha: `2026-12-01-plan-3-anos.xlsx`. Si hay una versión nueva, **súbela con el mismo nombre** encima de la anterior: Git guarda el historial y no hacen falta `v2`, `final` ni `final-bueno`.

**Ficha (recomendada):** al lado de cada archivo, un `.md` con el mismo nombre (`2026-12-01-plan-3-anos.md`) a partir de la [plantilla](plantillas/ficha.md): qué es, de qué fecha, qué supuestos lleva, de dónde salen las cifras y en qué estado está. Es lo que más ayuda a que los agentes entiendan el modelo y no confundan un supuesto con un dato.

## Qué pasa después

- `tools/negocio_texto.py` convierte cada Excel, Word, PowerPoint y CSV en un Markdown legible en [`_texto/`](_texto/): hojas, valores, **fórmulas** y nombres definidos de un Excel; párrafos y tablas de un Word; texto de cada diapositiva. Así los agentes entienden cómo está hecho el modelo, no solo el resultado.
- El cerebro (`oficina/brain.json`), el grafo y Obsidian se regeneran con ese texto.
- Lo hace solo GitHub al subir (`.github/workflows/regenerar.yml`) y también `bash tools/comprobar.sh`.
- PDF, `.xls` antiguos, Numbers o Keynote no se pueden leer automáticamente: súbelos también en `.xlsx`, `.docx` o `.pptx`, o añade una ficha con el resumen.

## Reglas

- **Nada de datos personales ni de contacto.** Ni correos, ni teléfonos, ni DNI o NIE, ni IBAN, ni nombres de personas de clientes. Van al CRM de la base de datos (M-014). Si un archivo los lleva, la conversión se para, no entra en el cerebro y la comprobación sale en rojo diciendo qué ha encontrado.
- **Nada de datos reales de clientes** mientras no haya contrato y acuerdo de tratamiento (CLAUDE.md). Sí valen datos públicos de empresas (nombre, sector, tamaño, web).
- **Nada de contraseñas, claves ni accesos**, tampoco dentro de un Excel.
- **Separar hecho, supuesto y propuesta.** En la ficha, cada cifra importante dice si es un dato con fuente, un supuesto o una propuesta.
- **El modelo es de su autor.** Los agentes y el otro socio añaden observaciones en la ficha, en un apartado propio, y no cambian las cifras ni los supuestos.
- **Las decisiones van a `DECISIONS.md`.** Si un modelo sirve para decidir un precio o una inversión, la decisión se registra allí y enlaza al modelo.
