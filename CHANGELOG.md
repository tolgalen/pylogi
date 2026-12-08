# Changelog

All notable changes to pyLogi. The format follows [Keep a Changelog](https://keepachangelog.com/);
the release workflow copies the section of the tagged version into the GitHub release notes.

## [Unreleased]

## [0.3.8] - 2026-12-09

### Changed
- Momentum scrolling is verified on a real MX Anywhere 3S (direction, glide and giving the wheel back); the documentation
  no longer calls it untested.

## [0.3.7] - 2026-12-08

### Fixed
- The type check of the CI (`mypy`) failed on the HID API transport; no change in behaviour.

## [0.3.6] - 2026-12-08

### Added
- Momentum scrolling (Pointer card, per mouse, off by default): the wheel is diverted to pyLogi, which keeps the scroll
  gliding after you stop. Adjustable distance per notch, glide length, top speed and speed-up when spinning fast. The wheel
  is given back when it is switched off or pyLogi quits. Written from the protocol; not verified on a real wheel.
- Keypad keys (`Num 0`..`Num 9`, `Num +` ...) in keyboard shortcuts and macros.
- Receiver `046d:c53e` (Spotlight presenter) is recognised.
- Typed text follows the keyboard layout. Linux: Spanish, UK, German and French maps (AltGr, dead keys, `ñ`, `€`, `á`...)
  chosen from the desktop's layout, or forced with `PYLOGI_LAYOUT`. Windows: characters are sent as Unicode, so any
  layout works (not verified on a real Windows machine).

### Fixed
- A modifier held by one action (Ctrl, Shift, AltGr) is no longer released when another action that also uses it finishes.
- Windows: `Run command` keeps backslashes in paths and drops the quotes around arguments (`"C:\Program Files\x.exe"`).
- Windows: keys carry their scan code, and modifiers are sent by scan code, so applications that read it see them.
- The camera page raised "object already deleted" when it was destroyed (for example by a theme change) within two
  seconds of pressing the auto-settings button. Delayed callbacks of the main window are now tied to it as well.
- Failures reading device images, button layouts and key presence are written to the debug log instead of vanishing.

### Changed
- The test suite runs in a third of the time (96 s -> 32 s): windows left by a test are destroyed, so the theme tests no
  longer restyle dozens of leaked windows.

## [0.3.5] - 2026-12-02

### Fixed
- Linux: devices paired to a receiver were opened twice on newer kernels, which expose each of them as its own
  `hidraw` node (`.../inputN:M`). Every reply arrived on both channels and got mixed up: the G915 showed a garbled name,
  no capabilities, no lighting card and no tray entry. The extra node is now ignored.
- A device whose name or feature table could not be read was left without capabilities until restart. Identification is
  now retried (up to 3 times) and a half-read name is no longer remembered.
- Harmless Qt Wayland warnings (text-input focus races, portal app id) no longer flood `pylogi.log`.

## [0.3.4] - 2026-11-08

### Added
- Windows: Logitech webcams are found through the Plug and Play device list (SetupAPI) and show up in the app with the
  live preview. Their image controls are not available there yet (no DirectShow backend).

### Removed
- macOS support: the Quartz input injector, the macOS paths, launcher branches, CI and release jobs.

### Fixed
- Windows: receivers and Bluetooth mice were not detected. Bluetooth LE devices (usage page `0xFF43`, usage `0x0202`)
  were filtered out, and a receiver's short (`0x10`) and long (`0x11`) HID++ collections, which hidapi lists as separate
  devices, were opened as two unrelated interfaces. They are now grouped into one channel and reports are routed by id.

## [0.3.3] - 2026-11-08

### Fixed
- The camera preview grows with the width of the window (16:9, or the shape of the picture) and shrinks to fit a short one,
  instead of staying a thin strip.

## [0.3.2] - 2026-11-08

### Added
- Webcams: every change is remembered and written again when the camera is plugged in or the computer wakes up
  (control values and video mode); the chosen preset is no longer lost on restart.
- Webcams: video format (pixel format, size, frame rate) through V4L2; command-line `video-mode=` and `preset=`;
  the presets of each camera in the tray menu.
- Webcams: built-in presets can be customised and restored; saved presets can be updated, renamed and deleted.
- Webcams: presets that switch on while an application has the focus (same window detection as the mouse profiles).
- Webcams: *Auto-adjust and lock*; grid, mirror and histogram over the preview; action buttons (`Pan/Tilt Reset`) and
  integer menus from the driver are shown.
- Webcams without a serial number are identified by their USB port instead of `/dev/videoN`, so settings follow the camera
  (existing ones are carried over).

### Added
- Debian / Ubuntu package (`scripts/build_deb.py`, built on Ubuntu 22.04 in the release workflow): a self-contained `.deb` for
  Debian 12/13 and Ubuntu 22.04 or later, with menu entry, icons, udev rules and the user service. Installed and started in
  containers of all four releases.

## [0.3.1] - 2026-11-08

### Added
- Background service: `pylogi --service on|off` (and a switch in Settings) installs a systemd user service that keeps pyLogi
  running minimised for the whole graphical session and restarts it if it stops; the RPM also ships the unit.
- Per-application profiles on Wayland without the GNOME extension: the focused window is read from Sway (`swaymsg`),
  Hyprland (`hyprctl`), Niri (`niri`) and KDE Plasma (`kdotool`). Parsers are tested; not tried on those compositors.
- Command line: `--get DEVICE dpi battery ...` prints only the named settings; boolean settings accept `toggle`;
  new `thumb-invert` setting.
- Receivers: pairing a Unifying / Lightspeed / Nano device now shows progress and reports the new device; *Unpair* asks which
  device to remove (by name) and confirms. The firmware versions of HID++ 2.0 devices are shown on the device page.

### Changed
- The "Offline" notice on the device page is drawn in red (text and border), in every theme.

## [0.3.0] - 2026-11-07

### Added
- Macros: a new button action that runs a script of steps (`key`, `text`, `media`, `click`, `scroll`, `run`, `wait`, repeats
  with `3x`), validated line by line in the editor (`core/macros.py`).
- Gestures: hold a button and move the mouse; each direction (and a plain click) runs its own macro. Uses the raw-XY
  reporting of `REPROG_CONTROLS_V4`; not verified on hardware.
- Thumb wheel (`THUMB_WHEEL`): invert it, or use it for horizontal scroll, zoom, volume or tab switching; not verified on hardware.
- Input injection on Windows (`SendInput`) and macOS (Quartz, through ctypes) in `core/injectors.py`; not verified on real systems.
- Fedora package: `python scripts/build_rpm.py` builds a `noarch` RPM and SRPM on the distribution's own PySide6
  (`packaging/rpm/pylogi.spec`), including menu entry, icons and udev rules.
- Quality tooling: `ruff` and `mypy` (core and hidpp) configured in `pyproject.toml` and run in CI; coverage report in CI.
- Tests for the self-test, backups, image downloads, uevent parsing and listener-thread shutdown (`tests/test_quality.py`).
- CI: Python 3.14, Windows and macOS test jobs (informational for now), an RPM build on Fedora.
- Release workflow: pushing a `vX.Y.Z` tag builds the bundles and the RPM and publishes a GitHub release.
- `CONTRIBUTING.md`.

### Changed
- `ui/cards.py` is now the package `ui/cards/` (one module per card); import paths are unchanged.
- Errors that were silently swallowed (profile re-apply, control restore, DPI step, listeners, self-test clean-up…) are
  now written to the debug log.
- Image downloads: response size limit, and a PNG signature check when the catalog gives no checksum.
- `build_rpm.py` warns when the working tree has changes that are not in `HEAD` (the RPM is built from `HEAD`).

### Fixed
- Desktop entries no longer list two main categories (`Utility` removed); `desktop-file-validate` is clean.
- `Channel.close()` could close the HID handle while the listener thread was still reading from it.
- Files opened without an explicit encoding (`uevent`, HID trace, and every JSON / desktop-entry read and write): on Windows
  they used cp1252 and broke with accented text.
- Windows: `fcntl` (Linux-only) was imported at module level by `core/actions.py` and `core/webcam.py`, so the app could not start.

## [0.2.0]

- Settings tabs and tooltips, receivers tree, Bolt pairing, launcher and GNOME extension switches.
- Fixes: Bolt pairing freeze, M650 photo match, per-device custom picture option.
- Real screenshots in the README.
