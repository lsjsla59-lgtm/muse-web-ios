#!/usr/bin/env python3
"""Generate the MuseWeb AppIcon PNGs using only the Python standard library.

Draws a dark slate square with a white download arrow (shaft, arrowhead and
tray) and writes every size the AppIcon set needs. The script is run by the
GitHub Actions workflow before xcodebuild, so no binary icon files have to
live in the repository.

Run from the repository root: python3 scripts/generate_icon.py
"""

import os
import struct
import zlib

# filename -> pixel size
SIZES = {
    "icon-40.png": 40,
    "icon-58.png": 58,
    "icon-60.png": 60,
    "icon-76.png": 76,
    "icon-80.png": 80,
    "icon-87.png": 87,
    "icon-120.png": 120,
    "icon-152.png": 152,
    "icon-167.png": 167,
    "icon-180.png": 180,
    "icon-1024.png": 1024,
}

BG = (18, 18, 20)
FG = (255, 255, 255)    # white arrow


def _segment_distance(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    t = 0 if length2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / length2))
    cx, cy = ax + t * dx, ay + t * dy
    return ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5


def is_arrow(x, y, size):
    """Draw a simple white M on a dark background."""
    px, py = x / size, y / size
    points = [(0.20, 0.76), (0.20, 0.24), (0.50, 0.58), (0.80, 0.24), (0.80, 0.76)]
    return any(
        _segment_distance(px, py, *points[i], *points[i + 1]) <= 0.055
        for i in range(len(points) - 1)
    )


def render(size):
    pixels = bytearray(size * size * 3)
    for y in range(size):
        for x in range(size):
            color = FG if is_arrow(x, y, size) else BG
            offset = (y * size + x) * 3
            pixels[offset] = color[0]
            pixels[offset + 1] = color[1]
            pixels[offset + 2] = color[2]
    return bytes(pixels)


def png_chunk(chunk_type, data):
    block = struct.pack(">I", len(data)) + chunk_type + data
    return block + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)


def write_png(path, size, pixels):
    raw = b"".join(b"\x00" + pixels[y * size * 3:(y + 1) * size * 3]
                   for y in range(size))
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + png_chunk(b"IHDR", ihdr)
           + png_chunk(b"IDAT", zlib.compress(raw, 9))
           + png_chunk(b"IEND", b""))
    with open(path, "wb") as out:
        out.write(png)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(here)
    out_dir = os.path.join(repo_root, "MuseWeb", "Assets.xcassets",
                           "AppIcon.appiconset")
    os.makedirs(out_dir, exist_ok=True)
    for filename, size in sorted(SIZES.items()):
        write_png(os.path.join(out_dir, filename), size, render(size))
        print(f"wrote {filename} ({size}x{size})")


if __name__ == "__main__":
    main()
