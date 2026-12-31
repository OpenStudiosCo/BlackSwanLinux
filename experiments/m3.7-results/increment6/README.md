# M3.7 Increment 6 — Window and compositor boundaries

`CaptureStream.qml` moved from `src/shell/qml/` to `src/platform/kwin/qml/BlackSwan/`. `CaptureView.qml` now receives a stream factory from the adapter. Presentation QML no longer names `CaptureStream`, KService or path launching.

M3.6.2 capture lifecycle was not redesigned. Nested `m341.py capture` passed 63 checks at 1280x720, including invalid IDs, retry exhaustion, graveyard retirement, privacy exclusions and runtime diagnostics.

Another Wayland compositor would still have to reimplement window listing, activation, geometry/Reflow, screencast, lock, fractional scale and flight effects.
