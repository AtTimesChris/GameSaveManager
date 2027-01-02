"""
16.11  Two different saves of PCSX2's cards could not be chosen between in the panel (2027-01-02): the page needed more than 100 seconds and the panel gave up after 20. A card stands in a
link for each of its games (13), and the whole card on the NAS was read for each of them, one small file after the other; Sync all did the same twice. Made-up folders only.
What and why:
1   several_at_a_time: the same answers in the same order, slow or fast; fast answers stay one after another; the first error comes out
2   list_files: the same list in the same order from a slow place as from a fast one, also with a folder that may not be read; and it is really quicker there
3   folder_digest: the same fingerprint from a slow place
4   only_left_out with 13 links that have one rule: two different saves are known after a few files of the NAS; the same save but for the emulator's own file is still seen as the same; a
    difference in the file written longest ago is found as well; another rule in a later link still counts
5   When a PS2 save was written, by the card itself: a card that is a folder (PCSX2's index, clock of Japan) and a card in one file; no index or a broken one = not known
6   The comparison shows that date for each save that differs, with the card it is on when there are two; nothing is called furthest by it, and words that are the same on both sides are left out
7   nearby / reading_room: the same bytes and dates; few files or a very large save stay where they are; the folder is gone afterwards, also after an error; an old one is cleared away, a new one not
8   The window waits two minutes for a page with a choice and 20 seconds for any other; the Deck's half has the same rule
What should happen: as above."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
import struct, tempfile, threading
from pathlib import Path
sys.path.insert(0, str(progdir)); import deckpanel as dp, pcpanel as pp, instep, memcards, saveread, solving
src = (Path(__file__).parent / "test_1560.py").read_text(encoding="utf-8"); exec(src[src.index("def ps2(games"):src.index("def icon(")])
sm = Lab("read").pc.sm
class swap:
    def __init__(self, thing, **new): self.thing, self.new = thing, new
    def __enter__(self): self.was = {k: getattr(self.thing, k) for k in self.new}; [setattr(self.thing, k, v) for k, v in self.new.items()]
    def __exit__(self, *a): [setattr(self.thing, k, v) for k, v in self.was.items()]
def icon(text): b = bytearray(964); b[:4] = b"PS2D"; b[0xc0:0xc0 + len(text)] = text.encode(); return bytes(b)
def many(folder, folders=30):
    for i in range(folders): p = folder / f"t{i:02}" / "data" / "save.bin"; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b"%d" % i * 50); os.utime(p, (1_600_000_000 + i,) * 2)
    return folder

def t1():
    threads = set()
    def work(n, wait): threads.add(threading.get_ident()); time.sleep(wait); return n * n
    fast = sm.several_at_a_time(lambda n: work(n, 0), range(40)); one = len(threads); slow = sm.several_at_a_time(lambda n: work(n, 0.03), range(40)); more = len(threads)
    def bad(n): time.sleep(0.02); return 1 // (n - 9)
    try: sm.several_at_a_time(bad, range(40)); error = ""
    except ZeroDivisionError as e: error = "came out"
    return fast == slow == [n * n for n in range(40)] and one == 1 and more > 4 and error and sm.several_at_a_time(work, []) == [], (one, more, error)
check("1 several at a time", t1)
def t2():
    a = many(w / "emu"); plain, real = sm.list_files(a, [], []), os.scandir; asked = []
    def slow(p): asked.append(1); time.sleep(0.03); return real(p)
    with swap(os, scandir=slow): began = time.perf_counter(); got = sm.list_files(a, [], []); took = time.perf_counter() - began
    def shut(p):
        if str(p).endswith("t03"): raise PermissionError("no")
        return real(p)
    with swap(os, scandir=shut): less = sm.list_files(a, [], [])
    def gone(p):
        if str(p).endswith("t09"): raise OSError("the NAS dropped")
        return slow(p)
    with swap(os, scandir=gone):
        try: sm.list_files(a, [], []); error = ""
        except OSError as e: error = str(e)
    return list(got.items()) == list(plain.items()) and len(got) == 30 and len(asked) >= 61 and took < 0.03 * 61 * 0.7 and set(plain) - set(less) == {"t03/data/save.bin"} and error == "the NAS dropped", (len(got), took, error)
check("2 the list of files", t2)
def t3():
    a = many(w / "emu3"); files = sm.list_files(a, [], []); plain, real = sm.folder_digest(files), sm.file_hash
    def slow(p): time.sleep(0.02); return real(p)
    with swap(sm, file_hash=slow): got = sm.folder_digest(files)
    return got == plain == sm.digest_of({n: real(p) for n, p in files.items()}), got
check("3 the same fingerprint", t3)
def t4():
    nas, here = w / "n4" / "NAS", w / "n4" / "card"; out = {}
    def fill(folder, late="same", early="same", index="1"):
        for i in range(40):
            p = folder / f"G{i:02}" / "data.bin"; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(late if i == 39 else early if i == 0 else f"save {i}"); os.utime(p, (1_600_000_000 + i * 100,) * 2)
            (folder / f"G{i:02}" / "_pcsx2_index").write_text(index)
    def ask(rules, **there):
        shutil.rmtree(w / "n4", ignore_errors=True); fill(here); fill(nas / "Current", **there); read, real = [], sm.file_hash
        def count(p):
            if str(nas) in str(p): read.append(p)
            return real(p)
        with swap(sm, step_groups_of=lambda *a: [{"exclude": r} for r in rules], get_roots=lambda *a: (None, None), file_hash=count): return instep.only_left_out(sm, {"Name": "Cards", "Source": str(here)}, {}, "Windows", nas), len(read)
    rule = [["_pcsx2_*", "*/_pcsx2_*"]]
    out["different"] = ask(rule * 13, late="else"); out["the same"] = ask(rule * 13, index="2"); out["an old file"] = ask(rule * 13, early="else"); out["another rule"] = ask([["nothing"]] + rule, index="2"); out["no rule for it"] = ask([["nothing"]], index="2")
    return not out["different"][0] and out["different"][1] <= 4 and out["the same"] == (True, 40) and not out["an old file"][0] and out["another rule"][0] and not out["no rule for it"][0], out
check("4 one look at the card", t4)
WHEN = 1_700_000_000 // 60 * 60
def folder_card(root, name, text, when, more=b"", index=None):
    p = root / name; p.mkdir(parents=True, exist_ok=True); (p / "icon.sys").write_bytes(icon(text)); (p / "data0").write_bytes(b"data" * 50 + more)
    (p / "_pcsx2_index").write_text(f"{{$ROOT: {{timeCreated: 1600000000,timeModified: {when + 32400}}},data0: {{order: 1,timeCreated: 1600000000,timeModified: {when + 32400 - 5}}}}}" if index is None else index); return root
def t5():
    a = folder_card(w / "c5" / "Card.ps2", "BASLUS-20001HERO", "Hero", WHEN); got = [(s.saved, s.card) for s in memcards.saves(sm.list_files(a.parent, [], []))]
    out = []
    for n, text in enumerate(("", "{$ROOT: {", "timeModified: x")): b = folder_card(w / f"c5{n}" / "Card.ps2", "BASLUS-20001HERO", "Hero", 0, index=text); out.append(memcards.saves(sm.list_files(b.parent, [], []))[0].saved)
    raw = ps2({"BASLUS-20001HERO": {"icon.sys": icon("Hero"), "data0": b"x" * 900}}); at = raw.index(b"data0\0") - 64; raw = bytearray(raw); raw[at + 24:at + 32] = memcards.ps2_date(WHEN); one = w / "c5f" / "Mcd001.ps2"; one.parent.mkdir(); one.write_bytes(raw)
    file = memcards.saves({"Mcd001.ps2": one})[0]
    return got == [(WHEN, "Card.ps2")] and out == [0, 0, 0] and (file.saved, file.card) == (WHEN, "Mcd001.ps2") and len(file) == 4, (got, out, file.saved, file.card)
check("5 the date on the card", t5)
def t6():
    got = {}
    for side, when, more in (("a", WHEN, b"1"), ("b", WHEN - 7200, b"2")):
        for card in ("One.ps2", "Two.ps2"): folder_card(w / "c6" / side / card, "BASLUS-20001HERO", "Hero", when, more if card == "Two.ps2" else b"")
        folder_card(w / "c6" / side / "One.ps2", "BASLUS-20002CALM", "Calm", WHEN)
    data = saveread.compare_copies(sm, {"Name": "Cards"}, [sm.list_files(w / "c6" / s, [], []) for s in "ab"], ["This PC", "Deck"]); rows = {r["label"]: r for r in data["rows"]}; mine = [r for r in rows if r.endswith(": saved")]
    cells = [[c if isinstance(c, str) else c["text"] for c in r["cells"]] for r in saveread.compare_cells(sm, data) if r.get("cells")]; line = next((c for c in cells if c[0].endswith(": saved")), None)
    same = saveread.compare_copies(sm, {"Name": "Cards"}, [sm.list_files(w / "c6" / "a", [], [])] * 2, ["x", "y"])
    return len(mine) == 1 and "Two.ps2" in mine[0] and not rows[mine[0]]["best"] and data["best"] is None and line[1:] == [sm.format_time(WHEN), sm.format_time(WHEN - 7200)] and not any(c[1] == c[2] and "save" in c[0] and not c[0].startswith("Memory") and "2" in c[0] for c in cells if len(c) == 3) and not any(r["label"].endswith(": saved") for r in same["rows"]), (mine, cells, data["best"])
check("6 the date in the comparison", t6)
def t7():
    files = sm.list_files(many(w / "c7"), [], []); out = {}
    with solving.reading_room() as room:
        near = solving.nearby(sm, files, room); out["the same"] = list(near) == list(files) and all(near[n] != files[n] and near[n].read_bytes() == files[n].read_bytes() and abs(near[n].stat().st_mtime - files[n].stat().st_mtime) < 2 for n in files)
        few = dict(list(files.items())[:3]); out["few"] = solving.nearby(sm, few, room) is few
        with swap(solving, NEAR_MOST=10): out["large"] = solving.nearby(sm, files, room) is files
    out["gone"] = not room.exists()
    try:
        with solving.reading_room() as room: raise OSError("x")
    except OSError: out["after an error"] = not room.exists()
    old, new = (Path(tempfile.mkdtemp(prefix=solving.ROOM)) for _ in "ab"); os.utime(old, (time.time() - 9000,) * 2)
    with solving.reading_room(): out["left behind"] = not old.exists() and new.exists()
    shutil.rmtree(new); return all(out.values()), out
check("7 read near", t7)
def t8():
    waited = {}
    class Child:
        def __init__(self, words): self.words = words
        def communicate(self, timeout): waited[self.words[-1]] = timeout; return b'{"format": 1}', None
    k = pp.Work(w / "savemanager.py", start=lambda words, out: Child(words))
    for page in ("", "events", "linked", "choice A", "linked B", "fetch C"): k._look(page, k.turn)
    back = {}; exec(dp.BACK_PY[dp.BACK_PY.index("LOOK_SECONDS"):dp.BACK_PY.index("WORK_SECONDS")], back)
    return list(waited.values()) == [20, 20, 20, 120, 120, 120] and (back["LOOK_SECONDS"], back["CHOICE_SECONDS"]) == (20, 120) and "child.communicate(), seconds)" in dp.BACK_PY, waited
check("8 how long the panel waits", t8)
finish()
