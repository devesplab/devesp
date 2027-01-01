---
layout: default
title: P4 - Ramas y fusión
permalink: /branches-merging-git/
parent: Ruta De Apredizaje Git
has_children: true
has_toc: false
nav_order: 4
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

## Git Track 04: Ramas y fusión

<!-- Sun 2026Nov22 14:42:00 PST  
Tags ......: git, branch, merge, conflict, switch, fast-forward, beginner, learning-track, git-track  
Aplica a   : Git 2.x (ejemplos ejecutados con Git 2.50.1)   -->

Cómo trabajar en un cambio sin alterar tu línea principal de trabajo: crear y cambiar de rama, fusionarlas de vuelta, resolver un conflicto de fusión y limpiar las ramas que ya no necesitas. Esta es la parte 4 de la ruta de aprendizaje de Git.

## Requisitos previos

- Las partes 1 a 3 de esta ruta.
- Un repositorio con al menos un commit. Los ejemplos parten de `~/code/myapp-development` con un archivo `app.txt` que contiene tres líneas (`line1`, `line2`, `line3`) en un solo commit llamado "Start app".

## Contexto

Una **rama** (branch) es una etiqueta móvil que apunta a un commit. Crear una es casi gratis: Git no copia ningún archivo. El trabajo en una rama permanece separado de las demás ramas hasta que lo fusionas.

El hábito habitual:

1. Mantén `main` funcionando.
2. Haz cada pieza de trabajo (una funcionalidad, una corrección) en su propia rama.
3. Fusiona la rama en `main` cuando el trabajo esté terminado.

`HEAD` es la rama en la que estás. Los commits nuevos se agregan a la rama en la que estás.

La fusión es de dos tipos:

```text
┌─────────────────────────────────┐   ┌─────────────────────────────────┐
│ Fast-forward                    │   │ Merge commit                    │
│ antes:   A ── B  (main)         │   │ antes:   A ── B  (main)         │
│          B ── C  (feature)      │   │          A ── D  (feature)      │
│ después: A ── B ── C            │   │ después: B ── M  (main)         │
│          (main, feature)        │   │          D ── M  (padres: B, D) │
└─────────────────────────────────┘   └─────────────────────────────────┘
```

```text
┌──────────────┬───────────────────────────────────────────────────┬─────────────────────────────────────────┐
│ Tipo         │ Cuándo ocurre                                     │ Resultado                               │
╞══════════════╪═══════════════════════════════════════════════════╪═════════════════════════════════════════╡
│ Fast-forward │ la rama que fusionas va por delante y la tuya no  │ la etiqueta avanza, sin commit nuevo    │
│              │ tiene commits nuevos                              │                                         │
├──────────────┼───────────────────────────────────────────────────┼─────────────────────────────────────────┤
│ Merge commit │ ambas ramas tienen commits nuevos                 │ un commit nuevo une los dos historiales │
└──────────────┴───────────────────────────────────────────────────┴─────────────────────────────────────────┘
```

## Procedimiento

### Listar, crear y cambiar de rama

```bash
git branch

git branch feature-login

git branch
```

Salida de ejemplo, un bloque por comando:

```text
* main
```

```text
  feature-login
* main
```

El `*` marca la rama en la que estás. Crear una rama no te cambia a ella. Cambia con `git switch`:

```bash
git switch feature-login

git branch --show-current
```

Salida de ejemplo:

```text
Switched to branch 'feature-login'
feature-login
```

`git switch -c <name>` crea una rama y te cambia a ella en un solo paso. Reemplaza al antiguo `git checkout -b <name>`, que sigue funcionando.

### Hacer commit en la rama

```bash
echo "login code" > login.txt

git add .

git commit -m "Add login"

git log --oneline --graph --decorate --all
```

Salida de ejemplo del log:

```text
* e72dd3f (HEAD -> feature-login) Add login
* 4685165 (main) Start app
```

`--graph` dibuja la forma del historial, `--decorate` muestra los nombres de las ramas y `--all` incluye todas las ramas. `main` sigue apuntando a "Start app", así que `main` todavía no tiene el login. Regresa y revisa:

```bash
git switch main

ls
```

Salida de ejemplo:

```text
app.txt
```

`login.txt` desapareció de la carpeta, porque existe solo en la otra rama. Git intercambia tus archivos cuando cambias de rama.

### Fusionar una rama (fast-forward)

```bash
git merge feature-login

ls
```

Salida de ejemplo:

```text
Updating 4685165..e72dd3f
Fast-forward
 login.txt | 1 +
 1 file changed, 1 insertion(+)
 create mode 100644 login.txt
app.txt
login.txt
```

`main` no tenía commits nuevos propios, así que Git simplemente movió la etiqueta `main` hacia adelante ("fast-forward"). No se creó ningún commit nuevo.

```bash
git log --oneline --graph --decorate --all
```

Salida de ejemplo:

```text
* e72dd3f (HEAD -> main, feature-login) Add login
* 4685165 Start app
```

Elimina la etiqueta de la rama ahora que su trabajo está en `main`:

```bash
git branch -d feature-login
```

Salida de ejemplo:

```text
Deleted branch feature-login (was e72dd3f).
```

`-d` solo elimina una rama cuyo trabajo ya fue fusionado. Esto elimina solo la etiqueta, no los commits.

### Fusionar cuando ambas ramas han cambiado

Crea una rama, haz commit en ella y luego haz commit también en `main`:

```bash
git switch -c feature-search

echo "search code" > search.txt

git add .

git commit -m "Add search"

git switch main

echo "hotfix" > hotfix.txt

git add .

git commit -m "Add hotfix"

git merge feature-search
```

Salida de ejemplo de la fusión:

```text
Merge made by the 'ort' strategy.
 search.txt | 1 +
 1 file changed, 1 insertion(+)
 create mode 100644 search.txt
```

Los historiales se bifurcaron, así que Git creó un **commit de fusión** (merge commit) para unirlos. Abre tu editor para el mensaje a menos que pases `-m`.

```bash
git log --oneline --graph --decorate --all
```

Salida de ejemplo:

```text
*   cff077c (HEAD -> main) Merge branch 'feature-search'
|\  
| * b602bac (feature-search) Add search
* | 5740cfc Add hotfix
|/  
* e72dd3f Add login
* 4685165 Start app
```

Las dos líneas del grafo muestran los dos caminos que se unieron. Volver a fusionar no hace nada:

```bash
git merge feature-search
```

Salida de ejemplo:

```text
Already up to date.
```

### Resolver un conflicto de fusión

Un **conflicto** ocurre cuando ambas ramas cambiaron las mismas líneas. Git no puede elegir, así que se detiene y te pregunta.

Crea la situación: cambia `line2` en una rama nueva y cambia también `line2` de otra forma en `main`, haciendo commit en cada una:

```bash
git switch -c feature-a

sed -i '' 's/line2/line2 from A/' app.txt

git commit -am "A edits line2"

git switch main

sed -i '' 's/line2/line2 from main/' app.txt

git commit -am "Main edits line2"

git merge feature-a
```

(`sed -i ''` es la forma de macOS. En Linux usa `sed -i` sin las comillas vacías, o edita el archivo a mano.)

Salida de ejemplo de la fusión:

```text
Auto-merging app.txt
CONFLICT (content): Merge conflict in app.txt
Automatic merge failed; fix conflicts and then commit the result.
```

La fusión está en pausa. Encuentra los archivos en conflicto:

```bash
git status --short
```

Salida de ejemplo:

```text
UU app.txt
```

`UU` significa "sin fusionar, modificado en ambos lados". Abre el archivo:

```bash
cat app.txt
```

Salida de ejemplo:

```text
line1
<<<<<<< HEAD
line2 from main
=======
line2 from A
>>>>>>> feature-a
line3
```

- Entre `<<<<<<< HEAD` y `=======` está tu lado (la rama en la que estás).
- Entre `=======` y `>>>>>>> feature-a` está el lado de la otra rama.

Edita el archivo para que contenga el resultado que quieres y **elimina las tres líneas de marcadores**. Por ejemplo:

```text
line1
line2 from A and main
line3
```

Luego márcalo como resuelto y termina la fusión:

```bash
git add app.txt

git commit -m "Merge feature-a"
```

Salida de ejemplo:

```text
[main 487f1b7] Merge feature-a
```

### Abandonar una fusión

Si no quieres resolverla ahora:

```bash
git merge --abort

git status --short
```

`git status --short` entonces no imprime nada: el repositorio vuelve a como estaba antes de la fusión.

### Eliminar o renombrar una rama

`-d` se niega a eliminar una rama que tiene trabajo sin fusionar:

```bash
git branch -d feature-b
```

Salida de ejemplo:

```text
error: the branch 'feature-b' is not fully merged
hint: If you are sure you want to delete it, run 'git branch -D feature-b'
...
```

`-D` lo fuerza. Úsalo solo cuando estés seguro de que no necesitas esos commits:

```bash
git branch -D feature-b
```

Salida de ejemplo:

```text
Deleted branch feature-b (was 4342dd6).
```

Renombra una rama con `-m`:

```bash
git branch -m feature-a feature-login

git branch
```

Salida de ejemplo del segundo comando:

```text
  feature-login
* main
```

### Los cambios sin commit te acompañan

Si editas un archivo y luego cambias de rama, Git lleva la edición contigo cuando puede:

```bash
git switch -c scratch

echo more >> app.txt

git switch main
```

Salida de ejemplo:

```text
Switched to branch 'main'
M	app.txt
```

La línea `M` te indica que `app.txt` sigue modificado. La edición ahora está en `main`. Haz commit antes de cambiar de rama, o usa `git stash` para dejar el trabajo a un lado.

## Verificación

Después de una fusión, revisa tres cosas:

```bash
git status --short

git log --oneline --graph --decorate --all

git branch
```

El estado debe estar limpio, el grafo debe mostrar la fusión que esperas y la lista de ramas debe contener solo las ramas que aún necesitas.

## Solución de problemas

### CONFLICT durante la fusión

Consulta "Resolver un conflicto de fusión". Los pasos clave son: encuentra los archivos con `git status --short`, edítalos, elimina los marcadores, `git add` y luego `git commit`.

### Hice commit con los marcadores de conflicto todavía en el archivo

Los marcadores `<<<<<<<`, `=======` y `>>>>>>>` son texto plano. Búscalos antes de hacer commit: `grep -rn '<<<<<<<' .`.

### error: the branch is not fully merged

La rama tiene commits que no están en tu rama actual. Fusiónala primero, o usa `git branch -D` si de verdad quieres descartar ese trabajo.

### Hice commits en la rama equivocada

No te preocupes. Las partes 6 y 7 muestran cómo mover o deshacer commits de forma segura.

## Advertencias

- `git branch -D` puede descartar trabajo. Úsalo solo cuando estés seguro.
- Cambia siempre a la rama **en la que** quieres fusionar antes de ejecutar `git merge`. `git merge feature` fusiona `feature` en la rama actual.
- Las fusiones fast-forward no dejan commit de fusión. Si quieres uno siempre, usa `git merge --no-ff`.
- Resolver un conflicto es una decisión de criterio. Ejecuta tus pruebas antes de hacer commit de la fusión.
- Las ramas de larga duración se alejan entre sí y generan más conflictos. Fusiona `main` en ellas con frecuencia.

## Siguiente en esta ruta

- Track 05: [Trabajar con remotos](./git-learning-track/article_git-track-05_working_with_remotes_ESP_20261122.md)

## Referencias

Documentación de Git:

- [Branches in a Nutshell](https://git-scm.com/book/en/v2/Git-Branching-Branches-in-a-Nutshell)
- [Basic Branching and Merging](https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging)

Páginas Manuales de Git en linea:

- [git-branch](https://git-scm.com/docs/git-branch/es)
- [git-status](https://git-scm.com/docs/git-status/es)
- [git-whatchanged](https://git-scm.com/docs/git-whatchanged/es)
- [git-merge](https://git-scm.com/docs/git-merge)
- [git-switch](https://git-scm.com/docs/git-switch)

[Return to main page]({{site.baseurl}}/)
