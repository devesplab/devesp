---

layout: default
title: netstat
permalink: /netstat-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 7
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

## Inspecciona conexiones de red y puertos en escucha con netstat

<!-- Wed 2026Nov25 21:59:18 PST  
Tags ......: netstat, network, ports, sockets, devops, troubleshooting, cli  
Aplica a   : net-tools netstat 2.10 (Linux); diferencias con ss y con el netstat de BSD (macOS)   -->

Aprende cuándo recurrir a netstat, cómo leer cada columna de su salida, las opciones que usarás a diario y cómo aplicarlo a tareas de DevOps como encontrar qué proceso es dueño de un puerto, comprobar que un servicio escucha en la dirección correcta, detectar problemas de conexión por estado y escribir un pequeño script para revisar puertos.

Muchos problemas de DevOps son en realidad preguntas de red disfrazadas. "El despliegue terminó pero nadie puede llegar al servicio." "La nueva versión no arranca: el puerto ya está en uso." "El servidor está lento y tiene miles de conexiones." **netstat** ("network statistics", estadísticas de red) responde a estas preguntas listando los **sockets** de una máquina: los puertos donde los programas esperan conexiones, las conexiones que están abiertas ahora mismo y el estado de cada una.

netstat solo lee e imprime; no cambia nada. Eso lo hace seguro para ejecutarlo en un host de producción. Este artículo muestra cuándo usarlo, cómo leer cada columna, las opciones que usarás a diario y un conjunto de recetas para el trabajo cotidiano de DevOps. También cubre `ss`, el reemplazo moderno en Linux, y las diferencias en macOS.

## Requisitos previos

- Una terminal Linux. Los ejemplos se ejecutaron con netstat de net-tools 2.10 en Ubuntu 24.04, dentro de un contenedor. Los comandos que necesitan derechos de administrador empiezan con `sudo`; en un contenedor donde ya eres root, omite `sudo`. Comprueba que netstat esté instalado:

  ```bash
  netstat --version | head -2
  ```

  Salida de ejemplo:

  ```text
  net-tools 2.10
  Fred Baumgarten, Alan Cox, Bernd Eckenfels, Phil Blundell, Tuan Hoang, Brian Micek and others
  ```

  Si el comando no se encuentra, instala el paquete. Las imágenes mínimas, incluidas muchas imágenes de contenedor, no lo incluyen. En Ubuntu y Debian: `sudo apt-get install net-tools` (el mismo nombre de paquete se usa en los sistemas de la familia RHEL). macOS tiene un netstat integrado diferente; consulta la última sección.
- Opcional, pero usado por algunos pasos: `nc` (netcat) para probar conexiones, y `ss` del paquete `iproute2`. En Ubuntu: `sudo apt-get install netcat-openbsd iproute2`.
- Algunas cosas para observar. Esta configuración de práctica inicia un servidor web, un listener solo de loopback, una conexión que se mantiene abierta y algunas conexiones en otros estados. Ejecútala en una carpeta de práctica; los programas siguen ejecutándose en segundo plano hasta que los detengas en el último paso:

  ```bash
  mkdir -p ~/netlab && cd ~/netlab

  echo hello > index.html

  python3 -m http.server 8080 > web.log 2>&1 &    # a web server on every address, port 8080

  nc -l 127.0.0.1 9000 &                          # a listener on the loopback address only

  cat > holdserver.py <<'EOF'
  import socket, time
  s = socket.socket()
  s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
  s.bind(("0.0.0.0", 9100)); s.listen(5)
  c, a = s.accept()     # accept one client...
  time.sleep(300)       # ...and never close it
  EOF

  python3 holdserver.py &

  sleep 2

  python3 -c "import socket,time; s=socket.create_connection(('127.0.0.1',8080)); time.sleep(600)" &

  python3 -c "import socket; s=socket.create_connection(('127.0.0.1',9100)); s.close()"

  python3 -c "import urllib.request as u; [u.urlopen('http://127.0.0.1:8080/').read() for _ in range(3)]"

  python3 -c "import socket; s=socket.socket(); s.settimeout(50); s.connect(('192.0.2.1',81))" &
  ```

  La forma `nc -l` es para el netcat de OpenBSD que instala Ubuntu; otras versiones de netcat necesitan `nc -l -p 9000`. El último comando intenta alcanzar una dirección de documentación (192.0.2.1) que nunca responde, que es como se consigue una conexión atascada en `SYN_SENT`. Las direcciones de los ejemplos se reemplazaron por direcciones de documentación; las tuyas serán distintas, y también los ID de proceso y los números de puerto.

## Contexto

### Cuándo usar netstat

Usa netstat cuando necesites saber qué está haciendo una máquina en la red, ahora mismo:

- **"¿Mi servicio está escuchando?"** Después de un despliegue o un reinicio, confirma que el programa realmente abrió su puerto.
- **"¿Quién está usando este puerto?"** Cuando un programa falla con "Address already in use".
- **"¿Por qué no puedo conectarme?"** El servicio puede escuchar solo en la dirección de loopback, así que otras máquinas no pueden alcanzarlo.
- **"¿Por qué está lento este servidor?"** Cuenta las conexiones por estado para ver montones de conexiones en un mal estado.
- **"¿A dónde va el tráfico?"** La tabla de rutas y los contadores de las interfaces muestran el camino y cualquier error de paquetes.

Es una instantánea del presente, no un historial. Para conservar un registro, ejecútalo desde un script o desde cron y guarda la salida.

### Un socket y un puerto

Un programa que quiere comunicarse por la red abre un **socket**, que es una dirección más un número de **puerto**. Un socket de servidor **escucha** en un puerto y espera; un socket de cliente **se conecta** a ese puerto. Una vez conectados, cada lado tiene su propio socket, y netstat muestra ambos extremos como líneas. El servidor usa un puerto fijo y bien conocido (como 8080); el cliente usa un puerto alto aleatorio. Piensa en el puerto como el número de puerta de un edificio: la dirección encuentra el edificio, y el puerto encuentra la puerta correcta.

### Cómo leer una línea

Esta es una línea de los puertos en escucha, seguida del significado de cada columna:

```text
Proto Recv-Q Send-Q Local Address           Foreign Address         State       PID/Program name
tcp        0      0 0.0.0.0:8080            0.0.0.0:*               LISTEN      4608/python3
```

```text
┌──────────────────┬──────────────┬────────────────────────────────────────────────────────────────────┐
│ Columna          │ Ejemplo      │ Significado                                                        │
╞══════════════════╪══════════════╪════════════════════════════════════════════════════════════════════╡
│ Proto            │ tcp          │ el protocolo: tcp, tcp6 (TCP sobre IPv6), udp, udp6                │
├──────────────────┼──────────────┼────────────────────────────────────────────────────────────────────┤
│ Recv-Q           │ 0            │ bytes recibidos que el programa aún no ha leído                    │
├──────────────────┼──────────────┼────────────────────────────────────────────────────────────────────┤
│ Send-Q           │ 0            │ bytes enviados que el otro lado aún no ha confirmado               │
├──────────────────┼──────────────┼────────────────────────────────────────────────────────────────────┤
│ Local Address    │ 0.0.0.0:8080 │ esta máquina: la dirección y el puerto                             │
├──────────────────┼──────────────┼────────────────────────────────────────────────────────────────────┤
│ Foreign Address  │ 0.0.0.0:*    │ el otro extremo; 0.0.0.0:* significa cualquiera (un listener)      │
├──────────────────┼──────────────┼────────────────────────────────────────────────────────────────────┤
│ State            │ LISTEN       │ en qué punto de su vida está la conexión (ver la tabla de estados) │
├──────────────────┼──────────────┼────────────────────────────────────────────────────────────────────┤
│ PID/Program name │ 4608/python3 │ el proceso dueño del socket (requiere root)                        │
└──────────────────┴──────────────┴────────────────────────────────────────────────────────────────────┘
```

Recv-Q y Send-Q normalmente deberían ser 0 o pequeños. Un número que se mantiene alto significa que el programa no está leyendo con suficiente rapidez (Recv-Q) o que la red o el otro lado no puede seguir el ritmo (Send-Q).

### La Local Address te dice quién puede conectarse

La dirección antes del puerto decide **quién tiene permitido alcanzar** el servicio. Es la columna más útil cuando un servicio "funciona en el servidor pero no desde fuera":

```text
┌────────────────┬────────────────────────────────────────────┬─────────────────────────────────────────┐
│ Local Address  │ Significa                                  │ Quién puede conectarse                  │
╞════════════════╪════════════════════════════════════════════╪═════════════════════════════════════════╡
│ 0.0.0.0:8080   │ todas las direcciones IPv4 de esta máquina │ esta máquina y otras máquinas           │
├────────────────┼────────────────────────────────────────────┼─────────────────────────────────────────┤
│ 127.0.0.1:9000 │ solo la dirección de loopback              │ solo los programas de esta máquina      │
├────────────────┼────────────────────────────────────────────┼─────────────────────────────────────────┤
│ :::22          │ todas las direcciones IPv6 de esta máquina │ esta máquina y otras máquinas, por IPv6 │
└────────────────┴────────────────────────────────────────────┴─────────────────────────────────────────┘
```

### Estados de conexión

Una conexión TCP pasa por estados, y netstat muestra el actual. No necesitas todos; estos son los que encontrarás:

```text
┌────────────────────────────────────────────────────────────┐
│ (1) LISTEN                                                 │
│ el servidor espera en su puerto                            │
└──────────────────────────────┬─────────────────────────────┘
                               │
                               ▼
┌────────────────────────────────────────────────────────────┐
│ (2) SYN_SENT                                               │
│ el cliente pide conectarse                                 │
└──────────────────────────────┬─────────────────────────────┘
                               │
                               ▼
┌────────────────────────────────────────────────────────────┐
│ (3) ESTABLISHED                                            │
│ ambos lados pueden enviar datos                            │
└──────────────────────────────┬─────────────────────────────┘
                               │
                               ▼
┌────────────────────────────────────────────────────────────┐
│ (4) FIN_WAIT2 en el lado que cierra, CLOSE_WAIT en el otro │
│ un lado ya cerró; el otro aún no ha cerrado                │
└──────────────────────────────┬─────────────────────────────┘
                               │
                               ▼
┌────────────────────────────────────────────────────────────┐
│ (5) TIME_WAIT                                              │
│ el lado que cerró primero espera unos 60 segundos          │
│ y luego la conexión desaparece                             │
└────────────────────────────────────────────────────────────┘
```

El orden en que una conexión pasa normalmente por ellos:

```text
┌──────────────────────────────────────────────────────────────────────────────────┐
│ (1) LISTEN                                                                       │
│ el servidor espera en su puerto                                                  │
└─────────────────────────────────────────┬────────────────────────────────────────┘
                                          │
                                          ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│ (2) SYN_SENT                                                                     │
│ el cliente pide conectarse                                                       │
└─────────────────────────────────────────┬────────────────────────────────────────┘
                                          │
                                          ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│ (3) ESTABLISHED                                                                  │
│ ambos lados pueden enviar datos                                                  │
└─────────────────────────────────────────┬────────────────────────────────────────┘
                                          │
                                          ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│ (4) FIN_WAIT2 en el lado que cierra, CLOSE_WAIT en el otro                       │
│ un lado ya cerró; el otro aún no ha cerrado                                      │
└─────────────────────────────────────────┬────────────────────────────────────────┘
                                          │
                                          ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│ (5) TIME_WAIT                                                                    │
│ el lado que cerró primero espera unos 60 segundos y luego la conexión desaparece │
└──────────────────────────────────────────────────────────────────────────────────┘
```

La máquina de estados completa está en la especificación de TCP (consulta Referencias). La lista anterior es la parte que importa para el trabajo del día a día.

### Opciones comunes

Las opciones se pueden combinar en una sola palabra: `netstat -tulpn` es `-t -u -l -p -n`. Sin `-a` ni `-l`, netstat muestra solo las conexiones que están abiertas, no los sockets en escucha.

```text
┌─────────┬─────────────────────────────────────────────────────────────────────────┐
│ Opción  │ Significado                                                             │
╞═════════╪═════════════════════════════════════════════════════════════════════════╡
│ -t / -u │ muestra sockets TCP / sockets UDP                                       │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -l      │ solo sockets en escucha (servidores)                                    │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -a      │ todos los sockets, en escucha o no                                      │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -n      │ muestra números: sin resolución de nombres de hosts, puertos o usuarios │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -p      │ muestra el PID y el nombre del programa del propietario (requiere root) │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -e      │ información extra: el usuario y el inode                                │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -4 / -6 │ solo IPv4 / solo IPv6                                                   │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -x      │ sockets de dominio UNIX (sockets locales usados entre programas)        │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -o      │ muestra temporizadores (una columna Timer)                              │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -c      │ repite la salida cada segundo hasta Ctrl-c                              │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -r      │ la tabla de rutas (usa -rn para mantenerla numérica)                    │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -i      │ las interfaces de red y sus contadores de paquetes                      │
├─────────┼─────────────────────────────────────────────────────────────────────────┤
│ -s      │ estadísticas de cada protocolo                                          │
└─────────┴─────────────────────────────────────────────────────────────────────────┘
```

### Recetas de un vistazo

Los comandos que escribirás con más frecuencia. Los pasos de abajo ejecutan cada uno y explican la salida:

```text
┌─────────────────────────────────────────────┬────────────────────────────────────────────────────────────────────────────────────┐
│ Objetivo                                    │ Comando                                                                            │
╞═════════════════════════════════════════════╪════════════════════════════════════════════════════════════════════════════════════╡
│ qué está escuchando (TCP y UDP)             │ sudo netstat -tulpn                                                                │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ quién usa el puerto 8080                    │ sudo netstat -tulpn | grep ':8080 '                                                │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ todas las conexiones TCP                    │ netstat -tan                                                                       │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ solo las establecidas                       │ netstat -tn | grep ESTABLISHED                                                     │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ cuántas conexiones hay en cada estado       │ netstat -ant | awk 'NR>2 {print $6}' | sort | uniq -c                              │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ cuántas conexiones hay por dirección remota │ netstat -tn | awk 'NR>2 {split($5,a,":"); print a[1]}' | sort | uniq -c | sort -rn │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ la tabla de rutas                           │ netstat -rn                                                                        │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ contadores de paquetes de las interfaces    │ netstat -i                                                                         │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ estadísticas de los protocolos              │ netstat -s                                                                         │
└─────────────────────────────────────────────┴────────────────────────────────────────────────────────────────────────────────────┘
```

## Procedimiento

### Encontrar qué está escuchando

1. Lista cada puerto TCP y UDP en escucha, con el programa que es su dueño. Este es el comando que debes recordar:

   ```bash
   sudo netstat -tulpn
   ```

   Salida de ejemplo:

   ```text
   Active Internet connections (only servers)
   Proto Recv-Q Send-Q Local Address           Foreign Address         State       PID/Program name
   tcp        0      0 0.0.0.0:8080            0.0.0.0:*               LISTEN      4608/python3
   tcp        0      0 0.0.0.0:9100            0.0.0.0:*               LISTEN      4610/python3
   tcp        0      0 127.0.0.1:9000          0.0.0.0:*               LISTEN      4609/nc
   tcp        0      0 0.0.0.0:22              0.0.0.0:*               LISTEN      3128/sshd: /usr/sbi
   tcp6       0      0 :::22                   :::*                    LISTEN      3128/sshd: /usr/sbi
   ```

   Las opciones: `-t` TCP, `-u` UDP, `-l` solo en escucha, `-p` mostrar el programa, `-n` números. Léelo línea por línea: el servidor web (PID 4608) escucha en todas las direcciones en el puerto 8080, el listener solo de loopback `nc` en 127.0.0.1 puerto 9000, y `sshd` en el puerto 22, por IPv4 e IPv6. No aparece ninguna línea UDP porque nada en este laboratorio escucha en UDP. El nombre del programa se corta a 20 caracteres, por eso `sshd: /usr/sbi` se ve recortado.

2. Mira por qué importa `-n`. Sin él, netstat convierte los números en nombres, lo que es más lento (puede consultar a un servidor DNS) y oculta el número que quieres:

   ```bash
   netstat -tl
   ```

   Salida de ejemplo:

   ```text
   Active Internet connections (only servers)
   Proto Recv-Q Send-Q Local Address           Foreign Address         State
   tcp        0      0 0.0.0.0:http-alt        0.0.0.0:*               LISTEN
   tcp        0      0 0.0.0.0:9100            0.0.0.0:*               LISTEN
   tcp        0      0 localhost:9000          0.0.0.0:*               LISTEN
   tcp        0      0 0.0.0.0:ssh             0.0.0.0:*               LISTEN
   ```

   El puerto 8080 se convirtió en `http-alt`, `127.0.0.1` en `localhost` y 22 en `ssh`. Los nombres vienen del archivo `/etc/services` y de las búsquedas de nombres. Con `-n` obtienes los números reales:

   ```bash
   netstat -tln
   ```

   Salida de ejemplo:

   ```text
   Active Internet connections (only servers)
   Proto Recv-Q Send-Q Local Address           Foreign Address         State
   tcp        0      0 0.0.0.0:8080            0.0.0.0:*               LISTEN
   tcp        0      0 0.0.0.0:9100            0.0.0.0:*               LISTEN
   tcp        0      0 127.0.0.1:9000          0.0.0.0:*               LISTEN
   tcp        0      0 0.0.0.0:22              0.0.0.0:*               LISTEN
   ```

3. Encuentra quién es dueño de un puerto. Es lo primero que debes hacer cuando un programa no arranca con "Address already in use". Iniciar un segundo servidor web en el puerto 8080 muestra el error:

   ```bash
   python3 -m http.server 8080 2>&1 | tail -1
   ```

   Salida de ejemplo:

   ```text
   OSError: [Errno 98] Address already in use
   ```

   Pregúntale a netstat quién tiene el puerto:

   ```bash
   sudo netstat -tulpn | grep ':8080 '
   ```

   Salida de ejemplo:

   ```text
   tcp        0      0 0.0.0.0:8080            0.0.0.0:*               LISTEN      4608/python3
   ```

   El espacio final dentro de `':8080 '` evita que coincida `:80801`. El proceso 4608 es dueño del puerto. Para liberarlo, detén ese proceso con `kill 4608` (usa el ID de tu propia salida; si no se detiene, `kill -9` es el último recurso). El mismo comando `netstat` entonces no imprime nada. Haz esto al final del laboratorio: los pasos siguientes usan ese servidor web.

4. Ejecuta netstat como usuario normal y mira qué cambia. Sin root, netstat no puede leer los procesos de otros usuarios:

   ```bash
   netstat -tulpn
   ```

   Salida de ejemplo (ejecutado como un usuario que no es dueño de los programas):

   ```text
   (No info could be read for "-p": geteuid()=1001 but you should be root.)
   Active Internet connections (only servers)
   Proto Recv-Q Send-Q Local Address           Foreign Address         State       PID/Program name
   tcp        0      0 0.0.0.0:8080            0.0.0.0:*               LISTEN      -
   ```

   Los puertos siguen apareciendo, pero la columna PID/Program muestra `-`. Usa `sudo` siempre que necesites saber quién es dueño de un socket. El texto exacto de la advertencia puede variar entre versiones.

### Mirar las conexiones

5. Muestra las conexiones TCP, en escucha o no:

   ```bash
   netstat -tan
   ```

   Salida de ejemplo:

   ```text
   Active Internet connections (servers and established)
   Proto Recv-Q Send-Q Local Address           Foreign Address         State
   tcp        0      0 0.0.0.0:8080            0.0.0.0:*               LISTEN
   tcp        0      0 0.0.0.0:9100            0.0.0.0:*               LISTEN
   tcp        0      0 127.0.0.1:9000          0.0.0.0:*               LISTEN
   tcp        0      0 0.0.0.0:22              0.0.0.0:*               LISTEN
   tcp        0      0 127.0.0.1:8080          127.0.0.1:44788         ESTABLISHED
   tcp        0      1 198.51.100.10:49690     192.0.2.1:81            SYN_SENT
   tcp        0      0 127.0.0.1:8080          127.0.0.1:44818         TIME_WAIT
   tcp        0      0 127.0.0.1:8080          127.0.0.1:44832         TIME_WAIT
   tcp        0      0 127.0.0.1:44788         127.0.0.1:8080          ESTABLISHED
   tcp        1      0 127.0.0.1:9100          127.0.0.1:32952         CLOSE_WAIT
   tcp        0      0 127.0.0.1:32952         127.0.0.1:9100          FIN_WAIT2
   tcp        0      0 127.0.0.1:53656         127.0.0.1:9100          TIME_WAIT
   tcp        0      0 127.0.0.1:8080          127.0.0.1:44804         TIME_WAIT
   tcp6       0      0 :::22                   :::*                    LISTEN
   ```

   Las primeras cuatro líneas son listeners. Debajo hay una línea por conexión. Una conexión entre dos programas de la misma máquina aparece **dos veces**, una desde cada extremo: `127.0.0.1:8080 -> 127.0.0.1:44788` es el extremo del servidor, `127.0.0.1:44788 -> 127.0.0.1:8080` es el extremo del cliente. Solo el extremo del servidor tiene un puerto fijo y conocido; el cliente usa un puerto alto aleatorio (aquí 44788).

6. Muestra el programa detrás de cada conexión abierta:

   ```bash
   sudo netstat -tnp | grep ESTABLISHED
   ```

   Salida de ejemplo:

   ```text
   tcp        0      0 127.0.0.1:8080          127.0.0.1:44788         ESTABLISHED 4608/python3
   tcp        0      0 127.0.0.1:44788         127.0.0.1:8080          ESTABLISHED 4612/python3
   ```

   El servidor web (4608) y el cliente que mantiene la conexión abierta (4612) son visibles. Así descubres qué programa está hablando con una base de datos o con otro servicio.

7. Cuenta las conexiones en cada estado. El comando `awk` toma la sexta columna (el estado), y `sort | uniq -c` las cuenta:

   ```bash
   netstat -ant | awk 'NR>2 {print $6}' | sort | uniq -c
   ```

   Salida de ejemplo:

   ```text
         1 CLOSE_WAIT
         2 ESTABLISHED
         1 FIN_WAIT2
         5 LISTEN
         1 SYN_SENT
         4 TIME_WAIT
   ```

   `NR>2` omite las dos líneas de encabezado. Este resumen de una línea es la forma más rápida de ver si un servidor está sano: unas pocas ESTABLISHED y muchas TIME_WAIT es normal; cientos de CLOSE_WAIT o SYN_SENT son motivo para investigar.

8. Cuenta las conexiones por dirección remota, para ver quién se conecta más:

   ```bash
   netstat -tn | awk 'NR>2 {split($5,a,":"); print a[1]}' | sort | uniq -c | sort -rn
   ```

   Salida de ejemplo:

   ```text
         8 127.0.0.1
         1 192.0.2.1
   ```

   La columna 5 es la Foreign Address; `split` corta el puerto en los dos puntos. En un servidor real, una dirección con un conteo muy grande puede significar un cliente ocupado, un balanceador de carga o un ataque.

9. Lee los estados de tu propia salida con la tabla de estados de la sección Contexto. En el laboratorio:

   - `SYN_SENT` hacia `192.0.2.1:81`: esta máquina preguntó, nadie respondió. En la vida real esto apunta a un firewall, una dirección incorrecta o un host caído. Su Send-Q de 1 es la petición sin respuesta.
   - `CLOSE_WAIT` en el puerto 9100 (PID 4610): el cliente se fue, pero el programa nunca cerró su extremo. Un montón de estos significa que el programa tiene un bug que filtra conexiones.
   - `FIN_WAIT2` en el puerto 32952: el otro extremo de esa misma conexión, el lado que cerró y espera. Desaparece tras un tiempo de espera.
   - `TIME_WAIT` en el puerto 8080: el servidor web cerró limpiamente estas tres peticiones rápidas. Se eliminan después de unos 60 segundos. Son normales.

### Estar escuchando no es lo mismo que ser accesible

10. Un programa que escucha en `127.0.0.1` no puede ser alcanzado desde otra máquina, aunque el puerto sea el correcto. Inicia un servidor más, asociado a la dirección de loopback, y compáralo con el que está en todas las direcciones:

    ```bash
    python3 -m http.server 8081 --bind 127.0.0.1 &

    IP=$(hostname -I | awk '{print $1}')

    echo "$IP"

    sudo netstat -tlnp | grep -E ':(8080|8081) '
    ```

    Salida de ejemplo:

    ```text
    198.51.100.10
    tcp        0      0 0.0.0.0:8080            0.0.0.0:*               LISTEN      4608/python3
    tcp        0      0 127.0.0.1:8081          0.0.0.0:*               LISTEN      4666/python3
    ```

    Ahora conéctate a ambos puertos con `nc`. `-z` significa "solo probar la conexión" y `-v` imprime el resultado. Usa la dirección que usarían otras máquinas, que es `$IP`, no la dirección de loopback:

    ```bash
    nc -zv 127.0.0.1 8081

    nc -zv "$IP" 8081

    nc -zv "$IP" 8080

    nc -zv 127.0.0.1 8082
    ```

    Salida de ejemplo:

    ```text
    Connection to 127.0.0.1 8081 port [tcp/tproxy] succeeded!
    nc: connect to 198.51.100.10 port 8081 (tcp) failed: Connection refused
    Connection to 198.51.100.10 8080 port [tcp/http-alt] succeeded!
    nc: connect to 127.0.0.1 port 8082 (tcp) failed: Connection refused
    ```

    Los mismos cuatro resultados como tabla:

    ```text
    ┌───────────────────────────┬───────────────────────────┬────────────────────┐
    │ Comando                   │ El puerto está asociado a │ Resultado          │
    ╞═══════════════════════════╪═══════════════════════════╪════════════════════╡
    │ nc -zv 127.0.0.1 8081     │ 127.0.0.1                 │ exitoso            │
    ├───────────────────────────┼───────────────────────────┼────────────────────┤
    │ nc -zv 198.51.100.10 8081 │ 127.0.0.1                 │ Connection refused │
    ├───────────────────────────┼───────────────────────────┼────────────────────┤
    │ nc -zv 198.51.100.10 8080 │ 0.0.0.0                   │ exitoso            │
    ├───────────────────────────┼───────────────────────────┼────────────────────┤
    │ nc -zv 127.0.0.1 8082     │ nada                      │ Connection refused │
    └───────────────────────────┴───────────────────────────┴────────────────────┘
    ```

    "Connection refused" en la propia dirección de la máquina mientras el servicio "funciona en local" es la señal clásica de un servicio asociado a `127.0.0.1`. La solución está en la configuración del servicio: establece su dirección de bind o de escucha en `0.0.0.0` (o en la dirección específica que necesites). El nombre del servicio entre corchetes (`tproxy`, `http-alt`) es una etiqueta de `/etc/services`; no dice qué es lo que realmente se está ejecutando.

### Rutas, interfaces y estadísticas

11. Muestra la tabla de rutas, para ver a dónde va el tráfico hacia cada red:

    ```bash
    netstat -rn
    ```

    Salida de ejemplo:

    ```text
    Kernel IP routing table
    Destination     Gateway         Genmask         Flags   MSS Window  irtt Iface
    0.0.0.0         198.51.100.1    0.0.0.0         UG        0 0          0 eth0
    198.51.100.0    0.0.0.0         255.255.255.0   U         0 0          0 eth0
    ```

    La primera línea, destino `0.0.0.0`, es la **ruta por defecto**: el tráfico que no coincide con nada más va al gateway `198.51.100.1`. La bandera `G` significa "a través de un gateway". La segunda línea es la red local, alcanzada directamente (`U` significa que la ruta está activa). Una ruta por defecto ausente es una causa común de "network is unreachable".

12. Muestra las interfaces de red y sus contadores de paquetes:

    ```bash
    netstat -i
    ```

    Salida de ejemplo:

    ```text
    Kernel Interface table
    Iface             MTU    RX-OK RX-ERR RX-DRP RX-OVR    TX-OK TX-ERR TX-DRP TX-OVR Flg
    eth0             1500    59298      0      0 0         37236      0      0      0 BMRU
    lo              65536      414      0      0 0           414      0      0      0 LRU
    ```

    `eth0` es la tarjeta de red, `lo` la interfaz de loopback. RX es recibido, TX es transmitido; OK cuenta los paquetes buenos. Las columnas que debes vigilar son ERR y DRP (errores y descartes): los números que crecen apuntan a un problema de cable, de controlador o de sobrecarga.

13. Muestra las estadísticas de cada protocolo. La salida es larga, así que mira el comienzo:

    ```bash
    netstat -s | head -20
    ```

    Salida de ejemplo:

    ```text
    Ip:
        Forwarding: 1
        59288 total packets received
        0 forwarded
        0 incoming packets discarded
        59288 incoming packets delivered
        37238 requests sent out
        OutTransmits: 37238
    Icmp:
        0 ICMP messages received
        0 input ICMP message failed
        ICMP input histogram:
        0 ICMP messages sent
        0 ICMP messages failed
        ICMP output histogram:
    Tcp:
        19 active connection openings
        11 passive connection openings
        2 failed connection attempts
        0 connection resets received
    ```

    Son contadores desde que arrancó la máquina. En la parte Tcp, un número creciente de "failed connection attempts" o "connection resets" merece una mirada. Ejecuta el comando dos veces, con unos minutos de diferencia, y compara.

### Un script para revisar puertos

14. Pon la comprobación en un script, para que un despliegue o un job de monitoreo pueda preguntar "¿el puerto N está escuchando?" y obtener una respuesta mediante el estado de salida:

    ```bash
    mkdir -p ~/netlab/bin

    cat > ~/netlab/bin/check-port.sh <<'EOF'
    #!/bin/bash
    # check-port.sh PORT - report whether something listens on a TCP port
    set -euo pipefail
    port=${1:?usage: check-port.sh PORT}
    line=$(netstat -tlnp | awk -v p=":${port}\$" '$4 ~ p {print $4, $7}' | head -1)
    if [ -n "$line" ]; then
      echo "LISTENING: $line"
    else
      echo "NOT LISTENING: port $port"
      exit 1
    fi
    EOF

    chmod +x ~/netlab/bin/check-port.sh
    ```

    Cómo funciona: `netstat -tlnp` lista los sockets TCP en escucha. `awk` conserva las líneas cuya 4.ª columna (Local Address) termina en `:PORT` e imprime esa columna y la 7.ª (PID/Program). `${1:?...}` detiene el script con un mensaje si no se dio un puerto. El estado de salida es 0 cuando el puerto escucha y 1 cuando no, así que otros scripts y pasos de CI/CD pueden usarlo en un `if`.

    Ejecútalo como root (o con `sudo`) para que el nombre del programa sea visible:

    ```bash
    sudo ~/netlab/bin/check-port.sh 8080; echo "exit status: $?"

    sudo ~/netlab/bin/check-port.sh 9999; echo "exit status: $?"
    ```

    Salida de ejemplo:

    ```text
    LISTENING: 0.0.0.0:8080 4715/python3
    exit status: 0
    NOT LISTENING: port 9999
    exit status: 1
    ```

    En un despliegue, ejecútalo después de que el servicio arranque, y haz fallar el paso cuando el estado de salida no sea 0. Agrega una espera corta (un bucle de reintentos) porque un servicio necesita un momento para abrir su puerto.

### Juntando todo

15. Cuando "el servicio no es accesible", sigue las mismas cuatro preguntas en el mismo orden. Cada una descarta una causa:

    ```text
    ┌────────────────────────────────────────────────────────────────────────────────────────────┐
    │ (1) ¿El servicio está escuchando?                                                          │
    │ sudo netstat -tulpn | grep ':PORT '   sin línea: el programa está caído o en otro puerto   │
    └──────────────────────────────────────────────┬─────────────────────────────────────────────┘
                                                   │
                                                   ▼
    ┌────────────────────────────────────────────────────────────────────────────────────────────┐
    │ (2) ¿En qué dirección?                                                                     │
    │ 0.0.0.0 o la dirección de la máquina: accesible   127.0.0.1: solo esta máquina             │
    └──────────────────────────────────────────────┬─────────────────────────────────────────────┘
                                                   │
                                                   ▼
    ┌────────────────────────────────────────────────────────────────────────────────────────────┐
    │ (3) ¿Puedes conectarte?                                                                    │
    │ nc -zv HOST PORT   rechazada: nada escucha   sin respuesta: un firewall o una regla de red │
    └──────────────────────────────────────────────┬─────────────────────────────────────────────┘
                                                   │
                                                   ▼
    ┌────────────────────────────────────────────────────────────────────────────────────────────┐
    │ (4) ¿Qué hacen las conexiones?                                                             │
    │ netstat -ant | awk 'NR>2 {print $6}' | sort | uniq -c   busca SYN_SENT o CLOSE_WAIT        │
    └────────────────────────────────────────────────────────────────────────────────────────────┘
    ```

    Una conexión que se queda colgada sin ninguna respuesta (en lugar de "refused") normalmente significa que un firewall, un grupo de seguridad o una regla de red descarta el tráfico. netstat en el servidor no puede ver una regla que esté en el camino; solo muestra que el lado del servidor está listo. Usa las otras herramientas de tu plataforma para revisar las reglas.

### La alternativa moderna: ss

16. En Linux, `netstat` pertenece al antiguo paquete `net-tools`, que ya no se desarrolla activamente. La mayoría de las distribuciones ahora incluyen `ss` (socket statistics) de `iproute2`, que es más rápido en servidores ocupados. Las opciones son casi las mismas:

    ```text
    ┌───────────────────────────────┬────────────────────────────────┬───────────────────────────┐
    │ Tarea                         │ netstat (net-tools)            │ ss e ip (iproute2)        │
    ╞═══════════════════════════════╪════════════════════════════════╪═══════════════════════════╡
    │ puertos en escucha y procesos │ sudo netstat -tulpn            │ sudo ss -tulpn            │
    ├───────────────────────────────┼────────────────────────────────┼───────────────────────────┤
    │ todas las conexiones TCP      │ netstat -tan                   │ ss -tan                   │
    ├───────────────────────────────┼────────────────────────────────┼───────────────────────────┤
    │ solo las establecidas         │ netstat -tn | grep ESTABLISHED │ ss -tan state established │
    ├───────────────────────────────┼────────────────────────────────┼───────────────────────────┤
    │ un resumen corto              │ netstat -s                     │ ss -s                     │
    ├───────────────────────────────┼────────────────────────────────┼───────────────────────────┤
    │ la tabla de rutas             │ netstat -rn                    │ ip route                  │
    └───────────────────────────────┴────────────────────────────────┴───────────────────────────┘
    ```

    Ejemplo de la misma pregunta sobre puertos en escucha con `ss`:

    ```bash
    sudo ss -tulpn | head -4
    ```

    Salida de ejemplo:

    ```text
    Netid State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess
    tcp   LISTEN 0      5            0.0.0.0:8080      0.0.0.0:*    users:(("python3",pid=4608,fd=3))
    tcp   LISTEN 0      5          127.0.0.1:8081      0.0.0.0:*    users:(("python3",pid=4666,fd=3))
    tcp   LISTEN 0      5            0.0.0.0:9100      0.0.0.0:*    users:(("python3",pid=4610,fd=3))
    ```

    Dos comandos más de `ss` de la tabla:

    ```bash
    ss -tan state established

    ss -s | head -2
    ```

    Salida de ejemplo:

    ```text
    Recv-Q Send-Q Local Address:Port  Peer Address:Port Process
    0      0          127.0.0.1:8080     127.0.0.1:44788
    0      0          127.0.0.1:44788    127.0.0.1:8080
    Total: 16
    TCP:   100 (estab 3, closed 90, orphaned 0, timewait 7)
    ```

    El primer bloque es la salida de `ss -tan state established`, las dos últimas líneas son de `ss -s`. Las piezas están dispuestas de otra manera: `ss` pone la dirección y el puerto en una sola columna (`Local Address:Port`), y muestra el programa en una columna `users:(( ))`. Para los sockets en escucha, Recv-Q y Send-Q en `ss` son el tamaño actual y el máximo de la cola de conexiones que esperan ser aceptadas. Aprende `ss` para el trabajo nuevo; el conocimiento de netstat sigue siendo útil en sistemas más antiguos, en muchos runbooks y en macOS.

### Diferencias en macOS

17. macOS tiene un netstat distinto, de BSD. El mismo nombre no significa las mismas opciones:

    ```text
    ┌───────────────────────────────────┬─────────────────────────────────┬──────────────────────────────────────────────┐
    │ Tema                              │ Linux (net-tools)               │ macOS (BSD netstat)                          │
    ╞═══════════════════════════════════╪═════════════════════════════════╪══════════════════════════════════════════════╡
    │ qué significa -p                  │ -p muestra el PID y el programa │ -p elige un protocolo: -p tcp                │
    ├───────────────────────────────────┼─────────────────────────────────┼──────────────────────────────────────────────┤
    │ listar sockets en escucha         │ sudo netstat -tulpn             │ netstat -an -p tcp | grep LISTEN             │
    ├───────────────────────────────────┼─────────────────────────────────┼──────────────────────────────────────────────┤
    │ dirección y puerto                │ 0.0.0.0:8080 (dos puntos)       │ 192.0.2.10.62713 (un punto antes del puerto) │
    ├───────────────────────────────────┼─────────────────────────────────┼──────────────────────────────────────────────┤
    │ qué proceso es dueño de un puerto │ netstat -p (como root)          │ sudo lsof -iTCP -sTCP:LISTEN -nP             │
    ├───────────────────────────────────┼─────────────────────────────────┼──────────────────────────────────────────────┤
    │ tabla de rutas                    │ netstat -rn (columna Iface)     │ netstat -rn (columna Netif)                  │
    └───────────────────────────────────┴─────────────────────────────────┴──────────────────────────────────────────────┘
    ```

    El comando de Linux `netstat -tulpn` falla en macOS, porque allí `-p` espera el nombre de un protocolo. Su primera línea de salida es:

    ```text
    netstat: n: unknown or uninstrumented protocol: Undefined error: 0
    ```

    Usa en su lugar la forma de macOS, y fíjate en el encabezado y en el punto antes del número de puerto (aquí se muestra una conexión que nunca obtuvo respuesta):

    ```bash
    netstat -an -p tcp | head -4
    ```

    Salida de ejemplo:

    ```text
    Active Internet connections (including servers)
    Proto Recv-Q Send-Q  Local Address          Foreign Address        (state)
    tcp4       0      0  192.0.2.10.62713       192.0.2.1.81           SYN_SENT
    ```

    Para ver qué programa es dueño de un socket en macOS, usa `lsof`. Su fila de encabezado se ve así (después sigue una línea por cada socket en escucha):

    ```bash
    lsof -iTCP -sTCP:LISTEN -nP | head -1
    ```

    Salida de ejemplo:

    ```text
    COMMAND     PID  USER   FD   TYPE             DEVICE SIZE/OFF NODE NAME
    ```

### Limpieza

18. Detén los programas de práctica cuando termines. Estos comandos terminan solo los procesos que inició el laboratorio:

    ```bash
    pkill -f http.server

    pkill -f holdserver.py

    pkill -x nc

    pkill -f "import socket"

    sudo netstat -tlnp
    ```

    Salida de ejemplo del último comando (solo queda `sshd`):

    ```text
    Active Internet connections (only servers)
    Proto Recv-Q Send-Q Local Address           Foreign Address         State       PID/Program name
    tcp        0      0 0.0.0.0:22              0.0.0.0:*               LISTEN      3128/sshd: /usr/sbi
    tcp6       0      0 :::22                   :::*                    LISTEN      3128/sshd: /usr/sbi
    ```

    Elimina la carpeta `~/netlab` cuando ya no la necesites.

## Verificación

Comprueba que puedes listar los listeners, encontrar al dueño de un puerto y usar el script. Inicia de nuevo el servidor web de práctica si lo detuviste y luego ejecuta:

```bash
cd ~/netlab && python3 -m http.server 8080 > web.log 2>&1 &

sleep 1

sudo netstat -tulpn | grep ':8080 '

sudo ~/netlab/bin/check-port.sh 8080
```

Salida de ejemplo:

```text
tcp        0      0 0.0.0.0:8080            0.0.0.0:*               LISTEN      4715/python3
LISTENING: 0.0.0.0:8080 4715/python3
```

Si ves una línea `LISTEN` para el puerto 8080 y el script informa `LISTENING`, netstat y el script funcionan. El ID de proceso será distinto en tu sistema.

## Advertencias

- **netstat solo muestra la máquina donde lo ejecutas.** En un contenedor o en un pod de Kubernetes muestra la red propia de ese contenedor, no la del host. Un servicio que escucha dentro de un contenedor aún puede ser inaccesible desde fuera por el mapeo de puertos, la definición de un servicio o una política de red.
- **"Escuchando" no significa "accesible".** Un firewall, un grupo de seguridad en la nube o un balanceador de carga pueden bloquear un puerto que netstat muestra como en escucha. Prueba también desde el lado del cliente, con `nc -zv HOST PORT`.
- **`-p` necesita root.** Sin él, la columna PID/Program muestra `-` para los programas de otros usuarios. Ejecuta `sudo netstat -p...` cuando necesites saber quién es dueño de un socket.
- **Usa `-n`.** Sin él, netstat resuelve nombres, lo que puede ser lento o quedarse colgado cuando el DNS va lento, y oculta los números que quieres. Agrega `-n` por costumbre.
- **Es una instantánea.** Una conexión de corta duración puede ir y venir entre dos ejecuciones. Para vigilar un problema que va y viene, ejecútalo en un bucle (`netstat -c`, o un script que agregue a un archivo con una marca de tiempo).
- **No te preocupes por TIME_WAIT, preocúpate por CLOSE_WAIT.** TIME_WAIT es la cola normal de una conexión cerrada. Un número creciente de sockets CLOSE_WAIT normalmente significa que la aplicación no cierra sus conexiones, y reiniciar el programa solo oculta el bug.
- **La salida revela la disposición de tus servicios.** Los puertos en escucha, los nombres de programa y las direcciones remotas son útiles para un atacante. No pegues la salida completa en chats públicos ni en tickets; quita las direcciones que no quieras compartir.
- **No detengas un proceso solo porque es dueño del puerto.** Primero comprueba qué es (`ps -p PID -o pid,user,cmd`) y si se supone que debe estar ahí. Usa `kill` (una petición amable) antes de `kill -9` (una detención forzada).
- **El paquete puede faltar, y es heredado.** Las imágenes mínimas pueden no tener netstat (ni `ss`). Instala el paquete, o lee `/proc/net/tcp` como último recurso. Las herramientas y scripts nuevos deberían preferir `ss`.
- **Windows tiene su propio netstat.** Sus opciones son diferentes (por ejemplo `netstat -ano`). Este artículo no lo cubre y no se probó allí.

## Referencias

- Especificación de TCP, "State Machine Overview" (RFC 9293, sección 3.3.2): https://www.rfc-editor.org/rfc/rfc9293
- `man netstat`, `man ss`, `man ip` en tu sistema, para la versión que tengas
- Páginas de manual de Ubuntu, con búsqueda por nombre de comando: https://manpages.ubuntu.com

[Return to main page]({{site.baseurl}}/)
