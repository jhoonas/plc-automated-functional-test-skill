# Writing fixes for failed cases

The program owner applies the fixes, not you. Write each fix so it can be pasted, checked and tested without guessing.

## For each fix
1. **Say what is wrong, and why**, in operator terms first, then in code terms: the step, network, script or text list.
2. **Show the current code** that changes, copied from the project export. Check it occurs **exactly once** in the export (count the matches). If it occurs twice, the owner cannot tell where to paste.
3. **Show the new code** as a complete replacement block.
4. **Say how to retest it**: the case ID and the expected result.

## Rules that save a second round
- **Match the network language.** If the change is in a graphic network (FBD or LAD), draw it as a diagram the owner can rebuild in the editor: the existing boxes in grey and the new ones highlighted, with operands on the pins. An inline SVG in an HTML or Markdown runbook works well; an ASCII sketch is enough in a chat. Put the text equivalent in a collapsed section. Check the language in the project export: Markdown or text exports often show graphic networks as text.
- **Comments describe the code**, not the history: no "changed on", no ticket numbers, no "was".
- **Guard every division.** The divisor is either a constant that cannot be zero, or it is checked first with a defined fallback.
- **Follow every command a button writes.** If a dialog button writes a stop and a confirm together, a fix that sends the stop to a state where the confirm means "start" will restart the action you meant to cancel. Trace each command through the state the sequence lands in.
- **Prefer the smallest fix that makes the case pass.** A bigger "improvement" bundled into a fix is what fails the retest.
- **Two layers for operator input.** The HMI refuses invalid input before anything moves (limits, popup checks). The PLC still checks it, because values can also arrive from elsewhere: a database re-initialisation, another client.
- **Texts.** Change text lists in every list that shows the same thing (step bar, pause page, alarm text). Check new alarm texts fit the alarm line with `scripts/text_width.py`.

## A runbook for the owner
Collect the fixes in one document the owner works through, with tick boxes:
- **Findings**: a table of case, what was found, fix, where, and status.
- **Prepare**: archive the project, and confirm the target is the simulator.
- **PLC edits and download**: one step per edit, with the current code, the new code, and notes.
- **HMI edits and download.**
- **Tests on the simulator**: the cases to retest.
- **Production target**: the same edits there, after the simulator tests pass.

After the retest, update each finding's status and correct any fix that failed. Say so plainly in the runbook, so the owner can undo a wrong first version.
