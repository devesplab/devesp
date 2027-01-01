---
layout: default
title: Configurar una identidad de Git
permalink: /configure-identit-git/
parent: Artículos De Git  
has_children: false
has_toc: false
nav_order: 4
---

{: .no_toc }

<details open markdown="block">
  <summary>
    Tabla de contenidos
  </summary>
  {: .text-delta }
- TOC
{:toc}
</details>

---

## Configurar una identidad de Git por repositorio (autor y committer)

<!-- Sun 2026Nov22 14:07:40 PST  
Tags ......: git, config, identity, author, committer, user-name, user-email, howto, repo-level  
Aplica a   : Git 2.x (los ejemplos se ejecutaron con Git 2.50.1)   -->

Cómo hacer que un repositorio registre sus commits con un nombre y un correo distintos a los de tu configuración global de Git, cómo comprobar qué identidad usará Git realmente y cómo corregir las formas más comunes en que esto falla.

## Requisitos previos

- Git instalado. Compruébalo con `git --version`.
- Un repositorio, con una carpeta `.git`. Ejecuta los comandos desde su interior.
- Los ejemplos usan dos identidades ficticias. La identidad global (de trabajo) es `Jane Doe <jane@mycompany.com>`. La identidad del repositorio personal `~/code/myapp-development` es `jdoe <jdoe@example.com>`.

## Contexto

Cada commit registra dos identidades: un **autor** (quien escribió el cambio) y un **committer** (quien lo registró en el repositorio). Cada una consta de un nombre, un correo y una hora.

Git no tiene una opción separada para el «committer» en sus archivos de configuración. Las dos claves `user.name` y `user.email` proporcionan **tanto** el autor como el committer. Al definirlas en un repositorio, se definen ambos.

Git lee estas claves desde varios lugares y gana el más específico:

```text
┌──────────────┬────────────────────────────────┬──────────────────────────┐
│ Rango        │ Fuente                         │ Ámbito                   │
╞══════════════╪════════════════════════════════╪══════════════════════════╡
│ 1 (más baja) │ /etc/gitconfig                 │ sistema                  │
├──────────────┼────────────────────────────────┼──────────────────────────┤
│ 2            │ ~/.gitconfig                   │ global                   │
├──────────────┼────────────────────────────────┼──────────────────────────┤
│ 3            │ .git/config                    │ local (este repositorio) │
├──────────────┼────────────────────────────────┼──────────────────────────┤
│ 4 (más alta) │ GIT_AUTHOR_* y GIT_COMMITTER_* │ variables de entorno     │
└──────────────┴────────────────────────────────┴──────────────────────────┘
```

Lo local tiene prioridad sobre lo global, y las variables de entorno tienen prioridad sobre todos los archivos. Así es como un solo repositorio puede usar una identidad distinta a la del resto de tu equipo sin tocar tu archivo global.

Punto de partida de este artículo: el archivo global contiene la identidad de trabajo, por lo que todos los repositorios registran sus commits como Jane Doe.

```ini
# ~/.gitconfig
[user]
	name = Jane Doe
	email = jane@mycompany.com
```

El objetivo es que un repositorio personal registre sus commits como `jdoe`.

## Procedimiento

### Definir la identidad de un repositorio

```bash
cd ~/code/myapp-development

git config --local user.name "jdoe"

git config --local user.email "jdoe@example.com"
```

`--local` ya es el valor predeterminado dentro de un repositorio. Indicarlo de forma explícita garantiza que nunca escribas en el archivo global por accidente.

El mismo resultado editando `.git/config` directamente:

```ini
[user]
	name = jdoe
	email = jdoe@example.com
```

### Ver de qué archivo proviene cada valor

```bash
git config --show-origin --get-all user.email
```

Salida de ejemplo:

```text
file:/home/jdoe/.gitconfig	jane@mycompany.com
file:.git/config	jdoe@example.com
```

Dos líneas significan que ambos archivos definen la clave. La **última línea es el valor efectivo**, así que aquí gana `jdoe@example.com`.

Para ver solo la configuración propia del repositorio:

```bash
git config --local --list | grep user
```

Salida de ejemplo:

```text
user.name=jdoe
user.email=jdoe@example.com
```

### Comprobar la identidad que Git usará realmente

```bash
git config user.name

git config user.email

git var GIT_AUTHOR_IDENT

git var GIT_COMMITTER_IDENT
```

Salida de ejemplo:

```text
jdoe
jdoe@example.com
jdoe <jdoe@example.com> 1795385237 -0800
jdoe <jdoe@example.com> 1795385237 -0800
```

`git var` imprime la cadena de identidad completa, tal como se registraría en un commit. El número es una marca de tiempo Unix y `-0800` es el desfase de tu zona horaria. Aquí ambas identidades coinciden porque las dos provienen de `user.name` y `user.email`.

### Comprobar si hay variables de entorno que anulen la identidad

```bash
env | grep '^GIT_'
```

Si esto imprime alguna variable `GIT_AUTHOR_*` o `GIT_COMMITTER_*`, esa variable anula todos los archivos de configuración. Compara el efecto:

```bash
GIT_COMMITTER_EMAIL=john@example.com git var GIT_COMMITTER_IDENT

GIT_AUTHOR_NAME=john git var GIT_AUTHOR_IDENT
```

Salida de ejemplo:

```text
jdoe <john@example.com> 1795385237 -0800
john <jdoe@example.com> 1795385237 -0800
```

Cada variable reemplaza solo su propia parte de la identidad. En la primera línea solo cambió el correo del committer. En la segunda línea solo cambió el nombre del autor.

### Verificar con un commit real

Haz un commit nuevo y luego muestra a quién registró Git como autor y committer:

```bash
git log -1 --format='author:    %an <%ae>%ncommitter: %cn <%ce>'
```

Salida de ejemplo:

```text
author:    jdoe <jdoe@example.com>
committer: jdoe <jdoe@example.com>
```

La salida muestra valores representativos para esta configuración. Ejecuta el comando tú mismo para ver los tuyos.

### Eliminar la identidad del repositorio

Para volver a la identidad global, elimina las dos claves locales:

```bash
git config --local --unset user.name

git config --local --unset user.email

git var GIT_AUTHOR_IDENT
```

Salida de ejemplo:

```text
Jane Doe <jane@mycompany.com> 1795385237 -0800
```

### Obligar a cada repositorio a elegir su propia identidad

De forma predeterminada, Git usa tu identidad global en todas partes, lo que facilita hacer commit en un proyecto personal con tu identidad de trabajo por error. Para que Git se niegue a hacerlo:

1. Haz una copia de seguridad del archivo global y luego elimina `name` y `email` de él.
2. Activa `user.useConfigOnly`:

   ```bash
   cp ~/.gitconfig ~/.gitconfig.bak

   git config --global --unset user.name

   git config --global --unset user.email

   git config --global user.useConfigOnly true
   ```

   Restaura la copia de seguridad si quieres recuperar el comportamiento anterior.

A partir de ahora, un commit en un repositorio sin identidad local falla:

```bash
git var GIT_AUTHOR_IDENT
```

Salida de ejemplo (abreviada):

```text
Author identity unknown

*** Please tell me who you are.
...
fatal: no email was given and auto-detection is disabled
```

El comando termina con el código `128`. Define la identidad en ese repositorio, como se mostró antes, y vuelve a funcionar.

El paso 1 es importante. Con `user.useConfigOnly` activado y una identidad todavía presente en el archivo global, Git no se queja, porque encontró una identidad configurada y no tiene nada que adivinar.

### Elegir la identidad por carpeta (opcional)

Si todos tus repositorios personales están dentro de una misma carpeta, puedes definir la identidad una sola vez para toda la carpeta usando `includeIf` en el archivo global:

```ini
# ~/.gitconfig
[user]
	name = Jane Doe
	email = jane@mycompany.com

[includeIf "gitdir:~/code/"]
	path = ~/.gitconfig-personal
```

```ini
# ~/.gitconfig-personal
[user]
	name = jdoe
	email = jdoe@example.com
```

La barra final en `gitdir:~/code/` es importante: coincide con todos los repositorios que estén dentro de esa carpeta. El archivo incluido anula los valores globales para esos repositorios, pero solo en las claves que define. Si define solo el correo, el nombre sigue siendo `Jane Doe`.

### Corregir la identidad del último commit

Si ya hiciste un commit con la identidad equivocada y no lo has enviado (push):

```bash
git commit --amend --reset-author --no-edit
```

`--reset-author` reemplaza el autor por tu identidad actual, `--no-edit` conserva el mensaje del commit, y el committer es tu identidad actual, como de costumbre. No modifiques con amend los commits que ya se enviaron o se compartieron. Reescribirlos obliga a todos los que los tienen a desenredar el historial.

## Verificación

Antes del primer commit en un repositorio nuevo, comprueba la identidad efectiva y de dónde proviene:

```bash
git var GIT_AUTHOR_IDENT

git config --show-origin --get-all user.email

env | grep '^GIT_'
```

El nombre y el correo de la primera línea deben ser los que quieres, la última línea del segundo comando debe ser el archivo que esperas, y el tercer comando no debe imprimir ninguna variable `GIT_AUTHOR_*` ni `GIT_COMMITTER_*`.

## Solución de problemas

### Los commits nuevos siguen mostrando la identidad anterior

Revisa estos puntos en orden:

1. **Un cambio de configuración nunca reescribe los commits existentes.** El ajuste solo afecta a los commits nuevos. Para corregir el último, consulta "Corregir la identidad del último commit".
2. **Variables de entorno.** `GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL` y `GIT_COMMITTER_*` definidas en un perfil de shell anulan la configuración. Compruébalo con `env | grep '^GIT_'` y elimínalas con `unset`.
3. **Un error tipográfico en la sección o en la clave.** Git no avisa sobre claves desconocidas. Una sección mal escrita, como `[usr]` en lugar de `[user]`, simplemente se almacena como otro ajuste. Compruébalo con:

   ```bash
   git config --local --list
   ```

   Salida de ejemplo para un repositorio con el error tipográfico y sin una identidad correcta (abreviada):

   ```text
   usr.email=jane@example.com
   ```

   La clave aparece como `usr.email`, no como `user.email`. Corrige la ortografía.
4. **Una inclusión condicional.** Un bloque `includeIf` en `~/.gitconfig` puede inyectar otra identidad. Compruébalo con:

   ```bash
   git config --show-origin --get-all user.email
   ```

   Salida de ejemplo con un `includeIf` que definió el correo personal:

   ```text
   file:/home/jdoe/.gitconfig	jane@mycompany.com
   file:/home/jdoe/.gitconfig-personal	jdoe@example.com
   ```

   Gana la última línea. Busca una ruta que no sea el archivo que editaste.

### Git se niega a hacer el commit: Author identity unknown

O no hay ninguna identidad configurada en ningún lugar, o `user.useConfigOnly` está activado y el repositorio no tiene una identidad local. Define `user.name` y `user.email` en el repositorio.

### El nombre es correcto pero el correo es incorrecto

El nombre y el correo son claves independientes y pueden provenir de archivos distintos. Ejecuta `git config --show-origin --get-all user.name` y lo mismo para `user.email`, y compara los archivos de los que provienen.

## Advertencias

- Un cambio de configuración solo afecta a los commits nuevos. Los commits existentes conservan su autor y su committer.
- Las variables de entorno `GIT_AUTHOR_*` y `GIT_COMMITTER_*` anulan todos los archivos de configuración. Los sistemas de CI suelen definirlas.
- `user.useConfigOnly` solo ayuda cuando el archivo global no tiene `user.name` ni `user.email`. De lo contrario, Git usa la identidad global como antes.
- No modifiques con amend ni con rebase los commits que ya se enviaron.
- Tu dirección de correo pasa a formar parte del historial de commits y es visible para cualquiera que pueda leer el repositorio. Usa una dirección que no te importe publicar, o la dirección no-reply que ofrezca tu servicio de alojamiento.
- La identidad de un commit no es una autenticación. Cualquiera puede definir cualquier nombre y correo. Los commits firmados son la forma de demostrar quién hizo un commit.

## Referencias

- Documentación de Git, `git config`: https://git-scm.com/docs/git-config
- Documentación de Git, `git commit-tree` (las variables `GIT_AUTHOR_*` y `GIT_COMMITTER_*`): https://git-scm.com/docs/git-commit-tree
- Documentación de Git, `git var`: https://git-scm.com/docs/git-var

[Return to main page]({{site.baseurl}}/)
