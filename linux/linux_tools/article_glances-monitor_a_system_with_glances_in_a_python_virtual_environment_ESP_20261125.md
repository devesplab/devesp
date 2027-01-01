---

layout: default
title: glances
permalink: /glances-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 4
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

## Monitorea un sistema con Glances en un entorno virtual de Python

<!-- Wed 2026Nov25 20:59:25 PST  
Tags ......: glances, monitoring, python, venv, top, htop, cli  
Aplica a : Glances 3.x y 4.x en Linux, macOS y Windows; Python 3.8 o posterior   -->

Instala Glances en un entorno virtual de Python de usuario en Linux, macOS o Windows, lee su pantalla, usa sus teclas y opciones, y ejecútalo en modo web o cliente/servidor.

Cuando una máquina se siente lenta, las primeras preguntas son siempre las mismas: ¿está ocupada la CPU?, ¿se está agotando la memoria?, ¿el cuello de botella es el disco o la red?, ¿y qué proceso es el responsable? `top` responde una parte. Glances pone las respuestas en una sola pantalla: CPU, carga, memoria, swap, red, I/O de disco, sistemas de archivos, sensores y una lista de procesos, con colores que te avisan cuando un valor sube demasiado. Es un programa de Python, así que funciona igual en Linux, macOS y Windows.

Esta guía lo instala en un entorno virtual de Python que pertenece a tu propio usuario. No necesita acceso root, no toca el Python del sistema y se puede quitar borrando una sola carpeta.

## Requisitos previos

- Python 3.8 o posterior con el módulo `venv`. Verifica:

  ```bash
  python3 --version
  
  python3 -m venv --help
  ```

  En Debian y Ubuntu, `python3 -m venv` falla con `ensurepip is not available` cuando el módulo `venv` no está instalado. Instálalo antes de crear el venv:

  ```bash
  sudo apt install python3-venv
  ```

  El paquete `python3-venv` sin versión instala la versión que corresponde a tu Python. En Windows, usa `py` en lugar de `python3`.
- Saber si ya estás dentro de un entorno virtual de Python (venv). Verifica:

  ```bash
  python3 -c "import sys; print(sys.prefix != sys.base_prefix)"
  ```

  Salida de ejemplo:

  ```text
  True
  ```

  `True` significa que estás en un venv. `False` significa que estás usando el Python del sistema. Si no estás en un venv de Python, lee el artículo para habilitarlo. Consulta "Python Virtual Environments for Command-Line Tools".
- Acceso desde tu máquina a un índice de paquetes de Python (normalmente PyPI). Si tu red bloquea o hace de proxy de las descargas de paquetes, `pip` fallará con un error HTTP; resuélvelo primero con tu administrador de red o apuntando `pip` a un índice interno aprobado.
- Una terminal. No se necesita acceso root para instalar ni ejecutar Glances. Algunas lecturas quedan limitadas sin él (consulta Advertencias).

## Contexto

### Qué te da un entorno virtual

Un **entorno virtual** (venv) es una carpeta privada que contiene su propia copia de los enlaces al intérprete de Python y sus propios paquetes instalados. Instalar Glances en un venv significa que:

- Sus bibliotecas (`psutil` y unas pocas más) no se mezclan con las del sistema ni con las de otros proyectos.
- No necesitas derechos de administrador.
- Quitarlo es un solo paso: borrar la carpeta.
- Funciona igual en todos los sistemas operativos; solo cambia la ruta a la carpeta `bin` o `Scripts`.

### Qué lee Glances

Glances usa la biblioteca `psutil` para leer las estadísticas del sistema, así que le hace al sistema operativo las mismas preguntas en todas las plataformas. Puede mostrarlas de cuatro maneras:

- En una **pantalla de terminal** que se actualiza cada pocos segundos (lo predeterminado).
- Como una **página web** servida por el propio Glances (modo web).
- Mediante una conexión **cliente/servidor**, para que puedas observar una máquina remota desde tu propia terminal.
- Como **salida de texto o un archivo** (CSV, JSON y otras exportaciones), para scripts y para guardar un historial.

### Cómo leer los colores

Glances colorea cada número según qué tan preocupante es:

- Verde: correcto.
- Azul: precaución.
- Magenta: advertencia.
- Rojo: crítico.

Los umbrales se pueden cambiar en un archivo de configuración. Un valor de CPU o memoria en rojo sostenido es tu señal para mirar la lista de procesos.

## Procedimiento

### Instalar Glances en un venv

1. Crea el entorno virtual. La ubicación es tu elección; una carpeta `venvs` en tu directorio personal mantiene juntos los entornos de herramientas.

   ```bash
   python3 -m venv ~/venvs/glances
   ```

   En Windows (PowerShell):

   ```powershell
   py -m venv $HOME\venvs\glances
   ```

2. Instala Glances usando el `pip` que pertenece al venv. Llamarlo por su ruta completa significa que no tienes que activar nada.

   ```bash
   ~/venvs/glances/bin/pip install glances
   ```

   En Windows:

   ```powershell
   $HOME\venvs\glances\Scripts\pip install glances
   ```

   Los extras agregan funciones opcionales. Pon el nombre entre comillas para que el shell no trate los corchetes como un patrón:

   ```bash
   ~/venvs/glances/bin/pip install 'glances[web]'     # web interface and REST API
   
   ~/venvs/glances/bin/pip install 'glances[all]'     # every optional module (larger)
   ```

   La instalación básica ya incluye la interfaz de texto (terminal), así que no necesita instalación adicional. Los extras `[web]` y `[all]` son opcionales.

   Elige uno. Si instalas primero el paquete simple y después quieres la interfaz web, ejecuta el comando con `[web]`; `pip` agrega lo que falta.

3. Ejecútalo.

   ```bash
   ~/venvs/glances/bin/glances
   ```

   En Windows:

   ```powershell
   $HOME\venvs\glances\Scripts\glances
   ```

   Escribe la ruta completa al archivo `glances` de tu venv, como se muestra. Escribir solo `glances` falla con `command not found` a menos que el venv esté activo (paso 4) o `~/bin` esté en tu `PATH` (paso 5).

   Presiona `q` para salir.

### Opcional: activar el venv, o agregar un atajo

4. Si trabajas con el venv a menudo, **actívalo**. La activación pone la carpeta `bin` del venv al frente de `PATH` solo para la terminal actual, así que `glances` a secas funciona.

   ```bash
   source ~/venvs/glances/bin/activate
   
   glances
   
   deactivate
   ```

   En Windows (PowerShell):

   ```powershell
   $HOME\venvs\glances\Scripts\Activate.ps1
   glances
   deactivate
   ```

   `deactivate` devuelve la terminal a su estado normal.

5. Para ejecutar `glances` desde cualquier terminal sin activar, enlázalo en una carpeta que ya esté en tu `PATH`. En Linux o macOS:

   ```bash
   mkdir -p ~/bin
   
   ln -s ~/venvs/glances/bin/glances ~/bin/glances
   ```

   Confirma que `~/bin` está en tu `PATH` con `echo "$PATH"`. Si no está, agrégalo en el archivo de inicio de tu shell. Esto funciona porque el lanzador `glances` dentro del venv ya apunta al Python del venv.

### Leer la pantalla

6. Inicia Glances y mira la distribución. Es un conjunto de secciones que se muestran solo cuando tienen datos:

   - **Barra superior**: nombre del host y sistema operativo, además de la fecha y el tiempo de actividad.
   - **CPU** (total y por núcleo), **carga promedio** y **memoria / swap**: qué tan ocupada está la máquina y cuánta memoria queda libre.
   - **Red** y **I/O de disco**: bytes por segundo de cada interfaz y de cada disco.
   - **Sistemas de archivos**: espacio usado y libre por punto de montaje.
   - **Sensores**: temperaturas y batería, donde el hardware los informa.
   - **Procesos**: una línea por proceso con CPU, memoria e I/O, ordenada por lo que más consume.
   - **Registro de alertas** al final: una lista de advertencias recientes, como "CPU user (max: 92%)".

   Cada sección cambia de color con los umbrales anteriores. Lee la lista de procesos de arriba hacia abajo: por defecto se ordena automáticamente por el recurso más ocupado.

7. Usa las teclas. Glances reacciona a pulsaciones individuales; no se necesita Enter. Estas son las más útiles:

   ```text
   ┌───────────┬───────────────────────────────────────────────────────┐
   │ Tecla     │ Qué hace                                              │
   ╞═══════════╪═══════════════════════════════════════════════════════╡
   │ h         │ Muestra u oculta la pantalla de ayuda                 │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ q  o  Esc │ Sale de Glances                                       │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ c         │ Ordena los procesos por uso de CPU                    │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ m         │ Ordena los procesos por uso de memoria                │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ p         │ Ordena los procesos por nombre                        │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ i         │ Ordena los procesos por tasa de I/O                   │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ a         │ Vuelve al orden automático                            │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ 1         │ Muestra cada núcleo de CPU por separado, o combinados │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ d         │ Muestra u oculta la sección de I/O de disco           │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ f         │ Muestra u oculta la sección de sistemas de archivos   │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ n         │ Muestra u oculta la sección de red                    │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ s         │ Muestra u oculta la sección de sensores               │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ b         │ Muestra las velocidades de red en bits o en bytes     │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ /         │ Filtra la lista de procesos por texto                 │
   ├───────────┼───────────────────────────────────────────────────────┤
   │ w         │ Borra el registro de advertencias y alertas           │
   └───────────┴───────────────────────────────────────────────────────┘
   ```

   Las teclas cambian un poco entre versiones. Presiona `h` dentro de Glances para ver la lista que corresponde a la versión que instalaste.

### Opciones útiles de línea de comandos

8. Las opciones van después del comando. Es seguro probarlas; cada una solo cambia cómo Glances muestra o registra los datos.

   ```bash
   glances -t 5                       # refresh every 5 seconds (default is 2)
   
   glances -1                         # start with per-CPU view
   
   glances --disable-plugin sensors   # do not show the sensors section
   
   glances --disable-process          # hide the process list (lighter on busy systems)
   
   glances --help                     # all options for your version
   ```

   Las secciones se llaman **plugins**; puedes desactivar cualquiera por nombre con `--disable-plugin`, y se acepta una lista de nombres separados por comas.

9. Imprime valores seleccionados como texto simple en lugar de la pantalla completa. Es útil para scripts y para una revisión rápida por una conexión lenta.

   ```bash
   glances --stdout cpu.user,mem.percent --stop-after 3
   ```

   Salida de ejemplo (representativa; tus valores serán diferentes):

   ```text
   cpu.user: 3.1
   mem.percent: 52.1
   cpu.user: 2.8
   mem.percent: 52.1
   cpu.user: 4.0
   mem.percent: 52.2
   ```

   `--stop-after 3` termina después de tres actualizaciones. Sin él, Glances sigue imprimiendo hasta que presionas `Ctrl-c`.

10. Guarda un historial en un archivo CSV que puedes abrir en una hoja de cálculo:

    ```bash
    glances --export csv --export-csv-file /tmp/glances.csv --stop-after 30
    ```

    Con la actualización predeterminada de 2 segundos esto registra cerca de un minuto de datos. Mantén el número pequeño mientras aprendes, para que el archivo siga siendo pequeño.

### Ejecutar Glances como una página web

11. Inicia el modo web. Necesita el extra `[web]` del paso 2.

    ```bash
    glances -w -B 127.0.0.1
    ```

    `-w` inicia el servidor web, y `-B 127.0.0.1` lo enlaza solo a tu propia máquina. Abre `http://localhost:61208` en un navegador para ver las mismas secciones que en la terminal. Presiona `Ctrl-c` en la terminal para detenerlo.

    Usa `-P` para elegir otro puerto si el 61208 está ocupado. En modo web, Glances también ofrece una API REST bajo `/api/`, que es útil cuando otra herramienta necesita estos números. Consulta la documentación del proyecto para conocer la ruta exacta de tu versión.

### Observar una máquina remota (cliente/servidor)

12. En la máquina que quieres observar, inicia Glances en modo servidor. Escucha en el puerto 61209 por defecto.

    ```bash
    glances -s --password
    ```

    `--password` te pide definir una contraseña, que los clientes deberán proporcionar.

13. Desde tu propia máquina, conéctate a ella:

    ```bash
    glances -c server.example.com --password
    ```

    El modo servidor ocupa la terminal donde lo iniciaste, así que este paso requiere otra terminal, o bien otra máquina. Para obtener la dirección del servidor, ejecuta `hostname -i` en esa máquina y úsala en lugar de `server.example.com`:

    ```bash
    glances -c 192.0.2.10 --password
    ```

    Ves los números de la máquina remota en tu terminal local. Asegúrate de que el puerto sea accesible y de hacerlo solo en redes en las que confíes (consulta Advertencias). Otra forma común de llegar a un Glances remoto es ejecutarlo dentro de una sesión SSH y usar allí la pantalla de terminal normal.

### Mantener Glances actualizado, o quitarlo

14. Actualiza dentro del venv:

    ```bash
    ~/venvs/glances/bin/pip install --upgrade glances
    ```

15. Para desinstalarlo por completo, borra la carpeta del venv (y el enlace `~/bin/glances` si lo creaste). Nada más en tu sistema fue modificado.

## Verificación

Comprueba que Glances está instalado en el venv y lee datos.

```bash
~/venvs/glances/bin/glances --version

~/venvs/glances/bin/glances --stdout cpu.user --stop-after 1
```

El primer comando imprime la versión instalada de Glances. El segundo imprime una línea `cpu.user` y termina, lo que demuestra que Glances puede leer las estadísticas del sistema. Si ambos funcionan, `~/venvs/glances/bin/glances` mostrará la pantalla completa.

## Solución de problemas

### pip falla con `AssertionError` durante la instalación

Síntoma: `pip install 'glances[all]'` (u otra instalación) se detiene con un traceback que termina en `AssertionError` dentro de `resolver.py` (`get_topological_weights`). Puede imprimir antes `WARNING: glances 4.5.9 does not provide the extra 'ip'`.

Causa: el resolvedor de dependencias de pip falló una comprobación interna de consistencia. Lo puede provocar una versión antigua de pip, o un paquete cuyos extras opcionales no coinciden con sus requisitos. El fallo ocurre mientras pip planea la instalación, así que no se instala ningún paquete nuevo. La versión de Glances que ya estaba en el venv no se modifica. El mismo registro también mostró paquetes compilados con la ruta heredada `setup.py install` porque falta `wheel`.

Solución: actualiza pip y wheel en el venv, y vuelve a intentarlo:

```bash
~/venvs/glances/bin/python -m pip install --upgrade pip wheel

~/venvs/glances/bin/pip install 'glances[web]'
```

Si sigue fallando, omite el extra `[all]`. El paso 2 lo marca como opcional, y `[web]` es lo único que necesita el paso 11. Revisa la versión instalada con `~/venvs/glances/bin/glances --version`.

## Advertencias

- **Sin root faltan algunos datos.** Como usuario normal, Glances no puede ver los detalles de todos los procesos, algunos sensores, ni las estadísticas de Docker si tu usuario no tiene permiso para hablar con Docker. Ejecútalo con `sudo ~/venvs/glances/bin/glances` solo cuando los necesites. Usar `sudo` con la ruta de un venv funciona porque das la ruta completa; el venv no necesita estar activo.
- **`psutil` es una biblioteca compilada.** Normalmente se instala desde una wheel precompilada. En una plataforma poco común o con un Python muy antiguo, `pip` puede intentar compilarla y fallar a menos que tengas un compilador de C y los encabezados de desarrollo de Python (en Debian y Ubuntu, `python3-dev`).
- **No abras el modo web ni el modo servidor a internet.** Enlaza a `127.0.0.1` a menos que necesites acceso remoto, define una contraseña con `--password` y prefiere llegar a él mediante un túnel SSH o una VPN. Cualquiera que pueda conectarse puede leer mucho detalle sobre tu máquina.
- **El venv está atado al Python que lo creó.** Si actualizas o quitas ese Python (por ejemplo, después de una actualización del sistema operativo), el venv deja de funcionar. Borra la carpeta y créalo de nuevo.
- **No muevas ni renombres la carpeta de un venv.** Los scripts de su interior contienen rutas absolutas. Crea un venv nuevo en el lugar nuevo.
- **Los paquetes de la distribución son más antiguos.** `apt install glances` o `brew install glances` también funcionan y son más simples, pero la versión puede ir por detrás de PyPI. El venv te da una versión actual sin afectar al sistema.
- **Diferencias de versión.** Los nombres de las opciones, las teclas y la ruta de la API REST cambian entre Glances 3.x y 4.x. Usa `glances --help` y la ayuda del propio programa (`h`) para tu versión.
- **Actualizar consume un poco de CPU.** Un intervalo de actualización muy corto en una máquina pequeña u ocupada hace que Glances sea parte del problema. El valor predeterminado de 2 segundos es un buen comienzo.

## Referencias

- Proyecto Glances en GitHub (el README enlaza a la documentación completa): https://github.com/nicolargo/glances
- Documentación de Python, `venv`: https://docs.python.org/3/library/venv.html
- `glances --help` y la tecla `h` dentro de Glances, para las opciones y teclas de tu versión
- Documentación de pip: https://pip.pypa.io/en/stable/

[Return to main page]({{site.baseurl}}/)
