# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Convert the TTF fonts and weather emoji into bitmaps the Pico can draw.

Run on the PC:  uv run tools/build_assets.py

Output format (*.bin): "PF", height u8, glyph count u16, then per glyph:
codepoint u32, width u8, data offset u32 (little endian), then the pixels as
4-bit alpha, first pixel in the high nibble, each row padded to a full byte.
"""
import json
import math
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "device"
TEXT = ROOT / "fonts" / "DejaVuSans.ttf"
EMOJI = ROOT / "fonts" / "NotoEmoji-Regular.ttf"
ICON_SIZE = 64


def pack(img):
    w, h = img.size
    px = img.tobytes()
    out = bytearray()
    for y in range(h):
        row = [p >> 4 for p in px[y * w:(y + 1) * w]]
        if w % 2:
            row.append(0)
        out += bytes(row[i] << 4 | row[i + 1] for i in range(0, len(row), 2))
    return bytes(out)


def write(name, height, glyphs):
    offset = 5 + 9 * len(glyphs)
    head = struct.pack("<2sBH", b"PF", height, len(glyphs))
    body = b""
    for code, img in glyphs:
        data = pack(img)
        head += struct.pack("<IBI", code, img.width, offset + len(body))
        body += data
    (OUT / name).write_bytes(head + body)
    print(f"{name}: {len(glyphs)} glyphs, {len(head + body)} bytes")


def build_font(name, size, chars):
    font = ImageFont.truetype(str(TEXT), size)
    # Crop to the rows these characters really use, on a shared baseline.
    boxes = [font.getbbox(c, anchor="ls") for c in chars if c != " "]
    top, bottom = min(b[1] for b in boxes), max(b[3] for b in boxes)
    glyphs = []
    for c in chars:
        img = Image.new("L", (math.ceil(font.getlength(c)), bottom - top), 0)
        ImageDraw.Draw(img).text((0, -top), c, font=font, fill=255, anchor="ls")
        glyphs.append((ord(c), img))
    write(name, bottom - top, glyphs)


def render_icon(char):
    font = ImageFont.truetype(str(EMOJI), 160)
    box = font.getbbox(char)
    img = Image.new("L", (box[2] - box[0], box[3] - box[1]), 0)
    ImageDraw.Draw(img).text((-box[0], -box[1]), char, font=font, fill=255)
    img.thumbnail((ICON_SIZE, ICON_SIZE), Image.LANCZOS)
    cell = Image.new("L", (ICON_SIZE, ICON_SIZE), 0)
    cell.paste(img, ((ICON_SIZE - img.width) // 2, (ICON_SIZE - img.height) // 2))
    return cell


def build_icons():
    conditions = json.loads((ROOT / "conditions.json").read_text("utf-8"))

    def base(emoji):
        return ord(emoji.replace("\ufe0f", ""))

    table = {str(c["code"]): [base(c["emoji_day"]), base(c["emoji_night"])]
             for c in conditions}
    codes = sorted({code for pair in table.values() for code in pair} | {ord("❓")})
    write("icons.bin", ICON_SIZE, [(c, render_icon(chr(c))) for c in codes])
    (OUT / "conditions.json").write_text(json.dumps(table), "utf-8")


if __name__ == "__main__":
    ascii_chars = "".join(map(chr, range(32, 127))) + "°"
    build_font("clock.bin", 56, "0123456789:-")
    build_font("medium.bin", 26, "0123456789-°CF")
    build_font("value.bin", 22, "0123456789-:.°% /CFhikmnp")
    build_font("small.bin", 16, ascii_chars)
    build_icons()
