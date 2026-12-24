"""16.0 checks: one list of all versions of a game (savemanager.timeline): when it was played, by which device, how far it is, why it was made, and one press puts one back.
What and why (made-up devices, games and one NAS in temporary folders; nothing real is touched): the versions stood on four screens. The list of gaming mode had a date (of when a save was REPLACED) and a
size, no device and no progress; Restore gave up reading after three copies that could not be read; and to find "the save with 21 hours" every version was read again each time.
1     A PC and a Deck play one game in turns: the list has every version once, with the device that made it, when it was played, its play time and why it was made. One that is on the NAS and here is one row.
2     A version that was made today of a save from last week stands at last week. The numbers of game menu 11 stay in the order of the version names (--compare 2 1 uses them).
3     Looking a second time opens no version. Other files, other Include / Exclude rules or a new PROGRESS_FORMAT: it is read again. What is remembered does not go to the NAS with the settings.
4     Restore says how far the fourth copy is when the first three cannot be read. A copy that could not be read because the NAS went away is not remembered as "cannot be read".
5     The furthest save is marked, also when it is there twice; "probably" when it is read by a general rule. Not one that is not whole, not while one was not read yet, and none of two different cards.
6     Gaming mode: the list has device, how far and why; with 45 versions and long names every screen fits 88 x 30, the marks at the end of a line are never cut off.
7     Game menu 11 with one number: that save is here, the one from before is in Versions, it waits in NEEDS YOU and the NAS has what it had. No = nothing changed. A number that is not there: nothing.
      The same from More tools > Versions of one game. The words of the command stand under the list only when it was asked for as a command.
8     Gaming mode: RESTORE, A, YES puts one back; the copy on the NAS is in that list too. While a game is open it is refused and nothing is changed.
9     restore --version --yes --json as a program of its own: the last line is the RESULT; without --also-others the save waits, with it the next backup sends it and the one of the NAS goes to Versions.
10    Refused, and the save stays as it is: a copy that is not whole, a name that is not there, part of a game's name, --json without --yes, a game that is open, and one that is started in between; also a NAS that
      goes away just then.
11    Two different saves whose versions were made in the same second (one here, one on the NAS) are two rows, and each can be put back.
12    A linked game (emulator and recomp): the versions of both entries are in the list, each with its program; one of the other entry goes into both programs. Game menu 11 has them too.
13    The NAS is away: the versions of this device are there at once, and a version that is only on the NAS is "offline".
14    40 versions on a slow NAS (each question takes 15 ms): the folder with the versions is listed once, each version once; the times are printed. The second look opens no file.
15    A version that is pinned is not newer because of the note of the pin, and that note is never put into a save.
16    versions --json: one line, nothing in it says where a folder is; a game's part of a name is an error."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
import re, struct, subprocess, threading
H, TALE = 3600, "Tale"
def table(hours): b = bytearray(0x28 + 4 * 8); b[:4] = b"\4\3\2\1"; struct.pack_into("<I", b, 8, len(b)); struct.pack_into("<8I", b, 0x28, 1, 2, 0xE573F564, int(hours * H), 0xFBE01DA1, 24, 7, 0xffffffff); return bytes(b)
Z = "slot_00/progress.sav"; P = "Windows" if os.name == "nt" else "Linux"
def put(folder, files, at):
    shutil.rmtree(folder, ignore_errors=True)
    for n, data in files.items(): p = Path(folder) / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data if isinstance(data, bytes) else data.encode()); os.utime(p, (at,) * 2)
def raw(folder): return {p.relative_to(folder).as_posix(): p.read_bytes() for p in Path(folder).rglob("*") if p.is_file()}
def content(*folders): return {str(p): (p.read_bytes(), p.stat().st_mtime) for f in folders for p in sorted(Path(f).rglob("*")) if p.is_file()}

def rig(tag, plat="Windows", game=None, **settings):
    """One device with its own NAS and one game (TALE); its programs are made up, its clock is the real one."""
    base = w / tag; d = base / "prog"; shutil.copytree(progdir, d); (base / "nas" / "_GameSaveManager" / "settings").mkdir(parents=True); (base / "local").mkdir(); x = types.SimpleNamespace(base=base, d=d, plat=plat, nas=base / "nas", local=base / "local")
    x.live, both = base / "live" / "tale", {plat, P}
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "KeepInStep": False, "SwitchUnify": False, "DeviceNames": {q: "PC" for q in both}, "BackupRoots": {q: fwd(x.nas) for q in both}, "FallbackRoots": {q: fwd(x.local) for q in both}, **settings},
                                              "Games": [{"Name": TALE, "Process": "talegame", **{k: fwd(x.live) for k in ("Source", "SourceSteamDeck", "SourceLinux")}, **(game or {})}]}))
    sm = x.sm = load(d, "ttl" + tag); quiet(sm); sm.launched_by_steam = lambda: False; sm.make_windows_shortcut = sm.ensure_helpers = sm.notify = lambda *a, **k: None; sm.push_logs = lambda *a: 0
    x.conf = lambda: sm.expand_games(sm.load_config(), plat); x.game = lambda: x.conf()["Games"][0]; x.names = set()
    x.rows = lambda **k: open_as(x, lambda: sm.timeline(x.game(), x.conf(), plat, **k)); x.waits = lambda: sm.waiting_conflicts("PC")
    x.there = lambda: raw(sm.game_dir(x.nas, TALE) / "Current"); x.backup = lambda: open_as(x, lambda: hush(sm.cmd_backup, ns(game=TALE, skip=[], platform=None, force_nas=True, dry_run=False), x.conf(), plat))
    return x
def open_as(x, f):
    """f with the made-up list of programs."""
    x.sm.own_part("pcwatch"); import pcwatch; real = pcwatch.running_programs, pcwatch.proc_commands
    pcwatch.running_programs, pcwatch.proc_commands = lambda: (set(x.names), {1}), lambda *a: list(GAMING) + [(900 + n, [f"/usr/bin/{one}"]) for n, one in enumerate(sorted(x.names))]
    try: return f()
    finally: pcwatch.running_programs, pcwatch.proc_commands = real
def version(x, stamp, files, at, where=("nas",)):
    for place in where: put(x.sm.game_dir(x.base / place, TALE) / "Versions" / stamp, files, at)
def day(n, hour=12): return time.mktime((2026, 11, n, hour, 0, 0, 0, 0, -1))
name = lambda n, who="PC", why="": f"2026-11-{n:02}__20-00-00__{who}{'__' + why if why else ''}"
def reading(x, f):
    """How many files of versions f opens."""
    count, real, plain = [], Path.read_bytes, open; import builtins
    def one(p, *a, **k): count.append(p) if "Versions" in str(p) else None; return real(p, *a, **k)
    def two(p, *a, **k): count.append(p) if "Versions" in str(p) else None; return plain(p, *a, **k)
    Path.read_bytes, builtins.open = one, two
    try: return f(), count
    finally: Path.read_bytes, builtins.open = real, plain

def t1():
    tale = lambda d, lab: {"Name": TALE, "Process": "talegame", **{"Source" + k: fwd(lab.base / q / "tale") for q, k in (("PC", ""), ("Deck", "SteamDeck"))}}
    lab = Lab("one", extra=[tale], start=False); want = {}
    for n, d in enumerate((lab.pc, lab.deck) * 3 + (lab.pc,), start=1):
        CLOCK.offset += 600; put(lab.base / d.name / "tale", {Z: table(n)}, clock()); want[f"{n}:00 h"] = (d.name, int(clock())); d.backup(TALE); q = lab.deck if d is lab.pc else lab.pc; CLOCK.offset += 60
        if n < 7: hush(q.sm.pre_launch_check, q.game(TALE), q.conf()["Settings"], q.plat, q.name)
    out = {}
    for d in (lab.pc, lab.deck):
        rows = d.sm.timeline(d.game(TALE), d.conf(), d.plat); made = [r for r in rows if r["kind"] == "version" and r["reason"] == "a newer save came"]; found = {}
        for r in made: found.setdefault(re.search(r"\d+:\d\d h", r["far"])[0], []).append((r["device"], int(r["saved"])))
        out[d.name] = ({k: v for k, v in found.items()} == {k: [v] for k, v in want.items() if k != "7:00 h"} and len({r["id"] for r in rows}) == len(rows), rows[0]["far"], rows[0]["where"], sum(r["where"] == ["NAS", "local"] for r in made), {r["reason"] for r in rows}, found)
    x = rig("oneb"); why = {"": "a newer save came", "PreRestore": "safety copy", "ConflictCopy": "kept: two saves", "NotWhole": "NOT WHOLE", "Unify-Lichii": "emulators in step"}; [version(x, name(n, why=k), {Z: table(n)}, day(n), ("nas", "local") if n % 2 else ("nas",)) for n, k in enumerate(why, start=1)]
    both = [(r["reason"], r["where"], r["whole"]) for r in x.rows()][::-1]
    return all(v[0] for v in out.values()) and out["PC"][1].startswith("Play time 7:00 h") and out["PC"][2] == ["here", "NAS"] and out["Deck"][2] == ["here"] and "on the NAS now" in out["Deck"][4] and both == [(v, ["NAS", "local"] if n % 2 else ["NAS"], k != "NotWhole") for n, (k, v) in enumerate(why.items(), start=1)], (out, both)
check("1 every version once, from both devices", t1)
def t2():
    x = rig("two"); version(x, name(3), {Z: table(3)}, day(2)); version(x, name(9), {Z: table(1)}, day(1)); version(x, name(5), {Z: table(4)}, day(5)); rows = x.rows()
    listed = [n for n, _ in x.sm.collect_versions(x.game(), x.conf()["Settings"], x.plat)]
    return [r["id"] for r in rows] == [name(5), name(3), name(9)] and rows[2]["saved"] == day(1) and rows[2]["replaced"] == day(9, 20) and listed == [name(9), name(5), name(3)], ([r["id"] for r in rows], listed)
check("2 sorted by when it was played", t2)
def t3():
    x = rig("three"); [version(x, name(n), {Z: table(n)}, day(n)) for n in range(1, 6)]; look = lambda: reading(x, lambda: [r["far"] for r in x.rows()]); a, n1 = look(); b, n2 = look()
    folder = x.sm.game_dir(x.nas, TALE) / "Versions" / name(2); put(folder, {Z: table(22), "more.dat": "x"}, day(2)); c, n3 = look(); saveread = x.sm.own_part("saveread"); saveread.PROGRESS_FORMAT += 1; e, n4 = look(); saveread.PROGRESS_FORMAT -= 1
    look(); g = json.loads((x.d / "Games.json").read_text()); g["Games"][0]["Exclude"] = ["more.dat"]; (x.d / "Games.json").write_text(json.dumps(g)); f, n5 = look(); note = x.sm.progress_file("PC")
    (x.nas / x.sm.NAS_SETTINGS).mkdir(exist_ok=True); hush(x.sm.backup_settings_to_nas, x.conf()["Settings"], x.plat); sent = [p.name for p in x.nas.rglob("*-progress*")]
    os.unlink(note); note.write_text("{ broken"); h, n6 = look()
    return a == b and "5:00 h" in a[0] and len(n1) >= 5 and not n2 and "22:00 h" in c[3] and {Path(p).parents[1].name for p in n3} <= {name(2), "Versions"} and all(len(v) >= 5 for v in (n4, n5, n6)) and f == h == e == c and note.name == "PC-progress.cache" and not sent, (a, [len(v) for v in (n1, n2, n3, n4, n5, n6)], c, sent)
check("3 a version is read once", t3)
def t4():
    x = rig("four"); [version(x, name(n), {Z: b"\0" * 60}, day(n)) for n in (7, 8, 9)]; version(x, name(2), {Z: table(2)}, day(2)); st = x.conf()["Settings"]; points = x.sm.collect_restore_points(x.game(), [("Main", x.nas)])
    far = x.sm.how_far(x.game(), points, st, "PC"); note = x.sm.progress_file("PC"); note.unlink(); real = Path.read_bytes
    def gone(p): raise OSError("the network path was not found")
    import builtins; plain = builtins.open; Path.read_bytes = gone; builtins.open = lambda p, *a, **k: gone(p) if "Versions" in str(p) else plain(p, *a, **k)
    try: away = [r["far"] for r in x.rows()]
    finally: Path.read_bytes, builtins.open = real, plain
    back = [r["far"] for r in x.rows()]; return list(far) == [3] and "2:00 h" in far[3] and away == [None] * 4 and back[:3] == [""] * 3 and "2:00 h" in back[3], (far, away, back)
check("4 how far, also behind three that cannot be read", t4)
def t5():
    best = lambda x: {r["id"]: r["furthest"] for r in x.rows() if r["furthest"]}; x = rig("five"); [version(x, name(n), {Z: table(h)}, day(n)) for n, h in ((1, 5), (2, 30), (3, 8))]; version(x, name(4, "PC", "NotWhole"), {Z: table(90)}, day(4)); one = best(x)
    version(x, name(6, "PC", "PreRestore"), {Z: table(30)}, day(2)); two = best(x); y = rig("fiveb"); [version(y, name(n), {"s.json": json.dumps({"PlayTime": h * H})}, day(n)) for n, h in ((1, 5), (2, 30))]; guess = best(y)
    import saveread; z = rig("fivec"); card = lambda **g: {"c": [{"label": k, "number": v, "shown": str(v)} for k, v in g.items()]}
    real, saveread.read_game = saveread.read_game, lambda sm, game, files: {"facts": card(**json.loads(files["c"].read_text()))["c"], "guess": True, "unread": {}, "by": None}
    version(z, name(1), {"c": json.dumps({"One": 5, "Two": 1})}, day(1)); version(z, name(2), {"c": json.dumps({"One": 1, "Two": 5})}, day(2))
    try: none = best(z), [r["far"] for r in z.rows()]
    finally: saveread.read_game = real
    late = rig("fived"); [version(late, name(n), {Z: table(n)}, day(n)) for n in (1, 2)]; keep, saveread.to_keep = saveread.to_keep, lambda sm, game, files: (time.sleep(1.2), keep(sm, game, files))[1] if files[Z].read_bytes() == table(1) else keep(sm, game, files)
    try: began = time.perf_counter(); slow = [(r["far"], r["furthest"]) for r in late.rows(seconds=0.5)]; took = time.perf_counter() - began
    finally: saveread.to_keep = keep
    return one == {name(2): "yes"} and two == {name(2): "yes", name(6, "PC", "PreRestore"): "yes"} and guess == {name(2): "probably"} and none == ({}, ["One 1, Two 5", "One 5, Two 1"]) and slow == [("Play time 2:00 h, Hearts 6", ""), (None, "")] and took < 1.1 and best(late) == {name(2): "yes"}, (one, two, guess, none, slow, round(took, 2), best(late))
check("5 the furthest one", t5)
def gaming(x, *keys, names=()):
    """Gaming mode: GAMES > ALL GAMES > the game > these keys, then B until it ends."""
    x.names = set(names); x.sm.input = lambda p="": (_ for _ in ()).throw(EOFError()); out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()): open_as(x, lambda: x.sm.big_menu(x.conf(), x.plat, keys=["pick:GAMES  >", "pick:ALL GAMES", f"pick:{TALE}", *keys]))
    finally: x.names = set()
    return out.getvalue()
def t6():
    x = rig("six"); [version(x, f"2026-10-{n % 28 + 1:02}__{n % 24:02}-00-{n % 60:02}__{'SteamDeckOLED' if n % 2 else 'PC'}{('', '__PreRestore', '__ConflictCopy', '__Unify-Ryujinx', '__NotWhole')[n % 5]}", {Z: table(n)}, day(1) + n * 60) for n in range(1, 46)]; x.sm.write_if_changed(x.sm.game_dir(x.nas, TALE) / "Versions" / "2026-10-18__21-00-45__SteamDeckOLED" / "PINNED.txt", "kept\n")
    sm, screens, lines = x.sm, [], []; real = sm.big_choose
    def choose(title, rows, key, note="", start=0):
        if title.startswith("RESTORE: "):
            lines[:] = rows
            for at in (0, 20, len(rows) - 1):
                out = io.StringIO(); notes = __import__("textwrap").wrap(note, 84)[:3]
                with contextlib.redirect_stdout(out): sm.BIG_STATE["painting"] = True; sm.big_choose_draw(title, rows, notes, (88, 30), 87, at); sm.BIG_STATE["painting"] = False
                screens.append(out.getvalue().rstrip("\n").splitlines())
        return real(title, rows, key, note, start)
    sm.big_choose = choose; size, sm.big_screen_size = sm.big_screen_size, lambda: None
    try: out = gaming(x, "pick:RESTORE A VERSION", *["back"] * 6)
    finally: sm.big_choose, sm.big_screen_size = real, size
    fits = all(len(s) <= 30 and all(len(l) <= 88 for l in s) for s in screens); long = sm.version_line({"device": "SteamDeckOLED", "program": "Ryujinx Emulator", "saved": day(1), "furthest": "probably", "reason": "safety copy", "pin": True, "far": "Memory card 12 save(s), " + "x" * 90, "size": 1, "files": 1})
    return len(lines) == 41 and fits and "45:00 h" in lines[0] and "PINNED" in lines[0] and "SteamDe..." in lines[0] and sum("FURTHEST" in l for l in lines) == 1 and any("44:00 h" in l and l.endswith("NOT WHOLE") for l in lines) and any(l.endswith("safety copy") for l in lines) and "40 of 45" in out and len(long) <= 78 and long.endswith("FURTHEST?  safety copy  PINNED"), (lines[:3], fits, max(map(len, screens)), max(len(l) for s in screens for l in s), long)
check("6 gaming mode: device, how far and why, on 88 x 30", t6)
def played(x, *hours):
    """The PC plays: each save is backed up."""
    for h in hours: next_second(x); PLAYED[0] += 100; put(x.live, {Z: table(h)}, PLAYED[0]); x.backup()
PLAYED = [time.time() - 50000]
def next_second(x): t = int(time.time()); [time.sleep(0.02) for _ in iter(lambda: int(time.time()) == t, False)]
def answers(x, *said, asked=None):
    left = list(said); asked = [] if asked is None else asked
    def ask(prompt): asked.append(prompt); return left.pop(0) if left else ""
    x.sm.ask = ask; return asked
def t7():
    x = rig("seven"); played(x, 3, 2, 4); out = {}
    for tag, said in (("no", ("11", "2", "n", "", "0")), ("none", ("11", "9", "", "0")), ("yes", ("11", "2", "y", "", "", "0"))):
        before, asked = content(x.live, x.nas / TALE / "Current"), answers(x, *said); text = io.StringIO()
        with contextlib.redirect_stdout(text): open_as(x, lambda: x.sm.game_menu(x.game(), x.conf(), x.plat))
        out[tag] = (raw(x.live)[Z] == table(3), before == content(x.live, x.nas / TALE / "Current"), sorted(x.waits()), text.getvalue(), asked)
    kept = [v for v in x.sm.game_dir(x.nas, TALE).glob("Versions/*__PreRestore") if raw(v) == {Z: table(4)}]; asks = next(q for q in out["yes"][4] if "Compare two" in q)
    y = rig("sevenb"); played(y, 3, 2, 4); answers(y, "2", "y", ""); y.sm.choose_game = lambda games, *a: games[0]; tool = next(a for l, a in y.sm.tools_items(y.conf(), y.plat) if l.startswith("Versions of one game")); more = io.StringIO()
    with contextlib.redirect_stdout(more): open_as(y, tool)
    plain = io.StringIO()
    with contextlib.redirect_stdout(plain): y.sm.cmd_versions(ns(game=TALE), y.conf(), y.plat)
    tools = raw(y.live)[Z] == table(3) and sorted(y.waits()) == [TALE] and more.getvalue().count("Done:") == 1 and "--extract" not in more.getvalue() + out["yes"][3] and "--extract 3" in plain.getvalue()
    big = x.sm.read_question(asks, "\n".join(l for l in out["no"][3].splitlines() if "file(s)" in l or l.startswith("       "))); pad = big["many"] and [k for k, _ in big["options"]] == ["1", "2", ""] and re.search(r"Compare two\? Type two numbers", " ".join(asks.split())[-90:])      # with a controller, and what the log keeps
    return tools and out["no"][:3] == (False, True, []) and out["none"][:3] == (False, True, []) and "no version with that number" in out["none"][3] and out["yes"][0] and out["yes"][2] == [TALE] and x.there() == {Z: table(4)} and len(kept) == 1 and pad and "FURTHER" in out["yes"][3].upper() and out["yes"][3].count("Done:") == 1 and "how far: Play time 3:00 h" in out["yes"][3], (tools, more.getvalue()[-500:], {k: v[:3] + (v[3][-900:-700],) for k, v in out.items()}, len(kept), big["options"])
check("7 game menu 11: one number puts one back", t7)
def t8():
    x = rig("eight"); played(x, 3, 2, 4); before = content(x.live, x.nas); busy = gaming(x, "pick:RESTORE A VERSION", "pick:3:00 h", "pick:YES", *["back"] * 6, names=("talegame",)); same = before == content(x.live, x.nas)
    done = gaming(x, "pick:RESTORE A VERSION", "pick:3:00 h", "pick:YES", "back", *["back"] * 6); now, waits = raw(x.live), sorted(x.waits())
    back = gaming(x, "pick:RESTORE A VERSION", "pick:on the NAS now", "pick:YES", *["back"] * 7); return same and "is open" in busy and now == {Z: table(3)} and waits == [TALE] and raw(x.live) == {Z: table(4)} and "that is on the NAS" in back and not x.waits(), (same, busy[-300:], waits, done[-400:], back[-300:])
check("8 gaming mode: A and YES puts one back, not while the game is open", t8)
def program(x, *words):
    env = dict(os.environ, HOME=str(w / "home"), USERPROFILE=str(w / "home"), GSM_NEW_GAMES="0"); (w / "home").mkdir(exist_ok=True)
    r = subprocess.run([sys.executable, "-B", "-I", str(x.d / "savemanager.py"), *words], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env=env, encoding="utf-8", errors="replace"); last = (r.stdout.strip().splitlines() or [""])[-1]
    try: return r.returncode, json.loads(last), r.stdout + r.stderr
    except ValueError: return r.returncode, {}, r.stdout + r.stderr
def t9():
    x = rig("nine", P); played(x, 3, 2, 4); code, rows, _ = program(x, "versions", TALE, "--json"); pick = lambda h: next(r["id"] for r in rows["versions"] if f"{h}:00 h" in r["far"] and r["kind"] == "version")
    a = program(x, "restore", TALE, "--version", pick(3), "--yes", "--json"); one = raw(x.live), sorted(x.waits()), x.there(); next_second(x); x.backup(); held = x.there()
    b = program(x, "restore", TALE, "--version", pick(2), "--yes", "--also-others", "--json"); two = raw(x.live), sorted(x.waits()); next_second(x); x.backup(); kept = [raw(v) for v in x.sm.game_dir(x.nas, TALE).glob("Versions/*")]
    right = lambda r: r[0] == 0 and r[1].get("ok") is True and r[1].get("result") == "done" and set(r[1]) == {"ok", "result", "sent", "text"}
    return code == 0 and right(a) and one == ({Z: table(3)}, [TALE], {Z: table(4)}) and held == {Z: table(4)} and "NEEDS YOU" in a[1]["text"] and right(b) and two == ({Z: table(2)}, []) and x.there() == {Z: table(2)} and {Z: table(4)} in kept and "next backup" in b[1]["text"], (a, one[1], b, two[1])
check("9 restore --version, a program of its own", t9)
def t10():
    x = rig("ten"); played(x, 3, 4); half = name(9, "PC", "NotWhole"); version(x, half, {Z: table(1)}, day(9)); good = next(r["id"] for r in x.rows() if "3:00 h" in r["far"] and r["kind"] == "version"); out = {}
    def go(tag, *words, game=TALE, names=(), start=None):
        given = dict(version=None, yes=False, also_others=False, json=False); given.update({k: v for k, v in zip(words[::2], words[1::2])}); before = content(x.live, x.nas); x.names = set(names); real = x.sm.bring_here; text = io.StringIO()
        if start: x.sm.bring_here = lambda *a: (x.names.add(start), real(*a))[1]
        try:
            with contextlib.redirect_stdout(text): code = open_as(x, lambda: x.sm.cmd_restore(ns(game=game, **given), x.conf(), x.plat))
        finally: x.sm.bring_here = real; x.names = set()
        after = content(x.live, x.nas); said = json.loads(text.getvalue().strip().splitlines()[-1]); out[tag] = (code == 1, said["ok"], said["result"], {k: v for k, v in after.items() if "PreRestore" not in k} == {k: v for k, v in before.items() if "PreRestore" not in k}, said["text"], x.sm.GAME_OPENED["ask"] is None)
    ask = answers(x); full = ("yes", True, "json", True); go("half", "version", half, *full); go("unknown", "version", "2020-01-01__00-00-00__PC", *full); go("part", "version", good, *full, game="Tal"); go("asks", "version", good, "json", True); go("bare", *full)
    go("open", "version", good, *full, names=("talegame",)); go("late", "version", good, *full, start="talegame"); lock = x.d / "State" / "PC-launch-Tale.lock"; lock.write_text("1"); go("launch", "version", good, *full); lock.unlink(); real = x.sm.describe_restore
    def gone(*a): raise OSError("the network path was not found")
    x.sm.describe_restore = gone; go("gone", "version", good, *full); x.sm.describe_restore = real
    want = dict(half="failed", unknown="failed", part="failed", asks="asks", bare="failed", open="open", late="open", launch="open", gone="failed"); return {k: v[:4] + v[5:] for k, v in out.items()} == {k: (True, False, r, True, True) for k, r in want.items()} and not ask and not x.waits(), out
check("10 what is refused", t10)
def t11():
    x = rig("eleven"); version(x, name(3), {Z: table(7)}, day(3)); version(x, name(3), {Z: table(9)}, day(2), ("local",)); put(x.live, {Z: table(1)}, day(8)); rows = [r for r in x.rows() if r["kind"] == "version"]; got = {}
    for r in rows: res_ = open_as(x, lambda: hush(x.sm.restore_one, r, x.conf(), x.plat, None, False)); got[r["id"]] = raw(x.live)[Z]
    return got == {name(3): table(7), name(3) + " (local)": table(9)} and all(r["device"] == "PC" and len(r["where"]) == 1 for r in rows), ([(r["id"], r["where"], r["far"]) for r in rows], [k for k in got])
check("11 two saves with one name", t11)
def t12():
    lab = Lab("twelve"); p = lab.pc
    for text in ("one", "two"): p.play("port", text); hush(p.sm.step_now, p.conf()["Settings"], p.plat, "test"); [p.backup(n) for n in (GAME, PORT)]; CLOCK.offset += 60
    c = p.conf(); rows = p.asks_here(lambda: p.sm.timeline(p.game(GAME, c), c, p.plat)); by = {(r["game"]["Name"], r["program"]) for r in rows if r["kind"] == "version"}; now = [r["ids"] for r in rows if r["kind"] != "version"]
    text = io.StringIO()
    with contextlib.redirect_stdout(text): p.sm.cmd_versions(ns(game=GAME), c, p.plat)
    shown = text.getvalue(); pick = next(r for r in rows if r["game"]["Name"] == PORT and r["kind"] == "version" and read(r["near"])["a.sav"].startswith("one")); r = p.asks_here(lambda: hush(p.sm.restore_one, pick, c, p.plat, None, False)); both = p.both(); lab.quiet_time(120)
    return by == {(GAME, "Emulator"), (PORT, "Recomp")} and len(now) == 1 and {n for n, _ in now[0]} == {GAME, PORT} and r["ok"] and both == ["one", "one"] and [lab.there(GAME), lab.there(PORT)] == ["two", "two"] and f"{PORT}: " in shown and "Recomp; the same game" in shown and p.waits(), (by, now, r, both, p.waits(), lab.there(GAME), shown[-500:])
check("12 a linked game: the versions of both entries", t12)
def t13():
    x = rig("thirteen"); played(x, 3, 4); version(x, name(3), {Z: table(9)}, day(3)); [version(x, name(n), {Z: table(n)}, day(n), ("nas", "local")) for n in (1, 2)]; here = {r["id"] for r in x.rows() if "local" in r["where"]}; x.sm.reachable = lambda p, *a, real=x.sm.reachable: str(x.nas) not in str(p) and real(p, *a); began = time.perf_counter(); rows = x.rows(); took = time.perf_counter() - began
    text = io.StringIO()
    with contextlib.redirect_stdout(text): code = open_as(x, lambda: x.sm.cmd_restore(ns(game=TALE, version=name(3), yes=True, also_others=False, json=True), x.conf(), x.plat))
    said = json.loads(text.getvalue().strip().splitlines()[-1]); return {r["id"] for r in rows} == here | {"now"} and len(here) == 2 and all(r["far"] for r in rows) and took < 2 and code == 1 and said["result"] == "offline" and raw(x.live) == {Z: table(4)}, (here, [r["id"] for r in rows], round(took, 2), said)
check("13 the NAS is away", t13)
def t14():
    x = rig("fourteen"); sm = x.sm; [version(x, f"2026-10-{n % 28 + 1:02}__{n % 24:02}-10-{n:02}__{'Deck' if n % 2 else 'PC'}", {f"slot_{k:02}/progress.sav": table(n + k) for k in range(3)}, day(1) + n * 60) for n in range(1, 41)]
    asked, delay, scan, stat, exists, read_, plain = {"list": [], "stat": [], "open": []}, 0.015, os.scandir, os.stat, Path.exists, Path.read_bytes, open; import builtins; far = lambda p: str(x.nas) in str(p)
    def slow(kind, real):
        def f(p, *a, **k):
            if far(p): asked[kind].append(str(p)); time.sleep(delay)
            return real(p, *a, **k)
        return f
    config = x.conf(); game = config["Games"][0]; out = {}
    for tag in ("first", "second"):
        for v in asked.values(): v.clear()
        os.scandir, os.stat, Path.read_bytes, builtins.open = slow("list", scan), slow("stat", stat), slow("open", read_), slow("open", plain); began = time.perf_counter()
        try: rows = sm.timeline(game, config, x.plat)
        finally: os.scandir, os.stat, Path.read_bytes, builtins.open = scan, stat, read_, plain
        out[tag] = (round(time.perf_counter() - began, 2), len(asked["list"]), len(set(asked["list"])), sum(p.endswith("Versions") for p in asked["list"]), len(asked["stat"]), len([p for p in asked["open"] if "Versions" in p]), sum(bool(r["far"]) for r in rows))
    print("TIMES    40 versions, 15 ms for each question (seconds, listings, different ones, of Versions, stats, files opened, read):", out, file=sys.stderr); a, b = out["first"], out["second"]
    return a[1] == a[2] == b[1] == 1 + 40 * 4 and a[3] == b[3] == 1 and a[6] == b[6] == 40 and b[5] == 0 and b[0] < a[0] and b[0] < 3, out
check("14 forty versions on a slow NAS", t14)
def t15():
    x = rig("fifteen"); version(x, name(3), {Z: table(9)}, day(3), ("nas", "local")); version(x, name(4), {Z: table(5)}, day(4)); (x.nas / TALE / "Versions" / name(3) / "PINNED.txt").write_text("the boss"); put(x.live, {Z: table(1)}, day(8)); rows = [r for r in x.rows() if r["kind"] == "version"]
    points = [Path(p["path"]).name for p in x.sm.collect_restore_points(x.game(), [("Main", x.nas)])]; r = open_as(x, lambda: hush(x.sm.restore_one, rows[1], x.conf(), x.plat, None, False))
    return [(q["id"], q["pin"], q["files"], q["where"]) for q in rows] == [(name(4), False, 1, ["NAS"]), (name(3), True, 1, ["NAS", "local"])] and points == [name(4), name(3)] and r["ok"] and raw(x.live) == {Z: table(9)}, ([(q["id"], q["pin"], q["files"]) for q in rows], points, r)
check("15 a pinned version", t15)
def t16():
    x = rig("sixteen"); played(x, 3, 4); text = io.StringIO()
    with contextlib.redirect_stdout(text): a = x.sm.cmd_versions(ns(game=TALE, json=True), x.conf(), x.plat); b = x.sm.cmd_versions(ns(game="Tal", json=True), x.conf(), x.plat)
    lines = text.getvalue().splitlines(); data, wrong = map(json.loads, lines); keys = set(data["versions"][0]); return (a, b, len(lines)) == (0, 1, 2) and data["game"] == TALE and [r["kind"] for r in data["versions"]] == ["now", "version"] and "path" not in keys and "near" not in keys and str(w).replace("\\", "/") not in lines[0].replace("\\\\", "/") and "error" in wrong, (lines)
check("16 versions --json", t16)
finish(); sys.stdout.flush()
