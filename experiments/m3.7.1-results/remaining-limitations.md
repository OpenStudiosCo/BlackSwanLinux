# Remaining limitations

- The desktop still requires KWin for window listing, capture, geometry, flights and lock interaction.
- `PresentationShell.qml` remains the composition root for layer-shell surfaces and the KWin adapter path.
- QML type registration still selects the production KService catalogue, KIO launcher and KDE preferred-application adapter.
- Appearance still uses KDE configuration, `plasma-apply-colorscheme` and System Settings module IDs.
- A personal Konsole profile is left unchanged. A running Konsole keeps its current scheme until it reloads the Black Swan profile.
- Konsole follows Black Swan Dark and Light. Third-party schemes such as Breeze Light do not rewrite the Black Swan Konsole profile.
- Nested network, power and systemd remain unavailable. Nested Konsole can print `Failed to create stream fd` because the sandbox has no journald socket.
- Host development on this Yoga still compiled against `build/kf6-dev` because authenticated installation of `libkf6service-dev` and `libkf6kio-dev` was unavailable. The host was not provisioned.
- Sequential capture and window-control checks remain intermittently flaky. Isolated reruns of the failing suites passed.
- Public `docs/screenshots/` remain the reviewed M3.6.1 set pending appearance review.
- VM, Dell hardware and installed-session validation remain separate.
- Complete platform independence is not claimed.
