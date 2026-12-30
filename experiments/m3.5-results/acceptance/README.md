# M3.5 acceptance review

Recorded on 30 December 2026 on the Ubuntu Yoga workstation. Nested sessions used KWin 6.6.7 at 1280x720 and 1920x1080. The host Plasma session, SDDM and the Cygnet v0.1 prototype were left unchanged. Increment 5 has not started.

Full-desktop screenshots were captured with `spectacle` inside the nested compositor. Public product screenshots are in [`docs/screenshots/`](../../../docs/screenshots/).

## Evidence kinds

| Kind | Meaning |
| --- | --- |
| User input | Pointer or keyboard events injected into the nested session, including overlay clicks and EIS keys |
| Internal command | Harness or shell control commands such as `representation`, `choice`, `theme` or `tray` |
| Visual review | Inspection of a full-desktop screenshot |
| Isolated providers | Fake tray providers inside the nested sandbox only |
| Unverified | Attempted, but the session could not present the required condition |
| Failed | Check or review that did not hold |
| Deferred | Later increment or out of scope for this pass |

## Matrix

| Area | Result | Kind | Notes |
| --- | --- | --- | --- |
| Prototype comparison | Recorded | Visual review | Prototype has wallpaper, a full Services manager and simulated tray status. Native overlay corners match. Native desktop is the solid theme colour. Native Services is a launcher drawer. |
| Overlay hide and reveal | Passed | User input | Controls stay hidden until hover or focus. |
| Hover travel from preview to buttons | Passed | User input | Controls remain visible while the pointer moves onto them. |
| Overlay click does not toggle the preview | Passed | User input | Covered by `m35.py` close, menu and new-window checks. |
| New Window on Konsole | Passed | User input | Overlay add control opened a second Konsole window. |
| Keyboard equivalents | Passed | Internal command | Focus, Space, Return and Menu checks in `m35.py`. |
| Unsupported New Window omitted | Passed | Internal command | Probe windows do not show New Window. |
| Contrast on light and dark previews | Passed | Visual review | Overlay controls remained visible on light and dark schemes. |
| Unsaved Kate close, cancel and discard | Passed | User input | Overlay close raised Kate's prompt. Escape cancelled. Alt+D discarded. |
| Preview, Icon and Hidden | Passed | Internal command | Icon compacted every Konsole window. Hidden windows remained listed in Services. |
| Services recovery of Hidden apps | Passed | Visual review | Screenshot 09 shows the hidden Konsole rows. The walkthrough wait for drawer state failed even though the rows were present. |
| Persistence across shell restart | Passed | Internal command | `presentation_preferences_survive_shell_restart`. |
| Scale versus Reflow on Konsole | Passed | Visual review | Scale keeps tiny scaled text. Reflow resizes the minimized window so the preview stays readable. |
| Widget omitted | Passed | Visual review | Window menu lists Preview, Icon and Hidden only. |
| Overflow with real windows | Failed then recovered | Internal command | Eight extra Konsoles at 1280x720 did not overflow. Recapture used synthetic probes. |
| Overflow wheel, drag, keyboard, clamp | Passed | Internal command | `m35.py` overflow checks. |
| Hover after overflow scroll | Passed | User input | Recapture hovered a revealed probe cell. |
| Close and new windows during overflow | Passed | Internal command | Suites drop overflow probes gradually so KWin is not asked to destroy dozens of streams at once. |
| Capture suspend and resume | Passed | Internal command | `repeated_suspend_resume` and `repeated_pause_resume` passed at both sizes in the acceptance regression. `Host is down` did not recur. |
| Tray clock and date | Passed | Visual review | Nested clock and date rendered. |
| Nested production audio | Passed | Visual review | Quick settings showed Dummy Output. Host audio was not changed. |
| Nested NetworkManager and UPower | Passed | Visual review | Reported unavailable on the dummy system bus. |
| Isolated fake-provider transitions | Passed | Isolated providers | `m36.py test`. |
| Quick settings and taskbar configuration | Passed | User input | Nested production panels opened and dismissed. |
| StatusNotifier register, remove, overflow, menus | Passed | Isolated providers | Fake items in `m36.py test`. |
| Hung StatusNotifier item | Passed | Isolated providers | Clock opened within 2 s while a hung item was registered. |
| Keyboard dismissal and focus restoration | Passed | Internal command | Escape closed quick settings and configuration. |
| Coarse-pointer overlay | Unverified | Unverified | Nested session reported hover effects. `touch_controls_follow_hover_capability` is skipped. |
| Native wallpaper | Deferred | Deferred | Public screenshots show the solid theme colour. |
| Inspect, full Services manager, Widget/MPRIS, Control Panel | Deferred | Deferred | Later increments. |
| Screencast | Deferred | Deferred | ffmpeg capture against the nested compositor was not kept. |

## Screenshots

1. [Several populated previews](01-several-populated-previews.png)
2. [Hover controls on Kate](02-hover-kate.png)
3. [Hover controls on Konsole](03-hover-konsole.png)
4. [Window context menu](04-window-context-menu.png)
5. [New application window](05-new-application-window.png)
6. [Unsaved-document close confirmation](06-unsaved-document-close-confirmation.png)
7. [Multiple windows of one application](07-multiple-windows-one-application.png)
8. [Icon and Preview together](08-icon-and-preview.png)
9. [Hidden application recovery through Services](09-hidden-application-recovery.png)
10. [Taskbar overflow](10-taskbar-overflow.png)
11. [Quick settings](11-quick-settings.png)
12. [Taskbar configuration](12-taskbar-configuration.png)
13. [Light appearance](13-light-appearance.png)
14. [Dark appearance](14-dark-appearance.png)
15. [Scale presentation](15-scale-presentation.png)
16. [Reflow presentation](16-reflow-presentation.png)

Review notes from the recapture: the first new-window shot caught a KWin size overlay and an unfinished preview; the first Icon shot was taken before the second Konsole cell compacted; later shots waited for live previews and for Icon to apply to every window of the application.

A populated visible nested 1280x720 session is left running for manual review, with Kate, Konsole, Dolphin and System Settings.
