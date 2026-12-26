"""Hardware test: screen colours, joystick and buttons. Needs no Wi-Fi.

Run from the PC:  uvx mpremote mount device run device/hwtest.py
Press everything once; each box turns green. Ctrl+C stops it.
"""
import time

from machine import Pin

import board
from gfx import BLACK, BLUE, GREEN, GREY, RED, WHITE, rgb
from lcd import HEIGHT, WIDTH, LCD

BOXES = {"up": (52, 36), "left": (8, 66), "press": (52, 66),
         "right": (96, 66), "down": (52, 96), "A": (160, 44), "B": (160, 84)}
LCD_PINS = range(8, 14)


def main():
    lcd = LCD()
    lcd.backlight(80)
    # Watch every free pin, so a wrong number in board.py shows up too.
    pins = {n: Pin(n, Pin.IN, Pin.PULL_UP)
            for n in range(23) if n not in LCD_PINS}
    names = {number: name for name, number in board.INPUTS.items()}
    seen = set()
    before = None
    done = False
    print("Press every joystick direction, the joystick itself, A and B")
    while True:
        low = [n for n, pin in pins.items() if pin.value() == 0]
        if low != before:
            for n in low:
                if before is None or n not in before:
                    print("GP{}: {}".format(n, names.get(n, "NOT IN board.py")))
            seen.update(low)
            before = low
            draw(lcd, low, seen, names)
            if not done and all(n in seen for n in names):
                done = True
                print("All 7 inputs work")
        time.sleep_ms(20)


def draw(lcd, low, seen, names):
    lcd.fill(rgb(*BLACK))
    for i, color in enumerate((RED, GREEN, BLUE, WHITE)):
        lcd.fill_rect(8 + i * 56, 6, 56, 14, rgb(*color))
    # All four edges of this frame must be visible.
    lcd.rect(0, 0, WIDTH, HEIGHT, rgb(*WHITE))
    for number, name in names.items():
        x, y = BOXES[name]
        color = WHITE if number in low else GREEN if number in seen else GREY
        lcd.fill_rect(x, y, 42, 26, rgb(*color))
        lcd.text(name, x + 21 - len(name) * 4, y + 9, rgb(*BLACK))
    extra = [n for n in low if n not in names]
    if extra:
        lcd.text("GP" + ",".join(map(str, extra)), 160, 118, rgb(*RED))
    lcd.show()


if __name__ == "__main__":
    main()
