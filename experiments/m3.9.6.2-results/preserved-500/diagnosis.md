# Recorded 500-click misses

Seed 3962. Evidence copied from the last complete 1920×1080 and 1280×720 runs.

## 1920×1080

40 named checks passed. `stress_has_zero_unexplained_misses` failed with 2 misses in 500 clicks.

### stress_9 — Konsole

Previous click activated README. Intended point `[1052.4, 143.8]` lay on the Konsole face. Konsole never reported hover. At click time System Settings was hovered and lifted, and that face did not contain the intended point. After the click no window was active. Housing stayed deployed. Other Konsole clicks in the same run succeeded.

This is a hover-acquisition or EIS delivery failure, not a mounting or title-geometry defect. A later 10-click seed prefix and two reconstructed Konsole sequences activated Konsole successfully.

### stress_444 — repo Dolphin

Previous click activated System Settings. Sampled Dolphin was hovered and lifted. After `activate_away`, nobody was hovered. The rest face still contained the intended point, but `point_on_intended_at_click` was false. After the click wait the housing had retracted (`chrome` y = -130) and no taskbar cells remained. The next click succeeded after the housing redeployed.

Focused reconstruction kept Dolphin hovered and the housing held, and the click activated Dolphin. The original miss remains an unresolved intermittent hover/hold loss under the long run.

## 1280×720

Geometry, title and visibility checks passed. Stress recorded 2 misses and 1 incorrect activation: `stress_257` and `stress_417`. Those records are preserved beside this note. They were not re-run as a 500-click suite.

## Focused probe

`tests/desktop/m3962.py probe-miss --size 1920x1080` passed the reconstructed `stress_9` / `stress_444` sequences. That does not clear the original 500-click misses.

## Later Standard 100-click run

After the housing-hold correction, a 100-click 1920×1080 run missed `stress_10` (docs Dolphin). Hover was lost after `activate_away`, the intended face still contained the click point, housing stayed deployed, and no window was active afterwards. Focused reconstruction of that sequence later succeeded twice. The 100-click miss remains outstanding. Evidence is in `../preserved-100/`.
