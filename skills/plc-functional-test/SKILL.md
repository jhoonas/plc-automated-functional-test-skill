---
name: plc-functional-test
description: Functional-test PLC sequence software (step chains, alarms and their reasons, step watchdogs, operator dialogs, HMI texts and limits) on a PLC simulator or an isolated test rig, and write it up as an evidence-based test report, with fixes for the failures and a retest. Use this whenever someone wants PLC or HMI behaviour tested or verified end to end. Typical requests are "functional test the sequence", "run the test plan on PLCSIM", "check every alarm reason", "test what the operator sees when X fails", "retest the failed cases after my download", and "write fixes for the failed tests". It also covers FAT/SAT-style runs against a simulator, even when the words "functional test" are not used. Works with web HMIs driven by browser automation (for example WinCC Unified WebRH), OPC UA or simulator APIs, and exported PLC/HMI projects (TIA Portal exports, PLCopen XML, structured text).
---

# PLC functional test

A method for testing PLC sequence software the way an operator meets it.
- Provoke each condition the code handles: a start check failing, a command failing, a timeout, lost communication, an operator button.
- Observe what the HMI and the alarm system show.
- Compare that with what the source code says should happen.
- Write it up so the person who owns the program can act on it.

The scripts in `scripts/` handle the mechanical parts:
- native-resolution screenshots;
- highlight boxes;
- the report (Word, PDF or both);
- alarm-text width checks;
- actions timed from a log.

## Safety gate: read this before the first action that changes anything

- **Only test a simulator or an isolated test rig.** Before the first write, confirm with the user that the target cannot move real equipment. A write is any click that changes state, a forced value, a stopped service or a download. A functional test deliberately provokes faults, aborts and forced values, which is dangerous on a live plant. If you cannot tell what the target is, stop and ask.
- **Do not change the PLC or HMI program yourself.** Report what you find and propose fixes. The program belongs to the user, and an edit made during the test hides the very behaviour you were asked to test.
- **Keep a change ledger.** Record every setting you change: what, the value before, the value after, and the time. Restore everything at the end and check it on screen. Simulators are shared and long-lived, and a forgotten setting changes the next person's result.

## Workflow

### 1. Find the interfaces
Before planning, learn how you can observe and influence the system:
- **Observe:**
  - HMI screens, via browser automation for web HMIs (see `references/web-hmi.md`), or screenshots the user provides;
  - the alarm view and its history;
  - OPC UA nodes;
  - logs of the systems the PLC talks to;
  - the simulator's own tools.
- **Cause faults:**
  - debug or force interfaces of a connected application;
  - device faceplates on the HMI (manual mode, manual setpoint);
  - stopping a service the PLC depends on;
  - simulator settings;
  - fields set out of range.
- **What needs a person:** some actions need the user at the simulator, such as PLC STOP/RUN, power cycles or anything behind a login you must not use. Mark those cases "Not run" unless the user is there to do them.

### 2. Take expected behaviour from the source
Read the project export before writing a single expected result. Plans, memory and old reports drift from the code. The program has to be exported to files first: a project file (`.ap18`, `.zap18` and the like) cannot be read directly. Ask the user for the export folder. For Siemens TIA Portal V18, [TiaPortalExport](https://github.com/jhoonas/TiaPortalExport) writes the blocks as SimaticML XML (plus SCL source), the text lists, alarm texts and project texts as CSV, the WinCC Unified screens with `--hmi`, and Markdown documentation with `--markdown`; its `index.csv` lists every block with its language. For other systems use PLCopen XML, structured text sources, and the HMI's text lists and screen definitions. Search the export with ordinary file tools. Markdown documentation may show FBD and LAD networks as SCL-like text, so take a network's language from the XML (`<ProgrammingLanguage>`) before proposing a change in it. Note:
- the steps and their names, and each step's watchdog or timeout;
- the text lists for alarms, warnings and step names, exactly as written (spaces and punctuation included);
- which alarm reason can be raised in which step. Search the code for every assignment of the reason variable and record the step around it;
- what each operator button and dialog button writes. One button often writes several commands at once;
- the limits on HMI input fields;
- each network or routine's language (graphic FBD/LAD or text). This matters later for writing fixes.

### 3. Write the test plan
Start from `references/test-plan-template.md`. Write one case per behaviour, and group cases that can share one machine run. Each case has:
- how it is produced (exact steps, values, timing);
- the expected result, taken from the source;
- the evidence to capture.

### 4. Prepare
- Take screenshots of the settings as found, and start the ledger.
- Keep a raw results log as you go: one section per case, with the clock time of every action, the exact texts seen and the image names. Write the report from this log at the end, not from memory.
- Note the clocks. Alarm time stamps usually come from the PLC clock, which can drift minutes away from the PC clock. Time each case with one clock and record the offset.

### 5. Run each case
- Produce the condition exactly as planned. Acknowledge old alarms first: **a latched alarm does not show a new reason**, and warning queues often show one message at a time.
- Capture the evidence:
  - the alarm line and alarm list (or history);
  - the step indicator and the step page;
  - the field or button used;
  - text logs of the systems involved, quoted as text.
- Use full-resolution screenshots with highlight boxes on what the case is about (`references/evidence-and-report.md`).
- Restore what the case changed, and note the restore in the ledger.

### 6. Give each case a verdict
- **Pass**: matches the expected result.
- **Fail**: say exactly what differed.
- **Not reproducible**: the rig cannot create the cause. Say what was tried and why it cannot work. For example, a simulated device that ignores the value you need to change.
- **Not run**: give the reason.

A failure of the test rig is not a failure of the PLC: a click that came too late, a simulator quirk, a popup that swallowed a click. Redo the case with a better method (see Traps, timed actions), or call it Not reproducible and explain.

### 7. Report
- Restore everything and check it against the ledger.
- Build the report with the scripts (`references/evidence-and-report.md`).
- The report describes the state that was tested. It contains no history, no "now works" and no earlier rounds. When a case is retested after a change, replace its text and screenshots, and say in the report's header which cases come from which date and program state.

### 8. Fixes and retest
For each Fail, write the fix as an edit the program owner can paste (`references/writing-fixes.md`). After they download it, rerun only the failed cases with the same method and update the report.

## Traps

- **Popups time out.** HMI confirmation popups often close by themselves after some seconds; an operation-request timer is common. A click sent after that lands on the page underneath and may start something else. Do all popup input and the final button press in one quick batch of actions.
- **One button, several commands.** A confirmation button may write, for example, a stop and a confirm together. In the state the stop leads to, the confirm may start the next action. Check every command a button writes, and what each one does in the state the sequence lands in.
- **Inject faults during the step, not before the run.** Sequences often put devices back into automatic when a run starts, which silently removes a fault set beforehand.
- **Simulators are simplified.** For example: a flow controller that ignores its manual setpoint, a valve with no travel time, a sensor that never drifts. If the simulator cannot create a cause, the case is Not reproducible. Do not force it some other way that tests something else.
- **Short steps are easy to miss.** Steps that last under a second rarely appear in screenshots. Send the trigger and a burst of snapshots in the same batch of actions, or read the step from a log or OPC UA instead.
- **Timed actions.** When a case needs an operator action within N seconds of an event (for example a Retry before a watchdog runs out), do not react to what you see on screen. Time the action from a log event with `scripts/wait_for_log.py`, plus a wait inside the browser for the last seconds.
- **Supervisors restart what you stop.** To simulate communication loss, stopping a service may not be enough if a launcher or watchdog restarts it. Stop the supervisor too, and note how long the outage really was.
- **Cut texts.** Alarm views cut long texts at the column edge. Check with `scripts/text_width.py` instead of guessing.
- **Look at your own evidence.** After drawing highlight boxes, look at the boxed images (`scripts/contact_sheet.py`) before they go in a report. A box measured on one window size lands in the wrong place on another.

## Scripts

All scripts are plain Python 3 (Pillow, NumPy) or Node.js. Run them from the test's work folder. Each prints its own usage with `-h`.

| Script | What it does |
|---|---|
| `stitch_tiles.py` | Joins two overlapping screenshot tiles into one full-resolution image, finding the seam automatically. |
| `draw_boxes.py` | Draws highlight boxes from `boxes.json` onto images (img/ to img/hl/). |
| `contact_sheet.py` | Puts several images on one sheet so you can check the boxes. |
| `build_report_data.py` | Collects `report_text.py` and `cases_*.py` into `report.json`, counts verdicts, and lists missing images or boxes. |
| `make_report.js` | Builds the report from `report.json` and the images: `report.docx`, `report.pdf` (PDF only), or `report.docx --pdf` (both). Needs the `docx` package: if it is missing, run `npm install docx@9` in the work folder. The PDF is made by Word on Windows, else by LibreOffice. |
| `text_width.py` | Measures text widths in screenshots, fits the HMI font, and checks a list of texts against a width limit. |
| `wait_for_log.py` | Waits for a new log line matching a regex (file or HTTP), then waits N s and runs a command. |

`examples/tank-fill/` is a small invented example that runs the whole report pipeline without any PLC.
