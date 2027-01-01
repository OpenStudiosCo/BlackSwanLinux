# Desktop showcase

Reusable nested-desktop capture, comparison and demonstration tooling.

The production shell is unchanged by these scripts. Generated screenshots, reports and session data stay under `experiments/m3.9.5.1-results/desktop-showcase/` and are not production source.

## Commands

```sh
python3 tools/desktop-showcase/run.py --matrix
python3 tools/desktop-showcase/run.py --resolution 1280x720
python3 tools/desktop-showcase/run.py --resolution 1920x1200
python3 tools/desktop-showcase/run.py \
  --resolution 3840x2160 \
  --composition floating-islands \
  --height 168 \
  --presentation angled-isometric
python3 tools/desktop-showcase/run.py --scaled
python3 tools/desktop-showcase/run.py --gallery
python3 tools/desktop-showcase/run.py --showcase
python3 tools/desktop-showcase/run.py --resume
python3 tools/desktop-showcase/run.py --failed
python3 tools/desktop-showcase/run.py --leave-running \
  --resolution 1280x720 \
  --composition floating-islands \
  --height 104 \
  --presentation flat
```

`--output DIR` selects the artefact directory. `--no-build` skips the shell rebuild.

The complete primary matrix is 4 resolutions × 3 arrangements × 4 heights × 4 treatments = 192 configurations. Each resolution reuses one nested session.

Open `experiments/m3.9.5.1-results/desktop-showcase/index.html` locally to review the gallery. The page loads `gallery-data.js` so it works from a file URL without a web server.

`--leave-running` starts one visible nested desktop and keeps it open for interactive review. Stop that session by writing a `stop` file in the matching `.sandbox/<session>/` directory or ending the sandbox process.

Scaled captures use a headless nested output so `kscreen-doctor` can apply compositor scale. A windowed nested output on this infrastructure records the requested scale without changing the logical size. Nested refresh reports follow the nested output, not a physical panel measurement.

Nested captures measure responsive layout on the development host. They are not physical hardware results.
