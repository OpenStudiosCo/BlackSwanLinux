# Host package impact

The Yoga development host already has the KService and KIO runtime libraries. It does not have the matching development headers. Authenticated `apt install` is unavailable (`sudo` requires a password). This host was not provisioned.

## Requested development packages

```
libkf6service-dev
libkf6kio-dev
```

## Simulated `apt-get -s install libkf6service-dev libkf6kio-dev`

New packages that would be installed:

- `libkf6service-dev`
- `libkf6kio-dev`
- `libkf6archive-dev`
- `libkf6doctools-dev`
- `libkf6bookmarks-dev`
- `libkf6completion-dev`
- `libkf6itemviews-dev`
- `libkf6jobwidgets-dev`
- `libkf6notifications-dev`
- `libkf6solid-dev`
- `libudev-dev`
- `libgudev-1.0-dev`
- `libmtdev-dev`
- `libevdev-dev`
- `libwacom-dev`
- `libinput-dev`
- `qt6-base-private-dev`

The simulation also listed documentation packages for some of those libraries. No packages would be removed. Runtime Plasma packages would stay.

Until those development packages can be installed, this host compiled against headers extracted from the downloaded `-dev` packages under `build/kf6-dev`. That extract is gitignored with the rest of `build/` and is not required on a documented development environment.
