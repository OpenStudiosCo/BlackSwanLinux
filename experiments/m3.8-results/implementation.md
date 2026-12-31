# M3.8 implementation summary

M3.8 adds live taskbar presentation layouts, completes compact overlay access, and joins applications, windows and processes in Services.

## Presentation layouts

`TaskbarLayout` places live preview cells:

- **Flat** keeps the previous independent geometry, spacing and scrolling.
- **Stacked** overlaps neighbouring live previews. Overlap increases with window count. The hovered or focused preview is raised. A modest gap is kept after the focused preview so its controls remain reachable.
- **Angled** uses the same compact placement and a restrained Y-axis rotation, clamped to 18 degrees. The focused preview returns to 0 degrees.

Invalid layout names place as Flat. Layout is stored as `[taskbar] layout` in `desktop.toml`. Restore defaults returns Flat.

`ScheduledBar` applies the layout immediately so hit testing and tests see settled geometry. Capture streams are not duplicated when the layout changes.

## Overlay controls

Hover or keyboard focus still reveals close, and menu or new-window when they fit. If the menu does not fit, a window-actions control opens the same menu. Close remains `requestClose`. New Window uses the existing handle and M3.7.1 launcher path.

## Relationships

`RelationModel` joins catalogue applications, managed windows and sampled processes.

- A catalogue match plus matching PID and start time is confirmed.
- A child of a confirmed process is inferred.
- A PID claimed by two catalogue applications is ambiguous and left unassigned.
- A window without a catalogue match stays unresolved.
- PID reuse is detected from start-time mismatch and treated as unavailable.

Grouped measurements sum unique processes. Overview and Details present those relationships without exposing KWin or KService objects to QML.

## Services

Overview lists application groups with window and process children. Selecting an application, window or process opens Details. Details shows identity, confidence, windows, processes, measurements and supported actions: Activate, Restore, Close window, New window, Show on taskbar, and Presentation.

No new destructive process actions were added.

## Boundaries

Black Swan owns layout policy, relationship semantics, Services presentation and `desktop.toml`. Native adapters still own discovery, launching, KWin windows, PipeWire capture and `/proc`.
