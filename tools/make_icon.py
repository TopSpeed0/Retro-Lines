"""Generate retro-lines.ico - a T-tetromino on a dark tile, in pure stdlib.

ICO is just a tiny directory in front of DIB images, so no image library is needed.
Run: python tools/make_icon.py
"""

from __future__ import annotations

import struct
from pathlib import Path

BG = (0x18, 0x1C, 0x26)        # panel
PIECE = (0xA7, 0x8B, 0xFA)     # the T hue, matching the game
SHINE = (0xC9, 0xB8, 0xFF)
EDGE = (0x6D, 0x4F, 0xC7)

# The T piece on a 4x4 grid, leaving a one-cell margin.
CELLS = [(1, 1), (0, 2), (1, 2), (2, 2)]
GRID = 4
SIZES = (16, 24, 32, 48, 64, 256)


def render(size: int) -> list[list[tuple[int, int, int, int]]]:
    """Bottom-up rows of BGRA pixels."""
    px = [[(0, 0, 0, 0)] * size for _ in range(size)]
    radius = max(2, size // 8)

    for y in range(size):
        for x in range(size):
            # rounded-corner test against the tile
            cx = min(x, size - 1 - x)
            cy = min(y, size - 1 - y)
            if cx < radius and cy < radius:
                dx, dy = radius - cx, radius - cy
                if dx * dx + dy * dy > radius * radius:
                    continue
            px[y][x] = (BG[2], BG[1], BG[0], 255)

    cell = size // (GRID + 1)
    pad = (size - cell * GRID) // 2
    bevel = max(1, cell // 6)
    for gx, gy in CELLS:
        x0, y0 = pad + gx * cell, pad + gy * cell
        for y in range(y0, min(y0 + cell, size)):
            for x in range(x0, min(x0 + cell, size)):
                if x - x0 < bevel or y - y0 < bevel:
                    colour = SHINE
                elif x - x0 >= cell - bevel or y - y0 >= cell - bevel:
                    colour = EDGE
                else:
                    colour = PIECE
                px[y][x] = (colour[2], colour[1], colour[0], 255)

    return px[::-1]  # DIB rows run bottom-up


def dib(size: int) -> bytes:
    rows = render(size)
    header = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, size * size * 4, 0, 0, 0, 0)
    pixels = b"".join(bytes(v for p in row for v in p) for row in rows)
    mask_row = ((size + 31) // 32) * 4          # 1bpp, padded to 4 bytes
    mask = b"\x00" * (mask_row * size)
    return header + pixels + mask


def build(path: Path) -> None:
    images = [dib(s) for s in SIZES]
    offset = 6 + 16 * len(images)
    out = [struct.pack("<HHH", 0, 1, len(images))]
    for size, image in zip(SIZES, images):
        dim = 0 if size >= 256 else size
        out.append(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(image), offset))
        offset += len(image)
    out.extend(images)
    path.write_bytes(b"".join(out))


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1] / "retro-lines.ico"
    build(target)
    print(f"wrote {target} ({target.stat().st_size:,} bytes, sizes {', '.join(map(str, SIZES))})")
