---
layout: default
title: Crear un token de acceso personal de GitHub
permalink: /tokens-git/
parent: Artículos De Git  
has_children: false
has_toc: false
nav_order: 6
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

## Cómo crear un token de acceso personal de GitHub (y usarlo de forma segura)

<!-- Sun 2026Nov22 14:58:29 PST
Tags ......: github, git, token, personal-access-token, pat, fine-grained, authentication, credentials, security, gh, howto  
Aplica a : GitHub.com (GitHub Enterprise Server puede diferir); Git 2.x; GitHub CLI 2.x. Los pasos web y las políticas siguen la documentación de GitHub tal como se leyó el 2026-11-22.   -->

Cómo decidir si necesitas un token de acceso personal, crear el tipo correcto con el mínimo acceso, usarlo con Git y con GitHub CLI, almacenarlo de forma segura y retirarlo cuando termines.

## Requisitos previos

- Una cuenta de GitHub con una **dirección de correo verificada**. El formulario del token lo exige.
- Autenticación de dos factores o una passkey en la cuenta. Es un requisito para las personas que contribuyen código en GitHub.com.
- Git instalado. Opcional: GitHub CLI (`gh`).
- Lee "Git Track 08: SSH Keys and Authentication" si quieres entender cómo se relacionan los tokens, las llaves SSH y los credential helpers.

## Contexto

Un **token de acceso personal** (PAT) es una cadena generada que usas **en lugar de una contraseña** cuando Git o un script se comunica con GitHub. El inicio de sesión con contraseña para Git sobre HTTPS fue eliminado, por lo que se requiere un token (u otro de los métodos que se describen más abajo).

Un token:

- actúa **como tú**. Solo puede hacer lo que tu cuenta puede hacer, limitado además por los scopes o permisos que le des.
- se muestra **una sola vez**, cuando lo creas. GitHub no puede mostrarlo de nuevo.
- es un secreto. Trátalo exactamente como una contraseña.

GitHub ofrece dos tipos:

```text
┌──────────────┬─────────────┬───────────────────────────────────────┬───────────────────────────────────────┐
│ Tipo         │ Prefijo     │ Acceso                                │ Elígelo cuando                        │
╞══════════════╪═════════════╪═══════════════════════════════════════╪═══════════════════════════════════════╡
│ Fine-grained │ github_pat_ │ un propietario; repositorios          │ opción predeterminada (GitHub la      │
│              │             │ elegidos; por permiso                 │ recomienda)                           │
├──────────────┼─────────────┼───────────────────────────────────────┼───────────────────────────────────────┤
│ Classic      │ ghp_        │ scopes amplios; todos los repos a los │ un caso que los tokens fine-grained   │
│              │             │ que tienes acceso                     │ aún no pueden cubrir                  │
└──────────────┴─────────────┴───────────────────────────────────────┴───────────────────────────────────────┘
```

Los tokens llevan un prefijo que indica de qué clase son. Esto es útil para detectar secretos filtrados:

```text
┌─────────────┬────────────────────────────────────────────────────┐
│ Prefijo     │ Tipo de token                                      │
╞═════════════╪════════════════════════════════════════════════════╡
│ ghp_        │ token de acceso personal (classic)                 │
├─────────────┼────────────────────────────────────────────────────┤
│ github_pat_ │ token de acceso personal fine-grained              │
├─────────────┼────────────────────────────────────────────────────┤
│ gho_        │ token de acceso de OAuth                           │
├─────────────┼────────────────────────────────────────────────────┤
│ ghu_        │ token de acceso de usuario para una GitHub App     │
├─────────────┼────────────────────────────────────────────────────┤
│ ghs_        │ token de acceso de instalación para una GitHub App │
├─────────────┼────────────────────────────────────────────────────┤
│ ghr_        │ token de actualización para una GitHub App         │
└─────────────┴────────────────────────────────────────────────────┘
```

(Los tokens de instalación de GitHub App más nuevos (`ghs_`) pueden ser más largos que los anteriores, así que no asumas una longitud fija para ellos.)

## Procedimiento

### 1. Comprueba si necesitas un token

GitHub recomienda primero un método más seguro cuando alguno encaja:

- Línea de comandos en tu propia computadora: inicia sesión con **GitHub CLI** (`gh auth login`) o con **Git Credential Manager**. Ambos usan un inicio de sesión en el navegador y almacenan la credencial por ti, así que nunca manejas un token.
- Línea de comandos sobre SSH: usa una llave SSH (consulta Git Track 08).
- Un flujo de trabajo de GitHub Actions: usa el `GITHUB_TOKEN` integrado, que se crea para cada ejecución y está limitado al repositorio que contiene el flujo de trabajo.
- Una integración de larga duración o el acceso en nombre de una organización: usa una GitHub App.

Crea un token cuando ninguno de estos encaje, por ejemplo un script en tu propia computadora que llama a la API, o una herramienta que pide un token.

### 2. Crea un token fine-grained (recomendado)

Los pasos siguientes provienen de la documentación de GitHub. Las pantallas cambian de vez en cuando, así que guíate por las etiquetas y no por las posiciones.

1. En la esquina superior derecha de cualquier página de GitHub, haz clic en tu foto de perfil y luego en **Settings**.
2. En la barra lateral izquierda, haz clic en **Developer settings**.
3. En **Personal access tokens**, haz clic en **Fine-grained tokens**.
4. Haz clic en **Generate new token**.
5. **Token name**: un nombre que indique para qué sirve, como `laptop-backup-script`.
6. **Expiration**: elige una vigencia corta, de 30 a 90 días para la mayoría de los usos. Se permiten tokens sin vencimiento, pero tu organización o empresa puede prohibirlos, y son un riesgo a largo plazo.
7. **Description** (opcional): por qué existe el token.
8. **Resource owner**: tu usuario, o una organización. Un token fine-grained puede acceder a recursos de **un solo** propietario.
9. **Repository access**: elige **Only select repositories** y selecciona los repositorios que el token necesita. Todo token también puede leer repositorios públicos.
10. **Permissions**: agrega solo lo que el trabajo necesita. Para `git clone` y `git push` simples sobre HTTPS, la opción habitual es **Contents: Read and write** (usa **Read-only** si el token solo necesita clonar u obtener cambios). Agrega otros, como **Pull requests** o **Issues**, solo cuando una tarea los necesite. La lista de permisos es larga. La página de documentación "Permissions required for fine-grained personal access tokens" indica qué necesita cada endpoint de la API REST.
11. Haz clic en **Generate token** y copia el valor **de inmediato** en un administrador de contraseñas o en la herramienta que lo necesita.

Si el propietario del recurso es una organización que requiere aprobación, el token queda marcado como **pending** hasta que un propietario de la organización lo apruebe.

Límites que debes conocer:

- Puedes crear hasta 50 tokens fine-grained. Para más automatización, usa una GitHub App.
- Los tokens fine-grained todavía no cubren todos los casos. La documentación enumera las brechas, entre ellas contribuir a repositorios públicos donde no eres miembro, repositorios donde eres colaborador externo, acceso a varias organizaciones a la vez y Packages. Usa un token classic para esos casos, o una GitHub App cuando sea posible.

### 3. Crea un token classic (solo cuando sea necesario)

Usa un token classic solo para un caso que un token fine-grained no pueda cubrir.

1. **Settings, luego Developer settings**.
2. En **Personal access tokens**, haz clic en **Tokens (classic)**.
3. Haz clic en **Generate new token** y luego en **Generate new token (classic)**.
4. **Note**: un nombre descriptivo.
5. **Expiration**: elige una opción predeterminada o **Custom**. Establece siempre una.
6. **Scopes**: para Git sobre HTTPS a repositorios, selecciona `repo`. Un token sin scopes solo puede leer información pública. Elige el conjunto más pequeño de scopes que funcione.
7. Haz clic en **Generate token** y cópialo de inmediato.

Un token classic puede acceder a **todos los repositorios a los que tienes acceso**, incluidas las organizaciones a las que perteneces. Por eso GitHub llama a los tokens classic la opción menos segura. Los propietarios de organizaciones también pueden bloquear los tokens classic, en cuyo caso las solicitudes fallan con una respuesta `403`.

### 4. Autoriza el token para el inicio de sesión único (si tu organización lo usa)

Si una organización usa inicio de sesión único (SSO) con SAML, un token no puede acceder a los recursos de esa organización hasta que lo **autorices** para ella. Después de crear un token classic, busca la opción de autorización de inicio de sesión único junto al token en la lista de tokens. Consulta la documentación de GitHub sobre "Authorizing a personal access token for use with single sign-on".

### 5. Usa el token con Git sobre HTTPS

Cuando Git lo solicite, ingresa el token **como la contraseña**. El nombre de usuario debe seguir presente, pero no es lo que te autentica:

```text
$ git clone https://github.com/USERNAME/REPO.git
Username: YOUR-USERNAME
Password: YOUR-PERSONAL-ACCESS-TOKEN
```

Los tokens funcionan solo para operaciones de Git sobre HTTPS. Si tu remoto usa una dirección SSH, cámbiala con `git remote set-url` (consulta Git Track 05) o usa una llave SSH en su lugar.

### 6. Almacena el token con un credential helper

Escribir el token en cada operación es lento y fomenta pegarlo en archivos. Deja que un credential helper lo guarde en un almacenamiento seguro. Consulta qué helpers están activos y dónde se configura cada uno:

```bash
git config --show-origin --get-all credential.helper
```

Salida de ejemplo (macOS con el Git que se incluye con las herramientas de desarrollo; la ruta del archivo del sistema difiere entre instalaciones):

```text
file:/path/to/system/gitconfig	osxkeychain
```

Aquí la configuración del sistema ya habilita el helper del keychain de macOS. Si no aparece ninguno, habilita uno para tu plataforma:

```bash
git config --global credential.helper osxkeychain   # macOS

git config --global credential.helper manager       # Windows (Git Credential Manager)

git config --global credential.helper libsecret     # many Linux systems
```

No uses `credential.helper store` a menos que aceptes que el token se guarde en **texto sin cifrar** en `~/.git-credentials`.

### 7. Usa GitHub CLI en lugar de manejar el token tú mismo

`gh auth login` inicia tu sesión mediante el navegador y almacena el token en el almacén de credenciales del sistema. Su documentación indica que, si no se encuentra un almacén de credenciales, recurre a un archivo de texto sin cifrar, y `gh auth status` muestra la ubicación. Comprueba qué hace en tu computadora con:

```bash
gh auth status

gh auth login --help
```

Salida de ejemplo (antes de iniciar sesión):

```text
You are not logged into any GitHub hosts. To log in, run: gh auth login
```

Detalles útiles de `gh auth login --help`:

- El inicio de sesión interactivo usa por defecto un flujo mediante navegador web.
- `--with-token` lee un token **classic** desde la entrada estándar. Los scopes mínimos documentados son `repo`, `read:org` y `gist`.
- Es mejor proporcionar los tokens fine-grained mediante la variable de entorno `GH_TOKEN` que mediante `--with-token`, porque su acceso reducido puede causar errores confusos en otros comandos.
- En GitHub Actions, define `GH_TOKEN: ${{ github.token }}` en `env`.
- `--git-protocol ssh` hace que `gh` busque una llave SSH para subir, o te ofrezca crear una.

Haz que Git use la CLI como su credential helper después de iniciar sesión:

```bash
gh auth setup-git
```

Esto configura `gh` como credential helper para todos los hosts en los que has iniciado sesión, y falla con un error si aún no has iniciado sesión.

Cambia los permisos de una credencial almacenada con `gh auth refresh --scopes <list>` y cierra sesión con `gh auth logout`.

### 8. Pasa un token a un script de forma segura

Pasa el token mediante el entorno o un administrador de secretos. No lo escribas en el script.

```bash
export GH_TOKEN="$(your-secret-manager get github-token)"

./my-script.sh
```

`your-secret-manager` representa la herramienta que uses para leer secretos. En GitHub Actions, almacena el token como un **secret** del repositorio o de la organización y haz referencia a él como `${{ secrets.NAME }}`, o usa `GITHUB_TOKEN` cuando su acceso sea suficiente.

### 9. Rota y elimina tokens

- **Rota** según un calendario (y siempre que sospeches una exposición): crea un token nuevo con la misma configuración, cambia tus herramientas al nuevo y luego elimina el anterior.
- **Elimina** un token que ya no necesites: **Settings, Developer settings, Personal access tokens**, elige **Fine-grained tokens** o **Tokens (classic)** y luego haz clic en **Delete** junto a él. Eliminar un token que se usó para crear una deploy key también elimina esa deploy key.
- GitHub elimina tokens por su cuenta en varios casos, lo cual es útil saber cuando algo deja de funcionar: la fecha de vencimiento pasa, el token no se usa durante un año, o el token se sube a un repositorio público o a un gist.

## Verificación

No puedes mostrar un token de nuevo, así que verifica a través de sus efectos:

```bash
git ls-remote https://github.com/USERNAME/REPO.git

gh auth status
```

- `git ls-remote` imprime hashes de commit y nombres de ramas cuando la credencial funciona para ese repositorio. Falla con un error cuando no funciona.
- `gh auth status` muestra en qué cuenta y host tiene `gh` la sesión iniciada.
- En **Settings, Developer settings**, la lista de tokens muestra el nombre, el vencimiento y la información de último uso de cada token.

Comprueba que un token **no** esté donde no debe estar:

```bash
git grep -nE '(gh[pousr]_[A-Za-z0-9_.-]{30,})|github_pat_[A-Za-z0-9_]{22,}'

git config --get remote.origin.url
```

El primer comando busca en los archivos rastreados por Git cadenas que parezcan tokens de GitHub, y no imprime nada (estado de salida 1) cuando no encuentra ninguna. El segundo comando muestra si hay un token incrustado en la dirección del remoto. Ambos se describen en la siguiente sección.

## Solución de problemas

### La autenticación falló, o las credenciales no son válidas

- Ingresaste la contraseña de tu cuenta en lugar del token. Las contraseñas ya no se aceptan para Git sobre HTTPS.
- El token venció, fue eliminado o fue revocado. Crea uno nuevo. Un token vencido o revocado no se puede restaurar.
- El campo de nombre de usuario se dejó vacío. Debe estar presente aunque lo que te autentica sea el token.
- Hay un valor antiguo almacenado en tu credential helper. Elimínalo e inténtalo de nuevo (consulta "Olvidar una credencial guardada" más abajo).

### 403 cuando el token debería tener acceso

- Al token le falta el permiso que la operación necesita. Los tokens fine-grained enumeran los permisos por separado para cada recurso, y la falta de **Contents: Read and write** hace que los push fallen.
- El repositorio no está en la lista **Repository access** del token.
- La organización restringe o bloquea ese tipo de token. Un token classic bloqueado devuelve `403`. Usa en su lugar un token fine-grained, una GitHub App o una OAuth app.
- La organización usa inicio de sesión único con SAML y el token no está autorizado para él (paso 4).
- El token está esperando la aprobación de la organización. Está marcado como **pending**.

### Un token fine-grained no funciona para mi caso

Revisa la lista de limitaciones del paso 2. Las brechas enumeradas todavía requieren un token classic.

### Olvidar una credencial guardada

Pide a Git que rechace el valor guardado para un host. El helper lo elimina:

```bash
printf 'protocol=https\nhost=github.com\n\n' | git credential reject
```

### Hice push de un token por error

Consulta "Advertencias". En resumen: **elimina o revoca primero el token**, y luego limpia el repositorio.

### Encontré un token filtrado que no es mío

GitHub ofrece una API de revocación de credenciales que cualquiera puede llamar para revocar un token expuesto de los tipos admitidos (`ghp_`, `github_pat_`, `gho_`, `ghu_`, `ghr_`). Consulta la página de documentación de GitHub "Token expiration and revocation".

## Advertencias

- **Un token es una contraseña.** Nunca lo envíes por correo, lo publiques en un chat, lo pongas en un ticket ni lo subas en un commit. Si aparece en cualquier lugar que no sea tu administrador de contraseñas o tu almacén de credenciales, trátalo como expuesto.
- **Nunca pongas un token en la dirección de un remoto** (`https://user:TOKEN@host/...`). Git guarda la dirección completa en `.git/config` y la imprime con `git remote -v`. Ejemplo, con `<token>` en lugar del valor real:

  ```bash
  git remote add origin "https://jdoe:<token>@example.com/jdoe/myapp-development.git"

  git remote -v
  ```

  Salida de ejemplo:

  ```text
  origin	https://jdoe:<token>@example.com/jdoe/myapp-development.git (fetch)
  origin	https://jdoe:<token>@example.com/jdoe/myapp-development.git (push)
  ```

  Quítalo de la dirección:

  ```bash
  git remote set-url origin https://example.com/jdoe/myapp-development.git
  ```

- **Dejar de rastrear un archivo no lo elimina del historial.** En un repositorio de prueba, se hizo commit de un archivo llamado `.env` que contenía un token inventado, luego se quitó del rastreo con `git rm --cached` y se agregó a `.gitignore`. Una búsqueda en los archivos actuales no encontró nada, pero una búsqueda en el historial aún lo encontró:

  ```bash
  git log --oneline -S"ghp_" --all
  ```

  Salida de ejemplo:

  ```text
  af51a07 Stop tracking .env
  d7530d4 Add files
  ```

  Revoca primero el token. Reescribir el historial es una limpieza que no vuelve a hacer seguro el token antiguo, y no corrige las copias que otras personas ya descargaron.
- Agrega los archivos secretos a `.gitignore` **antes** del primer commit (consulta Git Track 03). Considera un paso de escaneo de secretos en tu flujo de trabajo para que los tokens se detecten antes de salir de tu computadora.
- Prefiere fine-grained sobre classic, una vigencia corta sobre una larga, y un token por propósito sobre un token para todo. Cuando un token queda expuesto, sabrás a qué podía acceder y eliminarás solo ese.
- Un token está vinculado a la persona que lo creó. Deja de funcionar si esa persona pierde el acceso al recurso, por lo que la automatización de un equipo no debe depender del token de una sola persona. Usa una GitHub App o una credencial administrada por la organización.
- Los administradores de contraseñas son buenos para almacenar tokens. Los mensajes de chat, las aplicaciones de notas y el historial del shell no lo son. Un comando escrito en una terminal, como `echo TOKEN | gh auth login --with-token`, puede terminar en el historial de tu shell: usa la redirección de entrada desde un archivo protegido o léelo desde un administrador de secretos.
- Los pasos y los límites de este artículo reflejan la documentación de GitHub en la fecha indicada arriba. GitHub cambia sus pantallas de configuración y sus políticas con el tiempo. Cuando una pantalla sea diferente, confía en la documentación vigente.
- Las cuentas de GitHub Enterprise Server y de Enterprise Managed Users pueden tener reglas distintas, como políticas de la organización sobre los tipos de token y su vigencia.

## Referencias

- GitHub documentation, "Managing your personal access tokens": https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens
- GitHub documentation, "About authentication to GitHub": https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-authentication-to-github
- GitHub documentation, "Caching your GitHub credentials in Git": https://docs.github.com/en/get-started/git-basics/caching-your-github-credentials-in-git
- GitHub documentation, "Token expiration and revocation": https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/token-expiration-and-revocation
- Git documentation, `git credential`: https://git-scm.com/docs/git-credential
- Git documentation, "Credential Storage": https://git-scm.com/book/en/v2/Git-Tools-Credential-Storage

[Return to main page]({{site.baseurl}}/)
