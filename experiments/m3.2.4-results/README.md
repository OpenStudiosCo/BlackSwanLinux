# M3.2.4 Services launcher

The scheduled shell keeps a taskbar on an empty desktop and opens a Services drawer from a button at its left. Discovery, launching and presentation are separate. The HTML prototype was not changed.

## Demonstration

```sh
experiments/custom-shell/m32.py run
```

The session starts with no windows. Click Services, then an application. Click outside the drawer or press Escape to dismiss it.

## Checks

| Check | Result |
| --- | --- |
| `test_services` and `test_qml` | Passed on the host and in the Ubuntu guest |
| `m32.py test --headless` | 60 passed, including empty-taskbar visibility, drawer open and close, and launching Konsole |
| Ubuntu Black Swan session at 1280x720 | 73 passed. A pointer click opened Services, Escape and an outside click closed it, and a pointer click launched Konsole. Live previews, fullscreen suspension and the exclusion zone still passed |
| Second mouse launch | A pointer click on Dolphin in the same guest started Dolphin and closed the drawer |

The nested host lists Konsole, Dolphin, Firefox, System Settings, Kate, mpv and the three OpenGL workloads. The guest omits Firefox because Ubuntu 26.04 offers it only as a snap transitional package.

Screenshots: [empty taskbar](screenshots/blackswan-1280x720-empty-taskbar.png), [Services drawer](screenshots/blackswan-1280x720-services-drawer.png), [previews with the Services button](screenshots/blackswan-1280x720-previews.png), [nested drawer](screenshots/nested-services-drawer.png).
