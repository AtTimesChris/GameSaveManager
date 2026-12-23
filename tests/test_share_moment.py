"""15.9.24 checks: Games.json and the lists are shared by two devices, or by two programs of one device, at the same moment. What and why (made-up entries and NAS in a
temporary folder): sharing looked whether the copy on the NAS was still the one it had read, and then wrote. What the other device saved in between was replaced; at its
next start that device took the missing entry for one that was removed on purpose, and removed it too. The same for Games.json here, changed by you between reading and saving.
1     The Deck adds a game exactly between the PC's look and its writing: after everybody has shared again, both devices and the NAS have both new games.
2     The same with a changed value of one entry.
3     Games.json changes here while it is being shared: the change stays, and reaches the NAS and the Deck.
4     Both devices add games at the same time, again and again (threads): none is lost.
5     A lock left by a device that stopped in the middle is taken over after two minutes; a fresh one is respected: nothing is changed, and the next run does it.
6     An ordinary share leaves no lock behind, also when saving fails."""
import contextlib, io, json, os, shutil, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:500]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
fwd = lambda p: str(p).replace("\\", "/")
base = {"Settings": {"BackupRoots": {"Windows": fwd(nas), "SteamDeck": fwd(nas)}, "DeviceNames": {"Windows": "PC", "SteamDeck": "Deck"}, "VersionCount": 15}, "Games": [{"Name": "Alpha", "Source": "C:/a"}, {"Name": "Beta", "Source": "C:/b"}]}
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; shutil.copytree(progdir, d); (d / "Games.json").write_text(json.dumps(base)); s = load(d, "tshare" + dev); quiet(s); s.launched_by_steam = lambda: False; D[dev] = (s, plat)
sm, P = D["PC"]; shared = lambda: sm.shared_folder(base["Settings"], P)
book = lambda dev: json.loads((w / dev / "Games.json").read_text(encoding="utf-8")); names = lambda b: sorted(g["Name"] for g in b["Games"])
def put(dev, change): b = book(dev); change(b); (w / dev / "Games.json").write_text(json.dumps(b))
add = lambda dev, name: put(dev, lambda b: b["Games"].append({"Name": name, "Source": "C:/" + name}))
out = io.StringIO()
def share(dev): s, plat = D[dev]; return s.share_settings(base["Settings"], plat, interactive=False, quiet=True)
def settle():
    for _ in range(3): share("PC"); share("Deck")
    return names(book("PC")), names(book("Deck")), names(json.loads((shared() / "Games.json").read_text(encoding="utf-8")))
share("PC"); share("Deck"); share("PC"); left = lambda: [p.name for p in shared().iterdir() if "lock" in p.name]
def between(what, run):
    real, once = sm._nas_copy_still, []
    def look(path, seen):
        x = real(path, seen)
        if path.name == "Games.json" and not once: once.append(1); what()
        return x
    sm._nas_copy_still = look
    try: run()
    finally: sm._nas_copy_still = real
    return len(once)
def t1(): add("PC", "PcGame"); add("Deck", "DeckGame"); did = between(lambda: share("Deck"), lambda: share("PC")); a = settle(); want = ["Alpha", "Beta", "DeckGame", "PcGame"]; return did == 1 and list(a) == [want] * 3, (did, a)
check("1 two new games at the same moment: both stay, everywhere", t1)
def value(dev, name, v): put(dev, lambda b: next(g for g in b["Games"] if g["Name"] == name).update(Source=v))
def t2():
    value("PC", "Alpha", "D:/a"); value("Deck", "Beta", "D:/b"); between(lambda: share("Deck"), lambda: share("PC")); settle(); got = [[g["Source"] for g in book(dev)["Games"] if g["Name"] in ("Alpha", "Beta")] for dev in ("PC", "Deck")]
    return got == [["D:/a", "D:/b"]] * 2, got
check("2 two changed values at the same moment", t2)
def t3():
    add("Deck", "FromDeck"); share("Deck"); real, once = sm.merge3, []
    def merge(*a):
        if a[3] == [] and not once: once.append(1); add("PC", "JustNow")
        return real(*a)
    sm.merge3 = merge
    try: share("PC")
    finally: sm.merge3 = real
    mid = names(book("PC")); a = settle(); return "JustNow" in mid and all({"JustNow", "FromDeck"} <= set(x) for x in a), (mid, a)
check("3 Games.json changed here while it was shared: the change stays", t3)
def t4():
    def work_(dev):
        for k in range(12): add(dev, f"{dev}{k}"); share(dev)
    ts = [threading.Thread(target=work_, args=(dev,)) for dev in ("PC", "Deck")]; [t.start() for t in ts]; [t.join() for t in ts]; a = settle(); want = {f"{dev}{k}" for dev in ("PC", "Deck") for k in range(12)}
    return all(want <= set(x) for x in a) and a[0] == a[1] == a[2], [sorted(want - set(x)) for x in a]
check("4 both add games again and again at the same time: none is lost", t4)
def t5():
    lock = shared() / "sharing.lock"; before = names(json.loads((shared() / "Games.json").read_text(encoding="utf-8"))); add("PC", "Waits"); lock.write_text("Deck"); share("PC"); mid = names(json.loads((shared() / "Games.json").read_text(encoding="utf-8")))
    os.utime(lock, (time.time() - 300,) * 2); share("PC"); now = names(json.loads((shared() / "Games.json").read_text(encoding="utf-8"))); return mid == before and "Waits" in now and not left(), (mid == before, "Waits" in now, left())
check("5 a fresh lock is respected, an old one is taken over", t5)
def t6():
    a = left(); add("PC", "Fails"); real = sm._save_shared; sm._save_shared = lambda *x: 1 / 0
    try: share("PC")
    finally: sm._save_shared = real
    b = left(); c = settle(); return not a and not b and "Fails" in c[1], (a, b)
check("6 no lock is left behind", t6)
print("\n".join(res))
