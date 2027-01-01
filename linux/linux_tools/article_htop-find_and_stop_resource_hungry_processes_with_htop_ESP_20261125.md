---

layout: default
title: htop
permalink: /htop-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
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

## Encuentra y detén procesos que consumen muchos recursos con htop

<!-- Wed 2026Nov25 21:03:12 PST
Tags ......: htop, monitoring, processes, top, linux, cli  
Aplica a : htop 3.x (2.x es muy similar) en Linux y macOS   -->

Instala htop, lee sus medidores de encabezado y su lista de procesos, ordena, busca, filtra y muestra en árbol los procesos, y envíales señales o cambia su prioridad, con las teclas y opciones que necesita un principiante.

Cuando un servidor está lento, necesitas ver qué se está ejecutando, cuánto de la máquina usa cada programa y luego hacer algo con el peor infractor. `top` puede hacerlo, pero su pantalla es sencilla y sus comandos son fáciles de olvidar. `htop` es una versión más amigable: muestra barras de colores para cada núcleo de CPU y para la memoria, te deja recorrer todos los procesos y te permite buscarlos, filtrarlos, ordenarlos y terminarlos con las teclas de flecha y las teclas de función, con las teclas disponibles siempre listadas en la parte inferior de la pantalla.

Este artículo no requiere experiencia previa. Supone que tienes una terminal y, para los pasos de envío de señales, permiso para administrar los procesos involucrados.

## Requisitos previos

- Linux o macOS. htop es un programa de terminal y no tiene una versión nativa para Windows; en Windows úsalo dentro de WSL.
- htop instalado. Verifica:

  ```bash
  htop --version
  ```

  Si el comando no se encuentra, instálalo con tu administrador de paquetes:

  ```bash
  sudo apt install htop       # Debian, Ubuntu

  sudo dnf install htop       # Fedora, RHEL family (may need the EPEL repository)

  brew install htop           # macOS with Homebrew
  ```

  La versión que se imprime depende de tu sistema. Todo lo que aparece aquí funciona en htop 2.x y 3.x; algunas teclas se marcan como dependientes de la versión.
- Una ventana de terminal de al menos unas 80 columnas de ancho y 24 líneas de alto. Una ventana más grande muestra más procesos y más de cada línea de comando.
- Los derechos de un usuario normal bastan para mirar. Para cambiar procesos de otros usuarios necesitas `sudo`.

## Contexto

### Qué muestra htop

htop lee la información de procesos que el sistema operativo ya mantiene (en Linux, el directorio `/proc`) y redibuja la pantalla cada pocos segundos. La pantalla tiene tres partes:

- **Encabezado**: un conjunto de **medidores**, normalmente una barra por cada núcleo de CPU, una barra **Mem**, una barra **Swp** (swap) y líneas de texto para **Tasks**, **Load average** y **Uptime**.
- **Lista de procesos**: una línea por proceso, con columnas como PID, USER, PRI, NI, VIRT, RES, SHR, S, CPU%, MEM%, TIME+ y Command.
- **Barra de teclas de función**: la última línea, que lista F1 a F10 con lo que hace cada una (Help, Setup, Search, Filter, Tree, SortBy, Nice -, Nice +, Kill, Quit).

### Cómo leer el encabezado

- Cada **barra de CPU** se llena a medida que ese núcleo está más ocupado. En el tema de colores predeterminado la barra se colorea según el tipo de trabajo: verde para procesos normales de usuario, rojo para el kernel y azul para procesos de baja prioridad ("nice"). Presiona `F1` para ver la leyenda que corresponde a tu versión y tema.
- La **barra Mem** muestra la memoria en uso. En el tema predeterminado, el verde es lo que usan los programas, el azul son los buffers y el amarillo o naranja es la caché. La caché y los buffers se toman prestados de la memoria libre y se devuelven cuando los programas la necesitan, así que una barra casi llena no es automáticamente un problema. Lo que hay que vigilar es si **Swp** (swap) se está usando mucho.
- **Load average** tiene tres números: el promedio de procesos ocupados o en espera durante el último 1, 5 y 15 minutos. Una regla aproximada: si la carga se mantiene por encima del número de núcleos de CPU, el trabajo se está acumulando en cola.
- **Tasks** cuenta los procesos e hilos, y cuántos se están ejecutando.

### Cómo leer la lista de procesos

Las columnas que más usarás:

- **PID**: el ID del proceso. Las señales se envían a este número.
- **USER**: la cuenta con la que se ejecuta el proceso.
- **NI**: el valor **nice**, de -20 (máxima prioridad) a 19 (mínima). La mayoría de los procesos tiene 0.
- **VIRT**: todo el espacio de direcciones que el proceso tiene mapeado. A menudo es muy grande y no es lo que el proceso realmente usa.
- **RES**: la memoria física que el proceso está usando en este momento. Es el número que hay que mirar para la memoria.
- **S**: el estado, en una letra: `R` en ejecución, `S` durmiendo (esperando), `D` esperando disco y sin posibilidad de interrupción, `T` detenido, `Z` zombi (terminó pero su padre aún no lo recoge).
- **CPU%** y **MEM%**: la proporción de CPU y de memoria que usa el proceso. CPU% puede superar el 100% en una máquina multinúcleo, porque 100% es un núcleo completo.
- **TIME+**: el tiempo total de CPU que el proceso ha usado desde que inició.
- **Command**: la línea de comando que inició el proceso.

## Procedimiento

### Iniciar htop y echar un vistazo

1. Inicia htop.

   ```bash
   htop
   ```

   La pantalla se actualiza sola. Usa las teclas de flecha arriba y abajo, `PageUp` y `PageDown` para mover el resaltado. El mouse también funciona en la mayoría de las terminales: haz clic en el encabezado de una columna para ordenar por ella, o haz clic en una tecla de función en la parte inferior.

2. Sal con `q` o `F10`. Salir nunca daña los procesos; htop es solo un visor hasta que envías una señal.

### Encontrar el proceso que usa la CPU o la memoria

3. Presiona `P` para ordenar por uso de CPU, o `M` para ordenar por uso de memoria. La columna de ordenamiento resaltada muestra el orden, y el proceso más ocupado queda arriba. Presiona `I` para invertir el orden.

   Mira las primeras líneas y luego revisa sus columnas **USER** y **Command**. Un proceso que usa el 100% de un núcleo durante mucho tiempo, o un **RES** que sigue creciendo mientras observas, es el que hay que investigar.

4. Mira la columna **TIME+** (`T` ordena por ella). Un proceso con mucho tiempo total de CPU y un CPU% alto es un proceso ocupado de larga duración; uno con poco tiempo total y un CPU% alto apenas ha empezado a trabajar intensamente.

### Teclas que usarás todo el tiempo

5. Estas teclas cubren la mayor parte del trabajo diario:

   ```text
   ┌────────────┬─────────────────────────────────────────────────────────────────────┐
   │ Tecla      │ Qué hace                                                            │
   ╞════════════╪═════════════════════════════════════════════════════════════════════╡
   │ F1  o  h   │ Abre la pantalla de ayuda (también muestra la leyenda de colores)   │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ F2  o  S   │ Abre Setup: medidores, columnas, colores, opciones de pantalla      │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ F3  o  /   │ Busca texto en la lista de procesos                                 │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ F4  o  \   │ Filtra: muestra solo las líneas que contienen el texto              │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ F5  o  t   │ Activa o desactiva la vista de árbol                                │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ F6  o  < > │ Elige la columna de ordenamiento                                    │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ P  M  T  N │ Ordena por CPU, memoria, tiempo o PID                               │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ I          │ Invierte el orden                                                   │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ u          │ Muestra solo los procesos de un usuario                             │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ space      │ Marca un proceso (actuar sobre varios a la vez); U quita las marcas │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ F9  o  k   │ Envía una señal al proceso (menú kill)                              │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ F7  F8     │ Baja o sube el valor nice                                           │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ F          │ Sigue el proceso seleccionado cuando cambia de lugar en la lista    │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ l          │ Lista los archivos que el proceso tiene abiertos (requiere lsof)    │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ e          │ Muestra el entorno del proceso                                      │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ H  K       │ Oculta los hilos de usuario, oculta los hilos del kernel            │
   ├────────────┼─────────────────────────────────────────────────────────────────────┤
   │ F10  o  q  │ Sale de htop                                                        │
   └────────────┴─────────────────────────────────────────────────────────────────────┘
   ```

   Algunas de estas dependen de la plataforma y de la versión (por ejemplo, `l` requiere que `lsof` esté instalado, y las teclas exactas pueden diferir un poco en macOS). Presiona `F1` para ver qué admite tu htop.

### Buscar, filtrar y agrupar

6. **Busca** con `F3` (o `/`). Escribe parte del nombre de un comando, por ejemplo `java`, y presiona Enter. htop resalta el primer proceso que coincide; presiona `F3` otra vez para saltar a la siguiente coincidencia. La búsqueda mueve el resaltado pero sigue mostrando todos los procesos.

7. **Filtra** con `F4` (o `\`). Escribe `java` y solo quedan en pantalla las líneas que lo contienen. El filtro permanece activo hasta que lo borras: presiona `F4` y borra el texto, o presiona `Esc`. Usa un filtro cuando quieras observar un programa y sus ayudantes en una máquina ocupada.

8. **Muestra los procesos de un usuario** con `u`. Aparece una lista de nombres de usuario; selecciona uno y presiona Enter. Esto responde rápidamente a "¿qué está ejecutando jdoe?". Elige "All users" en la misma lista para volver.

9. **Cambia a la vista de árbol** con `F5` (o `t`). Los procesos se dibujan debajo de su padre, así que puedes ver que un servicio inició varios workers, o que un shell inició un script que inició un programa. En la vista de árbol, `+` y `-` expanden y contraen una rama. El ordenamiento se desactiva mientras se muestra el árbol; presiona `F5` otra vez para volver a la lista plana.

10. **Oculta los hilos** para acortar la lista. Por defecto htop puede listar cada hilo de un proceso como su propia línea. `H` oculta los hilos de usuario y `K` oculta los hilos del kernel, lo que deja una línea por proceso.

### Mirar más de cerca un proceso

11. Resalta un proceso y presiona `l` para ver los archivos que tiene abiertos. Esto usa el programa `lsof`, así que instálalo si htop dice que falta. Muestra archivos de registro, sockets y bibliotecas, lo que ayuda a responder "¿qué está haciendo este proceso?". Presiona `Esc` para volver.

12. Presiona `e` para ver las variables de entorno del proceso, y `F` para seguirlo. Seguirlo mantiene el resaltado en ese proceso aunque el ordenamiento lo suba y baje en la lista.

13. En Linux, `s` ejecuta `strace` sobre el proceso resaltado (cuando `strace` está instalado y tienes derecho a rastrearlo). Imprime las llamadas al sistema que está haciendo el proceso, lo cual sirve para descubrir por qué un proceso está atascado. Es una herramienta de diagnóstico y puede ralentizar el proceso rastreado, así que úsala brevemente. `Esc` vuelve.

### Detener un proceso o cambiar su prioridad

14. Primero decide si de verdad necesitas detenerlo. Un CPU% alto puede ser trabajo normal (una compilación, un respaldo, una consulta de base de datos). Revisa **USER**, **Command** y **TIME+**, y pregunta al dueño si no es tuyo.

15. Resalta el proceso y presiona `F9` (o `k`). Aparece a la izquierda un menú de **señales**:

    - `15 SIGTERM`: pide al proceso que termine de forma limpia. Está seleccionada por defecto y es la elección correcta para empezar.
    - `1 SIGHUP`: con frecuencia le indica a un daemon que recargue su configuración.
    - `9 SIGKILL`: termina el proceso de inmediato y no se puede interceptar. Úsala solo cuando SIGTERM no hizo nada, porque el proceso no tiene oportunidad de guardar datos ni de limpiar.
    - `19 SIGSTOP` y `18 SIGCONT`: pausan un proceso y lo reanudan después, lo cual es útil para quitarle CPU a un proceso descontrolado sin terminarlo.

    Muévete a la señal con las teclas de flecha y presiona Enter. Observa la lista: un proceso que terminó desaparece en la siguiente actualización. Si sigue ahí después de unos segundos, inténtalo de nuevo con SIGTERM una vez, y luego SIGKILL.

16. Para actuar sobre varios procesos a la vez, presiona `space` en cada uno para **marcarlo** (las líneas marcadas se resaltan), y luego presiona `F9`. La señal va a todos los procesos marcados. `U` quita todas las marcas.

17. Para hacer más cortés a un proceso ocupado pero poco importante en lugar de terminarlo, sube su valor **nice**. Resáltalo y presiona `F8` una o varias veces (cada pulsación suma 1). Un valor más alto significa menor prioridad. Bajar el valor con `F7` (mayor prioridad) normalmente requiere `sudo`. Si no tienes permiso para cambiar un proceso, htop muestra un error en la barra de teclas de función.

### Ejecutar htop con opciones

18. Las opciones van después del comando. Inician htop ya enfocado en lo que quieres.

    ```bash
    htop -u jdoe          # show only processes of the user jdoe

    htop -p 1234,5678     # show only these process IDs

    htop -d 50            # refresh every 5 seconds (the unit is tenths of a second)

    htop -t               # start in tree view

    htop -s PERCENT_MEM   # start sorted by memory (use the column name)

    htop -C               # no colors (useful over a poor connection or in a log)

    htop --help           # all options for your version
    ```

    `-s` acepta el nombre de una columna, y los nombres exactos difieren entre versiones. Ejecuta `htop --sort-key help` para listar los que conoce tu versión.

### Hacer que los ajustes se conserven

19. Presiona `F2` para abrir Setup. Puedes cambiar los medidores del encabezado (por ejemplo, mostrar la CPU como una sola barra de resumen), elegir qué columnas mostrar (por ejemplo, agregar `STARTTIME`), elegir un esquema de colores y definir opciones como la vista de árbol por defecto. Los cambios se guardan automáticamente en `~/.config/htop/htoprc` y se usan la próxima vez que inicies htop.

    Si necesitas volver a empezar desde los valores predeterminados, cierra htop, renombra o mueve ese archivo e inicia htop; crea uno nuevo. No lo borres sin una copia si has dedicado tiempo a personalizarlo.

## Verificación

Comprueba que htop funciona y que puedes encontrar un proceso.

```bash
htop --version

sleep 300 &

htop -p $!
```

`sleep 300 &` inicia un proceso inofensivo en segundo plano, y `$!` es su ID de proceso, así que `htop -p $!` muestra solo ese proceso. Deberías ver una línea cuyo **Command** es `sleep 300` y cuyo estado `S` es durmiendo, con un CPU% muy bajo. Presiona `F9` y envía `15 SIGTERM` para terminarlo, y luego presiona `q`. Si la línea del proceso desaparece justo después de enviar la señal, has usado todas las partes del flujo: encontrar, seleccionar y detener.

## Advertencias

- **No termines lo que no entiendes.** Terminar una base de datos, un message broker o un servicio del sistema puede perder datos o tumbar un servicio. Prefiere un SIGTERM limpio, y usa SIGKILL solo como último recurso.
- **Terminar el proceso que ves puede no detener el problema.** Si algo lo reinicia (un administrador de servicios como systemd, un supervisor, un orquestador de contenedores), aparece un proceso nuevo. Detén o arregla el servicio en lugar del proceso individual.
- **Un CPU% superior al 100% es normal en máquinas multinúcleo.** 100% es un núcleo. Compara con las barras de CPU y con el número de núcleos.
- **RES, SHR y VIRT significan cosas distintas.** Juzga la memoria por RES (y, en Linux, la barra Mem). Un VIRT enorme normalmente no es un problema. La memoria compartida con otros procesos (SHR) se cuenta en más de un proceso.
- **Un proceso en estado `D` no se puede terminar.** Está esperando almacenamiento en disco o en red. La señal se entrega cuando termina la espera; la causa suele ser el almacenamiento, no el proceso.
- **Un proceso `Z` (zombi) ya está muerto.** Solo conserva un lugar en la tabla de procesos hasta que su padre lo recoge. Terminarlo no hace nada; mira en su lugar a su proceso padre.
- **En macOS** htop puede mostrar menos detalles, y quizá necesites ejecutarlo con `sudo` para ver o administrar todos los procesos. Algunas columnas y teclas disponibles en Linux no están disponibles.
- **Los contenedores muestran la vista del host o una vista limitada,** según cómo esté configurado el contenedor. No supongas que las barras de CPU y memoria reflejan los límites del contenedor.
- **Sudo y servidores compartidos.** Ejecutar `sudo htop` te permite enviar señales a cualquier proceso. Hazlo solo en máquinas donde tengas permiso, y evita dejarlo abierto en una pantalla compartida.
- **htop es un visor del momento.** No guarda historial. Para tendencias a lo largo del tiempo, o alertas, usa un sistema de monitoreo, y para una sola pantalla que agrega secciones de disco, red y sensores, consulta herramientas como Glances.

## Referencias

- Proyecto htop en GitHub (README y manual): https://github.com/htop-dev/htop
- `man htop` en tu sistema, para las teclas y opciones de tu versión
- `man 7 signal` en Linux, para la lista de señales y lo que significan

[Return to main page]({{site.baseurl}}/)
