---

layout: default
title: fio, iostat, iotop y dstat
permalink: /fio-iostat-iotop-dstat-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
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

## Medición de IOPS en Linux con fio, iostat, iotop y dstat

<!-- Thu 2026Dec10 15:00:00 PST  
Tags ......: fio, iostat, iotop, dstat, sysstat, iops, storage, performance, linux, benchmarking, howto  
Aplica a : fio 3.36, sysstat 12.6.1 (iostat y sar), iotop 0.6 y dstat (pcp-dstat 6.2.0) en Ubuntu 24.04; los comandos se probaron en un contenedor Ubuntu 24.04 (aarch64)   -->

Guía para medir el rendimiento de almacenamiento (IOPS) en Linux, usar los números como evidencia para justificar un upgrade de nivel de almacenamiento y diagnosticar cuellos de botella de I/O. Explica qué mide cada herramienta (`fio`, `iostat`, `iotop`, `dstat`), cómo leer su salida y cómo montar un ejercicio reproducible en un contenedor.

## Requisitos previos

- Un host Linux (la guía se probó en Ubuntu 24.04) con `sudo` o acceso root.
- Instalar las herramientas:

  ```bash
  sudo apt-get update

  sudo apt-get install -y fio sysstat iotop dstat
  ```

- Un directorio con espacio libre **en el volumen que quieres medir** (un archivo de prueba de 1 a 10 GB según la prueba).
- `iotop` necesita root. `sar` solo tiene historial si habilitas la recolección de `sysstat` (ver "Resolución de problemas").
- Para el ejercicio final: Docker, o cualquier contenedor Ubuntu 24.04.
- No ejecutes pruebas de escritura sobre almacenamiento de producción sin autorización (ver "Advertencias").

## Contexto

### ¿Por qué y cuándo usar estas herramientas?

El rendimiento de I/O de disco es una de las causas más frecuentes de degradación silenciosa en sistemas en producción. A diferencia de los problemas de CPU o memoria, que suelen ser evidentes de inmediato, los cuellos de botella de almacenamiento se manifiestan de forma gradual: las consultas tardan un poco más, los jobs de batch se alargan, los timeouts aparecen esporádicamente. Sin instrumentación adecuada, es fácil confundirlos con problemas de red, de código o de configuración.

Estas herramientas son necesarias cuando:

- **Necesitas demostrar que el almacenamiento es el cuello de botella** y no la aplicación, la red o la CPU, antes de escalar o modificar la arquitectura.
- **Estás dimensionando un nuevo sistema** y quieres establecer una línea base de rendimiento antes de ponerlo en producción.
- **Vas a solicitar un upgrade de nivel de almacenamiento** a tu proveedor o equipo de infraestructura, y necesitas datos que justifiquen la inversión.
- **Estás comparando opciones de almacenamiento** (distintos tipos de disco, distintos proveedores, distintas configuraciones) y necesitas números objetivos.
- **Quieres validar** que el almacenamiento nuevo después de un upgrade rinde lo esperado.

### Señales de alerta

Estos síntomas indican que el almacenamiento puede ser el factor limitante y que es momento de medir:

```text
┌───────────────────────────────────────────────────────────────────────────┬───────────────────────────────────────────────────────────┐
│ Señal de alerta                                                           │ Qué puede indicar                                         │
╞═══════════════════════════════════════════════════════════════════════════╪═══════════════════════════════════════════════════════════╡
│ Tiempos de respuesta que aumentan gradualmente sin cambios en el código   │ Saturación progresiva del almacenamiento                  │
├───────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────┤
│ Timeouts intermitentes en base de datos durante horas punta               │ IOPS al límite del nivel contratado                       │
├───────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────┤
│ Logs con mensajes IO wait, disk stall, slow query o lock timeout          │ La base de datos espera al disco                          │
├───────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────┤
│ %util > 80% de forma sostenida en iostat                                  │ Dispositivo de almacenamiento casi saturado               │
├───────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────┤
│ await > 10 ms de forma consistente en iostat                              │ Latencia de I/O por encima del umbral aceptable           │
├───────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────┤
│ Jobs de batch que antes tardaban 30 min ahora tardan 50+ min              │ Throughput insuficiente para la carga actual              │
├───────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────┤
│ Errores EBUSY o Resource temporarily unavailable en logs del SO           │ El subsistema de I/O no puede atender peticiones a tiempo │
├───────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────┤
│ Picos de iowait visibles en top o htop                                    │ La CPU espera al disco (no hace trabajo útil)             │
├───────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────┤
│ Métricas de IOPS que se acercan al 80–90% del límite del nivel contratado │ Poco margen antes de saturar el almacenamiento            │
├───────────────────────────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────┤
│ Degradación que desaparece al reducir la carga concurrente                │ Contención de I/O, no de lógica de la aplicación          │
└───────────────────────────────────────────────────────────────────────────┴───────────────────────────────────────────────────────────┘
```

> **Regla práctica:** si un sistema sano degrada su rendimiento y tanto la CPU como la red están dentro de lo normal, el almacenamiento es el primer sospechoso. Empieza con `iostat -x 2` para obtener una fotografía inmediata del sistema, y usa `fio` para determinar si la capacidad contratada es suficiente para la carga real.

### ¿Qué son IOPS y por qué importan?

**IOPS** (Input/Output Operations Per Second) es la métrica estándar para medir el rendimiento de un dispositivo de almacenamiento. Indica cuántas operaciones de lectura y escritura puede completar el almacenamiento por segundo.

Los entornos cloud (OpenStack, Azure, GCP, AWS) ofrecen distintos **niveles de almacenamiento** con diferentes límites de IOPS. Valores orientativos de niveles típicos (no medidos: los nombres y límites reales dependen de tu proveedor):

```text
┌──────────────────────────┬─────────────┬───────────────────────────────────────────┐
│ Nivel                    │ IOPS aprox. │ Caso de uso                               │
╞══════════════════════════╪═════════════╪═══════════════════════════════════════════╡
│ Estándar (HDD)           │ 300–600     │ Archivos, backups, datos fríos            │
├──────────────────────────┼─────────────┼───────────────────────────────────────────┤
│ Alto rendimiento – bajo  │ 3,500–6,000 │ Aplicaciones web, bases de datos pequeñas │
├──────────────────────────┼─────────────┼───────────────────────────────────────────┤
│ Alto rendimiento – medio │ 6,000       │ Bases de datos medianas, cargas mixtas    │
├──────────────────────────┼─────────────┼───────────────────────────────────────────┤
│ Alto rendimiento – alto  │ 12,000+     │ Bases de datos de alto tráfico, análisis  │
└──────────────────────────┴─────────────┴───────────────────────────────────────────┘
```

Cuando una aplicación supera el límite de IOPS de su volumen de almacenamiento, el resultado son **tiempos de espera elevados, latencia degradada y timeouts** en la aplicación.

### Las herramientas de un vistazo

```text
┌─────────────┬────────────────────────────────────────────────────────────────────────────┬───────────────────────────┐
│ Herramienta │ Qué hace                                                                   │ Paquete (Ubuntu 24.04)    │
╞═════════════╪════════════════════════════════════════════════════════════════════════════╪═══════════════════════════╡
│ fio         │ Genera carga de I/O sintética para medir la capacidad máxima               │ fio                       │
├─────────────┼────────────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ iostat      │ Observa la I/O real por dispositivo de bloque, sin generar carga           │ sysstat                   │
├─────────────┼────────────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ sar         │ Guarda el historial de iostat y de otras métricas para consultarlo después │ sysstat                   │
├─────────────┼────────────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ iotop       │ Muestra qué proceso genera la I/O                                          │ iotop                     │
├─────────────┼────────────────────────────────────────────────────────────────────────────┼───────────────────────────┤
│ dstat       │ Muestra CPU, disco, red y memoria en una sola vista                        │ dstat (instala pcp-dstat) │
└─────────────┴────────────────────────────────────────────────────────────────────────────┴───────────────────────────┘
```

En Ubuntu 24.04 el paquete `dstat` instala `pcp-dstat`, el reemplazo mantenido de `dstat` que forma parte de Performance Co-Pilot, y con él el resto de PCP (más abajo, en Advertencias, se explica qué implica).

### iostat frente a fio

`iostat` observa la I/O que ya existe; `fio` la fabrica. No compiten: se usan juntos.

```text
┌─────────────┬───────────────────────────────────┬────────────────────────────────────────┐
│ Aspecto     │ iostat                            │ fio                                    │
╞═════════════╪═══════════════════════════════════╪════════════════════════════════════════╡
│ Propósito   │ Monitorear I/O real               │ Generar I/O sintética                  │
├─────────────┼───────────────────────────────────┼────────────────────────────────────────┤
│ Objetivos   │ Dispositivos de bloque (sda, sdb) │ Archivos o dispositivos raw            │
├─────────────┼───────────────────────────────────┼────────────────────────────────────────┤
│ Caso de uso │ Medir carga de trabajo real       │ Probar capacidad máxima                │
├─────────────┼───────────────────────────────────┼────────────────────────────────────────┤
│ Impacto     │ Ninguno (monitoreo pasivo)        │ Puede afectar el rendimiento           │
├─────────────┼───────────────────────────────────┼────────────────────────────────────────┤
│ Capa        │ Capa de bloque del kernel         │ Capa de aplicación/sistema de archivos │
├─────────────┼───────────────────────────────────┼────────────────────────────────────────┤
│ Datos       │ Tráfico real de producción        │ Patrones de prueba artificiales        │
└─────────────┴───────────────────────────────────┴────────────────────────────────────────┘
```

**Usa iostat cuando:**

- Monitoreas cargas de trabajo en producción.
- Recopilas datos de línea base de IOPS.
- Diagnosticas problemas de rendimiento en tiempo real.
- Reúnes evidencia para una solicitud de upgrade.
- Necesitas entender los patrones de I/O reales de tu aplicación.

**Usa fio cuando:**

- Pruebas la capacidad máxima del almacenamiento.
- Haces benchmarking de almacenamiento nuevo.
- Validas el rendimiento de un nivel de IOPS tras un upgrade.
- Pruebas diferentes patrones de I/O (secuencial, aleatorio).
- Realizas stress testing del almacenamiento antes de ponerlo en producción.

### Qué puede medir fio

fio puede operar sobre distintos tipos de almacenamiento:

1. **Archivos en un sistema de archivos (lo más común).** `--filename=/mnt/data/testfile` crea un archivo de prueba y mide a través de la capa del sistema de archivos (ext4, xfs, etc.), con su sobrecarga de journaling, metadatos y caché. Es lo que normalmente se quiere: refleja el rendimiento real de la aplicación.
2. **Dispositivos de bloque directamente (dispositivo raw).** `--filename=/dev/sda --direct=1` evita el sistema de archivos por completo y mide el dispositivo puro. **Es destructivo**: sobrescribe los datos del dispositivo. Úsalo solo en dispositivos sin montar, vacíos o de prueba.
3. **Varios archivos o dispositivos a la vez.** `--filename=/mnt/a/testfile:/mnt/b/testfile` prueba varios objetivos simultáneamente (los nombres se separan con `:`).

### Métricas clave de fio

- **IOPS:** operaciones de lectura y escritura completadas por segundo. Ejemplo de la salida: `read: IOPS=6543, BW=25.5MiB/s (26.8MB/s)`.
- **Throughput o ancho de banda (`BW`):** datos transferidos por segundo. Según el tamaño de bloque, una carga queda limitada por IOPS o por ancho de banda.
- **Latencia:** `slat` es la latencia de envío (tiempo en enviar la I/O al kernel), `clat` es la latencia de finalización (tiempo en completarse tras el envío) y `lat` es la latencia total (`slat` + `clat`). Se mide en microsegundos (usec), nanosegundos (nsec) o milisegundos (msec).
- **Profundidad de cola (`--iodepth`):** cómo responde el almacenamiento con distintos niveles de concurrencia. `--iodepth=64` mantiene 64 operaciones de I/O pendientes a la vez.

### Cómo funciona iostat

`iostat` monitorea dispositivos de bloque a nivel del kernel. A diferencia de `fio`, no crea archivos de prueba: observa la actividad de I/O real del sistema, ya sea de todos los dispositivos, de uno concreto o de uno con sus particiones.

Opera en la capa de bloque del kernel:

```text
┌──────────────────────────────────────────────┐
│ Aplicación                                   │
└───────────────────────┬──────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────┐
│ Sistema de archivos (ext4, xfs)              │
└───────────────────────┬──────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────┐
│ Caché de páginas (buffer/cache de Linux)     │
└───────────────────────┬──────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────┐
│ Capa de bloque del kernel                    │
│ <== iostat observa aquí                      │
└───────────────────────┬──────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────┐
│ Controlador (SCSI, NVMe)                     │
└───────────────────────┬──────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────┐
│ Almacenamiento físico (disco/SSD)            │
└──────────────────────────────────────────────┘
```

Lo que esto implica:

- iostat ve la I/O **después** de salir del caché de páginas.
- iostat ve la I/O de **todos los procesos** que usan el dispositivo y de **todos los sistemas de archivos** en él.
- iostat **no** ve las lecturas cacheadas (satisfechas desde RAM).
- iostat **no** ve la I/O de archivos o directorios específicos.

Columnas de `iostat -x` que importan para IOPS (probadas con sysstat 12.6.1):

```text
┌──────────────────┬───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Columna          │ Qué significa                                                                                                             │
╞══════════════════╪═══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════╡
│ r/s, w/s         │ Lecturas y escrituras completadas por segundo (IOPS de lectura y de escritura)                                            │
├──────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ rkB/s, wkB/s     │ Throughput de lectura y de escritura, en KB por segundo                                                                   │
├──────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ r_await, w_await │ Tiempo medio de espera por operación, en milisegundos. Las versiones antiguas de sysstat mostraban una sola columna await │
├──────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ aqu-sz           │ Tamaño medio de la cola de peticiones pendientes                                                                          │
├──────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ %util            │ Porcentaje de tiempo con I/O en curso en el dispositivo; no es el porcentaje de IOPS usados                               │
└──────────────────┴───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **IOPS totales = `r/s` + `w/s`.**
- Latencia, como regla orientativa: buena < 5 ms, aceptable de 5 a 10 ms, mala > 10 ms.
- `%util` > 80% suele indicar que el dispositivo trabaja intensamente. En dispositivos que atienden muchas peticiones en paralelo (SSD, NVMe, almacenamiento en red) un `%util` alto no prueba por sí solo que se alcanzó el límite de IOPS: confírmalo con los IOPS reales y la latencia.
- Un `aqu-sz` alto indica mucha concurrencia de I/O o un dispositivo lento.

### Niveles de IOPS y cuándo solicitar un upgrade

Los proveedores de nube y las plataformas de orquestación de infraestructura (OpenStack, vSphere, etc.) gestionan el almacenamiento en niveles de rendimiento: cada nivel es un nombre asociado a un límite de IOPS. Pide a tu proveedor la tabla vigente de su plataforma, porque los nombres y los límites cambian de una plataforma a otra. Cuando la carga de trabajo supera el límite del nivel actual, hay que solicitar un upgrade.

Indicadores de que necesitas un nivel de IOPS superior:

- `%util` consistentemente por encima de 80–90%.
- `await` (latencia) > 10 ms de forma regular.
- Logs de la aplicación con timeouts de I/O.
- Logs de consultas lentas en base de datos por I/O wait.
- Mediciones de IOPS reales acercándose al límite del nivel actual.

Equivalencias aproximadas en nubes públicas (confirma el valor vigente en la documentación del proveedor):

- **Azure:** los niveles altos corresponden a almacenamiento "Premium".
- **GCP:** los niveles altos corresponden a `pd-ssd`.
- **AWS:** los niveles altos corresponden a volúmenes EBS `io1` o `io2`.

## Procedimiento

### 1. fio: la herramienta más completa

`fio` es el estándar de la industria para benchmarking de discos. Comprueba la instalación:

```bash
fio --version
```

Salida:

```text
fio-3.36
```

Lectura aleatoria, escritura aleatoria y carga mixta (70% lectura, 30% escritura). Cambia `/path/to/test/file` por un archivo en el volumen que quieres medir:

```bash
fio --name=random-read --ioengine=libaio --iodepth=64 --rw=randread \
    --bs=4k --direct=1 --size=1G --numjobs=4 --runtime=60 --time_based \
    --group_reporting --filename=/path/to/test/file

fio --name=random-write --ioengine=libaio --iodepth=64 --rw=randwrite \
    --bs=4k --direct=1 --size=1G --numjobs=4 --runtime=60 --time_based \
    --group_reporting --filename=/path/to/test/file

fio --name=mixed-workload --ioengine=libaio --iodepth=64 --rw=randrw \
    --rwmixread=70 --bs=4k --direct=1 --size=1G --numjobs=4 \
    --runtime=60 --time_based --group_reporting --filename=/path/to/test/file
```

Salida de ejemplo de una lectura aleatoria corta (5 s) en el contenedor de prueba, recortada. Los números son altísimos porque el contenedor corre sobre el almacenamiento y el caché del anfitrión; no representan un disco físico:

```text
  read: IOPS=321k, BW=1254MiB/s (1315MB/s)(6273MiB/5002msec)
    slat (nsec): min=708, max=2355.2k, avg=2004.88, stdev=3883.68
    clat (usec): min=30, max=3101, avg=197.05, stdev=56.35
     lat (usec): min=35, max=3103, avg=199.06, stdev=56.32
...
```

Busca en la salida: `IOPS=` (el valor real medido), `clat` (latencia de finalización) y `lat` (latencia total).

#### Anatomía de un comando fio

```bash
fio --name=test --filename=/mnt/data/testfile --size=1G --direct=1 \
    --rw=randread --bs=4k --numjobs=4 --runtime=60 --time_based
```

```text
┌───────────────────────────────┬──────────────────────────────────────────────────────────────────────────────────────────────┐
│ Opción                        │ Qué hace                                                                                     │
╞═══════════════════════════════╪══════════════════════════════════════════════════════════════════════════════════════════════╡
│ --name=test                   │ Nombre del trabajo; también da nombre al archivo si no se indica --filename                  │
├───────────────────────────────┼──────────────────────────────────────────────────────────────────────────────────────────────┤
│ --filename=/mnt/data/testfile │ Archivo (o dispositivo) sobre el que se prueba                                               │
├───────────────────────────────┼──────────────────────────────────────────────────────────────────────────────────────────────┤
│ --size=1G                     │ Tamaño del archivo de prueba                                                                 │
├───────────────────────────────┼──────────────────────────────────────────────────────────────────────────────────────────────┤
│ --direct=1                    │ Evita el caché de páginas del SO (O_DIRECT)                                                  │
├───────────────────────────────┼──────────────────────────────────────────────────────────────────────────────────────────────┤
│ --rw=randread                 │ Patrón: lectura aleatoria (también read, write, randwrite, randrw)                           │
├───────────────────────────────┼──────────────────────────────────────────────────────────────────────────────────────────────┤
│ --bs=4k                       │ Tamaño de bloque: 4 KB por operación                                                         │
├───────────────────────────────┼──────────────────────────────────────────────────────────────────────────────────────────────┤
│ --numjobs=4                   │ 4 procesos de trabajo en paralelo                                                            │
├───────────────────────────────┼──────────────────────────────────────────────────────────────────────────────────────────────┤
│ --runtime=60 --time_based     │ Repite el patrón durante 60 segundos; sin --time_based el trabajo termina al recorrer --size │
└───────────────────────────────┴──────────────────────────────────────────────────────────────────────────────────────────────┘
```

Lo que ocurre internamente:

1. fio crea `/mnt/data/testfile` (1 GB).
2. Lanza 4 procesos de trabajo.
3. Cada uno realiza lecturas aleatorias de 4 KB.
4. Usa el flag `O_DIRECT` para evitar el caché de páginas del SO.
5. Mide IOPS, throughput y latencia durante 60 segundos.
6. Reporta estadísticas agregadas (con `--group_reporting`, un solo resultado para los 4 procesos).

Dos detalles que se comprobaron en la prueba:

- **`--runtime` solo se respeta con `--time_based`.** Sin él, fio termina cuando recorre `--size` una vez: con `--size=128M --runtime=30` el trabajo duró menos de un segundo (`run=219msec`).
- **`--iodepth` necesita un motor asíncrono.** El motor por defecto es `psync`; con él fio avisa `queue depth will be capped at 1` y la tabla `IO depths` muestra `1=100.0%`. Usa `--ioengine=libaio` (como en todos los ejemplos) para que la profundidad de cola sea real.

#### El flag `--direct=1`

`--direct=1` usa el flag de syscall `O_DIRECT`: la I/O va directamente al disco sin pasar por el caché de páginas de Linux. Así refleja el rendimiento real del almacenamiento y no la velocidad de la RAM.

Ejemplo ilustrativo (valores inventados para mostrar el efecto, no medidos):

```bash
# Sin --direct=1 (usa el caché del SO)
fio --name=cached --filename=/mnt/data/test --rw=randread --bs=4k --time_based --runtime=30

# Con --direct=1 (evita el caché)
fio --name=nocache --filename=/mnt/data/test --rw=randread --bs=4k --direct=1 --time_based --runtime=30
```

```text
cached  : IOPS=500,000   (engañoso: casi todo viene del caché)
nocache : IOPS=6,000     (rendimiento real del disco)
```

El tamaño de la diferencia depende del almacenamiento y de si los datos caben en RAM. En el contenedor de prueba (motor `psync`, un solo trabajo, archivo de 512 MB) no se reprodujo: 24.2k IOPS con caché y 27.2k con `--direct=1`, porque la ruta de I/O de un contenedor sobre una máquina virtual ya pasa por el caché del anfitrión. Para medir de verdad, usa siempre `--direct=1` y archivos de prueba mayores que la RAM.

#### Simular una carga de base de datos

```bash
fio --name=db-workload --filename=/var/lib/mysql/fio-test --size=10G \
    --ioengine=libaio --direct=1 --rw=randrw --rwmixread=70 \
    --bs=16k --iodepth=64 --numjobs=4 --runtime=300 --time_based \
    --group_reporting
```

- `--filename` apunta al sistema de archivos de la base de datos; hazlo en una ventana de mantenimiento, porque la prueba compite con la base de datos real.
- `--rwmixread=70` simula lectura/escritura mixta (70% lecturas, 30% escrituras) como una base de datos.
- `--bs=16k` es el tamaño de bloque típico de una base de datos (ajústalo al de la tuya) y `--iodepth=64` una cola profunda, como la que genera una base de datos.

### 2. iostat: monitoreo en tiempo real

`iostat` monitorea la actividad de I/O **real** a nivel de dispositivo de bloque. Comprueba la versión (la opción es `-V`; `--version` no existe y solo imprime el uso):

```bash
iostat -V
```

Salida:

```text
sysstat version 12.6.1
(C) Sebastien Godard (sysstat <at> orange.fr)
```

Formas de uso:

```bash
# Todos los dispositivos de bloque, cada 2 segundos, con estadísticas extendidas
iostat -x 2

# Solo dispositivos con actividad (-z), para un dispositivo concreto
iostat -xz 2 /dev/sda

# Un dispositivo y sus particiones
iostat -x -p sda

# Con marca de tiempo en cada muestra
iostat -dxzt 5
```

**La primera muestra de `iostat` es el promedio desde el arranque**, no la actividad actual. Descártala al calcular IOPS actuales.

#### Calcular los IOPS totales

La posición de las columnas cambió entre versiones de sysstat. En 12.6.1 `r/s` es la columna 2 y `w/s` la 8, de modo que la fórmula `$4+$5` que circula en muchas guías suma otras dos columnas (`rrqm/s` y `%rrqm`) y da un resultado falso: en la prueba imprimió `sda IOPS: 0.66` para un disco inactivo (su `r/s` y su `w/s` eran 0.00). El patrón `/^[sd]/` con el que suele acompañarse tampoco incluye dispositivos como `vda` o `nvme0n1`, y `vda` era justo el que hacía unos 197,000 IOPS. Lee las columnas por nombre, a partir de la cabecera. Guarda este programa awk en `iops.awk`:

```bash
cat > iops.awk <<'EOF'
/^Device/ { hdr++; for (i = 1; i <= NF; i++) col[$i] = i; next }
hdr > 1 && NF && $1 !~ /^(loop|ram)/ {
  iops = $col["r/s"] + $col["w/s"]
  util = $col["%util"]
  if (iops >= min_iops && util >= min_util)
    printf "%s IOPS: %.0f  r_await: %s ms  w_await: %s ms  util: %s%%\n", $1, iops, $col["r_await"], $col["w_await"], util
}
EOF
```

- Descarta la primera muestra (`hdr > 1`) y los dispositivos `loop` y `ram`.
- `min_iops` y `min_util` son filtros opcionales: solo se imprimen los dispositivos que los superan.

Con una carga de fio corriendo en segundo plano, `iostat -dx 2 3 | awk -f iops.awk` imprimió:

```text
vda IOPS: 228927  r_await: 0.09 ms  w_await: 0.11 ms  util: 53.10%
vda IOPS: 228293  r_await: 0.09 ms  w_await: 0.11 ms  util: 55.90%
```

(El resto de los dispositivos, `sda` y `vdb`, aparecieron con 0 IOPS y se omiten aquí.)

Interpretación: si los IOPS se acercan al límite del nivel contratado, la latencia (`r_await`, `w_await`) crece y `util` sube, y esa combinación confirma el cuello de botella. Un `util` alto con IOPS bajos y latencia normal apunta más bien a una carga limitada por throughput.

### 3. iotop: I/O por proceso

`iotop` muestra qué procesos consumen I/O. Necesita root. `-o` muestra solo los procesos con actividad, `-a` acumula los bytes desde que arrancó `iotop`, `-b` es modo por lotes (sin pantalla interactiva) y `-n` es el número de muestras:

```bash
sudo iotop -o -a -b -n 3
```

Salida de ejemplo con una prueba de escritura de fio corriendo (recortada):

```text
Total DISK READ:         0.00 B/s | Total DISK WRITE:        32.67 M/s
Current DISK READ:       0.00 B/s | Current DISK WRITE:      29.95 M/s
    TID  PRIO  USER     DISK READ  DISK WRITE  SWAPIN      IO    COMMAND
 123515 be/4 root          0.00 B     48.00 K ?unavailable?  fio --name=bg --ioengine=libaio ...
```

### 4. dstat: vista combinada

En Ubuntu 24.04 `dstat` es `pcp-dstat`. Comprueba la versión:

```bash
dstat --version | head -1
```

Salida:

```text
pcp-dstat 6.2.0
```

Disco de un dispositivo (`-d -D`) y vista comprensiva de CPU, disco, red, paginación y sistema (`-cdngy`); el `1 3` final es intervalo en segundos y número de muestras:

```bash
dstat -d -D vda 1 3

dstat -cdngy 1 3
```

Salida de ejemplo de la vista comprensiva:

```text
----total-usage---- -dsk/total- -net/total- ---paging-- ---system--
usr sys idl wai stl| read  writ| recv  send|  in   out | int   csw 
  2   1  96   0   0|   0  4082B|   0     0 |   0     0 |4106  5299 
  1   1  95   2   0|   0    36k|   0     0 |   0     0 |3819  4760 
```

### 5. Construir una justificación de upgrade de almacenamiento

**Paso 1: recopilar datos de línea base.** Captura `iostat` durante 24–48 horas, incluyendo las horas punta, o usa `sar` (System Activity Reporter, del paquete `sysstat`):

```bash
# Una muestra cada 5 minutos durante 24 horas (288 muestras), con marca de tiempo
iostat -dxt 300 288 > iops_24hr_baseline_$(date +%Y%m%d).log &

# O el historial que guarda sar (ver "Resolución de problemas" para habilitarlo)
sar -d -f /var/log/sysstat/sa$(date +%d) | grep -E "DEV|vda"
```

Reemplaza `vda` por el nombre de tu dispositivo (`lsblk` lo muestra). El `grep` necesita ese segundo patrón: la palabra `DEV` solo aparece en la fila de cabecera, así que `grep DEV` por sí solo imprime únicamente el encabezado.

**Paso 2: ejecutar pruebas sintéticas con fio** para conocer los límites actuales:

```bash
fio --name=capacity-test --ioengine=libaio --iodepth=128 \
    --rw=randrw --rwmixread=70 --bs=4k --direct=1 \
    --size=2G --numjobs=8 --runtime=300 --time_based --group_reporting \
    --filename=/mnt/data/testfile --output=fio_capacity_test.json \
    --output-format=json
```

**Paso 3: documentar los cuellos de botella.** Las señales que justifican un upgrade son las del apartado "Niveles de IOPS y cuándo solicitar un upgrade": `%util` por encima de 80–90%, `await` > 10 ms, timeouts de I/O en los logs de la aplicación, consultas lentas por I/O wait e IOPS reales cerca del límite del nivel.

**Paso 4: generar el informe de evidencia.** Guarda el script como `iops_report.sh` y ejecútalo con `bash iops_report.sh`. `RUNTIME` (segundos de la prueba fio) es opcional:

```bash
#!/bin/bash
# Genera un informe de evidencia de IOPS para justificar un upgrade

TESTDIR=/tmp/fio-evidence                # directorio de prueba, en el volumen que se quiere medir
RUNTIME=${RUNTIME:-60}                   # duración de la prueba fio, en segundos
REPORT_FILE="iops_justification_$(date +%Y%m%d).txt"
mkdir -p "$TESTDIR"

{
  echo "=== IOPS Upgrade Justification Report ==="
  echo "Date: $(date)"
  echo ""

  echo "--- Utilización actual (la primera muestra es el promedio desde el arranque) ---"
  iostat -dxz 5 3
  echo ""

  echo "--- Prueba de IOPS máximos (lectura aleatoria 4k) ---"
  fio --name=peak-test --ioengine=libaio --iodepth=64 --rw=randread \
      --bs=4k --direct=1 --size=1G --numjobs=4 --runtime="$RUNTIME" --time_based \
      --group_reporting --filename="$TESTDIR/peak-test" | grep -E "IOPS|clat"
  echo ""

  echo "--- Utilización de disco en el tiempo (sar) ---"
  sar -d | tail -20
} > "$REPORT_FILE"

rm -f "$TESTDIR/peak-test"
cat "$REPORT_FILE"
```

#### Ejemplo de datos de justificación

Ejemplo **ilustrativo** (valores inventados) de cómo presentar el caso, para un volumen con un límite de 6,000 IOPS:

```text
Entorno actual: nivel de 6,000 IOPS

IOPS máximos medidos:
- Promedio en horario laboral: 5,200 IOPS
- Pico durante jobs de batch: 7,800 IOPS demandados (limitado en 6,000)
- Utilización de disco: 92% en los picos
- Latencia promedio: 18 ms (rendimiento degradado)
- Latencia objetivo: < 5 ms

Impacto en la aplicación:
- Consultas a base de datos con timeout en horas punta
- El tiempo de los jobs de batch aumentó un 40%
- Respuestas de API > 2 s con carga alta (SLA: < 500 ms)
- Funciones de cara al cliente degradadas

IOPS requeridos: 10,000–12,000
Recomendación: pasar a un nivel de 12,000 IOPS

Justificación de negocio:
- Los problemas de rendimiento actuales afectan la experiencia del cliente
- No se puede escalar la aplicación para atender la demanda
- Riesgo de degradación del servicio en los picos
- El nivel de 12,000 IOPS da margen para el crecimiento
```

### 6. Referencia rápida de comandos

Con `iops.awk` (apartado 2):

```bash
# IOPS en tiempo real, cada 2 segundos
iostat -dx 2 | awk -f iops.awk

# Solo dispositivos por encima de 5,000 IOPS
iostat -dx 1 10 | awk -v min_iops=5000 -f iops.awk

# Acercándose al límite: 90% de un nivel de 6,000 IOPS
iostat -dx 1 10 | awk -v min_iops=5400 -f iops.awk

# Solo dispositivos con utilización mayor a 80%
iostat -dx 2 | awk -v min_util=80 -f iops.awk
```

Otros comandos:

```bash
# Procesos que más I/O consumen (5 muestras)
sudo iotop -o -b -n 5 | head -20

# Estadísticas históricas (si sar está habilitado), solo cabecera y un dispositivo
sar -d -f /var/log/sysstat/sa$(date +%d) | grep -E "DEV|vda"

# Línea base de 24 horas
iostat -dxt 300 288 > iops_24hr_baseline_$(date +%Y%m%d).log &
```

## Verificación

1. Las cuatro herramientas responden:

   ```bash
   fio --version

   iostat -V | head -1

   iotop --version

   dstat --version | head -1
   ```

   Salida:

   ```text
   fio-3.36
   sysstat version 12.6.1
   iotop 0.6
   pcp-dstat 6.2.0
   ```

2. Una prueba corta de fio termina sin errores (`err= 0`) y muestra `IOPS=`:

   ```bash
   fio --name=check --ioengine=libaio --rw=randread --bs=4k --direct=1 \
       --size=64M --runtime=3 --time_based --filename=/tmp/fio-check | grep -E "err=|IOPS="
   ```

   Salida de ejemplo (los valores varían con tu almacenamiento):

   ```text
   check: (groupid=0, jobs=1): err= 0: pid=124359: Thu Dec 10 22:52:06 2026
     read: IOPS=26.1k, BW=102MiB/s (107MB/s)(305MiB/3001msec)
   ```

3. `iops.awk` imprime una línea por dispositivo activo mientras la prueba corre (ver el apartado 2).
4. Si habilitaste `sysstat`, `sar -d -f /var/log/sysstat/sa$(date +%d)` muestra filas de tu dispositivo, además de la cabecera.

## Advertencias

- **Las pruebas de escritura destruyen datos en dispositivos raw.** `--filename=/dev/sda` sobrescribe el dispositivo. Úsalo solo en dispositivos sin montar, vacíos o de prueba. Esta guía no ejecutó pruebas sobre dispositivos raw.
- **No pruebes en producción sin ventana de mantenimiento.** fio compite con la carga real. No ejecutes pruebas de escritura (`--rw=write`, `--rw=randwrite`, `--rw=randrw`) en sistemas de archivos de producción.
- **`--runtime` sin `--time_based` no hace lo que parece.** El trabajo termina al recorrer `--size` una vez.
- **fio deja archivos de prueba.** Sin `--filename`, fio crea archivos `<jobname>.<job>.0` en el directorio actual (con `--numjobs=4 --size=1G`, cuatro archivos de 1 GB). Indica siempre `--filename` y borra el archivo al terminar.
- **No pegues comentarios después de una barra invertida.** Un comando como `fio --name=test \  # comment` falla: la `\` escapa el espacio y no el salto de línea, fio recibe un argumento vacío y las líneas siguientes se ejecutan como comandos sueltos (`--size=64M: command not found`). Pon los comentarios en líneas aparte o fuera del comando.
- **La primera muestra de `iostat` es el promedio desde el arranque.** Descártala al medir carga actual.
- **Las columnas de `iostat` dependen de la versión de sysstat.** Las posiciones de `r/s` y `w/s` cambiaron, y `await` se separó en `r_await` y `w_await`. Lee las columnas por nombre.
- **Los números del contenedor no representan un disco real.** Dan cientos de miles de IOPS porque el contenedor corre sobre la caché del anfitrión. Los comandos y la interpretación son los mismos que en un servidor real; los valores no.
- **`dstat` en Ubuntu 24.04 instala PCP.** `apt-get install dstat` instala `pcp-dstat` y el paquete `pcp`, que crea y habilita servicios de systemd (por ejemplo `pmie` y `pmproxy`). En un servidor de producción, revisa si quieres ese software antes de instalarlo.
- **`iotop` en un contenedor sin privilegios no se probó.** Funcionó como root en un contenedor privilegiado; en un contenedor normal puede fallar por falta de acceso a las estadísticas de tareas del kernel.

## Resolución de problemas

### Pruebas en almacenamiento de producción

**Problema:** ejecutar pruebas sintéticas con fio en almacenamiento de producción puede degradar el rendimiento o dañar datos.

**Solución:**

- Usa `--filename=/mnt/scratch/testfile` en volúmenes que no sean de producción.
- Realiza las pruebas durante ventanas de mantenimiento.
- Usa `--readonly` para pruebas de solo lectura en producción: fio rechaza cualquier trabajo de escritura con `trim and write operations are not allowed with the --readonly parameter`.
- Nunca ejecutes pruebas destructivas (`--rw=write`) en sistemas de archivos de producción.

### Mediciones de IOPS engañosas

**Problema:** las mediciones de IOPS no reflejan la carga real por efecto del caché.

**Solución:**

- Usa `--direct=1` en fio para evitar el caché.
- Haz que el archivo de prueba sea mayor que la RAM para evitar efectos de caché.
- Ejecuta las pruebas durante períodos extendidos (mínimo 60–300 segundos) y con `--time_based`.
- Mide durante períodos de carga real, no en momentos ociosos.

### Alta utilización de disco frente a límites de IOPS

**Problema:** un `%util` alto no siempre significa que se alcanzó el límite de IOPS.

**Diagnóstico:**

- Verifica los IOPS reales (`r/s + w/s`).
- Revisa la latencia (`r_await`, `w_await`): una latencia alta indica cuello de botella.
- Considera tanto los límites de IOPS como los de throughput (MB/s); algunas cargas están limitadas por throughput, no por IOPS.

**Solución:**

- Correlaciona `%util` con las mediciones reales de IOPS.
- Verifica si el throughput (MB/s) es el verdadero cuello de botella.
- Usa fio con distintos tamaños de bloque (4k, 64k, 1M) para identificar el tipo de limitación.

### Sin datos históricos disponibles

**Problema:** no hay datos de línea base al solicitar un upgrade.

**Solución:** habilita la recolección de `sysstat`:

```bash
# Habilita la recolección (en Ubuntu, el valor por defecto es "false")
sudo sed -i 's/^ENABLED="false"/ENABLED="true"/' /etc/default/sysstat

sudo systemctl enable --now sysstat

systemctl is-enabled sysstat

systemctl is-active sysstat
```

Salida:

```text
enabled
active
```

- Con systemd, la recolección la hace el temporizador `sysstat-collect.timer`, que toma una muestra cada 10 minutos. Los datos del día quedan en `/var/log/sysstat/saDD`.
- `sar -d -f /var/log/sysstat/sa$(date +%d)` necesita al menos dos muestras para mostrar filas de un dispositivo. Para tomar una muestra de inmediato: `sudo systemctl start sysstat-collect.service`.
- Recopila al menos 7 días de datos antes de hacer la solicitud.
- Usa los logs de la aplicación como evidencia complementaria (timeouts, consultas lentas).

## Ejercicio práctico con Docker Ubuntu 24.04

Un ejercicio completo y reproducible para practicar las herramientas con un contenedor Ubuntu 24.04. No se necesita hardware dedicado ni permisos especiales en el anfitrión.

> **Nota:** en un contenedor Docker la I/O se hace sobre el sistema de archivos del anfitrión (overlay2 o dispositivo loop). Los valores de IOPS no representan el rendimiento de un disco físico dedicado, pero los comandos, la interpretación de las métricas y los flujos de trabajo son los mismos que en un entorno real.

Los pasos 2 a 10 se probaron en un contenedor Ubuntu 24.04 ya en marcha; el `docker run` del paso 1 y la segunda terminal del paso 7 no se ejecutaron.

### Paso 1: iniciar el contenedor

```bash
docker run --rm -it ubuntu:24.04 /bin/bash
```

### Paso 2: instalar las herramientas

Dentro del contenedor ya eres root, así que no hace falta `sudo`:

```bash
apt-get update && apt-get install -y fio sysstat iotop dstat
```

Verifica la instalación:

```bash
fio --version

iostat -V | head -1

iotop --version
```

### Paso 3: crear un directorio de trabajo

```bash
mkdir -p /tmp/fio-test

cd /tmp/fio-test
```

### Paso 4: prueba de lectura aleatoria con fio

```bash
fio --name=random-read \
    --ioengine=libaio \
    --iodepth=32 \
    --rw=randread \
    --bs=4k \
    --direct=1 \
    --size=512M \
    --numjobs=2 \
    --runtime=30 \
    --time_based \
    --group_reporting \
    --filename=/tmp/fio-test/testfile
```

Busca en la salida:

```text
read: IOPS=XXXX, BW=XXXXMiB/s
clat (usec): min=XX, max=XXXXX, avg=XXX.X
```

### Paso 5: prueba de escritura aleatoria con fio

```bash
fio --name=random-write \
    --ioengine=libaio \
    --iodepth=32 \
    --rw=randwrite \
    --bs=4k \
    --direct=1 \
    --size=512M \
    --numjobs=2 \
    --runtime=30 \
    --time_based \
    --group_reporting \
    --filename=/tmp/fio-test/testfile
```

### Paso 6: carga mixta que simula una base de datos

```bash
fio --name=db-simulation \
    --ioengine=libaio \
    --iodepth=64 \
    --rw=randrw \
    --rwmixread=70 \
    --bs=8k \
    --direct=1 \
    --size=512M \
    --numjobs=4 \
    --runtime=60 \
    --time_based \
    --group_reporting \
    --output-format=json \
    --output=/tmp/fio-test/results.json \
    --filename=/tmp/fio-test/testfile
```

Resume el JSON (`jobs[0]` es el resultado agrupado de los 4 procesos):

```bash
python3 -c '
import json, sys
d = json.load(sys.stdin)
job = d["jobs"][0]
print("=== Mixed Workload Results ===")
print("Read  IOPS : %.0f" % job["read"]["iops"])
print("Write IOPS : %.0f" % job["write"]["iops"])
print("Read  lat  : %.1f usec" % (job["read"]["lat_ns"]["mean"] / 1000))
print("Write lat  : %.1f usec" % (job["write"]["lat_ns"]["mean"] / 1000))
' < /tmp/fio-test/results.json
```

Salida de ejemplo (en el contenedor de prueba, con 5 s de prueba en lugar de 60):

```text
=== Mixed Workload Results ===
Read  IOPS : 207812
Write IOPS : 89454
Read  lat  : 795.4 usec
Write lat  : 1012.4 usec
```

### Paso 7: monitorear con iostat en segundo plano

Abre una segunda terminal en el mismo contenedor:

```bash
# Obtén el ID del contenedor
docker ps

# Abre un segundo shell
docker exec -it <container_id> /bin/bash
```

En la segunda terminal, inicia el monitoreo **antes** de lanzar la prueba de fio:

```bash
# Todos los dispositivos de bloque, cada 2 segundos
iostat -x 2
```

Mientras `iostat` corre, lanza otra prueba de fio en la primera terminal y observa cómo se actualizan las columnas `r/s`, `w/s`, `r_await`, `w_await` y `%util`.

### Paso 8: monitorear procesos con iotop

```bash
# Solo procesos con I/O activa, bytes acumulados, modo por lotes, 10 muestras
iotop -o -a -b -n 10
```

### Paso 9: prueba de lectura secuencial (throughput)

```bash
fio --name=seq-read \
    --ioengine=libaio \
    --iodepth=8 \
    --rw=read \
    --bs=1M \
    --direct=1 \
    --size=1G \
    --numjobs=1 \
    --runtime=30 \
    --time_based \
    --group_reporting \
    --filename=/tmp/fio-test/testfile-seq
```

Compara: la lectura secuencial con bloques de 1 MB produce un throughput mucho mayor que la lectura aleatoria con bloques de 4 KB, pero con menos IOPS. Esto ilustra la diferencia entre cargas limitadas por IOPS y cargas limitadas por throughput. En la prueba (5 s, un solo trabajo), con el mismo archivo:

```text
lectura secuencial 1M : IOPS=13.4k, BW=13.1GiB/s
lectura aleatoria 4k  : IOPS=254k,  BW=994MiB/s
```

### Paso 10: generar un mini-reporte de justificación

Guarda el script como `mini_report.sh` y ejecútalo con `bash mini_report.sh` (`RUNTIME` es opcional):

```bash
#!/bin/bash
# Mini-reporte de IOPS para el ejercicio

DIR=/tmp/fio-test
RUNTIME=${RUNTIME:-20}                   # duración de cada prueba fio, en segundos
REPORT="$DIR/iops_report_$(date +%Y%m%d_%H%M).txt"

{
  echo "=== IOPS Performance Report ==="
  echo "Date: $(date)"
  echo "Host: $(hostname)"
  echo ""

  echo "--- Random Read (4k blocks) ---"
  fio --name=rr --ioengine=libaio --iodepth=32 --rw=randread \
      --bs=4k --direct=1 --size=256M --numjobs=2 --runtime="$RUNTIME" --time_based \
      --group_reporting --filename="$DIR/rr" 2>/dev/null | grep -E "IOPS|clat"
  echo ""

  echo "--- Random Write (4k blocks) ---"
  fio --name=rw --ioengine=libaio --iodepth=32 --rw=randwrite \
      --bs=4k --direct=1 --size=256M --numjobs=2 --runtime="$RUNTIME" --time_based \
      --group_reporting --filename="$DIR/rw" 2>/dev/null | grep -E "IOPS|clat"
  echo ""

  echo "--- iostat Snapshot ---"
  iostat -dxz 1 3
  echo ""
  echo "=== End of Report ==="
} > "$REPORT"

cat "$REPORT"
```

### Limpieza

```bash
rm -rf /tmp/fio-test

# Sal del contenedor: se elimina solo, por --rm
exit
```

### Resumen del ejercicio

```text
┌──────────────────────────┬─────────────┬────────────────────────────────┐
│ Prueba                   │ Herramienta │ Qué mide                       │
╞══════════════════════════╪═════════════╪════════════════════════════════╡
│ Lectura aleatoria 4k     │ fio         │ IOPS máximos de lectura        │
├──────────────────────────┼─────────────┼────────────────────────────────┤
│ Escritura aleatoria 4k   │ fio         │ IOPS máximos de escritura      │
├──────────────────────────┼─────────────┼────────────────────────────────┤
│ Carga mixta 70/30        │ fio         │ Rendimiento tipo base de datos │
├──────────────────────────┼─────────────┼────────────────────────────────┤
│ Lectura secuencial 1M    │ fio         │ Throughput máximo (MB/s)       │
├──────────────────────────┼─────────────┼────────────────────────────────┤
│ Monitoreo en tiempo real │ iostat      │ I/O real del sistema           │
├──────────────────────────┼─────────────┼────────────────────────────────┤
│ Monitoreo por proceso    │ iotop       │ Qué proceso genera la I/O      │
└──────────────────────────┴─────────────┴────────────────────────────────┘
```

## Referencias

- fio (Flexible I/O Tester), repositorio y documentación: https://github.com/axboe/fio. También `man fio`.
- sysstat (`iostat`, `sar`), repositorio: https://github.com/sysstat/sysstat. También `man iostat` y `man sar`.
- iotop: la versión de Ubuntu 24.04 es `iotop 0.6`; el proyecto iotop-c, una reescritura en C, está en https://github.com/Tomas-M/iotop. También `man iotop`.
- dstat y su reemplazo `pcp-dstat` (Performance Co-Pilot): https://github.com/performancecopilot/pcp. El proyecto original está en https://github.com/dagwieers/dstat. También `man dstat`.
- La página de manual `open(2)` describe el flag `O_DIRECT` (`man 2 open`).
- Para los límites de IOPS de cada nivel, consulta la documentación de tu proveedor de almacenamiento (OpenStack, Azure, GCP o AWS).
- Lecturas adicionales, citadas solo por su nombre (sus sitios no están en la lista de dominios permitidos de los artículos): "Linux I/O Scheduler Tuning" (Red Hat), "Benchmarking Storage with fio" (DigitalOcean), "Understanding iostat Output" y "Linux Performance" (Brendan Gregg), "Linux Block I/O Layer" (documentación del kernel), "Storage IOPS in OpenStack / Cinder", "AWS EBS IOPS", "Azure Managed Disk performance tiers" y "GCP Persistent Disk performance".

[Return to main page]({{site.baseurl}}/)
