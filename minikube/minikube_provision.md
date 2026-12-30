---
layout: default
title: Provisión Minikube
permalink: /minikube-provision/
parent: Minikube
has_children: true
has_toc: false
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

## Instalacion y Configuración de Minikube

Una forma sencilla de configurar Minikube en macOS es instalarlo con **Homebrew** y usar **Docker Desktop** como controlador:

**Comprueba los requisitos:** Necesitas una versión compatible de macOS, conexión a Internet y suficientes recursos libres (al menos 2 CPU, 2 GB de memoria y 20 GB de espacio en disco). Instala e inicia Docker Desktop. <citation src="2"></citation>

Instala Minikube en MacOS:

   ```bash
   brew install minikube
   ```

Inicia el clúster local de Kubernetes:

   ```bash
   minikube start --driver=docker
   ```

   La primera vez puede tardar un poco porque se descargan los componentes necesarios. <citation src="2"></citation>

Comprueba que esté en ejecución:

   ```bash
   minikube status
   ```

Usa Kubernetes:

Si ya tienes `kubectl`, prueba:

   ```bash
   kubectl get nodes
   ```

   O usa la versión que proporciona Minikube:

   ```bash
   minikube kubectl -- get nodes
   ```

   Minikube puede proporcionar `kubectl` de esta manera si no lo has instalado por separado. <citation src="2"></citation>

Para detener el clúster más adelante, ejecuta `minikube stop`.

## Referencias

- Documentacion en linea de [Minikube](https://minikube.sigs.k8s.io/docs/start)

[Return to main page]({{site.baseurl}}/).