---
layout: default
title: Configurar una identidad de Git
permalink: /configure-identit-git/
parent: Artículos De Git  
has_children: false
has_toc: false
nav_order: 5
---

{: .no_toc }

<details open markdown="block">
  <summary>
    Tabla de contenidos
  </summary>
  {: .text-delta }
- TOC
{:toc}
</details>

---

## Archivar vs. deshabilitar un repositorio en GitHub Enterprise Server

<!-- Wed 2026Nov25 11:50:14 PST  
Tags ......: github, github-enterprise-server, archive, disable, repository, site-admin, howto  
Aplica a ..: GitHub Enterprise Server 3.x (consola de administración del sitio); el archivado también aplica a github.com   -->

Archivar un repositorio lo deja en solo lectura, pero sigue siendo legible y clonable. Deshabilitar es una acción independiente del administrador del sitio que retira el acceso por completo. Este artículo explica la diferencia y muestra cómo deshabilitar un repositorio que ya está archivado.

> **Alcance:** El archivado funciona en github.com y en Enterprise Server. "Disable access" es una acción de administrador del sitio en la consola `stafftools` de Enterprise Server (`https://HOSTNAME/stafftools/...`). github.com, incluido Enterprise Cloud, no tiene `stafftools`, y los propietarios de repositorios no pueden deshabilitar un repositorio allí. Los pasos para deshabilitar de este artículo aplican solo a una instancia autoalojada de Enterprise Server.

## Requisitos previos

- Acceso de administrador del sitio en la instancia de GitHub Enterprise Server (la consola de administración del sitio). Los administradores del repositorio pueden archivar, pero solo los administradores del sitio ven el control para deshabilitar.
- El repositorio está archivado, o estás listo para archivarlo primero. Disable access no requiere archivar primero, pero archivar primero es el orden recomendado.
- Un motivo para registrar, como un hallazgo de una revisión de seguridad o una referencia de ticket/cambio.
- Opcional: la CLI `gh`, con sesión iniciada en tu instancia (`gh auth login --hostname host.example.com`), para una verificación de estado de solo lectura.

## Cuándo archivar

Archiva un repositorio cuando ya no se mantiene activamente pero quieres conservarlo accesible como referencia o con fines históricos. El archivado es adecuado para repositorios que son:
- Proyectos completados
- Obsoletos o reemplazados por otros repositorios
- Sin desarrollo activo, pero que aún deben ser accesibles por motivos de auditoría o cumplimiento

Si el repositorio tiene forks, considera si también deben archivarse o deshabilitarse, ya que archivar el repositorio principal no afecta automáticamente a sus forks.

## Cuándo deshabilitar

Deshabilita un repositorio cuando ya no deba ser accesible en absoluto, normalmente por motivos de seguridad, cumplimiento o administración. Deshabilitar es adecuado para repositorios que:
- Contienen información sensible que no debería ser de acceso público
- Ya no se necesitan y deben retirarse del uso activo
- Requieren intervención administrativa para evitar más accesos

Si el repositorio tiene forks, considera si también deben deshabilitarse, ya que deshabilitar el repositorio principal no afecta automáticamente a sus forks.

## Contexto

Un repositorio pasa por tres estados distintos en su camino de salida, y cada uno es su propia acción:

```
  ┌───────────────┐      ┌───────────────┐      ┌───────────────┐
  │    ACTIVO     │ ───► │   ARCHIVADO   │ ───► │ DESHABILITADO │
  └───────────────┘      └───────────────┘      └───────────────┘
   lectura y escritura    solo lectura,          acceso retirado,
                          aún se puede leer      contenido
                          y clonar               conservado
```

El archivado es una marca. Según la documentación de GitHub, una vez que un repositorio se archiva, sus issues, pull requests, código, etiquetas, hitos, proyectos, wiki, releases, commits, tags, ramas, reacciones, alertas de code scanning, comentarios y permisos pasan a ser de solo lectura. Ya no se pueden agregar ni quitar colaboradores y equipos, y otros usuarios solo pueden hacer fork o marcar con estrella el proyecto. Nada queda oculto: cualquiera que pudiera leer el repositorio antes puede seguir leyéndolo y clonándolo.

Por eso un repositorio archivado puede seguir siendo un problema. Si es público (o visible para toda la instancia), cualquier vulnerabilidad conocida en su código sigue siendo visible, y el código sigue siendo fácil de copiar. Archivar no cierra esa brecha. Deshabilitar sí.

```
┌──────────────┬───────────────────────────────┬──────────────────────────────────────────────────┐
│ Aspecto      │ Archivado                     │ Deshabilitado                                    │
╞══════════════╪═══════════════════════════════╪══════════════════════════════════════════════════╡
│ Definido por │ Administrador del repositorio │ Administrador del sitio                          │
├──────────────┼───────────────────────────────┼──────────────────────────────────────────────────┤
│ Dónde        │ Settings, Danger Zone         │ Consola de administración del sitio, Danger Zone │
├──────────────┼───────────────────────────────┼──────────────────────────────────────────────────┤
│ Alcance      │ Este repositorio              │ El repositorio y todos sus forks                 │
├──────────────┼───────────────────────────────┼──────────────────────────────────────────────────┤
│ Contenido    │ Se conserva, solo lectura     │ Se conserva (no es una eliminación)              │
├──────────────┼───────────────────────────────┼──────────────────────────────────────────────────┤
│ Acceso       │ Aún se puede leer y clonar    │ Acceso retirado                                  │
├──────────────┼───────────────────────────────┼──────────────────────────────────────────────────┤
│ Deshacer     │ Botón Unarchive               │ Consulta a tus administradores del sitio         │
└──────────────┴───────────────────────────────┴──────────────────────────────────────────────────┘
```

La Danger Zone del administrador del sitio ofrece tres acciones independientes. No las confundas:

```
┌────────────────────────┬─────────────────────────────────────────────────────┐
│ Botón                  │ Descripción en la página                            │
╞════════════════════════╪═════════════════════════════════════════════════════╡
│ Unarchive              │ Mark this repository as unarchived and read-write.  │
├────────────────────────┼─────────────────────────────────────────────────────┤
│ Disable access         │ Disable access to the repository and all its forks. │
├────────────────────────┼─────────────────────────────────────────────────────┤
│ Delete this repository │ Delete this repository and all its related content. │
└────────────────────────┴─────────────────────────────────────────────────────┘
```

## Procedimiento para archivar o deshabilitar un repositorio

1. Revisa el estado actual (solo lectura). La API REST informa si el repositorio está archivado y cuál es su visibilidad.

   ```bash
   # --hostname selects your Enterprise Server instance instead of github.com
   gh api --hostname host.example.com repos/jdoe/my-service \
     --jq '{archived, visibility}'
   ```

   Salida de ejemplo (valores representativos):

   ```json
   {"archived":true,"visibility":"public"}
   ```

2. Si el repositorio aún no está archivado, archívalo primero (recomendado, no obligatorio). Abre el repositorio, ve a **Settings**, luego a **Danger Zone**, haz clic en **Archive this repository**, escribe el nombre del repositorio y confirma. Es buena idea cerrar primero los issues y pull requests abiertos y actualizar el README.

3. Revisa los forks antes de continuar. Deshabilitar el repositorio también deshabilita todos los forks de su red, así que confirma que ninguno siga en uso. En la consola de administración del sitio, las páginas **Network** del repositorio listan los forks.

4. Abre la página de administración del sitio para el repositorio. El patrón de la URL es:

   ```text
   https://HOSTNAME/stafftools/repositories/jdoe/my-service/admin
   ```

   NOTA: HOSTNAME es el nombre de host de tu instancia de GitHub Enterprise Server, p. ej., host.example.com. github.com no tiene consola de administración del sitio.

5. Desplázate hasta **Danger Zone**, al final de la pestaña **Admin**.

6. Haz clic en **Disable access** y confirma. Si el cuadro de diálogo pide un motivo, ingresa el hallazgo o la referencia de ticket/cambio. No hagas clic en **Delete this repository**.

## Verificación

1. Abre la pestaña **Overview** del repositorio en la consola de administración del sitio:

   ```text
   https://HOSTNAME/stafftools/repositories/jdoe/my-service/overview
   ```

   La lista de estado en la parte superior debería indicar que el repositorio está deshabilitado. El texto exacto y el diseño varían según la versión, así que compáralo con la página antes de hacer clic en **Disable access**.

   El campo **Visibility** es la configuración de visibilidad, no el estado de acceso, por lo que puede seguir mostrando `public` después de deshabilitar el repositorio. Confía en el indicador de deshabilitado y en el paso 2 siguiente.

2. Abre la URL normal del repositorio (`https://HOSTNAME/jdoe/my-service`) en una sesión sin permisos de administrador del sitio y confirma que el código ya no se sirve (espera una página de no encontrado o de acceso deshabilitado).

3. Abre un fork desde la página **Network** y confirma que también está deshabilitado.

## Advertencias

- **Los forks también se deshabilitan.** El texto de la página dice "Disable access to the repository and all of its forks". Revisa la red antes de hacer clic.
- **Deshabilitar no es eliminar.** Son dos botones distintos. Eliminar borra el repositorio y su contenido; no lo uses cuando el objetivo sea solo cortar el acceso.
- **Archivar no quita un repositorio de los reportes.** Los reportes de dependencias, licencias o vulnerabilidades que listan repositorios pueden seguir mostrando uno archivado o deshabilitado. Avisa por separado a los responsables de esos reportes.
- **La reversibilidad no se muestra en la Danger Zone.** La página ofrece un botón **Unarchive**, pero no un botón equivalente para volver a habilitar. Antes de contar con poder deshacer una deshabilitación, pregunta a los administradores de tu sitio cómo funciona la rehabilitación en tu instancia.
- **Las acciones de administrador del sitio se auditan y son poderosas.** Usa la URL exacta del repositorio y registra el motivo.

## Referencias

- [Archivar repositorios (GitHub Docs)](https://docs.github.com/en/repositories/archiving-a-github-repository/archiving-repositories)
- [Documentación de GitHub Enterprise Server](https://docs.github.com/en/enterprise-server@3.18)
- [API REST: repositorios (GitHub Docs)](https://docs.github.com/en/rest/repos/repos)

[Return to main page]({{site.baseurl}}/)
