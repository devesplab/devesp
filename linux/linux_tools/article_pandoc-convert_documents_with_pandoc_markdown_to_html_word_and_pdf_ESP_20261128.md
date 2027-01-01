---

layout: default
title: pandoc
permalink: /pandoc-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 9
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

## Convertir documentos con pandoc: de Markdown a HTML, Word y PDF

<!-- Sat 2026Nov28 19:53:50 PST  
Tags ......: pandoc, markdown, conversion, html, docx, beginner  
Aplica a : pandoc 3.1.3 en Ubuntu 24.04 (apt); otras versiones, como la de Homebrew, pueden diferir   -->

Aprende qué hace pandoc, convierte un archivo Markdown a HTML y Word, agrega un título y un índice, y corrige las advertencias y errores más comunes.

Muchos documentos empiezan como Markdown: notas, README y runbooks. Con frecuencia se necesitan como página web, archivo de Word o PDF. **pandoc** convierte entre estos formatos. Le das un archivo de entrada y un archivo de salida, y pandoc deduce el formato a partir de la extensión del archivo. Lee muchos formatos de entrada y escribe HTML, Word (`.docx`), PDF y más.

## Requisitos previos

- Un sistema Linux con `sudo`, o macOS con Homebrew. Los ejemplos se ejecutaron en Ubuntu 24.04 con `pandoc` 3.1.3.
- Un editor de texto que puedas usar en una terminal (`nano` es el más fácil para principiantes).
- Instala pandoc. En Ubuntu o Debian:

  ```bash
  sudo apt install pandoc

  pandoc --version | head -1
  ```

  Salida de ejemplo:

  ```text
  pandoc 3.1.3
  ```

  En macOS con Homebrew, ejecuta `brew install pandoc`. Su versión puede diferir de la que se muestra aquí, y algunas opciones pueden cambiar entre versiones.

## Contexto

### Qué hace pandoc

pandoc lee un documento en un formato y lo escribe en otro:

```text
┌─────────────────────────────────────────────────────────────────┐
│ notes.md                                                        │
│ (entrada Markdown)                                              │
└────────────────────────────────┬────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│ pandoc                                                          │
│ pandoc INPUT -o OUTPUT                                          │
└──────────┬──────────────────────┬─────────────────────┬─────────┘
           │                      │                     │
           ▼                      ▼                     ▼
┌─────────────────────┐  ┌────────────────┐  ┌────────────────────┐
│ notes.html          │  │ notes.docx     │  │ notes.pdf          │
│ (con -s: una página │  │ (archivo Word) │  │ (necesita un motor │
│ completa)           │  │                │  │ LaTeX)             │
└─────────────────────┘  └────────────────┘  └────────────────────┘
```

La forma general es:

```text
pandoc INPUT_FILE -o OUTPUT_FILE
```

pandoc usa la extensión de `OUTPUT_FILE` para elegir el formato de salida: `.html`, `.docx`, `.pdf` y así sucesivamente.

### Salida independiente

De forma predeterminada, pandoc escribe un fragmento: el cuerpo convertido, sin `<html>`, `<head>` ni `<title>`. Eso es lo que quieres cuando otra página aporta el marco. Para obtener un archivo completo que se pueda abrir, agrega `-s` (`--standalone`). Un archivo HTML independiente necesita un título, lo cual se explica en los pasos siguientes.

## Procedimiento

### Convertir Markdown a un archivo HTML independiente

1. Crea un archivo de ejemplo pequeño. Crea una carpeta de trabajo, entra en ella y crea el archivo con `touch`:

   ```bash
   mkdir pandoc-demo

   cd pandoc-demo

   touch notes.md
   ```

   Pega este contenido:

   ````markdown
   # Monthly Report

   Prepared by jdoe. Month 1 is N.º 1 in this report.

   ## Summary

   - Backups ran every night.
   - Disk use grew 4%.

   ## Details

   Run the check:

   ```bash
   df -h /
   ```

   ### Next steps

   1. Review the disk growth.
   2. Extend the volume if needed.
   ````

   Créalo con `nano notes.md`, pega el contenido y luego guarda y sal (`Ctrl-o`, Enter, `Ctrl-x`).

2. Conviértelo con `-s`:

   ```bash
   pandoc -s notes.md -o plain.html
   ```

   Salida de ejemplo:

   ```text
   [WARNING] This document format requires a nonempty <title> element.
     Defaulting to 'notes' as the title.
     To specify a title, use 'title' in metadata or --metadata title="...".
   ```

   El archivo se crea, pero pandoc no tenía título, así que usó el nombre del archivo. La advertencia no es grave aquí; el siguiente paso establece un título real.

3. Establece el título con `--metadata`:

   ```bash
   pandoc -s --metadata title="Monthly Report" notes.md -o titled.html

   grep -o '<title>[^<]*</title>' titled.html
   ```

   Salida de ejemplo:

   ```text
   <title>Monthly Report</title>
   ```

   La advertencia desaparece y el título de la página coincide con tu texto.

4. Escribe el título dentro del archivo. Pon un bloque YAML al principio del archivo Markdown, entre dos líneas de tres guiones. Los metadatos escritos así viajan con el archivo:

   ```markdown
   ---
   title: Monthly Report
   author: jdoe
   date: 2026-11-28
   ---

   # Summary

   Text here.
   ```

   Conviértelo igual, sin la opción `--metadata`:

   ```bash
   pandoc -s yaml.md -o yaml.html

   grep -o '<title>[^<]*</title>' yaml.html

   grep -o '<meta name="author"[^>]*>' yaml.html
   ```

   Salida de ejemplo:

   ```text
   <title>Monthly Report</title>
   <meta name="author" content="jdoe" />
   ```

### Agregar un índice

5. Agrega `--toc` para crear un índice a partir de los encabezados:

   ```bash
   pandoc -s --toc --metadata title="Monthly Report" notes.md -o toc.html

   grep -c 'id="TOC"' toc.html
   ```

   Salida de ejemplo:

   ```text
   1
   ```

   El `1` indica que se escribió un bloque de índice en la página. Abre `toc.html` en un navegador para verlo al principio de la página. Agrega `--toc-depth=2` para limitar el índice a los dos primeros niveles de encabezado (`#` y `##`).

### Convertir a Word

6. Escribe un archivo `.docx`. No necesitas `-s` aquí, porque los archivos de Word ya son documentos completos:

   ```bash
   pandoc notes.md -o notes.docx

   ls -l notes.docx
   ```

   Salida de ejemplo:

   ```text
   -rw-r--r-- 1 jdoe jdoe 10344 Nov 29 03:53 notes.docx
   ```

   Los archivos de Word son archivos comprimidos en formato zip. Ábrelo en Word, LibreOffice o Google Docs para revisar los encabezados, las listas y el bloque de código.

## Verificación

Confirma que el HTML tiene el charset, el título y el índice, y que se escribió el archivo de Word:

```bash
grep -o '<meta charset[^>]*>' titled.html

grep -o '<title>[^<]*</title>' titled.html

grep -c 'id="TOC"' toc.html

ls -l notes.docx
```

Salida de ejemplo:

```text
<meta charset="utf-8" />
<title>Monthly Report</title>
1
-rw-r--r-- 1 jdoe jdoe 10344 Nov 29 03:53 notes.docx
```

La línea de `charset` indica a los navegadores que lean la página como UTF-8, así que caracteres como `º` se muestran correctamente.

## Solución de problemas

### La advertencia sobre el título que falta

Síntoma: `[WARNING] This document format requires a nonempty <title> element.`

Causa: se escribió un archivo HTML independiente sin título. Solución: agrega `--metadata title="..."` o un bloque YAML con `title:` (pasos 3 y 4).

### Falla la salida a PDF

Síntoma: pandoc se detiene con un mensaje como este y código de salida 47:

```text
pdflatex not found. Please select a different --pdf-engine or install pdflatex -- see also /usr/share/doc/pandoc/README.Debian
```

Causa: pandoc escribe PDF generando primero código fuente de LaTeX y luego llamando a un motor de LaTeX (`pdflatex` de forma predeterminada). El motor no está instalado. Solución: instala un motor de LaTeX o elige otro con `--pdf-engine`. La instalación de un motor de LaTeX no se cubre en este artículo, y el paso de PDF no se completó aquí.

## Advertencias

- **Markdown tiene dialectos.** Las tablas, las notas al pie y las listas de tareas difieren entre variantes de Markdown. pandoc admite muchas de ellas, pero la salida puede diferir de lo que muestran GitHub u otro visor. Revisa el resultado en el formato que usarán tus lectores.
- **Las imágenes deben ser accesibles.** pandoc incrusta o enlaza las imágenes por la ruta escrita en el Markdown. Una ruta relativa debe ser correcta desde la carpeta donde ejecutas el comando.
- **El HTML incluido pasa sin cambios.** El HTML escrito dentro de Markdown se copia tal cual a la salida. No conviertas Markdown no confiable y publiques el resultado sin leerlo antes.
- **Los cambios de versión importan.** Las opciones y el texto de las advertencias cambian entre versiones de pandoc. Este artículo se probó con la 3.1.3; revisa `pandoc --version` antes de copiar los ejemplos.

## Referencias

- Página de manual de pandoc (todas las opciones usadas arriba, incluidas `--standalone`, `--toc`, `--metadata` y `--pdf-engine`): https://manpages.ubuntu.com/manpages/noble/en/man1/pandoc.1.html

[Return to main page]({{site.baseurl}}/)
