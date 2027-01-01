---

layout: default
title: sudo
permalink: /sudo-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 13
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

## Usando sudo: ejecuta comandos con privilegios elevados

<!-- Wed 2026Nov25 22:54:13 PST  
Tags ......: sudo, linux, privileges, sudoers, cron, devops  
Aplica a : sudo 1.9 en Linux (Debian/Ubuntu y la familia RHEL); macOS es similar   -->

Aprende qué hace sudo, cuándo usarlo en lugar de iniciar sesión como root, sus opciones más útiles, cómo ejecutar comandos como otro usuario y cómo usarlo de forma segura en trabajos de cron y en scripts de Bash, con ejemplos de DevOps y una introducción a sudoers.

La mayoría de los archivos y servicios de un servidor Linux pertenecen a la cuenta **root**, el administrador que puede hacer cualquier cosa. El trabajo diario no debería hacerse como root, porque un solo error de tecleo puede borrar un sistema. `sudo` resuelve esto: sigues siendo un usuario normal, y cuando un solo comando necesita más poder, pones `sudo` delante. sudo comprueba que tengas permiso, te pide **tu** contraseña, escribe una línea de log y ejecuta solo ese comando con los derechos adicionales. Como ingeniero de DevOps lo usarás todos los días para reiniciar servicios, leer logs protegidos, instalar paquetes y ejecutar pasos de despliegue, y lo volverás a encontrar dentro de trabajos de cron, scripts y pipelines, donde se comporta de forma distinta que en la terminal. Este artículo explica cómo funciona y cómo usarlo de forma segura.

## Requisitos previos

- Una máquina Linux (o macOS) y un usuario al que se le permita usar sudo. En Debian y Ubuntu eso significa ser miembro del grupo `sudo`; en la familia RHEL es el grupo `wheel`. Comprueba:

  ```bash
  id

  sudo -V | head -1
  ```

  Salida de ejemplo para un usuario del grupo `sudo`:

  ```text
  uid=1001(jdoe) gid=1001(jdoe) groups=1001(jdoe),27(sudo)
  Sudo version 1.9.15p5
  ```

  Tus números y tu versión serán distintos. Si no se encuentra `sudo`, instálalo como root con tu administrador de paquetes (`apt install sudo`, `dnf install sudo`).
- Una máquina de pruebas, una máquina virtual o un contenedor para los pasos de práctica. Varios pasos crean usuarios y editan reglas de sudo.
- Conocimientos básicos de shell: ejecutar comandos, leer la salida, editar un archivo.
- Los pasos de práctica usan estas cuentas de ejemplo: `jdoe` (un administrador del grupo `sudo`), `appuser` (una cuenta de servicio), `deploy` (una cuenta de despliegue con un solo permiso estrecho) y `ciagent` (un runner de CI). Se crean en las secciones que las necesitan.

## Contexto

### Por qué sudo y no la cuenta root

Puedes iniciar sesión como root, o cambiar a root con `su`, pero ambos te dan una shell completa de root mientras siga abierta. sudo está construido en torno al **mínimo privilegio**: darle a una persona solo los derechos que necesita, solo cuando los necesita, y dejar un registro.

```text
┌──────────────────────┬──────────────────────────┬────────────────────────┬────────────────────────────┐
│                      │ sudo                     │ su                     │ inicio de sesión como root │
╞══════════════════════╪══════════════════════════╪════════════════════════╪════════════════════════════╡
│ Contraseña de quién  │ la tuya                  │ la del usuario destino │ la de root                 │
├──────────────────────┼──────────────────────────┼────────────────────────┼────────────────────────────┤
│ Alcance              │ un comando (o una shell) │ una shell completa     │ una sesión completa        │
├──────────────────────┼──────────────────────────┼────────────────────────┼────────────────────────────┤
│ Reglas por usuario   │ sí, en sudoers           │ no                     │ no                         │
├──────────────────────┼──────────────────────────┼────────────────────────┼────────────────────────────┤
│ Registro de comandos │ una línea por comando    │ inicio y fin de sesión │ ninguno por comando        │
└──────────────────────┴──────────────────────────┴────────────────────────┴────────────────────────────┘
```

Tres consecuencias importan en la práctica:

- Escribes tu propia contraseña, así que no hay una contraseña de root compartida que repartir ni que rotar cuando alguien se va.
- Cada comando se registra con el nombre de la persona que lo ejecutó.
- Las reglas pueden permitir que un usuario ejecute un comando y nada más.

### Qué pasa cuando ejecutas sudo

```text
┌────────────────────────────────────────────────────────────────────────┐
│ (1) Escribes: sudo <command>                                           │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│ (2) sudo revisa las reglas en /etc/sudoers y /etc/sudoers.d/           │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│ (3) Si hace falta, pide TU contraseña y la recuerda por un tiempo      │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│ (4) sudo escribe una línea de log: quién, qué comando, como quién      │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│ (5) sudo ejecuta el comando como el usuario destino (root por defecto) │
└────────────────────────────────────────────────────────────────────────┘
```

El programa `sudo` tiene el bit **setuid**, lo que significa que arranca con los derechos de root sea cual sea el usuario que lo ejecute. Lo puedes ver en los permisos, la `s` en el campo del propietario:

```bash
ls -l /usr/bin/sudo
```

Salida de ejemplo:

```text
-rwsr-xr-x 1 root root 335120 Oct  6 13:51 /usr/bin/sudo
```

### Las reglas viven en sudoers

sudo lee sus reglas de `/etc/sudoers` y de los archivos de `/etc/sudoers.d/`. Mira las reglas por defecto en Debian o Ubuntu con este comando (el filtro oculta los comentarios y las líneas en blanco):

```bash
sudo grep -v '^#' /etc/sudoers | grep -v '^$'
```

Salida de ejemplo:

```text
Defaults	env_reset
Defaults	mail_badpass
Defaults	secure_path="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/snap/bin"
Defaults	use_pty
root	ALL=(ALL:ALL) ALL
%admin ALL=(ALL) ALL
%sudo	ALL=(ALL:ALL) ALL
@includedir /etc/sudoers.d
```

Las líneas `Defaults` cambian cómo se comporta sudo. La línea `%sudo` dice que todos los miembros del grupo `sudo` (un `%` al inicio significa un grupo) pueden ejecutar cualquier comando, como cualquier usuario y grupo, en cualquier host. La última línea incorpora los archivos adicionales. Una regla tiene cinco partes:

```text
┌────────┬─────────────┬──────────────────┬────────────────┬─────────────────────────────────┐
│ deploy │ ALL         │ =(root)          │ NOPASSWD:      │ /usr/local/bin/restart-myapp.sh │
╞════════╪═════════════╪══════════════════╪════════════════╪═════════════════════════════════╡
│ quién  │ en qué host │ como qué usuario │ sin contraseña │ qué comando                     │
└────────┴─────────────┴──────────────────┴────────────────┴─────────────────────────────────┘
```

Lee la regla de ejemplo así: el usuario `deploy`, en cualquier host, puede ejecutar como `root`, sin contraseña, el comando `/usr/local/bin/restart-myapp.sh`.

## Procedimiento

### Ejecuta un comando como root

1. Pon `sudo` delante del comando. La primera vez, sudo te pide tu propia contraseña.

   ```bash
   sudo whoami
   ```

   Salida de ejemplo:

   ```text
   [sudo] password for jdoe:
   root
   ```

   No se muestra nada mientras escribes la contraseña. El comando se ejecutó como `root`.

2. Ejecuta otro comando enseguida. sudo recuerda que te autenticaste, **para la misma terminal**, durante unos minutos, así que no vuelve a preguntar.

   ```bash
   sudo id
   ```

   Salida de ejemplo:

   ```text
   uid=0(root) gid=0(root) groups=0(root)
   ```

3. Controla la contraseña recordada.

   ```bash
   sudo -v      # refresh the timer without running a command

   sudo -k      # forget it now: the next sudo asks again
   ```

   Usa `sudo -k` antes de alejarte de una terminal compartida.

### Mira qué puedes hacer

1. Lista tus derechos de sudo.

   ```bash
   sudo -l
   ```

   Salida de ejemplo para un administrador:

   ```text
   Matching Defaults entries for jdoe on HOSTNAME:
       env_reset, mail_badpass, secure_path=/usr/local/sbin\:/usr/local/bin\:/usr/sbin\:/usr/bin\:/sbin\:/bin\:/snap/bin, use_pty

   User jdoe may run the following commands on HOSTNAME:
       (ALL : ALL) ALL
   ```

   `(ALL : ALL) ALL` significa cualquier usuario, cualquier grupo, cualquier comando. Una cuenta restringida recibe una lista más corta, que verás más adelante para el usuario `deploy`.

2. Como administrador también puedes listar los derechos de otro usuario.

   ```bash
   sudo -l -U deploy
   ```

### Opciones y banderas comunes

```text
┌──────────┬───────────────────────────────────────────────┬──────────────────────────────┐
│ Opción   │ Qué hace                                      │ Ejemplo                      │
╞══════════╪═══════════════════════════════════════════════╪══════════════════════════════╡
│ -u USER  │ ejecuta como USER en lugar de root            │ sudo -u appuser id           │
├──────────┼───────────────────────────────────────────────┼──────────────────────────────┤
│ -g GROUP │ ejecuta con GROUP como grupo primario         │ sudo -u appuser -g deploy id │
├──────────┼───────────────────────────────────────────────┼──────────────────────────────┤
│ -i       │ shell de inicio de sesión del usuario destino │ sudo -i                      │
├──────────┼───────────────────────────────────────────────┼──────────────────────────────┤
│ -s       │ shell como el usuario destino                 │ sudo -s                      │
├──────────┼───────────────────────────────────────────────┼──────────────────────────────┤
│ -l       │ lista lo que puedes ejecutar                  │ sudo -l                      │
├──────────┼───────────────────────────────────────────────┼──────────────────────────────┤
│ -n       │ nunca pide contraseña, falla en su lugar      │ sudo -n true                 │
├──────────┼───────────────────────────────────────────────┼──────────────────────────────┤
│ -v       │ renueva la contraseña recordada               │ sudo -v                      │
├──────────┼───────────────────────────────────────────────┼──────────────────────────────┤
│ -k       │ olvida la contraseña recordada                │ sudo -k                      │
├──────────┼───────────────────────────────────────────────┼──────────────────────────────┤
│ -E       │ conserva tus variables de entorno             │ sudo -E env                  │
├──────────┼───────────────────────────────────────────────┼──────────────────────────────┤
│ -e       │ edita un archivo de forma segura (sudoedit)   │ sudoedit /etc/hosts          │
├──────────┼───────────────────────────────────────────────┼──────────────────────────────┤
│ -V       │ muestra la versión de sudo                    │ sudo -V                      │
└──────────┴───────────────────────────────────────────────┴──────────────────────────────┘
```

Dos hábitos que vale la pena crear: usa `--` antes del comando cuando empiece con un guion, para que sudo no lo lea como una opción propia, y usa `sudo -l` siempre que no estés seguro de lo que puedes ejecutar.

### Ejecuta comandos como otro usuario

Root es solo el valor por defecto. Con `-u` puedes ejecutar un comando como cualquier usuario que las reglas permitan, que es la forma de probar lo que ve una cuenta de servicio.

1. Ejecuta un comando como la cuenta de servicio `appuser`.

   ```bash
   sudo -u appuser whoami

   sudo -u appuser id
   ```

   Salida de ejemplo:

   ```text
   appuser
   uid=1002(appuser) gid=1002(appuser) groups=1002(appuser)
   ```

2. Agrega `-g` para ejecutar con otro grupo primario.

   ```bash
   sudo -u appuser -g deploy id
   ```

   Salida de ejemplo:

   ```text
   uid=1002(appuser) gid=1003(deploy) groups=1003(deploy),1002(appuser)
   ```

3. Inicia una shell de inicio de sesión como ese usuario con `-i`. Se comporta como iniciar sesión como `appuser`: cambia al directorio personal de ese usuario y carga el perfil de ese usuario. Escribe `exit` para volver.

   ```bash
   sudo -iu appuser
   ```

4. Compara las dos formas de obtener una shell de root. `sudo -i` es una shell de inicio de sesión, y `sudo -s` conserva más de tu entorno. Ambas son cómodas, pero una shell de root es justo lo que sudo intenta evitar, así que usa un solo comando cuando puedas.

   ```bash
   cd /tmp

   sudo -i pwd

   sudo pwd
   ```

   Salida de ejemplo:

   ```text
   /root
   /tmp
   ```

   Con `-i` el comando se ejecutó en el directorio personal de root. Un `sudo` simple se ejecuta en tu directorio actual.

### El entorno que sudo le da a tu comando

sudo no le entrega todo tu entorno al comando. Por defecto lo reinicia (`env_reset`) y fija un `PATH` seguro (`secure_path`). También registra quién eres realmente.

1. Muestra el entorno que ve un comando de sudo.

   ```bash
   sudo env | grep -E '^(HOME|USER|LOGNAME|SUDO_USER|SUDO_UID|SUDO_COMMAND|PATH)='
   ```

   Salida de ejemplo:

   ```text
   PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/snap/bin
   LOGNAME=root
   USER=root
   HOME=/root
   SUDO_COMMAND=/usr/bin/env
   SUDO_USER=jdoe
   SUDO_UID=1001
   ```

   `SUDO_USER` es el usuario original. Los scripts lo usan para saber quién los inició.

2. Mira qué pasa con tus propias variables.

   ```bash
   export MYVAR=hello

   sudo env | grep MYVAR || echo "MYVAR not passed"
   ```

   Salida de ejemplo:

   ```text
   MYVAR not passed
   ```

3. Pasa una variable a propósito, ya sea para un comando o por nombre.

   ```bash
   sudo MYVAR=other env | grep MYVAR

   sudo --preserve-env=MYVAR env | grep MYVAR

   sudo -E env | grep MYVAR
   ```

   Salida de ejemplo:

   ```text
   MYVAR=other
   MYVAR=hello
   MYVAR=hello
   ```

   `-E` conserva todo, así que prefiere `--preserve-env=NAME` o un `NAME=value` puntual.

4. Conoce la trampa de `command not found`. Una herramienta instalada en tu propio `~/bin` está en tu `PATH`, pero sudo usa `secure_path`, que no la incluye.

   ```bash
   export PATH=$HOME/bin:$PATH

   mytool

   sudo mytool

   sudo "$(command -v mytool)"
   ```

   Salida de ejemplo:

   ```text
   mytool ran as jdoe
   sudo: mytool: command not found
   mytool ran as root
   ```

   La solución es dar la ruta completa, como en la última línea.

### Redirecciones, comodines y edición de archivos

sudo se aplica solo al comando que lo sigue. Tu propia shell maneja las redirecciones y los comodines **antes** de que sudo se ejecute, con tus derechos.

1. Una redirección falla:

   ```bash
   sudo echo hi > /srv/lab-demo.txt
   ```

   Salida de ejemplo:

   ```text
   bash: line 16: /srv/lab-demo.txt: Permission denied
   ```

   `echo` se ejecutó como root, pero la shell que abre `/srv/lab-demo.txt` es la tuya. (Las palabras `line 16` aparecen porque el ejemplo se ejecutó desde un script.)

2. Deja que un proceso de root haga la escritura con `tee`, o inicia una shell completa bajo sudo.

   ```bash
   echo hi | sudo tee /srv/lab-demo.txt

   sudo sh -c 'echo hi > /srv/lab-demo.txt'
   ```

   Salida de ejemplo del primer comando:

   ```text
   hi
   ```

   `tee` escribe su entrada en el archivo y además la imprime. Agrega `-a` para anexar en lugar de sobrescribir.

3. Los comodines tienen el mismo problema. Esto falla porque tu shell no puede listar un directorio que solo root puede leer, así que `/root/*` llega a `ls` sin expandir:

   ```bash
   sudo ls /root/*
   ```

   Salida de ejemplo:

   ```text
   ls: cannot access '/root/*': No such file or directory
   ```

   Usa `sudo ls /root`, o `sudo sh -c 'ls /root/*'`.

4. Para editar un archivo protegido, usa `sudoedit` (igual que `sudo -e`). Copia el archivo a un archivo temporal, lo abre en **tu** editor como **tu** usuario y lo copia de vuelta cuando guardas, así que el editor mismo nunca se ejecuta como root.

   ```bash
   sudoedit /srv/lab-demo.txt
   ```

   El editor viene de la variable `SUDO_EDITOR`, `VISUAL` o `EDITOR`.

### Encadena y agrupa comandos con sudo

sudo eleva **un** comando: el que está escrito justo después de él. Los operadores como `&&`, `||`, `;`, `|` y las formas de agrupación `( )` y `{ }` los entiende **tu** shell, que divide la línea en comandos separados antes de que sudo intervenga. Solo el comando que sigue a `sudo` se ejecuta con derechos adicionales.

```text
┌──────────────────────────┬──────────────────┬───────────────────────────┐
│ sudo mkdir /srv/grp-demo │ &&               │ touch /srv/grp-demo/a.txt │
╞══════════════════════════╪══════════════════╪═══════════════════════════╡
│ se ejecuta como root     │ tu shell los une │ se ejecuta como tú        │
└──────────────────────────┴──────────────────┴───────────────────────────┘
```

1. Mira qué parte se eleva. Con `&&` y `;`, solo el primer comando se eleva.

   ```bash
   sudo id -un && id -un

   sudo id -un; id -un
   ```

   Salida de ejemplo:

   ```text
   root
   jdoe
   root
   jdoe
   ```

2. Mira cómo se rompe una cadena. `mkdir` se ejecuta como root y crea un directorio en el que solo root puede escribir, y luego `touch`, que no está elevado, no puede crear un archivo en él.

   ```bash
   sudo mkdir /srv/grp-demo && touch /srv/grp-demo/a.txt
   ```

   Salida de ejemplo:

   ```text
   touch: cannot touch '/srv/grp-demo/a.txt': Permission denied
   ```

3. Arréglalo de una de tres formas.

   **Opción A: pon sudo delante de cada comando.** Simple y explícito; es lo mejor cuando solo hay dos o tres.

   ```bash
   sudo mkdir -p /srv/grp-demo && sudo touch /srv/grp-demo/b.txt
   ```

   **Opción B: ejecuta todo el grupo en una sola shell de root con `sh -c`.** Pon el grupo entre comillas simples para que tu shell lo pase sin tocarlo.

   ```bash
   sudo sh -c 'mkdir -p /srv/grp-demo && touch /srv/grp-demo/c.txt'
   ```

   **Opción C: entrega un script corto a una shell de root con un here-document.** Es lo mejor para muchas líneas.

   ```bash
   sudo bash <<'EOS'
   id -un
   mkdir -p /srv/grp-demo
   touch /srv/grp-demo/d.txt
   echo "done as $(id -un)"
   EOS
   ```

   Salida de ejemplo de la opción C:

   ```text
   root
   done as root
   ```

   Comprueba quién es el dueño de los resultados:

   ```bash
   ls -l /srv/grp-demo
   ```

   Salida de ejemplo:

   ```text
   total 0
   -rw-r--r-- 1 root root 0 Nov 26 07:02 b.txt
   -rw-r--r-- 1 root root 0 Nov 26 07:02 c.txt
   -rw-r--r-- 1 root root 0 Nov 26 07:02 d.txt
   ```

   Los tres archivos pertenecen a root. El primer intento, `a.txt`, nunca se creó.

4. Ten en cuenta que una tubería (pipe) tiene la misma división. En `sudo cmd1 | cmd2`, solo `cmd1` se eleva. Para ejecutar ambos como root, pon la tubería dentro de `sh -c`.

   ```bash
   sudo id -un | tr a-z A-Z; id -un | tr a-z A-Z

   sudo sh -c 'id -un | tr a-z A-Z'
   ```

   Salida de ejemplo:

   ```text
   ROOT
   JDOE
   ROOT
   ```

5. Recuerda que sudo no puede ejecutar los comandos internos de la shell (built-ins). `cd` es parte de la shell, no un programa, así que `sudo cd` falla. Haz el `cd` dentro de la shell de root.

   ```bash
   sudo cd /root

   sudo sh -c 'cd /root && pwd'
   ```

   Salida de ejemplo:

   ```text
   sudo: cd: command not found
   sudo: "cd" is a shell built-in command, it cannot be run directly.
   sudo: the -s option may be used to run a privileged shell.
   sudo: the -D option may be used to run a command in a specific directory.
   /root
   ```

6. Cuida las comillas cuando el grupo usa variables. Las comillas dobles dejan que **tu** shell expanda una variable antes de que sudo se ejecute; las comillas simples pasan el texto a la shell de root, que tiene un entorno reiniciado y no conoce tu variable.

   ```bash
   NAME=world

   sudo sh -c "echo hello $NAME"                    # your shell expands $NAME

   sudo sh -c 'echo "hello $NAME"'                  # root's shell does: NAME is not set there

   sudo sh -c 'echo "hello $1"' _ "$NAME"           # pass it as an argument: safest

   sudo NAME=$NAME sh -c 'echo "hello $NAME"'       # or set it for that one command
   ```

   Salida de ejemplo:

   ```text
   hello world
   hello 
   hello world
   hello world
   ```

   La tercera forma, pasar los valores como argumentos (`$1`), es la más segura porque el valor nunca se pega dentro de código que una shell interpreta. El `_` ocupa el lugar del nombre del script que `sh -c` reserva como `$0`.

7. Conoce las formas de agrupación que no elevan. `( sudo cmd1; cmd2 )` sigue elevando solo `cmd1`, y `sudo ( cmd1; cmd2 )` o `sudo { cmd1; cmd2; }` son errores de sintaxis, porque sudo espera el nombre de un programa. Usa `sudo sh -c '...'` para un grupo.

Una palabra de precaución: `sudo sh -c` es una shell de root para el texto que le des. Eso está bien en tus propios comandos, pero no permitas `sh -c` ni `bash` en una regla estrecha de sudoers, porque dejaría que esa cuenta ejecute cualquier cosa. En cron y en pipelines, prefiere un script pequeño con su propia regla estrecha en lugar de una cadena larga de `sh -c`.

### Ejemplos prácticos de DevOps

Estos son los comandos que escribirás con más frecuencia. Necesitan un servidor real con el servicio o paquete indicado, así que no se muestra salida.

```bash
sudo apt update && sudo apt install -y nginx    # install a package (Debian, Ubuntu)

sudo systemctl restart my-service                # restart a service

sudo systemctl status my-service                 # check it (status may work without sudo)

sudo journalctl -u my-service -n 50 --no-pager   # read the last 50 log lines of a unit

sudo tail -f /var/log/syslog                     # follow a root-only log

sudo chown -R appuser:appuser /srv/my-app        # fix ownership after a copy

sudo -u appuser /srv/my-app/bin/migrate          # run a task as the service account

sudo -u postgres psql -c '\l'                    # use the database admin account

sudo ss -tlnp                                    # show the process behind each listening port

sudo crontab -l -u appuser                       # read another user's crontab
```

Algunos hábitos que te ahorran problemas:

- Ejecuta **un** comando privilegiado con sudo, no un script completo, a menos que el script realmente necesite root de principio a fin.
- Usa `sudo -u appuser ...` para reproducir lo que ve la cuenta de servicio. Un problema de permisos que no aparece como root a menudo aparece como `appuser`.
- Herramientas de configuración como Ansible usan sudo por ti: configurar `become: true` en una tarea hace que Ansible la ejecute a través de sudo. Las reglas de este artículo también se aplican a esa cuenta.

### Dale a una cuenta un permiso estrecho

La forma más segura de dejar que una persona o una herramienta de despliegue reinicie algo es permitir exactamente ese comando, no "todo". Ejemplo: la cuenta `deploy` puede ejecutar un script como root, sin contraseña.

1. Crea la regla en su propio archivo en `/etc/sudoers.d/`, usando `visudo`, nunca un editor simple. `visudo` comprueba la sintaxis antes de guardar.

   ```bash
   sudo visudo -f /etc/sudoers.d/20-deploy
   ```

   Pon esta única línea en él:

   ```text
   deploy ALL=(root) NOPASSWD: /usr/local/bin/restart-myapp.sh
   ```

2. Comprueba la sintaxis de todos los archivos de sudoers y los permisos.

   ```bash
   sudo visudo -c

   ls -l /etc/sudoers.d/
   ```

   Salida de ejemplo:

   ```text
   /etc/sudoers: parsed OK
   /etc/sudoers.d/20-deploy: parsed OK
   /etc/sudoers.d/README: parsed OK
   ```

   Los archivos de `/etc/sudoers.d/` deben pertenecer a root y no ser escribibles por otros; `visudo` los crea con el modo 0440.

3. Mira cómo se ve un error de sintaxis. Comprueba un archivo sin instalarlo.

   ```bash
   printf 'jdoe ALL=(ALL) NOPASSWD /usr/bin/id\n' > /tmp/bad-sudoers

   visudo -cf /tmp/bad-sudoers
   ```

   Salida de ejemplo:

   ```text
   /tmp/bad-sudoers:1:36: syntax error
   jdoe ALL=(ALL) NOPASSWD /usr/bin/id
                                      ^
   ```

   Faltan los dos puntos después de `NOPASSWD`. Comprueba siempre antes de guardar un archivo real: un archivo de sudoers roto puede dejar a todos sin sudo.

4. Prueba la regla como el usuario `deploy`.

   ```bash
   sudo -n -l

   sudo -n /usr/local/bin/restart-myapp.sh

   sudo -n cat /etc/shadow
   ```

   Salida de ejemplo:

   ```text
   Matching Defaults entries for deploy on HOSTNAME:
       env_reset, mail_badpass, secure_path=/usr/local/sbin\:/usr/local/bin\:/usr/sbin\:/usr/bin\:/sbin\:/bin\:/snap/bin, use_pty

   User deploy may run the following commands on HOSTNAME:
       (root) NOPASSWD: /usr/local/bin/restart-myapp.sh
   restarting my-service as root
   sudo: a password is required
   ```

   El comando permitido se ejecutó como root. Cualquier otra cosa pide una contraseña, y con `-n` eso se convierte en un error inmediato. El usuario `deploy` no tiene forma de escribir una contraseña aquí, así que la regla es un límite estricto.

5. Ten en cuenta que una regla sin argumentos permite **cualquier** argumento.

   ```bash
   sudo -n /usr/local/bin/restart-myapp.sh --extra
   ```

   Salida de ejemplo:

   ```text
   restarting my-service as root
   ```

   Escribir solo la ruta en la regla no impidió `--extra`. El manual de sudoers describe cómo fijar los argumentos: enuméralos después de la ruta, y usa una cadena vacía `""` para permitir el comando solo sin ningún argumento. Asegúrate también de que el script pertenezca a root y no sea escribible por otros usuarios; de lo contrario, quien pueda editarlo podrá ejecutar cualquier cosa como root.

   El orden importa cuando varias reglas coinciden: gana la **última** regla que coincide. Los archivos adicionales se leen en orden alfabético, por eso están numerados (`20-deploy`).

6. Mira los "niveles" de poder que puedes repartir. Baja por la lista solo cuando sea necesario.

   ```text
   ┌───────────────────────────────────────────────┐
   │ Menos poder: nada de sudo                     │
   └───────────────────────┬───────────────────────┘
                           │
                           ▼
   ┌───────────────────────────────────────────────┐
   │ Un solo comando fijo, sin contraseña          │
   └───────────────────────┬───────────────────────┘
                           │
                           ▼
   ┌───────────────────────────────────────────────┐
   │ Unos pocos comandos, con o sin contraseña     │
   └───────────────────────┬───────────────────────┘
                           │
                           ▼
   ┌───────────────────────────────────────────────┐
   │ TODOS los comandos, contraseña obligatoria    │
   └───────────────────────┬───────────────────────┘
                           │
                           ▼
   ┌───────────────────────────────────────────────┐
   │ Más poder: TODOS los comandos, sin contraseña │
   └───────────────────────────────────────────────┘
   ```

### Usa sudo en trabajos de cron

Un trabajo de cron se ejecuta sin terminal y sin nadie que escriba una contraseña. También tiene un entorno mínimo. De esto se desprenden dos cosas: un trabajo de cron que llama a sudo nunca debe necesitar una contraseña, y debe llamar a los comandos por su ruta completa.

1. Mira qué tan distinto es el entorno de cron.

   ```text
   ┌──────────────────────────────┬──────────────────┬───────────────────────────────┐
   │ Dónde se ejecuta el comando  │ PATH que ve      │ ¿Puede sudo pedir contraseña? │
   ╞══════════════════════════════╪══════════════════╪═══════════════════════════════╡
   │ Tu terminal                  │ tu PATH completo │ sí                            │
   ├──────────────────────────────┼──────────────────┼───────────────────────────────┤
   │ Un trabajo de cron           │ /usr/bin:/bin    │ no                            │
   ├──────────────────────────────┼──────────────────┼───────────────────────────────┤
   │ Un script ejecutado por cron │ /usr/bin:/bin    │ no                            │
   └──────────────────────────────┴──────────────────┴───────────────────────────────┘
   ```

2. Pon dos trabajos en el crontab del usuario `deploy`: uno permitido por la regla y otro no. Usa `-n` para que sudo falle de inmediato en lugar de esperar una contraseña.

   ```bash
   crontab -e
   ```

   Agrega estas líneas:

   ```text
   * * * * * sudo -n /usr/local/bin/restart-myapp.sh >> $HOME/jobs.log 2>&1
   * * * * * sudo -n cat /etc/shadow >> $HOME/jobs.log 2>&1
   * * * * * env | grep -E '^(PATH|LOGNAME|SHELL)=' >> $HOME/env.log
   ```

3. Espera un minuto y luego lee ambos logs.

   ```bash
   cat ~/jobs.log

   cat ~/env.log
   ```

   Salida de ejemplo:

   ```text
   sudo: a password is required
   restarting my-service as root
   LOGNAME=deploy
   PATH=/usr/bin:/bin
   SHELL=/bin/sh
   ```

   El comando permitido se ejecutó como root. El otro trabajo falló con un mensaje claro, y el `PATH` del trabajo es solo `/usr/bin:/bin`. Por eso un trabajo que funciona en tu terminal puede fallar en cron porque no se encuentra un comando.

4. Elige cómo obtiene root un trabajo.

   ```text
   ┌──────────────────────────────────────────────────────────────┬───────────────────────────────────────────────────┐
   │ Lo que necesitas                                             │ Preferir                                          │
   ╞══════════════════════════════════════════════════════════════╪═══════════════════════════════════════════════════╡
   │ Un script que se ejecuta como root con un horario            │ el crontab de root (sudo crontab -e)              │
   ├──────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────┤
   │ Un trabajo sin privilegios que necesita un paso privilegiado │ una regla NOPASSWD estrecha y sudo -n             │
   ├──────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────┤
   │ Un trabajo que necesita root completo y una contraseña       │ rediséñalo: cron no puede escribir una contraseña │
   └──────────────────────────────────────────────────────────────┴───────────────────────────────────────────────────┘
   ```

   El crontab de root (`sudo crontab -e`) suele ser lo más simple: el trabajo ya se ejecuta como root, así que no necesita sudo. Nunca pongas una contraseña en un crontab, en un script ni en una línea de comandos.

### Usa sudo en scripts de Bash

En un script normalmente tampoco hay terminal, así que las reglas son las mismas que en cron: sé explícito sobre si el script necesita root y falla pronto con un mensaje claro.

1. **Exige root y dile al usuario cómo.** Comprueba el ID de usuario al inicio.

   ```bash
   #!/bin/bash
   set -euo pipefail
   if [ "$(id -u)" -ne 0 ]; then
     echo "This script must run as root. Try: sudo $0" >&2
     exit 1
   fi
   echo "running as $(id -un), started by ${SUDO_USER:-nobody}"
   ```

   Ejecútalo como usuario normal y luego con sudo:

   ```bash
   ./require-root.sh

   sudo ./require-root.sh
   ```

   Salida de ejemplo:

   ```text
   This script must run as root. Try: sudo ./require-root.sh
   running as root, started by jdoe
   ```

   `${SUDO_USER:-nobody}` lee la variable que viste antes, con un valor de respaldo cuando el script no se inició a través de sudo.

2. **Que se vuelva a ejecutar con sudo.** Un patrón común, útil para herramientas interactivas, es que el script se eleve a sí mismo.

   ```bash
   #!/bin/bash
   set -euo pipefail
   if [ "$EUID" -ne 0 ]; then
     exec sudo "$0" "$@"
   fi
   echo "now root, started by ${SUDO_USER:-nobody}, args: $*"
   ```

   Ejecútalo con dos argumentos:

   ```bash
   ./self-elevate.sh one two
   ```

   Salida de ejemplo:

   ```text
   now root, started by jdoe, args: one two
   ```

   `exec` reemplaza el script por el proceso de sudo, y `"$@"` pasa los argumentos. En una terminal sudo puede pedir una contraseña aquí; en cron o en un pipeline no puede, así que usa este patrón solo para scripts interactivos.

3. **Usa sudo solo en los comandos que lo necesitan.** Mantén el script ejecutándose como el usuario normal y pon `sudo -n` delante de las líneas privilegiadas. El `-n` hace que el script falle de inmediato si se necesitara una contraseña.

   ```bash
   #!/bin/bash
   set -euo pipefail
   echo "as $(id -un): preparing"
   sudo -n install -d -m 755 /srv/demo-app
   sudo -n sh -c 'echo "deployed by $SUDO_USER" > /srv/demo-app/release.txt'
   cat /srv/demo-app/release.txt
   ```

   Ejecútalo como `jdoe`, que necesita una contraseña para sudo, y como `ciagent`, un runner de CI cuya regla de sudo no necesita ninguna:

   ```bash
   ./mixed.sh
   ```

   Salida de ejemplo como `jdoe`:

   ```text
   as jdoe: preparing
   sudo: a password is required
   ```

   Salida de ejemplo como `ciagent`:

   ```text
   as ciagent: preparing
   deployed by ciagent
   ```

   La cuenta `ciagent` tiene esta regla, que es común en los runners de CI y es muy poderosa:

   ```text
   ciagent ALL=(ALL) NOPASSWD: ALL
   ```

4. **Comprueba si sudo está disponible** antes de depender de él.

   ```bash
   #!/bin/bash
   if sudo -n true 2>/dev/null; then
     echo "sudo works without a password"
   else
     echo "sudo needs a password or is not allowed"
   fi
   ```

   Salida de ejemplo como `ciagent`, y luego como `deploy`:

   ```text
   sudo works without a password
   sudo needs a password or is not allowed
   ```

   No cuentes con la contraseña recordada dentro de los scripts. sudo la guarda por terminal, y un script o un trabajo de cron normalmente no tiene ninguna, así que cada `sudo` dentro de él puede volver a preguntar.

### Mira qué se hizo con sudo

sudo registra cada uso. En Debian y Ubuntu las líneas van a `/var/log/auth.log`; en máquinas con systemd puedes leerlas desde el journal con `sudo journalctl _COMM=sudo`.

```bash
sudo grep 'COMMAND=' /var/log/auth.log | tail -4
```

Salida de ejemplo, con el nombre del host reemplazado:

```text
2026-11-26T06:50:26.867636+00:00 HOSTNAME sudo:   deploy : PWD=/ ; USER=root ; COMMAND=/usr/local/bin/restart-myapp.sh
2026-11-26T06:50:26.873916+00:00 HOSTNAME sudo:   deploy : PWD=/ ; USER=root ; COMMAND=/usr/local/bin/restart-myapp.sh --extra
2026-11-26T06:50:51.181316+00:00 HOSTNAME sudo:     jdoe : 1 incorrect password attempt ; PWD=/ ; USER=root ; COMMAND=/usr/bin/whoami
2026-11-26T06:50:53.907542+00:00 HOSTNAME sudo:  appuser : user NOT in sudoers ; PWD=/ ; USER=root ; COMMAND=/usr/bin/whoami
```

Cada línea muestra quién ejecutó qué, como quién y desde qué directorio. Los intentos fallidos, como la contraseña incorrecta y el usuario que no está en sudoers, también se registran, y eso es lo que hace que sudo sea útil para auditar.

### Errores comunes

- `sudo: a password is required` (con `-n`, en scripts y en cron): la regla necesita una contraseña. Agrega una regla `NOPASSWD:` estrecha, o ejecuta el trabajo de otra manera.
- `sudo: a terminal is required to read the password; either use the -S option to read from standard input or configure an askpass helper`: sudo necesita una contraseña pero no tiene terminal, como en un pipeline o en cron. La misma solución de arriba.
- `sudo: mytool: command not found`: el comando no está en el `secure_path` de sudo. Usa la ruta completa.
- `user NOT in sudoers` en el log: la cuenta no tiene ninguna regla. Pide a un administrador que agregue la correcta; no lo esquives.
- `Permission denied` en una redirección: la redirección se ejecutó como tú. Usa `tee` o `sudo sh -c`.

## Verificación

Confirma que las piezas funcionan juntas en tu máquina de pruebas.

```bash
sudo -n true && echo "sudo is ready"

sudo -l

sudo visudo -c
```

Salida de ejemplo:

```text
sudo is ready
```

El primer comando imprime `sudo is ready` solo cuando la contraseña ya está recordada o no hace falta; de lo contrario falla con `sudo: a password is required`, y primero ejecutas `sudo -v`. `sudo -l` muestra tus derechos, y `sudo visudo -c` debería informar que cada archivo es `parsed OK`.

## Advertencias

- **`NOPASSWD: ALL` es root sin ninguna barrera.** Es común en los runners de CI, pero quien o lo que controle esa cuenta es dueño de la máquina. Prefiere reglas estrechas y mantén esas cuentas fuera de hosts compartidos.
- **Los comodines en las reglas son peligrosos.** Una regla como `/usr/bin/systemctl *` también permite `systemctl edit` y otras acciones. Fija los argumentos exactos cuando puedas.
- **Los editores, los paginadores y muchos otros programas pueden ejecutar comandos.** Dejar que alguien ejecute `sudo vim`, `sudo less` o `sudo find` equivale a darle una shell de root, porque esos programas pueden iniciar una shell. Usa `sudoedit` para los archivos.
- **La pertenencia a un grupo puede equivaler a root.** Un usuario del grupo `docker` puede iniciar un contenedor que monte todo el disco, así que es efectivamente root sin el registro de sudo.
- **Nunca edites `/etc/sudoers` con un editor simple.** Usa `visudo`, y mantén abierta una segunda shell o sesión de root mientras cambias reglas, para que un error no te deje fuera.
- **`sudo su -` y `sudo -i` abren una shell de root.** Prefiere un solo comando. El trabajo que haces en la shell de root no se registra comando por comando.
- **sudo eleva un comando, no una línea completa.** En `sudo a && b | c`, solo `a` se eleva. Usa `sudo sh -c '...'` o un here-document para un grupo, y nunca permitas `sh -c` en una regla estrecha de sudoers.
- **No le des contraseñas a sudo.** La opción `-S` lee una contraseña de la entrada estándar, lo cual está bien para herramientas que manejan bien los secretos, pero escribir `echo password | sudo -S ...` en un script deja la contraseña en archivos y en la lista de procesos. Usa en su lugar una regla `NOPASSWD:` estrecha.
- **No uses `-E` a la ligera.** Conservar todo tu entorno puede dejar que tus variables cambien lo que hace un comando de root. Pasa solo las variables que necesites.
- **La contraseña recordada es por terminal.** Los scripts y cron no tienen ninguna, así que diséñalos con `sudo -n` y reglas explícitas.
- **Las distribuciones difieren.** El grupo es `sudo` en Debian y Ubuntu y `wheel` en la familia RHEL. El tiempo de recuerdo y la ubicación del log dependen de la distribución y de la configuración de `Defaults`.
- **Dentro de contenedores** normalmente ya eres root y a menudo no necesitas sudo. Instalarlo solo para ejecutar comandos como root no aporta nada.

## Referencias

- Proyecto sudo: https://github.com/sudo-project/sudo
- Manual de `sudo(8)`: https://manpages.ubuntu.com/manpages/noble/man8/sudo.8.html
- Manual de `sudoers(5)`: https://manpages.ubuntu.com/manpages/noble/man5/sudoers.5.html
- Manual de `visudo(8)`: https://manpages.ubuntu.com/manpages/noble/man8/visudo.8.html
- Manual de `crontab(5)`: https://manpages.ubuntu.com/manpages/noble/man5/crontab.5.html
- Escalada de privilegios en Ansible: https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_privilege_escalation.html

[Return to main page]({{site.baseurl}}/)
