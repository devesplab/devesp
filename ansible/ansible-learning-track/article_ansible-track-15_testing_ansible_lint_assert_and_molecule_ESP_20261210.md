---

layout: default
title: P15 - Pruebas del código
permalink: /ansiblelint-assert-molecule-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 15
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

## Pruebas del código de Ansible: ansible-lint, assert y Molecule

<!-- Thu 2026Dec10 19:35:27 PST  
Tags ......: ansible, testing, ansible-lint, yamllint, assert, molecule, idempotence, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (los playbooks se ejecutaron con ansible-core 2.16.3; ansible-lint 26.11 y Molecule 26.12 se ejecutaron en un entorno virtual que trajo ansible-core 2.21.7)   -->

Cómo ganar confianza en un playbook o en un rol antes de que toque servidores reales: comprobaciones estáticas con `yamllint` y `ansible-lint`, aserciones dentro del playbook con `ansible.builtin.assert`, y un ciclo de pruebas repetible con Molecule que aplica el rol, lo ejecuta una segunda vez para demostrar que es idempotente y verifica el resultado. Esta es la parte 15 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 a 14 de esta ruta, en particular:
  - [Roles y colecciones en Ansible](article_ansible-track-11_roles_and_collections_ESP_20261210.md) (el rol usado aquí es el rol `webapp` de esa parte)
  - [Depuración y solución de problemas de un playbook de Ansible](article_ansible-track-14_debugging_and_troubleshooting_a_playbook_ESP_20261210.md)
- Python 3 con el módulo `venv`, y HTTPS saliente hacia el índice de paquetes de Python.
- Una carpeta de trabajo para esta parte, con su propio inventario para el host de `[db]`. Crea la carpeta, entra en ella y crea `inventory.ini`:

```bash
mkdir testing-demo

cd testing-demo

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
- Saber si ya estás dentro de un entorno virtual de Python (venv). Verifica:

  ```bash
  python3 -c "import sys; print(sys.prefix != sys.base_prefix)"
  ```

  Salida de ejemplo:

  ```text
  True
  ```

  `True` significa que estás en un venv. `False` significa que estás usando el Python del sistema. Si no estás en un venv de Python, lee el artículo para habilitarlo. Consulta "Python Virtual Environments for Command-Line Tools".

Instala las herramientas en su propio entorno virtual, para que no perturben el Ansible que usas para ejecutar playbooks:

```bash
python3 -m venv ~/ansible-test-tools

source ~/ansible-test-tools/bin/activate

pip install ansible-lint yamllint molecule
```

Comprueba las versiones:

```bash
ansible-lint --version

yamllint --version

molecule --version
```

Salida de ejemplo (las versiones del laboratorio):

```text
ansible-lint 26.11.1 using ansible-core:2.21.7 ansible-compat:26.11.1 ruamel-yaml:0.19.1
yamllint 1.38.0
molecule 26.12.0 using python 3.12
    ansible:2.16.3
    default:26.12.0 from molecule
```

`pip install ansible-lint` instala su propio `ansible-core`. Es normal. Si una herramienta y tus playbooks necesitan versiones distintas de `ansible-core`, mantén las herramientas en este entorno virtual y ejecuta los playbooks desde el que usas en producción.

## Contexto

Probar código de infraestructura es distinto de probar código de aplicación: la "unidad" es un cambio en una máquina, y una máquina real es lenta y arriesgada de usar. La respuesta práctica es una escalera de comprobaciones, de las baratas y seguras a las más lentas y realistas. Sube tan alto como merezca el cambio:

```text
┌────────────────────────────────────────────────────────┐
│ 1. Comprobaciones estáticas                            │
│ yamllint, ansible-lint, --syntax-check                 │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ 2. Ejecución en seco                                   │
│ --check --diff en un host de prueba                    │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ 3. Ejecución real                                      │
│ converge: aplicar el rol a un host desechable          │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ 4. Segunda ejecución                                   │
│ idempotencia: nada debe cambiar                        │
└────────────────────────────┬───────────────────────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────┐
│ 5. Aserciones                                          │
│ verify: el host está realmente en el estado esperado   │
└────────────────────────────────────────────────────────┘
```

Qué hace cada herramienta:

```text
┌────────────────────────┬────────────────────────────────────────────────────────────────────────┬────────────────────────────────┐
│ Herramienta            │ Qué comprueba                                                          │ ¿Ejecuta tareas?               │
╞════════════════════════╪════════════════════════════════════════════════════════════════════════╪════════════════════════════════╡
│ yamllint               │ Estilo de YAML: sangría, espacios al final, valores truthy.            │ No                             │
├────────────────────────┼────────────────────────────────────────────────────────────────────────┼────────────────────────────────┤
│ ansible --syntax-check │ Si Ansible puede cargar el playbook.                                   │ No                             │
├────────────────────────┼────────────────────────────────────────────────────────────────────────┼────────────────────────────────┤
│ ansible-lint           │ Prácticas de Ansible: nombres, FQCN, idempotencia, permisos riesgosos. │ No                             │
├────────────────────────┼────────────────────────────────────────────────────────────────────────┼────────────────────────────────┤
│ --check --diff         │ Qué cambiaría una ejecución.                                           │ Parcialmente (no hace cambios) │
├────────────────────────┼────────────────────────────────────────────────────────────────────────┼────────────────────────────────┤
│ ansible.builtin.assert │ Condiciones que tú escribes, sobre datos reales.                       │ Sí                             │
├────────────────────────┼────────────────────────────────────────────────────────────────────────┼────────────────────────────────┤
│ Molecule               │ El ciclo completo: converge, idempotence, verify.                      │ Sí, en un host de prueba       │
└────────────────────────┴────────────────────────────────────────────────────────────────────────┴────────────────────────────────┘
```

## Procedimiento

### Revisa el estilo con yamllint

`yamllint` no sabe nada de Ansible, pero detecta errores de YAML que causan fallos reales. Crea `bad.yml` con `touch`, luego pega este playbook. Tiene varios problemas a propósito:

```bash
touch bad.yml
```

Pega este contenido:

```yaml
- hosts: db
  tasks:
    - shell: mkdir -p /tmp/t15-dir
    - name: copy a file
      copy:
        content: hello
        dest: /tmp/t15-dir/hello.txt
    - name: install curl
      ansible.builtin.package:
        name: curl
        state: latest
    - name: service
      ansible.builtin.debug:
        msg: "x"
      when: ansible_os_family == "Debian"  
      ignore_errors: yes
```

```bash
yamllint bad.yml
```

Salida de ejemplo:

```text
bad.yml
  1:1       warning  missing document start "---"  (document-start)
  15:42     error    trailing spaces  (trailing-spaces)
  16:22     warning  truthy value should be one of [false, true]  (truthy)
```

La línea 15 termina con dos espacios invisibles, y `yes` lo leen como booleano algunos analizadores de YAML y como palabra otros.

`yamllint` muestra `line:column`. En `15:42`, `15` es la línea y `42` es la posición del carácter en esa línea. La columna 42 es el primero de los dos espacios invisibles al final de la línea 15.

Para ver las líneas con su número, usa `cat -n`:

```bash
cat -n bad.yml
```

Salida de ejemplo:

```text
     1	- hosts: db
     2	  tasks:
     3	    - shell: mkdir -p /tmp/t15-dir
     4	    - name: copy a file
     5	      copy:
     6	        content: hello
     7	        dest: /tmp/t15-dir/hello.txt
     8	    - name: install curl
     9	      ansible.builtin.package:
    10	        name: curl
    11	        state: latest
    12	    - name: service
    13	      ansible.builtin.debug:
    14	        msg: "x"
    15	      when: ansible_os_family == "Debian"  
    16	      ignore_errors: yes
```

La columna 22 de la línea 16 es la `y` de `yes`, el valor truthy.

`cat -n` sirve para un archivo corto. En un archivo grande, su salida llena la terminal. Abre el archivo en VS Code, pulsa Ctrl+G, escribe el número de línea (15) y pulsa Enter. El cursor se mueve a esa línea y la barra de estado muestra la columna (por ejemplo `Ln 15, Col 42`).

Si usas vi o vim, pulsa `Esc` para asegurarte de estar en modo comando. Después escribe `:set nu` y pulsa Enter para mostrar los números de línea. Escribe `:15` y pulsa Enter para ir a la línea 15.

### Revisa las prácticas con ansible-lint

`ansible-lint` lee el playbook como lo hace Ansible, y aplica reglas sobre nombres, uso de módulos, idempotencia y seguridad:

```bash
ansible-lint bad.yml
```

Salida de ejemplo (recortada):

```text
WARNING  Listing 14 violation(s) that are fatal

# Rule Violation Summary

  1 command-instead-of-shell profile:basic tags:command-shell,idiom
  3 name profile:basic tags:idiom
  1 package-latest profile:basic tags:idempotency
  1 risky-file-permissions profile:basic tags:unpredictability
  1 ignore-errors profile:basic tags:unpredictability
  1 no-changed-when profile:basic tags:command-shell,idempotency
  2 fqcn profile:basic tags:formatting

Failed: 14 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'min'.
name[play]: All plays should be named.
bad.yml:1:3

command-instead-of-shell: Use shell only when shell functionality is required.
bad.yml:3 Task/Handler: shell mkdir -p /tmp/t15-dir

fqcn[action-core]: Use FQCN for builtin module actions (copy).
bad.yml:5:7 Use `ansible.builtin.copy` or `ansible.legacy.copy` instead.

risky-file-permissions: File permissions unset or incorrect.
bad.yml:4 Task/Handler: copy a file

package-latest: Package installs should not use latest.
bad.yml:8 Task/Handler: install curl
```

Cada hallazgo nombra una regla (`fqcn[action-core]`), un archivo y una línea, y qué cambiar. Las reglas que más aparecen:

```text
┌─────────────────────────────────────────┬────────────────────────────────────────────────────────────────────────────────────┐
│ Regla informada                         │ Qué cambiar                                                                        │
╞═════════════════════════════════════════╪════════════════════════════════════════════════════════════════════════════════════╡
│ name[play], name[missing], name[casing] │ Dale nombre a cada play y tarea, empezando con mayúscula.                          │
├─────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ fqcn[action-core]                       │ Escribe ansible.builtin.copy, no copy.                                             │
├─────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ command-instead-of-shell                │ Usa command salvo que necesites una tubería, redirección o expansión de variables. │
├─────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ no-changed-when                         │ Agrega changed_when a las tareas command y shell.                                  │
├─────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ risky-file-permissions                  │ Define mode en las tareas file, copy y template.                                   │
├─────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ package-latest                          │ Usa state: present; actualiza a propósito, no en cada ejecución.                   │
├─────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ ignore-errors                           │ Prefiere failed_when o una sección rescue.                                         │
├─────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────────────┤
│ yaml[trailing-spaces], yaml[truthy]     │ Quita los espacios al final; escribe true y false, no yes y no.                    │
└─────────────────────────────────────────┴────────────────────────────────────────────────────────────────────────────────────┘
```

Crea `good.yml` con `touch`, luego pega el playbook corregido:

```bash
touch good.yml
```

Pega este contenido:

```yaml
---
- name: Create a directory with a file
  hosts: db
  gather_facts: false
  tasks:
    - name: Create the directory
      ansible.builtin.file:
        path: /tmp/t15-dir
        state: directory
        mode: "0755"

    - name: Write the file
      ansible.builtin.copy:
        content: hello
        dest: /tmp/t15-dir/hello.txt
        mode: "0644"

    - name: Install curl
      ansible.builtin.package:
        name: curl
        state: present
      check_mode: true
      changed_when: false
```

```bash
ansible-lint good.yml
```

Salida de ejemplo:

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'production'.
```

El mensaje nombra el **perfil** más estricto que el archivo cumple. Los perfiles son niveles acumulativos de rigor:

```text
┌───────────────────────────────────────┬────────────────────────────────────────────────────────────────────────────┐
│ Perfil (cada uno incluye el anterior) │ Reglas que agrega                                                          │
╞═══════════════════════════════════════╪════════════════════════════════════════════════════════════════════════════╡
│ min                                   │ Ansible puede cargar el contenido.                                         │
├───────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ basic                                 │ Agrega problemas comunes de código y el estilo y formato estándar.         │
├───────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ moderate                              │ Agrega buenas prácticas para contenido legible y mantenible.               │
├───────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ safety                                │ Agrega evitar llamadas a módulos con resultados impredecibles o riesgosos. │
├───────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ shared                                │ Agrega las reglas para contenido publicado en Galaxy o en un hub privado.  │
├───────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ production                            │ Agrega los requisitos del contenido validado o certificado.                │
└───────────────────────────────────────┴────────────────────────────────────────────────────────────────────────────┘
```

El código de salida hace que lint sea utilizable en un pipeline: fue `2` para `bad.yml` y `0` para `good.yml`.

Para elegir un nivel y silenciar reglas que has decidido aceptar, pon un archivo `.ansible-lint` en la carpeta del proyecto:

```yaml
---
profile: moderate
skip_list:
  - yaml[truthy]
warn_list:
  - package-latest
```

`profile` es el nivel que el proyecto debe alcanzar, `skip_list` elimina reglas por completo (aquí, `yaml[truthy]` dejó de aparecer en el informe de `bad.yml`), y `warn_list` informa una regla sin hacer fallar. Para exceptuar una sola línea, agrega un comentario en ella. Crea el archivo con `touch`:

```bash
touch noqa.yml
```

Pega este contenido:

```yaml
---
- name: Allow one shell task with noqa
  hosts: db
  gather_facts: false
  tasks:
    - name: Scratch file
      ansible.builtin.shell: mkdir -p "$HOME/t15-q" && echo done > "$HOME/t15-q/x"  # noqa: no-changed-when
```

Ejecuta el lint y después el playbook:

```bash
ansible-lint noqa.yml

ansible-playbook -i inventory.ini noqa.yml
```

Salida de ejemplo:

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'moderate' was required, but 'production' profile passed.
```

Salida de ejemplo:

```text
PLAY [Allow one shell task with noqa] ******************************************

TASK [Scratch file] ************************************************************
...
changed: [db1]

PLAY RECAP *********************************************************************
db1                        : ok=1    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Sin el comentario, `ansible-lint` falla con `no-changed-when`.

`ansible-lint --fix` repara lo que puede. Sobre una copia de `bad.yml`, cambió `shell` por `command`, puso en mayúscula los nombres de las tareas, reemplazó `yes` por `true` y quitó los espacios al final:

```bash
cp bad.yml bad_fix.yml

ansible-lint --fix bad_fix.yml
```

Salida de ejemplo (la parte del archivo que cambió):

```text
- hosts: db
  tasks:
    - ansible.builtin.command: mkdir -p /tmp/t15-dir
    - name: Copy a file
      copy:
        ...
    - name: Install curl
      ...
      ignore_errors: true
```

Ejecuta la copia corregida. La tarea `Install curl` usa `apt`, que necesita privilegios de root. Sin ellos, la tarea falla:

```bash
ansible-playbook -i inventory.ini bad_fix.yml
```

Salida de ejemplo (sin root, la tarea de instalación falla):

```text
TASK [Install curl] ********************************************************************************************************************************
[ERROR]: Task failed: Module failed: '/usr/bin/apt-get ... install 'curl=8.5.0-2ubuntu10.17'' failed: E: Could not open lock file /var/lib/dpkg/lock-frontend - open (13: Permission denied)
E: Unable to acquire the dpkg frontend lock (/var/lib/dpkg/lock-frontend), are you root?
...
PLAY RECAP ******************************************************************************************************************************************
db1                        : ok=3    changed=2    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

Agrega `--become` para ejecutar las tareas con `sudo`:

```bash
ansible-playbook -i inventory.ini --become bad_fix.yml
```

Esta tarea instala `curl` en el host. Ejecútala solo en el host de laboratorio.

Si ves `[DEPRECATION WARNING]: INJECT_FACTS_AS_VARS ...` (ansible-core 2.21), la causa es `ansible_os_family` en una condición `when:`. En la tarea `Service` de `bad_fix.yml`, cambia la línea 16 a `when: ansible_facts["os_family"] == "Debian"`. Esta forma lee los hechos recopilados directamente, así que no depende de la inyección de hechos que Ansible eliminará en 2.24. Ocultar el aviso con `ANSIBLE_DEPRECATION_WARNINGS=False` no cambia el código.

Después de `--fix` quedan algunos hallazgos (el play y la tarea sin nombre, el nombre corto del módulo `copy`, el `mode` ausente, `latest`). Revisa la diferencia antes de confirmar los cambios, y nunca ejecutes `--fix` sobre archivos que no puedas recuperar.

### Comprueba resultados dentro del playbook con assert

Lint comprueba cómo escribiste el código. `ansible.builtin.assert` comprueba qué hizo el código, con condiciones que escribes tú, sobre datos reales del host. Crea el archivo con `touch`:

```bash
touch assert.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Check the result of a change with assert
  hosts: db
  gather_facts: false
  vars:
    app_port: 8080
  tasks:
    - name: Create a config file
      ansible.builtin.copy:
        content: "port={{ app_port }}\n"
        dest: /tmp/t15-app.conf
        mode: "0644"

    - name: Read it back
      ansible.builtin.command: cat /tmp/t15-app.conf
      register: conf
      changed_when: false

    - name: Check the content
      ansible.builtin.assert:
        that:
          - "'port=8080' in conf.stdout"
          - conf.rc == 0
        success_msg: "config content is correct"
        fail_msg: "config content is wrong: {{ conf.stdout }}"

    - name: Check a condition that is false
      ansible.builtin.assert:
        that:
          - app_port | int > 9000
        fail_msg: "port must be above 9000, got {{ app_port }}"
        quiet: true
```
{% endraw %}

```bash
ansible-playbook -i inventory.ini assert.yml
```

Salida de ejemplo:

```text
TASK [Check the content] *******************************************************
ok: [db1] => {
    "changed": false,
    "msg": "config content is correct"
}

TASK [Check a condition that is false] *****************************************
fatal: [db1]: FAILED! => {"assertion": "app_port | int > 9000", "changed": false, "evaluated_to": false, "msg": "port must be above 9000, got 8080"}

PLAY RECAP *********************************************************************
db1                        : ok=3    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

`that` toma una lista de condiciones, y todas deben ser verdaderas. `success_msg` y `fail_msg` hacen legible el resultado. `quiet: true` evita que una aserción que pasa imprima cada condición. Una aserción fallida es un fallo de tarea corriente: detiene el host, fija el código de salida `2` y puede capturarse con `rescue`. Usa aserciones en dos lugares: al inicio de un play para comprobar entradas (una variable obligatoria, un sistema operativo compatible) y al final de un rol para comprobar el resultado.

### Ejecuta un ciclo de pruebas completo con Molecule

Molecule automatiza la secuencia "aplicar, aplicar otra vez, verificar" para un rol. Se organiza en **escenarios**, carpetas dentro del rol. Crea aquí el rol `webapp`. Tiene un archivo de tareas con tres tareas. Crea las carpetas y el archivo:

```bash
mkdir -p webapp/tasks

touch webapp/tasks/main.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Create the application directory
  ansible.builtin.file:
    path: "{{ webapp_dir }}"
    state: directory
    mode: "0755"

- name: Install the static banner
  ansible.builtin.copy:
    content: "Welcome to the shop\n"
    dest: "{{ webapp_dir }}/banner.txt"
    mode: "0644"

- name: Render the configuration
  ansible.builtin.copy:
    content: "port = 8080\nfeatures = search,cart\n"
    dest: "{{ webapp_dir }}/shop.conf"
    mode: "0644"
```
{% endraw %}

Ahora crea un escenario dentro del rol:


```bash
cd webapp

molecule init scenario default

find molecule | sort
```

Salida de ejemplo (los archivos generados):

```text
molecule
molecule/default
molecule/default/converge.yml
molecule/default/create.yml
molecule/default/destroy.yml
molecule/default/molecule.yml
molecule/default/verify.yml
```

Los archivos generados son plantillas con notas sobre qué implementar. En proyectos reales, `create.yml` y `destroy.yml` inician y eliminan una máquina de prueba (un contenedor o una máquina virtual, mediante un driver). Para mantener simple este laboratorio, la "máquina de prueba" es el host local y `create` y `destroy` no hacen nada, así que la secuencia se reduce a los cuatro pasos que importan:

```text
┌──────────────────┬─────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Paso             │ Qué hace Molecule                                                                               │
╞══════════════════╪═════════════════════════════════════════════════════════════════════════════════════════════════╡
│ syntax           │ Ejecuta --syntax-check sobre el playbook converge.                                              │
├──────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ converge         │ Aplica el rol bajo prueba al host.                                                              │
├──────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ idempotence      │ Ejecuta converge otra vez y falla si alguna tarea informa changed.                              │
├──────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ verify           │ Ejecuta tus aserciones contra el host.                                                          │
├──────────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ create / destroy │ Crean y eliminan el host de prueba. Se usan con un driver; no hacen falta en un host existente. │
└──────────────────┴─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

`molecule/default/inventory.yml` declara el host que el escenario prueba. Su nombre, `instance`, es el nombre que usan los playbooks generados por Molecule:

Crea el archivo con `touch`, porque `molecule init` no lo genera:

```bash
touch molecule/default/inventory.yml
```

Pega este contenido:

```yaml
---
all:
  hosts:
    instance:
      ansible_connection: local
```

`molecule/default/molecule.yml` dirige a Molecule a ese inventario, permite que los playbooks encuentren el rol a través de su carpeta superior, y enumera los pasos. Reemplaza el contenido del archivo generado por este:

```yaml
---
ansible:
  env:
    ANSIBLE_ROLES_PATH: ${MOLECULE_PROJECT_DIRECTORY}/..
  executor:
    args:
      ansible_playbook:
        - --inventory=inventory.yml
scenario:
  name: default
  test_sequence:
    - syntax
    - converge
    - idempotence
    - verify
```

`molecule/default/converge.yml` aplica el rol bajo prueba. Reemplaza el contenido del archivo generado por este:

{% raw %}
```yaml
---
- name: Converge
  hosts: instance
  gather_facts: false
  tasks:
    - name: Apply the role under test
      ansible.builtin.include_role:
        name: webapp
      vars:
        webapp_dir: "{{ lookup('env', 'HOME') }}/t15-mol-out"
```
{% endraw %}

`molecule/default/verify.yml` establece lo que debe ser verdad después, usando `assert`. Reemplaza el contenido del archivo generado por este:

{% raw %}
```yaml
---
- name: Verify
  hosts: instance
  gather_facts: false
  tasks:
    - name: Read the rendered configuration
      ansible.builtin.slurp:
        src: "{{ lookup('env', 'HOME') }}/t15-mol-out/shop.conf"
      register: conf

    - name: Check its content
      ansible.builtin.assert:
        that:
          - "'port = 8080' in (conf.content | b64decode)"
          - "'features = search,cart' in (conf.content | b64decode)"
        success_msg: "configuration is as expected"
```
{% endraw %}

{: .warning }
> Molecule ejecuta las mismas tareas que `ansible-playbook`. Cambia cada host de su inventario y no comprueba si un host es seguro para cambiarlo. Para probar, debes ejecutar un escenario solo en un sistema de prueba que puedas reconstruir: una VM de laboratorio, un contenedor o esta máquina de laboratorio con rutas que puedas borrar. Nunca apuntes `inventory.yml` a producción ni a un host con datos que necesites. En este artículo el host es `instance` en tu máquina local, y el rol solo escribe en `$HOME/t15-mol-out`.

Ejecuta toda la secuencia:

```bash
molecule test
```

Salida de ejemplo (recortada a las líneas de paso y a los resúmenes):

```text
INFO     [default > discovery] scenario test matrix: syntax, converge, idempotence, verify
INFO     [default > syntax] Executed: Successful
INFO     [default > converge] Executing

TASK [webapp : Create the application directory] *******************************
changed: [instance]

TASK [webapp : Install the static banner] **************************************
changed: [instance]

TASK [webapp : Render the configuration] ***************************************
changed: [instance]
instance                   : ok=3    changed=3    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0

INFO     [default > converge] Executed: Successful
INFO     [default > idempotence] Executing
instance                   : ok=3    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
INFO     [default > idempotence] Executed: Successful
INFO     [default > verify] Executing
ok: [instance] => {
    "changed": false,
    "msg": "configuration is as expected"
}
INFO     [default > verify] Executed: Successful

SCENARIO RECAP
default                   : actions=4  successful=4  disabled=0  skipped=0  missing=0  failed=0
```

La segunda ejecución (`idempotence`) muestra `changed=0`: el rol no hizo nada la segunda vez, lo que demuestra que describe un estado. Ahora rompe cada red de seguridad a propósito. Primero, espera un puerto incorrecto en `verify.yml`:

```bash
molecule verify
```

Salida de ejemplo:

```text
fatal: [instance]: FAILED! => {
    "assertion": "'port = 9000' in (conf.content | b64decode)",
    "changed": false,
    "evaluated_to": false,
    "msg": "Assertion failed"
}
ERROR    [default > verify] Executed: Failed
```

Segundo, agrega al final de `webapp/tasks/main.yml` una tarea que no es idempotente, un `command` que hace `touch` a un archivo sin `creates` ni `changed_when`:

{% raw %}
```yaml
- name: Stamp the time
  ansible.builtin.command: touch {{ webapp_dir }}/stamp
```
{% endraw %}

El archivo se crea en `{% raw %}{{ webapp_dir }}{% endraw %}`, no en una ruta fija de `/tmp`. Una ruta que pertenece a otro usuario falla con `Permission denied`.

Ejecuta `molecule test` desde la carpeta `webapp`. Ahora Molecule falla en el paso de idempotencia:

```bash
molecule test
```

Salida de ejemplo de `molecule test`:

```text
TASK [webapp : Stamp the time] *************************************************
changed: [instance]

PLAY RECAP *********************************************************************
instance                   : ok=5    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0

CRITICAL Idempotence test failed because of the following tasks:
*  => webapp : Stamp the time
ERROR    default ➜ idempotence: Executed: Failed
```

Molecule nombra la tarea que cambió en la segunda ejecución. Esa es la causa habitual: una tarea `command` o `shell` sin `changed_when`, `creates` o `removes`.

Dos detalles costaron tiempo en el laboratorio. La ruta de `--inventory` en `molecule.yml` es relativa a la carpeta del escenario, así que es `inventory.yml`, no `molecule/default/inventory.yml`. Con la ruta equivocada, Molecule imprimió `Unable to parse ... as an inventory source` y `skipping: no hosts matched` en cada play, y aun así terminó con `successful=4`. Una prueba que no coincide con ningún host no demuestra nada.

## Verificación

Comprueba que tus propias herramientas funcionan, y que fallan cuando deben:

```bash
yamllint bad.yml

ansible-lint bad.yml

ansible-lint good.yml

ansible-playbook -i inventory.ini assert.yml

cd webapp; molecule test
```

`bad.yml` debe fallar en ambos linters, `good.yml` debe pasar, `assert.yml` debe fallar en su última tarea con `port must be above 9000, got 8080`, y `molecule test` debe terminar con `failed=0` y mostrar `changed=0` en el paso de idempotencia.

## Advertencias

- **Lint no es una prueba de comportamiento.** Un playbook puede pasar todas las reglas y aun así hacer lo incorrecto. Lint, las aserciones y una ejecución de prueba responden preguntas distintas.
- **`--fix` edita archivos.** Ejecútalo sobre una copia de trabajo limpia y lee los cambios. No lo arregla todo, como se mostró arriba.
- **Fija las versiones de las herramientas de prueba.** Las versiones nuevas agregan reglas, y un pipeline que estaba en verde puede ponerse en rojo sin cambios en tu código. Pon las versiones en un `requirements.txt` del entorno virtual.
- **No omitas reglas solo para que lint pase.** `skip_list` y `# noqa` son para reglas que has decidido aceptar, con el motivo en un comentario. No los uses para silenciar hallazgos que no has leído.
- **`assert` no es para secretos.** Una aserción fallida imprime sus condiciones y valores. Usa `quiet: true` y un `fail_msg` que no incluya el secreto.
- **Molecule necesita un host que pueda destruir.** En este laboratorio la "instancia" es la máquina local, lo cual es seguro solo porque el rol escribe en una carpeta temporal. Usa un contenedor o una máquina virtual para todo lo que instale paquetes o cambie servicios.
- **Comprueba que Molecule coincidió con un host.** Un escenario que no se aplica a ningún host igualmente informa éxito. Lee la salida de converge en busca de líneas de tareas.
- **El formato de configuración de Molecule cambia entre versiones mayores.** Los archivos de arriba pertenecen a Molecule 26.x. Las versiones antiguas usan las claves `driver:`, `platforms:` y `provisioner:`. Lee el `molecule.yml` que genera `molecule init scenario` en tu versión.
- **La idempotencia es la prueba barata de mayor valor.** Si añades una sola comprobación a un rol, que sea la segunda ejecución con `changed=0`.
- **Lint y Molecule usan su propio `ansible-core`.** El comportamiento puede diferir de la versión que ejecuta tus playbooks en producción. Prueba con la versión que despliegas.

## Referencias

Documentacion de Ansible:

- [módulo `ansible.builtin.assert`](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/assert_module.html)
- [Lint](https://docs.ansible.com/projects/lint/)
- [Lint, reglas](https://docs.ansible.com/projects/lint/rules/)

Documentacion de Molecule:

- [Molecule](https://docs.ansible.com/projects/molecule/)

[Return to main page]({{site.baseurl}}/)
