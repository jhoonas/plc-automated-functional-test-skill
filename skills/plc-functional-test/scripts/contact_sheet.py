"""Put several images on one labelled sheet, to check highlight boxes at a glance.

usage: contact_sheet.py OUT.png NAME [NAME ...] [--dir img/hl] [--cols 2] [--width 700]
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out")
    p.add_argument("names", nargs="+")
    p.add_argument("--dir", default=os.path.join("img", "hl"))
    p.add_argument("--cols", type=int, default=2)
    p.add_argument("--width", type=int, default=700)
    a = p.parse_args()
    if a.cols < 1 or a.width < 1:
        p.error("--cols and --width must be at least 1")

    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    tiles = []
    for n in a.names:
        im = Image.open(os.path.join(a.dir, n + ".png")).convert("RGB")
        scale = a.width / max(1, im.width)  # max(1, ...): an image is never 0 px wide, but stay safe
        tiles.append((n, im.resize((a.width, max(1, int(im.height * scale))))))
    rows = [tiles[i:i + a.cols] for i in range(0, len(tiles), a.cols)]
    height = sum(max(t.height for _, t in r) + 24 for r in rows)
    sheet = Image.new("RGB", (a.cols * (a.width + 10), height), "white")
    d = ImageDraw.Draw(sheet)
    y = 0
    for r in rows:
        for k, (n, im) in enumerate(r):
            d.text((k * (a.width + 10) + 4, y + 2), n, fill="black", font=font)
            sheet.paste(im, (k * (a.width + 10), y + 22))
        y += max(t.height for _, t in r) + 24
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == "__main__":
    sys.exit(main())
