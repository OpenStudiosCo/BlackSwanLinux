# Sequential regression

One sequential regression was run at 1280×720 and 1920×1080. Assertions were not weakened. A second full sequential regression was not started.

Results: [regression/regression.json](regression/regression.json)

| Size | Specification | Failed suites |
| --- | --- | --- |
| 1280×720 | 391 passed | none |
| 1920×1080 | 391 passed | `m331.py test`: `concurrent_static_and_slow_reflow` |

`m38.py test` passed 23/23 at both sizes. `m371.py test` and `m37.py test` passed at both sizes. `m35.py test` passed 51/51 at both sizes, with the touch check skipped.

The 1920 specification check passed because `concurrent_static_and_slow_reflow` is a lifecycle suite check rather than a named specification row. The suite itself failed.

## Isolated diagnostic rerun

Recorded separately in [regression-diagnostic/](regression-diagnostic/). An isolated pass is not treated as a sequential pass.

| Suite | Result |
| --- | --- |
| `m331.py test` 1920×1080 | 65/65 |

The sequential 1920 failure sampled `rgb` `[26, 45, 46]` for a static probe in round 0. That sample is too desaturated for `hue_kept`. The same check is a known intermittent concurrent-reflow sample from M3.6.2. The isolated diagnostic passed without timeout or assertion changes. No M3.8 layout or relationship check failed.

Known earlier intermittent failures from M3.6.2 and M3.7.1 (`m35` close/overflow at 1280, `m32` `repeated_suspend_resume` at 1920) did not recur in this sequential run. They remain documented.
