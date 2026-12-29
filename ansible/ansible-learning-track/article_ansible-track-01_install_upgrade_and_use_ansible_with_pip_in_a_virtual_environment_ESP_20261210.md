---
layout: default
title: P1 - Instalar Ansible
permalink: /install-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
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

## Instalar, actualizar y usar Ansible con pip en un entorno virtual

<!-- Tags ......: ansible, pip, python, virtual-environment, upgrade, how-to  
Aplica a   : ansible-core 2.20 y 2.21 (Python 3.12 o más reciente); verificado en Ubuntu 24.04 arm64   -->

Instala Ansible con pip dentro de un entorno virtual de Python, actualízalo a una versión más reciente de ansible-core, ejecútalo y mantén varias versiones en paralelo.

## Requisitos previos

- Una shell con Python 3.12 o más reciente. ansible-core 2.21 requiere `Requires-Python >=3.12`.
- Permiso para crear carpetas en tu directorio personal. Los pasos con pip no necesitan `sudo`.
- En Ubuntu, el módulo venv. Si `python3 -m venv` falla, instálalo con `sudo apt install python3.12-venv` (ajusta el paquete a tu versión de Python).
- Saber si ya estás dentro de un entorno virtual de Python (venv). Verifica:

  ```bash
  python3 -c "import sys; print(sys.prefix != sys.base_prefix)"
  ```

  Salida de ejemplo:

  ```text
  True
  ```

  `True` significa que estás en un venv. `False` significa que estás usando el Python del sistema. Si no estás en un venv de Python, lee el artículo para habilitarlo. Consulta "Python Virtual Environments for Command-Line Tools".

## Contexto

En la documentación de Ansible verás dos paquetes:

- **ansible-core** es el motor. Proporciona los comandos `ansible`, `ansible-playbook` y `ansible-galaxy`. Este artículo instala ansible-core.
- **ansible** es un paquete de la comunidad: ansible-core más un conjunto de colecciones (módulos y plugins). Instálalo con `pip install ansible` cuando también quieras las colecciones.

Una instalación con pip coloca los paquetes en el Python que ejecuta pip. En Ubuntu, el Python del sistema está marcado como "externally managed", así que pip se niega a instalar en él. Un entorno virtual resuelve esto: es una carpeta privada con su propio Python, pip y directorio `bin/`. Cada venv puede tener una versión distinta de ansible-core, así que puedes mantener 2.20 y 2.21 en paralelo y elegir cuál ejecutar.

```text
┌──────────────────────┐   ┌──────────────────────┐   ┌──────────────────────┐
│ ~/venvs/ansible-2.20 │   │ ~/venvs/ansible-2.21 │   │ /usr/bin/ansible     │
│ ansible-core 2.20.12 │   │ ansible-core 2.21.7  │   │ apt: core 2.16.3     │
│ bin/ansible          │   │ bin/ansible          │   │ paquete del sistema  │
└──────────────────────┘   └──────────────────────┘   └──────────────────────┘
```

Para los pasos con pip no se necesitan privilegios de root. El venv, los paquetes instalados y los comandos de ansible viven en tu directorio personal y pertenecen a tu usuario, así que puedes instalar, actualizar y eliminar todo sin `sudo`. Solo se necesita root una vez, si falta el módulo venv en Ubuntu (`python3.12-venv`), y eso es un paquete del sistema, no Ansible. Las pruebas de este artículo se ejecutaron como un usuario normal sin root.

Los dos venvs y el paquete de apt no se afectan entre sí. Qué `ansible` se ejecuta depende del `PATH` y de si hay un venv activo.

## Procedimiento

### 1. Revisa la versión de Python

```bash
# ansible-core 2.21 needs Python 3.12 or newer
python3 --version
```

Salida de ejemplo:

```text
Python 3.12.3
```

### 2. Elige la versión que vas a instalar

ansible-core se publica en series (2.20, 2.21, ...). Cada serie tiene parches (de 2.21.0 a 2.21.7) y cada serie exige una versión mínima de Python. Mira antes de fijar la versión. Los comandos de abajo solo leen del índice de paquetes y también funcionan fuera de un venv.

1. Revisa si ansible-core ya está instalado para este Python.

   ```bash
   # python3 -m pip runs the pip that belongs to this exact python3
   python3 -m pip show ansible-core
   ```

   Salida de ejemplo (aquí, el paquete de apt del sistema de pruebas; en un Python limpio se imprime `WARNING: Package(s) not found: ansible-core`):

   ```text
   Name: ansible-core
   Version: 2.16.3
   ...
   ```

2. Lista las versiones que pip puede instalar.

   ```bash
   # experimental command, read-only; it may change in a future pip release
   python3 -m pip index versions ansible-core
   ```

   Salida de ejemplo (la lista completa tiene unas 150 versiones; aquí está recortada):

   ```text
   ansible-core (2.21.7)
   Available versions: 2.21.7, 2.21.6, 2.21.5, ..., 2.11.0
     INSTALLED: 2.16.3
     LATEST:    2.21.7
   ```

   El número entre paréntesis de la primera línea, y `LATEST`, son la versión más reciente que **este Python** puede instalar. `INSTALLED` es lo que ya tiene el Python con el que ejecutaste el comando. pip oculta las versiones cuyo `Requires-Python` no coincide con tu intérprete, así que la lista puede ser más corta que la página de versiones del proyecto.

3. Comprueba qué obtendría otro Python. `--python-version` hace la misma pregunta para otro intérprete sin instalar nada.

   ```bash
   python3 -m pip index versions ansible-core --python-version 3.13
   ```

   Salida de ejemplo (solo la primera línea):

   ```text
   ansible-core (2.22.1)
   ```

   Resultados de esta prueba, según el Python que ejecuta pip:

| Python que ejecuta pip | ansible-core más reciente que pip instala |
| ---------------------- | ----------------------------------------- |
| 3.10                   | 2.17.14                                   |
| 3.12                   | 2.21.7                                    |
| 3.13                   | 2.22.1                                    |

   Por eso este artículo usa 2.21: el Python del paso 1 es 3.12, y 2.22 requiere Python 3.13 o más reciente, así que un intérprete 3.12 no puede instalarlo.


4. Elige un especificador. pip acepta varias formas; la elección define cuánto puede cambiar en una actualización posterior.

   ```text
   ┌───────────────┬───────────────────────────────────────┬─────────────────────────────┐
   │ Especificador │ Instala                               │ Úsalo cuando                │
   ╞═══════════════╪═══════════════════════════════════════╪═════════════════════════════╡
   │ (ninguno)     │ La más reciente que tu Python permite │ Venv de prueba desechable   │
   ├───────────────┼───────────────────────────────────────┼─────────────────────────────┤
   │ ==2.21.7      │ Exactamente 2.21.7                    │ Compilaciones reproducibles │
   ├───────────────┼───────────────────────────────────────┼─────────────────────────────┤
   │ ==2.21.*      │ El último parche de 2.21              │ Elección normal             │
   ├───────────────┼───────────────────────────────────────┼─────────────────────────────┤
   │ ~=2.21.0      │ Igual que ==2.21.*                    │ Quieres un límite inferior  │
   ├───────────────┼───────────────────────────────────────┼─────────────────────────────┤
   │ >=2.20,<2.22  │ Cualquier versión 2.20 o 2.21         │ Das soporte a dos series    │
   └───────────────┴───────────────────────────────────────┴─────────────────────────────┘
   ```

   Una serie nueva (2.22) puede eliminar o cambiar comportamientos, así que fija la serie y acepta solo parches. Lee las notas de la versión antes de pasar a una serie nueva. Las versiones preliminares (`2.22.0rc1`, `b1`) se ignoran salvo que agregues `--pre`; no las uses para trabajo real.

5. Si la versión que pides no existe, pip lo dice y lista lo que ignoró:

   ```text
   ERROR: Ignored the following versions that require a different python version: 2.22.0 Requires-Python >=3.13; ...
   ERROR: Could not find a version that satisfies the requirement ansible-core==2.99.* (from versions: ...)
   ERROR: No matching distribution found for ansible-core==2.99.*
   ```

   La primera línea es la pista: nombra versiones que existen pero necesitan un Python más reciente.

`pip install --dry-run` muestra una vista previa de una instalación, pero pip la rechaza en un Python del sistema administrado externamente, así que esa vista previa está en el paso 4, cuando el venv ya existe.

### 3. Crea un venv para Ansible 2.21

```bash
# creates ~/venvs/ansible-2.21 with its own python3 and pip
python3 -m venv ~/venvs/ansible-2.21
```

### 4. Instala ansible-core 2.21

```bash
# activate the venv: pip and ansible now point to it
source ~/venvs/ansible-2.21/bin/activate

# preview what would be installed; nothing changes
# quotes stop zsh (the macOS default shell) from expanding the *
pip install --dry-run "ansible-core==2.21.*"
```

Salida de ejemplo (la última línea; las anteriores muestran las descargas):

```text
Would install Jinja2-3.1.6 MarkupSafe-3.0.4 PyYAML-6.0.4 ansible-core-2.21.7 
cffi-2.1.1 cryptography-51.0.1 packaging-26.4 pycparser-3.12 resolvelib-1.2.1
```

Si la lista se ve bien, ejecuta el mismo comando sin `--dry-run`:

```bash
pip install "ansible-core==2.21.*"
```

`==2.21.*` instala el parche más reciente de la serie 2.21 (2.21.7 en el momento de la prueba).

### 5. Confirma la versión

```bash
ansible --version
```

Salida de ejemplo (la primera línea; el comando imprime después líneas de configuración):

```text
ansible [core 2.21.7]
```

### 6. Actualiza dentro de la misma serie

Si el venv ya tiene una versión anterior, actualízalo en su lugar. Este ejemplo partió de ansible-core 2.20.12 en el mismo venv:

```bash
# venv must be active; the same pattern works for a newer 2.21.x patch
pip install --upgrade "ansible-core==2.21.*"
```

Salida de ejemplo:

```text
Attempting uninstall: ansible-core
  Found existing installation: ansible-core 2.20.12
  Uninstalling ansible-core-2.20.12:
    Successfully uninstalled ansible-core-2.20.12
Successfully installed ansible-core-2.21.7
```

Ejecuta `ansible --version` de nuevo para confirmar. Para pasar a una nueva serie (por ejemplo 2.22), cambia el fijado de versión de forma deliberada y lee primero las notas de la versión.

### 7. Crea un inventario y un playbook

Crea una carpeta de trabajo:

```bash
mkdir -p ~/ansible-demo && cd ~/ansible-demo
```

Guarda esto como `inventory.ini`. Define un grupo, `local`, con un host que no usa SSH:

```ini
[local]
localhost ansible_connection=local
```

Guarda esto como `site.yml`:

{% raw %}
```yaml
---
- name: Show the Ansible environment
  hosts: local
  gather_facts: false
  tasks:
    - name: Print a message
      ansible.builtin.debug:
        msg: "Hello from ansible-core {{ ansible_version.full | default(\"unknown\") }}"
```
{% endraw %}

Prueba la conexión con el host:

```bash
# -m ping runs the ping module, which only proves Ansible can run Python on the host
ansible local -i inventory.ini -m ping
```

Salida de ejemplo (verificada; la ruta del intérprete está acortada):

```text
[WARNING]: Host 'localhost' is using the discovered Python interpreter at '~/venvs/ansible-2.21/bin/python3.12' ...
localhost | SUCCESS => {
    "ansible_facts": {
        "discovered_interpreter_python": "~/venvs/ansible-2.21/bin/python3.12"
    },
    "changed": false,
    "ping": "pong"
}
```

Ejecuta el playbook:

```bash
ansible-playbook -i inventory.ini site.yml
```

Salida de ejemplo (verificada; las líneas de advertencia del paquete `cryptography` están recortadas):

```text
PLAY [Show the Ansible environment] ********************************************

TASK [Print a message] *********************************************************
ok: [localhost] => {
    "msg": "Hello from ansible-core 2.21.7"
}

PLAY RECAP *********************************************************************
localhost                  : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0   
```

### 8. Mantén una segunda versión en paralelo

Crea un segundo venv con la versión anterior:

```bash
# instalar ansible en un ambiente virtual llamado "venv"
python3 -m venv ~/venvs/ansible-2.20

~/venvs/ansible-2.20/bin/pip install "ansible-core==2.20.*"
```

El uso del nombre `venv` es totalmente aleatorio. Podemos escoger cualquier nombre que deseamos.

{: .note }
Podemos instalar mas de una version the Ansible usando entornos virtuales de Python. Esto aplica a cualquier herramienta que se pueda instalar con PIP, no solo Ansible.

Ejecuta cada uno por su ruta completa, sin activar ninguno:

```bash
~/venvs/ansible-2.21/bin/ansible --version | head -1

~/venvs/ansible-2.20/bin/ansible --version | head -1
```

Salida de ejemplo:

```text
ansible [core 2.21.7]
ansible [core 2.20.12]
```

## Verificación

Activa un venv y confirma que las herramientas activas vienen de él:

```bash
source ~/venvs/ansible-2.21/bin/activate

which ansible

ansible --version | head -1
```

Salida de ejemplo (verificada; la carpeta personal está acortada):

```text
~/venvs/ansible-2.21/bin/ansible
ansible [core 2.21.7]
```

Sal del venv y comprueba que vuelve a usarse el paquete del sistema:

```bash
deactivate

which ansible
```

Salida de ejemplo (en el host de prueba, donde apt también había instalado ansible):

```text
/usr/bin/ansible
```

Una ejecución correcta del playbook termina con `failed=0` en la línea `PLAY RECAP`.

## Solución de problemas

### La advertencia CryptographyDeprecationWarning aparece en cada ejecución

Salida de ejemplo (abreviada):

```text
~/venvs/ansible-2.21/lib/python3.12/site-packages/ansible/_internal/_ssh/_ssh_agent.py:18: CryptographyDeprecationWarning: DSA is deprecated and support will be removed in a future release. Use a more modern signature algorithm.
  from cryptography.hazmat.primitives.asymmetric.dsa import (
```

La advertencia viene del paquete `cryptography` y no cambia los resultados. Para ocultarla en cada shell nueva, agrega esta línea a `~/.bashrc` (en macOS con zsh, usa `~/.zshrc`):

```bash
export PYTHONWARNINGS="ignore::UserWarning"
```

Luego abre una terminal nueva o ejecuta `source ~/.bashrc`. Esto oculta todos los mensajes `UserWarning`, no solo esta advertencia. Quita la línea cuando necesites verlos.

### La advertencia "discovered Python interpreter" aparece en cada comando de ansible

Salida de ejemplo (abreviada, ansible-core 2.20.12):

```text
[WARNING]: Host 'web1' is using the discovered Python interpreter at '/home/user/venvs/ansible-2.20/bin/python3.12', but future installation of another Python interpreter could cause a different interpreter to be discovered. See https://docs.ansible.com/ansible-core/2.20/reference_appendices/interpreter_discovery.html for more information.
web1 | SUCCESS => {
    "ping": "pong"
}
```

Ansible elige un intérprete de Python en cada host administrado. La advertencia indica que esa elección podría cambiar más adelante. El resultado sigue siendo correcto. Para ocultar la advertencia, agrega esta línea a `~/.bashrc`:

```bash
export ANSIBLE_PYTHON_INTERPRETER=auto_silent
```

Luego abre una terminal nueva o ejecuta `source ~/.bashrc`. La detección sigue ejecutándose, así que el intérprete puede cambiar si instalas otro Python. Para fijar un solo intérprete, define `ansible_python_interpreter` en el inventario.

## Advertencias

- **No ejecutes pip con `sudo` dentro de un venv.** Escribe archivos propiedad de root en tu directorio personal y puede romper las actualizaciones posteriores. El venv no necesita root.
- **No instales en el Python del sistema con `sudo pip` ni con `--break-system-packages`.** Puede romper las herramientas propias de Ubuntu, y el paquete ansible de apt espera su propia versión del núcleo. Usa un venv.
- **La activación dura solo para esa shell.** En una terminal nueva, `ansible` puede apuntar a otra instalación. Ejecuta la ruta completa (`~/venvs/ansible-2.21/bin/ansible`) si tienes dudas, o activa el venv de nuevo.
- **Pon entre comillas los especificadores de versión.** Sin comillas, `ansible-core==2.21.*` puede fallar en zsh con "no matches found".
- **`==2.21.*` se mantiene dentro de 2.21.** Nunca te lleva a 2.22. Cambia el fijado de versión de forma deliberada.
- **Actualizar ansible-core no actualiza las colecciones.** Las colecciones instaladas con `ansible-galaxy collection install` viven en sus propias carpetas y necesitan su propia actualización.
- **La advertencia del intérprete no es un error.** Significa que Ansible eligió el Python del propio host de destino. Para quitarla, define `ansible_python_interpreter` para el host en el inventario.
- **Los venvs no son portables.** Sus rutas están fijas en el código. Copia los `requirements` (por ejemplo con `pip freeze > requirements.txt`) a la nueva máquina y vuelve a crear el venv allí.
- **El `CryptographyDeprecationWarning` (DSA) viene del paquete `cryptography`** que instala ansible-core. No cambia los resultados de los comandos anteriores.

## Siguiente en esta ruta

- Tu primer playbook de Ansible

## Referencias

- [ansible-core en PyPI](https://pypi.org/project/ansible-core)
- [Documentación de Python](https://docs.python.org/3/library/venv.html) - `venv` (crear entornos virtuales)
- [Documentación de Ansible](https://docs.ansible.com/ansible-core/2.21/reference_appendices/interpreter_discovery.html) - descubrimiento del intérprete (la advertencia de la salida de ping)

[Return to main page]({{site.baseurl}}/)
