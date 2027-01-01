---
layout: default
title: Conceptos Kubernetes
permalink: /conceptos-de-kubernetes/
parent: Kubernetes
nav_order: 1
---

## Conceptos generales de Kubernetes

Kubernetes es una plataforma de código abierto para administrar aplicaciones que se ejecutan en contenedores. En vez de gestionar cada contenedor de forma aislada, permite describir cómo debería ejecutarse una aplicación y coordina recursos para acercar el sistema a ese estado. Puede ayudar con tareas como desplegar aplicaciones, escalar cargas de trabajo y recuperarse de ciertos fallos.

## Clústeres, plano de control y nodos

Un **clúster** es el conjunto de componentes que ejecuta Kubernetes. Se organiza, a grandes rasgos, en un **plano de control**, que administra el clúster, y uno o más **nodos**, que proporcionan los recursos donde se ejecutan las aplicaciones. El plano de control toma decisiones sobre el estado del clúster; los nodos alojan las cargas de trabajo.

## Pods y cargas de trabajo

Un **pod** es la unidad más pequeña que Kubernetes puede desplegar. Contiene uno o más contenedores que comparten ciertos recursos, como la red. En la práctica, normalmente no se crean y administran pods de manera aislada: se utilizan recursos de nivel superior, como un **Deployment**, para mantener la cantidad deseada de pods y facilitar actualizaciones de una aplicación.

## Services y comunicación

Los pods pueden reemplazarse durante la operación, por lo que sus direcciones individuales no siempre son estables. Un **Service** proporciona un punto de acceso estable a un conjunto de pods y ayuda a dirigirles el tráfico. Así, otras aplicaciones o usuarios pueden comunicarse con la carga de trabajo sin depender de la dirección cambiante de un pod específico.

## Estado deseado y reconciliación

Kubernetes suele utilizar un enfoque **declarativo**: se especifica el estado que se quiere obtener, por ejemplo, cuántas instancias de una aplicación deben ejecutarse. Los controladores observan la diferencia entre ese estado deseado y el estado actual, y realizan acciones para reducirla. Este ciclo de observación y ajuste es una idea central para comprender cómo Kubernetes administra las cargas de trabajo.

## Configuración y organización

Los recursos de Kubernetes suelen describirse en archivos YAML y aplicarse mediante herramientas como `kubectl`. Los **Namespaces** permiten organizar y aislar grupos de recursos dentro de un clúster; son útiles, por ejemplo, para separar proyectos o equipos cuando el entorno lo requiere. No todos los recursos pertenecen a un namespace: algunos, como los nodos, existen a nivel del clúster.

## Qué no hace Kubernetes por sí solo

Kubernetes coordina aplicaciones en contenedores, pero no reemplaza todas las herramientas del ciclo de desarrollo. Por sí solo, no compila el código fuente ni define un flujo de CI/CD. Los equipos integran Kubernetes con herramientas de construcción, pruebas, entrega, monitoreo y registro según las necesidades de sus proyectos.

## Cómo empezar

Para aprender estos conceptos, puedes crear un entorno de pruebas y practicar con una aplicación sencilla. Observa cómo se relacionan los pods, los Deployments y los Services; luego consulta el estado de los recursos con `kubectl`. La [documentación oficial de Kubernetes](https://kubernetes.io/docs/concepts/) ofrece explicaciones más detalladas sobre arquitectura, cargas de trabajo, redes, almacenamiento, configuración y seguridad.

[Return to main page]({{site.baseurl}}/)
