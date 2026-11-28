# Sarah's Phone Box

Firmware for the Raspberry Pi Pico inside Sarah's phone box. The Pico plugs into
the iPhone through the Lightning power/data splitter and behaves as a USB
keyboard plus media controller: arcade buttons fire key combos that run
Shortcuts, and the rotary encoder sends the phone's own volume and play/pause
keys. The phone stays sealed in the box; every button is confirmed by speech
from the Shortcut it runs.

The full mechanical and iPhone build is in
[docs/build-guide.md](docs/build-guide.md). This README covers the software.

## What is in here

```
code.py                 main program        -> CIRCUITPY/code.py
boot.py                 USB setup + drive   -> CIRCUITPY/boot.py (last)
settings.toml           debug/bench flags   -> CIRCUITPY/settings.toml
lib/adafruit_hid/       vendored library    -> CIRCUITPY/lib/adafruit_hid/
docs/build-guide.md     the hardware guide
```

`lib/adafruit_hid` is Adafruit's MIT-licensed HID library, committed here so the
repo is a complete drop-in with no bundle download. It is frozen on purpose: the
box is sealed, so automatic updates are not a feature.

## The board

This one is a **Pico 2**, so RP2350, 4 MB flash — not the RP2040 of the original
Pico. The Freenove SKU (`FNK0065`) is shared with the RP2040 board, so ignore the
box and trust the silkscreen. Plain Pico 2 or Pico 2 W makes no difference to
the firmware; only the CircuitPython UF2 does.

If you are unsure which you have, after flashing open the serial console and
run:

```python
import board
print(board.board_id)
```

`raspberry_pi_pico2` or `raspberry_pi_pico2_w`. Headers come pre-soldered, so no
header pins are needed.

Two Pico 2 details worth knowing:

- In BOOTSEL mode it mounts as a drive called **`RP2350`**, not the `RPI-RP2` of
  the older Pico. Guides that say `RPI-RP2` are describing the RP2040.
- RP2350 has a documented issue where the internal *pull-downs* are weak near
  2 V. This box uses pull-**ups** with switches to ground, so it is unaffected.

## Install

**Software to download:** the CircuitPython UF2. That is the whole list —
`adafruit_hid` is vendored in `lib/`, and Linux and macOS need no drivers.

Optional, for the serial console: `picocom` or `tio` on Linux, `screen` on macOS,
or Thonny as a GUI on either. On Arch, Thonny is `thonny` from the AUR.

### 1. Flash CircuitPython

1. Download the UF2 for **`Pico 2`** (or `Pico 2 W` if that is what arrived)
   from
   [circuitpython.org/board/raspberry_pi_pico2](https://circuitpython.org/board/raspberry_pi_pico2/).
   RP2350, latest stable. Version 10.3.2 was current in November 2026:

   ```sh
   cd ~/Downloads
   curl -LO https://downloads.circuitpython.org/bin/raspberry_pi_pico2/en_US/adafruit-circuitpython-raspberry_pi_pico2-en_US-10.3.2.uf2
   ```

   For a Pico 2 W, use `raspberry_pi_pico2_w` in both places.
2. Unplug the Pico. Hold **BOOTSEL**, plug the USB cable in, keep holding for a
   couple of seconds, then release. A 128 MB drive called **`RP2350`** appears,
   containing `INFO_UF2.TXT` and `INDEX.HTM`.
3. Copy the UF2 onto it and flush the writes:

   ```sh
   cp -v ~/Downloads/adafruit-circuitpython-*.uf2 /run/media/$USER/RP2350/
   sync
   ```

   It reboots by itself and a drive called `CIRCUITPY` appears. Nothing to eject.
   If the desktop does not automount it:
   `udisksctl mount -b /dev/disk/by-label/RP2350`.

### 2. Copy the firmware

**Leave `boot.py` off the board for now** (see below).

```sh
cd ~/Projects/SarahController
cp -rv code.py settings.toml /run/media/$USER/CIRCUITPY/
cp -rv lib /run/media/$USER/CIRCUITPY/
sync
```

On macOS the same, with `/Volumes/CIRCUITPY` and `cp -RvX`; `-X` stops macOS
writing `._` resource-fork files onto the drive.

It then runs on every power-up: no compile step, no IDE, nothing to launch.

If `CIRCUITPY` never appears after flashing, the usual causes are a charge-only
micro-USB cable (BOOTSEL works, but the drive never mounts cleanly) or the Pico 2
W UF2 on a plain Pico 2 (or vice versa) — re-flash the correct file by repeating
the flash step.

## Pin map

| Part | Terminal | Pico pin | Physical pin |
| --- | --- | --- | --- |
| Radio button | NO | GP2 | 4 |
| TV button | NO | GP3 | 5 |
| Stop button | NO | GP4 | 6 |
| Spare buttons | NO | GP5, GP6, GP7 | 7, 9, 10 |
| All buttons | COM | GND (daisy chain) | 3 or 8 |
| Encoder push | SW | GP13 | 17 |
| Encoder | CLK (A) | GP14 | 19 |
| Encoder | DT (B) | GP15 | 20 |
| Encoder | GND | GND | 18 |
| XC3736 module | + | 3V3(OUT), **not** 5V | 36 |

Internal pull-ups are enabled in software, so no resistors are needed on the
buttons. The optional 100 nF caps go from CLK and DT to GND at the encoder and
only matter if the dial skips or doubles.

## What each control does

| Control | Pico sends | iPhone does |
| --- | --- | --- |
| Radio | Ctrl+Option+Cmd+1 | Runs the **Radio** Shortcut |
| TV | Ctrl+Option+Cmd+2 | Runs the **TV** Shortcut |
| Stop | Ctrl+Option+Cmd+3 | Runs the **Stop** Shortcut |
| Dial turn | Volume up / down | Changes volume |
| Dial press | Play/Pause | Toggles playback |

## Bench test on the computer

Do this before anything is mounted in the box. Nothing needs to be installed
except a serial console if you want to see the `DEBUG` output.

1. Plug the Pico into the computer.
2. Set `BENCH = "1"` in `CIRCUITPY/settings.toml` (it is a string, not `1`).
   The board reloads when the file is saved. With the modifiers off, each
   button just types its digit: press Radio, TV and Stop in a text editor and
   you should get `1`, `2`, `3`.
3. Turn those back off by setting `BENCH = "0"`.
4. Turn the dial: the system volume should move one step per click.
   - Wrong direction: set `ENCODER_INVERT = True` in `code.py`.
   - Two steps per click: raise `ENCODER_DIVISOR` (try 8).
   - One step every two clicks: lower it (try 2).
   - Erratic: fit the 100 nF caps.
5. Dial press should toggle play/pause in whatever player is running. If
   nothing is playing, watch the raw events instead: `sudo pacman -S evtest`,
   then `sudo evtest`, pick the Pico device, and look for `KEY_VOLUMEUP`,
   `KEY_VOLUMEDOWN` and `KEY_PLAYPAUSE`.
6. Set `DEBUG = "1"` to have every button and encoder step printed to the
   serial console: `picocom -b 115200 /dev/ttyACM0` (quit with Ctrl-A, Ctrl-X)
   or Thonny. On Arch, add yourself to the `uucp` group to open the port
   without root — `sudo gpasswd -a $USER uucp`, then log out and back in. If no
   `/dev/ttyACM0` appears at all, check that `brltty` is not claiming the port.

With `BENCH = "0"`, Ctrl+Option+Cmd+1 does nothing visible on a computer. That
is expected; the phone is the only thing that knows what to do with it.

## boot.py and hiding the drive

`boot.py` does two things:

- Advertises exactly two HID interfaces, keyboard and consumer control. After
  that, the volume and play/pause keys are guaranteed to exist and iOS sees a
  simpler device.
- Hides the `CIRCUITPY` drive from whatever the box is plugged into.

**Copy `boot.py` last**, once the box is assembled and tested. Until then it
just makes editing awkward.

While `boot.py` is active, to get the drive back: unplug the box, hold the big
**Stop** button, plug it in, and keep holding until `CIRCUITPY` appears. Nothing
is lost; it is a boot-time check, not a setting.

## iPhone side

The Shortcuts, the Full Keyboard Access mapping and the always-on settings are
in [the build guide](docs/build-guide.md#iphone-setup). Two things to remember
when testing the firmware:

- Full Keyboard Access must be on, or the combos are ignored.
- VoiceOver must stay off. It claims Ctrl+Option and would eat the buttons.

## Adding a spare button

Wire it to GP5, GP6 or GP7 and add one line to `BUTTONS` in `code.py`:

```python
(board.GP5, ("key", K.FOUR)),
```

`K.FOUR` is already the next combo (Ctrl+Option+Cmd+4). Bind it to a Shortcut in
Full Keyboard Access the same way as the others.

## If the volume keys do nothing

Keyboard combos are well proven on iOS; HID volume keys are less commonly used,
so this is the one part of the design that might not work. If the dial does
nothing on the phone:

1. Give the dial combos the phone can see, by changing the two lines in
   `code.py`:

   ```python
   TURN_UP = ("key", K.UP)
   TURN_DOWN = ("key", K.DOWN)
   ```

   That sends Ctrl+Option+Cmd+Up/Down. Bind one Shortcut (good name: **Volume
   Up**) to each in Full Keyboard Access, with a single **Set Volume** action
   (increase / decrease).
2. Dial press is a separate line in `BUTTONS`; the same trick works with
   `("key", K.SPACE)` and a Play/Pause Shortcut.

Nothing else changes, and the wiring is untouched.
