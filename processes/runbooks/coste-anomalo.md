# Coste anómalo de la IA

**Proceso:** P29 · **Estado:** draft · **Ensayado el 30/12/2026** por Claude, en Docker sobre Linux y con datos inventados: una IA que cobraba y contestaba mal, y otra que fallaba con un modelo caro. Encontrar el gasto, menos de un segundo; cortarlo para todos, unos 6. Los precios eran inventados. Sin ensayar: con una factura de verdad.

**Qué frena solo y qué no.** Cada siniestro tiene un tope, 0,50 € si nadie ha puesto otro (D-070, propuesta). **No hay tope por día, por mes ni por cliente, y nadie avisa:** mil siniestros pueden gastar mil veces el tope. Pon también un límite en la cuenta del proveedor.

## Pasos
1. **Mira en qué se va,** en la carpeta del repositorio:
   ```
   docker compose exec -T db psql -U postgres -d varios -c "SELECT c.nombre AS cliente, left(g.solicitud_id::text, 8) AS siniestro, round(sum(g.eur), 2) AS euros, count(*) FILTER (WHERE g.concepto = 'reserva') AS llamadas, max(g.creado_en)::timestamp(0) AS ultima FROM gasto_ia g JOIN cliente c ON c.id = g.cliente_id WHERE g.creado_en > now() - interval '1 day' GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 20"
   ```
   Es lo más que se ha podido gastar: una llamada que falló cuenta entera aunque no se cobre. La hora va en UTC. La cifra buena es la de la cuenta del proveedor. «Cómo va», en la pantalla, puede salir sin coste aunque lo haya.
2. **Corta.** Si es una correduría, «Parar todo» en la suya. Si no lo sabes, deja a cero el tope de todas: en `.env`, `VARIOS_TOPE_PETICION_EUR=0`, y después:
   ```
   docker compose up -d api
   docker compose exec -T api printenv VARIOS_TOPE_PETICION_EUR
   ```
   La segunda orden tiene que decir `0`. Si no, abre otra terminal y repite las dos. Con cero no se llama a ninguna IA que cueste, y los siniestros se leen a mano. `docker compose restart` no vale: no lee el cambio.
3. **Busca la causa:**
   - pocas llamadas y caras: el modelo o su precio, o mensajes muy largos;
   - varias por siniestro: la IA falla o contesta mal ([caída](caida-proveedor-ia.md));
   - muchos siniestros con una o dos: han entrado muchos mensajes, quizá basura;
   - el proveedor cobra más de lo que sale aquí: alguien usa la clave ([credencial comprometida](credencial-comprometida.md)).
4. **Vuelve a poner el tope** cuando esté arreglado, con `docker compose up -d api`. Subirlo lo decide un socio.
5. Los que se pararon: «Que siga» o «Leerlo yo», uno a uno. Lo que ya gastaron cuenta: con el mismo tope pueden volver a pararse.

## No hacer
- Subir el tope sin saber la causa: se vuelve a gastar en lo mismo.
