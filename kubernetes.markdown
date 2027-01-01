---
layout: page
title: Kubernetes
permalink: /kubernetes-en-español/
nav_order: 7
has_children: true
has_toc: false
---

[comment]: # (Adds topnav bar above the main image)
<div class="topnav">
 <a class="active" href="../index">Home</a>
 <a href="../about">About</a>
 <a href="../news">News</a>  
</div> 

{: .no_toc }

<details open markdown="block">
  <summary>
    Table of contents
  </summary>
  {: .text-delta }
- TOC
{:toc}
</details>

## Kubernetes: una plataforma para gestionar aplicaciones en contenedores

Las aplicaciones modernas suelen ejecutarse en varios contenedores y necesitan mantenerse disponibles mientras cambian o crecen. Kubernetes ayuda a coordinar esos contenedores: permite desplegar aplicaciones, ajustar la cantidad de instancias y administrar cómo se ejecutan en un clúster. En lugar de tener que gestionar cada contenedor manualmente, se describe el estado deseado y Kubernetes trabaja para que el entorno se acerque a esa configuración.

## De los conceptos básicos a las aplicaciones

Esta serie de artículos te guiará desde los fundamentos hasta las tareas habituales de administración. Empezaremos con los clústeres, los nodos y los *pods*, que son la unidad básica donde Kubernetes ejecuta uno o más contenedores. Después veremos recursos como *Deployments*, que ayudan a gestionar aplicaciones y actualizar sus pods de manera controlada, y *Services*, que ofrecen una forma estable de acceder a grupos de pods aunque estos cambien.  

## Aprender haciendo

Kubernetes se entiende mejor con práctica. En los ejemplos podrás crear recursos, aplicar configuraciones, consultar su estado y observar cómo responde el clúster. Herramientas como `kubectl` te permitirán interactuar con la API de Kubernetes desde la línea de comandos. Es recomendable comenzar en un entorno local o de pruebas, donde puedas experimentar sin afectar aplicaciones importantes.

## Una ruta gradual y realista

A medida que avances, podrás estudiar configuración, almacenamiento, redes, escalado y resolución de problemas. También aprenderás a leer archivos YAML y a comprender cómo se relacionan los recursos de Kubernetes. No es necesario dominar todos esos temas desde el principio: una base sólida en pods, Deployments, Services y `kubectl` hará que los conceptos más avanzados sean más fáciles de abordar.

Kubernetes es una plataforma amplia, y la forma de utilizarla puede variar según el entorno y las necesidades de cada equipo. Por eso, estos artículos buscan ayudarte a comprender los principios, practicar con ejemplos y tomar decisiones informadas, no solo memorizar comandos. Para profundizar, consulta la [documentación oficial de Kubernetes](https://kubernetes.io/docs/), que incluye conceptos, tutoriales y guías de referencia.

[Return to main page]({{site.baseurl}}/).
