"""
Sarah's Phone Box - boot configuration.

CircuitPython runs boot.py before code.py on every power-up and reset.

1. Advertises exactly two HID interfaces (keyboard and consumer control).
   Enumeration on iOS is more predictable when it is not also offered a mouse,
   and this guarantees the media keys exist.
2. Hides the CIRCUITPY drive so the phone never sees it and cannot get
   confused by it. Hold the big Stop button (GP4) while applying power to get
   the drive back for editing.

Copy this file to the root of CIRCUITPY only when the box is finished. While
bench testing, copy code.py, settings.toml and lib/ and leave boot.py off the
board, so CIRCUITPY keeps appearing normally.
"""

import board
import digitalio
import storage
import usb_hid

usb_hid.enable(
    (
        usb_hid.Device.KEYBOARD,
        usb_hid.Device.CONSUMER_CONTROL,
    )
)

# Stop is wired NO-to-GND with an internal pull-up, so a held button reads low.
stop = digitalio.DigitalInOut(board.GP4)
stop.switch_to_input(pull=digitalio.Pull.UP)
drive_requested = not stop.value

if not drive_requested:
    storage.disable_usb_drive()

stop.deinit()
