# Hardware validation plan

This plan prepares the first installation of the Black Swan session on the minimum laptop, a Dell convertible with an AMD A9 processor, integrated AMD graphics and a 1280x720 display. Nothing has been installed on hardware yet. The virtual machine results it builds on are in [M3.4.2 results](../../experiments/m3.4.2-results/README.md). Nested 1280×720, 1920×1200 and 4K captures from M3.9.2 measure layout only. They are not Dell, Yoga or physical 4K results.

## Preparation

1. Record the exact model, memory, storage, GPU, wireless and audio devices from the current system with `lspci -nnk`, `lsusb` and `free -h`.
2. Back up the existing installation and keep a recovery medium.
3. Install Ubuntu 26.04 Server, or a minimal Ubuntu 26.04 image, on the laptop or on a spare disk.
4. Enable SSH so that provisioning and measurements can run from the workstation.
5. Copy the repository to `~/BlackSwanLinux` for the desktop user.

## Provisioning

Run the playbook from the workstation against the laptop:

```sh
cd provisioning
ansible-playbook -i laptop, -u "$USER_ON_LAPTOP" --ask-become-pass ubuntu-26.04/site.yml \
  -e stage=all -e hardware=true -e desktop_user="$USER_ON_LAPTOP"
```

`vm_host` stays false, so the laptop does not get the virtual machine's forced OpenGL compositing, automatic login or vgem module. `hardware=true` adds the [hardware group](../../provisioning/requirements.json):

| Requirement | Ubuntu packages |
| --- | --- |
| GPU firmware | `linux-firmware-amd-graphics` |
| Audio output | `pipewire-audio`, `alsa-utils` |
| Power status and management | `upower`, `powerdevil` |
| Networking | `network-manager`, `wpasupplicant` |
| Orientation sensor | `iio-sensor-proxy` |
| Display configuration | `libkscreen-bin` |
| Input inspection | `evtest` |
| Authorisation prompts | `polkit-kde-agent-1` |

### Changes expected before or during validation

- Add firmware for the wireless and Bluetooth devices once they are identified.
- Start `powerdevil` and the polkit agent from the session script. Installing them does not start them in the standalone session.
- Choose whether NetworkManager replaces the installer's network configuration.
- Add a way to change brightness, volume and rotation from the session, at least through keyboard shortcuts.
- Consider a runtime-only stage that omits the build toolchain and diagnostics, so that disk and memory figures reflect a finished system.
- Decide whether to enable the optional `integration` group for portals and GTK applications.

## Validation areas

| Area | Procedure | Pass condition |
| --- | --- | --- |
| Graphics | Read `busctl --user call org.kde.KWin /KWin org.kde.KWin supportInformation` and the capture path of a preview. | KWin composites on the AMD GPU with OpenGL, previews use DMA-BUF and the flight effect loads without forcing. |
| Memory | Measure idle PSS of the session after 20 s of settling, three times. | Within 10% of the virtual machine figure, with no unexpected idle services. |
| Responsiveness | Open, minimize, restore and reflow several windows, and run video and OpenGL workloads. | Interactions stay smooth at 1280x720 and previews keep updating within the frame budget. |
| Power | Record idle power draw on battery with `upower` over ten minutes and compare with the Plasma session. | Idle draw is no higher than Plasma's on the same machine. |
| Suspend and resume | Suspend with windows open and locked, then resume. | The session returns, the lock screen is shown, previews resume and no capture streams remain while locked. |
| Networking | Connect to wireless and wired networks with `nmcli`. | Connections work and survive reboot and suspend. |
| Audio | Play audio and change the output volume. | Sound plays through the speakers and headphones. |
| Brightness | Use the brightness keys and `powerdevil`. | The backlight changes across its range. |
| Touch | Tap, drag and scroll with a finger, and inspect events with `evtest`. | Taps activate cells and open Services. Touch gaps, such as opening the presentation menu, are recorded. |
| Rotation | Fold into tablet mode and rotate the display with `kscreen-doctor` or the orientation sensor. | The desktop and taskbar follow the new orientation and touch input matches it. |

## Regression on hardware

Run the desktop suites headless on the laptop:

```sh
tools/build.py tests monitor workloads
tests/desktop/m342.py regression --no-build   # Extended; run only when requested
```

Then exercise the installed session by hand: log in through SDDM, launch applications from Services, change appearance in System Settings, lock and unlock, log out and reboot.

## Recording results

Store measurements, device listings and observations in a results directory under `experiments/`. Keep measured values separate from estimates, and note the kernel, Mesa and KWin versions.
