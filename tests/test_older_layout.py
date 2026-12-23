"""15.9.15 checks (TODO 335): files of an older layout beside the folders of a game with several save places. What and why (made-up devices, saves and NAS in a
temporary folder): a whole emulator is backed up as one folder for each place (memory cards, save states). Before, the cards lay directly in the backup; on the
user's NAS some still do. No backup counts them, so its record is right, but "does the copy hold what its record says?" did count them: Restore and a
fetch refused the copy as cut off, and verify, repair --deep and the restore drill called it damaged.
1-2   Restore of the newest backup works, on the screen and in gaming mode; the old files come into no save place.
3     Another device fetches such a copy.
4     When that device sends its own save next, the old files are still on the NAS: nothing is lost.
5-7   verify, repair --deep and the drill call it right.
8     A copy that really lacks a file, or holds a changed one, is refused as before, with old files beside it or not.
9     A game with one save place: a file that its record does not know is still refused (there it would go into the save)."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/")
NAMES, PLAIN = ["Alpha", "Bravo", "Charlie", "Delta", "Echo"], "Plain"
place = lambda dev, g, l="": w / f"save{dev}" / g / (l or "x")
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); (w / f"local{dev}").mkdir(); key = "Source" + ("" if plat == "Windows" else plat)
    games = [{"Name": g, "Locations": [{"Type": l, key: fwd(place(dev, g, l))} for l in ("Cards", "States")]} for g in NAMES] + [{"Name": PLAIN, key: fwd(place(dev, PLAIN))}]
    (d / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "BackupRoots": {plat: fwd(nas)}, "FallbackRoots": {plat: fwd(w / f"local{dev}")}}, "Games": games}))
    sm = load(d, "tlay" + dev); quiet(sm); sm.make_windows_shortcut = lambda *a: None; D[dev] = (sm, plat)
sm, plat = D["PC"]; sys.path.insert(0, str(w / "PC")); import healthcheck
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): x = f(*a, **k)
    return x, out.getvalue()
clock = [time.time() - 100000]
def play(dev, g, text):
    clock[0] += 100
    for l in ("Cards", "States") if g != PLAIN else ("",):
        p = place(dev, g, l) / f"{l or 'a'}.sav"; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{text} {l}"); os.utime(p, (clock[0],) * 2)
rd = lambda p: {q.relative_to(p).as_posix(): q.read_text() for q in sorted(Path(p).rglob("*")) if q.is_file()} if Path(p).exists() else {}
live = lambda dev, g: rd(w / f"save{dev}" / g)
game = lambda dev, g: next(x for x in D[dev][0].load_config()["Games"] if x["Name"] == g)
def after(dev, g): s, p = D[dev]; return hush(s.post_game_backup, game(dev, g), s.load_config()["Settings"], p, dev)[0]
def syncall(dev, g): s, p = D[dev]; out = hush(s.cmd_syncall, argparse.Namespace(yes=True, only=g, skip="", preview=False), s.load_config(), p); quiet(s); return out
folder = lambda g: sm.game_dir(nas, g)
OLD = "old card.mcd"
def ready(g):
    """'one' on the PC and on the NAS, a card of the older layout beside its folders; then the PC's save is another one."""
    play("PC", g, "one"); after("PC", g); (folder(g) / "Current" / OLD).write_text("from an older layout"); return live("PC", g)
def restore_screen(g):
    answers = lambda q: "1" if q.startswith("Choose") else "YES" if q.startswith("Type YES") else "n"; real, sm.ask = sm.ask, answers
    try: return hush(sm.cmd_restore, argparse.Namespace(game=g), sm.load_config(), plat)
    finally: sm.ask = real
def t1():
    one = ready("Alpha"); play("PC", "Alpha", "two"); code, text = restore_screen("Alpha"); return code == 0 and live("PC", "Alpha") == one, (code, live("PC", "Alpha"), text[-200:])
check("1 Restore puts back a copy with files of an older layout beside it", t1)
def t2():
    one = ready("Bravo"); play("PC", "Bravo", "two"); (said, _) = hush(sm.restore_version, game("PC", "Bravo"), folder("Bravo") / "Current", sm.load_config(), plat); return str(said).startswith("Done") and live("PC", "Bravo") == one, said
check("2 the same in gaming mode", t2)
def t3(): one = ready("Charlie"); syncall("Deck", "Charlie"); return live("Deck", "Charlie") == one, live("Deck", "Charlie")
check("3 another device fetches it", t3)
def t4():
    play("Deck", "Charlie", "deck"); after("Deck", "Charlie"); vs = [rd(v) for v in (folder("Charlie") / "Versions").iterdir()]
    now = rd(folder("Charlie") / "Current"); return {k: v for k, v in now.items() if k != OLD} == live("Deck", "Charlie") and any(OLD in v for v in vs + [now]), (now, vs)
check("4 when that one sends its save, the old files are still on the NAS", t4)
def t5(): real, sm.ask = sm.ask, lambda *a: "Alpha"; code, text = hush(healthcheck.verify, sm, sm.load_config(), plat); sm.ask = real; return "files differ" not in text and "Checking 1 " in text, text
check("5 verify calls it right", t5)
def t6(): ready("Echo"); play("PC", "Echo", "else"); found = sm.find_repairs(sm.load_config(), plat, True); return [i for i in found or [] if i["game"] == "Echo"] == [], found
check("6 repair --deep calls it right", t6)
def t7(): code, text = hush(sm.cmd_drill, argparse.Namespace(game="Echo", count=1), sm.load_config(), plat); return code == 0 and "PASS" in text, text
check("7 the restore drill calls it right", t7)
def t8():
    ready("Delta"); play("PC", "Delta", "two"); now = live("PC", "Delta"); card = folder("Delta") / "Current" / "Cards" / "Cards.sav"; text = card.read_text(); said = []
    for harm in (lambda: card.write_text("??"), card.unlink): harm(); sm._HASH_CACHE.clear(); said.append(hush(sm.restore_version, game("PC", "Delta"), folder("Delta") / "Current", sm.load_config(), plat)[0])
    (folder("Delta") / "Current" / OLD).unlink(); said.append(hush(sm.restore_version, game("PC", "Delta"), folder("Delta") / "Current", sm.load_config(), plat)[0]); return said == [sm.NOT_WHOLE] * 3 and live("PC", "Delta") == now, said
check("8 a copy that is really not whole is refused", t8)
def t9(): ready(PLAIN); play("PC", PLAIN, "two"); now = live("PC", PLAIN); said = hush(sm.restore_version, game("PC", PLAIN), folder(PLAIN) / "Current", sm.load_config(), plat)[0]; return said == sm.NOT_WHOLE and live("PC", PLAIN) == now, said
check("9 one save place: a file that the record does not know is refused", t9)
print("\n".join(res))
