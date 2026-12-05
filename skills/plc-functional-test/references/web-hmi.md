# Driving a web HMI

Most modern HMIs can run in a browser (WinCC Unified WebRH, and HTML5 runtimes from other vendors). With a browser-automation tool (for example Claude in Chrome) you can click, type and take screenshots like an operator does. These notes apply to any web HMI. The last section lists what was seen on one WinCC Unified runtime.

## Coordinates
- HMI screens usually have a fixed design size (for example 1280 x 800). The browser scales them to the window. Screenshot coordinates therefore change with the window size, and can change during a session (for example when the browser shows or hides a bar).
- Check the screenshot size before every batch of clicks. When it changes, scale your known coordinates by the ratio of the HMI's width on screen.
- Many HMIs draw on a canvas. The page DOM then has no texts or buttons to query, so read everything from screenshots.
- Move the mouse away (hover a blank spot) before taking evidence screenshots. Otherwise hover effects and the cursor end up in the image.

## Full-resolution screenshots
A normal screenshot is scaled down. Small text, like the alarm line, becomes unreadable.
- Use the tool's zoom or region capture to take the HMI as two overlapping tiles at native resolution: the left half, and the right half overlapping the left by a few pixels.
- Join them with `scripts/stitch_tiles.py`, which finds the seam by matching the overlap.
- Use the same two regions every time, so the images line up and the highlight boxes can be reused.
- For a single small area (the alarm line, a field), one zoom capture is enough.
- Save every evidence image to disk, so the report scripts can use it. With Claude in Chrome, the zoom action has a save-to-disk option that returns the saved file's path; copy or stitch that file into the work folder's `img/`. With other tools, save screenshots to one folder and use `stitch_tiles.py img/NAME.png --newest 2 --glob "<folder>/*.png"`.

## Popups and dialogs
- **Timeouts.** Confirmation and input popups may close by themselves after a timeout. Often this is a PLC timer of some tens of seconds. Do the popup input and the final button in one batch of actions. Take a screenshot before clicking a button if you are unsure the popup is still open.
- **Clicks that land underneath.** A click aimed at a popup that has already closed hits whatever is underneath. That can be a start button.
- **Licence or trial notices.** Runtimes without a licence show a notice every few minutes, and it swallows clicks. Close it whenever it shows, then redo the click.
- **Typing into fields.** Click the field, press End, press Backspace enough times, type, then press Enter or Tab. Some fields only take the value on Tab, others on Enter. If a field shows the old value after confirming, the input was refused (a limit) or was not taken (focus). Retry once to tell which.

## Watching steps and alarms
- **Step indicator.** Steps that last under a second are missed by single screenshots. Send the trigger click and a burst of small captures of the step bar in the same batch: a strip region at reduced scale is cheap.
- **Alarm line versus alarm list versus history.** The header alarm line shows the newest alarm; the alarm list, the active ones; the history, raised and cleared ones with time stamps. When Retry or Acknowledge clears an alarm quickly, the history is your evidence.
- **Time stamps** in alarm views are usually PLC time. Compare them once with the PC clock and note the offset.

## Timed operator actions
For a case that needs a click within a few seconds of an event:
1. Start `scripts/wait_for_log.py` on the event's log source. It prints T0 as an epoch in milliseconds, and returns a chosen number of seconds later.
2. Send a batch of browser actions that starts with an in-page wait until T0 + the target delay, then performs the click (and closes any notice first). For example, as a JavaScript step: `await new Promise(r => setTimeout(r, T0 + 35000 - Date.now()))` for a click 35 s after T0.
3. Click positions that are blank in every state the screen can be in make repeated clicks safe.

## WinCC Unified WebRH (observed on one runtime)
- The runtime without a licence showed "Error retrieving the license in WinCC Unified Runtime" every few minutes, centred on the page.
- The alarm control's toolbar had a history view. It listed raised and cleared rows with PLC time stamps, which was useful as evidence after Retry or Acknowledge.
- Screens are canvas-rendered: `document.body.innerText` held no step or alarm texts.
- Process overview screens opened device faceplates on click. Some areas needed one tap to select and a second to open.
- The browser window size changed the screenshot frame mid-session. Re-measure after any change.
