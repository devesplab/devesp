---

layout: default
title: sed
permalink: /sed-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 12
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

## Edita texto en pipes, archivos y scripts con sed

<!-- Wed 2026Nov25 21:33:37 PST  
Tags ......: sed, text, regex, bash, devops, config, cli  
Aplica a   : GNU sed 4.9 (Linux); diferencias para BSD sed (macOS)   -->

Aprende cómo sed lee el texto una línea a la vez, sustituye, elimina, imprime e inserta líneas, edita archivos de forma segura en su lugar, escribe un script Bash "hola mundo" que usa sed y aplica sed a tareas cotidianas de DevOps como cambios de configuración, filtrado de logs y plantillas.

Gran parte del trabajo de DevOps consiste en cambiar texto: fijar un puerto en un archivo de configuración, apuntar un despliegue a una nueva versión de imagen, extraer las líneas de error de un log, rellenar una plantilla con el nombre de entorno correcto. Podrías abrir cada archivo en un editor. **sed** ("stream editor", editor de flujo) hace la misma edición con un solo comando, en un script, sobre un archivo o sobre cien, y lo hace siempre de la misma manera.

sed lee el texto línea por línea, aplica los comandos que le das y escribe el resultado. Es pequeño, está instalado casi en todas partes y encaja perfectamente con pipes y scripts. También es fácil usarlo mal: un patrón incorrecto editado "en su lugar" cambia un archivo para siempre. Este artículo enseña lo básico y luego los hábitos (vista previa, respaldo, comillas) que mantienen seguras esas ediciones.

## Requisitos previos

- Una terminal Linux o macOS. Los ejemplos se ejecutaron con GNU sed 4.9 en Ubuntu 24.04. macOS incluye BSD sed, que difiere en algunos puntos; una tabla comparativa cerca del final los enumera. Comprueba qué sed tienes:

  ```bash
  sed --version | head -1
  ```

  Salida de ejemplo (GNU sed, Linux):

  ```text
  sed (GNU sed) 4.9
  ```

  BSD sed en macOS no tiene la opción `--version`; en su lugar imprime un mensaje de uso.
- Tres archivos de ejemplo pequeños para practicar. Ejecuta esto una vez en una carpeta de práctica vacía:

  ```bash
  mkdir -p ~/sedlab && cd ~/sedlab

  cat > app.conf <<'EOF'
  # app settings
  port=8080
  debug=true
  db_host=localhost

  log_level=info
  EOF

  cat > app.log <<'EOF'
  2026-11-26 10:00:01 INFO  start
  2026-11-26 10:00:05 ERROR db timeout
  2026-11-26 10:01:00 INFO  retry
  2026-11-26 10:01:09 ERROR db timeout
  2026-11-26 10:02:00 INFO  ok
  EOF

  cat > deployment.yaml <<'EOF'
  spec:
    containers:
      - name: web
        image: registry.example.com/my-service:1.4.0
        ports:
          - containerPort: 8080
  EOF
  ```

## Contexto

### Cómo funciona sed

sed hace las mismas cuatro cosas con cada línea de la entrada, desde la primera hasta la última:

```text
┌────────────────────────────────────────────────────────┐
│ (1) leer una línea                                     │
│ la línea se copia en el espacio de patrones            │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ (2) ejecutar tus comandos sobre ella                   │
│ s, d, p, a, i ... en el orden en que los escribiste    │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ (3) imprimir el espacio de patrones                    │
│ salvo que uses -n (entonces solo el comando p imprime) │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ (4) ¿siguiente línea?                                  │
│ sí: volver a (1)   no: terminar                        │
└────────────────────────────────────────────────────────┘
```

El **espacio de patrones** (pattern space) es simplemente la copia de trabajo de la línea actual. De este esquema se desprenden dos consecuencias:

- sed imprime todas las líneas por defecto, estén cambiadas o no. Por eso `sed 's/a/b/' file` muestra el archivo completo con las ediciones.
- sed **no** cambia el archivo de entrada. Escribe en la pantalla (salida estándar). Debes pedir la edición en su lugar (`-i`) para cambiar el archivo mismo.

### La forma de un comando sed

La mayoría de las veces escribes `sed [options] 'script' [file]`. Un script es una **dirección** opcional (qué líneas) y un **comando** (qué hacer), por ejemplo `2,4 s/a/b/`: en las líneas 2 a 4, sustituye `a` por `b`. Sin dirección, el comando se aplica a todas las líneas. El comando que más usarás es `s`:

```text
┌───────┬─────────────────┬──────────────────────────────────────────────────────────────────────────────┐
│ Parte │ En s/old/new/g  │ Qué significa                                                                │
╞═══════╪═════════════════╪══════════════════════════════════════════════════════════════════════════════╡
│ s     │ s               │ el comando de sustitución                                                    │
├───────┼─────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ /     │ las tres barras │ delimitadores; puedes usar otro carácter, como |                             │
├───────┼─────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ old   │ old             │ el patrón que se busca (una expresión regular)                               │
├───────┼─────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ new   │ new             │ el texto de reemplazo; & significa el texto encontrado                       │
├───────┼─────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ g     │ g               │ indicador: reemplaza todas las coincidencias de la línea, no solo la primera │
└───────┴─────────────────┴──────────────────────────────────────────────────────────────────────────────┘
```

Las direcciones eligen las líneas sobre las que actúa un comando:

```text
┌───────────────┬─────────────────────────────────────────────────────────────────────────────┐
│ Dirección     │ Selecciona                                                                  │
╞═══════════════╪═════════════════════════════════════════════════════════════════════════════╡
│ 3             │ solo la línea 3                                                             │
├───────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ 2,4           │ de la línea 2 a la 4                                                        │
├───────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ $             │ la última línea                                                             │
├───────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ /ERROR/       │ cada línea que coincide con el patrón                                       │
├───────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ /BEGIN/,/END/ │ desde una línea que coincide con BEGIN hasta una línea que coincide con END │
├───────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ 1~2           │ una línea de cada dos, desde la línea 1 (solo GNU sed)                      │
├───────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ (ninguna)     │ todas las líneas                                                            │
└───────────────┴─────────────────────────────────────────────────────────────────────────────┘
```

Los comandos que encontrarás primero:

```text
┌─────────┬─────────────────────────────────┬───────────────────────────────┐
│ Comando │ Qué hace                        │ Ejemplo                       │
╞═════════╪═════════════════════════════════╪═══════════════════════════════╡
│ s       │ sustituye texto                 │ sed 's/a/b/'                  │
├─────────┼─────────────────────────────────┼───────────────────────────────┤
│ d       │ elimina la línea                │ sed '/^#/d'                   │
├─────────┼─────────────────────────────────┼───────────────────────────────┤
│ p       │ imprime la línea (úsalo con -n) │ sed -n '/ERROR/p'             │
├─────────┼─────────────────────────────────┼───────────────────────────────┤
│ i\      │ inserta una línea antes         │ sed '1i\# header'             │
├─────────┼─────────────────────────────────┼───────────────────────────────┤
│ a\      │ agrega una línea después        │ sed '/^port=/a\port_alt=8081' │
├─────────┼─────────────────────────────────┼───────────────────────────────┤
│ y       │ traduce caracteres uno por uno  │ sed 'y/abc/ABC/'              │
├─────────┼─────────────────────────────────┼───────────────────────────────┤
│ =       │ imprime el número de línea      │ sed -n '/ERROR/='             │
├─────────┼─────────────────────────────────┼───────────────────────────────┤
│ q       │ termina después de esta línea   │ sed 2q file                   │
└─────────┴─────────────────────────────────┴───────────────────────────────┘
```

Y las opciones:

```text
┌────────────┬─────────────────────────────────────────────────────────────────────────────┐
│ Opción     │ Significado                                                                 │
╞════════════╪═════════════════════════════════════════════════════════════════════════════╡
│ -n         │ no imprime las líneas automáticamente (silencioso)                          │
├────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ -e SCRIPT  │ agrega un comando; úsala varias veces para varios comandos                  │
├────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ -f FILE    │ lee los comandos desde un archivo                                           │
├────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ -E         │ usa expresiones regulares extendidas (+, ?, |, y grupos con ())             │
├────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ -i[SUFFIX] │ edita el archivo en su lugar; con un sufijo, conserva una copia de respaldo │
└────────────┴─────────────────────────────────────────────────────────────────────────────┘
```

## Procedimiento

### Sustituir texto

1. Reemplaza una palabra. sed lee la entrada estándar cuando no le das un archivo, así que puedes probarlo con `echo`:

   ```bash
   echo "Hello, world" | sed 's/world/DevOps/'
   ```

   Salida de ejemplo:

   ```text
   Hello, DevOps
   ```

   Pon el script entre **comillas simples**. Evitan que el shell cambie `$`, `*` y otros caracteres especiales antes de que sed los vea.

2. Comprueba que el archivo no cambia. Ejecuta sed sobre un archivo y luego mira el archivo:

   ```bash
   sed 's/8080/9090/' app.conf | head -3

   grep port app.conf
   ```

   Salida de ejemplo:

   ```text
   # app settings
   port=9090
   debug=true
   port=8080
   ```

   Las tres primeras líneas son la salida editada; la última línea muestra que `app.conf` sigue diciendo 8080.

3. Controla cuántas coincidencias cambian. Por defecto solo se reemplaza la **primera** coincidencia de cada línea. Añade `g` para todas las coincidencias, o un número para la N-ésima:

   ```bash
   echo "one two one two" | sed 's/one/1/'

   echo "one two one two" | sed 's/one/1/g'

   echo "one two one two" | sed 's/one/1/2'
   ```

   Salida de ejemplo:

   ```text
   1 two one two
   1 two 1 two
   one two 1 two
   ```

   Añade `I` para ignorar mayúsculas y minúsculas: `echo "Hello HELLO" | sed 's/hello/Hi/Ig'` imprime `Hi Hi`.

4. Usa otro delimitador cuando tu texto contenga `/`, como una ruta. Sirve cualquier carácter, y `|` y `#` son comunes:

   ```bash
   echo "/usr/local/bin" | sed 's/\/usr\/local/\/opt/'

   echo "/usr/local/bin" | sed 's|/usr/local|/opt|'
   ```

   Salida de ejemplo:

   ```text
   /opt/bin
   /opt/bin
   ```

   Ambos hacen lo mismo; el segundo es mucho más fácil de leer.

5. Reutiliza lo que coincidió. `&` representa el texto encontrado, y los **grupos** te permiten reordenar partes. Los grupos necesitan `-E` (expresiones regulares extendidas) para escribirse como `( )`:

   ```bash
   echo "port 8080" | sed 's/[0-9]\+/[&]/'

   echo "John Smith" | sed -E 's/(\w+) (\w+)/\2, \1/'
   ```

   Salida de ejemplo:

   ```text
   port [8080]
   Smith, John
   ```

   `\1` y `\2` significan "el primer grupo" y "el segundo grupo".

### Elegir líneas: imprimir, eliminar, direccionar

6. Imprime solo algunas líneas con `-n` y el comando `p`. Sin `-n`, sed imprimiría cada línea seleccionada dos veces.

   ```bash
   sed -n '2,3p' app.conf

   sed -n '/ERROR/p' app.log

   sed -n '$p' app.log
   ```

   Salida de ejemplo:

   ```text
   port=8080
   debug=true
   2026-11-26 10:00:05 ERROR db timeout
   2026-11-26 10:01:09 ERROR db timeout
   2026-11-26 10:02:00 INFO  ok
   ```

   El primer comando imprimió las líneas 2 y 3, el segundo las dos líneas ERROR y el tercero la última línea.

7. Elimina líneas con `d`. Esto quita los comentarios y las líneas en blanco de un archivo de configuración:

   ```bash
   sed '/^#/d;/^$/d' app.conf
   ```

   Salida de ejemplo:

   ```text
   port=8080
   debug=true
   db_host=localhost
   log_level=info
   ```

   `^` significa "inicio de la línea" y `$` significa "fin de la línea", así que `/^$/` coincide con una línea vacía. Usa `;` para poner varios comandos en un solo script.

8. Combina una dirección con `s` para cambiar solo algunas líneas. Aquí, solo la línea que contiene `db_host`:

   ```bash
   sed '/db_host/s/localhost/db.example.com/' app.conf
   ```

   Salida de ejemplo:

   ```text
   # app settings
   port=8080
   debug=true
   db_host=db.example.com

   log_level=info
   ```

   Un número también funciona como dirección: `sed '2s/info/debug/' file` cambia solo la línea 2.

9. Imprime los números de línea de las líneas que coinciden con `=`. Es útil antes de elegir una dirección:

   ```bash
   sed -n '/ERROR/=' app.log
   ```

   Salida de ejemplo:

   ```text
   2
   4
   ```

10. Imprime todo lo que hay entre dos marcadores con un rango. Las líneas de los marcadores se incluyen:

    ```bash
    printf 'a\nBEGIN\nx\ny\nEND\nb\n' | sed -n '/BEGIN/,/END/p'
    ```

    Salida de ejemplo:

    ```text
    BEGIN
    x
    y
    END
    ```

    Para eliminar las líneas **entre** los marcadores y conservar los marcadores, usa `sed '/BEGIN/,/END/{//!d}'`. Eso imprime `a`, `BEGIN`, `END`, `b`.

### Insertar y agregar líneas

11. Agrega una línea antes (`i\`) o después (`a\`) de una línea que coincide. GNU sed lo acepta en una sola línea:

    ```bash
    sed '1i\# managed by script' app.conf | head -2

    sed '/^port=/a\port_alt=8081' app.conf | sed -n 2,3p
    ```

    Salida de ejemplo:

    ```text
    # managed by script
    # app settings
    port=8080
    port_alt=8081
    ```

    BSD sed en macOS necesita un salto de línea real después de `i\` o `a\`; consulta la tabla comparativa.

### Varios comandos, o un archivo de script

12. Usa `-e` una vez por comando, o pon los comandos en un archivo y léelo con `-f`:

    ```bash
    sed -e 's/true/false/' -e 's/localhost/db1/' app.conf | sed -n 3,4p
    ```

    Salida de ejemplo:

    ```text
    debug=false
    db_host=db1
    ```

    sed ejecuta los comandos en orden sobre cada línea, así que el segundo comando ve el resultado del primero.

### Editar un archivo en su lugar, de forma segura

13. Añade `-i` para cambiar el archivo mismo. Dale siempre un **sufijo de respaldo**, como `.bak`, para poder deshacer el cambio. El esquema de lo que ocurre:

    ```text
             ┌──────────────────────┐
             │ tu archivo: app.conf │
             │      port=8080       │
             └───────────┬──────────┘
                         │
                         ▼
    ┌────────────────────┴────────────────────────┐
    │ sed -i.bak 's/^port=.*/port=9090/' app.conf │
    └────────────────────┬────────────────────────┘
                         │
                         ▼
    ┌────────────────────┴────────────────────────┐
    │ app.conf      el archivo editado  port=9090 │
    │ app.conf.bak  tu respaldo         port=8080 │
    └─────────────────────────────────────────────┘
    ```

    Pruébalo en una copia:

    ```bash
    cp app.conf work.conf

    sed -i.bak 's/^port=.*/port=9090/' work.conf

    grep ^port work.conf work.conf.bak
    ```

    Salida de ejemplo:

    ```text
    work.conf:port=9090
    work.conf.bak:port=8080
    ```

    `^port=.*` significa "una línea que empieza con `port=`, seguida de cualquier cosa". El reemplazo conserva la clave y fija un valor nuevo.

14. **Previsualiza antes de cambiar.** Ejecuta el mismo sed **sin** `-i` y compara con `diff`. Si el diff muestra exactamente lo que querías, añade `-i.bak`:

    ```bash
    sed 's/^port=.*/port=9090/' app.conf | diff app.conf -
    ```

    Salida de ejemplo:

    ```text
    2c2
    < port=8080
    ---
    > port=9090
    ```

    La línea `<` es lo que el archivo tiene ahora, la línea `>` es lo que tendría. Cuando el diff muestre otras líneas que no esperabas, corrige el patrón antes de editar nada.

15. Comenta un ajuste y vuelve a activarlo:

    ```bash
    sed -i.bak 's/^debug=/#debug=/' work.conf

    grep debug work.conf

    sed -i.bak 's/^#debug=/debug=/' work.conf

    grep debug work.conf
    ```

    Salida de ejemplo:

    ```text
    #debug=true
    debug=true
    ```

    Ten en cuenta que cada `-i.bak` sobrescribe el `.bak` anterior, así que un respaldo contiene solo el estado anterior a la **última** ejecución.

### Un script "hola mundo" con sed

16. Pon el comando sed en un script Bash para poder ejecutarlo una y otra vez. Este script rellena una plantilla de saludo:

    ```bash
    mkdir -p ~/sedlab/bin

    cat > ~/sedlab/bin/hello.sh <<'EOF'
    #!/bin/bash
    # hello.sh - print a greeting built from a template with sed
    set -euo pipefail
    name="${1:-World}"
    template="Hello, __NAME__! Today is __DATE__."
    echo "$template" | sed -e "s|__NAME__|$name|" -e "s|__DATE__|$(date +%F)|"
    EOF

    chmod +x ~/sedlab/bin/hello.sh
    ```

    Cómo funciona: `"${1:-World}"` es el primer argumento, o `World` si no se dio ninguno. La plantilla contiene dos marcadores de posición. sed reemplaza cada uno con un valor real; el script usa `"..."` (comillas dobles) alrededor del script de sed para que el shell pueda insertar `$name` y la fecha. El delimitador es `|`, así que una barra en un valor no rompería el comando.

17. Ejecútalo:

    ```bash
    ~/sedlab/bin/hello.sh

    ~/sedlab/bin/hello.sh DevOps
    ```

    Salida de ejemplo (la fecha es la de hoy):

    ```text
    Hello, World! Today is 2026-11-26.
    Hello, DevOps! Today is 2026-11-26.
    ```

18. **Conoce la trampa.** El script no es seguro para todos los valores. En el texto de reemplazo, `&` significa "el texto encontrado", así que un nombre que contenga `&` sale mal:

    ```bash
    ~/sedlab/bin/hello.sh 'R&D'
    ```

    Salida de ejemplo:

    ```text
    Hello, R__NAME__D! Today is 2026-11-26.
    ```

    El `&` fue reemplazado por la coincidencia, `__NAME__`. El mismo problema ocurre con una barra invertida o con el delimitador (`|`) en un valor. Corrígelo escapando primero esos tres caracteres en el valor, usando el propio sed:

    ```bash
    safe=$(printf '%s' "$name" | sed 's/[&|\\]/\\&/g')
    ```

    Con `safe` usado en lugar de `name` en el script (llámalo `hello2.sh`):

    ```bash
    ~/sedlab/bin/hello2.sh 'R&D'

    ~/sedlab/bin/hello2.sh 'a|b'
    ```

    Salida de ejemplo:

    ```text
    Hello, R&D! Today is 2026-11-26.
    Hello, a|b! Today is 2026-11-26.
    ```

    Este es el error más común de sed en scripts: una variable que contiene `/`, `&` o `\` cambia el propio comando de sed. Escapa los valores no confiables, o usa una herramienta hecha para el trabajo cuando los valores pueden ser cualquier cosa.

### Recetas de DevOps

19. **Fijar un valor de configuración, o agregarlo si falta.** Un pequeño script reutilizable, que usa solo la forma portable `-i.bak`:

    ```bash
    cat > ~/sedlab/bin/set-config.sh <<'EOF'
    #!/bin/bash
    # set-config.sh FILE KEY VALUE - set KEY=VALUE in FILE, add it if missing
    set -euo pipefail
    file=$1; key=$2; value=$3
    if grep -q "^${key}=" "$file"; then
      sed -i.bak "s|^${key}=.*|${key}=${value}|" "$file"
    else
      echo "${key}=${value}" >> "$file"
    fi
    EOF

    chmod +x ~/sedlab/bin/set-config.sh

    printf 'port=8080\ndebug=true\n' > ~/sedlab/service.conf

    ~/sedlab/bin/set-config.sh ~/sedlab/service.conf port 9090

    ~/sedlab/bin/set-config.sh ~/sedlab/service.conf timeout 30

    cat ~/sedlab/service.conf
    ```

    Salida de ejemplo:

    ```text
    port=9090
    debug=true
    timeout=30
    ```

    El script actualizó `port`, agregó `timeout` y dejó un `service.conf.bak` con el estado anterior al último cambio. Como el resultado es el mismo sin importar cuántas veces lo ejecutes, el script es seguro de ejecutar dos veces (esta propiedad se llama idempotente, y es importante en la automatización).

20. **Cambiar la versión de una imagen en un archivo de despliegue.** El grupo `\( \)` conserva la primera parte y `\1` la vuelve a escribir, de modo que solo cambia la etiqueta:

    ```bash
    sed -i.bak 's|\(image: registry.example.com/my-service:\).*|\11.5.0|' deployment.yaml

    grep image deployment.yaml
    ```

    Salida de ejemplo:

    ```text
          image: registry.example.com/my-service:1.5.0
    ```

    Esto funciona para un campo simple de una línea. Para algo estructurado (YAML o JSON anidado), usa una herramienta que entienda el formato, como `yq` o `jq`, porque sed solo ve líneas.

21. **Editar muchos archivos a la vez.** Combina `find` con `-exec`. Ejecuta primero el `grep` para ver qué archivos se tocarían:

    ```bash
    grep -rl '^env=dev' conf.d --include='*.conf'

    find conf.d -name '*.conf' -exec sed -i.bak 's/^env=dev/env=prod/' {} +

    grep -r '^env=' conf.d --include='*.conf'
    ```

    Salida de ejemplo del último comando:

    ```text
    conf.d/a.conf:env=prod
    conf.d/b.conf:env=prod
    ```

    El primer `grep -rl` lista solo los nombres de archivo que contienen el patrón. Esa lista es tu **vista previa**.

22. **Filtrar un log.** Canaliza un comando a sed para quedarte con lo que necesitas y ordenarlo:

    ```bash
    printf 'ERROR a\nINFO b\nERROR c\n' | sed -n '/ERROR/p' | sed 's/ERROR/E:/'
    ```

    Salida de ejemplo:

    ```text
    E: a
    E: c
    ```

    `sed -n 'p'` también puede recortar una ventana de tiempo de un log por números de línea o patrones, por ejemplo `sed -n '/10:01:00/,/10:02:00/p' app.log`.

23. **Limpiar texto.** Quita espacios y tabulaciones al final de la línea, o los finales de línea de Windows (`\r`) de un script que viene de un editor de Windows:

    ```bash
    printf 'a  \nb\t\n' | sed 's/[[:space:]]*$//'

    sed 's/\r$//' win.txt > unix.txt
    ```

    Resultado de ejemplo: el primer comando imprime `a` y `b` sin nada después. El segundo escribe una copia sin los caracteres `\r`. Un script con finales de línea de Windows falla con errores como `bad interpreter`.

24. **Rellenar una plantilla desde una variable de entorno.** Es un paso de despliegue común: tomar un archivo con un marcador de posición y producir el archivo real:

    ```bash
    VERSION=1.5.0

    echo "app version __VERSION__" | sed "s/__VERSION__/$VERSION/"
    ```

    Salida de ejemplo:

    ```text
    app version 1.5.0
    ```

    Las comillas dobles permiten que el shell inserte `$VERSION`. Recuerda la trampa del paso 18 si el valor puede contener `/`, `&` o `\`.

### Leer los mensajes de error de sed

25. La mayoría de los errores son fallos de comillas o de delimitador. Estos son los que encuentran los principiantes:

    ```bash
    echo x | sed 's/a/b'

    echo "/usr/app" | sed "s/\/usr\/app/$P/"      # with P=/opt/app

    echo x | sed -E 's/(x)/\2/'
    ```

    Salida de ejemplo:

    ```text
    sed: -e expression #1, char 5: unterminated `s' command
    sed: -e expression #1, char 15: unknown option to `s'
    sed: -e expression #1, char 9: invalid reference \2 on `s' command's RHS
    ```

    El primero olvidó la `/` de cierre. El segundo tiene una variable que contiene barras, lo que termina el comando antes de tiempo (`unknown option to s`); cambia el delimitador a `|` o `#`. El tercero pide el grupo 2 cuando el patrón tiene un solo grupo.

### Diferencias entre GNU sed y BSD sed (macOS)

26. Los scripts escritos en Linux pueden fallar en un Mac, y al revés. Estas son las diferencias que importan:

    ```text
    ┌─────────────────────────────────┬───────────────────────┬─────────────────────────────────────────────────┐
    │ Tema                            │ GNU sed (Linux)       │ BSD sed (macOS)                                 │
    ╞═════════════════════════════════╪═══════════════════════╪═════════════════════════════════════════════════╡
    │ versión                         │ sed --version         │ no existe la opción --version                   │
    ├─────────────────────────────────┼───────────────────────┼─────────────────────────────────────────────────┤
    │ en su lugar, sin respaldo       │ sed -i 's/a/b/' f     │ sed -i '' 's/a/b/' f                            │
    ├─────────────────────────────────┼───────────────────────┼─────────────────────────────────────────────────┤
    │ en su lugar, con respaldo       │ sed -i.bak 's/a/b/' f │ sed -i.bak 's/a/b/' f  (funciona igual)         │
    ├─────────────────────────────────┼───────────────────────┼─────────────────────────────────────────────────┤
    │ + en la regex por defecto       │ a\+ funciona          │ a\+ no funciona; usa -E y a+                    │
    ├─────────────────────────────────┼───────────────────────┼─────────────────────────────────────────────────┤
    │ \w \b \s en -E                  │ funcionan             │ no se admiten; usa [[:alnum:]_] y [[:space:]]   │
    ├─────────────────────────────────┼───────────────────────┼─────────────────────────────────────────────────┤
    │ inserción en una línea          │ sed '1i\# header' f   │ error; necesita un salto de línea después de i\ │
    ├─────────────────────────────────┼───────────────────────┼─────────────────────────────────────────────────┤
    │ indicador I (ignora mayúsculas) │ funciona              │ funciona                                        │
    └─────────────────────────────────┴───────────────────────┴─────────────────────────────────────────────────┘
    ```

    La opción portable para scripts es `sed -i.bak ...` con `-E` y clases POSIX como `[[:space:]]`. Sin el sufijo, `sed -i 's/a/b/' f` en macOS falla con un mensaje confuso (toma el script como el sufijo):

    ```text
    sed: 2: "b.conf
    ": undefined label '.conf'
    ```

    Otra opción en un Mac es `brew install gnu-sed`, que proporciona GNU sed como el comando `gsed`.

## Verificación

Comprueba que sed, el pipe y la edición en su lugar funcionan, usando un archivo desechable:

```bash
printf 'mode=test\nport=1\n' > ~/sedlab/verify.conf

sed -i.bak 's/^port=.*/port=2/' ~/sedlab/verify.conf

cat ~/sedlab/verify.conf

cat ~/sedlab/verify.conf.bak
```

Resultado esperado: `verify.conf` muestra `mode=test` y `port=2`, y `verify.conf.bak` todavía muestra `port=1`. Si ambos archivos se ven bien, sed y tu hábito de usar `-i.bak` funcionan. Elimina los archivos de práctica cuando termines.

## Advertencias

- **`sed -i` cambia el archivo para siempre.** Usa un sufijo de respaldo, previsualiza con `diff` y mantén los archivos importantes bajo control de versiones. Nunca ejecutes un comando `-i` nuevo sobre la única copia de un archivo.
- **Cada `-i.bak` sobrescribe el respaldo anterior.** Ejecutar un comando dos veces deja un respaldo que ya contiene el primer cambio.
- **Pon comillas a tus scripts.** Las comillas simples mantienen al shell fuera del script. Usa comillas dobles solo cuando quieras que el shell inserte una variable, y entonces revisa el valor.
- **Las variables dentro de scripts de sed pueden romperlos.** Un valor con `/`, `&` o `\` cambia el comando. Usa otro delimitador, escapa el valor como se muestra en el paso 18, o usa otra herramienta.
- **Patrones voraces (greedy).** `.*` coincide con tanto texto como puede. `s/a.*b/X/` sobre `a1b2b` reemplaza hasta la **última** `b`. Usa un patrón más específico como `[^b]*`.
- **sed ve líneas, no estructura.** No conoce la sangría de YAML, el anidamiento de JSON ni las secciones de INI. Un patrón que coincide con una clave en dos secciones cambia ambas. Prefiere `yq`, `jq` o una herramienta de configuración para datos estructurados.
- **Las expresiones regulares difieren.** La sintaxis por defecto (básica) trata `+`, `?`, `|` y `()` como caracteres normales a menos que se escapen. `-E` cambia a la sintaxis extendida, que es más fácil de leer. GNU y BSD sed también difieren en atajos como `\w`.
- **Caracteres especiales en el reemplazo.** `&` y `\` son especiales en el reemplazo. Un salto de línea en el reemplazo necesita la forma `\n` en GNU sed.
- **Archivos grandes y binarios.** sed maneja bien los archivos de texto grandes, pero no está pensado para datos binarios. Para un archivo muy grande, prueba primero el comando con las primeras líneas usando `head`.
- **Permisos de archivo y enlaces.** `-i` escribe un archivo nuevo y reemplaza el anterior, así que un enlace simbólico se sustituye por un archivo normal a menos que uses `--follow-symlinks` (GNU sed). El propietario y los permisos normalmente se conservan, pero compruébalo en los archivos importantes.
- **sed no sustituye a la herramienta adecuada.** Para despliegues, un motor de plantillas o una herramienta de gestión de configuración es más fiable que muchos comandos sed. Usa sed para cambios pequeños y bien entendidos.

## Referencias

- Manual de GNU sed: https://www.gnu.org/software/sed/manual/sed.html
- Manual de GNU sed, "The s Command": https://www.gnu.org/software/sed/manual/html_node/The-_0022s_0022-Command.html
- Manual de GNU sed, "Command-Line Options" (`-i`, `-n`, `-E`): https://www.gnu.org/software/sed/manual/html_node/Command_002dLine-Options.html
- `man sed` en tu sistema, para la versión que tengas

[Return to main page]({{site.baseurl}}/)
