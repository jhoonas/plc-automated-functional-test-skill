# Report text for the invented tank-fill example. Replace everything here for a real test.
title = "Tank 1 fill sequence functional test 2026-01-15"
subtitle = "Demo plant simulator: fill sequence, HMI and alarms"
meta = [
    "Date: 2026-01-15, 09:30 to 11:10 (HMI clock)",
    "PLC and HMI: project export demo_plant_v1.4",
    "Test rig: PLC simulator with the web HMI in a browser",
]
summary_head = [
    "The fill sequence of Tank 1 was run through the start checks, the step watchdogs, the supervision of the level transmitter and the controller STOP/RUN case.",
    "Nothing was changed in the PLC or the HMI. Every simulator setting changed for a case was set back and checked at the end.",
]
summary_tail = []
intro = [
    "Screenshots are the HMI at full resolution. Boxes mark what each screenshot is about.",
    "Times are the HMI clock unless marked PLC.",
]
notes_intro = ["Current behaviour worth attention."]
notes = [
    {"title": "Alarm line length", "text": ["The longest alarm texts end close to the right edge of the alarm line; see the text width check."]},
]
branding = {"org": "", "footer": "Example report", "logo": None, "accent": "2F4F6F", "page": "A4"}
