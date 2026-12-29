---
layout: default
title: Implementación Ansible
permalink: /implementacion-de-ansible/
parent: Ansible
has_children: false
has_toc: false
nav_order: 5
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

## Guia Rapida De Ansible Playbook

Esta guia rapida sigue

1. crea un inventario
2. escribe el playbook en tu editor
3. revisa la sintaxis
4. ejecúta el playbook

{: .note }
Recomiendo hacer este ejercicio en una maquina de Ubuntu 24.04.

## Crea un Inventario

```bash
vi inventory.ini
```

Pega este contenido.
```ini
[local]
localhost ansible_connection=local
```

## Escribe el playbook

Guarda esto en un archivo llamado `hello.yml`:

```yaml
---
- name: My first playbook
  hosts: localhost
  gather_facts: false

  tasks:
    - name: Say hello
      ansible.builtin.debug:
        msg: "Hello from Ansible"

    - name: Create a folder
      ansible.builtin.file:
        path: /tmp/ansible-demo
        state: directory
        mode: "0755"

    - name: Write a file
      ansible.builtin.copy:
        content: "managed by Ansible\n"
        dest: /tmp/ansible-demo/hello.txt
        mode: "0644"
```

## Revisa la sintaxis

```bash
ansible-playbook -i inventory.ini hello.yml --syntax-check
```

## Ejecútalo

```bash
ansible-playbook -i inventory.ini hello.yml
```

Para el ejemplo completo ver [Tu primer playbook de Ansible](./ansible-learning-track/article_ansible-track-02_your_first_ansible_playbook_ESP_20261122.md).

Si Ansible no esta instalado empieza aqui: [Instalar, actualizar y usar Ansible con pip en un entorno virtual](./ansible-learning-track/article_ansible-track-01_install_upgrade_and_use_ansible_with_pip_in_a_virtual_environment_ESP_20261210.md)

[Return to main page]({{site.baseurl}}/).
