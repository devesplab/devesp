---
layout: default
title: P7 - Rebase e historial limpio
permalink: /undo-merging-git/
parent: Ruta De Apredizaje Git
has_children: true
has_toc: false
nav_order: 7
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

## Git Track 07: Rebase e historial limpio

<!-- Sun 2026Nov22 14:47:35 PST
Tags ......: git, rebase, squash, cherry-pick, history, interactive-rebase, merge, intermediate, learning-track, git-track  
Aplica a   : Git 2.x (ejemplos ejecutados con Git 2.50.1)   -->

Cómo mantener legible el historial de un proyecto: hacer rebase de una rama sobre el `main` más reciente, combinar con squash un montón de commits pequeños en uno solo, copiar un único commit a otra rama y recuperarte de un conflicto durante un rebase. Esta es la parte 7 de la serie de aprendizaje de Git.

## Requisitos previos

- Las partes 1 a 6 de esta serie, especialmente la parte 4 (merge) y la parte 6 (reset y el reflog).
- Un repositorio de práctica. Haz primero estos ejercicios en ramas desechables.
- Regla que debes recordar antes de empezar: **no reescribas commits que otras personas ya tienen.** Rebase y squash crean commits nuevos con hashes nuevos.

## Contexto

Hay tres formas comunes de unir trabajo. Producen historiales distintos:

```text
┌────────┬────────────────────────────────────────────┬─────────────────────┬────────────────────────────────┐
│ Método │ Historial después                          │ ¿Commit de merge?   │ ¿Cambian los hashes?           │
╞════════╪════════════════════════════════════════════╪═════════════════════╪════════════════════════════════╡
│ merge  │ conserva ambas líneas de trabajo y las une │ sí (o fast-forward) │ no                             │
├────────┼────────────────────────────────────────────┼─────────────────────┼────────────────────────────────┤
│ rebase │ una sola línea recta                       │ no                  │ sí, en los commits reaplicados │
├────────┼────────────────────────────────────────────┼─────────────────────┼────────────────────────────────┤
│ squash │ tus commits se convierten en uno           │ no                  │ sí, un commit nuevo            │
└────────┴────────────────────────────────────────────┴─────────────────────┴────────────────────────────────┘
```

**Rebase** toma los commits de tu rama y los reaplica, uno a la vez, encima de otra rama. El contenido es el mismo, pero los commits son nuevos, por lo que reciben hashes nuevos. El resultado es una línea recta sin commit de merge.

**Squash** combina varios commits en uno. Se usa para reemplazar commits como "wip", "fix typo" y "try again" por un solo commit limpio antes de compartir.

**Cherry-pick** copia un commit de otra rama a la rama actual.

## Procedimiento

### Hacer rebase de una rama sobre main

Se creó una rama `feature` a partir de `main`. Desde entonces, `main` recibió un commit nuevo:

```bash
git log --oneline --graph --all
```

Salida de ejemplo:

```text
* 33b9fd4 Main work 1
| * 563c145 Feature step 2
| * e3df1e2 Feature step 1
|/  
* 50b03e6 Start
```

El historial se ha bifurcado. Haz rebase de `feature` encima del `main` actual:

```bash
git switch feature

git rebase main
```

Salida de ejemplo:

```text
Rebasing (1/2)Rebasing (2/2)Successfully rebased and updated refs/heads/feature.
```

```bash
git log --oneline --graph --all
```

Salida de ejemplo:

```text
* 0515e85 Feature step 2
* e5faf9d Feature step 1
* 33b9fd4 Main work 1
* 50b03e6 Start
```

Los dos commits de feature quedan encima de `Main work 1` y tienen hashes nuevos (`e5faf9d` y `0515e85`, que antes eran `e3df1e2` y `563c145`). Ahora, hacer merge en `main` es un simple fast-forward:

```bash
git switch main

git merge feature
```

Salida de ejemplo:

```text
Updating 33b9fd4..0515e85
Fast-forward
 f1.txt | 1 +
 f2.txt | 1 +
 2 files changed, 2 insertions(+)
 create mode 100644 f1.txt
 create mode 100644 f2.txt
```

### Combinar varios commits en uno con squash (rebase interactivo)

Hiciste cuatro commits de trabajo en progreso y quieres uno solo antes de compartir:

```bash
git log --oneline -5
```

Salida de ejemplo:

```text
f69a2a3 wip 4
84b8623 wip 3
bfe7e31 wip 2
31547ea wip 1
0515e85 Feature step 2
```

Inicia un rebase interactivo sobre los últimos cuatro commits:

```bash
git rebase -i HEAD~4
```

`HEAD~4` significa "los cuatro commits anteriores a HEAD". Git abre tu editor con una lista de tareas, con el commit más antiguo primero:

```text
pick 31547ea # wip 1
pick bfe7e31 # wip 2
pick 84b8623 # wip 3
pick f69a2a3 # wip 4
```

Debajo de la lista, Git imprime como comentarios los comandos disponibles. Los que más necesitarás:

- `pick`: conserva el commit tal como está.
- `squash` (o `s`): fusiona el commit con el que está **encima** y combina sus mensajes.
- `fixup` (o `f`): igual que `squash`, pero descarta el mensaje de este commit.
- `reword` (o `r`): conserva el commit pero edita su mensaje.
- `drop` (o `d`): elimina el commit.

Cambia la palabra al inicio de las líneas 2 a 4 de `pick` a `squash` y guarda el archivo:

```text
pick 31547ea # wip 1
squash bfe7e31 # wip 2
squash 84b8623 # wip 3
squash f69a2a3 # wip 4
```

Luego Git abre el editor de nuevo con el mensaje combinado para que puedas reescribirlo. (En la ejecución de ejemplo, un editor automatizado aceptó el mensaje predeterminado.) Revisa el resultado:

```bash
git log --oneline -3

git log -1 --format=%B

git show --stat --oneline HEAD
```

Salida de ejemplo:

```text
9b3a599 wip 1
0515e85 Feature step 2
e5faf9d Feature step 1
```

```text
wip 1

wip 2

wip 3

wip 4

```

```text
9b3a599 wip 1
 w1.txt | 1 +
 w2.txt | 1 +
 w3.txt | 1 +
 w4.txt | 1 +
 4 files changed, 4 insertions(+)
```

Cuatro commits se convirtieron en uno con los cambios de los cuatro. En el uso real, reemplaza los mensajes por una sola línea clara, como `Add worker files`. Los commits que estén **después** de los que reescribes también reciben hashes nuevos, porque cada hash depende de su padre.

### Combinar con squash una rama completa al hacer merge

`git merge --squash` fusiona los cambios de una rama en tu directorio de trabajo y en el área de preparación **sin** crear un commit, para que puedas confirmarlos como uno solo:

```bash
git merge --squash topic

git status --short

git commit -m "Add topic (squashed)"
```

Salida de ejemplo:

```text
Updating 0515e85..02da084
Fast-forward
Squash commit -- not updating HEAD
 t1.txt | 1 +
 t2.txt | 1 +
 2 files changed, 2 insertions(+)
 create mode 100644 t1.txt
 create mode 100644 t2.txt
A  t1.txt
A  t2.txt
[main 9ed0f31] Add topic (squashed)
 2 files changed, 2 insertions(+)
 create mode 100644 t1.txt
 create mode 100644 t2.txt
```

La rama `topic` tenía dos commits y `main` recibió uno. La rama en sí no cambia, así que elimínala después con `git branch -D topic` si ya no la necesitas. Se requiere `-D` porque Git no considera el commit combinado con squash como un merge.

### Copiar un commit a otra rama (cherry-pick)

Una rama `hotfixes` tiene dos commits y quieres solo el primero en `main`:

```bash
git log --oneline hotfixes -2

git cherry-pick 5a73402

git log --oneline -3
```

Salida de ejemplo:

```text
d79e987 Fix two
5a73402 Fix one
[main 5428afd] Fix one
 Date: Sun Nov 22 14:46:50 2026 -0800
 1 file changed, 1 insertion(+)
 create mode 100644 h1.txt
5428afd Fix one
2e5fa67 Main work 2
9ed0f31 Add topic (squashed)
```

La copia tiene un **hash nuevo** (`5428afd`), porque tiene un padre distinto. El commit original permanece en `hotfixes`. Un cherry-pick puede generar conflictos como un merge. Resuélvelo y luego ejecuta `git cherry-pick --continue`, o cancélalo con `git cherry-pick --abort`.

### Resolver un conflicto durante un rebase

Si tus commits cambian las mismas líneas que la rama sobre la que haces rebase, Git se detiene:

```bash
git rebase main
```

Salida de ejemplo:

```text
Rebasing (1/1)Auto-merging conflict.txt
CONFLICT (add/add): Merge conflict in conflict.txt
error: could not apply 8dd4f01... c1 adds conflict.txt
hint: Resolve all conflicts manually, mark them as resolved with
hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
hint: You can instead skip this commit: run "git rebase --skip".
hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
...
```

Encuentra el archivo y corrígelo exactamente como en la parte 4: ábrelo, elige el contenido y elimina las líneas `<<<<<<<`, `=======` y `>>>>>>>`.

```bash
git status --short
```

Salida de ejemplo:

```text
AA conflict.txt
```

`AA` significa "agregado por ambos". Después de editar, prepara el archivo y continúa (**no** ejecutes `git commit`; el rebase crea el commit):

```bash
git add conflict.txt

git rebase --continue

git log --oneline -3
```

Salida de ejemplo:

```text
[detached HEAD 55cf543] c1 adds conflict.txt
 1 file changed, 1 insertion(+), 1 deletion(-)
Successfully rebased and updated refs/heads/c1.
55cf543 c1 adds conflict.txt
8c67de6 main adds conflict.txt
5428afd Fix one
```

El mensaje `detached HEAD` es normal durante un rebase. Puede ocurrir un conflicto por cada commit que se reaplica, así que repite la corrección y `--continue` hasta que termine.

### Cancelar un rebase

Si el conflicto es más de lo que quieres resolver:

```bash
git rebase --abort

git branch --show-current

git log --oneline -2
```

Salida de ejemplo:

```text
c3
e606312 c3 adds conflict.txt
5428afd Fix one
```

Tu rama queda exactamente como estaba antes de empezar. `git rebase --skip` descarta en su lugar el commit que genera el conflicto.

### Rebase al hacer pull

`git pull` normalmente hace merge. Para reaplicar tus commits locales encima de los del remoto, usa `git pull --rebase`, o conviértelo en el comportamiento predeterminado:

```bash
git config --global pull.rebase true

git config --global --get pull.rebase
```

Salida de ejemplo:

```text
true
```

Elige un estilo por equipo y úsalo de forma consistente. Elimina la configuración con `git config --global --unset pull.rebase`.

## Verificación

Después de un rebase o un squash, confirma el resultado antes de hacer push:

```bash
git status --short

git log --oneline --graph --all

git diff main..HEAD --stat
```

El grafo debe tener la forma que esperas, y `git diff --stat` debe listar exactamente los archivos que querías cambiar. Si algo se ve mal, ejecuta `git reflog`, encuentra el commit anterior al rebase y ejecuta `git reset --hard <hash>` (consulta la parte 6).

## Solución de problemas

### Estoy a mitad de un rebase y no sé qué hacer

Ejecuta `git status`. Indica el estado ("interactive rebase in progress") y el siguiente paso. Tus opciones son `git rebase --continue`, `git rebase --skip` o `git rebase --abort`.

### error: you have staged changes in your working tree

En un rebase que se detuvo para editar, tienes cambios preparados que aún no se han confirmado. Confírmalos con `git commit --amend` si pertenecen al commit actual, o con `git commit` si son nuevos. Luego ejecuta `git rebase --continue`.

### It seems that there is already a rebase-merge directory

Un rebase anterior se interrumpió, por ejemplo cuando se terminó un comando a la fuerza. Ejecuta `git rebase --abort` (o `--continue`). Solo como último recurso, elimina `.git/rebase-merge` manualmente.

### Mi push es rechazado después de un rebase

Reescribiste commits que ya existen en el servidor. En una rama que solo usas tú, ejecuta `git push --force-with-lease`. En una rama compartida, no hagas force-push. Usa `git revert` (parte 6) o consulta al equipo.

## Advertencias

- Nunca hagas rebase ni squash de commits que otras personas ya descargaron. Se crean commits distintos con los mismos cambios, y tus compañeros terminan con duplicados y conflictos.
- Rebase cambia los hashes. Cualquier herramienta, ticket o documento que haga referencia a los hashes anteriores apuntará a commits que ya no existen en la rama.
- Squash oculta los pasos individuales. Consérvalos cuando los pasos ayuden a quien revisa, y usa squash cuando sean ruido.
- Un rebase puede resolver cosas de forma silenciosa de una manera que compila pero es incorrecta. Ejecuta tus pruebas después de un rebase.
- `git rebase -i` reescribe commits a partir del punto que elijas. Elige el punto de inicio con cuidado: `HEAD~4` reescribe los últimos cuatro.
- Los commits copiados con cherry-pick son copias. El mismo cambio puede terminar aplicado dos veces si más adelante haces merge de la rama original, lo cual normalmente se fusiona sin problemas pero conviene saberlo.

## Siguiente en esta serie

- Track 08: [Claves SSH y autenticación](./git-learning-track/article_git-track-08_ssh_keys_and_authentication_ESP_20261122.md)

## Referencias

Documentación de Git:

- [Reorganizar el Trabajo Realizado](https://git-scm.com/book/es/v2/Ramificaciones-en-Git-Reorganizar-el-Trabajo-Realizado)
- [Reescribiendo la Historia](https://git-scm.com/book/es/v2/Herramientas-de-Git-Reescribiendo-la-Historia)

Páginas Manuales de Git en linea:

- [git-rebase](https://git-scm.com/docs/git-rebase)
- [git-cherry-pick](https://git-scm.com/docs/git-cherry-pick)

[Return to main page]({{site.baseurl}}/)
