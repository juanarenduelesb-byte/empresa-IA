# Si algo va mal: hoja para quien da soporte (N4)

Para nosotros, no para el cliente: él tiene la suya dentro del programa, en **Guía** (bar, peluquería y taller). Vale para el [paquete instalado](README.md).

**Regla:** nadie borra ni mueve nada de la carpeta de datos sin haberla copiado antes entera a otro sitio, **con el programa apagado**. Encendido, parte de lo último guardado está en `centro.sqlite-wal` y la copia saldría coja.

## Tres preguntas antes de tocar

1. ¿Qué pone exactamente en la pantalla? Que mande una foto, sin fichas de clientes a la vista.
2. ¿Está abierta la ventana «Esclusa está encendido» en el ordenador?
3. ¿Falla en el ordenador, en las tablets o en los dos?

## Qué pasa y qué se hace

| Qué pasa | Por qué suele ser | Qué se hace |
|---|---|---|
| El navegador dice que no puede abrir la página | El programa está apagado: alguien cerró la ventana, o se reinició el ordenador. **No arranca solo** | Doble clic en Esclusa. Si ya estaba encendido, solo abre el navegador; no enciende dos |
| «Otro programa de este ordenador está usando el puerto 8765» | Lo dice el propio mensaje | Reiniciar el ordenador y abrir Esclusa lo primero |
| «Estos datos son de una versión más nueva del programa» | Han abierto un programa viejo, a menudo desde Descargas | Abrir la última versión y borrar la vieja. Los datos no se han tocado |
| Se abre y sale «Pon en marcha tu centro», pero ya tenían datos | Otro usuario del ordenador (los datos van por usuario) o un ordenador nuevo | **Que no creen nada.** Entrar con el usuario de siempre, o recuperar la copia (abajo) |
| Las tablets no entran y el ordenador sí | La casilla de las tablets está sin marcar, la tablet está en otra wifi o el ordenador ha cambiado de dirección | En la ventana, desmarcar y marcar «Usarlo también en tablets y móviles de esta wifi», y volver a apuntar al código de Gestión › Tablets y móviles. El icono guardado en la tablet lleva la dirección vieja: hay que guardarlo otra vez |
| Pasa cada pocos días | El router le da otra dirección al ordenador | Reservarle una fija en el router |
| La tablet avisa de que la conexión no es de confianza | No tiene instalada la autoridad del centro, o el ordenador es nuevo y es otra | El primer código de Gestión › Tablets y móviles, una vez por tablet |
| «No se han podido encender las tablets» | El ordenador no está en ninguna wifi, o el cortafuegos no dejó pasar | Conectarlo y volver a marcar la casilla. Al preguntar el sistema, aceptar solo en redes privadas |
| «Demasiados intentos» al poner el PIN | Cinco fallos seguidos: espera de cinco minutos | Esperar. Si lo ha olvidado, dirección le pone otro en Gestión › Equipo |
| La sesión se cierra sola | Media hora sin tocar nada. Es a propósito | Volver a entrar. Lo que estaba escribiendo se le enseña al entrar en ese mismo aparato |
| «No queda sitio en el disco» | Lo dice el propio mensaje: eso último no se ha guardado | Vaciar la papelera y Descargas. Nunca la carpeta de datos |
| «Todavía no hay ninguna copia de seguridad», o la última es vieja | Se hace desde las 21:00 si el ordenador está encendido, y lo apagan antes | «Hacer una copia ahora» en Gestión › Copias de seguridad, y dejarlo encendido una noche |
| Han importado el archivo que no era | | Gestión › Importar y exportar › «Importaciones hechas» › «Deshacer» |
| Falta algo que «ayer estaba» | Casi siempre está anulado, de baja o con un filtro puesto | Buscarlo antes de hablar de copias. **Restaurar devuelve todo el negocio a ese día y se pierde lo de después** |

## Recuperar en otro ordenador

Hacen falta **la carpeta de las copias** y **la clave impresa** (13 grupos de 4). En la primera pantalla de Esclusa, «Recuperar una copia». Se entra con los PIN de siempre. Después: imprimir la clave nueva, mirar que la carpeta de las copias exista en este ordenador e instalar otra vez la autoridad en cada tablet.

- **Lo hecho después de la copia no vuelve, y las facturas tampoco:** el programa seguiría numerando desde la última que conoce y **repetiría números ya usados**. Antes de facturar, juntar las facturas de después de la copia (en papel o en el correo de los clientes) y hablarlo con la gestoría del negocio. El programa lo avisa, pero no lo arregla.
- **«El ordenador no deja a Esclusa mirar en esa carpeta» (Mac):** Ajustes del Sistema › Privacidad y seguridad › Archivos y carpetas, o copiar la carpeta a otro sitio y elegir esa. Sin comprobar en un Mac.
- **La carpeta es solo de lectura (un pendrive protegido):** copiarla entera a este ordenador y elegir la copiada.
- **Se perdió el papel, pero el ordenador viejo enciende:** la clave está en Gestión › Copias de seguridad, «Ver e imprimir la clave».
- **Se perdieron el papel y el ordenador:** las copias no se pueden abrir. Nosotros tampoco podemos: no tenemos ninguna clave guardada.
- **Nadie cambió la carpeta de las copias:** estaban en el propio ordenador (`centro-copias`). Sin su disco, no hay copia. Por eso la guía pide otra carpeta el primer día.

## Lo que hoy no tiene arreglo

- **Una sola persona de dirección que olvida su PIN.** Nadie más puede cambiárselo y una copia trae el mismo PIN. Por eso la guía pide dos personas con ese rol. Está preguntado a los socios.

## Dónde está cada cosa

| Sistema | Carpeta de datos |
|---|---|
| Mac | `~/Library/Application Support/Esclusa` (Finder: Ir › Ir a la carpeta) |
| Windows | `%LOCALAPPDATA%\Esclusa` (pegarlo en la barra del Explorador) |

| Archivo | Qué es | ¿Se puede pedir por correo o chat? |
|---|---|---|
| `registro.txt` | Lo que ha ido pasando, con hora. Lo primero que se mira | Sí, después de leerlo: un error puede arrastrar un dato |
| `centro.sqlite` y los que empiezan igual | Todo el negocio, **sin cifrar** | **Nunca** |
| `centro-archivos` | Las fotos y los documentos de las fichas, sin cifrar | **Nunca** |
| `centro-clave.txt` | La clave de las copias | **Nunca** |
| `centro-https` | Los certificados de las tablets, con su clave | **Nunca** |
| `centro-copias` | Las copias, cifradas, si no se eligió otra carpeta | Solo si hace falta de verdad, y la clave por otro lado |

Mirar los datos de un cliente es tratar datos personales por su cuenta: con su permiso y el contrato firmado (abogado).

**Comprobado el 27/12/2026, en Linux:** abrir dos veces, el puerto ocupado, los archivos de la carpeta y los mensajes entre comillas. **Sin comprobar:** el cortafuegos, y el cambio de dirección con una tablet y un router de verdad.
