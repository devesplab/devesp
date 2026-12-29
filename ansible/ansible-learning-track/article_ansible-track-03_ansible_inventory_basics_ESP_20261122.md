---
layout: default
title: P3 - Fundamentos del inventario
permalink: /inventory-ansible/
parent: Ruta De Apredizaje Ansible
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

## Fundamentos del inventario de Ansible: hosts, grupos, group_vars y host_vars

<!-- Tags ......: ansible, inventory, hosts, groups, group_vars, host_vars, variables, beginner, howto, learning-track, ansible-track  
Aplica a :  ansible-core 2.x (ejemplos ejecutados con ansible-core 2.21)   -->

Cómo un inventario de Ansible enumera las máquinas que administras, cómo organizarlas en grupos, cómo asociar variables a grupos y hosts, y cómo seleccionar los hosts sobre los que actúa un comando. Esta es la parte 3 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- La parte 2 de esta ruta, [Tu primer playbook de Ansible](article_ansible-track-02_your_first_ansible_playbook_ESP_20261122.md)
- `ansible-core` 2.x instalado.
- Una carpeta de trabajo de tu propiedad. Los ejemplos usan `ansible-inventory-demo`.

## Contexto

El **inventario** responde a la pregunta "¿qué máquinas puede administrar Ansible y cómo están agrupadas?". Luego, un play elige hosts con `hosts:`, indicando un host, un grupo o un patrón.

Tres ideas hacen útil a un inventario:

- Los **hosts** son las máquinas.
- Los **grupos** reúnen hosts por propósito (`web`, `db`) o por ubicación (`east`, `prod`). Un host puede estar en muchos grupos, y un grupo puede contener otros grupos.
- Las **variables** se pueden asociar a un host o a un grupo, de modo que el mismo playbook se comporte de forma distinta en máquinas distintas.

Ansible también crea dos grupos por ti: `all` (todos los hosts) y `ungrouped` (los hosts que no pertenecen a ningún otro grupo).

## Procedimiento

### Crea la carpeta de trabajo

Crea una carpeta para los ejemplos y entra en ella. Todos los comandos de este artículo se ejecutan desde esta carpeta, porque las rutas de `-i` y del playbook son relativas a ella:

```bash
mkdir ansible-inventory-demo

cd ansible-inventory-demo
```

### Escribe un inventario INI

Crea el archivo con `touch`. Genera un `inventory.ini` vacío:

```bash
touch inventory.ini
```

Abre `inventory.ini` en tu editor y pega este contenido. Define dos servidores web y un servidor de base de datos, y luego un grupo `prod` formado por los otros dos grupos:

```ini
[web]
web1 ansible_connection=local
web2 ansible_connection=local

[db]
db1 ansible_connection=local

[prod:children]
web
db
```

- Una línea entre corchetes inicia un grupo.
- Cada línea debajo es un host. Las palabras después del nombre del host establecen variables para ese host.
- `[prod:children]` significa "los miembros de este grupo son otros grupos".
- `ansible_connection=local` hace que estos hosts de demostración se ejecuten en tu propia máquina. Para servidores reales, omítelo y Ansible usará SSH para llegar al nombre o a la dirección que indiques.

{: .highlight }
>La organizacion del inventario es completamente de acuerdo a tu juicio.
>Las secciones tales como "web" o "db" son ejemplos que indican el tipo de servidor en el grupo.

### Observa la estructura

`ansible-inventory --graph` dibuja los grupos como un árbol:

```bash
ansible-inventory -i inventory.ini --graph
```

Salida de ejemplo:

```text
@all:
  |--@ungrouped:
  |--@prod:
  |  |--@web:
  |  |  |--web1
  |  |  |--web2
  |  |--@db:
  |  |  |--db1
```

Los grupos empiezan con `@`. `web1`, `web2` y `db1` pertenecen a `prod` a través de sus propios grupos.

### Escribe el mismo inventario en YAML

YAML es más fácil de ampliar a medida que crece el inventario. Crea el archivo con `touch`:

```bash
touch inventory.yml
```

Abre `inventory.yml` en tu editor y pega este contenido:

```yaml
all:
  children:
    web:
      hosts:
        web1:
          ansible_connection: local
        web2:
          ansible_connection: local
    db:
      hosts:
        db1:
          ansible_connection: local
    prod:
      children:
        web:
        db:
```

Ambos archivos describen las mismas máquinas. Usa `-i inventory.yml` para cambiar de uno a otro.

### Selecciona hosts con patrones

Los patrones eligen hosts para un comando o un play. `--list-hosts` muestra quiénes se verían afectados, sin conectarse a nadie:

```bash
ansible web -i inventory.ini --list-hosts

ansible 'prod:!web' -i inventory.ini --list-hosts

ansible 'web:&prod' -i inventory.ini --list-hosts
```

Salida de ejemplo, un bloque por comando:

```text
  hosts (2):
    web1
    web2

  hosts (1):
    db1

  hosts (2):
    web1
    web2
```

Los patrones usados arriba:

```text
┌───────────┬──────────────────────────────────┬──────────────────────────────────┐
│ Patrón    │ Significado                      │ Coincidencias en este inventario │
╞═══════════╪══════════════════════════════════╪══════════════════════════════════╡
│ all       │ todos los hosts                  │ web1, web2, db1                  │
├───────────┼──────────────────────────────────┼──────────────────────────────────┤
│ web       │ un grupo                         │ web1, web2                       │
├───────────┼──────────────────────────────────┼──────────────────────────────────┤
│ web:db    │ cualquiera de los grupos (unión) │ web1, web2, db1                  │
├───────────┼──────────────────────────────────┼──────────────────────────────────┤
│ prod:!web │ en prod pero no en web           │ db1                              │
├───────────┼──────────────────────────────────┼──────────────────────────────────┤
│ web:&prod │ en web y en prod a la vez        │ web1, web2                       │
├───────────┼──────────────────────────────────┼──────────────────────────────────┤
│ web*      │ comodín sobre el nombre          │ web1, web2                       │
└───────────┴──────────────────────────────────┴──────────────────────────────────┘
```

Entrecomilla los patrones que contengan `!`, `&` o `*`, para que el shell no los interprete.

### Asocia variables a grupos y hosts

Las variables van en archivos YAML junto al inventario, en dos carpetas:

- `group_vars/<group>.yml` se aplica a todos los hosts de ese grupo.
- `host_vars/<host>.yml` se aplica a un solo host.

Crea las dos carpetas:

```bash
mkdir group_vars host_vars
```

Crea los tres archivos con `touch`:

```bash
touch group_vars/all.yml group_vars/web.yml host_vars/web1.yml
```

La estructura:

```text
ansible-inventory-demo/
├── inventory.ini
├── group_vars/
│   ├── all.yml
│   └── web.yml
└── host_vars/
    └── web1.yml
```

Abre cada archivo en tu editor y pega su contenido:

```yaml
# group_vars/all.yml
owner: jdoe
http_port: 80
```

```yaml
# group_vars/web.yml
http_port: 8080
```

```yaml
# host_vars/web1.yml
http_port: 9090
```

`group_vars/all.yml` se aplica a todos los hosts. `web.yml` es más específico, por lo que sobrescribe a `all.yml` para los hosts web. `web1.yml` es el más específico, por lo que sobrescribe al grupo web solo para `web1`.

### Comprueba el resultado para cada host

`ansible-inventory --host` imprime todas las variables con las que termina un host:

```bash
ansible-inventory -i inventory.ini --host web1

ansible-inventory -i inventory.ini --host web2

ansible-inventory -i inventory.ini --host db1
```

Salida de ejemplo, un bloque por comando:

```text
{
    "ansible_connection": "local",
    "http_port": 9090,
    "owner": "jdoe"
}
{
    "ansible_connection": "local",
    "http_port": 8080,
    "owner": "jdoe"
}
{
    "ansible_connection": "local",
    "http_port": 80,
    "owner": "jdoe"
}
```

La misma variable, tres valores: `9090` para `web1` (archivo del host), `8080` para `web2` (archivo del grupo web) y `80` para `db1` (el archivo `all`).

### Usa las variables en un playbook

Crea el archivo con `touch`:

```bash
touch show.yml
```

Abre `show.yml` en tu editor y pega este contenido:

{% raw %}
```yaml
---
- name: Show host variables
  hosts: all
  gather_facts: false
  tasks:
    - name: Show port and owner
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }}: port={{ http_port }}, owner={{ owner }}"
```
{% endraw %}

`inventory_hostname` es una variable integrada que contiene el nombre del host en el que se ejecuta la tarea. Ejecútalo:

```bash
ansible-playbook -i inventory.ini show.yml
```

Salida de ejemplo (abreviada):

```text
TASK [Show port and owner] *****************************************************
ok: [web1] => {
    "msg": "web1: port=9090, owner=jdoe"
}
ok: [web2] => {
    "msg": "web2: port=8080, owner=jdoe"
}
ok: [db1] => {
    "msg": "db1: port=80, owner=jdoe"
}
```

### Ejecuta sobre una parte del inventario

`--limit` restringe la ejecución de un playbook a un patrón, sin importar lo que el play indique en `hosts:`:

```bash
ansible-playbook -i inventory.ini show.yml --limit web
```

Salida de ejemplo (abreviada):

```text
ok: [web1] => {
    "msg": "web1: port=9090, owner=jdoe"
}
ok: [web2] => {
    "msg": "web2: port=8080, owner=jdoe"
}
```

## Verificación

Comprueba siempre el inventario antes de ejecutar un playbook contra máquinas reales:

```bash
ansible-inventory -i inventory.ini --graph

ansible all -i inventory.ini --list-hosts
```

Salida de ejemplo del segundo comando:

```text
  hosts (3):
    web1
    web2
    db1
```

Para una prueba de conexión en hosts reales, ejecuta `ansible all -i inventory.ini -m ping`. Cada host debería responder `pong`.

## Solución de problemas

### Ningún host coincide

```bash
ansible nothing -i inventory.ini --list-hosts
```

Salida de ejemplo:

```text
[WARNING]: Could not match supplied host pattern, ignoring: nothing
[WARNING]: No hosts matched, nothing to do
  hosts (0):
```

El nombre del grupo o del host está mal escrito, o el archivo de inventario no es el que querías. Ejecuta `ansible-inventory --graph` y compara los nombres.

### Una variable tiene un valor inesperado

Ejecuta `ansible-inventory --host <name>` y revisa el valor. Si no es el que esperas, un archivo más específico (host sobre grupo, grupo sobre `all`) lo está sobrescribiendo. La parte 4, "Ansible Variable Precedence Explained", enumera el orden completo.

### Se ignoran los group_vars

Las carpetas `group_vars` y `host_vars` se buscan junto al archivo de inventario o junto al playbook. Comprueba que el nombre de la carpeta sea exacto, que el archivo se llame como el grupo o el host (`web.yml`, no `webservers.yml`) y que el archivo sea YAML válido.

## Advertencias

- Un host incluido en dos grupos recibe variables de ambos. Si la misma variable se define en los dos, no es evidente cuál prevalece. Evita esa situación, o establece una prioridad con cuidado.
- El grupo `all` se aplica a todo, incluidos los hosts que agregues más adelante. Resérvalo para los valores predeterminados verdaderos.
- No pongas contraseñas ni tokens en un inventario en texto plano ni en `group_vars`. Cífralos con Ansible Vault (parte 6 de esta ruta).
- Los nombres de host deben ser únicos. `--limit` y los patrones coinciden con nombres, no con direcciones.
- Un patrón mal escrito puede coincidir con menos o con más hosts de los que querías. Usa primero `--list-hosts`.

## Siguiente en esta ruta

- Explicación de la precedencia de variables en Ansible
- Uso de extra vars en Ansible

## Referencias

Documentacion de Ansible:

- [How to build your inventory](https://docs.ansible.com/ansible/latest/inventory_guide/intro_inventory.html)
- [Patterns: targeting hosts and groups](https://docs.ansible.com/ansible/latest/inventory_guide/intro_patterns.html)
- [Using variables](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_variables.html)

[Return to main page]({{site.baseurl}}/)
