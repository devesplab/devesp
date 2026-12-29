---
layout: default
title: P8 - Comandos ad hoc y facts
permalink: /adhoc-facts-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 8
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

## Comandos ad hoc y facts en Ansible

<!-- Thu 2026Dec10 13:39:22 PST  
Tags ......: ansible, ad-hoc, facts, setup, set_fact, local-facts, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (los ejemplos se ejecutaron con ansible-core 2.16.3 en Ubuntu 24.04)   -->

Cómo ejecutar una sola tarea en muchos hosts sin escribir un playbook (un comando ad hoc), y cómo leer, usar y ampliar los facts que Ansible recopila de cada host. Esta es la parte 8 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 y 3 de esta ruta: 
    - [Tu primer playbook de Ansible](article_ansible-track-02_your_first_ansible_playbook_ESP_20261122.md)
    - [Fundamentos del inventario de Ansible: hosts, grupos, group_vars y host_vars](article_ansible-track-03_ansible_inventory_basics_ESP_20261122.md).
- `ansible-core` 2.x instalado.
- Una carpeta de trabajo para esta parte, con su propio inventario. El inventario contiene dos hosts web y un host de base de datos, todos con `ansible_connection=local`, de modo que todos los ejemplos se ejecutan en una sola máquina. Crea la carpeta, entra en ella y crea `inventory.ini`:

```bash
mkdir adhoc-demo

cd adhoc-demo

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

Un playbook es la herramienta adecuada para el trabajo que se repite. A veces solo necesitas una acción rápida: comprobar que todos los hosts responden, leer un archivo, reiniciar un servicio. Un **comando ad hoc** ejecuta un módulo, una vez, en los hosts que elijas, y no guarda nada después.

```text
ansible web -i inventory.ini -m ansible.builtin.ping
```

La línea de comandos tiene cinco partes:

```text
┌──────────┐ ┌───────┐ ┌──────────────┐ ┌─────────┐ ┌────────────┐
│ ansible  │ │ web   │ │ -i hosts.ini │ │ -m ping │ │ -a "..."   │
│ programa │ │ hosts │ │ inventario   │ │ módulo  │ │ argumentos │
└──────────┘ └───────┘ └──────────────┘ └─────────┘ └────────────┘
```

Los **facts** son datos que Ansible recopila de cada host antes de que se ejecuten las tareas de un play: el sistema operativo, el número de CPU, la memoria, las interfaces de red y más. Los reúne el módulo `setup` y se guardan por host, de modo que una tarea puede decidir según lo que el host realmente es, y no según lo que tú supusiste.

## Procedimiento

### Comprueba que los hosts responden

El módulo `ping` no envía un paquete ICMP. Se conecta al host, ejecuta un pequeño fragmento de Python y devuelve `pong`. Un `pong` significa que la conexión, el inicio de sesión y Python funcionan:

```bash
ansible all -i inventory.ini -m ansible.builtin.ping
```

Salida de ejemplo (se muestra un host, recortada):

```text
web1 | SUCCESS => {
    "ansible_facts": {
        "discovered_interpreter_python": "/usr/bin/python3"
    },
    "changed": false,
    "ping": "pong"
}
```

El patrón que sigue a `ansible` elige los hosts: `all`, un grupo como `web`, o el nombre de un host. Para ver qué hosts selecciona un patrón sin ejecutar nada:

```bash
ansible all -i inventory.ini --list-hosts
```

Salida de ejemplo:

```text
  hosts (3):
    web1
    web2
    db1
```

Los hosts responden sin un orden fijo, porque Ansible trabaja en varios al mismo tiempo, así que los bloques pueden llegar en cualquier orden. Cada host imprime su propio bloque:

```bash
ansible web -i inventory.ini -m ansible.builtin.ping
```

Salida de ejemplo (abreviada):

```text
web2 | SUCCESS => {
    "ansible_facts": {...},
    "changed": false,
    "ping": "pong"
}
web1 | SUCCESS => {
    "ansible_facts": {...},
    "changed": false,
    "ping": "pong"
}
```

Las guías antiguas usan `-o` para una línea por host. ansible-core 2.20 muestra una advertencia de obsolescencia para esa opción y planea eliminarla en la versión 2.23, por eso este track no la usa.

### Ejecuta un comando en todos los hosts

`-m ansible.builtin.command` es el módulo predeterminado, así que basta con `-a`, pero nombrar el módulo hace que la línea se lea mejor:

```bash
ansible all -i inventory.ini -m ansible.builtin.command -a 'uptime'
```

Salida de ejemplo:

```text
web1 | CHANGED | rc=0 >>
 02:34:29 up 3 days,  1:16,  3 users,  load average: 0.05, 0.14, 0.16
db1 | CHANGED | rc=0 >>
 02:34:29 up 3 days,  1:16,  3 users,  load average: 0.05, 0.14, 0.16
web2 | CHANGED | rc=0 >>
 02:34:29 up 3 days,  1:16,  3 users,  load average: 0.05, 0.14, 0.16
```

Aquí `CHANGED` no significa que el host se haya modificado. El módulo `command` no puede saber si un comando cambió algo, así que siempre informa `CHANGED`. Módulos como `copy` y `file` comparan el estado real e informan con exactitud, como verás más abajo.

### Elige entre command, shell y raw

Tres módulos ejecutan comandos y se diferencian en algo importante: si interviene un shell.

```text
┌─────────┬────────────────┬──────────────────────────┬─────────────────────────────────────────────────────────────────┐
│ Módulo  │ ¿Usa un shell? │ Pipes, redirecciones, && │ Úsalo para                                                      │
╞═════════╪════════════════╪══════════════════════════╪═════════════════════════════════════════════════════════════════╡
│ command │ no             │ no funcionan             │ un programa simple con argumentos; la opción segura por defecto │
├─────────┼────────────────┼──────────────────────────┼─────────────────────────────────────────────────────────────────┤
│ shell   │ sí             │ funcionan                │ pipes, redirecciones, variables, && y ||                        │
├─────────┼────────────────┼──────────────────────────┼─────────────────────────────────────────────────────────────────┤
│ raw     │ sí (por SSH)   │ funcionan                │ hosts que todavía no tienen Python                              │
└─────────┴────────────────┴──────────────────────────┴─────────────────────────────────────────────────────────────────┘
```

La tubería (pipe) es la trampa habitual. Con `command`, el `|` es solo otro argumento que se le entrega a `cat`:

```bash
ansible db -i inventory.ini -m ansible.builtin.command -a 'cat /etc/os-release | head -2'
```

Salida de ejemplo:

```text
db1 | FAILED | rc=1 >>
cat: invalid option -- '2'
Try 'cat --help' for more information.non-zero return code
```

La misma línea con `shell` funciona:

```bash
ansible db -i inventory.ini -m ansible.builtin.shell -a 'cat /etc/os-release | head -2'
```

Salida de ejemplo:

```text
db1 | CHANGED | rc=0 >>
PRETTY_NAME="Ubuntu 24.04.5 LTS"
NAME="Ubuntu"
```

Prefiere `command` siempre que puedas, porque no le afectan las reglas de comillas y expansión de un shell. Usa `shell` solo cuando necesites esas funciones.

### Cambia cosas con módulos idempotentes

Los módulos que describen un estado (`copy`, `file`, `package`, `service`) modifican un host solo si todavía no está en ese estado. Crea un archivo pequeño en los hosts web:

```bash
ansible web -i inventory.ini -m ansible.builtin.copy -a 'content=hello dest=/tmp/adhoc-demo.txt mode=0644'
```

Salida de ejemplo (un host, recortada):

```text
web2 | CHANGED => {
    "changed": true,
    "checksum": "aaf4c61ddcc5e8a2dabede0f3b482cd9aea9434d",
    "dest": "/tmp/adhoc-demo.txt",
    "mode": "0644",
    "size": 5,
    "state": "file"
}
```

Ejecuta el mismo comando otra vez. El archivo ya tiene este contenido y este modo, así que no cambia nada. Eso es la idempotencia:

```bash
ansible web -i inventory.ini -m ansible.builtin.copy -a 'content=hello dest=/tmp/adhoc-demo.txt mode=0644'
```

Salida de ejemplo (acortada a la clave que importa):

```text
web1 | SUCCESS => {
    ...
    "changed": false,
    "dest": "/tmp/adhoc-demo.txt",
    ...
}
web2 | SUCCESS => {
    ...
    "changed": false,
    "dest": "/tmp/adhoc-demo.txt",
    ...
}
```

Limpia con el módulo `file`:

```bash
ansible web -i inventory.ini -m ansible.builtin.file -a 'path=/tmp/adhoc-demo.txt state=absent'
```

Salida de ejemplo (acortada):

```text
web1 | CHANGED => {
    ...
    "changed": true,
    "path": "/tmp/adhoc-demo.txt",
    "state": "absent",
    ...
}
web2 | CHANGED => {
    ...
    "changed": true,
    "path": "/tmp/adhoc-demo.txt",
    "state": "absent",
    ...
}
```

En este laboratorio los tres "hosts" son la misma máquina, así que cuando los dos hosts web ejecutan el primer `copy` al mismo tiempo, uno de ellos puede informar `"changed": false` simplemente porque el otro creó el archivo primero. Con hosts reales y separados, cada uno informa su propio resultado.

### Opciones útiles

```text
┌──────────────┬──────────────────────────────────────────────────────────────┐
│ Opción       │ Qué hace                                                     │
╞══════════════╪══════════════════════════════════════════════════════════════╡
│ -i FILE      │ el inventario que se usa                                     │
├──────────────┼──────────────────────────────────────────────────────────────┤
│ -m MODULE    │ el módulo que se ejecuta (por defecto: command)              │
├──────────────┼──────────────────────────────────────────────────────────────┤
│ -a ARGS      │ los argumentos del módulo                                    │
├──────────────┼──────────────────────────────────────────────────────────────┤
│ -b           │ become: ejecutar con elevación de privilegios (sudo)         │
├──────────────┼──────────────────────────────────────────────────────────────┤
│ -f N         │ forks: con cuántos hosts se trabaja a la vez (por defecto 5) │
├──────────────┼──────────────────────────────────────────────────────────────┤
│ --list-hosts │ muestra los hosts que selecciona el patrón, no ejecuta nada  │
├──────────────┼──────────────────────────────────────────────────────────────┤
│ -e VAR=VALUE │ define una variable extra                                    │
└──────────────┴──────────────────────────────────────────────────────────────┘
```

Para ejecutar una tarea con derechos de administrador en un host real, agrega `-b`, por ejemplo `ansible web -i inventory.ini -b -m ansible.builtin.package -a 'name=curl state=present'`. Esto no se ejecutó aquí: el usuario del laboratorio ya es `root`, así que `-b` no cambiaría nada.

### Mira los facts de un host

El módulo `setup` devuelve todos los facts. La lista completa es larga (cientos de líneas), así que fíltrala con un patrón:

```bash
ansible db -i inventory.ini -m ansible.builtin.setup -a 'filter=ansible_distribution*'
```

Salida de ejemplo:

```text
db1 | SUCCESS => {
    "ansible_facts": {
        "ansible_distribution": "Ubuntu",
        "ansible_distribution_file_parsed": true,
        "ansible_distribution_file_path": "/etc/os-release",
        "ansible_distribution_file_variety": "Debian",
        "ansible_distribution_major_version": "24",
        "ansible_distribution_release": "noble",
        "ansible_distribution_version": "24.04",
        "discovered_interpreter_python": "/usr/bin/python3"
    },
    "changed": false
}
```

Recopilarlo todo toma tiempo en hosts grandes. `gather_subset` limita la recopilación, y luego un filtro elige facts individuales:

```bash
ansible db -i inventory.ini -m ansible.builtin.setup -a 'gather_subset=min filter=ansible_os_family'
```

Salida de ejemplo:

```text
db1 | SUCCESS => {
    "ansible_facts": {
        "ansible_os_family": "Debian",
        "discovered_interpreter_python": "/usr/bin/python3"
    },
    "changed": false
}
```

### Usa facts en un playbook

Al inicio de cada play, Ansible ejecuta el módulo `setup` automáticamente (la tarea llamada `Gathering Facts`). En un playbook, lee los facts mediante el diccionario `ansible_facts`. Crea el archivo con `touch`:

```bash
touch facts.yml
```

Pega este contenido:

```yaml
---
- name: Use facts
  hosts: db
  tasks:
    - name: Show a few facts
      ansible.builtin.debug:
        msg:
          - "OS family: {% raw %}{{ ansible_facts['os_family'] }}{% endraw %}"
          - "Distribution: {% raw %}{{ ansible_facts['distribution'] }}{% endraw %} {% raw %}{{ ansible_facts['distribution_version'] }}{% endraw %}"
          - "CPUs: {% raw %}{{ ansible_facts['processor_vcpus'] }} {% endraw %}"
          - "Memory (MB): {% raw %}{{ ansible_facts['memtotal_mb'] }} {% endraw %}"
          - "Python: {% raw %}{{ ansible_facts['python_version'] }}{% endraw %}"

    - name: Debian-family only
      ansible.builtin.debug:
        msg: "apt is available here"
      when: ansible_facts['os_family'] == 'Debian'
```

```bash
ansible-playbook -i inventory.ini facts.yml
```

Salida de ejemplo:

```text
PLAY [Use facts] ***************************************************************

TASK [Gathering Facts] *********************************************************
ok: [db1]

TASK [Show a few facts] ********************************************************
ok: [db1] => {
    "msg": [
        "OS family: Debian",
        "Distribution: Ubuntu 24.04",
        "CPUs: 6",
        "Memory (MB): 15969",
        "Python: 3.12.3"
    ]
}

TASK [Debian-family only] ******************************************************
ok: [db1] => {
    "msg": "apt is available here"
}

PLAY RECAP *********************************************************************
db1                        : ok=3    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Algunos de los facts que más usarás:

```text
┌───────────────────────────────────────┬──────────────────┬──────────────────────────────────┐
│ Fact                                  │ Valor de ejemplo │ Significado                      │
╞═══════════════════════════════════════╪══════════════════╪══════════════════════════════════╡
│ ansible_facts['os_family']            │ Debian           │ la familia del sistema operativo │
├───────────────────────────────────────┼──────────────────┼──────────────────────────────────┤
│ ansible_facts['distribution']         │ Ubuntu           │ el nombre de la distribución     │
├───────────────────────────────────────┼──────────────────┼──────────────────────────────────┤
│ ansible_facts['distribution_version'] │ 24.04            │ la versión de la distribución    │
├───────────────────────────────────────┼──────────────────┼──────────────────────────────────┤
│ ansible_facts['processor_vcpus']      │ 6                │ número de CPU virtuales          │
├───────────────────────────────────────┼──────────────────┼──────────────────────────────────┤
│ ansible_facts['memtotal_mb']          │ 15969            │ memoria total en MB              │
├───────────────────────────────────────┼──────────────────┼──────────────────────────────────┤
│ ansible_facts['python_version']       │ 3.12.3           │ versión de Python en el host     │
└───────────────────────────────────────┴──────────────────┴──────────────────────────────────┘
```

Probar un fact en `when` es la forma en que un solo playbook atiende sistemas distintos: instalar con `apt` en la familia Debian y con `dnf` en la familia Red Hat.

### Cuando los facts están desactivados

Recopilar cuesta un poco de tiempo en cada host. Un play puede desactivarlo con `gather_facts: false`, una buena opción para playbooks que nunca leen un fact. El precio es que entonces los facts no existen. Crea el archivo con `touch`:

```bash
touch nogather.yml
```

Pega este contenido:

```yaml
---
- name: Without gathering
  hosts: db
  gather_facts: false
  tasks:
    - name: Try to use a fact
      ansible.builtin.debug:
        msg: "{% raw %}{{ ansible_facts['os_family'] }}{% endraw %}"
```

```bash
ansible-playbook -i inventory.ini nogather.yml
```

Salida de ejemplo (el mensaje está acortado):

```text
TASK [Try to use a fact] *******************************************************
fatal: [db1]: FAILED! => {"msg": "The task includes an option with an undefined variable. The error was: 'dict object' has no attribute 'os_family'. ..."}
```

La solución es quitar `gather_facts: false`, o recopilar bajo demanda con una tarea que llame a `ansible.builtin.setup` antes de la primera tarea que necesite un fact.

### Agrega tus propios facts

Un host puede describirse a sí mismo. Cualquier archivo que termine en `.fact` en `/etc/ansible/facts.d/` del host se lee durante la recopilación de facts. Puede ser un archivo INI, un archivo JSON o un ejecutable que imprima JSON. Crea un archivo INI en el host:

```bash
sudo mkdir -p /etc/ansible/facts.d

printf '[general]\nrole=database\ntier=2\n' | sudo tee /etc/ansible/facts.d/app.fact
```

Los valores aparecen entonces bajo `ansible_local`, agrupados por el nombre del archivo:

```bash
ansible db -i inventory.ini -m ansible.builtin.setup -a 'filter=ansible_local'
```

Salida de ejemplo:

```text
db1 | SUCCESS => {
    "ansible_facts": {
        "ansible_local": {
            "app": {
                "general": {
                    "role": "database",
                    "tier": "2"
                }
            }
        },
        "discovered_interpreter_python": "/usr/bin/python3"
    },
    "changed": false
}
```

En un playbook, el mismo valor es `ansible_local.app.general.role`. Ten en cuenta que los valores INI llegan como texto: `tier` es la cadena `"2"`, no un número.

En un entorno real, `/etc/ansible/facts.d/app.fact` debe existir en cada host administrado antes de que algo lo lea. El laboratorio usa una sola máquina para los tres hosts, así que solo lo creas una vez. En servidores separados, coloca el archivo en cada host que vayas a usar con él. Un solo comando ad hoc desde el nodo de control puede hacerlo. `-b` lo ejecuta con elevación de privilegios, que `/etc` necesita. Primero crea el directorio:

```bash
ansible db -i inventory.ini -b -m ansible.builtin.file -a 'path=/etc/ansible/facts.d state=directory mode=0755'
```

Luego crea `app.fact` en tu carpeta de trabajo con `touch`, y pega las tres líneas INI:

```bash
touch app.fact
```

```ini
[general]
role=database
tier=2
```

Después copia el archivo local a cada host del grupo:

```bash
ansible db -i inventory.ini -b -m ansible.builtin.copy -a 'src=app.fact dest=/etc/ansible/facts.d/app.fact mode=0644'
```

### Crea un fact durante la ejecución

`set_fact` crea una variable para un host mientras el play se ejecuta. Las tareas posteriores del mismo play pueden leerla. Crea el archivo con `touch`:

```bash
touch setfact.yml
```

Pega este contenido:

```yaml
---
- name: set_fact demo
  hosts: db
  gather_facts: false
  tasks:
    - name: Build a value
      ansible.builtin.set_fact:
        greeting: "hello from {% raw %}{{ inventory_hostname }}{% endraw %}"

    - name: Use it
      ansible.builtin.debug:
        var: greeting
```

```bash
ansible-playbook -i inventory.ini setfact.yml
```

Salida de ejemplo (la tarea que importa):

```text
TASK [Use it] ******************************************************************
ok: [db1] => {
    "greeting": "hello from db1"
}
```

Un valor de `set_fact` tiene una precedencia alta (consulta la parte 4, "Explicación de la precedencia de variables en Ansible"). Úsalo para resultados calculados durante la ejecución, y deja los ajustes fijos en `group_vars` y `host_vars`.

## Verificación

Ejecuta estas tres comprobaciones. Cada una debe tener éxito:

```bash
ansible all -i inventory.ini -m ansible.builtin.ping

ansible db -i inventory.ini -m ansible.builtin.setup -a 'filter=ansible_os_family'

ansible-playbook -i inventory.ini facts.yml
```

La primera imprime `pong` para cada host, la segunda imprime el fact `ansible_os_family`, y la tercera termina con `failed=0` en el resumen.

## Advertencias

- **Los comandos ad hoc no dejan registro.** Todo lo que quieras repetir, revisar o compartir pertenece a un playbook guardado en control de versiones.
- **`command` siempre informa `CHANGED`.** No lo tomes como prueba de que algo cambió. Usa `changed_when` en un playbook cuando el informe importe (consulta la parte 12).
- **Las comillas se procesan dos veces.** Primero lee la línea tu shell local, y luego Ansible pasa el texto de `-a` al módulo. Encierra todo el valor de `-a` entre comillas simples, y usa comillas dobles dentro cuando haga falta.
- **Prefiere un módulo de estado a `shell`.** `ansible.builtin.package`, `service`, `copy` y `file` son idempotentes e informan correctamente. Un comando `shell` que hace lo mismo no lo es y no lo hace.
- **Los facts son una instantánea.** Describen el host en el momento de la recopilación. Si una tarea cambia el sistema (instala un paquete, agrega un disco), ejecuta `setup` otra vez para verlo.
- **Omitir la recopilación es un compromiso.** `gather_facts: false` ahorra tiempo, pero entonces toda tarea que lea un fact falla, como se mostró arriba.
- **Los facts locales son texto.** Un archivo `.fact` en formato INI devuelve cadenas. Convierte con un filtro, por ejemplo `ansible_local.app.general.tier | int`.
- **No guardes secretos en archivos `.fact`.** Los puede leer cualquier proceso del host y se copian a la caché de facts si la activas.

## Referencias

Documentacion de Ansible:

- [Introduction to ad hoc commands](https://docs.ansible.com/ansible/latest/command_guide/intro_adhoc.html)
- [Discovering variables: facts and magic variables](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_vars_facts.html)
- [módulo `ansible.builtin.setup`](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/setup_module.html)
- [módulo `ansible.builtin.set_fact`](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/set_fact_module.html)

[Return to main page]({{site.baseurl}}/)
