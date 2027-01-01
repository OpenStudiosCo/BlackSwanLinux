# Popup placement and containment

Shell-owned menus and combo boxes use `PopupPlacement`. The policy places a popup next to its invoking point, prefers opening upwards from the bottom taskbar, flips or shifts near an edge, and shrinks the popup when it cannot fit so the remaining content can scroll.

## Why earlier clipping fixes were incomplete

The previous window menu was parented to a zero-height layer. The taskbar grew by a fixed menu allowance, and tests checked whether the menu rectangle sat inside that grown taskbar window. A menu could still extend past the output, sit under an application window, or fail to open when the last stacked cell extended under the tray. Combo boxes used default window popups that were not constrained to the short layer-shell surface.

## Current policy

- Window menus are parented to a filled menu layer inside the taskbar window.
- The taskbar grows only enough to hold the open overlay. The exclusion zone stays at the closed height.
- Production menus receive a height limit based on the space above the taskbar and scroll when needed.
- Desktop menus open on a full-output overlay layer so application windows cannot cover them.
- Combo box popups are item popups parented to the hosting window and then contained by `PopupPlacement`.
- Tray and clock tooltips are drawn inside the taskbar instead of using Qt tooltip popups that can land on the control.

Layer-shell windows report `x` and `y` as 0, and `mapToGlobal` stays window-local. Tests convert the menu rectangle to output coordinates from the current output size and the grown taskbar surface. Compact origin is `((outputWidth - taskbarWidth) / 2, outputHeight - taskbarHeight)`. Full Width and Floating Islands use origin `(0, outputHeight - taskbarHeight)`. A passing window-local rectangle is not treated as proof that the menu is on the output. Arrangement or height changes dismiss open taskbar transients so a popup cannot keep a stale anchor.

Menus dismiss on Escape, an outside click, choosing an action, opening another menu, or closing the associated window. Opening Show Desktop also dismisses shell menus and collapses an expanded stack. An expanded stack is a transient anchored popup. Opening another unrelated transient surface dismisses it. Escape dismisses the flyout before it affects Services. Current shell-owned window, desktop, tray and configuration menus are flat lists. If a later control adds a submenu, that submenu uses the same host containment and chooses a side from the remaining space.
