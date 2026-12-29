---

layout: default
title: P17 - Inventario Dinámico
permalink: /dynamic-inventory-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 17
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

## Inventario dinámico y plugins propios en Ansible

<!-- Thu 2026Dec10 21:05:41 PST  
Tags ......: ansible, inventory, dynamic-inventory, plugins, constructed, add_host, group_by, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (probado con ansible-core 2.16.3 en Ubuntu 24.04)   -->

Cómo darle a Ansible una lista de hosts que no es un archivo que editas a mano: un script de inventario que imprime JSON, un directorio que mezcla varias fuentes, los plugins incluidos `constructed` y `generator` que crean grupos a partir de datos, y un plugin de inventario propio escrito en Python. El artículo también muestra los otros dos tipos de plugin que más vas a escribir (un filtro y un lookup), y cómo un play puede crear hosts y grupos mientras se ejecuta. Esta es la parte 17 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 a 16 de esta ruta, en particular lo básico del inventario de la parte 3 y [Roles y colecciones en Ansible](article_ansible-track-11_roles_and_collections_ESP_20261210.md).
- Python 3 en la máquina de control. Todo aquí usa solo la biblioteca estándar, así que no hay nada que instalar.
- Una carpeta donde trabajar. Este artículo usa `inventory-demo`, y todos los comandos se ejecutan desde ella.

## Contexto

Un inventario estático es un archivo que tú mantienes. Sirve para un puñado de servidores, y deja de servir cuando la lista de servidores vive en otro lugar: una cuenta en la nube, una CMDB, un catálogo de servicios, una base de datos. Un inventario dinámico es un programa o plugin que le pregunta a la fuente de verdad por la lista cada vez que Ansible se ejecuta, así que el inventario no se desvía de la realidad.

Sea cual sea la fuente, Ansible la lee de la misma manera:

```text
┌────────────────────────────────────────────────────────────────────────┐
│ 1. Las fuentes de -i                                                   │
│ archivos, directorios, scripts, configuraciones de plugins, listas     │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 2. Plugins de inventario                                               │
│ cada fuente se ofrece a cada plugin habilitado hasta que uno la acepta │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 3. Un inventario en memoria                                            │
│ hosts, grupos y variables, combinados por orden de nombre de archivo   │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 4. Tu play                                                             │
│ hosts:, --limit y ansible-inventory leen este único inventario         │
└────────────────────────────────────────────────────────────────────────┘
```

Ansible incluye un conjunto de plugins de inventario. Lístalos:

```bash
ansible-doc -t inventory -l
```

Salida de ejemplo (los plugins que vienen con `ansible-core`):

```text
ansible.builtin.advanced_host_list                      Parses a 'host list...
ansible.builtin.auto                                    Loads and executes ...
ansible.builtin.constructed                             Uses Jinja2 to cons...
ansible.builtin.generator                               Uses Jinja2 to cons...
ansible.builtin.host_list                               Parses a 'host list...
ansible.builtin.ini                                     Uses an Ansible INI...
ansible.builtin.script                                  Executes an invento...
ansible.builtin.toml                                    Uses a specific TOML...
ansible.builtin.yaml                                    Uses a specific YAML...
```

```text
┌────────────────────┬───────────────────────────────────────────────────────────────────────────────────┐
│ Plugin incluido    │ Qué lee                                                                           │
╞════════════════════╪═══════════════════════════════════════════════════════════════════════════════════╡
│ host_list          │ Una lista separada por comas que se da a -i.                                      │
├────────────────────┼───────────────────────────────────────────────────────────────────────────────────┤
│ advanced_host_list │ Una lista de hosts con rangos, como web[1:3].                                     │
├────────────────────┼───────────────────────────────────────────────────────────────────────────────────┤
│ ini                │ Un archivo INI.                                                                   │
├────────────────────┼───────────────────────────────────────────────────────────────────────────────────┤
│ yaml               │ Un archivo de inventario YAML.                                                    │
├────────────────────┼───────────────────────────────────────────────────────────────────────────────────┤
│ toml               │ Un archivo de inventario TOML.                                                    │
├────────────────────┼───────────────────────────────────────────────────────────────────────────────────┤
│ script             │ Un ejecutable que imprime JSON.                                                   │
├────────────────────┼───────────────────────────────────────────────────────────────────────────────────┤
│ constructed        │ Crea grupos y variables a partir de los hosts ya leídos.                          │
├────────────────────┼───────────────────────────────────────────────────────────────────────────────────┤
│ generator          │ Crea hosts a partir de plantillas y capas.                                        │
├────────────────────┼───────────────────────────────────────────────────────────────────────────────────┤
│ auto               │ Lee la línea plugin: de un archivo de configuración y carga el plugin que nombra. │
└────────────────────┴───────────────────────────────────────────────────────────────────────────────────┘
```

Las colecciones agregan más. Las colecciones de nube, por ejemplo, ofrecen plugins que leen los hosts de la API de un proveedor. Esos necesitan una cuenta y credenciales, así que no se probaron aquí. La forma de usarlos es la de este artículo: un pequeño archivo YAML con una línea `plugin:`, que se pasa con `-i`.

Las formas de darle hosts a Ansible, de la más simple a la más flexible:

```text
┌──────────────────────┬───────────────────────────────────────────────────┬────────────────────────────────────────────────────────────────────────────┐
│ Tipo de fuente       │ Cómo se pasa                                      │ Útil para                                                                  │
╞══════════════════════╪═══════════════════════════════════════════════════╪════════════════════════════════════════════════════════════════════════════╡
│ Lista en línea       │ -i web1,web2,                                     │ Pruebas puntuales. La coma final es obligatoria.                           │
├──────────────────────┼───────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ Archivo estático     │ -i inventory.ini o inventory.yml                  │ Un conjunto pequeño que cambia poco.                                       │
├──────────────────────┼───────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ Directorio           │ -i inventory/                                     │ Mezcla archivos, scripts y configuraciones de plugins, en orden de nombre. │
├──────────────────────┼───────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ Script de inventario │ -i ./cmdb.py                                      │ Cualquier lenguaje; un puente rápido hacia una API o base de datos.        │
├──────────────────────┼───────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ Plugin de inventario │ -i my_cmdb.yml (un archivo con una línea plugin:) │ Reutilizable y documentado. Las colecciones de nube los incluyen.          │
├──────────────────────┼───────────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ Dentro del play      │ add_host, group_by, meta: refresh_inventory       │ Hosts o grupos que existen solo durante la ejecución.                      │
└──────────────────────┴───────────────────────────────────────────────────┴────────────────────────────────────────────────────────────────────────────┘
```

## Procedimiento

### Prepara los datos y el proyecto

La "fuente de verdad" aquí es un archivo JSON, `servers.json`. En la vida real sería una llamada a una API. Crea la carpeta del proyecto y el archivo:

```bash
mkdir -p inventory-demo/inventory

cd inventory-demo

mkdir gen filter_plugins lookup_plugins inventory_plugins

touch servers.json
```

Pega este JSON en `servers.json`:

```json
[
  {"name": "web1",   "role": "web",   "env": "prod",    "app_port": 8080},
  {"name": "web2",   "role": "web",   "env": "staging", "app_port": 8080},
  {"name": "db1",    "role": "db",    "env": "prod",    "app_port": 5432},
  {"name": "cache1", "role": "cache", "env": "prod",    "app_port": 6379}
]
```

Todos los hosts reciben `ansible_connection=local` en este artículo, así que cada comando se ejecuta en tu máquina y nada necesita SSH. Con servidores reales darías a cada host su dirección en `ansible_host`.

### Escribe un script de inventario

Un script de inventario es cualquier ejecutable que imprime JSON en la salida estándar cuando se le llama con `--list`. Crea el archivo con `touch`:

```bash
touch inventory/01_cmdb.py
```

Pega este contenido:

```python
#!/usr/bin/env python3
"""Dynamic inventory script: reads ../servers.json and prints Ansible inventory JSON."""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def build():
    with open(os.path.join(HERE, "..", "servers.json")) as fh:
        servers = json.load(fh)
    inventory = {"_meta": {"hostvars": {}}}
    for s in servers:
        inventory["_meta"]["hostvars"][s["name"]] = {
            "ansible_connection": "local",
            "env": s["env"],
            "role": s["role"],
            "app_port": s["app_port"],
        }
        inventory.setdefault(s["role"], {"hosts": []})["hosts"].append(s["name"])
    return inventory


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--host")
    args = parser.parse_args()
    if args.host:
        # hostvars come from _meta, so --host can return an empty object
        print(json.dumps({}))
    else:
        print(json.dumps(build(), indent=2))


if __name__ == "__main__":
    main()
```

Hazlo ejecutable y ejecútalo primero a mano. Un script que no puedes ejecutar solo es difícil de depurar:

```bash
chmod +x inventory/01_cmdb.py

./inventory/01_cmdb.py --list
```

Salida de ejemplo (el inicio y el final del JSON):

```text
{
  "_meta": {
    "hostvars": {
      "web1": {
        "ansible_connection": "local",
        "env": "prod",
        "role": "web",
        "app_port": 8080
      },
      ...
  "web": {
    "hosts": [
      "web1",
      "web2"
    ]
  },
  "db": {
    "hosts": [
      "db1"
    ]
  },
  "cache": {
    "hosts": [
      "cache1"
    ]
  }
}
```

Ese es todo el contrato. Las claves son nombres de grupo, cada una con `hosts` (y opcionalmente `vars` y `children`). La clave especial `_meta` lleva las variables de todos los hosts, así que Ansible no tiene que ejecutar el script otra vez con `--host NAME` por cada host. Ahora deja que Ansible lo lea:

```bash
ansible-inventory -i inventory/01_cmdb.py --graph

ansible-inventory -i inventory/01_cmdb.py --host web1

ansible -i inventory/01_cmdb.py db -m ansible.builtin.ping
```

Salida de ejemplo:

```text
@all:
  |--@ungrouped:
  |--@web:
  |  |--web1
  |  |--web2
  |--@db:
  |  |--db1
  |--@cache:
  |  |--cache1

{
    "ansible_connection": "local",
    "env": "prod",
    "app_port": 8080,
    "role": "web"
}

db1 | SUCCESS => {
    "ansible_facts": {
        "discovered_interpreter_python": "/usr/bin/python3"
    },
    "changed": false,
    "ping": "pong"
}
```

`ansible-inventory` es la herramienta para inspeccionar un inventario. `--graph` muestra los grupos, `--host` muestra las variables de un host, y `--list` imprime todo como JSON (agrega `--yaml` para YAML). Es lo primero que hay que ejecutar cuando un play apunta a los hosts equivocados. Los grupos del script funcionan en los patrones como cualquier otro:

```bash
ansible -i inventory/01_cmdb.py 'web:!db' --list-hosts
```

Salida de ejemplo:

```text
  hosts (2):
    web1
    web2
```

Tres maneras en que un script falla. Cada una se probó, y cada una imprime un aviso que nombra el archivo:

- **No es ejecutable.** El aviso es `problem running ... --list ([Errno 13] Permission denied ...)`, seguido de `Unable to parse ... as an inventory source`.
- **Un código de salida distinto de cero.** Un script que escribió `cannot reach the CMDB` en la salida de error estándar y terminó con 3 produjo `had an execution error: cannot reach the CMDB`, y luego la misma línea `Unable to parse`.
- **Una salida que no es JSON.** Esta es silenciosa. Un script que imprimió `this is not json` no dio ningún error, y Ansible mostró un host llamado `print(this is not json)` en `ungrouped`. El plugin `ini` había leído el código fuente del propio script como una lista de hosts. Si un play de pronto se ejecuta en un nombre de host extraño, ejecuta el script a mano.

### Mezcla fuentes en un directorio y crea grupos con constructed

`-i` acepta una carpeta. Ansible lee todos los archivos que contiene, en orden de nombre, y combina el resultado. El plugin `constructed` lo necesita: no lee una fuente, sino que agrega grupos y variables a los hosts que los archivos anteriores ya crearon. Crea el archivo con `touch`:

```bash
touch inventory/99_constructed.yml
```

Pega este contenido:

```yaml
---
plugin: ansible.builtin.constructed
strict: false
compose:
  app_url: "'http://' ~ inventory_hostname ~ ':' ~ (app_port | string)"
groups:
  high_ports: app_port | int > 6000
keyed_groups:
  - key: env
    prefix: env
  - key: role
    prefix: tier
```

Tres secciones construyen el resultado:

- `compose` crea variables nuevas a partir de expresiones Jinja2. `app_url` une el nombre del host y el puerto.
- `groups` pone un host en un grupo cuando la condición es verdadera. `high_ports` contiene los hosts con un puerto mayor que 6000.
- `keyed_groups` crea un grupo por cada valor de una variable, con el nombre `<prefix>_<value>`.

`strict: false` significa que un host al que le falta una variable se omite sin ruido, en lugar de detener la ejecución con un error. Inspecciona la carpeta completa:

```bash
ansible-inventory -i inventory --graph

ansible-inventory -i inventory --graph --vars web
```

Salida de ejemplo de `--graph`:

```text
@all:
  |--@ungrouped:
  |--@web:
  |  |--web1
  |  |--web2
  |--@db:
  |  |--db1
  |--@cache:
  |  |--cache1
  |--@high_ports:
  |  |--web1
  |  |--web2
  |  |--cache1
  |--@env_prod:
  |  |--web1
  |  |--db1
  |  |--cache1
  |--@tier_web:
  |  |--web1
  |  |--web2
  |--@env_staging:
  |  |--web2
  |--@tier_db:
  |  |--db1
  |--@tier_cache:
  |  |--cache1
```

Salida de ejemplo de `--graph --vars web`:

```text
@web:
  |--web1
  |  |--{ansible_connection = local}
  |  |--{app_url = http://web1:8080}
  |  |--{env = prod}
  |  |--{app_port = 8080}
  |  |--{role = web}
  |--web2
  |  |--{ansible_connection = local}
  |  |--{app_url = http://web2:8080}
  |  |--{env = staging}
  |  |--{app_port = 8080}
  |  |--{role = web}
```

Los grupos `env_prod`, `tier_web` y los demás nunca se escribieron a mano: siguen a los datos. Un servidor nuevo en `servers.json` entra en sus grupos la próxima vez que se ejecute Ansible. El orden de los nombres de archivo importa. Pon los mismos dos archivos en una carpeta con los nombres intercambiados, y el archivo `constructed` se ejecuta antes de que exista algún host:

```text
┌────────────────────────────────────────────┐     ┌────────────────────────────────────────────┐
│ Orden correcto                             │     │ Orden incorrecto                           │
│                                            │     │                                            │
│ 01_cmdb.py           primero los hosts     │     │ 00_constructed.yml   primero los grupos    │
│ 99_constructed.yml   después los grupos    │     │ 99_cmdb.py           al final los hosts    │
│                                            │     │                                            │
│ Resultado: 9 grupos                        │     │ Resultado: 3 grupos, sin aviso             │
└────────────────────────────────────────────┘     └────────────────────────────────────────────┘
```

El orden incorrecto imprimió tres grupos y ningún aviso. Pon primero el nombre del archivo que crea los hosts (`01_`) y al final el del archivo que se apoya en ellos (`99_`).

Dos detalles más sobre las carpetas. Primero, pon en la carpeta solo fuentes de inventario. Un `servers.json` puesto también allí se leyó como fuente de inventario y produjo avisos `Unable to parse ... servers.json as an inventory source`, y por eso el archivo de datos está un nivel más arriba. Segundo, una carpeta `group_vars/` dentro de la carpeta del inventario se aplica como siempre: un archivo `group_vars/web.yml` que definía `banner` dio esa variable a `web1` en la prueba.

### Genera hosts a partir de plantillas

El plugin `generator` crea hosts a partir de cada combinación de "capas". Va bien para esquemas de nombres. Crea el archivo con `touch`:

```bash
touch gen/generator.yml
```

Pega este contenido:

{% raw %}
```yaml
---
plugin: ansible.builtin.generator
hosts:
  name: "{{ operation }}-{{ application }}-{{ stage }}"
  parents:
    - name: "{{ stage }}"
      parents:
        - name: all_stages
    - name: "{{ application }}"
layers:
  operation:
    - build
    - launch
  application:
    - web
    - api
  stage:
    - dev
    - test
```
{% endraw %}

```bash
ansible-inventory -i gen/generator.yml --graph
```

Salida de ejemplo:

```text
@all:
  |--@ungrouped:
  |--@all_stages:
  |  |--@dev:
  |  |  |--build-web-dev
  |  |  |--build-api-dev
  |  |  |--launch-web-dev
  |  |  |--launch-api-dev
  |  |--@test:
  |  |  |--build-web-test
  |  |  |--build-api-test
  |  |  |--launch-web-test
  |  |  |--launch-api-test
  |--@web:
  |  |--build-web-dev
  |  |--build-web-test
  |  |--launch-web-dev
  |  |--launch-web-test
  |--@api:
  |  |--build-api-dev
  |  |--build-api-test
  |  |--launch-api-dev
  |  |--launch-api-test
```

Dos operaciones, dos aplicaciones y dos etapas dan ocho hosts, cada uno puesto en los grupos que describen las partes de su nombre.

### Escribe un plugin de inventario propio

Un script es el puente más rápido. Un plugin es mejor herramienta cuando la misma lógica se usa en muchos proyectos, necesita ajustes o debe estar documentada. Es una clase de Python en una carpeta llamada `inventory_plugins`. Crea el archivo con `touch`:

```bash
touch inventory_plugins/my_cmdb.py
```

Pega este contenido:

```python
from __future__ import annotations

DOCUMENTATION = r"""
name: my_cmdb
short_description: Read hosts, groups and variables from a small JSON file
description:
  - Reads a JSON list of servers and creates one host per entry.
  - Each server is added to a group named after its C(role).
options:
  plugin:
    description: Name of the plugin, always C(my_cmdb).
    required: true
    choices: ['my_cmdb']
  path:
    description: Path of the JSON file, relative to the inventory source file.
    required: true
"""

import json
import os

from ansible.errors import AnsibleParserError
from ansible.plugins.inventory import BaseInventoryPlugin


class InventoryModule(BaseInventoryPlugin):
    NAME = "my_cmdb"

    def verify_file(self, path):
        # Claim only files that look like ours, so other plugins can try the rest.
        valid = False
        if super().verify_file(path):
            if path.endswith(("my_cmdb.yml", "my_cmdb.yaml")):
                valid = True
        return valid

    def parse(self, inventory, loader, path, cache=True):
        super().parse(inventory, loader, path, cache)
        config = self._read_config_data(path)
        data_file = os.path.join(os.path.dirname(path), config["path"])
        try:
            with open(data_file) as fh:
                servers = json.load(fh)
        except (OSError, ValueError) as exc:
            raise AnsibleParserError("my_cmdb cannot read %s: %s" % (data_file, exc))

        for server in servers:
            name = server["name"]
            self.inventory.add_group(server["role"])
            self.inventory.add_host(name, group=server["role"])
            self.inventory.set_variable(name, "ansible_connection", "local")
            for key in ("env", "role", "app_port"):
                self.inventory.set_variable(name, key, server[key])
```

Las partes que importan:

- `NAME` es el nombre que se usa en la línea `plugin:`.
- `verify_file` dice qué archivos quiere este plugin. Devolver `False` para todo lo demás deja que los otros plugins prueben esos archivos.
- `parse` hace el trabajo. Lee los ajustes (`_read_config_data`) y luego llama a `add_group`, `add_host` y `set_variable` sobre `self.inventory`.
- `DOCUMENTATION` declara las opciones. Es lo que muestra `ansible-doc`, y es como Ansible sabe qué ajustes puede contener el archivo de configuración.

El archivo de fuente de un plugin es un pequeño archivo YAML con una línea `plugin:`. Créalo con `touch`:

```bash
touch my_cmdb.yml
```

Pega este contenido:

```yaml
---
plugin: my_cmdb
path: servers.json
```

Hay que decirle a Ansible dónde está la carpeta de tus plugins. La prueba usó un `ansible.cfg` en la carpeta del proyecto. Créalo con `touch`:

```bash
touch ansible.cfg
```

Pega este contenido:

```ini
[defaults]
inventory_plugins = ./inventory_plugins
lookup_plugins = ./lookup_plugins
```

```bash
ansible-inventory -i my_cmdb.yml --graph

ansible-doc -t inventory my_cmdb
```

Salida de ejemplo de `--graph`:

```text
@all:
  |--@ungrouped:
  |--@web:
  |  |--web1
  |  |--web2
  |--@db:
  |  |--db1
  |--@cache:
  |  |--cache1
```

Salida de ejemplo de `ansible-doc`:

```text
> INVENTORY my_cmdb (/home/devuser/17-inventory-demo/inventory_plugins/my_cmdb.py)

  Reads a JSON list of servers and creates one host per entry.
  Each server is added to a group named after its `role'.

OPTIONS (red indicates it is required):

   path    Path of the JSON file, relative to the inventory source file.

   plugin  Name of the plugin, always `my_cmdb'.
        choices: [my_cmdb]

NAME: my_cmdb
```

Sin ese ajuste, `ansible-inventory` imprimió `specifies unknown plugin 'my_cmdb'`, porque no busca en la carpeta actual. La carpeta de un plugin se encuentra de una de estas maneras:

```text
┌──────────────────────────────────┬────────────────────────────┬────────────────────────────────────────────────────────┐
│ Dónde está el archivo del plugin │ ¿Se encontró en la prueba? │ Notas                                                  │
╞══════════════════════════════════╪════════════════════════════╪════════════════════════════════════════════════════════╡
│ Carpeta junto al playbook        │ Sí (ansible-playbook)      │ Plugins de inventario, de filtro y de lookup.          │
├──────────────────────────────────┼────────────────────────────┼────────────────────────────────────────────────────────┤
│ Una ruta en ansible.cfg          │ Sí                         │ También sirve para ansible-inventory y ansible-doc.    │
├──────────────────────────────────┼────────────────────────────┼────────────────────────────────────────────────────────┤
│ Una variable de entorno          │ Sí                         │ ANSIBLE_INVENTORY_PLUGINS=... para una prueba puntual. │
└──────────────────────────────────┴────────────────────────────┴────────────────────────────────────────────────────────┘
```

Con un `path` incorrecto en el archivo de fuente, el fallo se nombra en el mensaje que escribiste:

```text
my_cmdb plugin: my_cmdb cannot read /home/jdoe/inventory-demo/bad/missing.json: [Errno 2] No such file or directory
```

No tienes que listar el plugin en `enable_plugins`: el plugin incluido `auto` lee la línea `plugin:` y carga el plugin que nombra, así que un plugin propio funciona con los ajustes por defecto. Definir `enable_plugins` solo hace falta para restringir qué plugins pueden ejecutarse.

### Escribe un plugin de filtro y uno de lookup

Los plugins no son solo para el inventario. El nombre de la carpeta le dice a Ansible qué es cada archivo:

```text
┌───────────────────┬───────────────────────┬──────────────────────┐
│ Carpeta           │ Tipo de plugin        │ Archivo escrito aquí │
╞═══════════════════╪═══════════════════════╪══════════════════════╡
│ inventory_plugins │ Plugins de inventario │ my_cmdb.py           │
├───────────────────┼───────────────────────┼──────────────────────┤
│ filter_plugins    │ Filtros de Jinja2     │ netfmt.py            │
├───────────────────┼───────────────────────┼──────────────────────┤
│ lookup_plugins    │ Funciones lookup()    │ cmdb.py              │
└───────────────────┴───────────────────────┴──────────────────────┘
```

Un filtro es una función de Python que puedes llamar en cualquier expresión Jinja2. Crea el archivo con `touch`:

```bash
touch filter_plugins/netfmt.py
```

Pega este contenido:

```python
class FilterModule:
    """Small custom filters."""

    def filters(self):
        return {"host_port": self.host_port}

    def host_port(self, host, app_port):
        return "%s:%s" % (host, app_port)
```

Un lookup obtiene datos cuando el play se ejecuta. Este devuelve los nombres de los servidores con un rol dado. Créalo con `touch`:

```bash
touch lookup_plugins/cmdb.py
```

Pega este contenido:

```python
from __future__ import annotations

DOCUMENTATION = r"""
name: cmdb
short_description: Return server names from servers.json by role
description:
  - Reads servers.json from the playbook directory and returns the names of the servers with the given role.
options:
  _terms:
    description: One or more roles.
    required: true
"""

import json
import os

from ansible.errors import AnsibleLookupError
from ansible.plugins.lookup import LookupBase


class LookupModule(LookupBase):
    def run(self, terms, variables=None, **kwargs):
        basedir = (variables or {}).get("playbook_dir", ".")
        try:
            with open(os.path.join(basedir, "servers.json")) as fh:
                servers = json.load(fh)
        except (OSError, ValueError) as exc:
            raise AnsibleLookupError("cmdb lookup cannot read servers.json: %s" % exc)
        result = []
        for role in terms:
            result.append([s["name"] for s in servers if s["role"] == role])
        return result
```

Un lookup recibe sus términos en `terms` y devuelve una lista con una entrada por término. Usa ambos en `plugins.yml`. Créalo con `touch`:

```bash
touch plugins.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Use a custom filter and a custom lookup
  hosts: web
  gather_facts: false
  tasks:
    - name: Build host:app_port with the filter
      ansible.builtin.debug:
        msg: "{{ inventory_hostname | host_port(app_port) }}"

    - name: Ask the lookup for the servers of two roles
      ansible.builtin.debug:
        msg: "web={{ lookup('cmdb', 'web') }} db={{ lookup('cmdb', 'db') }}"
      run_once: true
```
{% endraw %}

```bash
ansible-playbook -i inventory/01_cmdb.py plugins.yml | grep msg
```

Salida de ejemplo:

```text
    "msg": "web1:8080"
    "msg": "web2:8080"
    "msg": "web=['web1', 'web2'] db=['db1']"
```

Las carpetas del filtro y del lookup estaban junto al playbook, lo que basta para `ansible-playbook`. Para `ansible-doc`, el lookup necesitó la ruta `lookup_plugins` en `ansible.cfg`, y un bloque `DOCUMENTATION` con una `description`: sin una `description` de nivel superior, `ansible-doc -t lookup cmdb` falló con `Unable to retrieve documentation from 'cmdb' due to: 'description'`.

### Crea hosts y grupos mientras el play se ejecuta

A veces los hosts no existen hasta que el play los crea (un servidor recién construido), o quieres agrupar hosts existentes por algo que solo se conoce en tiempo de ejecución. Tres herramientas hacen esto, y todas duran una sola ejecución:

```text
┌─────────────────────────┬──────────────────────────────────────────────────────────────────────────────────────────────────────┬─────────────────────┐
│ Herramienta             │ Qué hace                                                                                             │ Dura                │
╞═════════════════════════╪══════════════════════════════════════════════════════════════════════════════════════════════════════╪═════════════════════╡
│ add_host                │ Agrega un host (y sus variables) al inventario en memoria.                                           │ Solo esta ejecución │
├─────────────────────────┼──────────────────────────────────────────────────────────────────────────────────────────────────────┼─────────────────────┤
│ group_by                │ Pone los hosts de un play en grupos con nombre tomado de una variable o un fact.                     │ Solo esta ejecución │
├─────────────────────────┼──────────────────────────────────────────────────────────────────────────────────────────────────────┼─────────────────────┤
│ meta: refresh_inventory │ Lee de nuevo todas las fuentes de inventario, para que aparezcan los cambios de la fuente de verdad. │ Solo esta ejecución │
└─────────────────────────┴──────────────────────────────────────────────────────────────────────────────────────────────────────┴─────────────────────┘
```

`dyn.yml` usa las dos primeras. Créalo con `touch`:

```bash
touch dyn.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Create hosts while the playbook runs
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Add three workers to the in-memory inventory
      ansible.builtin.add_host:
        name: "worker{{ item }}"
        groups: workers
        ansible_connection: local
        job_id: "{{ item }}"
      loop: [1, 2, 3]

- name: Use the new hosts
  hosts: workers
  gather_facts: false
  tasks:
    - name: Show who runs which job
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} runs job {{ job_id }}"

- name: Sort the existing hosts into groups by a variable
  hosts: web:db:cache
  gather_facts: false
  tasks:
    - name: Group by app_port
      ansible.builtin.group_by:
        key: "port_{{ app_port }}"

- name: Act on one of the new groups
  hosts: port_8080
  gather_facts: false
  tasks:
    - name: Show the members
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} listens on {{ app_port }}"
```
{% endraw %}

```bash
ansible-playbook -i inventory/01_cmdb.py dyn.yml | grep msg
```

Salida de ejemplo:

```text
    "msg": "worker1 runs job 1"
    "msg": "worker2 runs job 2"
    "msg": "worker3 runs job 3"
    "msg": "web1 listens on 8080"
    "msg": "web2 listens on 8080"
```

La tercera herramienta recarga el inventario en medio de una ejecución. Un primer play registra un servidor nuevo en la fuente de verdad, y luego `meta: refresh_inventory` hace que Ansible lea todas las fuentes otra vez. Esta prueba usó una copia del script y de `servers.json` en una carpeta llamada `refresh`, para que los datos principales no se tocaran.

Crea primero las copias. `cp -p` conserva el bit de ejecución, y el script va en `refresh/inventory/`, así que su `../servers.json` encuentra `refresh/servers.json`:

```bash
mkdir -p refresh/inventory

cp -p inventory/01_cmdb.py refresh/inventory/

cp servers.json refresh/
```

Crea `refresh.yml` con `touch` y luego pega este contenido:

```bash
touch refresh.yml
```

{% raw %}
```yaml
---
- name: Add a server to the source of truth, then reload the inventory
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Show the web servers before
      ansible.builtin.debug:
        msg: "{{ groups['web'] }}"

    - name: Register a new web server in the JSON file
      ansible.builtin.shell: |
        python3 - <<'PY'
        import json
        p = "refresh/servers.json"
        d = json.load(open(p))
        if not any(s["name"] == "web3" for s in d):
            d.append({"name": "web3", "role": "web", "env": "prod", "app_port": 8080})
            json.dump(d, open(p, "w"), indent=2)
            print("added")
        PY
      register: add
      changed_when: "'added' in add.stdout"

    - name: Reload the inventory
      ansible.builtin.meta: refresh_inventory

    - name: Show the web servers after
      ansible.builtin.debug:
        msg: "{{ groups['web'] }}"
```
{% endraw %}

```bash
ansible-playbook -i refresh/inventory/01_cmdb.py refresh.yml
```

Salida de ejemplo (las tareas debug):

```text
TASK [Show the web servers before] *********************************************
ok: [localhost] => {
    "msg": [
        "web1",
        "web2"
    ]
}

...

TASK [Show the web servers after] **********************************************
ok: [localhost] => {
    "msg": [
        "web1",
        "web2",
        "web3"
    ]
}
```

Antes de la recarga, `groups['web']` tenía dos hosts. Después, un tercero. La protección `if not any(...)` hace idempotente el registro: una segunda ejecución imprimió `changed=0`.

## Verificación

Comprueba un inventario antes de confiar en él:

```bash
ansible-inventory -i inventory --graph

ansible-inventory -i inventory --host web1

ansible -i inventory 'high_ports:!tier_cache' --list-hosts
```

El grafo debe mostrar los grupos que esperas, `--host` debe mostrar las variables que esperas, y el último comando debe listar exactamente los hosts que querrías que un play toque (aquí `web1` y `web2`). Ejecuta un módulo inofensivo contra un grupo (`ansible -i inventory db -m ansible.builtin.ping`) para comprobar que los hosts son alcanzables, no solo que aparecen en la lista.

## Advertencias

- **Ejecuta la fuente a mano.** Un script, y la fuente de datos de un plugin, deben funcionar solos antes de que Ansible los lea. La mayoría de los fallos son del script, no de Ansible.
- **Un script roto puede parecer un inventario que funciona.** Si la salida no es JSON, el plugin `ini` puede leer el propio script, como se mostró arriba. Un host con el nombre de una línea de Python es la señal.
- **Devuelve siempre `_meta`.** Sin él, Ansible llama al script una vez por host con `--host NAME`. Eso es comportamiento documentado, y no se midió aquí. Con una API lenta, hace lento el inicio de cada ejecución.
- **Mantén los archivos de datos fuera de la carpeta del inventario.** Cada archivo de la carpeta se prueba como fuente de inventario y produce avisos.
- **Los nombres de archivo fijan el orden.** `constructed` debe ir después de las fuentes que crean los hosts. El orden incorrecto es silencioso: ningún error, solo grupos faltantes. Numera tus archivos (`01_`, `99_`).
- **No escribas credenciales en el código.** Un script o plugin que llama a una API necesita un token. Léelo de una variable de entorno o de una herramienta de secretos, nunca lo escribas en el archivo, y nunca lo imprimas. La salida de `--list` la muestra `ansible-inventory` y puede terminar en los registros.
- **Una fuente dinámica cuesta tiempo en cada ejecución.** Cada llamada a `ansible` o `ansible-playbook` vuelve a ejecutar el script o a llamar a la API. Los plugins de inventario de nube pueden guardar su resultado en caché, y un script puede escribir su propio archivo de caché. La caché no se probó aquí. Mantén corta la vida de la caché, o planificarás contra los servidores de ayer.
- **Los hosts de `add_host` y `group_by` desaparecen al terminar la ejecución.** Viven en memoria. Si otra ejecución los necesita, deben existir en la fuente real.
- **`strict: false` esconde errores.** Es cómodo con `constructed`, pero un error tipográfico en el nombre de una variable puede dejar un grupo vacío sin ningún error. Usa `strict: true` mientras construyes el archivo, y relájalo después.
- **Un plugin es código que se ejecuta en tu máquina de control.** Instala solo plugins de inventario, de lookup o de filtro que hayas leído, de fuentes en las que confíes.
- **Documenta tus plugins.** Sin un bloque `DOCUMENTATION`, `ansible-doc` no tiene nada que mostrar. Un lookup cuyo bloque no tenía `description` hizo fallar a `ansible-doc`.

## Referencias

Documentacion de Ansible:

- [trabajar con inventario dinámico](https://docs.ansible.com/ansible/latest/inventory_guide/intro_dynamic_inventory.html)
- [desarrollo de plugins de inventario](https://docs.ansible.com/ansible/latest/dev_guide/developing_inventory.html)
- [el plugin de inventario constructed](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/constructed_inventory.html)
- [el plugin de inventario generator](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/generator_inventory.html)
- [el módulo add_host](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/add_host_module.html)
- [el módulo group_by](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/group_by_module.html)
- [desarrollo de plugins](https://docs.ansible.com/ansible/latest/dev_guide/developing_plugins.html)

[Return to main page]({{site.baseurl}}/)
