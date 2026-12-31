# Sequential regression

One sequential regression was run at 1280×720 and 1920×1080 after the overflow-scroll and tray-placement corrections. Assertions were not weakened. A second full sequential regression was not started.

Results: [regression/regression.json](regression/regression.json)

| Size | Specification | Failed suites |
| --- | --- | --- |
| 1280×720 | 428 passed | none |
| 1920×1080 | 428 passed | none |

`m39.py test` passed 56/56 at both sizes. `m38.py test` passed 23/23 at both sizes. `m35.py test` passed 51/51 at both sizes, with the touch check skipped. `m36.py test` passed 54/54 at both sizes.

An earlier sequential run in this milestone failed `controls:overflow_drag_scrolls` and `tray:tray_on_the_right` at 1280×720. Dragging a window now reorders it, so overflow scrolling uses the unused strip at the bottom of the window area. Show Desktop sits at the far right, so the tray remains on the right beside that control. Those two checks were updated to the M3.9 layout. The later sequential run passed.

Known earlier intermittent failures from M3.6.2, M3.7.1 and M3.8 did not recur in this sequential run. They remain documented.
