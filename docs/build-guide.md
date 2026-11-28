# Sarah's Phone Box — Build Guide

Nov 28, 2026 · @Daniel Robbins

## Overview

The Pico acts as a USB keyboard plugged into the iPhone. Each arcade button sends a unique key combo, which the iPhone maps to a Shortcut. The dial sends normal volume keys. Both live in the hobby box, powered from one wall charger through the splitter.

| Control | Pico sends | iPhone does |
| --- | --- | --- |
| Radio button | Ctrl+Option+Cmd+1 | Runs **Radio** Shortcut (next station) |
| TV button | Ctrl+Option+Cmd+2 | Runs **TV** Shortcut (next 9Now channel) |
| Big Stop button | Ctrl+Option+Cmd+3 | Runs **Stop** Shortcut (pause) |
| Dial turn | Volume up / down media key | Changes volume natively |
| Dial press | Play/Pause media key | Toggles playback natively |

Spare buttons: wire them to GP5–GP7 and add a line to the code later.

Sarah is blind, so the box is designed to be used entirely by touch and sound: the phone stays sealed inside, every button press is confirmed by speech, and buttons are told apart by size and position (big Stop on its own, Radio and TV spaced well apart, dial on a separate edge). A tactile bump or raised sticker on each small button helps too.

## Parts and tools

**Already have:** Pico, arcade buttons (incl. big Stop), hobby box, Lightning power/data splitter, drill.

**Jaycar**

- [ ] Rotary encoder — XC3736 module (easier, $9.95) or SR1230 bare part ($10.25)
- [ ] Knob to match the shaft (check D-flat vs knurled in store)
- [ ] 2 × 100 nF ceramic caps (marked 104)
- [ ] Female 4.8 mm spade crimps (enough for 2 per button)
- [ ] Hook-up wire, two colours (one for ground)
- [ ] Heat shrink, solder
- [ ] M3 standoffs + screws (encoder mount, and lid if the box has no screw posts)
- [ ] Perfboard (only if using the bare SR1230)
- [ ] Header pins (only if the Pico has none)
- [ ] Rubber grommet for the power lead

**Bunnings (or Jaycar)**

- [ ] Step drill bit (up to \~30 mm)
- [ ] Hole saw \~44–46 mm for the big Stop button (measure its thread first)
- [ ] Scrap wood for backing

**Tools:** soldering iron, crimper, wire strippers, multimeter (handy), deburring tool or craft knife, marker and masking tape.

**Power:** a 12 W+ USB wall charger and a Lightning cable for the splitter.

## Drilling the box

Measure every part's thread or body before choosing a bit; the sizes below are typical.

| Hole | Size | Tool |
| --- | --- | --- |
| 30 mm arcade buttons | 28 mm | Step bit |
| 24 mm arcade buttons | 24 mm | Step bit |
| Big Stop button | \~44–46 mm | Hole saw |
| Encoder shaft | \~7 mm (or the threaded collar size) | Step bit |
| Power lead | Grommet's inner size (plug must pass through) | Step bit |
| Vents | 4–5 mm, 6–10 holes | Twist bit |
| Lid screws (if adding) | 3.2 mm | Twist bit |

1. Lay the parts on the lid and check clearance underneath: buttons with microswitches are 30–40 mm deep, so keep them clear of the phone, Pico and each other.
2. Cover the lid in masking tape, mark centres, and centre-punch or pilot each with a 3 mm bit.
3. Step bit: run slow, check the size after each step, stop exactly at the right ring.
4. Hole saw for Stop: clamp the lid to scrap wood, drill slowly with light pressure so it doesn't grab and crack the plastic.
5. Drill the power hole low on a side wall and the vents on the sides or base near where the phone sits.
6. Deburr every hole, remove the tape, blow out the swarf.

## Wiring and pin map

Every button gets its own signal wire to a GPIO pin; all grounds share one daisy-chained wire to a Pico GND. The Pico's internal pull-ups mean no resistors are needed.

| Part | Part terminal | Pico pin (label) | Physical pin |
| --- | --- | --- | --- |
| Radio button | NO (or either tab on 2-tab) | GP2 | 4 |
| TV button | NO | GP3 | 5 |
| Stop button | NO | GP4 | 6 |
| Spare buttons | NO | GP5, GP6, GP7 | 7, 9, 10 |
| All buttons | COM | GND (daisy chain) | 3 or 8 |
| Encoder push | SW | GP13 | 17 |
| Encoder | CLK (A) | GP14 | 19 |
| Encoder | DT (B) | GP15 | 20 |
| Encoder | GND / middle pin | GND | 18 |
| XC3736 module only | + | 3V3(OUT) — not 5V | 36 |
| 100 nF caps (optional) | CLK→GND and DT→GND | — | at the encoder |

1. Microswitches with three tabs are COM, NO, NC: use COM and NO, leave NC empty.
2. Crimp a spade onto one end of each wire, slide heat shrink on, solder the other end to the Pico.
3. Ground chain: one wire looping through each button's COM spade (two wires crimped into one spade, or a short jumper between buttons), ending at a GND pin.
4. Encoder: the XC3736 has pins, so use female jumper leads or solder direct. The SR1230 goes on perfboard first, then wires off the board.
5. Leave 15–20 cm of slack on every lid wire so the lid opens without stressing joints; cable-tie the bundle to one anchor point.
6. Bench test (code below) before anything is mounted.

## Pico code (CircuitPython)

The Pico runs CircuitPython and appears to the iPhone as a keyboard plus media keys. Button debouncing is handled by the built-in `keypad` module.

### Install

1. Download the CircuitPython UF2 for your exact board (Pico, Pico W or Pico 2) from circuitpython.org.
2. Hold BOOTSEL, plug the Pico into your Mac, drop the UF2 onto the drive it mounts — `RPI-RP2` on a Pico, **`RP2350`** on a Pico 2. It reboots as CIRCUITPY.
3. Download the matching Adafruit CircuitPython library bundle and copy the `adafruit_hid` folder into `CIRCUITPY/lib/`.
4. Save the file below as `CIRCUITPY/code.py`. It runs on every power-up.

### code.py

```python
import board, keypad, rotaryio, usb_hid
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keycode import Keycode as K
from adafruit_hid.consumer_control import ConsumerControl
from adafruit_hid.consumer_control_code import ConsumerControlCode as CC

# Ctrl+Option+Cmd + a number: unlikely to clash with anything on the phone
MOD = (K.CONTROL, K.ALT, K.GUI)

# (pin, action). "key" = combo for a Shortcut, "media" = built-in media key
BUTTONS = [
    (board.GP2,  ("key", K.ONE)),            # Radio
    (board.GP3,  ("key", K.TWO)),            # TV
    (board.GP4,  ("key", K.THREE)),          # Stop
    (board.GP13, ("media", CC.PLAY_PAUSE)),  # Encoder push
    # (board.GP5, ("key", K.FOUR)),          # Spare
]

# SR1230 (30 detents / 15 pulses): divisor=2
# XC3736 module (usually 20 detents / 20 pulses): divisor=4
DIVISOR = 2

keys = keypad.Keys([p for p, _ in BUTTONS], value_when_pressed=False, pull=True)
kbd = Keyboard(usb_hid.devices)
cc = ConsumerControl(usb_hid.devices)
enc = rotaryio.IncrementalEncoder(board.GP14, board.GP15, divisor=DIVISOR)
last = enc.position

while True:
    ev = keys.events.get()
    if ev and ev.pressed:
        kind, code = BUTTONS[ev.key_number][1]
        if kind == "key":
            kbd.send(*MOD, code)
        else:
            cc.send(code)

    pos = enc.position
    if pos != last:
        step = CC.VOLUME_INCREMENT if pos > last else CC.VOLUME_DECREMENT
        for _ in range(abs(pos - last)):
            cc.send(step)
        last = pos
```

### boot.py (optional, add last)

Stops the CIRCUITPY drive appearing on the iPhone. Hold the Stop button while plugging in to get the drive back for edits.

```python
import board, digitalio, storage
stop = digitalio.DigitalInOut(board.GP4)
stop.switch_to_input(pull=digitalio.Pull.UP)
if stop.value:  # Stop not held
    storage.disable_usb_drive()
```

### Bench test on the Mac

- Open Notes and turn the dial: the Mac volume should step once per click. Wrong way → swap the GP14/GP15 wires (or the pin order in the code).
- One click jumps two steps → raise `DIVISOR`; needs two clicks per step → lower it. Still erratic → fit the 100 nF caps.
- Buttons: on a Mac, Ctrl+Option+Cmd+1 does nothing visible. Temporarily change `MOD = ()` and each button should type 1, 2, 3 in Notes. Change it back after.

## iPhone setup

Full Keyboard Access lets a key combo run any Shortcut. Build the three Shortcuts first, then map the keys. Check each menu name on Sarah's iOS version, as Apple moves them occasionally.

### 1. Build the Shortcuts

Radio and TV both cycle through a list, remembering their place in a small text file.

**TV** (same pattern for **Radio**, with its own list and file name):

1. **Text**: one 9Now live channel link per line (e.g. the Channel 9 live page first, then 9Gem, 9Go… — open each in 9Now/Safari and copy the real URL).
2. **Split Text** by New Lines → save as variable *Channels*.
3. **Get File** `Shortcuts/tv_index.txt` (turn off *Error If Not Found*).
4. **If** File has any value → **Get Numbers from Input**, **Calculate** + 1. **Otherwise** → **Number** 1. Save as *Next*.
5. **If** *Next* > **Count** of *Channels* → set *Next* to 1.
6. **Get Item from List** *Channels*, item at index *Next*.
7. **Open URLs** with that item (the 9Now app opens if installed and signed in). Just before it, add Speak Text with the channel's name, so Sarah hears what she has switched to: keep a second Text list of names in the same order and Get Item from it at Next.
8. **Save File**: *Next* as text to `Shortcuts/tv_index.txt`, overwrite on, Ask Where off.

For **Radio**, the list holds whatever Sarah's stations are: app links or stream URLs that play in Safari.

**Stop**: one action — **Play/Pause** set to **Pause**. Add **Go to Home Screen** if you want it to also close 9Now. Finish with Speak Text "Stopped".

Run each Shortcut by hand a few times before mapping it.

### 2. Map the keys

1. Plug in the box (Pico + splitter) so the phone sees the keyboard.
2. Settings → Accessibility → Keyboards → **Full Keyboard Access** → on.
3. **Commands** → scroll to **Shortcuts** → pick **Radio** → press the Radio button on the box to record Ctrl+Option+Cmd+1.
4. Repeat for **TV** (button 2) and **Stop** (button 3).
5. In Full Keyboard Access, turn **Auto-Hide** on (short timeout) so the focus ring doesn't linger on screen.

Fallback if Full Keyboard Access misbehaves: Settings → Accessibility → Switch Control → Switches → add an External switch per button and set its action to the Shortcut. It works, but Switch Control's scanning UI is more intrusive.

### 3. Phone settings for an always-on box

- Display & Brightness → Auto-Lock → **Never** (keyboard commands won't run on the Lock Screen).
- Face ID/Touch ID & Passcode → **Accessories** → on, so USB still works if the phone ever locks.
- Battery → Charging → **Optimised Battery Charging** (or the 80% limit) on.
- Sign in to 9Now and allow the Shortcuts their first-run permissions now: Sarah can't see or dismiss a prompt, so any dialog silently breaks a button. Leave VoiceOver off on this phone, because it reserves Ctrl+Option for its own commands and would intercept the button combos. Set brightness to minimum to cut heat.

## Power, assembly and final testing

One wall charger feeds the splitter, which charges the phone and powers the Pico at once. Confirm that on the bench before sealing anything.

1. **Power check:** charger → splitter → phone, Pico on the splitter's USB side. The phone must show the charging bolt *and* the buttons must work at the same time. If not, the splitter is charge-only or data-only — replace it with Apple's Lightning to USB 3 Camera Adapter.
2. **Mount controls:** buttons and encoder into the lid (encoder on standoffs if it has no threaded collar), knob grub screw tightened against the shaft flat.
3. **Mount the Pico:** standoffs or double-sided foam tape on the base, USB port facing the splitter.
4. **Seat the phone:** foam pads or a cradle so it can't slide; keep it near the vents and clear of button switches.
5. **Power lead:** through the grommet, cable tie on the inside as strain relief.
6. **Close the lid:** into the box's screw posts, or added M3 standoffs. No glue, so you can get back in.
7. **Final test, lid closed:**
   - [ ] Radio cycles stations and keeps its place after a power cut
   - [ ] TV cycles 9Now channels
   - [ ] Stop pauses whatever is playing
   - [ ] Dial changes volume one step per click, push toggles play/pause
   - [ ] Phone still charging after 30 minutes; box only warm, not hot
   - [ ] Pull the power, plug back in: everything works with no prompts on screen
   - [ ] Works on mobile data with Wi-Fi off (for Sarah's auntie's house)

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| One button does nothing | Wire on NC not NO, or loose crimp | Move to NO; re-crimp; test with `MOD = ()` in Notes |
| All buttons dead | Ground chain broken | Check continuity from each COM to a Pico GND |
| Button fires but no Shortcut runs | Phone locked, or command not recorded | Auto-Lock Never; re-record in Full Keyboard Access → Commands |
| "Accessory uses too much power" | Splitter not supplying power | Check charger is plugged in; use the Camera Adapter |
| Volume goes the wrong way | A/B swapped | Swap GP14/GP15 |
| Volume skips or doubles | Divisor wrong, or contact bounce | Adjust `DIVISOR`; fit the 100 nF caps |
| Phone not charging | Charge-only/data-only splitter, or weak charger | 12 W+ charger; test splitter alone |
| TV opens Safari not 9Now | App not installed or link isn't a universal link | Install/sign in to 9Now; try the app's share link for each channel |
| Pico does nothing after edits | Code error | Plug into the Mac, open the serial console (e.g. Thonny or Mu) to read the error |
| Need to edit code but drive hidden | boot.py active | Hold Stop while plugging in |
