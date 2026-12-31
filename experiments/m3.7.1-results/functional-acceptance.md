# Functional acceptance

## Builds and unit tests

- Native rebuild used at most four compilation jobs.
- Unit tests: 8/8 after the composition cleanup, including `test_services` and `test_capabilities`.
- QML component tests: 34/34, including `presentationRunsWithFixtureAdapter`.
- Boundary checks: 19/19.

## Nested M3.7.1 and M3.7 suites

Authoritative post-cleanup runs are in [nested-cleanup/](nested-cleanup/).

| Suite | 1280×720 | 1920×1080 |
| --- | --- | --- |
| `m371.py test` | 14/14 | 14/14 |
| `m37.py test` | 30/30 | 30/30 |
| `m342.py display` | 22/22 | 22/22 |
| `m341.py persist` | 14/14 | 14/14 |

The first 1280 `m371.py test` is recorded in [nested/m371-test-1280x720.json](nested/m371-test-1280x720.json). It failed `konsole_profile_follows_light_scheme` because `plasma-apply-colorscheme` was still applying after 0.6 s. The wait was extended. The later 1280 reruns passed.

Exercised launch behaviour includes Services launch, a second application window, preferred terminal, terminal working directory, preferred file manager, resource open, missing applications, hidden applications, desktop menu terminal and file manager, and Konsole Dark/Light profile updates.

## Appearance persistence

`m341.py persist` wrote scheme, accent, icons and fonts, then recovered them after a nested restart at both sizes. Host Plasma remained `Psion` / `buuf-icons-for-plasma`.
