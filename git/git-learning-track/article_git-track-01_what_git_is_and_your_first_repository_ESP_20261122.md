---
layout: default
title: P1 - Qué es Git
permalink: /what-is-git/
parent: Ruta De Apredizaje Git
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

## Git Track 01: Qué es Git y tu primer repositorio

<!-- Sun 2026Nov22 14:28:59 PST
Tags ......: git, basics, init, commit, staging, log, beginner, learning-track, git-track  
Aplica a ..: Git 2.x (ejemplos ejecutados con Git 2.50.1)   -->

Qué hace Git, los tres lugares donde vive tu trabajo, y cómo crear un repositorio, hacer tus primeros commits y leer el historial. Esta es la parte 1 de la ruta de aprendizaje de Git.

## Requisitos previos

- Git instalado. Compruébalo con `git --version`.
- Una terminal y un editor de texto.
- Git necesita un nombre y un correo electrónico antes de que puedas hacer commits. Si aún no los has configurado, salta a la parte 2, "Setting Up Git", y vuelve aquí. Los ejemplos de este artículo usan `jdoe <jdoe@example.com>`.
- Soltura con `cd`, `ls` y `cat`. Ver la ruta Shell para aprender.

## Contexto

Git es un **sistema de control de versiones**. Registra instantáneas de tus archivos a lo largo del tiempo, de modo que puedes ver qué cambió, quién lo cambió y volver a un estado anterior. Funciona por completo en tu propia computadora. Un servidor es opcional y solo se necesita para compartir el trabajo (parte 5).

Una carpeta que Git está rastreando se llama **repositorio** (o repo). El historial se guarda en una carpeta oculta `.git` dentro de ella. No edites esa carpeta a mano.

Tu trabajo pasa por tres lugares:

```text
┌──────────────────────────────────────┐
│ Directorio de trabajo                │
│ tus archivos tal como los editas     │
└──────────────────────────────────────┘
                   │ git add
                   ▼
┌──────────────────────────────────────┐
│ Área de preparación (index)          │
│ lo que contendrá el siguiente commit │
└──────────────────────────────────────┘
                   │ git commit
                   ▼
┌──────────────────────────────────────┐
│ Repositorio (.git)                   │
│ el historial guardado de commits     │
└──────────────────────────────────────┘
```

- `git add` copia el estado actual de los archivos elegidos al área de preparación.
- `git commit` guarda todo lo que está en el área de preparación como un nuevo commit.

El área de preparación te permite elegir exactamente qué entra en cada commit, en lugar de guardar todo lo que tocaste.

Un **commit** es una instantánea guardada, con un autor, una fecha, un mensaje y un ID único (un hash). Los commits forman una cadena: cada uno apunta al anterior.

## Procedimiento

### Crear un repositorio

```bash
mkdir myapp-development

cd myapp-development

git init
```

Salida de ejemplo:

```text
Initialized empty Git repository in /home/jdoe/myapp-development/.git/
```

```bash
ls -a
```

Salida de ejemplo:

```text
.
..
.git
```

Lo único que hay dentro es `.git`. La carpeta ahora es un repositorio sin historial.

### Revisar el estado

`git status` es el comando que más usarás. Ejecútalo con frecuencia.

```bash
git status
```

Salida de ejemplo:

```text
On branch main

No commits yet

nothing to commit (create/copy files and use "git add" to track)
```

`main` es el nombre de la rama actual. Las ramas se cubren en la parte 4.

### Crear un archivo y ver cómo Git lo detecta

```bash
echo "# myapp" > README.md

git status
```

Salida de ejemplo:

```text
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	README.md

nothing added to commit but untracked files present (use "git add" to track)
```

**Untracked** (sin seguimiento) significa que Git ve el archivo pero todavía no lo administra. Una forma más corta de la misma información:

```bash
git status --short
```

Salida de ejemplo:

```text
?? README.md
```

### Preparar el archivo

```bash
git add README.md

git status
```

Salida de ejemplo:

```text
On branch main

No commits yet

Changes to be committed:
  (use "git rm --cached <file>..." to unstage)
	new file:   README.md

```

El archivo ahora está en el área de preparación, listo para hacer commit. En la forma corta aparece como `A  README.md`, donde la letra `A` en la primera columna significa "agregado al área de preparación".

### Hacer el primer commit

```bash
git commit -m "Add README"
```

Salida de ejemplo:

```text
[main (root-commit) e00682d] Add README
 1 file changed, 1 insertion(+)
 create mode 100644 README.md
```

`-m` indica el mensaje del commit. `root-commit` marca el primerísimo commit, y `e00682d` es el comienzo de su hash. Tu hash será distinto.

```bash
git status
```

Salida de ejemplo:

```text
On branch main
nothing to commit, working tree clean
```

**Clean** (limpio) significa que el directorio de trabajo coincide con el último commit.

### Cambiar el archivo y hacer commit de nuevo

```bash
echo "second line" >> README.md

git diff
```

`>>` agrega al final del archivo. `git diff` muestra los cambios que aún no están preparados.

Salida de ejemplo:

```text
diff --git a/README.md b/README.md
index 23f5f68..9907209 100644
--- a/README.md
+++ b/README.md
@@ -1 +1,2 @@
 # myapp
+second line
```

Una línea que empieza con `+` fue agregada y con `-` fue eliminada. Prepara y haz commit:

```bash
git add README.md

git diff

git diff --staged

git commit -m "Expand README"
```

Después de preparar, un `git diff` simple no imprime nada, porque ya no queda nada sin preparar. `git diff --staged` muestra lo que está a punto de incluirse en el commit:

```text
diff --git a/README.md b/README.md
index 23f5f68..9907209 100644
--- a/README.md
+++ b/README.md
@@ -1 +1,2 @@
 # myapp
+second line
```

El commit imprime:

```text
[main f9a3ed7] Expand README
 1 file changed, 1 insertion(+)
```

### Leer el historial

```bash
git log --oneline
```

Salida de ejemplo:

```text
f9a3ed7 Expand README
e00682d Add README
```

Lo más reciente primero. Sin `--oneline`, `git log` muestra más detalle:

```text
commit <full 40-character hash>
Author: jdoe <jdoe@example.com>
Date:   Sun Nov 22 14:28:20 2026 -0800

    Expand README
```

(El hash completo está abreviado en este artículo.) Mira qué cambió un commit:

```bash
git show --stat HEAD
```

Salida de ejemplo:

```text
commit <full 40-character hash>
Author: jdoe <jdoe@example.com>
Date:   Sun Nov 22 14:28:20 2026 -0800

    Expand README

 README.md | 1 +
 1 file changed, 1 insertion(+)
```

`HEAD` significa "el commit en el que estás ahora". Lista los archivos que Git rastrea:

```bash
git ls-files
```

Salida de ejemplo:

```text
README.md
```

## Verificación

Tienes un repositorio funcional cuando todo esto se cumple:

```bash
git status

git log --oneline
```

`git status` termina con `working tree clean`, y `git log --oneline` lista tus commits, del más reciente al más antiguo.

## Solución de problemas

### fatal: not a git repository

Ejecutaste un comando de Git fuera de un repositorio. Usa `cd` para entrar a la carpeta del proyecto, o ejecuta `git init` allí.

### Author identity unknown

Git no sabe quién eres. La parte 2, "Setting Up Git", muestra cómo configurar `user.name` y `user.email`.

### Nothing to commit, but I changed a file

El cambio aún no está guardado. Un commit solo incluye lo que preparaste con `git add`. Ejecuta `git status` y mira el nombre de la sección: `Changes not staged for commit` significa que necesitas `git add`, y `Changes to be committed` significa que solo necesitas `git commit`.

## Advertencias

- Los mensajes de commit son historial permanente. Escribe una primera línea corta y específica, como `Add README`, no `update`.
- No ejecutes `git init` dentro de otro repositorio, a menos que quieras crear uno anidado.
- `git add .` agrega todo lo que hay en la carpeta, incluidos archivos que no querías guardar. Revisa primero `git status`.
- Borrar la carpeta `.git` borra todo el historial. Los archivos permanecen, pero ya no son un repositorio.
- Nunca hagas commit de contraseñas o tokens. Una vez que se hace commit, un secreto permanece en el historial.

## Siguiente en esta ruta

- Git Track 02: Configuración de Git

## Referencias

Documentación de Git:

- [Fundamentos de Git](https://git-scm.com/book/es/v2/Inicio---Sobre-el-Control-de-Versiones-Fundamentos-de-Git)

Páginas Manuales de Git en linea:

- [git-commit](https://git-scm.com/docs/git-commit/es)
- [git-status](https://git-scm.com/docs/git-status/es)
- [git-diff](https://git-scm.com/docs/git-diff/es)
- [git-whatchanged](https://git-scm.com/docs/git-whatchanged/es)

Libro Pro Git:

- Libro [Pro Git](https://git-scm.com/book/es/v2) en Español
- [Fundamentos de Git - Ver el Historial de Confirmaciones](https://git-scm.com/book/es/v2/Fundamentos-de-Git-Ver-el-Historial-de-Confirmaciones)

[Return to main page]({{site.baseurl}}/)
