# Evidence and report

## Work folder
```
<work>/
  ledger.md            every setting changed: what, before, after, time, restored?
  results.md           raw log per case, written while testing
  img/                 full-resolution images (stitched tiles, crops)
  img/hl/              the same images with highlight boxes (draw_boxes.py)
  boxes.json           highlight boxes per image
  report_text.py       title, meta, summary, intro, notes
  cases_<group>.py     one or more files, each defining GROUPS = [ {...}, ... ]
  report.json          written by build_report_data.py
```

## Highlight boxes
- Box what the case is about: the alarm row, the step bar, the field or button used, the value that proves the result.
- In `boxes.json`, map image name to a list of `[x0, y0, x1, y1]` in image pixels. Measure each box on the image itself, not on a scaled screenshot. If all your images share one layout (same tiles, same HMI size), name the common boxes once and reuse them (`"@ALARM": [...]` in `boxes.json`, then use `"@ALARM"` in an image's list).
- Run `draw_boxes.py`, then `contact_sheet.py` on the boxed images, and look at the sheet before using the images. A box that misses its target misleads more than no box.

## Case data
Each case in `cases_<group>.py`:

```python
GROUPS = [{
    "title": "C. Start checks",
    "note": ["Optional paragraph shown under the group title."],
    "cases": [
        dict(id="C1", title="Inlet valve not open at start", verdict="Pass",      # Pass | Fail | Not reproducible | Not run
             verdictNote="",                    # short reason, shown next to the verdict (optional)
             failLine="",                       # one line for the summary, for Fails
             produced=["What was done, with times."],
             expected=["What the source says should happen."],
             observed=["What was seen: exact texts, times."],
             wayOut=["How the operator gets out of it."],   # optional
             shots=[("C1_alarm", "Caption for img/C1_alarm.png.")]),
    ]}]
```

`report_text.py` defines:
- `title`, `subtitle`;
- `meta` (list of lines: dates, program version or export name, test rig);
- `summary_head` and `summary_tail` (lists of paragraphs);
- `intro` (how to read the report; lines starting with "- " become bullets);
- `notes_intro` and `notes`: a list of `{"title": ..., "text": [...]}` for behaviour worth attention that is not a Fail;
- `branding` (optional): `{"org": "...", "footer": "...", "logo": "path/to/logo.png", "accent": "1F3A5F", "font": "Arial", "page": "A4"}`.
- `notes_title` (optional, default "Notes").

A title that ends in a date ("... 2026-01-15") gets the date on its own line. A case may also carry a small table: `table={"caption": "...", "cols": [2000, 7026], "head": ["Field", "Value"], "rows": [["a", "b"]]}`. Column widths are in twips and should add up to the text width (9026 on A4, 9360 on letter).

In any text, `**bold**` is rendered bold.

## Build
```
python <skill>/scripts/draw_boxes.py
python <skill>/scripts/build_report_data.py
node   <skill>/scripts/make_report.js "My test report.docx" --pdf
```
`build_report_data.py` prints:
- the verdict counts;
- the Fails;
- any shot without an image or a box.

Fix those before building. `--pdf` also writes `My test report.pdf`; a name ending in `.pdf` writes only the PDF. If a file is open in Word or a PDF viewer, write to a new name. Both scripts take `--img` (default `img`); build_report_data.py takes `--out` and make_report.js `--data` (default `report.json`) if you keep the data elsewhere.

## Rules that keep a report trustworthy
- **Point in time.** Describe the state that was tested, and nothing else.
  - No "now works", no "was fixed", no earlier rounds.
  - When cases are retested on a newer program, replace their observations and screenshots. State in `meta` which cases come from which date and program state.
  - Remove screenshots that show an older state.
- **Exact texts.** Quote alarm and step texts exactly as shown, including odd spacing. Spacing errors are findings.
- **Times.** Give the clock for each time ("HMI clock", "PLC 10:42:07"), and the offset between them.
- **Verdict honesty.** Not reproducible and Not run each need a reason. A rig failure (a late click, a simulator quirk) is redone or explained; it is not a Fail of the program.
- **Check the output.** Look at a few pages of the PDF: the title, the summary, a case with screenshots, the notes.
