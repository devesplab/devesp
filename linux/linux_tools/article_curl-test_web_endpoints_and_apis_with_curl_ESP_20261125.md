---

layout: default
title: curl
permalink: /curl-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
has_toc: false
nav_order: 2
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

## Prueba endpoints web y APIs con curl

<!-- Wed 2026Nov25 23:13:44 PST  
Tags ......: curl, http, api, networking, troubleshooting, devops  
Aplica a : curl 8.x en Linux y macOS (los ejemplos se ejecutaron en curl 8.5)   -->

Aprende a enviar solicitudes HTTP desde la línea de comandos con curl: leer respuestas y códigos de estado, enviar datos y cabeceras, usar autenticación de forma segura, manejar redirecciones, tiempos de espera, reintentos y certificados, y usar curl en scripts y pipelines.

Casi todo lo que toca un ingeniero de DevOps habla HTTP: verificaciones de salud, APIs REST, webhooks, repositorios de artefactos, balanceadores de carga, Kubernetes y los planos de control de la nube. `curl` es el pequeño programa de línea de comandos que te permite hablar con todos ellos sin un navegador ni un cliente especial. Escribes una URL, curl envía la solicitud y ves exactamente qué volvió. Eso lo convierte en la primera herramienta a la que recurrir cuando un servicio "no funciona": ¿está arriba?, ¿qué estado devuelve?, ¿qué cabeceras?, ¿cuánto tarda?, ¿es válido el certificado? Este artículo parte de cero y usa un pequeño servidor de pruebas que ejecutas en tu propia máquina, así que cada ejemplo se puede repetir con seguridad y no se toca ningún servicio real.

## Requisitos previos

- Linux o macOS, y una terminal. Windows 10 y posteriores también incluyen un `curl.exe`, pero este artículo usa la sintaxis de shell de Linux y macOS.
- `curl` instalado. Comprueba:

  ```bash
  curl --version | head -1
  ```

  Salida de ejemplo:

  ```text
  curl 8.5.0 (aarch64-unknown-linux-gnu) libcurl/8.5.0 OpenSSL/3.0.13 zlib/1.3 brotli/1.1.0 zstd/1.5.5 libidn2/2.3.7 libpsl/0.21.2 (+libidn2/2.3.7) libssh/0.10.6/openssl/zlib nghttp2/1.59.0 librtmp/2.3 OpenLDAP/2.6.10
  ```

  Tu versión y la lista de bibliotecas serán distintas. Si no se encuentra el comando, instálalo:

  ```bash
  sudo apt install curl       # Debian, Ubuntu

  sudo dnf install curl       # Fedora, RHEL family

  brew install curl           # macOS with Homebrew (macOS already includes a curl)
  ```

  Los ejemplos se ejecutaron en curl 8.5. Algunas opciones (`--json`, `--fail-with-body`, `--output-dir` y `-H @file`) se agregaron en versiones recientes de curl, así que en un curl antiguo pueden faltar. `curl --help all` lista lo que admite tu versión.
- `jq` (opcional) para dar formato al JSON. Tiene su propio artículo; aquí solo se usa para leer respuestas.

  ```bash
  sudo apt install jq         # Debian, Ubuntu
  ```
- `python3` y `openssl` para el servidor de laboratorio de más abajo. La mayoría de los sistemas los tienen.
- No hace falta conexión a internet. Todas las solicitudes van a tu propia máquina.

## Contexto

### Qué hace curl

`curl` (abreviatura de "client URL") transfiere datos hacia o desde un servidor usando una URL. Admite muchos protocolos, pero lo usarás sobre todo para **HTTP** y **HTTPS**. Se ejecuta una vez, imprime el resultado y termina, lo que lo hace ideal para scripts. No muestra páginas ni ejecuta JavaScript: muestra la conversación en bruto.

### Cómo se ve un intercambio HTTP

Un intercambio HTTP es texto plano. El cliente envía una **solicitud** y el servidor devuelve una **respuesta**. Ambas tienen una primera línea, luego **cabeceras** (headers, pares de nombre y valor), luego una línea vacía y por último un **cuerpo** opcional.

```text
┌───────────────┬───────────────────────────────┬─────────────────────────────────────────┐
│               │ Solicitud (lo que curl envía) │ Respuesta (lo que el servidor devuelve) │
╞═══════════════╪═══════════════════════════════╪═════════════════════════════════════════╡
│ Línea inicial │ GET /json HTTP/1.1            │ HTTP/1.0 200 OK                         │
├───────────────┼───────────────────────────────┼─────────────────────────────────────────┤
│ Cabeceras     │ Host: localhost:8080          │ Content-Type: application/json          │
│               │ User-Agent: curl/8.5.0        │ Content-Length: 54                      │
│               │ Accept: */*                   │                                         │
│               │                               │                                         │
├───────────────┼───────────────────────────────┼─────────────────────────────────────────┤
│ Cuerpo        │ (vacío en GET)                │ {"service": "lab", ...}                 │
└───────────────┴───────────────────────────────┴─────────────────────────────────────────┘
```

La línea de la solicitud contiene el **método** (`GET` para leer, `POST` para crear o enviar datos, `PUT` para reemplazar, `DELETE` para eliminar) y la ruta. La línea de la respuesta contiene el **código de estado**, un número que dice cómo fue.

### Qué pasa cuando ejecutas curl

```text
┌───────────────────────────────────────────────────────────────┐
│ (1) curl convierte el nombre en una dirección (DNS)           │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│ (2) curl abre una conexión TCP con el servidor                │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│ (3) En https, curl y el servidor establecen TLS               │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│ (4) curl envía la solicitud: método, ruta, cabeceras, cuerpo  │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│ (5) El servidor envía la respuesta: estado, cabeceras, cuerpo │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│ (6) curl imprime el cuerpo y termina con un código de salida  │
└───────────────────────────────────────────────────────────────┘
```

Volverás a ver estos pasos en la sección de tiempos, donde curl puede informar cuánto tardó cada uno.

### Códigos de estado en una tabla

El primer dígito del código de estado te dice el tipo de resultado:

```text
┌──────────────────┬────────────────────────────┬───────────────────────────────────────────────────┐
│ Rango del código │ Significado                │ Qué hace curl por defecto                         │
╞══════════════════╪════════════════════════════╪═══════════════════════════════════════════════════╡
│ 2xx              │ éxito                      │ imprime el cuerpo, código de salida 0             │
├──────────────────┼────────────────────────────┼───────────────────────────────────────────────────┤
│ 3xx              │ redirección                │ imprime la redirección, la sigue solo con -L      │
├──────────────────┼────────────────────────────┼───────────────────────────────────────────────────┤
│ 4xx              │ tu solicitud es incorrecta │ imprime el cuerpo, código de salida 0 (22 con -f) │
├──────────────────┼────────────────────────────┼───────────────────────────────────────────────────┤
│ 5xx              │ el servidor falló          │ imprime el cuerpo, código de salida 0 (22 con -f) │
└──────────────────┴────────────────────────────┴───────────────────────────────────────────────────┘
```

Dos cosas sorprenden a los principiantes. Primero, **el código de salida de curl no es el estado HTTP**. Por defecto curl tiene éxito (código de salida 0) incluso cuando el servidor responde `404` o `500`, porque la transferencia en sí funcionó. Tienes que pedir un fallo con `-f` o comprobar el estado tú mismo, como se muestra más abajo. Segundo, cuando el cuerpo va a un archivo o a una tubería en lugar de a la pantalla, curl imprime una **tabla de progreso** en el flujo de errores. Es útil cuando descargas un archivo grande y ruido en un script, por eso la mayoría de los scripts agregan `-s`.

## Procedimiento

### Prepara el servidor de laboratorio

Los ejemplos usan un pequeño servidor web escrito en Python. Tiene endpoints que devuelven JSON, redirecciones, códigos de estado, respuestas lentas y más, para que puedas practicar cada caso. Todo se ejecuta en `localhost` y se detiene cuando lo detienes.

1. Crea un directorio de trabajo y guarda este archivo como `server.py` en él.

   ```bash
   mkdir -p ~/curllab && cd ~/curllab
   ```

   ```python
   import json, ssl, sys, time, threading
   from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

   class H(BaseHTTPRequestHandler):
       server_version = "labserver/1.0"
       def log_message(self, *a): pass
       def send(self, code, body=b"", ctype="text/plain", extra=None):
           self.send_response(code)
           self.send_header("Content-Type", ctype)
           self.send_header("Content-Length", str(len(body)))
           for k, v in (extra or {}).items(): self.send_header(k, v)
           self.end_headers()
           if self.command != "HEAD": self.wfile.write(body)
       def body(self):
           n = int(self.headers.get("Content-Length") or 0)
           return self.rfile.read(n).decode() if n else ""
       def route(self):
           p = self.path.split("?")[0]
           if p == "/": return self.send(200, b"hello from the lab server\n")
           if p == "/json": return self.send(200, json.dumps({"service": "lab", "status": "ok", "items": [1, 2, 3]}).encode(), "application/json")
           if p == "/health": return self.send(200, b'{"status":"UP"}\n', "application/json")
           if p == "/redirect": return self.send(302, b"", extra={"Location": "/json"})
           if p.startswith("/status/"): return self.send(int(p.rsplit("/", 1)[1]), f"status {p.rsplit('/',1)[1]}\n".encode())
           if p == "/slow": time.sleep(3); return self.send(200, b"slow reply\n")
           if p == "/headers": return self.send(200, json.dumps(dict(self.headers.items()), indent=1).encode(), "application/json")
           if p == "/echo":
               b = self.body()
               return self.send(200, json.dumps({"method": self.command, "content_type": self.headers.get("Content-Type"), "body": b}).encode(), "application/json")
           if p == "/auth":
               if self.headers.get("Authorization") == "Bearer lab-token-123": return self.send(200, b'{"user":"jdoe"}\n', "application/json")
               return self.send(401, b'{"error":"unauthorized"}\n', "application/json", {"WWW-Authenticate": "Bearer"})
           if p == "/cookie": return self.send(200, f"cookie header: {self.headers.get('Cookie')}\n".encode(), extra={"Set-Cookie": "session=abc123; Path=/"})
           if p == "/flaky":
               global COUNT
               COUNT += 1
               if COUNT % 3: return self.send(503, b"try again\n", extra={"Retry-After": "1"})
               return self.send(200, b"finally ok\n")
           if p == "/file":
               data = b"line one\nline two\nline three\n" * 1000
               hdr = {"Content-Disposition": 'attachment; filename="report.txt"', "Accept-Ranges": "bytes"}
               rng = self.headers.get("Range")
               if rng and rng.startswith("bytes=") and rng.endswith("-"):
                   start = int(rng[6:-1])
                   hdr["Content-Range"] = f"bytes {start}-{len(data)-1}/{len(data)}"
                   return self.send(206, data[start:], "application/octet-stream", hdr)
               return self.send(200, data, "application/octet-stream", hdr)
           return self.send(404, b"not found\n")
       do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = route

   COUNT = 0
   if __name__ == "__main__":
       s1 = ThreadingHTTPServer(("127.0.0.1", 8080), H)
       threading.Thread(target=s1.serve_forever, daemon=True).start()
       if len(sys.argv) > 2:
           s2 = ThreadingHTTPServer(("127.0.0.1", 8443), H)
           ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(sys.argv[1], sys.argv[2])
           s2.socket = ctx.wrap_socket(s2.socket, server_side=True)
           threading.Thread(target=s2.serve_forever, daemon=True).start()
       while True: time.sleep(3600)
   ```

2. Crea un certificado autofirmado desechable para la parte de HTTPS y luego inicia el servidor en segundo plano. Escucha en el puerto 8080 (HTTP) y 8443 (HTTPS), solo en tu propia máquina.

   ```bash
   openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 30 -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost"

   python3 server.py cert.pem key.pem &
   ```

   El comando `openssl` imprime unas pocas líneas de progreso. El `&` al final del segundo comando mantiene el servidor ejecutándose en segundo plano.

3. Comprueba que responde.

   ```bash
   curl -s localhost:8080/
   ```

   Salida de ejemplo:

   ```text
   hello from the lab server
   ```

   Cuando termines todo el artículo, detén el servidor con `pkill -f server.py`.

### Haz tu primera solicitud

1. Obtén una página. El cuerpo se imprime en la pantalla.

   ```bash
   curl -s localhost:8080/json
   ```

   Salida de ejemplo:

   ```text
   {"service": "lab", "status": "ok", "items": [1, 2, 3]}
   ```

   La opción `-s` (silent) oculta el medidor de progreso. La usarás en casi todos los ejemplos de aquí.

2. Muestra las **cabeceras de la respuesta** junto con el cuerpo con `-i`.

   ```bash
   curl -si localhost:8080/json
   ```

   Salida de ejemplo:

   ```text
   HTTP/1.0 200 OK
   Server: labserver/1.0 Python/3.12.3
   Date: Thu, 26 Nov 2026 07:10:55 GMT
   Content-Type: application/json
   Content-Length: 54

   {"service": "lab", "status": "ok", "items": [1, 2, 3]}
   ```

   La primera línea contiene el estado (`200 OK`). El servidor de laboratorio responde con HTTP/1.0 porque es lo que habla el servidor simple de Python; los servidores reales normalmente responden HTTP/1.1 o HTTP/2.

3. Pide **solo las cabeceras** con `-I`. curl envía una solicitud `HEAD`, que es una forma barata de comprobar que algo está arriba.

   ```bash
   curl -sI localhost:8080/json
   ```

   Salida de ejemplo:

   ```text
   HTTP/1.0 200 OK
   Server: labserver/1.0 Python/3.12.3
   Date: Thu, 26 Nov 2026 07:10:55 GMT
   Content-Type: application/json
   Content-Length: 54

   ```

4. Da formato al JSON con `jq`, o elige un solo campo.

   ```bash
   curl -s localhost:8080/json | jq .

   curl -s localhost:8080/json | jq -r '.items[]'
   ```

   Salida de ejemplo:

   ```text
   {
     "service": "lab",
     "status": "ok",
     "items": [
       1,
       2,
       3
     ]
   }
   1
   2
   3
   ```

5. Mira toda la conversación con `-v` (verbose). Es la opción de depuración más útil. El comando de abajo conserva las primeras 20 líneas.

   ```bash
   curl -sv localhost:8080/json 2>&1 | head -20
   ```

   Salida de ejemplo:

   ```text
   * Host localhost:8080 was resolved.
   * IPv6: ::1
   * IPv4: 127.0.0.1
   *   Trying [::1]:8080...
   * connect to ::1 port 8080 from ::1 port 56320 failed: Connection refused
   *   Trying 127.0.0.1:8080...
   * Connected to localhost (127.0.0.1) port 8080
   > GET /json HTTP/1.1
   > Host: localhost:8080
   > User-Agent: curl/8.5.0
   > Accept: */*
   > 
   * HTTP 1.0, assume close after body
   < HTTP/1.0 200 OK
   < Server: labserver/1.0 Python/3.12.3
   < Date: Thu, 26 Nov 2026 07:10:55 GMT
   < Content-Type: application/json
   < Content-Length: 54
   < 
   { [54 bytes data]
   ```

   Lee los marcadores: las líneas que empiezan con `*` son notas propias de curl, las líneas que empiezan con `>` son lo que curl **envió**, y las líneas que empiezan con `<` son lo que el servidor **devolvió**. La línea `Connection refused` es inofensiva: el nombre `localhost` tiene una dirección IPv6 (`::1`) y una dirección IPv4 (`127.0.0.1`), curl probó primero IPv6, y el servidor de laboratorio solo escucha en IPv4, así que curl pasó a la otra y se conectó. El `2>&1` mezcla las notas de curl (que van al flujo de errores) en la tubería para que `head` pueda recortarlas.

### Opciones comunes

```text
┌──────────────┬──────────────────────────────────────────────┬────────────────────────────┐
│ Opción       │ Qué hace                                     │ Ejemplo                    │
╞══════════════╪══════════════════════════════════════════════╪════════════════════════════╡
│ -s           │ silencioso: sin medidor de progreso          │ curl -s URL                │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -S           │ con -s, sigue mostrando los errores          │ curl -sS URL               │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -i           │ muestra cabeceras de la respuesta y cuerpo   │ curl -i URL                │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -I           │ solo cabeceras (solicitud HEAD)              │ curl -I URL                │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -v           │ detallado: muestra todo el intercambio       │ curl -v URL                │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -o FILE      │ guarda el cuerpo en FILE                     │ curl -o out.txt URL        │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -O           │ guarda con el nombre de archivo remoto       │ curl -O URL                │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -L           │ sigue las redirecciones                      │ curl -L URL                │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -d DATA      │ envía DATA en el cuerpo de un POST           │ curl -d 'a=1' URL          │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ --json DATA  │ envía JSON con las cabeceras correctas       │ curl --json '{"a":1}' URL  │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -X METHOD    │ elige el método HTTP                         │ curl -X DELETE URL         │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -H HEADER    │ agrega una cabecera a la solicitud           │ curl -H 'X-Id: 7' URL      │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -u USER:PASS │ autenticación HTTP básica                    │ curl -u jdoe URL           │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -f           │ falla con salida 22 en 4xx y 5xx             │ curl -f URL                │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -w FORMAT    │ imprime detalles después de la transferencia │ curl -w '%{http_code}' URL │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ --max-time N │ se rinde después de N segundos               │ curl --max-time 5 URL      │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ --retry N    │ reintenta N veces los fallos transitorios    │ curl --retry 3 URL         │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -b / -c FILE │ envía / guarda cookies                       │ curl -c jar.txt URL        │
├──────────────┼──────────────────────────────────────────────┼────────────────────────────┤
│ -C -         │ reanuda una descarga parcial                 │ curl -C - -O URL           │
└──────────────┴──────────────────────────────────────────────┴────────────────────────────┘
```

Cada opción corta se puede combinar: `-sS`, `-sSf` y `-sL` son comunes. Pon entre comillas cualquier URL que contenga `&`, `?` o `*`, porque la shell los trata como caracteres especiales.

### Revisa los códigos de estado y los códigos de salida

1. Imprime solo el código de estado. `-o /dev/null` descarta el cuerpo, y `-w` (write-out) imprime un formato después de la transferencia.

   ```bash
   curl -s -o /dev/null -w '%{http_code}\n' localhost:8080/health

   curl -s -o /dev/null -w '%{http_code}\n' localhost:8080/status/404
   ```

   Salida de ejemplo:

   ```text
   200
   404
   ```

2. Mira el código de salida que devuelve curl cuando el servidor responde `404`.

   ```bash
   curl -s localhost:8080/status/404; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   status 404
   exit=0
   ```

   curl tuvo éxito, porque el servidor respondió. Un script que solo revise el código de salida pensaría que todo está bien.

3. Agrega `-f` (fail) para que los errores HTTP se conviertan en un fallo.

   ```bash
   curl -sf localhost:8080/status/404; echo "exit=$?"

   curl -sSf localhost:8080/status/404; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   exit=22
   curl: (22) The requested URL returned error: 404
   exit=22
   ```

   El código de salida 22 significa "error HTTP". Con solo `-sf`, curl guarda silencio al respecto. Con `-sSf` imprime el mensaje de error y sigue ocultando el medidor de progreso. Esta combinación `-sSf` es la estándar para scripts.

4. Si también quieres el cuerpo de la respuesta de error, usa `--fail-with-body`.

   ```bash
   curl -sS --fail-with-body localhost:8080/status/503; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   curl: (22) The requested URL returned error: 503
   status 503
   exit=22
   ```

   El mensaje de error va al flujo de errores y el cuerpo a la salida normal, así que su orden en la pantalla puede variar.

5. Aprende los otros códigos de salida que encontrarás. Los fallos de curl que ocurren antes de cualquier respuesta HTTP tienen sus propios números:

   ```text
   ┌──────────────────┬────────────────────────────────────────┬──────────────────────────────────────────────────┐
   │ Código de salida │ Significado                            │ Mensaje de ejemplo                               │
   ╞══════════════════╪════════════════════════════════════════╪══════════════════════════════════════════════════╡
   │ 0                │ la transferencia funcionó              │ (ninguno)                                        │
   ├──────────────────┼────────────────────────────────────────┼──────────────────────────────────────────────────┤
   │ 6                │ no se pudo resolver el nombre del host │ Could not resolve host: no-such-host.invalid     │
   ├──────────────────┼────────────────────────────────────────┼──────────────────────────────────────────────────┤
   │ 7                │ no se pudo conectar al puerto          │ Failed to connect to localhost port 9            │
   ├──────────────────┼────────────────────────────────────────┼──────────────────────────────────────────────────┤
   │ 22               │ error HTTP (solo con -f)               │ The requested URL returned error: 404            │
   ├──────────────────┼────────────────────────────────────────┼──────────────────────────────────────────────────┤
   │ 28               │ tiempo de espera agotado               │ Operation timed out after 1003 milliseconds      │
   ├──────────────────┼────────────────────────────────────────┼──────────────────────────────────────────────────┤
   │ 60               │ certificado no confiable               │ SSL certificate problem: self-signed certificate │
   └──────────────────┴────────────────────────────────────────┴──────────────────────────────────────────────────┘
   ```

   Mira tres de ellos en acción:

   ```bash
   curl -sS --max-time 1 localhost:8080/slow; echo "exit=$?"

   curl -sS localhost:9; echo "exit=$?"

   curl -sS http://no-such-host.invalid/; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   curl: (28) Operation timed out after 1003 milliseconds with 0 bytes received
   exit=28

   curl: (7) Failed to connect to localhost port 9 after 0 ms: Couldn't connect to server
   exit=7

   curl: (6) Could not resolve host: no-such-host.invalid
   exit=6
   ```

   Cada mensaje te dice dónde mirar: un timeout apunta a un servidor lento o bloqueado, "failed to connect" a un puerto equivocado o a un servicio caído, y "could not resolve host" a un error de escritura o a un problema de DNS.

### Sigue las redirecciones

Una redirección (`3xx`) le dice al cliente que pregunte en otro lugar. curl no la sigue a menos que pases `-L`.

1. Mira la redirección y luego síguela.

   ```bash
   curl -si localhost:8080/redirect

   curl -sL localhost:8080/redirect
   ```

   Salida de ejemplo:

   ```text
   HTTP/1.0 302 Found
   Server: labserver/1.0 Python/3.12.3
   Date: Thu, 26 Nov 2026 07:10:55 GMT
   Content-Type: text/plain
   Content-Length: 0
   Location: /json

   {"service": "lab", "status": "ok", "items": [1, 2, 3]}
   ```

   La cabecera `Location` dice adónde ir. Con `-L`, curl hizo la segunda solicitud por sí mismo.

2. Averigua dónde terminaste y cuántos saltos hizo falta dar.

   ```bash
   curl -sL -o /dev/null -w '%{url_effective} %{num_redirects}\n' localhost:8080/redirect
   ```

   Salida de ejemplo:

   ```text
   http://localhost:8080/json 1
   ```

### Envía datos: POST, PUT y DELETE

1. Envía un formulario con `-d`. curl cambia a `POST` por sí mismo y etiqueta los datos como un formulario.

   ```bash
   curl -s -d 'name=lab&size=3' localhost:8080/echo
   ```

   Salida de ejemplo:

   ```text
   {"method": "POST", "content_type": "application/x-www-form-urlencoded", "body": "name=lab&size=3"}
   ```

2. Envía JSON con `--json`, que establece el tipo de contenido por ti. Pon el JSON entre comillas simples para que la shell no toque las comillas dobles.

   ```bash
   curl -s --json '{"name":"lab","size":3}' localhost:8080/echo
   ```

   Salida de ejemplo:

   ```text
   {"method": "POST", "content_type": "application/json", "body": "{\"name\":\"lab\",\"size\":3}"}
   ```

   En un curl más antiguo, haz lo mismo con `-H` y `-d`:

   ```bash
   curl -s -H 'Content-Type: application/json' -d '{"name":"lab"}' localhost:8080/echo | jq .
   ```

   Salida de ejemplo:

   ```text
   {
     "method": "POST",
     "content_type": "application/json",
     "body": "{\"name\":\"lab\"}"
   }
   ```

3. Lee el cuerpo desde un archivo poniendo `@` antes del nombre del archivo. Es útil para documentos JSON grandes.

   ```bash
   printf '{"name":"from-file"}\n' > body.json

   curl -s -H 'Content-Type: application/json' -d @body.json localhost:8080/echo | jq -r .body
   ```

   Salida de ejemplo:

   ```text
   {"name":"from-file"}
   ```

4. Elige otro método con `-X`.

   ```bash
   curl -s -X PUT -d 'x=1' localhost:8080/echo

   curl -s -X DELETE -o /dev/null -w '%{http_code}\n' localhost:8080/echo
   ```

   Salida de ejemplo:

   ```text
   {"method": "PUT", "content_type": "application/x-www-form-urlencoded", "body": "x=1"}
   200
   ```

   Usa `-X` solo para métodos distintos del que curl elegiría: `-d` ya significa `POST`, y `-X POST` en una solicitud `GET` simple es un error común.

5. Construye una cadena de consulta de forma segura con `-G` y `--data-urlencode`. curl codifica los espacios y los caracteres especiales por ti.

   ```bash
   curl -s -G --data-urlencode 'q=hello world & more' -o /dev/null -w '%{url_effective}\n' localhost:8080/echo
   ```

   Salida de ejemplo:

   ```text
   http://localhost:8080/echo?q=hello+world+%26+more
   ```

6. Pon siempre entre comillas una URL que tenga `&`. Sin comillas, la shell corta la línea en el `&` y ejecuta la primera parte en segundo plano.

   ```bash
   curl -s -o /dev/null -w '%{url_effective}\n' localhost:8080/echo?a=1&b=2

   curl -s -o /dev/null -w '%{url_effective}\n' 'localhost:8080/echo?a=1&b=2'
   ```

   Salida de ejemplo:

   ```text
   http://localhost:8080/echo?a=1
   http://localhost:8080/echo?a=1&b=2
   ```

   En el primer comando, el servidor nunca recibió `b=2`. La shell lo convirtió en una asignación de variable aparte.

### Cabeceras y autenticación

1. Agrega una cabecera con `-H`. El servidor de laboratorio tiene un endpoint que devuelve las cabeceras que recibió.

   ```bash
   curl -s -H 'X-Request-Id: abc-123' localhost:8080/headers | jq -r 'to_entries[] | "\(.key): \(.value)"'
   ```

   Salida de ejemplo:

   ```text
   Host: localhost:8080
   User-Agent: curl/8.5.0
   Accept: */*
   X-Request-Id: abc-123
   ```

   curl agregó `Host`, `User-Agent` y `Accept` por sí mismo. Una cabecera personalizada como `X-Request-Id` es la forma de pasar un ID o una bandera a un servicio.

2. Llama a un endpoint protegido sin token y con un **token bearer**, una forma común en que las APIs autentican.

   ```bash
   curl -si localhost:8080/auth | head -1

   curl -s localhost:8080/auth

   curl -s -H 'Authorization: Bearer lab-token-123' localhost:8080/auth
   ```

   Salida de ejemplo:

   ```text
   HTTP/1.0 401 Unauthorized
   {"error":"unauthorized"}
   {"user":"jdoe"}
   ```

   `401` significa "¿quién eres?". El token en la cabecera `Authorization` lo responde.

3. Conoce lo que envía realmente la **autenticación básica**. `-u user:password` pone las credenciales en una cabecera, codificadas con base64.

   ```bash
   curl -s -u jdoe:ChangeMe localhost:8080/headers | jq -r .Authorization
   
   echo 'amRvZTpDaGFuZ2VNZQ==' | base64 -d; echo
   ```

   Salida de ejemplo:

   ```text
   Basic amRvZTpDaGFuZ2VNZQ==
   jdoe:ChangeMe
   ```

   base64 no es cifrado. Cualquiera que pueda ver la solicitud puede leer la contraseña, así que la autenticación básica solo debe usarse sobre HTTPS.

4. Mantén los secretos fuera de tu línea de comandos. Todo lo que escribes en el comando se guarda en el historial de tu shell y es visible para otros usuarios en la lista de procesos mientras curl se ejecuta.

   ```bash
   TOKEN=lab-token-123

   curl -s -H "Authorization: Bearer $TOKEN" --limit-rate 1 --max-time 3 -o /dev/null localhost:8080/file &

   sleep 1

   ps -eo args | grep '[c]url -s -H'
   ```

   Salida de ejemplo:

   ```text
   curl -s -H Authorization: Bearer lab-token-123 --limit-rate 1 --max-time 3 -o /dev/null localhost:8080/file
   ```

   La shell expandió `$TOKEN` antes de que curl arrancara, así que el token está en la lista de procesos. Pon la cabecera en un archivo que solo tú puedas leer, y dile a curl que lo lea:

   ```bash
   printf 'Authorization: Bearer lab-token-123\n' > auth.hdr

   chmod 600 auth.hdr

   curl -s -H @auth.hdr localhost:8080/auth
   ```

   Salida de ejemplo:

   ```text
   {"user":"jdoe"}
   ```

   Ahora el token no aparece en ninguna línea de comandos. En los pipelines, toma el valor del almacén de secretos de tu sistema de CI, escríbelo en un archivo temporal con permisos restringidos y nunca lo imprimas en los logs.

### Tiempos, límites de tiempo y reintentos

1. Mide dónde se va el tiempo. Las variables de `-w` corresponden a los pasos de la sección Contexto.

   ```text
   ┌──────┬────────────────────────────────────────┬────────────────────┐
   │ Paso │ Qué ocurre                             │ Variable de -w     │
   ╞══════╪════════════════════════════════════════╪════════════════════╡
   │ (1)  │ El nombre se resolvió a una dirección  │ time_namelookup    │
   ├──────┼────────────────────────────────────────┼────────────────────┤
   │ (2)  │ Conexión TCP abierta                   │ time_connect       │
   ├──────┼────────────────────────────────────────┼────────────────────┤
   │ (3)  │ Negociación TLS terminada (solo https) │ time_appconnect    │
   ├──────┼────────────────────────────────────────┼────────────────────┤
   │ (4)  │ Llega el primer byte de la respuesta   │ time_starttransfer │
   ├──────┼────────────────────────────────────────┼────────────────────┤
   │ (5)  │ Se recibió el último byte              │ time_total         │
   └──────┴────────────────────────────────────────┴────────────────────┘
   ```

   ```bash
   curl -s -o /dev/null -w 'dns %{time_namelookup}s\nconnect %{time_connect}s\nfirstbyte %{time_starttransfer}s\ntotal %{time_total}s\n' localhost:8080/slow
   ```

   Salida de ejemplo:

   ```text
   dns 0.000012s
   connect 0.000104s
   firstbyte 3.000890s
   total 3.000954s
   ```

   El nombre y la conexión tardaron microsegundos, pero el primer byte llegó después de tres segundos. Así que el retraso está en el trabajo del servidor, no en la red. El endpoint `/slow` espera tres segundos a propósito.

2. Agrega el paso de TLS para una solicitud HTTPS (la opción `--cacert` se explica en la sección siguiente).

   ```bash
   curl -s -o /dev/null --cacert cert.pem -w 'dns %{time_namelookup}s\nconnect %{time_connect}s\ntls %{time_appconnect}s\nfirstbyte %{time_starttransfer}s\ntotal %{time_total}s\n' https://localhost:8443/health
   ```

   Salida de ejemplo:

   ```text
   dns 0.000011s
   connect 0.000125s
   tls 0.002444s
   firstbyte 0.002852s
   total 0.002883s
   ```

3. Nunca dejes que un script espere para siempre. Pon un límite a la conexión (`--connect-timeout`) y a toda la transferencia (`--max-time`).

   ```bash
   curl -sS --connect-timeout 1 -o /dev/null http://192.0.2.1:81/; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   curl: (28) Failed to connect to 192.0.2.1 port 81 after 1001 ms: Timeout was reached
   exit=28
   ```

   (La dirección `192.0.2.1` está reservada para documentación, así que nada responde ahí.)

4. Reintenta los fallos transitorios con `--retry`. El endpoint `/flaky` responde `503` dos veces y luego `200`. curl reintenta ante un `503` y espera el tiempo indicado en la cabecera `Retry-After`.

   ```bash
   curl --retry 3 --retry-delay 1 -sS localhost:8080/flaky; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   try again
   try again
   finally ok
   exit=0
   ```

   Por defecto curl reintenta solo los errores transitorios, como los timeouts y los `408`, `429`, `500`, `502`, `503` y `504`. No reintenta una conexión rechazada a menos que agregues `--retry-connrefused`.

### Descarga archivos

1. Guarda el cuerpo en un archivo que tú nombres con `-o`.

   ```bash
   mkdir -p dl

   curl -s -o dl/copy.txt localhost:8080/file

   ls -l dl/copy.txt | awk '{print $5, $9}'

   head -2 dl/copy.txt
   ```

   Salida de ejemplo:

   ```text
   29000 dl/copy.txt
   line one
   line two
   ```

2. Usa el nombre de la URL con `-O`, o el nombre que sugiere el servidor con `-O -J`. Ejecútalo dentro de un directorio de tu elección, o usa `--output-dir`.

   ```bash
   cd dl

   curl -sOJ localhost:8080/file

   curl -sO localhost:8080/health

   cd ..

   curl -s --output-dir dl -o by-dir.txt localhost:8080/health

   ls dl
   ```

   Salida de ejemplo:

   ```text
   by-dir.txt
   copy.txt
   health
   report.txt
   ```

   `report.txt` vino de la cabecera `Content-Disposition` del servidor, `health` de la última parte de la URL.

3. **Reanuda** una descarga interrumpida con `-C -`. El primer comando se corta a los dos segundos por `--max-time` (y se ralentiza a propósito), el segundo continúa desde donde quedó.

   ```bash
   curl -s --limit-rate 5k --max-time 2 -o dl/part.bin localhost:8080/file; echo "exit=$?"

   ls -l dl/part.bin | awk '{print $5}'

   curl -s -C - -o dl/part.bin localhost:8080/file; echo "exit=$?"

   ls -l dl/part.bin | awk '{print $5}'

   cmp dl/part.bin dl/copy.txt && echo identical
   ```

   Salida de ejemplo:

   ```text
   exit=28
   15126
   exit=0
   29000
   identical
   ```

   Reanudar funciona solo cuando el servidor admite solicitudes por rango. La primera ejecución terminó con el código de salida 28 (timeout) después de 15126 bytes; la segunda agregó el resto, y `cmp` confirmó que el archivo es idéntico a una descarga completa.

4. Después de una descarga, **verifícala**. Compara la suma de verificación con la que te da el publicador.

   ```bash
   sha256sum dl/copy.txt | cut -c1-16
   ```

   Salida de ejemplo:

   ```text
   1ff2327bc33aca7a
   ```

   (El comando imprime el hash completo; aquí solo se conservan sus primeros 16 caracteres.)

### Cookies

Un servidor puede establecer una cookie para recordar una sesión. curl guarda las cookies en un archivo solo si lo pides: `-c` las guarda, `-b` las envía.

```bash
curl -s -c jar.txt localhost:8080/cookie

curl -s -b jar.txt localhost:8080/cookie
```

Salida de ejemplo:

```text
cookie header: None
cookie header: session=abc123
```

La primera solicitud no tenía cookie. El servidor estableció `session`, curl la guardó en `jar.txt`, y la segunda solicitud la envió de vuelta.

### HTTPS y certificados

1. Llama al endpoint HTTPS del servidor de laboratorio. Su certificado es autofirmado, así que curl se niega a confiar en él.

   ```bash
   curl -sS https://localhost:8443/health; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   curl: (60) SSL certificate problem: self-signed certificate
   ...
   exit=60
   ```

   (Después de la primera línea sigue un texto de ayuda más largo; aquí se recorta.) Esto es curl haciendo su trabajo: no hablará con un servidor que no puede verificar.

2. Dile a curl en qué certificado confiar, con `--cacert`.

   ```bash
   curl -sS --cacert cert.pem https://localhost:8443/health
   ```

   Salida de ejemplo:

   ```text
   {"status":"UP"}
   ```

   En la vida real apuntas `--cacert` al archivo de CA de tu organización, no al certificado de un solo servidor.

3. Mira los detalles de TLS con `-v`. Las líneas de abajo son las que vale la pena leer.

   ```bash
   curl -sv --cacert cert.pem https://localhost:8443/health 2>&1 | grep -E "SSL connection|SSL certificate verify|subject:|issuer:|expire date"
   ```

   Salida de ejemplo:

   ```text
   * SSL connection using TLSv1.3 / TLS_AES_256_GCM_SHA384 / X25519 / RSASSA-PSS
   *  subject: CN=localhost
   *  expire date: Dec 26 07:10:11 2026 GMT
   *  issuer: CN=localhost
   *  SSL certificate verify ok.
   ```

   Ves la versión del protocolo, a quién se emitió el certificado (`subject`) y quién lo emitió (`issuer`), cuándo vence y si la verificación pasó. Un certificado a punto de vencer es una causa clásica de caídas.

4. Prueba un servicio **antes de que el DNS apunte a él**. `--resolve` hace que curl use una dirección que tú eliges para un nombre, sin tocar `/etc/hosts`. El servidor sigue recibiendo la cabecera `Host` correcta.

   ```bash
   curl -s --resolve app.example.com:8080:127.0.0.1 http://app.example.com:8080/headers | jq -r .Host
   ```

   Salida de ejemplo:

   ```text
   app.example.com:8080
   ```

   También puedes mantener la URL tal cual y solo establecer la cabecera con `-H 'Host: app.example.com'`. Eso funciona para HTTP simple; para HTTPS prefiere `--resolve`, porque el nombre también se usa en la negociación TLS.

### Usa curl en scripts y pipelines

En un script, nadie mira la pantalla. Haz que curl sea **silencioso, estricto y acotado**: `-sS` para ocultar el medidor pero conservar los errores, `-f` para fallar ante errores HTTP, y un límite de tiempo.

1. Espera hasta que un servicio esté listo. Este bucle prueba una URL de salud varias veces y termina con un estado claro.

   ```bash
   #!/bin/bash
   # usage: wait-for.sh URL [tries]
   url=$1; tries=${2:-5}
   for i in $(seq 1 "$tries"); do
     if curl -fsS --max-time 2 -o /dev/null "$url" 2>/dev/null; then
       echo "up after $i try(ies)"; exit 0
     fi
     echo "try $i: not ready"; sleep 1
   done
   echo "gave up after $tries tries" >&2; exit 1
   ```

   Guárdalo como `wait-for.sh`, hazlo ejecutable con `chmod +x wait-for.sh` y pruébalo contra el servidor en ejecución y contra un puerto donde nada escucha:

   ```bash
   ./wait-for.sh http://localhost:8080/health; echo "exit=$?"

   ./wait-for.sh http://localhost:8081/health 3; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   up after 1 try(ies)
   exit=0
   try 1: not ready
   try 2: not ready
   try 3: not ready
   gave up after 3 tries
   exit=1
   ```

   El código de salida del script (0 o 1) es lo que un paso de pipeline usa para continuar o detenerse.

2. Deja que curl haga la espera con sus propias opciones. `--retry-connrefused` también reintenta una conexión rechazada.

   ```bash
   curl -fsS --retry 2 --retry-delay 1 --retry-connrefused -o /dev/null localhost:8081/health; echo "exit=$?"
   ```

   Salida de ejemplo:

   ```text
   curl: (7) Failed to connect to localhost port 8081 after 0 ms: Couldn't connect to server
   curl: (7) Failed to connect to localhost port 8081 after 0 ms: Couldn't connect to server
   curl: (7) Failed to connect to localhost port 8081 after 0 ms: Couldn't connect to server
   exit=7
   ```

   Tres intentos (el primero más dos reintentos), con un segundo de diferencia, y luego un fallo con el código de salida 7.

3. Revisa un código de estado y decide en el script.

   ```bash
   code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 localhost:8080/health)

   [ "$code" = "200" ] && echo "healthy" || echo "unhealthy ($code)"
   ```

   Usa esta forma cuando necesites tratar códigos específicos de manera distinta (por ejemplo, aceptar `200` y `204`).

### Ejemplos prácticos de DevOps

Estos necesitan un endpoint real, así que no se muestra salida. Reemplaza las URL de ejemplo y mantén los tokens fuera de la línea de comandos como se describió arriba.

```bash
# Health check that fails the pipeline step on any HTTP error
curl -fsS --max-time 10 https://service.example.com/health

# Read the headers only: is it cached, what server, what content type?
curl -sI https://www.example.com/

# Call an API with a token from a protected header file and format the answer
curl -fsS -H @auth.hdr https://api.example.com/v1/items | jq '.items | length'

# Trigger a deployment webhook with a JSON payload from a file
curl -fsS --json @payload.json https://hooks.example.com/deploy

# Download a release and verify it
curl -fsSLO https://downloads.example.com/tool-1.2.3.tar.gz

sha256sum -c tool-1.2.3.tar.gz.sha256

# Time a request, show only the numbers
curl -s -o /dev/null -w '%{http_code} %{time_total}s\n' https://service.example.com/
```

### Solución de problemas de una solicitud que falla

Ve del síntoma a la comprobación:

- **Código de salida 6:** el nombre no se resuelve. Revisa la ortografía, el DNS y `/etc/hosts`.
- **Código de salida 7:** nada responde en ese puerto. Revisa que el servicio esté en marcha, el puerto y un firewall.
- **Código de salida 28:** un timeout. Compara los tiempos de `-w` para ver si lo lento es la conexión o la respuesta del servidor.
- **Código de salida 60:** el certificado no es confiable. Revisa el emisor y la cadena con `-v`, y el reloj de la máquina.
- **Estado `401` o `403`:** la solicitud llegó al servicio pero no está permitida. Revisa el token, el nombre de la cabecera y los derechos del usuario.
- **Estado `404`:** la ruta es incorrecta o el elemento no existe. Revisa la URL con `-v`.
- **Estado `5xx`:** el servidor falló. Mira los logs del servidor, y reintenta con `--retry` si es intermitente.
- **Nada tiene sentido:** ejecuta de nuevo con `-v` y lee las líneas `>` y `<`. Muestran exactamente qué se envió y qué se recibió.

## Verificación

Ejecuta esto contra el servidor de laboratorio. Cada uno debería imprimir el resultado esperado.

```bash
curl -s -o /dev/null -w '%{http_code}\n' localhost:8080/health

curl -s -o /dev/null -w '%{http_code}\n' localhost:8080/auth

curl -s -H 'Authorization: Bearer lab-token-123' localhost:8080/auth

curl -sSf localhost:8080/status/404; echo "exit=$?"

curl -s --cacert cert.pem https://localhost:8443/health
```

Salida de ejemplo:

```text
200
401
{"user":"jdoe"}
curl: (22) The requested URL returned error: 404
exit=22
{"status":"UP"}
```

Si obtienes esto, puedes leer un código de estado, enviar una cabecera, distinguir un error HTTP de un error de curl y llamar a un endpoint HTTPS con un certificado de confianza. Detén el servidor de laboratorio cuando termines:

```bash
pkill -f server.py
```

## Advertencias

- **Los secretos en la línea de comandos no son secretos.** Van al historial de la shell y a la lista de procesos. Usa un archivo de cabeceras con `chmod 600`, un archivo `.netrc` o el mecanismo de secretos de tu sistema de CI, y mantén los tokens fuera de los logs.
- **No desactives la verificación de certificados.** La opción `-k` (`--insecure`) hace que curl acepte cualquier certificado, lo que elimina la protección que da HTTPS. Si un certificado falla, arregla la confianza con `--cacert` o arregla el certificado; usa `-k` solo para una comprobación rápida en una máquina de pruebas desechable.
- **No canalices descargas directamente a una shell.** Un comando como `curl URL | sh` ejecuta lo que envíe el servidor, con tus derechos. Descarga el archivo, léelo, comprueba su suma de verificación y luego ejecútalo.
- **`-L` sigue las redirecciones adonde lleven.** Limítalo con `--max-redirs N` (curl termina con el código 47 cuando se alcanza el límite), y para solicitudes sensibles considera `--proto =https` para que una redirección no pueda degradarse a HTTP simple.
- **Un código de estado no es un código de salida.** Sin `-f`, curl termina con 0 ante un `404` y un `500`. Usa `-f`, `--fail-with-body` o `-w '%{http_code}'` en los scripts.
- **`-s` también oculta los errores.** Usa `-sS` para que los fallos sigan imprimiendo un mensaje.
- **Pon entre comillas tus URL y tu JSON.** La shell trata de forma especial `&`, `?`, `*` y `"`. Las comillas simples alrededor de la URL y del JSON evitan sorpresas.
- **`-X POST` suele ser innecesario.** `-d` y `--json` ya hacen un POST. Forzar un método puede romper las redirecciones y confundir a los servidores.
- **La autenticación básica está codificada, no cifrada.** Úsala solo sobre HTTPS.
- **Los scripts necesitan límites.** Define siempre `--max-time` o `--connect-timeout`, para que un servidor colgado no cuelgue tu pipeline.
- **El servidor de laboratorio es solo para aprender.** No tiene seguridad real y deja de responder cuando lo detienes. Nunca lo expongas más allá de tu máquina.
- **Las opciones cambian entre versiones.** Revisa `curl --version` y `curl --help all` cuando se rechace una opción.

## Referencias

- Proyecto curl: https://github.com/curl/curl
- Manual de `curl(1)`: https://manpages.ubuntu.com/manpages/noble/man1/curl.1.html
- Semántica de HTTP (métodos y códigos de estado), RFC 9110: https://www.rfc-editor.org/rfc/rfc9110
- Descripción general de HTTP: https://developer.mozilla.org/en-US/docs/Web/HTTP
- Códigos de estado HTTP: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status

[Return to main page]({{site.baseurl}}/)
