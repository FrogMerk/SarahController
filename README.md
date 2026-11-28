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

The part is a Freenove **FNK0065**, which is the RP2040 Pico (the Pico 2 is
`FNK0065D`). Freenove sells it as either a plain Pico or a Pico W under the same
code; the firmware is identical for both. Only the CircuitPython UF2 differs.

If you are unsure which you have, after flashing open the serial console and
run:

```python
import board
print(board.board_id)
```

`raspberry_pi_pico` or `raspberry_pi_pico_w`. Headers come pre-soldered, so no
header pins are needed.

## Install

1. Download the CircuitPython UF2 for the board (`Pico` or `Pico W`, RP2040)
   from [circuitpython.org](https://circuitpython.org/downloads).
2. Hold **BOOTSEL**, plug the Pico into the Mac, and drop the UF2 onto the
   `RPI-RP2` drive. It reboots as `CIRCUITPY`.
3. Copy `code.py`, `settings.toml` and the `lib/` folder into the root of
   `CIRCUITPY`. Leave `boot.py` off the board for now (see below).
4. It runs on every power-up; there is no compile step and no IDE needed.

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

## Bench test on the Mac

Do this before anything is mounted in the box.

1. Plug the Pico into the Mac. Nothing needs to be installed.
2. Set `BENCH = "1"` in `CIRCUITPY/settings.toml` (it is a string, not `1`).
   The board reloads when the file is saved. With the modifiers off, each
   button just types its digit: press Radio, TV and Stop in Notes and you should
   get `1`, `2`, `3`.
3. Turn those back off by setting `BENCH = "0"`.
4. Turn the dial: the Mac volume should move one step per click.
   - Wrong direction: set `ENCODER_INVERT = True` in `code.py`.
   - Two steps per click: raise `ENCODER_DIVISOR` (try 8).
   - One step every two clicks: lower it (try 2).
   - Erratic: fit the 100 nF caps.
5. Dial press should toggle play/pause in Music.
6. Set `DEBUG = "1"` to have every button and encoder step printed to the
   serial console (Thonny, Mu, or `screen /dev/tty.usbmodem* 115200`).

With `BENCH = "0"`, Ctrl+Option+Cmd+1 does nothing visible on a Mac. That is
expected; the phone is the only thing that knows what to do with it.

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
