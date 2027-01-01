# M3.9.5.1 results

Parallel isometric projection of live application displays.

This directory records the nested verification completed on the Yoga workstation. Generated functional captures, regression JSON, comparison images and the bulk gallery stay in gitignored subdirectories. The supplied credit-card reference is not stored in the repository.

## Isolation

Unit tests, offscreen Qt checks and benchmark unit tests ran through `tools/isolated.py`. Nested desktop suites, the 192-configuration matrix, OpenGL workloads, comparison captures and the review desktop ran through `tools/sandbox.py`. Missing `bwrap` stops those runners. They do not fall back to the host desktop.

## Geometry

M3.9.5 Isometric cards used yaw and pitch, so the side edges were not vertical. M3.9.5.1 projects each card as an upright plane:

- local horizontal travel goes down and to the right at 30°
- local vertical travel stays vertical
- depth travel goes up and to the right
- every resting card shares that orientation

The rear card sits up and to the right of the card in front. A thin back plate supplies display thickness. Taskbar-adapted placement keeps the same face orientation while bounding vertical rise. The reference preset uses a stronger depth displacement for comparison.

The live cards keep the landscape aspect of the captured applications. That makes them wider and shorter than the portrait reference illustration. Thickness remains a narrow rim rather than a bulky frame.

## Functional evidence

`tests/desktop/m395.py test` passed 40/40 at 1280×720 and 1920×1080. Isometric cards shared orientation, kept vertical side edges and accepted projected clicks. Perspective cards still turned across the row. Expanded flyout members stayed front-facing and did not inherit the taskbar stack badge.

Local mpv fixtures were absent. The suite recorded that absence and did not install codecs or change host graphics.

## Matrix and gallery

The lightweight showcase matrix covered 4 resolutions × 3 arrangements × 4 heights × 4 treatments = 192 configurations. All 192 comparison records passed. The gallery manifest also keeps 8 baseline records, for 200 passed captures in total.

Open the local comparison gallery at `desktop-showcase/index.html`. Those generated files are not production source.

Comparison captures, including two-display reference and taskbar arrangements, hover, stacks, OpenGL workloads and material treatments, are in `comparisons/`.

## Performance

A 15-stream sample on the nested 1920×1080 desktop recorded:

| Presentation | Shell CPU | KWin CPU | Shell RSS | Streams |
| --- | --- | --- | --- | --- |
| Flat | 6.99% | 14.49% | 270092 KiB | 15 |
| Taskbar Isometric | 7.49% | 14.99% | 270872 KiB | 15 |
| Reference Isometric | 6.49% | 14.99% | 270992 KiB | 15 |
| Perspective | 6.00% | 14.99% | 270992 KiB | 15 |

Hover kept 15 streams. GPU utilisation and GPU memory were not measured on this host. The previous M3.9.5 Isometric implementation was replaced, so it was not remeasured.

## Regression

Two consecutive `m341.py regression --no-build` passes completed on the final implementation, in `regression/pass-c` and `regression/pass-d`. Each pass ran the isolated unit tests, the boundary checks, every desktop suite at 1280×720 and 1920×1080, and the specification checks. Both sizes recorded 516/516 specification checks. `m395` recorded 40/40 at both sizes. `m394` recorded 210/210 at both sizes. `m342` display recorded 22/22 at both sizes, including 72 pt menu containment.

Earlier attempts are preserved and are not counted as consecutive complete passes:

- `regression/pass-a` failed overlay close and menu clicks in `m35`.
- `regression/pass-b` failed 1280×720 72 pt menu containment after the clock consumed the Tasks strip, and also recorded `m35` overflow timeouts.

The System region now keeps a reachable Tasks width when a large font enlarges the clock. Isolated reruns of the affected suites passed. Assertions were not weakened.

## Known limitations

- Nested geometry, scaling and interaction checks are not physical hardware results.
- Flat remains the default presentation pending visual review.
- Landscape application previews do not match the portrait proportions of the geometric reference.
- Display thickness is deliberately thin and reads as a narrow rim at ordinary taskbar size.
- Taskbar-adapted rise is bounded so a long row does not become a tall staircase.
- Hover elevation is modest at desktop scale.
- Overlay controls stay upright on the projected cards.
- Painter's order cannot resolve intersecting card planes.
- Local mpv fixtures were missing on this host.
- GPU utilisation and GPU memory were not measured.
- No short interaction recording was captured.
