---

layout: default
title: macOS desktop zoom
permalink: /macOS-desktop-zoom-shell/
parent: MacOS
# grand_parent: Linux
has_children: false
has_toc: false
nav_order: 90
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
  
## Amplía el escritorio de macOS con el teclado y un Magic Mouse

<!-- Fri 2026Dec04 15:21:31 PST
Tags ......: macos, accessibility, zoom, keyboard, magic mouse, desktop  
Aplica a   : macOS (Accessibility > Zoom), Magic Mouse   -->

Usa la función Accessibility Zoom de macOS para ampliar toda la pantalla con atajos de teclado y un gesto de desplazamiento del Magic Mouse.

## Requisitos previos

- Una Mac con una versión reciente de macOS que tenga **System Settings** (las versiones anteriores lo llaman System Preferences y tienen una distribución ligeramente distinta).
- Un Magic Mouse, o cualquier mouse con superficie de desplazamiento, para el gesto de desplazamiento. Los atajos de teclado funcionan sin mouse.

## Contexto

macOS tiene dos tipos distintos de zoom. Confundirlos es la fuente de confusión más común.

```text
┌────────────────────┬─────────────────────────┬─────────────────────────┐
│ Tipo               │ Qué amplía              │ Cómo activarlo          │
╞════════════════════╪═════════════════════════╪═════════════════════════╡
│ Accessibility Zoom │ Todo el escritorio      │ Atajos o modificador +  │
│                    │ (pantalla) en todas las │ desplazamiento (abajo)  │
│                    │ apps                    │                         │
├────────────────────┼─────────────────────────┼─────────────────────────┤
│ Zoom de app        │ El contenido dentro de  │ Cmd +, Cmd -, Cmd 0     │
│                    │ una app (navegador,     │ o Smart zoom (doble     │
│                    │ editor, ...)            │ toque con un dedo)      │
└────────────────────┴─────────────────────────┴─────────────────────────┘
```

Un Magic Mouse no tiene gesto de pellizco. El zoom de pellizco es una función del trackpad. En un Magic Mouse, el zoom de toda la pantalla se hace con una tecla modificadora más el gesto de desplazamiento.

## Procedimiento

### 1. Activa Accessibility Zoom

1. Abre **System Settings** > **Accessibility** > **Zoom**.
2. Activa **Use keyboard shortcuts to zoom**.
3. Activa **Use scroll gesture with modifier keys to zoom**.
4. Elige la tecla modificadora en el menú desplegable junto a esa opción: **Control** (predeterminada), **Option** o **Command**.

### 2. Amplía con el teclado

Con la opción anterior activada, usa estos atajos:

```text
┌──────────────────────────────┬─────────────────────┐
│ Acción                       │ Atajo               │
╞══════════════════════════════╪═════════════════════╡
│ Acercar                      │ Option+Command+=    │
├──────────────────────────────┼─────────────────────┤
│ Alejar                       │ Option+Command+-    │
├──────────────────────────────┼─────────────────────┤
│ Activar o desactivar el zoom │ Option+Command+8    │
├──────────────────────────────┼─────────────────────┤
│ Alternar imágenes suavizadas │ Option+Command+\    │
└──────────────────────────────┴─────────────────────┘
```

Cada pulsación de acercar o alejar cambia la ampliación un paso. Mantén las teclas presionadas para repetir.

### 3. Amplía con el Magic Mouse

1. Mantén presionada la tecla modificadora que elegiste (predeterminada **Control**).
2. Desplázate hacia arriba con un dedo sobre la superficie del mouse para acercar.
3. Desplázate hacia abajo con un dedo para alejar.

Suelta la tecla modificadora para dejar de ampliar. La pantalla se queda en la ampliación actual y sigue al puntero.

### 4. Amplía solo dentro de una app

Para un navegador, un editor o un documento, usa el zoom de la app. No afecta al resto del escritorio.

```text
┌──────────────────────┬─────────────────────┐
│ Acción               │ Atajo               │
╞══════════════════════╪═════════════════════╡
│ Acercar              │ Command+ (más)      │
├──────────────────────┼─────────────────────┤
│ Alejar               │ Command- (menos)    │
├──────────────────────┼─────────────────────┤
│ Restablecer al 100%  │ Command+0           │
└──────────────────────┴─────────────────────┘
```

Algunas apps (Safari, Preview) también admiten **Smart zoom**: doble toque con un dedo en el Magic Mouse. Actívalo en **System Settings** > **Mouse** > **Smart zoom**.

## Verificación

1. Presiona `Option+Command+8` para activar el zoom y luego `Option+Command+=` una vez. La pantalla se amplía alrededor del puntero.
2. Mantén presionada `Control` y desplázate hacia arriba en el Magic Mouse. La ampliación aumenta.
3. Presiona `Option+Command+8` otra vez para desactivar el zoom.

Para leer los ajustes desde Terminal (solo lectura):

```bash
# 1 = keyboard shortcuts for zoom enabled
defaults read com.apple.universalaccess closeViewHotkeysEnabled

# 1 = modifier + scroll gesture enabled
defaults read com.apple.universalaccess closeViewScrollWheelToggle
```

Salida de ejemplo:

```text
1
1
```

Si la tecla modificadora nunca se cambió del valor predeterminado, es posible que la clave `closeViewScrollWheelModifiersInt` no exista. En ese caso `defaults` informa que el par dominio/valor predeterminado no existe, lo cual es normal.

## Advertencias

- Los ajustes hechos en la interfaz surten efecto de inmediato. Prefiere la interfaz a `defaults write` para estas claves, porque el demonio de ajustes de Accesibilidad puede no tomar un valor cambiado hasta que cierres sesión.
- Si `Control` + desplazamiento no hace nada, verifica que la opción esté activada y que otra herramienta no use el mismo modificador. Las apps de escritorio remoto y de máquinas virtuales suelen capturar `Control` u `Option`.
- Si los atajos no hacen nada, revisa **System Settings** > **Keyboard** > **Keyboard Shortcuts** > **Accessibility** por conflictos.
- El zoom amplía solo la pantalla. No cambia la resolución de pantalla ni el tamaño de las ventanas.

## Referencias

- Apple Support, [macOS User Guide](https://support.apple.com/guide/mac-help/welcome/mac):
  - "Zoom in on items on Mac"
  - "Use Multi-Touch gestures on your Mac" (sección de Magic Mouse)

[Return to main page]({{site.baseurl}}/)
