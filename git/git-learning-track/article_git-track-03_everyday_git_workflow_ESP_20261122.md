---
layout: default
title: P3 - Flujo de trabajo diario con Git
permalink: /daily-workflow-git/
parent: Ruta De Apredizaje Git
has_children: true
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

## Git Track 03: Flujo de trabajo diario con Git

<!-- Sun 2026Nov22 14:41:12 PST  
Tags ......: git, workflow, staging, diff, restore, gitignore, log, rm, beginner, learning-track, git-track  
Aplica a : Git 2.x (ejemplos ejecutados con Git 2.50.1)   -->

Los comandos que usas todos los días: preparar archivos y carpetas, revisar cambios, deshacer una edición antes de confirmarla, ignorar archivos que nunca quieres rastrear, dejar de rastrear un archivo que se confirmó por error y leer el historial. Esta es la parte 3 de la serie de aprendizaje de Git.

## Requisitos previos

- Las partes 1 y 2 de esta serie: 
  - [Qué es Git y tu primer repositorio](./article_git-track-01_what_git_is_and_your_first_repository_ESP_20261122.md)
  - [Configuración de Git](./article_git-track-02_setting_up_git_ESP_20261122.md)
- Un repositorio con una identidad configurada. Los ejemplos usan `~/code/myapp-development` y `jdoe <jdoe@example.com>`.
- Los ejemplos comienzan con esta estructura de carpetas, creada en un repositorio nuevo:

  ```bash
  mkdir src docs

  echo "print('hi')" > src/app.py

  echo "notes" > docs/notes.txt

  echo "# myapp" > README.md
  ```

## Contexto

Todo cambio pasa por el mismo ciclo: editas archivos, miras qué cambió, preparas los cambios que quieres y los confirmas. La mayoría de los comandos que siguen son distintas formas de ver, elegir o deshacer los cambios de ese ciclo.

Vale la pena aprender una sola vez los códigos de dos letras de `git status --short`:

```text
┌────────┬──────────────────────────────────────────────────────────┬────────────────────────────────┐
│ Código │ Significado                                              │ Visto arriba después de        │
╞════════╪══════════════════════════════════════════════════════════╪════════════════════════════════╡
│ '??'   │ sin seguimiento: Git ve el archivo pero no lo administra │ al crear archivos              │
├────────┼──────────────────────────────────────────────────────────┼────────────────────────────────┤
│ 'A '   │ agregado: en el área de preparación como archivo nuevo   │ git add src/                   │
├────────┼──────────────────────────────────────────────────────────┼────────────────────────────────┤
│ ' M'   │ modificado en el directorio de trabajo, sin preparar     │ al editar un archivo rastreado │
├────────┼──────────────────────────────────────────────────────────┼────────────────────────────────┤
│ 'D '   │ eliminado y preparado                                    │ git rm                         │
├────────┼──────────────────────────────────────────────────────────┼────────────────────────────────┤
│ 'R '   │ renombrado y preparado                                   │ git mv                         │
└────────┴──────────────────────────────────────────────────────────┴────────────────────────────────┘
```

La primera columna es el área de preparación y la segunda es el directorio de trabajo.

## Procedimiento

### Prepara archivos y carpetas

Mira qué conoce Git:

```bash
git status --short
```

Salida de ejemplo:

```text
?? README.md
?? docs/
?? src/
```

Prepara una carpeta y luego verifica:

```bash
git add src/

git status --short
```

Salida de ejemplo:

```text
A  src/app.py
?? README.md
?? docs/
```

Prepara varias rutas en un solo comando y confirma:

```bash
git add README.md docs

git commit -m "Add app, docs and README"
```

Salida de ejemplo:

```text
[main (root-commit) a7f5b9a] Add app, docs and README
 3 files changed, 3 insertions(+)
 create mode 100644 README.md
 create mode 100644 docs/notes.txt
 create mode 100644 src/app.py
```

Nombrar las rutas, como arriba, prepara solo lo que pretendes. `git add .` prepara todo lo que está bajo la carpeta actual, incluidos los archivos que olvidaste.

### Revisa un cambio antes de prepararlo

```bash
echo "print('hello')" > src/app.py

git status --short

git diff
```

Salida de ejemplo:

```text
 M src/app.py
diff --git a/src/app.py b/src/app.py
index 9f1b437..b376c99 100644
--- a/src/app.py
+++ b/src/app.py
@@ -1 +1 @@
-print('hi')
+print('hello')
```

El espacio inicial en ` M` significa "modificado, sin preparar". En el diff, `-` es la línea anterior y `+` es la línea nueva.

### Descarta una edición que no has preparado

```bash
git restore src/app.py

cat src/app.py
```

Salida de ejemplo:

```text
print('hi')
```

El archivo vuelve a su último estado confirmado. **Esto no se puede deshacer**: la edición se pierde, porque Git nunca la guardó.

### Quita un archivo del área de preparación pero conserva la edición

```bash
git add src/app.py

git restore --staged src/app.py

git status --short
```

Salida de ejemplo:

```text
 M src/app.py
```

El archivo salió del área de preparación, pero tu edición sigue en el directorio de trabajo.

### Ignora archivos que nunca quieres rastrear

La salida de compilación, los registros y los secretos locales no deben confirmarse. Indícalo en un archivo `.gitignore` en la raíz del repositorio, un patrón por línea:

```text
build/
*.log
local.env
```

Sin él, Git muestra esos archivos como no rastreados. Con él, desaparecen de `git status`:

```bash
git status --short
```

Salida de ejemplo después de agregar `.gitignore`:

```text
?? .gitignore
```

Pregúntale a Git qué regla ignora un archivo:

```bash
git check-ignore -v build/out.bin run.log local.env
```

Salida de ejemplo:

```text
.gitignore:1:build/	build/out.bin
.gitignore:2:*.log	run.log
.gitignore:3:local.env	local.env
```

Cada línea tiene la forma `file:line:pattern`, seguida de la ruta que coincidió. Confirma el propio `.gitignore` para que todo el equipo comparta las reglas:

```bash
git add .gitignore

git commit -m "Add .gitignore"
```

### Deja de rastrear un archivo que se confirmó por error

Una regla de `.gitignore` no afecta a los archivos que Git ya rastrea. Supón que una carpeta `cache/` se confirmó antes de ser ignorada. Después de agregar `cache/` a `.gitignore` y editar un archivo en caché, Git sigue informando el cambio:

```bash
git status --short
```

Salida de ejemplo:

```text
 M .gitignore
 M cache/data.tmp
```

Quita los archivos del seguimiento de Git pero consérvalos en el disco, usando `--cached`:

```bash
git rm -r --cached cache

git status --short
```

Salida de ejemplo:

```text
rm 'cache/data.tmp'
 M .gitignore
D  cache/data.tmp
```

Confirma la eliminación junto con la regla de ignorado:

```bash
git add .gitignore

git commit -m "Stop tracking cache"

git status --short

ls cache
```

Salida de ejemplo:

```text
[main 914eff7] Stop tracking cache
 2 files changed, 1 insertion(+), 1 deletion(-)
 delete mode 100644 cache/data.tmp
data.tmp
```

Las primeras líneas son el resultado del commit. `git status --short` no imprime nada, y `ls cache` muestra `data.tmp`: el archivo sigue en el disco, pero Git ya no lo rastrea.

Las versiones antiguas permanecen en el historial. Si un archivo contenía un secreto, quitarlo de esta forma no es suficiente. Trata el secreto como expuesto y cámbialo.

### Elimina o renombra un archivo rastreado

`git rm` elimina un archivo y prepara la eliminación. `git mv` renombra y prepara el cambio de nombre:

```bash
git rm docs/notes.txt

git commit -m "Remove notes"

git mv README.md README.rst

git status --short
```

Salida de ejemplo del último comando:

```text
R  README.md -> README.rst
```

### Lee el historial

Limita el registro a un archivo y muestra el parche del último cambio:

```bash
git log --oneline -3 -- src/app.py

git log -p -1 -- src/app.py
```

Salida de ejemplo:

```text
6f1ea20 Change app
a7f5b9a Add app, docs and README
commit <full 40-character hash>
Author: jdoe <jdoe@example.com>
Date:   Sun Nov 22 14:40:41 2026 -0800

    Change app

diff --git a/src/app.py b/src/app.py
index 9f1b437..fafa8cb 100644
--- a/src/app.py
+++ b/src/app.py
@@ -1 +1 @@
-print('hi')
+print('v3')
```

Agrega `--stat` para ver un resumen de los archivos que cambió cada commit:

```bash
git log --stat --oneline -2
```

Salida de ejemplo:

```text
6f1ea20 Change app
 src/app.py | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
914eff7 Stop tracking cache
 .gitignore     | 1 +
 cache/data.tmp | 1 -
 2 files changed, 1 insertion(+), 1 deletion(-)
```

Filtra por autor con `git log --author=jdoe --oneline`.

### Escribe un mensaje de commit más largo

Pon el mensaje en un archivo. La primera línea es el asunto, luego una línea en blanco y después el cuerpo:

```text
Subject line

Body paragraph one.
Body paragraph two.
```

```bash
git commit --allow-empty -F msg.txt

git log -1 --format=%B
```

Salida de ejemplo del segundo comando:

```text
Subject line

Body paragraph one.
Body paragraph two.
```

`-F` lee el mensaje desde un archivo. `--allow-empty` está aquí solo para que el ejemplo funcione sin nada preparado.

### Haz un commit sin cambios

A veces necesitas un commit nuevo sin nada dentro, por ejemplo para que una automatización vuelva a notar la rama:

```bash
git commit --allow-empty -m "Trigger a pipeline run"
```

Salida de ejemplo:

```text
[main c8542b7] Trigger a pipeline run
```

## Verificación

El ciclo funciona cuando `git status --short` muestra solo lo que esperas, `git diff --staged` muestra exactamente lo que contendrá el siguiente commit, y `git log --oneline` muestra los commits que hiciste. Usa estos tres comandos antes de cada commit.

## Solución de problemas

### Mi regla de .gitignore no funciona

O el archivo ya está rastreado (usa `git rm -r --cached <path>` como se mostró arriba), o el patrón es incorrecto. Usa `git check-ignore -v <path>` para ver qué regla coincide. Si no imprime nada, ninguna regla coincide.

### Restauré un archivo y perdí mi trabajo

`git restore <file>` descarta las ediciones sin preparar y Git no puede recuperarlas. Antes de restaurar, ejecuta `git diff <file>` para comprobar qué se va a perder. La parte 6 cubre las herramientas de deshacer que son seguras.

### git add no agregó mi carpeta vacía

Git rastrea archivos, no carpetas. Una carpeta sin archivos es invisible. Coloca un archivo de marcador dentro, como `.gitkeep`.

## Advertencias

- `git restore <file>` y `git restore .` descartan de forma permanente las ediciones sin preparar.
- `git add .` y `git commit -a` pueden incluir archivos que no pretendías. Revisa `git status` primero.
- `.gitignore` solo afecta a los archivos sin rastrear. No elimina los archivos que ya están rastreados.
- Quitar un archivo del seguimiento no lo quita del historial, y un secreto que alguna vez se confirmó debe tratarse como expuesto.
- Mantén específicos los patrones de `.gitignore`. `*` o `*.txt` pueden ocultar archivos que necesitas.
- Un commit vacío sigue siendo un commit real en el historial. Úsalo con moderación.

## Siguiente en esta serie

- Track 04: [Ramas y fusión](./git-learning-track/article_git-track-04_branches_and_merging_ESP_20261122.md)

## Referencias

Documentación de Git:

- [Guardando cambios en el Repositorio](https://git-scm.com/book/es/v2/Fundamentos-de-Git-Guardando-cambios-en-el-Repositorio)
- [gitignore](https://git-scm.com/docs/gitignore)

Páginas Manuales de Git en linea:

- [git-restore](https://git-scm.com/docs/git-restore/es)
- [git-rm](https://git-scm.com/docs/git-rm/es)

[Return to main page]({{site.baseurl}}/)
