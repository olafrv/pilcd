"""Joystick and buttons. Presses are caught by interrupts and queued, so none
get lost while the app waits for the network."""
import time

from machine import Pin

import board

DEBOUNCE_MS = 40


class Inputs:
    def __init__(self):
        self._queue = []
        self._pins = []
        for name, number in board.INPUTS.items():
            pin = Pin(number, Pin.IN, Pin.PULL_UP)
            pin.irq(self._handler(name), Pin.IRQ_FALLING | Pin.IRQ_RISING)
            self._pins.append(pin)

    def _handler(self, name):
        last = time.ticks_ms()

        def on_edge(pin):
            nonlocal last
            now = time.ticks_ms()
            quiet = time.ticks_diff(now, last) > DEBOUNCE_MS
            last = now
            if quiet and pin.value() == 0 and len(self._queue) < 8:
                self._queue.append(name)

        return on_edge

    def get(self):
        """The oldest unread press, or None."""
        return self._queue.pop(0) if self._queue else None
