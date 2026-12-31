# Sequential regression

One sequential regression was run at 1280×720 and 1920×1080. Assertions were not weakened. A second full sequential regression was not started.

Results: [regression/regression.json](regression/regression.json)

| Size | Specification | Failed suites |
| --- | --- | --- |
| 1280×720 | 370 passed, 2 failed | `m35.py test`: `close_control_does_not_toggle_preview`, `overflow_keyboard_reveals_focused_cell` |
| 1920×1080 | 372 passed | `m32.py test`: `repeated_suspend_resume` |

The 1920 specification check passed because `repeated_suspend_resume` is a scheduled-shell capture check rather than a named specification row. The suite itself failed.

## Isolated diagnostic reruns

Recorded separately in [regression-diagnostic/](regression-diagnostic/). Isolated passes are not treated as a sequential pass.

| Suite | Result |
| --- | --- |
| `m35.py test` 1280×720 | 51/51, touch check skipped |
| `m32.py test` 1920×1080 | 62/62 |

The first `m32` 1920 failure reported `could not store a cached frame` and `no capture stream was offered` during repeated suspend/resume. That matches the known intermittent capture behaviour from M3.6.2 and M3.7.

The first `m35` 1280 close click left both probe windows open. The same close rectangle succeeded on the isolated rerun. Keyboard overflow reveal also succeeded on the isolated rerun, with the last cell at x=1040 rather than x=1052.

`m371.py test` and `m37.py test` passed in the sequential run at both sizes.
