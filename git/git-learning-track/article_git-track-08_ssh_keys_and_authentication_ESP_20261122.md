---
layout: default
title: P8 - Claves SSH y autenticación
permalink: /undo-merging-git/
parent: Ruta De Apredizaje Git
has_children: true
has_toc: false
nav_order: 8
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

## Git Track 08: Claves SSH y autenticación

<!-- Sun 2026Nov22 14:51:26 PST  
Tags ......: git, ssh, ssh-keygen, ssh-agent, authentication, credentials, https, personal-access-token, intermediate, learning-track, git-track  
Aplica a : Git 2.x, OpenSSH 8.x o posterior (ejemplos ejecutados con OpenSSH 10.3 en macOS); cualquier servicio de alojamiento de Git   -->

Cómo sabe un servidor de Git quién eres: crea un par de claves SSH, cárgalo en un agente, indica a Git qué clave usar con cada servidor y compara SSH con HTTPS y tokens. Esta es la parte 8, la última parte de la ruta de aprendizaje de Git.

## Requisitos previos

- Las partes 1 a 5 de esta ruta, especialmente la parte 5 (remotos).
- Una terminal con `ssh`, `ssh-keygen`, `ssh-agent` y `ssh-add` (incluidos con macOS, la mayoría de las distribuciones de Linux y Git for Windows).
- Una cuenta en un servicio de alojamiento de Git para probar el paso final. Los ejemplos usan `example.com` como host. Los servicios públicos como github.com funcionan de la misma manera.

Todo el material de claves que se muestra en este artículo se generó en un directorio desechable creado para el artículo. **Nunca publiques ni compartas una clave privada, un token o una contraseña.**

## Contexto

Hacer push a un remoto y obtener datos de él requiere demostrar quién eres. Hay dos métodos comunes:

```text
┌───────────────┬─────────────────────────────────────────────┬──────────────────────────────────────────────┐
│ Método        │ Cómo demuestras quién eres                  │ Útil para                                    │
╞═══════════════╪═════════════════════════════════════════════╪══════════════════════════════════════════════╡
│ Clave SSH     │ un par de claves; el servidor guarda tu     │ trabajo diario desde tus propias             │
│               │ clave pública                               │ computadoras                                 │
├───────────────┼─────────────────────────────────────────────┼──────────────────────────────────────────────┤
│ HTTPS + token │ un nombre de usuario y un token de acceso   │ redes que bloquean SSH, uso puntual rápido   │
│               │ personal                                    │                                              │
└───────────────┴─────────────────────────────────────────────┴──────────────────────────────────────────────┘
```

Las **claves SSH** vienen en pares:

- La **clave privada** permanece en tu computadora. Es un secreto. Cualquiera que la tenga puede actuar como tú.
- La **clave pública** es segura para compartir. La subes al servidor de Git, que la almacena asociada a tu cuenta.

Cuando te conectas, el servidor envía un desafío que solo la clave privada correspondiente puede responder. La clave privada nunca viaja por la red.

Estos archivos normalmente viven en `~/.ssh/`:

```text
┌─────────────────┬────────────────────────────────────────────────────────┬───────────────────────────────┐
│ Archivo         │ Qué es                                                 │ ¿Compartirlo?                 │
╞═════════════════╪════════════════════════════════════════════════════════╪═══════════════════════════════╡
│ id_ed25519      │ clave privada                                          │ nunca                         │
├─────────────────┼────────────────────────────────────────────────────────┼───────────────────────────────┤
│ id_ed25519.pub  │ clave pública                                          │ sí, súbela al servidor        │
├─────────────────┼────────────────────────────────────────────────────────┼───────────────────────────────┤
│ config          │ ajustes por host                                       │ es tuyo, rara vez se necesita │
├─────────────────┼────────────────────────────────────────────────────────┼───────────────────────────────┤
│ known_hosts     │ huellas de servidores en los que confiaste             │ no es necesario               │
├─────────────────┼────────────────────────────────────────────────────────┼───────────────────────────────┤
│ authorized_keys │ claves con permiso para iniciar sesión EN esta máquina │ solo en un servidor           │
└─────────────────┴────────────────────────────────────────────────────────┴───────────────────────────────┘
```

## Procedimiento

### 1. Busca claves existentes

```bash
ls ~/.ssh
```

Nombres como `id_ed25519` e `id_ed25519.pub` significan que ya tienes una clave. Puedes reutilizarla o crear una nueva para un propósito nuevo (por ejemplo, una clave de trabajo y una personal).

### 2. Crea un par de claves

Usa el tipo Ed25519. Es moderno, corto y rápido. El comentario de `-C` es solo una etiqueta. Una dirección de correo electrónico es una opción habitual.

```bash
mkdir -p ~/.ssh && chmod 700 ~/.ssh

ssh-keygen -t ed25519 -C "jdoe@example.com" -f ~/.ssh/id_ed25519_demo
```

La herramienta solicita una frase de contraseña (passphrase). **Establece una.** Cifra la clave privada en el disco, de modo que un archivo robado no basta para usarla. (La ejecución de ejemplo usó una passphrase vacía con `-N ""` por automatización. No hagas eso con claves reales.)

Salida de ejemplo:

```text
Generating public/private ed25519 key pair.
Your identification has been saved in /home/jdoe/.ssh/id_ed25519_demo
Your public key has been saved in /home/jdoe/.ssh/id_ed25519_demo.pub
The key fingerprint is:
SHA256:k6Dp1fVkS08cNepM0S6TvZTgpasZP8KyiQln6/ugavQ jdoe@example.com
The key's randomart image is:
+--[ED25519 256]--+
|             .oo.|
|             oo+.|
|      .   . =oX .|
|     o o o =+X = |
|    o . S   oo* .|
|   o .   . . . . |
|  . o. +  . =    |
|   . E= =..= o   |
|  .....*o+o . .  |
+----[SHA256]-----+
```

Revisa los archivos y sus permisos:

```bash
ls -l ~/.ssh
```

Salida de ejemplo:

```text
-rw-------  1 jdoe  staff  411 Nov 22 14:48 id_ed25519_demo
-rw-r--r--  1 jdoe  staff   98 Nov 22 14:48 id_ed25519_demo.pub
```

La clave privada solo la puedes leer tú (`-rw-------`). La clave pública termina en `.pub`.

Si necesitas compatibilidad con un sistema muy antiguo que no admite Ed25519, usa RSA con un tamaño grande: `ssh-keygen -t rsa -b 4096 -C "jdoe@example.com"`.

### 3. Observa la clave pública

Imprime la clave pública. Este es el texto que le entregas al servidor:

```bash
cat ~/.ssh/id_ed25519_demo.pub
```

Salida de ejemplo:

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIKupaNXclyp3qr2zMFvDy7pGYSoNxuQcsggeO+k6dwdL jdoe@example.com
```

Es una sola línea: tipo de clave, datos de la clave, comentario. Muestra la **huella digital** (fingerprint) corta de una clave con:

```bash
ssh-keygen -lf ~/.ssh/id_ed25519_demo.pub
```

Salida de ejemplo:

```text
256 SHA256:k6Dp1fVkS08cNepM0S6TvZTgpasZP8KyiQln6/ugavQ jdoe@example.com (ED25519)
```

Si pierdes el archivo `.pub`, puedes derivarlo de nuevo a partir de la clave privada:

```bash
ssh-keygen -y -f ~/.ssh/id_ed25519_demo
```

### 4. Agrega la clave pública a tu cuenta

Este paso ocurre en el servicio de alojamiento de Git, por lo que no se puede ejecutar solo desde la terminal. La ruta habitual en una interfaz web es **Settings, then SSH keys, then New SSH key**. Pega la línea completa que se imprimió en el paso 3 (nunca la clave privada), asígnale un título que nombre la computadora y guarda. La documentación del servicio muestra las pantallas actuales, por ejemplo https://docs.github.com/en/authentication.

### 5. Carga la clave en un agente

Escribir la passphrase en cada push es tedioso. Un **agente SSH** es un programa en segundo plano que mantiene tus claves desbloqueadas en memoria durante el tiempo de tu sesión de inicio de sesión.

```bash
eval "$(ssh-agent -s)"

ssh-add -l
```

Salida de ejemplo:

```text
Agent pid 49694
The agent has no identities.
```

Agrega tu clave (esto solicita la passphrase una vez):

```bash
ssh-add ~/.ssh/id_ed25519_demo

ssh-add -l
```

Salida de ejemplo:

```text
Identity added: /home/jdoe/.ssh/id_ed25519_demo (jdoe@example.com)
256 SHA256:k6Dp1fVkS08cNepM0S6TvZTgpasZP8KyiQln6/ugavQ jdoe@example.com (ED25519)
```

Para quitar todas las claves del agente:

```bash
ssh-add -D
```

Salida de ejemplo:

```text
All identities removed.
```

Muchos escritorios inician un agente por ti y algunos lo integran con el llavero del sistema operativo. Si `ssh-add -l` ya funciona en una terminal nueva, probablemente estás usando uno. Consulta la documentación de tu plataforma para saber cómo hacer que el agente recuerde las claves después de un reinicio.

### 6. Indica a SSH qué clave corresponde a cada servidor

El archivo `~/.ssh/config` almacena ajustes por host. Un **alias de Host** le da un nombre corto a un servidor e indica qué clave usar:

```text
Host github-work
    HostName example.com
    User git
    IdentityFile ~/.ssh/id_ed25519_demo
    IdentitiesOnly yes

Host *
    ServerAliveInterval 60
```

Protege el archivo y luego pregunta a SSH qué usaría para ese nombre, sin conectarte a ningún lugar:

```bash
chmod 600 ~/.ssh/config

ssh -G github-work | grep -E "^(hostname|user|identityfile|identitiesonly) "
```

Salida de ejemplo:

```text
user git
hostname example.com
identitiesonly yes
identityfile ~/.ssh/id_ed25519_demo
```

- `HostName` es el nombre real del servidor detrás del alias.
- `User git` es el nombre de cuenta que los servicios de alojamiento de Git usan para SSH. Tu propia identidad proviene de la clave, no de este nombre.
- `IdentitiesOnly yes` hace que SSH ofrezca solo la clave indicada en lugar de todas las claves del agente. Esto evita "too many authentication failures" cuando tienes varias claves.
- `Host *` se aplica a todos los hosts. Prevalecen los ajustes del primer bloque que coincida, así que coloca los hosts específicos por encima de `Host *`.

Compara con un host que no tiene un bloque propio, que recurre a los valores predeterminados:

```bash
ssh -G example.com | grep -E "^(hostname|user|identityfile) "
```

Salida de ejemplo:

```text
user jdoe
hostname example.com
identityfile ~/.ssh/id_rsa
identityfile ~/.ssh/id_ecdsa
identityfile ~/.ssh/id_ecdsa_sk
identityfile ~/.ssh/id_ed25519
identityfile ~/.ssh/id_ed25519_sk
```

Ten en cuenta que el `user` predeterminado es el nombre de tu cuenta local, no `git`. Por eso el alias anterior define `User git`.

### 7. Apunta un repositorio a la dirección SSH

Una dirección de remoto SSH tiene la forma `git@HOST:OWNER/REPO.git`. Usando el alias del paso 6:

```bash
git remote add origin git@github-work:jdoe/myapp-development.git

git remote -v
```

Salida de ejemplo:

```text
origin	git@github-work:jdoe/myapp-development.git (fetch)
origin	git@github-work:jdoe/myapp-development.git (push)
```

Para cambiar un remoto HTTPS existente a SSH, usa `git remote set-url` (consulta la parte 5).

### 8. Prueba la conexión

En un servidor real, una conexión de prueba imprime un saludo y se cierra. Para los servicios al estilo de GitHub, la forma es:

```bash
ssh -T git@github.com
```

La primera vez que te conectas a un servidor nuevo, SSH muestra la huella digital del servidor y pregunta si confías en él. Compárala con la huella publicada en la documentación del servicio antes de responder `yes`. Luego se guarda en `~/.ssh/known_hosts`. Un saludo exitoso se parece a `Hi <username>! You've successfully authenticated, but GitHub does not provide shell access.`, y la redacción exacta depende del servicio. Este paso necesita una cuenta real, por lo que no se ejecutó para este artículo.

### Opcional: elige una clave para un solo repositorio

En lugar de un alias, define el comando SSH para un único repositorio:

```bash
git config core.sshCommand "ssh -i ~/.ssh/id_ed25519_demo -o IdentitiesOnly=yes"

git config --local --get core.sshCommand
```

Salida de ejemplo:

```text
ssh -i ~/.ssh/id_ed25519_demo -o IdentitiesOnly=yes
```

Ahora Git usa este comando para cada operación de red en este repositorio. Esto combina bien con una identidad de Git por repositorio (el nombre y el correo del autor, definidos en la parte 2) cuando tienes una cuenta de trabajo y una personal.

Para un solo comando, usa la variable de entorno en su lugar:

```bash
GIT_SSH_COMMAND="ssh -i ~/.ssh/id_ed25519_demo -o IdentitiesOnly=yes" git fetch
```

### Opcional: usa HTTPS con un credential helper

Si prefieres HTTPS, Git solicita un nombre de usuario y un **token de acceso personal** (una contraseña generada con derechos limitados, creada en los ajustes del servicio). La mayoría de los servicios ya no aceptan contraseñas de cuenta para Git sobre HTTPS. Un **credential helper** recuerda el token para que lo escribas una sola vez.

```bash
git config --global credential.helper cache

git config --global --get credential.helper
```

Salida de ejemplo:

```text
cache
```

Es posible que tu sistema ya defina un helper por ti. Para ver qué helpers están activos y qué archivo define cada uno, ejecuta `git config --show-origin --get-all credential.helper`.

`cache` mantiene el secreto en memoria durante un tiempo corto (15 minutos de forma predeterminada). Otros helpers lo almacenan en el llavero del sistema operativo (como `osxkeychain` en macOS, `manager` en Windows y `libsecret` en muchos sistemas Linux). `store` lo escribe en **texto plano** en `~/.git-credentials`. Evita `store` en computadoras compartidas.

Puedes ver lo que hace el helper con el comando de bajo nivel (plumbing) `git credential`. El valor `<token>` de abajo es un marcador de posición, nunca un token real:

```bash
printf 'protocol=https\nhost=example.com\nusername=jdoe\npassword=<token>\n\n' | git credential approve

printf 'protocol=https\nhost=example.com\n\n' | git credential fill
```

Salida de ejemplo:

```text
protocol=https
host=example.com
username=jdoe
password=<token>
```

Olvida el secreto guardado, por ejemplo después de rotar un token:

```bash
printf 'protocol=https\nhost=example.com\nusername=jdoe\n\n' | git credential reject
```

Después de esto, `git credential fill` no encuentra nada y Git te vuelve a preguntar (o falla cuando las solicitudes interactivas están deshabilitadas):

```text
fatal: could not read Username for 'https://example.com': terminal prompts disabled
```

### Opcional: reescribe direcciones HTTPS a SSH

Si las instrucciones de un proyecto dan URL HTTPS pero tú usas SSH, deja que Git las reescriba:

```bash
git remote set-url origin https://example.com/jdoe/myapp-development.git

git config --global url."git@example.com:".insteadOf "https://example.com/"

git remote get-url origin
```

Salida de ejemplo:

```text
git@example.com:jdoe/myapp-development.git
```

El remoto almacenado sigue siendo la dirección HTTPS. Git aplica la reescritura cuando se conecta. Elimina la regla con `git config --global --unset-all url."git@example.com:".insteadOf`.

## Verificación

Recorre esta lista:

```bash
ls -l ~/.ssh

ssh-add -l

ssh -G github-work | grep -E "^(hostname|user|identityfile) "

git remote -v

git ls-remote origin
```

- Los archivos de clave privada tienen permisos `-rw-------`.
- `ssh-add -l` muestra tu clave.
- `ssh -G` muestra el alias resolviéndose al host real y a la clave correcta.
- `git remote -v` muestra una dirección con la forma que esperas.
- `git ls-remote origin` imprime hashes de commit y nombres de rama. Falla con un error cuando la autenticación es incorrecta.

Para ver exactamente lo que SSH está intentando, agrega salida detallada: `ssh -v git@github.com`. Busca las líneas sobre qué claves se ofrecen y cuál es aceptada.

## Solución de problemas

### WARNING: UNPROTECTED PRIVATE KEY FILE

Otro usuario podría leer la clave, por lo que SSH se niega a usarla:

```text
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
Permissions 0644 for '/home/jdoe/.ssh/id_ed25519_demo' are too open.
It is required that your private key files are NOT accessible by others.
This private key will be ignored.
```

Solución:

```bash
chmod 600 ~/.ssh/id_ed25519_demo

chmod 700 ~/.ssh
```

### Permission denied (publickey)

El servidor no aceptó ninguna de las claves que ofreciste. Revisa en este orden:

1. La clave pública está agregada a tu cuenta en el servidor y es la que corresponde a la clave privada (compara las huellas digitales con `ssh-keygen -lf`).
2. La clave está cargada: `ssh-add -l`.
3. Usaste el nombre de usuario correcto en la dirección (`git@...` para la mayoría de los servicios).
4. SSH eligió la clave correcta: ejecuta `ssh -v` y lee qué `IdentityFile` ofrece.

### Too many authentication failures

El agente ofrece muchas claves y el servidor se rinde antes de llegar a la correcta. Agrega `IdentitiesOnly yes` y una línea `IdentityFile` al bloque Host (paso 6).

### Host key verification failed / REMOTE HOST IDENTIFICATION HAS CHANGED

La clave del servidor no coincide con la guardada en `~/.ssh/known_hosts`. Esto puede ser una reconstrucción inofensiva del servidor o un ataque. Primero confirma con los administradores del servicio o con las huellas digitales publicadas. Si el cambio es legítimo, elimina la entrada antigua. Las entradas se buscan y se eliminan por nombre de host:

```bash
ssh-keygen -F example.com

ssh-keygen -R example.com
```

Salida de ejemplo:

```text
# Host example.com found: line 1
example.com ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAACAQDb6pK2RXkF...  (key shortened)
# Host example.com found: line 1
/home/jdoe/.ssh/known_hosts updated.
Original contents retained as /home/jdoe/.ssh/known_hosts.old
```

El primer bloque es la salida de `-F` (buscar) y el segundo es la salida de `-R` (eliminar). Se conserva una copia de respaldo como `known_hosts.old`.

### Git solicita un nombre de usuario y una contraseña en cada operación

Estás usando HTTPS y ningún credential helper está almacenando el token. Configura uno (consulta la sección opcional anterior) o cambia el remoto a SSH.

### La autenticación falló con la contraseña de mi cuenta

La mayoría de los servicios dejaron de aceptar contraseñas de cuenta para Git sobre HTTPS. Crea un token de acceso personal en los ajustes del servicio e ingrésalo donde Git pida la contraseña.

### El agente no tiene identidades después de un reinicio

Los agentes olvidan las claves cuando se detienen. Ejecuta `ssh-add` de nuevo o configura tu plataforma para cargar las claves al iniciar sesión.

## Advertencias

- **Nunca compartas, envíes por correo, pegues ni confirmes (commit) una clave privada o un token.** Si lo haces, trátalo como robado: elimina la clave pública de tu cuenta, borra el token en los ajustes del servicio y genera uno nuevo. Eliminarlo después del historial de Git no lo vuelve seguro otra vez.
- Nunca pongas un token dentro de una URL de remoto (`https://user:<token>@host/...`). Se guarda en texto plano en `.git/config` y aparece en la salida de los comandos.
- Una clave sin passphrase es una contraseña que nunca caduca. Usa una passphrase en cada clave que no sea para automatización.
- Usa una clave distinta por cada computadora. Cuando se pierde una laptop, eliminas una clave y nada más deja de funcionar.
- La automatización (servidores de compilación, trabajos programados) debe usar su propia clave o token dedicado con los derechos mínimos, nunca el tuyo personal. Muchos servicios llaman "deploy key" a una clave limitada a un repositorio.
- Rota las claves y los tokens según un calendario que coincida con las reglas de tu organización, y elimina los que ya no uses.
- `~/.ssh/known_hosts` es una función de seguridad. No deshabilites la verificación de la clave del host (`StrictHostKeyChecking no`) para hacer desaparecer un error.
- Los ejemplos no se ejecutaron contra un servicio de alojamiento real, por lo que los mensajes de saludo y las pantallas de ajustes pueden diferir de lo que ves. Sigue la documentación propia del servicio para esas partes.

## Siguiente en esta ruta

Este es el último artículo de la ruta de aprendizaje de Git. Buenas direcciones a partir de aquí:

- Practica toda la ruta de nuevo en un proyecto real con un compañero: clona, crea ramas, haz push, revisa y fusiona.
- Lee los capítulos del libro "Pro Git" sobre los componentes internos de Git y sobre los flujos de trabajo de colaboración.
- Explora las funciones de pull request (merge request) y de protección de ramas de tu servicio de alojamiento.

## Referencias

- Documentación de Git, `git credential`: https://git-scm.com/docs/git-credential
- Documentación de Git, "Credential Storage": https://git-scm.com/book/en/v2/Git-Tools-Credential-Storage
- Documentación de Git, `git config` (`core.sshCommand`, `url.<base>.insteadOf`): https://git-scm.com/docs/git-config
- Documentación de Git, "Git on the Server: Generating Your SSH Public Key": https://git-scm.com/book/en/v2/Git-on-the-Server-Generating-Your-SSH-Public-Key
- Páginas de manual de OpenSSH: https://www.openssh.com/manual.html
- Documentación de GitHub, "Authentication": https://docs.github.com/en/authentication

[Return to main page]({{site.baseurl}}/)
