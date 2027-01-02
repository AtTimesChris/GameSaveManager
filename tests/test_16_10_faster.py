"""
16.10  The user waited too long (2027-01-02): a page of the PC's panel took a second, sending one game compared 333, a version of PCSX2 on the NAS took two minutes, and a linked program
that was closed meanwhile waited for it. Made-up devices, games and NAS in a temporary folder; nothing real is touched.
What and why:
1   copy_folder makes the same folder as shutil.copytree: bytes, dates, sub folders, empty folders; one big file and many small ones; tell is called once for each file
2   A file that cannot be copied, among many: the error comes out, and nothing is written any more after it (the caller removes the folder then)
3   Windows refuses to copy the file itself: the ordinary copy does it
4   A backup of many files whose version fails halfway: the save on the NAS is untouched, and what is there of it never has the name of a version (.partial)
5   The button that sends a backup looks at the games that wait and at no other, and sends them
6   The watcher's sync passes over what was in step, and sends what waits; the plain `sync` still looks at every game
7   Two backups of one program, and a linked program is closed during the first: it is brought in step before the second, and everything is on the NAS in the end
8   The same, but the linked program is still open, or its save was written a moment ago: nothing is brought in step between the two backups
9   The overview with all pages gives the same pages as asked for one by one; without the question there are no pages in it (the Deck's page gets what it always got)
10  The window: the first click on a page shows it at once, with " ..." behind its title until the new one is there; a choice is never shown from before; the last pages are there when the
    window opens again; a broken file does no harm
What should happen: as above, and nothing else differs."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
import queue, threading
sys.path.insert(0, str(progdir)); import deckpanel as dp, pcpanel as pp
L1 = Lab("tools"); sm = L1.pc.sm
def many(folder, big=True, number=20):
    for i in range(number): p = folder / f"d{i % 3}" / f"f{i}.bin"; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(bytes([i]) * (i * 100)); os.utime(p, (1_600_000_000 + i, 1_600_000_000 + i))
    (folder / "empty").mkdir(parents=True, exist_ok=True)
    if big: (folder / "big.bin").write_bytes(os.urandom(3 * 1024 * 1024)); os.utime(folder / "big.bin", (1_500_000_000, 1_500_000_000))
    return folder
def picture(folder): return {p.relative_to(folder).as_posix(): (p.read_bytes(), int(p.stat().st_mtime)) if p.is_file() else None for p in folder.rglob("*")}
class swap:
    def __init__(self, thing, **new): self.thing, self.new = thing, new
    def __enter__(self): self.was = {k: getattr(self.thing, k) for k in self.new}; [setattr(self.thing, k, v) for k, v in self.new.items()]
    def __exit__(self, *a): [setattr(self.thing, k, v) for k, v in self.was.items()]

def t1():
    out = []
    for tag, n in (("many", 20), ("few", 3)):
        a = many(w / f"one{tag}", number=n); told = []; sm.copy_folder(a, w / f"two{tag}", lambda: told.append(1)); shutil.copytree(a, w / f"three{tag}")
        out.append((picture(a) == picture(w / f"two{tag}") == picture(w / f"three{tag}"), len(told) == n + 1))
    return all(all(x) for x in out), out
check("1 the same copy", t1)
def t2():
    a = many(w / "bad"); real = shutil.copy2; begun = []
    def no(x, y, **k):
        begun.append(1)
        if str(x).endswith("f2.bin"): raise OSError("the NAS dropped")
        time.sleep(0.02); return real(x, y, **k)
    with swap(shutil, copy2=no):
        try: sm.copy_folder(a, w / "bad2"); error = ""
        except OSError as e: error = str(e)
        one = (len(begun), picture(w / "bad2")); time.sleep(0.3); two = (len(begun), picture(w / "bad2"))
    return error == "the NAS dropped" and one == two and len(begun) < 20, (error, len(begun))
check("2 an error among many", t2)
def t3():
    a = many(w / "refused")
    with swap(sm, copy_by_windows=lambda *x: False): sm.copy_folder(a, w / "refused2")
    gone = sm.copy_by_windows(w / "not there", w / "x"); return picture(a) == picture(w / "refused2") and gone is False and not (w / "x").exists(), gone
check("3 Windows refuses", t3)
def solo(name): return lambda d, lab: {"Name": name, "Process": "bigprog", "Source" + d.key: fwd(lab.base / d.name / name)}
def put(d, name, text, n=12):
    f = d.lab.base / d.name / name; CLOCK.offset += 60
    for i in range(n): p = f / f"s{i:02}.dat"; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{text} {i}"); os.utime(p, (clock(),) * 2)
def on_nas(lab, name): return read(lab.pc.sm.game_dir(lab.nas, name) / "Current").get("s03.dat")
def t4():
    l = Lab("four", extra=(solo("Big A"),)); d = l.pc; put(d, "Big A", "first"); d.backup("Big A"); g = d.sm.game_dir(l.nas, "Big A"); before = read(g / "Current"); kept = sorted(p.name for p in (g / "Versions").glob("*")); put(d, "Big A", "second"); real = shutil.copy2
    def no(x, y, **k):
        if ".partial" in str(y) and "s07" in str(x): raise OSError("dropped")
        return real(x, y, **k)
    with swap(shutil, copy2=no): d.backup("Big A")
    half = [p.name for p in (g / "Versions").glob("*") if p.name not in kept and not p.name.endswith(".partial")]; same = read(g / "Current") == before; d.backup("Big A"); new = [p for p in (g / "Versions").glob("*") if p.name not in kept and not p.name.endswith(".partial")]
    return same and not half and on_nas(l, "Big A") == "second 3" and len(new) == 1 and read(new[0]) == before, (same, half, on_nas(l, "Big A"), new)
check("4 a version that fails halfway", t4)
def waits_two(tag):
    l = Lab(tag, extra=(solo("Big A"), solo("Big B"), solo("Calm"))); d = l.pc
    d.off = True
    for n in ("Big A", "Big B", "Calm"): put(d, n, "first"); d.backup(n)
    d.off = False; CLOCK.offset += 60; d.syncall(); d.syncall(); d.off = True
    for n in ("Big A", "Big B"): put(d, n, "second"); d.backup(n)
    d.off = False; CLOCK.offset += 60; return l, d
def looked(d, do):
    seen, real = [], d.sm.sync_game_folder
    def one(folder, *a, **k): seen.append(folder.name); return real(folder, *a, **k)
    with swap(d.sm, sync_game_folder=one): do()
    return sorted(seen)
def t5():
    import solving; l, d = waits_two("five"); entry = {"game": "Big A", "name": "Big A", "key": "send Big A"}; said = []
    seen = looked(d, lambda: said.append(d.asks_here(lambda: hush(solving.work_send, d.sm, d.conf(), d.plat, entry, None)))); mid = (on_nas(l, "Big A"), on_nas(l, "Big B")); d.syncall()
    import sendwaiting; left = sendwaiting.waiting(d.sm, d.conf()["Settings"], d.plat, "PC", l.nas)
    return seen == ["Big A", "Big B"] and mid[0] == "second 3" and said[0]["ok"] and said[0]["sent"] and on_nas(l, "Big B") == "second 3" and not left, (seen, mid, said, left)
check("5 one game", t5)
def t6():
    l, d = waits_two("six"); seen = looked(d, lambda: d.command("sync", "--quick")); a = on_nas(l, "Big A"), on_nas(l, "Big B"); plain = looked(d, lambda: d.command("sync"))
    return "Calm" not in seen and {"Big A", "Big B"} <= set(seen) and a == ("second 3",) * 2 and "Calm" in plain, (seen, a, plain)
check("6 the watcher's sync", t6)
def meanwhile(tag, still_open=False, just_now=False):
    l = Lab(tag, extra=(solo("Big A"), solo("Big B"))); d = l.pc; [put(d, n, "first") for n in ("Big A", "Big B")]; [d.backup(n) for n in ("Big A", "Big B")]
    d.watcher; real = d.w.command; d.names |= {"bigprog", "lichii"}; d.looks(20); d.did.clear()
    def command(*words):
        if words == ("backup", "Big A"):
            d.play("emu", "played"); CLOCK.offset += 2 if just_now else 40
            if not still_open: d.names.discard("lichii")
        return real(*words)
    d.w.command = command; [put(d, n, "second") for n in ("Big A", "Big B")]; d.names.discard("bigprog"); d.looks(20); order = [" ".join(x) for x in d.did]; i, j = order.index("backup Big A"), order.index("backup Big B"); between = "instep --yes" in order[i:j]
    d.names.clear(); d.looks(900); return l, d, between, order
def t7():
    l, d, between, order = meanwhile("seven"); return between and d.both() == ["played"] * 2 and l.there(GAME) == l.there(PORT) == "played" and on_nas(l, "Big B") == "second 3" and not d.waits(), (between, order, l.now())
check("7 closed meanwhile", t7)
def t8():
    out = [meanwhile("eight" + k, **{k: True}) for k in ("still_open", "just_now")]; return all(not b and d.both() == ["played"] * 2 and l.there(PORT) == "played" for l, d, b, _ in out), [(b, o, l.now()) for l, d, b, o in out]
check("8 not yet", t8)
def t9():
    d = L1.pc; ask = lambda **k: d.asks_here(lambda: hush(dp.look, d.sm, d.plat, **k)); whole = ask(pages=True); pages = whole.pop("pages"); plain = ask()
    return whole == plain and "pages" not in plain and set(pages) == set(pp.KEEPS) - {""} == set(dp.PAGES) - {""} and all(pages[k] == ask(page=k) for k in pages), sorted(pages)
check("9 all pages at once", t9)
def t10():
    try: import tkinter; root = tkinter.Tk()
    except Exception as error: return True, f"skipped: no screen here ({error})"
    class Still:
        busy = others = ""; far = None
        def __init__(self): self.found, self.looks = queue.Queue(), []
        def read_far(self): return False
        def look(self, p): self.looks.append(p)
    def words(x): return ([x["text"]] if isinstance(x, tkinter.Label) else []) + [t for c in x.winfo_children() for t in words(c)]
    data = lambda title, text: {"format": 1, "title": title, "rows": [{"text": text}]}; file = w / "kept.json"; got = {}; area = (0, 0, 900, 900)
    root.withdraw(); k = Still(); p = pp.Panel(root, k, None, area, file); got["empty"] = "Looking ..." in words(p.body)
    p.take("", {**data("", "Home row"), "progress": {"what": "x"}, "pages": {"linked": data("Linked games", "Old link"), "choice x": data("No", "no"), "events": {"error": "no"}}}); p.draw(); got["home"] = "Home row" in words(p.body) and "Game Save Manager" in words(p.body)
    p.press(("page", "linked")); on = words(p.body); got["at once"] = "Old link" in on and "Linked games ..." in on and "Looking ..." not in on and k.looks[-1] == "linked"
    p.take("", {**data("", "Home row"), "pages": {"linked": data("Linked games", "Not this one")}}); p.draw(); got["its own look"] = "Old link" in words(p.body)
    p.take("linked", data("Linked games", "New link")); p.draw(); on = words(p.body); got["new"] = "New link" in on and "Linked games" in on
    p.back(); p.press(("page", "events")); got["an error is not kept"] = "Looking ..." in words(p.body); p.back()
    p.press(("page", "choice x")); p.take("choice x", data("Two saves", "A")); p.back(); p.press(("page", "choice x")); got["a choice is new"] = "Looking ..." in words(p.body) and "A" not in words(p.body); root.destroy()
    held = json.loads(file.read_text()); got["file"] = set(held) == {"", "linked"} and "progress" not in held[""] and not list(w.glob("kept.json.*"))
    root = tkinter.Tk(); root.withdraw(); p = pp.Panel(root, Still(), None, area, file); on = words(p.body); got["again"] = "Home row" in on and "Game Save Manager ..." in on; root.destroy()
    out = []
    for bad in ("{", "[1]", '{"": 3, "linked": {"rows": 1}}'): file.write_text(bad); out.append(pp.read_kept(file))
    got["broken"] = out == [{}] * 3 and pp.read_kept(None) == {} and pp.read_kept(w / "none") == {}
    return all(got.values()), got
check("10 the window", t10)
finish()
