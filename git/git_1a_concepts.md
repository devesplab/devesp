---
layout: default
title: Conceptos, principios y buenas prácticas
permalink: /concepts-git/
parent: Git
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

## Git: Conceptos, principios y buenas prácticas  

<!-- Sun 2026Dec20 20:00:00 PST  
Tags ......: git, version-control, commits, branches, remotes, concepts, best-practices, learning-track, git-track  
Aplica a : Git 2.x; el paso de verificación se ejecutó con Git 2.50.1   -->

Este artículo explica las ideas detrás de Git antes de que ejecutes cualquier comando. Léelo una vez ahora y vuelve a él cuando una parte posterior use un término que no reconozcas. Cubre qué guarda Git, las tres áreas donde viven tus cambios, qué son realmente un commit y una rama, qué es un remoto, qué comandos pueden destruir trabajo y las prácticas que mantienen un historial limpio y recuperable. Las partes 1 a 8 de este track aplican estas ideas paso a paso.

## Requisitos previos

- No hace falta instalar nada para leer este artículo. Para probar las ideas, empieza con la parte 1, track 01 (qué es Git y tu primer repositorio), y la parte 2, track 02 (configuración de Git).
- Una idea básica de un proyecto como una carpeta de archivos que cambian con el tiempo.

## Contexto

### Qué es Git

**Git** es un sistema de control de versiones. Registra el historial de una carpeta de proyecto para que puedas ver estados anteriores, compararlos y volver a ellos. Git es **distribuido**: cada copia de un repositorio contiene el historial completo, así que puedes hacer commits, crear ramas y leer el log sin un servidor.

La carpeta que guarda los datos de Git se llama `.git`. Está en la raíz del proyecto. Borrar `.git` elimina el historial, y los archivos del proyecto permanecen como están.

Git no guarda una lista de diferencias entre versiones. Guarda **instantáneas**: cada estado guardado del proyecto es una imagen completa de los archivos con seguimiento, con un puntero a la instantánea anterior. Las diferencias se calculan a partir de esas instantáneas cuando las pides (<https://git-scm.com/book/en/v2/Getting-Started-What-is-Git%3F>).

### Tres áreas: directorio de trabajo, área de preparación, repositorio

Cada cambio pasa por tres lugares. Tenerlos separados en la mente explica la mayoría de los comandos del track.

```text
┌───────────────────────────────────────────┐
│ Directorio de trabajo                     │
│ tus archivos mientras los editas          │
└─────────────────────┬─────────────────────┘
                      │ git add
                      ▼
┌───────────────────────────────────────────┐
│ Área de preparación (index)               │
│ cambios elegidos para el siguiente commit │
└─────────────────────┬─────────────────────┘
                      │ git commit
                      ▼
┌───────────────────────────────────────────┐
│ Repositorio (.git)                        │
│ commits guardados de forma permanente     │
└───────────────────────────────────────────┘
```

Editar un archivo solo cambia el directorio de trabajo. `git add` copia los cambios elegidos al área de preparación. `git commit` guarda el área de preparación como un commit nuevo en el repositorio. Los cambios que aún no tienen commit existen solo en los dos primeros lugares, y el historial de Git no los contiene.

### Commits, padres e IDs

Un **commit** es una instantánea guardada con un mensaje, un autor, una hora y un puntero a su **padre**, el commit anterior. Cada commit tiene un ID hexadecimal largo. Las herramientas muestran una forma corta, como `a1b2c3d`. Los punteros al padre forman una cadena, y esa cadena es el historial.

```text
┌────────────────┐        ┌────────────────┐        ┌────────────────┐
│ C1             │        │ C2             │        │ C3             │
│ primer commit  │  ←──   │ segundo commit │  ←──   │ tercer commit  │
│ a1b2c3d        │        │ e4f5a6b        │        │ c7d8e9f        │
└────────────────┘        └────────────────┘        └────────────────┘
```

Los commits no se cambian en su lugar. Un commit nuevo apunta a su padre, y por eso el historial es seguro de leer: un commit que has hecho permanece como estaba, a menos que reescribas ese commit deliberadamente.

### Ramas y HEAD

Una **rama** es un nombre móvil que apunta a un commit. Crear una rama no copia archivos; crea un nombre. Cuando haces un commit en una rama, el nombre avanza al commit nuevo.

**HEAD** es el puntero de Git a donde estás ahora. Normalmente apunta a una rama, y la rama apunta a un commit. El nombre `main` es solo un nombre de rama. Los equipos eligen sus propios nombres y reglas para ellas.

### Remotos

Un **remoto** es otra copia del repositorio, normalmente en un servidor. Envías commits con `git push` y los recibes con `git fetch` o `git pull`. Un remoto no es especial en sí mismo. `git clone` da al remoto que crea el nombre `origin` por defecto, y `-o` cambia ese nombre (<https://git-scm.com/docs/git-clone>). Los detalles están en el track 05.

### Vocabulario

La mayor parte de la confusión viene de las palabras. Esta tabla define los términos usados en el resto del track.

```text
┌────────────────────────┬──────────────────────────────────────────────────────────────┐
│ Término                │ Significado                                                  │
╞════════════════════════╪══════════════════════════════════════════════════════════════╡
│ Repositorio            │ la carpeta .git y el historial del proyecto que contiene     │
├────────────────────────┼──────────────────────────────────────────────────────────────┤
│ Directorio de trabajo  │ los archivos que ves y editas                                │
├────────────────────────┼──────────────────────────────────────────────────────────────┤
│ Área de preparación    │ los cambios elegidos para el siguiente commit                │
├────────────────────────┼──────────────────────────────────────────────────────────────┤
│ Commit                 │ una instantánea guardada con un mensaje y un padre           │
├────────────────────────┼──────────────────────────────────────────────────────────────┤
│ Rama                   │ un nombre móvil que apunta a un commit                       │
├────────────────────────┼──────────────────────────────────────────────────────────────┤
│ HEAD                   │ el puntero a la rama o al commit que tienes extraído         │
├────────────────────────┼──────────────────────────────────────────────────────────────┤
│ Remoto                 │ otra copia del repositorio, como una en un servidor          │
├────────────────────────┼──────────────────────────────────────────────────────────────┤
│ Sin seguimiento        │ un archivo que Git ve, pero que todavía no gestiona          │
└────────────────────────┴──────────────────────────────────────────────────────────────┘
```

### Archivos ignorados y sin seguimiento

Git ve cada archivo del directorio de trabajo, pero solo gestiona los archivos que tú agregas. Un archivo que Git ve y no gestiona es **sin seguimiento**. Un archivo **.gitignore** enumera patrones de archivos que Git nunca debe listar como sin seguimiento, como la salida de compilación o la configuración local. Los patrones de un `.gitignore` se aplican a la carpeta que lo contiene y a las inferiores, y los patrones de los archivos de niveles inferiores anulan los de niveles superiores (<https://git-scm.com/docs/gitignore>).

Un archivo `.gitignore` no oculta los archivos que ya tienen seguimiento. Para dejar de rastrear uno, elimínalo del índice con `git rm --cached` (track 03).

### Deshacer: qué es seguro y qué no

Git hace recuperables la mayoría de los errores, pero solo para el trabajo que llegó a un commit. El trabajo sin confirmar no tiene entrada en el historial. Los comandos siguientes cambian o eliminan trabajo, y son los que hay que tratar con cuidado.

```text
┌──────────────────────────────┬──────────────────────────────────────────────────┬────────────────────────────────────────────────┐
│ Comando                      │ Efecto sobre tu trabajo                          │ ¿Puede Git recuperarlo?                        │
╞══════════════════════════════╪══════════════════════════════════════════════════╪════════════════════════════════════════════════╡
│ git restore <file>           │ descarta los cambios no preparados del archivo   │ no, el cambio nunca se guardó en un commit     │
├──────────────────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────────────────┤
│ git clean -f                 │ elimina los archivos sin seguimiento             │ no                                             │
├──────────────────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────────────────┤
│ git reset --hard             │ sobrescribe los archivos con seguimiento y puede │ el trabajo confirmado sí (reflog); el trabajo  │
│                              │ sobrescribir los archivos sin seguimiento        │ sin confirmar no                               │
├──────────────────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────────────────┤
│ git push --force             │ reemplaza la rama remota                         │ los commits de otros pueden perderse; prefiere │
│                              │                                                  │ --force-with-lease                             │
├──────────────────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────────────────┤
│ git rebase (rama compartida) │ reescribe los commits en los que otros han       │ ellos deben reparar su historial               │
│                              │ basado su trabajo                                │                                                │
└──────────────────────────────┴──────────────────────────────────────────────────┴────────────────────────────────────────────────┘
```

### El reflog es una red de seguridad

Git también guarda un **reflog** local: un registro de a dónde apuntaron HEAD y las ramas a lo largo del tiempo. Un commit que perdiste al reiniciar una rama a menudo se puede encontrar con `git reflog` y restaurar. Por defecto, Git conserva las entradas del reflog de los commits alcanzables durante 90 días, y de los commits no alcanzables durante 30 días (`gc.reflogExpire` y `gc.reflogExpireUnreachable`; <https://git-scm.com/docs/git-reflog>). El reflog vive solo en tu repositorio local y no se comparte con el remoto.

### Identidad y mensajes de commit

Cada commit registra un nombre y una dirección de correo. Git los lee de la configuración, así que configúralos una vez antes de tu primer commit (track 02). El mensaje del commit es la única explicación que tendrá un lector futuro, así que debe decir qué cambió y por qué.

### La seguridad empieza antes del commit

Una contraseña, un token o una clave privada que se confirma una vez permanece en el historial, incluso después de que un commit posterior la elimine. Trata cualquier secreto que haya llegado a un commit como filtrado: revócalo o rótalo, y luego limpia el historial si la política de tu equipo lo exige. Prevenir es más barato. Mantén las credenciales fuera del directorio de trabajo, usa `.gitignore` para los archivos locales de secretos, y lee `git status --short` antes de cada commit.

## Procedimiento

Estas prácticas provienen de los conceptos anteriores. Cada una enlaza con la parte del track que profundiza en ella.

1. **Haz commits pequeños y enfocados.** Un commit debe hacer una sola cosa y tener un mensaje que diga qué y por qué. Los commits pequeños son fáciles de revisar y fáciles de deshacer (parte 3, track 03).
2. **Lee el estado antes de preparar.** Ejecuta `git status --short` antes de `git add` y antes de `git commit`, para preparar solo lo que quisiste preparar (parte 3, track 03).
3. **Trabaja en una rama.** Mantén el trabajo sin terminar en una rama con nombre, y sigue las reglas de tu equipo para fusionar en ramas compartidas (parte 4, track 04).
4. **Obtén y lee antes de hacer push.** Revisa lo que vas a enviar con `git log` y `git status`, y trae primero los cambios remotos (parte 5, track 05).
5. **No reescribas el historial compartido.** Rebasar o enmendar commits en los que otros han basado su trabajo los obliga a reparar su historial. Si debes forzar un push, usa `git push --force-with-lease`, que se niega a sobrescribir una rama remota que cambió desde tu último fetch (<https://git-scm.com/docs/git-push>), y solo con el acuerdo de tu equipo.
6. **Haz una simulación antes de una limpieza destructiva.** Ejecuta `git clean -n` primero para ver qué se eliminaría. `git clean -f` elimina archivos sin seguimiento, y por defecto se niega a ejecutarse sin `-f` (<https://git-scm.com/docs/git-clean>).
7. **No hagas reset hard sobre trabajo sin confirmar.** `git reset --hard` sobrescribe archivos con seguimiento y puede sobrescribir archivos sin seguimiento (<https://git-scm.com/docs/git-reset>). Haz commit o stash de lo que quieras conservar primero (parte 6, track 06).
8. **Usa `.gitignore` para los archivos generados y locales.** Agrega la salida de compilación y los archivos locales de secretos, y luego confirma con `git status --short` que ya no aparecen (parte 3, track 03).
9. **Configura tu identidad por repositorio cuando un proyecto lo necesite.** Los proyectos de trabajo y personales suelen usar direcciones de correo distintas. Configúralas en cada repositorio, no solo globalmente (parte 2, track 02).
10. **Nunca hagas commit de secretos.** Si un secreto llega a un commit, revócalo o rótalo primero, y luego limpia el historial si la política lo exige (parte 8, track 08 cubre la autenticación sin contraseñas).

## Verificación

Confirma la versión de Git instalada. Este comando de solo lectura se ejecutó en la Mac durante esta sesión. No cambia nada:

```bash
git --version
```

Salida:

```text
git version 2.50.1 (Apple Git-155)
```

Tu versión puede ser distinta. Los ejemplos del track asumen Git 2.x, y las funciones usadas en partes posteriores se señalan donde aparecen.

## Advertencias

- Estos son conceptos. Los comandos, las opciones y los valores por defecto cambian entre versiones de Git. Revisa la documentación de la versión que ejecutas.
- Los servicios alojados agregan reglas sobre Git: pull requests, ramas protegidas y revisiones obligatorias. Síguelas, incluso cuando Git en sí permitiría un push.
- El historial de Git no es una copia de seguridad de tus archivos. El trabajo sin confirmar no está en el historial en absoluto, y una copia remota es tan segura como el servidor que la aloja.
- Los comandos de la tabla anterior son reales y pueden destruir trabajo. Ejecútalos solo en un repositorio donde sepas qué está sin confirmar, y usa primero las opciones de simulación cuando existan.

## Siguiente en esta ruta

- Track 01: Qué es Git y tu primer repositorio
- Track 02: Configuración de Git
- Track 03: Flujo de trabajo diario con Git
- Track 04: Ramas y fusión
- Track 05: Trabajar con remotos
- Track 06: Deshacer cosas de forma segura
- Track 07: Rebase e historial limpio
- Track 08: Claves SSH y autenticación

## Referencias

- [Pro Git: ¿Qué es Git?](https://git-scm.com/book/en/v2/Getting-Started-What-is-Git%3F)
- [Documentación de Git: git-reflog](https://git-scm.com/docs/git-reflog)
- [Documentación de Git: git-push](https://git-scm.com/docs/git-push)
- [Documentación de Git: gitignore](https://git-scm.com/docs/gitignore)
- [Documentación de Git: git-reset](https://git-scm.com/docs/git-reset)
- [Documentación de Git: git-clean](https://git-scm.com/docs/git-clean)
- [Documentación de Git: git-rebase](https://git-scm.com/docs/git-rebase)
- [Documentación de Git: git-clone](https://git-scm.com/docs/git-clone)
- [Documentación de Git: git-config](https://git-scm.com/docs/git-config)

[Return to main page]({{site.baseurl}}/).