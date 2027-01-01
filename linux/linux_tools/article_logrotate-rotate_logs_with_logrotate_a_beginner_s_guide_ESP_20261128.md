---

layout: default
title: logrotate
permalink: /logrotate-shell/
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

## Rota logs con logrotate: guía para principiantes

<!-- Sat 2026Nov28 16:43:18 PST  
Tags ......: logrotate, logs, log-rotation, cron, linux, beginner  
Aplica a   : logrotate 3.21 en Ubuntu 24.04 (estilo Debian); notas para RHEL y macOS   -->

Aprende por qué crecen los archivos de log, lee los logs estándar del sistema, rota un log en el que escribe una tarea de cron y evita las trampas de permisos que hacen que logrotate omita un archivo sin una razón clara.

Todo programa que escribe un log le agrega líneas, todos los días, y nada elimina las líneas antiguas por sí solo. Un log que crece durante un año puede llenar el disco y detener el servidor. **logrotate** es la herramienta estándar de Linux que soluciona esto. En un horario definido, renombra el log actual, comprime las copias antiguas, inicia un log nuevo y vacío, y elimina la copia más antigua cuando ya has conservado suficientes.

Este artículo usa dos tipos de logs. Primero, los logs estándar del sistema que logrotate ya administra, como `/var/log/syslog`. Segundo, un pequeño log personalizado escrito por un script de Bash que cron ejecuta cada minuto. Agregarás ese log a la configuración de logrotate.

## Requisitos previos

- Un sistema Linux con `sudo` para tu cuenta de usuario normal. Los ejemplos se ejecutaron en Ubuntu 24.04 (estilo Debian). Los sistemas de la familia RHEL usan la misma estructura de configuración, con nombres de log predeterminados distintos.
- logrotate instalado. Verifica:

  ```bash
  logrotate --version
  ```

  Salida de ejemplo:

  ```text
  logrotate 3.21.0
  ```

  Si el comando no existe, instálalo: `sudo apt install logrotate` en Debian o Ubuntu, `sudo dnf install logrotate` en sistemas de la familia RHEL.

- cron instalado y en ejecución. El artículo "Schedule Jobs with cron: A Beginner's Guide for DevOps" explica cómo funciona cron. Verifica:

  ```bash
  systemctl is-active cron
  ```

  Salida de ejemplo:

  ```text
  active
  ```

## Contexto

### Qué hace logrotate

Cada vez que logrotate se ejecuta, revisa cada log que has configurado y se pregunta: ¿este log alcanzó el límite de antigüedad o de tamaño? Si es así, realiza una rotación:

1. Renombra el log actual, por ejemplo `heartbeat.log` pasa a ser `heartbeat.log.1`.
2. Desplaza las copias más antiguas un número hacia arriba (`.1` pasa a `.2`, y así sucesivamente).
3. Comprime una copia antigua con gzip (`.2` pasa a `.2.gz`).
4. Crea un log nuevo y vacío con el propietario y los permisos que definas.
5. Elimina la copia que es más antigua que el número que elegiste conservar.

El programa que escribe el log sigue funcionando. Un script de shell que usa `>>` vuelve a abrir el archivo en cada escritura, así que empieza a escribir en el archivo nuevo en su siguiente ejecución.

### Quién ejecuta logrotate

Dos cosas ejecutan logrotate en un sistema Ubuntu moderno:

- **El temporizador de systemd `logrotate.timer`**, que ejecuta el servicio una vez al día.
- **El archivo de estado**, `/var/lib/logrotate/status`, donde logrotate registra cuándo se rotó cada log por última vez. A partir de este archivo decide si toca una rotación.

### Dónde viven los ajustes

- `/etc/logrotate.conf`: valores predeterminados globales, como `weekly` y `rotate 4`, y la línea que carga todos los archivos de `/etc/logrotate.d/`.
- `/etc/logrotate.d/<name>`: un archivo por programa o por log personalizado. Aquí es donde agregas tus propios logs.

## Procedimiento

### Mira los logs estándar del sistema

1. Lista los logs del sistema y sus tamaños. Observa las copias rotadas junto al archivo actual.

   ```bash
   ls -l /var/log/syslog*
   ```

   Salida de ejemplo:

   ```text
   -rw-r----- 1 syslog adm 216099 Nov 29 00:37 /var/log/syslog
   ```

   El archivo pertenece al usuario `syslog` y al grupo `adm`, y solo ellos pueden leerlo. Usa `sudo` para leerlo como usuario normal.

2. Lee la regla que rota `/var/log/syslog`. El paquete rsyslog la proporciona.

   ```bash
   cat /etc/logrotate.d/rsyslog
   ```

   Salida de ejemplo:

   ```text
   /var/log/syslog
   /var/log/mail.log
   /var/log/kern.log
   /var/log/auth.log
   /var/log/user.log
   /var/log/cron.log
   {
   	rotate 4
   	weekly
   	missingok
   	notifempty
   	compress
   	delaycompress
   	sharedscripts
   	postrotate
   		/usr/lib/rsyslog/rsyslog-rotate
   	endscript
   }
   ```

   Léela línea por línea: las primeras líneas son los logs que cubre esta regla. `rotate 4` conserva cuatro copias antiguas. `weekly` rota una vez por semana. `postrotate` ejecuta un comando después de la rotación, aquí para indicarle a rsyslog que vuelva a abrir su archivo. Por eso rsyslog no sigue escribiendo en el archivo renombrado.

3. Verifica que el temporizador diario esté activo.

   ```bash
   systemctl list-timers logrotate.timer
   ```

   Salida de ejemplo:

   ```text
   NEXT                        LEFT LAST PASSED UNIT            ACTIVATES
   Mon 2026-11-30 00:00:00 UTC  23h -         - logrotate.timer logrotate.service
   ```

   `NEXT` muestra cuándo se ejecutará logrotate de nuevo. Si el temporizador no aparece en la lista, inícialo con `sudo systemctl enable --now logrotate.timer`.

### Crea un log personalizado escrito por cron

4. Crea la carpeta para el log. Mantén la carpeta propiedad de `root`, lo cual importa más adelante.

   ```bash
   sudo mkdir -p /var/log/heartbeat
   ```

5. Crea el script que escribe una línea por ejecución. Guárdalo como `/usr/local/bin/heartbeat-log.sh`:

   ```bash
   #!/usr/bin/env bash
   # Appends one timestamped line per run to the heartbeat log.
   LOG=/var/log/heartbeat/heartbeat.log
   echo "$(date '+%Y-%m-%d %H:%M:%S') heartbeat from $(hostname)" >> "$LOG"
   ```

   Hazlo ejecutable: `sudo chmod 0755 /usr/local/bin/heartbeat-log.sh`.

6. Programa el script con cron. Abre el crontab de root y luego agrega la línea al final.

   ```bash
   sudo crontab -e
   ```

   ```text
   * * * * * /usr/local/bin/heartbeat-log.sh
   ```

   Verifica que la entrada quedó guardada, luego espera dos minutos y lee el log:

   ```bash
   sudo crontab -l

   sudo cat /var/log/heartbeat/heartbeat.log
   ```

   Salida de ejemplo:

   ```text
   * * * * * /usr/local/bin/heartbeat-log.sh
   2026-11-29 00:40:01 heartbeat from HOSTNAME
   2026-11-29 00:41:01 heartbeat from HOSTNAME
   2026-11-29 00:42:01 heartbeat from HOSTNAME
   ```

   Sin rotación, este archivo crece una línea por minuto, para siempre.

7. Escribe la regla para este log en su propio archivo, `/etc/logrotate.d/heartbeat`:

   ```bash
   sudo nano /etc/logrotate.d/heartbeat
   ```

   ```text
   /var/log/heartbeat/heartbeat.log {
       daily
       rotate 7
       missingok
       notifempty
       compress
       delaycompress
       create 0644 root root
   }
   ```

   Qué hace cada línea:

   - `daily`: rota una vez al día, cuando se ejecuta el temporizador.
   - `rotate 7`: conserva siete copias antiguas y luego elimina la más antigua.
   - `missingok`: no informa un error si el log aún no existe.
   - `notifempty`: omite la rotación cuando el log está vacío.
   - `compress`: comprime con gzip las copias antiguas para ahorrar espacio en disco.
   - `delaycompress`: deja la copia antigua más reciente sin comprimir un ciclo más, para que puedas leerla sin `zcat`.
   - `create 0644 root root`: el nuevo log vacío pertenece a `root` con modo `0644`.

   El `logrotate.timer` toma este archivo automáticamente, porque `/etc/logrotate.conf` carga todo lo que hay en `/etc/logrotate.d/`.

8. Prueba la regla sin cambiar nada. Usa `-d` (depuración): logrotate imprime lo que haría.

   ```bash
   sudo logrotate -d -f /etc/logrotate.d/heartbeat
   ```

   `-f` fuerza una rotación, así que ves los pasos aunque el log aún no le toque. Salida de ejemplo recortada:

   ```text
   rotating pattern: /var/log/heartbeat/heartbeat.log  forced from command line (7 rotations)
   log needs rotating
   rotating log /var/log/heartbeat/heartbeat.log, log->rotateCount is 7
   renaming /var/log/heartbeat/heartbeat.log to /var/log/heartbeat/heartbeat.log.1
   ```

   `-d` no cambia ningún archivo. Sin `-f`, logrotate puede imprimir `log does not need rotating`, lo cual es correcto cuando al log aún no le toca rotar.

9. Rota de verdad. `-f` fuerza la rotación ahora.

   ```bash
   sudo logrotate -f /etc/logrotate.d/heartbeat

   sudo ls -l /var/log/heartbeat/
   ```

   Salida de ejemplo:

   ```text
   total 8
   -rw-r--r-- 1 root root   0 Nov 29 00:42 heartbeat.log
   -rw-r--r-- 1 root root 144 Nov 29 00:42 heartbeat.log.1
   ```

   El nuevo `heartbeat.log` está vacío. La tarea de cron escribe en él de nuevo en su siguiente ejecución. `heartbeat.log.1` aún no está comprimido por `delaycompress`. En la siguiente rotación pasa a ser `heartbeat.log.2.gz`.

10. Lee el archivo de estado para ver cuándo se rotó el log por última vez.

    ```bash
    sudo grep heartbeat /var/lib/logrotate/status
    ```

    Salida de ejemplo:

    ```text
    "/var/log/heartbeat/heartbeat.log" 2026-11-29-0:42:34
    ```

## Verificación

Confirma tres cosas: la regla se carga sin errores, la tarea de cron sigue escribiendo en el archivo nuevo y la copia antigua contiene las líneas anteriores.

```bash
sudo logrotate -d -f /etc/logrotate.d/heartbeat >/dev/null 2>&1 && echo "config OK"

sudo tail -1 /var/log/heartbeat/heartbeat.log

sudo tail -1 /var/log/heartbeat/heartbeat.log.1
```

Salida de ejemplo:

```text
config OK
2026-11-29 00:43:01 heartbeat from HOSTNAME
2026-11-29 00:42:01 heartbeat from HOSTNAME
```

La primera línea muestra que la configuración fue aceptada. La segunda es una línea escrita después de la rotación. La tercera es la última línea de antes de ella.

## Solución de problemas

### logrotate ignora el archivo de configuración

Síntoma: aparece una línea como esta y la regla no hace nada:

```text
warning: Potentially dangerous mode on /etc/logrotate.d/heartbeat: 0666
error: Ignoring /etc/logrotate.d/heartbeat because it is writable by group or others.
```

Causa: logrotate se niega a leer una configuración que otros usuarios pueden modificar, porque podrían hacer que ejecute comandos. Solución: haz que el archivo sea escribible solo por `root`.

```bash
sudo chmod 0644 /etc/logrotate.d/heartbeat
```

### logrotate omite el log: "insecure permissions"

Síntoma: `logrotate` termina con estado 1 e imprime:

```text
error: skipping "/var/log/heartbeat/heartbeat.log" because parent directory has insecure permissions (It's world writable or writable by group which is not "root") Set "su" directive in config file to tell logrotate which user/group should be used for rotation.
```

Causa: la carpeta que contiene el log puede ser modificada por alguien distinto de `root`. Un usuario podría reemplazar el log por un enlace a otro archivo, y logrotate rotaría ese archivo como `root`. Solución: haz que la carpeta sea escribible solo por `root`.

```bash
sudo chmod 0755 /var/log/heartbeat

sudo chown root:root /var/log/heartbeat
```

Solo si la carpeta debe seguir siendo escribible por un grupo, agrega una línea `su` a la regla, como `su root adm`. Le indica a logrotate que rote como ese usuario y grupo. Lee las Advertencias antes de hacerlo.

### El log no se rota en absoluto

Revisa las tres causas comunes:

- El log está vacío y la regla tiene `notifempty`. Escribe una línea y luego fuerza una rotación con `-f`.
- El temporizador no se está ejecutando. Ejecuta `systemctl list-timers logrotate.timer`.
- La ruta en la regla es incorrecta. La ruta debe coincidir exactamente con el archivo, incluida la carpeta.

## Advertencias

- **Usa `create` para un log al que un script de shell le agrega líneas.** `create` crea el archivo nuevo con el propietario y el modo que definas. Un script que usa `>>` crea el archivo de todos modos, pero entonces recibe el propietario y el modo predeterminados.
- **Los programas que mantienen un log abierto necesitan una señal o `copytruncate`.** Un daemon mantiene abierto su archivo de log. Después de un renombrado sigue escribiendo en el archivo renombrado, así que el archivo nuevo queda vacío. Existen dos soluciones:
  - Un script `postrotate` que le indica al programa que vuelva a abrir su log, como hace rsyslog en el ejemplo anterior.
  - `copytruncate`, que copia el log y luego vacía el original en el mismo lugar. Es más simple, pero las líneas escritas entre la copia y el vaciado pueden perderse.
  El script heartbeat abre el archivo en cada ejecución, así que aquí no se necesita ninguna de las dos soluciones.
- **`rotate 0` elimina todas las copias antiguas.** Úsalo solo cuando no necesites el historial.
- **macOS no incluye logrotate.** Rota los logs con `newsyslog`, que tiene su propia configuración. Los ejemplos de este artículo no se probaron en macOS.
- **Los sistemas de la familia RHEL** usan la misma sintaxis y la misma carpeta `/etc/logrotate.d/`. La regla predeterminada de `rsyslog` y el nombre del servicio de cron (`crond`) son distintos.

## Referencias

- Página de manual de logrotate: https://manpages.ubuntu.com/manpages/noble/en/man8/logrotate.8.html
- Página de manual de logrotate.conf (cada directiva anterior): https://manpages.ubuntu.com/manpages/noble/en/man5/logrotate.conf.5.html
- Página de manual de systemctl (`list-timers`): https://manpages.ubuntu.com/manpages/noble/en/man1/systemctl.1.html

[Return to main page]({{site.baseurl}}/)
