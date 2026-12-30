---
layout: default
title: Provisión Postgresql
permalink: /provision-postgresql/
parent: Postgresql
has_children: false
has_toc: false
nav_order: 2

---

# Instalacion y Configuración de Postgresql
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

## Instalar PostgreSQL 17 en un contenedor Ubuntu 24.04

<!-- Sun 2026Nov22 16:45:38 PST  
Tags ......: postgresql, postgres, ubuntu, ubuntu-24.04, docker, container, install, apt, pgdg, pg_ctlcluster, beginner  
Aplica a   : PostgreSQL 17 del repositorio apt del proyecto PostgreSQL (PGDG), en un contenedor Docker basado en ubuntu:24.04 (los ejemplos se ejecutaron con PostgreSQL 17.12)   -->

Cómo instalar PostgreSQL 17 de la forma "clásica", con `apt`, dentro de un contenedor Ubuntu 24.04 básico: agrega el repositorio de paquetes del proyecto PostgreSQL, instala el servidor, inícialo (un contenedor no tiene `systemd`), crea un rol y una base de datos, y permite conexiones desde otros contenedores. El resultado se parece a una instalación de PostgreSQL en una máquina virtual o un servidor Ubuntu, que es justamente el objetivo de hacerlo de esta manera.

## Requisitos previos

- Docker instalado y en ejecución, con acceso a internet (el contenedor descarga paquetes).
- Uso básico del shell. No se necesitan conocimientos de PostgreSQL.
- Este artículo llama al contenedor `pgnode1`. Si ya tienes un contenedor con ese nombre (por ejemplo, de la ruta de aprendizaje de PostgreSQL), llama a este `pgnode2` y cambia el nombre en cada comando.
- El puerto `55433` del host está libre. (La ruta de aprendizaje usa `55432`.)

## Contexto

### Cuándo usar esto y cuándo no

Para el trabajo diario, ejecutar la **imagen oficial de PostgreSQL** (`docker run postgres:17`) es más simple y es como la mayoría de las personas usa PostgreSQL en contenedores. Instala PostgreSQL en Ubuntu por tu cuenta cuando quieras:

- practicar los pasos que seguirías en un servidor o una máquina virtual Ubuntu reales,
- probar una instalación o un script de automatización (por ejemplo, Ansible) sin una máquina,
- ver dónde coloca los archivos una instalación basada en paquetes.

### Por qué hay que agregar un repositorio

Ubuntu 24.04 incluye PostgreSQL en sus propios repositorios, pero **la versión es la 16** (lo verás en el paso 3). PostgreSQL 17 viene del repositorio **PGDG**, administrado por el proyecto PostgreSQL (el "PostgreSQL Global Development Group"). Agregarlo requiere un solo comando.

```text
┌───────────────────────────────────────────────────────┐
│ contenedor ubuntu:24.04                               │
│ Ubuntu básico, sin PostgreSQL, sin systemd            │
└───────────────────────────────────────────────────────┘
                            │ (1) agrega el repositorio
                            ▼
┌───────────────────────────────────────────────────────┐
│ repositorio apt de PGDG                               │
│ los paquetes propios del proyecto PostgreSQL          │
│ (Ubuntu 24.04 solo ofrece la 16)                      │
└───────────────────────────────────────────────────────┘
                            │ (2) apt-get install postgresql-17
                            ▼
┌───────────────────────────────────────────────────────┐
│ paquete postgresql-17                                 │
│ instala los programas y crea el cluster 17/main       │
└───────────────────────────────────────────────────────┘
                            │ (3) inicia el cluster
                            ▼
┌───────────────────────────────────────────────────────┐
│ servidor en ejecución                                 │
│ iniciado a mano con pg_ctlcluster                     │
└───────────────────────────────────────────────────────┘
```

### Lo que cambia dentro de un contenedor

- **No hay `systemd`.** En una máquina Ubuntu normal, instalar el paquete también inicia el servidor y lo vuelve a iniciar en cada arranque. En un contenedor nada de esto ocurre, así que tú inicias el servidor, y de nuevo después de cada reinicio del contenedor (paso 10).
- Eres `root` en el contenedor, y el servidor **no** debe ejecutarse como root. El paquete crea un usuario del sistema operativo `postgres` que es dueño del servidor y de sus archivos.
- El sistema de archivos del contenedor existe solo mientras exista el contenedor. Eliminar el contenedor elimina los datos (consulta Advertencias).

### Dónde queda cada cosa

Los paquetes de Debian y Ubuntu usan su propia estructura, distinta de la imagen oficial y de una compilación desde el código fuente. La palabra **cluster** significa una instancia de servidor PostgreSQL con sus datos: el primero se llama `main` y se identifica por la versión y el nombre, `17/main`.

```text
┌─────────────────────────────────────────────┬────────────────────────────────────────────────────────────────────────────┐
│ Qué                                         │ Dónde en el contenedor                                                     │
╞═════════════════════════════════════════════╪════════════════════════════════════════════════════════════════════════════╡
│ programas (psql, createdb, pg_dump...)      │ /usr/lib/postgresql/17/bin  (psql y algunos más también están en /usr/bin) │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ archivos de configuración                   │ /etc/postgresql/17/main/                                                   │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ archivos de datos (el cluster)              │ /var/lib/postgresql/17/main/                                               │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ registro del servidor                       │ /var/log/postgresql/postgresql-17-main.log                                 │
├─────────────────────────────────────────────┼────────────────────────────────────────────────────────────────────────────┤
│ usuario del sistema operativo dueño de todo │ postgres                                                                   │
└─────────────────────────────────────────────┴────────────────────────────────────────────────────────────────────────────┘
```

El paquete también incluye pequeños comandos auxiliares que conocen esta estructura: `pg_lsclusters` lista los clusters y `pg_ctlcluster` inicia y detiene uno.

## Procedimiento

### 1. Inicia un contenedor Ubuntu 24.04

```bash
docker run -d --name pgnode1 --label track=postgres \
  -p 127.0.0.1:55433:5432 \
  ubuntu:24.04 sleep infinity
```

- `-d`: se ejecuta en segundo plano.
- `--label track=postgres`: una etiqueta, para que puedas encontrar y limpiar lo que creas (`docker ps --filter label=track=postgres`).
- `-p 127.0.0.1:55433:5432`: publica el puerto 5432 del contenedor (el puerto de PostgreSQL) en el puerto 55433 de tu computadora, **solo en la dirección local**.
- `sleep infinity`: la imagen de Ubuntu no tiene nada que ejecutar, así que esto mantiene vivo el contenedor mientras trabajas en él.

> NOTA: La etiqueta «track» es una clave personalizada que elegimos. Docker no le asigna ningún significado especial. En este caso, `track=postgres` son metadatos: `track` es la clave y `postgres` es su valor. Las herramientas o los scripts pueden usarla para identificar o filtrar ese contenedor.

Docker imprime el ID del nuevo contenedor (la primera ejecución también descarga la imagen, lo que imprime más líneas):

```text
b4f86a4e24e54a66c6efdc0ca0b1cc9e58715da8dc85168422b7f8faa9c8b322
```

Revisa el sistema:

```bash
docker exec pgnode1 bash -c "grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release"

docker exec pgnode1 bash -c "whoami; uname -m"
```

Salida de ejemplo:

```text
PRETTY_NAME="Ubuntu 24.04.5 LTS"
VERSION_ID="24.04"
```

```text
root
aarch64
```

Eres `root`. La segunda línea es el tipo de procesador: aquí `aarch64` (ARM), `x86_64` en la mayoría de las PC. Todo lo que sigue funciona igual en ambos, y `apt` elige los paquetes correctos. Todavía no hay nada de PostgreSQL instalado:

```bash
docker exec pgnode1 bash -c "command -v psql || echo 'psql: not installed'"
```

Salida de ejemplo:

```text
psql: not installed
```

Todos los comandos siguientes usan `docker exec pgnode1 ...`. Si lo prefieres, abre un shell dentro del contenedor con `docker exec -it pgnode1 bash` y ejecuta allí los comandos sin el prefijo.

### 2. Actualiza la lista de paquetes

Una imagen nueva de Ubuntu tiene la lista de paquetes vacía:

```bash
docker exec pgnode1 apt-get update
```

El comando imprime una línea por cada repositorio que lee. Ejemplo de las últimas líneas:

```text
Get:19 http://ports.ubuntu.com/ubuntu-ports noble-security/multiverse arm64 Packages [105 kB]
Fetched 36.3 MB in 15s (2424 kB/s)
Reading package lists...
```

(Los nombres de los espejos y los tamaños varían según el tipo de procesador y el día.)

### 3. Mira qué ofrece Ubuntu y qué no

```bash
docker exec pgnode1 bash -c "apt-cache policy postgresql | head -4"
```

Salida de ejemplo:

```text
postgresql:
  Installed: (none)
  Candidate: 16+257build1.1
  Version table:
```

El paquete `postgresql` propio de Ubuntu es la versión **16**. Pedir el paquete de la versión 17 falla, porque Ubuntu no lo tiene:

```bash
docker exec -e DEBIAN_FRONTEND=noninteractive pgnode1 apt-get install -y postgresql-17
```

Salida de ejemplo:

```text
Reading package lists...
Building dependency tree...
Reading state information...
E: Unable to locate package postgresql-17
```

`E: Unable to locate package postgresql-17` es lo que ves cuando el repositorio PGDG aún no está configurado. El paso 4 lo soluciona.

(`DEBIAN_FRONTEND=noninteractive` le indica a `apt` que no haga preguntas. Dentro de `docker exec` sin terminal, una pregunta dejaría el comando colgado. Se usa con todos los comandos de instalación de este artículo.)

### 4. Agrega el repositorio de PostgreSQL (PGDG)

Instala el paquete auxiliar `postgresql-common`. Contiene un script que configura el repositorio por ti:

```bash
docker exec -e DEBIAN_FRONTEND=noninteractive pgnode1 apt-get install -y postgresql-common
```

Salida de ejemplo (las últimas líneas de una lista larga):

```text
Setting up python3-dbus (1.3.2-5build3) ...
Setting up networkd-dispatcher (2.2.4-1) ...
Created symlink /etc/systemd/system/multi-user.target.wants/networkd-dispatcher.service → /usr/lib/systemd/system/networkd-dispatcher.service.

Processing triggers for libc-bin (2.39-0ubuntu8.9) ...
```

Ejecuta el script. `-y` significa "no pidas confirmación":

```bash
docker exec pgnode1 /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh -y
```

Salida de ejemplo:

```text
This script will enable the PostgreSQL APT repository on apt.postgresql.org on
your system. The distribution codename used will be noble-pgdg.

Using keyring /usr/share/postgresql-common/pgdg/apt.postgresql.org.gpg
Writing /etc/apt/sources.list.d/pgdg.sources ...

Running apt-get update ...
Get:1 https://apt.postgresql.org/pub/repos/apt noble-pgdg InRelease [189 kB]
Hit:2 http://ports.ubuntu.com/ubuntu-ports noble InRelease
Get:3 https://apt.postgresql.org/pub/repos/apt noble-pgdg/main arm64 Packages [1484 kB]
Hit:4 http://ports.ubuntu.com/ubuntu-ports noble-updates InRelease
Hit:5 http://ports.ubuntu.com/ubuntu-ports noble-backports InRelease
Hit:6 http://ports.ubuntu.com/ubuntu-ports noble-security InRelease
Fetched 1673 kB in 1s (1624 kB/s)
Reading package lists...

You can now start installing packages from apt.postgresql.org.

Have a look at https://wiki.postgresql.org/wiki/Apt for more information;
most notably the FAQ at https://wiki.postgresql.org/wiki/Apt/FAQ
```

El script hizo tres cosas: eligió el repositorio para tu versión de Ubuntu (`noble` es el nombre en clave de la 24.04), escribió un archivo de fuentes y ejecutó `apt-get update`. Mira el archivo:

```bash
docker exec pgnode1 bash -c "ls /etc/apt/sources.list.d/; echo ---; cat /etc/apt/sources.list.d/pgdg.sources"
```

Salida de ejemplo:

```text
pgdg.sources
ubuntu.sources
---
Types: deb
URIs: https://apt.postgresql.org/pub/repos/apt
Suites: noble-pgdg
Components: main
Signed-By: /usr/share/postgresql-common/pgdg/apt.postgresql.org.gpg
```

`Signed-By` indica la clave que `apt` usa para comprobar que los paquetes realmente vienen del proyecto PostgreSQL. Ahora el paquete de la versión 17 es visible:

```bash
docker exec pgnode1 bash -c "apt-cache policy postgresql-17 | head -4"
```

Salida de ejemplo:

```text
postgresql-17:
  Installed: (none)
  Candidate: 17.12-1.pgdg24.04+1
  Version table:
```

El candidato es `17.12-1.pgdg24.04+1`: PostgreSQL 17.12 para Ubuntu 24.04, de PGDG.

**Hacer lo mismo a mano** (no se ejecutó aquí; es el método descrito en la página de apt del proyecto PostgreSQL, para cuando no quieras ejecutar el script):

```bash
apt-get install -y curl ca-certificates

install -d /usr/share/postgresql-common/pgdg

curl -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc --fail \
  https://www.postgresql.org/media/keys/ACCC4CF8.asc

. /etc/os-release

echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt $VERSION_CODENAME-pgdg main" > /etc/apt/sources.list.d/pgdg.list

apt-get update
```

### 5. Instala PostgreSQL 17

```bash
docker exec -e DEBIAN_FRONTEND=noninteractive pgnode1 apt-get install -y postgresql-17
```

Esto tarda un minuto. Ejemplo de las últimas líneas (el cluster lo crea el paquete al final):

```text
The files belonging to this database system will be owned by user "postgres".
This user must also own the server process.

The database cluster will be initialized with locale "C.UTF-8".
The default database encoding has accordingly been set to "UTF8".
The default text search configuration will be set to "english".

Data page checksums are disabled.

fixing permissions on existing directory /var/lib/postgresql/17/main ... ok
creating subdirectories ... ok
selecting dynamic shared memory implementation ... posix
selecting default "max_connections" ... 100
selecting default "shared_buffers" ... 128MB
selecting default time zone ... Etc/UTC
creating configuration files ... ok
running bootstrap script ... ok
performing post-bootstrap initialization ... ok
syncing data to disk ... ok
invoke-rc.d: could not determine current runlevel
invoke-rc.d: policy-rc.d denied execution of start.
Processing triggers for postgresql-common (257build1.1) ...
Building PostgreSQL dictionaries from installed myspell/hunspell packages...
Removing obsolete dictionary files:
Processing triggers for libc-bin (2.39-0ubuntu8.12) ...
```

Dos cosas que leer en esa salida:

- El paquete ejecutó `initdb` y creó el **cluster** `17/main`: "fixing permissions on existing directory /var/lib/postgresql/17/main ... ok" y el resto.
- `invoke-rc.d: policy-rc.d denied execution of start.` En Ubuntu, las imágenes de contenedor impiden que los paquetes inicien servicios. El servidor queda **instalado pero no iniciado**. Esto es lo esperado.

Lista los clusters:

```bash
docker exec pgnode1 pg_lsclusters
```

Salida de ejemplo:

```text
Ver Cluster Port Status Owner    Data directory              Log file
17  main    5432 down   postgres /var/lib/postgresql/17/main /var/log/postgresql/postgresql-17-main.log
```

La columna Status dice `down`. Intentar conectarse ahora falla:

```bash
docker exec pgnode1 runuser -u postgres -- psql -c "SELECT 1"
```

Salida de ejemplo:

```text
psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5432" failed: No such file or directory
 Is the server running locally and accepting connections on that socket?
```

(`runuser -u postgres --` ejecuta el comando como el usuario del sistema operativo `postgres`. El paso 7 explica por qué.)

### 6. Inicia el servidor

```bash
docker exec pgnode1 pg_ctlcluster 17 main start

docker exec pgnode1 pg_lsclusters
```

El primer comando no imprime nada. Salida de ejemplo del segundo:

```text
Ver Cluster Port Status Owner    Data directory              Log file
17  main    5432 online postgres /var/lib/postgresql/17/main /var/log/postgresql/postgresql-17-main.log
```

El estado ahora es `online`. Los programas del contenedor ya ven la versión:

```bash
docker exec pgnode1 bash -c "which psql pg_ctlcluster; psql --version"
```

Salida de ejemplo:

```text
/usr/bin/psql
/usr/bin/pg_ctlcluster
psql (PostgreSQL) 17.12 (Ubuntu 17.12-1.pgdg24.04+1)
```

Mira los archivos que creó el paquete:

```bash
docker exec pgnode1 bash -c "ls /etc/postgresql/17/main; echo ---; ls /var/lib/postgresql/17/main | head -8"
```

Salida de ejemplo:

```text
conf.d
environment
pg_ctl.conf
pg_hba.conf
pg_ident.conf
postgresql.conf
start.conf
---
PG_VERSION
base
global
pg_commit_ts
pg_dynshmem
pg_logical
pg_multixact
pg_notify
---
clusterdb
createdb
createuser
dropdb
dropuser
initdb
oid2name
pg_amcheck
pg_archivecleanup
pg_basebackup
pg_checksums
pg_combinebackup
```

(En la primera lista, `postgresql.conf` y `pg_hba.conf` son los dos archivos que más editarás. El directorio `conf.d` es donde puedes agregar tus propios archivos de configuración, lo cual es más limpio que editar `postgresql.conf` directamente. La segunda lista es el directorio de datos; no se edita nada allí.)

### 7. Conéctate y entiende la autenticación "peer"

Conéctate como el superusuario de la base de datos, que también se llama `postgres`:

```bash
docker exec pgnode1 runuser -u postgres -- psql -c "SELECT version();"
```

Salida de ejemplo:

```text
                                                                   version                                                                   
---------------------------------------------------------------------------------------------------------------------------------------------
 PostgreSQL 17.12 (Ubuntu 17.12-1.pgdg24.04+1) on aarch64-unknown-linux-gnu, compiled by gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, 64-bit
(1 row)
```

PostgreSQL 17.12, compilado para Ubuntu. Ahora prueba lo mismo como `root`, sin `runuser`:

```bash
docker exec pgnode1 psql -c "SELECT 1"
```

Salida de ejemplo:

```text
psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5432" failed: FATAL:  role "root" does not exist
```

Falla por las dos primeras reglas del `pg_hba.conf` predeterminado, el archivo que decide quién puede conectarse y cómo:

```bash
docker exec pgnode1 bash -c "grep -v -E '^\s*(#|$)' /etc/postgresql/17/main/pg_hba.conf"
```

Salida de ejemplo:

```text
local   all             postgres                                peer
local   all             all                                     peer
host    all             all             127.0.0.1/32            scram-sha-256
host    all             all             ::1/128                 scram-sha-256
local   replication     all                                     peer
host    replication     all             127.0.0.1/32            scram-sha-256
host    replication     all             ::1/128                 scram-sha-256
```

- `local ... peer`: para las conexiones a través del socket local, PostgreSQL toma el **nombre de usuario del sistema operativo** y exige un rol de base de datos con el **mismo nombre**. El usuario del sistema operativo `postgres` puede conectarse como el rol `postgres`. `root` no tiene un rol llamado `root`, de ahí `role "root" does not exist`.
- `host ... 127.0.0.1/32 scram-sha-256`: para las conexiones de red, incluso a `127.0.0.1`, se exige una **contraseña**.
- Todavía nada permite otras direcciones.

Este es un valor predeterminado más seguro que el de la imagen oficial, que confía en las conexiones locales. La parte 6 de la ruta de aprendizaje de PostgreSQL explica las reglas en detalle.

### 8. Crea un rol y una base de datos

Como superusuario, crea un rol con permiso de inicio de sesión y contraseña, y una base de datos de la que sea dueño. (`ChangeMe` es un marcador de posición. Elige una contraseña real para cualquier cosa que importe.)

```bash
docker exec pgnode1 runuser -u postgres -- psql -c "CREATE ROLE jane LOGIN PASSWORD 'ChangeMe';"

docker exec pgnode1 runuser -u postgres -- createdb -O jane demo
```

Salida de ejemplo (`createdb` no imprime nada):

```text
CREATE ROLE
```

```bash
docker exec pgnode1 runuser -u postgres -- psql -c "\l demo"
```

Salida de ejemplo:

```text
                                           List of databases
 Name | Owner | Encoding | Locale Provider | Collate |  Ctype  | Locale | ICU Rules | Access privileges 
------+-------+----------+-----------------+---------+---------+--------+-----------+-------------------
 demo | jane  | UTF8     | libc            | C.UTF-8 | C.UTF-8 |        |           | 
(1 row)
```

La base de datos `demo` existe y `jane` es su dueña. Conéctate como `jane` a través de la dirección de red del propio contenedor, con su contraseña, que es como lo haría una aplicación:

```bash
docker exec -e PGPASSWORD=ChangeMe pgnode1 psql -h 127.0.0.1 -U jane -d demo \
  -c "SELECT current_user, inet_server_port() AS port;"
```

Salida de ejemplo:

```text
 current_user | port 
--------------+------
 jane         | 5432
(1 row)
```

### 9. Permite que se conecten otros contenedores

Por ahora el servidor escucha solo en `localhost`, así que se puede acceder a él desde dentro del contenedor y desde ningún otro lugar:

```bash
docker exec pgnode1 runuser -u postgres -- psql -c "SELECT name, setting FROM pg_settings WHERE name IN ('listen_addresses','port','data_directory','config_file','hba_file') ORDER BY name;"
```

Salida de ejemplo:

```text
       name       |                 setting                 
------------------+-----------------------------------------
 config_file      | /etc/postgresql/17/main/postgresql.conf
 data_directory   | /var/lib/postgresql/17/main
 hba_file         | /etc/postgresql/17/main/pg_hba.conf
 listen_addresses | localhost
 port             | 5432
(5 rows)
```

Para comprobarlo, busca la dirección del contenedor en la red predeterminada de Docker y conéctate desde un segundo contenedor de corta vida que tenga un cliente `psql` (la imagen oficial tiene uno):

{% raw %}
```bash
docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' pgnode1
```
{% endraw %}

{: .note }
NOTA: obtendras una direccion de network diferente en tu contenedor. Toma note de ella para los comandos que siguen.

Salida de ejemplo (tu dirección será distinta; los ejemplos usan `192.0.2.20` como sustituto):

```text
192.0.2.20
```

Esa es la dirección IP de red de nuestro contenedor de base de datos, que está en ejecución actualmente.

A continuación, iniciaremos un contenedor temporal usando the image de docker `postgres:17` e intentaremos conectarnos desde él a nuestra base de datos de demostración, alojada en el contenedor de base de datos. La conexión fallará.

```bash
docker run --rm -e PGPASSWORD=ChangeMe postgres:17 \
  psql -w -h 192.0.2.20 -U jane -d demo -c "SELECT 1"
```

Salida de ejemplo:

```text
psql: error: connection to server at "192.0.2.20", port 5432 failed: Connection refused
 Is the server running on that host and accepting TCP/IP connections?
```

`Connection refused`: nada escucha en esa dirección. Se necesitan dos cambios. Primero, haz que el servidor escuche en todas las direcciones del contenedor. Coloca la configuración en un archivo dentro de `conf.d`:

```bash
docker exec pgnode1 bash -c "printf '%s\n' \"listen_addresses = '*'\" > /etc/postgresql/17/main/conf.d/listen.conf"

docker exec pgnode1 cat /etc/postgresql/17/main/conf.d/listen.conf
```

Salida de ejemplo del segundo comando:

```text
listen_addresses = '*'
```

Segundo, agrega una regla a `pg_hba.conf` que permita al rol `jane` conectarse a la base de datos `demo` desde otras direcciones, con una contraseña. Las reglas se leen de arriba hacia abajo y gana la primera que coincide, así que aquí basta con una línea al final:

```bash
docker exec pgnode1 bash -c "printf '%s\n' 'host    demo    jane    0.0.0.0/0    scram-sha-256' >> /etc/postgresql/17/main/pg_hba.conf"

docker exec pgnode1 tail -3 /etc/postgresql/17/main/pg_hba.conf
```

Salida de ejemplo del segundo comando:

```text
host    replication     all             127.0.0.1/32            scram-sha-256
host    replication     all             ::1/128                 scram-sha-256
host    demo    jane    0.0.0.0/0    scram-sha-256
```

`0.0.0.0/0` significa "desde cualquier dirección". Eso es aceptable dentro de una red privada de Docker para un contenedor desechable. En un servidor real, usa el rango más estrecho que funcione. Un cambio de `listen_addresses` requiere un **reinicio**, no solo una recarga:

```bash
docker exec pgnode1 pg_ctlcluster 17 main restart
```

El comando no imprime nada. Ahora conéctate de nuevo desde el segundo contenedor, con la contraseña correcta, con una contraseña incorrecta y a una base de datos que la regla no cubre:

```bash
docker run --rm -e PGPASSWORD=ChangeMe postgres:17 \
  psql -h 192.0.2.20 -U jane -d demo -c "SELECT current_user, inet_server_addr() AS server_ip;"
```

Salida de ejemplo:

```text
 current_user | server_ip  
--------------+------------
 jane         | 192.0.2.20
(1 row)
```

Ahora, tratemos pasando una contraseña EQUIVOCADA (wrong) para probar que la autenticacion trabja. Esto deberia fallar.

```bash
docker run --rm -e PGPASSWORD=wrong postgres:17 \
  psql -h 192.0.2.20 -U jane -d demo -c "SELECT 1"
```

Salida de ejemplo:

```text
psql: error: connection to server at "192.0.2.20", port 5432 failed: FATAL:  password authentication failed for user "jane"
connection to server at "192.0.2.20", port 5432 failed: FATAL:  password authentication failed for user "jane"
```

Hemos concedido acceso a la base de datos de demostración y hemos verificado que podemos conectarnos a ella. Ahora intentemos conectarnos a la base de datos predeterminada `postgres`, a la que el usuario no tiene permiso explícito para conectarse. Debería fallar.

```bash
docker run --rm -e PGPASSWORD=ChangeMe postgres:17 \
  psql -h 192.0.2.20 -U jane -d postgres -c "SELECT 1"
```

Salida de ejemplo:

```text
psql: error: connection to server at "192.0.2.20", port 5432 failed: FATAL:  no pg_hba.conf entry for host "192.0.2.20", user "jane", database "postgres", SSL encryption
connection to server at "192.0.2.20", port 5432 failed: FATAL:  no pg_hba.conf entry for host "192.0.2.20", user "jane", database "postgres", no encryption
```

La contraseña correcta funciona. La incorrecta es rechazada. El tercer error, `no pg_hba.conf entry`, muestra que la regla es estrecha: cubre solo el rol `jane` y solo la base de datos `demo`. (El mensaje aparece dos veces, una por un intento de conexión cifrada y otra por uno sin cifrar: `psql` prueba primero con cifrado y luego recurre a la conexión sin cifrar.)

El puerto publicado es un asunto aparte. Permite que los programas **de tu computadora** se conecten a través de `127.0.0.1:55433`:

```bash
docker port pgnode1
```

Salida de ejemplo:

```text
5432/tcp -> 127.0.0.1:55433
```

Si tienes un cliente `psql` en tu computadora, `psql -h 127.0.0.1 -p 55433 -U jane -d demo` llega al servidor. (Ese comando no se ejecutó aquí, porque el cliente de prueba es un contenedor.)

### 10. Reiniciar el contenedor: el servidor no vuelve por sí solo

Esta es la principal sorpresa del enfoque de "instalarlo tú mismo". Reinicia el contenedor y mira el cluster:

```bash
docker restart pgnode1

docker exec pgnode1 pg_lsclusters
```

Salida de ejemplo del primer comando (el nombre del contenedor) y del segundo:

```text
pgnode1
```

```text
Ver Cluster Port Status Owner    Data directory              Log file
17  main    5432 down   postgres /var/lib/postgresql/17/main /var/log/postgresql/postgresql-17-main.log
```

El cluster está `down`: el contenedor volvió a iniciarse con `sleep infinity` y nada inició PostgreSQL. Inícialo de nuevo:

```bash
docker exec pgnode1 pg_ctlcluster 17 main start

docker exec pgnode1 pg_lsclusters
```

Salida de ejemplo (la primera línea viene del primer comando, la tabla del segundo):

```text
Removed stale pid file.
```

```text
Ver Cluster Port Status Owner    Data directory              Log file
17  main    5432 online postgres /var/lib/postgresql/17/main /var/log/postgresql/postgresql-17-main.log
```

`Removed stale pid file.` aparece porque el servidor se detuvo de forma abrupta, así que dejó un archivo que dice "estoy en ejecución". PostgreSQL lo eliminó y se inició. El registro muestra que los datos estaban bien:

```bash
docker exec pgnode1 tail -4 /var/log/postgresql/postgresql-17-main.log
```

Salida de ejemplo:

```text
2026-11-23 00:44:14.447 UTC [26] LOG:  redo is not required
2026-11-23 00:44:14.449 UTC [24] LOG:  checkpoint starting: end-of-recovery immediate wait
2026-11-23 00:44:14.452 UTC [24] LOG:  checkpoint complete: wrote 3 buffers (0.0%); 0 WAL file(s) added, 0 removed, 0 recycled; write=0.001 s, sync=0.001 s, total=0.005 s; sync files=2, longest=0.001 s, average=0.001 s; distance=0 kB, estimate=0 kB; lsn=0/193A278, redo lsn=0/193A278
2026-11-23 00:44:14.454 UTC [23] LOG:  database system is ready to accept connections
```

`redo is not required` significa que PostgreSQL no tenía nada que reparar. Los datos sobrevivieron al reinicio, porque el sistema de archivos del contenedor sobrevive a un reinicio:

```bash
docker exec pgnode1 runuser -u postgres -- psql -d demo -tAc "SELECT current_database() || ' still exists, owner ' || pg_get_userbyid(datdba) FROM pg_database WHERE datname='demo'"
```

Salida de ejemplo:

```text
demo still exists, owner jane
```

El comando ejecuta una consulta de solo lectura dentro de un contenedor Docker en ejecución e indica si existe la base de datos de PostgreSQL `demo` y quién es su propietario.

Parte por parte:

- `docker exec pgnode1 ...` ejecuta un comando dentro del contenedor que ya está en ejecución y se llama `pgnode1`.
- `runuser -u postgres -- ...` ejecuta el siguiente comando como el usuario del sistema operativo `postgres`. `--` separa las opciones de `runuser` del comando que se ejecutará.
- `psql -d demo` inicia el cliente de línea de comandos de PostgreSQL y se conecta a la base de datos `demo`.
- `-t` oculta el formato adicional de la tabla, como los encabezados de columna y los mensajes con el número de filas.
- `-A` muestra los resultados en un formato simple, sin alinear las columnas.
- `-c "..."` le indica a `psql` que ejecute la sentencia SQL que está entre comillas.

La sentencia SQL consulta `pg_database`, el catálogo de PostgreSQL que contiene la lista de bases de datos. Si encuentra una fila llamada `demo`, combina el nombre de la base de datos con el nombre de su propietario. Por ejemplo, el resultado podría verse así:

Para iniciar el servidor **automáticamente** con el contenedor, construye una imagen a partir de un Dockerfile cuyo comando de inicio ejecute `pg_ctlcluster` (y mantenga vivo el contenedor en primer plano), o usa la imagen oficial, que ya lo hace. Un Dockerfile para eso queda fuera de este artículo y no se probó.

## Verificación

```bash
docker exec pgnode1 pg_lsclusters

docker exec pgnode1 runuser -u postgres -- psql -tAc "SHOW server_version;"

docker exec -e PGPASSWORD=ChangeMe pgnode1 psql -h 127.0.0.1 -U jane -d demo -tAc "SELECT 'ok';"
```

Debes ver el cluster `17 main` como `online`, una versión que empieza con `17.` y `ok`.

## Solución de problemas

### `E: Unable to locate package postgresql-17`

Falta el repositorio PGDG, o no se ejecutó `apt-get update` después de agregarlo. Repite el paso 4 y revisa `apt-cache policy postgresql-17`.

### `psql: error: connection to server on socket ... failed: No such file or directory`

El cluster está detenido. Ejecuta `pg_lsclusters`. Si el estado es `down`, inícialo con `pg_ctlcluster 17 main start` (el paso 5 muestra este error).

### `FATAL: role "root" does not exist`

Ejecutaste `psql` como `root`. Ejecútalo como el usuario `postgres` con `runuser -u postgres -- psql`, o conéctate por la red con un rol y una contraseña (paso 7).

### `Connection refused` desde otro contenedor

El servidor escucha solo en `localhost`. Define `listen_addresses` y reinicia (paso 9).

### `no pg_hba.conf entry for host ...`

Ninguna regla cubre esta dirección, rol y base de datos. Agrega una a `pg_hba.conf` (paso 9) y recarga con `pg_ctlcluster 17 main reload`.

### `password authentication failed for user ...`

Contraseña incorrecta, o el rol no tiene una. Define una con `ALTER ROLE jane PASSWORD 'ChangeMe';` como superusuario. (No se ejecutó aquí.)

### La instalación del paquete hace una pregunta y parece colgada

Una pregunta de `tzdata` o similar necesita una terminal. Usa `-e DEBIAN_FRONTEND=noninteractive` con `docker exec`, como en este artículo.

## Advertencias

- **Los datos viven en el contenedor.** `docker rm` elimina el cluster. Para conservar los datos, monta un volumen en `/var/lib/postgresql` al crear el contenedor, o usa la imagen oficial con un volumen con nombre. Aquí no se usó ni se probó un volumen.
- **Tú inicias el servidor**, cada vez que el contenedor se inicia (paso 10).
- La regla `0.0.0.0/0` y `listen_addresses = '*'` son para una red de pruebas privada. No publiques el puerto en todas las direcciones de tu computadora (`-p 55433:5432` sin `127.0.0.1`), y no copies la regla a un servidor real.
- `ChangeMe` es solo un marcador de posición. Usa una contraseña segura para cualquier cosa real.
- La instalación del paquete incorpora varios paquetes adicionales (esta es una imagen básica de Ubuntu). Eso es normal en una base de propósito general.
- Para el desarrollo ordinario, la imagen oficial `postgres:17` suele ser la mejor opción: inicia el servidor, administra el directorio de datos y recibe la contraseña en una variable de entorno.
- El contenedor creado para este artículo **no** se eliminó. Cuando termines: `docker rm -f pgnode1` (no se ejecutó aquí). Eliminarlo borra todo lo que hay en él.

## Referencias

- PostgreSQL project, "Linux downloads (Ubuntu)": <https://www.postgresql.org/download/linux/ubuntu/>
- PostgreSQL project, "PostgreSQL Apt Repository": <https://wiki.postgresql.org/wiki/Apt>
- PostgreSQL documentation, "The pg_hba.conf file": <https://www.postgresql.org/docs/17/auth-pg-hba-conf.html>
- PostgreSQL documentation, "Connections and Authentication" settings: <https://www.postgresql.org/docs/17/runtime-config-connection.html>
- Ubuntu documentation, "Install and configure PostgreSQL": <https://documentation.ubuntu.com/server/how-to/databases/install-postgresql/>
- Docker documentation, "Publishing ports": <https://docs.docker.com/engine/network/port-publishing/>


[Return to main page]({{site.baseurl}}/).