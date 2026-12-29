---

layout: default
title: P14 - Solución de Problemas
permalink: /troubleshooting-ansible/
parent: Ruta De Apredizaje Ansible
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

## Depuración y solución de problemas de un playbook de Ansible

<!-- Thu 2026Dec10 18:40:09 PST
Tags ......: ansible, debugging, troubleshooting, debug, verbosity, check-mode, debugger, ansible-inventory, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (los ejemplos se ejecutaron con ansible-core 2.16.3 en Ubuntu 24.04)   -->

Una caja de herramientas práctica para averiguar por qué falla un playbook, o por qué hace algo que no esperabas: leer los mensajes de error, imprimir variables, subir la verbosidad, comprobar sin ejecutar, avanzar tarea por tarea y usar el depurador interactivo. Esta es la parte 14 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 a 13 de esta ruta. Volverás a encontrar aquí variables, facts, handlers y `register`.
- `ansible-core` 2.x instalado.
- Una carpeta de trabajo para esta parte, con su propio inventario y una carpeta `group_vars/`. Crea la carpeta, entra en ella, crea el inventario y los dos archivos de grupo:

```bash
mkdir debug-demo

cd debug-demo

mkdir group_vars

touch inventory.ini

touch group_vars/all.yml group_vars/web.yml
```

Abre `inventory.ini` en tu editor y pega este contenido:

```ini
[web]
web1 ansible_connection=local
web2 ansible_connection=local

[db]
db1 ansible_connection=local
```

Abre cada archivo en tu editor y pega su contenido:

`group_vars/all.yml`:

```yaml
---
env_name: lab
```

`group_vars/web.yml`:

```yaml
---
http_port: 8080
motd: "web servers"
```

## Contexto

La mayoría de los problemas de un playbook son de cuatro tipos: el YAML está mal, un nombre está mal (módulo, opción o variable), un valor no es lo que crees, o el host se comporta distinto de lo que supusiste. Las herramientas de depuración se corresponden con esos tipos. Un buen orden es ir de la herramienta más barata a la más detallada:

```text
┌────────────────────────────────────────────────────────┐
│ 1. Lee el error                                        │
│ archivo, línea y columna señalan cerca del problema    │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ 2. Comprueba sin ejecutar                              │
│ --syntax-check, --list-tasks, --list-hosts             │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ 3. Inspecciona los datos                               │
│ debug var=..., ansible-inventory --host                │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ 4. Sube la verbosidad                                  │
│ -v, -vv, -vvv                                          │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ 5. Avanza paso a paso                                  │
│ --step, --start-at-task, debugger                      │
└────────────────────────────────────────────────────────┘
```

Qué herramienta responde a cada pregunta:

```text
┌─────────────────────────────────────────────────────┬────────────────────────────────────────────────────────────────┐
│ Pregunta                                            │ Herramienta                                                    │
╞═════════════════════════════════════════════════════╪════════════════════════════════════════════════════════════════╡
│ El YAML no carga, o "conflicting action statements" │ --syntax-check, y revisa la sangría cerca de la línea indicada │
├─────────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Qué tareas y hosts se ejecutarán                    │ --list-tasks, --list-hosts, --list-tags                        │
├─────────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Qué valor tiene una variable                        │ debug: var=nombre, o ansible-inventory --host NOMBRE           │
├─────────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Qué devolvió un módulo                              │ register del resultado, y luego debug: var=resultado           │
├─────────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Qué cambiaría                                       │ --check --diff                                                 │
├─────────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Qué se ejecuta en el host                           │ -vvv, y ANSIBLE_KEEP_REMOTE_FILES=1                            │
├─────────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Volver a ejecutar desde la mitad                    │ --start-at-task "Nombre de la tarea", o --step                 │
├─────────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Corregirlo mientras falla                           │ debugger: on_failed, luego edita task_vars y haz redo          │
└─────────────────────────────────────────────────────┴────────────────────────────────────────────────────────────────┘
```

## Procedimiento

### Lee el mensaje de error

Un mensaje de error te indica el archivo, la línea y la columna donde Ansible notó el problema. El lugar puede estar un poco después de la causa real, así que lee también las líneas anteriores. Cinco casos comunes:

```text
┌──────────────────────────────────────────────┬─────────────────────────────────────────────────────────────────────────────────────────┐
│ Lo que imprimió Ansible                      │ Causa y solución                                                                        │
╞══════════════════════════════════════════════╪═════════════════════════════════════════════════════════════════════════════════════════╡
│ 'http_prot' is undefined                     │ Error tipográfico en un nombre de variable. Compara con ansible-inventory --host.       │
├──────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────┤
│ couldn't resolve module/action '...copyy'    │ Error tipográfico en un módulo. Búscalo con ansible-doc -l.                             │
├──────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────┤
│ src (or content) is required                 │ Nombre de opción incorrecto (contents). Revisa ansible-doc ansible.builtin.copy.        │
├──────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────┤
│ conflicting action statements: ...debug, msg │ msg tiene la sangría de una clave de tarea. Ponlo bajo el módulo.                       │
├──────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────────────────────────────┤
│ La tarea se ejecutó cuando no debía          │ when: enabled con enabled: "false" es una cadena no vacía, o sea verdadera. Usa | bool. │
└──────────────────────────────────────────────┴─────────────────────────────────────────────────────────────────────────────────────────┘
```

El texto completo del primer mensaje, para un playbook que imprime `{{ http_prot }}` cuando la variable es `http_port`:

```text
fatal: [web1]: FAILED! => {"msg": "The task includes an option with an undefined variable. The error was: 'http_prot' is undefined. 'http_prot' is undefined\n\nThe error appears to be in '.../bug1.yml': line 6, column 7, but may\nbe elsewhere in the file depending on the exact syntax problem.\n\nThe offending line appears to be:\n\n  tasks:\n    - name: Uses a variable that has ..."}
```

El error tipográfico del módulo se detecta antes de ejecutar ninguna tarea, así que no hay encabezado `PLAY`:

```text
ERROR! couldn't resolve module/action 'ansible.builtin.copyy'. This often indicates a misspelling, missing collection, or incorrect module path.
The error appears to be in '.../bug2.yml': line 6, column 7, but may
be elsewhere in the file depending on the exact syntax problem.
```

El nombre de una opción mal escrito solo aparece cuando se ejecuta el módulo, y el mensaje habla de la opción que falta, no de la mal escrita:

```text
fatal: [web1]: FAILED! => {"changed": false, "msg": "src (or content) is required"}
```

Una opción con la sangría de las claves de la tarea se interpreta como una segunda acción:

```text
ERROR! conflicting action statements: ansible.builtin.debug, msg
```

La solución es poner `msg:` con dos espacios más de sangría, bajo `ansible.builtin.debug:`.

### Comprueba sin ejecutar nada

Tres opciones inspeccionan un playbook sin ejecutar sus tareas: `--syntax-check`, `--list-tasks`, y `--list-hosts` / `--list-tags`.

Crea el archivo `bug4.yml`:

```bash
touch bug4.yml
```

Abre `bug4.yml` en tu editor y pega este contenido:

```yaml
---
- name: Bug four, two actions in one task
  hosts: web
  gather_facts: false
  tasks:
    - name: Conflicting action
      ansible.builtin.debug:
      msg: "hello"
```

Compruébalo con `--syntax-check`:

```bash
ansible-playbook -i inventory.ini bug4.yml --syntax-check
```

Salida de ejemplo:

```text
ERROR! conflicting action statements: ansible.builtin.debug, msg

The error appears to be in '.../bug4.yml': line 6, column 7, but may
be elsewhere in the file depending on the exact syntax problem.
```

Qué significa el error:

- `conflicting action statements: ansible.builtin.debug, msg` significa que Ansible encontró dos acciones en una misma tarea. `ansible.builtin.debug` es el módulo, y `msg` está al mismo nivel de sangría, así que Ansible lo lee como un segundo módulo. Una tarea solo puede tener una clave de módulo. Sus parámetros van sangrados debajo de ese módulo.
- `line 6, column 7` apunta al inicio de la tarea (`- name: Conflicting action`), no a `msg`, que está en la línea 8. Lee la tarea completa.

Qué hacer:

1. Ve a la tarea que indica el error.
2. Sangra `msg:` dos espacios más, bajo `ansible.builtin.debug:`:

```yaml
    - name: Conflicting action
      ansible.builtin.debug:
        msg: "hello"
```

3. Vuelve a ejecutar `--syntax-check`. Sin salida de error, la sintaxis es válida.

Mantén `bug4.yml` roto para el resto del artículo. Para comprobar la corrección, copia el archivo y corrige la copia:

```bash
cp bug4.yml bug4-fixed.yml
```

Corrige la sangría en `bug4-fixed.yml` y luego ejecuta `--syntax-check` sobre ese archivo.

`--list-tasks` usa `steps.yml`, que creas más adelante en la sección de ejecución parcial:

```bash
ansible-playbook -i inventory.ini steps.yml --list-tasks
```

Salida de ejemplo:

```text
playbook: steps.yml

  play #1 (db): Steps	TAGS: []
    tasks:
      First	TAGS: []
      Second	TAGS: []
      Third	TAGS: []
```

`--list-hosts` muestra los hosts que usaría un play, y `--list-tags` muestra los tags que existen. Juntas responden a "¿mis `--limit` y `--tags` seleccionan lo que creo?" antes de que cambie nada.

### Imprime variables con debug

`ansible.builtin.debug` imprime una variable (`var:`) o un mensaje (`msg:`). Usa `var:` para un nombre, que Ansible evalúa por sí mismo, y `msg:` cuando quieras mezclar texto y valores.

Crea el archivo `dbg.yml`:

```bash
touch dbg.yml
```

Abre `dbg.yml` en tu editor y pega este contenido:

{% raw %}
```yaml
---
- name: Debugging demo
  hosts: web
  gather_facts: false
  vars:
    users:
      - name: jdoe
        groups: [admin, dev]
      - name: jane
        groups: [dev]
  tasks:
    - name: Print one variable
      ansible.builtin.debug:
        var: http_port

    - name: Print an expression
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} listens on {{ http_port }} in {{ env_name }}"

    - name: Print a complex variable
      ansible.builtin.debug:
        var: users

    - name: Only at -vv
      ansible.builtin.debug:
        msg: "extra detail"
        verbosity: 2

    - name: Capture a command result
      ansible.builtin.command: echo hello
      register: res
      changed_when: false

    - name: Look at everything in the result
      ansible.builtin.debug:
        var: res
```
{% endraw %}

```bash
ansible-playbook -i inventory.ini dbg.yml --limit web1
```

Salida de ejemplo (recortada):

```text
TASK [Print one variable] ******************************************************
ok: [web1] => {
    "http_port": 8080
}

TASK [Print an expression] *****************************************************
ok: [web1] => {
    "msg": "web1 listens on 8080 in lab"
}

TASK [Only at -vv] *************************************************************
skipping: [web1]

TASK [Look at everything in the result] ****************************************
ok: [web1] => {
    "res": {
        "changed": false,
        "cmd": [
            "echo",
            "hello"
        ],
        "failed": false,
        "msg": "",
        "rc": 0,
        "stderr": "",
        "stderr_lines": [],
        "stdout": "hello",
        "stdout_lines": [
            "hello"
        ]
    }
}
```

Dos hábitos ayudan. Primero, imprime una vez todo el resultado registrado (`var: res`) para saber qué claves devuelve un módulo (`rc`, `stdout`, `stdout_lines`, `failed`) antes de escribir un `when:` o un `failed_when:` sobre ellas. Segundo, `verbosity: 2` convierte una tarea debug en un diagnóstico permanente: se omite en las ejecuciones normales y aparece cuando ejecutas con `-vv`.

Las estructuras largas se leen mejor como YAML. En ansible-core 2.13 y posteriores, la salida predeterminada se puede cambiar con una variable de entorno:

```bash
ANSIBLE_CALLBACK_RESULT_FORMAT=yaml ansible-playbook -i inventory.ini dbg.yml -l web1
```

Salida de ejemplo (una tarea):

```text
TASK [Print a complex variable] ************************************************
ok: [web1] => 
    users:
    -   groups:
        - admin
        - dev
        name: jdoe
    -   groups:
        - dev
        name: jane
```

### Mira los datos del inventario

Cuando una variable tiene el valor equivocado, comprueba qué le da el inventario al host antes de culpar al playbook. `ansible-inventory` muestra los grupos y las variables que se aplican:

```bash
ansible-inventory -i inventory.ini --graph --vars
```

Salida de ejemplo: ver todas las variables asignadas a cad host del inventario

```text
@all:
  |--@ungrouped:
  |--@web:
  |  |--web1
  |  |  |--{ansible_connection = local}
  |  |  |--{env_name = lab}
  |  |  |--{http_port = 8080}
  |  |  |--{motd = web servers}
  |  |--web2
  |  |  |--{ansible_connection = local}
  |  |  |--{env_name = lab}
  |  |  |--{http_port = 8080}
  |  |  |--{motd = web servers}
  |  |--{http_port = 8080}
  |  |--{motd = web servers}
  |--@db:
  |  |--db1
  |  |  |--{ansible_connection = local}
  |  |  |--{env_name = lab}
  |--{env_name = lab}
```

```bash
ansible-inventory -i inventory.ini --host web1
```

Salida de ejemplo:

```text
{
    "ansible_connection": "local",
    "env_name": "lab",
    "http_port": 8080,
    "motd": "web servers"
}
```

El inventario muestra lo que el inventario aporta. Las variables definidas en el play, con `-e`, con `set_fact` o en un rol no aparecen aquí. Para esas, imprime el valor desde dentro del play. Una comprobación puntual de un host y una variable no necesita playbook:

```bash
ansible web1 -i inventory.ini -m ansible.builtin.debug -a 'var=http_port'
```

Salida de ejemplo:

```text
web1 | SUCCESS => {
    "http_port": 8080
}
```

### Sube la verbosidad

Agrega `-v` tantas veces como necesites. Cada nivel muestra más:

```text
┌───────────┬──────────────────────────────────────────────────────────────────────────────────────┐
│ Opción    │ Qué ves además                                                                       │
╞═══════════╪══════════════════════════════════════════════════════════════════════════════════════╡
│ (ninguna) │ Resultados de las tareas y el resumen.                                               │
├───────────┼──────────────────────────────────────────────────────────────────────────────────────┤
│ -v        │ El resultado completo de cada tarea, tal como lo devuelve el módulo.                 │
├───────────┼──────────────────────────────────────────────────────────────────────────────────────┤
│ -vv       │ Agrega la ruta y la línea de cada tarea, y la configuración en uso.                  │
├───────────┼──────────────────────────────────────────────────────────────────────────────────────┤
│ -vvv      │ Agrega la conexión, los comandos ejecutados en el host y el archivo de módulo usado. │
├───────────┼──────────────────────────────────────────────────────────────────────────────────────┤
│ -vvvv     │ Agrega detalle del plugin de conexión, como la línea de comandos completa de ssh.    │
└───────────┴──────────────────────────────────────────────────────────────────────────────────────┘
```

Con `-vv`, la tarea que antes se omitía ahora se ejecuta, y cada tarea informa su posición:

```text
TASK [Only at -vv] *************************************************************
task path: .../t14/dbg.yml:24
ok: [web1] => {
    "msg": "extra detail"
}
```

Con `-vvv`, ves cómo se conecta Ansible y qué ejecuta en el host (líneas acortadas):

```text
<web1> ESTABLISH LOCAL CONNECTION FOR USER: root
<web1> EXEC /bin/sh -c 'echo ~root && sleep 0'
<web1> EXEC /bin/sh -c '( umask 77 && mkdir -p "` echo /root/.ansible/tmp `"&& mkdir ...
Using module file /usr/lib/python3/dist-packages/ansible/modules/command.py
<web1> EXEC /bin/sh -c '/usr/bin/python3 /root/.ansible/tmp/.../AnsiballZ_command.py && sleep 0'
```

Este es el nivel que conviene para problemas de conexión y de permisos, y para averiguar qué copia de un módulo o de una colección se usó. Para conservar los archivos del módulo en el host y poder inspeccionarlos, define `ANSIBLE_KEEP_REMOTE_FILES=1`. Para guardar un registro de una ejecución, define `ANSIBLE_LOG_PATH`:

```bash
ANSIBLE_LOG_PATH=/tmp/ansible.log ansible-playbook -i inventory.ini dbg.yml -l web1

head -3 /tmp/ansible.log
```

Salida de ejemplo:

```text
2026-12-10 21:59:30,220 p=84238 u=root n=ansible | PLAY [Debugging demo] **********************************************************
2026-12-10 21:59:30,225 p=84238 u=root n=ansible | TASK [Print one variable] ******************************************************
2026-12-10 21:59:30,231 p=84238 u=root n=ansible | ok: [web1] => {
```

### Previsualiza con el modo de verificación

`--check` ejecuta el playbook sin cambiar los hosts, y `--diff` muestra qué cambiaría en los archivos (parte 5). Muchos módulos lo admiten. Las tareas que no pueden predecir un resultado, como `command` y `shell`, se omiten en el modo de verificación salvo que definan `check_mode: false`.

```bash
ansible-playbook -i inventory.ini dbg.yml -l web1 --check
```

Salida de ejemplo (el resumen):

```text
web1                       : ok=4    changed=0    unreachable=0    failed=0    skipped=2    rescued=0    ignored=0
```

`skipped=2` son la tarea debug de `-vv` y la tarea `command`, que el modo de verificación no ejecuta. La última tarea debug imprimió el `res` registrado del comando que nunca se ejecutó: contiene `"skipped": true` y el mensaje `Command would have run if not in check mode`. El modo de verificación es bueno para plantillas y cambios de archivos. Toma una ejecución de verificación limpia como un éxito probable, no seguro.

### Ejecuta una parte de un playbook

Cuando un playbook largo falló tarde, empieza otra vez desde la tarea fallida en lugar de desde el principio. Crea el archivo `steps.yml`:

```bash
touch steps.yml
```

Abre `steps.yml` en tu editor y pega este contenido:

```yaml
---
- name: Steps
  hosts: db
  gather_facts: false
  tasks:
    - name: First
      ansible.builtin.debug:
        msg: "one"

    - name: Second
      ansible.builtin.debug:
        msg: "two"

    - name: Third
      ansible.builtin.debug:
        msg: "three"
```

Empieza desde la tarea `Second`:

```bash
ansible-playbook -i inventory.ini steps.yml --start-at-task Second
```

Salida de ejemplo (líneas de tarea y de mensaje):

```text
TASK [Second] ******************************************************************
    "msg": "two"
TASK [Third] *******************************************************************
    "msg": "three"
```

`--step` pregunta antes de cada tarea. Responde `y` para ejecutarla, `n` para omitirla y `c` para dejar de preguntar y ejecutar el resto. Al responder `y`, `n`, `c` en `steps.yml` se ejecutaron `First` y `Third` y se omitió `Second`. Ejecútalo con `--step`:

```bash
ansible-playbook -i inventory.ini steps.yml --step
```

Salida de ejemplo:

```text
Perform task: TASK: First (N)o/(y)es/(c)ontinue: 
TASK [First] *******************************************************************
ok: [db1] => {
    "msg": "one"
}
Perform task: TASK: Second (N)o/(y)es/(c)ontinue: 
Perform task: TASK: Third (N)o/(y)es/(c)ontinue: 
TASK [Third] *******************************************************************
ok: [db1] => {
    "msg": "three"
}
```

Start-at omite por completo las tareas anteriores, incluidos los `set_fact` o `register` que habrían hecho, así que las tareas posteriores que dependan de ellos pueden fallar. Recopila tú mismo los facts antes, o empieza desde una tarea que no dependa de las omitidas.

### Usa el depurador interactivo

`debugger: on_failed` (en un play, un block o una tarea) se detiene en el primer fallo y abre un prompt en ese host, donde puedes inspeccionar y reparar la tarea, y luego ejecutarla otra vez. Este play tiene un error tipográfico, `app_prot` en lugar de `app_port`. Crea el archivo `debugger.yml`:

```bash
touch debugger.yml
```

Abre `debugger.yml` en tu editor y pega este contenido:

{% raw %}
```yaml
---
- name: Interactive debugger
  hosts: db
  gather_facts: false
  debugger: on_failed
  vars:
    app_port: 8080
  tasks:
    - name: Fails because of a typo
      ansible.builtin.debug:
        msg: "{{ app_prot }}"
```
{% endraw %}

Ejecútalo. Cuando falle, el play abre el prompt del depurador en `db1`:

```bash
ansible-playbook -i inventory.ini debugger.yml
```

Los comandos que usarás:

```text
┌───────────────────────────┬────────────────────────────────────────────────────┐
│ Comando del debugger      │ Qué hace                                           │
╞═══════════════════════════╪════════════════════════════════════════════════════╡
│ p task.args               │ Imprime los argumentos de la tarea fallida.        │
├───────────────────────────┼────────────────────────────────────────────────────┤
│ p task_vars["name"]       │ Imprime una variable del host.                     │
├───────────────────────────┼────────────────────────────────────────────────────┤
│ task_vars["name"] = value │ Define una variable para el reintento.             │
├───────────────────────────┼────────────────────────────────────────────────────┤
│ update_task               │ Aplica los cambios que hiciste a task o task_vars. │
├───────────────────────────┼────────────────────────────────────────────────────┤
│ redo                      │ Ejecuta la tarea otra vez.                         │
├───────────────────────────┼────────────────────────────────────────────────────┤
│ continue                  │ Continúa con el play.                              │
├───────────────────────────┼────────────────────────────────────────────────────┤
│ quit                      │ Aborta el play.                                    │
└───────────────────────────┴────────────────────────────────────────────────────┘
```

Cuando aparezca el prompt `[db1] TASK: Fails because of a typo (debug)>`, escribe cada línea, una por una, y pulsa Enter en cada una, en este orden:

```text
p task.args
task_vars["app_prot"] = 8080
p task_vars["app_prot"]
update_task
redo
```

Si te quedas atascado en el prompt, escribe `quit` y pulsa Enter en lugar de usar Ctrl-C. `quit` aborta el play de forma limpia.

Salida de ejemplo:

```text
TASK [Fails because of a typo] *************************************************
fatal: [db1]: FAILED! => {"msg": "The task includes an option with an undefined variable. The error was: 'app_prot' is undefined. ..."}
[db1] TASK: Fails because of a typo (debug)> {'msg': '{{ app_prot }}'}
[db1] TASK: Fails because of a typo (debug)> 8080
[db1] TASK: Fails because of a typo (debug)> ok: [db1] => {
    "msg": 8080
}

PLAY RECAP *********************************************************************
db1                        : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

La tarea falló, la variable se definió en el prompt, `update_task` la aplicó, `redo` ejecutó la tarea otra vez y pasó. El depurador corrige **solo esta ejecución**. Después, corrige el playbook en sí. El depurador espera entrada, así que nunca dejes `debugger:` definido en un playbook que se ejecuta sin supervisión desde un pipeline.

### Detecta una condición que siempre es verdadera

Un `when:` sobre un valor de texto es un error silencioso común. El texto `"false"` no es el booleano falso, así que esta tarea se ejecuta. Crea el archivo `bug5.yml`:

```bash
touch bug5.yml
```

Abre `bug5.yml` en tu editor y pega este contenido:

```yaml
---
- name: Bug five, a condition that never matches
  hosts: web
  gather_facts: false
  vars:
    enabled: "false"
  tasks:
    - name: Runs although enabled looks false
      ansible.builtin.debug:
        msg: "ran"
      when: enabled
```

Ejecútalo:

```bash
ansible-playbook -i inventory.ini bug5.yml
```

Salida de ejemplo:

```text
TASK [Runs although enabled looks false] ***************************************
ok: [web1] => {
    "msg": "ran"
}
```

Usa `when: enabled | bool`, que convierte el texto `"false"` en un falso real. Los valores de `-e`, de inventarios INI y de la salida de comandos son texto, así que conviértelos siempre que los evalúes.

## Verificación

Ejecuta toda la caja de herramientas sobre un playbook roto para comprobar que puedes encontrar el fallo sin ejecutarlo:

```bash
ansible-playbook -i inventory.ini bug4.yml --syntax-check

ansible-playbook -i inventory.ini dbg.yml -l web1 --list-tasks

ansible-inventory -i inventory.ini --host web1
```

El primero imprime el error `conflicting action statements` y la línea, el segundo enumera las tareas de `dbg.yml` sin ejecutarlas, y el tercero imprime las variables de `web1` como JSON.

## Advertencias

- **La línea del error es una pista, no un veredicto.** La causa real suele estar unas líneas más arriba. Revisa primero la sangría.
- **Variables con nombres de palabras clave del play.** Una variable llamada `port` hizo que Ansible advirtiera `Found variable using reserved name: port`, porque `port` es una palabra clave del play. Pon un prefijo a tus variables (`app_port`) y no reutilices nombres como `port`, `name`, `hosts`, `vars` o `tags`.
- **`no_log: true` oculta la salida a propósito.** Una tarea con `no_log` no muestra ningún resultado ni siquiera con `-vvv`. Quítalo solo temporalmente, en un lugar seguro, y nunca confirmes un playbook donde se quitó de una tarea que maneja secretos.
- **`debug` también imprime secretos.** No dejes `debug: var=` sobre una contraseña, un token o una variable de vault. La salida termina en registros y en CI.
- **El modo de verificación es una predicción.** Las tareas que dependen del resultado de una tarea omitida, o de un cambio que no ocurrió, pueden verse distintas en una ejecución real.
- **`--start-at-task` omite la preparación.** Las variables de tareas anteriores no existen. Los facts se recopilan, pero los `set_fact` y `register` de las tareas omitidas no.
- **Usa el depurador solo de forma interactiva.** Espera entrada y detiene una ejecución sin supervisión.
- **`ANSIBLE_KEEP_REMOTE_FILES=1` deja archivos en el host.** Elimínalos cuando termines.
- **Compara con `-vvv` antes de culpar a la red.** Muchos fallos de "conexión" son un usuario equivocado, una clave equivocada o la falta de Python en el destino. Las líneas `EXEC` muestran exactamente qué se intentó.
- **Reproduce en un solo host.** `-l web1` o `--limit` con un solo nombre hace legible la salida y rápida la prueba.

## Referencias

Documentacion de Ansible:

- [Debugging tasks](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_debugger.html)
- [Validating tasks: check mode and diff mode](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_checkmode.html)
- [módulo `ansible.builtin.debug`](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/debug_module.html)
- [ansible-inventory](https://docs.ansible.com/ansible/latest/cli/ansible-inventory.html)
- [ansible-playbook](https://docs.ansible.com/ansible/latest/cli/ansible-playbook.html)
- [Troubleshooting common problems](https://docs.ansible.com/ansible/latest/reference_appendices/faq.html)

[Return to main page]({{site.baseurl}}/)
