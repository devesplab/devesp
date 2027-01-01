---
layout: default
title: Quitar la suspensión de un usuario
permalink: /suspended-user-git/
parent: Artículos De Git  
has_children: false
has_toc: false
nav_order: 8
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

## Quitar la suspensión de un usuario en GitHub Enterprise Server

<!-- Sun 2026Nov22 12:25:53 PST  
Tags ......: github, ghes, enterprise, user-management, suspend, unsuspend, howto, admin  
Aplica a   : GitHub Enterprise Server (autoalojado); administrador del sitio   -->

Cómo restablecer el acceso de inicio de sesión, push y pull de un usuario suspendido en una instancia autoalojada de GitHub Enterprise Server, usando la interfaz web, el shell de administración o la API REST.

## Requisitos previos

- Derechos de administrador del sitio en la instancia (`https://HOSTNAME`).
- El nombre de usuario de la cuenta suspendida (los ejemplos usan `john`).
- Para el shell de administración: acceso SSH al appliance como `admin` por el puerto 122.
- Para la API REST: un token de acceso personal con el alcance `site_admin`.
- Saber por qué se suspendió la cuenta (consulta Contexto).

## Contexto

Un usuario suspendido no puede iniciar sesión, hacer push ni pull, incluso con credenciales válidas.
Causas comunes:

- Suspensión manual por parte de un administrador del sitio
- Sincronización LDAP: el usuario se deshabilitó o se eliminó del directorio, o quedó fuera del grupo restringido
- Desaprovisionamiento SCIM desde el proveedor de identidad
- Limpieza de usuarios inactivos

Para saber cuál de ellas se aplicó, abre la página de administración del sitio del usuario: muestra
"Account suspended" y el motivo registrado. El registro de auditoría del sitio muestra
quién suspendió la cuenta y cuándo.

## Procedimiento

### Opción A: Interfaz web

1. Abre la página de administración del usuario. Haz clic en la pestaña **Admin** de
   *Site admin / john* (arriba a la derecha, a la izquierda de **Security**), o ve directamente a:

   ```text
   https://HOSTNAME/stafftools/users/john/admin
   ```

   Si la pestaña Admin no hace nada, usa la URL directa.

2. Desplázate hasta la sección roja **Danger zone**. La fila **Account suspension** dice
   "This account is currently suspended". Haz clic en **Unsuspend** a la derecha.

3. En el cuadro de diálogo "Unsuspend john", completa **Provide a reason** (obligatorio),
   por ejemplo una referencia de ticket o de cambio. Luego haz clic en **Unsuspend**.

### Opción B: Shell de administración

Conéctate al appliance y ejecuta la utilidad incluida:

```bash
ssh -p 122 admin@HOSTNAME

ghe-user-unsuspend john
```

### Opción C: API REST

Usa el endpoint de administración del sitio para quitar la suspensión (el motivo es opcional):

```bash
curl -i -X DELETE \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"reason":"Reinstated per ticket/change reference"}' \
  https://HOSTNAME/api/v3/users/john/suspended
```

Salida de ejemplo (el éxito es `204 No Content`):

```text
HTTP/2 204
```

## Verificación

Recarga la página de administración del sitio del usuario. "Account suspended" ya no debería aparecer
bajo **User info**, y la Danger zone ya no debería decir "currently
suspended". Luego pide al usuario que inicie sesión y haga un `git pull` para confirmar
el acceso.

## Advertencias

- Si la suspensión provino de la sincronización LDAP o de SCIM, corrige primero el origen (vuelve a habilitar
  la cuenta en el directorio o en el proveedor de identidad). De lo contrario, la siguiente sincronización
  puede volver a suspender al usuario.
- NO hagas clic en **Delete this account** en la misma Danger zone: elimina todos
  los repositorios, gists y comentarios del usuario.
- NO uses **Rename account** para resolver un problema de acceso. La falla de inicio de sesión
  es causada por la suspensión (o por una discrepancia en el mapeo del proveedor de
  identidad), no por el nombre de usuario.
- Registra siempre una referencia de ticket o de cambio en el motivo. Es la pista
  de auditoría de la reactivación.
- Con Enterprise Managed Users en GitHub Enterprise Cloud, la suspensión sigue
  el estado de aprovisionamiento del proveedor de identidad; corrígela allí.

## Referencias

- Documentación de GitHub: "Suspending and unsuspending users" (guía de administración del sitio de GitHub Enterprise Server)
- Documentación de GitHub: "Command-line utilities" (`ghe-user-suspend`, `ghe-user-unsuspend`)
- Documentación de GitHub: API REST, "Enterprise administration" (usuarios: suspender y reactivar)

[Return to main page]({{site.baseurl}}/)
