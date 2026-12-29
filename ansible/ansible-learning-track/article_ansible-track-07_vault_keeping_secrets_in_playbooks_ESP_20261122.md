---
layout: default
title: P7 - Secretos en Ansible Vault
permalink: /secrets-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 7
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

## Ansible Vault: cómo mantener secretos en los playbooks

<!-- Sun 2026Nov22 14:02:42 PST  
Tags ......: ansible, vault, ansible-vault, secrets, encryption, passwords, security, howto, learning-track, ansible-track  
Aplica a   : ansible-core 2.x (los ejemplos se ejecutaron con ansible-core 2.21)   -->

Cómo mantener contraseñas y tokens fuera del texto plano en tus proyectos de Ansible usando Ansible Vault: cifrar un archivo de variables, usarlo en un playbook, guardar la contraseña de vault de forma segura, cambiarla más adelante y resolver los errores comunes. Esta es la parte 7 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 y 4 de esta ruta: 
  - [Tu primer playbook de Ansible](article_ansible-track-02_your_first_ansible_playbook_ESP_20261122.md)
  - [Explicación de la precedencia de variables en Ansible](article_ansible-track-04_variable_precedence_explained_ESP_20261122.md).
- `ansible-core` 2.x instalado. Incluye el comando `ansible-vault`.
- Una carpeta de proyecto para los ejemplos, con un `inventory.ini` pequeño. Crea la carpeta, entra en ella y crea el archivo:

  ```bash
  mkdir vault-demo

  cd vault-demo

  touch inventory.ini
  ```

  Abre `inventory.ini` en tu editor y pega este contenido:

  ```ini
  localhost ansible_connection=local
  ```

## Contexto

Los playbooks y los archivos de variables normalmente viven en control de versiones y se comparten. Las contraseñas, los tokens de API y las claves privadas no deben aparecer en ellos como texto plano.

**Ansible Vault** cifra un archivo (o un solo valor) con una contraseña que tú eliges. El texto cifrado es seguro para almacenar y compartir. Cuando ejecutas un playbook, le das a Ansible la contraseña de vault, descifra en memoria y usa los valores como variables normales. Los datos descifrados nunca se vuelven a escribir en el disco.

```text
┌───────────────────────────────┐
│ secrets.yml (archivo cifrado) │
│ seguro para hacer commit      │
└───────────────────────────────┘
                │ contraseña de vault: se descifra solo en memoria
                ▼
┌───────────────────────────────┐
│ ejecución del playbook        │
│ usa db_password como variable │
└───────────────────────────────┘
```

Intervienen dos secretos distintos, y conviene mantenerlos separados:

- Los **datos secretos**, como la contraseña de una base de datos, almacenados cifrados en `secrets.yml`.
- La **contraseña de vault**, que desbloquea el archivo. Nunca se almacena en el repositorio.

{: .note }
Los valores `ChangeMe` de los ejemplos son marcadores de posición. Tu contraseña de vault y tu contraseña de base de datos reales deben ser valores distintos.

## Procedimiento

### Crea el archivo en texto plano

Empieza con un archivo de variables. Los valores de aquí son solo ejemplos. Crea el archivo con `touch`:

```bash
touch secrets.yml
```

Pega este contenido:

```yaml
db_user: appuser
db_password: ChangeMe
```

### Guarda la contraseña de vault en un archivo

Para una primera prueba, coloca la contraseña de vault en un archivo con permisos restringidos. La contraseña de aquí es un ejemplo. Elige la tuya y mantenla fuera del control de versiones:

```bash
echo 'ChangeMe' > .vault_pass

chmod 600 .vault_pass
```

`chmod 600` permite que solo tú leas el archivo. Si usas Git, agrega `.vault_pass` a `.gitignore` antes que cualquier otra cosa.

### Cifra el archivo

```bash
ansible-vault encrypt secrets.yml --vault-password-file .vault_pass
```

El comando no imprime nada si tiene éxito. Mira el archivo:

```bash
cat secrets.yml
```

Salida de ejemplo (recortada):

```text
$ANSIBLE_VAULT;1.1;AES256
3965333065313436353065326539313535393131656365363862343230646634383063
6166386232313035316538343937363035363139326532350a32363534643035616361
...
```

La primera línea indica que el archivo está cifrado con vault. El resto son los datos cifrados. Puedes hacer commit de este archivo.

{: .highlight }
**Qué cambia el cifrado?** El texto se revuelve con una clave que Ansible crea a partir de tu contraseña de vault. Sin la contraseña no se puede leer. Cada vez que cifras, el resultado es distinto aunque uses la misma contraseña, porque Ansible añade una sal aleatoria (un valor al azar que cambia el resultado).

Para crear un archivo cifrado nuevo directamente, sin un paso en texto plano, usa `ansible-vault create secrets.yml`. Abre tu editor y cifra al guardar.

### Lee el archivo sin descifrarlo

```bash
ansible-vault view secrets.yml --vault-password-file .vault_pass
```

Salida de ejemplo:

```text
db_user: appuser
db_password: ChangeMe
```

`view` muestra el contenido en pantalla y deja el archivo cifrado. Para modificarlo, usa `ansible-vault edit secrets.yml --vault-password-file .vault_pass`. Abre el texto descifrado en tu editor y lo vuelve a cifrar cuando guardas.

### Usa el archivo cifrado en un playbook

Crea el archivo con `touch`:

```bash
touch use_secret.yml
```

Pega este contenido. Demuestra que el secreto está disponible sin imprimirlo:

{% raw %}
```yaml
---
- name: Use a vaulted variable
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Show that the secret is available (value hidden)
      ansible.builtin.debug:
        msg: "db_user={{ db_user }}, password length={{ db_password | length }}"
```
{% endraw %}

Pasa el archivo cifrado como variables extra, y con él el archivo de contraseña de vault:

```bash
ansible-playbook -i inventory.ini use_secret.yml -e @secrets.yml --vault-password-file .vault_pass
```

Salida de ejemplo (recortada):

```text
TASK [Show that the secret is available (value hidden)] ************************
ok: [localhost] => {
    "msg": "db_user=appuser, password length=8"
}
```

> Cómo se comprueba la contraseña.** Ansible no guarda tu contraseña ni la compara con una copia. El archivo cifrado incluye una sal aleatoria y una suma de verificación (HMAC). Con la contraseña que escribes, Ansible reconstruye la clave y calcula la suma. Si coincide, la contraseña es correcta y el archivo se abre. Si no coincide, ves `Decryption failed`. La contraseña nunca aparece en el archivo ni en la salida.

Para que te pida la contraseña en lugar de leerla de un archivo, usa `--ask-vault-pass`:

```bash
ansible-playbook -i inventory.ini use_secret.yml -e @secrets.yml --ask-vault-pass
```

Ambas opciones funcionan con `ansible`, `ansible-playbook` y `ansible-vault`.

El mismo archivo también se puede colocar en `group_vars` o `host_vars` (consulta la parte 3). Las variables de ahí se descifran automáticamente cuando proporcionas la contraseña de vault.

### Cifra un solo valor

También puedes cifrar solo un valor y dejar legible el resto de un archivo:

```bash
ansible-vault encrypt_string 'ChangeMe' --name db_password --vault-password-file .vault_pass
```

Salida de ejemplo:

```text
db_password: !vault |
          $ANSIBLE_VAULT;1.1;AES256
          38306134663663373734396266666336633932653463653530613765366662386365656332376137
          ...
```

Pega el bloque completo en un archivo de variables. La etiqueta `!vault` le indica a Ansible que descifre ese valor cuando se use. Esto mantiene el archivo legible y facilita la revisión de los cambios, pero el texto cifrado es más largo que el secreto.

Un ejemplo completo con un solo valor. Crea `db_vars.yml` con `touch`, luego ábrelo en tu editor y pega **todo** el bloque `db_password: !vault |` de la salida de arriba. Tu texto cifrado será distinto de este ejemplo:

```bash
touch db_vars.yml
```

```yaml
db_password: !vault |
          $ANSIBLE_VAULT;1.1;AES256
          61303830393931356463356232343138366331306231666365326166346165313533653036663062
          3136623865643666336166613261366237363863366638650a363362373230346439393331643536
          36383335333738613964633665353636653334643334323332653764383630626365363561346331
          6565643038303065620a353533633436623563343036383035353030323734633837613132346335
          3366
```

Crea `single.yml` con `touch`, luego ábrelo en tu editor y pega este contenido:

```bash
touch single.yml
```

{% raw %}
```yaml
---
- name: Use one vaulted value
  hosts: localhost
  gather_facts: false
  vars_files:
    - db_vars.yml
  tasks:
    - name: Show the length of the secret (value hidden)
      ansible.builtin.debug:
        msg: "password length={{ db_password | length }}"
```
{% endraw %}

Ejecútalo con el archivo de contraseña:

```bash
ansible-playbook -i inventory.ini single.yml --vault-password-file .vault_pass
```

Salida de ejemplo (recortada):

```text
TASK [Show the length of the secret (value hidden)] ****************************
ok: [localhost] => {
    "msg": "password length=8"
}
```

Cuando `db_vars.yml` se carga con `vars_files`, `db_password` es una variable normal para cada tarea de ese play. La línea de `length` solo demuestra que el descifrado funciona. Usa el valor directamente:

{% raw %}
```yaml
    - name: Create a database user
      community.postgresql.postgresql_user:
        name: app_user
        password: "{{ db_password }}"
        login_host: db1
        login_user: postgres
        login_password: "{{ postgres_admin_password }}"
      no_log: true
```
{% endraw %}

- `login_password` es la contraseña del administrador de la base de datos, un valor separado que se guarda en Vault de la misma forma.
- Añade `no_log: true` a cualquier tarea que toque el secreto. Si no, Ansible imprime el valor en su salida, incluidas las ejecuciones con `-v`.
- Las tareas del mismo play pueden usarlo. Las tareas de otros plays necesitan su propia línea `vars_files` o un archivo `group_vars` compartido.
- La colección `community.postgresql` debe estar instalada: `ansible-galaxy collection install community.postgresql`. No he ejecutado este fragmento en el laboratorio, así que trátalo como no verificado.

### Proporciona la contraseña sin escribirla cada vez

Elige una de estas formas:

- Pasa `--vault-password-file .vault_pass` en cada comando.
- Define una variable de entorno: `export ANSIBLE_VAULT_PASSWORD_FILE=.vault_pass`.
- Define `vault_password_file = .vault_pass` en `[defaults]` dentro de `ansible.cfg`.

El archivo debe contener solo la contraseña. Un archivo ejecutable se ejecuta como script y su salida se usa como contraseña, lo que te permite obtenerla desde un gestor de secretos.

### Cambia la contraseña de vault

**Por qué hacer rekey.** El rekey no cambia el secreto que contiene el archivo. Descifra `secrets.yml` con la contraseña anterior y vuelve a cifrar el mismo texto con la nueva. Úsalo cuando alguien que ya no debe tener la contraseña la conoce, cuando pudo filtrarse, o cuando la política de tu equipo exige cambios periódicos. Después, la contraseña anterior ya no puede abrir ese archivo, así que actualiza el archivo de contraseña en todos los lugares donde se usa (`ansible.cfg`, scripts, trabajos de CI).

> NOTA: El rekey solo vuelve a cifrar `secrets.yml`: el texto dentro no cambia, solo cambia el cifrado. No edita ninguno de los archivos de contraseña: `.vault_pass_new` contiene la nueva contraseña que escribiste, y `.vault_pass` sigue con la anterior. 

`rekey` vuelve a cifrar el archivo con una contraseña nueva. Primero crea el archivo de la nueva contraseña, igual que `.vault_pass`:

```bash
touch .vault_pass_new

chmod 600 .vault_pass_new
```

Abre `.vault_pass_new` en tu editor y pega la nueva contraseña en una sola línea, luego guarda y sal. Para este ejercicio, cualquier texto nuevo sirve, por ejemplo `MyNewPassword`. Para secretos reales usa una contraseña segura. Después ejecuta el rekey:

```bash
ansible-vault rekey secrets.yml --vault-password-file .vault_pass --new-vault-password-file .vault_pass_new
```

Salida de ejemplo:

```text
Rekey successful
```

Después del rekey, usa `--vault-password-file .vault_pass_new` con `secrets.yml`. La contraseña anterior ahora falla con `Decryption failed`.

Salida de ejemplo:

```text
Rekey successful
```

Prueba con la nueva contraseña

```bash
-> ansible-vault view secrets.yml --vault-password-file .vault_pass_new
db_user: appuser
db_password: ChangeMe
```

Prueba con la contraseña anterior

```bash
-> ansible-vault view secrets.yml --vault-password-file .vault_pass
[ERROR]: Decryption failed (no vault secrets were found that could decrypt). for secrets.yml
```

La contraseña anterior ya no abre el archivo.

### Descifra un archivo de forma definitiva

```bash
ansible-vault decrypt secrets.yml --vault-password-file .vault_pass
```

El comando no imprime nada si tiene éxito, y `secrets.yml` vuelve a ser texto plano. Evita esto a menos que realmente lo necesites, y nunca hagas commit del resultado.

## Verificación

Antes de hacer commit, comprueba que el archivo esté cifrado:

```bash
head -1 secrets.yml
```

Salida de ejemplo:

```text
$ANSIBLE_VAULT;1.1;AES256
```

Luego confirma que la contraseña funciona con `ansible-vault view`, y que el playbook se ejecuta. Si la primera línea muestra YAML legible, el archivo no está cifrado.

## Solución de problemas

### No se proporcionó una contraseña de vault

```bash
ansible-playbook -i inventory.ini use_secret.yml -e @secrets.yml
```

Salida de ejemplo (recortada):

```text
[ERROR]: Attempting to decrypt but no vault secrets found.
Origin: /home/jdoe/project/secrets.yml
```

Agrega `--vault-password-file` o `--ask-vault-pass`. También puedes ver advertencias sobre el inventario y `No inventory was parsed`. Provienen de la misma contraseña faltante y desaparecen cuando la proporcionas.

### La contraseña de vault es incorrecta

Salida de ejemplo (recortada):

```text
[ERROR]: Decryption failed (no vault secrets were found that could decrypt).
Origin: /home/jdoe/project/secrets.yml
```

Revisa el archivo de contraseña en busca de un error tipográfico, una línea adicional o una contraseña antigua de antes de un `rekey`.

### La entrada no son datos cifrados con vault

```text
[ERROR]: Failed to view 'secrets.yml': Input is not vault encrypted data.
```

El archivo sigue siendo texto plano. Primero ejecuta `ansible-vault encrypt` sobre él.

### Los vault-ids default,default están disponibles para cifrar

```text
[ERROR]: The vault-ids default,default are available to encrypt. Specify the vault-id to encrypt with --encrypt-vault-id
```

Proporcionaste la contraseña dos veces, por ejemplo `--vault-password-file` en la línea de comandos más una variable de entorno `ANSIBLE_VAULT_PASSWORD_FILE` o un ajuste `vault_password_file` en `ansible.cfg`. Usa solo una fuente, o agrega `--encrypt-vault-id default`.

## Advertencias

- Nunca hagas commit del archivo de contraseña de vault, y nunca pegues la contraseña de vault en un playbook, un issue o un chat.
- Cualquiera que tenga el archivo cifrado y la contraseña de vault puede leer todos los secretos que contiene. Comparte la contraseña mediante un gestor de contraseñas o un servicio de secretos, no por correo electrónico.
- Un secreto del que alguna vez se hizo commit en texto plano debe considerarse expuesto. Cámbialo, incluso después de cifrarlo. Eliminarlo del historial no es suficiente.
- Los archivos cifrados son difíciles de comparar en una revisión de código. Mantén los secretos en sus propios archivos pequeños, y mantén las variables ordinarias en archivos planos separados.
- `-e key=value` en la línea de comandos deja un secreto en el historial del shell y en la lista de procesos. Pasa un archivo cifrado con `-e @file` en su lugar.
- Una tarea que imprime una variable muestra su valor descifrado en la salida. Agrega `no_log: true` a las tareas que manejan secretos para que no aparezcan en los registros.
- Protege las copias de seguridad del archivo de contraseña de vault con el mismo cuidado que los propios secretos.

## Siguiente en esta ruta

- Uso de variables extra en Ansible

## Referencias

Documentacion de Ansible:

- [Protecting sensitive data with Ansible Vault](https://docs.ansible.com/ansible/latest/vault_guide/index.html)
- [Encrypting content with Ansible Vault](https://docs.ansible.com/ansible/latest/vault_guide/vault_encrypting_content.html)
- [Using encrypted variables and files](https://docs.ansible.com/ansible/latest/vault_guide/vault_using_encrypted_content.html)

[Return to main page]({{site.baseurl}}/)
