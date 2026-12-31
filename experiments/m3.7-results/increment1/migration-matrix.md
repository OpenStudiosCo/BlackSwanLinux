# Migration matrix

Classifications: **A** retain, **B** replace with native, **C** wrap behind a capability, **D** retain temporarily, **E** remove.

| Implementation | Class | Selected path |
| --- | --- | --- |
| Custom desktop parser and top-level scan | B/C | KService/KSycoca behind `ApplicationCatalogue` |
| QProcess launcher | D/C | Keep Black Swan launcher; add D-Bus activation |
| Curated catalog IDs | A/C | Shortcut policy mapped onto desktop-entry IDs |
| `desktop.toml` | A | Unchanged store |
| ThemeSession | C | Appearance capability over KDE config |
| PipeWire / NetworkManager / UPower / StatusNotifier | C | Existing providers |
| `/proc` sampling | A/C | On-demand `SystemMonitor` |
| systemd and autostart | C | Existing sources |
| KWin adapters and capture scheduler | A/C | Keep; move compositor QML |
| Hard-coded KDE IDs in catalog | E | Platform mapping |
| Presentation launch by file path | E | Launch by application ID |
| CaptureStream under shell QML | E | Move to KWin adapter |
