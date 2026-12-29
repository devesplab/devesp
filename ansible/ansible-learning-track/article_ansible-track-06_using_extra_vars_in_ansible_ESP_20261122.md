---
layout: default
title: P6 - Extra vars en Ansible
permalink: /extra-vars-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 6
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

## Usa extra vars en Ansible

<!-- Sun 2026Nov22 13:01:25 PST  
Tags ......: ansible, extra-vars, variables, playbook, precedence, cli, howto, automation, yaml, json  
Aplica a : ansible-core 2.x (ejemplos ejecutados con ansible-core 2.21)   -->

Cómo pasar variables a `ansible-playbook` y a los comandos ad-hoc en tiempo de ejecución con `--extra-vars` (`-e`): pares clave=valor, JSON y archivos de variables, cómo se combinan y las reglas de tipo y precedencia que causan la mayoría de las sorpresas.

## Requisitos previos

- `ansible-core` 2.x en el nodo de control.
- Una carpeta de trabajo, un playbook y un inventario. Crea la carpeta, entra en ella y crea los archivos:

```bash
mkdir extra-vars-demo

cd extra-vars-demo

touch demo.yml inventory.ini
```

Abre `inventory.ini` en tu editor y pega este contenido:

```ini
localhost ansible_connection=local
```

Abre `demo.yml` en tu editor y pega este contenido:

```yaml
---
- name: Extra vars demo
  hosts: localhost
  connection: local
  gather_facts: false
  vars:
    env_name: dev
    replicas: 1
  tasks:
    - name: Show variables and their types
      ansible.builtin.debug:
        msg: "env_name={{ env_name }} ({{ env_name | type_debug }}), replicas={{ replicas }} ({{ replicas | type_debug }})"
```

- Dos archivos de variables junto a él, `vars.yml` y `vars.json`. Su contenido se muestra en "Pasa un archivo de variables con @".

## Contexto

Las variables extra son valores que proporcionas en la línea de comandos al ejecutar un playbook o un comando ad-hoc. Tienen la mayor precedencia de todas las fuentes de variables: anulan las `vars` del playbook, las variables de inventario y de grupo, los valores predeterminados de los roles y `set_fact`. Por eso son la herramienta adecuada para sobrescribir valores en cada ejecución, como el entorno de destino, una versión a desplegar o un interruptor de funcionalidad.

Se aceptan tres formas de entrada, y cada una puede repetirse. Los pares `key=value` pueden ir separados por espacios dentro de un solo argumento entre comillas:

```text
┌────────────────────┬──────────────────────┬────────────────────────┐
│ Forma              │ Ejemplo              │ Tipo de replicas       │
╞════════════════════╪══════════════════════╪════════════════════════╡
│ key=value          │ -e replicas=3        │ str (texto)            │
├────────────────────┼──────────────────────┼────────────────────────┤
│ Cadena JSON o YAML │ -e '{"replicas": 3}' │ int                    │
├────────────────────┼──────────────────────┼────────────────────────┤
│ archivo            │ -e @vars.yml         │ int (desde el archivo) │
└────────────────────┴──────────────────────┴────────────────────────┘
```

Dos comportamientos son los más importantes:

- Los valores dados como `key=value` siempre son cadenas. Usa JSON o un archivo cuando necesites un entero, un booleano, una lista o un diccionario.
- Cuando la misma variable se define más de una vez, gana el último `-e` de la línea de comandos.

## Procedimiento

### Pasa pares key=value

```bash
ansible-playbook -i inventory.ini demo.yml -e env_name=prod -e replicas=3
```

Salida de ejemplo (abreviada):

```text
ok: [localhost] => {
    "msg": "env_name=prod (str), replicas=3 (str)"
}
```

`replicas` ahora es la cadena `3`, no el entero del playbook. `--extra-vars` es la forma larga de `-e` y se comporta igual.

### Pasa JSON para conservar los tipos

En el siguiente ejemplo, pasamos una cadena JSON con `-e` para mantener los tipos de las variables intactos.
El tipo se refiere al tipo de datos de la variable según lo interpreta Ansible: env_name es una cadena (`str`), replicas es un entero (`int`).
  

```bash
ansible-playbook -i inventory.ini demo.yml -e '{"env_name": "prod", "replicas": 3}'
```

Salida de ejemplo (abreviada):

```text
ok: [localhost] => {
    "msg": "env_name=prod (str), replicas=3 (int)"
}
```

La salida muestra que `env_name` se interpreta como una cadena (`str`) y `replicas` se interpreta como un entero (`int`).
Envuelve toda la cadena JSON entre comillas simples para que el shell no interprete las comillas dobles.

### Pasa un archivo de variables con @

Un archivo de variables es una lista simple de variables, una por línea en YAML o como un solo objeto en JSON. No se necesita una clave `vars:` ni la estructura de un playbook.

{: .note }
Asegúrate de usar la versión 2.20 o posterior de ansible para una etiquetado consistente de `(str)`.

Crea los dos archivos con `touch`, luego abre cada uno en tu editor y pega su contenido:

```bash
touch vars.yml vars.json
```

`vars.yml`:

```yaml
env_name: staging
replicas: 3
features:
  - audit
  - metrics
```

`vars.json`:

```json
{"env_name": "prod", "replicas": 5}
```

Pasa cada archivo con `@` seguido de su ruta:

```bash
ansible-playbook -i inventory.ini demo.yml -e @vars.yml

ansible-playbook -i inventory.ini demo.yml -e @vars.json
```

Salida de ejemplo (abreviada), un bloque por comando:

```text
ok: [localhost] => {
    "msg": "env_name=staging (str), replicas=3 (int)"
}
ok: [localhost] => {
    "msg": "env_name=prod (str), replicas=5 (int)"
}
```

> La etiqueta `(str)` depende de la versión de ansible-core. ansible-core 2.20 y 2.21 muestran `(str)` para una cadena leída de un archivo YAML. ansible-core 2.16 muestra `(AnsibleUnicode)`, que es el mismo tipo de cadena con un nombre anterior. El valor y el tipo `int` son los mismos en ambos casos.   

Los archivos conservan sus tipos (`replicas` es un `int`), y un archivo puede contener listas y diccionarios, que `key=value` no admite. `vars.yml` también define `features`, una lista que `demo.yml` no imprime; aun así se carga y está disponible para el play como `features`.

### Inspecciona un archivo de variables en la terminal

Antes de pasar un archivo con `-e`, revisa su contenido con comandos de shell normales.

Muestra el archivo tal cual:

```bash
cat vars.yml
```

Salida de ejemplo:

```text
env_name: staging
replicas: 3
features:
  - audit
  - metrics
```

Para dar formato, convertir o consultar estos archivos, herramientas como `yq` y `jq` pueden ayudar.

Para ver un valor exactamente como lo carga Ansible, sin herramientas adicionales, imprímelo con una llamada `debug` ad-hoc. Ansible muestra el resultado como JSON sin importar el formato del archivo:

```bash
ansible localhost -i inventory.ini -m ansible.builtin.debug -a 'var=features' -e @vars.yml
```

Salida de ejemplo (abreviada):

```text
localhost | SUCCESS => {
    "features": [
        "audit",
        "metrics"
    ]
}
```

### Combina varias fuentes

```bash
ansible-playbook -i inventory.ini demo.yml -e @vars.yml -e replicas=9
```

Salida de ejemplo (abreviada):

```text
ok: [localhost] => {
    "msg": "env_name=staging (str), replicas=9 (str)"
}
```

Las fuentes se combinan en el orden en que se indican. `env_name` viene del archivo, y el `replicas=9` posterior anula el valor del archivo (como cadena, porque proviene de `key=value`). Dos archivos funcionan igual: gana el archivo posterior.

### Valores con espacios

```bash
ansible-playbook -i inventory.ini demo.yml -e "env_name='blue green'"
```

Salida de ejemplo (abreviada):

```text
ok: [localhost] => {
    "msg": "env_name=blue green (str), replicas=1 (int)"
}
```

Entre comillas el argumento `key=value` completo, y entre comillas también el valor que contiene.

### Usa extra vars con comandos ad-hoc

```bash
ansible localhost -i inventory.ini -m ansible.builtin.debug -a "var=env_name" -e env_name=prod
```

Salida de ejemplo:

```text
localhost | SUCCESS => {
    "env_name": "prod"
}
```

Aquí, `-e env_name=prod` es una variable extra, la opción `--extra-vars`, no una variable de entorno del shell. Ansible la lee como una variable para esa ejecución. `-a "var=env_name"` le indica al módulo debug qué variable imprimir. El entorno del shell no se modifica.  

### Usa booleanos en condiciones

Pasa los booleanos como JSON, o convierte la cadena con el filtro `bool`. Primero crea `when.yml` con `touch`, luego ábrelo en tu editor y pega esta tarea:

```bash
touch when.yml
```

```yaml
---
- name: Booleans demo
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Runs only when enable_audit is true
      ansible.builtin.debug:
        msg: "audit enabled"
      when: enable_audit | bool
```

Cuando el archivo exista, ejecútalo de las dos formas:

```bash
ansible-playbook -i inventory.ini when.yml -e '{"enable_audit": false}'

ansible-playbook -i inventory.ini when.yml -e enable_audit=false
```

Salida de ejemplo (abreviada), la misma para ambos comandos:

```text
TASK [Runs only when enable_audit is true] ***********************************
skipping: [localhost]
```

### Mantén los secretos fuera de la línea de comandos

Los valores pasados con `-e key=value` quedan en el historial del shell y en la lista de procesos. Guarda los secretos en un archivo cifrado y pasa el archivo:

```bash
ansible-playbook -i inventory.ini site.yml -e @secrets.yml --vault-password-file /path/to/vault-password-file
```

Usa `--ask-vault-pass` para que te pida la contraseña:

```bash
ansible-playbook -i inventory.ini site.yml -e @secrets.yml --ask-vault-pass
```

## Verificación

Imprime la variable dentro del play y ejecútalo con las opciones que vas a usar, como hace la tarea debug de `demo.yml`. Lee el valor y el tipo en la salida: si el tipo es `str` donde esperabas `int` o `bool`, cambia a la forma JSON o de archivo.

Para comprobaciones puntuales sin playbook, usa la forma ad-hoc mostrada arriba:

```bash
ansible localhost -i inventory.ini -m ansible.builtin.debug -a "var=replicas" -e replicas=3
```

## Solución de problemas

### Falta el archivo de variables

```bash
ansible-playbook -i inventory.ini demo.yml -e @missing.yml
```

Salida de ejemplo (abreviada):

```text
[ERROR]: Unable to retrieve file contents. Could not find or access '/home/jdoe/demo/missing.yml' on the Ansible Controller: [Errno 2] No such file or directory: '/home/jdoe/demo/missing.yml'
```

La ruta después de `@` se resuelve desde el directorio actual. Revisa el nombre y el directorio desde el que ejecutaste el comando.

### Un valor con espacios se divide en dos argumentos

```bash
ansible-playbook -i inventory.ini demo.yml -e env_name=blue green
```

Salida de ejemplo (última línea):

```text
ansible-playbook: error: unrecognized arguments: green
```

El shell pasó `green` como un argumento separado. Ponlo entre comillas: `-e "env_name='blue green'"`.

### Una condición falla con un valor de cadena

```bash
ansible-playbook -i inventory.ini when2.yml -e enable_audit=false
```

donde la tarea usa `when: enable_audit` directamente. Salida de ejemplo (primera línea, ansible-core 2.21):

```text
[ERROR]: Task failed: A 'when' expression failed: Conditional result (True) was derived from value of type 'str' at "<CLI option '-e'>". Conditionals must have a boolean result.
```

El valor de la línea de comandos es una cadena. Pasa el valor como JSON (`-e '{"enable_audit": false}'`) o usa `when: enable_audit | bool`.

## Advertencias

- Las variables pasadas como `key=value` son cadenas. Usa JSON o un archivo para enteros, booleanos, listas y diccionarios.
- Las extra vars anulan todas las demás fuentes de variables, incluido `set_fact`. Un play no puede cambiar una extra var una vez establecida, así que evita pasar un nombre que esperas que el play calcule.
- Prefiere el inventario, `group_vars` o los valores predeterminados de los roles para la configuración estable, y usa `-e` para las sobrescrituras por ejecución, de modo que una ejecución sea reproducible desde el repositorio.
- Nunca pases contraseñas, tokens ni claves como `-e key=value`. Usa un archivo cifrado y un archivo de contraseña de vault.
- El comportamiento de los valores de cadena en las condiciones varía entre versiones de ansible-core. El filtro `bool` o la forma JSON funcionan de manera consistente.

## Referencias

Documentacion de Ansible:

- [Using variables, "Understanding variable precedence"](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_variables.html)
- [`ansible-playbook` command-line options](https://docs.ansible.com/ansible/latest/cli/ansible-playbook.html)
- [Using encrypted variables and files](https://docs.ansible.com/ansible/latest/vault_guide/vault_using_encrypted_content.html)

[Return to main page]({{site.baseurl}}/)
