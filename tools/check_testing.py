"""
Reads the program logs (this PC's and, from the NAS, the Deck's) and says which test steps they prove, which failed and
which are still to do. Meant to be cheap to read: all log reading happens here and only a short list is printed.
    python -B -I tools/check_testing.py                              the list; what the logs prove is ticked off
    python -B -I tools/check_testing.py --dry                        the same, nothing is written
    python -B -I tools/check_testing.py --mark 13d.2 pass "fits"      your own answer (pass / fail / partly / note / skip / reset)
    python -B -I tools/check_testing.py --auto 13d.2 ok "tests pass"  Claude's own test (ok / partly / fail / idea / reset)
    python -B -I tools/check_testing.py --table                      the whole results table
    python -B -I tools/check_testing.py --show 7.1d                  the log lines behind one step (at most 12)
Steps: docs/testing_checks.json. Results: docs/TEST_RESULTS.json. The logs, saves and the NAS are only ever read.
Options for tests: --root <program folder>  --nas <NAS folder>.
Every run also writes the marks into MARK_DOCS (see tools/test_marks.py).
"""
import argparse, json, os, re, sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_marks

ROOT = Path(__file__).resolve().parent.parent
MARK_DOCS = ["docs/TESTING.md", "docs/TODO.md", "docs/TESTING_ARCHIVE.md", "docs/TODO_ARCHIVE.md"]     # lines ending in %%t <id>%% get the user's marks
LINE = re.compile(r"^(\d\d)-(\d\d)-(\d{4}) (\d\d:\d\d):\d\d  (\w+) +(.*)$")
ACTION = re.compile(r"^(START|END|BIGMENU|TOOLS|ANSWER) ")
ERROR = re.compile(r"stopped with an error|Traceback|^CRASH")


def version_key(text):
    return tuple(int(x) for x in re.findall(r"\d+", str(text or "0"))[:4])


def read_log(folder):
    """[(when, version, text)] of every program log in a device's log folder, oldest first."""
    rows, version = [], "0"

    for path in sorted(folder.glob("Program-*.log")) if folder.is_dir() else []:
        with open(path, encoding="utf-8", errors="replace") as f:
            for raw in f:
                found = LINE.match(raw)

                if not found:
                    if rows and "Traceback" in raw:
                        rows.append((rows[-1][0], version, "Traceback"))
                    continue

                day, month, year, clock, _, text = found.groups()
                started = re.match(r"START +v([\d.]+)", text)
                version = started.group(1) if started else version
                rows.append((f"{year}-{month}-{day} {clock}", version, text))

    return rows


def look(rows, check, pattern):
    """('pass' / 'fail' / None, when, version, why) for the newest place in the log where this step was done."""
    after, best = version_key(check.get("after")), (None, "", "", "")
    see = re.compile(pattern)

    for n, (when, version, text) in enumerate(rows):
        if version_key(version) < after or not see.search(text):
            continue

        result, why = "pass", ""

        if check.get("then"):                               # it must be finished before the program starts again
            later, stopped = None, False

            for _, _, text in rows[n + 1:]:
                stopped = stopped or bool(check.get("skip") and re.search(check["skip"], text))

                if re.match(r"START ", text) or re.search(check["then"], text):
                    later = text
                    break

            if stopped:
                continue                                    # e.g. it waited at a question: there was nothing to finish

            if later is None:
                continue                                    # still running, or the newest line: not known yet

            if not re.search(check["then"], later):
                result, why = "fail", check.get("bad", "it never finished")
        else:
            for _, _, later in rows[n + 1:n + 40]:
                if ERROR.search(later):                     # first: the error line itself starts like an action
                    result, why = "fail", "it stopped with an error"
                    break

                if ACTION.match(later):
                    break

        best = (result, when, version, why)

    if check.get("bad_see"):
        bad = [(w, v) for w, v, t in rows if re.search(check["bad_see"], t) and version_key(v) >= after]

        if bad and bad[-1][0] >= (best[1] or ""):
            best = ("fail", bad[-1][0], bad[-1][1], "seen in the log: " + check["bad_see"])

    return best


def evidence(check, logs, places):
    devices = [check["where"]] if check["where"] in logs else list(logs)

    if check.get("file"):
        pattern = check["file"]

        for name, path in places.items():
            pattern = pattern.replace("{" + name + "}", str(path))

        folder, name = Path(pattern).parent, Path(pattern).name

        try:
            there = any(True for _ in folder.glob(name))
        except OSError:
            there = False

        return ("pass", datetime.now().strftime("%Y-%m-%d %H:%M"), "", "the file is there") if there else (None, "", "", "")

    best = (None, "", "", "")

    for device in devices:
        patterns = check["see"] if isinstance(check["see"], list) else [check["see"]]
        found = [look(logs[device], check, pattern) for pattern in patterns]

        if any(f[0] == "fail" for f in found):
            one = next(f for f in found if f[0] == "fail")
        elif all(f[0] == "pass" for f in found):
            one = max(found, key=lambda f: f[1])
        else:
            done = sum(f[0] == "pass" for f in found)
            one = (None, "", "", f"{done} of {len(found)} parts done" if done else "")

        if one[1] >= best[1] and (one[0] or not best[0]):
            best = one

    return best


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mark", nargs="+", metavar=("ID", "RESULT"))
    parser.add_argument("--table", action="store_true")
    parser.add_argument("--auto", nargs="+", metavar=("ID", "RESULT"))
    parser.add_argument("--show")
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--nas")
    args = parser.parse_args()
    root = Path(args.root)
    checks = json.loads((root / "docs" / "testing_checks.json").read_text(encoding="utf-8"))
    results_file = root / "docs" / "TEST_RESULTS.json"
    results = json.loads(results_file.read_text(encoding="utf-8")) if results_file.is_file() else {}
    version = re.search(r'__version__ = "([^"]+)"', (root / "savemanager.py").read_text(encoding="utf-8")).group(1)
    by_id = {c["id"]: c for c in checks}

    def save():
        if not args.dry:
            lines = [f"{json.dumps(k)}: {json.dumps(results[k], ensure_ascii=False)}" for k in by_id if k in results]
            results_file.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")

        changed = test_marks.write(root, {"mark_docs": MARK_DOCS}, results, args.dry)

        if changed:
            print(("Marks to write in: " if args.dry else "Marks written in: ") + ", ".join(changed))

    if args.auto:
        said = test_marks.record_auto(root, args.auto, by_id, version) if not args.dry else "--dry: nothing written"

        if not said:
            print("Use: --auto <id> ok|partly|fail|idea|reset [note].  Known ids: " + ", ".join(by_id))
            return 1

        print(said)
        save()
        return 0

    if args.mark:
        step, result, note = args.mark[0], (args.mark[1] if len(args.mark) > 1 else ""), " ".join(args.mark[2:])

        if step not in by_id or result not in test_marks.USER_RESULTS:
            print(f"Use: --mark <id> pass|fail|partly|note|skip|reset [note].  Known ids: {', '.join(by_id)}")
            return 1

        if result == "reset":
            results.pop(step, None)
        else:
            results[step] = {"result": result, "by": "user", "when": f"{datetime.now():%Y-%m-%d %H:%M}", "version": version, "note": note}

        save()
        print(f"{step}: {result}")
        return 0

    nas = args.nas

    if not nas:
        try:
            games = json.loads((root / "Games.json").read_text(encoding="utf-8-sig"))
            nas = games["Settings"]["BackupRoots"]["Windows"]
        except (OSError, ValueError, KeyError, TypeError):
            nas = ""

    nas_logs = Path(nas) / "_GameSaveManager" / "logs" if nas else None
    logs = {"PC": read_log(root / "Logs" / "PC"), "Deck": read_log(nas_logs / "Deck") if nas_logs else []}
    places = {"nas": nas or "-", "home": os.environ.get("USERPROFILE", str(Path.home()))}

    if args.show:
        check = by_id.get(args.show, {})
        patterns = check.get("see") or check.get("needs") or "$^"
        patterns = patterns if isinstance(patterns, list) else [patterns]
        shown = []

        for device in ([check["where"]] if check.get("where") in logs else logs):
            rows = logs[device]

            for n, (when, v, text) in enumerate(rows):
                if any(re.search(p, text) for p in patterns):
                    shown += [f"{device} {w} v{x} {t[:130]}" for w, x, t in rows[n:n + 3]]

        print("\n".join(shown[-12:]) or "Nothing in the logs about this step.")
        return 0

    passed, failed, todo, questions = [], [], [], []

    for check in checks:
        step, known = check["id"], results.get(check["id"])

        if known and known["result"] in ("pass", "note", "skip"):
            continue

        if check.get("ask"):
            needs = check.get("needs")
            ready = not needs or any(look(logs[d], check, needs)[0] for d in (logs if check["where"] == "any" else [check["where"]]))

            if known and version_key(version) <= version_key(known.get("version")):
                failed.append(f"{step}  {check['say']} - you said on {known['when']}: {known.get('note') or 'it did not work'}")
            elif ready:
                questions.append((check.get("topic", "Other"), step, check["ask"], bool(known)))
            else:
                todo.append((check["where"], step, check["say"], ""))
            continue

        result, when, v, why = evidence(check, logs, places)

        if known and known["result"] == "fail" and not (result == "pass" and when > known["when"]):
            result, when, why = "fail", known["when"], known.get("note", "")

        if result == "pass":
            results[step] = {"result": "pass", "by": "file" if check.get("file") else "log", "when": when, "version": v}
            passed.append(step + ("  (failed before, works now)" if known else ""))
        elif result == "fail":
            results[step] = {"result": "fail", "by": "log", "when": when, "version": v, "note": why}
            failed.append(f"{step}  {check['say']} - {why} ({check['where']}, {when})")
        else:
            todo.append((check["where"], step, check["say"], why))

    save()
    good = sum(r["result"] in ("pass", "note") for r in results.values())

    if args.table:
        for check in checks:
            r = results.get(check["id"], {})
            print(f"{r.get('result', '-'):<5} {check['id']:<8} {check['where']:<4} {check['say']}  {r.get('by', '')} {r.get('when', '')} {r.get('note', '')}".rstrip())
        return 0

    newest = {d: (rows[-1][0], rows[-1][1]) if rows else ("no log found", "-") for d, rows in logs.items()}
    print(f"Program {version}.  Newest log line: " + ",  ".join(f"{d} {w} (v{v})" for d, (w, v) in newest.items()))
    print(f"Passed {good} of {len(checks)}.  New from the logs: {', '.join(passed) or 'none'}")

    if failed:
        print(f"\nFAILED ({len(failed)}):")
        print("\n".join("  " + line for line in failed))

    if questions:
        print(f"\nASK THE USER ({len(questions)}; only they can see it):")

        for topic, step, question, again in sorted(questions):
            print(f"  [{topic}] {step}  {question}" + ("  (failed before: ask again)" if again else ""))

    if todo:
        print(f"\nNOT DONE YET ({len(todo)}):")

        for where in ("Deck", "PC", "any"):
            lines = [f"{step} {say}" + (f" ({why})" if why else "") for w, step, say, why in todo if w == where]

            if lines:
                print(f"  {where}: " + ";  ".join(lines))

    return 0


if __name__ == "__main__":
    sys.exit(main())
