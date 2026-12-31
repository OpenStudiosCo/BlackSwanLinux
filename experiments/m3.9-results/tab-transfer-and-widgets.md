# Tab transfer and widget assessment

This note is the M3.9 preparation for M3.10. No tab-transfer or widget implementation was started.

Nested D-Bus evidence is in [tab-transfer/tab-introspect.json](tab-transfer/tab-introspect.json).

## Tab transfer

Inspected in an isolated nested Black Swan session with Kate, Dolphin and Konsole running:

- Kate exposes `org.freedesktop.Application` (`Activate`, `Open`, `ActivateAction`) and `org.kde.KDBusService.CommandLine`. `org.kde.kate.KateMainWindow` offered `showMessage`. No detach, attach or move-tab method was present.
- Dolphin exposes `org.freedesktop.Application`, `org.freedesktop.FileManager1` (`ShowFolders`, `ShowItems`, `ShowItemProperties`) and `org.kde.dolphin.MainWindow` (`openDirectories`, `openFiles`, `activateWindow`). Those methods open locations. They do not move a live tab to another window.
- Konsole `org.kde.konsole.Window` on `/Windows/1` exposes `sessionList`, `newSession`, `moveSessionLeft`, `moveSessionRight`, `moveView`, `createSplit`, `saveLayoutFile` and `loadLayout`. Those methods reorder or split sessions inside one window, or restore a layout file. They do not move a live session into another Konsole window.
- Konsole `org.kde.konsole.Session` can `sendText` and `runCommand`. That is session control, not tab transfer.
- Command-line reopen remains available: Kate `--startanon` / `-n`, Dolphin `--new-window`, Konsole `--new-tab` and `--layout`. Reopening a document or creating a tab is not live transfer of unsaved or running state.

Firefox and Chrome are installed on the Yoga host. Their documented command-line flags open tabs or windows. They were not launched in the nested audit, and no nested D-Bus tab-transfer interface was demonstrated.

What can be distinguished today:

| Mechanism | What it actually does |
| --- | --- |
| Application tab drag | Owned by the application, when the application implements it |
| Open the same document again | Creates or focuses another view; unsaved state is not transferred |
| Shell window stack | Groups separate windows; documents stay in their original windows |
| Command-line reopen or layout restore | Starts or recreates a process or layout with a URL or saved arrangement |
| Konsole `moveSessionLeft` / `moveView` | Moves a session or split inside one Konsole window |

A Black Swan tab capability should be advertised by the application, not inferred from window titles. The interface would need: tab identity, owning window, detach, attach, and a statement of whether unsaved documents or live terminal sessions survive the move. Black Swan must not inject input or embed foreign windows to fake this.

Kate sessions and Konsole layouts remain the most plausible native starting points. They restore or recreate state. They are not live tab transfer.

## Widgets

Cygnet's music widget is a prototype presentation of media controls. Production must not ship a fake widget.

A later widget presentation should appear only when a real provider exists:

- MPRIS for media transport and metadata
- Existing audio, power and clock providers already used by quick settings
- Optional performance figures from the current system monitor

The Yoga host currently runs `mpris-proxy`. That is not a media player. Widget presentation must stay omitted until a compatible player is present and advertised.

The shell should consume a capability object, not execute application code. Widget availability is independent of Preview / Icon / Hidden. A window preview remains the default unless the user chooses Widget and a compatible provider is present.

Recommended M3.10 scope: keep organisation and Show Desktop, add an honest MPRIS media capability if a player is present, and document application tab APIs only where a real detach/attach interface can be demonstrated. Do not start a universal widget framework. Do not claim tab transfer from document reopening or shell-level window stacks.
