"""Colours, and anti-aliased text and icons from the *.bin files."""
import struct

import framebuf


def rgb(r, g, b):
    """RGB565 with its bytes swapped, the order the LCD expects."""
    c = (r & 0xF8) << 8 | (g & 0xFC) << 3 | b >> 3
    return (c & 0xFF) << 8 | c >> 8


BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREY = (140, 140, 150)
YELLOW = (255, 200, 40)
BLUE = (90, 170, 255)
RED = (255, 90, 80)
GREEN = (80, 220, 120)

_palettes = {}


def _palette(color):
    """16 shades from black to `color`, one per alpha level."""
    if color not in _palettes:
        pal = framebuf.FrameBuffer(bytearray(32), 16, 1, framebuf.RGB565)
        for i in range(16):
            pal.pixel(i, 0, rgb(*[v * i // 15 for v in color]))
        _palettes[color] = pal
    return _palettes[color]


class Glyphs:
    """A bitmap font or icon set. It is drawn for black backgrounds."""

    def __init__(self, path):
        with open(path, "rb") as f:
            data = bytearray(f.read())
        magic, self.height, count = struct.unpack_from("<2sBH", data, 0)
        if magic != b"PF":
            raise ValueError("bad asset file: " + path)
        view = memoryview(data)
        self._glyphs = {}
        for i in range(count):
            code, width, start = struct.unpack_from("<IBI", data, 5 + 9 * i)
            size = (width + 1) // 2 * self.height
            self._glyphs[code] = (width, framebuf.FrameBuffer(
                view[start:start + size], width, self.height,
                framebuf.GS4_HMSB))

    def _get(self, code):
        return self._glyphs.get(code) or self._glyphs.get(63)  # "?"

    def width(self, text):
        return sum(g[0] for g in map(self._get, map(ord, text)) if g)

    def fit(self, text, width):
        """Shorten text with dots until it fits."""
        if self.width(text) <= width:
            return text
        while text and self.width(text + "...") > width:
            text = text[:-1]
        return text.rstrip() + "..."

    def draw(self, target, text, x, y, color=WHITE):
        palette = _palette(color)
        for char in text:
            glyph = self._get(ord(char))
            if glyph:
                target.blit(glyph[1], x, y, 0, palette)  # 0: skip black
                x += glyph[0]
        return x
