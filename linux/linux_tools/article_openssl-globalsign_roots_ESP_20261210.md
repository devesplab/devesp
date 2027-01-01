---

layout: default
title: openssl raíz de GlobalSign
permalink: /openssl-glogalsig-shell/
parent: Herramientas y Utilidades
grand_parent: Linux
has_children: false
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

## Verificar las CA raíz de GlobalSign (R46 y E46) con OpenSSL

<!-- Thu 2026Dec10 14:50:00 PST  
Tags ......: openssl, tls, certificates, ca-certificates, globalsign, trust-store, java, keytool, docker, howto  
Aplica a : OpenSSL 3.x en Ubuntu 24.04, OpenSSL (LibreSSL 3.3) en macOS, OpenJDK 21 (los comandos se probaron en estas versiones)   -->

Recetario para comprobar que los certificados raíz GlobalSign Root R46 y E46 están en el almacén de confianza de un sistema: en Linux, en macOS, en el almacén de claves de Java y en contenedores Docker. Incluye cómo leer la huella digital, cómo agregar una CA raíz que falte y cómo ver qué cadena presenta un servidor HTTPS en vivo.

## Requisitos previos

- `openssl` en todos los sistemas. Para el método recomendado en Ubuntu hace falta además `p11-kit` (trae el comando `trust`).
- `keytool` (viene con cualquier JDK) para la Receta 4 y el paso de Java de la Receta 6.
- `docker`, solo para las Recetas 5 y 7.
- `sudo` en las recetas que modifican el almacén de confianza (6 y 7).
- Acceso HTTPS saliente, solo para la Receta 8.

## Contexto

### Por qué `grep` falla con los archivos de certificados

Puede resultar tentador usar `grep` para buscar "GlobalSign Root R46" directamente en el paquete de CA (`ca-certificates.crt`) o en los certificados individuales. No funciona: los archivos de certificado (`.crt`, `.pem`) están **codificados en Base64**, no son texto plano. El nombre legible del certificado está dentro del bloque codificado. El paquete de CA es además una concatenación de muchos de esos bloques.

```bash
grep "GlobalSign Root R46" /etc/ssl/certs/ca-certificates.crt
```

El comando no imprime nada y termina con código de salida 1. Hay que **decodificar el certificado primero** con `openssl x509`, y buscar en la salida decodificada:

```bash
openssl x509 -in /usr/share/ca-certificates/mozilla/GlobalSign_Root_R46.crt \
  -noout -subject
```

Salida de ejemplo:

```text
subject=C = BE, O = GlobalSign nv-sa, CN = GlobalSign Root R46
```

### Huellas digitales de referencia

Usa estos valores para comprobar la autenticidad en cualquier sistema. Las huellas y las fechas coincidieron con lo que mostró OpenSSL en Ubuntu 24.04 y con lo que mostró el Llavero del Sistema de macOS.

```text
┌─────────────────────┬──────────────┬──────────────┬─────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Certificado         │ Válido desde │ Válido hasta │ Huella SHA256                                                                                   │
╞═════════════════════╪══════════════╪══════════════╪═════════════════════════════════════════════════════════════════════════════════════════════════╡
│ GlobalSign Root R46 │ Mar 20 2019  │ Mar 20 2046  │ 4F:A3:12:6D:8D:3A:11:D1:C4:85:5A:4F:80:7C:BA:D6:CF:91:9D:3A:5A:88:B0:3B:EA:2C:63:72:D9:3C:40:C9 │
├─────────────────────┼──────────────┼──────────────┼─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ GlobalSign Root E46 │ Mar 20 2019  │ Mar 20 2046  │ CB:B9:C4:4D:84:B8:04:3E:10:50:EA:31:A6:9F:51:49:55:D7:BF:D2:E2:C6:B4:93:01:01:9A:D6:1D:9F:50:58 │
└─────────────────────┴──────────────┴──────────────┴─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

**R46** es una raíz RSA de 4096 bits y **E46** es una raíz ECDSA P-384.

### Cronología del almacén raíz de Mozilla

Saber cuándo se añadieron estos certificados explica por qué imágenes o sistemas antiguos pueden no tenerlos.

```text
┌─────────────────┬────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Fecha           │ Evento                                                                                             │
╞═════════════════╪════════════════════════════════════════════════════════════════════════════════════════════════════╡
│ 20 mar 2019     │ GlobalSign Root R46 y E46 emitidos (válidos hasta 2046)                                            │
├─────────────────┼────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Finales de 2019 │ GlobalSign los envió al programa de inclusión de raíces de Mozilla                                 │
├─────────────────┼────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ ~2021           │ Formalmente incluidos y cerrados en el almacén raíz NSS de Mozilla                                 │
├─────────────────┼────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Post-2021       │ Cualquier paquete ca-certificates compilado desde NSS de Mozilla después de esta fecha los incluye │
└─────────────────┴────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Regla práctica:** cualquier imagen Linux o Docker construida después de ~2021 con un paquete `ca-certificates` actualizado ya contiene GlobalSign R46/E46. Las imágenes construidas antes de ese umbral necesitan que los certificados se añadan explícitamente (ver Receta 6 y Receta 7).

Referencias públicas en Mozilla Bugzilla (los títulos de los tres coinciden con la descripción de abajo; las fechas de la tabla vienen de esos bugs y no se comprobaron de otra forma):

- [Bug 1570724](https://bugzilla.mozilla.org/show_bug.cgi?id=1570724): solicitud principal de inclusión.
- [Bug 1693173](https://bugzilla.mozilla.org/show_bug.cgi?id=1693173): adición formal a NSS (R45, E45, R46, E46).
- [Bug 1693175](https://bugzilla.mozilla.org/show_bug.cgi?id=1693175): confianza EV habilitada para E46 y R46.

## Procedimiento

### Receta 1: Ubuntu/Linux con el comando `trust` (método recomendado)

El comando `trust` (de `p11-kit`) consulta directamente el almacén de políticas de confianza nativo: no hace falta decodificar nada ni conocer rutas de archivos.

#### Paso 1: comprobar si `trust` está disponible

```bash
which trust
```

Salida de ejemplo:

```text
/usr/bin/trust
```

`trust --version` no existe: imprime `p11-kit: unknown global option: --version`. Si necesitas ver las opciones, ejecuta `trust` sin argumentos.

#### Paso 2: instalarlo si no está presente

```bash
sudo apt update && sudo apt install -y p11-kit
```

#### Paso 3: buscar las raíces GlobalSign de 2019

```bash
trust list | grep -A3 "GlobalSign Root [ER]46"
```

Salida de ejemplo:

```text
    label: GlobalSign Root E46
    trust: anchor
    category: authority

--
    label: GlobalSign Root R46
    trust: anchor
    category: authority
```

El patrón corto `R46\|E46` también encuentra dos raíces de otra autoridad (Sectigo) que se llaman "... Root E46" y "... Root R46", y por eso aquí se usa el nombre completo.

#### Paso 4: verificación con script (éxito o fallo)

```bash
for cert in "GlobalSign Root R46" "GlobalSign Root E46"; do
  if trust list | grep -q "$cert"; then
    echo "✓ FOUND: $cert"
    trust list | grep -A3 "$cert"
  else
    echo "✗ MISSING: $cert"
  fi
  echo "---"
done
```

### Receta 2: Ubuntu/Linux con `openssl` (sin paquetes adicionales)

Usa este método cuando `trust` (`p11-kit`) no está instalado, por ejemplo en contenedores mínimos.

#### Método A: verificar archivos `.crt` individuales

```bash
# Existence check
ls -l /usr/share/ca-certificates/mozilla/GlobalSign_Root_R46.crt \
       /usr/share/ca-certificates/mozilla/GlobalSign_Root_E46.crt

# Decode and verify subject + dates
openssl x509 -in /usr/share/ca-certificates/mozilla/GlobalSign_Root_R46.crt \
  -noout -subject -dates

openssl x509 -in /usr/share/ca-certificates/mozilla/GlobalSign_Root_E46.crt \
  -noout -subject -dates
```

Salida de ejemplo (de los dos comandos `openssl`):

```text
subject=C = BE, O = GlobalSign nv-sa, CN = GlobalSign Root R46
notBefore=Mar 20 00:00:00 2019 GMT
notAfter=Mar 20 00:00:00 2046 GMT
subject=C = BE, O = GlobalSign nv-sa, CN = GlobalSign Root E46
notBefore=Mar 20 00:00:00 2019 GMT
notAfter=Mar 20 00:00:00 2046 GMT
```

#### Método B: verificar archivos individuales con huella digital

```bash
for ca in GlobalSign_Root_R46 GlobalSign_Root_E46; do
  echo "========================================"
  echo "  $ca"
  echo "========================================"
  openssl x509 \
    -in /usr/share/ca-certificates/mozilla/${ca}.crt \
    -noout -subject -issuer -dates -fingerprint -sha256
  echo
done
```

Salida de ejemplo (la parte del primer certificado):

```text
subject=C = BE, O = GlobalSign nv-sa, CN = GlobalSign Root R46
issuer=C = BE, O = GlobalSign nv-sa, CN = GlobalSign Root R46
notBefore=Mar 20 00:00:00 2019 GMT
notAfter=Mar 20 00:00:00 2046 GMT
sha256 Fingerprint=4F:A3:12:6D:8D:3A:11:D1:C4:85:5A:4F:80:7C:BA:D6:CF:91:9D:3A:5A:88:B0:3B:EA:2C:63:72:D9:3C:40:C9
```

Sujeto y emisor son iguales porque es una raíz autofirmada.

#### Método C: buscar en el paquete combinado de CA

```bash
# Print all cert subjects from the bundle, then grep
openssl crl2pkcs7 -nocrl -certfile /etc/ssl/certs/ca-certificates.crt \
  | openssl pkcs7 -print_certs -noout \
  | grep -i "GlobalSign Root [ER]46"
```

Salida de ejemplo:

```text
subject=C = BE, O = GlobalSign nv-sa, CN = GlobalSign Root E46
issuer=C = BE, O = GlobalSign nv-sa, CN = GlobalSign Root E46
subject=C = BE, O = GlobalSign nv-sa, CN = GlobalSign Root R46
issuer=C = BE, O = GlobalSign nv-sa, CN = GlobalSign Root R46
```

#### Método D: script de una línea (éxito o fallo)

```bash
for cert in R46 E46; do
  if openssl crl2pkcs7 -nocrl -certfile /etc/ssl/certs/ca-certificates.crt \
     | openssl pkcs7 -print_certs -noout \
     | grep -q "GlobalSign Root ${cert}"; then
    echo "✓ GlobalSign Root ${cert} found"
  else
    echo "✗ GlobalSign Root ${cert} NOT found"
  fi
done
```

#### Método E: bucle sobre archivos de certificado con detalles completos

```bash
for cert in /usr/share/ca-certificates/mozilla/GlobalSign_Root_R46.crt \
            /usr/share/ca-certificates/mozilla/GlobalSign_Root_E46.crt; do
  if [ -f "$cert" ]; then
    echo "✓ Found: $cert"
    openssl x509 -in "$cert" -noout -subject -dates
  else
    echo "✗ Missing: $cert"
  fi
  echo
done
```

#### Estructura de archivos de CA en Ubuntu: `.crt` y `.pem`

En Ubuntu y Debian, los certificados existen en dos ubicaciones relacionadas. Entender ambas evita confusiones cuando las rutas difieren entre comandos y documentación.

```text
/usr/share/ca-certificates/mozilla/GlobalSign_Root_R46.crt   <- source file (managed by ca-certificates package)
/etc/ssl/certs/GlobalSign_Root_R46.pem                        <- symlink created by update-ca-certificates
/etc/ssl/certs/ca-certificates.crt                            <- combined PEM bundle (all trusted CAs concatenated)
```

- Los **archivos `.crt`** de `/usr/share/ca-certificates/mozilla/` son las fuentes autorizadas.
- `update-ca-certificates` lee esas fuentes, crea **enlaces simbólicos `.pem`** en `/etc/ssl/certs/` y regenera el paquete combinado `ca-certificates.crt`. En Ubuntu 24.04, `ls -l /etc/ssl/certs/GlobalSign_Root_R46.pem` mostró un enlace simbólico que apunta al `.crt` de `/usr/share/ca-certificates/mozilla/`.
- Tanto el `.crt` como el enlace `.pem` contienen el mismo certificado: cualquiera de las dos rutas sirve con `openssl x509 -in`.
- `grep` sobre el paquete combinado falla porque es una concatenación directa de bloques Base64, sin encabezados CN en texto plano entre ellos.

### Receta 3: macOS con `security` y `openssl`

macOS guarda las CA raíz en el Llavero del Sistema, no como archivos en disco. Usa `security` para extraer un certificado y envíalo a `openssl` con una tubería.

#### Paso 1: comprobar rápidamente que existe

```bash
security find-certificate -c "GlobalSign Root R46" \
  /System/Library/Keychains/SystemRootCertificates.keychain

security find-certificate -c "GlobalSign Root E46" \
  /System/Library/Keychains/SystemRootCertificates.keychain
```

Salida de ejemplo (el comienzo, si el certificado existe):

```text
keychain: "/System/Library/Keychains/SystemRootCertificates.keychain"
version: 256
class: 0x80001000 
attributes:
    "alis"<blob>="GlobalSign Root R46"
```

Si el certificado no existe, `security` imprime `SecKeychainSearchCopyNext: The specified item could not be found in the keychain.` y termina con código de salida 44.

#### Paso 2: decodificar y mostrar sujeto y fechas

```bash
security find-certificate -c "GlobalSign Root R46" -p \
  /System/Library/Keychains/SystemRootCertificates.keychain \
  | openssl x509 -noout -subject -dates

security find-certificate -c "GlobalSign Root E46" -p \
  /System/Library/Keychains/SystemRootCertificates.keychain \
  | openssl x509 -noout -subject -dates
```

Salida de ejemplo (el primer comando):

```text
subject= /C=BE/O=GlobalSign nv-sa/CN=GlobalSign Root R46
notBefore=Mar 20 00:00:00 2019 GMT
notAfter=Mar 20 00:00:00 2046 GMT
```

El `openssl` de macOS es LibreSSL, que escribe el sujeto como `/C=BE/O=.../CN=...`. El OpenSSL 3 de Linux lo escribe como `C = BE, O = ..., CN = ...`. Es el mismo certificado.

#### Paso 3: verificación completa con huella digital

```bash
for cert in "GlobalSign Root R46" "GlobalSign Root E46"; do
  echo "Checking: $cert"
  if security find-certificate -c "$cert" \
       /System/Library/Keychains/SystemRootCertificates.keychain &>/dev/null; then
    echo "✓ Found: $cert"
    security find-certificate -c "$cert" -p \
      /System/Library/Keychains/SystemRootCertificates.keychain \
      | openssl x509 -noout -subject -dates -fingerprint -sha256
  else
    echo "✗ Missing: $cert"
  fi
  echo "---"
done
```

La huella SHA256 que imprime coincide con la de la tabla de referencia.

### Receta 4: almacén de claves de Java (`keytool`)

Java puede mantener su propio almacén de confianza (`cacerts`), **separado** del almacén del sistema operativo. Un certificado presente en el almacén del SO no es necesariamente confiado por Java. Verifica ambos almacenes por separado. (En Ubuntu y Debian hay una excepción, explicada en la Receta 6.)

#### Paso 1: localizar `cacerts`

```bash
# Find all cacerts files on the system (files and symlinks)
find /usr /opt /etc /Library -name "cacerts" \( -type f -o -type l \) 2>/dev/null

# Common paths (Linux)
#   /usr/lib/jvm/<jdk-version>/lib/security/cacerts
#   /usr/java/default/lib/security/cacerts

# Common paths (macOS Zulu/Temurin)
#   /Library/Java/JavaVirtualMachines/<jdk>.jdk/Contents/Home/lib/security/cacerts
```

Salida de ejemplo (Ubuntu 24.04 con OpenJDK 21):

```text
/usr/lib/jvm/java-21-openjdk-arm64/lib/security/cacerts
/etc/default/cacerts
/etc/ssl/certs/java/cacerts
```

En Ubuntu, el `cacerts` del JDK es un enlace simbólico a `/etc/ssl/certs/java/cacerts`, y `/etc/default/cacerts` es un archivo de configuración, no un almacén. Un `find` sin `-type l` no habría encontrado el enlace.

> **Contraseña predeterminada del almacén de claves:** Java distribuye `cacerts` con la contraseña `changeit`. Es un valor predeterminado muy conocido y en la mayoría de los sistemas no se ha cambiado, pero en JDK con políticas de seguridad reforzadas o gestionados por una empresa puede usarse otra. Si `changeit` es rechazada, consulta con quien administre el JDK de ese sistema.

#### Paso 2: listar las entradas que coinciden con R46/E46 (por patrón de alias)

```bash
KEYSTORE="/path/to/cacerts"   # set to your actual cacerts path

for alias in $(keytool -list -keystore "$KEYSTORE" -storepass changeit 2>/dev/null \
               | grep -i "r46\|e46" | cut -d',' -f1); do
  echo "==============================="
  echo "Alias: $alias"
  echo "==============================="
  keytool -list -v -keystore "$KEYSTORE" -storepass changeit -alias "$alias" 2>/dev/null \
    | grep -iE "valid from|until|SHA1|SHA256|fingerprint"
  echo
done
```

Este patrón también encuentra los alias de las dos raíces de Sectigo. En Ubuntu 24.04, los alias de GlobalSign son `debian:globalsign_root_e46.pem` y `debian:globalsign_root_r46.pem`, y el bucle imprimió también `debian:sectigo_public_server_authentication_root_e46.pem` y `..._r46.pem`.

#### Paso 3: buscar ambos certificados en la salida detallada (sin necesitar el alias)

```bash
KEYSTORE="/path/to/cacerts"

keytool -list -v -keystore "$KEYSTORE" -storepass changeit 2>/dev/null \
  | grep -A20 -i "globalsign root e46\|globalsign root r46" \
  | grep -E "Alias|Owner|Issuer|Valid|SHA-256|SHA256"
```

Salida de ejemplo:

```text
Owner: CN=GlobalSign Root E46, O=GlobalSign nv-sa, C=BE
Issuer: CN=GlobalSign Root E46, O=GlobalSign nv-sa, C=BE
Valid from: Wed Mar 20 00:00:00 UTC 2019 until: Tue Mar 20 00:00:00 UTC 2046
	 SHA256: CB:B9:C4:4D:84:B8:04:3E:10:50:EA:31:A6:9F:51:49:55:D7:BF:D2:E2:C6:B4:93:01:01:9A:D6:1D:9F:50:58
Owner: CN=GlobalSign Root R46, O=GlobalSign nv-sa, C=BE
Issuer: CN=GlobalSign Root R46, O=GlobalSign nv-sa, C=BE
Valid from: Wed Mar 20 00:00:00 UTC 2019 until: Tue Mar 20 00:00:00 UTC 2046
	 SHA256: 4F:A3:12:6D:8D:3A:11:D1:C4:85:5A:4F:80:7C:BA:D6:CF:91:9D:3A:5A:88:B0:3B:EA:2C:63:72:D9:3C:40:C9
```

### Receta 5: Docker, iniciar Ubuntu 24.04 y verificar

Usa un contenedor estándar de Ubuntu 24.04 como entorno de prueba limpio y reproducible, sin modificar el sistema anfitrión. Los comandos de los pasos 2 a 5 se probaron dentro de un contenedor Ubuntu 24.04; el comando `docker run` en sí no se ejecutó al reestructurar este artículo.

#### Paso 1: iniciar un contenedor interactivo

```bash
docker run --rm -it ubuntu:24.04 /bin/bash
```

Dentro del contenedor, instala las herramientas si hacen falta:

```bash
apt-get update && apt-get install -y openssl ca-certificates p11-kit
```

#### Paso 2: verificar el paquete de CA del SO (rápido)

```bash
# List individual GlobalSign certs from the mozilla bundle
ls /usr/share/ca-certificates/mozilla/ | grep -iE "GlobalSign_Root_[ER]46"
```

Salida de ejemplo:

```text
GlobalSign_Root_E46.crt
GlobalSign_Root_R46.crt
```

Con el patrón corto `E46|R46` aparecen además dos archivos `Sectigo_Public_Server_Authentication_Root_...`.

#### Paso 3: verificar con openssl (detalles completos)

```bash
for ca in GlobalSign_Root_R46 GlobalSign_Root_E46; do
  echo "========================================"
  echo "  $ca"
  echo "========================================"
  openssl x509 \
    -in /usr/share/ca-certificates/mozilla/${ca}.crt \
    -noout -subject -issuer -dates -fingerprint -sha256
  echo
done
```

#### Paso 4: verificar con `trust` (tras instalar p11-kit)

```bash
trust list | grep -A3 "GlobalSign Root [ER]46"
```

#### Paso 5: verificación de un solo paso sin entrar al contenedor

```bash
docker run --rm ubuntu:24.04 /bin/bash -c "
  apt-get update -qq && \
  apt-get install -y -qq openssl ca-certificates > /dev/null 2>&1 && \
  for cert in /usr/share/ca-certificates/mozilla/GlobalSign_Root_R46.crt \
              /usr/share/ca-certificates/mozilla/GlobalSign_Root_E46.crt; do
    if [ -f \"\$cert\" ]; then
      echo \"✓ Found: \$cert\"
      openssl x509 -in \"\$cert\" -noout -subject -dates
    else
      echo \"✗ Missing: \$cert\"
    fi
    echo
  done
"
```

#### Paso 6: saber cuándo se construyó una imagen Docker

{% raw %}
```bash
# Exact build timestamp
docker inspect -f '{{.Created}}' <image-id-or-tag>

# Layer-by-layer build history
docker history <image-id-or-tag>

# Any image built from a base with up-to-date ca-certificates
# (Ubuntu 22.04+, Debian 11+, built after ~2021)
# will already contain GlobalSign R46/E46.
```
{% endraw %}

### Receta 6: agregar una CA raíz que falta (Ubuntu/Debian)

Si falta un certificado en el almacén de confianza del SO, agrégalo manualmente. Esta receta se probó con un certificado autofirmado de prueba (`Lab_Test_Root.crt`), para no tocar los de GlobalSign que ya estaban instalados. Los archivos `GlobalSign_Root_R46.crt` y `GlobalSign_Root_E46.crt` de los comandos de abajo los puedes copiar de `/usr/share/ca-certificates/mozilla/` de un sistema que los tenga.

#### Paso 1: copiar los archivos `.crt` al directorio de CA de confianza

```bash
sudo cp GlobalSign_Root_R46.crt /usr/local/share/ca-certificates/

sudo cp GlobalSign_Root_E46.crt /usr/local/share/ca-certificates/
```

El archivo debe terminar en `.crt`; `update-ca-certificates` ignora los demás nombres.

#### Paso 2: reconstruir el paquete de CA

```bash
sudo update-ca-certificates
```

Salida de ejemplo (con un certificado nuevo, en Ubuntu 24.04 con `ca-certificates-java` instalado):

```text
1 added, 0 removed; done.
Running hooks in /etc/ca-certificates/update.d...
Processing triggers for ca-certificates-java (20240118ubuntu0.24.04.2) ...
Adding debian:Lab_Test_Root.pem
done.
done.
```

#### Paso 3: verificar que tuvo efecto

```bash
openssl x509 -in /etc/ssl/certs/GlobalSign_Root_R46.pem -noout -subject
```

#### Paso 4: agregar el certificado al `cacerts` de Java (cuando haga falta)

```bash
KEYSTORE="$JAVA_HOME/lib/security/cacerts"

sudo keytool -importcert -noprompt \
  -alias globalsign-root-r46 \
  -file /usr/local/share/ca-certificates/GlobalSign_Root_R46.crt \
  -keystore "$KEYSTORE" \
  -storepass changeit

sudo keytool -importcert -noprompt \
  -alias globalsign-root-e46 \
  -file /usr/local/share/ca-certificates/GlobalSign_Root_E46.crt \
  -keystore "$KEYSTORE" \
  -storepass changeit
```

Salida de ejemplo (el comando se probó sobre una copia de `cacerts`, con el certificado de prueba):

```text
Certificate was added to keystore
```

> **El almacén de Java no siempre es independiente.** En Ubuntu y Debian con el paquete `ca-certificates-java` instalado, `update-ca-certificates` también agrega el certificado al almacén de Java: en la prueba, el paso 2 imprimió `Adding debian:Lab_Test_Root.pem` y `keytool -list` lo mostró con el alias `debian:lab_test_root.pem`. En ese caso el paso 4 no es necesario. Sí hace falta con un JDK que no usa el `cacerts` del sistema (por ejemplo, un JDK descargado e instalado aparte) y en imágenes sin `ca-certificates-java`.
>
> `JAVA_HOME` estaba vacío en el entorno de prueba, así que el `KEYSTORE` del ejemplo habría quedado como `/lib/security/cacerts`. Define `JAVA_HOME` o escribe la ruta completa.

### Receta 7: agregar una CA raíz en un Dockerfile (base Ubuntu)

Para imágenes Docker personalizadas que deban confiar explícitamente en GlobalSign (o en cualquier CA raíz privada). Este Dockerfile no se construyó al reestructurar el artículo; sus comandos son los de las Recetas 5 y 6.

```dockerfile
FROM ubuntu:24.04

# Copy the cert files into the build context first
COPY GlobalSign_Root_R46.crt /usr/local/share/ca-certificates/
COPY GlobalSign_Root_E46.crt /usr/local/share/ca-certificates/

# Register with OS trust store
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && update-ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# (Optional) Import into Java cacerts
RUN keytool -importcert -noprompt \
      -alias globalsign-root-r46 \
      -file /usr/local/share/ca-certificates/GlobalSign_Root_R46.crt \
      -keystore "$JAVA_HOME/lib/security/cacerts" \
      -storepass changeit \
    && keytool -importcert -noprompt \
      -alias globalsign-root-e46 \
      -file /usr/local/share/ca-certificates/GlobalSign_Root_E46.crt \
      -keystore "$JAVA_HOME/lib/security/cacerts" \
      -storepass changeit
```

El paso opcional de Java solo funciona si la imagen tiene un JDK (`keytool`) y la variable `JAVA_HOME` definida con `ENV JAVA_HOME=...`. La imagen base `ubuntu:24.04` no trae JDK.

#### Verificar si una imagen base ya tiene los certificados antes de construir sobre ella

```bash
docker run --rm <your-base-image> \
  sh -c 'ls /etc/ssl/certs/ | grep -iE "GlobalSign_Root_E46|GlobalSign_Root_R46"'
```

- **Sin salida:** la imagen base está desactualizada; agrega los certificados explícitamente.
- **Aparecen los nombres R46 y E46:** todo está en orden.

#### Forzar la actualización de un paquete `ca-certificates` desactualizado

```bash
# In a Dockerfile or inside a running container
apt-get update && apt-get install -y --reinstall ca-certificates && update-ca-certificates
```

### Receta 8: verificar un endpoint en vivo con `openssl s_client`

Úsala para ver qué cadena de certificados presenta realmente un **servidor HTTPS en vivo**, por ejemplo para confirmar que el certificado del servidor forma una cadena hasta GlobalSign R46/E46, sin acceso directo al servidor. Los ejemplos de abajo usan `example.com`; la cadena de ese sitio no termina en GlobalSign (la raíz que presenta cambia con el tiempo y el proveedor), así que la salida sirve para ver la forma, no los nombres.

#### Paso 1: mostrar el certificado hoja del servidor (sujeto, emisor, fechas)

```bash
echo | openssl s_client -connect <hostname>:443 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
```

Ejemplo:

```bash
echo | openssl s_client -connect example.com:443 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
```

Salida de ejemplo (los nombres de las CA se reemplazaron por nombres genéricos):

```text
subject=CN = example.com
issuer=C = US, O = Example Corp, CN = Example TLS Issuing ECC CA 3
notBefore=Nov 24 23:48:34 2026 GMT
notAfter=Feb 22 23:53:08 2027 GMT
```

#### Paso 2: recorrer la cadena completa de certificados

```bash
echo | openssl s_client -connect <hostname>:443 -showcerts 2>/dev/null \
  | grep -E "subject=|issuer="
```

El comando anterior solo imprime el certificado hoja: OpenSSL 3 muestra la cadena con líneas ` 0 s:...` y `   i:...` (sujeto y emisor de cada certificado), y solo el hoja aparece con `subject=` e `issuer=`. Para ver toda la cadena, busca el patrón `s:` e `i:`:

```bash
echo | openssl s_client -connect example.com:443 -showcerts 2>/dev/null \
  | grep -E "^ *[0-9]+ s:|^ *i:"
```

Salida de ejemplo:

```text
 0 s:CN = example.com
   i:C = US, O = Example Corp, CN = Example TLS Issuing ECC CA 3
 1 s:C = US, O = Example Corp, CN = Example TLS Issuing ECC CA 3
   i:C = US, O = Example Corp, CN = Example Transit ECC CA R2
 2 s:C = US, O = Example Corp, CN = Example Transit ECC CA R2
   i:C = US, O = Example Corp, CN = Example TLS ECC Root CA 2022
 3 s:C = US, O = Example Corp, CN = Example TLS ECC Root CA 2022
   i:C = GB, ST = Greater Manchester, L = Salford, O = Example Legacy CA Limited, CN = Example Legacy Root
```

Imprime cada certificado de la cadena, del hoja a la raíz. Úsalo para confirmar que la cadena termina en GlobalSign Root R46 o E46 cuando el servidor usa esa raíz.

#### Paso 3: verificar la cadena completa con fechas de validez

```bash
echo | openssl s_client -connect <hostname>:443 -showcerts 2>/dev/null \
  | awk '/-----BEGIN CERTIFICATE-----/,/-----END CERTIFICATE-----/' \
  | while IFS= read -r line; do

      if echo "$line" | grep -q "BEGIN CERTIFICATE"; then cert="$line"
      elif echo "$line" | grep -q "END CERTIFICATE"; then
        cert="$cert
$line"
        echo "$cert" | openssl x509 -noout -subject -issuer -dates 2>/dev/null
        echo "---"
        cert=""
      else
        cert="$cert
$line"
      fi

    done
```

Salida de ejemplo (los dos primeros certificados de la cadena de `example.com`):

```text
subject=CN = example.com
issuer=C = US, O = Example Corp, CN = Example TLS Issuing ECC CA 3
notBefore=Nov 24 23:48:34 2026 GMT
notAfter=Feb 22 23:53:08 2027 GMT
---
subject=C = US, O = Example Corp, CN = Example TLS Issuing ECC CA 3
issuer=C = US, O = Example Corp, CN = Example Transit ECC CA R2
notBefore=May 29 19:49:45 2025 GMT
notAfter=May 27 19:49:44 2035 GMT
---
```

#### Paso 4: probar con un puerto no estándar

```bash
# HTTPS on a custom port
echo | openssl s_client -connect <hostname>:<port> 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates

# With SNI (Server Name Indication) — needed for virtual hosting
echo | openssl s_client -connect <hostname>:443 -servername <hostname> 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
```

#### Paso 5: comprobar que el almacén de confianza del sistema valida la cadena completa

```bash
echo | openssl s_client -connect <hostname>:443 2>&1 | grep "Verify return code"
```

Salida de ejemplo (cadena confiable, contra `example.com`):

```text
Verify return code: 0 (ok)
```

Con una cadena que el almacén no puede validar, el código cambia. Probado con `-CAfile` apuntando a un certificado ajeno y `-no-CApath`:

```text
verify error:num=20:unable to get local issuer certificate
Verify return code: 20 (unable to get local issuer certificate)
```

OpenSSL documenta también el código `21` (`unable to verify the first certificate`), que no se reprodujo en esta prueba. El comando `grep` siempre termina con 0 si encuentra la línea, así que **no** uses su código de salida para saber si la cadena es confiable: lee el número que imprime.

> **Nota:** `openssl s_client` usa el paquete de CA de OpenSSL del sistema (normalmente `/etc/ssl/certs/ca-certificates.crt` en Linux). Eso **no** es el almacén `cacerts` de Java: una cadena que se valida aquí puede fallar en una aplicación Java si al `cacerts` de Java le falta la raíz.

## Verificación

Una comprobación rápida en Ubuntu, con los dos certificados y sus huellas:

```bash
for ca in GlobalSign_Root_R46 GlobalSign_Root_E46; do
  openssl x509 -in /usr/share/ca-certificates/mozilla/${ca}.crt -noout -fingerprint -sha256
done
```

Las dos huellas deben ser iguales a las de la tabla de referencia. En macOS, usa el comando de la Receta 3, paso 3. Para el almacén de Java, usa el paso 3 de la Receta 4.

### Referencia rápida

{% raw %}
```text
┌──────────────────────────────────────────────────────┬───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Objetivo                                             │ Comando                                                                                                                                               │
╞══════════════════════════════════════════════════════╪═══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════╡
│ Verificar almacén de confianza (Ubuntu, recomendado) │ trust list | grep -A3 "GlobalSign Root [ER]46"                                                                                                        │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Decodificar un archivo .crt                          │ openssl x509 -in cert.crt -noout -subject -dates                                                                                                      │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Buscar en el paquete combinado de CA                 │ openssl crl2pkcs7 -nocrl -certfile /etc/ssl/certs/ca-certificates.crt | openssl pkcs7 -print_certs -noout | grep -i "GlobalSign Root [ER]46"          │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Verificar Llavero del Sistema macOS                  │ security find-certificate -c "GlobalSign Root R46" -p /System/Library/Keychains/SystemRootCertificates.keychain | openssl x509 -noout -subject -dates │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Verificar Java cacerts                               │ keytool -list -v -keystore /path/to/cacerts -storepass changeit 2>/dev/null | grep -A20 -i "globalsign root [er]46" | grep -E "Owner|Valid|SHA256"    │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Ver cert hoja de servidor en vivo                    │ echo | openssl s_client -connect <host>:443 2>/dev/null | openssl x509 -noout -subject -issuer -dates                                                 │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Recorrer cadena completa en servidor vivo            │ echo | openssl s_client -connect <host>:443 -showcerts 2>/dev/null | grep -E "^ *[0-9]+ s:|^ *i:"                                                     │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Verificar cadena contra almacén del sistema          │ echo | openssl s_client -connect <host>:443 2>&1 | grep "Verify return code"                                                                          │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Iniciar contenedor Ubuntu 24.04                      │ docker run --rm -it ubuntu:24.04 /bin/bash                                                                                                            │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Añadir certificado al almacén del SO                 │ sudo cp cert.crt /usr/local/share/ca-certificates/ && sudo update-ca-certificates                                                                     │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Añadir certificado a Java cacerts                    │ keytool -importcert -noprompt -alias <alias> -file cert.crt -keystore $JAVA_HOME/lib/security/cacerts -storepass changeit                             │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Consultar fecha de construcción de imagen Docker     │ docker inspect -f '{{.Created}}' <image-id>                                                                                                           │
├──────────────────────────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Ver historial de capas de imagen Docker              │ docker history <image-id>                                                                                                                             │
└──────────────────────────────────────────────────────┴───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
{% endraw %}

## Advertencias

- **`grep` sobre certificados no sirve.** Decodifica primero con `openssl x509`.
- **`R46` y `E46` también son nombres de raíces de Sectigo.** Los patrones cortos (`R46|E46`) encuentran esas raíces también en `trust list`, en el directorio de Mozilla y en el `cacerts` de Java. Usa el nombre completo (`GlobalSign Root R46`).
- **`trust --version` no existe.** Usa `which trust`, o ejecuta `trust` sin argumentos para ver las opciones.
- **Los dos almacenes pueden ser independientes.** El almacén del SO y el `cacerts` de Java son distintos, salvo que `ca-certificates-java` los sincronice (Ubuntu y Debian). Comprueba los dos.
- **Agrega solo raíces cuya huella hayas comparado.** Antes de copiar un certificado a `/usr/local/share/ca-certificates/`, compara su huella SHA256 con la publicada por la entidad certificadora. Una CA raíz agregada es confiada para todo el sistema.
- **La contraseña `changeit` es la de fábrica**, no un secreto. Si un JDK la rechaza, pregunta a quien lo administra; no la adivines.
- **Los cambios en un contenedor se pierden** con `docker run --rm`. Para que persistan, agrega los certificados en el Dockerfile (Receta 7).
- **El formato del sujeto cambia** entre OpenSSL 3 (`C = BE, O = ...`) y LibreSSL de macOS (`/C=BE/O=...`). Si comparas texto, ten en cuenta ambos formatos o compara huellas.
- **Esta guía no verifica el cumplimiento de ninguna política.** Solo comprueba que un certificado está presente y es el esperado.

## Referencias

- Documentación de OpenSSL, `openssl x509`: https://docs.openssl.org/3.0/man1/openssl-x509/
- Documentación de OpenSSL, `openssl s_client`: https://docs.openssl.org/3.0/man1/openssl-s_client/
- Documentación de OpenSSL, opciones de verificación: https://docs.openssl.org/3.0/man1/openssl-verification-options/
- Mozilla Bugzilla, solicitud de inclusión de GlobalSign R46/E46: https://bugzilla.mozilla.org/show_bug.cgi?id=1570724
- Mozilla Bugzilla, adición a NSS: https://bugzilla.mozilla.org/show_bug.cgi?id=1693173
- Mozilla Bugzilla, tratamiento EV: https://bugzilla.mozilla.org/show_bug.cgi?id=1693175

## Historial de revisiones

- 2026May25 -- versión inicial (fecha de creación del documento original)
- 2026Dec10 -- reestructurado al formato actual de artículos. Comandos probados en Ubuntu 24.04 (arm64) y macOS; corregidos `trust --version`, el patrón `grep` con `|`, el `find` de `cacerts`, el formato de salida de `s_client` y el comportamiento de `security` ante un certificado ausente

[Return to main page]({{site.baseurl}}/)
