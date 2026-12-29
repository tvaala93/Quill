"""Draw the wallet-size Quill key card (85.6 x 54 mm at 300 DPI).

Usage: python key_card.py path/to/ChicagoFLF.ttf path/to/output.png

Each key shows its printed legend on top and its Alt character below.
Print at 100 percent scale, cut out, and laminate.
"""
import sys
from PIL import Image, ImageDraw, ImageFont

DPI = 300
W = round(85.6 / 25.4 * DPI)
H = round(54.0 / 25.4 * DPI)

ROWS = [
    [("Q", "1"), ("W", "2"), ("E", "3"), ("R", "4"), ("T", "5"),
     ("Y", "6"), ("U", "7"), ("I", "8"), ("O", "9"), ("P", "0")],
    [("A", "-"), ("S", "/"), ("D", ":"), ("F", ";"), ("G", "("),
     ("H", ")"), ("J", "$"), ("K", "&"), ("L", "@")],
    [("Shift", ""), ("Z", "."), ("X", ","), ("C", "?"), ("V", "!"),
     ("B", "'"), ("N", "\""), ("M", "#"), ("Bksp", "")],
]
# Bottom row: (legend, width in key units, x offset in key units)
BOTTOM = [("Cmd", 1, 1.5), ("Alt", 1, 2.5), ("Space", 2.7, 3.7),
          ("Enter", 1.7, 6.7)]


def main():
    font_path, out_path = sys.argv[1], sys.argv[2]
    big = ImageFont.truetype(font_path, 34)
    small = ImageFont.truetype(font_path, 30)
    word = ImageFont.truetype(font_path, 20)
    title = ImageFont.truetype(font_path, 34)
    note = ImageFont.truetype(font_path, 22)

    im = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, W - 3, H - 3], radius=36, outline=0, width=3)

    d.text((40, 26), "Quill keys", font=title, fill=0)
    d.line([(36, 68), (232, 68)], fill=0, width=2)
    tip = "Hold Alt, then press a key to type its bottom character."
    d.text((40, 82), tip, font=note, fill=0)

    pitch = (W - 80) / 10
    key = pitch - 10
    top = 130
    row_h = 108
    offsets = [0, 0.5, 0.5]
    for r, row in enumerate(ROWS):
        y = top + r * row_h
        for c, (leg, alt) in enumerate(row):
            x = 40 + (c + offsets[r]) * pitch
            d.rounded_rectangle([x, y, x + key, y + 98], radius=10,
                                outline=0, width=3)
            f = big if len(leg) == 1 else word
            d.text((x + key / 2, y + 28), leg, font=f, fill=0, anchor="mm")
            if alt:
                d.rectangle([x + 8, y + 54, x + key - 8, y + 90], fill=0)
                d.text((x + key / 2, y + 72), alt, font=small, fill=255,
                       anchor="mm")
    y = top + 3 * row_h
    for leg, units, off in BOTTOM:
        x = 40 + off * pitch
        w = units * pitch - 10
        d.rounded_rectangle([x, y, x + w, y + 56], radius=10, outline=0,
                            width=3)
        d.text((x + w / 2, y + 28), leg, font=word, fill=0, anchor="mm")

    lines = ["Wheel: turn to scroll, press to choose, twice for Back, "
             "hold for Home.",
             "Joystick: move around. Push to choose."]
    for i, text in enumerate(lines):
        d.text((40, y + 76 + i * 32), text, font=note, fill=0)

    im = im.point(lambda v: 0 if v < 128 else 255).convert("1")
    im.save(out_path, dpi=(DPI, DPI))
    print("wrote", out_path, W, "x", H)


if __name__ == "__main__":
    main()
