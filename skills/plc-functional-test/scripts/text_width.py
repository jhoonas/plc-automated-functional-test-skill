"""Check whether HMI texts (alarm lines, step names) fit the space they are shown in.

Three steps:
  1. measure  Find where a text ends in a screenshot.
       text_width.py measure IMG.png --band Y0 Y1 --x0 X0 --x1 X1 [--light-text] [--threshold 200]
     Prints the first and last text pixel columns in the band, and the width from X0.
     A text that runs to X1 is cut. Its last visible column is the space available.
  2. fit      Find the font and size the HMI uses, from texts whose full width you measured.
       text_width.py fit SAMPLES.csv [--font PATH ...]
     SAMPLES.csv has two columns: text,width_px (no header). Prints each candidate font with its best size and
     its worst and mean error. A good fit is under 1 %.
  3. check    Compute widths of a list of texts and flag the ones that do not fit.
       text_width.py check TEXTS.txt --font PATH --size PX --limit PX [--spare PX]
     TEXTS.txt has one text per line. Each is flagged CUT (wider than the limit) or TIGHT (within --spare of it).
Widths are in screenshot pixels, so measure, fit and check on screenshots of the same scale.
"""
import argparse
import csv
import os
import sys

import numpy as np
from PIL import Image, ImageFont

FONT_DIRS = ["C:/Windows/Fonts", "/usr/share/fonts", "/usr/local/share/fonts", "/Library/Fonts", "/System/Library/Fonts",
             os.path.expanduser("~/.fonts")]
CANDIDATES = ["segoeui.ttf", "arial.ttf", "tahoma.ttf", "calibri.ttf", "verdana.ttf", "micross.ttf",
              "DejaVuSans.ttf", "LiberationSans-Regular.ttf", "Arial.ttf", "Helvetica.ttc"]
REF_SIZE = 100  # fonts are measured at 100 px and scaled; a constant, never zero


def find_font(name):
    if os.path.exists(name):
        return name
    for d in FONT_DIRS:
        for root, _, files in os.walk(d) if os.path.isdir(d) else []:
            if name in files:
                return os.path.join(root, name)
    return None


def cmd_measure(a):
    im = np.asarray(Image.open(a.image).convert("RGB")).astype(int)
    band = im[a.band[0]:a.band[1], a.x0:a.x1]
    if band.size == 0:
        raise SystemExit("empty band: check --band and --x0/--x1 against the image size " + str(im.shape[1::-1]))
    lum = band.sum(axis=2)
    mask = lum > (765 - a.threshold) if a.light_text else lum < a.threshold
    cols = np.where(mask.any(axis=0))[0]
    if len(cols) == 0:
        print("no text pixels found; try --light-text or another --threshold")
        return
    first, last = a.x0 + int(cols.min()), a.x0 + int(cols.max())
    print(f"first {first}  last {last}  text width {last - first + 1}  (from x0: {last - a.x0})"
          + ("  reaches x1: probably cut" if last >= a.x1 - 2 else ""))


def cmd_fit(a):
    samples = []
    with open(a.samples, encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 2 and row[1].strip():
                w = float(row[1])
                if w > 0:
                    samples.append((row[0], w))
    if not samples:
        raise SystemExit("no samples with a width > 0")
    fonts = a.font or [x for x in (find_font(n) for n in CANDIDATES) if x]
    if not fonts:
        raise SystemExit("no fonts found; pass --font PATH")
    results = []
    for path in fonts:
        font = ImageFont.truetype(path, REF_SIZE)
        widths = [font.getlength(txt) for txt, _ in samples]
        num = sum(m * w for (_, m), w in zip(samples, widths))
        den = sum(w * w for w in widths)
        if den <= 0:
            continue
        k = num / den                                   # den > 0 checked above
        errs = [abs(m - k * w) / m for (_, m), w in zip(samples, widths)]   # m > 0: samples with width <= 0 dropped
        results.append((max(errs), sum(errs) / len(errs), k * REF_SIZE, path))   # len(errs) >= 1: samples not empty
    for worst, mean, size, path in sorted(results):
        print(f"{os.path.basename(path):28s} size {size:6.2f} px   worst {worst * 100:5.2f} %   mean {mean * 100:5.2f} %")


def cmd_check(a):
    path = find_font(a.font)
    if not path:
        raise SystemExit(f"font {a.font} not found")
    if a.size <= 0 or a.limit <= 0:
        raise SystemExit("--size and --limit must be positive")
    font = ImageFont.truetype(path, REF_SIZE)
    scale = a.size / REF_SIZE                           # REF_SIZE is a non-zero constant
    texts = [line.rstrip("\n") for line in open(a.texts, encoding="utf-8-sig") if line.strip()]
    rows = sorted(((font.getlength(t) * scale, t) for t in texts), reverse=True)
    cut = tight = 0
    for w, t in rows:
        flag = "CUT  " if w > a.limit else ("TIGHT" if w > a.limit - a.spare else "     ")
        cut += flag.startswith("CUT")
        tight += flag.startswith("TIGHT")
        print(f"{w:7.0f} {flag} {t}")
    print(f"{cut} cut, {tight} tight, of {len(rows)} (limit {a.limit:.0f} px, spare {a.spare:.0f} px)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure")
    m.add_argument("image")
    m.add_argument("--band", type=int, nargs=2, required=True, metavar=("Y0", "Y1"))
    m.add_argument("--x0", type=int, required=True)
    m.add_argument("--x1", type=int, required=True)
    m.add_argument("--light-text", action="store_true", help="text is lighter than its background")
    m.add_argument("--threshold", type=int, default=200, help="RGB sum below this counts as dark (0..765)")
    f = sub.add_parser("fit")
    f.add_argument("samples")
    f.add_argument("--font", action="append", help="font file to try (repeat); default: common system fonts")
    c = sub.add_parser("check")
    c.add_argument("texts")
    c.add_argument("--font", required=True)
    c.add_argument("--size", type=float, required=True, help="font size in screenshot px, from fit")
    c.add_argument("--limit", type=float, required=True, help="visible width in screenshot px, from measure")
    c.add_argument("--spare", type=float, default=15)
    a = p.parse_args()
    {"measure": cmd_measure, "fit": cmd_fit, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
