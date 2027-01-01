---
layout: default
title: Provisión Kubernetes
permalink: /provision-de-kubernetes//
parent: Kubernetes
nav_order: 3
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

## Guía sencilla para instalar Kubernetes en Ubuntu

Esta guía instala **MicroK8s**, una distribución ligera de Kubernetes adecuada para aprender y crear un clúster de un solo nodo en Ubuntu. No es una configuración de producción: está pensada para practicar en tu propia máquina o en una máquina virtual. <citation src="1"></citation>

## Requisitos

Necesitas Ubuntu con `snapd` habilitado y conexión a Internet. Para tener espacio para las aplicaciones de prueba, MicroK8s recomienda al menos **4 GB de memoria** y **20 GB de espacio en disco**.

## 1. Instala MicroK8s

Abre una terminal y ejecuta:

```bash
sudo snap install microk8s --classic
```

El comando instala la versión estable disponible en el canal predeterminado de Snap. La instalación puede tardar unos minutos.

## 2. Da acceso a tu usuario

Añade tu usuario al grupo `microk8s` y crea el directorio local que Kubernetes puede usar para su configuración:

```bash
sudo usermod -a -G microk8s "$USER"
mkdir -p ~/.kube
chmod 0700 ~/.kube
```

Para que el cambio de grupo se aplique, cierra sesión y vuelve a iniciarla. También puedes abrir una nueva sesión de grupo en la terminal actual:

```bash
newgrp microk8s
```

## 3. Comprueba que el clúster esté listo

Espera a que MicroK8s termine de iniciar sus componentes:

```bash
microk8s status --wait-ready
```

Después, consulta los nodos:

```bash
microk8s kubectl get nodes
```

Deberías ver el nodo local y su estado. También puedes listar los servicios:

```bash
microk8s kubectl get services
```

MicroK8s incluye su propia versión de `kubectl`, por lo que en esta guía usaremos `microk8s kubectl` para ejecutar comandos de Kubernetes.

## 4. Despliega una aplicación de prueba

Crea un Deployment sencillo con NGINX:

```bash
microk8s kubectl create deployment nginx --image=nginx
```

Comprueba el estado de los pods:

```bash
microk8s kubectl get pods
```

Cuando el pod aparezca como `Running`, la aplicación de prueba estará ejecutándose en el clúster. Este ejercicio sirve para familiarizarte con un Deployment y con los comandos básicos de `kubectl`.

## 5. Activa DNS y almacenamiento local (opcional)

Para practicar la resolución de nombres y el almacenamiento en el clúster, puedes habilitar estos complementos:

```bash
microk8s enable dns
microk8s enable hostpath-storage
```

El complemento de almacenamiento local es útil para pruebas, pero no debe confundirse con una solución de almacenamiento de alta disponibilidad para producción.

## 6. Detén o inicia MicroK8s

Cuando termines de practicar, puedes detener MicroK8s:

```bash
microk8s stop
```

Para iniciarlo de nuevo:

```bash
microk8s start
```

## Próximos pasos

Una vez que el clúster esté funcionando, puedes practicar cómo consultar recursos, eliminar la aplicación de prueba y crear un Service. Para eliminar el Deployment de NGINX:

```bash
microk8s kubectl delete deployment nginx
```

Consulta la [guía oficial de inicio de MicroK8s](https://canonical.com/microk8s/docs/getting-started) para ver opciones de instalación, complementos y configuración de clústeres con varios nodos.

[Return to main page]({{site.baseurl}}/)
