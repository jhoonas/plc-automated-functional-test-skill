"""Collect the test report's data into report.json, and check it.

usage: build_report_data.py [--boxes boxes.json] [--img img] [--out report.json]

Run in the work folder. Reads:
  report_text.py   title, subtitle, meta, summary_head, summary_tail, intro, notes_title, notes_intro, notes,
                   branding (all but title optional)
  cases_*.py       each defines GROUPS = [{"title", "note", "cases": [dict(id, title, verdict, ...)]}]
Writes report.json for make_report.js and the status dots img/_dot_*.png (if missing). Prints the verdict counts,
the Fails, and every screenshot that has no image file, no entry in boxes.json, or no up-to-date boxed copy in
img/hl/. A verdict other than Pass, Fail, Not reproducible or Not run stops it before anything is written.
"""
import argparse
import glob
import importlib.util
import json
import os
import sys

from PIL import Image, ImageDraw

VERDICTS = ("Pass", "Fail", "Not reproducible", "Not run")
DOT_COLOURS = {"ok": "#3E9B4F", "bad": "#D0453A", "part": "#E3B505", "na": "#A0A6AD"}


def load(path):
    spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(path))[0], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--boxes", default="boxes.json")
    p.add_argument("--img", default="img")
    p.add_argument("--out", default="report.json")
    a = p.parse_args()

    text = load("report_text.py")
    groups = []
    for f in sorted(glob.glob("cases_*.py")):
        groups += list(getattr(load(f), "GROUPS", []))
    if not groups:
        raise SystemExit("no GROUPS found in cases_*.py")

    counts = {v: 0 for v in VERDICTS}
    fails, problems, bad, seen = [], [], [], set()
    out_groups = []
    for g in groups:
        cases = []
        for c in g["cases"]:
            if c.get("verdict") not in VERDICTS:
                bad.append(f"{c.get('id', '?')}: verdict {c.get('verdict')!r} is not one of {', '.join(VERDICTS)}")
                continue
            if c["id"] in seen:
                problems.append(f"{c['id']}: duplicate case id")
            seen.add(c["id"])
            counts[c["verdict"]] += 1
            if c["verdict"] == "Fail":
                line = c.get("failLine") or c.get("verdictNote") or ""
                if not line:
                    problems.append(f"{c['id']}: Fail without failLine or verdictNote")
                fails.append(f"**{c['id']} {c['title']}:** {line}")
            if c["verdict"] in ("Not reproducible", "Not run") and not (c.get("verdictNote") or c.get("observed")):
                problems.append(f"{c['id']}: {c['verdict']} without a reason")
            cases.append({k: c.get(k, d) for k, d in (
                ("id", ""), ("title", ""), ("verdict", ""), ("verdictNote", ""), ("produced", []),
                ("expected", []), ("observed", []), ("wayOut", None), ("table", None))}
                | {"shots": [{"img": i, "caption": cap} for i, cap in c.get("shots", [])]})
        out_groups.append({"title": g["title"], "note": g.get("note", []), "cases": cases})

    if bad:
        raise SystemExit("\n".join(bad) + "\nnothing written")

    total = sum(counts.values())
    summary = list(getattr(text, "summary_head", []))
    summary.append(f"**{total} cases: {counts['Pass']} Pass, {counts['Fail']} Fail, "
                   f"{counts['Not reproducible']} Not reproducible, {counts['Not run']} Not run.**")
    if fails:
        summary.append("The Fail:" if len(fails) == 1 else "The Fails, one line each:")
        summary += ["- " + f for f in fails]
    summary += list(getattr(text, "summary_tail", []))

    doc = {
        "title": text.title, "subtitle": getattr(text, "subtitle", ""), "meta": getattr(text, "meta", []),
        "summary": summary, "intro": getattr(text, "intro", []), "groups": out_groups,
        "checkedCaption": "Every case of the test plan and its result.",
        "notesTitle": getattr(text, "notes_title", "Notes"), "notesIntro": getattr(text, "notes_intro", []),
        "notes": getattr(text, "notes", []), "branding": getattr(text, "branding", {}),
    }
    json.dump(doc, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    os.makedirs(a.img, exist_ok=True)
    for key, colour in DOT_COLOURS.items():
        f = os.path.join(a.img, f"_dot_{key}.png")
        if not os.path.exists(f):
            im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            ImageDraw.Draw(im).ellipse((2, 2, 61, 61), fill=colour, outline="#333333", width=4)
            im.save(f)

    boxes = json.load(open(a.boxes, encoding="utf-8")) if os.path.exists(a.boxes) else {}
    for g in out_groups:
        for c in g["cases"]:
            for s in c["shots"]:
                if not os.path.exists(os.path.join(a.img, s["img"] + ".png")):
                    problems.append(f"{c['id']}: image {s['img']}.png missing")
                elif s["img"] not in boxes:
                    problems.append(f"{c['id']}: {s['img']} has no boxes (fine only if nothing needs pointing out)")
                else:
                    src = os.path.join(a.img, s["img"] + ".png")
                    hl = os.path.join(a.img, "hl", s["img"] + ".png")
                    if not os.path.exists(hl):
                        problems.append(f"{c['id']}: {s['img']} not boxed yet (run draw_boxes.py)")
                    elif os.path.getmtime(hl) < os.path.getmtime(src):
                        problems.append(f"{c['id']}: the boxed copy of {s['img']} is older than the image "
                                        "(run draw_boxes.py again)")

    print("counts:", counts)
    for f in fails:
        print("FAIL", f.replace("**", ""))
    for pr in problems:
        print("check:", pr)
    print("wrote", a.out)


if __name__ == "__main__":
    sys.exit(main())
