# Primeros pasos de Álvaro

Para que trabajes en el repositorio igual que Juan: subir tus Excel y documentos, y pedirle cosas a Claude sobre ellos. Se hace una vez y lleva unos 15 minutos.

## 1. Crea tu cuenta de GitHub
1. Entra en [github.com/signup](https://github.com/signup) con tu correo de trabajo y elige un nombre de usuario.
2. Activa la verificación en dos pasos (Settings → Password and authentication). Es obligatorio para tener acceso al repositorio de la empresa.
3. Pásale a Juan tu **nombre de usuario**.

## 2. Acepta la invitación de Juan
Juan te invita desde el repositorio. Te llega un correo de GitHub: pulsa **Accept invitation**. También la ves en [github.com/notifications](https://github.com/notifications). Con eso ya puedes ver y subir archivos a `juanarenduelesb-byte/empresa-IA`, que es privado.

## 3. Conecta Claude con GitHub
1. Con tu plan de Claude, entra en [claude.ai/code](https://claude.ai/code).
2. Pulsa conectar GitHub e inicia sesión con tu cuenta nueva.
3. Elige el repositorio `empresa-IA`. Si no aparece, avisa a Juan: tiene que revisar que la aplicación de Claude en su cuenta incluye el repositorio.
4. Prueba con: «Lee negocio/README.md y dime qué puedo subir y dónde».

## 4. Sube tu primer archivo
- **Desde la web:** entra en la carpeta que toque (por ejemplo `negocio/finanzas/modelos`), pulsa **Add file → Upload files**, arrastra el archivo y pulsa **Commit changes**.
- **Con Claude:** adjunta el Excel y dile «súbelo a negocio/finanzas/modelos con su ficha».

Nombre del archivo: fecha delante, minúsculas y guiones, por ejemplo `2026-12-01-plan-3-anos.xlsx`. Si lo cambias, súbelo con el mismo nombre: Git guarda las versiones.

## 5. Las cuatro reglas
1. **Nada de datos personales:** ni correos, ni teléfonos, ni DNI, ni IBAN. Si un archivo los lleva, la conversión se para y la comprobación sale en rojo.
2. **Nada de nombres reales de clientes o empresas en el pipeline:** usa códigos (`P-001`). La lista de qué es cada código, fuera del repositorio.
3. **Nada de contraseñas ni claves**, ni en archivos ni en notas.
4. **Separa hecho, supuesto y propuesta** en la ficha de cada modelo. Es lo que evita que un agente tome un supuesto por un dato.

Lo que se sube queda en el historial de Git aunque luego se borre. Si te equivocas, avisa a Juan enseguida.

## Qué pasa con lo que subes
GitHub lo convierte a texto en `negocio/_texto/`, con valores y fórmulas, y regenera el cerebro de la oficina. Desde ese momento, los agentes de Dirección, Administración y Comercial lo usan como contexto.
