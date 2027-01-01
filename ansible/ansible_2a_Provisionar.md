---
layout: default
title: Provisión Ansible
permalink: /provision-de-ansible/
parent: Ansible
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

## Instalacion y Configuración de Ansible

Ansible se instala en un equipo de control, desde el cual puedes automatizar tareas en otros sistemas. Para empezar, puedes instalar el paquete `ansible` desde el PPA de Ansible, tal como se describe en la guía oficial.

### Actualiza la información de paquetes

Abre una terminal y ejecuta:

```bash
sudo apt update
```

### Añade el PPA de Ansible

Instala la herramienta necesaria para administrar repositorios y agrega el PPA:

```bash
sudo apt install software-properties-common
sudo add-apt-repository --yes --update ppa:ansible/ansible
```

### Instala Ansible

```bash
sudo apt install ansible
```

### Comprueba la instalación

Verifica que Ansible esté disponible y consulta su versión:

```bash
ansible --version
```

### Ejecuta una prueba local

Puedes comprobar que Ansible responde ejecutando el módulo `ping` en el mismo equipo:

```bash
ansible localhost -m ansible.builtin.ping -c local
```

Si la prueba funciona, verás una respuesta con `"ping": "pong"`. Este módulo verifica que Ansible pueda comunicarse con el destino; no envía una solicitud de red ICMP como el comando tradicional `ping`.

## Pasos a Seguir

Hemos instalado Ansible, pero como lo usamos?

El equipo donde instalaste Ansible funciona como **nodo de control**. Desde allí, puedes administrar otros equipos —llamados **nodos administrados**— generalmente mediante SSH. Para continuar, aprende a crear un inventario y ejecutar un comando en una máquina de prueba antes de escribir playbooks.

## Referencias

- [guía oficial de instalación de Ansible](https://docs.ansible.com/projects/ansible/latest/installation_guide/intro_installation.html)
- [instrucciones oficiales para Ubuntu](https://docs.ansible.com/projects/ansible/latest/installation_guide/installation_distros.html#installing-ansible-on-ubuntu) para ver detalles y alternativas.

[Return to main page]({{site.baseurl}}/)
