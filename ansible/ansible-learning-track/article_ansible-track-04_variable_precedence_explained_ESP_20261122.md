---
layout: default
title: P4 - Precedencia de Variables
permalink: /variable-precedence-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 4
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

## Explicación de la precedencia de variables en Ansible

<!-- Sun 2026Nov22 14:02:42 PST  
Tags ......: ansible, variables, precedence, group_vars, host_vars, set_fact, extra-vars, roles, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (ejemplos ejecutados con ansible-core 2.21)   -->

Qué sucede cuando la misma variable se define en varios lugares, qué valor gana y cómo comprobarlo con un pequeño experimento que puedes ejecutar tú mismo. Esta es la parte 4 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- La parte 2 y 3
  - [Tu primer playbook de Ansible](article_ansible-track-02_your_first_ansible_playbook_ESP_20261122.md)
  - [Fundamentos del inventario de Ansible: hosts, grupos, group_vars y host_vars](article_ansible-track-03_ansible_inventory_basics_ESP_20261122.md).
- `ansible-core` 2.x instalado.

## Contexto

Ansible puede leer una variable desde muchos lugares: los defaults de un rol, el inventario, los archivos `group_vars` y `host_vars`, el play mismo, una tarea y la línea de comandos. Si defines `message` en más de uno de ellos, Ansible no los combina ni muestra un error. Elige **un** valor siguiendo un orden fijo llamado **precedencia de variables**.

La lista oficial completa tiene más de veinte niveles. Estos son los que usarás con más frecuencia, del más débil (más bajo) al más fuerte (más alto):

```text
┌──────────────┬─────────────────────────────────────────┬────────────────────────────────────────────────────┐
│ Rango        │ Dónde se define la variable             │ Uso típico                                         │
╞══════════════╪═════════════════════════════════════════╪════════════════════════════════════════════════════╡
│ 1 (más bajo) │ defaults del rol (defaults/main.yml)    │ defaults seguros que un usuario puede sobrescribir │
├──────────────┼─────────────────────────────────────────┼────────────────────────────────────────────────────┤
│ 2            │ group_vars/all                          │ ajustes para todos los hosts                       │
├──────────────┼─────────────────────────────────────────┼────────────────────────────────────────────────────┤
│ 3            │ group_vars/<group>                      │ ajustes para un grupo                              │
├──────────────┼─────────────────────────────────────────┼────────────────────────────────────────────────────┤
│ 4            │ host_vars/<host>                        │ ajustes para un host                               │
├──────────────┼─────────────────────────────────────────┼────────────────────────────────────────────────────┤
│ 5            │ vars del play (vars: en el play)        │ valores para este playbook                         │
├──────────────┼─────────────────────────────────────────┼────────────────────────────────────────────────────┤
│ 6            │ vars del rol (vars/main.yml)            │ valores que el rol exige                           │
├──────────────┼─────────────────────────────────────────┼────────────────────────────────────────────────────┤
│ 7            │ set_fact en una tarea                   │ valores calculados durante la ejecución            │
├──────────────┼─────────────────────────────────────────┼────────────────────────────────────────────────────┤
│ 8 (más alto) │ extra vars (-e en la línea de comandos) │ sobrescrituras puntuales                           │
└──────────────┴─────────────────────────────────────────┴────────────────────────────────────────────────────┘
```

Dos reglas prácticas:

- Cuanto más específica o explícita es una definición, más alto es su rango.
- Los valores que das en tiempo de ejecución (`-e`) superan a todos los demás.

Por eso los autores de roles colocan valores predeterminados razonables en `defaults/main.yml`: cualquiera que use el rol puede sobrescribirlos desde el inventario, el play o la línea de comandos, sin editar el rol.

## Procedimiento

### Prepara el experimento

Definirás la misma variable, `message`, en cada capa y luego observarás qué valor gana a medida que agregues cada capa. Crea la carpeta y entra en ella:

```bash
mkdir ansible-precedence-demo

cd ansible-precedence-demo

mkdir -p group_vars host_vars roles/demo/defaults roles/demo/tasks roles/demo/vars
```

La estructura, cuando existan todos los archivos:

```text
ansible-precedence-demo/
├── inventory.ini
├── base.yml
├── group_vars/
│   ├── all.yml
│   └── app.yml
├── host_vars/
│   └── app1.yml
└── roles/
    └── demo/
        ├── defaults/main.yml
        ├── tasks/main.yml
        └── vars/main.yml
```

Crea el inventario con `touch`:

```bash
touch inventory.ini
```

Abre `inventory.ini` en tu editor y pega este contenido. Tiene un host, `app1`, en un grupo llamado `app`:

```ini
[app]
app1 ansible_connection=local
```

El rol `demo` no tiene tareas. Existe solo para contener variables. Crea el archivo con `touch`:

```bash
touch roles/demo/tasks/main.yml
```

Pega este contenido, que le da al rol una lista de tareas vacía:

```yaml
# roles/demo/tasks/main.yml
---
[]
```

El playbook `base.yml` usa el rol e imprime el valor final de `message`. Créalo con `touch`:

```bash
touch base.yml
```

Pega este contenido:

```yaml
---
- name: Precedence demo
  hosts: app
  gather_facts: false
  roles:
    - demo
  tasks:
    - name: Show the value
      ansible.builtin.debug:
        var: message
```

Crea los archivos de variables uno a la vez mientras sigues los pasos siguientes. No crees `roles/demo/vars/main.yml` hasta el paso 6.

### Paso 1: defaults del rol

Crea el archivo con `touch` y pega su contenido:

```bash
touch roles/demo/defaults/main.yml
```

```yaml
# roles/demo/defaults/main.yml
---
message: "role defaults"
```

Ejecuta el playbook.

```bash
ansible-playbook -i inventory.ini base.yml
```

> NOTA: Ejecutaras el playbook como se indica arriba cada vez que desees observar lo que ha cambiado.

Salida de ejemplo (la línea que importa):

```text
    "message": "role defaults"
```

### Paso 2: group_vars/all

Crea el archivo con `touch` y pega su contenido:

```bash
touch group_vars/all.yml
```

```yaml
# group_vars/all.yml
---
message: "group_vars/all"
```

Ejecuta de nuevo el playbook. La capa del inventario gana sobre el default del rol:

```text
    "message": "group_vars/all"
```

### Paso 3: group_vars para el grupo

Crea el archivo con `touch` y pega su contenido:

```bash
touch group_vars/app.yml
```

```yaml
# group_vars/app.yml
---
message: "group_vars/app"
```

Un archivo de grupo es más específico que `all`:

```text
    "message": "group_vars/app"
```

### Paso 4: host_vars

Crea el archivo con `touch` y pega su contenido:

```bash
touch host_vars/app1.yml
```

```yaml
# host_vars/app1.yml
---
message: "host_vars/app1"
```

Un archivo de host es la capa de inventario más específica:

```text
    "message": "host_vars/app1"
```

Comprueba qué decide solo el inventario, sin ejecutar un playbook:

```bash
ansible-inventory -i inventory.ini --host app1
```

Salida de ejemplo:

```text
{
    "ansible_connection": "local",
    "message": "host_vars/app1"
}
```

Este comando muestra únicamente las variables del inventario. Las variables del play, del rol, de `set_fact` y de `-e` no forman parte de ella.

### Paso 5: vars del play

Crea `play_vars.yml` con `touch`:

```bash
touch play_vars.yml
```

Pega este contenido, que agrega una sección `vars:` al play:

```yaml
---
- name: Precedence demo
  hosts: app
  gather_facts: false
  vars:
    message: "play vars"
  roles:
    - demo
  tasks:
    - name: Show the value
      ansible.builtin.debug:
        var: message
```

```bash
ansible-playbook -i inventory.ini play_vars.yml
```

El play supera a todo el inventario:

```text
    "message": "play vars"
```

### Paso 6: vars del rol

Ahora crea `roles/demo/vars/main.yml`. Es un archivo distinto de `defaults/main.yml` y tiene un rango mucho más alto. Créalo con `touch`:

```bash
touch roles/demo/vars/main.yml
```

Pega este contenido:

```yaml
# roles/demo/vars/main.yml
---
message: "role vars"
```

```bash
ansible-playbook -i inventory.ini play_vars.yml
```

```text
    "message": "role vars"
```

Las `vars` propias del rol superan a las `vars` del play. 

{: .note }
Coloca un valor en `defaults` si quieres que los usuarios puedan sobrescribirlo, y en `vars` solo los valores que no deben cambiar.

### Paso 7: set_fact

Una tarea puede crear una variable mientras el play se ejecuta. Crea `set_fact.yml` con `touch`:

```bash
touch set_fact.yml
```

Pega este contenido:

```yaml
---
- name: Precedence demo
  hosts: app
  gather_facts: false
  vars:
    message: "play vars"
  roles:
    - demo
  tasks:
    - name: Set a fact
      ansible.builtin.set_fact:
        message: "set_fact"

    - name: Show the value
      ansible.builtin.debug:
        var: message
```

```bash
ansible-playbook -i inventory.ini set_fact.yml
```

```text
    "message": "set_fact"
```

### Paso 8: extra vars

```bash
ansible-playbook -i inventory.ini set_fact.yml -e 'message="extra vars"'
```

```text
    "message": "extra vars"
```

Ni siquiera la tarea `set_fact` del play pudo reemplazar el valor. Las extra vars siempre ganan. La lista completa de formas de usarlas está en "Using Extra Vars in Ansible" en esta ruta.

### Observa el resultado completo

```text
┌──────┬────────────────────────────┬────────────────┐
│ Paso │ Capa agregada              │ Valor ganador  │
╞══════╪════════════════════════════╪════════════════╡
│ 1    │ defaults del rol           │ role defaults  │
├──────┼────────────────────────────┼────────────────┤
│ 2    │ group_vars/all.yml         │ group_vars/all │
├──────┼────────────────────────────┼────────────────┤
│ 3    │ group_vars/app.yml         │ group_vars/app │
├──────┼────────────────────────────┼────────────────┤
│ 4    │ host_vars/app1.yml         │ host_vars/app1 │
├──────┼────────────────────────────┼────────────────┤
│ 5    │ vars del play              │ play vars      │
├──────┼────────────────────────────┼────────────────┤
│ 6    │ vars del rol               │ role vars      │
├──────┼────────────────────────────┼────────────────┤
│ 7    │ set_fact                   │ set_fact       │
├──────┼────────────────────────────┼────────────────┤
│ 8    │ -e en la línea de comandos │ extra vars     │
└──────┴────────────────────────────┴────────────────┘
```

Cada capa sobrescribió a la anterior, en el mismo orden que la tabla de la sección Contexto.

## Verificación

Para encontrar de dónde viene una variable, imprímela en el punto donde importa y compárala con las capas superiores:

```bash
ansible-playbook -i inventory.ini base.yml -e message=extra
```

Salida de ejemplo (la línea que importa):

```text
    "message": "extra"
```

Usa `ansible-inventory --host <name>` para separar los valores del inventario de los valores a nivel de play. Si el valor impreso no proviene de la capa que esperabas, una capa superior lo está sobrescribiendo.

## Solución de problemas

### Mi valor en group_vars se ignora

Busca la misma variable en una capa superior: las `vars` del play, el `vars/main.yml` de un rol, un `set_fact` o una opción `-e`. Busca el nombre de la variable en todo el proyecto.

### Mi valor en los defaults del rol se ignora

Ese es el propósito de los defaults. Cualquier otra capa los sobrescribe. Si un valor no debe cambiar, defínelo en cambio en el `vars/main.yml` del rol.

### set_fact no cambia el valor

Un valor `-e` con el mismo nombre supera a `set_fact`. Cambia el nombre de la variable que calcula tu play, para que no choque con una dada en la línea de comandos.

## Advertencias

- Este artículo cubre los niveles de uso más común. La lista completa tiene más niveles (por ejemplo `vars` de bloque y de tarea, `include_vars` y parámetros de rol). Consulta la documentación oficial para ver todos.
- La posición exacta de los niveles que se usan rara vez puede cambiar entre versiones de Ansible. Revisa la documentación de tu versión.
- No dependas de reglas de precedencia sutiles para que un playbook funcione. Define cada variable en un solo lugar siempre que puedas.
- Los diccionarios se reemplazan de forma predeterminada, no se combinan. Si una capa superior define el mismo diccionario, reemplaza el diccionario completo a menos que configures la combinación.
- Prefiere un archivo `group_vars` para ajustes estables, y usa `-e` solo para sobrescrituras puntuales.

## Siguiente en esta ruta

- Uso de extra vars en Ansible
- Condiciones, etiquetas, límites y modo de comprobación en Ansible

## Referencias

Documentacion de Ansible:

- [Understanding variable precedence](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_variables.html#understanding-variable-precedence)
- [Roles](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_reuse_roles.html)

[Return to main page]({{site.baseurl}}/)
