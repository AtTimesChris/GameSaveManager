"""
Writes docs/TEST_NOTES.md: every test Claude ran, in full (the user's rule, 2026-12-15): what is tested, why, what should happen,
what happened. The first three are in docs/test_notes.json; what happened comes from the AutoTester's last results and from "seen" in
that file (a picture Claude looked at, a check made by hand). A step without its three texts is named, and the code is then 1.
    python -B -I tools/test_notes.py            (the AutoTester also runs it at the end of each run)
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORDS = {"ok": "PASSED", "partly": "PARTLY", "fail": "FAILED", "idea": "PASSED, with a remark", "needs you": "PICTURE TAKEN, not judged yet"}


def obsidian_safe(line):
    """Obsidian reads a bare <word> as an HTML tag and hides it (and can break what follows): wrap each one in backticks.
    Text already inside backticks is left as it is."""
    parts = line.split("`")                                 # even parts are outside backticks (an odd count of ticks: left alone)

    if len(parts) % 2 == 0:
        return line

    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"<(?!!--)[^<>]*>", lambda m: f"`{m.group(0)}`", parts[i])

    return "`".join(parts)


def rows(root):
    """{id: result} of both AutoTester programs; the newest of the two when an id is in both."""
    found = {}

    for mode in ("offscreen", "onscreen"):
        path = root / "AutoTester" / "results" / f"{mode}_results.json"

        for row in json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []:
            if row["id"] not in found or row.get("when", "") > found[row["id"]].get("when", ""):
                found[row["id"]] = row

    return found


def write(root=ROOT):
    about = json.loads((root / "docs" / "test_notes.json").read_text(encoding="utf-8"))
    ran, missing = rows(root), []
    out = ["# Test notes: what was tested, why, what should happen, what happened", "",
           "Claude's own tests, not yours: your marks in `TESTING.md` always win. Made by `tools/test_notes.py`; the texts are in",
           "`docs/test_notes.json`. \"Off screen\" = the program's commands on a made-up copy, nothing on your screen. \"On screen\" = a real",
           "window with real key presses. \"By hand\" = a check Claude made on the installed program or in a log.", ""]
    ids = list(about) + [i for i in ran if i not in about]

    for test in ids:
        told, row = about.get(test, {}), ran.get(test, {})
        seen = told.get("seen") or {}

        if row and seen and seen.get("when", "") < row.get("when", "")[:16]:
            seen = {}                                       # run again since: the old look at the picture says nothing about it

        if not all(told.get(key) for key in ("what", "why", "expected")):
            missing.append(test)

        if not row and not seen:
            continue

        result = seen.get("result") or row.get("result", "")
        how = seen.get("how") or f"{row.get('mode', '')}, {row.get('seconds', '?')} s"
        out += [f"## {test} - {WORDS.get(result, result)}", "",
                f"- **Tested:** {told.get('what') or row.get('title', '')}",
                f"- **Why:** {told.get('why') or '(not written down yet)'}",
                f"- **Should happen:** {told.get('expected') or '(not written down yet)'}",
                f"- **Happened:** {' '.join((seen.get('happened') or row.get('note', '')).split())}",
                f"- **How and when:** {how}; {seen.get('when') or row.get('when', '')[:16]}"]

        if row.get("pictures"):
            out.append("- **Picture:** " + ", ".join(f"`AutoTester/results/pictures/{p}`" for p in row["pictures"]))

        out.append("")

    (root / "docs" / "TEST_NOTES.md").write_bytes("\r\n".join(obsidian_safe(line) for line in out).encode("utf-8"))
    return missing


if __name__ == "__main__":
    lacking = write()
    print("Written: docs/TEST_NOTES.md" + (f"; no full text yet for: {', '.join(lacking)} (docs/test_notes.json)" if lacking else ""))
    sys.exit(1 if lacking else 0)
