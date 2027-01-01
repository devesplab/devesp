---
layout: default
title: yq y jq
permalink: /yq-jq-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 16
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

## Instalación y uso de yq y jq para ver archivos YAML y JSON

<!-- Sun 2026Nov22 13:30:16 PST  
Tags ......: yq, jq, yaml, json, cli, bash, howto, installation, terminal  
Aplica a : jq 1.x y el wrapper de Python `yq` 4.x (los ejemplos se ejecutaron con yq 4.4.5 y jq 1.7.1)   -->

Cómo instalar `jq` y `yq` y usarlos desde la línea de comandos de Bash para mostrar, convertir y consultar archivos JSON y YAML, dirigido a lectores que conocen `cat` y las canalizaciones (pipes) pero no estas herramientas.

## Requisitos previos

- Un shell Bash (Linux o macOS).
- Python 3 y `pip`, porque `yq` es un programa de Python. En Debian y Ubuntu también necesitas el paquete `python3-venv` (consulta el error `externally-managed-environment` en "Instalar yq").
- Saber si ya estás dentro de un entorno virtual de Python (venv). Verifica:

  ```bash
  python3 -c "import sys; print(sys.prefix != sys.base_prefix)"
  ```

  Salida de ejemplo:

  ```text
  True
  ```

  `True` significa que estás en un venv. `False` significa que estás usando el Python del sistema. Si no estás en un venv de Python, lee el artículo para habilitarlo. Consulta "Python Virtual Environments for Command-Line Tools".
- Dos archivos de ejemplo en el directorio actual.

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

## Contexto

Los archivos de configuración suelen ser YAML o JSON. `cat` los muestra tal como están, pero no puede darles formato legible, convertir entre formatos ni extraer un solo valor. Dos herramientas pequeñas cubren esa necesidad:

- `jq` lee únicamente JSON. Lo imprime, lo filtra y lo transforma.
- `yq` lee YAML (y también JSON). Es un wrapper delgado alrededor de `jq`: convierte el YAML a JSON y luego ejecuta tu filtro de `jq` sobre el resultado. Por lo tanto, todo filtro de `jq` funciona con `yq`, y este imprime JSON de forma predeterminada.

Una regla simple: `jq` para JSON, `yq` para YAML.

Este artículo usa el `yq` de Python (el paquete `yq` de PyPI). Existe una segunda herramienta, sin relación, con el mismo nombre, escrita en Go y con una sintaxis distinta. Las dos no son intercambiables.

## Procedimiento

### Instalar jq

Instala primero `jq`, porque el `yq` de Python lo invoca:

```bash
# macOS (Homebrew)
brew install jq
# Debian or Ubuntu
sudo apt-get install jq
# RHEL or Fedora
sudo dnf install jq
```

Compruébalo:

```bash
jq --version
```

Salida de ejemplo:

```text
jq-1.7.1
```

### Instalar yq

`yq` se instala con `pip`, no con el gestor de paquetes de tu sistema:

```bash
pip install yq
yq --version
```

Salida de ejemplo:

```text
yq 4.4.5
jq-1.7.1
```

La segunda línea es el `jq` que encontró `yq`. Si falta, o si `yq` informa que no puede encontrar `jq`, instala `jq` como se muestra arriba.

Si `pip install yq` se detiene con `error: externally-managed-environment`, el sistema operativo protege su propio Python (es común en las versiones actuales de Debian y Ubuntu, y con el Python de Homebrew). No uses `sudo pip` ni `--break-system-packages`. Instala `yq` en un entorno virtual:

```bash
sudo apt-get update

sudo apt-get install -y python3-venv     # Debian or Ubuntu only; skip on macOS

python3 -m venv ~/.venvs/tools           # creates the folder in YOUR home directory

source ~/.venvs/tools/bin/activate

pip install yq

yq --version
```

Nota: `~/.venvs/tools` es una carpeta dentro de tu propio directorio personal (`$HOME/.venvs/tools`), por lo que este es un entorno de alcance de usuario. Pertenece a tu cuenta, no requiere `sudo` y otros usuarios del equipo no pueden verlo ni usarlo. Solo las líneas de `apt-get` modifican el sistema y requieren `sudo`. Todo lo que instales mientras el entorno esté activo, como `yq`, va a esa carpeta y a ningún otro lugar. Para eliminar el entorno más adelante, borra esa carpeta.

Ejecuta de nuevo `source ~/.venvs/tools/bin/activate` en cada terminal nueva antes de usar `yq`. Para más detalle, consulta "Python Virtual Environments for Command-Line Tools" (serie de shell, parte 4).

Si `yq --version` imprime una línea que menciona `github.com/mikefarah/yq`, tienes la herramienta de Go, y los comandos siguientes no funcionarán tal como están escritos.

### Mostrar un archivo tal como está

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

### Mostrar un archivo YAML como JSON

Usa el mismo patrón `cat file | tool .` que usarías con `jq`:

```bash
cat vars.yml | yq .
```

Salida de ejemplo:

```text
{
  "env_name": "staging",
  "replicas": 3,
  "features": [
    "audit",
    "metrics"
  ]
}
```

También puedes pasarle a `yq` el nombre del archivo directamente: `yq . vars.yml` imprime lo mismo.

### Mostrar un archivo YAML como YAML

Agrega `-y` para volver a imprimir YAML. Es útil para comprobar que un archivo se interpreta correctamente:

```bash
yq -y . vars.yml
```

Salida de ejemplo:

```text
env_name: staging
replicas: 3
features:
  - audit
  - metrics
```

### Extraer valores

Un filtro de `jq` selecciona una parte de los datos. `-r` imprime texto sin procesar y sin comillas:

```bash
yq '.replicas' vars.yml

yq -r '.env_name' vars.yml

yq -r '.features[]' vars.yml
```

Salida de ejemplo, un bloque por comando:

```text
3
staging
audit
metrics
```

Imprime una lista en una sola línea con `-c` (compacto):

```bash
yq -c '.features' vars.yml
```

Salida de ejemplo:

```text
["audit","metrics"]
```

### Canalizar a jq

Pasa el resultado convertido a `jq`, por ejemplo para obtener una salida compacta:

```bash
yq . vars.yml | jq -c .
```

Salida de ejemplo:

```text
{"env_name":"staging","replicas":3,"features":["audit","metrics"]}
```

### Trabajar con un archivo JSON

`jq` simple funciona. Dale formato legible, imprímelo en una sola línea o lee un solo valor:

```bash
jq . vars.json

jq -c . vars.json

jq -r .env_name vars.json
```

Salida de ejemplo, un bloque por comando:

```text
{
  "env_name": "prod",
  "replicas": 5
}
{"env_name":"prod","replicas":5}
prod
```

`yq` también lee archivos JSON e imprime los mismos resultados, por lo que una sola herramienta cubre ambos formatos:

```bash
yq -c . vars.json

yq -r .env_name vars.json
```

Muestra un archivo JSON como YAML:

```bash
yq -y . vars.json
```

Salida de ejemplo:

```text
env_name: prod
replicas: 5
```

## Verificación

Ambos comandos deben imprimir una versión, y un archivo conocido debe convertirse sin problemas:

```bash
jq --version && yq --version && yq -y . vars.json
```

Salida de ejemplo:

```text
jq-1.7.1
yq 4.4.5
jq-1.7.1
env_name: prod
replicas: 5
```

## Solución de problemas

### jq falla con un archivo YAML

```bash
cat vars.yml | jq .
```

Salida de ejemplo:

```text
jq: parse error: Invalid numeric literal at line 1, column 9
```

La columna 9 es el `:` después de `env_name`. Es sintaxis YAML, no JSON, y `jq` solo lee JSON. Usa `yq` en su lugar.

### yq no encuentra el archivo

```bash
yq . var.yml
```

Salida de ejemplo:

```text
yq: Error reading YAML input (var.yml): FileNotFoundError: [Errno 2] No such file or directory: 'var.yml'.
```

El comando es correcto; el nombre del archivo o el directorio no lo es. Ejecuta `ls` y compara el nombre exacto (aquí `var.yml` en lugar de `vars.yml`), y comprueba que estés en el directorio que contiene el archivo.

## Advertencias

- `yq` necesita que `jq` esté instalado. Instalar solo el paquete de Python no es suficiente.
- Instala `yq` con `pip` y comprueba cuál tienes con `yq --version`. El `yq` de Go usa una sintaxis distinta.
- `yq` imprime JSON a menos que agregues `-y`. Usa `-r` cuando quieras texto plano para usarlo en un script.
- Convertir YAML a JSON y de vuelta con `-y` no conserva los comentarios ni el formato.
- Debe haber un entorno virtual activo (`source ~/.venvs/tools/bin/activate`) siempre que invoques un `yq` instalado dentro de él. Una terminal nueva empieza sin él.

## Referencias

- Manual de `jq`: https://jqlang.github.io/jq/manual/
- `yq` (wrapper de Python para `jq`) en PyPI: https://pypi.org/project/yq/

[Return to main page]({{site.baseurl}}/).
