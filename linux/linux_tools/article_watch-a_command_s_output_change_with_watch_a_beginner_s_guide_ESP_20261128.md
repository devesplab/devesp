---

layout: default
title: tar
permalink: /tar-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 15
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

## Observa los cambios en la salida de un comando con watch: guía para principiantes

<!-- Sat 2026Nov28 20:16:01 PST
Tags ......: watch, procps, terminal, monitoring, command-line, beginner  
Aplica a : procps-ng watch 4.0.4 en Ubuntu 24.04 (probado); procps-ng 4.0.7 de Homebrew en macOS (versión verificada)   -->

Aprende cómo watch vuelve a ejecutar un comando cada pocos segundos, cómo leer su línea de título, qué opciones principales usar y cómo evitar las trampas de las comillas y de las tuberías.

Muchas veces ejecutas un comando una y otra vez: ¿ya existe el archivo?, ¿se llenó el disco?, ¿terminó el trabajo? **watch** hace esa repetición por ti. Ejecuta un comando en un intervalo fijo, borra la pantalla y dibuja la nueva salida en el mismo lugar. Presionas Ctrl-c cuando terminas.

## Requisitos previos

- Un sistema Linux con el paquete `procps`, que viene instalado por defecto en Ubuntu y Debian. Verifica:

  ```bash
  watch --version
  ```

  Salida de ejemplo:

  ```text
  watch from procps-ng 4.0.4
  ```

- macOS no incluye watch. Instálalo con Homebrew:

  ```bash
  brew install watch

  watch --version
  ```

  Salida de ejemplo:

  ```text
  watch from procps-ng 4.0.7
  ```

  La versión puede diferir de la que se muestra aquí. Los nombres de las opciones de este artículo son los mismos en ambos sistemas.

- Una carpeta que puedas usar para los ejemplos. Los pasos siguientes usan `~/watchlab`:

  ```bash
  mkdir -p ~/watchlab
  ```

## Contexto

### Qué hace watch

watch ejecuta tu comando, muestra la salida, espera y lo vuelve a ejecutar. De forma predeterminada espera 2 segundos. Cada actualización reemplaza la salida anterior, así que la pantalla siempre muestra el resultado más reciente.

La primera línea de la pantalla es la **línea de título**. Muestra el intervalo, tu comando, el nombre del host y la hora:

```text
Every 3.0s: ls -l /home/jdoe/watchlab    HOSTNAME: Sun Nov 29 04:15:20 2026
```

watch ejecuta tu comando a través del shell (`sh -c`), así que el comando debe funcionar desde un prompt de shell. Los alias y las funciones de la configuración de tu shell no están disponibles para él.

## Procedimiento

### Repetir un comando cada pocos segundos

1. Ejecuta `ls -l` cada 3 segundos sobre la carpeta:

   ```bash
   watch -n 3 ls -l ~/watchlab
   ```

   Salida de ejemplo, en pantalla:

   ```text
   Every 3.0s: ls -l /home/jdoe/watchlab    HOSTNAME: Sun Nov 29 04:15:20 2026

   total 0
   -rw-r--r-- 1 jdoe jdoe 0 Nov 29 04:15 a.txt
   ```

   `-n 3` fija el intervalo en 3 segundos. Sin `-n`, el intervalo es de 2 segundos.

2. En una segunda terminal, crea un archivo:

   ```bash
   touch ~/watchlab/report-1.txt
   ```

   En menos de 3 segundos, la primera terminal muestra el archivo nuevo en la lista. Presiona Ctrl-c en la primera terminal para detener watch.

### Quitar la línea de título

3. Usa `-t` (`--no-title`) cuando solo quieras la salida del comando. Es útil para copiarla o para una ventana pequeña:

   ```bash
   watch -t -n 1 ls ~/watchlab
   ```

   Salida de ejemplo:

   ```text
   a.txt
   report-1.txt
   ```

### Detenerse cuando la salida cambia

4. Usa `-g` (`--chgexit`) para que watch se detenga en cuanto la salida cambie. Luego termina, y puedes reaccionar a eso en un script:

   ```bash
   watch -g -n 1 ls ~/watchlab && echo "a new file appeared"
   ```

   Inicia el comando y luego crea un archivo en la segunda terminal. watch se detiene e imprime el mensaje. El código de salida es 0 cuando watch se detiene por un cambio, que es lo que comprueba `&&`.

### Entrecomillar el comando correctamente

5. Pon el comando entre comillas cuando tenga espacios, `$`, `|` o `;`. El tipo de comilla decide cuándo se ejecuta `$(...)`:

   ```bash
   watch -n 1 "echo $(date +%T)"

   watch -n 1 'echo $(date +%T)'
   ```

   El primer comando ejecuta `date` una vez, en tu shell, antes de que empiece watch. Cada actualización muestra entonces la misma hora. El segundo comando pasa `$(date +%T)` al shell de watch, así que se ejecuta en cada actualización y la hora avanza.

6. Pon la tubería dentro de las comillas. Sin comillas, la tubería se aplica a la salida de watch, no a tu comando:

   ```bash
   watch 'ls ~/watchlab | grep report'
   ```

   Escrito como `watch ls ~/watchlab | grep report`, `grep` filtra el texto que imprime watch, incluida su línea de título, en lugar de filtrar la lista de archivos.

## Verificación

Confirma el intervalo y que la salida se actualiza:

```bash
watch -n 1 date
```

Salida de ejemplo, en pantalla:

```text
Every 1.0s: date    HOSTNAME: Sun Nov 29 04:15:37 2026

Sun Nov 29 04:15:37 UTC 2026
```

La hora de la línea de título y la hora de la salida cambian cada segundo. Presiona Ctrl-c para detener.

## Solución de problemas

### watch: command not found en macOS

Síntoma: el shell muestra `watch: command not found`.

Causa: macOS no incluye watch. Solución: instálalo con `brew install watch` y luego abre una ventana de terminal nueva.

### La salida no se actualiza

Síntoma: la pantalla muestra el mismo resultado durante mucho tiempo.

Causa: el comando no cambia su resultado, o está esperando algo. Revisa el comando ejecutándolo una vez en el shell, fuera de watch. Un comando que tarda más que el intervalo hace que watch espere antes de la siguiente ejecución.

## Advertencias

- **watch vuelve a ejecutar el comando una y otra vez.** Un comando que cambia cosas, como `rm`, `kill` o un despliegue, se repite en cada actualización. Usa un comando de solo lectura para observar, y ejecuta el cambio una sola vez, a mano.
- **Los intervalos cortos cargan el sistema.** Un comando que se ejecuta cada 0.1 segundos, o un comando lento ejecutado cada segundo, consume CPU y disco. Usa el intervalo más largo que todavía muestre lo que necesitas.
- **watch no guarda historial.** Cada actualización reemplaza la pantalla anterior. Para conservar la salida, escríbela en un archivo dentro de un bucle, como `while true; do date >> log.txt; sleep 5; done`.
- **Las funciones del shell pueden diferir.** Como watch ejecuta el comando con `sh`, la sintaxis exclusiva de Bash y tus alias quizá no funcionen. Prueba primero el comando con `sh -c '...'`.

## Referencias

- Página de manual de watch (todas las opciones usadas arriba, incluidas `-n`, `-t`, `-g` y `-d`): https://manpages.ubuntu.com/manpages/noble/en/man1/watch.1.html

[Return to main page]({{site.baseurl}}/)
