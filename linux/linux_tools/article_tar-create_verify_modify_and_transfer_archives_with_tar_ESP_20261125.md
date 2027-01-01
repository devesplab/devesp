---

layout: default
title: tar
permalink: /tar-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 14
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

## Crea, verifica, modifica y transfiere archivos tar con tar

<!-- Wed 2026Nov25 21:13:20 PST
Tags ......: tar, archive, tgz, gzip, ssh, backup, cli  
Aplica a : GNU tar 1.35 (Linux); notas sobre bsdtar (macOS)   -->

Crea archivos .tar y .tgz, lístalos y verifícalos, agrega archivos a un archivo tar ya existente, elimina archivos de él, y copia archivos tar o directorios completos entre dos sistemas por SSH.

`tar` reúne muchos archivos y directorios en un solo archivo, conservando sus nombres, carpetas, permisos y marcas de tiempo. Lo usas para respaldar un directorio, para entregar a alguien un proyecto completo como un solo archivo, o para mover un árbol de directorios de un servidor a otro. Este artículo parte de cero y va construyendo: crear, mirar dentro, comprobar que está bien, modificarlo después y enviarlo a otra máquina.

## Requisitos previos

- Una terminal de Linux o macOS. Los ejemplos se ejecutaron con GNU tar 1.35 en Ubuntu 24.04. macOS incluye un tar distinto (bsdtar); donde se comporta de otra manera, el texto lo indica. Verifica cuál tienes:

  ```bash
  tar --version
  ```

  Salida de ejemplo (GNU tar, Linux):

  ```text
  tar (GNU tar) 1.35
  ```

  En macOS el mismo comando imprime una línea que empieza con `bsdtar` y una versión de libarchive.
- Para la última sección, dos sistemas que puedan alcanzarse entre sí por SSH, y una cuenta de usuario en ambos. Este artículo los llama system1 (donde ejecutas los comandos) y system2 (el destino). Se supone un inicio de sesión SSH con llaves, para que ninguna solicitud de contraseña interrumpa una transferencia.
- Acceso de escritura a un directorio de pruebas. Crea un pequeño proyecto de ejemplo para practicar:

  ```bash
  mkdir -p ~/tarlab/project/src ~/tarlab/project/docs

  cd ~/tarlab

  echo "print('hello')" > project/src/app.py

  echo "# Notes" > project/docs/readme.txt

  echo "debug line" > project/debug.log
  ```

## Contexto

### Archivo tar frente a compresión

Dos tareas distintas suelen confundirse:

- Un **archivo tar** (archive) reúne muchos archivos en uno. Ese es el trabajo propio de `tar`, y el resultado es un archivo **.tar** (el nombre viene de "tape archive"). Un `.tar` simple no es más pequeño que los archivos que contiene; es solo un archivo en lugar de muchos.
- La **compresión** reduce el tamaño de los datos. `tar` puede pasar el archivo tar por un compresor como gzip mientras lo escribe. Un tar comprimido con gzip se suele llamar **.tgz** o **.tar.gz**; los dos nombres significan lo mismo.

### Las opciones que usarás

La opción principal decide qué hace `tar`, y las demás la ajustan. Puedes escribirlas juntas después de un solo guion: `tar -czvf` es lo mismo que `tar -c -z -v -f`.

```text
┌───────────────────┬──────────────────────────────────────────────────────────────────┐
│ Opción            │ Significado                                                      │
╞═══════════════════╪══════════════════════════════════════════════════════════════════╡
│ -c                │ Crea un archivo tar nuevo                                        │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -x                │ Extrae archivos de un archivo tar                                │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -t                │ Lista el contenido (tabla de contenidos)                         │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -r                │ Agrega archivos al final de un archivo tar                       │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -u                │ Agrega solo los archivos más nuevos que la copia archivada       │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -d  o  --diff     │ Compara el archivo tar con los archivos en disco                 │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ --delete          │ Quita miembros de un archivo tar (GNU tar)                       │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -f FILE           │ El archivo tar que se usa; - significa entrada o salida estándar │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -v                │ Detallado: imprime cada archivo a medida que se procesa          │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -z                │ Comprime con gzip (.tgz o .tar.gz)                               │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -j  o  -J         │ Comprime con bzip2 o xz                                          │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -C DIR            │ Cambia a DIR antes de hacer cualquier otra cosa                  │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ -p                │ Conserva los permisos al extraer                                 │
├───────────────────┼──────────────────────────────────────────────────────────────────┤
│ --exclude=PATTERN │ Omite los archivos que coinciden con el patrón                   │
└───────────────────┴──────────────────────────────────────────────────────────────────┘
```

Pon siempre `-f` al final de un grupo de opciones de una sola letra, porque el nombre del archivo tar debe ir justo después. `tar -cfv backup.tar dir` no significa "detallado"; crea un archivo tar llamado `v`, y `backup.tar` se trata como algo que hay que archivar.

## Procedimiento

### Crear un archivo tar

1. Crea un `.tar` simple a partir del directorio `project`. `-c` crea, `-v` lista los archivos a medida que entran, y `-f` da nombre al archivo tar.

   ```bash
   cd ~/tarlab

   tar -cvf project.tar project
   ```

   Salida de ejemplo:

   ```text
   project/
   project/src/
   project/src/app.py
   project/docs/
   project/docs/readme.txt
   project/debug.log
   ```

   Los directorios se agregan junto con todo lo que hay debajo de ellos.

2. Crea un `.tgz` comprimido agregando `-z`.

   ```bash
   tar -czvf project.tgz project
   ```

   La lista de archivos impresa es la misma. Compara los tamaños:

   ```bash
   ls -l project.tar project.tgz | awk '{print $5, $9}'
   ```

   Salida de ejemplo:

   ```text
   10240 project.tar
   272 project.tgz
   ```

   El `.tar` tiene 10240 bytes porque `tar` rellena los archivos en bloques, así que los archivos pequeños parecen grandes; la versión con gzip es mucho más pequeña. Para otros compresores usa `-j` (bzip2, `.tar.bz2`) o `-J` (xz, `.tar.xz`).

3. Archiva un directorio sin guardar la ruta completa hasta él. Usa `-C` para cambiar de directorio primero, y da solo el nombre de la carpeta.

   ```bash
   tar -czf project.tgz -C ~/tarlab project
   ```

   Esta es la forma segura de ejecutar el comando desde cualquier directorio. Si en cambio archivas una ruta absoluta, `tar` quita la `/` inicial y guarda el resto:

   ```bash
   tar -cf abs.tar ~/tarlab/project
   ```

   Salida de ejemplo:

   ```text
   tar: Removing leading `/' from member names
   ```

   El archivo tar entonces contiene `home/jdoe/tarlab/project/...`, que al descomprimirse genera un árbol de carpetas profundo e inesperado. Prefiere nombres relativos con `-C`.

4. Deja fuera los archivos que no quieres, con `--exclude`. Pon las opciones antes de los nombres que se van a archivar.

   ```bash
   tar -czvf nolog.tgz --exclude='*.log' project
   ```

   Pon el patrón entre comillas para que el shell no lo expanda primero. `debug.log` no está en el archivo tar nuevo.

### Mirar dentro de un archivo tar

5. Lista el contenido con `-t`. Agrega `-v` para ver permisos, propietario, tamaño y fecha.

   ```bash
   tar -tvf project.tar
   ```

   Salida de ejemplo:

   ```text
   drwxrwxr-x jdoe/jdoe         0 2026-11-26 05:12 project/
   drwxrwxr-x jdoe/jdoe         0 2026-11-26 05:12 project/src/
   -rw-rw-r-- jdoe/jdoe        15 2026-11-26 05:12 project/src/app.py
   drwxrwxr-x jdoe/jdoe         0 2026-11-26 05:12 project/docs/
   -rw-rw-r-- jdoe/jdoe         8 2026-11-26 05:12 project/docs/readme.txt
   -rw-rw-r-- jdoe/jdoe        11 2026-11-26 05:12 project/debug.log
   ```

   Para un `.tgz`, `tar -tzf project.tgz` funciona. GNU tar y bsdtar también detectan la compresión al leer, así que `tar -tf project.tgz` es suficiente.

### Verificar un archivo tar

Una buena comprobación responde tres preguntas: ¿se puede leer el archivo tar?, ¿coincide con los archivos originales? y ¿llegó sin cambios?

6. **¿Se puede leer?** Listar todo el archivo tar lee cada bloque. Si el comando termina bien, la estructura del archivo tar está intacta.

   ```bash
   tar -tf project.tar > /dev/null && echo "archive readable"

   gzip -t project.tgz && echo "gzip test ok"
   ```

   Salida de ejemplo:

   ```text
   archive readable
   gzip test ok
   ```

   `gzip -t` prueba por sí sola la capa comprimida. Un archivo dañado o cortado falla de forma evidente. Aquí hay un `.tgz` al que le falta el final:

   ```bash
   head -c 100 project.tgz > broken.tgz

   gzip -t broken.tgz

   tar -tzf broken.tgz > /dev/null
   ```

   Salida de ejemplo:

   ```text
   gzip: broken.tgz: unexpected end of file
   gzip: stdin: unexpected end of file
   tar: Child returned status 1
   tar: Error is not recoverable: exiting now
   ```

   Ambos comandos también devuelven un estado de salida distinto de cero, que es lo que debe comprobar un script.

7. **¿Coincide con los archivos en disco?** Usa `--diff` (o `-d`) desde el directorio donde se creó el archivo tar. Sin salida y con estado de salida 0 significa que no hay diferencias.

   ```bash
   tar --diff -f project.tar

   echo "diff exit=$?"
   ```

   Salida de ejemplo:

   ```text
   diff exit=0
   ```

   Después de cambiar un archivo, el mismo comando lo señala:

   ```bash
   echo "changed" >> project/src/app.py

   tar --diff -f project.tar
   ```

   Salida de ejemplo:

   ```text
   project/src/app.py: Size differs
   ```

8. **¿Llegó sin cambios?** Guarda una suma de verificación junto al archivo tar y compruébala después de copiarlo.

   ```bash
   sha256sum project.tgz > project.tgz.sha256

   sha256sum -c project.tgz.sha256
   ```

   Salida de ejemplo:

   ```text
   project.tgz: OK
   ```

   Copia ambos archivos, ejecuta `sha256sum -c` en el destino y busca `OK`. En macOS el comando es `shasum -a 256`.

### Extraer un archivo tar

9. Descomprime en un directorio elegido con `-x` y `-C`. El directorio ya debe existir.

   ```bash
   mkdir restore

   tar -xvf project.tar -C restore
   ```

   Para extraer solo un archivo, nómbralo exactamente como lo muestra `tar -t`:

   ```bash
   mkdir restore1

   tar -xzvf project.tgz -C restore1 project/docs/readme.txt
   ```

   Salida de ejemplo:

   ```text
   project/docs/readme.txt
   ```

   Agrega `-p` para conservar los permisos originales cuando extraes como usuario normal. Como root, los permisos se conservan por defecto.

### Agregar archivos a un archivo tar después de creado

10. Agrega con `-r`. El archivo nuevo va al final del archivo tar; el contenido existente no se toca.

    ```bash
    echo "extra" > project/docs/extra.txt

    tar -rvf project.tar project/docs/extra.txt

    tar -tf project.tar
    ```

    Salida de ejemplo:

    ```text
    project/docs/extra.txt
    project/
    project/src/
    project/src/app.py
    project/docs/
    project/docs/readme.txt
    project/debug.log
    project/docs/extra.txt
    ```

    La primera línea es la salida de `-v` de la operación de agregar, y el resto es el listado. Un directorio se puede agregar de la misma forma (`tar -rvf project.tar project/scripts`), y se agrega todo lo que hay debajo de él.

11. Agrega solo lo que cambió con `-u` (update). Un archivo se agrega únicamente si es más nuevo que la copia que ya está en el archivo tar.

    ```bash
    echo "more" >> project/docs/readme.txt

    tar -uvf project.tar project
    ```

    Salida de ejemplo:

    ```text
    project/docs/readme.txt
    ```

    Solo se agregó el archivo modificado. Ten presente lo que esto hace: `tar` no reemplaza la copia anterior, agrega una segunda. El archivo tar ahora contiene dos entradas `project/docs/readme.txt`:

    ```bash
    tar -tf project.tar
    ```

    Salida de ejemplo:

    ```text
    project/
    project/src/
    project/src/app.py
    project/docs/
    project/docs/readme.txt
    project/debug.log
    project/docs/extra.txt
    project/docs/readme.txt
    ```

    Al extraer, la entrada posterior sobrescribe a la anterior, así que obtienes la versión más reciente. Aun así, el archivo tar crece. Lo mismo ocurre si agregas un archivo que ya está dentro.

12. **Los archivos tar comprimidos no admiten agregar contenido.** Tanto `-r` como `-u` rechazan un `.tgz`:

    ```bash
    tar -rvf project.tgz project/docs/extra.txt
    ```

    Salida de ejemplo:

    ```text
    tar: Cannot update compressed archives
    tar: Error is not recoverable: exiting now
    ```

    Trabaja con el tar sin comprimir y vuelve a comprimir:

    ```bash
    gzip -dc project.tgz > work.tar        # decompress to a temporary .tar

    tar -rf work.tar project/docs/extra.txt

    gzip -c work.tar > project-new.tgz     # compress again under a new name
    ```

    Usar un nombre nuevo deja intacto el `project.tgz` original hasta que hayas comprobado el resultado.

### Eliminar archivos de un archivo tar

13. Quita un miembro con `--delete`. Es una función de GNU tar y funciona solo en archivos tar sin comprimir. Continuando con el archivo tar del paso 11:

    ```bash
    tar --delete -f project.tar project/debug.log

    tar -tf project.tar
    ```

    Salida de ejemplo:

    ```text
    project/
    project/src/
    project/src/app.py
    project/docs/
    project/docs/readme.txt
    project/docs/extra.txt
    project/docs/readme.txt
    ```

    `project/debug.log` ya no está. El archivo tar se reescribe en su lugar, así que haz una copia primero si el archivo tar es importante.

14. Elimina un directorio nombrándolo. Todo lo que hay debajo también se va. Los patrones funcionan con `--wildcards`.

    ```bash
    cp project.tar dirdel.tar                      # work on a copy

    tar --delete -f dirdel.tar project/docs        # removes the docs folder and its files

    tar --delete --wildcards -f dirdel.tar '*.sh'  # removes every member ending in .sh
    ```

    Salida de ejemplo después del primer borrado, de `tar -tf dirdel.tar`:

    ```text
    project/
    project/src/
    project/src/app.py
    ```

15. **A los archivos tar comprimidos tampoco se les pueden eliminar miembros.**

    ```bash
    tar --delete -f project.tgz project/debug.log
    ```

    Salida de ejemplo:

    ```text
    tar: Cannot update compressed archives
    tar: Error is not recoverable: exiting now
    ```

    Usa la misma secuencia de descomprimir, editar y comprimir del paso 12:

    ```bash
    gzip -dc project.tgz > work.tar

    tar --delete -f work.tar project/debug.log

    gzip -c work.tar > project-clean.tgz

    tar -tzf project-clean.tgz
    ```

    Salida de ejemplo:

    ```text
    project/
    project/src/
    project/src/app.py
    project/docs/
    project/docs/readme.txt
    ```

    En macOS, `tar` es bsdtar y no tiene `--delete`:

    ```text
    tar: Option --delete is not supported
    ```

    Allí, extrae el archivo tar, elimina el archivo y vuelve a crearlo, o instala GNU tar (`brew install gnu-tar`, que proporciona el comando `gtar`).

### Transferir un archivo tar de system1 a system2 por SSH

Dos métodos: copiar el archivo tar terminado, o enviar el archivo tar como flujo por SSH para que nunca se guarde un archivo tar.

16. **Copia un archivo tar terminado** con `scp` y luego verifícalo. Es el método más simple y funciona bien cuando necesitas el archivo tar en ambos lados.

    ```bash
    scp project.tgz jdoe@system2.example.com:/home/jdoe/incoming/

    sha256sum project.tgz

    ssh jdoe@system2.example.com 'sha256sum /home/jdoe/incoming/project.tgz'
    ```

    Salida de ejemplo (las dos sumas de verificación deben ser idénticas):

    ```text
    cb7be94b7dbf8419925e3333be94b59ca9ca122cd4e85e0da1654f1a83c79010  project.tgz
    cb7be94b7dbf8419925e3333be94b59ca9ca122cd4e85e0da1654f1a83c79010  /home/jdoe/incoming/project.tgz
    ```

17. **Envía un directorio como flujo a system2 y descomprímelo allí.** Ejecuta esto en system1. `tar` escribe el archivo tar comprimido en la salida estándar (`-f -`), SSH lo transporta, y `tar` en system2 lo lee desde la entrada estándar y lo extrae.

    ```bash
    tar -czf - -C ~/tarlab project | ssh jdoe@system2.example.com 'mkdir -p ~/incoming && tar -xzf - -C ~/incoming'
    ```

    No hay salida cuando funciona. Comprueba el resultado en system2:

    ```bash
    ssh jdoe@system2.example.com 'ls -R ~/incoming | head -12'
    ```

    Salida de ejemplo:

    ```text
    /home/jdoe/incoming:
    project

    /home/jdoe/incoming/project:
    debug.log
    docs
    src

    /home/jdoe/incoming/project/docs:
    extra.txt
    readme.txt
    ```

    Lee el comando de izquierda a derecha. El `|` envía lo que escribe el primer `tar` directamente al comando `ssh`. El texto entre comillas es lo que ejecuta system2. `-C` en system1 mantiene el archivo tar libre de rutas absolutas, y `-C ~/incoming` en system2 elige dónde quedan los archivos.

18. **Trae un directorio de system2 a system1.** Invierte los papeles: el `tar` remoto crea el flujo y el `tar` local lo extrae.

    ```bash
    mkdir -p ~/pulled

    ssh jdoe@system2.example.com 'tar -czf - -C ~/incoming project' | tar -xzf - -C ~/pulled
    ```

19. **Conserva un archivo tar en system2 en lugar de descomprimirlo.** Redirige el flujo a un archivo del otro lado:

    ```bash
    tar -czf - -C ~/tarlab project | ssh jdoe@system2.example.com 'cat > ~/incoming/project-copy.tgz'

    ssh jdoe@system2.example.com 'tar -tzf ~/incoming/project-copy.tgz | head -3'
    ```

    Salida de ejemplo:

    ```text
    project/
    project/src/
    project/src/app.py
    ```

20. **Reconoce cómo se ve una falla.** Si el destino no existe, el `tar` que extrae falla y lo dice:

    ```bash
    tar -czf - -C ~/tarlab project | ssh jdoe@system2.example.com 'tar -xzf - -C ~/nonexistent'
    ```

    Salida de ejemplo:

    ```text
    tar: /home/jdoe/nonexistent: Cannot open: No such file or directory
    tar: Error is not recoverable: exiting now
    ```

    En un script, el estado de salida de una canalización es por defecto el del último comando. Usa `set -o pipefail` al principio de un script de Bash para que se informe la falla de cualquiera de los dos lados.

## Verificación

Ejecuta toda la cadena una vez de principio a fin en un directorio desechable, para que sepas que cada paso funciona antes de depender de él con datos reales.

```bash
mkdir -p ~/tarcheck/data && cd ~/tarcheck

echo "one" > data/a.txt

tar -czf data.tgz data                              # create

tar -tzf data.tgz                                   # list

gzip -t data.tgz && echo "gzip ok"                  # verify the compressed layer

tar -cf data.tar data                               # an uncompressed copy for editing

echo "two" > data/b.txt

tar -rf data.tar data/b.txt                         # append

tar -tf data.tar                                    # b.txt is now listed

tar --delete -f data.tar data/a.txt                 # delete (GNU tar)

tar -tf data.tar
```

Salida de ejemplo:

```text
data/
data/a.txt
gzip ok
data/
data/a.txt
data/b.txt
data/
data/b.txt
```

El primer listado muestra `data/` y `data/a.txt`, y luego `gzip ok`. Después de agregar, el segundo listado incluye `data/b.txt`, y después de eliminar, `data/a.txt` ya no está. Luego envíalo como flujo a system2 (paso 17) y ejecuta `ls` allí para ver llegar los archivos.

## Advertencias

- **`tar` sobrescribe sin preguntar.** `tar -cf name.tar ...` reemplaza un `name.tar` existente, y al extraer se sobrescriben los archivos existentes. Revisa primero el nombre de destino, y extrae en un directorio vacío con `-C`.
- **`--delete`, `-r` y `-u` cambian el archivo tar en su lugar.** Trabaja con una copia de cualquier archivo tar que no puedas volver a crear.
- **Solo se puede modificar un `.tar` simple.** Un `.tgz`, `.tar.bz2` o `.tar.xz` debe descomprimirse, modificarse y comprimirse de nuevo.
- **Agregar un archivo modificado añade una segunda copia.** El archivo tar crece, y `tar -t` lista el nombre dos veces. Si eso importa, elimina primero la entrada anterior, o vuelve a crear el archivo tar a partir de los archivos.
- **Rutas absolutas y `..`.** `tar` quita una `/` inicial al crear, pero un archivo tar de otra persona puede contener `..` o nombres absolutos. Lista un archivo tar que no hiciste tú (`tar -tf`) antes de extraerlo, y extrae en un directorio de pruebas.
- **Barras finales y la carpeta superior.** `tar -czf x.tgz project` guarda una carpeta superior `project/`, así que al extraer se crea `project/` dentro del destino. `tar -czf x.tgz -C project .` guarda el contenido sin esa carpeta. Verifica con `tar -tf` y elige a propósito.
- **Permisos y propietarios.** Como usuario normal no puedes restaurar archivos que pertenecen a otros usuarios. Ejecuta como root (o con `sudo`) y agrega `-p` para conservar propietario y permisos, por ejemplo al copiar un directorio del sistema.
- **GNU tar y bsdtar son distintos.** macOS usa bsdtar: no tiene `--delete`, y algunas opciones largas difieren. Ejecuta `tar --help` en la máquina en la que estás. El mismo comando también puede comportarse de forma distinta entre los dos sistemas de una transferencia, así que prueba en ambos.
- **macOS agrega archivos de metadatos.** Los archivos tar creados en macOS pueden contener archivos `._` que guardan atributos extendidos. Son inofensivos en macOS y parecen basura en Linux. Definir `COPYFILE_DISABLE=1` antes del comando evita que se creen.
- **El envío como flujo no se puede reanudar.** Si la conexión se cae a la mitad, la canalización se detiene y empiezas de nuevo. Para árboles muy grandes, o para sincronizaciones repetidas, `rsync` sobre SSH envía solo lo que cambió y puede reanudarse.
- **No omitas la comprobación después de una transferencia.** Un archivo tar puede dañarse sin que haya ningún error durante la copia. Comparar sumas de verificación toma segundos.
- **No pongas secretos en archivos tar que compartes.** Los archivos tar conservan el contenido de los archivos exactamente, incluidas llaves, archivos `.env` y el historial del shell. Lista el archivo tar y revísalo antes de enviarlo.

## Referencias

- Manual de GNU tar: https://www.gnu.org/software/tar/manual/tar.html
- Manual de GNU tar, "Operations" (crear, agregar, actualizar, eliminar, comparar): https://www.gnu.org/software/tar/manual/html_node/Operations.html
- Manual de GNU gzip: https://www.gnu.org/software/gzip/manual/gzip.html
- `man tar`, `man gzip` y `man ssh` en tu sistema

[Return to main page]({{site.baseurl}}/)
