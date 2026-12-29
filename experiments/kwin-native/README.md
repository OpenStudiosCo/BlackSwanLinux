# M3.1 compositor-native preview probes

Two experimental probes draw live window previews inside KWin without PipeWire capture. They are measurement tools and are not production code. Findings are in [rendering.md](../../docs/architecture/rendering.md).

| Path | Contents |
| --- | --- |
| [native-qml.qml.in](native-qml.qml.in) and [qml](qml) | Declarative KWin script hosting the unchanged [TaskBar](../kwin/qml/BlackSwan/TaskBar.qml) with `WindowThumbnail` previews |
| [harness](harness) | Test plugin that drives the script through the M3 control channel |
| [draw/nativedraw.cpp](draw/nativedraw.cpp) | C++ KWin effect that redraws each window into a preview strip with `drawWindow` |
| [draw/observe.cpp](draw/observe.cpp) | C++ effect that counts `glFinish` calls and records scanout decisions during diagnostics |
| [m31.py](m31.py) | Runner built on the [M3](../M3.md) helpers |

Requires the M3 KWin dependencies and the KWin development headers and CMake package. Build output goes to `build/kwin-native`. The C++ plugins are compiled against the installed KWin, and `draw/` targets the 6.8 effect API.

```sh
experiments/kwin-native/m31.py build
experiments/kwin-native/m31.py test native-qml     # capability checks
experiments/kwin-native/m31.py test native-draw
experiments/kwin-native/m31.py perf shell          # fresh C baseline
experiments/kwin-native/m31.py perf native-qml
experiments/kwin-native/m31.py perf native-draw
experiments/kwin-native/m31.py diag shell          # glFinish and direct scanout
```

`--headless` uses KWin's virtual output. `--reps`, `--interval` and `--counts` control sampling, and `--results DIR` keeps the JSON and screenshots. Recorded results are in [m3.1-results](../m3.1-results).

CPU figures are the percentage of one logical CPU core. The `setFlushInstead` diagnostic substitutes `glFlush` for screencast `glFinish` calls to estimate their cost and may produce torn frames while enabled.

The [benchmark suite](../../benchmarks/README.md) measures these probes with 3D, shader and video workloads.
