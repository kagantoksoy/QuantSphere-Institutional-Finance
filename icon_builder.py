import os
import zlib
import struct


def ensure_quantsphere_ico(ico_path: str) -> str:
    """Generates a crisp 64x64 RGBA PNG-encoded .ico file with the emerald QS monogram."""
    w, h = 64, 64
    pixels = bytearray(w * h * 4)

    def set_px(x: int, y: int, r: int, g: int, b: int, a: int = 255):
        if 0 <= x < w and 0 <= y < h:
            idx = (y * w + x) * 4
            pixels[idx] = r
            pixels[idx + 1] = g
            pixels[idx + 2] = b
            pixels[idx + 3] = a

    def fill_rect(x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int, int]):
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                set_px(xx, yy, *color)

    # Rounded dark obsidian badge background (#0B131E) with emerald border (#10B981)
    radius = 14
    for y in range(h):
        for x in range(w):
            dx = max(radius - x, 0, x - (w - 1 - radius))
            dy = max(radius - y, 0, y - (h - 1 - radius))
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= radius:
                if dist >= radius - 2.2:
                    set_px(x, y, 16, 185, 129, 255)  # Emerald border
                else:
                    set_px(x, y, 11, 19, 30, 255)    # Deep slate fill

    white = (248, 250, 252, 255)
    emerald = (16, 185, 129, 255)

    # Letter "Q" (left side: x 11..29, y 19..45)
    fill_rect(14, 19, 26, 23, white)   # top bar
    fill_rect(14, 41, 26, 45, white)   # bottom bar
    fill_rect(11, 22, 15, 42, white)   # left bar
    fill_rect(25, 22, 29, 42, white)   # right bar
    # Diagonal vector tail for Q
    for i in range(8):
        fill_rect(22 + i, 38 + i, 26 + i, 41 + i, emerald)

    # Letter "S" (right side: x 35..53, y 19..45)
    fill_rect(37, 19, 52, 23, white)   # top bar
    fill_rect(35, 22, 39, 31, white)   # upper-left bar
    fill_rect(37, 30, 51, 34, emerald) # middle bar accent
    fill_rect(49, 33, 53, 42, white)   # lower-right bar
    fill_rect(36, 41, 51, 45, white)   # bottom bar

    # Encode raw RGBA rows into PNG
    raw_rows = bytearray()
    stride = w * 4
    for y in range(h):
        raw_rows.append(0)
        raw_rows.extend(pixels[y * stride : (y + 1) * stride])

    def png_chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", ihdr)
        + png_chunk(b"IDAT", zlib.compress(bytes(raw_rows), 9))
        + png_chunk(b"IEND", b"")
    )

    ico_header = struct.pack("<HHH", 0, 1, 1)
    ico_entry = struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(png_bytes), 22)

    os.makedirs(os.path.dirname(ico_path), exist_ok=True)
    with open(ico_path, "wb") as f:
        f.write(ico_header + ico_entry + png_bytes)
    return ico_path