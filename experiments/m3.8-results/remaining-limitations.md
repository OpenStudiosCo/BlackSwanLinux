# Remaining limitations

- Flat remains the production default. Stacked and Angled are evaluation layouts pending design review.
- Compact overlap can make a neighbour harder to identify until hover or keyboard focus raises it.
- User-adjustable overlap, angle and spacing were not added.
- Overview groups currently start expanded rather than collapsed.
- Details Presentation opens taskbar settings. Per-application Preview / Icon / Hidden remains on the window menu.
- Relationship matching does not yet use cgroups. Parent PID inference can attach a short-lived helper such as `git` to Kate when that child is observed.
- Ambiguous shared processes stay unassigned. That is intentional.
- Nested Spectacle recording is unavailable because the isolated session has no desktop portal. Host `x11grab` of the nested Wayland window produced a black frame and was discarded. Genuine interactive screencasts were not obtained.
- With two windows, Stacked and Angled remain close to Flat because overlap is modest.
- Exited Kate helper processes with an empty command line can remain in the background list until the next sample. They stay unassigned.
- Nested Konsole can print `Failed to create stream fd` because the sandbox has no journald socket.
- GPU busy counters were unavailable on this host.
- The M3.7.1 review abort was a nested KWin failure after a host GPU hang. It was not reproduced during M3.8, and no Black Swan compositor defect was confirmed.
- Sequential capture and window-control checks remain intermittently flaky in earlier suites.
- Public `docs/screenshots/` remain the reviewed M3.6.1 set.
- VM, Dell hardware and installed-session validation remain separate.
- Inspect, widgets, history and notifications remain deferred.
