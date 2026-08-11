# Selector de Fondos de Pantalla (Panal)

App para Windows que corre en segundo plano y, al presionar
`Ctrl + W`, despliega un **panal de hexágonos flotando sobre la
pantalla**. Cada hexágono es un **perfil**: guarda qué imagen va en el
Monitor 1 y cuál en el Monitor 2. Puedes hacer clic para elegir, o
**arrastrar y soltar** una foto desde el explorador directo sobre el
hexágono.

## Instalación en TU PC (con Python) — recomendado

1. Descomprime esta carpeta donde quieras.
2. Haz **doble clic en `Instalar.bat`**.
   - Si no tienes Python, el instalador te avisa y te manda a
     [python.org/downloads](https://www.python.org/downloads/)
     (recuerda marcar "Add python.exe to PATH" al instalarlo, y luego
     volver a correr `Instalar.bat`).
   - El instalador instala lo necesario, compila un `SelectorDeFondos.exe`
     independiente, lo copia a `%LOCALAPPDATA%\SelectorDeFondos`, crea
     un **acceso directo en el Escritorio** y lo deja para que
     **arranque solo con Windows**.
3. Al terminar, la app se abre automáticamente. Prueba `Ctrl + W`.

## Instalar en la PC de otra persona (por ejemplo, tu mamá) — sin Python

Esta PC **no necesita Python instalado**, solo el `.exe` ya compilado:

1. En tu PC, después de correr `Instalar.bat`, busca el archivo aquí:
   `%LOCALAPPDATA%\SelectorDeFondos\SelectorDeFondos.exe`
   (pega esa ruta en el explorador de archivos, reemplazando
   `%LOCALAPPDATA%` no hace falta, se resuelve solo).
2. Copia ese `SelectorDeFondos.exe` a un USB, junto con el archivo
   `Instalar_en_otra_PC.bat` de esta carpeta.
3. En la otra PC, pon ambos archivos **juntos en la misma carpeta**
   (por ejemplo, en el Escritorio) y haz **doble clic en
   `Instalar_en_otra_PC.bat`**.
4. Eso crea el acceso directo "Selector de Fondos" en el Escritorio,
   activa el inicio automático, y abre la app.
5. No olvides copiarle también algunas fotos a la carpeta que se crea
   en `Imágenes\Wallpapers` de esa cuenta de Windows (o decirle que
   arrastre sus propias fotos directamente sobre los hexágonos — ¡no
   hace falta que sepa nada más!).

## Uso diario (para cualquiera, incluida mamá)

1. Presiona **`Ctrl + W`** en cualquier momento: aparece el panal de
   hexágonos sobre la pantalla.
2. Hexágonos vacíos muestran un `+`.
   - **Clic** (o **clic derecho**) en uno abre el editor para elegir
     la foto de Monitor 1 y Monitor 2.
   - O más fácil: **arrastra una foto** desde el explorador de
     Windows y suéltala sobre el hexágono — el lado **izquierdo** es
     Monitor 1, el lado **derecho** es Monitor 2. Si arrastras 2
     fotos seleccionadas a la vez, se reparten solas.
   - Si no quieres arrastrar, pulsa **"＋ Añadir fondos"** (arriba a la
     derecha del panal, o dentro del editor) y se abre la carpeta de
     fondos en el explorador de archivos: copia ahí tus fotos y la
     grilla del editor se actualiza sola.
3. **Clic izquierdo** en un hexágono ya configurado = aplica esos
   fondos al instante.
4. `Esc`, o clic en una zona vacía, cierra el panal sin cambiar nada.

## Desinstalar

Doble clic en `Desinstalar.bat`. Quita el acceso directo, el inicio
automático y el programa (tus fotos no se tocan).

## Cambiar el atajo de teclado

Abre `%APPDATA%\WallpaperSelector\config.json` y edita:
```json
{ "hotkey_modifiers": ["ctrl"], "hotkey_key": "w" }
```
Modificadores válidos: `ctrl`, `alt`, `shift`, `win`. Guarda y reinicia
la app.

## Si algo no funciona

Desde la versión más reciente, cualquier error al iniciar:
- Se guarda automáticamente en:
  `%APPDATA%\WallpaperSelector\error.log`
- Y muestra un cuadro de diálogo explicando que algo falló.

Si te pasa, abre ese `error.log` (o copia lo que diga el cuadro de
diálogo) y compártelo — con eso se puede diagnosticar exactamente qué
pasó. También puedes correr `python main.py` desde una consola (en la
carpeta del proyecto) para ver el error completo en pantalla mientras
se soluciona.

Nota: si "arrastrar y soltar" no funciona pero el resto de la app sí,
no es grave — esa función es opcional (depende de la librería
`tkinterdnd2`); todo lo demás (clic, editor, hotkey) sigue funcionando
igual.

## Notas técnicas

- El fondo por monitor se asigna con la interfaz nativa de Windows
  `IDesktopWallpaper`.
- El atajo de teclado usa `RegisterHotKey` (API oficial de Windows).
- Configuración de perfiles en `%APPDATA%\WallpaperSelector\config.json`.
- Arrastrar y soltar usa `tkinterdnd2` (opcional, con manejo de fallas).
