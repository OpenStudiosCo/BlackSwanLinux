# M3.9.4.1 and M3.9.5 results

Flyout preview content, then Isometric and Perspective Angled live cards.

This directory records the nested verification completed on the Yoga workstation. Generated functional captures, regression JSON and the bulk gallery stay in gitignored subdirectories.

## Isolation

Unit tests, offscreen Qt checks and benchmark unit tests ran through `tools/isolated.py`. Nested desktop suites, the 192-configuration matrix, OpenGL workloads and the review desktop ran through `tools/sandbox.py`. Missing `bwrap` stops those runners. They do not fall back to the host desktop.

## Functional evidence

`tests/desktop/m395.py test` passed 38/38 at 1280×720 and 1920×1080. The expanded flyout representative showed the Dolphin preview without the taskbar stack count badge, while the taskbar anchor kept that badge. Isometric cards shared yaw and pitch. Perspective cards turned across the row. Isolated OpenGL `cube`, `swarm-500` and `field-light` workloads appeared as live cards.

Local mpv fixtures were absent. The suite recorded that absence and did not install codecs or change host graphics. No WebGL browser workload is present in this repository.

## Matrix and gallery

The lightweight showcase matrix covered 4 resolutions × 3 arrangements × 4 heights × 4 treatments = 192 configurations. All 192 comparison records passed. The gallery manifest also keeps 8 baseline records, for 200 passed captures in total.

Open the local comparison gallery at `desktop-showcase/index.html`. Those generated files are not production source.

## Regression

Two consecutive `m341.py regression --no-build` passes completed on the final implementation, in `regression/pass-o` and `regression/pass-p`. Each pass ran the isolated unit tests, the boundary checks, every desktop suite at 1280×720 and 1920×1080, and the specification checks. Both sizes recorded 514/514 specification checks. `m395` recorded 38/38 at both sizes. `m394` recorded 210/210 at both sizes.

Earlier attempts hit intermittent capture, reflow and compositor D-Bus timeouts. Isolated reruns of those suites passed. Assertions were not weakened. Those incomplete attempts are not counted as consecutive complete passes.

## Known limitations

- Nested geometry, scaling and interaction checks are not physical hardware results.
- Flat remains the default presentation pending visual review.
- Overlay controls stay upright on the projected cards.
- Angled stack counts sit on the visible centre of the card, because neighbouring cards can overlap the leading edge.
- Painter's order cannot resolve intersecting card planes.
- Local mpv fixtures were missing on this host.
