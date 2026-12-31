# M3.9 functional acceptance

## Unit and QML

- Unit tests passed 12/12, including `popup` and `organisation`.
- `test_qml` passed 34/34 after the organisation and placement changes.

## Nested M3.9

`m39.py test` passed 56/56 at 1024×600, 1280×720 and 1920×1080.

Covered:

- first and last taskbar menus stay on the output
- desktop menus at every corner stay on the output
- large-font and fractional-scale menus stay on the output
- Show Desktop activate, restore, previously minimised windows, and external compositor state
- Show Desktop collapses an expanded stack
- pointer reorder, drag cancel, ordinary click activation
- manual stack create, add, remove, expand, member activation, move, detach, ungroup
- Hidden application membership
- mixed Icon and Preview reorder
- keyboard nudge
- overflow drag reorder
- capture-stream reuse
- no QML warnings

`m341.py test` passed 63/63 at 1280×720 after output-coordinate conversion, including `menu_fits_at_right_edge`.

Platform boundary checks passed.

## Sequential regression

The sequential regression passed at 1280×720 and 1920×1080. Specification checks passed 428/428 at both sizes. See [regression-results.md](regression-results.md).
