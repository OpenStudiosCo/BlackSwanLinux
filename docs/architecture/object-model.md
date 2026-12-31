# Object model

This is a conceptual model of the things the Black Swan desktop observes and presents. Production code currently records the minimum application identity needed for persistent presentation preferences: a desktop-entry id, never a window title, process id or compositor window id. The rest of the graph is introduced as later features need it. The model avoids depending on a particular toolkit or compositor.

The model is a small graph of observed objects with optional capabilities and one or more presentations.

M3.8 implements the smallest useful relationship model for Services. Installed applications, running processes, managed windows and running applications remain distinct identities. Relationships are confirmed, inferred, ambiguous or unavailable. An unresolved identity is preferred to an incorrect assignment. Inspect remains deferred.

## M3.8 relationship rules

`RelationModel` joins the existing catalogue, managed windows and on-demand process samples. It is not a persistent object graph.

- A window matches an installed application when its desktop-entry identity is in the catalogue.
- A window-to-process association is confirmed when the PID is present and the start identity matches, or when no start identity is available.
- If the same PID is claimed by two catalogue applications, the process is ambiguous and remains unassigned.
- A child of a confirmed process is inferred as belonging to that application.
- A window without a catalogue match stays unresolved.
- PID reuse is detected when the window start identity and the current process start identity differ. The association becomes unavailable.
- Grouped CPU and memory sum unique processes. Window rows do not invent a second measurement.

Platform adapters still own KWin window records, KService catalogue entries and `/proc` sampling. Black Swan owns the matching rules and the Services presentation of those relationships.

```text
ProcessGroup ── Process (1..n)
      │
      └── Application ──┬── Window (0..n) ─── Presentation (1..n)
                        ├── Service  (0..n) ─── Presentation (0..n)
                        └── Capability (attached to any of the above)
```

## Entities

### Process and ProcessGroup

A process is an operating system process identified by pid and start time. A process group collects the processes that belong together. On a systemd session the group's key is the cgroup, such as the `app-<desktop-id>-<random>.scope` units used by desktop launchers, with pid as a fallback. Resource usage is measured here from procfs and cgroup accounting.

### Application

An application is a launchable identity, usually a desktop entry id. It is associated with zero or more process groups, windows and services, and it carries configuration. Its available presentations follow from its windows and capabilities.

### Window

A window is compositor state: native surface, logical geometry, workspace, minimisation, focus and title. The existing [KWinWindow](../../src/platform/kwin/qml/BlackSwan/KWinWindow.qml) handle is the experimental form of this record. The compositor owns the pixels, and the model holds only a reference.

### Service

A service is a background or headless unit of work with a lifecycle, such as a systemd unit or a D-Bus name. Dependencies come from the service manager where available.

### Capability

A capability is an optional facet attached to an application, window, service or process group. Each one records the interface it came from, which also feeds inspection.

| Capability | Typical source |
| --- | --- |
| Media playback | MPRIS2 |
| Audio routing | PipeWire |
| Recording and streaming | obs-websocket |
| Service lifecycle | `org.freedesktop.systemd1` |
| Progress and counts | `com.canonical.Unity.LauncherEntry` |
| Status and menus | StatusNotifierItem |
| Background activity | `org.freedesktop.impl.portal.Background` |
| Resource consumption | procfs, cgroups |

### Presentation

A presentation is one on-screen instance of a window, service or application. Appearance lives here: position, rotation, scale, opacity, clipping and transition state. One source can have several presentations at once, such as the desktop window, a taskbar miniature and a switcher entry. The independent settings of a presentation are defined in [presentation.md](presentation.md).

## Awkward cases

- **Many processes.** Browsers and Electron applications are aggregated through their process group.
- **Shared processes.** A browser hosting installed web apps, or a server process shared by several utilities, needs many-to-many links between processes and applications. The window's application id decides where each window belongs, and resource use for a shared process is shown as shared.
- **Many windows.** Windows stay separate entities. Grouping is a presentation decision.
- **Background and headless software.** An application without windows is present through its process groups, services and capabilities.
- **Uncertain identity.** `TasksModel.AppPid` is documented upstream as best effort, and some applications report no desktop entry. Identity resolution keeps the evidence it used so inspection can show it.

## Entity-component concepts

Two ideas from entity-component systems fit. Components are optional, so an object has only the facets that exist for it. Systems then operate on every object carrying a facet, for example a media control updating everything with media playback.

A full ECS with archetypes and per-frame iteration is unnecessary for tens of desktop objects. Typed records and a capability registry capture both ideas. The choice of a concrete implementation is deferred to M4.

## Independence

Compositor-specific access stays behind an adapter that produces window records. Other observations come from procfs, cgroups, D-Bus and desktop entries, which are available on any Linux desktop.
