"""Join two overlapping screenshot tiles (left and right half of a screen) into one image at native resolution.

usage:
  stitch_tiles.py OUT.png LEFT.png RIGHT.png [--overlap N | --max-overlap 64] [--max-dy 3] [--crop W H]
  stitch_tiles.py OUT.png --newest 2 --glob "C:/path/to/screenshots/*.png" [...]

The right tile's position is found by trying every overlap up to --max-overlap pixels (and a small vertical
shift up to --max-dy) and keeping the one with the smallest mean pixel difference. A single tile is copied as is.
If the tiles are shifted vertically, the rows only one tile covers are cut off, so no edge is left blank.
--crop W H cuts the result to at most W x H (for example the HMI's area without the browser margin).
Prints the seam found and the output size.
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image


def best_seam(left, right, max_overlap, max_dy, fixed_overlap=None):
    a = np.asarray(left, dtype=np.int16)
    b = np.asarray(right, dtype=np.int16)
    h = min(a.shape[0], b.shape[0]) - 2 * max_dy
    if h <= 0:
        raise SystemExit("tiles are too short for the vertical search; lower --max-dy")
    top = min(max_overlap, left.width, right.width)
    overlaps = [fixed_overlap] if fixed_overlap else range(top, 1, -1)
    scores = []
    for overlap in overlaps:
        if overlap < 2 or overlap > min(left.width, right.width):
            raise SystemExit(f"overlap {overlap} does not fit the tiles")
        dx = left.width - overlap
        for dy in range(-max_dy, max_dy + 1):
            ya, yb = max_dy + max(0, dy), max_dy + max(0, -dy)
            diff = np.abs(a[ya:ya + h, dx:, :] - b[yb:yb + h, :overlap, :]).mean()  # non-empty: overlap >= 2, h > 0
            scores.append((float(diff), overlap, dx, dy))
    if not scores:
        raise SystemExit("no overlap to search; are the tiles at least 2 px wide?")
    best = min(s[0] for s in scores)
    # Ties: on screen areas with only horizontal features, several overlaps match equally well. Take the largest
    # and say so, because the true overlap may be another one.
    ties = [s for s in scores if s[0] <= best + 0.05]
    pick = max(ties, key=lambda s: s[1])
    tied_overlaps = sorted({s[1] for s in ties})
    if len(tied_overlaps) > 1:
        print(f"warning: overlaps {tied_overlaps[0]}..{tied_overlaps[-1]} px match equally; using {pick[1]}. "
              "Pass --overlap N if you know the capture regions' overlap.")
    return pick[0], pick[2], pick[3]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out")
    p.add_argument("tiles", nargs="*")
    p.add_argument("--newest", type=int, help="use the N newest files matching --glob (oldest first = left tile)")
    p.add_argument("--glob", help="file pattern for --newest")
    p.add_argument("--max-overlap", type=int, default=64)
    p.add_argument("--overlap", type=int, help="known overlap in px (skips the overlap search)")
    p.add_argument("--max-dy", type=int, default=3)
    p.add_argument("--crop", type=int, nargs=2, metavar=("W", "H"))
    a = p.parse_args()

    paths = a.tiles
    if a.newest:
        if not a.glob:
            p.error("--newest needs --glob")
        paths = sorted(glob.glob(a.glob), key=os.path.getmtime)[-a.newest:]
    if len(paths) not in (1, 2):
        p.error("give one or two tiles")
    tiles = [Image.open(x).convert("RGB") for x in paths]

    if len(tiles) == 1:
        img = tiles[0]
    else:
        left, right = tiles
        diff, dx, dy = best_seam(left, right, a.max_overlap, a.max_dy, a.overlap)
        top, bottom = max(0, dy), min(left.height, right.height + dy)
        img = Image.new("RGB", (dx + right.width, max(left.height, right.height + dy)))
        img.paste(right, (dx, dy))
        img.paste(left, (0, 0))
        img = img.crop((0, top, img.width, bottom))
        if top or bottom < max(left.height, right.height):
            print(f"note: kept rows {top}..{bottom} (vertical shift {dy:+d} px) so no edge is blank")
        print(f"seam x={dx} dy={dy} mean diff={diff:.2f}" + ("  (high: check the tiles overlap)" if diff > 8 else ""))
    if a.crop:
        img = img.crop((0, 0, min(img.width, a.crop[0]), min(img.height, a.crop[1])))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    img.save(a.out)
    print(a.out, img.size)


if __name__ == "__main__":
    sys.exit(main())
