# Isolated diagnostic reruns

The sequential regression failed three capture-related suites. Isolated reruns of those suites passed. These isolated passes are not a sequential pass.

| Suite | Sequential result | Isolated rerun |
| --- | --- | --- |
| `m341.py capture` 1280×720 | `overflow_offscreen_previews_stay_cached` | 63 passed |
| `m32.py test` 1920×1080 | `overflow_offscreen_previews_stay_cached` | 62 passed |
| `m341.py capture` 1920×1080 | Timeout on `120 list` after `hover_released` | 63 passed |
