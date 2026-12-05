"""Wait for a new log line that matches a regex, then wait a set time and optionally run a command.

usage:
  wait_for_log.py REGEX --file PATH            [--after S] [--then "command"] [--timeout S]
  wait_for_log.py REGEX --url URL [--json-path a.b] [--text-key text] [--after S] [--then "command"] [--timeout S]

Only lines that appear after the start count. Lines already in the file or response are ignored, so an old match
does not fire. When the line appears, it prints "T0 <epoch_ms> <line>", sleeps until T0 + --after seconds,
runs --then (if given) and prints "done <time>".

Use it to time an operator action from an event. Example: release a forced value 30 s after a command was
first sent, then click Retry in the browser at T0 + 35 s, inside an in-page wait. See references/web-hmi.md.

--url fetches the URL every 0.2 s. A JSON response is read at --json-path (dots separate keys) and must be a
list; its items are strings or objects whose --text-key holds the line (and --id-key, if given, a unique id or
time stamp). Any other response is split into lines. New items are found by id, or by where the previous
response overlaps the new one, so a log that keeps only its last N lines works too.
HTTPS certificates are verified unless --insecure is given (for a local test service with a self-signed
certificate).
"""
import argparse
import http.client
import json
import re
import ssl
import subprocess
import sys
import time
import urllib.request


def items_from_url(url, json_path, text_key, id_key, insecure):
    """Returns a list of (id, text). id is the item's id_key value when there is one, else None."""
    ctx = ssl._create_unverified_context() if insecure else None
    with urllib.request.urlopen(url, timeout=5, context=ctx) as r:
        body = r.read().decode("utf-8", "replace")
    try:
        data = json.loads(body)
    except ValueError:
        return [(None, line) for line in body.splitlines()]
    try:
        for key in [k for k in (json_path or "").split(".") if k]:
            data = data[int(key)] if isinstance(data, list) else data[key]
    except (KeyError, IndexError, TypeError, ValueError):
        raise SystemExit(f"--json-path {json_path!r} is not in the response")
    if not isinstance(data, list):
        raise SystemExit("--json-path does not point to a list")
    out = []
    for x in data:
        if isinstance(x, dict):
            out.append((x.get(id_key) if id_key else None, str(x.get(text_key, x))))
        else:
            out.append((None, str(x)))
    return out


def fresh_items(prev, cur):
    """Items in cur that were not in prev. Uses ids when every item has one; otherwise finds where the end of
    prev overlaps the start of cur, which also works for a ring buffer that drops its oldest lines."""
    if prev and cur and all(i is not None for i, _ in prev + cur):
        seen = {i for i, _ in prev}
        return [it for it in cur if it[0] not in seen]
    for k in range(min(len(prev), len(cur)), 0, -1):
        if prev[-k:] == cur[:k]:
            return cur[k:]
    return cur


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("regex")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--file")
    src.add_argument("--url")
    p.add_argument("--json-path", default="")
    p.add_argument("--text-key", default="text")
    p.add_argument("--id-key", default="", help="key holding a unique id or time stamp per item (optional)")
    p.add_argument("--insecure", action="store_true")
    p.add_argument("--after", type=float, default=0.0, help="seconds to wait after the match")
    p.add_argument("--then", help="shell command to run after the wait")
    p.add_argument("--timeout", type=float, default=1800.0, help="give up after this many seconds")
    a = p.parse_args()
    pat = re.compile(a.regex)
    end = time.time() + a.timeout

    if a.file:
        f = open(a.file, encoding="utf-8", errors="replace")
        f.seek(0, 2)                                    # start at the end: only new lines count
        def new_lines():
            out = []
            while True:
                line = f.readline()
                if not line:
                    return out
                out.append(line.rstrip("\n"))
    else:
        prev = None
        while prev is None:                             # the service may not be up yet
            try:
                prev = items_from_url(a.url, a.json_path, a.text_key, a.id_key, a.insecure)
            except (OSError, ValueError, http.client.HTTPException) as e:
                if time.time() > end:
                    print("timed out", flush=True)
                    return 1
                print("read error:", e, file=sys.stderr)
                time.sleep(1)
        def new_lines():
            nonlocal prev
            cur = items_from_url(a.url, a.json_path, a.text_key, a.id_key, a.insecure)
            fresh, prev = fresh_items(prev, cur), cur
            return [text for _, text in fresh]

    while time.time() < end:
        try:
            for line in new_lines():
                if pat.search(line):
                    t0 = time.time()
                    print(f"T0 {int(t0 * 1000)} {line}", flush=True)
                    time.sleep(max(0.0, t0 + a.after - time.time()))
                    if a.then:
                        subprocess.run(a.then, shell=True)
                    print("done", time.strftime("%H:%M:%S"), flush=True)
                    return 0
        except (OSError, ValueError, http.client.HTTPException) as e:
            print("read error:", e, file=sys.stderr)
        time.sleep(0.2)
    print("timed out", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
