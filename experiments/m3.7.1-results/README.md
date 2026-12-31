# M3.7.1 — Desktop capability boundaries and native integration

Starting commit: `5e1e328` M3.7 Native ecosystem integration and capability architecture.

This milestone completes the remaining launch, preference and composition work after M3.7. Black Swan still owns the desktop experience. KDE, KWin and Linux provide implementations of the capabilities that experience requires.

Public `docs/screenshots/` and the Cygnet prototypes were not modified. Host Plasma stayed on `Psion` / `buuf-icons-for-plasma` / Aurorae. Nested sessions used isolated KWin 6.6.7. The host was not provisioned.

## Evidence map

| Topic | Location |
| --- | --- |
| Architecture review | [architecture-review.md](architecture-review.md) |
| Migration matrix | [migration-matrix.md](migration-matrix.md) |
| Capability boundaries | [capability-boundaries.md](capability-boundaries.md) |
| Removed custom code | [removed-custom-code.md](removed-custom-code.md) |
| Package impact | [package-impact.md](package-impact.md) |
| Functional acceptance | [functional-acceptance.md](functional-acceptance.md) |
| Nested suites after cleanup | [nested-cleanup/](nested-cleanup/) |
| First 1280 launch run | [nested/](nested/) |
| Earlier passing 1280 rerun | [nested-rerun/](nested-rerun/) |
| Measurements | [measurements.md](measurements.md), [measure/](measure/) |
| Visual evidence | [visual/](visual/) |
| Sequential regression | [regression/](regression/), [regression-results.md](regression-results.md) |
| Isolated diagnostic reruns | [regression-diagnostic/](regression-diagnostic/) |
| Remaining limitations | [remaining-limitations.md](remaining-limitations.md) |
| M3.8 inventory | [m3.8-feature-inventory.md](m3.8-feature-inventory.md) |

## Architectural result

Consumers launch by identity. Production launching uses KIO jobs. Preferred terminal, file manager, browser and editor roles come from native configuration. `ApplicationCatalog` maps curated shortcuts onto catalogue identities. `PresentationShell.qml` can run with an injected window adapter.

See [docs/architecture/desktop-capabilities.md](../../docs/architecture/desktop-capabilities.md).

## Review session

```sh
python3 tools/sandbox.py kwin --name m371-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  --env QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins \
  -- python3 /home/repo/experiments/m3.7.1-results/review_session.py
```
