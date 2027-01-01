---

layout: default
title: P10 - Handlers, bucles e includes
permalink: /handlers-loops-includes-ansible/
parent: Ruta De Apredizaje Ansible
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

## Handlers, bucles e includes en Ansible

<!-- Thu 2026Dec10 15:05:40 PST
Tags ......: ansible, handlers, notify, loop, loop_control, include_tasks, import_tasks, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (los ejemplos se ejecutaron con ansible-core 2.16.3 en Ubuntu 24.04)   -->

Cómo reaccionar a los cambios con handlers, repetir una tarea sobre una lista o un diccionario con `loop`, y dividir un playbook largo en archivos reutilizables con `include_tasks`, `import_tasks` e `import_playbook`. Esta es la parte 10 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 a 5 de esta ruta, en particular [Tu primer playbook de Ansible](article_ansible-track-02_your_first_ansible_playbook_ESP_20261122.md) y [Condiciones, tags, límites y modo de verificación en Ansible](article_ansible-track-05_conditions_tags_limits_and_check_mode_ESP_20261122.md).
- La parte 9, [Plantillas Jinja2 y filtros en Ansible](article_ansible-track-09_jinja2_templates_and_filters_ESP_20261210.md), para las expresiones `{% raw %}{{ ... }}{% endraw %}` y los filtros `dict2items` y `product`.
- `ansible-core` 2.x instalado.
- Una carpeta de trabajo para esta parte, con su propio inventario y una subcarpeta `tasks/` para los archivos que incluirás más adelante. Crea la carpeta, entra en ella, crea `tasks/` y crea `inventory.ini`:

```bash
mkdir handlers-demo

cd handlers-demo

mkdir tasks

touch inventory.ini
```

Abre `inventory.ini` en tu editor y pega este contenido:

```ini
[web]
web1 ansible_connection=local
web2 ansible_connection=local

[db]
db1 ansible_connection=local
```
## Contexto

Los playbooks reales necesitan tres cosas más allá de una lista plana de tareas:

- **Reaccionar a un cambio.** Un servicio debe reiniciarse cuando cambió su archivo de configuración, y dejarse quieto cuando no cambió. Un **handler** es una tarea que se ejecuta solo cuando otra tarea lo notifica.
- **Repetición.** La misma tarea para varios paquetes, usuarios o puertos. `loop` ejecuta una tarea una vez por elemento.
- **Estructura.** Cincuenta tareas en un solo archivo son difíciles de leer e imposibles de reutilizar. Los **includes** y los **imports** mueven grupos de tareas (o plays completos) a sus propios archivos.

## Procedimiento

### Ejecuta una tarea solo cuando algo cambió

Una tarea notifica a un handler con `notify`. El handler se define en la sección `handlers:` del play y tiene su propio nombre. Crea el archivo con `touch`:

```bash
touch handlers1.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Handlers demo
  hosts: web
  gather_facts: false
  tasks:
    - name: Write a config file
      ansible.builtin.copy:
        content: "port=8080\n"
        dest: "/tmp/t10-{{ inventory_hostname }}.conf"
        mode: "0644"
      notify: Restart app

    - name: Write a second file that also notifies
      ansible.builtin.copy:
        content: "mode=fast\n"
        dest: "/tmp/t10-{{ inventory_hostname }}-extra.conf"
        mode: "0644"
      notify: Restart app

    - name: A task that runs after the notifications
      ansible.builtin.debug:
        msg: "handlers have not run yet"

  handlers:
    - name: Restart app
      ansible.builtin.debug:
        msg: "restarting app on {{ inventory_hostname }}"
```
{% endraw %}

Un handler real usaría `ansible.builtin.service` o `ansible.builtin.systemd`. Una tarea `debug` mantiene corta la salida del laboratorio y muestra con claridad el momento en que se ejecuta.

```bash
ansible-playbook -i inventory.ini handlers1.yml
```

Salida de ejemplo (recortada a un host en el handler y al resumen):

```text
TASK [Write a config file] *****************************************************
changed: [web1]
changed: [web2]

TASK [Write a second file that also notifies] **********************************
changed: [web2]
changed: [web1]

TASK [A task that runs after the notifications] ********************************
ok: [web1] => {
    "msg": "handlers have not run yet"
}
ok: [web2] => {
    "msg": "handlers have not run yet"
}

RUNNING HANDLER [Restart app] **************************************************
ok: [web1] => {
    "msg": "restarting app on web1"
}
ok: [web2] => {
    "msg": "restarting app on web2"
}
```

Dos tareas notificaron al mismo handler, y aun así se ejecutó una vez por host, y solo después de la última tarea del play:

```text
┌────────────────────────────────────────────────────────┐
│ Tarea 1: copiar un archivo                             │
│ resultado: changed, notifica "Restart app"             │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ Tarea 2: copiar otro archivo                           │
│ resultado: changed, notifica "Restart app" otra vez    │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ Tarea 3: cualquier tarea posterior                     │
│ los handlers aún no se han ejecutado                   │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ Fin del play                                           │
│ "Restart app" se ejecuta una vez en cada host          │
└────────────────────────────────────────────────────────┘
```

Ejecuta el playbook otra vez. Los dos archivos ya son correctos, así que ambas tareas informan `ok`, no se notifica nada y no se ejecuta ningún handler:

```bash
ansible-playbook -i inventory.ini handlers1.yml
```

Salida de ejemplo (el resumen):

```text
web1                       : ok=3    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
web2                       : ok=3    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Una tarea con `loop` que notifica se comporta igual: tres elementos cambiados ponen el handler en cola una sola vez.

Crea el archivo loop1.yml con `touch`:

```bash
touch loop1.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Handlers demo
  hosts: web
  gather_facts: false
  tasks:
    - name: Drop three files
      ansible.builtin.copy:
        content: "{{ item }}\n"
        dest: "/tmp/t10-loop-{{ item }}.txt"
        mode: "0644"
      loop: [a, b, c]
      notify: Reload

  handlers:
    - name: Reload
      ansible.builtin.debug:
        msg: "reloading app on {{ inventory_hostname }}"
```
{% endraw %}

Ejecuta el playbook:

```bash
ansible-playbook -i inventory.ini loop1.yml
```

Salida de ejemplo:

```text
TASK [Drop three files] ********************************************************
changed: [db1] => (item=a)
changed: [db1] => (item=b)
changed: [db1] => (item=c)

RUNNING HANDLER [Reload] *******************************************************
ok: [db1] => {
    "msg": "reload ran"
}
```

### Ejecuta handlers antes, o varios a la vez

Los handlers esperan al final del play. Si una tarea posterior necesita el resultado del reinicio, ejecuta la cola en ese punto con `meta: flush_handlers`. Un handler también puede declarar un tema `listen`, de modo que una sola notificación dispare varios handlers. Crea el archivo con `touch`:

```bash
touch handlers2.yml
```

Pega este contenido:

```yaml
---
- name: flush_handlers and listen
  hosts: db
  gather_facts: false
  tasks:
    - name: Change a file
      ansible.builtin.copy:
        content: "v2\n"
        dest: /tmp/t10-db.conf
        mode: "0644"
      notify: config changed

    - name: Run handlers now
      ansible.builtin.meta: flush_handlers

    - name: Task after the flush
      ansible.builtin.debug:
        msg: "this runs after the handlers"

  handlers:
    - name: Validate config
      ansible.builtin.debug:
        msg: "validating"
      listen: config changed

    - name: Reload service
      ansible.builtin.debug:
        msg: "reloading"
      listen: config changed
```

```bash
ansible-playbook -i inventory.ini handlers2.yml
```

Salida de ejemplo:

```text
TASK [Change a file] ***********************************************************
changed: [db1]

TASK [Run handlers now] ********************************************************

RUNNING HANDLER [Validate config] **********************************************
ok: [db1] => {
    "msg": "validating"
}

RUNNING HANDLER [Reload service] ***********************************************
ok: [db1] => {
    "msg": "reloading"
}

TASK [Task after the flush] ****************************************************
ok: [db1] => {
    "msg": "this runs after the handlers"
}
```

La única notificación `config changed` ejecutó ambos handlers, en el orden en que están definidos, y antes de la tarea que sigue al flush.

### Identifica cuándo un handler no se ejecuta

```text
┌──────────────────────────────────────────┬──────────────────────────────────────────────────────────────────────────┐
│ Situación                                │ ¿Se ejecuta el handler?                                                  │
╞══════════════════════════════════════════╪══════════════════════════════════════════════════════════════════════════╡
│ La tarea que notifica informa changed    │ Sí. El handler queda en cola.                                            │
├──────────────────────────────────────────┼──────────────────────────────────────────────────────────────────────────┤
│ La tarea que notifica informa ok         │ No. No se puso nada en cola.                                             │
├──────────────────────────────────────────┼──────────────────────────────────────────────────────────────────────────┤
│ Varias tareas notifican el mismo handler │ Una vez, al final del play.                                              │
├──────────────────────────────────────────┼──────────────────────────────────────────────────────────────────────────┤
│ Una tarea con loop notifica              │ Una vez, después de todo el loop.                                        │
├──────────────────────────────────────────┼──────────────────────────────────────────────────────────────────────────┤
│ meta: flush_handlers                     │ Los handlers en cola se ejecutan en ese punto y no al final.             │
├──────────────────────────────────────────┼──────────────────────────────────────────────────────────────────────────┤
│ Una tarea posterior falla                │ No, la cola se descarta. Define force_handlers: true para ejecutarlo.    │
├──────────────────────────────────────────┼──────────────────────────────────────────────────────────────────────────┤
│ Una nueva ejecución tras ese fallo       │ No. El archivo ya es correcto, así que no se pone nada en cola otra vez. │
└──────────────────────────────────────────┴──────────────────────────────────────────────────────────────────────────┘
```

Las dos últimas filas son la trampa. Toma un play cuyo handler sigue a una tarea que cambia un archivo, y luego una tarea que falla. Crea el archivo con `touch`:

```bash
touch handlers3.yml
```

Pega este contenido:

```yaml
---
- name: A failure skips pending handlers
  hosts: db
  gather_facts: false
  tasks:
    - name: Change a file
      ansible.builtin.copy:
        content: "v3\n"
        dest: /tmp/t10-db3.conf
        mode: "0644"
      notify: Restart app

    - name: Fail on purpose
      ansible.builtin.fail:
        msg: boom

  handlers:
    - name: Restart app
      ansible.builtin.debug:
        msg: "restarting app"
```

Ejecútalo:

```bash
ansible-playbook -i inventory.ini handlers3.yml
```

Salida de ejemplo de la primera ejecución:

```text
TASK [Change a file] ***********************************************************
changed: [db1]

TASK [Fail on purpose] *********************************************************
fatal: [db1]: FAILED! => {"changed": false, "msg": "boom"}
```

El archivo cambió, pero el handler nunca se ejecutó. Después de corregir el fallo y ejecutar de nuevo, el archivo ya es correcto, así que la primera tarea informa `ok` y no notifica nada: el reinicio se pierde.

```text
TASK [Change a file] ***********************************************************
ok: [db1]
```

Para evitarlo, agrega `force_handlers: true` al play de `handlers3.yml`, junto a `hosts:` (o a `ansible.cfg` como `force_handlers = True`). Los handlers pendientes se ejecutan entonces incluso después de un fallo:

```yaml
- name: A failure skips pending handlers
  hosts: db
  force_handlers: true
```

Borra primero el archivo en los hosts `db`, para que la tarea vuelva a cambiar (comando ad-hoc de la parte 8):

```bash
ansible db -i inventory.ini -m ansible.builtin.file -a "path=/tmp/t10-db3.conf state=absent"
```

Ejecútalo otra vez:

```bash
ansible-playbook -i inventory.ini handlers3.yml
```

Salida de ejemplo (el archivo se restableció antes, para que la tarea vuelva a cambiar):

```text
TASK [Change a file] ***********************************************************
changed: [db1]

TASK [Fail on purpose] *********************************************************
fatal: [db1]: FAILED! => {"changed": false, "msg": "boom"}

RUNNING HANDLER [Restart app] *********************************************************************************************
ok: [db1] => {
    "msg": "restarting app"
}

PLAY RECAP ****************************************************************************************************************
db1                        : ok=2    changed=1    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

### Repite una tarea con loop

`loop` ejecuta una tarea una vez por cada elemento de una lista, y el elemento actual es `item`. Empieza con una lista de valores y luego una lista de diccionarios. `loop_control` con `label` mantiene corta la salida:

Crea el archivo `loop2.yml` con `touch`:

```bash
touch loop2.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Loop over lists and dictionaries
  hosts: db
  gather_facts: false
  vars:
    packages:
      - curl
      - git
      - jq
    users:
      - name: jdoe
        shell: /bin/bash
      - name: jane
        shell: /bin/zsh
  tasks:
    - name: Simple list
      ansible.builtin.debug:
        msg: "package {{ item }}"
      loop: "{{ packages }}"

    - name: List of dictionaries, short label
      ansible.builtin.debug:
        msg: "{{ item.name }} uses {{ item.shell }}"
      loop: "{{ users }}"
      loop_control:
        label: "{{ item.name }}"
```
{% endraw %}

Ejecútalo:

```bash
ansible-playbook -i inventory.ini loop2.yml
```

Salida de ejemplo (las variables eran `packages: [curl, git, jq]` y dos usuarios):

```text
TASK [Simple list] *************************************************************
ok: [db1] => (item=curl) => {
    "msg": "package curl"
}
ok: [db1] => (item=git) => {
    "msg": "package git"
}
ok: [db1] => (item=jq) => {
    "msg": "package jq"
}

TASK [List of dictionaries, short label] ***************************************
ok: [db1] => (item=jdoe) => {
    "msg": "jdoe uses /bin/bash"
}
ok: [db1] => (item=jane) => {
    "msg": "jane uses /bin/zsh"
}
```

Sin `label`, cada línea de la salida imprimiría el diccionario completo. Las opciones de `loop_control`:

```text
┌────────────────────────┬───────────────────────────────────────────────────────────────────────────────────────────┐
│ Opción de loop_control │ Qué hace                                                                                  │
╞════════════════════════╪═══════════════════════════════════════════════════════════════════════════════════════════╡
│ label                  │ Texto que se muestra en la salida en lugar del elemento completo (útil con diccionarios). │
├────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────┤
│ index_var              │ Nombre de una variable con la posición, contando desde 0.                                 │
├────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────┤
│ loop_var               │ Cambia el nombre de item, para que un archivo incluido pueda tener su propio loop.        │
├────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────┤
│ extended               │ Agrega ansible_loop con first, last, length y previtem / nextitem.                        │
├────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────┤
│ pause                  │ Segundos de espera entre iteraciones.                                                     │
└────────────────────────┴───────────────────────────────────────────────────────────────────────────────────────────┘
```

#### Convierte un diccionario con dict2items

Un diccionario no es una lista. Conviértelo con `dict2items` y la clave y el valor pasan a ser `item.key` e `item.value`:

Crea el archivo `loop3.yml` con `touch`:

```bash
touch loop3.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Convert a dictionary with dict2items
  hosts: db
  gather_facts: false
  vars:
    ports:
      web: 8080
      api: 9090
  tasks:
    - name: A dictionary with dict2items
      ansible.builtin.debug:
        msg: "{{ item.key }} listens on {{ item.value }}"
      loop: "{{ ports | dict2items }}"
```
{% endraw %}

Ejecútalo:

```bash
ansible-playbook -i inventory.ini loop3.yml
```

Salida de ejemplo:

```text
ok: [db1] => (item={'key': 'web', 'value': 8080}) => {
    "msg": "web listens on 8080"
}
ok: [db1] => (item={'key': 'api', 'value': 9090}) => {
    "msg": "api listens on 9090"
}
```

#### Combina loop con when

`loop` se combina con las herramientas que ya conoces. Con `when`, la condición se evalúa para cada elemento:

Crea el archivo `loop4.yml` con `touch`:

```bash
touch loop4.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Loop with when
  hosts: db
  gather_facts: false
  vars:
    nums: [1, 2, 3, 4, 5, 6]
  tasks:
    - name: Loop with when
      ansible.builtin.debug:
        msg: "{{ item }} is even"
      loop: "{{ nums }}"
      when: item is even
```
{% endraw %}

Ejecútalo:

```bash
ansible-playbook -i inventory.ini loop4.yml
```

Salida de ejemplo (`nums` es `[1, 2, 3, 4, 5, 6]`):

```text
skipping: [db1] => (item=1)
ok: [db1] => (item=2) => {
    "msg": "2 is even"
}
skipping: [db1] => (item=3)
ok: [db1] => (item=4) => {
    "msg": "4 is even"
}
```

#### Recorre todas las combinaciones con product

Para todas las combinaciones de dos listas, usa el filtro `product`:

{% raw %}
```yaml
      loop: "{{ ['web', 'db'] | product(['prod', 'test']) | list }}"
```
{% endraw %}

Salida de ejemplo (el `msg` de cada elemento):

```text
web-prod
web-test
db-prod
db-test
```

#### Guarda los resultados con register

Con `register`, el resultado contiene una lista `results` con una entrada por elemento:

Crea el archivo `loop5.yml` con `touch`:

```bash
touch loop5.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Register results from a loop
  hosts: db
  gather_facts: false
  vars:
    packages:
      - curl
      - git
      - jq
  tasks:
    - name: Register in a loop
      ansible.builtin.command: "echo {{ item }}"
      loop: "{{ packages }}"
      register: echoed
      changed_when: false

    - name: Use the registered results
      ansible.builtin.debug:
        msg: "{{ echoed.results | map(attribute='stdout') | list }}"
```
{% endraw %}

Ejecútalo:

```bash
ansible-playbook -i inventory.ini loop5.yml
```

Salida de ejemplo:

```text
TASK [Use the registered results] **********************************************
ok: [db1] => {
    "msg": [
        "curl",
        "git",
        "jq"
    ]
}
```

Los playbooks antiguos usan `with_items`, `with_dict` y palabras clave similares. Siguen funcionando, pero `loop` es la forma actual y la que conviene escribir en playbooks nuevos.

### Reintenta una tarea hasta que tenga éxito

`until` repite una tarea hasta que una condición sea verdadera, hasta `retries` veces, esperando `delay` segundos entre intentos. Sirve para cosas que necesitan tiempo para estar listas, como un servicio que está arrancando:

Crea el archivo `retry.yml` con `touch`:

```bash
touch retry.yml
```

Pega este contenido:

```yaml
---
- name: Retry until a condition is met
  hosts: db
  gather_facts: false
  tasks:
    - name: Retry until a condition is met
      ansible.builtin.shell: |
        n=$(cat /tmp/t10-counter 2>/dev/null || echo 0)
        n=$((n+1))
        echo $n > /tmp/t10-counter
        echo $n
      register: counter
      until: counter.stdout | int >= 3
      retries: 5
      delay: 1
      changed_when: false
```

Ejecútalo:

```bash
ansible-playbook -i inventory.ini retry.yml
```

Salida de ejemplo (el contador llegó a 3 en el tercer intento):

```text
TASK [Retry until a condition is met] ******************************************
FAILED - RETRYING: [db1]: Retry until a condition is met (5 retries left).
FAILED - RETRYING: [db1]: Retry until a condition is met (4 retries left).
ok: [db1]
```

Para repetir el ejercicio, borra antes el contador en `db1`. Si no, ya vale 3 y la tarea termina en el primer intento:

```bash
ansible db -i inventory.ini -m ansible.builtin.file -a "path=/tmp/t10-counter state=absent"
```

### Divide las tareas en archivos

Pon un grupo de tareas en su propio archivo. Este, `tasks/setup_user.yml`, espera una variable llamada `who`. Créalo con `touch`:

```bash
touch tasks/setup_user.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: "Say hello to {{ who }}"
  ansible.builtin.debug:
    msg: "hello {{ who }} (from an included file)"

- name: Show an inherited play variable
  ansible.builtin.debug:
    msg: "play var greeting = {{ greeting }}"
```
{% endraw %}

Un archivo de tareas no tiene `hosts:` ni `tasks:`, solo la lista de tareas. Dos módulos lo incorporan a un play. **`import_tasks`** es *estático*: Ansible lee el archivo antes de que empiece el play y trata sus tareas como si las hubieras escrito en ese lugar. **`include_tasks`** es *dinámico*: el archivo se lee cuando el play llega a esa línea.

Crea el playbook con `touch`:

```bash
touch includes.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Includes and imports
  hosts: db
  gather_facts: false
  vars:
    greeting: hi
  tasks:
    - name: Static import
      ansible.builtin.import_tasks: tasks/setup_user.yml
      vars:
        who: static-import

    - name: Dynamic include
      ansible.builtin.include_tasks: tasks/setup_user.yml
      vars:
        who: dynamic-include

    - name: Dynamic include in a loop
      ansible.builtin.include_tasks: tasks/setup_user.yml
      vars:
        who: "{{ item }}"
      loop: [jdoe, jane]
```
{% endraw %}

```bash
ansible-playbook -i inventory.ini includes.yml
```

Salida de ejemplo (recortada):

```text
TASK [Say hello to static-import] **********************************************
ok: [db1] => {
    "msg": "hello static-import (from an included file)"
}

TASK [Dynamic include] *********************************************************
included: .../tasks/setup_user.yml for db1

TASK [Say hello to dynamic-include] ********************************************
ok: [db1] => {
    "msg": "hello dynamic-include (from an included file)"
}

TASK [Dynamic include in a loop] ***********************************************
included: .../tasks/setup_user.yml for db1 => (item=jdoe)
included: .../tasks/setup_user.yml for db1 => (item=jane)
```

El import estático no tiene línea "included": sus tareas ya forman parte del play. Ambas formas ven la variable del play `greeting`, y los `vars:` de la línea pasan a ser variables de las tareas incluidas.

Las dos se diferencian en aspectos importantes:

```text
┌──────────────────────────────────────┬───────────────────────────────────────┬─────────────────────────────────────────────────┐
│ Aspecto                              │ import_tasks                          │ include_tasks                                   │
╞══════════════════════════════════════╪═══════════════════════════════════════╪═════════════════════════════════════════════════╡
│ Cuándo se lee                        │ Antes de ejecutar el play (estático)  │ Mientras se ejecuta el play (dinámico)          │
├──────────────────────────────────────┼───────────────────────────────────────┼─────────────────────────────────────────────────┤
│ Funciona con loop                    │ No                                    │ Sí                                              │
├──────────────────────────────────────┼───────────────────────────────────────┼─────────────────────────────────────────────────┤
│ Nombre de archivo desde una variable │ No recomendado                        │ Sí                                              │
├──────────────────────────────────────┼───────────────────────────────────────┼─────────────────────────────────────────────────┤
│ Lo muestra --list-tasks              │ Sí, las tareas de dentro              │ Solo el include                                 │
├──────────────────────────────────────┼───────────────────────────────────────┼─────────────────────────────────────────────────┤
│ Un tag sobre él se aplica a          │ Cada tarea de dentro                  │ Solo la tarea include (usa apply para el resto) │
├──────────────────────────────────────┼───────────────────────────────────────┼─────────────────────────────────────────────────┤
│ Uso típico                           │ Una división fija de un archivo largo │ Repetir un archivo por elemento, o              │
│                                      │                                       │ elegir un archivo en tiempo de ejecución        │
└──────────────────────────────────────┴───────────────────────────────────────┴─────────────────────────────────────────────────┘
```

`--list-tasks` muestra la diferencia de inmediato:

```bash
ansible-playbook -i inventory.ini includes.yml --list-tasks
```

Salida de ejemplo:

{% raw %}
```text
  play #1 (db): Includes and imports	TAGS: []
    tasks:
      Say hello to {{ who }}	TAGS: []
      Show an inherited play variable	TAGS: []
      Dynamic include	TAGS: []
      Dynamic include in a loop	TAGS: []
```
{% endraw %}

Las tareas importadas aparecen en la lista; las incluidas no, porque su archivo todavía no se ha leído.

### Etiqueta correctamente las tareas incluidas

Crea el archivo `tags.yml` con `touch`:

```bash
touch tags.yml
```

Pega este contenido:

```yaml
---
- name: Tags on imports and includes
  hosts: db
  gather_facts: false
  vars:
    greeting: hi
  tasks:
    - name: Import with tag
      ansible.builtin.import_tasks: tasks/setup_user.yml
      vars:
        who: x
      tags: imported

    - name: Include with tag
      ansible.builtin.include_tasks: tasks/setup_user.yml
      vars:
        who: x
      tags: included
```

El mismo archivo, importado una vez con el tag `imported` e incluido otra vez con el tag `included`, se comporta de forma distinta cuando eliges un tag. Ejecútalo con `imported`:

```bash
ansible-playbook -i inventory.ini tags.yml --tags imported
```

Salida de ejemplo (recortada):

```text
TASK [Say hello to x] **********************************************************
ok: [db1] => {
    "msg": "hello x (from an included file)"
}
TASK [Show an inherited play variable] *****************************************
ok: [db1] => {
    "msg": "play var greeting = hi"
}
```

```bash
ansible-playbook -i inventory.ini tags.yml --tags included
```

Salida de ejemplo:

```text
TASK [Include with tag] ********************************************************
included: .../tasks/setup_user.yml for db1
```

El tag de `include_tasks` seleccionó la línea del include, pero las tareas de dentro no lo heredaron, así que ninguna se ejecutó. Pasa el tag hacia abajo con `apply`. Reemplaza la tarea `Include with tag` de `tags.yml` por esta:

```yaml
    - name: Include with apply
      ansible.builtin.include_tasks:
        file: tasks/setup_user.yml
        apply:
          tags: included
      vars:
        who: x
      tags: included
```

Ejecútalo de nuevo:

```bash
ansible-playbook -i inventory.ini tags.yml --tags included
```

Salida de ejemplo de `--tags included`:

```text
TASK [Include with apply] ******************************************************
included: .../tasks/setup_user.yml for db1
TASK [Say hello to x] **********************************************************
ok: [db1] => {
    "msg": "hello x (from an included file)"
}
TASK [Show an inherited play variable] *****************************************
ok: [db1] => {
    "msg": "play var greeting = hi"
}
```

Conserva ambas líneas de tag: la del include hace que Ansible lea el archivo, y `apply` etiqueta las tareas de dentro.

La diferencia está en cuándo lee Ansible el archivo. `import_tasks` es estático: el archivo se lee al analizar el playbook, así que un tag en el import se copia a cada tarea de dentro. `include_tasks` es dinámico: el archivo se lee cuando la ejecución llega a esa línea, así que un tag en el include selecciona solo esa línea, y `apply` lo pasa hacia abajo.

### Combina playbooks completos

`import_playbook` coloca un playbook después de otro. Úsalo en un `site.yml` de nivel superior que enumera los plays que mantienes en archivos separados. Primero crea los dos plays que va a importar, `play_a.yml` y `play_b.yml`. Crea el primero con `touch`:

```bash
touch play_a.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Play A
  hosts: db
  gather_facts: false
  tasks:
    - name: Debug in play A
      ansible.builtin.debug:
        msg: "play A on {{ inventory_hostname }}"
```
{% endraw %}

Crea el segundo con `touch`:

```bash
touch play_b.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Play B
  hosts: web
  gather_facts: false
  tasks:
    - name: Debug in play B
      ansible.builtin.debug:
        msg: "play B on {{ inventory_hostname }}"
```
{% endraw %}

Ahora crea `site.yml` con `touch`:

```bash
touch site.yml
```

Pega este contenido:

```yaml
---
- name: Common checks
  hosts: all
  gather_facts: false
  tasks:
    - name: Ping
      ansible.builtin.ping:

- ansible.builtin.import_playbook: play_a.yml
- ansible.builtin.import_playbook: play_b.yml
```

```bash
ansible-playbook -i inventory.ini site.yml
```

Salida de ejemplo (recortada a los encabezados de los plays y al resumen):

```text
PLAY [Common checks] ***********************************************************
PLAY [Play A] ******************************************************************
PLAY [Play B] ******************************************************************

PLAY RECAP *********************************************************************
db1                        : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
web1                       : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
web2                       : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`import_playbook` siempre es estático y solo puede aparecer en el nivel superior de un playbook, no dentro del `tasks:` de un play.

## Verificación

Comprueba la sintaxis de cada playbook y luego confirma que los handlers se mantienen en silencio en una segunda ejecución:

```bash
ansible-playbook -i inventory.ini handlers1.yml --syntax-check

ansible-playbook -i inventory.ini includes.yml --list-tasks

ansible-playbook -i inventory.ini handlers1.yml
```

El último comando no debe mostrar ninguna línea `RUNNING HANDLER` una vez que los archivos están en su lugar, y debe mostrar `changed=0` en el resumen.

## Advertencias

- **Un nombre de handler mal escrito solo falla cuando algo cambia.** Ansible comprueba el nombre en el momento en que una tarea informa `changed`, y se detiene con `ERROR! The requested handler 'Restart apps' was not found in either the main handlers list nor in the listening handlers list`. En la siguiente ejecución el archivo ya es correcto, la tarea informa `ok` y el error tipográfico queda oculto. Copia el nombre del handler exactamente, o usa temas `listen`.
- **Los handlers se ejecutan una vez por play, no una vez por tarea.** Si dos plays de un playbook necesitan un reinicio, cada play ejecuta sus propios handlers.
- **Un fallo descarta la cola.** Usa `force_handlers: true` en los plays donde un cambio aplicado a medias deba llegar igualmente a su reinicio, o haz del reinicio una tarea normal protegida por una comprobación.
- **`flush_handlers` es una herramienta, no un hábito.** Úsalo cuando la siguiente tarea dependa del reinicio, por ejemplo una comprobación de salud. En los demás casos deja que los handlers esperen al final.
- **No uses un `loop` para ocultar una opción de módulo que falta.** Muchos módulos ya aceptan una lista (`ansible.builtin.package` acepta `name: [curl, git, jq]`) y hacen el trabajo en una sola llamada, que es más rápida que tres pasadas de un loop.
- **`item` es un nombre compartido.** Un archivo incluido que tiene su propio `loop` sobrescribe el `item` del llamador. Cámbiale el nombre con `loop_control: loop_var: other_name`.
- **`when` y `loop` juntos.** La condición se evalúa para cada elemento, así que puede usar `item`. Un elemento omitido aparece como `skipping: ... (item=1)`.
- **`until` necesita un `register`.** La condición lee el resultado registrado de la misma tarea. Define siempre `retries` y `delay`, o podrías esperar mucho más de lo que imaginas.
- **Imports e includes no se pueden mezclar a la ligera.** Un tag, un `when` o un `loop` sobre un import se aplica a cada tarea de dentro, mientras que sobre un include se aplica solo a la línea del include. Los tags son la sorpresa habitual: usa `apply`.
- **Prefiere un rol para todo lo que se reutilice.** Los archivos incluidos son un buen primer paso. Cuando los mismos archivos van a varios playbooks, muévelos a un rol (la siguiente parte de la ruta).

## Referencias

Documentacion de Ansible:

- [Handlers: running operations on change](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_handlers.html)
- [Loops](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_loops.html)
- [Re-using Ansible artifacts](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_reuse.html)
- [Error handling in playbooks (`force_handlers`)](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_error_handling.html)

[Return to main page]({{site.baseurl}}/)
