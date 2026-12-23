"""15.9.27 checks: a Steam Deck goes from 15.6.0 straight to this version. What and why (made-up devices, saves and NAS in a temporary folder): the Deck stayed on 15.6.0 for
twenty versions and gets the newest one in a single step, with its State folder, settings and backups as they are. Later versions added files that it does not have (versions-sent,
checked, halfway) and reasons and records that it never wrote. The State files here are made by hand in the form in which 15.6.0 left them (looked up by running it); the program
runs as a process of its own, as on the Deck: Status first, then Sync all, twice. The PC runs this version all the time; the NAS is grouped, as the real one.
1     Status on the first start: no error, and no save, backup or note is changed by looking.
2     Sync all: no error. 2a in step stays; 2b the PC's newer save is fetched; 2c a save that waited for the NAS is sent, the PC's older one is kept as a version;
2d    both changed: nothing is replaced, it waits for a choice; 2e a save that 15.6.0 called older than the shared copy is not sent, it goes on waiting;
2f    "keep mine" chosen on 15.6.0 and not sent yet: sent now, the other save is kept as a version; 2g versions that waited here reach the NAS;
2h    a Switch save whose base is from before 15.0 (the emulator's own files counted): the PC's newer save is fetched, no false question.
2i    a game that moved while 15.6.0 fetched the PC's save into the old folder: the save of the new folder is not sent over it unasked (random days, seed 6004).
3     Shared settings: a game and a value changed on the Deck before the upgrade, and a game added on the PC meanwhile: all are there afterwards, on both.
4     Every save there was is still somewhere, and none is mixed. 5 Sync all once more changes nothing. 6 The PC then has the Deck's saves, and no other question.
7     A first upload of the PC that was cut off, for which 15.6.0 then wrote a record: it is not fetched, and the PC makes it whole (random days, seed 22002)."""
import argparse, contextlib, hashlib, io, json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, next_second
from datetime import datetime
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; (nas / "_GameSaveManager").mkdir(parents=True); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:900]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
for name in ("SteamGameId", "SteamAppId", "SteamTenfoot", "SteamGamepadUI"): os.environ.pop(name, None)
fwd = lambda p: str(p).replace("\\", "/"); GAMES = ["Same", "PcNewer", "DeckWaits", "Both", "ToldOlder", "Mine", "Versions", "Switch Old", "Moved"]
(nas / "_GameSaveManager" / "layout.json").write_text(json.dumps({"groups": [["Switch ", "Emu/Switch"]]}))
book = {"Settings": {"BackupRoots": {"Windows": fwd(nas), "SteamDeck": fwd(nas)}, "FallbackRoots": {"Windows": fwd(w / "localPC"), "SteamDeck": fwd(w / "localDeck")},
                     "DeviceNames": {"Windows": "PC", "SteamDeck": "Deck"}, "KeepInStep": False, "VersionCount": 15},
        "Games": [{"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n)} for n in GAMES]}
for dev in ("PC", "Deck"):
    (w / dev).mkdir(); (w / f"local{dev}").mkdir(); (w / dev / "Games.json").write_text(json.dumps(book))
    for f in Path(progdir).iterdir():
        if f.is_file() and f.name != "Games.json": shutil.copy2(f, w / dev / f.name)
sm = load(w / "PC", "tdeckup"); quiet(sm); sm.launched_by_steam = lambda: False; sm.make_windows_shortcut = lambda *a: None; sm.prompt_choice = lambda *a: None; sm.ask = lambda *a: ""
def hush(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
conf = lambda: sm.load_config(); clock = [time.time() - 90000]
def save(folder, text, extra=False):
    clock[0] += 100
    for f in ("a.sav", "b.sav") + (("ExtraData0",) if extra else ()): p = Path(folder) / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{text} {f}"); os.utime(p, (clock[0],) * 2)
def pc(n, text): save(w / "savePC" / n, text, n == "Switch Old"); return hush(sm.post_game_backup, next(g for g in conf()["Games"] if g["Name"] == n), conf()["Settings"], "Windows", "PC")
def share(): return hush(sm.share_settings, conf()["Settings"], "Windows", interactive=False, quiet=True)
def digest(folder):
    """The fingerprint as 15.6.0 made it (before 15.0 with the emulator's ExtraData0 as well)."""
    h = hashlib.sha256()
    for f in sorted(p.relative_to(folder).as_posix() for p in Path(folder).rglob("*") if p.is_file()): h.update(f.encode() + b"\0" + hashlib.sha256((Path(folder) / f).read_bytes()).hexdigest().encode() + b"\n")
    return h.hexdigest()
def local(n, versions=()):
    """A backup on the Deck as 15.6.0 left it."""
    src, g = w / "saveDeck" / n, w / "localDeck" / n; shutil.copytree(src, g / "Current"); now = datetime.now().isoformat(timespec="milliseconds")
    (g / "meta.json").write_text(json.dumps({"game": n, "last_device": "Deck", "platform": "SteamDeck", "source": str(src), "last_backup": now, "newest_save_time": now, "file_count": 2, "digest": digest(src)}, indent=4))
    for name, text in versions: save(g / "Versions" / name, text)

# ---- the story until the upgrade
share(); made = [pc(n, "one") for n in GAMES]
for n in GAMES: shutil.copytree(w / "savePC" / n, w / "saveDeck" / n)
base = {n: digest(w / "saveDeck" / n) for n in GAMES}; shared = sm.shared_folder(book["Settings"], "Windows"); state = w / "Deck" / "State"; (state / "shared-base").mkdir(parents=True)
for f in shared.iterdir():
    if f.is_file() and f.suffix == ".json": shutil.copy2(f, state / "shared-base" / f.name)
next_second()
for n in ("PcNewer", "Both", "ToldOlder", "Mine", "Switch Old", "Moved"): made.append(pc(n, "two"))
next_second(2)                                              # a backup within one second of the other counts as the same moment
for n in ("DeckWaits", "Both", "ToldOlder", "Mine", "Versions"): save(w / "saveDeck" / n, "deck"); local(n, [("2026-12-01__10-00-00__Deck", "earlier")] if n == "Versions" else [])
save(w / "saveDeck" / "Moved", "deck"); local("Moved"); g = w / "localDeck" / "Moved"; shutil.rmtree(g / "Current"); shutil.copytree(w / "localPC" / "Same" / "Current", g / "Current")
b = json.loads((g / "meta.json").read_text()); b.update(source=str(w / "the old place"), digest=base["Moved"], newest_save_time="2026-01-01T10:00:00"); (g / "meta.json").write_text(json.dumps(b)); base["Moved"] = sm.read_meta(nas / "Moved")["digest"]      # fetched into the old place
base["Mine"] = sm.read_meta(nas / "Mine")["digest"]          # the choice made the rejected save the last one in step
(state / "Deck.json").write_text(json.dumps(base, indent=4)); (state / "backup.turn").write_text("")
when = datetime.now().isoformat(timespec="seconds"); (state / "Deck-recent.json").write_text(json.dumps({"DeckWaits": {"when": when, "device": "Deck"}}))
(state / "Deck-conflicts.json").write_text(json.dumps({"ToldOlder": {"why": "older than the shared copy", "when": when}, "Mine": {"why": "you chose this device's save", "keep": "mine", "when": when}}))
b = json.loads((w / "Deck" / "Games.json").read_text()); b["Games"].append({"Name": "DeckAdds", "SourceSteamDeck": fwd(w / "saveDeck" / "DeckAdds")}); b["Settings"]["VersionCount"] = 9; (w / "Deck" / "Games.json").write_text(json.dumps(b))
b = conf(); b["Games"].append({"Name": "PcAdds", "Source": fwd(w / "savePC" / "PcAdds")}); (w / "PC" / "Games.json").write_text(json.dumps(b)); share()

def word(p): x = {q.read_text().split()[0] for q in Path(p).rglob("*") if q.is_file() and q.suffix == ".sav"} if Path(p).exists() else set(); return next(iter(x)) if len(x) == 1 else sorted(x)
at = lambda n: nas / ("Emu/Switch/" if n.startswith("Switch ") else "") / n
def versions(g): return [word(v) for v in sorted((g / "Versions").iterdir())] if (g / "Versions").is_dir() else []
def look(n): return word(w / "saveDeck" / n), word(at(n) / "Current"), versions(at(n))
waits = lambda: {n: e.get("why") for n, e in json.loads((state / "Deck-conflicts.json").read_text()).items() if e.get("keep") != "mine"}
def content(*folders): return {str(p): p.read_bytes() for f in folders for p in sorted(f.rglob("*")) if p.is_file()}
def everything():
    """{(game, save)} of every copy anywhere."""
    x = set()
    for n in GAMES:
        for f in [w / "savePC" / n, w / "saveDeck" / n] + [v for g in (at(n), w / "localPC" / n, w / "localDeck" / n) for v in ([g / "Current"] + (list((g / "Versions").iterdir()) if (g / "Versions").is_dir() else []))]:
            if f.exists(): x.add((n, str(word(f))))
    return x
def deck(*command):
    r = subprocess.run([sys.executable, "-B", str(w / "Deck" / "savemanager.py"), "--os", "SteamDeck", *command], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=120, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return r.returncode, r.stdout + r.stderr
broken = lambda said: "Traceback" in said or (w / "Deck" / "Logs" / "crash.log").exists()
before = everything(); said = {}
def t1():
    old = content(nas / "Same", at("Both"), w / "saveDeck", w / "localDeck"), (state / "Deck.json").read_text(), waits(); code, said[1] = deck("status")
    return code == 0 and not broken(said[1]) and old == (content(nas / "Same", at("Both"), w / "saveDeck", w / "localDeck"), (state / "Deck.json").read_text(), waits()), (made, code, said[1][-600:])
check("1 the first start: Status, nothing is changed", t1)
def t2(): code, said[2] = deck("syncall", "--yes"); return code == 0 and not broken(said[2]), (code, said[2][-800:])
check("2 Sync all without an error", t2)
expect = {"2a in step stays": ("Same", ("one", "one", [])), "2b the PC's newer save is fetched": ("PcNewer", ("two", "two", ["one"])), "2c a waiting save is sent": ("DeckWaits", ("deck", "deck", ["one"])),
          "2d both changed: asks": ("Both", ("deck", "two", ["one"])), "2e told older by 15.6.0: goes on waiting": ("ToldOlder", ("deck", "two", ["one"])),
          "2f keep mine is sent": ("Mine", ("deck", "deck", ["one", "two"])), "2g waiting versions reach the NAS": ("Versions", ("deck", "deck", ["earlier", "one"])), "2h a base from before 15.0": ("Switch Old", ("two", "two", ["one"])), "2i a fetch into the old place of a moved game: asks": ("Moved", ("deck", "two", ["one", "deck"]))}
for title, (n, want) in expect.items(): check(title, lambda: (look(n) == want and (n in waits()) == (n in ("Both", "ToldOlder", "Moved")), (look(n), waits().get(n))))
def names(p): b = json.loads(Path(p).read_text(encoding="utf-8")); return {g["Name"] for g in b["Games"]} == {*GAMES, "DeckAdds", "PcAdds"} and b["Settings"]["VersionCount"] == 9
def t3(): share(); return all(map(names, (w / "Deck" / "Games.json", w / "PC" / "Games.json", shared / "Games.json"))), [[g["Name"] for g in json.loads(p.read_text())["Games"]][-3:] for p in (w / "Deck" / "Games.json", w / "PC" / "Games.json")]
check("3 shared settings of both", t3)
def t4(): now = everything(); return before <= now and not [x for x in now if x[1].startswith("[")], (sorted(before - now), sorted(now - before))
check("4 no save is lost or mixed", t4)
def t5(): a = {n: look(n) for n in GAMES}, waits(); code, said[5] = deck("syncall", "--yes"); return code == 0 and not broken(said[5]) and a == ({n: look(n) for n in GAMES}, waits()), (code, said[5][-600:])
check("5 Sync all once more changes nothing", t5)
def t6():
    hush(sm.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), sm.expand_games(conf(), "Windows"), "Windows"); got = {n: word(w / "savePC" / n) for n in GAMES}
    return got == {"Same": "one", "PcNewer": "two", "DeckWaits": "deck", "Both": "two", "ToldOlder": "two", "Mine": "deck", "Versions": "deck", "Switch Old": "two", "Moved": "two"} and not sm.waiting_conflicts("PC"), (got, sm.waiting_conflicts("PC"))
check("6 the PC gets the Deck's saves", t6)
def t7():
    n = "Adopted"; GAMES.append(n)
    for dev in ("PC", "Deck"):
        f = w / dev / "Games.json"; b = json.loads(f.read_text(encoding="utf-8")); b["Games"].append({"Name": n, "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n)}); f.write_text(json.dumps(b))
    g = nas / n; pc(n, "one"); (g / "Current" / "b.sav").unlink(); (g / "meta.json").write_text(json.dumps({"game": n, "digest": digest(g / "Current"), "adopted_from_v12": True})); m = g / sm.PUSH_MARKER
    m.write_text(json.dumps({"device": "PC"})); os.utime(m, (time.time() - 9000,) * 2); code, out = deck("syncall", "--yes", "--only", n); half = (w / "saveDeck" / n).exists()
    hush(sm.cmd_syncall, argparse.Namespace(yes=True, only=n, skip="", preview=False), sm.expand_games(conf(), "Windows"), "Windows"); whole = sorted(p.name for p in (g / "Current").iterdir()), m.exists(); deck("syncall", "--yes", "--only", n)
    return not half and whole == (["a.sav", "b.sav"], False) and word(w / "saveDeck" / n) == "one" and len(list((w / "saveDeck" / n).iterdir())) == 2, (code, half, whole, look(n), out[-500:])
check("7 half an upload that 15.6.0 took for a save", t7)
print("\n".join(res))
