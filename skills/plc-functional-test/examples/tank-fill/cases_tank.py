# Cases of the invented tank-fill example. Each cases_*.py file defines GROUPS.
GROUPS = [
    {"title": "B. Normal runs", "note": [], "cases": [
        dict(id="B1", title="Normal fill to target", verdict="Pass",
             produced=["09:31 Start fill with target 80 %; simulated inflow 10 %/min."],
             expected=["Steps 1.0, 2.0, 3.0, 4.0 in order; stop at 80 %; no alarm."],
             observed=["Steps in order; 3.0 Filling showed the level rising; the sequence ended at 80.1 % at 09:37:40. No alarm."],
             shots=[("B1_running", "Step 3.0 Filling during the run: level and target.")]),
    ]},
    {"title": "C. Start checks", "note": [], "cases": [
        dict(id="C1", title="Inlet valve not open", verdict="Pass",
             produced=["09:45 Inlet valve XV-101 set to stay closed in the simulator; Start fill."],
             expected=["Alarm \"XV-101 inlet valve not open\" at step 2.0 after the 5 s valve timeout; Retry repeats the open command."],
             observed=["\"TANK 1 | XV-101 inlet valve not open | step 2.0 Open inlet valve\" 5 s after the open command (PLC 09:44:12).",
                       "After the valve fault was removed, Retry opened the valve and the run went on."],
             wayOut=["Remove the cause, Retry."],
             shots=[("C1_alarm", "Alarm at step 2.0 with Retry and Stop.")]),
    ]},
    {"title": "E. Step watchdogs", "note": [], "cases": [
        dict(id="E1", title="Filling watchdog", verdict="Fail", verdictNote="the alarm text says 3 min, the watchdog is 5 min",
             failLine="The filling watchdog fires after 5 min as coded, but its text says \"3 min\".",
             produced=["10:05 Simulated inflow 0; Start fill; left at 3.0 Filling."],
             expected=["Watchdog after 5 min (code), text \"filling took longer than 5 min\"."],
             observed=["\"TANK 1 | filling took longer than 3 min | step 3.0 Filling\" at 10:10:02, 5 min after entering 3.0; the sequence paused."],
             wayOut=["Restore the inflow, Acknowledge, Resume: the sequence goes on to 4.0 Drain."],
             shots=[("E1_watchdog", "Watchdog alarm and the pause page.")]),
    ]},
    {"title": "G. Communication and signal loss", "note": [], "cases": [
        dict(id="G1", title="Level transmitter lost during filling", verdict="Not reproducible",
             verdictNote="the simulator has no fault input for the level transmitter",
             produced=["Looked for a wire-break or bad-quality input on the simulated transmitter; none exists."],
             expected=["Alarm \"Level signal lost\" within 2 s; inlet valve closes."],
             observed=["Not produced: the simulated transmitter always reports a good value."]),
    ]},
    {"title": "J. Controller STOP/RUN", "note": ["Needs someone at the simulator."], "cases": [
        dict(id="J1", title="STOP then RUN during filling", verdict="Not run", verdictNote="nobody at the simulator during the test",
             expected=["Run pauses; Resume goes on to 4.0 Drain; no command left high."], observed=[]),
    ]},
]
