---
layout: default
title: P6 - Deshacer cosas de forma segura
permalink: /undo-merging-git/
parent: Ruta De Apredizaje Git
has_children: true
has_toc: false
nav_order: 6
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

## Git Track 06: Deshacer cosas de forma segura

<!-- Sun 2026Nov22 14:45:19 PST
Tags ......: git, undo, reset, revert, reflog, amend, restore, clean, force-push, intermediate, learning-track, git-track  
Aplica a   : Git 2.x (ejemplos ejecutados con Git 2.50.1)   -->

Cómo deshacer errores en Git, desde las herramientas más seguras hasta las peligrosas: corregir el último commit, quitar archivos del staging, retroceder en el historial con `reset`, deshacer un commit con `revert`, recuperar commits perdidos con el reflog y hacer que una rama coincida con su remoto. Esta es la parte 6 del recorrido de aprendizaje de Git.

## Requisitos previos

- Las partes 1 a 5 de este recorrido, en especial la parte 3 (`git restore`) y la parte 5 (remotos).
- Un repositorio de práctica. Los ejemplos usan `~/code/myapp-development` con tres commits, "Version 1", "Version 2" y "Version 3", cada uno modifica un archivo `f.txt`.
- Practica primero en un repositorio desechable. Varios de los comandos siguientes descartan trabajo.

## Contexto

Casi todo lo que confirmas con commit se puede deshacer. Lo que no se puede deshacer fácilmente es el trabajo que **nunca se confirmó**. Por eso, un hábito es la mejor protección: haz commit pronto, incluso en pasos pequeños, y ordena el historial después.

Elige la herramienta según lo que quieras deshacer:

```text
┌────────────────────────────────────────┬─────────────────────────────┬─────────────────────────────────────┐
│ Quiero deshacer...                     │ Usa                         │ ¿Es seguro en historial compartido? │
╞════════════════════════════════════════╪═════════════════════════════╪═════════════════════════════════════╡
│ una edición que no he agregado al      │ git restore <file>          │ sí (pero la edición se pierde)      │
│ staging                                │                             │                                     │
├────────────────────────────────────────┼─────────────────────────────┼─────────────────────────────────────┤
│ git add                                │ git restore --staged <file> │ sí                                  │
├────────────────────────────────────────┼─────────────────────────────┼─────────────────────────────────────┤
│ el mensaje o el contenido del último   │ git commit --amend          │ no, si ya se envió con push         │
│ commit                                 │                             │                                     │
├────────────────────────────────────────┼─────────────────────────────┼─────────────────────────────────────┤
│ commits locales recientes              │ git reset                   │ no, si ya se enviaron con push      │
├────────────────────────────────────────┼─────────────────────────────┼─────────────────────────────────────┤
│ un commit que otros ya tienen          │ git revert                  │ sí                                  │
├────────────────────────────────────────┼─────────────────────────────┼─────────────────────────────────────┤
│ un error que hizo perder commits       │ git reflog, luego git reset │ solo local                          │
└────────────────────────────────────────┴─────────────────────────────┴─────────────────────────────────────┘
```

Dos ideas te mantienen a salvo:

- **El historial que solo está en tu máquina** se puede reescribir libremente: amend, reset.
- **El historial que otros tienen** se debe deshacer agregando un commit nuevo (`revert`), no reescribiéndolo.

Los tres modos de `reset` difieren en cuánto deshacen:

```text
┌──────────────────────────┬───────────────────────────┬─────────────────────┬───────────────────────────────┐
│ Modo                     │ Mueve la rama hacia atrás │ Conserva el staging │ Conserva tus archivos         │
╞══════════════════════════╪═══════════════════════════╪═════════════════════╪═══════════════════════════════╡
│ --soft                   │ sí                        │ sí                  │ sí                            │
├──────────────────────────┼───────────────────────────┼─────────────────────┼───────────────────────────────┤
│ --mixed (predeterminado) │ sí                        │ no                  │ sí                            │
├──────────────────────────┼───────────────────────────┼─────────────────────┼───────────────────────────────┤
│ --hard                   │ sí                        │ no                  │ no, los archivos se           │
│                          │                           │                     │ sobrescriben                  │
└──────────────────────────┴───────────────────────────┴─────────────────────┴───────────────────────────────┘
```

## Procedimiento

### Corregir el mensaje del último commit

```bash
git commit --amend -m "Version 3 (final)"

git log --oneline -1
```

Salida de ejemplo:

```text
[main bb89c4e] Version 3 (final)
 ...
 1 file changed, 1 insertion(+), 1 deletion(-)
bb89c4e Version 3 (final)
```

El commit recibe un hash nuevo (`bb89c4e`), porque el mensaje forma parte de lo que genera el hash. `--amend` reemplaza el último commit en lugar de agregar uno.

### Agregar un archivo olvidado al último commit

```bash
echo n > notes.txt

git add notes.txt

git commit --amend --no-edit

git show --stat --oneline HEAD
```

Salida de ejemplo del último comando:

```text
f41327b Version 3 (final)
 f.txt     | 2 +-
 notes.txt | 1 +
 2 files changed, 2 insertions(+), 1 deletion(-)
```

`--no-edit` conserva el mensaje. No hagas amend de un commit que ya enviaste con push y que otros pueden haber descargado con pull (consulta "Hacer que tu rama coincida con el remoto").

### Quitar un archivo del staging

```bash
git add z.txt

git restore --staged z.txt

git status --short
```

Salida de ejemplo:

```text
?? z.txt
```

El archivo sale del área de staging y queda intacto en el disco.

### Descartar el trabajo sin commit

`git restore <file>` descarta las ediciones de un solo archivo. `git reset --hard` descarta **todas** las ediciones sin commit de los archivos rastreados:

```bash
echo "important" >> f.txt

git reset --hard

cat f.txt
```

Salida de ejemplo:

```text
HEAD is now at daa8239 Version 2
v2
```

Tu línea "important" desapareció para siempre. Git nunca la guardó, así que ni siquiera el reflog puede recuperarla.

### Eliminar archivos sin rastrear

Primero obtén una vista previa con `-n` (simulación) y luego elimina:

```bash
git clean -n

git clean -f
```

Salida de ejemplo:

```text
Would remove junk1.tmp
Would remove junk2.tmp
Removing junk1.tmp
Removing junk2.tmp
```

`git clean -f` elimina los archivos sin rastrear. No están en ningún commit, por lo que no se pueden recuperar. Deja en paz los archivos ignorados a menos que agregues `-x`.

### Retroceder un commit y conservar los cambios: reset

Comienza con `Version 3` como último commit:

```bash
git reset --soft HEAD~1

git status --short

git log --oneline
```

Salida de ejemplo:

```text
M  f.txt
A  notes.txt
daa8239 Version 2
37cc42e Version 1
```

`HEAD~1` significa "un commit antes de `HEAD`". Con `--soft` el commit desaparece del historial, pero los cambios siguen **en el staging**. Vuelve a confirmar con `git commit`.

El modo predeterminado (`--mixed`) también los quita del staging:

```bash
git reset HEAD~1

git status --short
```

Salida de ejemplo:

```text
 M f.txt
?? notes.txt
```

Los cambios permanecen en tus archivos, pero nada está en el staging. `notes.txt` aparece como sin rastrear porque era nuevo en el commit que se deshizo.

### Retroceder y descartar los cambios: reset --hard

```bash
git reset --hard HEAD~1

git log --oneline

ls
```

Salida de ejemplo:

```text
HEAD is now at daa8239 Version 2
daa8239 Version 2
37cc42e Version 1
f.txt
```

El commit desaparece del historial y también sus cambios, incluido `notes.txt`. Antes de depender de eso, lee la siguiente sección.

### Recuperar un commit "perdido" con el reflog

Git recuerda dónde ha estado `HEAD`, incluso después de un `reset`. El **reflog** lista esas posiciones:

```bash
git reflog -5
```

Salida de ejemplo:

```text
daa8239 HEAD@{0}: reset: moving to HEAD~1
2e66435 HEAD@{1}: commit: Version 3 yet again
daa8239 HEAD@{2}: reset: moving to HEAD~1
faee857 HEAD@{3}: commit: Version 3 again
daa8239 HEAD@{4}: reset: moving to HEAD~1
```

El commit "Version 3 yet again" sigue ahí como `HEAD@{1}`. Vuelve a él:

```bash
git reset --hard HEAD@{1}

git log --oneline

ls
```

Salida de ejemplo:

```text
HEAD is now at 2e66435 Version 3 yet again
2e66435 Version 3 yet again
daa8239 Version 2
37cc42e Version 1
f.txt
notes.txt
```

El commit y `notes.txt` han vuelto. El reflog solo cubre el trabajo **confirmado**, y solo en tu máquina, por un tiempo limitado (de forma predeterminada, unos 90 días).

### Deshacer un commit que otros ya tienen: revert

`git revert` agrega un commit **nuevo** que hace lo opuesto a uno anterior. El historial nunca se reescribe, por lo que es seguro en ramas compartidas:

```bash
git revert --no-edit HEAD

git log --oneline

cat f.txt
```

Salida de ejemplo:

```text
[main 8cb40ef] Revert "Version 3 yet again"
 ...
 2 files changed, 1 insertion(+), 2 deletions(-)
 delete mode 100644 notes.txt
8cb40ef Revert "Version 3 yet again"
2e66435 Version 3 yet again
daa8239 Version 2
37cc42e Version 1
v2
```

El commit original sigue en el historial, seguido del revert que lo cancela. `--no-edit` acepta el mensaje predeterminado.

### Obtener un archivo de un commit anterior

```bash
git restore --source=HEAD~2 f.txt

cat f.txt

git status --short
```

Salida de ejemplo:

```text
v1
 M f.txt
```

El archivo ahora tiene su contenido de hace dos commits, como un cambio sin confirmar. Confírmalo para conservarlo, o ejecuta `git restore f.txt` para descartarlo.

### Hacer que tu rama coincida con el remoto

Cuando tu rama local salió mal y quieres que quede exactamente igual a la del servidor:

```bash
git status -sb

git fetch --all

git reset --hard origin/main

git log --oneline -3
```

Salida de ejemplo:

```text
## main...origin/main [ahead 3, behind 1]
HEAD is now at 2018d1f Version 3
2018d1f Version 3
daa8239 Version 2
37cc42e Version 1
```

`ahead 3, behind 1` significa que los historiales divergieron: tres commits locales no están en el servidor, y un commit del servidor no está en local. Esto sucede, por ejemplo, después de hacer amend de un commit que ya se había enviado con push. `git reset --hard origin/main` descarta **tus tres commits locales y cualquier edición sin confirmar** y deja la rama idéntica a la del servidor. Copia primero lo que quieras conservar, o crea una rama de respaldo con `git branch backup`.

### Pushes forzados

Después de reescribir un historial que ya se envió con push, un push normal es rechazado. Un push forzado sobrescribe el servidor:

```bash
git reset --hard HEAD~1

git push

git push --force-with-lease
```

Salida de ejemplo:

```text
 ! [rejected]        main -> main (non-fast-forward)
...
 + 2018d1f...daa8239 main -> main (forced update)
```

El segundo comando fue rechazado. El tercero sobrescribió el remoto: "Version 3" ya no existe en el servidor. `--force-with-lease` es más seguro que `--force` porque se niega a continuar si alguien más hizo push desde tu último fetch. Aun así, haz push forzado solo a una rama que nadie más use.

## Verificación

Después de cualquier deshacer, comprueba dónde terminaste antes de hacer cualquier otra cosa:

```bash
git status --short

git log --oneline -5
```

Si el resultado es incorrecto y no has hecho commits nuevos, `git reflog` muestra dónde estabas antes.

## Solución de problemas

### Ejecuté reset --hard y perdí commits

Ejecuta `git reflog`, busca el commit que quieres y ejecuta `git reset --hard <hash>` (o `git switch -c rescue <hash>` para conservarlo en una rama nueva).

### Ejecuté reset --hard y perdí ediciones sin confirmar

Git no puede recuperarlas. Revisa el historial local de tu editor o una copia de respaldo.

### git revert se detiene con un conflicto

El commit que estás revirtiendo toca líneas que cambiaron después. Resuelve el conflicto como en un merge (parte 4), ejecuta `git add` sobre los archivos y luego `git revert --continue`. O abandona con `git revert --abort`.

### Push rechazado después de amend o reset

Reescribiste commits que existen en el servidor. Haz pull y merge, o, en una rama que solo usas tú, `git push --force-with-lease`.

## Advertencias

- `git reset --hard`, `git restore <file>` y `git clean -f` descartan de forma permanente el trabajo sin confirmar. Revisa antes `git status` y `git diff`.
- Nunca hagas amend, reset ni push forzado de commits que otros han descargado con pull. Usa `git revert`.
- El reflog es local. No existe en el servidor y no se comparte cuando haces push.
- `git reset` mueve la **rama**, no el historial de archivos. Las demás ramas que contienen los mismos commits no cambian.
- `git clean -x` también elimina los archivos ignorados, como la configuración local y la salida de compilación.
- Un secreto confirmado en Git debe tratarse como expuesto, incluso después de hacer revert o reset. Cámbialo.

## Siguiente en este recorrido

- Track 07: [Rebase e historial limpio](git/git-learning-track/article_git-track-07_rebase_and_clean_history_ESP_20261122.md)

## Referencias

Documentación de Git:

- [Deshacer Cosas](https://git-scm.com/book/es/v2/Fundamentos-de-Git-Deshacer-Cosas)
- [Reiniciar Desmitificado](https://git-scm.com/book/es/v2/Herramientas-de-Git-Reiniciar-Desmitificado)

Páginas Manuales de Git en linea:

- [git-reset](https://git-scm.com/docs/git-reset/es)
- [git-revert](https://git-scm.com/docs/git-revert)
- [git-reflog](https://git-scm.com/docs/git-reflog)

[Return to main page]({{site.baseurl}}/)
