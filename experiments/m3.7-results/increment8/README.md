# M3.7 Increment 8 — Architectural verification

## Boundary checks

`m342.py boundaries` passed 12 checks, including:

- `presentation_capability_boundary`
- `services_launch_by_id`

Presentation QML no longer imports KService, KWin capture types, systemd names or `launchFile`.

## Substitutability

- `FixtureCatalogue` replaces KService in unit tests
- `FakeSystemMonitor` keeps missing systemd and process providers distinct
- `FakeAdapter` supplies a capture-stream factory for QML tests

Identity tests confirm desktop-entry IDs, curated shortcuts and compositor window handles remain distinct.

## Remaining fallback

`desktopfile.cpp` is retained for Exec field codes and executable lookup. There is no fallback custom directory scan.
