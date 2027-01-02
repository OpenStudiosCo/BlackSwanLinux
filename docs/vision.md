# Black Swan Linux

Black Swan Linux is an experimental desktop Linux distribution for experienced users who still want computers to be exciting. It innovates at the desktop experience layer and reuses mature upstream infrastructure everywhere else.

## Goals

- A minimal desktop with wallpaper, a taskbar and conventional overlapping windows. The implemented shell now supports Compact, Full Width and Floating Islands arrangements.
- A live taskbar whose default entry is a miniature of the application's window.
- Services, a single interface for launching, inspecting and managing software.
- Existing Linux applications that work without knowing about Black Swan.
- A desktop that users can inspect and change through readable, version-controlled configuration.
- Reliable support for development, gaming, media playback and media production.
- A desktop whose behaviour and appearance stay independent of its host platform, maintained as an ongoing requirement. See [platform independence](architecture/platform-independence.md).

## Provisional decisions

These are starting assumptions and can change with evidence.

- Ubuntu 26.04 LTS as the base, provisioned with Ansible.
- Wayland with XWayland compatibility.
- Existing applications, open-source technology and open standards.
- No community-maintained AUR-style repository for core functionality.
- No AI-generated visual assets.
- Independence from Omarchy and its ecosystem.

## Philosophy

The principles behind these goals are set out in [philosophy.md](philosophy.md). Engineering craftsmanship is in [CONVENTIONS.md](../CONVENTIONS.md). Their architectural consequences are in [presentation.md](architecture/presentation.md), [rendering.md](architecture/rendering.md) and [object-model.md](architecture/object-model.md). The post-M3.9.4 implementation review is in [architecture/assessment.md](architecture/assessment.md).

## Status

The production desktop is a Qt/QML shell on KWin without plasmashell. Earlier candidate studies remain in the architecture notes. Enlightenment is paused. Plasma remains the reference session. The independent shell is the functioning implementation.

The [desktop specification](specification.md) records established behaviour. Capability ownership is in [architecture/desktop-capabilities.md](architecture/desktop-capabilities.md). M3.7.1 completed native launching, preferred applications and the remaining catalogue boundary. M3.8 adds selectable Flat, Stacked and Angled live-preview layouts and Services relationships among applications, windows and processes. Flat remains the default. M3.9 adds contained menus, native Show Desktop, user taskbar reordering and manual window stacks. M3.9.1 keeps those stacks identifiable while expanded and dismisses the flyout as a transient popup. M3.9.2 adds Compact, Full Width and Floating Islands arrangements and Small, Medium, Large and Spacious taskbar heights. Compact at 136 px remains the default pending visual review. M3.9.4 keeps every eligible window accounted for in the taskbar inventory, including manual stacks, through focus changes, launches, overflow and preview failure. M3.9.4.1 presents the flyout representative from reusable preview content, so the taskbar count badge stays on the taskbar anchor. M3.9.5 presents Angled live cards in Isometric or Perspective styles. M3.9.6 adds screen-edge placement, Adaptive thickness, Dark, Light and Neon appearance, and optional cinematic effects. M3.9.6.1 keeps visible task surfaces reliably clickable and shows optional window titles above live previews. M3.9.6.2 presents Angled cards as blades with integrated title bezels and a retractable taskbar. Flat remains the default pending visual review. Preview scheduling is covered in [architecture/scheduling.md](architecture/scheduling.md).

The behaviour established so far is in the [desktop specification](specification.md). Workloads are covered in [architecture/workloads.md](architecture/workloads.md). The development setup is in [development/environment.md](development/environment.md).

## Origins

The [2023 concept article](https://paulbrzeski.com/2023/11/17/creating-the-next-generation-desktop-environment/) proposed a taskbar that shows live previews of open windows and exposes close, menu and new-window controls on hover. It also recorded the cost of fragile desktop integrations and of setups that are hard to reproduce. The author's suggestion to begin with a taskbar on top of an existing desktop matches the order of this study.

The article's broader idea of mixing local, Windows and cloud applications in one desktop is out of scope for this study. Remote desktop and screen sharing compatibility remain in scope.

## Cygnet prototypes

[Cygnet v0.1](<../prototypes/desktop/Cygnet v0.1.html>) is the interaction design reference. It is preserved unchanged (SHA-256 `5b92ef9cff97f870ec4cfb6ec53dae289440915798ea9130f86b625d1d7d3d6d`).

[Cygnet v0.2](../prototypes/desktop/Cygnet-v0.2.html) is the selected visual synthesis and current visual design reference. It keeps the v0.1 interaction model. [Cygnet Studies](../prototypes/desktop/Cygnet-Studies.html) records the earlier Still Water, Metropolis and Afterglow explorations. The relationship, including the production Services launcher alignment issue, is recorded in [design/prototypes.md](design/prototypes.md). Production capabilities remain those in the [desktop specification](specification.md).

Its previews are scaled DOM clones refreshed every 600 ms and after input. When a window is dismissed, the preview is rebuilt from prototype state. Its service list, processes and resource figures are simulated.

### Mapping to real interfaces

| Cygnet behaviour | Real interface | Assessment |
| --- | --- | --- |
| Wallpaper and minimal desktop | Compositor background or layer-shell surface | Available upstream |
| Single floating taskbar | Panel or layer-shell surface with an exclusive zone | Available upstream; needs styling |
| Overlapping, movable, resizable windows with stacking and focus | Stacking window manager | Available upstream |
| Animated window previews | Compositor mirror or per-window capture | Candidate dependent; the main uncertainty |
| Previews of minimized windows | Compositor must keep the client drawing | Candidate dependent |
| Previews of closed or never-opened services | None; no window surface exists | Gap. Fall back to an icon, a cached last frame or a widget |
| Live preview of Services itself | Shell renders a compact live widget | Approximation built by Black Swan |
| Click preview to raise, click again to minimize | Window management API | Available upstream |
| Minimize and close both dismiss the window | Distinct minimize and close operations | Revise: closing destroys the window and usually its process |
| Taskbar close also hides the entry permanently | Close window | Revise: closing should not change persistence settings. Hiding is a separate action |
| Default preview mode | Configuration default | Clarify: Firefox starts hidden in Cygnet and unlisted entries default to hidden |
| Hover controls for menu, close and add | Shell overlay on the preview | Black Swan work. Hover-only controls need keyboard equivalents |
| Add another window | Desktop Actions `New Window` or relaunch | Approximate. Depends on the application |
| Multiple windows of one application | One entry per window or grouping | Only sketched in Cygnet. Needs a grouping policy |
| Widget mode for every service | Capability adapters such as MPRIS | Partial. Most applications expose no compact controls |
| Terminal and note content in widgets | Not generally exposed | Gap. Use the window title where needed |
| Sync progress and pause | App-specific API or launcher progress | App-specific |
| Application icon and accent colour | Desktop entry icon, `xdg-toplevel-icon` | Icon available. Accent colour can be derived or configured |
| Window-specific context menu | Shell menu plus application actions | Black Swan work |
| Right-click inside an application opens a desktop menu | Application owns its input | Revise: limit desktop menus to the shell and compositor decorations |
| Escape dismisses and `/` opens Services | Desktop shortcut with a modifier | Revise: Cygnet's Ctrl+Shift+K is the workable pattern, moved to a Super-based binding if editors conflict |
| Custom titlebar button | Server-side decoration | Partial. Client-side decorated applications cannot show it. Use the taskbar menu and a shortcut |
| Clicking wallpaper clears the desktop | Show-desktop action | Keep as an optional binding. Accidental clicks make it a poor default |
| Inspect service | Shell view of the entry's resolved state and adapters | Black Swan work |
| Inspect desktop components | Readable configuration and inspectable shell source | Depends on the shell technology |
| Services overview and process tree | procfs and cgroups | Available. Grouping to applications needs heuristics |
| CPU and memory per process | procfs | Available |
| Disk I/O per process | `/proc/<pid>/io` | Approximate. I/O for other users' processes is restricted |
| Network per process | No simple unprivileged source | Gap or approximation |
| GPU per process | DRM fdinfo or NVML | Approximate and driver dependent |
| Suspend, end, renice, restart | Signals, `setpriority`, systemd | Restart is only well defined for systemd units or known launchers |
| Installed programs by kind | Desktop entries, AppStream, systemd units, package data | GUI is reliable. CLI and system components are fuzzy |
| Startup applications and impact | XDG autostart and systemd user units | Listing available. Impact is an estimate |
| App history | Persistent accounting | Requires Black Swan collection |
| Settings panels | Existing settings tools and D-Bus services | Reuse upstream tools where possible |
| Quick settings for network, volume and battery | NetworkManager, PipeWire, UPower | Available upstream |
| System tray | StatusNotifierItem | Cygnet has no third-party tray items. Real ones are needed |
| Taskbar display preferences | Declarative configuration | Cygnet uses browser storage |
| Small displays | Responsive layout | At about 12% of screen height the bar is costly on 1280x720 |
| Many entries | Overflow handling | Cygnet scrolls horizontally. Needs a policy for 10 to 20 windows |

### Not represented in Cygnet

Workspaces, multiple displays, notifications, the lock screen, display configuration, accessibility for assistive technology, fullscreen behaviour and drag and drop all need design later.

### Assets

The wallpaper photo is credited to William Croucher on Unsplash and has its own licence. The embedded fonts are under the SIL Open Font License. Neither should be assumed to be covered by the repository's GPL-3.0 licence.

Cygnet v0.2 embeds Perth photography, OFL fonts, Lucide sidebar icons and a temporary swan placeholder. The asset register is in [design/assets.md](design/assets.md).
