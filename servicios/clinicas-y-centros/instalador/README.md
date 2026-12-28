# El paquete que se instala (N1)

Una carpeta que se descomprime y se abre con doble clic. Lleva dentro su propio Python y el programa: no hace falta GitHub, ni instalar nada, ni internet. Decisión: [D-068](../../../DECISIONS.md) (propuesta, sin aprobar).

**No es para vender todavía.** Va sin firmar, el disco del ordenador no va cifrado y faltan los requisitos de [CIERRE.md](../CIERRE.md). Sirve para probarlo nosotros y para enseñarlo instalado.

## Cómo se construye

```bash
python3 construir.py mac windows      # quedan en Descargas; con --salida, donde digas
```

Se puede construir el de Windows desde un Mac y al revés. Hace falta internet y Python 3.11 o más; tarda menos de un minuto cuando ya ha bajado las piezas. Cada pieza se comprueba con su huella. Los `.zip` **no se suben al repositorio** (de 25 a 39 MB).

**Si construiste el paquete antes del 27/12 a las 06:30, hazlo otra vez:** en la caja, elegir el cliente cambiaba la forma de pago ya marcada (R5).

| Archivo | Qué es |
|---|---|
| `lanzador.py` | Lo que se abre: enciende el programa, abre el navegador y enseña la ventana para apagarlo |
| `construir.py` | Junta Python, bibliotecas y programa en un `.zip` por sistema |
| [`SI-ALGO-VA-MAL.md`](SI-ALGO-VA-MAL.md) | Para quien dé soporte: qué pasa, por qué y qué se hace |
| `requisitos.txt` | Las bibliotecas, con su versión y su huella (sale de `pide.in`) |

## Probarlo en tu Mac (Juan, cinco minutos)

Hace falta un Mac con chip de Apple (M1 o posterior): menú de la manzana › Acerca de este Mac.

1. Descarga `Esclusa-mac-….zip` del chat (o constrúyelo) y haz doble clic: sale **Esclusa**. Arrástrala a Aplicaciones.
2. Doble clic en Esclusa. Como no está firmada, el Mac dirá que no puede comprobarla. Pulsa **OK** (o «Listo»), nunca «Mover a la papelera».
3. Ajustes del Sistema › **Privacidad y seguridad** › baja del todo › **Abrir igualmente**, y tu contraseña. Es solo la primera vez.
4. Tienen que salir **dos cosas**: una ventana pequeña, «Esclusa está encendido», y el navegador con «Pon en marcha tu centro». Elige Peluquería, pon un nombre y un PIN, y crea el centro.
5. Marca «Usarlo también en tablets y móviles de esta wifi». El Mac preguntará si acepta conexiones: sí. Con el iPhone en la misma wifi, abre el código de Gestión › Tablets y móviles.
6. Pulsa **Apagar**, vuelve a abrir Esclusa y entra: el centro tiene que seguir ahí.

**Dime en el chat:** en qué paso se ha parado, si se ha parado, con una foto. Si no se abre nada, manda el archivo `registro.txt` (en el Finder: Ir › Ir a la carpeta › `~/Library/Application Support/Esclusa`).

**Para borrarlo:** la aplicación a la papelera y esa misma carpeta, que es donde están los datos.

## En Windows

1. Botón derecho en el `.zip` › **Extraer todo**. No vale abrirlo desde dentro del zip.
2. Doble clic en **Esclusa**. Windows avisará de que protegió el equipo: **Más información** › **Ejecutar de todas formas**.
3. Si un antivirus no deja abrirlo, prueba con «Abrir Esclusa (si el otro no funciona)».

Los datos quedan en `%LOCALAPPDATA%\Esclusa`.

## Actualizar

Apagar Esclusa, cambiar la carpeta o la aplicación por la nueva y abrirla. Los datos están en otro sitio y no se tocan; antes de cambiarlos por dentro, el programa hace una copia. Un programa viejo se niega a abrir datos de uno más nuevo.

## Si se rompe el ordenador

En el nuevo: abrir Esclusa y, en la primera pantalla, **Recuperar una copia**. Pide la carpeta de las copias y la clave impresa, y vuelve todo: fichas, fotos, facturas y los PIN de siempre. El ordenador nuevo tiene otra clave, que hay que imprimir. Sin la clave vieja no se puede abrir la copia.

## Qué se ha probado y qué no (27/12/2026)

| Sistema | Probado aquí | Sin probar |
|---|---|---|
| **Linux** | Entero, en una carpeta limpia con espacios y eñes, **sin internet** y sin nada del entorno: enciende en unos 3 segundos, se da de alta un centro, se marcan las tablets, se apaga, se cambia el programa por otro recién construido y los datos siguen | |
| **Windows** | El `.exe` de verdad, en **Wine** (imita Windows, no lo es): ventana, navegador, alta de un centro, HTTPS de las tablets y apagar | Un Windows de verdad, su cortafuegos, el aviso de SmartScreen y los antivirus |
| **Mac** | Que el `.zip` lleva la aplicación bien formada, con sus permisos y todo compilado para chip de Apple | **Nada se ha ejecutado.** Los seis pasos de arriba son la prueba |

**Repaso por otra tanda (27/12):** construido otra vez y abierto a lo bruto en Linux y en Wine. Dos fallos, arreglados y con prueba:
- **Dos o tres dobles clics seguidos** (tarda unos segundos y no se ve nada): los programas abrían y actualizaban la base a la vez, y salía «Esclusa no se ha abierto» con Esclusa encendida. Ahora el segundo espera al primero y abre el navegador.
- **Abrirlo, cerrarlo sin crear el centro y cambiarlo por la versión siguiente:** no se volvía a abrir.

## Lo que le falta para dárselo a un cliente

- **Firma** de Windows y cuenta de Apple (de pago, socios): quita los avisos de los pasos 2 y 3.
- **Base cifrada en el disco** (D-042, parte 2).
- Que **arranque solo** al encender el ordenador. Hoy hay que abrirlo cada mañana.
- El **código va a la vista** dentro de la carpeta. Decidir si importa.
- Macs con Intel: no hay paquete, porque la biblioteca de cifrado ya no se publica para ellos.
