---

layout: default
title: P12 - Manejo de errores
permalink: /error-management-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 12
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

## Manejo de errores en Ansible: block, rescue, always y failed_when

<!-- Thu 2026Dec10 17:02:31 PST
Tags ......: ansible, error-handling, block, rescue, always, failed_when, ignore_errors, any_errors_fatal, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (los ejemplos se ejecutaron con ansible-core 2.16.3 en Ubuntu 24.04)   -->

Cómo reacciona Ansible cuando una tarea falla, y cómo tomar el control: ignorar un fallo a propósito, redefinir qué significan "failed" y "changed", agrupar tareas con un paso de recuperación y uno de limpieza, y decidir qué significa el fallo de un host para los demás. Esta es la parte 12 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 a 11 de esta ruta, en particular:
  - [Condiciones, tags, límites y modo de verificación en Ansible](article_ansible-track-05_conditions_tags_limits_and_check_mode_ESP_20261122.md)
  - [Handlers, bucles e includes en Ansible](article_ansible-track-10_handlers_loops_and_includes_ESP_20261210.md)
- `ansible-core` 2.x instalado.
- Una carpeta de trabajo para esta parte, con su propio inventario: `web1` y `web2` en `[web]`, `db1` en `[db]`, todos con `ansible_connection=local`. Crea la carpeta, entra en ella y crea `inventory.ini`:

```bash
mkdir error-demo

cd error-demo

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

El comportamiento predeterminado de Ansible es estricto. Cuando una tarea falla en un host, ese host no recibe más tareas del play, los demás hosts continúan, y `ansible-playbook` termina con un código de salida distinto de cero. Es lo que quieres en la mayoría del trabajo, porque una configuración a medias debe notarse.

Los playbooks reales a menudo necesitan algo entre "detenerlo todo" e "ignorarlo": una comprobación que puede fallar legítimamente, un comando cuyo código de salida no significa lo que Ansible supone, una reversión después de un paso fallido, o una regla como "si falla cualquier host, detén todos". Las palabras clave de abajo cubren estos casos:

```text
┌──────────────────────────┬────────────────────────────────────────────┬────────────────────────────────────────────┐
│ Palabra clave            │ Qué hace                                   │ Uso típico                                 │
╞══════════════════════════╪════════════════════════════════════════════╪════════════════════════════════════════════╡
│ ignore_errors: true      │ Continuar después de que esta tarea falle. │ Una comprobación cuyo fallo es             │
│                          │ El fallo se sigue mostrando.               │ aceptable.                                 │
├──────────────────────────┼────────────────────────────────────────────┼────────────────────────────────────────────┤
│ failed_when: <expr>      │ Decidir tú mismo                           │ Comandos cuyo código de salida             │
│                          │ qué cuenta como fallo.                     │ o salida no es la señal habitual.          │
├──────────────────────────┼────────────────────────────────────────────┼────────────────────────────────────────────┤
│ changed_when: <expr>     │ Decidir tú mismo                           │ Comandos que se ejecutan siempre, para que │
│                          │ qué cuenta como cambio.                    │ los handlers no se disparen sin necesidad. │
├──────────────────────────┼────────────────────────────────────────────┼────────────────────────────────────────────┤
│ block / rescue / always  │ Agrupar tareas, ejecutar una               │ Todo lo que necesite una reversión         │
│                          │ recuperación, ejecutar una limpieza.       │ o un paso final.                           │
├──────────────────────────┼────────────────────────────────────────────┼────────────────────────────────────────────┤
│ any_errors_fatal: true   │ Un host fallido detiene el play            │ Cambios de todo o nada                     │
│                          │ para todos los hosts.                      │ en un grupo.                               │
├──────────────────────────┼────────────────────────────────────────────┼────────────────────────────────────────────┤
│ max_fail_percentage: N   │ Detener el play cuando falla más del       │ Grupos grandes donde se toleran            │
│                          │ N por ciento de los hosts.                 │ unos pocos fallos.                         │
├──────────────────────────┼────────────────────────────────────────────┼────────────────────────────────────────────┤
│ ignore_unreachable: true │ Continuar cuando no se puede               │ Hosts opcionales.                          │
│                          │ alcanzar un host.                          │                                            │
├──────────────────────────┼────────────────────────────────────────────┼────────────────────────────────────────────┤
│ force_handlers: true     │ Ejecutar los handlers en cola              │ Reinicios que no deben perderse.           │
│                          │ incluso después de un fallo.               │                                            │
└──────────────────────────┴────────────────────────────────────────────┴────────────────────────────────────────────┘
```

## Procedimiento

### Observa el comportamiento predeterminado

Crea el archivo con `touch`:

```bash
touch default_fail.yml
```

Pega este contenido:

```yaml
---
- name: A failure stops the host
  hosts: db
  gather_facts: false
  tasks:
    - name: Works
      ansible.builtin.debug:
        msg: "one"

    - name: Fails
      ansible.builtin.command: ls /nonexistent-dir

    - name: Never reached
      ansible.builtin.debug:
        msg: "two"
```

```bash
ansible-playbook -i inventory.ini default_fail.yml

echo "exit code: $?"
```

Salida de ejemplo (la línea del fallo está acortada):

```text
TASK [Works] *******************************************************************
ok: [db1] => {
    "msg": "one"
}

TASK [Fails] *******************************************************************
fatal: [db1]: FAILED! => {"changed": true, "cmd": ["ls", "/nonexistent-dir"], ..., "msg": "non-zero return code", "rc": 2, ..., "stderr": "ls: cannot access '/nonexistent-dir': No such file or directory", ...}

PLAY RECAP *********************************************************************
db1                        : ok=1    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0

exit code: 2
```

La tercera tarea nunca se ejecutó, y el código de salida es `2`. Un pipeline o un trabajo de CI que llame a `ansible-playbook` puede confiar en ese código de salida.

### Ignora un fallo a propósito

`ignore_errors: true` permite que el play continúe después de que una tarea falle. Combínalo con `register` para ver qué pasó:

{% raw %}
```yaml
---
- name: ignore_errors
  hosts: db
  gather_facts: false
  tasks:
    - name: Fails but is ignored
      ansible.builtin.command: ls /nonexistent-dir
      ignore_errors: true
      register: result

    - name: Look at the result
      ansible.builtin.debug:
        msg: "rc={{ result.rc }} failed={{ result.failed }}"

    - name: Keeps going
      ansible.builtin.debug:
        msg: "two"
```
{% endraw %}

Salida de ejemplo:

```text
TASK [Fails but is ignored] ****************************************************
fatal: [db1]: FAILED! => {"changed": true, "cmd": ["ls", "/nonexistent-dir"], ..., "rc": 2, ...}
...ignoring

TASK [Look at the result] ******************************************************
ok: [db1] => {
    "msg": "rc=2 failed=True"
}

TASK [Keeps going] *************************************************************
ok: [db1] => {
    "msg": "two"
}

PLAY RECAP *********************************************************************
db1                        : ok=3    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=1
```

El fallo se sigue imprimiendo, seguido de `...ignoring`, y se cuenta en `ignored=1`. El código de salida es `0`. Esto oculta problemas reales si se vuelve costumbre, así que úsalo solo en pasos cuyo fallo hayas pensado bien.

### Define qué falló y qué cambió

Muchos comandos terminan con un código que no significa "error". `grep` devuelve `1` cuando no encuentra coincidencias. `failed_when` reemplaza el criterio propio de Ansible por una condición que escribes tú, y `changed_when` hace lo mismo con el estado `changed`. Crea el archivo con `touch`:

```bash
touch failed_when.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: failed_when and changed_when
  hosts: db
  gather_facts: false
  tasks:
    - name: grep returns 1 when nothing matches, which is not an error here
      ansible.builtin.command: grep -c needle /etc/hostname
      register: found
      failed_when: found.rc > 1
      changed_when: false

    - name: Show the count
      ansible.builtin.debug:
        msg: "matches: {{ found.stdout }} (rc={{ found.rc }})"

    - name: Treat a word in the output as a failure
      ansible.builtin.shell: 'echo "status: DEGRADED"'
      register: status
      failed_when: "'DEGRADED' in status.stdout"
      changed_when: false
      ignore_errors: true

    - name: A command that reports a change only when it did something
      ansible.builtin.shell: |
        if [ -f /tmp/t12-marker ]; then echo already; else touch /tmp/t12-marker; echo created; fi
      register: mark
      changed_when: "'created' in mark.stdout"
```
{% endraw %}

```bash
ansible-playbook -i inventory.ini failed_when.yml
```

Salida de ejemplo de la primera ejecución:

```text
TASK [grep returns 1 when nothing matches, which is not an error here] *********
ok: [db1]

TASK [Show the count] **********************************************************
ok: [db1] => {
    "msg": "matches: 0 (rc=1)"
}

TASK [Treat a word in the output as a failure] *********************************
fatal: [db1]: FAILED! => {"changed": false, "cmd": "echo \"status: DEGRADED\"", ..., "failed_when_result": true, "msg": "", "rc": 0, ..., "stdout": "status: DEGRADED", ...}
...ignoring

TASK [A command that reports a change only when it did something] **************
changed: [db1]
```

La primera tarea tuvo `rc=1` y aun así contó como `ok`, porque la condición solo falla con `rc > 1`. La segunda tarea tuvo `rc=0` y falló, porque su salida contenía la palabra. La última tarea informa `changed` solo en la primera ejecución: en una segunda ejecución el archivo marcador existe, la salida es `already` y el estado es `ok`:

```text
TASK [A command that reports a change only when it did something] **************
ok: [db1]
```

Poner `changed_when: false` en los comandos de solo lectura es un buen hábito. Mantiene `changed=0` en el resumen de una ejecución que no cambió nada, de modo que un cambio real se distingue fácilmente.

### Agrupa tareas con block, rescue y always

Un `block` agrupa tareas. Si una falla, Ansible ejecuta las tareas de `rescue`, y luego las de `always`, pase lo que pase:

```text
┌────────────────────────────────────────────────┐
│ block                                          │
│ las tareas se ejecutan en orden, una tras otra │
└────────────────────────┬───────────────────────┘
                         │ una tarea falla
                         ▼
┌────────────────────────────────────────────────┐
│ rescue                                         │
│ solo se ejecuta si falló una tarea del block   │
└────────────────────────┬───────────────────────┘
                         │ después, en todo caso
                         ▼
┌────────────────────────────────────────────────┐
│ always                                         │
│ se ejecuta siempre, haya fallo o no            │
└────────────────────────────────────────────────┘
```

Crea el archivo con `touch`:

```bash
touch block.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: block rescue always
  hosts: db
  gather_facts: false
  vars:
    target: "{{ dir | default('/nonexistent-dir') }}"
  tasks:
    - name: Guarded work
      block:
        - name: Step one
          ansible.builtin.debug:
            msg: "start"

        - name: Step two, may fail
          ansible.builtin.command: "ls {{ target }}"
          changed_when: false

        - name: Step three
          ansible.builtin.debug:
            msg: "only after step two worked"
      rescue:
        - name: Report what failed
          ansible.builtin.debug:
            msg:
              - "failed task: {{ ansible_failed_task.name }}"
              - "return code: {{ ansible_failed_result.rc }}"

        - name: Recover
          ansible.builtin.debug:
            msg: "cleaning up"
      always:
        - name: Always runs
          ansible.builtin.debug:
            msg: "done, success or not"

    - name: After the block
      ansible.builtin.debug:
        msg: "play continues: the failure was rescued"
```
{% endraw %}

Ejecútalo con el `target` predeterminado, que no existe:

```bash
ansible-playbook -i inventory.ini block.yml
```

Salida de ejemplo:

```text
TASK [Step one] ****************************************************************
ok: [db1] => {
    "msg": "start"
}

TASK [Step two, may fail] ******************************************************
fatal: [db1]: FAILED! => {"changed": false, "cmd": ["ls", "/nonexistent-dir"], ..., "rc": 2, ...}

TASK [Report what failed] ******************************************************
ok: [db1] => {
    "msg": [
        "failed task: Step two, may fail",
        "return code: 2"
    ]
}

TASK [Recover] *****************************************************************
ok: [db1] => {
    "msg": "cleaning up"
}

TASK [Always runs] *************************************************************
ok: [db1] => {
    "msg": "done, success or not"
}

TASK [After the block] *********************************************************
ok: [db1] => {
    "msg": "play continues: the failure was rescued"
}

PLAY RECAP *********************************************************************
db1                        : ok=5    changed=0    unreachable=0    failed=0    skipped=0    rescued=1    ignored=0
```

El paso tres no se ejecutó. La sección rescue leyó dos variables especiales que Ansible rellena: `ansible_failed_task` (la tarea que falló) y `ansible_failed_result` (su resultado, como `rc` y `stderr`). El play continuó entonces con la tarea posterior al block, y el resumen muestra `rescued=1` y `failed=0`. Un fallo rescatado no hace fallar el play y el código de salida es `0`.

Ahora apúntalo a una carpeta que exista:

```bash
ansible-playbook -i inventory.ini block.yml -e dir=/etc
```

Salida de ejemplo (solo las líneas de tarea):

```text
TASK [Step one] ****************************************************************
TASK [Step two, may fail] ******************************************************
ok: [db1]
TASK [Step three] **************************************************************
TASK [Always runs] *************************************************************
TASK [After the block] *********************************************************

PLAY RECAP *********************************************************************
db1                        : ok=5    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Sin un fallo, `rescue` se omite y `always` se ejecuta igualmente. Los resultados, uno junto a otro:

```text
┌────────────────────────────────────────┬────────────┬────────────┬────────────────────────┐
│ Qué pasó en el block                   │ rescue     │ always     │ Contadores del resumen │
╞════════════════════════════════════════╪════════════╪════════════╪════════════════════════╡
│ Ninguna tarea falla                    │ Se omite   │ Se ejecuta │ rescued=0, failed=0    │
├────────────────────────────────────────┼────────────┼────────────┼────────────────────────┤
│ Una tarea falla y rescue tiene éxito   │ Se ejecuta │ Se ejecuta │ rescued=1, failed=0    │
├────────────────────────────────────────┼────────────┼────────────┼────────────────────────┤
│ Una tarea falla y rescue también falla │ Se ejecuta │ Se ejecuta │ rescued=1, failed=1    │
├────────────────────────────────────────┼────────────┼────────────┼────────────────────────┤
│ Una tarea falla, sin sección rescue    │ -          │ Se ejecuta │ failed=1               │
└────────────────────────────────────────┴────────────┴────────────┴────────────────────────┘
```

Si la sección rescue también falla, el host se marca como fallido, pero `always` se ejecuta de todos modos:

```yaml
    - name: Guarded
      block:
        - ansible.builtin.fail:
            msg: first failure
      rescue:
        - ansible.builtin.fail:
            msg: rescue failed too
      always:
        - ansible.builtin.debug:
            msg: always still runs
```

Salida de ejemplo:

```text
TASK [ansible.builtin.fail] ****************************************************
fatal: [db1]: FAILED! => {"changed": false, "msg": "first failure"}

TASK [ansible.builtin.fail] ****************************************************
fatal: [db1]: FAILED! => {"changed": false, "msg": "rescue failed too"}

TASK [ansible.builtin.debug] ***************************************************
ok: [db1] => {
    "msg": "always still runs"
}

PLAY RECAP *********************************************************************
db1                        : ok=1    changed=0    unreachable=0    failed=1    skipped=0    rescued=1    ignored=0
```

Usos típicos de `rescue` son restaurar una copia de seguridad, eliminar un archivo escrito a medias o enviar una notificación. Usos típicos de `always` son eliminar un archivo temporal, liberar un bloqueo o volver a habilitar un servicio que se detuvo para el cambio.

### Decide qué significa un fallo para los demás hosts

Por defecto, un host que falla sale del play y los demás continúan. Dos palabras clave del play cambian eso. Toma un play sobre los tres hosts en el que solo `web2` falla en la primera tarea. Crea el archivo con `touch`:

```bash
touch any_errors_fatal.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: any_errors_fatal is true
  hosts: all
  gather_facts: false
  any_errors_fatal: true
  tasks:
    - name: Fails on web2 only
      ansible.builtin.fail:
        msg: "web2 broke"
      when: inventory_hostname == 'web2'

    - name: Next task
      ansible.builtin.debug:
        msg: "next task on {{ inventory_hostname }}"
```
{% endraw %}

Ejecútalo con el inventario de la carpeta de trabajo:

```bash
ansible-playbook -i inventory.ini any_errors_fatal.yml
```

Salida de ejemplo con `any_errors_fatal: true`:

```text
TASK [Fails on web2 only] ******************************************************
skipping: [web1]
skipping: [db1]
fatal: [web2]: FAILED! => {"changed": false, "msg": "web2 broke"}
NO MORE HOSTS LEFT *************************************************************
```

`web1` y `db1` nunca llegaron a "Next task". Con `any_errors_fatal: false` (el valor predeterminado) sí llegaron, e imprimieron `next task on web1` y `next task on db1`. `max_fail_percentage` es la versión más suave: el play se detiene solo cuando la proporción de hosts fallidos supera el número. Uno de tres hosts es el 33 por ciento:

```text
┌─────────────────────────────────────┬───────────────────────────────────────────────────────────────────┐
│ Ajuste (falla web2 o web1, 3 hosts) │ Qué hacen los demás hosts                                         │
╞═════════════════════════════════════╪═══════════════════════════════════════════════════════════════════╡
│ Por defecto                         │ Solo se detiene web2. web1 y db1 ejecutan la siguiente tarea.     │
├─────────────────────────────────────┼───────────────────────────────────────────────────────────────────┤
│ any_errors_fatal: true              │ web2 falla y web1 y db1 se detienen antes de la siguiente tarea.  │
├─────────────────────────────────────┼───────────────────────────────────────────────────────────────────┤
│ max_fail_percentage: 50             │ Falló 1 de 3 hosts (33%), no supera 50: los demás continúan.      │
├─────────────────────────────────────┼───────────────────────────────────────────────────────────────────┤
│ max_fail_percentage: 30             │ 33% supera 30: los demás se detienen antes de la siguiente tarea. │
└─────────────────────────────────────┴───────────────────────────────────────────────────────────────────┘
```

Salida de ejemplo con `max_fail_percentage: 30` (fallo en `web1`):

```text
TASK [Fails on web1 only] ******************************************************
fatal: [web1]: FAILED! => {"changed": false, "msg": "web1 broke"}
skipping: [web2]
skipping: [db1]
NO MORE HOSTS LEFT *************************************************************
```

Con `max_fail_percentage: 50`, el mismo fallo dejó que `web2` y `db1` ejecutaran la siguiente tarea. Las actualizaciones progresivas de la siguiente parte combinan esto con `serial`, que hace que el porcentaje se aplique por lote.

En este laboratorio, un valor con plantilla como `any_errors_fatal: "{{ strict | bool }}"` detuvo el play incluso cuando la variable era falsa. Escribe un `true` o un `false` literal.

### Continúa cuando un host es inalcanzable

Un host que no se puede alcanzar no es lo mismo que una tarea fallida: se marca como `UNREACHABLE`. Este inventario tiene un host con un nombre que no se resuelve. Crea el archivo con `touch`:

```bash
touch ghost.ini
```

Pega este contenido:

```ini
[ghost]
nohost.invalid ansible_connection=ssh
```

Con el comportamiento predeterminado, el host sale del play:

```text
TASK [Try to reach it] *********************************************************
fatal: [nohost.invalid]: UNREACHABLE! => {"changed": false, "msg": "Failed to connect to the host via ssh: ssh: Could not resolve hostname nohost.invalid: Name or service not known", "unreachable": true}

PLAY RECAP *********************************************************************
nohost.invalid             : ok=0    changed=0    unreachable=1    failed=0    skipped=0    rescued=0    ignored=0
```

`ignore_unreachable: true` en el play (o en una tarea) deja que el host siga en el play. Crea el playbook con `touch`:

```bash
touch ignore_unreachable.yml
```

Pega este contenido:

```yaml
---
- name: ignore_unreachable
  hosts: ghost
  gather_facts: false
  ignore_unreachable: true
  tasks:
    - name: Try to reach it
      ansible.builtin.ping:

    - name: Still runs on the control node
      ansible.builtin.debug:
        msg: "continuing"
      delegate_to: localhost
```

Ejecútalo con el inventario `ghost.ini`:

```bash
ansible-playbook -i ghost.ini ignore_unreachable.yml
```

Salida de ejemplo:

```text
TASK [Try to reach it] *********************************************************
fatal: [nohost.invalid]: UNREACHABLE! => {"changed": false, "msg": "Failed to connect to the host via ssh: ssh: Could not resolve hostname nohost.invalid: Name or service not known", "unreachable": true}
...ignoring

TASK [Still runs on the control node] ******************************************
ok: [nohost.invalid -> localhost] => {
    "msg": "continuing"
}
```

Las tareas posteriores que realmente necesiten el host inalcanzable fallarán de la misma manera, así que úsalo solo cuando tengas tareas para otros lugares (aquí `delegate_to: localhost`) o cuando el host sea opcional.

### Cuidado con los dos puntos en un comando

Una causa frecuente de un play fallido no es un error en tiempo de ejecución sino un error de YAML. Un valor simple que contiene dos puntos seguidos de un espacio se lee como un mapa. Crea el archivo con `touch`:

```bash
touch colon_problem.yml
```

Pega este contenido:

```yaml
---
- name: Colon problem demo
  hosts: db
  gather_facts: false
  tasks:
    - name: Colon problem
      ansible.builtin.shell: echo "status: DEGRADED"
```

Ejecútalo con el inventario de la carpeta de trabajo:

```bash
ansible-playbook -i inventory.ini colon_problem.yml
```

Salida de ejemplo:

```text
ERROR! We were unable to read either as JSON nor YAML, these are the errors we got from each:
JSON: Expecting value: line 1 column 1 (char 0)

Syntax Error while loading YAML.
  mapping values are not allowed in this context

The offending line appears to be:
    - name: Colon problem
      ansible.builtin.shell: echo "status: DEGRADED"
                                         ^ here
```

Encierra el valor completo entre comillas, y usa el otro tipo de comilla en el interior:

```yaml
      ansible.builtin.shell: 'echo "status: DEGRADED"'
```

## Verificación

Ejecuta los tres resultados del block y compara las líneas del resumen con la tabla de arriba:

```bash
ansible-playbook -i inventory.ini block.yml

ansible-playbook -i inventory.ini block.yml -e dir=/etc

ansible-playbook -i inventory.ini default_fail.yml

echo "exit code: $?"
```

La primera ejecución termina con `rescued=1`, la segunda con `rescued=0`, y la última imprime `exit code: 2`.

## Advertencias

- **`ignore_errors` oculta problemas.** También oculta los errores tipográficos del comando. Prefiere `failed_when` con una condición precisa, o un `block` con un `rescue` que actúe sobre el fallo.
- **Revisa `rc` antes de confiar en `stdout`.** Un comando que falla con `ignore_errors` deja `rc` distinto de cero y `stdout` vacío. Evalúa `result is failed` o `result.rc` antes de usar su salida.
- **`changed_when: false` en los comandos de solo lectura.** Los módulos `command` y `shell` siempre informan `changed`. Sin la sobrescritura, el resumen afirma que la ejecución cambió cosas que solo leyó.
- **`rescue` no es un `try/except` general.** Reacciona a fallos de tareas. Un error de sintaxis de YAML o una variable no definida en una plantilla pueden detener el play antes de que empiece el block.
- **Un host `rescued` no es un host fallido.** El código de salida del play es `0` aunque algo haya salido mal. Si quieres que una ejecución fallida sea visible para un pipeline, termina la sección rescue con una tarea `ansible.builtin.fail`, como en el último ejemplo de arriba, o envía una notificación.
- **`always` también se ejecuta después de un fallo.** No pongas en `always` pasos que solo son válidos tras un éxito.
- **`any_errors_fatal` detiene el play, no el trabajo ya hecho.** Los hosts que terminaron tareas anteriores conservan sus cambios. Planifica una reversión si el cambio es de todo o nada.
- **`max_fail_percentage` cuenta por lote.** Con `serial`, el porcentaje se comprueba en cada lote, no en todo el inventario.
- **Handlers y fallos.** Un fallo descarta los handlers en cola salvo que se defina `force_handlers: true` (parte 10).
- **Escribe las palabras clave del play como literales.** Usa `any_errors_fatal: true`, no una expresión con plantilla.
- **Pon entre comillas los valores que contienen `: `.** Dos puntos y un espacio dentro de una cadena sin comillas se leen como una clave nueva.

## Referencias

Documentacion de Ansible:

- [Error handling in playbooks](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_error_handling.html)
- [Blocks](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_blocks.html)
- [Controlling playbook execution: strategies and more](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_strategies.html)
- [Return values" (`rc`, `stdout`, `failed`)](https://docs.ansible.com/ansible/latest/reference_appendices/common_return_values.html)
- [módulo `ansible.builtin.fail`](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/fail_module.html)

[Return to main page]({{site.baseurl}}/)
