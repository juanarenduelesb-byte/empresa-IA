# Presupuestos

Programa para oficios y autónomos. Familia: [Empresas y autónomos](../README.md).

- **Estado:** en construcción desde el 22/12/2026 como perfil `autonomo` del programa de centros (D-057, propuesta). Qué está hecho: [TERMINADO](../TERMINADO.md). Cómo probarlo: [GUIA.md](GUIA.md). Norma: [normativa.md](normativa.md). Recorrido y fallos: [AUDITORIA.md](AUDITORIA.md).
- **Referencia del mercado:** el competidor analizado lo vende a 350 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Prioridad:** 1 (1 = primero).
- **Datos sensibles:** Baja (no factura).

## Qué lleva
**Común:** Facturación con VERI*FACTU del núcleo cuando emita facturas.

**Propio del sector:**
- Presupuesto con IA a partir de la descripción del trabajo y las tarifas propias
- PDF con logo
- Seguimiento de los que esperan respuesta

## Nota
El más fácil de todo el catálogo: no factura, así que no necesita VERI*FACTU. Buen candidato para un primer producto rápido.

## Perfil `autonomo`, preparado y sin activar
El perfil está en `programa/centros/perfiles/preparacion/autonomo.json`: funciona en la demo y en las pruebas, pero **el primer arranque no lo ofrece**. Ponerlo entre los activos rompe `test_los_demas_sectores_siguen_siendo_centros_con_sus_roles_de_siempre` (`tests/centros/test_taller_t1.py`), que solo deja tener familia y roles propios a los de su lista `OFICIOS`, y una tanda no cambia pruebas. Está en «Pendiente de tu aprobación» de [docs/21](../../../docs/21-trabajo-nocturno.md).

## Arquitectura
- **Se reutiliza** de Reformas y del núcleo: clientes, agenda, banco de precios (aquí, «Tarifas»: tabla `partida`, `banco_precios.py`), firma en la pantalla, documento exacto con su huella y accesos.
- **Es propio** `presupuestos.py`: el presupuesto de obra cuelga de una obra, lleva capítulos y mediciones y un solo IVA; el del autónomo cuelga del cliente y lleva versiones, descuentos, varios IVA y opcionales. Forzar uno en el otro habría complicado los dos.
- **No factura, y lo impide el servidor:** con este perfil, las rutas de caja, facturas y cobros responden 403.
- **Roles:** Titular, Administración y Colaborador. El colaborador ve sus citas, sin clientes, tarifas ni presupuestos.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
