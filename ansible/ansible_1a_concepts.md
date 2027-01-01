---
layout: default
title: Conceptos De Ansible
permalink: /conceptos-ansible/
parent: Ansible
has_children: true
has_toc: false
nav_order: 1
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

## Conceptos, principios y buenas prácticas de Ansible  

<!-- Tags ......: ansible, automation, idempotence, inventory, playbooks, best-practices  
Aplica a : ansible-core 2.20 (ejemplos probados en lab-scratch); los conceptos aplican a las versiones actuales de ansible-core   -->

Este artículo explica las ideas detrás de Ansible antes de ejecutar cualquier comando. Léelo una vez ahora y vuelve a él cuando una parte posterior use un término que no reconozcas. Cubre qué hace Ansible, el vocabulario, la idea de idempotencia, cómo se relacionan inventarios, plays, tareas y módulos, y las prácticas que mantienen los playbooks seguros y legibles.

## Requisitos previos

- No necesitas instalar nada para leer este artículo. Para probar las ideas, sigue el track 01 (instalación) y el track 02 (tu primer playbook).
- Una idea básica de qué es un servidor Linux: archivos, servicios y usuarios.

## Contexto

### Qué hace Ansible

Ansible es una herramienta de automatización. Describes el estado que quieres que tenga una máquina, y Ansible hace que ese estado sea verdadero. Lo hace desde un **nodo de control**, la máquina donde ejecutas los comandos `ansible` y `ansible-playbook`. Las máquinas que configura se llaman **nodos administrados**.

```text
┌────────────────────────────────────────────────────────────┐
│ Nodo de control                                            │
│ ejecuta ansible-playbook; lee inventario y playbooks       │
└─────────┬────────────────────┬────────────────────┬────────┘
          │                    │ SSH                │
          ▼                    ▼                    ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│       web1       │ │       web2       │ │       db1        │  <--- nodos 
└──────────────────┘ └──────────────────┘ └──────────────────┘       administrados
```

Tres datos explican todo lo demás:

- **Sin agente.** Ansible no instala un agente permanente en los nodos administrados. En hosts Linux se conecta por SSH y ejecuta pequeños programas (módulos) allí.
- **Python en el nodo administrado.** Los módulos se ejecutan con un intérprete de Python en el nodo administrado. Ansible lo encuentra automáticamente. Consulta la página de descubrimiento del intérprete en Referencias.
- **Primero el estado deseado.** Escribes lo que debe ser cierto, no los pasos para llegar ahí. Los módulos hacen el trabajo y reportan si algo cambió.

### Vocabulario básico

La mayoría de la confusión al inicio viene de las palabras. Esta tabla define las que aparecen en todas las partes siguientes. El glosario en Referencias tiene las definiciones oficiales.

```text
┌───────────────────┬───────────────────────────────────────────────────────┐
│ Término           │ Significado                                           │
╞═══════════════════╪═══════════════════════════════════════════════════════╡
│ Nodo de control   │ la máquina donde ejecutas ansible                     │
├───────────────────┼───────────────────────────────────────────────────────┤
│ Nodo administrado │ una máquina que Ansible configura                     │
├───────────────────┼───────────────────────────────────────────────────────┤
│ Inventario        │ la lista de nodos administrados y grupos              │
├───────────────────┼───────────────────────────────────────────────────────┤
│ Módulo            │ la unidad de trabajo, como copy o service             │
├───────────────────┼───────────────────────────────────────────────────────┤
│ Tarea             │ una llamada a un módulo                               │
├───────────────────┼───────────────────────────────────────────────────────┤
│ Play              │ hosts más una lista ordenada de tareas                │
├───────────────────┼───────────────────────────────────────────────────────┤
│ Playbook          │ un archivo YAML con uno o más plays                   │
├───────────────────┼───────────────────────────────────────────────────────┤
│ Role              │ una estructura de carpetas estándar para contenido    │
│                   │ reutilizable                                          │
├───────────────────┼───────────────────────────────────────────────────────┤
│ Colección         │ un paquete de módulos, plugins y roles                │
├───────────────────┼───────────────────────────────────────────────────────┤
│ Handler           │ una tarea que se ejecuta una vez, al final, cuando    │
│                   │ se le notifica                                        │
└───────────────────┴───────────────────────────────────────────────────────┘
```

Las palabras se anidan, de la unidad más grande a la más pequeña:

```text
┌───────────────────────────────────────────────────────────┐
│ Playbook                                                  │
│ una lista de plays, se ejecuta de arriba abajo            │
└─────────────────────────────┬─────────────────────────────┘
                              │ contiene
                              ▼
┌───────────────────────────────────────────────────────────┐
│ Play                                                      │
│ asigna un grupo de hosts a una lista ordenada de tareas   │
└─────────────────────────────┬─────────────────────────────┘
                              │ contiene
                              ▼
┌───────────────────────────────────────────────────────────┐
│ Tarea                                                     │
│ una llamada a un módulo, con sus argumentos               │
└─────────────────────────────┬─────────────────────────────┘
                              │ llama a
                              ▼
┌───────────────────────────────────────────────────────────┐
│ Módulo                                                    │
│ código que se ejecuta en el nodo administrado y lo cambia │
└───────────────────────────────────────────────────────────┘
```

### YAML: el formato de los archivos de Ansible

Los playbooks, los inventarios, las variables y los archivos de roles se escriben en YAML. YAML describe datos con la indentación en lugar de corchetes. Tres reglas cubren la mayoría de los archivos:

- **La indentación muestra la estructura.** Usa espacios, nunca tabulaciones. Los elementos del mismo nivel empiezan en la misma columna.
- **`-` inicia un elemento de lista**, un guion seguido de un espacio. **`key: value` es una entrada de diccionario**, con un espacio después de los dos puntos.
- **Un archivo puede empezar con `---`.** Esa línea marca el inicio de un documento. Es opcional en la mayoría de los archivos.

Un ejemplo corto muestra las tres formas juntas. Es una ilustración, no un archivo que crear aquí:

```yaml
---
# a list with one dictionary
- name: Web servers
  hosts: web
  vars:
    http_port: 80
    features:
      - ssl
      - gzip
```

```text
┌───────────────┬────────────────────────────┬──────────────────┐
│ YAML          │ Significado                │ En Python        │
╞═══════════════╪════════════════════════════╪══════════════════╡
│ key: value    │ una entrada de diccionario │ {"key": "value"} │
├───────────────┼────────────────────────────┼──────────────────┤
│ - item        │ un elemento de lista       │ ["item"]         │
├───────────────┼────────────────────────────┼──────────────────┤
│ name: web1    │ una cadena                 │ "web1"           │
├───────────────┼────────────────────────────┼──────────────────┤
│ port: 80      │ un número                  │ 80               │
├───────────────┼────────────────────────────┼──────────────────┤
│ enabled: true │ un booleano                │ True             │
└───────────────┴────────────────────────────┴──────────────────┘
```

YAML adivina los tipos. `enabled: yes` y `version: 1.0` se convierten, mientras que `"yes"` y `"1.0"` siguen siendo cadenas. Un valor que empieza con `{% raw %}{{{% endraw %}` debe ir entre comillas, porque YAML lee `{` como el inicio de un diccionario: `dest: "{% raw %}{{ base_dir }}{% endraw %}/app"`.

### Python: por qué aparece su sintaxis

Ansible está escrito en Python, y la mayoría de los módulos se ejecutan en los nodos administrados como pequeños programas de Python. No necesitas escribir Python para usar Ansible. Aun así verás sintaxis de Python en tres lugares:

1. **Condiciones y expresiones** en `when:` y dentro de `{% raw %}{{ }}{% endraw %}`. Usan Jinja2, un motor de plantillas cuya sintaxis de expresiones sigue la de Python: `==`, `and`, `or`, `not`, `in`, cadenas entre comillas, listas `[]` y diccionarios `{}`.
2. **Filtros** como `| length` o `| default('x')`. Son de Jinja2: `|` significa "pasa el valor por un filtro". En Python, `|` es un operador de bits, una sorpresa común.
3. **Variables extra** en la línea de comandos: `-e '{"enable_audit": false}'` usa el mismo estilo de llaves y comillas que un objeto JSON o un diccionario de Python (track 06).

Python básico, como referencia:

```python
name = "web1"
ports = [22, 80, 443]
config = {"user": "jdoe", "enabled": True}

for port in ports:
    print(port)
```

Puntos clave: la asignación usa `=`; las listas van en `[]` y los diccionarios en `{}`; Python escribe `True` y `False` con mayúscula inicial, mientras que los archivos YAML suelen escribir `true` y `false`; el código dentro de `for`, `if` y `def` va indentado. En YAML, la indentación describe datos. En Python, la indentación marca un bloque de código.

### Estado deseado e idempotencia

Ansible compara el estado actual de un nodo administrado con el estado que describes, y actúa solo sobre la diferencia. Una tarea es **idempotente** cuando, al ejecutarla de nuevo en un nodo que ya coincide con la descripción, no cambia nada. Ansible lo reporta en el resumen como `changed=0`.

Ejecutar la misma tarea dos veces da el mismo estado final. La primera ejecución hace el cambio; la segunda solo verifica:

```text
┌───────────────────────────┐       ┌───────────────────────────┐
│ Antes de la ejecución 1   │  ──►  │ Después de la ejecución 1 │
│ archivo: no existe        │       │ archivo: coincide         │
└───────────────────────────┘       │ changed=1                 │
                                    └───────────────────────────┘

┌───────────────────────────┐       ┌───────────────────────────┐
│ Antes de la ejecución 2   │  ──►  │ Después de la ejecución 2 │
│ archivo: coincide         │       │ archivo: coincide         │
└───────────────────────────┘       │ changed=0                 │
                                    └───────────────────────────┘
```

La idempotencia es una propiedad de cada **módulo**, no de Ansible en su conjunto. Módulos como `file`, `copy` y `service` comparan antes de actuar. Los módulos `command` y `shell` ejecutan lo que les des, así que no saben si el trabajo ya está hecho. `command` siempre reporta `CHANGED`, incluso cuando nada cambió. Usa `creates` o `removes` con `command`, o usa un módulo de estado.

### Inventario: qué hosts toca una ejecución

El **inventario** lista los nodos administrados y los agrupa. El nombre de un grupo es un patrón que puedes usar en la línea de comandos, así que un solo comando puede apuntar a un host, a un grupo o a todos. Un inventario de ejemplo (una ilustración, no un archivo que crear aquí):

```ini
[web]
web1
web2

[db]
db1
```

Con este inventario, el patrón `web` selecciona `web1` y `web2`, el patrón `db` selecciona `db1`, y `all` selecciona los tres. `--limit` reduce aún más una ejecución. El track 03 construye inventarios paso a paso.

### Plays, tareas y handlers

Un **play** asigna un conjunto de hosts a una lista ordenada de **tareas**. Las tareas se ejecutan de arriba abajo. Un **handler** es una tarea especial que se ejecuta una sola vez, al final del play, y solo cuando una tarea lo **notifica**. Por ejemplo, cambia un archivo de configuración y el servicio se reinicia una vez, aunque tres tareas hayan cambiado el archivo. La página de handlers en Referencias muestra este patrón.

### Módulos y nombres completos (FQCN)

Cada tarea llama a un módulo. Los módulos se agrupan en **colecciones**, y cada módulo tiene un nombre completo de colección (FQCN, *fully qualified collection name*) formado por tres partes:

```text
┌───────────┐   ┌───────────┐   ┌───────────┐
│ ansible   │ . │ builtin   │ . │ copy      │
└───────────┘   └───────────┘   └───────────┘
```

La colección `ansible.builtin` viene incluida con ansible-core. Escribir el nombre completo deja claro de dónde viene el módulo y evita sorpresas cuando dos colecciones traen un módulo con el mismo nombre corto.

### Roles y colecciones

Un **rol** es una estructura de carpetas estándar para contenido reutilizable: tareas, handlers, plantillas, archivos y variables, cada uno en su propia carpeta. Una **colección** empaqueta módulos, plugins y roles bajo un mismo espacio de nombres. Los roles son lo que usas cuando un playbook crece más allá de un archivo:

```text
roles/
    common/
        tasks/
            main.yml
        handlers/
            main.yml
        templates/
        files/
        vars/
            main.yml
        defaults/
            main.yml
```

### Otros sistemas: bases de datos, nubes y más

Los módulos integrados cubren archivos, paquetes, servicios y usuarios en Linux. Para administrar otros sistemas, Ansible usa **colecciones** que agregan más módulos. Un módulo de PostgreSQL o de MySQL funciona como `copy`: describes el estado que quieres (una base de datos, un usuario) y das las opciones de conexión.

```text
┌─────────────────────────────┐   ┌─────────────────────────────┐   ┌─────────────────────────────┐
│ ansible.builtin             │   │ community.postgresql        │   │ ansible.mysql               │
│ file, copy, service         │   │ postgresql_db               │   │ mysql_db                    │
│ user, package               │   │ postgresql_user             │   │ (MySQL y MariaDB)           │
│ (incluido con ansible-core) │   │ (servidores PostgreSQL)     │   │                             │
└─────────────────────────────┘   └─────────────────────────────┘   └─────────────────────────────┘
```

Los módulos vienen de una colección y se llaman por su FQCN. Una colección se instala una vez en cada nodo de control:

```bash
ansible-galaxy collection install community.postgresql
```

Después de instalarla, una tarea usa el nombre completo del módulo. Esta tarea es una ilustración:

{% raw %}
```yaml
- name: Ensure the application database user exists
  community.postgresql.postgresql_user:
    name: app_user
    password: "{{ db_password }}"
    login_host: db1
    login_user: postgres
    login_password: "{{ postgres_admin_password }}"
  no_log: true
```
{% endraw %}

`login_password` es la contraseña de la cuenta administradora de la base de datos, un valor separado que se guarda en Vault igual que `db_password`.

Las pruebas de laboratorio usan `localhost` y conexiones locales. Los proyectos reales agregan lo siguiente:

- **Inventarios reales**, con acceso SSH a cada servidor y el puerto de la base de datos abierto desde el nodo de control.
- **Versiones fijadas.** Enumera las colecciones y sus versiones en un archivo `requirements.yml`, e instálalas desde ese archivo, para que cada ejecución use los mismos módulos.
- **Secretos en Vault**, y `no_log: true` en cualquier tarea que maneje una contraseña.
- **Probar primero.** Ejecuta contra una base de datos que no sea de producción, y revisa qué módulos soportan el modo check antes de depender de `--check`.
- **Mínimo privilegio.** Crea cuentas de base de datos que solo puedan hacer lo que necesita el playbook.
- **Revisión y automatización.** Guarda los playbooks en control de versiones y ejecútalos desde un host controlado o un pipeline de CI, con un paso de revisión para los cambios.

Dos detalles importan. Los módulos de base de datos necesitan un driver de Python para esa base de datos en el nodo donde se ejecutan; el README de la colección indica el nombre del paquete. Los módulos de MySQL están cambiando de lugar: `community.mysql.mysql_db` redirige a `ansible.mysql.mysql_db`, y la redirección está prevista para eliminarse en community.mysql 6.0.0, así que usa el nombre `ansible.mysql` en trabajo nuevo.

### Variables y precedencia

Las variables se pueden definir en muchos lugares: inventario, carpetas de grupo y de host, playbooks, roles y la línea de comandos. Cuando el mismo nombre se define en más de un lugar, Ansible usa reglas de precedencia para elegir un valor. Las reglas son extensas; el consejo práctico es definir cada variable en un solo lugar predecible y usar `-e` (variables extra) solo para valores que quieras que reemplacen a todos los demás.

### Secretos

Las contraseñas y las claves no deben ir en texto plano en un playbook ni en el historial de la shell. **Ansible Vault** cifra un archivo completo o un solo valor, y Ansible lo descifra al ejecutarse con la contraseña de vault. El track 07 cubre Vault en detalle.

### Control de versiones y .gitignore

Guarda los playbooks, los inventarios y los roles en un sistema de control de versiones como Git. Cada cambio queda con una entrada en el historial y un mensaje que explica por qué se hizo, y puedes volver atrás si un cambio rompe algo. Una segunda persona puede revisar un cambio antes de que se ejecute.

Inicia el repositorio en la carpeta de tu proyecto (ilustración):

```bash
git init
```

Crea `.gitignore` con `touch`, luego pega estos patrones. Una línea que empieza con `#` es un comentario:

```text
# secrets: never commit these
.vault_pass
.env

# generated files
__pycache__/
*.pyc
*.retry
```

Los patrones son relativos al archivo `.gitignore`. Un `/` al final coincide solo con directorios, y `*` no cruza un `/`. Revisa qué va a registrar Git antes de cada commit:

```bash
git status

git diff --staged
```

Ignorar un archivo no lo elimina del historial. Si Git ya rastrea un archivo, agrégalo a `.gitignore` y ejecuta `git rm --cached <file>`. El archivo se queda en el disco y deja de rastrearse.

Buenas prácticas:

- **Nunca subas secretos en texto plano.** Las contraseñas, los tokens, las claves privadas y los archivos de contraseña de vault se quedan fuera de Git. Cifra los valores con Vault, como se muestra en Secretos más arriba, y agrega el archivo de contraseña de vault a `.gitignore`.
- **Trata un secreto subido como filtrado.** Cambia la contraseña o el token. Borrar el archivo en un commit posterior no sirve, porque el commit anterior sigue guardándolo.
- **Haz un cambio lógico por commit,** con un mensaje que explique por qué.
- **Revisa los cambios antes de que se ejecuten.** Usa pull requests o merge requests, y ejecuta `--syntax-check` y `--check` en un pipeline.
- **Sube las versiones fijadas.** Mantén `requirements.yml` en el repositorio para que cada ejecución instale las mismas colecciones.
- **Deja fuera los archivos generados y locales.** Las cachés, los archivos retry y los overrides locales no pertenecen al repositorio.

### Escalada de privilegios

Algunas tareas necesitan root, por ejemplo para escribir en `/etc`. Ansible lo llama **escalada de privilegios**. Lo defines con `become` en un play o una tarea, o con `-b` en la línea de comandos para comandos ad hoc. Escala solo las tareas que lo necesitan.

## Procedimiento

Estas son las prácticas que valen en casi todos los proyectos de Ansible. Cada una enlaza con la razón detrás de ella.

1. **Describe el estado con módulos, no con shell.** Usa un módulo que tenga un argumento de estado, para que Ansible compare antes de cambiar algo:

   ```yaml
   - name: Ensure the application directory exists
     ansible.builtin.file:
       path: /opt/app
       state: directory
   ```

   Esta tarea es una ilustración. El track 02 escribe un playbook completo.

2. **Usa nombres completos de colección.** Escribe `ansible.builtin.copy`, no `copy`. El glosario y la guía de desarrollo de módulos usan la forma FQCN.

3. **Pon nombre a cada play y a cada tarea.** El nombre aparece en la salida y en `--list-tasks`, así que es lo primero que lees cuando una ejecución falla.

4. **Revisa antes de cambiar.** Ejecuta estos comandos en orden, del más barato al más real:

   ```bash
   ansible-playbook -i inventory.ini playbook.yml --syntax-check

   ansible-playbook -i inventory.ini playbook.yml --list-tasks

   ansible-playbook -i inventory.ini playbook.yml --check --diff
   ```

   `playbook.yml` representa tu propio archivo. `--check` simula la ejecución. Los módulos que no soportan el modo check no hacen nada y no reportan nada. `--diff` muestra los cambios de archivos; úsalo con un host a la vez porque su salida es larga.

5. **Limita el alcance.** Revisa los hosts con `--list-hosts`, luego agrega `--limit` para que una ejecución toque solo los hosts que esperas. Prueba primero en un host antes de ejecutar un grupo.

6. **Reinicia servicios con handlers.** Notifica un handler desde la tarea que cambia un archivo, en lugar de reiniciar el servicio en cada tarea.

7. **Mueve la lógica reutilizable a roles cuando el playbook crezca.** Un archivo largo sirve para pocas tareas. Cuando te repites entre playbooks, un rol es más fácil de leer, probar y compartir.

8. **Guarda los secretos en Vault.** Nunca escribas una contraseña en la línea de comandos ni en un playbook.

9. **Guarda inventarios y playbooks en control de versiones.** Un cambio en un servidor queda con historial, un revisor y una forma de volver atrás.

10. **Anota la versión de ansible-core.** La salida, las advertencias y las opciones cambian entre versiones. Consulta las Advertencias más abajo.

## Verificación

Confirma qué versión de ansible-core usas. Ansible la imprime en la primera línea:

```bash
ansible --version
```

Salida de ejemplo (primera línea, ansible-core 2.20.12 en lab-scratch):

```text
ansible [core 2.20.12]
```

Entiendes lo básico si puedes responder con tus propias palabras:

- ¿Cuál es la diferencia entre un play y una tarea?
- ¿Por qué una segunda ejecución de un buen playbook reporta `changed=0`?
- ¿Por qué `command` no es idempotente por defecto?

## Advertencias

- **La idempotencia depende del módulo.** Una tarea `command` o `shell` que cambia algo en cada ejecución no es idempotente, aunque el playbook parezca correcto.
- **`command` siempre reporta `CHANGED`.** No lo tomes como prueba de que algo cambió.
- **El modo check es una simulación.** Los módulos sin soporte de check no hacen nada, así que el reporte puede estar incompleto. Una ejecución limpia de `--check` no es una garantía.
- **Las obsolescencias aparecen como advertencias.** La opción `-o` de los comandos ad hoc muestra una advertencia de obsolescencia en ansible-core 2.20 y está prevista su eliminación en la 2.23. El track 08 usa la salida predeterminada.
- **El descubrimiento del intérprete puede mostrar una advertencia.** Ansible muestra un mensaje cuando elige un intérprete de Python en un nodo administrado. El mensaje explica el riesgo de un cambio futuro de intérprete. La página de descubrimiento del intérprete en Referencias describe las opciones.
- **Los ejemplos dependen de la versión.** Los ejemplos de este track se ejecutaron con ansible-core 2.20.12 en lab-scratch. Revisa `ansible --version` antes de copiarlos.

## Siguiente en esta ruta

Continúa con el track 01 (instalación y entornos virtuales), después el track 02 (tu primer playbook) y el track 03 (inventario). Las partes posteriores se apoyan en las palabras de este artículo.

## Referencias

- Glosario de Ansible (definiciones de playbook, play, task, module, handler, role): <https://docs.ansible.com/projects/ansible/latest/reference_appendices/glossary.html>
- Primeros pasos: crear un playbook: <https://docs.ansible.com/projects/ansible/latest/getting_started/get_started_playbook.html>
- Cómo construir tu inventario: <https://docs.ansible.com/projects/ansible/latest/inventory_guide/intro_inventory.html>
- Handlers: <https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_handlers.html>
- Reutilizar contenido de playbooks, incluidos los roles: <https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_reuse_roles.html>
- Cuándo convertir un playbook en un rol: <https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_reuse.html>
- Escalada de privilegios (become): <https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_privilege_escalation.html>
- Modo check y modo diff: <https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_checkmode.html>
- Referencia del comando ansible-playbook: <https://docs.ansible.com/projects/ansible/latest/cli/ansible-playbook.html>
- Trucos y consejos de Ansible: <https://docs.ansible.com/projects/ansible/latest/tips_tricks/ansible_tips_tricks.html>
- Configuración de ejemplo de Ansible (estructura de directorios y --list-hosts): <https://docs.ansible.com/projects/ansible/latest/tips_tricks/sample_setup.html>
- Reglas generales de precedencia: <https://docs.ansible.com/projects/ansible/latest/reference_appendices/general_precedence.html>
- Ansible Vault: <https://docs.ansible.com/projects/ansible/latest/vault_guide/vault.html>
- Descubrimiento del intérprete (ansible-core 2.20): <https://docs.ansible.com/ansible-core/2.20/reference_appendices/interpreter_discovery.html>
- Instalar colecciones: <https://docs.ansible.com/projects/ansible/latest/collections_guide/collections_installing.html>
- Usar colecciones: <https://docs.ansible.com/ansible/latest/user_guide/collections_using.html>
- Hoja de referencia del comando ansible-galaxy: <https://docs.ansible.com/projects/ansible/latest/command_guide/cheatsheet.html>
- Colección community.postgresql (repositorio y módulos): <https://github.com/ansible-collections/community.postgresql>
- Módulo postgresql_user de community.postgresql: <https://docs.ansible.com/ansible/latest/collections/community/postgresql/postgresql_user_module.html>
- Colección community.mysql (repositorio y módulos): <https://github.com/ansible-collections/community.mysql>
- Git: formato de patrones de .gitignore: <https://git-scm.com/docs/gitignore>
- Preguntas frecuentes de Git (dejar de rastrear archivos ya subidos): <https://git-scm.com/docs/gitfaq>

## Historial de revisiones

- 2026Dec20 -- versión inicial
