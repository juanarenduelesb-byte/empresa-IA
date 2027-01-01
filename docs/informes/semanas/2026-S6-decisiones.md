# Decisiones propuestas de la semana S6 · 28/12/2026 al 3/01/2027

Lo que pide la rutina «Decisiones de la semana» ([docs/43](../../43-rutinas-desde-fuera.md)), hecho el viernes 1/01/2027 después de la [revisión](2026-S6-revision.md). **Todo es propuesta:** nada de esto está en [DECISIONS.md](../../../DECISIONS.md). Lo que un socio acepte se escribe allí con el siguiente número libre (hoy, D-072).

## En tres líneas

- **La que más urge: volver a poner privado el repositorio.** Está abierto desde el 29/12.
- De las cuatro entradas nuevas que se propusieron la [semana pasada](2026-S5-decisiones.md), ninguna está escrita, y lo que pasó después choca con dos.
- Las que estaban en propuesta ya no se acumulan: Juan las aprobó el 30/12. Quedan D-070 y D-071, y las fases 3 a 6 de D-069.

## Seis puntos, para contestar «sí» o «no»

### 1. El repositorio vuelve a ser privado
- **Decisión (propuesta):** privado hoy, y arreglar el pago de la cuenta para que GitHub siga comprobando cada subida.
- **Motivo:** desde el 29/12 cualquiera puede leerlo, y lleva documentos pensados para dentro.
- **Alternativas:** dejarlo público y sacar lo interno a otro repositorio (más trabajo, y el historial lo seguiría enseñando).
- **Riesgo:** si el pago falla, GitHub deja de comprobar, como del 25 al 29/12. Mientras, `bash tools/comprobar.sh` antes de subir. Lo que alguien haya copiado ya no se recupera.
- **Quién:** Juan; Claude no puede cambiar ese ajuste. **Antes de:** hoy.

### 2. El Control B pide una lectura medida, y antes se cierra el A
- **Decisión (propuesta):** el 15/01 se puede dar por bueno «el circuito». «La extracción» solo cuando los 20 casos se hayan medido con una IA de verdad. El Control A, del 18/12, se contesta en la misma reunión, y se escribe que se probó con una IA simulada.
- **Motivo:** la simulada devuelve lo ya anotado; su 20 de 20 no mide la lectura. Es el punto 1 de la semana pasada, sin contestar.
- **Alternativas:** darlo por bueno con la simulada (esconde el mayor riesgo técnico); mover el control (la medición está preparada y es corta).
- **Riesgo:** que salga un acierto bajo. Mejor saberlo el 08/01 que delante de un cliente.
- **Quién:** los dos; la clave y el gasto, Juan. **Antes de:** 08/01.

### 3. Ningún programa nuevo hasta el 12/02, y Clubes se para en la demo
- **Decisión (propuesta):** se cierra la lista de programas hasta el 12/02. Clubes no pasa a la fase 3 sin una conversación con un club. Sí arreglos y el proceso de referencia.
- **Motivo:** la semana pasada se propuso esperar a tener tres visitas con fecha. No se contestó, y el miércoles se abrió otro. Sigue sin constar ninguna visita.
- **Alternativas:** las tres visitas como condición, en vez de una fecha; seguir en paralelo, diciendo entonces qué se cae del plan.
- **Riesgo:** perder una ocasión si un cliente pide algo concreto. Con un cliente delante, se revisa.
- **Quién:** los dos. **Antes de:** lanzar otra noche.

### 4. Qué se recorta para llegar al 12/02
- **Decisión (propuesta):** aceptar la lista de [docs/44](../../44-lo-que-falta-12-febrero.md#qué-recortaría): identidad de verdad después del 12/02, 5 conversaciones en vez de 10, 15 contactos en vez de 40, y PDF y fotos con el primer cliente. Si es que sí, se cambia también docs/10.
- **Motivo:** no cabe todo. Quedan seis semanas y no consta ninguna conversación.
- **Alternativas:** mover la fecha de salida a clientes.
- **Riesgo:** sin identidad de verdad no entra ningún dato real. Ya estaba prohibido.
- **Quién:** los dos. **Antes de:** 08/01.

### 5. D-070 y D-071: sí a las dos, con una condición
- **Decisión (propuesta):** D-070 (0,50 € de tope de IA por petición), sí, y se revisa la cifra al medir. D-071 (el original no se cambia y lo acepta quien aprueba), sí.
- **Motivo:** las dos están construidas y probadas.
- **Alternativas:** esperar a medir para aprobar D-070.
- **Riesgo:** los 0,50 € salen de precios de ejemplo. Y falta un tope por mes y por cliente: nadie avisa si se suman muchas peticiones.
- **Quién:** los dos. **Antes de:** la primera medición.

### 6. Que DECISIONS.md diga lo que pasa de verdad
- **Decisión (propuesta):** tres retoques, sin cambiar nada más:
  - **D-017:** aprobada, pero su volcado nocturno está parado desde el 27/11. Marcar esa parte como suspendida: volver a ponerlo copiaría aquí lo que escriba cualquier invitado.
  - **D-014, D-016 y D-034:** aprobadas, pero ya las sustituyen D-056 y D-060. Añadir «sustituida por».
  - **Entrada nueva:** lo que publica la oficina es siempre la versión para invitados. Lo pidió Juan el 28/12, se hace y no está escrito.
- **Motivo:** se aprobaron todas de una vez. Quien lea solo el registro creerá que hay un volcado cada noche y dos vistas 3D vigentes.
- **Alternativas:** retomar el volcado filtrando por autor (la base no distingue a un socio de un invitado).
- **Riesgo:** lo que se hable en la oficina no llega al repositorio.
- **Quién:** Juan.

## Las que ya tienen fecha

| Decisión | Quién | Antes de | Cómo está |
|---|---|---|---|
| Acuerdo entre socios | Los dos | 22/11/2026 | 🔴 Pasada hace casi seis semanas. No consta |
| Forma jurídica y facturación | Álvaro, con gestor | **08/01** | 🔴 Queda una semana. No consta cita |
| Umbral de acierto del examen | Los dos | 22/01 | Depende de medir |
| Precio del diagnóstico y del piloto | Los dos | 29/01 | Sin precio aprobado |

## Una objeción

Aprobar en bloque vació la lista, pero no es lo mismo que decidir. Juan dijo que sí a todo el 30/12 y no consta que Álvaro haya leído las que dependen de él, como los precios de D-053 y D-057. Propongo que los dos lean juntos, antes del 15/01, solo tres: **D-033, D-056 y D-058**. Son las que condicionan el producto.

## Lo que no se ha podido comprobar

Lo que los socios hayan decidido de palabra o en otro chat, si el pago de GitHub está arreglado y si alguien ha copiado el repositorio.
