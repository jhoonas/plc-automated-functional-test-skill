"""Draw highlight boxes on images: img/<name>.png -> img/hl/<name>.png.

usage: draw_boxes.py [NAME ...] [--boxes boxes.json] [--img img] [--inner "#F5A400"] [--outer "#1B1B1B"] [--width N]

boxes.json maps an image name (without .png) to a list of boxes [x0, y0, x1, y1] in image pixels.
Keys starting with "@" are shared boxes that other lists can name:
  {"@ALARM": [300, 10, 1380, 60], "C1_alarm": ["@ALARM", [0, 440, 1380, 490]]}
An image can have its own frame width: {"C1_strip": {"boxes": [[4, 3, 900, 33]], "width": 3}}.
Names that are missing from boxes.json, or whose image is missing, are skipped with a message.
Without names, every image listed in boxes.json is drawn. Each box is a coloured frame with a thin dark edge,
so it stays visible on light and dark screens.
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw


def resolve(entry, shared):
    width = None
    if isinstance(entry, dict):
        width = entry.get("width")
        entry = entry.get("boxes", [])
    boxes = []
    for b in entry:
        if isinstance(b, str):
            if b not in shared:
                raise SystemExit(f"unknown shared box {b}")
            boxes.append(shared[b])
        else:
            boxes.append(b)
    return boxes, width


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("names", nargs="*")
    p.add_argument("--boxes", default="boxes.json")
    p.add_argument("--img", default="img")
    p.add_argument("--inner", default="#F5A400")
    p.add_argument("--outer", default="#1B1B1B")
    p.add_argument("--width", type=int, help="frame width in px (default: 8 on large images, 4 on small)")
    a = p.parse_args()

    if not os.path.exists(a.boxes):
        raise SystemExit(f"{a.boxes} not found: write it first (see references/evidence-and-report.md)")
    data = json.load(open(a.boxes, encoding="utf-8"))
    shared = {k: v for k, v in data.items() if k.startswith("@")}
    names = a.names or [k for k in data if not k.startswith("@")]
    out_dir = os.path.join(a.img, "hl")
    os.makedirs(out_dir, exist_ok=True)
    done = 0
    for name in names:
        if name not in data:
            print(f"{name}: no boxes in {a.boxes}, skipped")
            continue
        src = os.path.join(a.img, name + ".png")
        if not os.path.exists(src):
            print(f"{name}: {src} not found, skipped")
            continue
        boxes, w_img = resolve(data[name], shared)
        im = Image.open(src).convert("RGB")
        w = a.width or w_img or (8 if im.width > 1200 and im.height > 400 else 4)
        d = ImageDraw.Draw(im)
        for x0, y0, x1, y1 in boxes:
            d.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), outline=a.outer, width=w)
            d.rectangle((x0, y0, x1, y1), outline=a.inner, width=max(2, w - 3))
        im.save(os.path.join(out_dir, name + ".png"), optimize=True)
        done += 1
    print(f"boxed {done} image(s) into {out_dir}")


if __name__ == "__main__":
    sys.exit(main())
