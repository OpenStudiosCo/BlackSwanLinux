# Recording

Genuine continuous nested recording was not available.

- `grim` and `wf-recorder` are not installed.
- Nested Spectacle previously lacked a desktop portal.
- Earlier host `x11grab` of the nested compositor produced a black frame.
- Host desktop infrastructure was not modified to obtain a recording.

The existing nested screenshot path captured genuine compositor frames of the interaction. Those frames are chronological individual captures, not a continuous screencast:

- [recording/1280x720/01-desktop.png](recording/1280x720/01-desktop.png)
- [recording/1280x720/02-reordered.png](recording/1280x720/02-reordered.png)
- [recording/1280x720/03-stack-created.png](recording/1280x720/03-stack-created.png)
- [recording/1280x720/04-stack-expanded.png](recording/1280x720/04-stack-expanded.png)
- [recording/1280x720/05-stack-collapsed.png](recording/1280x720/05-stack-collapsed.png)
- [recording/1280x720/06-show-desktop.png](recording/1280x720/06-show-desktop.png)
- [recording/1280x720/07-show-desktop-restored.png](recording/1280x720/07-show-desktop-restored.png)

Timestamps are in [recording/1280x720/sequence.json](recording/1280x720/sequence.json).

[recording/m39-organisation-1280x720.mp4](recording/m39-organisation-1280x720.mp4) encodes those same timestamped frames at one frame per second. It does not add simulated pointer motion.
