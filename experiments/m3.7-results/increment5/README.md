# M3.7 Increment 5 — System and device integration

Process, resource, systemd, startup and user sampling stay on `SystemMonitor`. Sampling still starts only while a live Services view is open.

PipeWire audio, NetworkManager D-Bus, UPower D-Bus and the in-process StatusNotifier watcher were kept. NetworkManagerQt, Solid and KStatusNotifierItem were not adopted.

Nested sessions continue to report systemd, network and power as unavailable. Host services were not exposed to the sandbox.

No new daemon was added. Privileged unit mutation remains refused in the nested session.

Real installed-session network, power and systemd validation remain outstanding.
