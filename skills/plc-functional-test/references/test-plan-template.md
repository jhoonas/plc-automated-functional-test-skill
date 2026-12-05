# Test plan template

A plan is a table of cases grouped into phases, run in order. The phases below suit a typical step-chain sequence: start conditions, a series of steps with checks and timeouts, a main "running" step, an end and unload/shutdown path, and operator buttons. Drop what your program does not have, and add what it has that is not here.

Write the plan in your own file (Markdown is fine). Fill **Expected** from the source code and text lists, not from this template.

## Columns

| ID | Case | How produced | Expected | Evidence |
|---|---|---|---|---|
| B1 | Normal run, type X | Start from the idle step with defaults, let it run to the end | Steps in order, no alarm, ends at the idle step | Step bar at each step, end screen |

- **ID**: phase letter + number, stable across retests.
- **How produced**: exact steps, values and timing. Someone else must be able to repeat it.
- **Expected**: the text the operator should see, the step it should happen in, and the time (for example "after 5 s", "at the 5 min watchdog").
- **Evidence**: what to capture.

## Phases

### A. Screens and limits (no run)
- Every settings screen the sequence reads: each field present, with its unit and label.
- Input limits: type a value just below and just above each limit, and confirm with Enter. Fields whose value can never work (for example a target the process can never reach) should refuse it.
- Status indicators: correct colour and text for each state of each connection.
- Popups that start runs: each refuses missing or invalid input *before* anything moves.

### B. Normal runs
- Each run type end to end, with default settings.
- Each option or mode switch that changes the path through the steps.
- Settings that change behaviour (offsets, timed versus target-based end).
- The end screens: last values shown, last duration shown.

### C. Start checks
For every condition checked before or at the start of a run:
- Make the condition false. Expect the step it is checked in, and the alarm with its own reason text.
- Fix the cause. Expect the way out the code allows (Retry, Acknowledge, automatic continuation).
- Check the reason is not stale. If two conditions are false, the first one in code order is reported. After fixing it, the next one should appear, not the old one.

### D. In-step checks and command failures
For each reason the code can raise in a step (map reasons to steps by searching the code):
- Produce it in each step where it can occur.
- Check the alarm text and step, the time from cause to alarm, and what Retry does: does it repeat the command, go back to an earlier step, or clear the alarm?
- Check a failure that changes while the alarm is shown: does Retry give the new reason?

### E. Step watchdogs and timeouts
- For each step with a watchdog: hold the step (block its condition) and wait for the timeout.
- Check the alarm text, that the time matches the code, the state after (paused, manual, aborted), and the step the resume question offers.

### F. Supervision during the main step
- Signals the main step depends on: invalid, frozen, out of range, lost.
- Warnings that must not stop the run.
- The maximum duration, and its alarm.
- A combination: a warning shown while an alarm comes.

### G. Communication loss
For each external system the sequence talks to, in each step that waits on it:
- A short loss, under the timeout: no alarm, and the step carries on afterwards.
- A long loss: the alarm with its own reason within the expected time, a held command, and recovery when the system returns.
- A loss during the main step: what happens to the run.

### H. Operator buttons and dialogs
For each button on each step page (for example Stop, Cancel, Abort, Retry, Acknowledge, Resume):
- the question shown, if any, and what each button in that question does;
- the step the sequence goes to, and what is left running;
- buttons pressed in odd states: during an alarm, during a pause, twice.

### I. Texts and display
- Step names on every screen that shows them (step bar, pause page, resume question): numbering, spacing, no internal names.
- Alarm and warning texts: wording, spacing, no internal tag names, cut texts (measure them with `scripts/text_width.py`).
- Values on step pages match the source system's own values.

### J. Controller STOP/RUN and power loss (needs someone at the simulator)
- STOP then RUN in a waiting step and in the main step: where does the sequence resume, and are any commands left high?
- Restart of the HMI runtime while a run is in progress.

## Tips
- **Order matters.** Run phase A first: a wrong limit or a wrong setting there spoils later phases.
- **Group cases that share one run.** For example: start a run, then cause a short loss and a long loss in turn. This saves the setup time.
- **Note the exact way out of each fault.** Operators need it more than the alarm text.
