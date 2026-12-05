# PLC functional test: a skill for Claude

A [Claude skill](https://docs.claude.com/en/docs/claude-code/skills) that lets Claude functional-test PLC sequence software on a simulator or an isolated test rig. Claude does it the way an operator meets the program:
- provoke each condition the code handles: a failing start check, a failing command, a step timeout, lost communication, an operator button;
- watch what the HMI and the alarm system show, and compare it with what the source code says should happen;
- write it all up in a Word or PDF report with highlighted full-resolution screenshots;
- for each failure, write a fix you can paste, then retest after your download.

The skill is a method plus a few scripts. It is not tied to one PLC vendor. It works best when Claude can see the HMI: a web HMI driven with browser automation such as Claude in Chrome, OPC UA, or screenshots you provide. It also needs the project's source as an export, because the expected results come from the code, not from guesses.

## What is inside

```
.claude-plugin/                    plugin and marketplace manifests, so Claude Code can install it
skills/plc-functional-test/
  SKILL.md                         the method: safety gate, workflow, verdicts, traps
  references/
    test-plan-template.md          phases and case types for a step-chain sequence
    web-hmi.md                     driving a browser HMI: coordinates, tiles, popups, timed clicks
    evidence-and-report.md         work folder, case data format, report rules
    writing-fixes.md               fixes the program owner can paste, and the runbook
  scripts/
    stitch_tiles.py                full-resolution screenshot from two overlapping tiles
    draw_boxes.py                  highlight boxes from boxes.json
    contact_sheet.py               check the boxed images at a glance
    build_report_data.py           collect cases into report.json, count verdicts, find gaps
    make_report.js                 the Word and/or PDF report (needs the docx npm package)
    text_width.py                  measure, fit and check HMI text widths (cut alarm texts)
    wait_for_log.py                time an action from a log event (file or HTTP)
  examples/tank-fill/              an invented sequence that runs the report pipeline without a PLC
```

## Install

In Claude Code (2.1.275 or later):

```
/plugin install plc-functional-test --marketplace jhoonas/plc-automated-functional-test-skill
```

On older versions, add the marketplace first:

```
/plugin marketplace add jhoonas/plc-automated-functional-test-skill
/plugin install plc-functional-test@jhoonas
```

Or copy `skills/plc-functional-test` by hand into `~/.claude/skills/` (all projects) or `<project>/.claude/skills/` (one project).

The Word report needs the `docx` npm package. Install it once in the folder you test from: `npm install docx@9`. Claude does this itself when it is missing.

Requirements:
- Python 3.9+ with Pillow and NumPy (`pip install pillow numpy`);
- Node.js 18+;
- Microsoft Word (Windows) or LibreOffice, to make the PDF and to look at the report;
- a browser-automation tool for web HMIs, for example Claude in Chrome.

Then ask Claude something like *"Functional test the fill sequence on the simulator: the export is in C:\\exports\\line1, the HMI is at https://my-sim/WebRH"*.

## Export the program first

Claude reads the program as files, not the PLC project itself, because the expected results come from the code. Export the PLC program (and the HMI, for its alarm texts and screens) to a folder before you start, and give Claude that folder.

For Siemens TIA Portal V18, [TiaPortalExport](https://github.com/jhoonas/TiaPortalExport) does this in one step: blocks as XML and SCL source, tag tables, text lists, alarm and project texts as CSV, WinCC Unified screens, and Markdown or HTML documentation that shows FBD and LAD networks as SCL-like text. It only reads the project and never goes online. For other systems, use the vendor's export: PLCopen XML, structured text sources, and the HMI's text lists.

## Try the example

```
cd skills/plc-functional-test/examples/tank-fill
npm install docx@9
python make_example_images.py
python ../../scripts/draw_boxes.py
python ../../scripts/build_report_data.py
node ../../scripts/make_report.js "Tank 1 functional test (example).docx" --pdf
```

## What it has been used on

The method and scripts come from functional tests of one sequence:
- a Siemens S7-1500 program running in PLCSIM Advanced;
- a WinCC Unified HMI used through its web runtime (WebRH) in Chrome;
- an external application connected over OPC UA;
- driven by Claude Code with Claude in Chrome.

Other PLCs, HMIs and simulators have not been tried. The method is meant to carry over, but expect to adapt the HMI notes. Reports of what worked elsewhere are welcome.

## Safety

This skill provokes faults, forces values and presses stop, abort and retry buttons on purpose. **Use it only on a simulator or an isolated test rig that cannot move real equipment.** The skill tells Claude to confirm this with you before the first action that changes anything, and never to change the PLC or HMI program itself. You stay responsible for where you point it.

## Licence

MIT, see [LICENSE](LICENSE). No warranty: see the licence text.
