---

layout: default
title: HEIC a PNG imagenes en macOS
permalink: /heic-png-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 91
---

{: .no_toc }

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
- TOC
{:toc}
</details>

---

## Convertir imágenes HEIC a PNG en macOS con sips

<!-- Fri 2026Nov27 12:00:43 PST  
Tags ......: macos, sips, heic, png, images, markdown, terminal, learner  
Aplica a :   macOS (comando integrado sips)   -->

Aprende a convertir por lotes capturas de pantalla y fotos HEIC del iPhone a PNG desde la Terminal de macOS, para que se muestren en una vista previa de Markdown (por ejemplo, en VS Code). No necesitas software adicional: `sips` viene incluido con macOS.

## Requisitos previos

- Una Mac con la aplicación Terminal (zsh o bash).
- Una carpeta que contenga uno o más archivos `.heic`.
- Conocimientos básicos de `cd` y `ls`.

## Contexto

**HEIC** es el contenedor de imágenes que los dispositivos Apple usan de forma predeterminada para las fotos y algunas capturas de pantalla (contiene imágenes comprimidas con HEIF/HEVC). Es pequeño y de alta calidad, pero muchas herramientas no pueden mostrarlo. Una vista previa de Markdown, un visor basado en el navegador o una página wiki suelen mostrar un ícono de imagen rota para los archivos `.heic`. **PNG** es compatible casi en todas partes.

**`sips`** (Scriptable Image Processing System) es una herramienta de línea de comandos incluida con macOS. Lee y escribe los formatos de imagen rasterizada más comunes, por lo que puede convertir HEIC a PNG sin instalar nada.

El comando tiene tres partes:

```text
sips -s format png INPUT.heic --out OUTPUT.png
      │         │      │              │
      │         │      │              └─ where to write the result
      │         │      └─ the source file (left untouched)
      │         └─ target format
      └─ "set the property 'format'"
```

La conversión no modifica ni elimina el archivo `.heic` original. Como el resultado se guarda en una carpeta `png/` independiente, los originales y las imágenes convertidas nunca se mezclan.

### La extensión es solo una etiqueta

Un nombre de archivo que termina en `.png` no convierte el archivo en un PNG. La extensión es solo parte del nombre; el formato real se almacena en los bytes del archivo. Cambiar el nombre de `photo.heic` a `photo.png` solo cambia la etiqueta, así que el contenido sigue siendo HEIC y muchos visores (incluida una vista previa de Markdown) siguen sin poder mostrarlo. Convertir significa reescribir los bytes en un formato nuevo, que es lo que hace `sips`.

### Comprueba lo que realmente tienes

La extensión también puede estar oculta, así que verifica el tipo real antes y después de convertir:

- **Finder, mostrar extensiones:** abre **Finder > Settings > Advanced** (**Preferences** en versiones anteriores de macOS) y marca **Show all filename extensions**. Sin esta opción, Finder muestra `IMG_0001` en lugar de `IMG_0001.heic`.
- **Finder, columna Kind:** cambia a la vista de lista (**View > as List**, o `Cmd+2`). La columna **Kind** muestra el tipo de archivo, como **HEIF Image** o **PNG image**. **File > Get Info** (`Cmd+I`) muestra lo mismo en **Kind**. Kind sigue a la extensión, por lo que un archivo renombrado puede mostrar un tipo incorrecto (consulta Advertencias).
- **Terminal, `ls`:** `ls` muestra el nombre completo del archivo, extensión incluida, pero no te dice qué hay dentro del archivo. Usa `file` para eso.

```bash
file IMG_0001.heic
```

Salida de ejemplo:

```text
IMG_0001.heic: ISO Media, HEIF Image HEVC Main or Main Still Picture Profile
```

`file` lee el contenido del archivo, por lo que informa el formato verdadero sin importar lo que diga el nombre. Un PNG real informa `PNG image data, ...` (consulta Verificación).

## Procedimiento

### Convertir un archivo

1. Ve a la carpeta que contiene las imágenes y revisa lo que hay.

   ```bash
   cd ~/Pictures/screenshots

   ls *.heic
   ```

   Salida de ejemplo:

   ```text
   IMG_0001.heic  IMG_0002.heic  IMG_0003.heic
   ```

2. Crea una carpeta de salida. `-p` significa "sin error si ya existe".

   ```bash
   mkdir -p png
   ```

3. Convierte un solo archivo.

   ```bash
   sips -s format png IMG_0001.heic --out png/IMG_0001.png
   ```

   Salida de ejemplo:

   ```text
   /Users/jdoe/Pictures/screenshots/IMG_0001.heic
     /Users/jdoe/Pictures/screenshots/png/IMG_0001.png
   ```

   La primera línea es el origen; la segunda línea, con sangría, es el archivo recién escrito.

### Convertir todos los archivos HEIC de la carpeta

4. Ejecuta un bucle sobre todos los archivos `.heic`.

   ```bash
   mkdir -p png

   for f in *.heic; do
     sips -s format png "$f" --out "png/${f%.heic}.png"
   done
   ```

   Qué hace el bucle:

   - `for f in *.heic` visita cada archivo coincidente, uno a la vez, en `f`.
   - `"$f"` es la entrada. Las comillas permiten que funcionen los nombres con espacios.
   - `${f%.heic}` elimina el `.heic` final del nombre, de modo que `IMG_0001.heic` se convierte en `IMG_0001`.
   - Se vuelve a agregar `.png`, lo que da `png/IMG_0001.png`.

### Maneja `.HEIC` (mayúsculas) y nombres mixtos

Los archivos del iPhone y de AirDrop suelen llamarse `IMG_0001.HEIC`. El bucle anterior distingue entre mayúsculas y minúsculas, y los omite. Usa `find`, que puede ignorar las mayúsculas y minúsculas, y que además funciona cuando ningún archivo coincide (zsh se detiene con "no matches found" ante un patrón `*.heic` vacío).

5. Convierte ambas grafías en una sola pasada.

   ```bash
   mkdir -p png

   find . -maxdepth 1 -type f -iname '*.heic' -print0 |
   while IFS= read -r -d '' f; do
     base="${f##*/}"                  # drop the leading ./
     sips -s format png "$f" --out "png/${base%.*}.png"
   done
   ```

   `-iname` ignora las mayúsculas y minúsculas, `-maxdepth 1` permanece en la carpeta actual, y `-print0` / `read -d ''` mantienen intactos los nombres de archivo con espacios.

### Usa las imágenes en Markdown

6. Haz referencia a los archivos convertidos con una ruta relativa.

   ```markdown
   ![Login screen](png/IMG_0001.png)
   ```

   Si un nombre de archivo contiene espacios, encierra la ruta entre corchetes angulares: `![Login screen](<png/My Screenshot.png>)`.

7. Abre la vista previa. En VS Code presiona `Cmd+Shift+V` (o `Cmd+K` y luego `V` para verla en paralelo).

## Verificación

Comprueba que cada archivo de origen tenga un PNG correspondiente y que el formato sea realmente PNG. No confíes en la extensión: pregúntale a `file` o a `sips` qué hay dentro.

```bash
ls png

file png/IMG_0001.png

sips -g format -g pixelWidth -g pixelHeight png/IMG_0001.png
```

Salida de ejemplo:

```text
IMG_0001.png  IMG_0002.png  IMG_0003.png
png/IMG_0001.png: PNG image data, 1170 x 2532, 8-bit/color RGB, non-interlaced
/Users/jdoe/Pictures/screenshots/png/IMG_0001.png
  format: png
  pixelWidth: 1170
  pixelHeight: 2532
```

Un archivo al que solo se le cambió el nombre informaría, en cambio, el formato original:

```text
png/IMG_0001.png: ISO Media, HEIF Image HEVC Main or Main Still Picture Profile
```

En Finder, selecciona los archivos PNG en la vista de lista y confirma que la columna **Kind** diga **PNG image**.

Comparación rápida de conteos (ambos números deben coincidir):

```bash
ls *.heic | wc -l

ls png/*.png | wc -l
```

Luego abre el archivo Markdown: las imágenes deben mostrarse en la vista previa en lugar de un ícono de imagen rota.

## Advertencias

- **NO te limites a cambiar el nombre de `.heic` a `.png`.** `mv photo.heic photo.png` (o renombrar en Finder) no convierte nada. `file` y `sips -g format` siguen informando HEIC para el archivo renombrado (probado), por lo que la imagen no se mostrará en la vista previa. La columna **Kind** de Finder y `mdls -name kMDItemKind` mostraron **PNG image** para el archivo renombrado en la misma prueba, por lo que también pueden inducir a error. Usa `file` para confirmar el formato real y convierte con `sips`.
- **Usa siempre `--out`.** Sin esta opción, `sips` modifica en el lugar el archivo que le pasas. Ejecutar `sips -s format png photo.heic` sin `--out` reescribe `photo.heic` como datos PNG bajo el nombre `.heic` anterior (probado), y el HEIC original se pierde. Además imprime `Warning: Output file suffix should be png`.
- **Conserva los originales** hasta que hayas revisado los PNG. Los comandos anteriores nunca los eliminan.
- **Los PNG existentes se sobrescriben.** Volver a ejecutar el bucle reemplaza los archivos de `png/` que tengan el mismo nombre.
- **Los archivos PNG son más grandes que los HEIC.** Muchas capturas de pantalla pueden acumularse. Para fotos, JPEG es más pequeño: `sips -s format jpeg -s formatOptions 80 IN.heic --out OUT.jpg`.
- **Las fotos pueden incluir datos de ubicación.** Revisa los metadatos de una foto convertida antes de compartirla públicamente.

## Referencias

- `man sips` (integrado en macOS)
- HEIF: https://en.wikipedia.org/wiki/High_Efficiency_Image_File_Format
- PNG: https://en.wikipedia.org/wiki/PNG

[Return to main page]({{site.baseurl}}/)
