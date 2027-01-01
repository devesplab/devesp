---

layout: default
title: tokei
permalink: /tokei-shell/
parent: MacOS
# grand_parent: Linux
has_children: false
has_toc: false
nav_order: 10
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

## Contar líneas de código por lenguaje con tokei

<!-- Thu 2026Dec10 15:35:00 PST  
Tags ......: tokei, loc, nloc, code-metrics, cli, macos, ubuntu, cargo, howto  
Aplica a : tokei 14.0.0 en macOS (Homebrew) y tokei 12.1.2 en Ubuntu 24.04 (compilado con cargo); los comandos se probaron en estas dos versiones   -->

Tokei es una herramienta de línea de comandos, rápida, que cuenta las líneas de código de un proyecto y las separa por lenguaje de programación. Este artículo explica cómo instalarla en macOS y en Ubuntu, cómo leer su salida y cómo filtrar, ordenar, excluir y exportar los resultados.

## Requisitos previos

- macOS con [Homebrew](https://github.com/Homebrew/brew), o Ubuntu 24.04 con `sudo` y `apt`.
- En Ubuntu: acceso HTTPS saliente para que `cargo` descargue los paquetes (crates).
- Un proyecto de código para analizar (cualquier carpeta con fuentes).

## Contexto

Para cada lenguaje, tokei informa cinco columnas:

- **Files:** número de archivos fuente.
- **Lines:** total de líneas (código, comentarios y líneas en blanco).
- **Code:** líneas de código fuente sin comentarios (NCSL / NLOC).
- **Comments:** líneas de comentarios.
- **Blanks:** líneas en blanco.

Tokei entiende los lenguajes embebidos (por ejemplo CSS dentro de HTML, o Python dentro de un bloque de Markdown) y los informa como filas de sub-lenguaje.

### Cómo leer la salida

Con un proyecto pequeño (Java, Python, un HTML con CSS y un README con un bloque de Python), `tokei .` en macOS con tokei 14.0.0 imprimió:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Language              Files        Lines         Code     Comments       Blanks
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Java                      2            9            6            2            1
 Python                    2            6            4            1            1
─────────────────────────────────────────────────────────────────────────────────
 HTML                      1            5            5            0            0
 |- CSS                    1            1            1            0            0
 (Total)                                6            6            0            0
─────────────────────────────────────────────────────────────────────────────────
 Markdown                  1            6            0            4            2
 |- Python                 1            1            1            0            0
 (Total)                                7            1            4            2
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Total                     6           28           17            7            4
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

- Las filas con prefijo `|-` son **sub-lenguajes embebidos** (aquí, CSS dentro de HTML y Python dentro de Markdown).
- Las filas `(Total)` suman el lenguaje padre y todos sus sub-lenguajes embebidos.
- La fila final `Total` es el gran total de todos los lenguajes.

### Archivos que tokei no cuenta

Tokei respeta los archivos `.gitignore` e `.ignore`, y también un archivo `.tokeignore` con la misma sintaxis. En la prueba, un `.tokeignore` con la línea `target` hizo que `tokei .` contara un archivo Python menos (2 pasó a 1). Los archivos ocultos no se cuentan salvo que uses `--hidden`, y `--no-ignore` hace que tokei no respete `.gitignore`, `.ignore` ni `.tokeignore`.

### Dos versiones, dos presentaciones

El artículo usa dos versiones de tokei. Cambia la forma de la salida, y en algunos casos el resultado:

```text
┌───────────────────────────────┬───────────────────────────────────────┬───────────────────────────────────────────┐
│ Aspecto                       │ tokei 12.1.2 (Ubuntu, cargo)          │ tokei 14.0.0 (macOS, Homebrew)            │
╞═══════════════════════════════╪═══════════════════════════════════════╪═══════════════════════════════════════════╡
│ Líneas separadoras            │ === y ---                             │ ━━━ y ───                                 │
├───────────────────────────────┼───────────────────────────────────────┼───────────────────────────────────────────┤
│ -C                            │ Acepta la opción (compacta)           │ --compact: no imprime lenguajes embebidos │
├───────────────────────────────┼───────────────────────────────────────┼───────────────────────────────────────────┤
│ -r, --streaming               │ No existen                            │ Existen                                   │
├───────────────────────────────┼───────────────────────────────────────┼───────────────────────────────────────────┤
│ Total con lenguajes embebidos │ 26 líneas, 15 de código               │ 28 líneas, 17 de código                   │
├───────────────────────────────┼───────────────────────────────────────┼───────────────────────────────────────────┤
│ Formatos de salida            │ json (los demás requieren recompilar) │ json, yaml, cbor                          │
└───────────────────────────────┴───────────────────────────────────────┴───────────────────────────────────────────┘
```

El mismo proyecto de prueba dio un total de 26 líneas con tokei 12.1.2 y de 28 con tokei 14.0.0. La diferencia son las líneas de los lenguajes embebidos, que la versión 14 incluye en el total. Si comparas números entre máquinas, usa la misma versión.

## Procedimiento

### Instalar en macOS

```bash
brew install tokei

tokei --version
```

Salida de ejemplo:

```text
tokei 14.0.0 compiled with serialization support: json, cbor, yaml
```

### Instalar en Ubuntu 24.04

En el momento de la prueba, **la descarga del binario precompilado ya no funciona**. El comando que se documentaba antes (`curl ... releases/latest/download/tokei-x86_64-unknown-linux-gnu.tar.gz`) respondió `404 Not Found`, igual que la variante `aarch64`, y las versiones publicadas (v13.0.0, v14.0.0 y v15.0.0) no traen binarios adjuntos. En Ubuntu 24.04 tampoco hay un paquete `tokei` en `apt`. La vía que funcionó es compilar con `cargo`:

```bash
sudo apt install -y cargo

cargo install tokei --version 12.1.2 --locked
```

Salida de ejemplo (las últimas líneas):

```text
  Installing /root/.cargo/bin/tokei
   Installed package `tokei v12.1.2` (executable `tokei`)
warning: be sure to add `/root/.cargo/bin` to your PATH to be able to run the installed binaries
```

El binario queda en `~/.cargo/bin/tokei`. Agrega `~/.cargo/bin` al `PATH`:

```bash
export PATH="$PATH:$HOME/.cargo/bin"

tokei --version
```

Salida de ejemplo:

```text
tokei 12.1.2 compiled with serialization support: json
```

Sin `--version 12.1.2`, `cargo install tokei` intenta compilar la última versión, y el `cargo` 1.75 de Ubuntu 24.04 la rechaza:

```text
  The package requires the Cargo feature called `edition2024`, but that feature is not stabilized in this version of Cargo (1.75.0).
```

Para la última versión de tokei hace falta un `cargo` más reciente (por ejemplo, el que instala `rustup`). Este caso no se probó.

Esa instalación solo trae el formato JSON. Para YAML y CBOR hay que recompilar con las características (`features`):

```bash
cargo install tokei --version 12.1.2 --locked --features all
```

Ese último comando no se probó: lo que sí se vio es el mensaje de tokei sin esas características, que se muestra más abajo.

### Uso básico

```bash
# Analyze current directory
tokei .

# Analyze a specific directory or cloned repo
tokei /path/to/project

# Analyze a cloned repo
git clone https://github.com/<org>/<repo>.git

tokei <repo>
```

Se pueden pasar varias carpetas a la vez:

```bash
tokei ./foo ./bar ./baz
```

### Opciones comunes

```text
┌───────────────┬─────────────────────────────────────────────────────────────────┬───────────────────────────────┐
│ Opción        │ Descripción                                                     │ Ejemplo                       │
╞═══════════════╪═════════════════════════════════════════════════════════════════╪═══════════════════════════════╡
│ -t <langs>    │ Filtra la salida a lenguajes específicos (separados por coma)   │ tokei . -t Java,Kotlin        │
├───────────────┼─────────────────────────────────────────────────────────────────┼───────────────────────────────┤
│ -e <pattern>  │ Excluye archivos o directorios que coincidan con el patrón      │ tokei . -e "*.generated.java" │
├───────────────┼─────────────────────────────────────────────────────────────────┼───────────────────────────────┤
│ -s <field>    │ Ordena por: files, lines, blanks, code, comments                │ tokei . -s code               │
├───────────────┼─────────────────────────────────────────────────────────────────┼───────────────────────────────┤
│ -r <field>    │ Orden inverso por la misma lista de columnas (solo en 14.x)     │ tokei . -r code               │
├───────────────┼─────────────────────────────────────────────────────────────────┼───────────────────────────────┤
│ -o <format>   │ Formato de salida: json, yaml, cbor (según cómo se compiló)     │ tokei . -o json               │
├───────────────┼─────────────────────────────────────────────────────────────────┼───────────────────────────────┤
│ -i <file>     │ Lee los resultados de una ejecución anterior (ruta o stdin)     │ tokei -i report.json          │
├───────────────┼─────────────────────────────────────────────────────────────────┼───────────────────────────────┤
│ -f, --files   │ Muestra el desglose por archivo además del resumen por lenguaje │ tokei . --files               │
├───────────────┼─────────────────────────────────────────────────────────────────┼───────────────────────────────┤
│ -C, --compact │ No imprime las estadísticas de los lenguajes embebidos          │ tokei . -C                    │
├───────────────┼─────────────────────────────────────────────────────────────────┼───────────────────────────────┤
│ -n <style>    │ Formato de los números: plain, commas, dots, underscores        │ tokei . -n commas             │
├───────────────┼─────────────────────────────────────────────────────────────────┼───────────────────────────────┤
│ --hidden      │ Cuenta también los archivos ocultos                             │ tokei . --hidden              │
├───────────────┼─────────────────────────────────────────────────────────────────┼───────────────────────────────┤
│ --no-ignore   │ No respeta .gitignore, .ignore ni .tokeignore                   │ tokei . --no-ignore           │
└───────────────┴─────────────────────────────────────────────────────────────────┴───────────────────────────────┘
```

### Ejemplos

Filtrar por lenguaje y ordenar por líneas de código. Con el proyecto de prueba en macOS (tokei 14.0.0):

```bash
tokei . -t Java,Kotlin -s code
```

Salida de ejemplo:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Language              Files        Lines         Code     Comments       Blanks
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Java                      2            9            6            2            1
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Total                     2            9            6            2            1
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Detalle por archivo de un lenguaje:

```bash
tokei . -t Python --files
```

Salida de ejemplo:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Language              Files        Lines         Code     Comments       Blanks
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Python                    2            6            4            1            1
─────────────────────────────────────────────────────────────────────────────────
 ./target/gen.py                        1            1            0            0
 ./tool.py                              5            3            1            1
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Total                     2            6            4            1            1
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Excluir directorios de compilación, código generado y pruebas. `-e` acepta patrones y puede repetirse; **entrecomilla los patrones con comodines** para que el shell no los expanda antes de que lleguen a tokei:

```bash
tokei . -e target -e "*.md" -e src/test
```

Salida de ejemplo:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Language              Files        Lines         Code     Comments       Blanks
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Java                      1            8            5            2            1
 Python                    1            5            3            1            1
─────────────────────────────────────────────────────────────────────────────────
 HTML                      1            5            5            0            0
 |- CSS                    1            1            1            0            0
 (Total)                                6            6            0            0
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Total                     3           19           14            3            2
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Modo compacto (`-C`, sin las filas de lenguajes embebidos), ordenado por código. No quita el color: la opción se llama `--compact`.

```bash
tokei . -C -s code
```

Salida de ejemplo:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Language              Files        Lines         Code     Comments       Blanks
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Java                      2            9            6            2            1
 HTML                      1            5            5            0            0
 Python                    2            6            4            1            1
 Markdown                  1            6            0            4            2
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Total                     6           28           17            7            4
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

La ayuda de tokei (14.0.0 y 12.1.2) no lista ninguna opción para desactivar el color. Las salidas guardadas en un archivo para este artículo no contenían códigos de color.

### Exportar los resultados y volver a leerlos

Con `--output` (`-o`) tokei exporta en un formato legible por otros programas, y con `--input` (`-i`) lee una exportación anterior. Se puede pasar una ruta de archivo, o `stdin`:

```bash
tokei . -o json > loc_report.json

tokei --input loc_report.json

tokei . -o json | tokei --input stdin
```

Los tres comandos imprimieron la tabla normal con tokei 14.0.0. El JSON tiene una clave por lenguaje y una clave `Total`:

```bash
tokei . -o json | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d.keys())); print(d['Java']['code'])"
```

Salida de ejemplo:

```text
['HTML', 'Java', 'Markdown', 'Python', 'Total']
6
```

Los formatos disponibles dependen de cómo se compiló tokei. Con la instalación de `cargo` de Ubuntu (solo JSON), `-o yaml` y `-i` con un archivo JSON fallan con un mensaje que indica cómo recompilar:

```text
Error:
This version of tokei was compiled without any 'yaml' serialization support, to enable serialization, reinstall tokei with the features flag.

    cargo install tokei --features yaml

If you want to enable all supported serialization formats, you can use the 'all' feature.

    cargo install tokei --features all
```

Los formatos son `json`, `yaml` y `cbor`. En macOS (tokei 14.0.0, con los tres) `-o yaml` imprimió, por ejemplo, un bloque por lenguaje que empieza con:

```text
HTML:
  blanks: 0
  code: 5
```

### Ejemplos con proyectos reales en macOS

Los dos ejemplos siguientes vienen de ejecuciones reales de tokei 14.0.0 en macOS sobre proyectos distintos. No se volvieron a ejecutar al reestructurar este artículo.

Analizar el directorio actual de un proyecto en Go:

```bash
/opt/homebrew/bin/tokei .
```

Salida de ejemplo:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Language              Files        Lines         Code     Comments       Blanks
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Dockerfile                1          100           71            2           27
 Go                       18         1330         1063           41          226
 Makefile                  1           11            9            0            2
 Markdown                  3           12            0            8            4
 YAML                      2          535          516           12            7
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Total                    25         1988         1659           63          266
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Clonar un repositorio y analizarlo:

```bash
git clone https://github.com/<org>/my-app.git

/opt/homebrew/bin/tokei my-app
```

Salida de ejemplo:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Language              Files        Lines         Code     Comments       Blanks
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Dockerfile                1          145          101           21           23
 Python                   10         2629         2156          136          337
 Plain Text                1           13            0           13            0
 YAML                      1          181          149           11           21
─────────────────────────────────────────────────────────────────────────────────
 HTML                      1         1055         1024            4           27
 |- CSS                    1          811          693            0          118
 (Total)                             1866         1717            4          145
─────────────────────────────────────────────────────────────────────────────────
 Markdown                  1          329            0          227          102
 |- BASH                   1           11            8            2            1
 |- JSON                   1           12           12            0            0
 |- Python                 1            4            4            0            0
 (Total)                              356           24          229          103
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Total                    15         5190         4147          414          629
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### Referencia completa de opciones

La ayuda de tokei 14.0.0 (`tokei --help`):

```text
Usage: tokei [OPTIONS] [input]...

Arguments:
  [input]...  The path(s) to the file or directory to be counted. (default current directory)

Options:
  -c, --columns <columns>              Sets a strict column width of the output, only available for
                                       terminal output.
  -e, --exclude <exclude>              Ignore all files & directories matching the pattern.
  -f, --files                          Will print out statistics on individual files.
  -i, --input <file_input>             Gives statistics from a previous tokei run. Can be given a
                                       file path, or "stdin" to read from stdin.
      --hidden                         Count hidden files.
  -l, --languages                      Prints out supported languages and their extensions.
      --no-ignore                      Don't respect ignore files (.gitignore, .ignore, etc.). This
                                       implies --no-ignore-parent, --no-ignore-dot, and
                                       --no-ignore-vcs.
      --no-ignore-parent               Don't respect ignore files (.gitignore, .ignore, etc.) in
                                       parent directories.
      --no-ignore-dot                  Don't respect .ignore and .tokeignore files, including those
                                       in parent directories.
      --no-ignore-vcs                  Don't respect VCS ignore files (.gitignore, .hgignore, etc.)
                                       including those in parent directories.
  -o, --output <output>                Outputs Tokei in a specific format. Compile with additional
                                       features for more format support.
      --streaming <streaming>          prints the (language, path, lines, blanks, code, comments)
                                       records as simple lines or as Json for batch processing
                                       [possible values: simple, json]
  -s, --sort <sort>                    Sort languages based on column [possible values: files,
                                       lines, blanks, code, comments]
  -r, --rsort <rsort>                  Reverse sort languages based on column [possible values:
                                       files, lines, blanks, code, comments]
  -t, --types <types>                  Filters output by language type, separated by a comma. i.e.
                                       -t=Rust,Markdown
  -C, --compact                        Do not print statistics about embedded languages.
  -n, --num-format <num_format_style>  Format of printed numbers, i.e., plain (1234, default),
                                       commas (1,234), dots (1.234), or underscores (1_234). Cannot
                                       be used with --output. [possible values: commas, dots, plain,
                                       underscores]
  -v, --verbose...                     Set log output level:
                                                               1: to show unknown file extensions,
                                                               2: reserved for future debugging,
                                                               3: enable file level trace. Not
                                                               recommended on multiple files
  -h, --help                           Print help
  -V, --version                        Print version
```

## Verificación

Comprueba la instalación y que cuenta lo esperado:

```bash
tokei --version

tokei . -t Python
```

La primera línea debe mostrar la versión y los formatos de serialización incluidos. El segundo comando debe imprimir una sola fila de lenguaje (Python) con el número de archivos que esperas. Si el total te parece bajo, revisa si un `.gitignore`, `.ignore` o `.tokeignore` está excluyendo carpetas, y prueba con `--no-ignore`.

## Advertencias

- **La descarga del binario ya no funciona.** El enlace `releases/latest/download/tokei-<platform>.tar.gz` devolvió 404 y las versiones recientes no traen binarios. Instala con Homebrew o con `cargo`.
- **`cargo` de Ubuntu 24.04 es antiguo.** Con la última versión de tokei falla por `edition2024`. Fija una versión anterior con `--version 12.1.2 --locked`, o usa un `cargo` más reciente.
- **`-C` es `--compact`, no "sin color".** Se verificó en 14.0.0 y 12.1.2: quita las filas de lenguajes embebidos, pero no el color.
- **Los totales dependen de la versión.** Con lenguajes embebidos, tokei 12.1.2 y 14.0.0 dan totales distintos sobre los mismos archivos.
- **Los formatos de salida dependen de la compilación.** Una instalación sin `yaml` o `cbor` falla al usar esos formatos, y también falla `--input` con un archivo en ese formato.
- **Los archivos ignorados no se cuentan.** Si tu `.gitignore` incluye `target/` o `node_modules/`, tokei no los cuenta; usa `--no-ignore` para contarlos. La prueba de `--files -t Python` mostró `./target/gen.py` porque la carpeta de prueba no tenía `.gitignore`.
- **Entrecomilla los patrones de `-e`.** Sin comillas, el shell expande `*.java` antes de que tokei lo reciba, y el resultado depende de la carpeta donde estés.
- **"Líneas de código" no es esfuerzo ni calidad.** Sirve para comparar tamaños y para estimar el alcance de un análisis, no para medir productividad.

## Referencias

- Proyecto tokei, repositorio y documentación: https://github.com/XAMPPRocky/tokei

## Historial de revisiones

- Sin fecha -- borrador original (el documento no traía fecha)
- 2026Dec10 -- reestructurado al formato actual de artículos. Probado en macOS (tokei 14.0.0) y en Ubuntu 24.04 (tokei 12.1.2 compilado con cargo). Corregidos: la instalación en Ubuntu (el binario precompilado ya no existe), la descripción de `-C`, los patrones de exclusión sin comillas y el nombre de un repositorio de ejemplo

[Return to main page]({{site.baseurl}}/)
