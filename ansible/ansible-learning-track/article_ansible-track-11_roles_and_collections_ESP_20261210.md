---

layout: default
title: P11 - Roles y colecciones
permalink: /roles-collections-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 11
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

## Roles y colecciones en Ansible

<!-- Thu 2026Dec10 16:10:12 PST  
Tags ......: ansible, roles, collections, galaxy, requirements, ansible-galaxy, fqcn, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (los ejemplos se ejecutaron con ansible-core 2.16.3 en Ubuntu 24.04)   -->

Cómo empaquetar tareas, plantillas, archivos y variables en un rol reutilizable, aplicarlo desde un playbook, sobrescribir sus ajustes de forma segura e instalar roles y colecciones desde Ansible Galaxy. Esta es la parte 11 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 a 10 de esta ruta, en particular:
  - [Explicación de la precedencia de variables en Ansible](article_ansible-track-04_variable_precedence_explained_ESP_20261122.md)
  - [Plantillas Jinja2 y filtros en Ansible](article_ansible-track-09_jinja2_templates_and_filters_ESP_20261210.md)
  - [Handlers, bucles e includes en Ansible](article_ansible-track-10_handlers_loops_and_includes_ESP_20261210.md)
- `ansible-core` 2.x instalado, con el comando `ansible-galaxy`.
- Una carpeta de trabajo para esta parte, con su propio inventario. Los ejemplos usan el grupo `[db]`, un solo host, para que la salida sea fácil de seguir. Crea la carpeta, entra en ella y crea `inventory.ini`:

```bash
mkdir roles-demo

cd roles-demo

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

Los includes (parte 10) dividen un playbook en archivos. Un **rol** va más lejos: es una carpeta con una estructura fija que agrupa todo lo que necesita un trabajo, de modo que varios playbooks, o varios equipos, lo reutilicen por su nombre. Una **colección** es el nivel siguiente: un paquete que puede contener muchos roles junto con módulos y plugins, publicado bajo un `namespace.name`.

```text
┌────────────────┐ ┌────────────────┐ ┌────────────────┐ ┌────────────────┐
│ tasks/         │ │ defaults/      │ │ templates/     │ │ handlers/      │
│ qué hacer      │ │ sobrescribible │ │ archivos .j2   │ │ reacciones     │
└────────┬───────┘ └────────┬───────┘ └────────┬───────┘ └────────┬───────┘
         │                  │                  │                  │
         ▼                  ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ roles/webapp                                                            │
│ una unidad que un play aplica a hosts                                   │
└─────────────────────────────────────────────────────────────────────────┘
```

Cómo se relacionan los tres niveles:

```text
┌──────────────────┬──────────────────────────────────────────┬─────────────────────────────────┐
│ Unidad           │ Qué contiene                             │ Cómo te refieres a ella         │
╞══════════════════╪══════════════════════════════════════════╪═════════════════════════════════╡
│ Rol              │ tareas, plantillas, archivos y variables │ Se llama por nombre en un play: │
│                  │ para un trabajo                          │ roles: [webapp]                 │
├──────────────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ Colección        │ Roles, módulos, plugins y playbooks,     │ Se llama por nombre completo:   │
│                  │ distribuidos juntos bajo namespace.name  │ community.general.ini_file      │
├──────────────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ requirements.yml │ Una lista de los roles y colecciones     │ Se instala con                  │
│                  │ que necesita un proyecto                 │ ansible-galaxy ... install -r   │
└──────────────────┴──────────────────────────────────────────┴─────────────────────────────────┘
```

Todos los módulos que has usado hasta ahora, como `ansible.builtin.copy`, viven en una colección (aquí `ansible.builtin`). Por eso los módulos se escriben con su nombre completo de colección, el **FQCN**.

## Procedimiento

### Crea el esqueleto de un rol

`ansible-galaxy role init` crea la estructura estándar. Ejecútalo dentro de una carpeta `roles/` junto a tus playbooks:

```bash
mkdir -p roles

ansible-galaxy role init roles/webapp
```

Salida de ejemplo:

```text
- Role roles/webapp was created successfully
```

```bash
find roles/webapp | sort
```

Salida de ejemplo:

```text
roles/webapp
roles/webapp/README.md
roles/webapp/defaults
roles/webapp/defaults/main.yml
roles/webapp/files
roles/webapp/handlers
roles/webapp/handlers/main.yml
roles/webapp/meta
roles/webapp/meta/main.yml
roles/webapp/tasks
roles/webapp/tasks/main.yml
roles/webapp/templates
roles/webapp/tests
roles/webapp/tests/inventory
roles/webapp/tests/test.yml
roles/webapp/vars
roles/webapp/vars/main.yml
```

Para qué sirve cada parte:

```text
┌─────────────────────┬─────────────────────────────────────────────────────────────────────┐
│ Ruta dentro del rol │ Propósito                                                           │
╞═════════════════════╪═════════════════════════════════════════════════════════════════════╡
│ tasks/main.yml      │ La lista de tareas. Se ejecuta cuando se aplica el rol.             │
│                     │ Es el único archivo obligatorio.                                    │
├─────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ handlers/main.yml   │ Handlers que notifican las tareas del rol.                          │
├─────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ defaults/main.yml   │ Valores por defecto de las variables del rol.                       │
│                     │ Precedencia más baja, así que quien lo llama puede sobrescribirlos. │
├─────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ vars/main.yml       │ Valores internos del rol. Precedencia alta,                         │
│                     │ así que quien lo llama no puede sobrescribirlos sin querer.         │
├─────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ files/              │ Archivos estáticos, que copy y módulos similares                    │
│                     │ encuentran por nombre.                                              │
├─────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ templates/          │ Plantillas Jinja2, que el módulo template                           │
│                     │ encuentra por nombre.                                               │
├─────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ meta/main.yml       │ Autor, licencia, plataformas compatibles y                          │
│                     │ dependencias del rol.                                               │
├─────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ tests/              │ Un inventario y un playbook de muestra para probar el rol.          │
├─────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ README.md           │ Cómo usar el rol: variables y ejemplos.                             │
└─────────────────────┴─────────────────────────────────────────────────────────────────────┘
```

Ansible lee por sí solo el `main.yml` de cada una de estas carpetas. Solo `tasks/main.yml` es obligatorio, así que un rol mínimo puede tener una carpeta con un archivo.

### Rellena el rol

El rol de abajo crea un directorio, copia un banner, renderiza un archivo de configuración y recarga cuando el archivo cambia. Reemplaza los archivos generados por estos.

`roles/webapp/defaults/main.yml`: ajustes que se espera que quien lo llama cambie.

```yaml
---
webapp_name: shop
webapp_port: 8080
webapp_dir: /tmp/t11-webapp
webapp_features:
  - search
  - cart
```

`roles/webapp/vars/main.yml`: valores que pertenecen al propio rol.

{% raw %}
```yaml
---
webapp_conf_name: "{{ webapp_name }}.conf"
```
{% endraw %}

`roles/webapp/tasks/main.yml`:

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
    src: banner.txt
    dest: "{{ webapp_dir }}/banner.txt"
    mode: "0644"

- name: Render the configuration
  ansible.builtin.template:
    src: app.conf.j2
    dest: "{{ webapp_dir }}/{{ webapp_conf_name }}"
    mode: "0644"
  notify: Reload webapp
```
{% endraw %}

`roles/webapp/handlers/main.yml`:

{% raw %}
```yaml
---
- name: Reload webapp
  ansible.builtin.debug:
    msg: "reloading {{ webapp_name }} on {{ inventory_hostname }}"
```
{% endraw %}

Crea los dos archivos que `role init` no genera con `touch`:

```bash
touch roles/webapp/files/banner.txt roles/webapp/templates/app.conf.j2
```

`roles/webapp/files/banner.txt`:

```text
Welcome to the shop
```

`roles/webapp/templates/app.conf.j2`:

{% raw %}
```jinja
# {{ ansible_managed }}
name = {{ webapp_name }}
port = {{ webapp_port }}
features = {{ webapp_features | join(',') }}
```
{% endraw %}

`roles/webapp/meta/main.yml`: repone el contenido con el de abajo.

```yaml
---
galaxy_info:
  author: jdoe
  description: Install and configure a small web application
  license: MIT
  min_ansible_version: "2.14"
  platforms:
    - name: Ubuntu
      versions: [all]
  galaxy_tags: [web, demo]
dependencies: []
```

Dentro de un rol, `src: banner.txt` se busca en la carpeta `files/` del propio rol y `src: app.conf.j2` en su carpeta `templates/`. No escribes el nombre de la carpeta.

Antepón el nombre del rol a cada variable del rol por ejemplo (`webapp_port`, no `port`). Los roles comparten un único espacio de nombres de variables con el play y entre sí, y un nombre corto puede chocar con otra cosa.

### Aplica el rol desde un playbook

Crea el archivo con `touch`:

```bash
touch site.yml
```

Pega este contenido:

```yaml
---
- name: Apply the webapp role
  hosts: db
  gather_facts: false
  roles:
    - webapp
```

```bash
ansible-playbook -i inventory.ini site.yml
```

Salida de ejemplo:

```text
PLAY [Apply the webapp role] ***************************************************

TASK [webapp : Create the application directory] *******************************
changed: [db1]

TASK [webapp : Install the static banner] **************************************
changed: [db1]

TASK [webapp : Render the configuration] ***************************************
changed: [db1]

RUNNING HANDLER [webapp : Reload webapp] ***************************************
ok: [db1] => {
    "msg": "reloading shop on db1"
}

PLAY RECAP *********************************************************************
db1                        : ok=4    changed=3    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

El nombre de cada tarea lleva como prefijo el nombre del rol (`webapp : ...`), lo que facilita la lectura de salidas largas. Lee el resultado y ejecuta el playbook otra vez:

```bash
cat /tmp/t11-webapp/shop.conf

ansible-playbook -i inventory.ini site.yml
```

Salida de ejemplo:

```text
# Ansible managed
name = shop
port = 8080
features = search,cart
```

La segunda ejecución informa `ok=3  changed=0` y no se ejecuta ningún handler, porque el rol es idempotente: cada tarea describe un estado.

### Sobrescribe los ajustes de un rol

Quien llama cambia el comportamiento de un rol definiendo sus variables. La forma más simple es `vars:` en la entrada del rol. Crea el archivo con `touch`:

```bash
touch override.yml
```

Pega este contenido:

```yaml
---
- name: Override role defaults
  hosts: db
  gather_facts: false
  roles:
    - role: webapp
      vars:
        webapp_name: blog
        webapp_port: 9000
        webapp_dir: /tmp/t11-blog
```

```bash
ansible-playbook -i inventory.ini override.yml
```

```bash
cat /tmp/t11-blog/blog.conf
```

Salida de ejemplo:

```text
# Ansible managed
name = blog
port = 9000
features = search,cart
```

Cambiaron el nombre, el puerto y el directorio, y `webapp_features` conservó su valor por defecto. Ese es el propósito de `defaults/`: un conjunto completo y funcional de valores que quien llama puede reemplazar en parte.

Dónde se define un valor decide quién gana. Para un rol, el orden es:

```text
┌─────────────────┬──────────────────────────────────────┬─────────────────────────────────┐
│ Rango           │ Dónde se define el valor             │ Ejemplo del laboratorio         │
╞═════════════════╪══════════════════════════════════════╪═════════════════════════════════╡
│ 1 (la más baja) │ defaults/main.yml del rol            │ webapp_port: 8080               │
├─────────────────┼──────────────────────────────────────┼─────────────────────────────────┤
│ 2               │ vars: del play, o vars: junto al rol │ webapp_port: 7000               │
├─────────────────┼──────────────────────────────────────┼─────────────────────────────────┤
│ 3               │ vars/main.yml del rol                │ webapp_conf_name                │
├─────────────────┼──────────────────────────────────────┼─────────────────────────────────┤
│ 4 (la más alta) │ -e en la línea de comandos           │ -e webapp_conf_name=forced.conf │
└─────────────────┴──────────────────────────────────────┴─────────────────────────────────┘
```

El laboratorio muestra las filas 2 y 3. Un play que define `webapp_port: 7000` y también `webapp_conf_name: from-play.conf` mientras usa el rol:

```yaml
---
- name: Play vars versus role vars
  hosts: db
  gather_facts: false
  vars:
    webapp_conf_name: from-play.conf
    webapp_port: 7000
    webapp_dir: /tmp/t11-prec
  roles:
    - webapp
```

produjo el archivo `shop.conf` (no `from-play.conf`) con `port = 7000`:

```text
# Ansible managed
name = shop
port = 7000
features = search,cart
```

La variable del play venció al valor por defecto (`port` es 7000), pero perdió frente al `vars/main.yml` del propio rol (el nombre siguió siendo `shop.conf`). Las variables extra ganan a ambos: `-e webapp_conf_name=forced.conf` creó `forced.conf`. Esta es la razón para dejar en `defaults/` todo lo que quien llama deba poder cambiar libremente, y en `vars/` solo las partes internas del rol.

### Usa un rol en medio de una lista de tareas

`roles:` se ejecuta antes de las tareas propias del play. Cuando un rol debe ejecutarse en un punto concreto, llámalo como tarea. `import_role` es estático; `include_role` es dinámico y puede ser condicional o repetirse en un loop:

```text
┌───────────────────┬──────────────────────────────────────┬─────────────────────────┬───────────────────────────────────────┐
│ Forma             │ Se ejecuta                           │ ¿Se lee antes del play? │ Úsalo para                            │
╞═══════════════════╪══════════════════════════════════════╪═════════════════════════╪═══════════════════════════════════════╡
│ roles: en el play │ Antes de las tareas propias del play │ Sí (estático)           │ La forma habitual: un play            │
│                   │                                      │                         │ que es una lista de roles.            │
├───────────────────┼──────────────────────────────────────┼─────────────────────────┼───────────────────────────────────────┤
│ import_role       │ En ese punto de tasks:               │ Sí (estático)           │ Un rol en medio de una                │
│                   │                                      │                         │ lista de tareas.                      │
├───────────────────┼──────────────────────────────────────┼─────────────────────────┼───────────────────────────────────────┤
│ include_role      │ En ese punto de tasks:               │ No (dinámico)           │ Elegir el rol en tiempo de ejecución, │
│                   │                                      │                         │ o recorrer roles con un loop.         │
└───────────────────┴──────────────────────────────────────┴─────────────────────────┴───────────────────────────────────────┘
```

Crea el archivo con `touch`:

```bash
touch tasks_mix.yml
```

Pega este contenido:

```yaml
---
- name: Roles inside tasks
  hosts: db
  gather_facts: false
  tasks:
    - name: Before the role
      ansible.builtin.debug:
        msg: "step one"

    - name: Static role use
      ansible.builtin.import_role:
        name: webapp
      vars:
        webapp_dir: /tmp/t11-import

    - name: Dynamic role use, only when asked
      ansible.builtin.include_role:
        name: webapp
      vars:
        webapp_dir: /tmp/t11-include
      when: deploy_blog | default(false) | bool
```

Sin variables extra, la llamada dinámica se omite. Con `-e deploy_blog=true` se ejecuta, y los nombres de las tareas muestran ambos usos (salida recortada a las líneas de tarea y de resultado):

```bash
ansible-playbook -i inventory.ini tasks_mix.yml -e deploy_blog=true
```

Salida de ejemplo:

```text
TASK [Before the role] *********************************************************
TASK [webapp : Create the application directory] *******************************
changed: [db1]
TASK [webapp : Install the static banner] **************************************
changed: [db1]
TASK [webapp : Render the configuration] ***************************************
changed: [db1]
TASK [Dynamic role use, only when asked] ***************************************
TASK [webapp : Create the application directory] *******************************
changed: [db1]
TASK [webapp : Install the static banner] **************************************
changed: [db1]
TASK [webapp : Render the configuration] ***************************************
changed: [db1]
RUNNING HANDLER [webapp : Reload webapp] ***************************************
```

La ejecucion dinamica del role no se da a lugar cuando deploy_blog no se define.

```bash
ansible-playbook -i inventory.ini tasks_mix.yml
```

Salida de ejemplo:

```text
TASK [Before the role] *********************************************************
ok: [db1] => {
    "msg": "step one"
}
TASK [webapp : Create the application directory] ********************************
changed: [db1]
TASK [webapp : Install the static banner] ***************************************
changed: [db1]
TASK [webapp : Render the configuration] ***************************************
changed: [db1]
TASK [Dynamic role use, only when asked] ***************************************
skipping: [db1]
RUNNING HANDLER [webapp : Reload webapp] ***************************************
ok: [db1] => {
    "msg": "reloading shop on db1"
}
```

El handler aparece una sola vez, al final, aunque el rol se usó dos veces.

### Haz que un rol dependa de otro

Un rol puede requerir otro en `meta/main.yml`. Ansible ejecuta entonces primero la dependencia. Toma un rol `common` con una tarea y un rol `app2`:

```yaml
---
dependencies:
  - role: common
```

Ambos se aplican en el play, incluso `common`, que ya es una dependencia:

```yaml
  roles:
    - app2
    - common
```

Salida de ejemplo:

```text
TASK [common : Common step] ****************************************************
ok: [db1] => {
    "msg": "common role runs first on db1"
}
TASK [app2 : App2 step] ********************************************************
ok: [db1] => {
    "msg": "app2 role runs second"
}
```

`common` se ejecutó una vez, y antes que `app2`. Por defecto, un rol que aparece varias veces con los mismos parámetros se ejecuta solo una vez. Mantén pocas dependencias: ocultan lo que un play realmente hace.

### Instala desde Galaxy

**Colecciones.** Muchos módulos viven en colecciones.

Un proyecto no debe depender de lo que casualmente esté instalado en la máquina. Fija lo que necesita en `requirements.yml`. Crea el archivo con `touch`:

```bash
touch requirements.yml
```

Pega este contenido:

```yaml
---
collections:
  - name: community.general
    version: "9.5.0"
roles:
  - name: ansible-lockdown.ubuntu22_cis
    version: 3.2.0
```

> **ADVERTENCIA: Los roles de endurecimiento cambian el sistema.** `ansible-lockdown.ubuntu22_cis` aplica la configuración de los benchmarks CIS (SSH, PAM, permisos de archivos, servicios). Aquí solo se instala para que puedas leerlo. No lo ejecutes en una máquina que uses hasta haber revisado sus variables y probado en un host desechable.

Nota: la instalación es pequeña. Descarga un archivo comprimido desde GitHub y se descomprime en unos 1,1 MB en 141 archivos.

Instala las colecciones en una carpeta `collections/` junto al playbook, que Ansible busca primero, y los roles en `roles/`:

```bash
ansible-galaxy collection install -r requirements.yml -p ./collections

ansible-galaxy role install -r requirements.yml -p ./roles
```

Salida de ejemplo:

```text
Starting galaxy collection install process
Process install dependency map
Starting collection install process
Installing 'community.general:9.5.0' to '.../collections/ansible_collections/community/general'
community.general:9.5.0 was installed successfully
```

```text
Starting galaxy role install process
- downloading role 'ubuntu22_cis', owned by ansible-lockdown
- downloading role from https://github.com/ansible-lockdown/ubuntu22-cis/archive/3.2.0.tar.gz
- extracting ansible-lockdown.ubuntu22_cis to .../roles/ansible-lockdown.ubuntu22_cis
- ansible-lockdown.ubuntu22_cis (3.2.0) was installed successfully
```

Lista las colecciones de esa carpeta:

```bash
ansible-galaxy collection list community.general -p ./collections
```

Salida de ejemplo:

```text
# /home/jdoe/roles-demo/collections/ansible_collections
Collection        Version
----------------- -------
community.general 9.5.0
```

Ansible advierte que `./collections` no está en las rutas de colecciones configuradas. Eso es cierto para el comando `ansible-galaxy`, pero una carpeta `collections/` **junto al playbook** siempre se busca. Comprueba qué copia usa un playbook. Crea el playbook con `touch`:

```bash
touch usecoll.yml
```

Pega este contenido:

```yaml
---
- name: Use a module from a collection
  hosts: db
  gather_facts: false
  tasks:
    - name: Set a value in an INI file
      community.general.ini_file:
        path: /tmp/t11-app.ini
        section: server
        option: port
        value: "8080"
        mode: "0644"
```

Ejecútalo con `-vvv`:

```bash
ansible-playbook -i inventory.ini usecoll.yml -vvv
```

Salida de ejemplo (filtrada a una línea):

```text
Using module file .../collections/ansible_collections/community/general/plugins/modules/ini_file.py
```

El módulo vino de la carpeta `collections/` junto al playbook, que contiene la versión fijada en `requirements.yml` (9.5.0).

Fíjate en el FQCN `community.general.ini_file`. Lista los roles de una carpeta con `ansible-galaxy role list -p ./roles`:

```text
# .../roles
- webapp, (unknown version)
- ansible-lockdown.ubuntu22_cis, 3.2.0
```

### Empieza tu propia colección

`ansible-galaxy collection init` crea el esqueleto de una colección que quieres compartir dentro de tu organización:

```bash
ansible-galaxy collection init mycompany.tools --init-path ./collections-src
```

Salida de ejemplo:

```text
- Collection mycompany.tools was created successfully
```

Crea `galaxy.yml` (nombre, versión, autores, dependencias), `meta/runtime.yml`, una carpeta `plugins/` para módulos y filtros, una carpeta `roles/` y una carpeta `docs/`. Pon los roles en `roles/`, construye con `ansible-galaxy collection build` e instala el archivo resultante como cualquier otra colección. Los roles de una colección se llaman por su nombre completo: `mycompany.tools.webapp`.

## Verificación

Comprueba el rol y el playbook sin cambiar nada más allá de la primera ejecución:

```bash
ansible-playbook -i inventory.ini site.yml --syntax-check

ansible-playbook -i inventory.ini site.yml --list-tasks

ansible-playbook -i inventory.ini site.yml
```

La comprobación de sintaxis imprime `playbook: site.yml`, y `--list-tasks` enumera las tres tareas del rol con el prefijo `webapp : `. Una segunda ejecución de `site.yml` debe informar `changed=0`.

## Advertencias

- **Antepón el nombre del rol a las variables del rol.** Los roles no tienen variables privadas. Un `port` en un rol puede ser reemplazado en silencio por un `port` definido en cualquier otro lugar.
- **`vars/main.yml` no es para ajustes.** Tiene más precedencia que las variables del play, así que quien llama no puede cambiarlo con `vars:`. Úsalo solo para valores derivados o internos. Pon cada ajuste en `defaults/main.yml`.
- **`roles:` se ejecuta antes de `tasks:`.** Si un play tiene ambos, los roles van primero. Usa `import_role` o `include_role` para situar un rol entre tareas.
- **Un rol se aplica a todos los hosts del play.** Elige los hosts en el play, no dentro del rol.
- **No edites un rol que instalaste desde Galaxy.** La siguiente instalación sobrescribe tu cambio. Sobrescribe con variables, o copia el rol a tu propio repositorio y hazte cargo de él.
- **Fija las versiones en `requirements.yml`.** `name: community.general` sin versión instala la más reciente del momento. Una versión fija o un rango mantiene las ejecuciones repetibles.
- **Averigua qué copia se usa.** Una carpeta `collections/` junto al playbook gana a la instalación del sistema. Comprueba con `-vvv` o con `ansible-galaxy collection list -p ./collections` cuando el comportamiento difiera entre máquinas.
- **Las dependencias se ejecutan una vez.** Un rol nombrado dos veces en un play, o como dependencia de dos roles, se ejecuta una vez salvo que reciba parámetros distintos o `allow_duplicates: true`.
- **Revisa los roles de terceros antes de usarlos.** Un rol se ejecuta con los privilegios que le des al play. Lee primero las tareas de un rol de Galaxy, y fija su versión.
- **El paquete ansible-core incluye solo `ansible.builtin`.** El paquete comunitario `ansible` agrega muchas colecciones encima, y por eso `community.general` suele estar presente con él. En una máquina con solo `ansible-core`, instala lo que uses.

## Referencias

Documentacion de Ansible:

- [Roles](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_reuse_roles.html)
- [Using collections](https://docs.ansible.com/ansible/latest/collections_guide/index.html)
- [Ansible Galaxy](https://docs.ansible.com/ansible/latest/galaxy/user_guide.html)
- [Developing collections](https://docs.ansible.com/ansible/latest/dev_guide/developing_collections.html)
- [Using variables (precedencia)](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_variables.html)

[Return to main page]({{site.baseurl}}/)
