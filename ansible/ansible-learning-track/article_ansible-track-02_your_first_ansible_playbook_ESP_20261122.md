---
layout: default
title: P2 - Tu Primer Pplaybook
permalink: /first-ansible-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 2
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

## Tu primer playbook de Ansible

<!-- Tags ......: ansible, playbook, automation, yaml, beginner, howto, learning-track, ansible-track  
Aplica a ..: ansible-core 2.x (ejemplos ejecutados con ansible-core 2.21)   -->

Escribe, revisa y ejecuta un primer playbook de Ansible, y aprende a leer su salida. Al terminar sabrás qué es un play, una tarea y un módulo, por qué ejecutar un playbook dos veces es seguro y cómo encontrar tus errores. Esta es la parte 2 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- `ansible-core` 2.x instalado en tu máquina (el nodo de control). Compruébalo con `ansible --version`.
- Una terminal y un editor de texto.
- Sintaxis básica de YAML: indentación, listas (`- item`) y pares `key: value`.
- Nada más. Los ejemplos se ejecutan en tu propia máquina, por lo que no se necesitan servidores.

## Contexto

Ansible automatiza tareas en computadoras describiendo el **estado que deseas** en lugar de los pasos para llegar a él. Escribes la descripción en YAML. Ansible la compara con lo que existe y cambia solo lo que es diferente.

Un playbook es un archivo YAML con una lista de **plays**. Cada play elige algunos **hosts** y ejecuta en ellos una lista de **tareas**. Cada tarea llama a un **módulo**: un programa pequeño que hace un solo trabajo, como crear una carpeta o copiar un archivo.

```text
┌────────────┬───────────────────────────────────────────────┬──────────────────────┐
│ Término    │ Qué es                                        │ En este artículo     │
╞════════════╪═══════════════════════════════════════════════╪══════════════════════╡
│ Inventario │ La lista de hosts y grupos                    │ inventory.ini        │
├────────────┼───────────────────────────────────────────────┼──────────────────────┤
│ Playbook   │ Un archivo YAML con uno o más plays           │ hello.yml            │
├────────────┼───────────────────────────────────────────────┼──────────────────────┤
│ Play       │ Hosts más las tareas que se ejecutan en ellos │ My first playbook    │
├────────────┼───────────────────────────────────────────────┼──────────────────────┤
│ Tarea      │ Un paso, que llama a un módulo                │ Create a folder      │
├────────────┼───────────────────────────────────────────────┼──────────────────────┤
│ Módulo     │ Un programa pequeño que hace un solo trabajo  │ ansible.builtin.file │
└────────────┴───────────────────────────────────────────────┴──────────────────────┘
```

Ansible **no usa ningún agente** en la máquina administrada. Se conecta (normalmente por SSH), ejecuta el módulo y lo elimina de nuevo. En este artículo la "máquina administrada" es tu propia computadora, a la que se accede con una conexión local.

## Procedimiento

### Crea un inventario

Un inventario enumera las máquinas que Ansible puede administrar.

Crea una carpeta de trabajo.

```bash
mkdir ansible-first

cd ansible-first
```

Luego coloca en ella un inventario pequeño, llamado `inventory.ini`:

```ini
[local]
localhost ansible_connection=local
```

- `[local]` es el nombre de un **grupo**.
- `localhost` es un host de ese grupo.
- `ansible_connection=local` le indica a Ansible que ejecute los comandos directamente en lugar de usar SSH.

Pruébalo con el módulo `ping`. Es una prueba de conexión, no un ping de red:

```bash
ansible all -i inventory.ini -m ping
```

Salida de ejemplo:

```text
localhost | SUCCESS => {
    "ansible_facts": {
        "discovered_interpreter_python": "/usr/bin/python3"
    },
    "changed": false,
    "ping": "pong"
}
```

`SUCCESS` y `pong` significan que Ansible puede llegar al host y ejecutar Python allí. La ruta de Python es diferente en tu sistema.

### Escribe el playbook

Guarda esto en un archivo llamado `hello.yml`:

```yaml
---
- name: My first playbook
  hosts: localhost
  gather_facts: false

  tasks:
    - name: Say hello
      ansible.builtin.debug:
        msg: "Hello from Ansible"

    - name: Create a folder
      ansible.builtin.file:
        path: /tmp/ansible-demo
        state: directory
        mode: "0755"

    - name: Write a file
      ansible.builtin.copy:
        content: "managed by Ansible\n"
        dest: /tmp/ansible-demo/hello.txt
        mode: "0644"
```

Léelo desde arriba:

- `---` inicia el documento YAML.
- `- name: My first playbook` inicia un play. El nombre es solo una etiqueta para las personas.
- `hosts: localhost` indica en qué hosts del inventario se ejecuta este play.
- `gather_facts: false` omite la recopilación automática de información del sistema, que este play no necesita.
- Bajo `tasks:` cada `- name:` inicia una tarea. La línea que está debajo nombra el módulo y sus opciones.
- `debug` imprime un mensaje. `file` administra archivos y carpetas. `copy` escribe un archivo. Los tres pertenecen a `ansible.builtin`, el conjunto de módulos que se incluye con Ansible.

La línea `state: directory` es el **estado deseado**. No dices "ejecuta mkdir". Dices "esto debe ser un directorio".

### Revisa la sintaxis

```bash
ansible-playbook -i inventory.ini hello.yml --syntax-check
```

Salida de ejemplo:

```text
playbook: hello.yml
```

Si el YAML o la estructura del playbook es incorrecta, esto imprime un error en su lugar. No ejecuta nada.

### Obtén una vista previa de los cambios

El modo de verificación (`--check`) muestra qué cambiaría sin cambiarlo. Agrega `--diff` para ver el contenido:

```bash
ansible-playbook -i inventory.ini hello.yml --check --diff
```

Salida de ejemplo (abreviada):

```text
TASK [Create a folder] *********************************************************
--- before
+++ after
@@ -1,4 +1,4 @@
 {
     "path": "/tmp/ansible-demo",
-    "state": "absent"
+    "state": "directory"
 }

changed: [localhost]

TASK [Write a file] ************************************************************
--- before
+++ after: /tmp/ansible-demo/hello.txt
@@ -0,0 +1 @@
+managed by Ansible

changed: [localhost]
```

Las líneas que empiezan con `-` se eliminan y las líneas que empiezan con `+` se agregan. Todavía no se ha creado nada.

### Ejecútalo

```bash
ansible-playbook -i inventory.ini hello.yml
```

Salida de ejemplo:

```text
PLAY [My first playbook] *******************************************************

TASK [Say hello] ***************************************************************
ok: [localhost] => {
    "msg": "Hello from Ansible"
}

TASK [Create a folder] *********************************************************
changed: [localhost]

TASK [Write a file] ************************************************************
changed: [localhost]

PLAY RECAP *********************************************************************
localhost                  : ok=3    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   
```

Cómo leerla:

- Cada línea `TASK` muestra el nombre de una tarea y su resultado para cada host.
- `ok` significa que no hizo falta cambiar nada. `changed` significa que Ansible cambió algo.
- El `PLAY RECAP` del final cuenta los resultados por host. Mira primero `failed` y `unreachable`. Ambos deben ser `0`.

### Ejecútalo de nuevo

```bash
ansible-playbook -i inventory.ini hello.yml
```

Salida de ejemplo (la línea del resumen):

```text
localhost                  : ok=3    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   
```

Esta vez `changed=0`. La carpeta y el archivo ya coinciden con la descripción, así que Ansible no hizo nada. Esta propiedad se llama **idempotencia**: ejecutar el mismo playbook otra vez es seguro y da el mismo estado final. Es la razón principal para preferir los módulos a los comandos de shell sin procesar.

La misma idea en un diagrama:

```text
┌─────────────────────────────────────────┐
│ Estado deseado en hello.yml             │
│ archivo: /tmp/ansible-demo/hello.txt    │
│ texto: managed by Ansible               │
└────────────────────┬────────────────────┘
                     │ comparar
                     ▼
┌─────────────────────────────────────────┐
│ Ejecución 1: el archivo no existe       │
│ Ansible lo crea                         │
│ changed=1                               │
└────────────────────┬────────────────────┘
                     │ ejecutar de nuevo
                     ▼
┌─────────────────────────────────────────┐
│ Ejecución 2: el archivo ya coincide     │
│ Ansible no hace nada                    │
│ changed=0                               │
└────────────────────┬────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────┐
│ Estado final: el mismo archivo en ambas │
└─────────────────────────────────────────┘
```

Mira el resultado:

```bash
cat /tmp/ansible-demo/hello.txt
```

Salida de ejemplo:

```text
managed by Ansible
```

### Ve más detalle

Agrega `-v` para imprimir el resultado completo de cada tarea. Usa `-vv` o `-vvv` cuando necesites depurar conexiones:

```bash
ansible-playbook -i inventory.ini hello.yml -v
```

Salida de ejemplo (abreviada):

```text
TASK [Create a folder] *********************************************************
ok: [localhost] => {"changed": false, "mode": "0755", "path": "/tmp/ansible-demo", "size": 96, "state": "directory"}
```

La salida completa de una ejecución real tiene más campos, como el propietario y el grupo.

### Averigua qué hace un módulo

`ansible-doc` muestra la documentación de un módulo en tu terminal:

```bash
ansible-doc ansible.builtin.file
```

Presiona `q` para salir. La última parte de la página tiene ejemplos listos para copiar.

`ansible-doc` muestra la página a través de un **paginador**, un programa que muestra un texto largo una pantalla a la vez. El paginador predeterminado es `less`. Si `less` no está instalado en tu sistema, ves este error en lugar de la página:

```text
/bin/sh: 1: less: not found
```

Solución rápida: instala `less` y vuelve a ejecutar `ansible-doc`.

```bash
# Debian or Ubuntu
sudo apt install less

# RHEL, Fedora or Rocky
sudo dnf install less
```

Si no puedes instalar paquetes, asigna la variable `PAGER` a otro programa solo para un comando. `cat` no tiene pantallas: imprime la página completa de una vez.

```bash
PAGER=cat ansible-doc ansible.builtin.file
```

## Verificación

La ejecución de un playbook es correcta cuando el resumen muestra `failed=0` y `unreachable=0`, y una segunda ejecución muestra `changed=0`. Confirma tú mismo el estado final:

```bash
ls /tmp/ansible-demo
```

Salida de ejemplo:

```text
hello.txt
```

Elimina los archivos de demostración cuando termines quitando la carpeta `/tmp/ansible-demo`.

## Solución de problemas

### El YAML es incorrecto

Pon esto en un archivo llamado `bad_indent.yml`:

```yaml
---
- name: Broken playbook
  hosts: localhost
  tasks:
    - name: Say hello
    ansible.builtin.debug:
        msg: "Hello"
```

Ejecuta el playbook con:

```bash
ansible-playbook -i inventory.ini bad_indent.yml
```

Salida de ejemplo:

```text
[ERROR]: YAML parsing failed: Colons in unquoted values must be followed by a non-space character.
Origin: /home/jdoe/ansible-first/bad_indent.yml:6:26

4   tasks:
5     - name: Say hello
6     ansible.builtin.debug:
                           ^ column 26
```

El mensaje habla de dos puntos, pero el error real está encima de la flecha: `ansible.builtin.debug:` no está indentado bajo su `- name:`, por lo que YAML lo lee como una línea nueva y confusa. Aliníalo con `name:`. Los mensajes de error de Ansible suelen señalar la línea posterior al problema real, así que revisa las líneas inmediatamente anteriores.

### Una tarea falla

Pon esto en un archivo llamado `bad_task.yml`. Igual que en `hello.yml`, la tarea va bajo `tasks:` dentro de un play:

```yaml
---
- name: Broken task playbook
  hosts: localhost
  gather_facts: false

  tasks:
    - name: Run a command that fails
      ansible.builtin.command: ls /tmp/does-not-exist
```

Ejecuta el playbook con:

```bash
ansible-playbook -i inventory.ini bad_task.yml
```

Salida de ejemplo (abreviada):

```text
TASK [Run a command that fails] ************************************************
[ERROR]: Task failed: Module failed: The command exited with a non-zero return code.
...
fatal: [localhost]: FAILED! => {... "msg": "The command exited with a non-zero return code.", "rc": 2, ... "stderr": "ls: cannot access '/tmp/does-not-exist': No such file or directory", ...}

PLAY RECAP *********************************************************************
localhost                  : ok=0    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0   
```

Busca `FAILED!`, luego `msg`, `rc` (el código de salida) y `stderr`. Normalmente te dicen qué salió mal. El texto de `rc` y `stderr` viene de `ls`, por lo que puede variar un poco en otro sistema. La redacción del texto de `msg` y de las líneas `[ERROR]` depende de tu versión de `ansible-core`, así que la tuya puede leerse un poco distinta. El playbook se detiene en la primera tarea fallida de ese host. `ansible-playbook` termina con el código `2` cuando una tarea falló.

Una tarea sola no es un playbook. Si guardas solo las dos líneas de la tarea, sin el play y `tasks:` alrededor, Ansible lee `- name:` como el inicio de un play y se detiene antes de ejecutar nada, con `'ansible.builtin.command' is not a valid attribute for a Play`.

### No se analizó ningún inventario

```text
[WARNING]: No inventory was parsed, only implicit localhost is available
```

Ansible no encontró un inventario. Pásalo con `-i inventory.ini`, o define `inventory = inventory.ini` en un archivo `ansible.cfg` en la carpeta de tu proyecto. Es posible que Ansible no lea ese archivo: una variable de entorno `ANSIBLE_CONFIG` tiene prioridad sobre él, y Ansible ignora un `ansible.cfg` que esté en una carpeta donde todos pueden escribir, como `/tmp`. Ejecuta `ansible-config dump --only-changed` para ver qué archivo de configuración está en uso, y mantén tu proyecto en una carpeta de tu propiedad.

## Advertencias

- Ejecuta `--check` antes de cualquier cosa que cambie un servidor real. No todos los módulos admiten el modo de verificación, así que trátalo como una vista previa, no como una garantía.
- Prefiere los módulos (`file`, `copy`) a `command` o `shell`. Los módulos saben detectar que no hace falta cambiar nada. Una tarea `command` informa `changed` cada vez.
- Los nombres de las tareas aparecen en la salida. Escríbelos como descripciones breves del objetivo.
- Usa el nombre completo del módulo (`ansible.builtin.file`) para que no haya duda de qué módulo se ejecuta.
- Una tarea que cambia archivos puede sobrescribir ediciones locales. Conoce siempre la ruta de destino.

## Siguiente en esta ruta

- Fundamentos del inventario de Ansible: hosts, grupos, group_vars y host_vars
- Precedencia de variables de Ansible explicada
- Uso de extra vars en Ansible

## Referencias

Documentacion de Ansible:

- [Getting started with Ansible](https://docs.ansible.com/ansible/latest/getting_started/index.html)
- [Working with playbooks](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_intro.html)
- [ansible.builtin modules](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/index.html)

[Return to main page]({{site.baseurl}}/)
