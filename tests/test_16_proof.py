"""16.0 checks: once a month each backup on the NAS is really put back, in a test folder, and every file is compared (healthcheck.prove; setting ProveRestores, on the PC only).
What and why (made-up games, saves, NAS and temporary folder; nothing real is touched): until now a backup was only read and compared with its record. Whether each file arrives at its place under
its name was only known on the day that somebody needed it.
1     Six right backups: all of them tried and right. Every file on the NAS, in the saves, in the local backups and in the settings is the same, with its date; no test folder is left.
2     The kinds: one place, sub folders, several places, a single file (memory card), a file without an ending, a folder name with a dot, a read-only file, a place that the sender did not have, an older
      layout, a record from before 15.0 (with the emulator's own files): all right.
3     A restore that loses a file, or puts half of one in place: "wrong" with its name. It is not called damaged: Sync all does not send that backup again.
4     A backup that changed on the NAS: damaged as before, and not tried.
5     Not certain is never "wrong": an upload that begins meanwhile, a new save meanwhile, a NAS that goes away, a full disk, a save that is too big, a file name that leads out (refused, nothing outside).
6     A power cut in the middle: the test folder is removed a day later. Folders without our mark, with another name, or younger stay, and so does what the user has there.
7     Tried five days ago: only read. 31 days ago: tried again. Switched off, or on the Deck: never. The limits of number and size count it.
8     Nothing that changes a save, a note about saves or a version is used (each of these raises here).
9     A game is started: it stops at the next file, that game is not called tried, and the rest is left for another day. Also with the watcher's own question, a launch and a list of programs that cannot be read.
10    The sentence once a month in the log, with the right numbers; Status and the health check have it too; the watcher's problem comes, stays and goes.
11    The restore drill by hand: PASS, FAIL and SKIP; an upload that is under way was called FAIL. A pass counts as tried and does not put off the daily look.
12    Never a test folder inside a save folder.
13    The setting: at the end of the list, only on the PC, known."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import stat, tempfile, threading
from datetime import datetime
NAMES = [f"Game {n}" for n in range(6)]; temp = w / "temp"; temp.mkdir(); tempfile.tempdir = str(temp); NS = argparse.Namespace
def rig(tag, games=None, plat="Windows", **settings):
    games = [{"Name": n, "Process": n.lower().replace(" ", ""), **place(tag, "live/" + n)} for n in NAMES] if games is None else games
    d, sm, pcwatch = device(tag, games, plat, **settings); sys.modules["savemanager"] = sm; sys.modules.pop("healthcheck", None); import healthcheck as h
    x = NS(d=d, sm=sm, pcwatch=pcwatch, h=h, live=w / tag / "live", nas=w / tag / "nas", local=w / tag / "local", plat=plat, me="PC" if plat == "Windows" else "Deck")
    x.config = lambda: sm.expand_games(sm.load_config(), plat); x.game = lambda n: next(g for g in x.config()["Games"] if g["Name"] == n)
    def back(n): got = hush(sm.backup_one_game, x.game(n), x.config()["Settings"], plat, x.nas, x.me, False, False)[0]; assert got == "backed_up", (n, got)
    def play(n, files):
        for name, text in files.items(): save(x.live / n / name, text, 100)
        back(n)
    x.back, x.play = back, play; x.notes = lambda: h.read_checked(sm, x.me); x.some = lambda **k: hush(lambda: h.verify_some(sm, x.config(), plat, **{"again": 0, "opened": lambda: None, **k}))
    x.folder = lambda n: sm.game_dir(x.nas, n); x.prove = lambda n, **k: h.prove(sm, x.folder(n), x.game(n), **k); x.left = lambda: sorted(p.name for p in temp.iterdir())
    def note(n, **what): data = x.notes(); data.setdefault(n, {}).update(what); h.checked_file(sm, x.me).write_text(json.dumps(data))
    x.note = note; return x
ago = lambda days: datetime.fromtimestamp(time.time() - days * 86400).isoformat(timespec="seconds")
def full(tag, **more): x = rig(tag, **more); [x.play(n, {"slot.sav": "the save of " + n, "deep/er/b.bin": n * 50}) for n in NAMES]; return x
tree = lambda *roots: {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for r in roots for p in r.rglob("*") if p.is_file()}
def t1():
    x = full("one"); own = lambda: {k: v for k, v in tree(x.nas, x.live, x.local, x.d).items() if not k.endswith(("-checked.json", "-proof.json", ".log")) and "__pycache__" not in k}
    before = own(); code, text = x.some(); return code == 0 and "6 of them put back in a test folder" in text and own() == before and x.left() == [] and all(e.get("proved") and not e["unproved"] for e in x.notes().values()) and len(x.notes()) == 6, (code, text, x.left(), x.notes(), {k for k in own() if own()[k] != before.get(k)})
check("1 six right backups are tried, nothing else changes, nothing is left", t1)
def t2():
    two = lambda n: {"Name": n, "Locations": [{"Type": "Save", **place("two", f"live/{n}/A")}, {"Type": "State", **place("two", f"live/{n}/B")}]}
    x = rig("two", [{"Name": "Plain", **place("two", "live/Plain")}, two("Places"), two("Older"), two("Card out"), {"Name": "Card", **place("two", "live/Card/mem.card.mcd")}, {"Name": "Bare", **place("two", "live/Bare")},
                    {"Name": "Dot", **place("two", "live/Dot/com.maker.game")}, {"Name": "Before", **place("two", "live/Before")}])
    x.play("Plain", {"a.sav": "1", "sub/folder.x/b": "2", "empty.dat": ""}); x.play("Places", {"A/x.sav": "a", "B/deep/x.sav": "b"}); x.play("Older", {"A/x.sav": "a", "B/x.sav": "b"}); (x.folder("Older") / "Current" / "loose.mcd").write_text("older")
    x.play("Card out", {"A/x.sav": "a", "B/x.sav": "b"}); shutil.rmtree(x.live / "Card out" / "B"); (x.live / "Card out" / "A" / "x.sav").write_text("played on"); x.back("Card out")
    x.play("Card", {"mem.card.mcd": "card"}); x.play("Bare", {"SYSTEM": "no ending"}); x.play("Dot", {"com.maker.game/one.sav": "1", "com.maker.game/two.sav": "2"}); x.play("Before", {"main": "save"})
    cur = x.folder("Before") / "Current"; (cur / "ExtraData0").write_text("of the emulator"); m = x.sm.read_meta(cur.parent); m["digest"] = x.sm.folder_digest({p.name: p for p in cur.iterdir()}); x.sm.write_json_atomic(cur.parent / "meta.json", m); assert x.sm.EMULATOR_RECORDS and "ExtraData0" in x.sm.EMULATOR_RECORDS
    os.chmod(x.folder("Plain") / "Current" / "a.sav", stat.S_IREAD); code, text = x.some(); os.chmod(x.folder("Plain") / "Current" / "a.sav", stat.S_IREAD | stat.S_IWRITE); n = x.notes()
    return code == 0 and len(n) == 8 and all(e.get("proved") for e in n.values()) and x.sm.read_meta(x.folder("Card out")).get("not_counted") == ["State"] and x.left() == [], (text, n, x.left())
check("2 every kind of save comes back", t2)
def t3():
    x = full("three"); real = x.sm.put_in_place; says = []
    for bad in ("lost", "half"):
        def put(copy, target):
            if target.name != "b.bin": return real(copy, target)
            if bad == "half": target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(copy.read_bytes()[:9])
        x.sm.put_in_place = put; [x.note(n, proved="") for n in x.notes()]; code, text = x.some(); says.append((code, all("1 of 2 file(s)" in e["unproved"] and "b.bin" in e["unproved"] and not e.get("proved") and not e["bad"] for e in x.notes().values()), len(x.notes()), "did not give the same files" in text, x.left()))
    before = tree(x.nas / "Game 1"); known = x.sm.known_damaged("PC", "Game 1"); x.sm.put_in_place = real; hush(x.sm.cmd_syncall, NS(yes=True, only="", skip="", preview=False), x.config(), "Windows"); same = tree(x.nas / "Game 1") == before
    x.some(); return says == [(0, True, 6, True, [])] * 2 and not known and same and all(e["proved"] and not e["unproved"] for e in x.notes().values()), (says, known, same, x.notes())
check("3 a restore that does not give the same files is found, and the backup is not called damaged", t3)
def t4():
    x = full("four"); (x.folder("Game 1") / "Current" / "slot.sav").write_text("fell over"); code, _ = x.some(); n = x.notes(); return code == 2 and n["Game 1"]["bad"] and not n["Game 1"].get("proved") and all(n[k]["proved"] for k in NAMES if k != "Game 1"), n
check("4 a damaged backup is damaged, not tried", t4)
def t5():
    x = full("five"); sm, real = x.sm, x.sm.put_in_place; out = {}; f = x.folder("Game 1"); cur = f / "Current" / "slot.sav"
    def during(what):
        def put(copy, target): what(); return real(copy, target)
        sm.put_in_place = put
        try: return x.prove("Game 1")
        finally: sm.put_in_place = real
    def cut(copy, target): return None
    def upload(): (f / sm.PUSH_MARKER).write_text("{}")
    sm.put_in_place = lambda c, t: upload(); out["upload"] = x.prove("Game 1"); (f / sm.PUSH_MARKER).unlink(); sm.put_in_place = real
    def newer(): cur.write_text("a newer save"); m = sm.read_meta(f); m["digest"] = sm.folder_digest(sm.list_files(f / "Current", [], [])); sm.write_json_atomic(f / "meta.json", m)
    out["new save"] = during(newer)
    whole = sm.copy_whole; n = []
    def gone(a, b):
        n.append(1)
        if len(n) > 1: raise OSError(64, "The network name is gone")
        return whole(a, b)
    sm.copy_whole = gone; out["NAS"] = x.prove("Game 1"); sm.copy_whole = whole
    disk = shutil.disk_usage; shutil.disk_usage = lambda p: NS(total=9, used=9, free=100)
    try: out["disk"] = x.prove("Game 1")
    finally: shutil.disk_usage = disk
    most, sm.DRILL_MAX_BYTES = sm.DRILL_MAX_BYTES, 10; out["big"] = x.prove("Game 1"); sm.DRILL_MAX_BYTES = most
    unsure = all(state == "unsure" and why for state, why in out.values()); lists = sm.list_files; stranger = x.local / "stranger"; stranger.write_text("out of here"); sm.list_files = lambda *a: {"../../up.sav": stranger, "a.sav": stranger}
    try: up = x.prove("Game 1")
    finally: sm.list_files = lists
    return unsure and "too big" in out["big"][1] and "no room" in out["disk"][1] and up[0] == "wrong" and "leads out" in up[1] and x.left() == [] and not list(w.rglob("up.sav")), (out, up, x.left())
check("5 what is not certain is not called wrong; no file leaves the test folder", t5)
def t6():
    x = full("six"); code = f"import sys, os; sys.path[:0] = [{str(x.d)!r}, {str(Path(__file__).parent)!r}]; import tempfile; tempfile.tempdir = {str(temp)!r}; from common import load; from pathlib import Path; sm = load(Path({str(x.d)!r}), 'cut'); import healthcheck as h; sm.put_in_place = lambda *a: os._exit(9); h.prove(sm, Path({str(x.folder('Game 1'))!r}))"
    ran = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True); left = x.left(); old = time.time() - 90000
    for name, mark in (("gsm-proof-mine", False), ("gsm-proof-a b", True), ("other", True), ("gsm-proofs", True)): (temp / name / "save").mkdir(parents=True); (temp / name / "save" / "keep").write_text("x"); (temp / name / ".gsm-proof").write_text("") if mark else None; os.utime(temp / name, (old, old))
    (temp / "gsm-proof-new").mkdir(); (temp / "gsm-proof-new" / ".gsm-proof").write_text(""); x.prove("Game 1"); early = x.left(); os.utime(temp / left[0], (old, old)); inner = next((temp / left[0]).rglob("*.gsm-part")); x.prove("Game 1"); late = x.left()
    for name in late: shutil.rmtree(temp / name)
    others = sorted(["gsm-proof-mine", "gsm-proof-a b", "other", "gsm-proofs", "gsm-proof-new"]); return ran.returncode == 9 and len(left) == 1 and early == sorted(others + left) and late == others, (ran.returncode, ran.stderr[-300:], left, early, late)
check("6 what a power cut left goes a day later, nothing else", t6)
def t7():
    x = full("seven"); x.some(); [x.note(n, proved=ago(5)) for n in NAMES]; x.note("Game 3", proved=ago(31)); text = x.some()[1]; again = "1 of them put back" in text and x.notes()["Game 3"]["proved"] > ago(1) and x.notes()["Game 2"]["proved"] < ago(4)
    [x.note(n, proved="") for n in NAMES]; g = json.loads((x.d / "Games.json").read_text()); g["Settings"]["ProveRestores"] = False; (x.d / "Games.json").write_text(json.dumps(g)); off = x.some()[1]; none = not any(e["proved"] for e in x.notes().values()); g["Settings"].pop("ProveRestores"); (x.d / "Games.json").write_text(json.dumps(g))
    few = x.some(games=2)[1]; [x.note(n, proved="") for n in NAMES]; small = x.some(size=1)[1]; y = full("sevendeck", plat="SteamDeck"); deck_ = y.some()[1]
    return again and none and "put back" not in off and "2 of them put back" in few and "1 of them put back" in small and "6 backup(s)" in deck_ and "put back" not in deck_ and not any(e.get("proved") for e in y.notes().values()), (text, off, few, small, deck_)
check("7 once a month, only on the PC, off is off, within the limits", t7)
def t8():
    x = full("eight"); used = []
    for name in ("apply_restore", "restore_version", "do_pull", "note_recent", "set_base", "note_conflict", "renew_local_backup", "step_now", "note_undo", "note_half_way", "after_put", "backup_one_game", "push_to_nas", "mark_busy"):
        assert hasattr(x.sm, name), name; setattr(x.sm, name, lambda *a, _n=name, **k: used.append(_n) or 1 / 0)
    code, text = x.some(); return code == 0 and not used and "6 of them put back" in text, (code, text, used)
check("8 it uses nothing that changes a save, a note or a version", t8)
def t9():
    x = full("nine"); asked = []
    def after(n): asked.clear(); return lambda: asked.append(1) or ("game3" if len(asked) > n else None)
    out = []
    for n in range(1, 12):
        x.h.checked_file(x.sm, "PC").unlink(missing_ok=True); before = tree(x.nas); code, text = x.some(opened=after(n)); e = x.notes(); done = [k for k in e if e[k].get("proved")]; out.append(code == 0 and "game3 was started" in text and len(done) == n // 6 and not any(v.get("unproved") for v in e.values()) and x.left() == [] and tree(x.nas) == before)
    ask = x.h.a_game_is_open(x.sm, "Windows"); real = x.pcwatch.running_programs; names = set()
    W = sys.modules["pcwatch"].Watcher; init = W.__init__; W.__init__ = lambda self, sm, plat, **k: init(self, sm, plat, running=lambda: (names, {4242}) if names is not None else 1 / 0, **k)
    try:
        ask = x.h.a_game_is_open(x.sm, "Windows"); nothing = ask(); names.add("game2"); one = ask(); names.clear(); lock = x.d / "State" / "PC-launch-Game 1.lock"; lock.write_text("4242"); two = ask(); lock.unlink(); names = None; three = ask()
    finally: W.__init__ = init
    return all(out) and nothing is None and one == "game2" and "launch" in two and "something" in three, (out, nothing, one, two, three)
check("9 a game that is started stops it at once", t9)
def t10():
    x = full("ten"); sm, h = x.sm, x.h; told = []; info = sm.plog.info; sm.plog.info = lambda text, *a: told.append(text % a if a else text) or info(text, *a); month = lambda: [t for t in told if "backups were put back" in t]; log = lambda: len(month()); x.some(); first = log(); f = x.d / "State" / "PC-proof.json"; f.write_text(json.dumps({"month": "2020-01"})); x.note("Game 5", proved=ago(40)); most, sm.DRILL_MAX_BYTES = sm.DRILL_MAX_BYTES, 10
    x.some(); sm.DRILL_MAX_BYTES = most; second = log(); x.some(); third = log(); x.note("Game 4", unproved="1 of 2 file(s) did not arrive: slot.sav"); line = h.proof_line(sm, "PC", {}); status = hush(sm.cmd_status, NS(json=False, problems=False), x.config(), "Windows")[1]; health = hush(h.check_pending, sm, x.config(), "Windows")[1]
    said = []; y = x.pcwatch.Watcher(sm, running=lambda: (set(), {1}), command=lambda *a: 0, notice=lambda *a: said.append(a[-1])); f2 = h.checked_file(sm, "PC"); back_ = lambda: os.utime(f2, (1e9, 1e9)); back_(); y.check_some(time.time()); there = dict(y.troubles); kept = "restore Game 4" in x.pcwatch.read_problems(sm, "PC"); x.note("Game 4", unproved=""); back_(); y.check_some(time.time()); gone = "restore Game 4" not in y.troubles
    parts = (first, second, third) == (0, 1, 1), "5 of 6 backups" in month()[0] and "too big: Game 5" in month()[0] and "5 of 6 backups" in line and "NOT right: Game 4" in line and "too big" not in line, line in status, "5 of 6 backups" in health, "restore Game 4" in there and "The backup itself is right" in there["restore Game 4"]["text"] and kept and gone and any("Game 4" in s for s in said)
    return all(parts), (parts, line, first, second, third, status[-600:], there)
check("10 once a month a sentence; Status, the health check and the watcher tell what did not come back", t10)
def t11():
    x = full("eleven"); drill = lambda n: hush(x.sm.cmd_drill, NS(game=n, count=1), x.config(), "Windows"); x.some(); f = x.h.checked_file(x.sm, "PC"); os.utime(f, (1e9, 1e9)); x.note("Game 0", proved=""); os.utime(f, (1e9, 1e9)); good = drill("Game 0"); kept = abs(f.stat().st_mtime - 1e9) < 3; tried = bool(x.notes()["Game 0"]["proved"])
    m = x.folder("Game 1") / x.sm.PUSH_MARKER; m.write_text("{}"); (x.folder("Game 1") / "Current" / "slot.sav").write_text("half"); sending = drill("Game 1"); m.unlink(); bad = drill("Game 1"); three = hush(x.sm.cmd_drill, NS(game=None, count=3), x.config(), "Windows")[1]
    return good[0] == 0 and "PASS  Game 0" in good[1] and kept and tried and sending[0] == 0 and "SKIP  Game 1" in sending[1] and bad[0] == 1 and "FAIL  Game 1" in bad[1] and "run  repair" in bad[1] and three.count("Game ") == 3 and x.left() == [], (good, kept, tried, sending, bad, three)
check("11 the restore drill by hand", t11)
def t12(): x = rig("twelve", [{"Name": "Odd", **{k: fwd(temp) for k in place("a", "b")}}, {"Name": "Game", **place("twelve", "live/Game")}]); x.play("Game", {"a.sav": "x"}); before = x.left(); text = x.some()[1]; return "put back" not in text and x.left() == before == [] and "save folder" in x.notes()["Game"]["untried"], (text, x.notes())
check("12 never inside a save folder", t12)
def t13(): x = rig("thirteen"); keys = [i[2] for i in x.sm.SETTING_ITEMS]; item = x.sm.SETTING_ITEMS[keys.index("ProveRestores")]; return keys.index("ProveRestores") > keys.index("HoldSmallerSave") and item[0].startswith("PC:") and x.sm.setting_default(item[4]) is True and "ProveRestores" in x.sm.KNOWN_SETTING_KEYS, item
check("13 the setting", t13)
print("\n".join(res))
