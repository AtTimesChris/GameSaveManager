"""
Writes the test results into the project's Markdown documents as the user's own marks, so Obsidian shows them at a glance.
The same file is in GameSaveManager, Plex-Duplicate-Manager and SesshKeeper: change all three together.

A line takes part when it is a checkbox line that ends with  %%t <id> <id> ...%%  (an Obsidian comment: hidden when read).
Only the mark at the start of the line changes; the words stay, and so does everything under the line. A note is added
under the line as a bullet, once.

  Yours (your answer, or the logs of your own use):  [x] works   [x] - ❌ does not work   [~] ~ partly   [x] ✍️ works, with a note
  Claude's own testing, not yet yours:                 [~] 🤖 ✅     [~] 🤖 ❌     [~] 🤖 ~     [~] 🤖 ✍️
Yours always win. A line with several ids: one not working makes the line ❌; one not yet tested makes it ~.
Documents: "mark_docs" in docs/testing_checks.json. Claude's results: docs/AUTO_RESULTS.json (--auto).
"""
import json, re
from datetime import datetime
from pathlib import Path

TAG = re.compile(r"%%t ([^%]+)%%\s*$")
HEAD = re.compile(r"^(\s*(?:[-*+]|\d+[.)]) )\[[ xX~]\](?: - ❌| ✍️?| 🤖 (?:✅|❌|~|✍️?)| ~)? ?")      # "[~] ~Name" too
YOURS = re.compile(r"^\s*[-*+] (?:\[[xX]\]|\[~\] ~(?= ))")      # your own mark, also typed by hand (numbered to-do lines: [x] = built)
USER = {"fail": "[x] - ❌", "partly": "[~] ~", "note": "[x] ✍️", "pass": "[x]"}          # worst first
AUTO = {"fail": "[~] 🤖 ❌", "partly": "[~] 🤖 ~", "idea": "[~] 🤖 ✍️", "ok": "[~] 🤖 ✅"}
USER_RESULTS = ("pass", "fail", "partly", "note", "skip", "reset")


def obsidian_safe(line):
    """Obsidian reads a bare <word> as an HTML tag and hides it (and can break what follows): wrap each one in backticks.
    Text already inside backticks is left as it is."""
    parts = line.split("`")                                 # even parts are outside backticks (an odd count of ticks: left alone)

    if len(parts) % 2 == 0:
        return line

    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"<(?!!--)[^<>]*>", lambda m: f"`{m.group(0)}`", parts[i])

    return "`".join(parts)


def auto_file(root):
    return Path(root) / "docs" / "AUTO_RESULTS.json"


def record_auto(root, words, known_ids, version=""):
    """--auto <id> ok|partly|fail|idea|reset [note]: Claude's own test of a step. Returns the line to print."""
    step, result = words[0], (words + [""])[1]

    if step not in known_ids or result not in (*AUTO, "reset"):
        return None

    path = auto_file(root)
    autos = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    autos.pop(step, None)

    if result != "reset":
        autos[step] = {"result": result, "version": version, "when": f"{datetime.now():%Y-%m-%d %H:%M:%S}",
                       "note": " ".join(words[2:])}

    path.write_text(json.dumps(autos, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return f"{step}: {result} (Claude's own test)"


def line_mark(ids, results, autos):
    """(mark, notes) for one line, or (None, []) when nothing is known yet."""
    ids = [i for i in ids if results.get(i, {}).get("result") != "skip"]

    if not ids:
        return None, []

    mine = {i: results[i] for i in ids if results.get(i, {}).get("result") in USER}

    if mine:
        found = {r["result"] for r in mine.values()}
        result = "fail" if "fail" in found else "partly" if len(mine) < len(ids) else next(k for k in USER if k in found)
        notes = [r["note"] for r in mine.values() if r.get("note") and r["result"] in ("fail", "partly", "note")]
        return USER[result], notes

    theirs = {i: autos[i] for i in ids if autos.get(i, {}).get("result") in AUTO}

    if not theirs:
        return None, []

    found = {r["result"] for r in theirs.values()}
    result = "fail" if "fail" in found else "partly" if len(theirs) < len(ids) else next(k for k in AUTO if k in found)
    return AUTO[result], ["🤖 " + r["note"] for r in theirs.values() if r.get("note")]


def mark_text(text, results, autos):
    """The document with every tagged line marked. Line ends (CRLF or LF) are kept."""
    lines, out, n = text.splitlines(keepends=True), [], 0

    while n < len(lines):
        raw = lines[n]
        body = raw.rstrip("\r\n")
        end = raw[len(body):]
        tag, head = TAG.search(body), HEAD.match(body)
        n += 1

        if not (tag and head):
            out.append(raw)
            continue

        mark, notes = line_mark(tag[1].split(), results, autos)

        if mark in AUTO.values() and YOURS.match(body):
            mark, notes = None, []      # ticked by hand, so not in TEST_RESULTS.json: it still wins

        if mark:
            body = f"{head[1]}{mark} {body[head.end():]}"

        out.append(body + (end or ""))
        indent = len(body) - len(body.lstrip())
        children = []

        while n < len(lines) and lines[n].strip() and len(lines[n]) - len(lines[n].lstrip()) > indent:
            children.append(lines[n])
            n += 1

        out.extend(children)
        newline = end or "\n"
        pad = (children[0][:len(children[0]) - len(children[0].lstrip())] if children else " " * (indent + 4))

        for note in notes:
            safe = obsidian_safe(note)

            if not any(note in c or safe in c for c in children):
                out.append(f"{pad}- {safe}{newline}")

    return "".join(out)


def write(root, setup, results, dry=False):
    """Marks every document named in "mark_docs". Returns the documents that changed."""
    path = auto_file(root)
    autos = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    changed = []

    for name in setup.get("mark_docs", []):
        doc = Path(root) / name

        if not doc.is_file():
            continue

        old = doc.read_bytes().decode("utf-8")
        new = mark_text(old, results, autos)

        if new != old:
            changed.append(name)

            if not dry:
                doc.write_bytes(new.encode("utf-8"))

    return changed
