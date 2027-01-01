---
layout: default
title:  Trucos Técnicos de Git
permalink: /git_cheatsheet/
parent: Git
has_children: false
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

# Trucos Técnicos de Git

## Flujo direccional de Git

Esto muestra el flujo típico de operaciones Git entre un cliente y un servidor. La dirección del flujo indica dónde la acción se inicia y dónde termina.

```sh
Operation  Direction       Description
---------- --------------  -------------------------------------------------------
git clone  server->client  descarga del repositorio inicial desde el repositorio remoto
git pull   server->client  descarga las últimas actualizaciones desde el repositorio remoto
git push   client->server  sube o publica tus cambios en el repositorio remoto
git add    client only     solo pone los archivos bajo control de revisión en el espacio de trabajo local
git commit client only     solo registra los cambios en el espacio de trabajo local
```

Se puede acceder a un repositorio git remoto de varias maneras según el protocolo:

protocolo git
: <git://example.com/proj/project.git>

protocolo https
: <https://example.com/proj/project.git>

protocolo ssh
: <ssh://user@example.com/proj/project.git>

Cada ejemplo utiliza un protocolo diferente.<br>
La manera mas frequente de acceso es `HTTPS`.

{: .note }
EL protocolo `HTTP` no se usa.

## Crear un repositorio Git

Aquí explicamos la primera tarea necesaria para implementar el control de revisiones en un proyecto.

Un usuario sigue una secuencia mas o menos así:

- Crear un proyecto en su máquina local.
- Ir a la ubicación donde se ubicará el proyecto. Debe ser una ubicación donde el usuario tenga acceso completo.
- Usar el cliente git para inicializar el repositorio git.

Ejemplo:

En este ejemplo, el usuario crea el directorio `docker-devesp` en `$HOME`. <br>
Luego, cambia a esa ubicación y usa el cliente Git con el parámetro `init` para comenzar a implementar el control de revisión.

Crear un nuevo repositorio desde la línea de comandos

```bash
-> cd /home/devuser/
-> mkdir docker-devesp
-> cd docker-devesp/

-> echo "# docker-devesp" >> README.md
-> git init
-> git add README.md
-> git commit -m "first commit"
-> git branch -M main
-> git remote add origin https://github.com/devesplab/docker-devesp.git
-> git push -u origin main

```

…o enviar un repositorio existente desde la línea de comandos

```bash
-> git remote add origin https://github.com/devesplab/docker-devesp.git
-> git branch -M main
-> git push -u origin main
```

## Operaciones de origen de GIT

Añadir un origen a un repositorio Git permite especificar lo localidad remota predeterminada asociada a tu proyecto local. Esto simplifica la colaboración y el control de versiones, ya que proporciona un punto de referencia práctico para enviar cambios y obtener actualizaciones desde una ubicación remota compartida. El origen actúa como un _alias_ para la URL del repositorio remoto, que suele estar alojado en plataformas como GitHub, GitLab o Bitbucket. Esto facilita la gestión de conexiones remotas.

### Añadir origen

A continuacion establecemos donde queremos subir los cambios a un  projecto:

- Configura el cliente para que envíe sus confirmaciones al servidor Git remoto.<br>
- Proporciona el nombre de host o la dirección IP del servidor Git.<br>
- Para ello, debemos especificar la URL de origen remoto. [^1]

[^1]: Ver [administrar controles remotos](https://stackoverflow.com/questions/42830557/git-remote-add-origin-vs-remote-set-url-origin) on stackoverflow

Ver la ayuda del client `git` para [manejar remotos](https://git-scm.com/docs/git-remote#Documentation/git-remote.txt-remove).

```bash
NAME
       git-remote - manage set of tracked repositories
SYNOPSIS
       git remote [-v | --verbose]
       git remote add [-t <branch>] [-m <main>] [-f] [--mirror] <name> <url>
       git remote rename <old> <new>
       git remote rm <name>
       git remote set-head <name> (-a | -d | <branch>)
       git remote set-url [--push] <name> <newurl> [<oldurl>]
       git remote set-url --add [--push] <name> <newurl>
       git remote set-url --delete [--push] <name> <url>
       git remote [-v | --verbose] show [-n] <name>
       git remote prune [-n | --dry-run] <name>
       git remote [-v | --verbose] update [-p | --prune] [group | remote]...
```

**:: Usando `add`**

Usemos `add` para agregar un nuevo control remoto

```bash
-> git remote add origin https://github.com/devesplab/linux-devesp.git
```

**:: Usando `set-url`**

Usemos `set-url` para cambiar (o reemplazar) la URL de un repositorio remoto existente

Cambiar el origen para usar SSH

```bash
-> git remote set-url origin https://github.com/devesplab/linux-devesp.git
```

Verificar la configuración de origen.

```bash
-> git config --get remote.origin.url
```

La configuración es agregada en la sección `[remote "origin"]` del archivo de configuración.

```bash
[remote "origin"]
    url = git@172.16.15.199:project.git
    fetch = +refs/heads/*:refs/remotes/origin/*
```

El comando `git config` escribe la configuración en el archivo `.git/config` dentro del repositorio en el que estamos trabajando.  

```bash
-> cat .git/config

[core]
	repositoryformatversion = 0
	filemode = true
	bare = false
	logallrefupdates = true
	ignorecase = true
	precomposeunicode = true
[remote "origin"]
	url = https://github.com/devesplab/linux-devesp.git
	fetch = +refs/heads/*:refs/remotes/origin/*
[branch "main"]
	remote = origin
	merge = refs/heads/main
	vscode-merge-base = origin/maindel
```

Asi es que `git config` hace lo siguente:

- Escribe en el archivo `.git/config` dentro de tu repositorio local.
- Actualiza la URL asociada al repositorio remoto de origen.
- Este cambio es local para tu repositorio; no afecta al repositorio remoto en sí. 

Veamos la lista de orígenes disponibles en el repositorio local

```bash
-> git remote
-> git remote -v
```

### Eliminar origen

Pasos para eliminar un remoto de git [^2].

[^2]: Más información sobre [removing-a-remote](https://help.github.com/articles/removing-a-remote/) en stackoverflow.

{: .important }
Puedes agregar un remoto en cualquier momento. Puede ser el mismo que eliminaste u otro.

Syntax:

```bash
git remote rm <destination>
```

Example:

```bash
-> git remote rm origin   
```

### Comprueba el remoto donde estamos enviando datos

Este comando confirma el remoto con el cual interactuamos.

```bash
-> git remote show origin
```

## Ignorar archivos en Git

En ocasiones deseamos omitir, o no rastrear cambios a archivos o carpetas que no son relevantes a la fuente de código en la que estamos trabajando. Github provee tal mecanismo via el archivo de configuración `.gitignore`.

> Vea el articulo relacionado con [Ignorar Archivos de Git en Linux](./git_articles/git-1b-ignore-LINUX.md), y tambien [Ignorar Archivos de Git en MacOS](./git_articles/git-1a-gnore-MACOS.md)

El contenido del archivo `.gitignore` causa que el cliente de git no rastree cambios o adiciones a la fuente de código que coinciden con los patrones de regex que hemos definido.

```bash
-> cat .gitignore
miArchivoExcluido
*.iso
*.log
*.tar.gz
*.tar
.*
*.[oa]
*~
# Ignore Chef key files and secrets
.chef/*.pem
.chef/encrypted_data_bag_secret
```

De aqui en adelante debemos mantener ese archivo y actualizarlo come sea necessario.

## Rastrear un Archivo en GIT

Crea un archivo y ponerlo bajo control de revisión.

```bash
-> cd /home/devuser/projectX
-> vi file.txt
-> git add file.txt
-> git commit -m"Added new file" file.txt
```

Si has realizado varios cambios en un archivo, puedes olvidarlos. Regresa a la versión más reciente registrada.

```bash
-> git checkout -- file.txt
```

Cambiar el nombre de un archivo

```bash
-> git mv <oldname> <newname>
```

Un archivo se puede eliminar del repositorio de dos maneras:

[a] solo del repositorio; el archivo permanece en el sistema de archivos local

```bash
-> git rm --cache <file>
```

[b] del repositorio y del sistema de archivos local

```bash
-> git rm <file>
```

## Clonar repositorio Git

Esta sección es solo de referencia. Deberíamos usar una **PAT** de Github para todas las operaciones del cliente Git.

[^4]: Aprender acerca de Github [Manage Personal Access Tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)

{: .warning }
Se recomienda enfáticamente utilizar PAT de Github para las operaciones del cliente Git [^4].

"_Los tokens de acceso personal (PAT) son una alternativa al uso de contraseñas para la autenticación en GitHub cuando se utiliza la API de GitHub o la línea de comandos ._"

(a) Clonar usando el protocolo SSH (no se recomienda)

Si hubiera un proyecto nombrado `projectX` en el servidor git, entonces clónelo con el siguiente comando.

```bash
-> git clone git@git-server:/home/devuser/projectX
-> git clone git@192.168.65.139:bye.git
```

Como vemos, podemos usar el FQDN o la dirección de red.

(b) Clonar usando el protocolo HTTPS

```bash
-> git clone https://github.com//mygitrepo.git
```

## ¿Cuál es la diferencia en un repositorio Git?

En algún momento querrás confirmar los cambios antes de enviarlos a un repositorio git. 

Éste es uno de los temas más discutidos en los foros públicos [^5].

[^5]: Leer el posteo de stackoverflow [how can i see what i about to push to git](http://stackoverflow.com/questions/3636914/how-can-i-see-what-i-am-about-to-push-with-git)

Descubra las diferencias entre su copia local y el repositorio remoto.

Primero, debe agregar los cambios a la rama local.

```bash
-> git add
```

Luego puedes comparar con la rama principal.

ME GUSTA ESTE: comparar copia local vs. servidor

```bash
-> git diff origin/main 
```

Comprobar la actividad del repositorioy

```bash
-> git log 
```

Verifique lo que se comprometerá.

```bash
-> git diff --staged
-> git diff --cached
```

¿Cómo puedo ver lo que estoy a punto de enviar con git?<br>
Supongamos que tenemos una rama de desarrollo llamada `dev1` y deseamos comparar con la rama pricipal.

```bash
-> git diff --stat origin/main HEAD
-> git diff origin dev1
-> git push origin dev1 --dry-run
```

Usa [difftool](https://git-scm.com/docs/git-difftool) en MACOS, lo cual muestra una interfaz de usuario JAVA

```bash
-> git difftool origin/dev1
```

### Contenido del repositorio: ¿Qué cambió?

Comandos ejecutados en el cliente. 
Lista el contenido actual del repositorio.

```bash
-> git ls-files
-> git ls-tree -r main --name-only
-> git ls-tree -r main --full-name
-> git whatchanged
-> git ls-tree --full-tree -r HEAD
```

### Mostrar el contenido del archivo

Mostrar el contenido de un archivo en una rama

Sintaxis:

```bash
-> git show <branch>:file
```

Mostrar el contenido de un archivo en la rama dev1 y la rama principal.

```bash
-> git show dev1:cfile.txt
-> git show main:cfile.txt
```

### REGISTRO

El comando `git log` se utiliza para mostrar un historial cronológico de las confirmaciones en un repositorio Git. Proporciona detalles como hashes de las confirmaciones, información del autor, fechas y mensajes de confirmación, lo que permite a los usuarios revisar el historial de desarrollo del proyecto. El objetivo principal de git log es ayudar a los usuarios a comprender la secuencia de cambios, rastrear las modificaciones a lo largo del tiempo y analizar la evolución del código.

```bash
-> git log -p afile.txt         # show change history of a file
-> git log -p -2		# last two commits
-> git log			# show change history of all files

-> git log --oneline | nl -v0 | sed 's/^ \+/&HEAD~/'   # show commits like HEAD~X

-> git log --pretty=oneline
-> git log --pretty=format:"%h %s" --graph
```

## Acciones de Git 

A seguir, vemos las operaciones principales que conducimos cuando interactuamos coun una fuente de código:

- bajamos la fuente de código
- hacemos cambios
- empujamos los cambios
- manipulamos las ramas... etc

### Git PULL

El comando `git pull` es para operaciones de `Fusionar - Sincronizar` un repositorio local con las ultimas actualizaciones que se encuentras en el repositorio remoto. 

{: .important }
Se recomienda encarecidamente obtener los últimos cambios originales antes de empezar a trabajar en una base de código. De lo contrario, podrían surgir conflictos que generen confusión y sean difíciles de resolver..

Sincronizar el repositorio local con el repositorio remoto

```bash
-> git pull origin
```

Especifique el nombre de la rama a sincronizar

```bash
-> git pull origin <mybranch>
```
El comando `git pull` sin argumentos proporciona información útil sobre las ramas presentes en el repositorio remoto.

```bash
$ git pull
```

### GIT Push

Tras realizar cambios en el proyecto y para preservarlos, el objetivo es transferirlos a una ubicación remota.

Primero, debemos agregar los cambios a la rama local.

```bash
-> git add .
```

Luego podemos comparar los cambios localos contra la rama principal. De esta manera sabremos que es lo que estamos enviando.

```bash
-> git diff --stat origin/main
```

Salvemos los cambios.<br>
Usamos las banderas `-am` para proveer un mensaje explicando el cambio.

```bash
-> git commit -am"save the changes"
```

Envía los cambios al servidor Git.

```bash
-> git push origin main
```

### Git FETCH

Cuando ejecuta `git fetch`, recupera actualizaciones de un repositorio remoto y actualiza su copia local de las ramas remotas (como origin/main), pero no modifica automáticamente su directorio de trabajo actual ni sus ramas locales.

```bash
-> git fetch --all
```

El comando `git fetch` descarga todas las ramas del repositorio.

```bash
-> git fetch origin
```

La operacion de `fetch` descarga lo último del control remoto sin intentar fusionar o rebasar nada.

### Git RESET

El comando `git reset` sincroniza forzosamente tu rama actual con la rama principal remota, descartando todos los cambios y confirmaciones locales que no se hayan enviado ni fusionado. Úsalo con precaución, ya que puede provocar la pérdida de datos de trabajos no enviados ni enviados.

{: .warning }
Ejecuta la operación `git reset` juiciosamemte... puede provocar pérdida de datos.

```bash
-> git reset --hard origin/main
```

Luego, `git reset` restablece la rama principal a lo que acabas de obtener. La opción `--hard` cambia todos los archivos en tu árbol de trabajo para que coincidan con los archivos en `origin/main`.

## Ramas de GIT

La gestión de ramas en GitHub es un aspecto clave del desarrollo colaborativo de software, ya que permite a los equipos trabajar en diferentes funciones, correcciones o experimentos simultáneamente sin conflictos.  

{: .highlight }
No es posible trabajar con el control de revisiones sin una comprensión básica de las ramas.

Puedes realizar las siguientes tareas:

- Crear, eliminar o renombrar una rama
- Crear y fusionar solicitudes de extracción
- Aplicar reglas de protección de ramas para evitar anulaciones accidentales
- Adoptar una estrategia de sucursales, como sucursales de larga o corta duración.

Una buena comprensión de las tareas de las ramas garantizará que los equipos colaboren eficazmente para mantener el código.

### Lista de ramas remotas

```bash
-> git branch
-> git branch -a
-> git branch -r
-> git branch -l
```

### Crear rama

Comprueba en qué rama estás.

```bash
-> git branch -v
```

Crear una nueva rama (mientras esté en la rama principal, por ejemplo)

```bash
-> git checkout -b new_branch
```

Enviar nueva rama al repositorio después de realizar cambios.

```bash
-> git add .
-> git commit -am “updates”
-> git push origin new_branch
```

### Extraer rama específica

Extrae la nueva rama a tu rama principal local.

[^6]: Ver en Stackoverflow este posteo acerca de [clonar rama especifica](http://stackoverflow.com/questions/1911109/clone-a-specific-git-branch)

 La rama nueva en el repositorio local tendrá el mismo nombre que en el repositorio remoto..

```bash
-> git pull origin new_branch
-> git checkout <lbranch>
```

O bien, baja la rama remota _rbranch_ y asígnele el nombre _lbranch_ localmente.

```bash
-> git fetch <remote> <rbranch>:<lbranch>
-> git checkout <lbranch>
```

Ejemplo: extraer la rama _dev1_ desde el origen

```bash
-> git fetch origin dev1:dev1test
-> git checkout dev1test
```

### Clonar rama especifica

Un repositorio de git puede ha veces contener dozenas the ramas. Lo mas probable es que al clonar el repositorio, no necesitamos todo el contenido, sino que solo algo especifico. Asi que tenemos la habilidad de bajar solamente la rama con la que deseamos trabajar.

> Se requiere Git **v1.7.10** para usar `--single-branch`.

Clonar una sola rama de un repositorio.

```bash
-> git clone -b <my_branch> --single-branch https://github.com/data/pets.git
```

### Eliminar rama

Hay dos maneras de elimiar or borrar una rama

1. borrar la rama en el repositorio de git
2. borrar la rama en el repositorio local

{: .note }
La tarea de borrar la rama en el remoto no la borra en tu local; lo mismo es cierto en viceversa.

Eliminar una rama REMOTA (reemplace origin con el nombre que desee darle):

```bash
-> git push origin --delete <branch> #Git version 1.7.0 or newer 
-> git push origin :<branch>         #Git versions older than 1.7.0 
```

Eliminar una rama LOCAL:

```bash
-> git branch --delete <branch> 
-> git branch -d <branch>            #Shorter version 
-> git branch -D <branch>            #Force delete unmerged branches 
```

Eliminar una rama local de seguimiento en el repositorio git

```bash
-> git branch -a                     # get a branch listing 
-> git branch --delete --remotes <remote>/<branch> # use the output of the ‘git branch -a
-> git branch -dr <remote>/<branch>  #Shorter 
-> git fetch <remote> --prune        #Delete multiple obsolete tracking branches 
-> git fetch <remote> -p             #Shorter 
```
No es necesario realizar git commit ni nada después de eliminar una rama.

### Fusión de ramas

Secuencia para crear una nueva rama, agregar contenidos y fusionarla con la rama principal. <br>
(!) Los archivos en `newBranch` anularán los archivos en la rama principal.

```bash
-> git checkout -b newBranch	 # crea la rama
-> vi file1                      # edita un archivo
-> git add file1                 # añade el archivo
-> git commit -m”Edited file1’	 # confirma el archivo
-> git push origin newBranch	 # envía los cambios a la nueva rama
-> git checkout main             # cambia a la rama principal
-> git merge newBranch           # fusiona la nueva rama work con la rama principal
-> git branch -d newBranch       # elimina la nueva rama si ya no se necesita
```

### Estableciendo la Rama Predeterminada con `.gitconfig`

Establezca la rama predeterminada globalmente para el usuario activo el la terminal.

```bash
-> git config --global init.defaultBranch main
```

Todos los repositorios recién creados tendrán la rama principal como rama predeterminada. 
El cambio se guarda en `~/.gitconfig`.

```bash
[init]
  defaultBranch = main
```

Además de la configuración global, cambie el repositorio local.

```bash
-> git branch -m main
```

Comprobar la rama predeterminada con cualquiera de los comandos aquí:

```bash
-> git config --global init.defaultbranch
-> git symbolic-ref --short HEAD
-> grep defaultBranch ~/.gitconfig
```

Para cambiar otra rama predeterminada, en los comandos anteriores, simplemente cambie el nombre de la rama a cualquier otro. Elimine la configuración de la rama predeterminada. No habrá ninguna después de esto.

```bash
-> git config --global --unset init.defaultBranch
```

Este en un ejemplo completo de `.gitconfig`.

```bash
# Este es mi configuración para el cliente git
[user]
	name = DevEsp
	email = devesp@example.com
	username = devuser
[credential]
	helper = store
[filter "lfs"]
	clean = git-lfs clean -- %f
	smudge = git-lfs smudge --skip -- %f
	process = git-lfs filter-process --skip
	required = true
[remote "origin"]
	url = https://github.com/devesplab/linux-devesp.git
	fetch = +refs/heads/*:refs/remotes/origin/*
[branch "main"]
	remote = origin
	merge = refs/heads/main
	vscode-merge-base = origin/maindel  
[core]
	editor = vim
	excludesfile = /Users/devuser/.gitignore_global
[merge]
	tool = vimdiff
[color]
	ui = true
[alias]
  co = checkout
  ci = commit
  st = status
  br = branch
  hist = log --pretty=format:'%h %ad | %s%d [%an]' --graph --date=short
  type = cat-file -t
  dump = cat-file -p
  glist = ls-tree -r master --name-only
[pull]
	rebase = false
[init]
	defaultBranch = main
```

## Referencias

[Return to main page]({{site.baseurl}}/).