# Development package review

M3.7 needs KService headers to migrate application discovery. Runtime libraries are already installed.

## Proposed install

```sh
sudo apt install --no-install-recommends libkf6service-dev
```

Simulated result on this host:

- 0 upgraded
- 3 newly installed: `libkf6archive-dev`, `libkf6doctools-dev`, `libkf6service-dev`
- 0 to remove
- Recommended documentation packages are not requested

## Not installed

- `libkf6kio-dev` — 17 additional `-dev` packages, including widget and input development files. Launching stays in the Black Swan adapter.
- `libkf6networkmanagerqt-dev`, `libkf6solid-dev`, `libksysguard-dev` — existing FreeDesktop or `/proc` adapters remain.
- GTK integration packages — optional provisioning only; not installed on the host.

The install adds compile-time headers only. It does not change host Plasma, SDDM, PipeWire or user appearance settings.

This session could not run `sudo apt-get install` because interactive authentication was unavailable. The three `-dev` packages were downloaded and extracted under `build/kf6-dev` for compilation. Runtime `libkf6service6` was already installed. A later authenticated host install of `libkf6service-dev` remains optional for matching system include paths.
