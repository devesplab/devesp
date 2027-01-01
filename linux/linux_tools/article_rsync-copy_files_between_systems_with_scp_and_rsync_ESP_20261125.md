---

layout: default
title: scp y rsync
permalink: /scp-rsync-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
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

## Copia archivos entre sistemas con scp y rsync

<!-- Wed 2026Nov25 23:34:28 PST
Tags ......: rsync, scp, ssh, file-transfer, backup, devops  
Aplica a : OpenSSH scp 9.x y rsync 3.x en Linux y macOS (los ejemplos se ejecutaron con rsync 3.2.7 y OpenSSH 9.6 en Ubuntu)   -->

Aprende a copiar archivos y carpetas entre sistemas por SSH con scp y rsync: cuándo usar cada uno, la sintaxis de las rutas, la regla de la barra final, los simulacros, cómo excluir archivos, replicar una carpeta, reanudar transferencias grandes, los códigos de salida, y cómo usarlos de forma segura en scripts y cron.

Mover archivos entre máquinas es parte de casi toda tarea de DevOps: desplegar una compilación, recoger logs, respaldar una carpeta, copiar una configuración. Dos comandos hacen casi todo, y ambos viajan por SSH, así que usan los mismos accesos, claves y cifrado que ya tienes. `scp` es el simple: copia lo que nombras, siempre. `rsync` es el inteligente: compara ambos lados y envía solo lo que cambió, puede reanudar una transferencia interrumpida y puede replicar una carpeta de forma exacta. Este artículo es un complemento del artículo de tar, que muestra cómo empaquetar muchos archivos en uno solo; aquí los archivos viajan tal como están. Parte de cero y usa una pequeña carpeta de ejemplo, así que cada ejemplo se puede repetir con seguridad.

## Requisitos previos

- Linux o macOS, y una terminal. Comprueba las herramientas:

  ```bash
  rsync --version | head -1

  ssh -V
  ```

  Salida de ejemplo:

  ```text
  rsync  version 3.2.7  protocol version 31
  OpenSSH_9.6p1 Ubuntu-3ubuntu13.20, OpenSSL 3.0.13 30 Jan 2024
  ```

  `scp` viene con OpenSSH, así que si `ssh` funciona, `scp` también. Si falta `rsync`, instálalo:

  ```bash
  sudo apt install rsync      # Debian, Ubuntu

  sudo dnf install rsync      # Fedora, RHEL family

  brew install rsync          # macOS with Homebrew
  ```

  `rsync` debe estar instalado en **ambos** sistemas, porque en cada extremo se ejecuta una copia de `rsync`. macOS trae su propio `rsync`, más antiguo o construido de otra forma; si una opción de este artículo es rechazada, instala la versión actual con Homebrew.
- Dos sistemas que se alcancen entre sí por SSH, y una cuenta de usuario en ambos. Este artículo los llama system1 (donde ejecutas los comandos) y system2 (el destino, `system2.example.com`). Se supone un acceso SSH con clave, para que ningún aviso de contraseña interrumpa una transferencia. Si todavía no tienes una clave:

  ```bash
  ssh-keygen -t ed25519

  ssh-copy-id jdoe@system2.example.com

  ssh jdoe@system2.example.com 'echo connected'
  ```

  Salida de ejemplo:

  ```text
  connected
  ```

  La primera vez que te conectas, SSH muestra la huella del servidor y te pide confirmarla. Compárala con una fuente de confianza antes de escribir `yes`.
- ¿Solo tienes una máquina? Igual puedes practicar. Haz que el nombre `system2.example.com` apunte a tu propia máquina (esto edita un archivo del sistema; quita la línea cuando termines) y comprueba que su servidor SSH esté en marcha:

  ```bash
  echo "127.0.0.1 system2.example.com" | sudo tee -a /etc/hosts
  ```

  Después todos los ejemplos de abajo funcionan tal como están escritos, con tu máquina en los dos papeles. Los archivos de verdad viajan por SSH.
- Permiso de escritura en un directorio de pruebas en ambos sistemas. La siguiente sección crea los archivos de ejemplo.

## Contexto

### Qué hacen scp y rsync

Ambos comandos copian archivos entre dos lugares. Cada lugar es una carpeta de esta máquina o una carpeta de otra máquina a la que se llega por SSH.

- **scp** (secure copy) copia los archivos que nombras. Siempre envía el archivo completo, y reemplaza sin avisar un archivo que ya existe en el destino.
- **rsync** (remote sync) primero mira qué hay ya en el destino. Omite los archivos que coinciden, y de un archivo que cambió envía solo las partes que difieren. Eso hace rápidas las copias repetidas, y seguro empezar de nuevo después de una interrupción.
- **sftp** es una sesión interactiva para explorar y luego traer o subir archivos.

```text
┌────────────────────────────────────────────────┬───────────────────────┬──────────────────────────────────────────────┐
│ Quieres ...                                    │ Usa                   │ Por qué                                      │
╞════════════════════════════════════════════════╪═══════════════════════╪══════════════════════════════════════════════╡
│ copiar un archivo una vez                      │ scp                   │ el comando más corto                         │
├────────────────────────────────────────────────┼───────────────────────┼──────────────────────────────────────────────┤
│ copiar una carpeta por primera vez             │ scp -r o rsync -a     │ sirven los dos                               │
├────────────────────────────────────────────────┼───────────────────────┼──────────────────────────────────────────────┤
│ repetir una copia y enviar solo los cambios    │ rsync -a              │ omite los archivos que coinciden             │
├────────────────────────────────────────────────┼───────────────────────┼──────────────────────────────────────────────┤
│ reanudar una transferencia grande interrumpida │ rsync --partial       │ continúa donde se detuvo                     │
├────────────────────────────────────────────────┼───────────────────────┼──────────────────────────────────────────────┤
│ replicar una carpeta exactamente               │ rsync -a --delete     │ elimina los archivos sobrantes en el destino │
├────────────────────────────────────────────────┼───────────────────────┼──────────────────────────────────────────────┤
│ dejar algunos archivos fuera                   │ rsync --exclude       │ scp no tiene opción de exclusión             │
├────────────────────────────────────────────────┼───────────────────────┼──────────────────────────────────────────────┤
│ explorar y luego traer o subir archivos        │ sftp                  │ sesión interactiva                           │
├────────────────────────────────────────────────┼───────────────────────┼──────────────────────────────────────────────┤
│ enviar un árbol en flujo sin archivo temporal  │ tar por tubería a ssh │ mira el artículo de tar                      │
└────────────────────────────────────────────────┴───────────────────────┴──────────────────────────────────────────────┘
```

Una nota sobre las versiones de `scp`: desde OpenSSH 9.0, `scp` usa por dentro el protocolo SFTP por defecto, en lugar del protocolo `scp` antiguo. Para el uso diario no notarás el cambio. El protocolo antiguo tenía debilidades conocidas (las notas de la versión de OpenSSH las explican), y `scp -O` todavía lo pide cuando debes hablar con un servidor antiguo.

### Cómo escribir los dos lados de una copia

Ambos comandos usan el mismo patrón: `command SOURCE TARGET`. Una ruta en otra máquina se escribe con dos puntos.

```text
┌────────────────┬───────────────────────────────────────────────────┬──────────────────────────────────┐
│ Forma          │ Significado                                       │ Ejemplo                          │
╞════════════════╪═══════════════════════════════════════════════════╪══════════════════════════════════╡
│ PATH           │ un archivo o carpeta en esta máquina              │ site/index.html                  │
├────────────────┼───────────────────────────────────────────────────┼──────────────────────────────────┤
│ host:PATH      │ en el host remoto, con el mismo nombre de usuario │ system2.example.com:backup/      │
├────────────────┼───────────────────────────────────────────────────┼──────────────────────────────────┤
│ user@host:PATH │ en el host remoto, como ese usuario               │ jdoe@system2.example.com:backup/ │
├────────────────┼───────────────────────────────────────────────────┼──────────────────────────────────┤
│ PATH relativo  │ relativo a la carpeta personal remota             │ xferlab-remote/                  │
├────────────────┼───────────────────────────────────────────────────┼──────────────────────────────────┤
│ PATH absoluto  │ empieza con / en el host remoto                   │ /srv/www/site/                   │
└────────────────┴───────────────────────────────────────────────────┴──────────────────────────────────┘
```

### Cómo decide rsync qué enviar

Por defecto `rsync` no lee el contenido de cada archivo. Compara el **tamaño** y la **hora de modificación** (una "comprobación rápida"). Por eso una segunda ejecución es casi instantánea.

```text
┌──────────────────────────────────────────────────────────────────────────┐
│ (1) rsync lista los archivos de ambos lados                              │
└─────────────────────────────────────┬────────────────────────────────────┘
                                      │
                                      ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ (2) Compara el tamaño y la hora de modificación de cada archivo          │
└─────────────────────────────────────┬────────────────────────────────────┘
                                      │
                                      ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ (3) Los archivos que coinciden se omiten                                 │
└─────────────────────────────────────┬────────────────────────────────────┘
                                      │
                                      ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ (4) De un archivo cambiado, solo se envían las partes que difieren       │
└─────────────────────────────────────┬────────────────────────────────────┘
                                      │
                                      ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ (5) La copia recibe las mismas horas y permisos, y se imprime un resumen │
└──────────────────────────────────────────────────────────────────────────┘
```

### La barra final

Esta es la regla que sorprende a todos una vez. En `rsync`, una `/` al final de la ruta de **origen** cambia el resultado:

```text
┌────────────────────────────┬───────────────────────────────────────────────────────────────────┐
│ Comando                    │ Dónde quedan los archivos                                         │
╞════════════════════════════╪═══════════════════════════════════════════════════════════════════╡
│ rsync -av site/ HOST:dest/ │ el contenido de site va directo a dest/  (dest/index.html)        │
├────────────────────────────┼───────────────────────────────────────────────────────────────────┤
│ rsync -av site HOST:dest/  │ la carpeta misma se copia dentro de dest/  (dest/site/index.html) │
└────────────────────────────┴───────────────────────────────────────────────────────────────────┘
```

Lo verás en acción más abajo. Cuando quieras que el contenido de una carpeta quede dentro de una carpeta de destino que ya existe, pon la `/` al final del origen. Si el origen es una carpeta, la barra al final del destino no importa.

## Procedimiento

### Prepara los archivos de ejemplo

Los ejemplos usan una pequeña carpeta llamada `site`. Tiene unos pocos archivos, un archivo con un espacio en su nombre, un archivo con permisos restringidos y un archivo de 3 MB para que las transferencias tarden un momento visible.

1. Crea los archivos en system1.

   ```bash
   mkdir -p ~/xferlab/site/css ~/xferlab/site/img ~/xferlab/site/logs

   cd ~/xferlab

   echo "<h1>Hello</h1>" > site/index.html

   echo "body { color: black; }" > site/css/style.css

   echo "logo-bytes" > site/img/logo.png

   echo "debug line" > site/logs/app.log

   echo "scratch" > site/notes.tmp

   echo "my notes" > "site/my notes.txt"

   echo "token=ChangeMe" > site/secret.conf

   chmod 600 site/secret.conf

   head -c 3000000 /dev/urandom > site/data.bin
   ```

2. Crea una carpeta en system2 para las primeras copias.

   ```bash
   ssh jdoe@system2.example.com 'mkdir -p ~/xferlab-remote && ls -d ~/xferlab-remote'
   ```

   Salida de ejemplo:

   ```text
   /home/jdoe/xferlab-remote
   ```

### Copia archivos con scp

1. Copia un archivo a system2. En una terminal, `scp` muestra una barra de progreso por cada archivo. Aquí está oculta porque la salida no es una terminal. Que no aparezca ningún mensaje de error significa éxito.

   ```bash
   scp site/index.html jdoe@system2.example.com:xferlab-remote/

   ssh jdoe@system2.example.com 'ls -l xferlab-remote'
   ```

   Salida de ejemplo:

   ```text
   total 4
   -rw-r--r-- 1 jdoe jdoe 15 Nov 26 07:32 index.html
   ```

   La ruta después de los dos puntos, `xferlab-remote/`, es relativa a la carpeta personal de `jdoe` en system2. La `/` final indica que es una carpeta.

2. Intenta copiar una carpeta. `scp` se niega a menos que agregues `-r` (recursive).

   ```bash
   scp site jdoe@system2.example.com:xferlab-remote/

   echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   scp: local "site" is not a regular file
   scp: failed to upload file site to xferlab-remote/
   exit=1
   ```

3. Copia la carpeta con `-r` y mira el resultado.

   ```bash
   scp -r site jdoe@system2.example.com:xferlab-remote/

   ssh jdoe@system2.example.com 'ls xferlab-remote; ls xferlab-remote/site'
   ```

   Salida de ejemplo:

   ```text
   index.html
   site
   css
   data.bin
   img
   index.html
   logs
   my notes.txt
   notes.tmp
   secret.conf
   ```

   La carpeta `site` se copió **dentro de** `xferlab-remote`, así que los archivos están en `xferlab-remote/site`.

4. Copia un archivo **desde** system2 hacia system1 intercambiando los dos lados.

   ```bash
   mkdir -p pulled

   scp jdoe@system2.example.com:xferlab-remote/site/index.html pulled/index-copy.html

   ls pulled
   ```

   Salida de ejemplo:

   ```text
   index-copy.html
   ```

5. Maneja un nombre de archivo con un espacio. Pon toda la ruta entre comillas, en ambos lados.

   ```bash
   scp "site/my notes.txt" jdoe@system2.example.com:"xferlab-remote/my notes.txt"

   ssh jdoe@system2.example.com 'ls xferlab-remote'
   ```

   Salida de ejemplo:

   ```text
   index.html
   my notes.txt
   site
   ```

6. Usa un comodín en el lado remoto. Ponlo entre comillas, para que tu shell local no intente expandirlo.

   ```bash
   mkdir -p pulled/css

   scp "jdoe@system2.example.com:xferlab-remote/site/css/*" pulled/css/

   ls pulled/css
   ```

   Salida de ejemplo:

   ```text
   style.css
   ```

7. Conserva las horas de modificación con `-p`. Sin ella, la copia recibe la hora de la transferencia.

   ```bash
   stat -c '%y %n' site/css/style.css

   scp -p site/css/style.css jdoe@system2.example.com:xferlab-remote/p-style.css

   scp site/css/style.css jdoe@system2.example.com:xferlab-remote/np-style.css

   ssh jdoe@system2.example.com "stat -c '%y %n' xferlab-remote/p-style.css xferlab-remote/np-style.css"
   ```

   Salida de ejemplo:

   ```text
   2026-11-26 07:32:30.826472755 +0000 site/css/style.css
   2026-11-26 07:32:30.000000000 +0000 xferlab-remote/p-style.css
   2026-11-26 07:33:05.593472771 +0000 xferlab-remote/np-style.css
   ```

   La copia hecha con `-p` tiene la misma hora (al segundo); la otra tiene la hora de la copia. (`stat -c` es la forma de GNU. En macOS usa `stat -f '%Sm %N'`.)

8. Conoce lo que `scp` hace con un archivo que ya existe: lo **reemplaza sin preguntar**.

   ```bash
   echo changed >> site/index.html

   scp site/index.html jdoe@system2.example.com:xferlab-remote/

   ssh jdoe@system2.example.com 'cat xferlab-remote/index.html'
   ```

   Salida de ejemplo:

   ```text
   <h1>Hello</h1>
   changed
   ```

9. Comprueba que un archivo grande llegó intacto comparando sumas de verificación en ambos lados. `-q` oculta el medidor de progreso.

   ```bash
   sha256sum site/data.bin | cut -c1-16

   scp -q site/data.bin jdoe@system2.example.com:xferlab-remote/

   ssh jdoe@system2.example.com 'sha256sum xferlab-remote/data.bin' | cut -c1-16
   ```

   Salida de ejemplo:

   ```text
   c36c8feb75446599
   c36c8feb75446599
   ```

   (Los comandos imprimen el hash completo de 64 caracteres; `cut` conserva los primeros 16 para ahorrar espacio. Tus números serán distintos, porque el archivo es aleatorio.)

### Opciones comunes de scp

```text
┌───────────┬───────────────────────────────────────────────────┬──────────────────────────────────────────┐
│ Opción    │ Qué hace                                          │ Ejemplo                                  │
╞═══════════╪═══════════════════════════════════════════════════╪══════════════════════════════════════════╡
│ -r        │ copia una carpeta y todo lo que contiene          │ scp -r site HOST:dest/                   │
├───────────┼───────────────────────────────────────────────────┼──────────────────────────────────────────┤
│ -p        │ conserva las horas de modificación y los permisos │ scp -p file HOST:dest/                   │
├───────────┼───────────────────────────────────────────────────┼──────────────────────────────────────────┤
│ -P PORT   │ se conecta a este puerto SSH (P mayúscula)        │ scp -P 2222 file HOST:dest/              │
├───────────┼───────────────────────────────────────────────────┼──────────────────────────────────────────┤
│ -i KEY    │ usa este archivo de clave privada                 │ scp -i ~/.ssh/deploy_key file HOST:dest/ │
├───────────┼───────────────────────────────────────────────────┼──────────────────────────────────────────┤
│ -q        │ silencioso: sin medidor de progreso               │ scp -q file HOST:dest/                   │
├───────────┼───────────────────────────────────────────────────┼──────────────────────────────────────────┤
│ -C        │ comprime los datos en el camino                   │ scp -C file HOST:dest/                   │
├───────────┼───────────────────────────────────────────────────┼──────────────────────────────────────────┤
│ -o OPTION │ pasa cualquier opción de ssh                      │ scp -o ConnectTimeout=5 file HOST:dest/  │
├───────────┼───────────────────────────────────────────────────┼──────────────────────────────────────────┤
│ -v        │ detallado: muestra la conversación SSH            │ scp -v file HOST:dest/                   │
└───────────┴───────────────────────────────────────────────────┴──────────────────────────────────────────┘
```

Fíjate en la `-P` mayúscula para el puerto. (`rsync` y `ssh` usan otras letras para la misma idea, lo que es una fuente común de errores.) Si un paso falla, el error te dice dónde:

```bash
scp -P 2222 site/index.html jdoe@system2.example.com:xferlab-remote/

scp site/index.html jdoe@system2.example.com:/root/
```

Salida de ejemplo:

```text
ssh: connect to host system2.example.com port 2222: Connection refused
scp: Connection closed
scp: dest open "/root/index.html": Permission denied
scp: failed to upload file site/index.html to /root/
```

El primer fallo es de conexión (nada escucha en el puerto 2222), el segundo de permisos (no puedes escribir en `/root`).

### Copia archivos con rsync

1. Empieza con un **simulacro**, `-n`. Muestra qué se enviaría y no cambia nada. Junto con `-a` (archive) y `-v` (verbose), es el primer comando más seguro para cualquier trabajo de `rsync`. Fíjate en la `/` después de `site`.

   ```bash
   cd ~/xferlab

   rsync -avn site/ jdoe@system2.example.com:xferlab-rsync/
   ```

   Salida de ejemplo:

   ```text
   sending incremental file list
   created directory xferlab-rsync
   ./
   data.bin
   index.html
   my notes.txt
   notes.tmp
   secret.conf
   css/
   css/style.css
   img/
   img/logo.png
   logs/
   logs/app.log

   sent 361 bytes  received 91 bytes  904.00 bytes/sec
   total size is 3,000,100  speedup is 6,637.39 (DRY RUN)
   ```

   `-a` es la opción que usarás casi siempre: copia carpetas de forma recursiva y conserva horas, permisos y enlaces. La línea `created directory` aparece incluso en un simulacro, pero no se creó nada. La línea `./` es la carpeta superior misma.

2. Ejecútalo de verdad quitando `-n`.

   ```bash
   rsync -av site/ jdoe@system2.example.com:xferlab-rsync/
   ```

   Salida de ejemplo:

   ```text
   sending incremental file list
   created directory xferlab-rsync
   ./
   data.bin
   index.html
   my notes.txt
   notes.tmp
   secret.conf
   css/
   css/style.css
   img/
   img/logo.png
   logs/
   logs/app.log

   sent 3,001,505 bytes  received 223 bytes  6,003,456.00 bytes/sec
   total size is 3,000,100  speedup is 1.00
   ```

   Se enviaron unos 3 MB. El `speedup` de 1.00 dice que no se ahorró nada: esta fue la primera copia.

3. Ejecuta **el mismo comando otra vez**. Todo coincide, así que no se envía nada.

   ```bash
   rsync -av site/ jdoe@system2.example.com:xferlab-rsync/
   ```

   Salida de ejemplo:

   ```text
   sending incremental file list

   sent 321 bytes  received 15 bytes  672.00 bytes/sec
   total size is 3,000,100  speedup is 8,928.87
   ```

   Solo 321 bytes viajaron por la red. Por eso puedes ejecutar el mismo comando `rsync` desde cron cada hora a un costo casi nulo.

4. Cambia un archivo pequeño y ejecútalo otra vez. Solo se envía ese archivo.

   ```bash
   echo "<p>new</p>" >> site/index.html

   rsync -av site/ jdoe@system2.example.com:xferlab-rsync/
   ```

   Salida de ejemplo:

   ```text
   sending incremental file list
   index.html

   sent 403 bytes  received 44 bytes  894.00 bytes/sec
   total size is 3,000,111  speedup is 6,711.66
   ```

   El archivo de 3 MB no se tocó, porque su tamaño y su hora no habían cambiado.

5. Mira los detalles con `--stats`. El `grep` conserva las líneas que importan.

   ```bash
   echo "<p>more</p>" >> site/index.html

   rsync -a --stats site/ jdoe@system2.example.com:xferlab-rsync/ | grep -E "Number of files|transferred|Total (transferred )?file size|Total bytes sent|speedup"
   ```

   Salida de ejemplo:

   ```text
   Number of files: 12 (reg: 8, dir: 4)
   Number of regular files transferred: 1
   Total file size: 3,000,123 bytes
   Total transferred file size: 46 bytes
   Total bytes sent: 415
   total size is 3,000,123  speedup is 6,536.22
   ```

   La carpeta tiene 3,000,123 bytes, pero solo hubo que enviar 46 bytes de datos de archivo, y toda la ejecución costó 415 bytes.

6. Pregunta **por qué** se envía cada archivo con `-i` (itemize). Cada línea empieza con un código.

   ```bash
   echo "<p>x</p>" >> site/index.html

   touch site/css/style.css

   echo "new" > site/img/new.png

   rsync -ai site/ jdoe@system2.example.com:xferlab-rsync/
   ```

   Salida de ejemplo:

   ```text
   <f.s....... index.html
   <f..t...... css/style.css
   .d..t...... img/
   <f+++++++++ img/new.png
   ```

   Lee los primeros caracteres: `<` significa "enviado al otro lado" (un `.` significa que no se enviaron datos y solo se actualizó un atributo), `f` es un archivo y `d` un directorio. Después hay una letra por cada diferencia: `s` es un tamaño cambiado, `t` una hora cambiada, y `+++++++++` un archivo nuevo. El directorio `img/` muestra `t` porque se agregó un archivo dentro.

7. Mira el resultado en system2. Los permisos y las horas se conservan, incluido el `secret.conf` restringido.

   ```bash
   ssh jdoe@system2.example.com 'ls -l xferlab-rsync | head -12'
   ```

   Salida de ejemplo:

   ```text
   total 2960
   drwxr-xr-x 2 jdoe jdoe    4096 Nov 26 07:31 css
   -rw-r--r-- 1 jdoe jdoe 3000000 Nov 26 07:31 data.bin
   drwxr-xr-x 2 jdoe jdoe    4096 Nov 26 07:32 img
   -rw-r--r-- 1 jdoe jdoe      55 Nov 26 07:32 index.html
   drwxr-xr-x 2 jdoe jdoe    4096 Nov 26 07:31 logs
   -rw-r--r-- 1 jdoe jdoe       9 Nov 26 07:31 my notes.txt
   -rw-r--r-- 1 jdoe jdoe       8 Nov 26 07:31 notes.tmp
   -rw------- 1 jdoe jdoe      15 Nov 26 07:31 secret.conf
   ```

### Opciones comunes de rsync

```text
┌───────────────────┬────────────────────────────────────────────────────┬────────────────────────────────────────────┐
│ Opción            │ Qué hace                                           │ Ejemplo                                    │
╞═══════════════════╪════════════════════════════════════════════════════╪════════════════════════════════════════════╡
│ -a                │ modo archivo: recursivo, conserva horas y permisos │ rsync -a src/ HOST:dest/                   │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ -v                │ lista los archivos a medida que se envían          │ rsync -av src/ HOST:dest/                  │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ -n                │ simulacro: muestra qué pasaría, no cambia nada     │ rsync -avn src/ HOST:dest/                 │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ -i                │ itemizar: muestra por qué se envía cada archivo    │ rsync -ai src/ HOST:dest/                  │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ --exclude=PATTERN │ omite los archivos que coinciden                   │ rsync -a --exclude='*.tmp' src/ HOST:dest/ │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ --delete          │ elimina del destino lo que falta en el origen      │ rsync -a --delete src/ HOST:dest/          │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ --partial         │ conserva lo enviado a medias para continuar        │ rsync -a --partial big.bin HOST:dest/      │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ -P                │ igual que --partial más una pantalla de progreso   │ rsync -aP big.bin HOST:dest/               │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ -e CMD            │ elige la shell remota y sus opciones               │ rsync -a -e 'ssh -p 2222' src/ HOST:dest/  │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ -z                │ comprime los datos en el camino                    │ rsync -az src/ HOST:dest/                  │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ -c                │ compara el contenido, no solo el tamaño y la hora  │ rsync -avnc src/ HOST:dest/                │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ --bwlimit=KBPS    │ limita la velocidad de transferencia               │ rsync -a --bwlimit=500 src/ HOST:dest/     │
├───────────────────┼────────────────────────────────────────────────────┼────────────────────────────────────────────┤
│ --stats           │ imprime un resumen de la transferencia             │ rsync -a --stats src/ HOST:dest/           │
└───────────────────┴────────────────────────────────────────────────────┴────────────────────────────────────────────┘
```

### La barra final en acción

Copia la carpeta **sin** la `/` después de `site`, a un destino nuevo. (`--exclude=data.bin` solo mantiene corta la salida.)

```bash
rsync -av --exclude=data.bin site jdoe@system2.example.com:xferlab-slash/

ssh jdoe@system2.example.com 'ls xferlab-slash; ls xferlab-slash/site | head -3'
```

Salida de ejemplo (recortada):

```text
sending incremental file list
created directory xferlab-slash
site/
site/index.html
site/my notes.txt
site/notes.tmp
site/secret.conf
site/css/
...
site
css
img
index.html
```

La carpeta `site` misma se creó dentro de `xferlab-slash`. Con `site/` (como en los pasos anteriores) los archivos habrían ido directo al destino. Ante la duda, ejecuta el comando primero con `-n` y lee las rutas.

### Deja archivos fuera con --exclude

`--exclude` omite los archivos que coinciden con un patrón. Úsalo más de una vez para más patrones. Un patrón que termina en `/` coincide solo con carpetas.

```bash
rsync -av --exclude='*.tmp' --exclude='logs/' --exclude=data.bin --exclude=secret.conf site/ jdoe@system2.example.com:xferlab-excl/
```

Salida de ejemplo:

```text
sending incremental file list
created directory xferlab-excl
./
index.html
my notes.txt
css/
css/style.css
img/
img/logo.png
img/new.png

sent 559 bytes  received 161 bytes  480.00 bytes/sec
total size is 102  speedup is 0.14
```

El archivo `.tmp`, la carpeta `logs`, el archivo grande y el archivo con el secreto quedaron fuera. Para una lista larga, pon un patrón por línea en un archivo y usa `--exclude-from=FILE`.

### Replica una carpeta exactamente con --delete

Por defecto `rsync` solo agrega y actualiza; nunca quita nada del destino. `--delete` hace del destino una réplica exacta: los archivos que existen solo en el destino se eliminan. Es útil, y peligroso, así que **siempre muéstralo antes con `-n`**. Aquí se coloca un archivo sobrante en el destino, y la vista previa muestra qué se eliminaría:

```bash
ssh jdoe@system2.example.com 'echo extra > xferlab-rsync/old-report.txt'

rsync -avn --delete site/ jdoe@system2.example.com:xferlab-rsync/

ssh jdoe@system2.example.com 'ls xferlab-rsync'
```

Salida de ejemplo:

```text
sending incremental file list
deleting old-report.txt
./

sent 356 bytes  received 43 bytes  798.00 bytes/sec
total size is 3,000,136  speedup is 7,519.14 (DRY RUN)
css
data.bin
img
index.html
logs
my notes.txt
notes.tmp
old-report.txt
secret.conf
```

La línea `deleting old-report.txt` es la vista previa. El listado que sigue muestra que el archivo todavía está ahí, porque `-n` no cambia nada. Quita `-n` solo cuando hayas leído la lista y sea lo que quieres. Este artículo no ejecuta el `--delete` real.

### Trae archivos de system2 a system1

Intercambia los dos lados, exactamente como con `scp`.

```bash
mkdir -p pulled-rsync

rsync -av jdoe@system2.example.com:xferlab-excl/ pulled-rsync/
```

Salida de ejemplo:

```text
receiving incremental file list
./
index.html
my notes.txt
css/
css/style.css
img/
img/logo.png
img/new.png

sent 138 bytes  received 563 bytes  1,402.00 bytes/sec
total size is 102  speedup is 0.15
```

### Reanuda una transferencia grande

`rsync` puede continuar una transferencia que se detuvo a medias, pero solo si le pediste conservar el archivo enviado parcialmente con `--partial`. Esta prueba limita la velocidad a 500 KB/s y detiene la transferencia a los tres segundos con `timeout`, para imitar una conexión caída. (`timeout` es un comando de GNU; en macOS basta con pulsar Ctrl+C después de unos segundos.)

1. Envía el archivo de 3 MB e interrúmpelo.

   ```bash
   ssh jdoe@system2.example.com 'mkdir -p xferlab-resume'

   timeout 3 rsync -a --partial --bwlimit=500 site/data.bin jdoe@system2.example.com:xferlab-resume/

   echo "exit=$?"

   ssh jdoe@system2.example.com 'ls -l xferlab-resume | tail -n +2 | awk "{print \$5, \$9}"'
   ```

   Salida de ejemplo:

   ```text
   rsync error: unexplained error (code 255) at rsync.c(716) [sender=3.2.7]
   exit=124
   1507328 data.bin
   ```

   La transferencia se cortó hacia la mitad (1,507,328 de 3,000,000 bytes). La línea `rsync error` es el resultado de la interrupción, y 124 es el código de salida de `timeout`.

2. Ejecuta el mismo comando otra vez, sin el límite de velocidad. `rsync` ve el archivo parcial y envía solo el resto.

   ```bash
   rsync -av --partial site/data.bin jdoe@system2.example.com:xferlab-resume/

   ssh jdoe@system2.example.com 'ls -l xferlab-resume | tail -n +2 | awk "{print \$5, \$9}"'
   ```

   Salida de ejemplo:

   ```text
   sending incremental file list
   data.bin

   sent 1,498,643 bytes  received 7,427 bytes  3,012,140.00 bytes/sec
   total size is 3,000,000  speedup is 1.99
   3000000 data.bin
   ```

   Esta vez se envió cerca de la mitad del archivo (1,498,643 bytes), y el destino ahora tiene los 3,000,000 bytes completos.

3. Confirma que las dos copias son idénticas.

   ```bash
   sha256sum site/data.bin | cut -c1-16

   ssh jdoe@system2.example.com 'sha256sum xferlab-resume/data.bin' | cut -c1-16
   ```

   Salida de ejemplo:

   ```text
   c36c8feb75446599
   c36c8feb75446599
   ```

4. Mira qué pasa **sin** `--partial`. La misma interrupción no deja nada, así que la siguiente ejecución empezaría desde cero.

   ```bash
   ssh jdoe@system2.example.com 'mkdir -p xferlab-nopartial'

   timeout 3 rsync -a --bwlimit=500 site/data.bin jdoe@system2.example.com:xferlab-nopartial/

   ssh jdoe@system2.example.com 'ls -la xferlab-nopartial'
   ```

   Salida de ejemplo:

   ```text
   rsync error: unexplained error (code 255) at rsync.c(716) [sender=3.2.7]
   total 8
   drwxrwxr-x  2 jdoe jdoe 4096 Nov 26 07:32 .
   drwxr-x--- 27 jdoe jdoe 4096 Nov 26 07:32 ..
   ```

   La carpeta está vacía. Para archivos grandes sobre un enlace malo, `-P` (que significa `--partial` más una pantalla de progreso) es un buen hábito.

### Elige la shell remota y sus opciones con -e

`rsync` ejecuta `ssh` por ti. Para pasar opciones de SSH (un puerto, un archivo de clave, un tiempo de espera), da el comando `ssh` completo a `-e`, entre comillas.

```bash
rsync -a -e 'ssh -o BatchMode=yes -o ConnectTimeout=5' site/index.html jdoe@system2.example.com:xferlab-excl/

echo "exit=$?"
```

Salida de ejemplo:

```text
exit=0
```

`BatchMode=yes` hace que SSH falle de inmediato en lugar de esperar una contraseña, que es lo que quieres en un script. Para un puerto no estándar y un archivo de clave escribirías `-e 'ssh -p 2222 -i ~/.ssh/deploy_key'`. Con un puerto equivocado, el fallo se ve así:

```bash
rsync -av -e 'ssh -p 2222' site/ jdoe@system2.example.com:xferlab-excl/

echo "exit=$?"
```

Salida de ejemplo:

```text
ssh: connect to host system2.example.com port 2222: Connection refused
rsync: connection unexpectedly closed (0 bytes received so far) [sender]
rsync error: unexplained error (code 255) at io.c(232) [sender=3.2.7]
exit=255
```

### Lee los códigos de salida

Los scripts y los pipelines deciden por el código de salida, así que conoce los comunes:

```text
┌─────────────┬──────────────────┬──────────────────────────────────────┬───────────────────────────────────────────────────┐
│ Herramienta │ Código de salida │ Significado                          │ Mensaje de ejemplo                                │
╞═════════════╪══════════════════╪══════════════════════════════════════╪═══════════════════════════════════════════════════╡
│ scp         │ 0                │ la copia funcionó                    │ (ninguno)                                         │
├─────────────┼──────────────────┼──────────────────────────────────────┼───────────────────────────────────────────────────┤
│ scp         │ 1                │ no se pudo copiar un archivo         │ dest open "/root/index.html": Permission denied   │
├─────────────┼──────────────────┼──────────────────────────────────────┼───────────────────────────────────────────────────┤
│ scp         │ 255              │ falló la conexión SSH                │ ssh: connect to host ... Connection refused       │
├─────────────┼──────────────────┼──────────────────────────────────────┼───────────────────────────────────────────────────┤
│ rsync       │ 0                │ la transferencia funcionó            │ (ninguno)                                         │
├─────────────┼──────────────────┼──────────────────────────────────────┼───────────────────────────────────────────────────┤
│ rsync       │ 23               │ algunos archivos no se transfirieron │ link_stat "..." failed: No such file or directory │
├─────────────┼──────────────────┼──────────────────────────────────────┼───────────────────────────────────────────────────┤
│ rsync       │ 255              │ falló la conexión SSH                │ connection unexpectedly closed                    │
└─────────────┴──────────────────┴──────────────────────────────────────┴───────────────────────────────────────────────────┘
```

El código 23 es el que se esconde: `rsync` terminó el resto del trabajo pero no pudo leer algo. Aquí un archivo de origen no existe:

```bash
rsync -av nofile.txt jdoe@system2.example.com:xferlab-excl/

echo "exit=$?"
```

Salida de ejemplo:

```text
rsync: [sender] link_stat "/home/jdoe/xferlab/nofile.txt" failed: No such file or directory (2)
sending incremental file list

sent 19 bytes  received 12 bytes  62.00 bytes/sec
total size is 0  speedup is 0.00
rsync error: some files/attrs were not transferred (see previous errors) (code 23) at main.c(1356) [sender=3.2.7]
exit=23
```

Fíjate en que la salida también contiene las líneas amistosas `sent ...` y `total size ...`, que parecen éxito. Solo el código de salida y la línea `rsync error` te dicen que no lo fue.

### Úsalos en scripts y cron

En un script nadie responde a un aviso, así que haz que los fallos sean **ruidosos y rápidos**: sin avisos de contraseña, un tiempo de espera de conexión y una revisión del código de salida. Este pequeño script envía una carpeta a un servidor e informa el resultado. Guárdalo como `push-site.sh`:

```bash
#!/bin/bash
# usage: push-site.sh SRC_DIR DEST     (DEST looks like user@host:path/)
src=$1; dest=$2
if rsync -a --exclude='*.tmp' --exclude='logs/' \
     -e 'ssh -o BatchMode=yes -o ConnectTimeout=5' "$src"/ "$dest"; then
  echo "sync ok: $src -> $dest"
else
  rc=$?
  echo "sync FAILED (rsync exit $rc)" >&2
  exit "$rc"
fi
```

Hazlo ejecutable con `chmod +x push-site.sh`, y prueba un destino bueno, un host desconocido y una carpeta de origen que no existe:

```bash
./push-site.sh site jdoe@system2.example.com:xferlab-script/; echo "exit=$?"

./push-site.sh site jdoe@no-such-host.invalid:xferlab-script/; echo "exit=$?"

./push-site.sh nodir jdoe@system2.example.com:xferlab-script/; echo "exit=$?"
```

Salida de ejemplo:

```text
sync ok: site -> jdoe@system2.example.com:xferlab-script/
exit=0
ssh: Could not resolve hostname no-such-host.invalid: Name or service not known
rsync: connection unexpectedly closed (0 bytes received so far) [sender]
rsync error: unexplained error (code 255) at io.c(232) [sender=3.2.7]
sync FAILED (rsync exit 255)
exit=255
rsync: [sender] change_dir "/home/jdoe/xferlab/nodir" failed: No such file or directory (2)
rsync error: some files/attrs were not transferred (see previous errors) (code 23) at main.c(1356) [sender=3.2.7]
sync FAILED (rsync exit 23)
exit=23
```

El script pone la `/` después de `"$src"` por sí mismo, así que no importa si quien lo llama escribió una. Para ejecutarlo cada noche desde cron, agrega una línea con `crontab -e`:

```text
30 2 * * * /home/jdoe/xferlab/push-site.sh /home/jdoe/xferlab/site jdoe@system2.example.com:xferlab-script/ >> /home/jdoe/push-site.log 2>&1
```

Cron no tiene terminal ni agente SSH, así que la clave que use debe poder leerse sin que pida una frase de contraseña. Usa una clave dedicada para este trabajo, con derechos limitados en el servidor, y usa rutas absolutas como se muestra. El artículo de cron explica el entorno mínimo con el que corre cron.

### Ejemplos prácticos de DevOps

Estos necesitan servidores reales, así que no se muestra salida. Reemplaza los nombres por los tuyos, y mantén `-n` en la primera ejecución.

```bash
# Deploy a built site and remove files that no longer exist in the build
rsync -az --delete --exclude='.git/' dist/ jdoe@web1.example.com:/srv/www/site/

# Pull the logs of a server into a local folder
rsync -az jdoe@web1.example.com:/var/log/my-service/ ./logs/web1/

# Daily backup: unchanged files become hard links to yesterday's copy
rsync -a --link-dest=../2026-11-24 /data/ jane@backup.example.com:/backups/2026-11-25/

# Write into a folder owned by root (needs a narrow passwordless sudo rule for rsync on the server)
rsync -a --rsync-path='sudo rsync' conf/ jdoe@host.example.com:/etc/my-service/

# Go through a bastion host
scp -J jump.example.com release.tgz jdoe@private.example.com:/tmp/

rsync -a -e 'ssh -J jump.example.com' src/ jdoe@private.example.com:/srv/app/

# Limit the speed so the transfer does not saturate the link
rsync -a --bwlimit=2000 /data/ jane@backup.example.com:/backups/data/

# Compare two folders by content without changing anything
rsync -avnc /data/ jane@backup.example.com:/backups/data/
```

### Solución de problemas

Ve del síntoma a la comprobación:

- **`Permission denied (publickey)`:** el servidor no aceptó tu clave. Prueba con `ssh -v jdoe@system2.example.com` y revisa `~/.ssh/authorized_keys` en el servidor.
- **`Host key verification failed`:** la clave del servidor no coincide con la guardada en `~/.ssh/known_hosts`. Averigua por qué (un servidor reconstruido, o algo peor) antes de editar ese archivo.
- **`Connection refused` o tiempo de espera agotado:** host o puerto equivocado, un firewall, o el servidor SSH no está en marcha. Compara con `ssh` al mismo host y puerto.
- **`rsync: command not found`:** falta `rsync` en el **otro** sistema. Instálalo ahí.
- **`Permission denied` en la ruta de destino:** tu usuario no puede escribir ahí. Revisa el propietario y el modo de la carpeta en el destino.
- **Los archivos quedaron en una carpeta dentro del destino:** la barra final. Compara `site` con `site/` usando `-n`.
- **`scp: ... not a regular file`:** copiaste una carpeta sin `-r`.
- **Código de salida 23 con archivos que faltan:** lee las líneas que están arriba de la línea `rsync error`. Nombran los archivos y la razón.

## Verificación

Ejecuta esto en system1. Cada uno debería imprimir lo que se muestra. El primer comando compara system1 con la copia que hizo `push-site.sh`, leyendo el contenido (`-c`) y sin cambiar nada (`-n`). Una comparación que no lista ningún nombre de archivo significa que los dos lados coinciden. Los otros comandos comparan sumas de verificación.

```bash
cd ~/xferlab

rsync -avnc --exclude='*.tmp' --exclude='logs/' site/ jdoe@system2.example.com:xferlab-script/

(cd site && sha256sum data.bin index.html | cut -c1-16,65-)

ssh jdoe@system2.example.com 'cd xferlab-script && sha256sum data.bin index.html' | cut -c1-16,65-
```

Salida de ejemplo:

```text
sending incremental file list

sent 394 bytes  received 14 bytes  816.00 bytes/sec
total size is 3,000,131  speedup is 7,353.26 (DRY RUN)
c36c8feb75446599  data.bin
17ae2bcb8e70dd29  index.html
c36c8feb75446599  data.bin
17ae2bcb8e70dd29  index.html
```

Ahora cambia un archivo en system1 y compara otra vez. El archivo cambiado aparece en la lista:

```bash
echo "<p>edit</p>" >> site/index.html

rsync -avnc --exclude='*.tmp' --exclude='logs/' site/ jdoe@system2.example.com:xferlab-script/
```

Salida de ejemplo:

```text
sending incremental file list
index.html

sent 401 bytes  received 21 bytes  844.00 bytes/sec
total size is 3,000,143  speedup is 7,109.34 (DRY RUN)
```

Si obtienes esto, puedes copiar con las dos herramientas, ver antes una transferencia, distinguir "sincronizado" de "distinto" y leer el código de salida. Si creaste el alias `system2.example.com` en una sola máquina, quita esa línea de `/etc/hosts` cuando termines.

## Advertencias

- **`scp` sobrescribe sin avisar.** Copiar sobre un nombre existente reemplaza el archivo sin preguntar, y no puede omitir los archivos sin cambios. Usa `rsync` cuando necesites eso, o cuando repitas copias.
- **`rsync --delete` elimina archivos de verdad.** Míralo antes con `-n`, lee las líneas `deleting`, y revisa primero la barra final y la ruta de destino. Un destino equivocado con `--delete` puede vaciar una carpeta. Conserva un respaldo de todo lo que no puedas recrear.
- **La barra final en el origen importa.** `site/` copia el contenido, `site` copia la carpeta. Ejecuta `-n` primero.
- **Nunca pongas una contraseña o un token en el comando.** Queda en el historial de tu shell y en la lista de procesos. Usa claves SSH, y mantén protegidas las claves privadas (`chmod 600`).
- **No desactives la comprobación de la clave del host para que un error desaparezca.** `-o StrictHostKeyChecking=no` elimina la protección contra un ataque de intermediario. Arregla la causa.
- **`-a` conserva propietarios y grupos solo para root.** Como usuario normal, la copia pertenece al usuario del destino, aunque los permisos y las horas se conserven.
- **Pon entre comillas las rutas con espacios y los comodines,** también en el lado remoto. Un `*` sin comillas lo expande tu shell local, no la remota.
- **Una copia no es un respaldo.** Una réplica hecha con `--delete` copia tus errores, incluido un archivo borrado, en la siguiente ejecución. Conserva copias con fecha (mira `--link-dest`) cuando necesites volver atrás en el tiempo.
- **`ssh` dentro de un bucle `while read` se come la entrada del bucle.** Agrega `-n` (`ssh -n host cmd`) cuando llames a `ssh` en un bucle que lee de un archivo o de una tubería.
- **Transferir un solo archivo grande no es rápido solo por usar rsync.** Su ventaja está en las copias repetidas y en reanudar. Para una única copia por primera vez, `scp` es casi igual de rápido.
- **La máquina de práctica es solo de loopback.** En los ejemplos, system2 era tu propia máquina a la que se llegaba por SSH. Las redes reales agregan latencia, firewalls y enlaces más lentos, así que los tiempos serán distintos.
- **Las opciones cambian entre versiones y sistemas.** `scp` cambió de protocolo en OpenSSH 9.0, y el `rsync` de macOS puede ser más antiguo. Revisa `ssh -V` y `rsync --version`, y lee `man rsync` para tu sistema.

## Referencias

- Proyecto rsync: https://github.com/RsyncProject/rsync
- Manual de `rsync(1)`: https://manpages.ubuntu.com/manpages/noble/man1/rsync.1.html
- Manual de `scp(1)`: https://manpages.ubuntu.com/manpages/noble/man1/scp.1.html
- Manual de `ssh(1)`: https://manpages.ubuntu.com/manpages/noble/man1/ssh.1.html
- Notas de la versión OpenSSH 9.0 (scp ahora usa SFTP): https://www.openssh.com/txt/release-9.0.txt

[Return to main page]({{site.baseurl}}/)
