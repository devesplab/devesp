---
layout: default
title: Minikube
permalink: /minikube-en-español/
nav_order: 6
has_children: true
has_toc: false
---

[comment]: # (Adds topnav bar above the main image)
<div class="topnav">
 <a class="active" href="../index">Home</a>
 <a href="../about">About</a>
 <a href="../news">News</a> 
</div> 

# Minikube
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

## Qué es Minikube?

**Minikube** es una herramienta para ejecutar Kubernetes localmente en tu computadora. Crea un clúster pequeño —normalmente de un solo nodo— para que puedas aprender Kubernetes y desarrollar o probar aplicaciones sin necesitar un clúster en la nube. 

Se usa, por ejemplo, para practicar comandos de `kubectl`, desplegar contenedores, probar configuraciones y comprobar cómo funciona una aplicación en Kubernetes antes de llevarla a un entorno más grande. No está pensado como sustituto de un clúster de producción. <citation src="2,5"></citation>

## Requerimientos

En [Empezando con Minikube](https://minikube.sigs.k8s.io/docs/start) de la documentacion offical de Minikube se enumaran los requisitos minimos para operar una instancia de un cluster de Kuberntes:

- 2 CPU o más
- 2 GB de memoria libre
- 20 GB de espacio libre en disco
- Conexión a Internet
- macOS: una de las tres versiones principales más recientes
- Un administrador de contenedores o máquinas virtuales, como Docker, QEMU, Hyper-V, KVM, Parallels, Podman, VirtualBox o VMware Fusion/Workstation
- `kubectl`

## Alternativas

Minikube no es la unica alternativa para aprender K8s en un ambiente local.

Algunas buenas alternativas para aprender Kubernetes localmente son:

Kind
: Ejecuta los nodos de Kubernetes como contenedores. Es una opción sencilla para practicar con `kubectl`, manifiestos y conceptos básicos de clústeres multinodo; también se usa habitualmente para realizar pruebas.

k3d
: Ejecuta clústeres ligeros de K3s dentro de Docker. Se inicia rápidamente y sirve para experimentar con aplicaciones y clústeres locales.

Docker Desktop
: Ofrece un clúster opcional de Kubernetes con interfaz gráfica, lo que puede facilitar el comienzo si ya usas Docker Desktop.

Rancher Desktop
: Una aplicación de escritorio con compatibilidad con Kubernetes, disponible para macOS, Windows y Linux.

MicroK8s
: Una opción ligera, especialmente adecuada para aprender en Ubuntu u otro sistema Linux.

Para empezar, elegiría **Minikube** si te sientes cómodo usando la terminal, o **Docker Desktop** si prefieres una configuración gráfica. Estas herramientas sirven para practicar localmente; un clúster administrado en la nube es otra opción si quieres aprender flujos de trabajo de Kubernetes específicos de la nube.

## Referencias

- [Minikube](https://minikube.sigs.k8s.io/docs/start)
- [Kind](https://kind.sigs.k8s.io)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [Rancher Desktop](https://rancherdesktop.io/)
- [K3d](https://k3d.io/v5.6.3/)
- [MicroK8s](https://canonical.com/microk8s)

[Return to main page]({{site.baseurl}}/)
