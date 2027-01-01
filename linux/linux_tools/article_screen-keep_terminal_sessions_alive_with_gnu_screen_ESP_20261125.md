---

layout: default
title: screen
permalink: /screen-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 11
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

## Mantén vivas tus sesiones de terminal con GNU Screen

<!-- Wed 2026Nov25 20:42:14 PST
Tags ......: screen, terminal, sessions, detach, multiplexer, cli  
Aplica a : GNU Screen 4.x (macOS incluye 4.00.03); los comandos también funcionan en compilaciones de Screen 4.x y 5.x para Linux   -->

Inicia una sesión de terminal que sigue ejecutándose después de que te desconectas, y luego desacopla, lista, reconecta, nombra ventanas, registra la salida y limpia con GNU Screen.

Un trabajo largo en una terminal normal muere cuando se cierra la terminal o se cae tu conexión SSH. Screen coloca un pequeño proceso servidor entre tú y tu shell. El shell vive dentro de Screen, así que puedes alejarte, cerrar la laptop y volver más tarde al mismo shell, con su salida y sus programas en ejecución intactos.

## Requisitos previos

- Una terminal en macOS o Linux. Verifica que Screen esté instalado:

  ```bash
  screen --version
  ```

  Salida de ejemplo (macOS):

  ```text
  Screen version 4.00.03 (FAU) 23-Oct-06
  ```

  En Debian o Ubuntu instálalo con `sudo apt install screen`; en sistemas de la familia RHEL usa `sudo dnf install screen`.
- Sin privilegios especiales. Las sesiones pertenecen al usuario que las inicia.

## Contexto

Hay tres palabras importantes, y es fácil confundirlas.

- **Sesión**: un proceso servidor de Screen, con un nombre como `demo`. Es de lo que te desacoplas y a lo que te reconectas.
- **Ventana**: un shell dentro de una sesión. Una sesión puede contener muchas ventanas, como pestañas.
- **Acoplada / desacoplada**: indica si una terminal está viendo la sesión en este momento. Una sesión desacoplada sigue ejecutándose; simplemente nadie la está mirando.

Dentro de Screen, casi todos los comandos de teclado comienzan con la **tecla de comando**, `Ctrl-a`. Mantén presionada Ctrl, presiona `a`, suelta ambas y luego presiona la siguiente tecla. Por ejemplo, `Ctrl-a d` significa "presiona Ctrl-a, suelta, presiona d".

Teclas comunes:

```text
┌────────────────┬──────────────────────────────────────────────────┐
│ Teclas         │ Qué hace                                         │
╞════════════════╪══════════════════════════════════════════════════╡
│ Ctrl-a d       │ Desacopla (detach); la sesión sigue en ejecución │
├────────────────┼──────────────────────────────────────────────────┤
│ Ctrl-a c       │ Crea una ventana nueva                           │
├────────────────┼──────────────────────────────────────────────────┤
│ Ctrl-a n / p   │ Ventana siguiente / anterior                     │
├────────────────┼──────────────────────────────────────────────────┤
│ Ctrl-a 0 ... 9 │ Salta a una ventana por número                   │
├────────────────┼──────────────────────────────────────────────────┤
│ Ctrl-a "       │ Muestra la lista de ventanas para elegir         │
├────────────────┼──────────────────────────────────────────────────┤
│ Ctrl-a A       │ Cambia el nombre de la ventana actual            │
├────────────────┼──────────────────────────────────────────────────┤
│ Ctrl-a [       │ Entra al modo de copia (historial); Esc sale     │
├────────────────┼──────────────────────────────────────────────────┤
│ Ctrl-a ?       │ Muestra la ayuda de atajos de teclado            │
├────────────────┼──────────────────────────────────────────────────┤
│ Ctrl-a k       │ Cierra la ventana actual (pregunta antes)        │
├────────────────┼──────────────────────────────────────────────────┤
│ Ctrl-a a       │ Envía un Ctrl-a literal al programa              │
└────────────────┴──────────────────────────────────────────────────┘
```

Screen es una herramienta antigua. Hoy muchas personas usan tmux para el mismo fin; las ideas (sesiones, ventanas, desacoplar) se trasladan. Screen sigue siendo útil porque está instalado casi en todas partes, incluso en servidores mínimos.

## Procedimiento

### Iniciar, desacoplar y reconectar

1. Inicia una sesión con nombre. Un nombre facilita encontrarla después.

   ```bash
   screen -S demo
   ```

   Screen abre un shell dentro de la sesión nueva, y parece un prompt normal. Para comprobar que estás dentro de Screen, imprime la variable `STY`. Screen la define en cada shell que inicia, con el valor `PID.name` de la sesión:

   ```bash
   echo $STY
   ```

   Salida de ejemplo dentro de una sesión:

   ```text
   4021.demo
   ```

   Fuera de Screen la variable no está definida, así que el comando imprime una línea vacía. En un script, pruébala así:

   ```bash
   if [ -n "$STY" ]; then echo "inside screen: $STY"; else echo "not in screen"; fi
   ```

   `echo $TERM` es una segunda pista: dentro de Screen suele ser `screen` (o una variante como `screen-256color`) en lugar del valor propio de tu terminal, como `xterm`. `STY` es la más confiable de las dos, porque algunas configuraciones sobrescriben `TERM`. Dentro de una sesión, `echo $WINDOW` imprime el número de la ventana actual.

   Ahora ejecuta algo para comprobar que el shell funciona:

   ```bash
   echo hello from screen
   ```

   Salida de ejemplo:

   ```text
   sh-3.2$ echo hello from screen
   hello from screen
   sh-3.2$
   ```

   Tu prompt será diferente; Screen inicia tu shell de inicio de sesión.

2. Desacopla con `Ctrl-a d`. Screen imprime un mensaje corto y te devuelve a tu terminal original. El shell de adentro sigue ejecutándose.

   Salida de ejemplo:

   ```text
   [detached]
   ```

3. Lista tus sesiones.

   ```bash
   screen -ls
   ```

   Salida de ejemplo:

   ```text
   There is a screen on:
   	4021.demo	(Detached)
   1 Socket in /run/screen/S-jdoe.
   ```

   El número antes del nombre es un ID de proceso, así que el tuyo será diferente. El lugar donde Screen guarda sus sockets también varía según el sistema.

4. Reconéctate.

   ```bash
   screen -r demo
   ```

   Vuelves al mismo shell. Todo lo que ejecutaste antes sigue en pantalla, y un programa que estaba en ejecución sigue en ejecución.

   Si solo tienes una sesión, basta con `screen -r` sin nombre. Con varias, debes dar un nombre o el `PID.name` que muestra `screen -ls`.

5. Termina la sesión cuando hayas acabado. Sal de cada shell que contiene (escribe `exit`), y Screen se cierra por sí solo.

   Salida de ejemplo:

   ```text
   [screen is terminating]
   ```

   Después de eso, `screen -ls` muestra que no queda nada:

   ```text
   No Sockets found in /run/screen/S-jdoe.
   ```

### Ejecutar un trabajo largo y alejarte

6. Inicia el trabajo dentro de una sesión con nombre, desacopla y revisa más tarde.

   ```bash
   screen -S backup
   # inside the session: start your long-running command
   # then press Ctrl-a d to detach and close the terminal if you like
   ```

   Más tarde, desde cualquier terminal nueva o un inicio de sesión SSH nuevo en la misma máquina:

   ```bash
   screen -r backup
   ```

   También puedes iniciar una sesión ya desacoplada, con un comando, y nunca acoplarte:

   ```bash
   screen -dmS nightly sh -c 'sleep 600; echo finished'
   ```

   `-d -m` significa "iniciar desacoplada"; `-S nightly` le da nombre. La sesión termina cuando el comando finaliza.

### Usar más de una ventana

7. Dentro de una sesión presiona `Ctrl-a c` para abrir un segundo shell. La parte inferior de la terminal no muestra una barra de estado por defecto, así que usa la lista para ver dónde estás: presiona `Ctrl-a w`.

   Salida de ejemplo (la línea aparece brevemente en la parte inferior):

   ```text
   0- sh  1* sh
   ```

   El `*` marca la ventana en la que estás, y `-` marca la que usaste antes. Cambia con `Ctrl-a n` (siguiente), `Ctrl-a p` (anterior) o `Ctrl-a 0` y `Ctrl-a 1` (por número).

8. Ponle nombre a una ventana para que la lista sea legible. Presiona `Ctrl-a A`, escribe un nombre como `logs` y presiona Enter. Presiona `Ctrl-a "` para ver la lista completa de ventanas:

   Salida de ejemplo:

   ```text
   Num Name                                                                   Flags

     0 sh
     1 sh
     2 logs
   ```

   Usa las flechas y Enter para saltar a una de ellas.

### Controlar una sesión desde afuera

9. La opción `-X` envía un comando de Screen a una sesión en ejecución sin acoplarte. Es útil en scripts.

   ```bash
   # type a command into the session's current window (the \n presses Enter)
   screen -S demo -X stuff $'echo sent from outside\n'

   # open a new named window running a shell
   screen -S demo -X screen -t logs sh

   # end the whole session
   screen -S demo -X quit
   ```

   Después del primer comando, acóplate con `screen -r demo` y verás el texto escrito y ejecutado.

### Guardar la salida en un archivo

10. Agrega `-L` para iniciar una sesión que registra todo lo que se muestra en sus ventanas en un archivo llamado `screenlog.0` en el directorio actual.

    ```bash
    screen -L -dmS shortrun sh -c 'echo logged line; sleep 1'

    sleep 3

    cat screenlog.0
    ```

    Salida de ejemplo:

    ```text
    logged line
    ```

    El archivo de registro también contiene los retornos de carro y los caracteres de control que usa una terminal, así que ábrelo con `less -R` o `cat -v` si se ve extraño. Puedes activar o desactivar el registro dentro de una sesión con `Ctrl-a H`.

    El registro puede ir con retraso respecto a una sesión muy activa, porque Screen lo escribe en bloques. Si un registro se ve vacío mientras un programa sigue en ejecución, espera unos segundos o desacopla primero.

### Desplazarte hacia atrás y copiar texto

11. La barra de desplazamiento propia de la terminal no ve la salida que está dentro de Screen. Presiona `Ctrl-a [` para entrar al modo de copia, y luego usa las flechas, `PageUp` y `PageDown` para desplazarte. Presiona `Esc` para salir. Por defecto Screen conserva 100 líneas de historial por ventana; auméntalo en `~/.screenrc` (siguiente paso).

### Haz que Screen se comporte como te gusta

12. Screen lee `~/.screenrc` cuando inicia una sesión nueva. Crea uno pequeño:

    ```text
    startup_message off
    defscrollback 5000
    ```

    `startup_message off` oculta la pantalla de bienvenida, y `defscrollback 5000` conserva 5000 líneas de historial por ventana. Para probar un archivo distinto sin tocar el tuyo, usa `-c`:

    ```bash
    screen -c ./test.screenrc -S demo
    ```

    Los cambios se aplican a las sesiones que inicies después, no a las que ya están en ejecución.

## Verificación

Confirma que una sesión sobrevive a una desconexión.

```bash
screen -dmS verify sh -c 'sleep 300'

screen -ls
```

Salida de ejemplo:

```text
There is a screen on:
	4150.verify	(Detached)
1 Socket in /run/screen/S-jdoe.
```

La sesión aparece como `Detached` y ninguna terminal está acoplada a ella. Cierra la ventana de tu terminal, abre una nueva y ejecuta `screen -ls` otra vez; sigue ahí. Cuando termines, elimínala:

```bash
screen -S verify -X quit
```

## Advertencias

- **Las sesiones no sobreviven a un reinicio.** Screen mantiene vivos los shells ante desconexiones, no ante reinicios. Un trabajo que debe sobrevivir a un reinicio necesita un administrador de servicios como systemd.
- **No desacoples con Ctrl-d.** `Ctrl-d` envía fin de archivo al shell y puede cerrar la ventana y la sesión. Usa `Ctrl-a d`.
- **Screen anidado.** Si ejecutas Screen en tu laptop y otra vez en un host remoto, el primer `Ctrl-a` va al externo. Presiona `Ctrl-a a` para enviar un `Ctrl-a` literal a la sesión interna; por ejemplo, `Ctrl-a a d` desacopla la interna.
- **"There is no screen to be resumed."** No existe una sesión con ese nombre, o eres un usuario distinto del que la inició. Ejecuta `screen -ls` con el mismo usuario.
- **`screen -r` informa que la sesión está `(Attached)` y no la reanuda.** Otra terminal sigue acoplada, quizá por una conexión SSH caída. Usa `screen -d -r name` para desacoplarla y acoplarte aquí, o `screen -x name` para compartir la sesión con ambas terminales.
- **Diferencias de versión.** Screen 4.00.03 en macOS es antiguo. Las versiones más nuevas (4.1 y posteriores, 5.x) agregan funciones como la división vertical y una opción de consulta (`-Q`). Los comandos de este artículo son los básicos; revisa `man screen` en tu sistema para saber qué admite el tuyo.
- **Salida sensible.** Todo lo que está en pantalla puede terminar en `screenlog.0` y en el historial de desplazamiento. No registres sesiones en las que escribas secretos, y protege los permisos del archivo de registro.
- **Las sesiones inactivas consumen recursos.** Las sesiones desacopladas mantienen sus programas en ejecución. Lístalas de vez en cuando y cierra las que ya no necesites.

## Referencias

- Manual de GNU Screen: https://www.gnu.org/software/screen/manual/screen.html
- Página principal de GNU Screen: https://www.gnu.org/software/screen/
- `man screen` en tu sistema para ver las opciones que admite tu versión

[Return to main page]({{site.baseurl}}/)
