"""16.0 checks: one list of what happened (State/<device>-events.jsonl): backups, fetches, choices, restores, linked copies, failures and problems, newest first.
What and why (two made-up devices with one NAS and a clock of their own, see linked_lab.py; nothing real is touched): everything in State said only how it is now. A backup that failed, a
choice, a restore, a copy for a linked program was overwritten or only in the log, and gaming mode shows no notices.
1     A backup, the fetch of it, a choice, a restore, its undo and a linked copy: the command "events --json" tells them in that order, newest first, with the names you know and no title IDs.
2     A backup that fails twice for the same reason is one event, another reason is a second one; what a Sync could not send, and what goes up later, is told too.
3     A backup while the NAS is away says "not on the NAS yet"; after the Sync the same line says "on the NAS". A choice that waits says so. Only the last save of a game says where it is.
4     A half last line (a power cut) and a line of rubbish: the rest is shown and the next event is readable.
5     450 events become 200, the newest; the same thing within a minute is written once, after that again; two problems within a minute are both there.
6     Two programs that write 60 events each at the same moment, and four threads of one: every line is whole and none is lost.
7     State cannot be written, or the list is a folder: a backup, a fetch and a restore do the same as without the list, and nothing raises.
8     The Deck's newest events come to the PC with its list of problems, and only when there is something new; a list without them (15.9.36) stops nothing, and what 15.9.36 reads is as it was.
9     A save that the Deck sent and this PC fetched is told once, not twice. "events" and the lines read only files of this device.
10    The watcher: a problem is an event once a day, with the game's name; a choice and a failed backup are not told twice; a save that was fetched while the game was started is there.
11    The icon has "What happened (list)" as its number 5, the first four are as they were, and it opens the command in a window that waits.
12    Gaming mode: CHECKS > WHAT HAPPENED, every line inside 88 x 30. More tools has it as its last line, under "Every day".
13    The command run as a program of its own: one line of JSON, nothing else, and the NAS is not asked for its settings.
14    The list does not go along with the daily copy of the settings to the NAS."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
import subprocess, threading, re
def tale(d, lab): return {"Name": "Tale", "Process": "tale", "Source" + d.key: fwd(lab.base / d.name / "tale")}
def lab(tag, start=False): l = Lab(tag, extra=(tale,), start=start); [clean(d) for d in (l.pc, l.deck)]; return l
def clean(d): (d.dir / "State" / f"{d.name}-events.jsonl").unlink(missing_ok=True)
def others():
    import otherdevices; return otherdevices
def write(d, text, name="s.dat"):
    CLOCK.offset += 70; p = d.lab.base / d.name / "tale" / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text); os.utime(p, (clock(),) * 2)
def out(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()): f(*a)
    return o.getvalue()
def told(d, count=50): return json.loads(out(d.sm.cmd_events, ns(count=count, json=True), d.conf(), d.plat))["events"]
def what(d): return [e["what"] for e in d.sm.load_events(d.name)][::-1]
def tick(n=70): CLOCK.offset += n
def restore(d, name, version): return hush(d.sm.restore_version, d.game(name), version, d.conf(), d.plat)
def t1():
    l = lab("one", start=True); pc, deck = l.pc, l.deck; write(pc, "first"); pc.backup("Tale"); tick(); hush(deck.sm.pull_now, deck.game("Tale"), deck.conf(), deck.plat); tick()
    write(pc, "second pc"); write(deck, "second deck"); deck.backup("Tale"); tick(); pc.backup("Tale"); tick(); hush(pc.sm.settle_one, pc.game("Tale"), pc.conf(), pc.plat, lambda *a: "nas"); tick()
    versions = sorted((l.nas / "Tale" / "Versions").iterdir()); restore(pc, "Tale", versions[0]); tick(); hush(pc.sm.undo_last_restore, pc.game("Tale"), pc.conf(), pc.plat, lambda *a: True); tick()
    pc.play("port", "new"); pc.command("instep"); tick(); a = [(e["what"], e["game"]) for e in told(pc) if e["device"] == "PC"][::-1]; b = [e["what"] for e in deck.sm.load_events("Deck")][::-1]; lines = [e["line"] for e in told(pc)]
    want = [("backup", "Tale"), ("conflict", "Tale"), ("fetched", "Tale"), ("chosen", "Tale"), ("restored", "Tale"), ("restored", "Tale"), ("linked", "Alpha")]
    return a[:len(want)] == want and b[:2] == ["fetched", "backup"] and "Alpha: the save of Recomp was copied to its linked program" in lines[0] and any("Tale: the save of Deck was chosen" in x for x in lines) and not any("01000000" in x for x in lines), (a, b, lines[:4])
check("1 all of it, in order, with names", t1)
def t2():
    l = lab("two"); pc = l.pc; sm = pc.sm; real = sm.backup_one_game; write(pc, "x")
    def fail(text):
        def one(*a, **k): raise PermissionError(text)
        sm.backup_one_game = one; hush(sm.backup_game, pc.game("Tale"), pc.conf()["Settings"], pc.plat, l.base / "localPC", "PC", False, True)
    for text in ("in use", "in use", "no room"):
        tick()
        try: fail(text)
        except PermissionError: pass
    sm.backup_one_game = real; a = what(pc); texts = [e["text"] for e in sm.load_events("PC")]; clean(pc); push = sm.sync_game_folder
    def refuse(folder, *a, **k):
        if folder.name == "Tale": raise OSError("the NAS is full")
        return push(folder, *a, **k)
    pc.off = True; pc.backup("Tale"); pc.off = False; sm.sync_game_folder = refuse; tick(); pc.command("sync"); tick(); pc.command("sync"); sm.sync_game_folder = push; tick(); pc.command("sync"); b = what(pc); lines = [e["line"] for e in told(pc)]
    return a == ["failed", "failed"] and texts == ["no room", "in use"] and b == ["backup", "notsent", "sent"] and "Tale: was not sent to the NAS (the NAS is full)" in lines[1] and "Tale: sent to the NAS now" in lines[0], (a, texts, b, lines)
check("2 failures, once for each reason", t2)
def t3():
    l = lab("three"); pc = l.pc; write(pc, "one"); pc.backup("Tale"); pc.off = True; write(pc, "two"); pc.backup("Tale"); a = [e["line"] for e in told(pc)]; pc.off = False; pc.sm.REACHABLE.clear() if hasattr(pc.sm, "REACHABLE") else None; tick(); pc.command("sync"); b = [e["line"] for e in told(pc)]
    pc.sm.note_conflict("PC", "Tale", "changed on both devices"); c = [e["line"] for e in told(pc)]
    return a[0].endswith("Tale: backed up, not on the NAS yet") and a[1].endswith("Tale: backed up") and b[0] == a[0].replace("not on the NAS yet", "on the NAS") and c[0].endswith("Tale: two different saves, waits for your choice (NEEDS YOU)") and "backed up, waits for your choice" in c[1], (a, b, c)
check("3 where the last save is", t3)
def t4():
    l = lab("four"); sm = l.pc.sm; f = sm.events_file("PC"); sm.note_event("PC", "backup", "Tale", by="PC"); f.write_bytes(f.read_bytes() + b'\n[1, 2]\nrubbish \xff\xfe\n{"when": 5, "what": "x"}\n{"when":"2026-12-23T17:0'); tick(); sm.note_event("PC", "backup", "Tale", by="PC"); found = sm.load_events("PC")
    return [e["what"] for e in found] == ["backup"] * 2 and len(told(l.pc)) == 2, found
check("4 a half line costs only itself", t4)
def t5():
    l = lab("five"); sm = l.pc.sm; most = 0
    for n in range(450): tick(61); sm.note_event("PC", "backup", f"G{n}", by="PC"); most = max(most, len(sm.read_events(sm.events_file("PC"))))
    found = sm.load_events("PC", 1000); short = most <= 401 and found[0]["game"] == "G449" and found[-1]["game"] == f"G{450 - len(found)}" and 200 <= len(found) < 400; clean(l.pc)
    for wait in (0, 30, 61): tick(wait); sm.note_event("PC", "backup", "Tale", by="PC")
    twice = len(sm.load_events("PC")); sm.note_event("PC", "problem", "Tale", "one"); sm.note_event("PC", "problem", "Tale", "two"); sm.note_event("PC", "problem", "", "three"); sm.note_event("PC", "problem", "", "three")
    return short and twice == 2 and len(sm.load_events("PC")) == 5 and len(sm.load_events("PC", 3)) == 3, (most, len(found), twice, len(sm.load_events("PC")))
check("5 it stays short, and says a thing once", t5)
def t6():
    l = lab("six"); d, sm = l.pc.dir, l.pc.sm; go = l.base / "go"
    code = ("import importlib.util, sys, time, pathlib\ns = importlib.util.spec_from_file_location('sm', sys.argv[1] + '/savemanager.py'); sm = importlib.util.module_from_spec(s); sys.modules['sm'] = sm; s.loader.exec_module(sm)\n"
            "print('ready', flush=True)\nwhile not pathlib.Path(sys.argv[3]).exists(): time.sleep(0.001)\nfor n in range(60): sm.note_event('PC', 'backup', sys.argv[2] * (1 + n % 7) + str(n), by='PC')\n")
    runs = [subprocess.Popen([sys.executable, "-B", "-I", "-c", code, str(d), who, str(go)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for who in ("a", "bbbbbb")]; [r.stdout.readline() for r in runs]; go.write_text("x"); errors = [r.communicate(timeout=60)[1] for r in runs]
    text = [x for x in sm.events_file("PC").read_text(encoding="utf-8").split("\n") if x]; whole = len(sm.read_events(sm.events_file("PC"))); clean(l.pc)
    many = [threading.Thread(target=lambda who=who: [sm.note_event("PC", "backup", f"{who}{n}", by="PC") for n in range(20)]) for who in "wxyz"]; [t.start() for t in many]; [t.join() for t in many]; four = len(sm.load_events("PC", 1000))
    return errors == ["", ""] and len(text) == whole == 120 and four == 80, (errors, len(text), whole, four)
check("6 several writers at the same moment", t6)
def t7():
    seen = []
    for tag, breaks in (("sevena", False), ("sevenb", True), ("sevenc", None)):
        l = lab(tag); pc, deck = l.pc, l.deck
        for d in (pc, deck):
            if breaks is None: d.sm.events_file(d.name).mkdir(parents=True)
            if breaks:
                real = d.sm.events_file
                d.sm.events_file = lambda name: (_ for _ in ()).throw(PermissionError("State"))
        write(pc, "one"); a = pc.backup("Tale"); tick(); b = hush(deck.sm.pull_now, deck.game("Tale"), deck.conf(), deck.plat); tick(); write(deck, "two"); deck.backup("Tale"); tick(); version = sorted((l.nas / "Tale" / "Versions").iterdir())[0]; c = restore(deck, "Tale", version)
        seen.append((a, b.split(".")[0], str(c).split("(")[0][:20], read(l.base / "Deck" / "tale"), read(l.nas / "Tale" / "Current"), sorted(deck.waits()), len(deck.sm.load_events("Deck"))))
    return seen[0][:-1] == seen[1][:-1] == seen[2][:-1] and seen[0][0] == 0 and "Fetched" in seen[0][1] and seen[0][3] == {"s.dat": "one"} and seen[0][-1] >= 3 and seen[1][-1] == seen[2][-1] == 0, seen
check("7 a list that cannot be written stops nothing", t7)
def t8():
    l = lab("eight"); pc, deck, od = l.pc, l.deck, others(); sent = lambda: hush(od.send_list, deck.sm, deck.conf(), deck.plat, l.nas); place = l.nas / "_GameSaveManager" / "settings" / "Deck" / "problems.json"
    write(deck, "x"); deck.backup("Tale"); tick(); a = sent(), sent(); [(tick(), deck.sm.note_event("Deck", "backup", f"G{n}", by="Deck")) for n in range(15)]; b = sent(), sent(); data = json.loads(place.read_text(encoding="utf-8")); lists = od.read_others(pc.sm, pc.conf()["Settings"], pc.plat, l.nas)
    events = [e for e in told(pc) if e["device"] == "Deck"]; first = events[0]["line"]; place.write_text(json.dumps({k: v for k, v in data.items() if k != "events"})); old = od.read_others(pc.sm, pc.conf()["Settings"], pc.plat, l.nas); none = told(pc)
    odd = [od.others_events([("Deck", {"events": x})]) for x in (None, "x", [1, {"when": 1}], {})]
    return a == (True, False) and b == (True, False) and len(data["events"]) == 10 and data["events"][0]["game"] == "G14" and all(set(p) == {"text", "since"} for p in data["problems"]) and {"when", "problems", "last_sync", "device", "platform", "events", "linked"} == set(data) \
        and "Deck: G14: backed up" in first and len(events) == 10 and len(lists) == len(old) == 1 and none == [] and odd == [[]] * 4, (a, b, first, len(events), len(old), none, odd, sorted(data))
check("8 the other device's events", t8)
def t9():
    l = lab("nine"); pc, deck, od = l.pc, l.deck, others(); write(deck, "x"); deck.backup("Tale"); tick(); hush(od.send_list, deck.sm, deck.conf(), deck.plat, l.nas); hush(od.read_others, pc.sm, pc.conf()["Settings"], pc.plat, l.nas); a = [e["line"][13:] for e in told(pc)]
    tick(); hush(pc.sm.pull_now, pc.game("Tale"), pc.conf(), pc.plat); b = [e["line"][13:] for e in told(pc)]; conf = pc.conf(); asked = []; import builtins
    real, scan, opened = pc.sm.reachable, os.scandir, builtins.open; pc.sm.reachable = lambda p, *a: asked.append(str(p)) or real(p, *a); os.scandir = lambda p=".": asked.append(str(p)) or scan(p); builtins.open = lambda p, *a, **k: asked.append(str(p)) or opened(p, *a, **k)
    try: pc.sm.what_happened(conf, pc.plat)
    finally: pc.sm.reachable, os.scandir, builtins.open = real, scan, opened
    return a == ["Deck: Tale: backed up"] and b == ["Tale: fetched from Deck"] and asked and not [p for p in asked if str(l.nas) in p or fwd(l.nas) in p], (a, b, asked[:5])
check("9 one save is told once, without the NAS", t9)
def t10():
    l = lab("ten"); pc = l.pc; x = pc.watcher; clean(pc); hush(x.problem, "newer Tale", "Tale: a newer save was fetched at the moment that tale was started."); hush(x.problem, "newer Tale", "Tale: again"); hush(x.problem, "after lichii", "lichii closed, but")
    pc.sm.note_conflict("PC", "Tale", "changed on both devices"); tick(); hush(x.needs_you); hush(x.problem, "backup " + GAME, f"{x.called(GAME)}: the backup was stopped after 30 minutes. Does the NAS answer?"); hush(x.problem, "backup Tale", "Tale could not be backed up (see the log).")
    found = [(e["what"], e["game"], e["text"]) for e in pc.sm.load_events("PC")][::-1]; lines = [e["line"][13:] for e in told(pc)][::-1]
    want = [("problem", "Tale", "Tale: a newer save was fetched at the moment that tale was started."), ("problem", "", "lichii closed, but"), ("conflict", "Tale", ""), ("failed", GAME, "the backup was stopped after 30 minutes. Does the NAS answer?"), ("failed", "Tale", "see the log")]
    return found == want and lines[0] == want[0][2] and lines[3] == "Switch - Alpha: could not be backed up (the backup was stopped after 30 minutes. Does the NAS answer?)" and lines[4] == "Tale: could not be backed up (see the log)", (found, lines)
check("10 the watcher's problems", t10)
def t11():
    l = lab("eleven"); pc = l.pc; import pcwatch; tray = pcwatch.Tray(pc.sm, "PC"); did = []; real = pcwatch.subprocess.Popen; pcwatch.subprocess.Popen = lambda *a, **k: did.append((a[0], k))
    try: tray.choose(5); tray.choose(1)
    finally: pcwatch.subprocess.Popen = real
    items = [(n, t) for n, t in tray.menu_lines("x") if n]; asked = []; pc.sm.ask = lambda *a: asked.append(a) or ""; out(pc.sm.cmd_events, ns(count=5, json=False, wait=True), pc.conf(), pc.plat); once = len(asked); out(pc.sm.cmd_events, ns(count=5, json=False), pc.conf(), pc.plat)
    return [n for n, _ in items] == [1, 2, 3, 4, 5, 6] and items[4][1] == "What happened (list)" and items[0][1] == "Open Game Save Manager" and items[3][1].startswith("Stop, and") and did[0][0][-2:] == ["events", "--wait"] and did[1][0][-1].endswith("savemanager.py") and once == 1 and len(asked) == 1 and not tray.stop, (items, did, once)
check("11 the icon by the clock", t11)
def t12():
    l = lab("twelve"); sizes = []
    for d in (l.pc, l.deck):
        for n in range(70): tick(); d.sm.note_event(d.name, "failed", f"A game with a very long name number {n}, The Collection of All of Them", "the file is in use by another program, and this is a long reason")
        d.sm.big_screen_size = lambda: (88, 30); text = out(lambda: d.sm.big_menu(d.conf(), d.plat, keys=["pick:CHECKS", "pick:WHAT HAPPENED", "down", "back", "back", "back"])); text = re.sub(r"\x1b\[[?0-9;]*[A-Za-z]", "", text.replace("\x1b[H", "\n")); wide = [x for x in text.split("\n") if len(x) > 88]
        tools = [label for label, _ in d.sm.tools_items(d.conf(), d.plat)]; every = next(starts for heading, starts in d.sm.TOOLS_SECTIONS if heading == "Every day"); at = [n for n, t in enumerate(tools) if t.startswith("What happened")]; sizes.append((not wide, "number 69, The Collection" in " ".join(text.split()), tools[at[0] - 1].startswith("Put right"), any(tools[at[0]].startswith(s) for s in every), len(at)))      # the first of the new lines of 16.0
    return sizes == [(True, True, True, True, 1)] * 2, (sizes, wide[:2])
check("12 gaming mode and More tools", t12)
def t13():
    l = lab("thirteen"); pc = l.pc; pc.sm.note_event("PC", "backup", "Tale", by="PC"); book = pc.dir / "Games.json"; data = json.loads(book.read_text()); data["Settings"]["SharedConfig"] = True; book.write_text(json.dumps(data)); before = sorted(p.as_posix() for p in l.nas.rglob("*"))
    env = dict(os.environ, HOME=str(w / "home"), USERPROFILE=str(w / "home")); (w / "home").mkdir(exist_ok=True); run = lambda *a: subprocess.run([sys.executable, "-B", "-I", str(pc.dir / "savemanager.py"), "events", *a], capture_output=True, text=True, timeout=90, stdin=subprocess.DEVNULL, env=env, encoding="utf-8", errors="replace")
    a, b = run("--json"), run("--count", "1"); lines = a.stdout.strip().split("\n"); data = json.loads(lines[-1]); after = sorted(p.as_posix() for p in l.nas.rglob("*"))
    return a.returncode == b.returncode == 0 and len(lines) == 1 and [e["game"] for e in data["events"]] == ["Tale"] and data["device"] == "PC" and data["events"][0]["line"] in b.stdout and before == after, (a.returncode, lines[:3], b.stdout[-300:], a.stderr[-300:], set(after) - set(before))
check("13 the command as a program of its own", t13)
def t14():
    l = lab("fourteen"); pc = l.pc; sm = load(pc.dir, "again"); quiet(sm); sm.note_event("PC", "backup", "Tale", by="PC"); [(pc.dir / "State" / f"PC-{n}.json").write_text("{}") for n in ("others", "recent")]; there = hush(sm.backup_settings_to_nas, pc.conf()["Settings"], pc.plat); names = sorted(p.name for p in Path(there).rglob("*") if p.is_file())
    return "Games.json" in names and "PC-recent.json" in names and not [n for n in names if "events" in n or "others" in n], names
check("14 not in the daily copy of the settings", t14)
finish()
