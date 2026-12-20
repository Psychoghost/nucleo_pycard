#!/usr/bin/env python3
"""Generate device-icon.txt: 32x32 pixel art, '#' lit, '.' unlit.
Verifies: exactly 32 lines of 32 chars, 60-964 lit pixels, not blank/block.
"""
W = 32
H = 32

# Start blank
grid = [["." for _ in range(W)] for _ in range(H)]

def pixel(x, y):
    if 0 <= x < W and 0 <= y < H:
        grid[y][x] = "#"

# Outer circle border (Python cardputer style circle)
import math
cx, cy, r = 16, 16, 13
for deg in range(0, 360, 3):
    rad = math.radians(deg)
    x = round(cx + r * math.cos(rad))
    y = round(cy + r * math.sin(rad))
    pixel(x, y)

# Two snakes inside: blue snake (left, going clockwise from top-left)
# snake 1: starts top-left, curves around center
pts1 = [(10, 8), (12, 6), (14, 7), (15, 10), (14, 13), (12, 15), (10, 16), (8, 15), (7, 12), (8, 10), (10, 9)]
for i in range(len(pts1) - 1):
    x0, y0 = pts1[i]
    x1, y1 = pts1[i + 1]
    steps = max(abs(x1 - x0), abs(y1 - y0))
    for s in range(steps + 1):
        t = s / max(steps, 1)
        pixel(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t))

# snake 2: starts bottom-right, curves around center (mirror)
pts2 = [(22, 24), (20, 26), (18, 25), (17, 22), (18, 19), (20, 17), (22, 16), (24, 17), (25, 20), (24, 22), (22, 23)]
for i in range(len(pts2) - 1):
    x0, y0 = pts2[i]
    x1, y1 = pts2[i + 1]
    steps = max(abs(x1 - x0), abs(y1 - y0))
    for s in range(steps + 1):
        t = s / max(steps, 1)
        pixel(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t))

lines = ["".join(row) for row in grid]
on = sum(l.count("#") for l in lines)

print(f"Lines: {len(lines)}, chars per line: {set(len(l) for l in lines)}")
print(f"Lit pixels: {on} (need 60-964)")

# Verify
assert len(lines) == 32, f"expected 32 lines, got {len(lines)}"
assert all(len(l) == 32 for l in lines), "each line must be 32 chars"
assert set().union(*[set(l) for l in lines]) <= {"#", "."}, "only # and ."
assert 60 <= on <= 964, f"lit pixels {on} out of range"

with open("device-icon.txt", "w") as f:
    f.write("\n".join(lines) + "\n")
print("Wrote device-icon.txt")
for l in lines:
    print(l)
