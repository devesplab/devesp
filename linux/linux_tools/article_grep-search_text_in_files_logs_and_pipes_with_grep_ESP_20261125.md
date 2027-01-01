---

layout: default
title: grep
permalink: /grep-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 5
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

## Busca texto en archivos, logs y pipes con grep

<!-- Wed 2026Nov25 21:48:18 PS
Tags ......: grep, search, regex, bash, devops, logs, cli  
Aplica a   : GNU grep 3.11 (Linux); diferencias para BSD grep (macOS)   -->

Aprende cómo grep encuentra líneas de texto, busca con palabras y expresiones regulares, muestra contexto, busca en carpetas completas, usa el estado de salida de grep en un script Bash "hola mundo" y aplica grep a tareas cotidianas de DevOps como el análisis de logs, la revisión de configuración y la búsqueda de procesos.

Gran parte del trabajo de DevOps consiste en buscar algo: el error en un log de 50,000 líneas, el archivo que todavía contiene un nombre de host antiguo, el proceso que consume la memoria, el ajuste que no debe ser `true` en producción. **grep** ("global regular expression print", imprimir con expresión regular global) hace este trabajo. Le das un patrón y algo de texto, e imprime cada línea que coincide.

grep es pequeño, está instalado en todas partes y es rápido. Dos características lo hacen más que una herramienta de búsqueda: trabaja sobre la salida de cualquier otro comando mediante un pipe, y su **estado de salida** le dice a un script si encontró algo. Este artículo enseña ambas cosas, paso a paso, y termina con un script "hola mundo" y las recetas que usarás cada semana.

## Requisitos previos

- Una terminal Linux o macOS. Los ejemplos se ejecutaron con GNU grep 3.11 en Ubuntu 24.04. macOS incluye BSD grep, que difiere en algunos puntos; una tabla comparativa cerca del final los enumera. Comprueba qué grep tienes:

  ```bash
  grep --version | head -1
  ```

  Salida de ejemplo (GNU grep, Linux):

  ```text
  grep (GNU grep) 3.11
  ```

  Salida de ejemplo (BSD grep, macOS):

  ```text
  grep (BSD grep, GNU compatible) 2.6.0-FreeBSD
  ```
- Algunos archivos de ejemplo pequeños para practicar. Ejecuta esto una vez en una carpeta de práctica vacía:

  ```bash
  mkdir -p ~/greplab/src ~/greplab/conf.d ~/greplab/bin && cd ~/greplab

  cat > app.log <<'EOF'
  2026-11-26 10:00:01 INFO  service started on port 8080
  2026-11-26 10:00:05 ERROR db timeout after 30s host=198.51.100.7
  2026-11-26 10:00:09 WARN  slow query 2300ms
  2026-11-26 10:01:00 INFO  retry 1 of 3
  2026-11-26 10:01:09 ERROR db timeout after 30s host=198.51.100.7
  2026-11-26 10:01:30 ERROR disk full on /var/data
  2026-11-26 10:02:00 INFO  recovered
  2026-11-26 10:02:15 error lowercase example
  EOF

  cat > app.conf <<'EOF'
  # app settings
  port=8080
  debug=true
  #timeout=30
  db_host=localhost

  log_level=info
  EOF
  
  cat > src/main.sh <<'EOF'
  #!/bin/bash
  # TODO: add retries
  echo "start"
  EOF
  
  cat > src/util.py <<'EOF'
  # FIXME: handle empty input
  def add(a, b):
      return a + b
  EOF
  
  cat > src/notes.txt <<'EOF'
  Remember to rotate the keys.
  TODO write the runbook
  EOF
  
  printf 'env=dev\nname=alpha\n' > conf.d/a.conf

  printf 'env=prod\nname=beta\n' > conf.d/b.conf

  printf 'port=80\ndebug=false\n' > good.conf
  ```

## Contexto

### Cómo funciona grep

grep hace las mismas pocas cosas con cada línea de la entrada, desde la primera línea hasta la última:

```text
┌────────────────────────────────────────────────────────────────────────┐
│ (1) leer una línea                                                     │
│ de un archivo, o de la salida de otro comando                          │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│ (2) comprobar la línea con tu patrón                                   │
│ una palabra simple, o una expresión regular                            │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│ (3) ¿coincide? entonces imprimir la línea                              │
│ con -v la regla se invierte: imprime las líneas que NO coinciden       │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│ (4) ¿más líneas?                                                       │
│ sí: volver a (1)   no: terminar y fijar el estado de salida (0, 1 o 2) │
└────────────────────────────────────────────────────────────────────────┘
```

De este esquema se desprenden dos cosas:

- grep trabaja sobre **líneas completas**. Imprime la línea, no solo la palabra, a menos que se lo pidas con `-o`.
- grep **nunca cambia** la entrada. Solo lee e imprime. (Para cambiar texto, usa `sed`.)

### La forma de un comando grep

La mayoría de las veces escribes `grep [options] 'pattern' [file ...]`. Sin archivo, grep lee la entrada estándar, que es como funciona al final de un pipe. Pon el patrón entre **comillas simples** para que el shell no cambie `$`, `*` o `|` antes de que grep los vea.

Las opciones que más usarás:

```text
┌───────────────────────────┬──────────────────────────────────────────────────────────────────────────────┐
│ Opción                    │ Significado                                                                  │
╞═══════════════════════════╪══════════════════════════════════════════════════════════════════════════════╡
│ -i                        │ ignora mayúsculas y minúsculas                                               │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -v                        │ invierte: muestra las líneas que NO coinciden                                │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -n                        │ muestra el número de línea                                                   │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -c                        │ cuenta las líneas que coinciden en lugar de imprimirlas                      │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -w / -x                   │ coincide con palabras completas / coincide con la línea completa             │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -o                        │ imprime solo la parte de cada línea que coincide                             │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -E / -F                   │ expresiones regulares extendidas / texto fijo (sin regex)                    │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -e PATTERN                │ agrega un patrón; úsala varias veces para un OR                              │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -f FILE                   │ lee los patrones desde un archivo, uno por línea                             │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -A N / -B N / -C N        │ muestra N líneas Después / Antes / alrededor (Contexto) de cada coincidencia │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -m N                      │ se detiene tras N líneas coincidentes                                        │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -r                        │ busca en una carpeta y en todo lo que hay debajo                             │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -l / -L                   │ lista solo los nombres de archivos con / sin coincidencia                    │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -h / -H                   │ oculta / muestra el nombre del archivo en la salida                          │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -q                        │ silencioso: no imprime nada, solo fija el estado de salida                   │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ -s                        │ silencioso: oculta los errores 'No such file'                                │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ --include / --exclude-dir │ limita una búsqueda con -r a algunos archivos / omite algunas carpetas       │
├───────────────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ --line-buffered           │ imprime cada coincidencia de inmediato; necesario en un pipe desde tail -f   │
└───────────────────────────┴──────────────────────────────────────────────────────────────────────────────┘
```

### Patrones: texto simple y expresiones regulares

Un patrón puede ser texto simple (`ERROR`) o una **expresión regular**, un pequeño lenguaje que describe texto. Estas son las piezas que debes aprender primero:

```text
┌───────────────────┬───────────────────────────────────────────────────────┬───────────────────────────┐
│ Patrón            │ Coincide con                                          │ Ejemplo                   │
╞═══════════════════╪═══════════════════════════════════════════════════════╪═══════════════════════════╡
│ abc               │ el texto abc                                          │ grep 'abc' f              │
├───────────────────┼───────────────────────────────────────────────────────┼───────────────────────────┤
│ .                 │ cualquier carácter                                    │ grep 'a.c' f   (abc, a-c) │
├───────────────────┼───────────────────────────────────────────────────────┼───────────────────────────┤
│ ^                 │ el inicio de la línea                                 │ grep '^#' f               │
├───────────────────┼───────────────────────────────────────────────────────┼───────────────────────────┤
│ $                 │ el final de la línea                                  │ grep 'ms$' f              │
├───────────────────┼───────────────────────────────────────────────────────┼───────────────────────────┤
│ [abc]             │ uno de los caracteres a, b o c                        │ grep '[Ee]rror' f         │
├───────────────────┼───────────────────────────────────────────────────────┼───────────────────────────┤
│ [^abc]            │ un carácter que no es a, b ni c                       │ grep '[^0-9]' f           │
├───────────────────┼───────────────────────────────────────────────────────┼───────────────────────────┤
│ [0-9]             │ un dígito (un rango)                                  │ grep '[0-9]' f            │
├───────────────────┼───────────────────────────────────────────────────────┼───────────────────────────┤
│ *                 │ cero o más del elemento anterior                      │ grep 'ab*c' f             │
├───────────────────┼───────────────────────────────────────────────────────┼───────────────────────────┤
│ +  ?  |  ( )  {n} │ uno o más, opcional, o, grupo, n veces (requieren -E) │ grep -E 'ERROR|WARN' f    │
└───────────────────┴───────────────────────────────────────────────────────┴───────────────────────────┘
```

La sintaxis por defecto se llama **básica** (BRE). La opción `-E` cambia a la sintaxis **extendida** (ERE), donde `+ ? | ( )` funcionan sin barra invertida y son mucho más fáciles de leer. Usa `-E` siempre que necesites algo más que `.` `*` `^` `$` y `[ ]`.

### El estado de salida

Cuando grep termina deja un número, el **estado de salida**. Los scripts de shell, las sentencias `if` y los pipelines de CI lo leen, así que importa tanto como el texto impreso:

```text
┌────────┬───────────────────────────────────────────────────────┬────────────────────────────────────────────┐
│ Estado │ Significado                                           │ Qué debe hacer un script                   │
╞════════╪═══════════════════════════════════════════════════════╪════════════════════════════════════════════╡
│ 0      │ al menos una línea coincidió                          │ la condición es verdadera: continúa        │
├────────┼───────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ 1      │ ninguna línea coincidió                               │ no es un error: solo 'no se encontró nada' │
├────────┼───────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ 2      │ un error real (archivo incorrecto, patrón incorrecto) │ detente e informa; no lo ocultes           │
└────────┴───────────────────────────────────────────────────────┴────────────────────────────────────────────┘
```

La sorpresa para los principiantes es el estado 1: "no encontrar nada" cuenta como un fallo para el shell. El script "hola mundo" de más abajo muestra cómo manejarlo.

## Procedimiento

### Buscar texto

1. Encuentra una palabra. grep imprime cada línea que la contiene:

   ```bash
   grep ERROR app.log
   ```

   Salida de ejemplo:

   ```text
   2026-11-26 10:00:05 ERROR db timeout after 30s host=198.51.100.7
   2026-11-26 10:01:09 ERROR db timeout after 30s host=198.51.100.7
   2026-11-26 10:01:30 ERROR disk full on /var/data
   ```

   La búsqueda distingue mayúsculas de minúsculas: la última línea de `app.log` dice `error` en minúsculas y no se imprimió.

2. Ignora mayúsculas con `-i`, muestra los números de línea con `-n`, o cuenta las coincidencias con `-c`:

   ```bash
   grep -i error app.log

   grep -n ERROR app.log

   grep -c ERROR app.log
   ```

   Salida de ejemplo:

   ```text
   2026-11-26 10:00:05 ERROR db timeout after 30s host=198.51.100.7
   2026-11-26 10:01:09 ERROR db timeout after 30s host=198.51.100.7
   2026-11-26 10:01:30 ERROR disk full on /var/data
   2026-11-26 10:02:15 error lowercase example
   2:2026-11-26 10:00:05 ERROR db timeout after 30s host=198.51.100.7
   5:2026-11-26 10:01:09 ERROR db timeout after 30s host=198.51.100.7
   6:2026-11-26 10:01:30 ERROR disk full on /var/data
   3
   ```

   El primer comando imprimió 4 líneas, el segundo 3 líneas con sus números (`2:`, `5:`, `6:`), el tercero solo el número 3.

   **Encuentra dónde está una coincidencia con `-n`.** El número delante de cada línea es la línea del archivo donde grep encontró la coincidencia. Busca un mensaje específico:

   ```bash
   grep -n 'disk full' app.log
   ```

   Salida de ejemplo:

   ```text
   6:2026-11-26 10:01:30 ERROR disk full on /var/data
   ```

   La coincidencia está en la **línea 6** de `app.log`. grep pone dos puntos entre el número y el texto; con varios archivos también agrega primero el nombre del archivo:

   ```text
   ┌───────────────────┬────────────────────────────┬──────────────────────────────────────────────┐
   │ Comando           │ Forma de la salida         │ Cómo leerla                                  │
   ╞═══════════════════╪════════════════════════════╪══════════════════════════════════════════════╡
   │ grep -n word file │ 6:2026-11-26 ... disk full │ número de línea, dos puntos, la línea        │
   ├───────────────────┼────────────────────────────┼──────────────────────────────────────────────┤
   │ grep -rn word dir │ src/main.sh:2:# TODO ...   │ nombre de archivo, número de línea, la línea │
   └───────────────────┴────────────────────────────┴──────────────────────────────────────────────┘
   ```

   Usa el número para ir directo a ese lugar. `sed -n '5,7p'` imprime las líneas 5 a 7, que son la coincidencia con una línea antes y una después:

   ```bash
   sed -n '5,7p' app.log
   ```

   Salida de ejemplo:

   ```text
   2026-11-26 10:01:09 ERROR db timeout after 30s host=198.51.100.7
   2026-11-26 10:01:30 ERROR disk full on /var/data
   2026-11-26 10:02:00 INFO  recovered
   ```

   Para obtener solo el número, para usarlo en un script, quita el texto con `cut -d: -f1` (toma el primer campo, usando `:` como separador):

   ```bash
   grep -n 'disk full' app.log | cut -d: -f1
   ```

   Salida de ejemplo:

   ```text
   6
   ```

   En un editor, el mismo número es el lugar al que saltas: en `vim` ejecuta `vim +6 app.log`, y en VS Code presiona `Ctrl-g` y escribe 6 (estos dos comandos del editor no se ejecutaron aquí).

3. Quita líneas con `-v` (invertir). Esto elimina los comentarios y las líneas en blanco de un archivo de configuración, que es una primera mirada habitual a una configuración:

   ```bash
   grep -Ev '^(#|$)' app.conf
   ```

   Salida de ejemplo:

   ```text
   port=8080
   debug=true
   db_host=localhost
   log_level=info
   ```

   `^#` es "una línea que empieza con `#`", `^$` es "una línea que empieza y termina a la vez", es decir, una línea vacía. El `|` significa "o".

4. Haz coincidir palabras completas con `-w`, o líneas completas con `-x`. Sin ellos, una palabra corta coincide dentro de palabras más largas:

   ```bash
   printf 'error\nerrors\nterror\n' | grep error

   printf 'error\nerrors\nterror\n' | grep -w error

   printf 'error\nerrors\nterror\n' | grep -x error
   ```

   Salida de ejemplo:

   ```text
   error
   errors
   terror
   error
   error
   ```

   El primer comando coincidió con las tres líneas, `-w` y `-x` solo con la palabra exacta `error`.

5. Busca texto que tenga caracteres especiales con `-F` (cadena fija). En una expresión regular `.` significa "cualquier carácter", así que `a.b` también coincide con `axb`:

   ```bash
   printf 'a.b\naxb\n' | grep 'a.b'

   printf 'a.b\naxb\n' | grep -F 'a.b'
   ```

   Salida de ejemplo:

   ```text
   a.b
   axb
   a.b
   ```

   Usa `-F` cuando busques un número de versión, un nombre de archivo o un nombre de host escrito por un usuario, cualquier caso en que `.`, `*` o `[` deban tomarse literalmente. `-F` también es más rápido.

### Usar expresiones regulares

6. Ancla un patrón al inicio o al final de la línea con `^` y `$`:

   ```bash
   grep '^2026-11-26 10:02' app.log

   grep -E 'ms$' app.log
   ```

   Salida de ejemplo:

   ```text
   2026-11-26 10:02:00 INFO  recovered
   2026-11-26 10:02:15 error lowercase example
   2026-11-26 10:00:09 WARN  slow query 2300ms
   ```

   El primer comando encontró todo lo registrado en el minuto 10:02, el segundo las líneas que terminan en `ms`.

7. Haz coincidir una de varias palabras (OR) con `-E` y `|`, o con `-e` una vez por palabra:

   ```bash
   grep -E 'ERROR|WARN' app.log

   grep -e ERROR -e WARN app.log | wc -l
   ```

   Salida de ejemplo:

   ```text
   2026-11-26 10:00:05 ERROR db timeout after 30s host=198.51.100.7
   2026-11-26 10:00:09 WARN  slow query 2300ms
   2026-11-26 10:01:09 ERROR db timeout after 30s host=198.51.100.7
   2026-11-26 10:01:30 ERROR disk full on /var/data
   4
   ```

8. Imprime solo la parte que coincidió con `-o`. Esto extrae valores de las líneas, que es el comienzo de la mayoría de los análisis de logs:

   ```bash
   grep -o 'host=[0-9.]*' app.log

   grep -oE '[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+' app.log | sort | uniq -c
   ```

   Salida de ejemplo:

   ```text
   host=198.51.100.7
   host=198.51.100.7
         2 198.51.100.7
   ```

   El primer comando imprimió los dos valores `host=`. El segundo encontró cada dirección IP, y luego `sort | uniq -c` las agrupó y las contó: la misma dirección aparece dos veces.

9. Cuenta cuántas veces aparece cada nivel de log. Es un pipeline de tres comandos pequeños, y la imagen muestra qué hace cada uno con el texto:

   ```text
   ┌──────────────────────────────────────────────────────┐
   │ grep -oE 'INFO|WARN|ERROR' app.log                   │
   │ imprime solo las palabras encontradas, una por línea │
   └───────────────────────────┬──────────────────────────┘
                               │
                               ▼
   ┌──────────────────────────────────────────────────────┐
   │ sort                                                 │
   │ pone las palabras iguales una junto a otra           │
   └───────────────────────────┬──────────────────────────┘
                               │
                               ▼
   ┌──────────────────────────────────────────────────────┐
   │ uniq -c                                              │
   │ cuenta cada grupo de palabras iguales                │
   └──────────────────────────────────────────────────────┘
   ```

   ```bash
   grep -oE 'INFO|WARN|ERROR' app.log | sort | uniq -c
   ```

   Salida de ejemplo:

   ```text
         3 ERROR
         3 INFO
         1 WARN
   ```

   `uniq` solo une las líneas que están una junto a otra, por eso `sort` va primero.

### Mostrar contexto

10. Una línea de error sola muchas veces no basta: quieres saber qué pasó justo antes y después. Usa `-B N` (Before, antes), `-A N` (After, después) o `-C N` (alrededor, Context):

    ```bash
    grep -A1 -B1 'disk full' app.log

    grep -C1 'recovered' app.log
    ```

    Salida de ejemplo:

    ```text
    2026-11-26 10:01:09 ERROR db timeout after 30s host=198.51.100.7
    2026-11-26 10:01:30 ERROR disk full on /var/data
    2026-11-26 10:02:00 INFO  recovered
    2026-11-26 10:01:30 ERROR disk full on /var/data
    2026-11-26 10:02:00 INFO  recovered
    2026-11-26 10:02:15 error lowercase example
    ```

    El primer comando imprimió la coincidencia con una línea antes y una después. La tabla muestra cómo `grep -C1 'disk full'` elegiría las líneas de `app.log`:

    ```text
    ┌───────┬──────────────────────────────┬──────────────────────────────────────────────┐
    │ Línea │ Texto en app.log             │ Mostrada por grep -C1 'disk full'            │
    ╞═══════╪══════════════════════════════╪══════════════════════════════════════════════╡
    │ 5     │ ERROR db timeout ...         │ sí: 1 línea Antes de la coincidencia (-B1)   │
    ├───────┼──────────────────────────────┼──────────────────────────────────────────────┤
    │ 6     │ ERROR disk full on /var/data │ sí: la coincidencia misma                    │
    ├───────┼──────────────────────────────┼──────────────────────────────────────────────┤
    │ 7     │ INFO  recovered              │ sí: 1 línea Después de la coincidencia (-A1) │
    ├───────┼──────────────────────────────┼──────────────────────────────────────────────┤
    │ 8     │ error lowercase example      │ no: demasiado lejos                          │
    └───────┴──────────────────────────────┴──────────────────────────────────────────────┘
    ```

    Cuando dos coincidencias están lejos una de otra, grep separa sus grupos con una línea que contiene `--`.

11. Detente después de la primera coincidencia con `-m 1`. Es rápido en un log enorme cuando basta con un resultado:

    ```bash
    grep -m1 ERROR app.log
    ```

    Salida de ejemplo:

    ```text
    2026-11-26 10:00:05 ERROR db timeout after 30s host=198.51.100.7
    ```

### Buscar en muchos archivos

12. Agrega `-r` para buscar en una carpeta y en todo lo que hay debajo. Combínalo con `-n` para obtener `file:line:text`:

    ```bash
    grep -rn TODO src
    ```

    Salida de ejemplo:

    ```text
    src/notes.txt:2:TODO write the runbook
    src/main.sh:2:# TODO: add retries
    ```

    El orden de los archivos puede ser distinto en tu sistema. Es la forma rápida de encontrar notas TODO pendientes antes de una versión.

13. Limita lo que se busca con `--include` (solo estos nombres de archivo) y `--exclude-dir` (omite estas carpetas). Pon el patrón de archivos entre comillas para que el shell no lo expanda:

    ```bash
    grep -rn -i 'todo\|fixme' src --include='*.py'

    grep -rn --exclude-dir=src --exclude-dir=bin port .
    ```

    Salida de ejemplo:

    ```text
    src/util.py:1:# FIXME: handle empty input
    ./app.conf:2:port=8080
    ./app.log:1:2026-11-26 10:00:01 INFO  service started on port 8080
    ./good.conf:1:port=80
    ```

    El primer comando buscó solo en archivos Python. El segundo buscó en todo excepto en las carpetas `src` y `bin`. En proyectos grandes, omite carpetas como `.git` y `node_modules` con `--exclude-dir=.git --exclude-dir=node_modules`.

14. Lista solo los nombres de archivo con `-l`, o los archivos que **no** coinciden con `-L`:

    ```bash
    grep -rl TODO src

    grep -rL TODO src
    ```

    Salida de ejemplo:

    ```text
    src/notes.txt
    src/main.sh
    src/util.py
    ```

    Las dos primeras líneas son los archivos con un TODO, la última línea es el único archivo sin uno. Usa `-l` para construir una lista de archivos que cambiar, por ejemplo antes de reemplazar un nombre de host antiguo en todas partes.

15. Controla el nombre de archivo en la salida. Con varios archivos grep agrega el nombre; `-h` lo oculta, `-H` lo fuerza, y `-c` cuenta por archivo:

    ```bash
    grep -rh 'env=' conf.d

    grep -c ERROR app.log conf.d/a.conf
    ```

    Salida de ejemplo:

    ```text
    env=dev
    env=prod
    app.log:3
    conf.d/a.conf:0
    ```

### Estado de salida y modo silencioso

16. Usa `-q` (quiet, silencioso) cuando solo necesites la respuesta, y lee el estado con `$?`:

    ```bash
    grep -q ERROR app.log; echo "found rc=$?"

    grep -q PANIC app.log; echo "none rc=$?"

    grep ERROR missing.log; echo "err rc=$?"
    ```

    Salida de ejemplo:

    ```text
    found rc=0
    none rc=1
    grep: missing.log: No such file or directory
    err rc=2
    ```

    Estos son los tres estados de la tabla de Contexto: 0 encontrado, 1 no encontrado, 2 error. En los scripts rara vez imprimes `$?`; pones grep directamente en un `if`, como muestran las secciones siguientes.

### Usar grep en un pipe

17. grep lee la salida de cualquier comando, así que filtra todo: listas de procesos, logs de contenedores, listas de paquetes, mensajes del kernel. Encuentra un proceso por nombre:

    ```bash
    sleep 300 &

    ps aux | grep sleep

    ps aux | grep '[s]leep 300'

    pgrep -f 'sleep 300'
    ```

    Salida de ejemplo:

    ```text
    jdoe        4141  0.0  0.0   2280  1280 ?        S    05:47   0:00 sleep 300
    jdoe        4144  0.0  0.0   3136  1524 ?        S    05:47   0:00 grep sleep
    jdoe        4141  0.0  0.0   2280  1280 ?        S    05:47   0:00 sleep 300
    4141
    ```

    La primera búsqueda encuentra también su propia línea `grep sleep`. El truco `'[s]leep 300'` es un patrón que todavía coincide con el texto `sleep 300` pero no coincide con su propia línea de comando (que ahora contiene `[s]leep`). `pgrep` está hecho para este trabajo e imprime solo el ID del proceso. Detén el proceso de práctica cuando termines: `kill 4141`, usando el ID de tu propia salida.

18. Los programas imprimen los errores en un segundo flujo (error estándar), que un pipe no transporta. Agrega `2>&1` para enviar ambos a través de grep. Esto hace falta para la mayoría de los logs de contenedores y servicios:

    ```bash
    ls /nonexistent 2>&1 | grep -i 'no such'
    ```

    Salida de ejemplo:

    ```text
    ls: cannot access '/nonexistent': No such file or directory
    ```

    La misma forma sirve para un servicio real, por ejemplo `docker logs my-service 2>&1 | grep -i error` o `kubectl logs my-pod | grep -i error` (no se ejecutaron aquí; necesitan un contenedor o un clúster).

19. Sigue un log en vivo con `tail -f`, y agrega `--line-buffered` para que cada coincidencia aparezca de inmediato. Sin él, grep espera a llenar un búfer cuando su salida va a otro pipe:

    ```bash
    tail -f app.log | grep --line-buffered ERROR
    ```

    Presiona `Ctrl-c` para detenerlo. La misma opción muestra una coincidencia al instante en una prueba pequeña:

    ```bash
    (echo a; sleep 1; echo b) | grep --line-buffered b
    ```

    Salida de ejemplo:

    ```text
    b
    ```

### Un script "hola mundo" con grep

20. Pon grep en un script Bash para poder ejecutarlo una y otra vez. Este script saluda, cuenta las líneas que contienen una palabra y muestra la primera coincidencia:

    ```bash
    cat > ~/greplab/bin/hello.sh <<'EOF'
    #!/bin/bash
    # hello.sh - say hello and count the log lines that contain a word
    set -euo pipefail
    name="${1:-World}"
    word="${2:-ERROR}"
    file="${3:-app.log}"
    # grep exits 1 when nothing matches (fine here) and 2 on a real error (stop)
    count=$(grep -c -F -- "$word" "$file" || [ $? -eq 1 ])
    echo "Hello, $name! $file has $count line(s) with $word."
    if grep -q -F -- "$word" "$file"; then
      echo "First match:"
      grep -m1 -n -F -- "$word" "$file"
    else
      echo "No $word lines. All good."
    fi
    EOF

    chmod +x ~/greplab/bin/hello.sh
    ```

    Cómo funciona: `"${1:-World}"` es el primer argumento, o `World` si no se dio ninguno; el segundo y el tercer argumento son la palabra y el archivo. `-F` hace que grep trate la palabra como texto simple, y `--` le dice a grep que lo que sigue es el patrón, no una opción, de modo que una palabra como `-v` no pueda confundirse con una. La línea `if grep -q ...` usa el estado de salida directamente: no hace falta `$?`.

21. Ejecútalo desde la carpeta de práctica (el script lee `app.log` de ahí por defecto):

    ```bash
    cd ~/greplab

    ./bin/hello.sh

    ./bin/hello.sh DevOps WARN

    ./bin/hello.sh DevOps PANIC
    ```

    Salida de ejemplo:

    ```text
    Hello, World! app.log has 3 line(s) with ERROR.
    First match:
    2:2026-11-26 10:00:05 ERROR db timeout after 30s host=198.51.100.7
    Hello, DevOps! app.log has 1 line(s) with WARN.
    First match:
    3:2026-11-26 10:00:09 WARN  slow query 2300ms
    Hello, DevOps! app.log has 0 line(s) with PANIC.
    No PANIC lines. All good.
    ```

22. **Conoce la trampa.** Con `set -e` (detenerse ante cualquier error), un grep que no encuentra nada detiene todo el script, en silencio, porque su estado es 1. Esta versión no tiene protección:

    ```bash
    cat > ~/greplab/bin/hello_bad.sh <<'EOF'
    #!/bin/bash
    set -euo pipefail
    count=$(grep -c PANIC app.log)
    echo "never printed: $count"
    EOF

    chmod +x ~/greplab/bin/hello_bad.sh

    ./bin/hello_bad.sh; echo "exit status: $?"
    ```

    Salida de ejemplo:

    ```text
    exit status: 1
    ```

    No se imprimió nada y el script murió con estado 1. La solución está en `hello.sh`: `|| [ $? -eq 1 ]` significa "si grep falló, comprueba el estado; acepta 1 (sin coincidencias) y deja que cualquier otro estado (2, un error real) detenga el script". Un atajo común es `|| true`, pero también oculta los errores reales, así que prefiere la forma anterior.

23. Mira cómo un error real detiene el script, como debe ser:

    ```bash
    ./bin/hello.sh DevOps ERROR nofile.log; echo "exit status: $?"
    ```

    Salida de ejemplo:

    ```text
    grep: nofile.log: No such file or directory
    exit status: 1
    ```

    El script te dijo por qué se detuvo. Sin la comprobación del estado, un error de escritura en el nombre del archivo habría parecido "0 coincidencias, todo bien".

### Recetas de DevOps

24. **Condicionar un despliegue a una revisión de configuración.** Falla pronto cuando un archivo de configuración tiene un ajuste que no debe llegar a producción. El estado de salida de grep es la prueba:

    ```bash
    cat > ~/greplab/bin/check-config.sh <<'EOF'
    #!/bin/bash
    # check-config.sh FILE - fail if debug is on or the port is missing
    set -euo pipefail
    file=$1
    if grep -q '^debug=true' "$file"; then
      echo "FAIL: debug=true in $file"; exit 1
    fi
    if ! grep -q '^port=' "$file"; then
      echo "FAIL: no port= in $file"; exit 1
    fi
    echo "OK: $file"
    EOF

    chmod +x ~/greplab/bin/check-config.sh

    ./bin/check-config.sh app.conf; echo "exit status: $?"

    ./bin/check-config.sh good.conf; echo "exit status: $?"
    ```

    Salida de ejemplo:

    ```text
    FAIL: debug=true in app.conf
    exit status: 1
    OK: good.conf
    exit status: 0
    ```

    Un job de CI/CD se detiene cuando un script termina con un estado distinto de cero, así que un script como este bloquea automáticamente el archivo incorrecto.

25. **Buscar muchos patrones a la vez.** Pon los patrones en un archivo, uno por línea, y léelos con `-f`. Esto sirve para una lista de firmas de error que mantienes:

    ```bash
    printf 'timeout\nfull\n' > patterns.txt

    grep -f patterns.txt app.log
    ```

    Salida de ejemplo:

    ```text
    2026-11-26 10:00:05 ERROR db timeout after 30s host=198.51.100.7
    2026-11-26 10:01:09 ERROR db timeout after 30s host=198.51.100.7
    2026-11-26 10:01:30 ERROR disk full on /var/data
    ```

26. **Extraer un valor limpio con `-oP` (solo GNU grep).** `-P` usa expresiones regulares de Perl; `\K` significa "olvida lo que coincidió hasta ahora", así que solo se imprime la parte posterior:

    ```bash
    grep -oP 'host=\K[0-9.]+' app.log
    ```

    Salida de ejemplo:

    ```text
    198.51.100.7
    198.51.100.7
    ```

    En macOS, BSD grep no conoce `-P`; responde `grep: invalid option -- P`. Una forma portable es `grep -o 'host=[0-9.]*' app.log | cut -d= -f2`.

27. **Elegir la herramienta correcta.** grep encuentra líneas; otras herramientas hacen otros trabajos. Esto evita forzar a grep a algo que hace mal:

    ```text
    ┌────────────────────────────────────────────────────┬──────────────────────────────┐
    │ Quieres                                            │ Usa                          │
    ╞════════════════════════════════════════════════════╪══════════════════════════════╡
    │ encontrar líneas que contienen cierto texto        │ grep                         │
    ├────────────────────────────────────────────────────┼──────────────────────────────┤
    │ encontrar archivos por nombre, tamaño o antigüedad │ find                         │
    ├────────────────────────────────────────────────────┼──────────────────────────────┤
    │ cambiar texto en un archivo o en un flujo          │ sed                          │
    ├────────────────────────────────────────────────────┼──────────────────────────────┤
    │ trabajar con columnas o hacer aritmética           │ awk                          │
    ├────────────────────────────────────────────────────┼──────────────────────────────┤
    │ encontrar un proceso por nombre                    │ pgrep (o ps | grep '[n]ame') │
    ├────────────────────────────────────────────────────┼──────────────────────────────┤
    │ leer JSON o YAML estructurado                      │ jq o yq, no grep             │
    └────────────────────────────────────────────────────┴──────────────────────────────┘
    ```

### Leer los mensajes de error de grep

28. La mayoría de los errores de grep son un archivo que falta o un patrón roto. Estos son los que encuentran los principiantes:

    ```bash
    grep ERROR src

    grep 'a[' app.log

    grep -E '(' app.log

    printf 'a\0b\n' | grep a
    ```

    Salida de ejemplo:

    ```text
    grep: src: Is a directory
    grep: Invalid regular expression
    grep: Unmatched ( or \(
    grep: (standard input): binary file matches
    ```

    El primero necesita `-r` para buscar en una carpeta. El segundo y el tercero tienen un corchete o un paréntesis que nunca se cierra; agrega el carácter de cierre, o usa `-F` cuando querías texto simple. El cuarto muestra que grep deja de imprimir líneas cuando cree que un archivo es binario (aquí, por un byte cero); agrega `-a` para tratarlo como texto. La redacción exacta de los errores de patrón puede variar entre versiones de grep.

### Diferencias entre GNU grep y BSD grep (macOS)

29. Los scripts escritos en Linux pueden fallar en un Mac, y al revés. Estas son las diferencias que importan:

    ```text
    ┌────────────────────────┬─────────────────────────────────┬──────────────────────────────────────────────┐
    │ Tema                   │ GNU grep (Linux)                │ BSD grep (macOS)                             │
    ╞════════════════════════╪═════════════════════════════════╪══════════════════════════════════════════════╡
    │ versión                │ grep --version                  │ grep --version (BSD grep 2.6.0-FreeBSD)      │
    ├────────────────────────┼─────────────────────────────────┼──────────────────────────────────────────────┤
    │ -P (regex de Perl, \K) │ funciona                        │ no se admite: invalid option -- P            │
    ├────────────────────────┼─────────────────────────────────┼──────────────────────────────────────────────┤
    │ \d en -E               │ no coincide con un dígito       │ coincide con un dígito (no cuentes con ello) │
    ├────────────────────────┼─────────────────────────────────┼──────────────────────────────────────────────┤
    │ \w en -E               │ funciona                        │ funciona                                     │
    ├────────────────────────┼─────────────────────────────────┼──────────────────────────────────────────────┤
    │ -r sin carpeta         │ busca en . e imprime a.conf:... │ busca en . e imprime ./a.conf:...            │
    ├────────────────────────┼─────────────────────────────────┼──────────────────────────────────────────────┤
    │ --include, -o, -A, -w  │ funcionan                       │ funcionan                                    │
    └────────────────────────┴─────────────────────────────────┴──────────────────────────────────────────────┘
    ```

    La opción portable para scripts es `-E` con clases POSIX como `[0-9]` y `[[:space:]]` en lugar de `\d` y `\s`, y sin `-P`. Otra opción en un Mac es `brew install grep`, que proporciona GNU grep como el comando `ggrep`.

## Verificación

Comprueba que grep, el estado de salida y el script funcionan, usando la carpeta de práctica:

```bash
cd ~/greplab

grep -c ERROR app.log

grep -q PANIC app.log || echo "PANIC not found"

./bin/hello.sh Tester WARN | head -1
```

Salida de ejemplo:

```text
3
PANIC not found
Hello, Tester! app.log has 1 line(s) with WARN.
```

Si ves estos tres resultados, grep funciona para contar, para pruebas con el estado de salida y dentro de un script. Elimina la carpeta de práctica cuando termines.

## Advertencias

- **"No encontrar nada" es el estado de salida 1.** Con `set -e` o en un paso de CI, `grep` sin coincidencias puede detener un script. Úsalo dentro de un `if`, con `|| [ $? -eq 1 ]` como se muestra en el paso 22, o con `|| true` solo cuando realmente quieras ignorar todos los errores.
- **`|| true` también oculta errores reales.** Un error de escritura en el nombre del archivo devuelve el estado 2, y `|| true` lo convierte en "sin problema". Prefiere aceptar solo el estado 1.
- **Pon tu patrón entre comillas.** Las comillas simples mantienen al shell fuera. Sin ellas, `grep *.log` o `grep a|b file` es modificado por el shell antes de que grep se ejecute. Usa comillas dobles solo cuando quieras que el shell inserte una variable.
- **Un patrón que viene de una variable puede romper el comando.** Si el valor contiene `.`, `[` o `*`, se interpreta como expresión regular. Usa `-F` para texto simple, y `--` antes de un patrón que pueda empezar con `-`.
- **La sintaxis de las expresiones regulares difiere.** La sintaxis por defecto (básica) necesita `\+`, `\?` y `\|`; `-E` hace que `+ ? |` sean simples. `-P` existe solo en GNU grep y no es portable.
- **Patrones voraces (greedy).** `.*` coincide con todo el texto que puede. En `grep -o 'a.*b'` sobre `a1b2b`, la coincidencia termina en la **última** `b`. Usa un patrón más estrecho como `a[^b]*b`.
- **grep ve líneas, no estructura.** No entiende el anidamiento de JSON ni la sangría de YAML, así que una clave puede coincidir en varios lugares. Usa `jq` o `yq` para datos estructurados.
- **grep puede omitir archivos binarios.** Imprime `binary file matches` en lugar de líneas. Usa `-a` para tratar el archivo como texto, y ten cuidado: los datos binarios pueden desordenar tu terminal.
- **La búsqueda recursiva puede ser lenta o ruidosa.** `grep -r` sobre todo un proyecto recorre `.git`, la salida de compilación y las carpetas de dependencias. Exclúyelas, o busca solo en las carpetas que importan.
- **No pongas secretos en tu línea de comandos.** Un patrón como una contraseña es visible para otros usuarios en la salida de `ps` y se guarda en el historial de tu shell. Lee los patrones desde un archivo con `-f`, y mantén ese archivo privado.
- **grep no reemplaza a las herramientas de logs.** Para el análisis de logs a gran escala, es mejor una plataforma de logs con indexación. Usa grep para comprobaciones rápidas, scripts y archivos en una sola máquina.

## Referencias

- Manual de GNU grep: https://www.gnu.org/software/grep/manual/grep.html
- Manual de GNU grep, "Exit Status": https://www.gnu.org/software/grep/manual/html_node/Exit-Status.html
- Manual de GNU grep, "Regular Expressions": https://www.gnu.org/software/grep/manual/html_node/Regular-Expressions.html
- `man grep` en tu sistema, para la versión que tengas

[Return to main page]({{site.baseurl}}/)
