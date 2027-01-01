---

layout: default
title: cron
permalink: /cron-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 3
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

# Programa trabajos con cron: guía para principiantes en DevOps

<!-- Wed 2026Nov25 21:25:34 PST  
Tags ......: cron, crontab, scheduling, bash, logging, devops, linux  
Aplica a : cron al estilo Vixie (cron 3.x de Debian y Ubuntu, cronie de RHEL) en Linux; notas para macOS y contenedores   -->

Aprende qué hace cron, lee y escribe una programación de cron, ejecuta un script de Bash "hello world" como un trabajo de cron, encuentra los registros y evita los errores clásicos (entorno mínimo, signos de porcentaje, ejecuciones superpuestas, salida perdida).

Gran parte del trabajo de DevOps es repetición: rotar registros cada noche, respaldar una base de datos a las 02:00, limpiar una carpeta temporal cada hora, enviar un reporte cada lunes. **cron** es el servicio clásico de Linux que hace esto por ti. Escribes una programación y un comando; cron ejecuta el comando en los momentos correctos, hayas iniciado sesión o no.

cron es simple, y esa es su fortaleza y su trampa. Inicia los trabajos con casi nada de entorno, descarta la salida a menos que la guardes, y con gusto inicia una segunda copia de un trabajo que aún no ha terminado. Este artículo enseña lo básico y luego los hábitos que evitan que un trabajo de cron falle en silencio.

## Requisitos previos

- Un sistema Linux donde tengas una cuenta de usuario normal. Los ejemplos se ejecutaron en Ubuntu 24.04 (cron al estilo Debian). Los sistemas de la familia RHEL usan la misma sintaxis de programación y difieren sobre todo en los nombres de los archivos de registro, que se cubren más abajo.
- El servicio cron instalado y en ejecución. Verifica:

  ```bash
  pgrep -a cron
  
  systemctl status cron
  ```

  El primer comando lista el proceso de cron; el segundo funciona en sistemas que usan systemd (en los sistemas de la familia RHEL el servicio se llama `crond`). Si falta cron, instálalo: `sudo apt install cron` en Debian o Ubuntu, `sudo dnf install cronie` en sistemas de la familia RHEL, y luego inícialo: `sudo systemctl enable --now cron`.
- Un editor de texto que puedas usar en una terminal (`nano` es el más fácil para principiantes).
- **Contenedores y macOS:** la mayoría de las imágenes de contenedor no ejecutan cron en absoluto, y nada lo inicia por ti. En macOS, cron existe pero Apple recomienda `launchd`, y cron puede necesitar permisos de privacidad adicionales. Este artículo supone un servidor o una VM Linux normal.

## Contexto

### Qué es cron

cron tiene dos partes que encontrarás:

- El **daemon de cron** (`cron` o `crond`): un proceso en segundo plano que se despierta cada minuto y pregunta "¿hay algún trabajo pendiente ahora?"
- El **crontab** ("tabla de cron"): un archivo de texto con trabajos, uno por línea. Cada usuario puede tener su propio crontab. Lo editas con el comando `crontab`, nunca abriendo el archivo directamente.

Esto es lo que sucede cada minuto:

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ (1) cron se despierta                                                   │
│ una vez por minuto                                                      │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ (2) cron lee las programaciones                                         │
│ /etc/crontab, /etc/cron.d/*, crontabs de usuario                        │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ (3) ¿la programación coincide con ahora?                                │
│ sí: continúa   no: espera al siguiente minuto                           │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ (4) cron inicia el trabajo                                              │
│ /bin/sh -c 'tu comando', entorno mínimo                                 │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ (5) el resultado va a algún lugar                                       │
│ tu >> archivo de registro, o correo; la ejecución se registra en syslog │
└─────────────────────────────────────────────────────────────────────────┘
```

Dos cosas de ese dibujo causan la mayoría de los problemas de los principiantes. El paso 4 usa un **entorno mínimo**, así que un comando que funciona en tu terminal puede fallar bajo cron. El paso 5 envía la salida al **correo**, no a tu pantalla, así que a menos que la redirijas tú mismo, no la verás.

### La programación: cinco campos y un comando

Cada línea de trabajo tiene cinco campos de tiempo y luego el comando. Los campos se separan con espacios:

```text
┌────────┐  ┌──────┐  ┌─────────────┐  ┌──────┐  ┌──────────────────┐
│ minuto │  │ hora │  │ día del mes │  │ mes  │  │ día de la semana │
│  0-59  │  │ 0-23 │  │    1-31     │  │ 1-12 │  │       0-7        │
└────┬───┘  └───┬──┘  └──────┬──────┘  └───┬──┘  └─────────┬────────┘
     │          │            │             │               │
   */15       9-17           *            *              1-5
```

El ejemplo bajo las cajas, `*/15 9-17 * * 1-5`, se lee: "cada 15 minutos, durante las horas 9 a 17, cualquier día del mes, en cualquier mes, de lunes a viernes". El campo de día de la semana acepta de 0 a 7, donde tanto 0 como 7 significan domingo, y 1 es lunes. Los meses y los días de la semana también se pueden escribir con nombres de tres letras como `jan` o `mon`.

El día del mes se refiere a la fecha del mes (1-31).

El mes se refiere al mes del año (1-12):

```text
┌─────┬─────────┬─────┬────────────┐
│ N.º │ Mes     │ N.º │ Mes        │
╞═════╪═════════╪═════╪════════════╡
│ 1   │ enero   │ 7   │ julio      │
├─────┼─────────┼─────┼────────────┤
│ 2   │ febrero │ 8   │ agosto     │
├─────┼─────────┼─────┼────────────┤
│ 3   │ marzo   │ 9   │ septiembre │
├─────┼─────────┼─────┼────────────┤
│ 4   │ abril   │ 10  │ octubre    │
├─────┼─────────┼─────┼────────────┤
│ 5   │ mayo    │ 11  │ noviembre  │
├─────┼─────────┼─────┼────────────┤
│ 6   │ junio   │ 12  │ diciembre  │
└─────┴─────────┴─────┴────────────┘
```

El día de la semana se refiere al día de la semana (0-7, domingo = 0 o 7):

```text
┌─────┬───────────┬─────┬─────────┐
│ N.º │ Día       │ N.º │ Día     │
╞═════╪═══════════╪═════╪═════════╡
│ 0   │ domingo   │ 4   │ jueves  │
├─────┼───────────┼─────┼─────────┤
│ 1   │ lunes     │ 5   │ viernes │
├─────┼───────────┼─────┼─────────┤
│ 2   │ martes    │ 6   │ sábado  │
├─────┼───────────┼─────┼─────────┤
│ 3   │ miércoles │ 7   │ domingo │
└─────┴───────────┴─────┴─────────┘
```

Los cuatro símbolos especiales que puedes usar en un campo:

```text
┌─────────┬──────────────────────┬────────────────────────────────────────┐
│ Símbolo │ Significado          │ Ejemplo                                │
╞═════════╪══════════════════════╪════════════════════════════════════════╡
│ *       │ todos los valores    │ * en el campo de hora = cada hora      │
├─────────┼──────────────────────┼────────────────────────────────────────┤
│ ,       │ una lista de valores │ 1,15 en día = los días 1 y 15          │
├─────────┼──────────────────────┼────────────────────────────────────────┤
│ -       │ un rango de valores  │ 1-5 en día de semana = lunes a viernes │
├─────────┼──────────────────────┼────────────────────────────────────────┤
│ /       │ un paso              │ */10 en minuto = cada 10 minutos       │
└─────────┴──────────────────────┴────────────────────────────────────────┘
```

Algunas programaciones que encontrarás a menudo:

```text
┌──────────────┬───────────────────────────────────────────┐
│ Programación │ Cuándo se ejecuta                         │
╞══════════════╪═══════════════════════════════════════════╡
│ * * * * *    │ Cada minuto                               │
├──────────────┼───────────────────────────────────────────┤
│ */5 * * * *  │ Cada 5 minutos                            │
├──────────────┼───────────────────────────────────────────┤
│ 0 * * * *    │ Al inicio de cada hora                    │
├──────────────┼───────────────────────────────────────────┤
│ 30 2 * * *   │ Todos los días a las 02:30                │
├──────────────┼───────────────────────────────────────────┤
│ 0 9 * * 1-5  │ De lunes a viernes a las 09:00            │
├──────────────┼───────────────────────────────────────────┤
│ 0 */6 * * *  │ Cada 6 horas (00:00, 06:00, 12:00, 18:00) │
├──────────────┼───────────────────────────────────────────┤
│ 15 3 * * 0   │ Todos los domingos a las 03:15            │
├──────────────┼───────────────────────────────────────────┤
│ 0 0 1 * *    │ A medianoche del día 1 de cada mes        │
├──────────────┼───────────────────────────────────────────┤
│ @reboot      │ Una vez, cuando inicia el servicio cron   │
└──────────────┴───────────────────────────────────────────┘
```

También hay palabras de atajo: `@hourly`, `@daily`, `@weekly`, `@monthly` y `@reboot`, escritas en lugar de los cinco campos. `@daily` significa `0 0 * * *`.

## Procedimiento

### Mirar tu crontab

1. Lista tu crontab actual. Un usuario nuevo no tiene ninguno:

   ```bash
   crontab -l
   ```

   Salida de ejemplo:

   ```text
   no crontab for jdoe
   ```

   `crontab -l` lista, `crontab -e` edita, y `crontab -r` elimina todo el archivo (consulta Advertencias antes de usarlo alguna vez).

### Crear un script hello world

2. Crea una carpeta para tus propios scripts y escribe el script. Un trabajo de cron suele ser un script, así que puedes probarlo primero a mano.

   ```bash
   mkdir -p ~/bin
   
   cat > ~/bin/hello.sh <<'EOF'
   #!/bin/bash
   echo "Hello, World! $(date '+%Y-%m-%d %H:%M:%S')"
   EOF
   
   chmod +x ~/bin/hello.sh
   ```

   La primera línea (`#!/bin/bash`) indica qué programa ejecuta el script. `chmod +x` hace ejecutable el archivo; sin él, cron recibe un error "Permission denied".

3. Ejecútalo a mano. Un script que falla en el prompt también fallará bajo cron.

   ```bash
   ~/bin/hello.sh
   ```

   Salida de ejemplo:

   ```text
   Hello, World! 2026-11-26 05:19:42
   ```

### Programarlo

4. Abre tu crontab en un editor.

   ```bash
   crontab -e
   ```

   La primera vez, cron puede preguntar qué editor usar; elige `nano`. Agrega esta línea al final, luego guarda y sal (en nano: `Ctrl-o`, Enter, `Ctrl-x`):

   ```text
   * * * * * /home/jdoe/bin/hello.sh >> /home/jdoe/hello.log 2>&1
   ```

   Lee la línea de izquierda a derecha:

   - `* * * * *`: se ejecuta cada minuto (bueno para pruebas, demasiado frecuente para trabajo real).
   - `/home/jdoe/bin/hello.sh`: el comando, con su **ruta completa**. No dependas de `~` ni de `PATH` en un trabajo de cron.
   - `>> /home/jdoe/hello.log`: agrega la salida a un archivo. `>>` agrega; un solo `>` sobrescribiría el archivo en cada ejecución.
   - `2>&1`: envía los mensajes de error al mismo lugar que la salida normal, para que no se pierda nada.

   También puedes cargar un crontab desde un archivo, lo cual es útil en scripts y automatización:

   ```bash
   crontab ~/mycrontab.txt
   ```

   Eso reemplaza todo tu crontab con el contenido del archivo.

5. Confirma que cron lo aceptó:

   ```bash
   crontab -l
   ```

   Salida de ejemplo:

   ```text
   * * * * * /home/jdoe/bin/hello.sh >> /home/jdoe/hello.log 2>&1
   ```

### Comprobar que se ejecutó: la salida de tu trabajo

6. Espera uno o dos minutos y luego lee el registro que escribe tu trabajo:

   ```bash
   cat ~/hello.log
   ```

   Salida de ejemplo:

   ```text
   Hello, World! 2026-11-26 05:20:01
   Hello, World! 2026-11-26 05:21:01
   Hello, World! 2026-11-26 05:22:01
   Hello, World! 2026-11-26 05:23:01
   ```

   cron inicia los trabajos al comienzo del minuto, por eso los segundos son `:01`. Para ver llegar líneas nuevas, usa `tail -f ~/hello.log` y presiona `Ctrl-c` para detenerlo.

### Comprobar que se ejecutó: el registro propio de cron

7. Tu registro muestra lo que imprimió el script. El registro de cron muestra que cron llegó a iniciar el trabajo, que es lo primero que hay que revisar cuando "no pasa nada". Dónde está depende del sistema:

   ```text
   ┌──────────────────────┬───────────────────────────────────────────┐
   │ Sistema              │ Dónde escribe cron su propio registro     │
   ╞══════════════════════╪═══════════════════════════════════════════╡
   │ Debian, Ubuntu       │ /var/log/syslog (filtra con grep CRON)    │
   ├──────────────────────┼───────────────────────────────────────────┤
   │ RHEL, Fedora, Rocky  │ /var/log/cron                             │
   ├──────────────────────┼───────────────────────────────────────────┤
   │ Sistemas con systemd │ journalctl -u cron (Debian), crond (RHEL) │
   └──────────────────────┴───────────────────────────────────────────┘
   ```

   En Debian o Ubuntu:

   ```bash
   sudo grep CRON /var/log/syslog | tail -3
   ```

   Salida de ejemplo (el nombre del host se reemplaza por `HOSTNAME`):

   ```text
   2026-11-26T05:23:01.842731+00:00 HOSTNAME CRON[3810]: (jdoe) CMD (/home/jdoe/bin/hello.sh >> /home/jdoe/hello.log 2>&1)
   ```

   La línea dice: a las 05:23:01, el proceso de cron 3810 ejecutó, como el usuario `jdoe`, el comando (`CMD`) que aparece entre paréntesis. Registra que el trabajo **se inició**; no dice si el trabajo tuvo éxito. Eso lo dice el archivo de salida del propio trabajo.

   En un sistema donde cron no escribe en `/var/log/syslog` (por ejemplo, un contenedor mínimo sin servicio de syslog), los mensajes de cron no se guardan en ninguna parte. Otra razón para escribir siempre tu propio archivo de registro.

### Entender el entorno de cron

8. La sorpresa más común de cron es que el entorno está casi vacío. Para verlo, programa un trabajo que guarde lo que cron proporciona:

   ```text
   * * * * * env | sort | grep -E '^(HOME|LOGNAME|PATH|SHELL|PWD)=' > /home/jdoe/env.txt
   ```

   Después de un minuto:

   ```bash
   cat ~/env.txt
   ```

   Salida de ejemplo:

   ```text
   HOME=/home/jdoe
   LOGNAME=jdoe
   PATH=/usr/bin:/bin
   PWD=/home/jdoe
   SHELL=/bin/sh
   ```

   Compáralo con tu terminal interactiva. `PATH` es solo `/usr/bin:/bin`, así que una herramienta en `/usr/local/bin` o en tu propio `~/bin` **no se encuentra** por nombre. `SHELL` es `/bin/sh`, no Bash, así que la sintaxis exclusiva de Bash en un comando de una línea puede no funcionar. Además, no se carga ninguno de tus ajustes de `.bashrc`.

   Tienes dos soluciones. La mejor es usar rutas completas en el trabajo. O definir variables al principio del crontab; se aplican a todos los trabajos que están debajo:

   ```text
   SHELL=/bin/bash
   PATH=/home/jdoe/bin:/usr/local/bin:/usr/bin:/bin
   MAILTO=""
   * * * * * env | sort | grep -E '^(PATH|SHELL|MAILTO)=' > /home/jdoe/env2.txt
   * * * * * hello.sh >> /home/jdoe/hello2.log 2>&1
   ```

   Salida de ejemplo de `env2.txt` después del siguiente minuto:

   ```text
   MAILTO=
   PATH=/home/jdoe/bin:/usr/local/bin:/usr/bin:/bin
   SHELL=/bin/bash
   ```

   Ahora `hello.sh` funciona por nombre porque `/home/jdoe/bin` está en `PATH`. Las variables definidas así son texto simple: escríbelas completas y no uses `$HOME` ni `~` en las asignaciones.

### Leer una falla

9. Un trabajo que no encuentra su comando imprime un error.
   Si usamos `2>&1`, podemos redirigir tanto la salida estándar como el error estándar al archivo de registro, así que el error queda en el registro:

   ```text
   * * * * * mytool_missing >> /home/jdoe/fail.log 2>&1
   ```

   ```bash
   cat ~/fail.log
   ```

   Salida de ejemplo:

   ```text
   /bin/sh: 1: mytool_missing: not found
   /bin/sh: 1: mytool_missing: not found
   ```

   Sin `2>&1`, este mensaje no estaría en el archivo. Iría al correo (siguiente paso), y no verías nada. Un buen primer paso de depuración es ejecutar en una terminal la línea de comando exacta del crontab con un entorno limpio:

   ```bash
   env -i /bin/sh -c '/home/jdoe/bin/hello.sh'
   ```

   `env -i` inicia el comando con un entorno vacío, que se parece a lo que proporciona cron.

### ¿Adónde va la salida?

Cron envía su salida por correo si no la rediriges.

10. Si no rediriges la salida, cron intenta **enviarla por correo** al dueño del trabajo (o a la dirección de `MAILTO`). La mayoría de los servidores no tienen un sistema de correo, así que la salida se descarta, y cron registra ese hecho:

    ```text
    2026-11-26T05:22:01.838543+00:00 HOSTNAME CRON[3780]: (CRON) info (No MTA installed, discarding output)
    ```

   Trata esta línea como una advertencia: tu trabajo imprimió algo y nadie lo vio. Redirige la salida a un archivo como en el paso 4, o define `MAILTO=""` para decir "no quiero correo".

   Cron escribe estos mensajes en su propio registro. En Ubuntu y Debian, por defecto, ese registro es `/var/log/syslog`, así que revísalo con `sudo grep CRON /var/log/syslog | tail -3`. En sistemas con systemd, `journalctl -u cron` también los muestra.

### Dos trampas en la línea de comando

11. **El signo de porcentaje.** En un crontab, un `%` sin escapar significa "fin de línea", y el resto se convierte en entrada del comando. Un trabajo pensado para agregar la fecha de hoy a un nombre de archivo se rompe:

    ```text
    * * * * * date +%F >> /home/jdoe/pct.log 2>&1
    ```

   El archivo de registro pct.log no se crea y no contiene la fecha esperada, porque el `%F` no se escapó.

    El registro de cron muestra lo que realmente ejecutó:

    ```text
    2026-11-26T05:23:01.843037+00:00 HOSTNAME CRON[3811]: (jdoe) CMD (date +)
    ```

    Todo desde `%F` en adelante se cortó, y el trabajo no produjo ningún archivo de salida. Pon una barra invertida antes de cada `%`:

    ```text
    * * * * * date +\%F >> /home/jdoe/pct-ok.log 2>&1
    ```

    ```bash
    cat ~/pct-ok.log
    ```

    Salida de ejemplo:

    ```text
    2026-11-26
    2026-11-26
    ```

    Un hábito más limpio es poner todo lo que lleve `%` dentro de un script y llamar al script desde cron.

12. **Ejecuciones superpuestas.** Si un trabajo tarda más que el intervalo entre ejecuciones, cron inicia otra copia. Dos respaldos que escriben en el mismo archivo, o dos volcados de base de datos a la vez, causan daño real. Usa `flock` (parte de util-linux, en casi todos los sistemas Linux) para permitir una sola copia:

    ```text
    * * * * * /usr/bin/flock -n /tmp/slow.lock /home/jdoe/bin/slow.sh >> /home/jdoe/slow.log 2>&1
    ```

    `flock` significa *file lock* (candado de archivo). Toma un candado sobre un archivo (aquí `/tmp/slow.lock`). Mientras una ejecución tiene el candado, otro `flock` sobre el mismo archivo no puede tomarlo. Con `-n`, la ejecución que encuentra el candado ocupado termina de inmediato y nunca inicia el trabajo. Cuando la primera ejecución termina, libera el candado, y la siguiente puede tomarlo.

    `-n` significa "no esperes: si el candado está tomado, omite esta ejecución". Aquí `slow.sh` tarda 90 segundos y cron quiere ejecutarlo cada minuto:

    ```bash
    cat ~/slow.log
    ```

    Salida de ejemplo:

    ```text
    slow start 05:20:01
    slow end 05:21:31
    slow start 05:22:01
    ```

    La ejecución de las 05:21 se omitió porque la de las 05:20 seguía en marcha; la siguiente ejecución comenzó cuando el candado quedó libre.

### Trabajos de todo el sistema

13. Además de los crontabs de usuario, cron lee los archivos de `/etc/cron.d` y las carpetas de programación `/etc/cron.hourly`, `/etc/cron.daily`, `/etc/cron.weekly` y `/etc/cron.monthly`. Un script colocado en una de esas carpetas se ejecuta con esa periodicidad, como root, sin necesidad de una línea de crontab.

    ```bash
    ls /etc/cron.d /etc/cron.daily
    ```

    Salida de ejemplo (Ubuntu 24.04):

    ```text
    /etc/cron.d:
    e2scrub_all

    /etc/cron.daily:
    apt-compat
    dpkg
    logrotate
    ```

    Los archivos de `/etc/cron.d` usan un formato ligeramente distinto: hay una **sexta columna para el usuario** que ejecuta el trabajo, entre la programación y el comando. No se editan estos archivos con `crontab -e`. Cada trabajo es un archivo en `/etc/cron.d`. Por ejemplo, para ejecutar `/home/jdoe/bin/hello.sh` como `jdoe` cada minuto, crea como root el archivo `/etc/cron.d/hello-jdoe` con esta única línea:

    ```text
    * * * * * jdoe /home/jdoe/bin/hello.sh >> /home/jdoe/system.log 2>&1
    ```

    Crea el archivo `/etc/cron.d/hello-jdoe` con `tee`, que escribe en ese archivo el texto entre `<<'EOF'` y `EOF`. `> /dev/null` oculta la copia que `tee` imprimiría en pantalla. Luego pon el modo del archivo en 644 con `chmod`:

    ```bash
    sudo tee /etc/cron.d/hello-jdoe > /dev/null <<'EOF'
    * * * * * jdoe /home/jdoe/bin/hello.sh >> /home/jdoe/system.log 2>&1
    EOF
    
    sudo chmod 644 /etc/cron.d/hello-jdoe
    ```

    Los archivos de `/etc/cron.d` deben pertenecer a root, no deben ser escribibles por otros (`chmod 644`), y sus nombres solo pueden contener letras, dígitos, guiones bajos y guiones; de lo contrario cron los ignora. Debes ser root (o usar `sudo`) para crearlos. Los archivos de sistema son buenos para trabajos que pertenecen al servidor y no a una persona, y pueden administrarse con herramientas de configuración como Ansible.

### Hábitos que hacen confiables los trabajos de cron

14. Estas son las prácticas que importan en el trabajo de DevOps. Todas son baratas, y ahorran horas de depuración.

    - **Pon la lógica en un script y mantén corta la línea del crontab.** Un script se puede probar a mano, mantener en control de versiones y revisar. La línea del crontab solo lo llama.
    - **Usa rutas completas** para el script, para las herramientas que llama (`/usr/bin/curl`) y para los archivos que lee o escribe. O define `PATH` al principio del crontab.
    - **Redirige siempre la salida**, `>> /path/to/job.log 2>&1`, y pon una marca de tiempo en lo que imprime el script para que un registro te diga cuándo ocurrieron las cosas.
    - **Haz que los trabajos sean seguros de ejecutar dos veces.** Un trabajo que se omitió, se interrumpió o se ejecutó otra vez no debería romper nada. Escribe los archivos con un nombre temporal y renómbralos al terminar, y usa `flock` para evitar la superposición.
    - **Termina con un estado de salida.** Devuelve 0 si tuvo éxito y distinto de cero si falló (`exit 1`), y empieza los scripts de Bash con `set -euo pipefail` para que los errores detengan el script en lugar de pasar en silencio.
    - **Entérate de cuándo dejó de funcionar.** Los registros que nadie lee no ayudan. Para los trabajos importantes, haz que el script llame a un sistema de monitoreo o a un webhook de alertas cuando falle, o usa una comprobación de "latido" (heartbeat) que alerte cuando el trabajo **no** reportó.
    - **Mantén tu crontab en control de versiones.** Guárdalo con `crontab -l > crontab.txt`, confirma ese archivo en el repositorio e instálalo con `crontab crontab.txt`. Si se pierde el servidor, se pierde también un crontab que nadie anotó.
    - **Recorta los registros.** Un trabajo que escribe cada minuto llena un disco. Configura `logrotate` para tus archivos de registro, o escríbelos en un lugar que ya se rote.
    - **No guardes contraseñas en un crontab ni en la línea de comando.** Cualquiera con acceso a la lista de procesos o al archivo puede leerlas. Haz que el script lea las credenciales desde un archivo protegido o un servicio de secretos.

    Ten claro lo que cron no es. cron no reintenta un trabajo fallido, no conoce dependencias entre trabajos, y no ejecuta los trabajos que se perdieron mientras la máquina estaba apagada (a menos que uses `anacron`, que muchos sistemas orientados al escritorio incluyen). Si necesitas esas cosas, mira los **temporizadores de systemd** en un solo servidor, un **pipeline de CI** programado para trabajo relacionado con compilaciones, o un **CronJob** de Kubernetes para trabajos dentro de un clúster. La idea de una programación de cinco campos se traslada a todos ellos.

## Verificación

Demuestra que todo el ciclo funciona con un pequeño trabajo de prueba y luego apágalo.

```bash
crontab -l > ~/crontab.backup          # keep a copy of what you have now

( crontab -l 2>/dev/null; echo '* * * * * echo "cron test $(date +\%T)" >> /home/jdoe/cron-test.log 2>&1' ) | crontab -

sleep 70

cat ~/cron-test.log
```

Resultado esperado: después de cerca de un minuto, `cron-test.log` tiene una línea como `cron test 05:31:01`, y después de otro minuto una segunda. Revisa también el registro de cron (`sudo grep CRON /var/log/syslog | tail`) para ver la línea `CMD` correspondiente.

Para apagar la prueba, ejecuta `crontab -e` y borra la línea de prueba, o restaura tu copia con `crontab ~/crontab.backup`. Si tu crontab estaba vacío antes de la prueba, el archivo de respaldo estará vacío; instalar un archivo vacío está bien y elimina la línea de prueba.

## Advertencias

- **`crontab -r` borra todo tu crontab sin pedir confirmación.** Está justo al lado de `-e` en el teclado. Usa `crontab -e` para quitar una sola línea, y conserva una copia hecha con `crontab -l > crontab.backup`. Algunos sistemas ofrecen `crontab -ir` para preguntar primero.
- **`crontab file` lo reemplaza todo.** Instalar desde un archivo sobrescribe todos los trabajos existentes. Parte de la salida de `crontab -l` si quieres agregarles algo.
- **El entorno mínimo.** Sin `.bashrc`, un `PATH` corto, `SHELL=/bin/sh`. Cuando un trabajo funciona en la terminal y falla en cron, el entorno es el primer sospechoso.
- **El día del mes y el día de la semana se combinan con OR.** `0 9 15 * 1` no significa "el día 15, si es lunes". En el cron clásico se ejecuta el día 15 **y** todos los lunes. Si necesitas el AND, programa el trabajo todos los días y comprueba la fecha dentro del script.
- **Zona horaria y horario de verano.** cron usa la hora local del servidor. Muchos servidores usan UTC. Un trabajo programado a las 02:30 puede omitirse o ejecutarse dos veces cuando cambian los relojes en una zona horaria local. Prefiere servidores en UTC para los trabajos importantes, y evita programar en la hora en que cambian los relojes.
- **No se ejecutan los trabajos de horas perdidas.** Si la máquina estaba apagada a las 02:00, el trabajo de las 02:00 no se ejecuta cuando vuelve. Usa `@reboot` o `anacron` cuando eso importe.
- **Los trabajos cada minuto son caros.** Un trabajo cada minuto con un arranque lento (una JVM, un entorno virtual de Python, una conexión a base de datos) desperdicia recursos. Comprueba si basta con cada 5 o 15 minutos.
- **Finales de línea de Windows.** Un script guardado con finales de línea de Windows (CRLF) falla con errores extraños como `bad interpreter`. Mantén los scripts en formato Unix (LF).
- **Permisos.** El script debe poder ser ejecutado por el usuario del trabajo, y cada carpeta de su ruta debe ser legible. Un "Permission denied" en tu registro casi siempre es esto.
- **Quién puede usar cron.** Si existen `/etc/cron.allow` o `/etc/cron.deny`, ellos deciden qué usuarios pueden tener un crontab.
- **Contenedores.** Un contenedor que debe ejecutar trabajos de cron necesita el servicio cron iniciado dentro de él, y sus registros necesitan un lugar adonde ir. En Kubernetes usa un CronJob en lugar de ejecutar cron dentro de un pod.
- **Una línea de crontab no es un shell.** Los pipelines complejos, las comillas y los signos `%` son más fáciles de hacer bien en un script que en el crontab.

## Referencias

- `man 5 crontab` (el formato del archivo crontab y sus reglas), `man 1 crontab` y `man 8 cron` en tu sistema
- Manual de referencia de GNU Bash, [Bourne Shell Builtins" (`exit`)](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html)
- Manual de referencia de GNU Bash, [The Set Builtin" (`set -e`, `set -u`, `set -o pipefail`)](https://www.gnu.org/software/bash/manual/html_node/The-Set-Builtin.html)
- `man 1 flock` en tu sistema, para el bloqueo

[Return to main page]({{site.baseurl}}/)
