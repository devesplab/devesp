---
layout: default
title: P2 - Configuración de Git
permalink: /configuration-git/
parent: Ruta De Apredizaje Git
has_children: true
has_toc: false
nav_order: 2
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

## Git Track 02: Configuración de Git

<!-- Sun 2026Nov22 14:29:51 PST  
Tags ......: git, config, setup, user-name, user-email, aliases, editor, beginner, learning-track, git-track  
Aplica a   : Git 2.x (ejemplos ejecutados con Git 2.50.1)   -->

Dile a Git quién eres, elige valores predeterminados razonables, agrega atajos y aprende dónde guarda Git su configuración para que puedas revisarla y cambiarla. Esta es la parte 2 de la ruta de aprendizaje de Git.

## Requisitos previos

- Git instalado. Compruébalo con `git --version`.
- La parte 1, [Qué es Git y tu primer repositorio](./article_git-track-01_what_git_is_and_your_first_repository_ESP_20261122.md), es útil, pero esta parte funciona por sí sola.
- Un editor de texto con el que te sientas cómodo. El ejemplo usa `nano`.

## Contexto

Git guarda su configuración en **archivos de configuración** de texto plano en tres niveles. Un nivel más específico anula a uno menos específico:

```text
┌────────┬────────────────┬──────────────────────────────────┬─────────────────────┐
│ Nivel  │ Archivo        │ Aplica a                         │ Se establece con    │
╞════════╪════════════════╪══════════════════════════════════╪═════════════════════╡
│ system │ /etc/gitconfig │ todos los usuarios de la máquina │ git config --system │
├────────┼────────────────┼──────────────────────────────────┼─────────────────────┤
│ global │ ~/.gitconfig   │ todos tus repositorios           │ git config --global │
├────────┼────────────────┼──────────────────────────────────┼─────────────────────┤
│ local  │ .git/config    │ solo este repositorio            │ git config --local  │
└────────┴────────────────┴──────────────────────────────────┴─────────────────────┘
```

Cuando ejecutas `git config <key>`, Git revisa todos los niveles y te da el valor más específico. Ejecuta `git config --list --show-origin` para ver de qué archivo proviene cada valor.

La única configuración que debes proporcionar es tu **identidad**: `user.name` y `user.email`. Git las almacena en cada commit que haces. Sin ellas, Git se niega a hacer commits.

## Procedimiento

### Ve qué ocurre sin una identidad

En un repositorio con un archivo en el área de preparación, en una máquina donde no hay ninguna identidad configurada:

```bash
git commit -m "first"
```

Salida de ejemplo (recortada; Git imprime una dirección y un nombre de ejemplo en las dos líneas de `git config`, mostrados aquí como marcadores de posición):

```text
Author identity unknown

*** Please tell me who you are.

Run

  git config --global user.email "<your email>"
  git config --global user.name "<your name>"

to set your account's default identity.
Omit --global to set the identity only in this repository.

fatal: unable to auto-detect email address
```

El comando termina con el código `128` y no se confirma nada. El mensaje te indica la solución.

### Configura tu identidad

```bash
git config --global user.name "jdoe"

git config --global user.email "jdoe@example.com"
```

Ninguno de los dos comandos imprime nada. `--global` escribe en `~/.gitconfig`, de modo que la identidad se aplica a todos los repositorios de tu cuenta. Usa tu nombre real y una dirección de correo que no te importe tener en el historial público, o la dirección no-reply que te da tu servicio de alojamiento de Git.

Ahora el commit funciona:

```bash
git commit -m "first"
```

Salida de ejemplo:

```text
[main (root-commit) 2643ccd] first
 1 file changed, 1 insertion(+)
 create mode 100644 a.txt
```

### Elige el nombre de la rama predeterminada

Los repositorios nuevos reciben un nombre de rama predeterminado. Configúralo una sola vez para que cada `git init` use el nombre que quieres:

```bash
git config --global init.defaultBranch main
```

Compruébalo en un repositorio nuevo:

```bash
git init -q other

cd other

git branch --show-current
```

Salida de ejemplo:

```text
main
```

### Elige tu editor

Git abre un editor cuando necesita un mensaje más largo, por ejemplo cuando ejecutas `git commit` sin `-m`. Elige uno:

```bash
git config --global core.editor "nano"
```

Si omites este paso, Git usa el editor indicado en la variable de entorno `VISUAL` o `EDITOR`, y recurre a uno predeterminado como `vi`.

### Agrega atajos (alias)

Un alias es tu propio nombre corto para un comando más largo:

```bash
git config --global alias.st "status --short"

git config --global alias.lg "log --oneline --graph --decorate"
```

Pruébalos:

```bash
git st

git lg
```

Salida de ejemplo de `git lg` en un repositorio con un commit (`git st` no imprime nada cuando el árbol de trabajo está limpio):

```text
* 2643ccd (HEAD -> main) first
```

Elimina un alias de la misma forma en que eliminas cualquier configuración:

```bash
git config --global --unset alias.st

git st
```

Salida de ejemplo:

```text
git: 'st' is not a git command. See 'git --help'.
...
```

### Lee el archivo de configuración

Todos esos comandos solo escribieron en un archivo de texto:

```bash
cat ~/.gitconfig
```

Salida de ejemplo:

```text
[user]
	name = jdoe
	email = jdoe@example.com
[init]
	defaultBranch = main
[core]
	editor = nano
[alias]
	st = status --short
	lg = log --oneline --graph --decorate
```

Cada `[section]` y sus líneas `key = value` corresponden a un comando como `git config --global user.name`. Puedes editar este archivo con cualquier editor.

### Lista y consulta la configuración

```bash
git config --global --list
```

Salida de ejemplo:

```text
user.name=jdoe
user.email=jdoe@example.com
init.defaultbranch=main
core.editor=nano
alias.st=status --short
alias.lg=log --oneline --graph --decorate
```

Git imprime aquí los nombres de las claves en minúsculas. Para leer un solo valor:

```bash
git config user.name

git config --get user.email
```

Salida de ejemplo:

```text
jdoe
jdoe@example.com
```

Para ver de qué archivo proviene un valor, agrega `--show-origin`:

```bash
git config --list --show-origin | grep user
```

Salida de ejemplo:

```text
file:/home/jdoe/.gitconfig	user.name=jdoe
file:/home/jdoe/.gitconfig	user.email=jdoe@example.com
```

### Usa una identidad distinta en un repositorio

Ejecuta los mismos comandos sin `--global`, dentro de ese repositorio. Escriben en `.git/config` y anulan allí los valores globales. El artículo "Set a Per-Repository Git Identity (Author and Committer)" lo explica en detalle, incluidas las verificaciones y los errores comunes.

## Verificación

Confirma tu configuración con:

```bash
git config user.name

git config user.email

git config init.defaultBranch
```

Cada comando debe imprimir el valor que configuraste. Un resultado vacío significa que la clave no está establecida en ningún nivel.

## Solución de problemas

### Author identity unknown

Falta la identidad. Ejecuta los dos comandos `git config --global user.*` indicados arriba.

### El valor no es el que configuré

Un archivo más específico lo anula. Ejecuta `git config --list --show-origin | grep <key>` y ten en cuenta que gana la **última** línea que coincide.

### Un alias no hace nada, o hace algo incorrecto

Los alias son solo sustitución de texto. Ejecuta a mano el comando subyacente para comprobar que funciona, y revisa la ortografía con `git config --global --list | grep alias`.

### Git abre un editor que no puedo usar

Ejecutaste un comando que necesita un mensaje sin `-m`, y tu editor es `vi`. En `vi`, presiona `Esc`, escribe `:wq` y presiona Enter para guardar, o `:q!` para salir sin guardar. Luego configura `core.editor` con un editor que conozcas.

## Advertencias

- Los cambios con `--global` se aplican a todos tus repositorios. Revisa antes de usarlo en una máquina compartida, donde `~/.gitconfig` pertenece a una cuenta compartida.
- Tu dirección de correo pasa a formar parte de cada commit. Cualquiera que pueda leer el repositorio puede verla.
- Un cambio de configuración no reescribe los commits anteriores. Solo afecta a los nuevos.
- No pongas contraseñas ni tokens en un archivo de configuración. La parte 8 explica formas seguras de autenticarse.
- Algunas instalaciones establecen valores predeterminados adicionales a nivel de sistema, por ejemplo un credential helper. Eso es normal, y `--show-origin` muestra de dónde proviene cada uno.

## Siguiente en esta ruta

- Track 03: [Flujo de trabajo diario con Git](./git-learning-track/article_git-track-03_everyday_git_workflow_ESP_20261122.md)

## Referencias

Documentación de Git:

- [Configurando Git por primera vez](https://git-scm.com/book/es/v2/Inicio---Sobre-el-Control-de-Versiones-Configurando-Git-por-primera-vez)

Páginas Manuales de Git en linea:

- [git-init](https://git-scm.com/docs/git-init/es)
- [git-status](https://git-scm.com/docs/git-status/es)
- [git-commit](https://git-scm.com/docs/git-commit/es)
- [git-config](https://git-scm.com/docs/git-config/es)
- [Alias de Git](https://git-scm.com/book/es/v2/Fundamentos-de-Git-Alias-de-Git)

[Return to main page]({{site.baseurl}}/)
