# M3.9.6 results

Adaptive taskbar placement, visual themes and cinematic interaction.

This directory records the nested verification completed on the Yoga workstation. Generated showcase captures, Standard screenshots, recordings and performance samples stay in gitignored subdirectories.

## Isolation

Unit tests, offscreen Qt checks and the Standard unit pass ran through `tools/isolated.py`. Nested desktop suites, showcase captures and the review desktop ran through `tools/sandbox.py`. Missing `bwrap` stops those runners. They do not fall back to the host desktop.

Host `kdeglobals`, `kwinrc` and Plasma applets hashes were unchanged across the Standard pass.

## Testing tiers

```sh
python3 tests/desktop/m396.py quick
python3 tests/desktop/m396.py standard
python3 tests/desktop/m396.py extended
```

Quick is unit checks plus the 1920×1080 feature suite. Standard is the milestone acceptance pass. Extended keeps the historical comprehensive suites.

## Standard acceptance

One complete Standard pass succeeded in about 190 seconds:

- Isolated unit tests and offscreen `test_qml` passed.
- `m396.py test` recorded 50/50 at 1920×1080, 1280×720, 1920×1200 and 3840×2160.
- `m394.py test` recorded 210/210 at 1920×1080.
- `m395.py test` recorded 40/40 at 1920×1080.
- `m392.py test` recorded 50/50 at 1280×720.
- `m342.py display --headless` recorded 22/22 at 1920×1080, including scaled-output coverage.

After Adaptive sizing was corrected to follow logical screen height, `m396.py test` was repeated at 1920×1200 and again recorded 50/50.

The earlier first Standard attempt failed because leftover result files already existed, and a windowed scaled-output job could not apply `kscreen-doctor` scale. Those attempts are not counted as the acceptance pass.

## Deferred Extended coverage

The following remain available and were not required for this milestone:

- 192-configuration visual matrix
- seeded interaction stress
- full `m341.py` regression
- exhaustive scaling checks
- 2,304-combination rendered matrix
- 2560×1440 supplementary review

Cheap unit tests still cover orientation, Adaptive thickness and vertical placement.

## Performance

A two-second sample of the populated Neon Cinematic review desktop at 1920×1080 recorded:

| Process | CPU | RSS |
| --- | --- | --- |
| Nested `kwin_wayland` | 14.00% | 248244 KiB |
| `blackswan-shell` | 4.00% | 258552 KiB |

The HSL cube, swarm and fragment-field workloads each reported about 90 fps in that session. GPU utilisation and GPU memory were not measured. Dark/Light/effects-off comparisons were not separately sampled during this close-out.

## Showcase

Curated comparison captures are under `desktop-showcase/` at 1280×720, 1920×1080, 1920×1200 and 3840×2160. Identities C and F include OpenGL workloads and stay in that generated output.

## Motion

Spectacle recording needs the nested desktop portal, which is absent in isolation. `ffmpeg` `x11grab` of the nested Wayland session produced a blank clip. Interactive review is the motion demonstration for materialisation, reactive illumination, hover and stack expansion.

## Known limitations

- Nested geometry, scaling and interaction checks are not physical hardware results.
- Flat remains the default presentation pending visual review.
- Vertical previews stay smaller than a horizontal Large row because landscape captures are fitted to bar thickness.
- 1280×720 vertical Floating Islands at Large is usable but tight.
- Native 4K Adaptive sizing helps, but vertical Adaptive still has less preview room than a spacious horizontal bar.
- GPU utilisation and GPU memory were not measured on this host.
- No usable short interaction recording was captured.
