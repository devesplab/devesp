---
layout: default
title: P5 - Trabajar con remotos
permalink: /branches-merging-git/
parent: Ruta De Apredizaje Git
has_children: true
has_toc: false
nav_order: 5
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

## Git Track 05: Trabajar con remotos

<!-- Sun 2026Nov22 14:44:05 PST  
Tags ......: git, remote, clone, fetch, pull, push, origin, upstream, prune, beginner, learning-track, git-track  
Aplica a : Git 2.x (ejemplos ejecutados con Git 2.50.1 contra un repositorio bare local)   -->

Cómo compartir un repositorio: agrega e inspecciona remotos, sube tus commits, descarga y trae el trabajo de otras personas, limpia las ramas eliminadas y cambia la dirección de un remoto. Los ejemplos usan un repositorio bare en una carpeta como "servidor", de modo que puedas practicar sin conexión. Esta es la parte 5 del itinerario de aprendizaje de Git.

## Requisitos previos

- Las partes 1 a 4 de este itinerario.
- Dos ventanas de terminal o dos carpetas, para representar a dos personas (`jane` y `john`).
- Para el uso real, una cuenta en un servicio de alojamiento de Git (por ejemplo `https://github.com`). Los comandos que requieren una cuenta están marcados más abajo y no se ejecutaron para este artículo.

## Contexto

Un **remoto** es otra copia del repositorio, normalmente en un servidor, a la que puedes subir y de la que puedes traer cambios. Git le asigna un nombre corto a cada remoto. Por convención, aquel desde el que clonaste se llama `origin`.

Cuatro verbos son importantes:

```text
┌───────────┬──────────────────────────────────────────────────────────┬───────────────────────┐
│ Comando   │ Qué hace                                                 │ ¿Cambia tus archivos? │
╞═══════════╪══════════════════════════════════════════════════════════╪═══════════════════════╡
│ git clone │ copia un repositorio remoto completo a una carpeta nueva │ los crea              │
├───────────┼──────────────────────────────────────────────────────────┼───────────────────────┤
│ git fetch │ descarga commits nuevos, actualiza origin/<branch>       │ no                    │
├───────────┼──────────────────────────────────────────────────────────┼───────────────────────┤
│ git pull  │ fetch y luego merge en tu rama actual                    │ sí                    │
├───────────┼──────────────────────────────────────────────────────────┼───────────────────────┤
│ git push  │ sube tus commits al remoto                               │ no                    │
└───────────┴──────────────────────────────────────────────────────────┴───────────────────────┘
```

Git mantiene en tu repositorio una copia de solo lectura de cada rama remota, con nombres como `origin/main`. `fetch` actualiza esas copias. `pull` es `fetch` seguido de un merge.

Un servicio de alojamiento te da una URL como `https://github.com/jdoe/myapp-development.git`. Un repositorio **bare** es un repositorio sin archivos de trabajo, solo historial. Es lo que guarda un servidor. Para practicar, puedes crear uno en cualquier carpeta:

```bash
git init --bare myapp-development.git
```

Salida de ejemplo:

```text
Initialized empty Git repository in /home/jdoe/server/myapp-development.git/
```

## Procedimiento

### Conectar un repositorio local a un remoto

Jane tiene un repositorio local con un commit y todavía no tiene ningún remoto:

```bash
git remote -v
```

Esto no imprime nada. Agrega el remoto usando la carpeta como su dirección (para un servicio de alojamiento usarías en su lugar su URL `https://` o `ssh`):

```bash
git remote add origin /home/jdoe/server/myapp-development.git

git remote -v
```

Salida de ejemplo del segundo comando:

```text
origin	/home/jdoe/server/myapp-development.git (fetch)
origin	/home/jdoe/server/myapp-development.git (push)
```

Con un servicio de alojamiento, el comando tiene la misma forma:

```bash
git remote add origin https://github.com/jdoe/myapp-development.git
```

Primero necesitas un repositorio vacío existente en el servicio. Este comando se muestra como una forma de uso y no se ejecutó contra el servicio.

### Hacer el primer push

```bash
git push -u origin main
```

Salida de ejemplo:

```text
To /home/jdoe/server/myapp-development.git
 * [new branch]      main -> main
branch 'main' set up to track 'origin/main'.
```

`-u` vincula tu `main` con `origin/main`, de modo que después puedas ejecutar simplemente `git push` y `git pull`. Consulta el vínculo y el estado:

```bash
git branch -vv

git status
```

Salida de ejemplo:

```text
* main e880e0e [origin/main] Add README
```

```text
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
```

### Clonar un repositorio

John obtiene su propia copia:

```bash
git clone /home/jdoe/server/myapp-development.git

cd myapp-development

git remote -v

git log --oneline
```

Salida de ejemplo del primer y del último comando:

```text
Cloning into 'myapp-development'...
done.
```

```text
e880e0e Add README
```

`git remote -v` muestra `origin` apuntando a la carpeta desde la que clonaste, por lo que un clon no necesita `remote add`. Con un servicio de alojamiento ejecutarías `git clone https://github.com/jdoe/myapp-development.git`.

### Compartir un cambio

John hace commit y push:

```bash
echo "feature" > f.txt

git add .

git commit -m "John adds f"

git push
```

Salida de ejemplo del push:

```text
To /home/jdoe/server/myapp-development.git
   e880e0e..45b5695  main -> main
```

### Obtener el trabajo de otras personas: fetch y pull

De vuelta en el repositorio de Jane, todavía no ha cambiado nada. `git fetch` descarga los commits de John, pero no toca los archivos de ella:

```bash
git fetch

git status
```

Salida de ejemplo:

```text
From /home/jdoe/server/myapp-development
   e880e0e..45b5695  main       -> origin/main
```

```text
On branch main
Your branch is behind 'origin/main' by 1 commit, and can be fast-forwarded.
  (use "git pull" to update your local branch)

nothing to commit, working tree clean
```

Mira lo que llegó antes de aceptarlo:

```bash
git log --oneline origin/main
```

Salida de ejemplo:

```text
45b5695 John adds f
e880e0e Add README
```

Ahora tráelo a tu rama:

```bash
git pull
```

Salida de ejemplo:

```text
Updating e880e0e..45b5695
Fast-forward
 f.txt | 1 +
 1 file changed, 1 insertion(+)
 create mode 100644 f.txt
```

`fetch` siempre es seguro. `pull` cambia tus archivos y puede causar un conflicto de merge (parte 4).

### Eliminar una rama remota y ordenar

Jane sube una rama `old-feature`. John la elimina en el servidor:

```bash
git push origin --delete old-feature
```

Salida de ejemplo:

```text
To /home/jdoe/server/myapp-development.git
 - [deleted]         old-feature
```

El repositorio de Jane todavía la recuerda:

```bash
git branch -r
```

Salida de ejemplo:

```text
  origin/HEAD -> origin/main
  origin/main
  origin/old-feature
```

`--prune` elimina las copias obsoletas:

```bash
git fetch --prune

git branch -r
```

Salida de ejemplo:

```text
From /home/jdoe/server/myapp-development
 - [deleted]         (none)     -> origin/old-feature
  origin/HEAD -> origin/main
  origin/main
```

`git remote prune origin` hace lo mismo sin descargar. Ninguno de los dos comandos toca tus propias ramas locales. Elimínalas con `git branch -d`.

### Cuando se rechaza un push

Si el servidor tiene commits que tú no tienes, Git rechaza tu push:

```bash
git push
```

Salida de ejemplo:

```text
To /home/jdoe/server/myapp-development.git
 ! [rejected]        main -> main (fetch first)
error: failed to push some refs to '/home/jdoe/server/myapp-development.git'
hint: Updates were rejected because the remote contains work that you do not
hint: have locally. This is usually caused by another repository pushing to
hint: the same ref. If you want to integrate the remote changes, use
hint: 'git pull' before pushing again.
...
```

El remoto va adelante. Ejecuta `git pull`, resuelve cualquier conflicto y luego haz push de nuevo. No fuerces el push para evitar esto (consulta Advertencias).

### Renombrar, quitar o cambiar un remoto

```bash
git remote rename origin upstream

git remote rm upstream

git remote add origin https://github.com/jdoe/myapp-development.git

git remote set-url origin https://example.com/jdoe/myapp-development.git

git remote -v
```

Salida de ejemplo del último comando:

```text
origin	https://example.com/jdoe/myapp-development.git (fetch)
origin	https://example.com/jdoe/myapp-development.git (push)
```

Usa `set-url` para apuntar un remoto existente a una dirección nueva, por ejemplo después de que un repositorio se muda. El historial y el nombre del remoto se mantienen. Lee solo la dirección con `git config --get remote.origin.url`.

### Ver un remoto sin clonarlo

```bash
git ls-remote /home/jdoe/server/myapp-development.git
```

Salida de ejemplo:

```text
dd8f98569c76fabd63ace9079c93e0662bc0843b	HEAD
dd8f98569c76fabd63ace9079c93e0662bc0843b	refs/heads/main
```

Cada línea es un hash de commit y el nombre al que pertenece. `HEAD` aquí es la rama predeterminada del remoto.

## Verificación

Después de conectar o cambiar un remoto:

```bash
git remote -v

git branch -vv

git fetch

git status
```

`git remote -v` debe mostrar la dirección que esperas. `git branch -vv` muestra qué rama remota sigue cada rama local. `git status` después de `git fetch` te indica si estás adelantado o atrasado.

## Solución de problemas

### Push rejected (fetch first, or non-fast-forward)

El remoto tiene trabajo que tú no tienes. Ejecuta `git pull`, resuelve los conflictos y haz push de nuevo.

### fatal: 'origin' does not appear to be a git repository

La dirección es incorrecta, o el repositorio no existe. Ejecuta `git remote -v`, revisa la dirección y corrígela con `git remote set-url origin <address>`.

### remote origin already exists

Ejecutaste `git remote add origin ...` dos veces. Usa `git remote set-url origin <address>` para cambiarlo, o primero `git remote rm origin`.

### The current branch has no upstream branch

Hiciste push de una rama nueva con un simple `git push`. Ejecuta `git push -u origin <branch>` una sola vez.

### Authentication failed

El servicio rechazó tus credenciales. La parte 8 cubre las llaves SSH y los tokens.

## Advertencias

- `git pull` hace merge. Si prefieres un historial lineal, consulta la parte 7 sobre rebase, y decídanlo como equipo.
- Nunca uses `git push --force` en una rama compartida. Sobrescribe los commits de otras personas. Si es indispensable, usa `--force-with-lease`, que se rechaza cuando el remoto ha cambiado.
- La dirección de un remoto puede contener un nombre de usuario y un token. No lo hagas, porque entonces el token queda guardado en la configuración del repositorio y `git remote -v` lo muestra. Usa llaves SSH o un credential helper (parte 8).
- Prune solo elimina tus copias locales de las ramas remotas. Nunca elimina nada en el servidor.
- Todo lo que subes puede ser leído por cualquier persona con acceso al remoto, incluidos los commits antiguos.

## Siguiente en este itinerario

- Track 06: [Deshacer cosas de forma segura](./git-learning-track/article_git-track-06_undoing_things_safely_ESP_20261122.md)
ura

## Referencias

Documentación de Git:

- [Trabajar con Remotos](https://git-scm.com/book/es/v2/Fundamentos-de-Git-Trabajar-con-Remotos)

Páginas Manuales de Git en linea

- [git-remote](https://git-scm.com/docs/git-remote)
- [git-push](https://git-scm.com/docs/git-push)
- [git-fetch](https://git-scm.com/docs/git-fetch)

[Return to main page]({{site.baseurl}}/)
