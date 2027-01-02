"""Rules of this project that a script can check, so that nobody has to remember them (the user, 2027-01-02). Reads the program files as text and the rule documents; starts nothing.
What is tested, and why:
1     A game's folder in a backup root is found with game_dir(root, name), never root / safe_name(name): a grouped NAS keeps it somewhere else.
2     The program's folders on the NAS are found with nas_dir(primary, NAS_SETTINGS | SHARED_FOLDER | NAS_UPDATES), never primary / NAS_SETTINGS. Looking whether one is there is allowed.
3     Python standard library only: the Deck has nothing else.
4     Every question goes through ask(): gaming mode cannot answer a bare input().
5     No place that hides every error (`except Exception:` with only `pass` or `continue`), but for the four in HIDES. passed_over(text) writes one line in the program log.
6     No new wait (sleep) without a comment that says what it waits for: a wait can hide a fault instead of ending it. The old ones are counted in WAITS, which may only go down.
7     A save is settled or fetched, and an upload marked, only from the places that were made for it (CALLERS).
8     Batch files: Windows line endings, and no brackets in an echo inside an if ( ... ) block.
9     The rule documents: CLAUDE.md stays short, its table names the rule files that exist, and every file that a rule file is meant for exists.
10    Each check above really finds its fault: a made-up program with that fault in it does not pass.
    11 The two switches GAME_OPENED and ONLY_THE_SAVE are set only in solving.py (watch_games, only_the_save): set by hand, one watch switched off another (16.8).
    12 A file in State is named with state_path or state_files only, and its name is in the list STATE_FILES (16.9, TODO 308).
    13 The answer of a fetch, choice or restore is read by its word (did_what), never by the first words of its sentence (16.9).
    14 The age of a marker on the NAS is asked with age_there or old_marker, never by this device's clock (16.9).
    15 The handoff keeps the last five journal entries: every chat reads it (2027-01-02).
What should happen: no finding. A finding names the file, the line and what to do instead."""
import ast, re, sys
from functools import lru_cache
from collections import Counter
from fnmatch import fnmatchcase
from pathlib import Path
prog, repo = Path(sys.argv[1]), Path(__file__).resolve().parent.parent; res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(map(str, detail))[:900] if isinstance(detail, list) else detail}")

# Functions by name, not by file: they may move to another file.
HIDES = Counter({"end": 1, "leave_now": 1, "main": 1, "write": 1})          # the end of the program, and the log itself: there is nobody left to tell
WAITS = Counter({"__enter__": 2, "_key_reader": 1, "_xinput_reader": 1, "action_timed": 1, "after_launch": 1, "big_pause": 2, "check_copies": 1, "close_steam": 2,
                   "cmd_launchwatch": 1, "copy_whole": 1, "events_turn": 1, "hand_over": 1, "held_open": 1, "keep_shared_version": 1, "launch_owned": 2, "launchgroup_owned": 1,
                   "main": 1, "monitor_game": 1, "own_list": 1, "read_meta": 1, "remove_empty_folders": 1, "remove_lock": 1, "replace_retry": 1, "run": 3, "unlink_retry": 1,
                   "watch_launch": 2, "watched_group": 1, "work_watcher": 1})
CALLERS = {"pull_now": {"fetch", "fetch_saves", "run", "settle_one", "work_fetch"},
           "mark_busy": {"backup_one_game", "claim_upload"},
           "settle_one": {"add", "choose_side", "pull_now", "settle_same"}}
QUESTIONS = {"ask"}
SHORT = 10000                                               # characters of CLAUDE.md, which every chat reads whole

parsed = lru_cache(None)(ast.parse)                         # savemanager.py is read once, not for every check
@lru_cache(None)
def functions(tree):
    """[(node, name of the function it stands in)] of a whole file."""
    found = []
    def walk(node, name):
        for child in ast.iter_child_nodes(node):
            inside = child.name if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else name
            found.append((child, inside)); walk(child, inside)
    walk(tree, "-")
    return found
def called(node): return getattr(node.func, "attr", getattr(node.func, "id", "")) if isinstance(node, ast.Call) else ""
def lines_with(files, pattern, but=None):
    return [f"{f}:{n}" for f, text in files.items() for n, line in enumerate(text.splitlines(), 1) if re.search(pattern, line) and not (but and re.search(but, line))]

def game_folders(files): return lines_with(files, r"\b(root|primary|fallback|nas_root|backup_root)\s*/\s*(sm\.)?safe_name\(", r"hasattr\(sm, \"game_dir\"\)")
def nas_folders(files):
    names = r"(sm\.)?(NAS_SETTINGS|SHARED_FOLDER|NAS_UPDATES)"
    return lines_with(files, rf"\b(root|primary)\s*/\s*{names}\b", rf"/\s*{names}\)\.is_dir\(\)|return ")
def strangers(files):
    own, bad = {Path(f).stem for f in files} | {Path(n).stem for n in listed} | {Path(f).parts[0] for f in files if len(Path(f).parts) > 1}, []
    for f, text in files.items():
        for node in ast.walk(parsed(text)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) and node.module and not node.level else []
            bad += [f"{f}:{node.lineno} {n}" for n in names if n.split(".")[0] not in sys.stdlib_module_names and n.split(".")[0] not in own]
    return bad
def questions(files):
    return [f"{f}:{n.lineno} {name}: use ask()" for f, text in files.items() for n, name in functions(parsed(text)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "input" and name not in QUESTIONS]
def hidden(files):
    """{function: how many places in it catch every error and say nothing}"""
    count = Counter()
    for text in files.values():
        for n, name in functions(parsed(text)):
            if isinstance(n, ast.ExceptHandler) and (n.type is None or getattr(n.type, "id", "") in ("Exception", "BaseException")) and len(n.body) == 1 and isinstance(n.body[0], (ast.Pass, ast.Continue)): count[name] += 1
    return count
def waits(files):
    count = Counter()
    for text in files.values():
        lines = text.splitlines()
        for n, name in functions(parsed(text)):
            if called(n) == "sleep" and "#" not in lines[n.lineno - 1] and "#" not in lines[n.lineno - 2]: count[name] += 1
    return count
def more(now, before, what): return [f"{name}: {count} (was {before[name]}), {what}" for name, count in now.items() if count > before[name]]
def strangers_call(files):
    return [f"{f}:{n.lineno} {name} calls {called(n)}" for f, text in files.items() for n, name in functions(parsed(text)) if called(n) in CALLERS and name not in CALLERS[called(n)]]
def batch(name, data):
    bad = [f"{name}: line endings"] if b"\n" in data.replace(b"\r\n", b"") else []; deep = 0
    for n, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
        words = line.strip().lower()
        if deep and re.match(r"@?echo\b", words) and re.search(r"(?<!\^)[()]", words): bad.append(f"{name}:{n} brackets in echo")
        if re.match(r"@?(if|for)\b.*\($", words) or re.match(r"\)\s*else\b.*\($", words): deep += 0 if words.startswith(")") else 1
        elif words.startswith(")"): deep = max(0, deep - 1)
    return bad

main = (prog / "savemanager.py").read_text(encoding="utf-8")
listed = re.findall(r'"([^"]+)"', re.search(r"^PROGRAM_FILES\s*=\s*\[(.*?)\]", main, re.S | re.M).group(1))
files = {n: (prog / n).read_text(encoding="utf-8") for n in listed if n.endswith(".py") and n != "artwork.py" and (prog / n).is_file()}
report("1 a game's folder is asked for with game_dir", len(files) > 20 and not game_folders(files), game_folders(files))
report("2 the program's NAS folders are asked for with nas_dir", not nas_folders(files), nas_folders(files))
report("3 standard library only", not strangers(files), strangers(files))
report("4 every question goes through ask()", not questions(files), questions(files))
bad = more(hidden(files), HIDES, "say or log what went wrong, or catch only the error you expect"); report("5 no new place that hides every error", not bad, bad)
bad = more(waits(files), WAITS, "end the cause, or say in a comment what it waits for"); report("6 no new wait without a reason", not bad, bad)
report("7 saves are settled, fetched and marked only from the known places", not strangers_call(files), strangers_call(files))
bad = [b for p in prog.glob("*.bat") for b in batch(p.name, p.read_bytes())]; report("8 batch files", not bad, bad)
rules = repo / ".claude" / "rules"
if (repo / "CLAUDE.md").is_file() and rules.is_dir():
    text = (repo / "CLAUDE.md").read_text(encoding="utf-8"); there = {p.name for p in rules.glob("*.md")}; told = set(re.findall(r"^\|[^|]*\| `([\w-]+\.md)` \|", text, re.M)); bad = []
    if len(text) > SHORT: bad.append(f"CLAUDE.md has {len(text)} characters: put a rule of one subject in .claude/rules")
    bad += [f"the table and .claude/rules differ: {n}" for n in sorted(there ^ told)]
    for p in rules.glob("*.md"):
        head = re.match(r"---\npaths:\n((?:  - .*\n)+)---\n", p.read_text(encoding="utf-8")); wanted = re.findall(r'"([^"]+)"', head.group(1)) if head else []
        if not wanted: bad.append(f"{p.name} has no paths: it would load in every chat")
        bad += [f"{p.name}: {w} does not exist" for w in wanted if "*" not in w and not any(repo.glob(w)) and not any((repo / d).glob(f"**/{w}") for d in ("docs", "tools", "tests")) ]
    report("9 the rule documents fit together", not bad, bad)
def switches(files): return [f"{f}:{n}" for f, text in files.items() if Path(f).name != "solving.py" for n, line in enumerate(text.splitlines(), 1) if re.search(r"(GAME_OPENED|ONLY_THE_SAVE)\[[^]]+\]((,[^=(]*)? = |\s*[|+&-]= )", line.split("#")[0])]
bad = switches(files); report("11 the watch over a game that opens is set in solving.py only", not bad, bad)
STATE_ELSEWHERE = {"deckpanel.py", "pcpanel.py", "pcwatch.py", "playtime.py", "newdevice.py"}      # parts that run without the program (Decky, the panel's window, the one watcher of a folder), or read the copy of a State folder on the NAS
def state_places(files): return [f"{f}:{n}: use state_path" for f, text in files.items() for n, line in enumerate(text.splitlines(), 1) if re.search(r'/ "State"', line.split("#")[0]) and (re.search(r'SCRIPT_DIR / "State"', line) and "return" not in line or f not in STATE_ELSEWHERE | {"savemanager.py"})]
def state_names(files, known):
    """The names given to state_path and state_files that the list does not have. A part that differs ({...} or *) fits any <...> of the list."""
    shape = lambda name: re.sub(r"<[^>]*>|\{.*\}|\*", "*", name); have = {shape(k.replace("<device>-", "")) for k in known}
    fits = lambda name: shape(name) in have or any(fnmatchcase(h, shape(name)) or fnmatchcase(shape(name), h) for h in have if not h.startswith("*"))
    return [f"{f}: {name} is not in STATE_FILES" for f, text in files.items() for name in re.findall(r'state_(?:path|files)\(f?"([^"]+)"', text) if not fits(name)]
def sentences(files): return lines_with(files, r'\.startswith\(\(?"(Fetched|Both devices|This device|Kept this|Settled|Done)')
def own_clock(files): return lines_with(files, r"time\.time\(\) *- *\(?(marker|playing)\b")
known = re.findall(r'^\s+"([^"]+)": "|, "([^"]+)": "', (re.search(r"^STATE_FILES = \{(.*?)\}$", main, re.S | re.M) or [0, ""])[1], re.M); known = [a or b for a, b in known]
bad = state_places(files) + state_names(files, known); report("12 one place for the names of the State files", len(known) > 45 and not bad, bad or len(known))
report("13 what happened is read from its word", not sentences(files), sentences(files)); report("14 the age of a marker by the clock of the NAS", not own_clock(files), own_clock(files))
def too_long(text): n = len(re.findall(r"^### 20\d\d-", text.split("\n## Journal", 1)[-1], re.M)); return [f"{n} journal entries in SessionHandoff.md: move the oldest to docs/HANDOFF_ARCHIVE.md, five stay"] if n > 5 else []
if (repo / "SessionHandoff.md").is_file(): bad = too_long((repo / "SessionHandoff.md").read_text(encoding="utf-8")); report("15 the handoff stays short", not bad, bad)
fault = lambda text: {"made_up.py": text}
found = {"15": too_long("\n## Journal\n" + "### 2027-01-02: x\n" * 6), "1": game_folders(fault("x = root / safe_name(name)\n")), "2": nas_folders(fault("x = primary / sm.NAS_SETTINGS / 'a'\n")), "3": strangers(fault("import requests\n")), "4": questions(fault("def f():\n    input('x')\n")),
         "5": more(hidden(fault("def new():\n    try: x()\n    except Exception:\n        pass\n")), HIDES, ""), "6": more(waits(fault("import time\n\ndef new():\n    time.sleep(1)\n")), WAITS, ""),
         "7": strangers_call(fault("def new():\n    sm.pull_now(1)\n")), "12": state_places(fault('x = sm.SCRIPT_DIR / "State" / "a.json"\n')), "12 name": state_names(fault('x = state_path("new.json", device)\n'), known), "13": sentences(fault('if text.startswith(("Fetched", "x")): pass\n')), "14": own_clock(fault("x = time.time() - marker.stat().st_mtime\n")), "11": switches(fault("sm.GAME_OPENED['ask'], x = None, 1\n")), "8 ends": batch("a.bat", b"echo a\n"), "8 echo": batch("a.bat", b"if exist x (\r\necho a (b)\r\n)\r\n")}
fine = [state_names(fault('x = state_path(f"launch-{leaf}.lock", d)\n'), known), switches(fault("x = f(on=sm.ONLY_THE_SAVE['on'])\nif sm.ONLY_THE_SAVE['on'] == 1: pass\n")), batch("a.bat", b"if exist x (\r\necho a\r\n)\r\necho a (b)\r\n"), nas_folders(fault("if (root / sm.NAS_SETTINGS).is_dir(): pass\n")), more(waits(fault("import time\n\ndef new():\n    time.sleep(1)   # the NAS needs it\n")), WAITS, "")]
report("10 each check finds its own made-up fault, and lets the right form pass", all(found.values()) and not any(fine), [k for k, v in found.items() if not v] + [f for f in fine if f])
print("\n".join(res))
