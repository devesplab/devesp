---

layout: default
title: lsof
permalink: /lsof-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 6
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

## Encuentra qué proceso usa un archivo o un puerto con lsof

<!-- Wed 2026Nov25 23:23:12 PST  
Tags ......: lsof, linux, troubleshooting, networking, processes, devops  
Aplica a : lsof 4.x en Linux y macOS (los ejemplos se ejecutaron con lsof 4.95 en Ubuntu)   -->

Aprende a usar lsof para ver qué procesos tienen abierto un archivo, un directorio, un puerto o una conexión de red: leer su salida, encontrar qué retiene un puerto o un archivo ocupado, detectar archivos borrados que siguen usando espacio en disco, contar los archivos abiertos por proceso y usar lsof de forma segura en scripts.

Tarde o temprano todo ingeniero de DevOps se encuentra con las mismas preguntas. "Address already in use": ¿quién tiene mi puerto? "Device is busy": ¿quién me impide desmontar este disco? "El disco está lleno, pero no encuentro los archivos grandes": ¿adónde se fue el espacio? "Too many open files": ¿qué proceso tiene una fuga? Las cuatro tienen una sola respuesta: **mirar qué tiene abierto cada proceso**. `lsof` (el nombre viene de "list open files", es decir, "listar archivos abiertos") hace exactamente eso. En Linux y macOS casi todo lo que toca un programa es un archivo de alguna clase: un log, un directorio, una tubería, una conexión de red. Por eso una sola herramienta puede responder todas estas preguntas. Este artículo parte de cero y usa un pequeño programa de práctica que ejecutas en tu propia máquina, así que cada ejemplo se puede repetir con seguridad y no se toca ningún servicio real.

## Requisitos previos

- Linux o macOS, y una terminal.
- `lsof` instalado. Comprueba:

  ```bash
  lsof -v 2>&1 | sed -n 1,2p
  ```

  Salida de ejemplo:

  ```text
  lsof version information:
      revision: 4.95.0
  ```

  (`lsof -v` imprime la información de su versión en el flujo de errores, por eso el comando de arriba agrega `2>&1`.) Si no se encuentra el comando, instálalo:

  ```bash
  sudo apt install lsof       # Debian, Ubuntu

  sudo dnf install lsof       # Fedora, RHEL family
  ```

  macOS ya incluye `lsof`.
- `python3` para el programa de práctica de más abajo. La mayoría de los sistemas lo tienen.
- No hace falta conexión a internet. Todo se ejecuta en tu propia máquina, como usuario normal.
- Una nota sobre permisos: como usuario normal, `lsof` muestra solo **tus propios** procesos. Para ver todos los procesos de la máquina necesitas `sudo` (mira la sección sobre otros usuarios).

## Contexto

### Qué hace lsof

Todo programa en ejecución (un **proceso**) mantiene una lista de las cosas que tiene abiertas. Cada entrada de esa lista tiene un número pequeño, llamado **descriptor de archivo** (FD). Una "cosa" puede ser un archivo regular, un directorio, una tubería, un dispositivo o un socket de red. `lsof` lee esas listas e imprime una fila por cada elemento abierto. Después puedes filtrar las filas por proceso, por usuario, por nombre de archivo o por puerto de red.

```text
┌─────────────────────────────────────────────────────────────────────┐
│ (1) Un programa abre un archivo, un directorio o un socket          │
└──────────────────────────────────┬──────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│ (2) El kernel lo anota en la lista de archivos abiertos del proceso │
└──────────────────────────────────┬──────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│ (3) lsof lee esas listas de los procesos que puede ver              │
└──────────────────────────────────┬──────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│ (4) lsof aplica tus filtros (-p, -u, -i, un nombre de archivo ...)  │
└──────────────────────────────────┬──────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│ (5) lsof imprime una fila por cada archivo abierto que coincide     │
└─────────────────────────────────────────────────────────────────────┘
```

Con esto es fácil hacer dos preguntas: "¿qué tiene abierto este proceso?" y la inversa, "¿qué procesos tienen abierto este archivo o este puerto?". La segunda es la que hace tan útil a lsof en la solución de problemas.

### Cómo leer una fila

```text
┌──────────┬───────────────────────────────────────────────────────────┬─────────────────────────────────┐
│ Columna  │ Significado                                               │ Ejemplo                         │
╞══════════╪═══════════════════════════════════════════════════════════╪═════════════════════════════════╡
│ COMMAND  │ nombre del programa (primeros 9 caracteres)               │ python3                         │
├──────────┼───────────────────────────────────────────────────────────┼─────────────────────────────────┤
│ PID      │ ID del proceso                                            │ 7483                            │
├──────────┼───────────────────────────────────────────────────────────┼─────────────────────────────────┤
│ USER     │ el usuario que ejecuta el proceso                         │ jdoe                            │
├──────────┼───────────────────────────────────────────────────────────┼─────────────────────────────────┤
│ FD       │ descriptor de archivo: para qué se usa el archivo         │ 3w                              │
├──────────┼───────────────────────────────────────────────────────────┼─────────────────────────────────┤
│ TYPE     │ tipo de archivo                                           │ REG                             │
├──────────┼───────────────────────────────────────────────────────────┼─────────────────────────────────┤
│ DEVICE   │ números de dispositivo, o el ID de un socket              │ 0,135                           │
├──────────┼───────────────────────────────────────────────────────────┼─────────────────────────────────┤
│ SIZE/OFF │ tamaño del archivo, o el desplazamiento dentro de él      │ 5000000                         │
├──────────┼───────────────────────────────────────────────────────────┼─────────────────────────────────┤
│ NODE     │ número de inodo, o el protocolo de un socket              │ 2238638                         │
├──────────┼───────────────────────────────────────────────────────────┼─────────────────────────────────┤
│ NAME     │ el nombre del archivo, o los dos extremos de una conexión │ /home/jdoe/lsoflab/work/app.log │
└──────────┴───────────────────────────────────────────────────────────┴─────────────────────────────────┘
```

Esta es una fila del programa de práctica que iniciarás más abajo:

```text
python3 7483 jdoe    3w   REG   0,135       15 2238638 /home/jdoe/lsoflab/work/app.log
```

Léela de izquierda a derecha: el programa `python3`, proceso 7483, ejecutado por `jdoe`, tiene abierto el descriptor de archivo `3` para escritura (`w`), el archivo es un archivo regular (`REG`) y su nombre es `app.log`.

### La columna FD

La columna FD te dice **cómo** se usa el archivo. Algunos valores son letras, no números:

```text
┌─────────────┬───────────────────────────────────────────────────────┬─────────────────────────────────┐
│ Valor de FD │ Qué es                                                │ Ejemplo                         │
╞═════════════╪═══════════════════════════════════════════════════════╪═════════════════════════════════╡
│ cwd         │ el directorio de trabajo actual del proceso           │ cwd DIR /home/jdoe/lsoflab/work │
├─────────────┼───────────────────────────────────────────────────────┼─────────────────────────────────┤
│ rtd         │ el directorio raíz del proceso                        │ rtd DIR /                       │
├─────────────┼───────────────────────────────────────────────────────┼─────────────────────────────────┤
│ txt         │ el archivo del programa que se está ejecutando        │ txt REG /usr/bin/python3.12     │
├─────────────┼───────────────────────────────────────────────────────┼─────────────────────────────────┤
│ mem         │ una biblioteca o archivo mapeado en memoria           │ mem REG .../libc.so.6           │
├─────────────┼───────────────────────────────────────────────────────┼─────────────────────────────────┤
│ 0, 1, 2     │ entrada estándar, salida estándar y error estándar    │ 1w CHR /dev/null                │
├─────────────┼───────────────────────────────────────────────────────┼─────────────────────────────────┤
│ 3, 4, 5 ... │ archivos y sockets que el programa abrió por sí mismo │ 4u IPv4 ... (LISTEN)            │
├─────────────┼───────────────────────────────────────────────────────┼─────────────────────────────────┤
│ r, w, u     │ después del número: lectura, escritura, o ambas       │ 3w = abierto para escritura     │
└─────────────┴───────────────────────────────────────────────────────┴─────────────────────────────────┘
```

La letra después de un número es el modo de acceso. `3w` significa que el descriptor de archivo 3 está abierto para escritura, `0r` significa que el descriptor 0 está abierto para lectura, y `4u` significa que el descriptor 4 está abierto para ambas.

### La columna TYPE

```text
┌─────────────┬──────────────────────────────┬─────────────────────────────────┐
│ TYPE        │ Qué es                       │ NAME de ejemplo                 │
╞═════════════╪══════════════════════════════╪═════════════════════════════════╡
│ REG         │ archivo regular              │ /home/jdoe/lsoflab/work/app.log │
├─────────────┼──────────────────────────────┼─────────────────────────────────┤
│ DIR         │ directorio                   │ /home/jdoe/lsoflab/work         │
├─────────────┼──────────────────────────────┼─────────────────────────────────┤
│ CHR         │ dispositivo de caracteres    │ /dev/null                       │
├─────────────┼──────────────────────────────┼─────────────────────────────────┤
│ FIFO        │ tubería                      │ pipe                            │
├─────────────┼──────────────────────────────┼─────────────────────────────────┤
│ IPv4 / IPv6 │ socket de red                │ TCP 127.0.0.1:9090 (LISTEN)     │
├─────────────┼──────────────────────────────┼─────────────────────────────────┤
│ unix        │ socket local entre programas │ /run/app.sock                   │
└─────────────┴──────────────────────────────┴─────────────────────────────────┘
```

### lsof comparado con otras herramientas

- `ss` (Linux) y `netstat` listan solo conexiones de red. `ss -ltnp` muestra qué programa escucha en cada puerto, y suele ser la comprobación más rápida para puertos. `lsof` es mejor cuando además quieres archivos, directorios o archivos borrados.
- `fuser` responde una pregunta más acotada ("¿qué procesos usan este archivo?") e imprime solo PIDs.
- `ps` lista procesos, pero no lo que tienen abierto.

## Procedimiento

### Prepara el programa de práctica

Los ejemplos usan un pequeño programa de Python. Abre un archivo de log, escucha en un puerto TCP y crea un archivo temporal que no tiene nombre en disco. Eso te da todos los tipos de archivo para mirar. No hace nada más y se detiene cuando tú lo detienes.

1. Crea un directorio de trabajo y guarda este archivo como `holder.py` en `~/lsoflab`.

   ```bash
   mkdir -p ~/lsoflab/work && cd ~/lsoflab
   ```

   ```python
   import os, socket, sys, tempfile, time

   logname = sys.argv[1] if len(sys.argv) > 1 else "app.log"
   log = open(logname, "a")
   log.write("holder started\n"); log.flush()

   srv = socket.socket()
   srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
   srv.bind(("127.0.0.1", 9090))
   srv.listen(5)

   scratch = tempfile.TemporaryFile()      # a file with no name on disk
   scratch.write(b"x" * 5_000_000); scratch.flush()

   while True:
       time.sleep(5)
   ```

2. Inícialo en segundo plano desde el directorio `work` y anota el PID.

   ```bash
   cd ~/lsoflab/work

   python3 ../holder.py app.log &

   echo $!
   ```

   Salida de ejemplo:

   ```text
   7483
   ```

   El PID en tu máquina será distinto: usa el tuyo donde los ejemplos dicen `7483`. Cuando termines todo el artículo, detén el programa con `kill 7483`.

### Mira un proceso

1. Lista todo lo que el proceso tiene abierto. Las primeras filas son el directorio y el archivo del programa; el resto son bibliotecas y los archivos que abrió. El comando de abajo conserva solo las primeras 8 líneas.

   ```bash
   lsof -p 7483 | head -8
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF    NODE NAME
   python3 7483 jdoe  cwd    DIR   0,135     4096 2238636 /home/jdoe/lsoflab/work
   python3 7483 jdoe  rtd    DIR   0,135     4096 2228274 /
   python3 7483 jdoe  txt    REG   0,135  7845048 2228791 /usr/bin/python3.12
   python3 7483 jdoe  mem    REG   0,135   198584  306407 /usr/lib/aarch64-linux-gnu/liblzma.so.5.4.5
   python3 7483 jdoe  mem    REG   0,135    69352 2229872 /usr/lib/python3.12/lib-dynload/_lzma.cpython-312-aarch64-linux-gnu.so
   python3 7483 jdoe  mem    REG   0,135    70504  306365 /usr/lib/aarch64-linux-gnu/libbz2.so.1.0.4
   python3 7483 jdoe  mem    REG   0,135    68688 2229855 /usr/lib/python3.12/lib-dynload/_bz2.cpython-312-aarch64-linux-gnu.so
   ```

   `-p` recibe un PID. El listado completo tiene 21 líneas, sobre todo filas `mem` de bibliotecas.

2. Conserva solo los archivos que el programa abrió por sí mismo, con `-d` (descriptor de archivo) y `-a` (AND). Volverás a ver `-a` más abajo; aquí significa "este PID **y** estos descriptores".

   ```bash
   lsof -a -p 7483 -d 0-9
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE DEVICE SIZE/OFF    NODE NAME
   python3 7483 jdoe    0r   CHR    1,3      0t0       5 /dev/null
   python3 7483 jdoe    1w   CHR    1,3      0t0       5 /dev/null
   python3 7483 jdoe    2w   CHR    1,3      0t0       5 /dev/null
   python3 7483 jdoe    3w   REG  0,135       15 2238638 /home/jdoe/lsoflab/work/app.log
   python3 7483 jdoe    4u  IPv4 3564605      0t0     TCP localhost:9090 (LISTEN)
   python3 7483 jdoe    5u   REG  0,135  5000000 2238642 /tmp/#2238642 (deleted)
   ```

   Ahora cada fila tiene un significado. Los descriptores de archivo 0, 1 y 2 son la entrada, la salida y el error estándar, aquí conectados a `/dev/null` porque el programa corre en segundo plano. El descriptor 3 es el archivo de log, el 4 es el puerto en escucha y el 5 es el archivo temporal sin nombre (`(deleted)`). Recuerda esa última fila: vuelve a aparecer en la sección sobre el espacio en disco.

3. Muestra solo el directorio y el archivo del programa con `-d cwd,txt`.

   ```bash
   lsof -a -p 7483 -d cwd,txt
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE DEVICE SIZE/OFF    NODE NAME
   python3 7483 jdoe  cwd    DIR  0,135     4096 2238636 /home/jdoe/lsoflab/work
   python3 7483 jdoe  txt    REG  0,135  7845048 2228791 /usr/bin/python3.12
   ```

4. Mira cómo ve lsof una **redirección**. Una redirección de la shell como `> out.txt` simplemente conecta los descriptores de archivo 1 y 2 a un archivo.

   ```bash
   sleep 30 > out.txt 2>&1 &

   lsof -a -p $! -d 0,1,2
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE DEVICE SIZE/OFF    NODE NAME
   sleep   7594 jdoe    0r   CHR    1,3      0t0       5 /dev/null
   sleep   7594 jdoe    1w   REG  0,135        0 2238651 /home/jdoe/lsoflab/work/out.txt
   sleep   7594 jdoe    2w   REG  0,135        0 2238651 /home/jdoe/lsoflab/work/out.txt
   ```

   Tanto la salida (1) como los errores (2) van al mismo archivo. (En una terminal, los mismos descriptores de un comando normal apuntarían a un dispositivo de terminal como `/dev/pts/0`.) `$!` es el PID del último comando en segundo plano.

### Opciones comunes

```text
┌────────────────────┬─────────────────────────────────────────────────┬─────────────────────────┐
│ Opción             │ Qué hace                                        │ Ejemplo                 │
╞════════════════════╪═════════════════════════════════════════════════╪═════════════════════════╡
│ -p PID             │ archivos abiertos por este proceso              │ lsof -p 7483            │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -u USER            │ archivos abiertos por este usuario              │ lsof -u jdoe            │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -c NAME            │ procesos cuyo comando empieza con NAME          │ lsof -c python3         │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ FILE               │ procesos que tienen este archivo abierto        │ lsof /var/log/app.log   │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ +D DIR             │ archivos abiertos en cualquier parte bajo DIR   │ lsof +D /var/log        │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -i                 │ archivos de red (sockets)                       │ lsof -i                 │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -i :PORT           │ archivos de red en este puerto                  │ lsof -i :9090           │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -iTCP -sTCP:LISTEN │ solo puertos TCP en escucha                     │ lsof -iTCP -sTCP:LISTEN │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -d LIST            │ solo estos descriptores de archivo              │ lsof -d 0-9             │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -a                 │ combina los filtros con AND (por defecto es OR) │ lsof -a -u jdoe -i      │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -n                 │ no resuelve nombres de host (más rápido)        │ lsof -n -i              │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -P                 │ no convierte los números de puerto en nombres   │ lsof -P -i              │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -t                 │ imprime solo los PID                            │ lsof -t -i :9090        │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ +L1                │ archivos con menos de 1 enlace (borrados)       │ lsof +L1                │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -F                 │ salida para programas, un campo por línea       │ lsof -F pcn -p 7483     │
├────────────────────┼─────────────────────────────────────────────────┼─────────────────────────┤
│ -r N               │ repite cada N segundos                          │ lsof -r 2 -i :9090      │
└────────────────────┴─────────────────────────────────────────────────┴─────────────────────────┘
```

Puedes combinar opciones cortas (`-nP`), pero las opciones que reciben un valor deben ir seguidas de él (`-p 7483`, `-u jdoe`). Pon un espacio antes del valor para evitar sorpresas.

### Encuentra qué procesos usan un archivo o un directorio

1. Pregunta quién tiene un archivo abierto dando su nombre.

   ```bash
   lsof ~/lsoflab/work/app.log
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE DEVICE SIZE/OFF    NODE NAME
   python3 7483 jdoe    3w   REG  0,135       15 2238638 /home/jdoe/lsoflab/work/app.log
   ```

   Esta es la respuesta a "¿quién está escribiendo en este log?" y "¿quién me impide cambiar este archivo?".

2. Pregunta por todo un árbol de directorios con `+D`. Esta es la respuesta a "device is busy" cuando no puedes desmontar un disco: ejecútalo sobre el punto de montaje.

   ```bash
   lsof +D ~/lsoflab/work
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE DEVICE SIZE/OFF    NODE NAME
   python3 7483 jdoe  cwd    DIR  0,135     4096 2238636 /home/jdoe/lsoflab/work
   python3 7483 jdoe    3w   REG  0,135       15 2238638 /home/jdoe/lsoflab/work/app.log
   bash    7497 jdoe  cwd    DIR  0,135     4096 2238636 /home/jdoe/lsoflab/work
   lsof    7521 jdoe  cwd    DIR  0,135     4096 2238636 /home/jdoe/lsoflab/work
   lsof    7522 jdoe  cwd    DIR  0,135     4096 2238636 /home/jdoe/lsoflab/work
   ```

   Fíjate en las filas `cwd`. Un proceso cuyo **directorio actual** está dentro del árbol también lo mantiene ocupado, aunque no tenga ningún archivo abierto. Aquí es tu propia shell (`bash`): si te quedas dentro de un directorio, no puedes desmontarlo. Las dos filas `lsof` son el propio lsof, porque se inició desde este directorio. `+D` recorre todo el árbol y puede ser lento en uno grande; `+d DIR` mira solo los archivos que están directamente dentro del directorio.

### Encuentra qué proceso usa un puerto de red

1. Lista todos los archivos de red. Agrega `-n` (sin nombres de host) y `-P` (sin nombres de puerto) para que lsof no espere al DNS y muestre números simples.

   ```bash
   lsof -nP -i
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7483 jdoe    4u  IPv4 3564605      0t0  TCP 127.0.0.1:9090 (LISTEN)
   ```

   Sin `-n` y `-P`, la misma fila muestra `localhost:9090`; además lsof le pide al sistema que convierta nombres y puertos en palabras, lo que puede ser lento. Para solucionar problemas casi siempre quieres `-nP`.

2. Muestra solo los puertos TCP que están **en escucha**. Es la respuesta rápida a "¿qué servicios corren en esta máquina?".

   ```bash
   lsof -nP -iTCP -sTCP:LISTEN
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7483 jdoe    4u  IPv4 3564605      0t0  TCP 127.0.0.1:9090 (LISTEN)
   ```

   `-iTCP` selecciona TCP; `-sTCP:LISTEN` selecciona el estado. Otros estados que encontrarás son `ESTABLISHED` (una conexión activa), `TIME_WAIT` y `CLOSE_WAIT`.

3. Pregunta por un puerto con `-i :PORT`.

   ```bash
   lsof -nP -i :9090
   ```

   Ahora conecta un segundo programa al puerto. Este cliente de una línea corre en segundo plano, espera ocho segundos y luego termina:

   ```bash
   python3 -c 'import socket,time; c=socket.create_connection(("127.0.0.1",9090)); time.sleep(8)' &

   lsof -nP -i :9090
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7483 jdoe    4u  IPv4 3564605      0t0  TCP 127.0.0.1:9090 (LISTEN)
   python3 7541 jdoe    3u  IPv4 3563342      0t0  TCP 127.0.0.1:57444->127.0.0.1:9090 (ESTABLISHED)
   ```

   La segunda fila es el cliente. La flecha `->` muestra los dos extremos de una conexión: tu puerto a la izquierda (el 57444 lo eligió el sistema) y el servidor a la derecha. Así ves **quién está conectado** a un servicio. Para ver solo las conexiones activas, agrega `-sTCP:ESTABLISHED`:

   ```bash
   lsof -nP -iTCP:9090 -sTCP:ESTABLISHED
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7634 jdoe    3u  IPv4 3564087      0t0  TCP 127.0.0.1:35370->127.0.0.1:9090 (ESTABLISHED)
   ```

   (Esta ejecución tuvo otro cliente, así que el PID y el puerto son distintos de los de arriba.)

4. Resuelve **"Address already in use"**. Intenta iniciar un segundo programa en el mismo puerto:

   ```bash
   python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",9090))' 2>&1 | tail -1
   ```

   Salida de ejemplo:

   ```text
   OSError: [Errno 98] Address already in use
   ```

   Pregunta quién lo tiene:

   ```bash
   lsof -nP -iTCP:9090 -sTCP:LISTEN
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7483 jdoe    4u  IPv4 3564605      0t0  TCP 127.0.0.1:9090 (LISTEN)
   ```

   El proceso, su PID y su usuario están ahí. Ahora puedes decidir: detenerlo, o elegir otro puerto.

5. Compara con `ss`, la herramienta de Linux para conexiones de red. Da la misma respuesta para puertos:

   ```bash
   ss -ltnp 'sport = :9090'
   ```

   Salida de ejemplo:

   ```text
   State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess
   LISTEN 2      5          127.0.0.1:9090      0.0.0.0:*    users:(("python3",pid=7483,fd=4))
   ```

   Usa `ss` para una comprobación rápida de puertos en Linux. Usa `lsof` cuando además quieras archivos, o cuando trabajes en macOS, que no tiene `ss`.

6. Mira cómo cambia la respuesta. `-r N` repite el comando cada N segundos. Pulsa Ctrl+C para detenerlo.

   ```bash
   lsof -nP -i :9090 -r 1
   ```

   Salida de ejemplo (recortada):

   ```text
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7483 jdoe    4u  IPv4 3564605      0t0  TCP 127.0.0.1:9090 (LISTEN)
   python3 7541 jdoe    3u  IPv4 3563342      0t0  TCP 127.0.0.1:57444->127.0.0.1:9090 (ESTABLISHED)
   =======
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7483 jdoe    4u  IPv4 3564605      0t0  TCP 127.0.0.1:9090 (LISTEN)
   python3 7541 jdoe    3u  IPv4 3563342      0t0  TCP 127.0.0.1:57444->127.0.0.1:9090 (ESTABLISHED)
   =======
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7483 jdoe    4u  IPv4 3564605      0t0  TCP 127.0.0.1:9090 (LISTEN)
   =======
   ...
   ```

   La línea `=======` separa una ejecución de la siguiente. En las dos primeras ejecuciones el cliente está conectado; en la tercera ya se desconectó, así que solo queda el que escucha.

### Filtra por usuario o por comando, y la trampa del AND

1. Muestra lo que tiene abierto un usuario, o un comando.

   ```bash
   lsof -nP -u jdoe -a -i

   lsof -nP -a -c python3 -i
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7483 jdoe    4u  IPv4 3564605      0t0  TCP 127.0.0.1:9090 (LISTEN)
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7483 jdoe    4u  IPv4 3564605      0t0  TCP 127.0.0.1:9090 (LISTEN)
   ```

   `-c python3` coincide con todo proceso cuyo comando **empieza con** `python3`.

2. Conoce la sorpresa más común de lsof: **por defecto, los filtros se combinan con OR**, no con AND. `lsof -u jdoe -i :9090` no significa "los archivos de jdoe en el puerto 9090". Significa "todos los archivos de jdoe, **más** todo lo que esté en el puerto 9090". Agrega `-a` para exigir ambas condiciones.

   ```text
   ┌──────────────────────────┬─────────────────────────────────────────────────────────┬──────────────────────────┐
   │ Comando                  │ Cómo se combinan los filtros                            │ Líneas en el laboratorio │
   ╞══════════════════════════╪═════════════════════════════════════════════════════════╪══════════════════════════╡
   │ lsof -u jdoe -i :9090    │ OR: todos los archivos de jdoe, más los del puerto 9090 │ 91                       │
   ├──────────────────────────┼─────────────────────────────────────────────────────────┼──────────────────────────┤
   │ lsof -u jdoe -a -i :9090 │ AND: solo los archivos de jdoe en el puerto 9090        │ 3                        │
   └──────────────────────────┴─────────────────────────────────────────────────────────┴──────────────────────────┘
   ```

   ```bash
   lsof -u jdoe -i :9090 | wc -l

   lsof -u jdoe -a -i :9090 | wc -l
   ```

   Salida de ejemplo:

   ```text
   91
   3
   ```

   El primer comando imprimió 91 líneas en la máquina de práctica (todo lo que `jdoe` tenía abierto), el segundo solo 3 (el encabezado, el que escucha y la conexión del cliente que existía en ese momento). Cuando un resultado parece demasiado largo, un `-a` olvidado es lo primero que hay que revisar.

### Encuentra archivos borrados que siguen usando espacio en disco

Este es el caso clásico de "el disco está lleno pero no encuentro qué lo usa". En Linux, borrar un archivo elimina solo su **nombre**. Si un proceso todavía tiene el archivo abierto, los datos siguen en el disco hasta que ese proceso cierra el archivo o termina. `df` cuenta el espacio, pero `du` (que recorre los nombres) no puede encontrarlo.

```text
┌────────────────────────────────────────────────────────────────┐
│ (1) df dice que el disco está lleno                            │
└────────────────────────────────┬───────────────────────────────┘
                                 │
                                 ▼
┌────────────────────────────────────────────────────────────────┐
│ (2) du encuentra muchos menos datos de los que df informa      │
└────────────────────────────────┬───────────────────────────────┘
                                 │
                                 ▼
┌────────────────────────────────────────────────────────────────┐
│ (3) lsof +L1 lista archivos abiertos sin nombre en el disco    │
└────────────────────────────────┬───────────────────────────────┘
                                 │
                                 ▼
┌────────────────────────────────────────────────────────────────┐
│ (4) Anota el PID, el número de FD y el SIZE del archivo grande │
└────────────────────────────────┬───────────────────────────────┘
                                 │
                                 ▼
┌────────────────────────────────────────────────────────────────┐
│ (5) Reinicia el proceso, o trunca el archivo a través de /proc │
└────────────────────────────────────────────────────────────────┘
```

1. Lista los archivos abiertos que ya no tienen nombre, con `+L1` ("cantidad de enlaces menor que 1").

   ```bash
   lsof -nP +L1
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE DEVICE SIZE/OFF NLINK    NODE NAME
   python3 7483 jdoe    5u   REG  0,135  5000000     0 2238642 /tmp/#2238642 (deleted)
   ```

   Es el archivo temporal del programa de práctica: 5.000.000 bytes (la columna `SIZE/OFF`), retenido por el proceso 7483 en el descriptor de archivo 5. En un servidor real suele ser un archivo de log que se borró (o se rotó) mientras el servicio seguía escribiendo en él.

2. La solución limpia es **reiniciar o recargar el proceso** para que cierre el archivo. Cuando eso no es posible de inmediato, puedes vaciar el archivo a través del sistema de archivos `/proc`, que existe solo en Linux. La ruta es `/proc/PID/fd/FD`, con el PID y el número de FD del listado.

   ```bash
   truncate -s 0 /proc/7483/fd/5

   lsof -nP -a -p 7483 -d 5
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE DEVICE SIZE/OFF    NODE NAME
   python3 7483 jdoe    5u   REG  0,135        0 2238642 /tmp/#2238642 (deleted)
   ```

   El tamaño pasó de 5.000.000 a 0, y el espacio se devuelve. La fila sigue ahí porque el proceso todavía retiene el archivo (ahora vacío). Ejecuta esto solo cuando estés seguro de que los datos no hacen falta; no se puede deshacer.

### Encuentra una fuga de descriptores de archivo ("Too many open files")

Todo proceso tiene un límite de cuántos archivos puede mantener abiertos. Un programa que abre archivos y nunca los cierra (una **fuga**) termina alcanzando el límite y falla con "Too many open files". Contar las filas por proceso muestra quién está creciendo.

1. Inicia un programa de práctica que tiene una fuga a propósito: abre un archivo cada quinto de segundo y nunca lo cierra. Guárdalo como `leaker.py` y ejecútalo:

   ```python
   import time
   files = []
   n = 0
   while True:
       files.append(open("/dev/null"))   # opened and never closed: a leak
       n += 1
       time.sleep(0.2)
   ```

   ```bash
   python3 leaker.py &
   ```

2. Cuenta los archivos abiertos de cada proceso, ignorando al propio lsof. El comando `awk` omite el encabezado (`NR>1`) y las filas de `lsof`, e imprime el PID y el comando. `sort | uniq -c` cuenta las filas por proceso.

   ```bash
   lsof -n -u jdoe | awk 'NR>1 && $1!="lsof" {print $2, $1}' | sort | uniq -c | sort -rn | head -2

   sleep 3

   lsof -n -u jdoe | awk 'NR>1 && $1!="lsof" {print $2, $1}' | sort | uniq -c | sort -rn | head -2
   ```

   Salida de ejemplo:

   ```text
        24 7710 python3
        20 7483 python3
        40 7710 python3
        20 7483 python3
   ```

   El proceso 7483 (el programa de práctica) se queda en 20. El proceso 7710 (el que tiene la fuga) pasó de 24 a 40 en pocos segundos, y seguirá creciendo. Una cuenta que solo crece es la señal de una fuga.

3. Compara la cuenta con el límite. La fila `Max open files` muestra los límites suave y duro de un proceso, y `ulimit -n` muestra el límite de tu shell.

   ```bash
   grep "open files" /proc/7710/limits

   ulimit -n
   ```

   Salida de ejemplo:

   ```text
   Max open files            1048576              1048576              files     
   1048576
   ```

   El límite en esta máquina de práctica es alto; el tuyo puede ser mucho más bajo (compruébalo, no lo supongas). La solución de una fuga real está en el programa. Subir el límite solo retrasa el fallo. Detén el programa con la fuga con `kill 7710`.

### Usa lsof en scripts

`lsof` imprime un encabezado y muchas columnas, lo que es difícil de usar en un script. Estas opciones lo hacen apto para scripts.

1. `-t` imprime **solo los PID**, uno por línea, y nada más.

   ```bash
   lsof -t -i :9090
   ```

   Salida de ejemplo:

   ```text
   7483
   ```

2. **Códigos de salida:** `lsof` termina con 0 cuando encontró algo y con 1 cuando nada coincidió. Eso permite a un script usarlo en un `if`.

   ```bash
   lsof -i :9999; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   exit=1
   ```

   No hay salida porque nada usa el puerto 9999.

3. Escribe un script pequeño que te diga quién tiene un puerto. Guárdalo como `port-owner.sh`:

   ```bash
   #!/bin/bash
   # usage: port-owner.sh PORT
   port=$1
   pids=$(lsof -t -nP -iTCP:"$port" -sTCP:LISTEN)
   if [ -z "$pids" ]; then
     echo "port $port is free"; exit 0
   fi
   for p in $pids; do
     echo "port $port is held by pid $p: $(ps -o args= -p "$p")"
   done
   exit 1
   ```

   Hazlo ejecutable con `chmod +x port-owner.sh` y pruébalo con un puerto ocupado y uno libre:

   ```bash
   ./port-owner.sh 9090; echo "exit=$?"

   ./port-owner.sh 9999; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   port 9090 is held by pid 7483: python3 ../holder.py app.log
   exit=1
   port 9999 is free
   exit=0
   ```

   Un script de despliegue puede llamarlo antes de iniciar un servicio, y detenerse con un mensaje claro cuando el puerto está ocupado.

4. Detén lo que escuche en un puerto. Usa `-t` con `-sTCP:LISTEN`, y **mira primero**. Este ejemplo inicia un servidor de usar y tirar en el puerto 9092 para que no detengas nada importante.

   ```bash
   python3 -c 'import socket,time; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1",9092)); s.listen(5); time.sleep(300)' &

   lsof -nP -i :9092

   kill $(lsof -t -iTCP:9092 -sTCP:LISTEN)

   lsof -nP -i :9092; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
   python3 7628 jdoe    3u  IPv4 3565065      0t0  TCP 127.0.0.1:9092 (LISTEN)
   exit=1
   ```

   El primer listado encontró el proceso, el `kill` lo terminó, y el segundo listado no encontró nada (salida 1). El `-sTCP:LISTEN` importa: `-i :9092` a secas también coincide con todos los **clientes** conectados a ese puerto, y detendrías esos programas también.

5. `-F` imprime campos para que los analicen programas: un campo por línea, cada uno empieza con una letra (`p` PID, `c` comando, `f` descriptor de archivo, `n` nombre).

   ```bash
   lsof -a -p 7483 -d 3-5 -F pcfn
   ```

   Salida de ejemplo:

   ```text
   p7483
   cpython3
   f3
   n/home/jdoe/lsoflab/work/app.log
   f4
   nlocalhost:9090
   f5
   n/tmp/#2238642 (deleted)
   ```

   Esto es más fiable que cortar la salida normal con `awk`, porque los nombres de archivo pueden contener espacios.

### Otros usuarios y sudo

Como usuario normal, `lsof` muestra solo los procesos que son tuyos. Toma un servidor en escucha que pertenece a otro usuario. Este ejemplo supone que en tu máquina existe un segundo usuario llamado `deploy` (usa cualquier otro usuario que tengas). Inicia un servidor en escucha como ese usuario en el puerto 9091:

```bash
sudo -u deploy python3 -c 'import socket,time; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("0.0.0.0",9091)); s.listen(5); time.sleep(300)' &
```

Después búscalo como tu propio usuario:

```bash
lsof -nP -iTCP:9091 -sTCP:LISTEN; echo "exit=$?"

ss -ltnp 'sport = :9091'
```

Salida de ejemplo:

```text
exit=1
State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess
LISTEN 0      5            0.0.0.0:9091      0.0.0.0:*          
```

`lsof` no imprimió nada, como si el puerto no se usara. `ss` muestra que el puerto **sí** está en escucha, pero la columna del proceso está vacía, porque no puedes mirar dentro del proceso de otro usuario. Una fila ausente no significa "nadie lo usa": puede significar "no tengo permiso para verlo".

En una máquina normal, ejecútalo con `sudo` para verlo todo:

```bash
sudo lsof -nP -iTCP -sTCP:LISTEN
```

Este comando no se ejecuta aquí: la máquina de práctica es un contenedor, y los contenedores suelen quitar el permiso que deja incluso a root mirar dentro de los procesos de otro usuario. En un host normal, `sudo lsof` lista los programas de todos los usuarios. Ten cuidado también con `sudo` y `kill`: revisa primero el proceso y después deténlo.

### Ejemplos prácticos de DevOps

Estos necesitan un servicio real, así que no se muestra salida. Reemplaza los nombres y los puertos por los tuyos.

```bash
# Before a deploy: is the port free?
lsof -nP -iTCP:8080 -sTCP:LISTEN

# Which services listen on this server?
sudo lsof -nP -iTCP -sTCP:LISTEN

# How many clients are connected to the database port?
sudo lsof -nP -iTCP:5432 -sTCP:ESTABLISHED | wc -l

# Who has this log open (and is it a deleted one)?
sudo lsof /var/log/my-service/app.log

# Why can I not unmount this disk?
sudo lsof +D /mnt/data

# Disk full: what holds deleted files?
sudo lsof -nP +L1

# What did this process open before I stop it?
sudo lsof -p 4321 | less

# Is a process close to its file limit?
sudo ls /proc/4321/fd | wc -l
```

### Solución de problemas

Ve del síntoma a la comprobación:

- **"Address already in use":** `lsof -nP -iTCP:PORT -sTCP:LISTEN` muestra quién tiene el puerto.
- **"Device is busy" al desmontar:** `lsof +D /mount/point` muestra los procesos con archivos o un directorio actual ahí. Revisa también tu propia shell.
- **Disco lleno, pero `du` encuentra poco:** `lsof -nP +L1` muestra los archivos borrados que siguen abiertos.
- **"Too many open files":** cuenta las filas por proceso (mira la sección de la fuga) y compara con `ulimit -n` y `/proc/PID/limits`.
- **lsof no imprime nada:** puede que el proceso no sea tuyo (usa `sudo`), que los filtros estén mal combinados (usa `-a`), o que nada coincida (el código de salida es 1).
- **lsof es muy lento:** agrega `-n -P`, evita `+D` en árboles grandes, y prefiere un filtro específico a un `lsof` sin más.

## Verificación

Ejecuta esto en la práctica. Cada uno debería imprimir lo que se muestra.

```bash
lsof -nP -iTCP:9090 -sTCP:LISTEN

lsof -t -i :9090

lsof -a -p $(lsof -t -i :9090) -d 3

lsof -nP +L1

lsof -i :9999; echo "exit=$?"
```

Salida de ejemplo:

```text
COMMAND  PID USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
python3 7483 jdoe    4u  IPv4 3564605      0t0  TCP 127.0.0.1:9090 (LISTEN)
7483
COMMAND  PID USER   FD   TYPE DEVICE SIZE/OFF    NODE NAME
python3 7483 jdoe    3w   REG  0,135       15 2238638 /home/jdoe/lsoflab/work/app.log
COMMAND  PID USER   FD   TYPE DEVICE SIZE/OFF NLINK    NODE NAME
python3 7483 jdoe    5u   REG  0,135        0     0 2238642 /tmp/#2238642 (deleted)
exit=1
```

Si obtienes esto, puedes encontrar el proceso detrás de un puerto, listar lo que un proceso tiene abierto, detectar un archivo borrado que sigue abierto y distinguir "no se encontró nada" (salida 1) de un resultado. (El archivo temporal muestra un tamaño de 0 aquí porque la sección anterior lo vació.) Cuando termines, detén el programa de práctica:

```bash
kill 7483
```

## Advertencias

- **Sin `sudo` ves solo tus propios procesos.** Un resultado vacío puede significar "no visible para mí". `sudo lsof` muestra todo, y también puede mostrar información sensible, como nombres de archivo y conexiones de otros usuarios, así que úsalo solo para solucionar problemas.
- **Los filtros se combinan con OR por defecto.** Usa `-a` cuando quieras decir AND, y lee con cuidado el resultado cuando sea más largo de lo que esperas.
- **Usa `-n -P` para velocidad y una salida clara.** Sin ellos, lsof puede esperar al DNS y muestra nombres en lugar de números.
- **`+D` puede ser muy lento** en un árbol de directorios grande, y puede cargar brevemente una máquina ocupada. Prefiere un nombre de archivo, o `+d` (un nivel), cuando puedas.
- **`-i :PORT` también coincide con clientes, no solo con el servidor.** Agrega `-sTCP:LISTEN` antes de usar los PID para cualquier cosa.
- **Revisa antes de usar `kill`.** Lista siempre primero el proceso, lee su línea de comandos y usa `kill` simple (no `kill -9`) primero para que el programa pueda limpiar.
- **Truncar a través de `/proc` destruye datos.** No se puede deshacer, y algunos programas se comportan mal cuando su archivo se encoge debajo de ellos. Prefiere un reinicio o una recarga. La ruta `/proc` existe solo en Linux, no en macOS.
- **Un archivo borrado sigue usando espacio hasta que el proceso lo cierra.** Borrar un log grande en el que un servicio todavía escribe no libera el espacio. Rota los logs con un método que le diga al servicio que vuelva a abrir su archivo.
- **Subir el límite de archivos abiertos esconde una fuga.** No la arregla.
- **La salida cambia entre sistemas.** El ancho de las columnas, los valores de `DEVICE` y algunos detalles difieren en macOS y entre versiones de lsof. Revisa `lsof -v` y `man lsof`.
- **El programa de práctica es solo para aprender.** Escucha en `127.0.0.1` (tu propia máquina). Deténlo cuando termines.

## Referencias

- Proyecto lsof: https://github.com/lsof-org/lsof
- Manual de `lsof(8)`: https://manpages.ubuntu.com/manpages/noble/man8/lsof.8.html
- Manual de `proc(5)` (los archivos `/proc/PID/fd` y `limits`): https://manpages.ubuntu.com/manpages/noble/man5/proc.5.html
- Manual de `ss(8)`: https://manpages.ubuntu.com/manpages/noble/man8/ss.8.html

[Return to main page]({{site.baseurl}}/)
