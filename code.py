"""
Sarah's Phone Box - Pico firmware.

The Pico enumerates over USB as a keyboard plus consumer-control (media key)
device. Arcade buttons send Ctrl+Option+Cmd+<number>, which the iPhone maps to
a Shortcut via Full Keyboard Access. The rotary encoder sends the native volume
and play/pause keys, which iOS handles itself.

Copy this file to the root of CIRCUITPY.
"""

import os
import time

import board
import keypad
import usb_hid
import rotaryio

from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keycode import Keycode as K
from adafruit_hid.consumer_control import ConsumerControl
from adafruit_hid.consumer_control_code import ConsumerControlCode as CC

# ---------------------------------------------------------------------------
# Configuration - everything you are likely to change lives here
# ---------------------------------------------------------------------------

# Set in settings.toml. Missing or "0" means off.
DEBUG = os.getenv("DEBUG") == "1"
BENCH = os.getenv("BENCH") == "1"

# Ctrl+Option+Cmd + a number: unlikely to clash with anything the phone does.
# BENCH mode drops the modifiers so each button just types its digit, which is
# the quickest way to prove the wiring in Notes on a Mac.
MOD = () if BENCH else (K.CONTROL, K.ALT, K.GUI)

# One line per button. "key" = Ctrl+Option+Cmd+<code> for a Shortcut.
# "media" = a standard consumer-control key, handled natively.
BUTTONS = [
    (board.GP2, ("key", K.ONE)),                  # Radio
    (board.GP3, ("key", K.TWO)),                  # TV
    (board.GP4, ("key", K.THREE)),                # Stop
    (board.GP13, ("media", CC.PLAY_PAUSE)),       # Encoder push
    # (board.GP5, ("key", K.FOUR)),               # spare
]

# Rotary encoder (XC3736 module: CLK on GP14, DT on GP15, switch on GP13).
ENC_A = board.GP14
ENC_B = board.GP15

# RAW QUADRATURE TRANSITIONS PER DETENT. The XC3736 is normally 4. Too many
# volume steps per click -> raise this; one step every two clicks -> lower it.
ENCODER_DIVISOR = 4

# Flip this if turning the knob the wrong way changes the volume the wrong way.
ENCODER_INVERT = False

# What a clockwise turn and an anticlockwise turn do. Swapping these two for
# keyboard combos is the fallback if iOS ignores HID volume keys, e.g.
# TURN_UP = ("key", K.UP), TURN_DOWN = ("key", K.DOWN) with a Shortcut bound
# to those combos that calls Set Volume.
TURN_UP = ("media", CC.VOLUME_INCREMENT)
TURN_DOWN = ("media", CC.VOLUME_DECREMENT)

# How long a key is held down. iOS registers a modified combo more reliably
# when it is held for a few milliseconds rather than tapped instantly.
COMBO_HOLD = 0.010
MEDIA_HOLD = 0.010

# Arcade microswitches are bouncy; 30 ms is still well under a human press.
DEBOUNCE = 0.030

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

# value_when_pressed=False + pull=True: internal pull-ups, switch to GND.
keys = keypad.Keys(
    [pin for pin, _ in BUTTONS],
    value_when_pressed=False,
    pull=True,
    interval=DEBOUNCE,
)

kbd = Keyboard(usb_hid.devices)
cc = ConsumerControl(usb_hid.devices)

encoder = rotaryio.IncrementalEncoder(ENC_A, ENC_B, divisor=ENCODER_DIVISOR)
last_position = encoder.position


def send(action):
    """Fire one configured action. Never let a USB hiccup kill the loop."""
    kind, code = action
    if kind == "key":
        try:
            kbd.press(*MOD, code)
            time.sleep(COMBO_HOLD)
        finally:
            # Always release, even if the press failed, so nothing sticks down.
            kbd.release_all()
    else:
        cc.press(code)
        time.sleep(MEDIA_HOLD)
        cc.release()


if DEBUG:
    print("Sarah's Phone Box ready:", board.board_id)
    print("bench mode:", BENCH, "modifiers:", MOD, "divisor:", ENCODER_DIVISOR)

# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

while True:
    # Drain the whole queue every pass so a fast double-press is never delayed.
    while True:
        event = keys.events.get()
        if event is None:
            break
        if not event.pressed:
            continue
        action = BUTTONS[event.key_number][1]
        try:
            send(action)
        except OSError:
            # USB not enumerated (box unplugged from the phone). Nothing to do.
            pass
        if DEBUG:
            print("button", event.key_number, "->", action)

    position = encoder.position
    if position != last_position:
        delta = position - last_position
        last_position = position
        # Clockwise is normally a rising count and should be volume up.
        clockwise = delta > 0
        action = TURN_UP if clockwise != ENCODER_INVERT else TURN_DOWN
        for _ in range(abs(delta)):
            try:
                send(action)
            except OSError:
                pass
        if DEBUG:
            print("encoder", delta, "->", action)

    # Cheap idle tick: keeps the USB task serviced without burning current.
    time.sleep(0.002)
