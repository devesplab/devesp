---

layout: default
title: P13 - Actualizaciones progresivas
permalink: /serial-delegate-runonce-ansible/
parent: Ruta De Apredizaje Ansible
has_children: false
has_toc: false
nav_order: 13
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

## Actualizaciones progresivas en Ansible: serial, delegate_to y run_once

<!-- Thu 2026Dec10 17:55:48 PST  
Tags ......: ansible, rolling-update, serial, delegate_to, run_once, throttle, load-balancer, howto, learning-track, ansible-track  
Aplica a : ansible-core 2.x (los ejemplos se ejecutaron con ansible-core 2.16.3 en Ubuntu 24.04)   -->

Cómo cambiar un grupo de servidores pocos a la vez para que el servicio siga activo: lotes con `serial`, pasos que hablan con un balanceador de carga con `delegate_to`, pasos de una sola vez con `run_once`, y frenos que detienen pronto un despliegue defectuoso. Esta es la parte 13 de la ruta de aprendizaje de Ansible.

## Requisitos previos

- Las partes 2 a 12 de esta ruta, en particular:
  - [Manejo de errores en Ansible: block, rescue, always y failed_when](article_ansible-track-12_error_handling_block_rescue_always_ESP_20261210.md)" (para `max_fail_percentage`)
  - [Handlers, bucles e includes en Ansible](article_ansible-track-10_handlers_loops_and_includes_ESP_20261210.md)
- `ansible-core` 2.x instalado.
- Una carpeta de trabajo con un inventario de cinco hosts de aplicación, `inv.ini`. Crea la carpeta, entra en ella y crea el archivo:

  ```bash
  mkdir rolling-demo

  cd rolling-demo

  touch inv.ini
  ```

  Abre `inv.ini` en tu editor y pega este contenido. Todos los hosts usan `ansible_connection=local`, así que el laboratorio se ejecuta en una sola máquina:

  ```ini
  [app]
  app1 ansible_connection=local
  app2 ansible_connection=local
  app3 ansible_connection=local
  app4 ansible_connection=local
  app5 ansible_connection=local
  ```

## Contexto

Por defecto, Ansible ejecuta cada tarea en **todos** los hosts del play antes de pasar a la siguiente tarea. Para un cambio de configuración eso está bien. Para una actualización que reinicia un servicio, significa que todos los servidores se reinician en el mismo instante y el servicio queda caído.

Una **actualización progresiva** (rolling update) cambia los servidores en grupos pequeños, llamados lotes. Mientras se actualiza un lote, los demás siguen atendiendo solicitudes. El ciclo habitual de un lote:

```text
┌──────────────────────────────────────────────┐
│ 1. Sacar el host del balanceador             │
│ delegate_to: localhost                       │
└───────────────────────┬──────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────┐
│ 2. Actualizar la aplicación                  │
│ se ejecuta en el host                        │
└───────────────────────┬──────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────┐
│ 3. Comprobar que está sano                   │
│ uri o wait_for                               │
└───────────────────────┬──────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────┐
│ 4. Devolver el host al balanceador           │
│ delegate_to: localhost                       │
└──────────────────────────────────────────────┘
```

Las palabras clave que lo hacen posible:

```text
┌─────────────────────┬──────────────────────────────────────────────────────────────────────────────┬─────────────────────────────────────────────────────────────────┐
│ Palabra clave       │ Qué hace                                                                     │ Úsalo para                                                      │
╞═════════════════════╪══════════════════════════════════════════════════════════════════════════════╪═════════════════════════════════════════════════════════════════╡
│ serial              │ Ejecutar todo el play en pocos hosts a la vez.                               │ Actualizaciones progresivas.                                    │
├─────────────────────┼──────────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────┤
│ delegate_to         │ Ejecutar una tarea en otra máquina, pero con las variables de este host.     │ Llamadas al balanceador, monitoreo, DNS.                        │
├─────────────────────┼──────────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────┤
│ run_once            │ Ejecutar una tarea una sola vez para todo el lote; el resultado se comparte. │ Migraciones de base de datos, pasos de todo el clúster.         │
├─────────────────────┼──────────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────┤
│ throttle            │ Limitar cuántos hosts ejecutan una tarea al mismo tiempo.                    │ Un recurso compartido, como un archivo o una API.               │
├─────────────────────┼──────────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────┤
│ order               │ Elegir el orden de los hosts: inventory, reverse_inventory, sorted, shuffle. │ Empezar siempre por el mismo host canario, o por uno aleatorio. │
├─────────────────────┼──────────────────────────────────────────────────────────────────────────────┼─────────────────────────────────────────────────────────────────┤
│ max_fail_percentage │ Abortar los lotes restantes cuando fallan demasiados hosts.                  │ Freno de seguridad en los despliegues.                          │
└─────────────────────┴──────────────────────────────────────────────────────────────────────────────┴─────────────────────────────────────────────────────────────────┘
```

## Procedimiento

### Divide el play en lotes con serial

`serial` hace que Ansible ejecute **todo el play** (todas sus tareas) en un lote antes de empezar el siguiente. Crea el archivo con `touch`:

```bash
touch serial1.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Rolling in batches of two
  hosts: app
  gather_facts: false
  serial: 2
  tasks:
    - name: Which hosts are in this batch
      ansible.builtin.debug:
        msg: "batch={{ ansible_play_batch }} of all={{ ansible_play_hosts_all | length }}"
      run_once: true

    - name: Work on each host
      ansible.builtin.debug:
        msg: "updating {{ inventory_hostname }}"
```
{% endraw %}

```bash
ansible-playbook -i inv.ini serial1.yml
```

Salida de ejemplo (recortada):

```text
PLAY [Rolling in batches of two] ***********************************************
TASK [Which hosts are in this batch] *******************************************
ok: [app1] => {
    "msg": "batch=['app1', 'app2'] of all=5"
TASK [Work on each host] *******************************************************
ok: [app1] => {
    "msg": "updating app1"
ok: [app2] => {
    "msg": "updating app2"

PLAY [Rolling in batches of two] ***********************************************
TASK [Which hosts are in this batch] *******************************************
ok: [app3] => {
    "msg": "batch=['app3', 'app4'] of all=5"
...

PLAY [Rolling in batches of two] ***********************************************
TASK [Which hosts are in this batch] *******************************************
ok: [app5] => {
    "msg": "batch=['app5'] of all=5"
```

El encabezado del play aparece una vez por lote. Dos variables especiales describen la situación: `ansible_play_batch` (los hosts del lote actual) y `ansible_play_hosts_all` (todos los hosts del play).

```text
┌────────────┐     ┌────────────┐     ┌────────┐
│ lote 1     │ ──► │ lote 2     │ ──► │ lote 3 │
│ app1, app2 │ ──► │ app3, app4 │ ──► │ app5   │
└────────────┘     └────────────┘     └────────┘
```

`serial` acepta varias formas:

```text
┌────────────────────────────┬─────────────────────────────────────────────────────┬────────────────────────────────────┐
│ Ajuste                     │ Significado                                         │ Lotes para 5 hosts                 │
╞════════════════════════════╪═════════════════════════════════════════════════════╪════════════════════════════════════╡
│ serial: 2                  │ 2 hosts a la vez                                    │ [app1, app2], [app3, app4], [app5] │
├────────────────────────────┼─────────────────────────────────────────────────────┼────────────────────────────────────┤
│ serial: [1, "30%", "100%"] │ 1 host, luego el 30% del grupo, luego todo el resto │ [app1], [app2], [app3, app4, app5] │
├────────────────────────────┼─────────────────────────────────────────────────────┼────────────────────────────────────┤
│ serial: "40%"              │ 40% del grupo por lote                              │ [app1, app2], [app3, app4], [app5] │
├────────────────────────────┼─────────────────────────────────────────────────────┼────────────────────────────────────┤
│ sin definir (por defecto)  │ Todos los hosts a la vez, limitado solo por forks   │ [app1 ... app5]                    │
└────────────────────────────┴─────────────────────────────────────────────────────┴────────────────────────────────────┘
```

La forma de lista es la base de un despliegue **canario**: actualiza primero un host, compruébalo y luego amplía los lotes. Salida de `serial: [1, "30%", "100%"]` (los miembros de cada lote):

```text
    "app1"
    "app2"
    "app3",
    "app4",
    "app5"
```

Elige el orden de los hosts con `order`. Con `order: reverse_inventory` y `serial: 2`, los lotes fueron `[app5, app4]`, `[app3, app2]` y `[app1]`. Los otros valores son `inventory` (el predeterminado), `sorted`, `reverse_sorted` y `shuffle`.

### Haz algo una sola vez con run_once

`run_once: true` ejecuta una tarea solo en el primer host del lote. El resultado se comparte con los demás hosts, que pueden leerlo como si lo hubieran ejecutado ellos mismos. Úsalo en pasos que deben ocurrir una vez por despliegue, como una migración de base de datos. Crea el archivo con `touch`:

```bash
touch run_once.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: run_once
  hosts: app
  gather_facts: false
  tasks:
    - name: Runs on the first host only
      ansible.builtin.command: echo "migrate database"
      register: migrate
      run_once: true
      changed_when: false

    - name: Every host sees the registered result
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} sees: {{ migrate.stdout }}"
```
{% endraw %}

Ejecútalo con el inventario de la carpeta de trabajo:

```bash
ansible-playbook -i inv.ini run_once.yml
```

Salida de ejemplo (recortada):

```text
TASK [Runs on the first host only] *********************************************
ok: [app1]

TASK [Every host sees the registered result] ***********************************
ok: [app1] => {
    "msg": "app1 sees: migrate database"
ok: [app2] => {
    "msg": "app2 sees: migrate database"
...

PLAY RECAP *********************************************************************
app1                       : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
app2                       : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Solo `app1` tiene `ok=2`: ejecutó la tarea con `run_once`. En la ejecución anterior con `serial: 2`, `app1`, `app3` y `app5` tuvieron `ok=2` y los demás `ok=1`, porque con `serial` la tarea se ejecuta **una vez por lote**, no una vez por play.

### Ejecuta un paso en otro lugar con delegate_to

`delegate_to` ejecuta una tarea en otra máquina manteniendo al host actual como sujeto: sus variables y su nombre en la salida. La salida lo muestra como `app1 -> localhost`. Así se saca un host de un balanceador de carga, ya que la llamada se hace desde el nodo de control y no en el host que se está actualizando.

En el laboratorio, el "balanceador de carga" es un archivo de registro en el nodo de control. Un playbook real llamaría a la API del balanceador (`ansible.builtin.uri`) o usaría un módulo de la colección de tu balanceador. Crea el archivo con `touch`:

```bash
touch lb.yml
```

Pega este contenido:

{% raw %}
```yaml
---
- name: Rolling update behind a load balancer
  hosts: app
  gather_facts: false
  serial: 2
  max_fail_percentage: 0
  tasks:
    - name: Take the host out of the load balancer
      ansible.builtin.lineinfile:
        path: /tmp/t13-lb.log
        line: "remove {{ inventory_hostname }}"
        create: true
        mode: "0644"
      delegate_to: localhost
      throttle: 1

    - name: Update the application
      ansible.builtin.debug:
        msg: "updating {{ inventory_hostname }}"

    - name: Check that the application answers
      ansible.builtin.uri:
        url: http://127.0.0.1:8099/
        status_code: 200
      register: health
      until: health.status == 200
      retries: 3
      delay: 1

    - name: Put the host back
      ansible.builtin.lineinfile:
        path: /tmp/t13-lb.log
        line: "add {{ inventory_hostname }}"
        create: true
        mode: "0644"
      delegate_to: localhost
      throttle: 1
```
{% endraw %}

La comprobación de salud necesita algo que responda en el puerto 8099. Un servidor web de una línea sirve para el laboratorio:

```bash
mkdir -p /tmp/t13-www

echo ok > /tmp/t13-www/index.html

cd /tmp/t13-www && python3 -m http.server 8099 --bind 127.0.0.1 &
```

```bash
ansible-playbook -i inv.ini lb.yml

cat /tmp/t13-lb.log
```

`serial: 2` es la clave: Ansible toma **dos hosts a la vez**, en el **orden en que aparecen en el inventario** (de arriba abajo en el grupo `[app]`), y ejecuta el play completo solo sobre esos dos. Cuando todas las tareas terminan en ambos, toma los dos siguientes. Un lote siempre termina antes de que empiece el siguiente.

```text
inv.ini, grupo [app]              Lotes con serial: 2

  1. app1                ┐
  2. app2                ┘ ──────►  Lote 1  (app1, app2)

  3. app3                ┐
  4. app4                ┘ ──────►  Lote 2  (app3, app4)

  5. app5                  ──────►  Lote 3  (app5)
```

Dentro de cada lote, las tareas se ejecutan en orden sobre esos dos hosts. El lote 2 empieza desde su primera tarea solo cuando la última tarea del lote 1 ha terminado en `app1` y `app2`:

```text
Lote 1 (app1, app2), tarea a tarea:

  1. Sacar del balanceador              delegate_to: localhost
  2. Actualizar la aplicación
  3. Comprobar que responde             reintenta hasta 3 veces
  4. Volver a poner en el balanceador   delegate_to: localhost
                 │
                 ▼
Lote 2 (app3, app4), empieza desde la tarea 1
```

Salida de ejemplo (líneas de tarea del primer lote, y luego todo el registro):

```text
TASK [Take the host out of the load balancer] **********************************
changed: [app1 -> localhost]
changed: [app2 -> localhost]

TASK [Update the application] **************************************************

TASK [Check that the application answers] **************************************
ok: [app1]
ok: [app2]

TASK [Put the host back] *******************************************************
changed: [app1 -> localhost]
changed: [app2 -> localhost]
...
remove app1
remove app2
add app1
add app2
remove app3
remove app4
add app3
add app4
remove app5
add app5
```

El registro muestra el ritmo previsto: dos hosts fuera, actualizados y comprobados, dos hosts de vuelta, y solo entonces los dos siguientes. En el tiempo, cada lote espera al anterior:

```text
Tiempo ──────────────────────────────────────────────────────────────►

Lote 1 (app1, app2)   ████████████████████
Lote 2 (app3, app4)                       ████████████████████
Lote 3 (app5)                             ^                   ██████████
                                          ^
                              el lote 2 empieza cuando el lote 1 termina
```

### Detén un despliegue defectuoso

El sentido de los lotes es que un fallo se detecte mientras la mayor parte de la flota sigue sana. Detén el servidor web y ejecuta el playbook otra vez:

```bash
pkill -f 'http.server 8099'

ansible-playbook -i inv.ini lb.yml
```

Salida de ejemplo (recortada):

```text
TASK [Check that the application answers] **************************************
FAILED - RETRYING: [app1]: Check that the application answers (3 retries left).
FAILED - RETRYING: [app2]: Check that the application answers (3 retries left).
...
NO MORE HOSTS LEFT *************************************************************

PLAY RECAP *********************************************************************
app1                       : ok=2    changed=1    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
app2                       : ok=2    changed=1    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

`app3`, `app4` y `app5` no aparecen en el resumen: el play nunca llegó a ellos. Los dos hosts fallidos no se devolvieron al balanceador, y el registro termina con `remove app1` y `remove app2`. Es deliberado: un host que no superó su comprobación debe quedar fuera de servicio.

Sin `max_fail_percentage` el resultado es distinto. Compara, con `serial: 2` y un fallo en `app3`:

```text
┌───────────────────────────────────────┬──────────────────────────────────────────┐
│ Ajuste (serial: 2, falla app3)        │ Qué ocurre                               │
╞═══════════════════════════════════════╪══════════════════════════════════════════╡
│ por defecto (sin max_fail_percentage) │ app3 falla. El lote 2 continúa con app4  │
│                                       │ y luego el lote 3 ejecuta app5.          │
├───────────────────────────────────────┼──────────────────────────────────────────┤
│ max_fail_percentage: 0                │ app3 falla. El resto del lote 2 se       │
│                                       │ detiene y el lote 3 nunca empieza.       │
└───────────────────────────────────────┴──────────────────────────────────────────┘
```

Por defecto, un host fallido solo sale del play y el despliegue continúa con los lotes siguientes. Eso puede ser aceptable para un cambio estático, pero no para una actualización que rompe la aplicación. `max_fail_percentage: 0` convierte cualquier fallo en una detención.

### Limita el trabajo en paralelo con throttle

Dentro de un lote, los hosts trabajan al mismo tiempo. Cuando una tarea toca un recurso compartido, como el registro del balanceador en el ejemplo, los escritores concurrentes pueden pisarse. En una ejecución de laboratorio sin `throttle: 1`, el registro perdió las dos líneas de `app4`: dos forks editaron el mismo archivo a la vez. `throttle` limita cuántos hosts ejecutan una tarea a la vez.

Crea el archivo `throttle.yml`:

```bash
touch throttle.yml
```

Pega este contenido:

```yaml
---
- name: Limit concurrent work with throttle
  hosts: app
  gather_facts: false
  tasks:
    - name: At most two at the same time
      ansible.builtin.shell: 'echo "start $(date +%s)" >> /tmp/t13-throttle.log; sleep 2; echo "end $(date +%s)" >> /tmp/t13-throttle.log'
      throttle: 2
      changed_when: false
```

Vacía el registro de una ejecución anterior (`: >` lo vacía sin borrar el archivo) y ejecuta el playbook:

```bash
: > /tmp/t13-throttle.log

ansible-playbook -i inv.ini throttle.yml

cat /tmp/t13-throttle.log
```

Para guardar también la salida completa del playbook, en pantalla y en un archivo, usa `tee` (ver el artículo de redirección). `2>&1` envía los errores al mismo flujo que la salida normal:

```bash
ansible-playbook -i inv.ini throttle.yml 2>&1 | tee throttle-run.log
```

El registro de cinco hosts (marcas de tiempo acortadas a segundos desde el inicio) muestra el efecto, con un máximo de dos solapados:

```text
start 0
start 0
end 2
end 2
start 2
start 2
end 4
end 4
start 4
end 6
```

Con `throttle: 1` la tarea se ejecuta de un host a la vez. Las tres ejecuciones de `lb.yml` que lo usaron produjeron un registro completo cada vez.

## Verificación

Comprueba la lógica sin tocar nada real y luego ejecuta el despliegue:

```bash
ansible-playbook -i inv.ini lb.yml --syntax-check

ansible-playbook -i inv.ini lb.yml --list-hosts

ansible-playbook -i inv.ini lb.yml
```

`--list-hosts` imprime los plays y los hosts. Tras la ejecución, `/tmp/t13-lb.log` debe tener una línea `remove` y una línea `add` por cada host, y cada `add` debe aparecer antes del siguiente `remove` del lote que sigue.

## Advertencias

- **`serial` se aplica a todo el play.** Cada tarea del play se ejecuta en un lote antes de que empiece el siguiente. Pon en ese play solo el trabajo del despliegue, y deja los pasos de una sola vez en un play aparte sin `serial`.
- **`run_once` es por lote.** Con `serial`, se ejecuta una vez por lote, no una vez por play. Si debe ejecutarse una sola vez en total, usa un play aparte, o protégelo con `when: inventory_hostname == ansible_play_hosts_all[0]`.
- **Las escrituras concurrentes en un mismo lugar necesitan `throttle: 1`.** Esto vale para las tareas con `delegate_to` que escriben el mismo archivo o llaman a la misma API frágil. El laboratorio perdió líneas del registro sin él.
- **`delegate_to` se ejecuta en la otra máquina, como el host que delega.** Los facts recopilados por una tarea delegada se guardan para el host original salvo que definas `delegate_facts: true`.
- **Ansible redondea los porcentajes.** En grupos pequeños, prueba los lotes con `--list-hosts` o con un `debug` de `ansible_play_batch` en lugar de suponerlos.
- **Las comprobaciones de salud necesitan reintentos.** Una aplicación suele tardar un momento en arrancar. Combina la comprobación con `until`, `retries` y `delay`, como en el ejemplo.
- **No omitas el paso de sacar el host de servicio.** Actualizar un host que sigue en el balanceador pierde solicitudes, aunque el lote sea pequeño.
- **`serial` no revierte.** Un lote fallido sigue fallido. Si necesitas volver a la versión anterior, escríbelo como un playbook aparte o como una sección `rescue`.
- **Los hosts que fallan salen del play.** Cuando los lotes continúan tras un fallo (lo predeterminado), el host fallido queda en el estado en que estuviera. Revisa el resumen antes de volver a ejecutar el play.

## Referencias

Documentacion de Ansible:

- [Controlling playbook execution: strategies and more](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_strategies.html)
- [Delegation, rolling updates, and local actions](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_delegation.html)
- [Special variables" (`ansible_play_batch`, `ansible_play_hosts_all`)](https://docs.ansible.com/ansible/latest/reference_appendices/special_variables.html)
- [módulo `ansible.builtin.uri`](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/uri_module.html)

[Return to main page]({{site.baseurl}}/)
