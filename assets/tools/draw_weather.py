"""Draw the weather pictures: 64 x 64 and 32 x 32 PNGs in assets/icons.

Usage (from the firmware folder):
    python assets/tools/draw_weather.py
    python assets/tools/build_assets.py

Follows branding/STYLE_GUIDE.md: 3 px outlines, 2 px details, no grays, and
diagonals on whole-pixel slopes. The small set uses 2 px and 1 px or 2 px.
Requires Pillow.
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "icons"
NAMES = ["clear", "partly", "cloudy", "fog", "rain", "snow", "storm", "night"]
B, W = 0, 1


class Art:
    """Coordinates are for 64 x 64. s scales them, o is the outline."""

    def __init__(self, size):
        self.s = size / 64
        self.o = 3 if size == 64 else 2
        self.thin = 2
        self.img = Image.new("1", (size, size), W)
        self.d = ImageDraw.Draw(self.img)

    def p(self, v):
        return int(round(v * self.s))

    def disc(self, cx, cy, r, color):
        cx, cy, r = self.p(cx), self.p(cy), self.p(r)
        self.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)

    def ring(self, cx, cy, r):
        self.disc(cx, cy, r, B)
        cx, cy, r = self.p(cx), self.p(cy), self.p(r) - self.o
        self.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=W)

    def bar(self, x, y, w, h):
        """A solid block. w and h are in real pixels."""
        x, y = self.p(x), self.p(y)
        self.d.rectangle((x, y, x + w - 1, y + h - 1), fill=B)

    def slope(self, x, y, n, dx, dy, w):
        """n steps of (dx, dy) real pixels, w wide, from (x, y)."""
        x, y = self.p(x), self.p(y)
        for i in range(n):
            x0 = x + i * dx
            y0 = y + i * dy
            self.d.rectangle((x0, y0, x0 + w - 1, y0 + abs(dy) - 1), fill=B)

    def sun(self, cx, cy, r, ray):
        gap, w = r + 4, self.o
        n = self.p(ray)
        self.ring(cx, cy, r)
        c, m = self.p(cx), self.p(cy)
        g = self.p(gap)
        h = w // 2
        e = 1 - w % 2           # keeps even widths off center by one
        for sx, sy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            if sx == 0:
                y0, y1 = sorted((m + sy * g, m + sy * (g + n - 1)))
                self.d.rectangle((c - h, y0, c + h - e, y1), fill=B)
            else:
                x0, x1 = sorted((c + sx * g, c + sx * (g + n - 1)))
                self.d.rectangle((x0, m - h, x1, m + h - e), fill=B)
        k = int(round(g * 0.72))
        for sx in (-1, 1):
            for sy in (-1, 1):
                for i in range(int(round(n * 0.8))):
                    x, y = c + sx * (k + i), m + sy * (k + i)
                    self.d.rectangle((min(x, x + sx), y, max(x, x + sx), y),
                                     fill=B)

    def cloud(self, x, y):
        """About 52 x 30, with its top left near (x, y)."""
        puffs = [(10, 20, 10), (23, 12, 12), (38, 17, 11), (43, 21, 9)]
        base = (10, 20, 43, 30)
        for color, grow in ((B, 0), (W, self.o)):
            for cx, cy, r in puffs:
                cx, cy, r = self.p(x + cx), self.p(y + cy), self.p(r) - grow
                self.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
            x0, y0, x1, y1 = (self.p(x + base[0]), self.p(y + base[1]),
                              self.p(x + base[2]), self.p(y + base[3]))
            self.d.rectangle((x0, y0, x1, y1 - grow), fill=color)


def draw(name, size):
    a = Art(size)
    big = size == 64
    if name == "clear":
        a.sun(32, 32, 14, 9)
    elif name == "night":
        a.disc(30, 32, 21, B)
        cx, cy, r = a.p(30), a.p(32), a.p(21) - a.o
        moon = Image.new("1", a.img.size, W)
        m = ImageDraw.Draw(moon)
        m.ellipse((cx - r, cy - r, cx + r, cy + r), fill=B)
        # Bite: outline first, then clear what lies outside the crescent.
        bx, by, br = a.p(41), a.p(24), a.p(17)
        a.d.ellipse((bx - br, by - br, bx + br, by + br), fill=W)
        inner = Image.new("1", a.img.size, W)
        n = ImageDraw.Draw(inner)
        n.ellipse((cx - r, cy - r, cx + r, cy + r), fill=B)
        o = br + a.o
        n.ellipse((bx - o, by - o, bx + o, by + o), fill=W)
        px, q = a.img.load(), inner.load()
        for y in range(size):
            for x in range(size):
                if q[x, y] == B:
                    px[x, y] = W
    elif name == "partly":
        a.sun(40, 22, 11, 7)
        a.cloud(3, 26)
    elif name == "cloudy":
        a.cloud(9, 8)
        a.cloud(1, 24)
    elif name == "fog":
        a.cloud(6, 5)
        for i, (x, w) in enumerate(((8, 48), (14, 40), (8, 48))):
            a.bar(x, 42 + i * 7, a.p(w), a.thin)
    elif name == "rain":
        a.cloud(6, 6)
        n = 7 if big else 4
        for x in (17, 31, 45):
            a.slope(x, 43, n, -1, 2, a.thin)
    elif name == "snow":
        a.cloud(6, 6)
        for x, y in ((14, 46), (31, 46), (48, 46), (22, 56), (40, 56)):
            cx, cy = a.p(x), a.p(y)
            if big:
                a.d.rectangle((cx - 3, cy, cx + 4, cy + 1), fill=B)
                a.d.rectangle((cx, cy - 3, cx + 1, cy + 4), fill=B)
            else:
                a.d.rectangle((cx - 1, cy, cx + 1, cy), fill=B)
                a.d.rectangle((cx, cy - 1, cx, cy + 1), fill=B)
    elif name == "storm":
        a.cloud(6, 6)
        pts = [(34, 38), (22, 50), (30, 50), (24, 62), (42, 46), (33, 46),
               (41, 38)]
        a.d.polygon([(a.p(x), a.p(y)) for x, y in pts], fill=B)
    return a.img


def main():
    for size in (64, 32):
        for name in NAMES:
            draw(name, size).save(OUT / f"wx{size}_{name}.png")
    print("Wrote", len(NAMES) * 2, "pictures")


if __name__ == "__main__":
    main()
