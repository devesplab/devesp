---
layout: default
title: Conceptos Postgresql
permalink: /conceptos-postgresql/
parent: Postgresql
has_children: false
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

## PostgreSQL: Conceptos, principios y buenas prácticas  

<!-- Sun 2026Dec20 19:50:00 PST  
Tags ......: postgresql, postgres, concepts, best-practices, learning-track, postgres-track  
Aplica a : PostgreSQL 17 (la versión que usa esta pista); los conceptos aplican también a otras versiones principales   -->

Este artículo explica las ideas detrás de PostgreSQL antes de ejecutar cualquier comando. Léelo una vez ahora y vuelve a él cuando una parte posterior use un término que no reconozcas. Cubre qué es un servidor, cómo se organizan los datos, las transacciones y el registro de escritura anticipada, quién puede conectarse y qué puede hacer, y las prácticas para copias de respaldo, replicación, mantenimiento y actualizaciones. Las partes 1 a 3 de esta pista aplican estas ideas paso a paso.

## Requisitos previos

- No hace falta instalar nada para leer este artículo. Para probar las ideas, empieza por la parte 1, pista 01 (tu primer servidor en Docker) de la Ruta de Aprendizaje.
- Una idea básica de qué es una tabla: filas y columnas, como una hoja de cálculo con tipos estrictos.

## Contexto

### Qué es PostgreSQL

**PostgreSQL** (a menudo llamado **Postgres**) es una base de datos **relacional** libre y de código abierto. Guarda los datos en tablas y responde preguntas escritas en **SQL** (Structured Query Language). La referencia de SQL está en la documentación oficial: <https://www.postgresql.org/docs/17/sql-syntax.html>

PostgreSQL es un **servidor**. Es un programa que se mantiene en ejecución, es dueño de los archivos de datos y responde a las peticiones de los clientes por la red. Las aplicaciones, `psql` y las herramientas gráficas son todas clientes. Se conectan, envían SQL y leen los resultados.

```text
┌──────────────────────────────────────────────────┐
│ psql (cliente)                                   │
│ escribes SQL aquí                                │
└──────────────────────────────────────────────────┘
                          │ (1) el SQL entra, (3) las filas de resultado vuelven
                          ▼
┌──────────────────────────────────────────────────┐
│ Servidor PostgreSQL                              │
│ contenedor pgnode1, escucha en el puerto 5432    │
│ ejecuta el SQL y devuelve los resultados         │
└──────────────────────────────────────────────────┘
                          │ (2) los datos se leen y se escriben en disco
                          ▼
┌──────────────────────────────────────────────────┐
│ directorio de datos                              │
│ /var/lib/postgresql/data                         │
│ guardado en el volumen de Docker data-vol        │
└──────────────────────────────────────────────────┘
```

El servidor escucha en el puerto 5432 por defecto y arranca un proceso backend por cada conexión de cliente (ver <https://www.postgresql.org/docs/17/runtime-config-connection.html>). Nunca editas los archivos de datos a mano. El servidor es el único programa que los lee y escribe.

### Vocabulario

La mayor parte de la confusión al principio viene de las palabras. Esta tabla define los términos que se usan en el resto de las partes. 

El glosario tiene las definiciones oficiales: <https://www.postgresql.org/docs/17/glossary.html>

Clúster
: un servidor PostgreSQL y el directorio de datos que posee

Base de datos
: un contenedor con nombre de esquemas dentro de un clúster

Esquema
: un espacio de nombres de tablas y otros objetos dentro de una base de datos

Tabla
: un conjunto de filas que comparten las mismas columnas y tipos

Índice
: una estructura extra que acelera algunas búsquedas, con un coste en las escrituras

Rol
: un usuario o un grupo; PostgreSQL usa un solo concepto para ambos

Privilegio
: un permiso sobre un objeto, concedido a un rol

Transacción
: un grupo de sentencias que se confirman o se revierten juntas

WAL
: registro de escritura anticipada: los cambios se registran antes de actualizar los archivos de datos

MVCC
: control de concurrencia multiversión: lectores y escritores normalmente no se bloquean entre sí

VACUUM
: recupera espacio de versiones de fila muertas y mantiene las estadísticas al día

Replicación
: un servidor en espera que sigue al primario copiando el WAL

Volcado
: una copia lógica de datos y definiciones hecha con pg_dump

Copia base
: una copia física de todo el directorio de datos

pg_hba.conf
: el archivo de autenticación por host que controla quién puede conectarse

### Cómo se organizan los datos

Las palabras se anidan, de la unidad más grande a la más pequeña:

```text
┌────────────────────────────────────────────────────────┐
│ Clúster                                                │
│ un servidor y un directorio de datos                   │
└────────────────────────────┬───────────────────────────┘
                             │ contiene
                             ▼
┌────────────────────────────────────────────────────────┐
│ Base de datos                                          │
│ un conjunto propio de esquemas y tablas                │
└────────────────────────────┬───────────────────────────┘
                             │ contiene
                             ▼
┌────────────────────────────────────────────────────────┐
│ Esquema                                                │
│ un espacio de nombres; el predeterminado es public     │
└────────────────────────────┬───────────────────────────┘
                             │ contiene
                             ▼
┌────────────────────────────────────────────────────────┐
│ Tabla                                                  │
│ un tipo de cosa, con columnas tipadas                  │
└────────────────────────────┬───────────────────────────┘
                             │ contiene
                             ▼
┌────────────────────────────────────────────────────────┐
│ Fila                                                   │
│ un elemento de esa tabla                               │
└────────────────────────────────────────────────────────┘
```

Dos consecuencias importan desde el principio. Una sesión se conecta a una base de datos, así que una consulta no puede leer tablas de otra base de datos directamente. Un esquema es una forma de agrupar objetos dentro de una base de datos, y también es un lugar para las reglas de acceso (ver <https://www.postgresql.org/docs/17/ddl-schemas.html>).

### Claves y restricciones

Los datos valen lo que valen sus reglas. PostgreSQL permite escribir las reglas en la definición de la tabla, para que el servidor las haga cumplir a todos los clientes, no solo a una aplicación:

- Una **clave primaria** da a cada fila una identidad única y rechaza duplicados y claves vacías.
- Una **clave foránea** indica que un valor debe coincidir con una fila existente en otra tabla, de modo que un pago no pueda apuntar a un cliente que no existe.
- Las restricciones **NOT NULL**, **UNIQUE** y **CHECK** rechazan valores que rompen una regla.

Los tipos de restricción se describen en <https://www.postgresql.org/docs/17/ddl-constraints.html>. Pon la regla en la base de datos cuando puedas; una comprobación solo en la aplicación puede saltarse con otro cliente.

### Transacciones

Una **transacción** es un grupo de sentencias que tienen éxito o fallan como una sola unidad. El patrón habitual es `BEGIN`, una o más sentencias y después `COMMIT` para conservar los cambios o `ROLLBACK` para descartarlos.

COMMIT
: todos los cambios de la transacción quedan permanentes juntos

ROLLBACK
: todos los cambios de la transacción se descartan juntos


Fuera de un `BEGIN` explícito, cada sentencia se ejecuta como su propia transacción. Las transacciones dan cuatro garantías, a menudo llamadas **ACID**: atomicidad (todo o nada), consistencia (las reglas se cumplen antes y después), aislamiento (el trabajo concurrente no interfiere de forma visible) y durabilidad (un cambio confirmado sobrevive a un fallo). La introducción está en <https://www.postgresql.org/docs/17/tutorial-transactions.html>. El nivel de aislamiento por defecto es **Read Committed**, que la página de aislamiento describe en <https://www.postgresql.org/docs/17/transaction-iso.html>.

Mantén las transacciones cortas. Una sesión que abre una transacción y luego se queda inactiva mantiene bloqueos y bloquea la limpieza. PostgreSQL lo muestra como `idle in transaction` en la vista de actividad (<https://www.postgresql.org/docs/17/monitoring-stats.html>).

### Concurrencia y MVCC

Muchos clientes leen y escriben a la vez. PostgreSQL usa **MVCC** (control de concurrencia multiversión): un `UPDATE` escribe una nueva versión de la fila y mantiene la anterior visible para las transacciones que empezaron antes. En uso normal, los lectores y los escritores no se bloquean entre sí. La idea se describe en <https://www.postgresql.org/docs/17/mvcc-intro.html>

El precio de MVCC es que las versiones antiguas de fila siguen en disco hasta que se limpian. Esa limpieza es tarea de `VACUUM`, que normalmente se ejecuta solo mediante autovacuum (<https://www.postgresql.org/docs/17/routine-vacuuming.html>). Las cargas con muchas actualizaciones o borrados necesitan vigilancia. La sección sobre mantenimiento de la base de datos explica por qué y cuándo actuar.

### El registro de escritura anticipada

Antes de que PostgreSQL cambie un archivo de datos, escribe un registro del cambio en el **registro de escritura anticipada** (WAL). Cuando una transacción se confirma, el WAL se vuelca a disco. Si el servidor falla, al arrancar reproduce el WAL para restaurar los cambios confirmados.

```text
┌──────────────────────────────────────────────────────────────────┐
│ Cambio                                                           │
│ UPDATE de una fila en una transacción                            │
└─────────────────────────────────┬────────────────────────────────┘
                                  │ (1)
                                  ▼
┌──────────────────────────────────────────────────────────────────┐
│ Registro WAL                                                     │
│ describe el cambio, escrito en el registro                       │
└─────────────────────────────────┬────────────────────────────────┘
                                  │ (2)
                                  ▼
┌──────────────────────────────────────────────────────────────────┐
│ Commit                                                           │
│ el WAL se vuelca a disco antes de que COMMIT devuelva            │
└─────────────────────────────────┬────────────────────────────────┘
                                  │ (3)
                                  ▼
┌──────────────────────────────────────────────────────────────────┐
│ Archivos de datos                                                │
│ se actualizan después, en memoria y luego en disco               │
└─────────────────────────────────┬────────────────────────────────┘
                                  │ (4)
                                  ▼
┌──────────────────────────────────────────────────────────────────┐
│ Tras un fallo                                                    │
│ el servidor reproduce el WAL para restaurar los cambios          │
└──────────────────────────────────────────────────────────────────┘
```

El WAL es también la base de la replicación y de la recuperación a un punto en el tiempo. El diseño se explica en <https://www.postgresql.org/docs/17/wal-intro.html>

### Índices

Un **índice** es una estructura extra que permite encontrar filas sin leer toda la tabla. Acelera las búsquedas por coincidencia y la ordenación, pero cada índice debe actualizarse en cada escritura y ocupa espacio en disco. Añade un índice porque una consulta lo necesita, no por defecto. Usa `EXPLAIN` para ver el plan que elige el servidor (<https://www.postgresql.org/docs/17/using-explain.html>).

### Quién puede conectarse y qué puede hacer

El acceso tiene dos capas separadas, y ambas deben permitir la acción:

```text
┌────────────────────────────────┐      ┌──────────────────────────────────────┐      ┌────────────────────────────────┐
│ Cliente                        │ ──►  │ pg_hba.conf                          │ ──►  │ Privilegios del rol            │
│ se conecta con un usuario      │      │ quién puede conectarse, desde dónde, │      │ lo que el rol puede leer       │
│ y un nombre de base de datos   │      │ y cómo demuestra su identidad        │      │ y cambiar                      │
└────────────────────────────────┘      └──────────────────────────────────────┘      └────────────────────────────────┘
```

- Las **reglas de conexión** están en `pg_hba.conf`. Coinciden con un usuario, una base de datos y una dirección de cliente, y nombran el método que demuestra la identidad. El archivo y sus reglas están en <https://www.postgresql.org/docs/17/auth-pg-hba-conf.html>
- Los **privilegios** deciden lo que un rol puede hacer después de conectarse. Se conceden sobre bases de datos, esquemas, tablas y otros objetos (<https://www.postgresql.org/docs/17/ddl-priv.html>).
- Un **rol** es un usuario o un grupo. Los usuarios son roles con el derecho de inicio de sesión, y los grupos son roles a los que pertenecen otros roles (<https://www.postgresql.org/docs/17/user-manag.html>).

Las contraseñas se guardan como hashes. El método de contraseña por defecto en PostgreSQL 17 es `scram-sha-256` (ver el ajuste `password_encryption` en <https://www.postgresql.org/docs/17/runtime-config-connection.html>). El método trust acepta cualquier conexión sin contraseña, y la documentación indica que solo debe usarse cuando confías en todos los clientes que pueden llegar al servidor (<https://www.postgresql.org/docs/17/auth-trust.html>).

### Las copias de respaldo y la replicación son cosas distintas

Una **copia de respaldo** es una copia desde la que puedes restaurar cuando se pierden o dañan datos. Un **servidor en espera** (replicación) es un servidor que copia el WAL para mantenerse al día. Ambas cosas sirven para problemas distintos, y ninguna sustituye a la otra:

```text
┌──────────────────────────────┐  ─WAL─►  ┌──────────────────────────────┐
│ Primario                     │          │ En espera                    │
│ acepta lecturas y escrituras │          │ copia el WAL, solo lectura   │
└───────────────┬──────────────┘          └──────────────────────────────┘
                │ copia con pg_dump o copia base
                ▼
┌─────────────────────────────────┐
│ Copia de respaldo               │
│ volcado o copia base            │
│ guardada en otro almacenamiento │
└─────────────────────────────────┘
```

Un servidor en espera también copia los errores. Si alguien ejecuta `DROP TABLE` en el primario, el servidor en espera también elimina la tabla. Un **volcado** hecho con `pg_dump` (<https://www.postgresql.org/docs/17/app-pgdump.html>) es una copia lógica que puedes restaurar en una base de datos nueva. Una **copia base** es una copia física del directorio de datos, y se combina con el WAL archivado cuando necesitas recuperar hasta un punto en el tiempo. Las opciones se describen en <https://www.postgresql.org/docs/17/backup.html> y las de replicación en <https://www.postgresql.org/docs/17/high-availability.html>

### Copias de respaldo y recuperación

Una **copia de respaldo** solo sirve si puedes **recuperarte** desde ella. Los datos se pierden de más formas que por un fallo de hardware:

- una persona comete un error, como un `DELETE` sin `WHERE`, o un `DROP TABLE` ejecutado en la base de datos equivocada
- una versión de la aplicación o una migración escribe valores incorrectos
- falla un disco, un sistema de archivos o un servidor
- un atacante o un ransomware altera o destruye datos
- un servidor en espera copia el mismo error (ver arriba)

Dos cifras concretan los requisitos. El **objetivo de punto de recuperación** (RPO, por sus siglas en inglés) es cuántos datos recientes puedes permitirte perder, medido en tiempo. El **objetivo de tiempo de recuperación** (RTO) es cuánto tiempo puede estar caído el servicio mientras restauras. Un volcado nocturno da un RPO de hasta un día, y el WAL archivado lo reduce. Acuerda estas cifras con las personas que dependen de los datos, y después elige las herramientas.

Una copia de respaldo que nunca se ha restaurado es una esperanza, no una copia de respaldo. Restáurala en un servidor separado, comprueba los datos y mide cuánto tarda la restauración.

PostgreSQL incluye las herramientas siguientes. Esta sección cubre solo esas. Existen otros sistemas de copia; evalúalos con los mismos RPO y RTO.

```text
┌──────────────────┬───────────────────────────────────────────────────────────────┬──────────────────────────────────────────────┐
│ Herramienta      │ Qué crea o restaura                                           │ Uso habitual                                 │
╞══════════════════╪═══════════════════════════════════════════════════════════════╪══════════════════════════════════════════════╡
│ pg_dump          │ copia lógica de una base de datos: SQL en texto plano, o los  │ una base de datos, mover                     │
│                  │ formatos de archivo personalizado (-Fc) y de directorio (-Fd) │ datos, restauración selectiva                │
├──────────────────┼───────────────────────────────────────────────────────────────┼──────────────────────────────────────────────┤
│ pg_dumpall       │ copia lógica de todas las bases de datos, más los objetos     │ la copia lógica de todo el clúster           │
│                  │ globales: roles, espacios de tablas y privilegios             │                                              │
├──────────────────┼───────────────────────────────────────────────────────────────┼──────────────────────────────────────────────┤
│ pg_restore       │ restaura archivos creados con pg_dump;                        │ restaurar desde un                           │
│                  │ puede restaurar solo tablas elegidas con -t                   │ volcado, o parte de él                       │
├──────────────────┼───────────────────────────────────────────────────────────────┼──────────────────────────────────────────────┤
│ pg_basebackup    │ copia física de todo el clúster, tomada                       │ la base para la recuperación a un punto en   │
│                  │ mientras el servidor está en marcha                           │ el tiempo y para nuevos servidores en espera │
├──────────────────┼───────────────────────────────────────────────────────────────┼──────────────────────────────────────────────┤
│ Archivado de WAL │ copia cada segmento de WAL completado a otra                  │ recuperación a un punto en                   │
│                  │ ubicación (archive_mode, archive_command)                     │ el tiempo entre copias base                  │
├──────────────────┼───────────────────────────────────────────────────────────────┼──────────────────────────────────────────────┤
│ pg_verifybackup  │ comprueba un directorio de pg_basebackup                      │ confirmar que una copia                      │
│                  │ contra su archivo backup_manifest                             │ física está íntegra                          │
└──────────────────┴───────────────────────────────────────────────────────────────┴──────────────────────────────────────────────┘
```

Intervienen dos tipos de copia:

- Una copia **lógica** (`pg_dump`, `pg_dumpall`) contiene definiciones y datos a nivel SQL. Desde ella puedes restaurar una tabla o un esquema. `pg_dump` hace una instantánea de una base de datos que es internamente consistente y no bloquea otras operaciones (las excepciones son las operaciones que necesitan bloqueos exclusivos). `pg_dumpall` ejecuta `pg_dump` para cada base de datos, así que las instantáneas de bases distintas no están sincronizadas (<https://www.postgresql.org/docs/17/backup-dump.html>).
- Una copia **física** (`pg_basebackup`) contiene los archivos de datos. Combinada con el WAL archivado, permite restaurar la base de datos a un punto en el tiempo posterior a la copia base, que es como te recuperas de un `DELETE` erróneo sin perder el trabajo desde el último volcado (<https://www.postgresql.org/docs/17/continuous-archiving.html>).

La recuperación a un punto en el tiempo funciona en cuatro pasos:

```text
┌──────────────────────────────────────────────────────────────────────────┐
│ Copia base                                                               │
│ tomada con pg_basebackup, por ejemplo el domingo a las 02:00             │
└─────────────────────────────────────┬────────────────────────────────────┘
                                      │ + WAL desde
                                      ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ WAL archivado                                                            │
│ cada segmento de WAL completado desde la copia base                      │
└─────────────────────────────────────┬────────────────────────────────────┘
                                      │ reproducir hasta
                                      ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ Objetivo de recuperación                                                 │
│ un momento justo antes del DELETE erróneo a las 14:32                    │
└─────────────────────────────────────┬────────────────────────────────────┘
                                      │ después arrancar
                                      ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ Servidor nuevo                                                           │
│ restaurado desde la copia base, con WAL reproducido hasta el objetivo    │
└──────────────────────────────────────────────────────────────────────────┘
```

La recuperación a un punto en el tiempo necesita que el archivo de WAL esté completo. Comprueba que el archivado se ejecuta y que el directorio de archivo se vigila. Un hueco en el archivo limita la recuperación al punto anterior al hueco.

### Mantenimiento de la base de datos: vacuum, autovacuum y pg_repack

Cada `UPDATE` y `DELETE` deja una versión antigua de la fila (ver MVCC arriba). Esas versiones muertas ocupan espacio en la tabla y en sus índices. Si nada las recupera, la tabla y sus índices siguen creciendo aunque la cantidad de datos vivos no cambie. Al espacio sin uso se le llama **bloat**.

El bloat hace que la base de datos sea más grande y más lenta con el tiempo. Cada consulta lee más páginas de las necesarias, los índices crecen, se usan más memoria y E/S en datos que en su mayoría están muertos, y el disco se llena. Nada falla de forma visible. El rendimiento baja poco a poco y la base de datos sigue creciendo. Por eso el mantenimiento forma parte de operar PostgreSQL, no es un extra opcional.

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ UPDATE o DELETE                                                              │
│ la versión antigua de la fila sigue en disco, marcada como muerta            │
└───────────────────────────────────────┬──────────────────────────────────────┘
                                        │ (1)
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ VACUUM (manual o autovacuum)                                                 │
│ elimina las versiones muertas; el espacio se reutiliza dentro de la tabla    │
└───────────────────────────────────────┬──────────────────────────────────────┘
                                        │ (2)
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ Tamaño de la tabla                                                           │
│ se mantiene igual y las filas nuevas ocupan el espacio libre                 │
└───────────────────────────────────────┬──────────────────────────────────────┘
                                        │ (3)
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ VACUUM FULL o pg_repack                                                      │
│ reescriben la tabla; solo entonces se devuelve el espacio al SO              │
└──────────────────────────────────────────────────────────────────────────────┘
```

El paso 2 es el importante para el trabajo diario: un `VACUUM` normal deja el espacio reutilizable **dentro de la misma tabla**, pero normalmente no reduce los archivos. Solo una reescritura (paso 4) devuelve espacio al sistema operativo. También hay crecimiento sin bloat: una tabla cuyos datos vivos realmente crecen debe hacerse más grande.

Las herramientas:

- **VACUUM** elimina las versiones muertas de las filas de tablas e índices y registra el espacio para reutilizarlo. Puede ejecutarse junto con lecturas y escrituras normales. También actualiza las estadísticas que usa el planificador cuando la ejecución incluye `ANALYZE`.
- **Autovacuum** es un proceso en segundo plano que ejecuta `VACUUM` y `ANALYZE` por su cuenta cuando una tabla ha cambiado lo suficiente. Está activado por defecto. Nunca ejecuta `VACUUM FULL`. La documentación explica los motivos y los ajustes en <https://www.postgresql.org/docs/17/routine-vacuuming.html> y <https://www.postgresql.org/docs/17/runtime-config-autovacuum.html>
- **VACUUM FULL** escribe una copia completa nueva de la tabla sin espacio muerto y devuelve el espacio liberado al sistema operativo. Toma un bloqueo `ACCESS EXCLUSIVE` sobre la tabla durante toda la ejecución, así que nadie puede leerla ni escribirla, y necesita espacio libre en disco para la copia nueva.
- **pg_repack** es una extensión de terceros, no forma parte de PostgreSQL. Reconstruye una tabla y sus índices en línea. Toma un bloqueo exclusivo solo brevemente al inicio y al final, y necesita espacio libre en disco de unas dos veces el tamaño de la tabla y sus índices (<https://github.com/reorg/pg_repack>). Se instala en cada base de datos donde se use.

```text
┌─────────────────────────┬─────────────────────────────────────────────────┬─────────────────────────────────────┬──────────────────────────────────────────────────────────┐
│ Herramienta             │ Bloqueos                                        │ Devuelve espacio al SO              │ Cuándo usarla                                            │
╞═════════════════════════╪═════════════════════════════════════════════════╪═════════════════════════════════════╪══════════════════════════════════════════════════════════╡
│ Autovacuum              │ ningún bloqueo que impida lecturas o escrituras │ no, se reutiliza dentro de la tabla │ siempre activo; ajústalo en tablas con mucha actividad   │
├─────────────────────────┼─────────────────────────────────────────────────┼─────────────────────────────────────┼──────────────────────────────────────────────────────────┤
│ VACUUM manual           │ ningún bloqueo que impida lecturas o escrituras │ no, se reutiliza dentro de la tabla │ tras un borrado grande y puntual                         │
├─────────────────────────┼─────────────────────────────────────────────────┼─────────────────────────────────────┼──────────────────────────────────────────────────────────┤
│ VACUUM FULL             │ ACCESS EXCLUSIVE durante toda la ejecución      │ sí                                  │ tablas pequeñas, en una ventana de mantenimiento         │
├─────────────────────────┼─────────────────────────────────────────────────┼─────────────────────────────────────┼──────────────────────────────────────────────────────────┤
│ pg_repack (de terceros) │ exclusivo solo brevemente al inicio y al final  │ sí                                  │ tablas grandes que deben reducirse mientras están en uso │
└─────────────────────────┴─────────────────────────────────────────────────┴─────────────────────────────────────┴──────────────────────────────────────────────────────────┘
```

Autovacuum tiene una segunda función que no debes desactivar. La limpieza también congela versiones antiguas de fila, lo que evita que la **recurrencia del ID de transacción** (transaction ID wraparound) haga invisibles datos antiguos. Ese fallo puede causar pérdida de datos, así que el servidor trabaja para prevenirlo, y autovacuum es la forma normal de hacerlo. Mantén autovacuum activado, también en tablas que casi nunca cambian.

Autovacuum ejecuta también `ANALYZE`. El planificador elige los planes de consulta a partir de las estadísticas de las tablas, y las estadísticas desactualizadas dan planes lentos. Una consulta que de repente se vuelve lenta tras una carga grande suele ser un problema de estadísticas, no de bloat.

**Cuándo actuar**

- La tabla o sus índices siguen creciendo mientras el número de filas vivas se mantiene estable.
- Las consultas sobre la tabla se vuelven más lentas con el tiempo, y `EXPLAIN` muestra muchas más páginas de las que sugiere el número de filas.
- Autovacuum no da abasto: las filas muertas siguen aumentando, y la hora del último autovacuum es antigua. La vista `pg_stat_user_tables` muestra las columnas `n_dead_tup` y `last_autovacuum` (<https://www.postgresql.org/docs/17/monitoring-stats.html>).
- Tras un borrado grande y puntual, ejecuta un `VACUUM` manual para que el espacio sea reutilizable. Considera una reescritura solo si el espacio en disco es realmente un problema.

**Errores habituales**

- Desactivar autovacuum para acelerar un trabajo concreto. Las filas muertas y la deuda de estadísticas permanecen, y se pagan después a un coste mayor.
- Ejecutar `VACUUM FULL` en una tabla muy usada en horario laboral. El resto del trabajo espera el bloqueo.
- Iniciar `pg_repack` o `VACUUM FULL` sin comprobar antes el espacio libre en disco.
- Considerar bloat cada aumento de tamaño, y reescribir tablas que no lo necesitan.

Mide antes de actuar. La parte 3 de esta pista, en los artículos sobre bloat de tablas, autovacuum y pg_repack y sobre índices y REINDEX, muestra cómo leer estas cifras y cómo ejecutar cada herramienta con seguridad.

### Versiones y actualizaciones

PostgreSQL tiene **versiones principales** (por ejemplo 17) y **versiones menores** (por ejemplo 17.12). Cada versión principal recibe correcciones de errores y, cuando hace falta, correcciones de seguridad en versiones menores, que siguen siendo compatibles con esa versión principal. Pasar a una nueva versión principal necesita una actualización planificada, como `pg_upgrade` (<https://www.postgresql.org/docs/17/pgupgrade.html>) o un volcado y recarga. `pg_upgrade --check` ejecuta las comprobaciones de compatibilidad sin cambiar nada. La página de versiones muestra el estado de soporte y la fecha de fin de cada versión principal: <https://www.postgresql.org/support/versioning/>

### Configuración

El servidor lee sus ajustes de `postgresql.conf` y de la línea de comandos. Algunos ajustes se aplican con una recarga, y otros necesitan un reinicio completo. La referencia de configuración está en <https://www.postgresql.org/docs/17/runtime-config.html>, y la parte 2, pista 06 explica qué ajustes necesitan cada cosa.

## Procedimiento

Estas prácticas salen de los conceptos anteriores. Cada una enlaza con la parte de la pista o con la documentación que profundiza.

1. **Dale a cada aplicación y a cada persona su propio rol.** No ejecutes aplicaciones como superusuario. Los roles separados permiten ver quién hizo qué y revocar un acceso sin romper los demás (ver parte 2, pista 04).
2. **Concede el mínimo privilegio que funcione.** Da a un rol solo los derechos que necesita sobre los objetos que usa. Prefiere grupos que tengan los permisos y usuarios que pertenezcan a ellos.
3. **Limita las conexiones en `pg_hba.conf`.** Nombra la base de datos, los usuarios y las direcciones de cliente. No uses `trust` fuera de un laboratorio.
4. **Usa contraseñas `scram-sha-256` y TLS para las conexiones remotas.** Comprueba el método de contraseña de cada rol que creas, y exige conexiones cifradas desde otras máquinas (ver parte 2, pistas 02 y 03).
5. **No guardes contraseñas en scripts ni en comandos.** Usa un archivo de contraseñas como `~/.pgpass` con modo `0600`. Las reglas están en <https://www.postgresql.org/docs/17/libpq-pgpass.html>. Un archivo con permisos más abiertos se ignora.
6. **Escribe las reglas como restricciones.** Usa claves primarias, claves foráneas, `NOT NULL`, `UNIQUE` y `CHECK` para que el servidor rechace datos incorrectos a todos los clientes.
7. **Mantén las transacciones cortas y ciérralas.** Confirma o revierte cada transacción. No dejes sesiones en `idle in transaction`.
8. **Deja activado autovacuum y vigila el bloat.** Desactivar autovacuum para acelerar un trabajo suele trasladar el coste a un momento posterior y peor (ver Mantenimiento de la base de datos).
9. **Prueba tus copias de respaldo restaurándolas.** Una copia que nunca se ha restaurado es una suposición. Un servidor en espera no es una copia de respaldo, porque también copia los errores. Define primero el RPO y el RTO (ver Copias de respaldo y recuperación).
10. **Mide antes de añadir un índice y planifica las actualizaciones en una copia.** Lee primero el plan de `EXPLAIN`. Antes de una actualización de versión principal, ensáyala en una copia de los datos y lee las notas de la actualización para tus versiones.

## Verificación

Este artículo no ejecuta comandos de base de datos. Los comandos siguientes son para tu contenedor de la pista 01, y **no se han ejecutado** en esta sesión, así que su salida no está verificada. Ejecútalos tú y compara el resultado con lo que esperas de este artículo.

```bash
docker exec -it pgnode1 psql -U postgres -c "SHOW data_directory;"

docker exec -it pgnode1 psql -U postgres -c "SHOW password_encryption;"
```

Lo esperado según este artículo, todavía no verificado en tu contenedor: el primer comando muestra el directorio de datos, y el segundo muestra `scram-sha-256` salvo que el servidor esté configurado de otra forma.

## Advertencias

- Estos son conceptos. Los valores por defecto, las versiones con soporte y los ajustes recomendados cambian entre versiones. Consulta la documentación de la versión que ejecutas.
- El contenedor Docker de esta pista es para aprender. Los servidores de producción, los servicios gestionados en la nube y sus herramientas de copia tienen sus propias reglas, que este artículo no cubre.
- Los ejemplos de las partes posteriores usan una base de datos de muestra y un contenedor desechable. No los ejecutes contra datos que no puedas recrear.
- Algunas palabras de este artículo tienen un significado más estrecho en PostgreSQL que en el lenguaje cotidiano, por ejemplo "esquema" y "rol". Usa la tabla de vocabulario cuando tengas dudas.

## Siguientes pasos de aprendizaje

En esta categoria de Postgres tenemos varias secciones para fomentar el aprendizaje. Puedes acceder cada parte individualmente, pero es recomendable empezar desde el principio para contruir una base robusta de conocimientos.

Parte 1 (básicos):

- Pista 01: qué es PostgreSQL y tu primer servidor en Docker
- Pista 02: cargar la base de datos de muestra dvdrental
- Pista 03: bases de datos, esquemas, tablas y tipos de datos
- Pista 04: básicos de SQL, leer y cambiar datos
- Pista 05: índices y EXPLAIN
- Pista 06: roles, privilegios y autenticación
- Pista 07: copia de respaldo y restauración
- Pista 08: ver la actividad, los tamaños y el acierto de caché
- Pista 09: replicación explicada con sencillez

Parte 2 (autenticación y acceso):

- Cómo funciona pg_hba.conf, autenticación con contraseña SCRAM-SHA-256, exigir TLS con hostssl, roles y mínimo privilegio, inspeccionar las reglas cargadas, y recargar o reiniciar

Parte 3 (rendimiento y mantenimiento):

- Índices y REINDEX, cuentas de base de datos de solo lectura, bloat de tablas con autovacuum y pg_repack, y TOAST

## Referencias

- [Documentación de PostgreSQL 17: Sintaxis SQL](https://www.postgresql.org/docs/17/sql-syntax.html)
- [Documentación de PostgreSQL 17: Glosario](https://www.postgresql.org/docs/17/glossary.html)
- [Documentación de PostgreSQL 17: Configuración en tiempo de ejecución: conexiones y autenticación](https://www.postgresql.org/docs/17/runtime-config-connection.html)
- [Documentación de PostgreSQL 17: Esquemas](https://www.postgresql.org/docs/17/ddl-schemas.html)
- [Documentación de PostgreSQL 17: Restricciones](https://www.postgresql.org/docs/17/ddl-constraints.html)
- [Documentación de PostgreSQL 17: Tutorial de transacciones](https://www.postgresql.org/docs/17/tutorial-transactions.html)
- [Documentación de PostgreSQL 17: Aislamiento de transacciones](https://www.postgresql.org/docs/17/transaction-iso.html)
- [Documentación de PostgreSQL 17: Estadísticas de monitorización](https://www.postgresql.org/docs/17/monitoring-stats.html)
- [Documentación de PostgreSQL 17: Control de concurrencia (MVCC)](https://www.postgresql.org/docs/17/mvcc-intro.html)
- [Documentación de PostgreSQL 17: Limpieza rutinaria (vacuum)](https://www.postgresql.org/docs/17/routine-vacuuming.html)
- [Documentación de PostgreSQL 17: Autovacuum automático](https://www.postgresql.org/docs/17/runtime-config-autovacuum.html)
- [Documentación de PostgreSQL 17: VACUUM](https://www.postgresql.org/docs/17/sql-vacuum.html)
- [Documentación de PostgreSQL 17: Vistas de estadísticas](https://www.postgresql.org/docs/17/monitoring-stats.html)
- [Extensión pg_repack (de terceros)](https://github.com/reorg/pg_repack)
- [Documentación de PostgreSQL 17: Registro de escritura anticipada](https://www.postgresql.org/docs/17/wal-intro.html)
- [Documentación de PostgreSQL 17: Uso de EXPLAIN](https://www.postgresql.org/docs/17/using-explain.html)
- [Documentación de PostgreSQL 17: Roles de base de datos](https://www.postgresql.org/docs/17/user-manag.html)
- [Documentación de PostgreSQL 17: Privilegios](https://www.postgresql.org/docs/17/ddl-priv.html)
- [Documentación de PostgreSQL 17: El archivo pg_hba.conf](https://www.postgresql.org/docs/17/auth-pg-hba-conf.html)
- [Documentación de PostgreSQL 17: Autenticación trust](https://www.postgresql.org/docs/17/auth-trust.html)
- [Documentación de PostgreSQL 17: El archivo de contraseñas](https://www.postgresql.org/docs/17/libpq-pgpass.html)
- [Documentación de PostgreSQL 17: Copia de respaldo y restauración](https://www.postgresql.org/docs/17/backup.html)
- [Documentación de PostgreSQL 17: pg_dump](https://www.postgresql.org/docs/17/app-pgdump.html)
- [Documentación de PostgreSQL 17: Crear un volcado de una base de datos](https://www.postgresql.org/docs/17/backup-dump.html)
- [Documentación de PostgreSQL 17: pg_dumpall](https://www.postgresql.org/docs/17/app-pg-dumpall.html)
- [Documentación de PostgreSQL 17: pg_restore](https://www.postgresql.org/docs/17/app-pgrestore.html)
- [Documentación de PostgreSQL 17: pg_basebackup](https://www.postgresql.org/docs/17/app-pgbasebackup.html)
- [Documentación de PostgreSQL 17: pg_verifybackup](https://www.postgresql.org/docs/17/app-pgverifybackup.html)
- [Documentación de PostgreSQL 17: Archivado continuo y recuperación a un punto en el tiempo](https://www.postgresql.org/docs/17/continuous-archiving.html)
- [Documentación de PostgreSQL 17: Alta disponibilidad, balanceo de carga y replicación](https://www.postgresql.org/docs/17/high-availability.html)
- [Documentación de PostgreSQL 17: Actualización con pg_upgrade](https://www.postgresql.org/docs/17/pgupgrade.html)
- [Política de versiones de PostgreSQL y estado de soporte](https://www.postgresql.org/support/versioning/)

[Return to main page]({{site.baseurl}}/)