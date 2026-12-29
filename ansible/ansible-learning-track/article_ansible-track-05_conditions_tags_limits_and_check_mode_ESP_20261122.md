---
layout: default
title: P5 - Condiciones, Tags, Límites, Modo
permalink: /conditions-tag-limits-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 5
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

## Condiciones, tags, límites y modo de verificación en Ansible

<!-- Sun 2026Nov22 14:02:42 PST  
Tags ......: ansible, when, conditionals, tags, limit, check-mode, diff, playbook, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (los ejemplos se ejecutaron con ansible-core 2.21)   -->

Cómo decidir qué tareas se ejecutan y en qué hosts: omite tareas con `when`, ejecuta partes de un playbook con tags, acota una ejecución con `--limit` y previsualiza los cambios de forma segura con `--check` y `--diff`. Esta es la parte 5 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 a 4 de esta ruta: 
  - [Tu primer playbook de Ansible](article_ansible-track-02_your_first_ansible_playbook_ESP_20261122.md)
  - [Fundamentos del inventario de Ansible: hosts, grupos, group_vars y host_vars](article_ansible-track-03_ansible_inventory_basics_ESP_20261122.md)
  - [Explicación de la precedencia de variables en Ansible](article_ansible-track-04_variable_precedence_explained_ESP_20261122.md)
- `ansible-core` 2.x instalado.
- Una carpeta de trabajo para esta parte, con su propio inventario. El inventario contiene dos hosts web y un host de base de datos, todos con `ansible_connection=local`. Crea la carpeta, entra en ella y crea `inventory.ini`:

```bash
mkdir conditions-demo

cd conditions-demo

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

Por lo general, un playbook no necesita ejecutar todas las tareas en todos los hosts cada vez. Ansible te da cuatro palancas, cada una con un funcionamiento en un nivel distinto:

```text
┌─────────────────┬────────────────────────────────────────────────────────────┬───────────────────────────────────────────┐
│ Palanca         │ Dónde la usas                                              │ Pregunta que responde                     │
╞═════════════════╪════════════════════════════════════════════════════════════╪═══════════════════════════════════════════╡
│ when            │ en una tarea                                               │ ¿Debe ejecutarse esta tarea en este host? │
├─────────────────┼────────────────────────────────────────────────────────────┼───────────────────────────────────────────┤
│ tags            │ en una tarea, --tags y --skip-tags en la línea de comandos │ ¿Qué tareas debe incluir esta ejecución?  │
├─────────────────┼────────────────────────────────────────────────────────────┼───────────────────────────────────────────┤
│ --limit         │ en la línea de comandos                                    │ ¿Qué hosts debe tocar esta ejecución?     │
├─────────────────┼────────────────────────────────────────────────────────────┼───────────────────────────────────────────┤
│ --check, --diff │ en la línea de comandos                                    │ ¿Qué cambiaría, sin cambiarlo?            │
└─────────────────┴────────────────────────────────────────────────────────────┴───────────────────────────────────────────┘
```

## Procedimiento

### El playbook de demostración

Crea `control.yml` con `touch` en la carpeta de trabajo:

```bash
touch control.yml
```

Pega este contenido. Tiene cinco tareas, cada una con una palanca distinta:

{% raw %}
```yaml
---
- name: Control which tasks run
  hosts: all
  gather_facts: false
  vars:
    env_name: dev
    enable_audit: true

  tasks:
    - name: Announce the host
      ansible.builtin.debug:
        msg: "Running on {{ inventory_hostname }} (env {{ env_name }})"
      tags: always

    - name: Web servers only
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} is a web server"
      when: "'web' in group_names"
      tags: web

    - name: Production only
      ansible.builtin.debug:
        msg: "Deploying to production"
      when: env_name == 'prod'
      tags: deploy

    - name: Audit, when enabled
      ansible.builtin.debug:
        msg: "Audit is enabled"
      when: enable_audit | bool
      tags: audit

    - name: Create a marker file
      ansible.builtin.file:
        path: "/tmp/ansible-control/{{ inventory_hostname }}.txt"
        state: touch
        mode: "0644"
      when: inventory_hostname != 'db1'
      tags: files
```
{% endraw %}

Crea la carpeta en la que escribe la última tarea:

```bash
mkdir -p /tmp/ansible-control
```

### Omite tareas con "when"

`when` es una condición escrita como una expresión Jinja, sin `{% raw %}{{ }}{% endraw %}`. Si es falsa para un host, la tarea se omite para ese host:

```bash
ansible-playbook -i inventory.ini control.yml
```

Salida de ejemplo (recortada):

```text
TASK [Web servers only] ********************************************************
ok: [web1] => {
    "msg": "web1 is a web server"
}
ok: [web2] => {
    "msg": "web2 is a web server"
}
skipping: [db1]

TASK [Production only] *********************************************************
skipping: [web1]
skipping: [web2]
skipping: [db1]
```

`group_names` es una variable integrada con los grupos a los que pertenece el host actual. `env_name == 'prod'` es falsa porque `env_name` vale `dev`, así que la tarea de producción se omitió en todos los hosts.

Cambia la variable en una ejecución y la misma tarea se ejecuta. Aquí `--limit db` también restringe la ejecución al host de base de datos (consulta más abajo):

```bash
ansible-playbook -i inventory.ini control.yml -e env_name=prod --limit db
```

Salida de ejemplo (la tarea que importa):

```text
TASK [Production only] *********************************************************
ok: [db1] => {
    "msg": "Deploying to production"
}
```

Formas de escribir una condición:

- Comparar:
  - `env_name == 'prod'`,
  - `cpu > 4`,
  - `inventory_hostname != 'db1'`.
- Combinar:
  - `a and b`,
  - `a or b`,
  - `not a`.
- Probar pertenencia: `'web' in group_names`.
- Probar existencia: `my_var is defined`.
- Booleanos desde la línea de comandos: `enable_audit | bool` (consulta las advertencias).

### Etiqueta tareas con tags y elígelas en tiempo de ejecución

Un **tag** es una etiqueta en una tarea. Lista las tareas y los tags sin ejecutar nada:

```bash
ansible-playbook -i inventory.ini control.yml --list-tasks

ansible-playbook -i inventory.ini control.yml --list-tags
```

Salida de ejemplo, un bloque por comando:

```text
playbook: control.yml

  play #1 (all): Control which tasks run	TAGS: []
    tasks:
      Announce the host	TAGS: [always]
      Web servers only	TAGS: [web]
      Production only	TAGS: [deploy]
      Audit, when enabled	TAGS: [audit]
      Create a marker file	TAGS: [files]
```

```text
playbook: control.yml

  play #1 (all): Control which tasks run	TAGS: []
      TASK TAGS: [always, audit, deploy, files, web]
```

Ejecuta solo las tareas con un tag determinado:

```bash
ansible-playbook -i inventory.ini control.yml --tags web
```

Salida de ejemplo (solo nombres de tareas):

```text
TASK [Announce the host] ***
TASK [Web servers only] ***
```

Solo se ejecutaron dos tareas. La tarea con el tag `always` se ejecuta aunque hayas pedido `web`. Usa `--tags a,b` para varios tags y `--skip-tags` para ejecutar todo excepto algunos tags:

```bash
ansible-playbook -i inventory.ini control.yml --skip-tags files
```

Salida de ejemplo (solo nombres de tareas):

```text
TASK [Announce the host] ***
TASK [Web servers only] ***
TASK [Production only] ***
TASK [Audit, when enabled] ***
```

La tarea `files` no se ejecutó.

### Acota la ejecución con --limit

`--limit` restringe una ejecución a un patrón de hosts, sin importar lo que diga el play en `hosts:`. Usa los mismos patrones que la parte 3:

```bash
ansible-playbook -i inventory.ini control.yml --limit web1,db1 --tags web
```

Salida de ejemplo (recortada):

```text
TASK [Web servers only] ********************************************************
skipping: [db1]
ok: [web1] => {
    "msg": "web1 is a web server"
}

PLAY RECAP *********************************************************************
db1                        : ok=1    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0   
web1                       : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   
```

Los hosts trabajan en paralelo, por lo que las líneas de hosts distintos pueden aparecer en un orden diferente de una ejecución a otra. Consulta qué hosts usaría una ejecución sin ejecutarla:

```bash
ansible-playbook -i inventory.ini control.yml --list-hosts
```

Salida de ejemplo:

```text
playbook: control.yml

  play #1 (all): Control which tasks run	TAGS: []
    pattern: ['all']
    hosts (3):
      web1
      db1
      web2
```

### Previsualiza los cambios con el modo de verificación

`--check` ejecuta el playbook sin cambiar nada e informa qué cambiaría. Agrega `--diff` para ver la diferencia:

```bash
ansible-playbook -i inventory.ini control.yml --check --diff --tags files --limit web1
```

Salida de ejemplo (recortada):

```text
TASK [Create a marker file] ****************************************************
--- before
+++ after
@@ -1,6 +1,6 @@
 {
-    "atime": 1795384608.792738,
-    "mtime": 1795384608.792738,
+    "atime": 1795384615.9433331,
+    "mtime": 1795384615.9433331,
     "path": "/tmp/ansible-control/web1.txt",
-    "state": "file"
+    "state": "touch"
 }
changed: [web1]
```

No se escribió nada. `changed` significa "cambiaría". Ejecuta el modo de verificación antes de cualquier ejecución real en máquinas que importen. Esta tarea siempre informa `changed`, porque `state: touch` actualiza la hora del archivo en cada ejecución. Esa es la excepción a la regla de idempotencia de la parte 2. Usa `state: file` o `state: directory` cuando solo quieras comprobar que un archivo existe.

### Combina las palancas

Las palancas funcionan en conjunto. Este comando ejecuta solo las tareas `deploy` y `audit`, solo en `db1`, y previsualiza en lugar de cambiar:

```bash
ansible-playbook -i inventory.ini control.yml --tags deploy,audit --limit db1 --check
```

Salida de ejemplo (solo nombres de tareas):

```text
TASK [Announce the host] ***
TASK [Production only] ***
TASK [Audit, when enabled] ***
```

## Verificación

Antes de una ejecución real en máquinas reales, lista lo que sucedería y luego previsualízalo:

```bash
ansible-playbook -i inventory.ini control.yml --limit web1 --list-tasks

ansible-playbook -i inventory.ini control.yml --limit web1 --check --diff
```

Revisa la lista de hosts, la lista de tareas y los conteos de `changed` y `skipped` en el resumen. Ejecútalo de verdad solo cuando coincidan con tu intención.

## Solución de problemas

### Se omitió una tarea y no sabes por qué

La salida dice `skipping`. Ejecuta con `-v` para ver qué condición fue falsa:

```text
skipping: [db1] => {"false_condition": "'web' in group_names"}
```

Imprime la variable que usa la condición con una tarea `debug` para ver su valor.

### Una cadena de la línea de comandos no se trata como booleano

`-e enable_audit=false` pasa el texto `false`, no un booleano. Con un `when: enable_audit` sin más, las versiones recientes de Ansible fallan con "Conditionals must have a boolean result". Usa `when: enable_audit | bool` o pasa JSON:

```bash
ansible-playbook -i inventory.ini control.yml -e '{"enable_audit": false}' --tags audit --limit db1
```

Salida de ejemplo (la tarea que importa):

```text
TASK [Audit, when enabled] *****************************************************
skipping: [db1]
```

### No se ejecutó ninguna tarea para mi tag

El nombre del tag está mal escrito o el tag está en otra tarea. Ejecuta `--list-tags` y compara. Un tag en un play se aplica a todas las tareas que contiene.

### No se tocó un host

Revisa primero `--limit`, luego la línea `hosts:` del play y después cualquier condición `when` que dependa del host.

## Advertencias

- `--check` es una predicción. Las tareas que ejecutan `command` o `shell` se omiten en el modo de verificación a menos que las diseñes de otra manera, y las tareas posteriores pueden depender de cambios anteriores que no ocurrieron.
- No ejecutes un playbook contra todos los hosts "solo para ver". Previsualiza con `--list-hosts` y usa `--limit`.
- Un tag llamado `always` se ejecuta a menos que lo omitas de forma explícita, y `never` se ejecuta solo cuando se pide. Úsalos con cuidado.
- Mantén las condiciones simples. Una cadena larga de `and` y `or` es difícil de depurar. Calcula una variable con nombre mediante `set_fact` y evalúa esa.
- `--tags` y `--limit` cambian lo que se ejecuta, no lo que significa el playbook. Un filtro de tags puede omitir una tarea de la que dependen otras, y entonces las tareas siguientes pueden fallar.

## Siguiente en esta ruta

- Ansible Vault: cómo mantener secretos en los playbooks
- Uso de extra vars en Ansible

## Referencias

Documentacion de Ansible:

- [Conditionals](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_conditionals.html)
- [Tags](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_tags.html)
- [Validating tasks: check mode and diff mode](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_checkmode.html)
- [Patterns: targeting hosts and groups](https://docs.ansible.com/ansible/latest/inventory_guide/intro_patterns.html)

[Return to main page]({{site.baseurl}}/)
