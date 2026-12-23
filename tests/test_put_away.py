"""15.9.30 checks (TODO 16): put a game away. What and why (made-up devices, saves and NAS in a temporary folder): "Hide" only leaves a game out of the lists of one device; Backup
all and Sync all went on with games you were done with years ago. Now a game can be put away on every device, and taken back; nothing of it is changed or deleted.
1     Put away on the PC: its entry, save and every backup file are the same as before; Backup all and Sync all leave it out and go on with the other games.
2     The Deck knows it after sharing: a newer save on the NAS is not fetched there, and the game is not in its lists.
3     When you play it all the same, the save is backed up as always; "backup <name>" and a group with it work too.
4     Main menu H shows it with [PUT AWAY], A does not. Taken back on the Deck: it is in the lists and in Sync all of both devices again, and the setting is gone.
5     A game that waits for your choice counts as not put away until you have chosen.
6     The game menu: 16 puts it away and takes it back, 16 is in the help."""
import argparse, contextlib, io, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh, next_second
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:600]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
fwd = lambda p: str(p).replace("\\", "/"); NAMES = ["Old", "New"]
book = {"Settings": {"BackupRoots": {"Windows": fwd(nas), "SteamDeck": fwd(nas)}, "FallbackRoots": {"Windows": fwd(w / "localPC"), "SteamDeck": fwd(w / "localDeck")}, "DeviceNames": {"Windows": "PC", "SteamDeck": "Deck"}, "KeepInStep": False, "ConflictPolicy": "Ask"},
        "Games": [{"Name": n, "Category": "Mine", "Source": fwd(w / "savePC" / n), "SourceSteamDeck": fwd(w / "saveDeck" / n)} for n in NAMES]}
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; d.mkdir(); (w / f"local{dev}").mkdir(); [shutil.copy2(f, d) for f in Path(progdir).iterdir() if f.is_file() and f.name != "Games.json"]; (d / "Games.json").write_text(json.dumps(book))
    s = load(d, "taway" + dev); quiet(s); s.make_windows_shortcut = lambda *a: None; s.prompt_choice = lambda *a: None; s.ask = lambda *a: ""; s.launched_by_steam = lambda: False; s.SHARED["platform"] = plat; D[dev] = (s, plat)
sm, P = D["PC"]; deck, Q = D["Deck"]; clock = [time.time() - 90000]
def hush(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()): r = f(*a, **k)
    return r, out.getvalue()
def play(dev, n, text):
    clock[0] += 100
    for f in ("a.sav", "b.sav"): p = w / f"save{dev}" / n / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{text} {f}"); os.utime(p, (clock[0],) * 2)
conf = lambda dev="PC": D[dev][0].load_config(); game = lambda n, dev="PC": next(g for g in conf(dev)["Games"] if g["Name"] == n)
share = lambda dev: hush(D[dev][0].share_settings, conf(dev)["Settings"], D[dev][1], interactive=False, quiet=True)
def after(dev, n): s, p = D[dev]; next_second(); return hush(s.post_game_backup, game(n, dev), conf(dev)["Settings"], p, dev)[0]
def syncall(dev): s, p = D[dev]; next_second(); r = hush(s.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), conf(dev), p); quiet(s); return r
def backup(dev, n=None): s, p = D[dev]; next_second(); r = hush(s.cmd_backup, argparse.Namespace(game=n, skip=[], platform=None, force_nas=False, dry_run=False), conf(dev), p); quiet(s); return r
word = lambda p: "/".join(sorted({q.read_text().split()[0] for q in Path(p).rglob("*.sav")})) if Path(p).exists() else None
on_nas = lambda n: word(nas / n / "Current"); live = lambda dev, n: word(w / f"save{dev}" / n)
listed = lambda dev: [g["Name"] for g in D[dev][0].available_games(conf(dev)["Games"], conf(dev)["Settings"], D[dev][1])]
content = lambda *fs: {str(p): p.read_bytes() for f in fs for p in sorted(f.rglob("*")) if p.is_file()}
share("PC"); share("Deck")
for n in NAMES: play("PC", n, "one"); after("PC", n)
syncall("Deck")
def t1():
    entry, old = game("Old"), content(nas / "Old", w / "savePC" / "Old", w / "localPC" / "Old"); said = hush(sm.put_game_away, game("Old"), conf())[0]; same = game("Old") == entry and content(nas / "Old", w / "savePC" / "Old", w / "localPC" / "Old") == old
    for n in NAMES: play("PC", n, "two")
    out = backup("PC")[1]; a = on_nas("Old"), on_nas("New")
    for n in NAMES: play("PC", n, "three")
    syncall("PC"); b = on_nas("Old"), on_nas("New"); return same and listed("PC") == ["New"] and "put away" in out and a == ("one", "two") and b == ("one", "three"), (said, same, listed("PC"), a, b)
check("1 out of the lists, Backup all and Sync all; nothing else changed", t1)
def t2():
    share("Deck"); r = after("PC", "Old"); syncall("Deck"); return r == ("backed_up", "pushed") and on_nas("Old") == "three" and listed("Deck") == ["New"] and (live("Deck", "Old"), live("Deck", "New")) == ("one", "three"), (r, listed("Deck"), live("Deck", "Old"), live("Deck", "New"))
check("2 the Deck leaves it alone as well", t2)
def t3():
    play("PC", "Old", "four"); r = backup("PC", "Old")[0], on_nas("Old"); group = [g["Name"] for g in sm.group_games(conf(), P, "Mine")]; return r == (0, "four") and group == NAMES, (r, group)
check("3 played all the same: backed up, by name and in a group", t3)
def screens(dev, letter):
    s, p = D[dev]; answers = iter([letter, "0", "q", "q"]); s.ask = lambda *a: next(answers, "q"); s.may_leave = lambda *a: True
    try: return hush(s.service_menu, conf(dev), p)[1]
    except StopIteration: return ""
    finally: s.ask = lambda *a: ""
def t4():
    h, a = screens("PC", "h"), screens("PC", "a"); rows = lambda text: [l for l in text.splitlines() if l.strip()[:1].isdigit() and "  Old" in l]; shown = [l.endswith("[PUT AWAY]") for l in rows(h)] == [True] and "All games   (page" in a and not rows(a); share("Deck"); hush(deck.put_game_away, game("Old", "Deck"), conf("Deck"), back=True); share("PC"); lists = listed("PC"), listed("Deck")
    syncall("Deck"); return shown and lists == (NAMES, NAMES) and live("Deck", "Old") == "four" and "PutAway" not in conf()["Settings"] and "PutAway" not in conf("Deck")["Settings"], (shown, [l for l in (h + a).splitlines() if "Old" in l], lists, live("Deck", "Old"), conf()["Settings"].get("PutAway"))
check("4 the list Hidden, and taken back on both", t4)
def t5():
    hush(sm.put_game_away, game("Old"), conf()); a = listed("PC"); sm.note_conflict("PC", "Old", "changed on both devices"); b = listed("PC"); sm.note_conflict("PC", "Old", None); c = listed("PC"); hush(sm.put_game_away, game("Old"), conf(), back=True); return (a, b, c) == (["New"], NAMES, ["New"]), (a, b, c)
check("5 a waiting choice brings it back until you chose", t5)
def t6():
    c = conf(); seen = []
    for _ in range(2):
        answers = iter(["16", "", "0"]); sm.ask = lambda *a: next(answers, "0"); out = hush(sm.game_menu, next(g for g in c["Games"] if g["Name"] == "Old"), c, P)[1]; seen.append((listed("PC"), "is put away" in out, "is back in" in out))
    return seen == [(["New"], True, False), (NAMES, False, True)] and 16 in sm.GAME_HELP, seen
check("6 the game menu", t6)
print("\n".join(res))
