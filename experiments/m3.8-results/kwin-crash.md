# KWin crash investigation

The M3.7.1 populated review session ended unexpectedly. Two endings were examined separately.

## First review session

- Nested compositor: `kwin_wayland` PID 1169525
- Scope: `blackswan-m371-review-1280x720.scope`
- Signal: SIGABRT
- Time: 31 December 2026, 20:33:33 AWST
- Command: nested `kwin_wayland --width 1280 --height 720` using the host Wayland display

`coredumpctl info` records this stack on the aborting thread:

```text
KWin::GLRenderTimeQuery::query()
KWin::OutputFrame::queryRenderTime()
KWin::OutputFrame::presented(...)
libgallium ioctl
KCrash default handler
SIGABRT
```

The kernel log at 20:33:16 records:

```text
i915 GPU HANG: ecode 12:1:85dffffb, in QSGRenderThread [1169655]
QSGRenderThread context reset due to GPU hang
```

The hang preceded the compositor abort by about 17 seconds. The shell log then reported `EGL_BAD_ALLOC` and loss of the Wayland connection. That disconnect is a consequence of the compositor dying. It is not a second independent failure.

No Black Swan compositor script or effect was implicated. Nested KWin loaded the existing geometry and flight integration. There is no evidence of a Qt assertion in the shell, a PipeWire daemon abort at that timestamp, or a capture-stream teardown as the first fault.

The hanging thread was named `QSGRenderThread`. Nested PID namespaces prevent a confident mapping from host PID 1169655 onto a surviving process. The most likely owner is a Qt Quick client in the nested session, including the Black Swan shell. The abort itself is in KWin, after the GPU reset, while querying render time through Mesa.

The same i915 hang ecode appeared elsewhere on this host during the day. That does not prove the review session was unrelated, but it does show the hang is not unique to one Black Swan code path.

## Second review session

The restarted session ended after about 26.6 minutes with compositor exit 0. There was no second `kwin_wayland` core dump. Teardown coincided with host suspend and resume around 21:18 AWST: i915 GuC firmware reload, clock jump and NetworkManager reconnect. The shell again lost the Wayland connection after the nested compositor went away.

This ending is session teardown during host resume, not a repeat of the SIGABRT.

## Conclusion

The first incident was a nested KWin abort after a host Intel GPU hang. The later Wayland disconnect is subsequent. The second ending was host suspend and resume.

No Black Swan presentation, capture or relationship change was present when the first abort occurred. No specific Black Swan defect was confirmed. Core dumps were inspected and not committed.

Remaining uncertainty: which nested process owned `QSGRenderThread` 1169655, and whether a later GPU hang could again reset KWin's GL context on this Yoga host.

Diagnostics used: `coredumpctl` metadata, kernel journal, nested compositor scope name, and shell disconnect logs. Private application content and core files were not stored in the repository.

Feature work proceeded after this investigation. No serious Black Swan defect was confirmed that would block presentation work.
