---

layout: default
title: P16 - forks, pipelining, facts y estrategias
permalink: /forks-pipelines-facts-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 16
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

## Cómo acelerar los playbooks de Ansible: forks, pipelining, caché de facts y estrategias

<!-- Thu 2026Dec10 20:10:12 PST  
Tags ......: ansible, performance, forks, pipelining, fact-caching, strategy, async, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (probado con ansible-core 2.16.3 y OpenSSH 9.6 en Ubuntu 24.04)   -->

Cómo averiguar en qué gasta el tiempo un playbook y cómo reducirlo con los ajustes que más importan: el número de procesos en paralelo (`forks`), la reutilización de la conexión SSH y el pipelining, la recolección y la caché de facts, las estrategias de ejecución y las tareas asíncronas. Todos los números de este artículo se midieron en una sola máquina de pruebas, así que léelos como una comparación entre ajustes, no como una promesa para tu red. Esta es la parte 16 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 a 15 de esta ruta, en particular:
  - [Actualizaciones progresivas en Ansible: serial, delegate_to y run_once](article_ansible-track-13_rolling_updates_serial_delegate_to_run_once_ESP_20261210.md) (`serial` y `forks` trabajan juntos)
  - [Depuración y solución de problemas de un playbook de Ansible](article_ansible-track-14_debugging_and_troubleshooting_a_playbook_ESP_20261210.md)
- La colección `ansible.posix`, que aporta los callbacks `timer` y `profile_tasks`. Se instaló con el paquete `ansible` de Ubuntu usado en las pruebas. Con un `ansible-core` solo, instálala:

  ```bash
  ansible-galaxy collection install ansible.posix
  ```

- Hosts a los que puedas llegar por SSH, para medir los ajustes de SSH. En el primer paso del Procedimiento se describe un laboratorio de una sola máquina.

## Contexto

Un playbook es lento por pocas razones, y cada una tiene su propio ajuste. Mide primero, porque la parte más lenta rara vez es la que imaginas.

```text
┌─────────────────────────────────────────┬────────────────────────────────────────────────────┬─────────────────────────┐
│ Palanca                                 │ Qué elimina                                        │ Medido aquí             │
╞═════════════════════════════════════════╪════════════════════════════════════════════════════╪═════════════════════════╡
│ forks                                   │ Esperar a los demás hosts (forks 1 vs 8)           │ De 34.0 s a 4.6 s       │
├─────────────────────────────────────────┼────────────────────────────────────────────────────┼─────────────────────────┤
│ Reutilizar la conexión (ControlPersist) │ Un handshake SSH nuevo por cada comando            │ De 15.8 s a 3.0 s       │
├─────────────────────────────────────────┼────────────────────────────────────────────────────┼─────────────────────────┤
│ Pipelining                              │ Comandos de subida, chmod y limpieza en cada tarea │ De 61 comandos SSH a 11 │
├─────────────────────────────────────────┼────────────────────────────────────────────────────┼─────────────────────────┤
│ Caché de facts con smart gathering      │ La tarea Gathering Facts en ejecuciones repetidas  │ De 0.72 s a ninguno     │
├─────────────────────────────────────────┼────────────────────────────────────────────────────┼─────────────────────────┤
│ gather_subset                           │ Facts que el play nunca lee                        │ De 108 facts a 11       │
├─────────────────────────────────────────┼────────────────────────────────────────────────────┼─────────────────────────┤
│ strategy: free                          │ Esperar al final de cada tarea                     │ De 6.6 s a 4.5 s        │
├─────────────────────────────────────────┼────────────────────────────────────────────────────┼─────────────────────────┤
│ async con poll: 0                       │ Trabajos largos que podrían solaparse              │ De 9.5 s a 4.2 s        │
└─────────────────────────────────────────┴────────────────────────────────────────────────────┴─────────────────────────┘
```

El resto de este artículo recorre cada palanca por turno, con una prueba que puedes repetir.

## Procedimiento

### Prepara un laboratorio pequeño

Ocho hosts que se ejecutan todos en la máquina local bastan para estudiar `forks`, las estrategias, la recolección de facts y `async`. Crea una carpeta de trabajo, entra en ella y crea los archivos con `touch`. `ansible.cfg` empieza vacío; le agregas ajustes conforme avanzas:

```bash
mkdir speed-demo

cd speed-demo

touch inv8.ini ansible.cfg
```

Pega este contenido para `inv8.ini`:

```ini
[app]
app1
app2
app3
app4
app5
app6
app7
app8

[app:vars]
ansible_connection=local
```

Los ajustes de SSH necesitan conexiones SSH reales. En una máquina Linux o un contenedor desechable puedes crear un destino de loopback con unos pocos comandos. Primero, con tu propio usuario, asegúrate de tener una clave SSH:

```bash
[ -f ~/.ssh/id_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
```

Luego ejecuta este bloque como `root`, reemplazando `<your-user>` por tu nombre de usuario. Agrega un usuario, así que no lo ejecutes en una máquina que te importe:

```bash
useradd -m -s /bin/bash jdoe

usermod -p '*' jdoe

mkdir -p /home/jdoe/.ssh /run/sshd

cat /home/<your-user>/.ssh/id_ed25519.pub >> /home/jdoe/.ssh/authorized_keys

chmod 700 /home/jdoe/.ssh

chmod 600 /home/jdoe/.ssh/authorized_keys

chown jdoe:jdoe /home/jdoe

chown -R jdoe:jdoe /home/jdoe/.ssh
```

Crea la configuración del servidor SSH, `/tmp/sshd_lab.conf`:

```text
Port 2222
ListenAddress 127.0.0.1
HostKey /etc/ssh/ssh_host_ed25519_key
PidFile /tmp/sshd_lab.pid
PasswordAuthentication no
PubkeyAuthentication yes
AuthorizedKeysFile .ssh/authorized_keys
UsePAM no
Subsystem sftp /usr/lib/openssh/sftp-server
```

Inicia el servidor como `root`:

```bash
/usr/sbin/sshd -f /tmp/sshd_lab.conf
```

Comprueba que el servidor está en ejecución:

```bash
ps -ef | grep sshd
```

Salida de ejemplo:

```text
root             187       1  0 Dec25 ?        00:00:00 sshd: /usr/sbin/sshd -D [listener] 0 of 10-100 startups
root           21229       1  0 03:25 ?        00:00:00 sshd: /usr/sbin/sshd -f /tmp/sshd_lab.conf [listener] 0 of 10-100 startups
```

Luego, con tu propio usuario, comprueba que `jdoe` puede entrar:

```bash
ssh -p 2222 -o StrictHostKeyChecking=accept-new -o BatchMode=yes jdoe@127.0.0.1 'echo ssh-ok'
```

Salida de ejemplo:

```text
Warning: Permanently added '[127.0.0.1]:2222' (ED25519) to the list of known hosts.
ssh-ok
```

`usermod -p '*'` es importante: una cuenta nueva creada sin contraseña queda bloqueada, y entonces el servidor SSH rechaza incluso los inicios de sesión con clave cuando PAM está desactivado. Crea `ssh8.ini` con `touch` y luego pega los mismos ocho hosts, alcanzados por SSH:

```bash
touch ssh8.ini
```

Pega este contenido:

```ini
[app]
app1 ansible_host=127.0.0.1
app2 ansible_host=127.0.0.1
app3 ansible_host=127.0.0.1
app4 ansible_host=127.0.0.1
app5 ansible_host=127.0.0.1
app6 ansible_host=127.0.0.1
app7 ansible_host=127.0.0.1
app8 ansible_host=127.0.0.1

[app:vars]
ansible_port=2222
ansible_user=jdoe
```

Ejecuta las pruebas de SSH con tu propio usuario; `ansible_user=jdoe` inicia sesión como `jdoe` con la clave que agregaste en el bloque de root. Con servidores reales, apunta `ansible_host` a ellos.

### Mide en qué se va el tiempo

Dos callbacks responden la primera pregunta. `timer` imprime el tiempo total de la ejecución y `profile_tasks` imprime las tareas más lentas. Actívalos en una ejecución con una variable de entorno. Este playbook, `sleep.yml`, da a cada host cuatro segundos de trabajo. Créalo con `touch`:

```bash
touch sleep.yml
```

Pega este contenido:

```yaml
---
- name: Four seconds of work per host
  hosts: app
  gather_facts: false
  tasks:
    - name: Pretend to work for two seconds
      ansible.builtin.command: sleep 2
      changed_when: false

    - name: Pretend to work for two more seconds
      ansible.builtin.command: sleep 2
      changed_when: false
```

Ejecútalo con los callbacks de tiempo activados:

```bash
ANSIBLE_CALLBACKS_ENABLED=ansible.posix.timer,ansible.posix.profile_tasks ansible-playbook -i inv8.ini -f 8 sleep.yml
```

Salida de ejemplo (el final de la ejecución):

```text
PLAY RECAP *********************************************************************
app1                       : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   
app8                       : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   

Playbook run took 0 days, 0 hours, 0 minutes, 5 seconds
Thursday 10 December 2026  22:17:34 +0000 (0:00:02.168)       0:00:05.367 ***** 
=============================================================================== 
Pretend to work for two seconds ----------------------------------------- 3.19s
Pretend to work for two more seconds ------------------------------------ 2.17s
```

La lista está ordenada de la tarea más lenta hacia abajo. Arregla primero lo que está arriba. Para dejar los callbacks activos, ponlos en `ansible.cfg` (consulta el último paso).

### Ejecuta más hosts a la vez con forks

Ansible atiende a los hosts con un grupo de trabajadores. El tamaño del grupo es `forks` y el valor por defecto es 5. Compruébalo:

```bash
ansible-config dump | grep DEFAULT_FORKS
```

Salida de ejemplo:

```text
DEFAULT_FORKS(default) = 5
```

Con ocho hosts y el valor por defecto, el play se ejecuta en dos rondas. Ejecuta `sleep.yml` tres veces con distintos valores de `-f` y mide cada ejecución:

```text
forks = 5 (el valor por defecto), 8 hosts:
┌────────────────────────────┐     ┌────────────────────────────┐
│ Ronda 1                    │     │ Ronda 2                    │
│ app1 app2 app3 app4 app5   │──►  │ app6 app7 app8             │
└────────────────────────────┘     └────────────────────────────┘

forks = 8, 8 hosts:
┌────────────────────────────────────────────┐
│ Una sola ronda                             │
│ app1 app2 app3 app4 app5 app6 app7 app8    │
└────────────────────────────────────────────┘
```

```bash
TIMEFORMAT='%1R'

for f in 1 5 8; do
  t=$( { time ansible-playbook -i inv8.ini -f $f sleep.yml > /dev/null 2>&1 ; } 2>&1 )
  echo "forks=$f  elapsed=${t}s"
done
```

> **NOTA:** Pega el bloque completo de una vez en la CLI. Puede tardar varios segundos en ejecutarse, según los recursos del sistema. Espera a que el comando termine antes de leer la salida.

Salida de ejemplo:

```text
forks=1  elapsed=34.0s
forks=5  elapsed=9.7s
forks=8  elapsed=4.6s
```

```text
┌───────┬──────────────────────┬─────────────────────┐
│ forks │ Rondas de hosts      │ Tiempo transcurrido │
╞═══════╪══════════════════════╪═════════════════════╡
│ 1     │ 8 (un host a la vez) │ 34.0 s              │
├───────┼──────────────────────┼─────────────────────┤
│ 5     │ 2 (5 hosts, luego 3) │ 9.7 s               │
├───────┼──────────────────────┼─────────────────────┤
│ 8     │ 1                    │ 4.6 s               │
└───────┴──────────────────────┴─────────────────────┘
```

El trabajo por host es de 4 segundos, así que ocho hosts de uno en uno tardan unos 32 segundos, dos rondas tardan unos 8 y una sola ronda tarda unos 4. El resto de cada número es tiempo de arranque. Define el valor para todas las ejecuciones con `forks` en `ansible.cfg`, o para una sola ejecución con `-f`.

{: .note }
Aumentar `forks` hace que la ejecución sea más rápida. Súbelo cuando una ejecución sea lenta y el controlador y los destinos tengan capacidad libre. La mejora se detiene en el número de hosts: con 8 hosts, `forks=8` es lo máximo que puedes usar, y `forks=16` no es más rápido. Valores más altos también usan más CPU y memoria en el controlador y abren más conexiones SSH a la vez.

### Reutiliza la conexión y usa pipelining

Sin ayuda, cada tarea por SSH cuesta varios comandos SSH. Ansible busca el directorio home, crea un directorio temporal, sube el módulo, lo marca como ejecutable, lo ejecuta y borra el directorio. Dos ajustes eliminan la mayor parte de ese costo:

- **Reutilización de la conexión.** El valor por defecto de `ssh_args` de Ansible ya contiene `-o ControlMaster=auto -o ControlPersist=60s`, así que el primer comando de un host abre una conexión SSH y los siguientes la reutilizan durante 60 segundos.
- **Pipelining.** Con `pipelining` activado, Ansible envía el módulo por la sesión SSH abierta al Python remoto y lo ejecuta, sin subida y sin archivos temporales.

```text
┌────────────────────────────────────────┐     ┌────────────────────────────────────────┐
│ Pipelining desactivado (cada tarea)    │     │ Pipelining activado (cada tarea)       │
│                                        │     │                                        │
│ 1. buscar el directorio home           │     │ 1. enviar el módulo por la sesión SSH  │
│ 2. crear un directorio temporal        │     │    abierta y ejecutarlo                │
│ 3. subir el archivo del módulo         │──►  │                                        │
│ 4. hacerlo ejecutable                  │     │                                        │
│ 5. ejecutarlo                          │     │                                        │
│ 6. borrar el directorio temporal       │     │                                        │
│                                        │     │                                        │
│ 6 pasos, unos 6 comandos SSH           │     │ 1 paso, cerca de 1 comando SSH         │
└────────────────────────────────────────┘     └────────────────────────────────────────┘
```

El pipelining no está activado por defecto. Para usarlo, define `ANSIBLE_PIPELINING=true` para una sola ejecución, o define `pipelining = True` bajo `[connection]` en `ansible.cfg` para todas las ejecuciones de esa carpeta.

`many.yml` son diez tareas `stat` pequeñas, lo que hace fácil ver el costo por tarea. Créalo con `touch`:

```bash
touch many.yml
```

Pega este contenido:

```yaml
---
- name: Ten small tasks over SSH
  hosts: app
  gather_facts: false
  tasks:
---
- name: Ten small tasks over SSH
  hosts: app
  gather_facts: false
  tasks:
    - name: Check a file, round 1
      ansible.builtin.stat:
        path: /etc/hostname

    - name: Check a file, round 2
      ansible.builtin.stat:
        path: /etc/hostname

    - name: Check a file, round 3
      ansible.builtin.stat:
        path: /etc/hostname

    - name: Check a file, round 4
      ansible.builtin.stat:
        path: /etc/hostname

    - name: Check a file, round 5
      ansible.builtin.stat:
        path: /etc/hostname

    - name: Check a file, round 6
      ansible.builtin.stat:
        path: /etc/hostname

    - name: Check a file, round 7
      ansible.builtin.stat:
        path: /etc/hostname

    - name: Check a file, round 8
      ansible.builtin.stat:
        path: /etc/hostname

    - name: Check a file, round 9
      ansible.builtin.stat:
        path: /etc/hostname

    - name: Check a file, round 10
      ansible.builtin.stat:
        path: /etc/hostname
```

Cuenta los comandos SSH que Ansible ejecuta para un host. `-vvv` imprime cada uno:

```bash
for p in false true; do
  ANSIBLE_PIPELINING=$p ansible-playbook -i ssh8.ini --limit app1 -vvv many.yml > /tmp/v_$p.log 2>&1
  echo "pipelining=$p  ssh commands: $(grep -c 'SSH: EXEC ssh' /tmp/v_$p.log)"
done
```

Salida de ejemplo:

```text
pipelining=false  ssh commands: 61
pipelining=true  ssh commands: 11
```

Ahora mide todo el play contra los ocho hosts, con y sin reutilización de la conexión. `ANSIBLE_SSH_ARGS` reemplaza las opciones SSH por defecto durante la ejecución:

```bash
TIMEFORMAT='%1R'

CP='-o ControlMaster=auto -o ControlPersist=60s'

NOCP='-o ControlMaster=no -o ControlPath=none'

for args in "$CP" "$NOCP"; do
  for p in false true; do
    t=$( { time env ANSIBLE_PIPELINING=$p ANSIBLE_SSH_ARGS="$args" ansible-playbook -i ssh8.ini -f 8 many.yml > /dev/null 2>&1 ; } 2>&1 )
    echo "pipelining=$p ssh_args='$args' -> ${t}s"
  done
done
```

Salida de ejemplo:

```text
pipelining=false ssh_args='-o ControlMaster=auto -o ControlPersist=60s' -> 3.0s
pipelining=true ssh_args='-o ControlMaster=auto -o ControlPersist=60s' -> 2.5s
pipelining=false ssh_args='-o ControlMaster=no -o ControlPath=none' -> 15.8s
pipelining=true ssh_args='-o ControlMaster=no -o ControlPath=none' -> 4.0s
```

```text
┌───────────────────────────────────────┬────────────────────────┬─────────────────────┐
│ Configuración (10 tareas, 8 hosts)    │ Pipelining desactivado │ Pipelining activado │
╞═══════════════════════════════════════╪════════════════════════╪═════════════════════╡
│ Conexión reutilizada (ControlPersist) │ 3.0 s                  │ 2.5 s               │
├───────────────────────────────────────┼────────────────────────┼─────────────────────┤
│ Sin reutilizar la conexión            │ 15.8 s                 │ 4.0 s               │
└───────────────────────────────────────┴────────────────────────┴─────────────────────┘
```

La reutilización de la conexión es la palanca más grande, y ya viene activada por defecto. El pipelining aporta una ganancia menor encima de ella, y una grande cuando la conexión no se reutiliza. Activa el pipelining en `ansible.cfg`:

```ini
[ssh_connection]
pipelining = True
```

El pipelining viene desactivado por defecto por una razón, que se explica en Advertencias.

### Recolecta menos facts, o recolectalos una sola vez

La tarea `Gathering Facts` ejecuta el módulo `setup` en cada host al inicio de cada play. Hay tres formas de reducirla, de la más simple a la más flexible.

**Apágala cuando el play no use facts.** `facts.yml` toma la decisión de una variable. Créalo con `touch`:

```bash
touch facts.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Show the cost of fact gathering
  hosts: app
  gather_facts: "{{ do_facts | default(true) }}"
  tasks:
    - name: Do nothing useful
      ansible.builtin.debug:
        msg: "facts gathered: {{ ansible_facts | length > 0 }}"
```
{% endraw %}

Ejecuta este bloque en la CLI. `TIMEFORMAT` es una variable del shell bash, no una configuración de Ansible. Define cómo la palabra clave `time` muestra su resultado, y `%1R` muestra solo los segundos reales (tiempo transcurrido) con un decimal. Pega el bloque completo de una vez.

```bash
TIMEFORMAT='%1R'

time ansible-playbook -i inv8.ini -f 8 facts.yml > /dev/null

time ansible-playbook -i inv8.ini -f 8 -e do_facts=false facts.yml > /dev/null
```

La primera ejecución tardó 1.0 s con facts y la segunda 0.2 s sin ellos, en conexiones locales. Por SSH hacia hosts reales la diferencia es mayor.

**Recolecta solo un subconjunto.** `setup` acepta `gather_subset`. Los valores `"!all"` y `"!min"` quitan todo menos el grupo nombrado:

Crea `subset.yml` con `touch`:

```bash
touch subset.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Gather only what is needed
  hosts: app1
  gather_facts: false
  tasks:
    - name: Gather a small subset
      ansible.builtin.setup:
        gather_subset:
          - "!all"
          - "!min"
          - distribution

    - name: Count the facts
      ansible.builtin.debug:
        msg: "{{ ansible_facts | length }} facts, including {{ ansible_facts['distribution'] }} {{ ansible_facts['distribution_version'] }}"
```
{% endraw %}

Ejecútalo en la CLI:

```bash
ansible-playbook -i ssh8.ini subset.yml
```

Salida de ejemplo (una recolección completa del mismo host dio `108 facts`):

```text
    "msg": "11 facts, including Ubuntu 24.04"
```

El subconjunto tardó 0.29 s, frente a 0.57 s de la recolección completa.

**Guarda los facts en caché.** Con un plugin de caché, los facts de cada host se guardan en disco, y la recolección `smart` omite `Gathering Facts` en los hosts que ya tienen facts vigentes. Ambos ajustes van en `ansible.cfg`:

```ini
[defaults]
gathering = smart
fact_caching = jsonfile
fact_caching_connection = /tmp/factcache
fact_caching_timeout = 3600
```

`jsonfile` guarda un archivo JSON por host en la carpeta que indica `fact_caching_connection`, y `fact_caching_timeout` es la vida útil en segundos. Crea `facts2.yml` con `touch`:

```bash
touch facts2.yml
```

Pega este contenido. Usa dos facts, y `run_once` hace que cada mensaje se imprima una vez, no una vez por host. Luego ejecútalo dos veces:

{% raw %}
```yaml
---
- name: Use facts once per play
  hosts: app
  tasks:
    - name: Show the distribution
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} runs {{ ansible_facts['distribution'] | default('(not gathered)') }}"
      run_once: true

    - name: Show the cpu count
      ansible.builtin.debug:
        msg: "{{ ansible_facts['processor_vcpus'] | default('(not gathered)') }}"
      run_once: true
```
{% endraw %}

La primera ejecución llena la caché y la segunda la lee. `--flush-cache` vacía la caché antes, así que la primera ejecución empieza vacía:

```bash
ANSIBLE_CALLBACKS_ENABLED=ansible.posix.profile_tasks ansible-playbook -i ssh8.ini -f 8 --flush-cache facts2.yml
```

Segunda ejecución, que lee la caché:

```bash
ANSIBLE_CALLBACKS_ENABLED=ansible.posix.profile_tasks ansible-playbook -i ssh8.ini -f 8 facts2.yml
```

Salida de ejemplo (el perfil de la primera ejecución y luego el de la segunda):

```text
Gathering Facts --------------------------------------------------------- 0.72s
Show the cpu count ------------------------------------------------------ 0.05s
Show the distribution --------------------------------------------------- 0.02s

Show the cpu count ------------------------------------------------------ 0.06s
Show the distribution --------------------------------------------------- 0.02s
```

El siguiente diagrama muestra qué cambió entre las dos ejecuciones:

```text
┌──────────────────────────────────────┐     ┌──────────────────────────────────────┐
│ Ejecución 1: la caché está vacía     │     │ Ejecución 2: la caché está vigente   │
│                                      │     │                                      │
│ Gathering Facts se ejecuta en cada   │──►  │ Se lee el archivo de cada host.      │
│ host; el resultado se guarda en      │     │ Gathering Facts no se ejecuta:       │
│ un archivo JSON por host             │     │ no se hace ninguna llamada SSH       │
└──────────────────────────────────────┘     └──────────────────────────────────────┘
```

Mira la caché:

```bash
ls -la /tmp/factcache

python3 -c "import json; d=json.load(open('/tmp/factcache/s1_app1')); f=json.loads(d['__payload__']); print(len(f), 'keys; sample:', f['ansible_distribution'], f['ansible_processor_vcpus'])"
```

Salida de ejemplo:

```text
-rw-r--r-- 1 devuser devuser 17648 Dec 26 04:20 s1_app1
-rw-r--r-- 1 devuser devuser 17649 Dec 26 04:20 s1_app2
...
108 keys; sample: Ubuntu 24.04 6
```

Los nombres de archivo empiezan con `s1_`, y los facts se guardan como una cadena JSON bajo la clave `__payload__`. La línea de Python decodifica esa cadena.

Hay dos comportamientos que conviene conocer. Primero, `smart` también se aplica cuando un play define `gather_facts: true` por sí mismo: la primera ejecución de ese play recolectó facts y la segunda no. Segundo, `--flush-cache` fuerza una recolección nueva. Borra la caché de todos los hosts del inventario, aunque `--limit` seleccione uno:

```bash
ansible-playbook -i ssh8.ini --limit app1 --flush-cache facts2.yml
```

Esa ejecución volvió a imprimir la tarea `Gathering Facts`, mientras que el mismo comando sin la opción no lo hizo.

### Elige una estrategia

Una estrategia decide cómo se programan las tareas entre los hosts. La estrategia por defecto es `linear`: todos los hosts deben terminar una tarea antes de que alguno empiece la siguiente. Con `free`, cada host avanza en cuanto termina. `strategy.yml` hace que `app1` sea lento en la tarea A y `app2` en la tarea B, e informa la hora de término de cada host. Créalo con `touch`:

```bash
touch strategy.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Compare strategies with uneven work
  hosts: app
  gather_facts: false
  strategy: "{{ strat | default('linear') }}"
  tasks:
    - name: Task A, slow on app1 only
      ansible.builtin.command: "sleep {{ 3 if inventory_hostname == 'app1' else 1 }}"
      changed_when: false

    - name: Task B, slow on app2 only
      ansible.builtin.command: "sleep {{ 3 if inventory_hostname == 'app2' else 1 }}"
      changed_when: false

    - name: Report the finish time
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} finished at {{ now().strftime('%H:%M:%S') }}"
```
{% endraw %}

Ejecuta los dos comandos, uno después del otro. Cada uno imprime la hora de término de cada host, y `grep` deja solo esas líneas. `-e strat=...` elige la estrategia de esa ejecución.

```bash
ansible-playbook -i inv8.ini -f 8 -e strat=linear strategy.yml | grep 'finished at'

ansible-playbook -i inv8.ini -f 8 -e strat=free strategy.yml | grep 'finished at'
```

Salida de ejemplo:

```text
    "msg": "app1 finished at 22:15:09"
    "msg": "app2 finished at 22:15:09"
    "msg": "app3 finished at 22:15:09"
...
    "msg": "app4 finished at 22:15:12"
    "msg": "app5 finished at 22:15:12"
    "msg": "app3 finished at 22:15:12"
    "msg": "app6 finished at 22:15:12"
    "msg": "app8 finished at 22:15:12"
    "msg": "app7 finished at 22:15:12"
    "msg": "app1 finished at 22:15:14"
    "msg": "app2 finished at 22:15:14"
```

Con `linear`, todos los hosts terminaron juntos al final, porque cada tarea esperó al host más lento (6.6 s en total). Con `free`, seis hosts terminaron primero y los dos hosts lentos terminaron dos segundos después (4.5 s en total). Observa que el orden de la salida también cambió.

```text
┌──────────────────────┬──────────────────────────────────────────────┬────────┬────────────────────────────────────────────────┐
│ Estrategia           │ Regla                                        │ Tiempo │ Resultado                                      │
╞══════════════════════╪══════════════════════════════════════════════╪════════╪════════════════════════════════════════════════╡
│ linear (por defecto) │ Todos los hosts terminan una tarea antes de  │ 6.6 s  │ Todos terminan juntos                          │
│                      │ que alguno empiece la siguiente.             │        │                                                │
├──────────────────────┼──────────────────────────────────────────────┼────────┼────────────────────────────────────────────────┤
│ free                 │ Cada host recorre las tareas tan rápido como │ 4.5 s  │ app1 y app2 terminan 2 s después que los       │
│                      │ puede.                                       │        │ demás                                          │
├──────────────────────┼──────────────────────────────────────────────┼────────┼────────────────────────────────────────────────┤
│ debug                │ Como linear, con el depurador interactivo    │ -      │ -                                              │
│                      │ ante un fallo. No se midió aquí.             │        │                                                │
└──────────────────────┴──────────────────────────────────────────────┴────────┴────────────────────────────────────────────────┘
```

### Ejecuta trabajos lentos en paralelo con async

Un `loop` ejecuta sus elementos uno tras otro, aunque cada uno sea un comando lento. `async` con `poll: 0` inicia un trabajo y regresa de inmediato, y `async_status` recoge el resultado después. `sync.yml` es la versión simple. Créalo con `touch`:

```bash
touch sync.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: The same three jobs, one after another
  hosts: app1
  gather_facts: false
  tasks:
    - name: Run three slow jobs
      ansible.builtin.command: "sleep {{ item }}"
      loop: [3, 3, 3]
      changed_when: false
```
{% endraw %}

`async.yml` inicia los tres trabajos y luego espera a cada uno. Créalo con `touch`:

```bash
touch async.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Run long jobs in parallel on one host
  hosts: app1
  gather_facts: false
  tasks:
    - name: Start three slow jobs without waiting
      ansible.builtin.command: "sleep {{ item }}"
      loop: [3, 3, 3]
      async: 30
      poll: 0
      register: jobs
      changed_when: false

    - name: Wait for all of them
      ansible.builtin.async_status:
        jid: "{{ item.ansible_job_id }}"
      loop: "{{ jobs.results }}"
      register: done
      until: done.finished
      retries: 20
      delay: 1

    - name: Report
      ansible.builtin.debug:
        msg: "all {{ done.results | length }} jobs finished"
```
{% endraw %}

Ejecuta los dos archivos con `time`. `sync.yml` es el bucle normal, y `async.yml` es la versión con `async`:

```bash
TIMEFORMAT='%1R'

time ansible-playbook -i inv8.ini sync.yml > /dev/null

time ansible-playbook -i inv8.ini async.yml | grep -A1 '"msg"'
```

El bucle simple tardó 9.5 s, como se espera para tres trabajos de tres segundos. La versión con `async` tardó 4.2 s e imprimió:

```text
    "msg": "all 3 jobs finished"
```

`async: 30` es el tiempo máximo, en segundos, que puede ejecutarse un trabajo. `poll: 0` significa "no esperes". El bucle `until` de la segunda tarea consulta cada trabajo una vez por segundo, hasta 20 veces.

### Júntalo todo en ansible.cfg

Los ajustes que quieres en todas las ejecuciones van en `ansible.cfg`, en la carpeta del proyecto:

```ini
[defaults]
inventory = ssh8.ini
forks = 20
gathering = smart
fact_caching = jsonfile
fact_caching_connection = /tmp/factcache-cfg
fact_caching_timeout = 3600
callbacks_enabled = ansible.posix.timer, ansible.posix.profile_tasks

[ssh_connection]
pipelining = True
ssh_args = -o ControlMaster=auto -o ControlPersist=60s
```

Comprueba qué lee realmente Ansible de él:

```bash
ansible-config dump --only-changed

ansible-config dump --only-changed -t connection
```

Salida de ejemplo (recortada):

```bash
CACHE_PLUGIN(/home/you/speed-demo/ansible.cfg) = jsonfile
CACHE_PLUGIN_CONNECTION(/home/you/speed-demo/ansible.cfg) = /tmp/factcache-cfg
CACHE_PLUGIN_TIMEOUT(/home/you/speed-demo/ansible.cfg) = 3600
CALLBACKS_ENABLED(/home/you/speed-demo/ansible.cfg) = ['ansible.posix.timer', 'ansible.posix.profile_tasks']
DEFAULT_FORKS(/home/you/speed-demo/ansible.cfg) = 20
DEFAULT_GATHERING(/home/you/speed-demo/ansible.cfg) = smart
...
ssh:
___
pipelining(/home/you/speed-demo/ansible.cfg) = True
ssh_args(/home/you/speed-demo/ansible.cfg) = -o ControlMaster=auto -o ControlPersist=60s
```

En una ejecución con este archivo, la primera mostró `Gathering Facts` con 0.83 s y la segunda no la ejecutó en absoluto. Los nombres de la salida difieren de los del archivo: `fact_caching` aparece como `CACHE_PLUGIN`. La salida muestra los nombres de ajuste que Ansible usa internamente, y las variables de entorno los siguen, por ejemplo `ANSIBLE_CACHE_PLUGIN=jsonfile`.

## Verificación

Comprueba tus propios ajustes con tu propio playbook:

```bash
ansible-config dump --only-changed

ANSIBLE_CALLBACKS_ENABLED=ansible.posix.timer,ansible.posix.profile_tasks ansible-playbook site.yml
```

Ejecuta el playbook dos veces con la caché activada. La segunda ejecución no debe contener una tarea `Gathering Facts` para los hosts con facts vigentes, y la tarea más lenta de la lista de `profile_tasks` debe ser la que esperas. Para comprobar que el pipelining está activo, ejecuta un host con `-vvv` y cuenta las líneas `SSH: EXEC ssh`: con pipelining la cuenta se mantiene cerca de una por tarea.

## Advertencias

- **Los números vienen de conexiones de loopback.** No hubo retardo de red, así que los costos que crecen con la latencia (establecer la conexión, las subidas, un viaje de ida y vuelta por comando) están subestimados. Mide tu propio playbook con `profile_tasks`; no copies estos números.
- **Más forks no siempre es mejor.** Cada fork es un proceso trabajador aparte en la máquina de control, así que un valor grande consume CPU y memoria allí, y muchos inicios de sesión SSH simultáneos pueden saturar un bastión, un firewall o un destino. Un `forks` mayor que el número de hosts no tiene efecto. `serial` sigue limitando una actualización progresiva al tamaño de su lote, diga lo que diga `forks`.
- **El pipelining no funciona con algunas configuraciones de `sudo`.** La documentación de Ansible advierte que falla cuando `requiretty` está activado en `sudoers` para el usuario, y por eso viene desactivado por defecto. No se probó aquí, porque el laboratorio no usó elevación de privilegios. Pruébalo con `become` antes de activarlo en todas partes.
- **Los facts en caché pueden estar equivocados.** Un fact escrito hace una hora no sabe del cambio de paquete, de disco o de dirección hecho después. Mantén `fact_caching_timeout` corto, y ejecuta `--flush-cache` (o un play que recolecte a propósito con el módulo `setup`) después de cambios en los hosts.
- **La caché son datos reales en disco.** Un archivo de facts contiene direcciones, nombres de host, montajes y software instalado del host. Los archivos se crearon con `-rw-------`; deja la carpeta de la caché en un lugar que solo pueda leer el usuario de Ansible, no en un `/tmp` compartido.
- **Una caché de facts también llena `ansible_facts` cuando `gather_facts` es false.** En la prueba con la caché activada, un play con `gather_facts: false` igualmente vio 108 facts en caché. Es útil, y una sorpresa al comparar resultados con y sin la caché.
- **`free` elimina el orden entre hosts.** Los hosts pueden estar a varias tareas de distancia, y las líneas de salida llegan en cualquier orden. No lo uses donde la tarea de un host dependa del resultado de una tarea anterior de otro host (por ejemplo los patrones de `delegate_to` y `run_once` de la parte 13). Esto sigue el comportamiento documentado de la estrategia; la prueba solo comprobó tiempos.
- **La estrategia `debug`** funciona como `linear` y abre el depurador interactivo cuando una tarea falla. No se midió aquí.
- **`poll: 0` oculta los fallos.** Una tarea de "lanzar y olvidar" informa "iniciada", no "funcionó". El resultado del trabajo solo existe si lo consultas con `async_status`, como en el ejemplo. Además, da a `async` un límite mayor que la ejecución más larga esperada, porque Ansible detiene un trabajo que lo excede.
- **Reutiliza la conexión SSH, pero conoce su duración.** `ControlPersist=60s` mantiene un proceso SSH en segundo plano durante 60 segundos después del último comando. Si un host no recibe ningún comando durante 60 segundos, por ejemplo durante una tarea larga que se ejecuta en otro lado, el siguiente comando abre una conexión nueva.
- **Cambia una sola cosa a la vez.** Varios ajustes juntos hacen imposible saber cuál ayudó, y un paso lento puede no estar donde piensas. Mide, cambia, vuelve a medir.

## Referencias

Documentacion de Ansible:

- [control de la ejecución de playbooks (estrategias)](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_strategies.html)
- [acciones asíncronas y sondeo](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_async.html)
- [caché de facts](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_vars_facts.html#caching-facts)
- [plugin de caché jsonfile](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/jsonfile_cache.html)
- [plugin de conexión ssh (pipelining, ssh_args)](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/ssh_connection.html)
- [callback profile_tasks](https://docs.ansible.com/ansible/latest/collections/ansible/posix/profile_tasks_callback.html)
- [ajustes de configuración](https://docs.ansible.com/ansible/latest/reference_appendices/config.html)

[Return to main page]({{site.baseurl}}/)
