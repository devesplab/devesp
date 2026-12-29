---

layout: default
title: P9 - Plantillas Jinja2 y filtros
permalink: /templates-filters-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 9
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

## Plantillas Jinja2 y filtros en Ansible

<!-- Thu 2026Dec10 14:20:05 PST  
Tags ......: ansible, jinja2, template, filters, lookups, whitespace, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (los ejemplos se ejecutaron con ansible-core 2.16.3 en Ubuntu 24.04)   -->

Cómo generar archivos de configuración a partir de plantillas y cómo dar forma a los datos con filtros, pruebas (tests) y lookups de Jinja2. Jinja2 es el lenguaje detrás de cada `{% raw %}`{{ ... }}`{% endraw %}` que has escrito hasta ahora. Esta es la parte 9 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 a 4 de esta ruta: 
  - [Tu primer playbook de Ansible](article_ansible-track-02_your_first_ansible_playbook_ESP_20261122.md)
  - [Fundamentos del inventario de Ansible: hosts, grupos, group_vars y host_vars](article_ansible-track-03_ansible_inventory_basics_ESP_20261122.md)
  - [Explicación de la precedencia de variables en Ansible](article_ansible-track-04_variable_precedence_explained_ESP_20261122.md)
  - La parte 8, [Comandos ad hoc y facts en Ansible](article_ansible-track-08_ad_hoc_commands_and_facts_ESP_20261210.md)", para la idea de los facts.
- `ansible-core` 2.x instalado.
- Una carpeta de trabajo para esta parte, con una subcarpeta `templates/` y su propio inventario. Crea la carpeta, entra en ella, crea `templates/` y crea `inventory.ini`:

```bash
mkdir jinja-demo

cd jinja-demo

mkdir templates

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

Todos los archivos de abajo son relativos a esta carpeta.

## Contexto

Jinja2 es un lenguaje de plantillas de texto. Ansible lo usa en dos lugares:

- **En los playbooks.** Cualquier valor en YAML que contenga `{% raw %}{{ ... }}{% endraw %}` se evalúa antes de que la tarea se ejecute.
- **En archivos de plantilla.** Un archivo que termina en `.j2` lo renderiza el módulo `ansible.builtin.template` y el resultado se escribe en el host.

Ambos usos ocurren en el **nodo de control**, antes de enviar nada al host. El host recibe texto plano y no necesita Jinja2 ni Python para ese paso.

```text
┌─────────────┐      ┌─────────────┐
│ plantilla   │      │ variables   │
│ app.conf.j2 │      │ y facts     │
└──────┬──────┘      └──────┬──────┘
       │                    │
       ▼                    ▼
┌──────────────────────────────────┐
│ ansible.builtin.template         │
│ renderiza en el nodo de control, │
│ copia el resultado al host       │
└──────────────────────────────────┘
```

Jinja2 reconoce tres tipos de marcadores:

{% raw %}
```text
┌──────────────────┐ ┌──────────────┐ ┌─────────────────┐
│ {{ ... }}        │ │ {% ... %}    │ │ {# ... #}       │
│ expresión        │ │ instrucción  │ │ comentario      │
│ imprime un valor │ │ if, for, set │ │ no se renderiza │
└──────────────────┘ └──────────────┘ └─────────────────┘
```
{% endraw %}

Todo lo que queda fuera de los marcadores se copia tal cual.

## Procedimiento

### Escribe una primera plantilla

Primero crea las variables. Crea el archivo con `touch`:

```bash
touch vars.yml
```

Pega este contenido:

```yaml
---
app_name: shop
app_port: 8080
debug_mode: false
allowed_ips:
  - 192.0.2.10
  - 192.0.2.11
  - 198.51.100.7
users:
  - name: jdoe
    role: admin
  - name: jane
    role: editor
  - name: john
    role: viewer
```

Luego la plantilla. Crea la carpeta `templates/` si todavía no existe, y luego el archivo con `touch`:

```bash
mkdir -p templates

touch templates/app.conf.j2
```

Pega este contenido:

{% raw %}
```jinja
# {{ ansible_managed }}

# Rendered for {{ inventory_hostname }}

[app]
name = {{ app_name | upper }}
port = {{ app_port }}
log_level = {{ log_level | default('info') }}
{% if debug_mode %}
debug = on
{% else %}
debug = off
{% endif %}

[access]
allowed = {{ allowed_ips | join(',') }}
{% for ip in allowed_ips %}
allow {{ ip }}
{% endfor %}

[users]
{% for u in users %}
{{ loop.index }}. {{ u.name }} ({{ u.role }}){{ ' <- last' if loop.last else '' }}
{% endfor %}
```
{% endraw %}

La plantilla usa los tres tipos de marcador. `{% raw %}{{ ... }}{% endraw %}` imprime un valor, con un filtro opcional después de `|`. `{% raw %}`{% if %}`{% endraw %} elige entre dos bloques.`{% raw %}`{% for %}`{% endraw %} repite un bloque, y dentro de él `loop.index` cuenta desde 1 y `loop.last` es verdadero en la última vuelta.

El playbook que la renderiza es `render.yml`. Créalo con `touch`:

```bash
touch render.yml
```

Pega este contenido:

```yaml
---
- name: Render a template
  hosts: db
  gather_facts: false
  vars_files:
    - vars.yml
  tasks:
    - name: Render app.conf
      ansible.builtin.template:
        src: templates/app.conf.j2
        dest: /tmp/t09-app.conf
        mode: "0644"
```

```bash
ansible-playbook -i inventory.ini render.yml
```

Salida de ejemplo:

```text
PLAY [Render a template] *******************************************************

TASK [Render app.conf] *********************************************************
changed: [db1]

PLAY RECAP *********************************************************************
db1                        : ok=1    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Lee el resultado en el host:

```bash
cat /tmp/t09-app.conf
```

Salida de ejemplo:

```text
# Ansible managed
# Rendered for db1
[app]
name = SHOP
port = 8080
log_level = info
debug = off

[access]
allowed = 192.0.2.10,192.0.2.11,198.51.100.7
allow 192.0.2.10
allow 192.0.2.11
allow 198.51.100.7

[users]
1. jdoe (admin)
2. jane (editor)
3. john (viewer) <- last
```

Fíjate en lo que pasó con cada marcador. `log_level` no está definida en ningún lado, así que `default('info')` aportó el valor. `debug_mode` es falso, así que solo se escribió la rama `else`. Las líneas `{% raw %}{% ... %}{% endraw %}` no dejaron líneas en blanco: el módulo `template` elimina el salto de línea después de una etiqueta de bloque (consulta "Controla el espacio en blanco" más abajo).

Ejecútalo otra vez. El texto renderizado es idéntico, así que el archivo no se toca:

```bash
ansible-playbook -i inventory.ini render.yml
```

Salida de ejemplo (solo el resumen):

```text
db1                        : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

### Previsualiza un cambio antes de aplicarlo

Combina `--check` y `--diff` (parte 5) para ver qué le haría un valor nuevo al archivo, sin escribirlo:

```bash
ansible-playbook -i inventory.ini render.yml -e debug_mode=true -e log_level=warn --check --diff
```

Salida de ejemplo (recortada):

```text
--- before: /tmp/t09-app.conf
+++ after: .../app.conf.j2
@@ -3,8 +3,8 @@
 [app]
 name = SHOP
 port = 8080
-log_level = info
-debug = off
+log_level = warn
+debug = on
```

### Transforma valores con filtros

Un **filtro** toma el valor que está a su izquierda, lo transforma y pasa el resultado. Los filtros se encadenan de izquierda a derecha: `{% raw %}`{{ raw | trim | upper }}`{% endraw %}`. Los que más usarás:

{% raw %}
```text
┌─────────────────────────────────────────────────────────────────────┬───────────────────────────┐
│ Expresión                                                           │ Resultado                 │
╞═════════════════════════════════════════════════════════════════════╪═══════════════════════════╡
│ {{ "  Hello  " | trim | upper }}                                    │ HELLO                     │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ "web-01.example.com" | regex_replace("\\.example\\.com$", "") }} │ web-01                    │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ "a,b,c" | split(",") }}                                          │ ['a', 'b', 'c']           │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ [5, 3, 9, 3, 1] | unique | sort }}                               │ [1, 3, 5, 9]              │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ users | map(attribute="name") | join(", ") }}                    │ jdoe, jane, john          │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ missing | default("fallback") }}                                 │ fallback                  │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ "" | default("x", true) }}                                       │ x                         │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ "42" | int + 1 }}                                                │ 43                        │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ debug_mode | ternary("on", "off") }}                             │ off (debug_mode is false) │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ cfg_a | combine(cfg_b) }}                                        │ {'port': 80, 'tls': True} │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ "/etc/nginx/nginx.conf" | basename }}                            │ nginx.conf                │
├─────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ {{ "hello" | b64encode }}                                           │ aGVsbG8=                  │
└─────────────────────────────────────────────────────────────────────┴───────────────────────────┘
```
{% endraw %}

Para probar un filtro sin escribir una plantilla, ponlo en una tarea `debug`. Esta trabaja sobre la lista `users` de `vars.yml`:

{% raw %}
```yaml
    - name: List of dictionaries
      ansible.builtin.debug:
        msg:
          - "names: {{ users | map(attribute='name') | list }}"
          - "admins: {{ users | selectattr('role', 'equalto', 'admin') | map(attribute='name') | list }}"
          - "not admins: {{ users | rejectattr('role', 'equalto', 'admin') | map(attribute='name') | list }}"
```
{% endraw %}

Salida de ejemplo:

```text
ok: [db1] => {
    "msg": [
        "names: ['jdoe', 'jane', 'john']",
        "admins: ['jdoe']",
        "not admins: ['jane', 'john']"
    ]
}
```

`map(attribute=...)` toma una clave de cada elemento, `selectattr` conserva los elementos que pasan una prueba y `rejectattr` conserva los que no la pasan. Juntos reemplazan la mayoría de los bucles escritos a mano.

Dos filtros merecen una mirada más de cerca:

- **`default`.** `{% raw %}{{ x | default('a') }}{% endraw %}` reemplaza solo una variable *no definida*. Una cadena vacía se conserva. Agrega `true` para reemplazar también los valores vacíos: `{% raw %}{{ '' | default('a', true) }}{% endraw %}` da `a`.
- **`int` y `float`.** Los valores que vienen de `-e` en la línea de comandos, de facts en formato INI o de la salida de un comando son texto. Conviértelos antes de hacer aritmética: `{% raw %}{{ '42' | int + 1 }}{% endraw %}` da `43`.

Los formatos de datos también tienen filtros. `to_json`, `to_nice_json` y `to_nice_yaml` escriben una estructura como texto, y `from_json` y `from_yaml` la leen de vuelta. Usa `to_nice_yaml` para poner un diccionario completo en un archivo de configuración:

{% raw %}
```jinja
{{ users[0] | to_nice_yaml }}
```
{% endraw %}

Salida de ejemplo:

```text
name: jdoe
role: admin
```

### Usa pruebas (tests) y lookups

Una **prueba** (test) responde sí o no. Se escribe con `is` y es más útil dentro de `when` y de `{% raw %}{% if %}{% endraw %}`:

```text
┌───────────────────────────┬────────────────────────────────────────────────────────┐
│ Prueba                    │ Significado                                            │
╞═══════════════════════════╪════════════════════════════════════════════════════════╡
│ is defined / is undefined │ Verdadero si la variable existe / no existe.           │
├───────────────────────────┼────────────────────────────────────────────────────────┤
│ is match("2\\.")          │ Verdadero si el texto empieza con la expresión regular.│
├───────────────────────────┼────────────────────────────────────────────────────────┤
│ is version("2.15", ">=")  │ Compara números de versión, no texto.                  │
├───────────────────────────┼────────────────────────────────────────────────────────┤
│ x in list                 │ Verdadero si el elemento está en la lista.             │
├───────────────────────────┼────────────────────────────────────────────────────────┤
│ is even / is odd          │ Paridad numérica.                                      │
└───────────────────────────┴────────────────────────────────────────────────────────┘
```

```yaml
      when: version is version('2.15', '>=')
```

Un **lookup** lee datos de fuera del playbook, siempre en el nodo de control. Los lookups se escriben como funciones:

{% raw %}
```yaml
    - name: Lookups
      ansible.builtin.debug:
        msg:
          - "env: {{ lookup('ansible.builtin.env', 'DEMO_VAR') }}"
          - "pipe: {{ lookup('ansible.builtin.pipe', 'echo from-pipe') }}"
          - "template: {{ lookup('ansible.builtin.template', 'templates/one.j2') }}"
```
{% endraw %}

```bash
DEMO_VAR=blue ansible-playbook -i inventory.ini tests.yml
```

Salida de ejemplo (la tarea de lookups):

```text
TASK [Lookups] *****************************************************************
ok: [db1] => {
    "msg": [
        "env: blue",
        "pipe: from-pipe",
        "template: value is 2.16.3\n"
    ]
}
```

Como los lookups se ejecutan en el nodo de control, `lookup('ansible.builtin.file', '/etc/hostname')` lee el archivo de la máquina que ejecuta Ansible, no el del host de destino. Para leer un archivo del destino, usa una tarea y `register`.

Para detener un play cuando falta un valor, pásalo por `mandatory`. El mensaje nombra la variable:

{% raw %}
```yaml
        msg: "{{ nothing | mandatory }}"
```
{% endraw %}

Salida de ejemplo:

```text
fatal: [db1]: FAILED! => {"msg": "Mandatory variable 'nothing'  not defined."}
```

### Construye un archivo a partir del inventario

Las plantillas pueden leer el inventario mediante la variable `groups`, de modo que un archivo puede listar los hosts de un grupo. Crea el archivo con `touch`:

```bash
touch templates/hosts.j2
```

Pega este contenido:

{% raw %}
```jinja
{% for h in groups['web'] %}
{{ h }}  role=web
{% endfor %}
{% for h in groups['db'] %}
{{ h }}  role=db
{% endfor %}
```
{% endraw %}

Ya renderizado, produce una línea por host:

```text
web1  role=web
web2  role=web
db1  role=db
```

Guárdalo en un playbook. Créalo con `touch`:

```bash
touch render-hosts.yml
```

Pega este contenido:

```yaml
---
- name: Render the inventory file
  hosts: db
  gather_facts: false
  tasks:
    - name: Render hosts.txt
      ansible.builtin.template:
        src: templates/hosts.j2
        dest: /tmp/t09-hosts.txt
        mode: "0644"
```

Ejecútalo:

```bash
ansible-playbook -i inventory.ini render-hosts.yml
```

Muestra el archivo generado:

```bash
cat /tmp/t09-hosts.txt
```

Salida:

```text
web1  role=web
web2  role=web
db1  role=db
```

`hostvars[host]` entrega las variables de cualquier otro host, e `inventory_hostname` es el host que se está procesando ahora.

### Controla el espacio en blanco

Las etiquetas de bloque como `{% raw %}{% if %}{% endraw %}` y `{% raw %}{% for %}{% endraw %}` ocupan líneas propias, y cada línea normalmente dejaría una línea vacía o espacios sueltos en la salida. Dos opciones y dos marcadores controlan esto:

{% raw %}
```text
┌───────────────────────────────────────────────┬────────────────────────────────────────────────────────────────┐
│ Control                                       │ Efecto                                                         │
╞═══════════════════════════════════════════════╪════════════════════════════════════════════════════════════════╡
│ trim_blocks (por defecto en template: activo) │ Elimina el salto de línea justo después de una                 │
│                                               │ etiqueta {% ... %}.                                            │
├───────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ lstrip_blocks: true (por defecto: inactivo)   │ Elimina espacios y tabuladores antes de una etiqueta           │
│                                               │ {% ... %} al inicio de una línea.                              │
├───────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ {%- ... %}                                    │ Elimina todo el espacio en blanco, saltos de línea incluidos,  │
│                                               │ antes de la etiqueta.                                          │
├───────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ {% ... -%}                                    │ Elimina todo el espacio en blanco, saltos de línea incluidos,  │
│                                               │ después de la etiqueta.                                        │
├───────────────────────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ {{- ... -}}                                   │ Los mismos dos controles en una expresión.                     │
└───────────────────────────────────────────────┴────────────────────────────────────────────────────────────────┘
```
{% endraw %}

El módulo `template` activa `trim_blocks` por ti. `lstrip_blocks` está desactivado, así que las etiquetas con sangría dejan espacios. Toma esta plantilla, `templates/ws.j2`:

{% raw %}
```jinja
items:
{% for i in [1, 2, 3] %}
  {% if i != 2 %}
  - {{ i }}
  {% endif %}
{% endfor %}
```
{% endraw %}

Con la configuración predeterminada, el resultado tiene sangría de más y una línea suelta (`cat -A` marca el final de cada línea con `$`):

```text
items:$
    - 1$
        - 3$
  $
```

Agrega `lstrip_blocks: true` a la tarea:

```yaml
    - name: With lstrip_blocks
      ansible.builtin.template:
        src: templates/ws.j2
        dest: /tmp/t09-ws.txt
        mode: "0644"
        lstrip_blocks: true
```

Ahora la salida es la que la plantilla parece indicar:

```text
items:$
  - 1$
  - 3$
```

Los marcadores con guion son más fuertes y van pegados a la propia etiqueta. Usados sin cuidado, pegan las líneas entre sí. Con `templates/ws2.j2`:

{% raw %}
```jinja
items:
{% for i in [1, 2, 3] -%}
  {{ i }}
{%- endfor %}
done
```
{% endraw %}

el resultado es:

```text
items:$
123done$
```

Se eliminó todo lo que había entre los guiones, saltos de línea incluidos. Usa el guion solo donde quieras ese efecto.

### Verifica un archivo renderizado antes de instalarlo

La opción `validate` ejecuta un comando sobre el archivo renderizado, usando `%s` para su ruta temporal. Si el comando falla, el destino no se reemplaza. Eso protege a un servicio en ejecución de una configuración defectuosa. El uso real se ve como `validate: nginx -t -c %s` o `validate: visudo -cf %s`. Esta versión de laboratorio solo busca una palabra:

```yaml
    - name: Validate before installing
      ansible.builtin.template:
        src: templates/one.j2
        dest: /tmp/t09-val.txt
        mode: "0644"
        validate: "grep -q 'ok' %s"
```

Salida de ejemplo cuando la comprobación falla:

```text
fatal: [db1]: FAILED! => {"changed": false, "checksum": "382492cbbfd6169d4788ec85264db7061ebbc70c", "exit_status": 1, "msg": "failed to validate", "stderr": "", ...}
```

### Agrega tu propio filtro

Cuando ningún filtro incorporado sirve, un pequeño archivo de Python junto al playbook agrega uno. Crea el archivo con `touch`:

```bash
mkdir -p filter_plugins

touch filter_plugins/my_filters.py
```

Pega este contenido:

```python
class FilterModule:
    """Small custom filters."""

    def filters(self):
        return {"mb_to_gb": self.mb_to_gb}

    @staticmethod
    def mb_to_gb(value, digits=1):
        return round(int(value) / 1024, digits)
```

Úsalo como cualquier otro filtro:

{% raw %}
```yaml
        msg: "{{ 15969 | mb_to_gb }} GB, {{ 15969 | mb_to_gb(2) }} GB"
```
{% endraw %}

Salida de ejemplo:

```text
ok: [db1] => {
    "msg": "15.6 GB, 15.59 GB"
}
```

Un filtro se ejecuta en el nodo de control, así que solo necesita Python allí. Todo lo que puedas expresar con los filtros incorporados es más fácil de mantener que un filtro propio.

### Reconoce los dos errores más comunes

Una variable no definida detiene la tarea:

```text
fatal: [db1]: FAILED! => {"msg": "The task includes an option with an undefined variable. The error was: 'app_port_missing' is undefined. ..."}
```

Se arregla definiendo la variable, o eligiendo a propósito un valor de respaldo con `default`.

Un valor que **empieza** con `{% raw %}{{{% endraw %}` debe ir entre comillas en YAML; de lo contrario YAML interpreta las llaves como un diccionario:

{% raw %}
```yaml
        msg: {{ port }}
```
{% endraw %}

Salida de ejemplo:

```text
ERROR! We were unable to read either as JSON nor YAML, these are the errors we got from each:
...
Syntax Error while loading YAML.
  found unacceptable key (unhashable type: 'AnsibleMapping')
...
We could be wrong, but this one looks like it might be an issue with
missing quotes. Always quote template expression brackets when they
start a value.
```

La solución es `{% raw %}`msg: "{{ port }}"`{% endraw %}`.

## Verificación

Comprueba la sintaxis del playbook, renderiza el archivo y confirma que una segunda ejecución no cambia nada:

```bash
ansible-playbook -i inventory.ini render.yml --syntax-check

ansible-playbook -i inventory.ini render.yml
```

La comprobación de sintaxis imprime `playbook: render.yml`. La primera ejecución puede informar `changed=1`, y la última debe informar `changed=0`. Una plantilla que cambia en cada ejecución suele contener algo variable, como una marca de tiempo (consulta Advertencias).

## Advertencias

- **Pon entre comillas los valores que empiezan con `{% raw %}{{{% endraw %}`.** Usa `{% raw %}`"{{ var }}"`{% endraw %}`. Las llaves a mitad de una cadena, como en `{% raw %}`"port {{ port }}"`{% endraw %}`, no requieren cuidado adicional.
- **No pongas una marca de tiempo ni un valor aleatorio en una plantilla.** Hace que el archivo difiera en cada ejecución, así que la tarea informa `changed` siempre y los handlers se disparan sin necesidad. `{{ ansible_managed }}` es seguro: es un texto fijo.
- **Los lookups se ejecutan en el nodo de control.** Ven los archivos, el entorno y los comandos de la máquina que ejecuta Ansible, no los del destino.
- **Texto frente a número.** Los valores de `-e`, de facts en formato INI, de la salida de `register` y de la salida de comandos son cadenas. Usa `int` o `float` antes de comparar o calcular.
- **`default` ignora los valores vacíos salvo que se lo pidas.** Agrega `true` como segundo argumento para tratar `''`, `0` y `false` como ausentes. Ten cuidado: `0` y `false` suelen ser respuestas válidas.
- **Mantén la lógica fuera de las plantillas.** Una plantilla que necesita condiciones pesadas se lee mejor si el playbook prepara los datos antes, con `set_fact` o una cadena de filtros, y la plantilla solo los imprime.
- **No pongas secretos en un archivo renderizado con permisos laxos.** Define siempre `mode`, y define `owner` y `group` cuando el archivo contenga credenciales. Guarda el secreto en sí en Ansible Vault (parte 7).
- **Agrega `validate` en los archivos que lee un servicio.** Así una configuración rota nunca llega al host.
- **Filtros y pruebas son cosas distintas.** Un filtro transforma (`| upper`), una prueba responde (`is defined`). Confundirlos produce un error de "unknown filter" o "unknown test".

## Referencias

Documentacion de Ansible:

- [Templating (Jinja2)](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_templating.html)
- [Using filters to manipulate data](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_filters.html)
- [Tests](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_tests.html)
- [Lookup plugins](https://docs.ansible.com/ansible/latest/plugins/lookup.html)
- [módulo `ansible.builtin.template`](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/)template_module.html


[Return to main page]({{site.baseurl}}/)
