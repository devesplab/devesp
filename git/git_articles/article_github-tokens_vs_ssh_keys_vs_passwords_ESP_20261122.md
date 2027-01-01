---
layout: default
title: Configurar una identidad de Git
permalink: /configure-identit-git/
parent: Artículos De Git  
has_children: false
has_toc: false
nav_order: 7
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

## Credenciales de GitHub comparadas: contraseñas, tokens, claves SSH y passkeys

<!-- Sun 2026Nov22 14:59:11 PST  
Tags ......: github, git, authentication, credentials, personal-access-token, ssh, passkey, 2fa, security, comparison, decision-guide  
Aplica a : GitHub.com (GitHub Enterprise Server y Enterprise Managed Users pueden diferir). Las afirmaciones sobre la política de GitHub siguen la documentación de GitHub leída el 2026-11-22.   -->

Qué credencial usar para cada tarea y qué dice la guía actual de GitHub sobre cada una. Este artículo te ayuda a elegir. Las guías paso a paso son "Git Track 08: SSH Keys and Authentication" y "Creating a GitHub Personal Access Token (and Using It Safely)".

## Requisitos previos

- Una cuenta de GitHub.
- Conocimientos básicos de Git (clone, push, remotes). Consulta las partes 1 a 5 de la ruta de aprendizaje de Git.

## Contexto

"Autenticarse en GitHub" son en realidad varias preguntas distintas, y cada una tiene su propia respuesta:

1. **Iniciar sesión con un navegador** en github.com.
2. **Git por HTTPS** desde una terminal o un editor.
3. **Git por SSH** desde una terminal o un editor.
4. **La API, los scripts y la automatización**, sin una persona frente a la pantalla.

Las credenciales son:

- **Contraseña** (con autenticación de dos factores) o un **inicio de sesión social**.
- **Passkey**: un inicio de sesión sin contraseña que se guarda en un dispositivo o en un administrador de contraseñas.
- **Token de acceso personal** (PAT): una cadena generada que actúa como tú. Viene en versión fine-grained o classic.
- **Clave SSH**: un par de claves. El servidor guarda la mitad pública y tú guardas la mitad privada.
- **Credenciales de máquina**: el `GITHUB_TOKEN` integrado en GitHub Actions y los tokens emitidos a una **GitHub App**.

## Qué dice hoy la guía de GitHub

Estos puntos provienen de la documentación de GitHub leída en la fecha indicada arriba:

- **Las contraseñas para Git ya no existen.** La documentación indica que la autenticación basada en contraseña para Git se eliminó a favor de métodos más seguros. Una contraseña todavía te permite iniciar sesión en el sitio web, pero Git por HTTPS necesita un token, o un credential helper que obtenga uno por ti.
- **La autenticación de dos factores es obligatoria** para quienes contribuyen con código en GitHub.com. Esto pasó a ser un requisito durante un despliegue que comenzó en marzo de 2023. Una **passkey** cumple en un solo paso tanto el requisito de contraseña como el de dos factores.
- **Se prefieren los tokens fine-grained.** La documentación recomienda los tokens de acceso personal fine-grained sobre los classic siempre que sea posible, porque están limitados a un propietario, a repositorios seleccionados y a permisos específicos. Los tokens classic se mantienen para los casos que el tipo fine-grained aún no cubre.
- **Evita crear un token cuando algo más seguro sirva.** La documentación indica usar GitHub CLI o Git Credential Manager desde la línea de comandos, y el `GITHUB_TOKEN` integrado en los workflows, en lugar de crear un token de acceso personal.
- **Un token de acceso personal sirve para actuar como tú mismo.** Para acceder en nombre de una organización, o para integraciones de larga duración, GitHub indica usar una **GitHub App**.
- **Las credenciales sin usar se limpian.** GitHub elimina los tokens de acceso personal, y borra las claves SSH, que pasan un año sin usarse. Un token que se sube a un repositorio público o a un gist se revoca automáticamente.
- **Se admiten claves SSH respaldadas por hardware.** La documentación describe cómo proteger una clave SSH con una llave de seguridad de hardware o con una frase de contraseña.
- **Las organizaciones pueden definir políticas.** Pueden exigir aprobación para los tokens fine-grained, restringir los tokens classic y (en los planes Enterprise) exigir autorización de inicio de sesión único o usar certificados SSH.

## Cómo se comparan las credenciales

```text
┌────────────────────────────┬──────────────────────────┬──────────────────────┬─────────────────────────────┐
│ Propiedad                  │ Contraseña + 2FA         │ Passkey              │ Token fine-grained          │
╞════════════════════════════╪══════════════════════════╪══════════════════════╪═════════════════════════════╡
│ Se usa para                │ inicio de sesión web     │ inicio de sesión web │ Git por HTTPS, API          │
├────────────────────────────┼──────────────────────────┼──────────────────────┼─────────────────────────────┤
│ Funciona con Git por HTTPS │ no (eliminada)           │ no                   │ sí                          │
├────────────────────────────┼──────────────────────────┼──────────────────────┼─────────────────────────────┤
│ Control de alcance         │ ninguno                  │ ninguno              │ un propietario, repos       │
│                            │                          │                      │ elegidos, permisos          │
├────────────────────────────┼──────────────────────────┼──────────────────────┼─────────────────────────────┤
│ Caduca                     │ no (hasta que se cambie) │ no                   │ tú eliges (la política      │
│                            │                          │                      │ puede forzarlo)             │
├────────────────────────────┼──────────────────────────┼──────────────────────┼─────────────────────────────┤
│ Se elimina tras un año sin │ sin información          │ sin información      │ sí                          │
│ uso                        │                          │                      │                             │
├────────────────────────────┼──────────────────────────┼──────────────────────┼─────────────────────────────┤
│ La organización puede      │ SSO, política            │ SSO, política        │ aprobación, bloqueo         │
│ restringir                 │                          │                      │                             │
└────────────────────────────┴──────────────────────────┴──────────────────────┴─────────────────────────────┘

┌──────────────────────────────────┬───────────────────────────────────────┬─────────────────────────────────┐
│ Propiedad                        │ Token classic                         │ Clave SSH                       │
╞══════════════════════════════════╪═══════════════════════════════════════╪═════════════════════════════════╡
│ Se usa para                      │ Git por HTTPS, API                    │ Git por SSH, firma de commits   │
├──────────────────────────────────┼───────────────────────────────────────┼─────────────────────────────────┤
│ Funciona con Git por HTTPS       │ sí                                    │ no                              │
├──────────────────────────────────┼───────────────────────────────────────┼─────────────────────────────────┤
│ Control de alcance               │ scopes amplios, todos los repos a los │ ninguno: el acceso de tu cuenta │
│                                  │ que accedes                           │                                 │
├──────────────────────────────────┼───────────────────────────────────────┼─────────────────────────────────┤
│ Caduca                           │ tú eliges (define una)                │ no                              │
├──────────────────────────────────┼───────────────────────────────────────┼─────────────────────────────────┤
│ Se elimina tras un año sin uso   │ sí                                    │ sí                              │
├──────────────────────────────────┼───────────────────────────────────────┼─────────────────────────────────┤
│ La organización puede restringir │ bloqueo, restricción                  │ autorización SSO                │
└──────────────────────────────────┴───────────────────────────────────────┴─────────────────────────────────┘
```

Notas sobre la tabla:

- "Control de alcance" significa con qué precisión puedes limitar lo que la credencial puede hacer. Una clave SSH no tiene scopes: te autentica a **ti**, y luego se aplica el acceso de tu cuenta.
- Un token classic y una clave SSH llegan a todo lo que tu cuenta puede alcanzar. Un token fine-grained es la única credencial personal que puedes reducir a repositorios elegidos.
- Tanto los tokens como las claves SSH son secretos que pueden robarse de un disco o de un archivo filtrado. Su protección proviene de la caducidad (tokens), las frases de contraseña o las llaves de hardware (SSH) y el almacenamiento seguro (ambos).

## Cómo elegir

### Respuestas rápidas por situación

```text
┌─────────────────────────────────────────────────────┬──────────────────────────────────────────────────────┐
│ Situación                                           │ Credencial recomendada                               │
╞═════════════════════════════════════════════════════╪══════════════════════════════════════════════════════╡
│ Iniciar sesión en github.com                        │ passkey, o contraseña + 2FA                          │
├─────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤
│ Git diario en tu propia computadora                 │ clave SSH + frase de contraseña, o HTTPS mediante gh │
│                                                     │ / Git Credential Manager                             │
├─────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤
│ Un firewall bloquea SSH                             │ HTTPS mediante gh / Git Credential Manager           │
├─────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤
│ Workflow en GitHub Actions                          │ GITHUB_TOKEN integrado con permisos mínimos          │
├─────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤
│ Script en tu computadora, tus propios repos         │ token fine-grained, vencimiento corto                │
├─────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤
│ Integración para un equipo u organización           │ GitHub App                                           │
├─────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤
│ Escribir en repos públicos de los que no eres       │ clave SSH o gh / GCM; si se requiere un token:       │
│ miembro                                             │ classic                                              │
├─────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤
│ Colaborador externo en repos de la organización     │ clave SSH o gh / GCM; si se requiere un token:       │
│                                                     │ classic                                              │
├─────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤
│ Paquetes                                            │ token classic fuera de Actions; GITHUB_TOKEN dentro  │
│                                                     │ de Actions                                           │
├─────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤
│ Git por HTTPS con la contraseña de la cuenta        │ no se acepta: usa un token o gh / GCM                │
└─────────────────────────────────────────────────────┴──────────────────────────────────────────────────────┘
```

### Si no puedes decidir

Usa el orden siguiente. Detente en la primera línea que encaje:

1. Iniciar sesión en la web: **passkey**, o contraseña más autenticación de dos factores.
2. Git desde tu propia computadora: **clave SSH con frase de contraseña** (o una llave de hardware), **o** HTTPS mediante **GitHub CLI / Git Credential Manager**, que obtiene y almacena la credencial por ti. Elige la opción que tu red permita. No crees un token a mano para esto.
3. Un workflow que se ejecuta en GitHub Actions: **`GITHUB_TOKEN`** con los `permissions` mínimos.
4. Una herramienta o script que necesita la API para tus propios repositorios: **token fine-grained** con una fecha de caducidad y solo los repositorios y permisos que necesita.
5. Una integración que actúa en nombre de un equipo o de una organización, o que se ejecuta durante mucho tiempo: **GitHub App**.
6. Algo que los tokens fine-grained aún no pueden hacer, cuando ni SSH ni el inicio de sesión con `gh` / GCM lo cubren: **token classic** con los scopes más reducidos, una caducidad corta y un recordatorio en el calendario para retirarlo.

### ¿SSH o HTTPS para el Git de todos los días?

Ambos se aceptan. La documentación señala dos diferencias prácticas:

- HTTPS funciona desde todas las redes, incluso detrás de un firewall o un proxy.
- SSH funciona con todos los repositorios, aunque los firewalls y los proxies pueden bloquear las conexiones SSH.

Más allá de eso, elige según tu costumbre y tus herramientas:

- **SSH** no tiene un token que caduque o se filtre a un script, y la clave también puede firmar commits. Necesita una clave por computadora y un lugar donde guardar la frase de contraseña (un agente).
- **HTTPS con un credential helper o GitHub CLI** no necesita archivos de claves y funciona con el inicio de sesión en el navegador y la autenticación de dos factores. El credential helper guarda una credencial de OAuth o un token en el almacén del sistema.

Puedes usar ambos en una misma computadora, incluso para repositorios distintos. Consulta Git Track 08 para ver los alias que eligen una clave por host.

## Verificación

Comprueba qué estás usando realmente hoy:

```bash
git remote -v

git config --show-origin --get-all credential.helper

ssh-add -l

gh auth status
```

- `git remote -v`: una dirección que empieza con `https://` significa un token o un credential helper; una que empieza con `git@` significa una clave SSH. Una regla `insteadOf` (Git Track 08) puede reescribir un remote `https://` a SSH cuando Git se conecta, así que revisa también `git config --global --get-regexp '^url'`.
- `credential.helper`: muestra qué helper almacena las credenciales HTTPS y qué archivo lo activa.
- `ssh-add -l`: lista las claves SSH cargadas en tu agente.
- `gh auth status`: muestra si GitHub CLI tiene la sesión iniciada (antes de iniciar sesión imprime `You are not logged into any GitHub hosts. To log in, run: gh auth login`).

Luego revisa las credenciales de tu cuenta en GitHub. En **Settings**, revisa **SSH and GPG keys**, **Developer settings** (tokens de acceso personal y apps autorizadas) y el registro de seguridad. Elimina todo lo que no reconozcas o que ya no uses.

## Solución de problemas

### ¿Cuál de mis credenciales dejó de funcionar?

- Git por HTTPS falla después de un cambio de contraseña o con una contraseña almacenada antigua: una contraseña almacenada ya no funciona. Reemplázala con un token o usa el inicio de sesión en el navegador mediante GitHub CLI o Git Credential Manager.
- Un token dejó de funcionar: revisa su fecha de caducidad, si fue eliminado y si cambió una política de la organización.
- Una clave SSH dejó de funcionar: comprueba que la clave siga listada en tu cuenta (las claves sin usar se eliminan después de un año), que esté cargada en el agente y que sus permisos sean correctos (consulta Git Track 08).

### No puedo crear una clave SSH respaldada por hardware

Las claves de tipo `ed25519-sk` necesitan una compilación de OpenSSH con soporte para llaves de seguridad. En una prueba en macOS con el OpenSSH que viene con el sistema, crear una falló:

```bash
ssh-keygen -t ed25519-sk -f ./skdemo -N ""
```

Salida de ejemplo:

```text
Generating public/private ed25519-sk key pair.
You may need to touch your authenticator to authorize key generation.
No FIDO SecurityKeyProvider specified
```

Puede hacer falta un OpenSSH más reciente de un administrador de paquetes, o una llave de seguridad configurada a través de tu sistema operativo. Consulta la documentación de tu plataforma. Si no tienes una llave de hardware, una clave `ed25519` protegida con frase de contraseña es la alternativa estándar.

### Mi organización bloquea mi token

Las organizaciones pueden restringir los tokens classic y exigir aprobación para los tokens fine-grained. Un token classic bloqueado recibe una respuesta `403`. Usa un token fine-grained, una GitHub App o una clave SSH, o consulta a los propietarios de la organización.

## Advertencias

- Este artículo describe GitHub.com. Otros servicios de alojamiento de Git y GitHub Enterprise Server siguen sus propias reglas, y Enterprise Managed Users inicia sesión mediante el proveedor de identidad de la empresa.
- Las políticas cambian. Las afirmaciones sobre la política de GitHub reflejan la documentación en la fecha indicada al inicio. Antes de basar una decisión en una de ellas, consulta la página de documentación enlazada.
- "Más seguro" es relativo a una amenaza. Un token con una caducidad de 7 días almacenado en un keychain es difícil de usar indebidamente. Un token classic sin caducidad en un archivo de texto no lo es. El tipo de credencial importa menos que la forma en que se limita, se almacena y se retira.
- Una sola credencial comprometida no debería significar acceso total. Usa credenciales separadas por computadora y por propósito, mantén sus derechos reducidos y elimínalas cuando termine la necesidad.
- Nunca compartas una clave privada, un token o una contraseña. Si una queda expuesta, revócala o elimínala primero y luego investiga.
- Los administradores de contraseñas guardan la contraseña de tu cuenta, los códigos de recuperación y los tokens. Guarda bien los códigos de recuperación: sin ellos, perder tu segundo factor puede dejarte fuera de forma permanente.

## Referencias

- Documentación de GitHub, "About authentication to GitHub": https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-authentication-to-github
- Documentación de GitHub, "Managing your personal access tokens": https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens
- Documentación de GitHub, "About SSH": https://docs.github.com/en/authentication/connecting-to-github-with-ssh/about-ssh
- Documentación de GitHub, "Caching your GitHub credentials in Git": https://docs.github.com/en/get-started/git-basics/caching-your-github-credentials-in-git
- Documentación de GitHub, "Token expiration and revocation": https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/token-expiration-and-revocation
- Documentación de Git, `git credential`: https://git-scm.com/docs/git-credential

[Return to main page]({{site.baseurl}}/)
