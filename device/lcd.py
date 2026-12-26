"""ST7789 driver: draw into a framebuffer in RAM, then show() sends it."""
import time

import framebuf
from machine import PWM, SPI, Pin

import board

WIDTH = 240
HEIGHT = 135
X_OFFSET = 40  # where the 240x135 panel sits in the controller's memory
Y_OFFSET = 53

INIT = (
    (0x36, b"\x70"),  # landscape
    (0x3A, b"\x05"),  # 16 bits per pixel
    (0xB2, b"\x0c\x0c\x00\x33\x33"),
    (0xB7, b"\x35"),
    (0xBB, b"\x19"),
    (0xC0, b"\x2c"),
    (0xC2, b"\x01"),
    (0xC3, b"\x12"),
    (0xC4, b"\x20"),
    (0xC6, b"\x0f"),
    (0xD0, b"\xa4\xa1"),
    (0xE0, b"\xd0\x04\x0d\x11\x13\x2b\x3f\x54\x4c\x18\x0d\x0b\x1f\x23"),
    (0xE1, b"\xd0\x04\x0c\x11\x13\x2c\x3f\x44\x51\x2f\x1f\x1f\x20\x23"),
    (0x21, b""),  # IPS panels need inverted colours
)


class LCD(framebuf.FrameBuffer):
    def __init__(self):
        self.buffer = bytearray(WIDTH * HEIGHT * 2)
        super().__init__(self.buffer, WIDTH, HEIGHT, framebuf.RGB565)
        self._cs = Pin(board.LCD_CS, Pin.OUT, value=1)
        self._dc = Pin(board.LCD_DC, Pin.OUT, value=1)
        self._rst = Pin(board.LCD_RST, Pin.OUT, value=1)
        self._bl = PWM(Pin(board.LCD_BL))
        self._bl.freq(1000)
        self.backlight(0)
        self._spi = SPI(1, 30_000_000, polarity=0, phase=0,
                        sck=Pin(board.LCD_CLK), mosi=Pin(board.LCD_DIN),
                        miso=None)
        self._reset()

    def _reset(self):
        for level in (1, 0, 1):
            self._rst.value(level)
            time.sleep_ms(20)
        time.sleep_ms(120)
        for command, data in INIT:
            self._write(command, data)
        self._write(0x11)  # leave sleep mode
        time.sleep_ms(120)
        self.fill(0)
        self.show()
        self._write(0x29)  # display on

    def _write(self, command, data=b""):
        self._cs.value(0)
        self._dc.value(0)
        self._spi.write(bytes((command,)))
        if data:
            self._dc.value(1)
            self._spi.write(data)
        self._cs.value(1)

    def _window(self, command, start, size):
        end = start + size - 1
        self._write(command, bytes((start >> 8, start & 255,
                                    end >> 8, end & 255)))

    def show(self):
        self._window(0x2A, X_OFFSET, WIDTH)
        self._window(0x2B, Y_OFFSET, HEIGHT)
        self._write(0x2C, self.buffer)

    def backlight(self, percent):
        # Squared, because eyes don't see brightness linearly.
        self._bl.duty_u16(65535 * percent * percent // 10000)
