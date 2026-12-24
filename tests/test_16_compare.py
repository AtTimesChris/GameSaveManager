"""16.0 checks: two (or more) saves side by side, also memory cards save by save (TODO 12 of the 16.0 designs; saveread.compare_data, memcards.each_save).
What and why (made-up games, cards and device in temporary folders; nothing real is touched): a memory card was read game by game, with only the best save of each game. A Parasite Eve card with one more
save in it, of less play time, looked "the same" as the card without it: the screen did not name that save, and a device without a history let its newer card go over it. And the Decky panel needs the
comparison as data, with hearts and play time for each slot on both sides.
1     Card A with Parasite Eve 1:36:01, card B the same and a second save of 1:10:00: the screen names the second save with its time and in which card it is, and does not say that they read the same.
2     A save inside a game that is further in one card, less far in the other: no card is called the further one. One of them higher, nothing else: that one is named.
3     A device that lost its notes (a new disk) and whose best save is further went over its own card on the NAS, also when that one has a second save, or a second save that is further. Now it waits for a
      choice (backup, Sync all --yes) and the NAS card stays. When nothing is lost it goes on by itself, as before.
4     The list of versions says which save came, went on or is gone.
5     The same for a PS2 card, for a GameCube card with two files of one game, and for two cards in one save folder. The order in which the files of a folder are listed changes nothing.
6     No false difference: the same card; the same saves in other blocks; a game with one save on each card reads as before; the console's own settings are no save.
7     A damaged card: no lines or an ordinary sentence, never a crash. A card never settles a conflict by itself.
8     Many saves, long names: at most 8 lines of saves and how many more there are, not wider than 84; the number of the save stays readable, and its time too.
9     compare_data of Ocarina of Time (Switch 2): play time and hearts of slot 1 and slot 2 on both sides, the further value marked, and the slot that only one side has. Everything in it fits in JSON.
10    The same as rows of the panel (FORMAT 1 of deckpanel.py), and Parasite Eve too: the second save is "-" on one side and green on the other.
11    Three copies at once (emulator, recomp, NAS): one column each, the further value and the furthest copy are right, whatever the order. Nothing in it knows "the other device".
12    The screen says what the data says, for every kind of save. (That screens of saves that are no cards are letter for letter as before: test_1550, test_1594b, and 18,000 random pairs against the old code.)
13    who made it and when: with `about` two more lines and in the data, without it none.
14    Game menu 14 shows the comparison, as NEEDS YOU does.
15    The question of Sync all has the sentence and the slots that differ, each side with its name.
16    The question before a game starts too. What was read for ConflictPolicy Furthest is not read from the NAS a second time.
17    ConflictPolicy Ask: read once. A NAS that hangs: the question comes after two seconds, without the comparison. A damaged save, or an error in the comparison: the question as it was.
18    Gaming mode: the question for two cards with many saves fits 88 x 30, with the head, the sentence and "Only in".
19    FURTHEST names a second save that not every card has."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import re, struct, threading
H = 3600
def table(seconds, life=24): b = bytearray(0x28 + 4 * 8); b[:4] = b"\4\3\2\1"; struct.pack_into("<I", b, 8, len(b)); struct.pack_into("<8I", b, 0x28, 1, 2, 0xE573F564, int(seconds), 0xFBE01DA1, life, 7, 0xffffffff); return bytes(b)
def zelda(*slots): return {f"slot_{n:02}/progress.sav": table(*s) if isinstance(s, tuple) else s for n, s in enumerate(slots) if s is not None}
def ps1(*saves, first=1):
    """saves: (code, title, bytes): one block each, from block `first`"""
    b = bytearray(131072); b[:2] = b"MC"; b[127] = 0x0e
    for n in range(1, 16): b[n * 128] = 0xa0
    for n, (code, title, *data) in enumerate(saves, start=first):
        e = n * 128; b[e] = 0x51; b[e + 8:e + 10] = b"\xff\xff"; b[e + 10:e + 10 + len(code)] = code.encode(); b[n * 8192:n * 8192 + 2] = b"SC"; b[n * 8192 + 4:n * 8192 + 4 + len(title)] = title.encode()
        for d in data: b[n * 8192 + 200:n * 8192 + 200 + len(d)] = d
    return bytes(b)
def gci(code, name, hearts):
    b = bytearray(64 + 3 * 8192); b[:6] = code.encode(); b[8:8 + len(name)] = name.encode(); struct.pack_into(">H", b, 0x38, 3); b[64:70] = b"A game"; struct.pack_into(">H", b, 64 + 0x2008, hearts * 4); return bytes(b)
def icon(text): b = bytearray(964); b[:4] = b"PS2D"; b[0xc0:0xc0 + len(text)] = text.encode(); return bytes(b)
PE = lambda n, t, where="DAY1 Sewer": (f"BASLUS-0066200000{n}", f"PE-0{n}/{t}/{where}", t.encode())
CRASH = ("BASCUS-9415400219970", "Crash Bandicoot 2", b"1")
ONE, TWO = {"a.mcd": ps1(PE(1, "01:36:01"), CRASH)}, {"a.mcd": ps1(PE(1, "01:36:01"), CRASH, PE(2, "01:10:00", "DAY2 Zoo"))}
dev, sm, pcwatch = device("PC", [{"Name": n, **place("PC", f"live/{n}")} for n in ("Eve", "Eve B", "Eve C", "Zelda", "Zelda B", "Zelda C")], "Windows"); nas, live = w / "PC" / "nas", w / "PC" / "live"
for name in ("saveread", "memcards", "gameids"): sys.modules.pop(name, None)
import saveread as r, memcards, gameids
assert r.__file__.startswith(str(dev)); gameids.name_of = lambda sm, code: ({"SLUS-00662": "Parasite Eve", "BASLUS-20001": "x"}.get(code, ""), ""); sm.also_known = lambda g: ""
sm.launched_by_steam = lambda: False; count = [0]; clock = [time.time() - 90000]
def put(files, at=None, back=False):
    count[0] += 1; clock[0] += 300; home = at or w / "r" / str(count[0]); shutil.rmtree(home, ignore_errors=True); found = {}
    for n, data in (reversed(files.items()) if back else files.items()): p = home / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); os.utime(p, (clock[0],) * 2); found[n] = p
    return found
def screen(a, b, game=None): lines = r.side_by_side(sm, put(a), put(b), ("Left", "Right"), game or {"Name": "Card"}); at = next(n for n, l in enumerate(lines) if l.strip().startswith("=>")); return lines, " ".join(" ".join(lines[at:]).split())
data = lambda a, b, titles=("This Deck", "PC"), about=None: r.compare_data(sm, {"Name": "Card"}, put(a), put(b), titles, about)

def t1():
    out = [screen(ONE, TWO), screen(TWO, ONE)]; row = [next((l for l in lines if "Parasite Eve save 2" in l), "") for lines, _ in out]
    return all("read the same" not in end for _, end in out) and "Not the same: RIGHT has 1 save more." in out[0][1] and "Only in RIGHT: 1 save (Parasite Eve save 2: PE-02/01:10:00/DAY2 Zoo)." in out[0][1] and "Only in LEFT: 1 save (" in out[1][1] \
        and [re.split(r"  +", l.strip()) for l in row] == [["Parasite Eve save 2", "-", "PE-02/01:10:00/DAY2 Zoo"], ["Parasite Eve save 2", "PE-02/01:10:00/DAY2 Zoo", "-"]] and any("SCUS-94154" in l for l in out[0][0]), out
check("1 a second save block is seen, with its time and in which card", t1)
def t2():
    card = lambda *s: {"a.mcd": ps1(*s)}; more = card(PE(1, "03:00:00")); a, b = screen(more, TWO), screen(card(PE(1, "03:00:00"), PE(2, "00:20:00")), card(PE(1, "02:00:00"), PE(2, "01:10:00")))
    c = screen(card(PE(1, "03:00:00"), PE(2, "00:20:00")), card(PE(1, "03:00:00"), PE(2, "01:10:00"))); d = screen(card(PE(1, "03:00:00"), PE(2, "00:20:00")), card(PE(1, "03:00:00"), PE(3, "00:30:00"))); e = screen(card(PE(1, "03:00:00"), PE(2, "02:00:00")), card(PE(1, "01:36:01"), PE(2, "02:00:00")))
    x = r.compare_data(sm, {"Name": "Card"}, put(card(PE(1, "03:00:00"), PE(2, "00:20:00"))), put(card(PE(1, "02:00:00"), PE(2, "01:10:00"))), ("a", "b"))
    return "No copy is further in everything" in b[1] and "Parasite Eve save 2 is further in RIGHT" in b[1] and "Not the same: Parasite Eve save 2 is further in RIGHT." in c[1] and "save 2 is only in LEFT" in d[1] and "save 3 is only in RIGHT" in d[1] \
        and "Probably further: LEFT" in e[1] and "Only in" not in e[1] and x["best"] is None and x["state"] == "split" and "No copy" not in a[1], (a[1], b[1], c[1], d[1], e[1])
check("2 further in one save and not in the other: no card is the further one", t2)
def t3():
    out = {}; g = lambda n: next(x for x in sm.expand_games(sm.load_config(), "Windows")["Games"] if x["Name"] == n); conf = lambda: sm.expand_games(sm.load_config(), "Windows")
    for n, (shared, mine) in {"Eve": (TWO, {"a.mcd": ps1(PE(1, "01:40:00"), CRASH)}), "Eve B": ({"a.mcd": ps1(PE(1, "05:00:00"), PE(2, "03:00:00"))}, {"a.mcd": ps1(PE(1, "06:00:00"), PE(2, "01:00:00"))}), "Eve C": (ONE, {"a.mcd": ps1(PE(1, "01:40:00"), CRASH)})}.items():
        at = sm.game_dir(nas, n); put(shared, at / "Current"); f = sm.list_files(at / "Current", [], []); now = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(clock[0])); (at / "meta.json").write_text(json.dumps({"last_device": "PC", "digest": sm.folder_digest(f), "last_backup": now, "newest_save_time": now}))
        put(mine, live / n); hush(sm.post_game_backup, g(n), conf()["Settings"], "Windows", "PC"); hush(sm.cmd_syncall, argparse.Namespace(yes=True, only=n, skip="", preview=False), conf(), "Windows")
        out[n] = {k: p.read_bytes() for k, p in sm.list_files(at / "Current", [], []).items()} == shared, str((sm.load_conflicts("PC").get(n) or {}).get("why"))
    return out["Eve"][0] and "save 2 is only there" in out["Eve"][1] and out["Eve B"][0] and "save 2 3:00 h against 1:00 h here" in out["Eve B"][1] and out["Eve C"] == (False, "None"), out
check("3 a device without its notes does not put its card over one with a save more", t3)
def t4():
    f = lambda a, b: r.slots_changed(sm, {"Name": "Card"}, put(a), put(b)); on = {"a.mcd": ps1(PE(1, "01:36:01"), CRASH, PE(2, "02:04:55"))}
    out = f(ONE, TWO), f(TWO, on), f(TWO, ONE), f(ONE, ONE), f(ONE, {"a.mcd": ps1(PE(1, "01:40:00"), CRASH)})
    return "Parasite Eve save 2: 1:10 h (was empty)" in out[0] and out[1] == ["Parasite Eve save 2: 2:04:55 (was 1:10 h)"] and "Parasite Eve save 2: gone (was 1:10 h)" in out[2] and out[3] == [] and out[4] == ["Parasite Eve: PE-01/01:40:00/DAY1 Sewer (was PE-01/01:36:01/DAY1 Sewer)"], out
check("4 the versions say which save it is", t4)
def t5():
    folder = lambda *s: {k: v for n, t in s for k, v in {f"Mcd.ps2/BASLUS-20001{n}/icon.sys": icon(f"Quest {t}"), f"Mcd.ps2/BASLUS-20001{n}/data": t.encode()}.items()}
    a = screen(folder(("A", "10:00")), folder(("A", "10:00"), ("B", "04:00"))); b = screen({"USA/a.gci": gci("GZLE01", "one", 5)}, {"USA/a.gci": gci("GZLE01", "one", 5), "USA/b.gci": gci("GZLE01", "two", 3)})
    many = {"1.mcd": ps1(PE(1, "01:00:00")), "2.mcd": ps1(PE(1, "02:00:00"))}; g = {"Name": "Card"}; c = [r.side_by_side(sm, put(many), put(many, back=x), ("a", "b"), g)[-1].strip() for x in (False, True)]; one = screen(many, {"1.mcd": many["1.mcd"]})
    turned = r.compare_data(sm, g, dict(reversed(put(many).items())), put(many), ("a", "b"))
    return "save 2: Quest 04:00" in a[1] and "Only in RIGHT: 1 save (" in a[1] and "3 hearts" in b[1] and "Only in RIGHT: 1 save (" in b[1] and c == ["=> The same save."] * 2 and "Only in LEFT: 1 save" in one[1] and "02:00:00" in one[1] and not any(x["differs"] for x in turned["facts"]), (a, b, c, one, turned["facts"])
check("5 PS2, GameCube, and two cards in one folder", t5)
def t6():
    system = ("BASLUSDATA", "x"); moved = {"a.mcd": ps1(PE(2, "01:10:00", "DAY2 Zoo"), CRASH, PE(1, "01:36:01"), first=5)}; own = {"a.mcd": ps1(PE(1, "01:36:01"), CRASH, ("BADATA-SYSTEM", "Settings", b"other"))}
    a, b, c, d = screen(TWO, TWO), screen(TWO, moved), screen(ONE, own), screen(ONE, {"a.mcd": ps1(PE(1, "02:04:55"), CRASH)}); x = data(TWO, moved)
    return a[1] == "=> The same save." and "The saves on the cards are the same" in b[1] and x["state"] == "same" and x["only"] == [] and not any(row["differs"] for row in x["rows"]) and "Only in" not in c[1] and "Not the same" not in c[1] \
        and "Probably further: RIGHT" in d[1] and "save 1" not in " ".join(d[0]) and "Only in" not in d[1], (a[1], b[1], c[1], d)
check("6 no difference where there is none", t6)
def t7():
    broken = bytearray(TWO["a.mcd"]); broken[3 * 128 + 8:3 * 128 + 10] = b"\x77\x77"; short = {"a.mcd": TWO["a.mcd"][:5000]}; lines = sm.compare_lines({"Name": "Card"}, put(ONE), {"a.mcd": w / "gone"}, ("a", "b"))
    ends = [screen(ONE, x)[1] for x in ({"a.mcd": bytes(broken)}, short, {"a.mcd": bytes(131072)})]; s = [r.settles(sm, {"Name": "Card"}, put(a), put(b)) for a, b in ((ONE, TWO), (TWO, ONE), (ONE, {"a.mcd": ps1(PE(1, "09:00:00"), CRASH)}))]
    return lines == [] and all(e.startswith("=> ") for e in ends) and [x[0] for x in s] == [None] * 3, (lines, ends, s)
check("7 damaged: never a crash; a card never settles", t7)
def t8():
    gameids.name_of = lambda sm, code: ("A Very Long Name of a Game on a Card", ""); many = lambda t: {"a.mcd": ps1(*[(f"BASLUS-0066200000{n:02}", f"PE-{n:02}/{t}:0{n % 10}/DAY{n} Sewer of the city", b"%d" % n) for n in range(12)])}
    try: lines, end = screen(many("01:10"), many("02:20"))
    finally: gameids.name_of = lambda sm, code: ({"SLUS-00662": "Parasite Eve"}.get(code, ""), "")
    rows = [l for l in lines if " save " in l and "=>" not in l and "Only" not in l and "    " not in l[:4]]; return len(rows) == 8 and "  ... and 4 more" in lines and max(map(len, lines)) <= 84 and all(re.search(r"\.\.\. save \d+ ", l) and re.search(r"1:10.*2:20.*<- further", l) for l in rows[1:]), lines
check("8 many saves: it fits, and says how many more", t8)
OOT = zelda((6 * H + 600, 32), (2400, 12)), zelda((7 * H + 2700, 38), (2400, 12), (900, 12))
def t9():
    x = data(*OOT); json.dumps(x); by = {row["label"]: row for row in x["rows"]}; one = data(zelda((H, 12)), zelda((2 * H, 12)))
    return [(k, v["shown"], v["best"]) for k, v in by.items()] == [("Slot 1: play time", ["6:10 h", "7:45 h"], [1]), ("Slot 1: hearts", ["8", "9.5"], [1]), ("Slot 2: play time", ["0:40 h", "0:40 h"], []), ("Slot 2: hearts", ["3", "3"], []),
        ("Slot 3: play time", ["-", "0:15 h"], [1]), ("Slot 3: hearts", ["-", "3"], [1])] and x["best"] == 1 and x["state"] == "further" and not x["probably"] and [s["title"] for s in x["sides"]] == ["This Deck", "PC"] \
        and x["sides"][1]["only"] == 1 and [row["label"] for row in one["rows"]] == ["Play time", "Hearts"], x
check("9 Ocarina of Time: play time and hearts of every slot on both sides", t9)
def t10():
    a, b = r.compare_cells(sm, data(*OOT)), r.compare_cells(sm, data(ONE, TWO)); text = lambda c: c["text"] if isinstance(c, dict) else c; level = lambda c: c.get("level", "") if isinstance(c, dict) else ""
    cells = lambda rows: [[(text(c), level(c)) for c in x["cells"]] for x in rows if x.get("kind") == "cells"]; many = r.compare_cells(sm, data(zelda(*[(H * n + 60, 12) for n in range(9)]), zelda(*[(H * n + 60, 12 + 4 * (n > 1)) for n in range(9)])), most=4)
    return cells(a)[0] == [("", "dim"), ("This Deck", "dim"), ("PC", "dim")] and cells(a)[1][0] == ("Saved", "dim") and cells(a)[2] == [("Slot 1: play time", "dim"), ("6:10 h", ""), ("7:45 h", "ok")] and cells(a)[3] == [("Slot 1: hearts", "dim"), ("8", ""), ("9.5", "ok")] \
        and a[-1]["text"] == "Furthest: PC" and a[-1]["level"] == "ok" and [("Parasite Eve save 2", "dim"), ("-", ""), ("1:10 h", "ok")] in cells(b) and b[-1] == {"text": "Not the same: PC has 1 save more.", "level": "warn", "small": "Only in PC: 1 save (Parasite Eve save 2: PE-02/01:10:00/DAY2 Zoo)."} \
        and {"small": "... and 3 more"} in many and len(cells(many)) == 6 and json.dumps(a + b), (a, b, many)
check("10 the same as rows of the panel", t10)
def t11():
    three = [zelda((5 * H, 20), (H, 12)), zelda((7 * H, 24), (H, 12)), zelda((6 * H, 24), (H, 12))]; names = ["Emulator", "Recomp", "NAS"]; out = []
    for turn in ((0, 1, 2), (1, 0, 2), (2, 0, 1)):
        x = r.compare_copies(sm, {"Name": "Z"}, [put(three[n]) for n in turn], [names[n] for n in turn]); top = x["rows"][0]; out.append((names[turn[x["best"]]], [names[turn[n]] for n in top["best"]], [len(row["shown"]) for row in x["rows"]], len(r.compare_cells(sm, x)[0]["cells"])))
    cards = r.compare_copies(sm, {"Name": "C"}, [put(ONE), put(TWO), put(ONE)], ["A", "B", "C"]); same = r.compare_copies(sm, {"Name": "C"}, [put(ONE)] * 3, ["A", "B", "C"]); other = r.compare_copies(sm, {"Name": "Z"}, [put(three[0]), put(three[1]), put({"x.bin": b"1"})], ["A", "B", "C"])
    tie = r.compare_copies(sm, {"Name": "Z"}, [put(three[1]), put(three[0]), put(dict(three[1], x=b"1"))], ["A", "B", "C"])
    return all(o == ("Recomp", ["Recomp"], [3] * 4, 4) for o in out) and [(o["side"], [s["label"] for s in o["saves"]]) for o in cards["only"]] == [(1, ["Parasite Eve save 2"])] and "B has 1 save more" in cards["verdict"] and same["state"] == "same" and same["same"] == 1 \
        and other["state"] == "other" and other["verdict"].startswith("C: ") and "(A, C)" in tie["verdict"], (out, cards, same["verdict"], other["verdict"], tie["verdict"])
check("11 three copies, whatever the order", t11)
def t12():
    out = []
    for a, b in ((ONE, TWO), OOT, (OOT[1], OOT[0]), (OOT[0], OOT[0]), (zelda((9 * H, 12), (H, 12)), zelda((H, 12), (2 * H, 12))), ({"a.json": b'{"PlayTime": 7200}'}, {"a.json": b'{"PlayTime": 3600}'}), ({"a": b"1"}, {"a": b"2"}), ({"a": b"1"}, {"b": b"1"})):
        f, g = put(a), put(b); x = r.compare_data(sm, {"Name": "Card"}, f, g, ("Left", "Right")); text = " ".join(" ".join(r.side_by_side(sm, f, g, ("Left", "Right"), {"Name": "Card"})).split())
        shown = [s for row in x["facts"] if row["differs"] for s in row["shown"]] + [s for slot in x["slots"] if slot["differs"] for s in slot["shown"]]; miss = [s for s in shown + [x["verdict_raw"], f"{x['same']} the same, {x['different']} different"] if " ".join(s.split()) not in text]
        out.append((x["state"], miss))
    return [o[0] for o in out] == ["unsure", "further", "further", "same", "split", "further", "unread", "other"] and not any(o[1] for o in out), out
check("12 the screen and the data say the same", t12)
def t13():
    about = ({"device": "Deck", "saved": 1.7e9, "backed_up": 1.7e9 + 600}, {"device": "PC"}); lines = sm.compare_lines({"Name": "Card"}, put(ONE), put(TWO), ("Left", "Right"), about); x = data(ONE, TWO, about=about); plain = screen(ONE, TWO)[0]
    at = sm.game_dir(nas, "Eve"); known = sm.about_shared(at); words = [l.split()[:2] for l in lines]
    return ["Made", "on"] in words and ["Backed", "up"] in words and not any("Made on" in l or "Backed up" in l for l in plain) and x["sides"][0]["saved"] == 1.7e9 and x["sides"][1]["saved"] == x["sides"][1]["newest"] and known["device"] == "PC" and known["saved"] and known["backed_up"], (lines, x["sides"], known)
check("13 who and when", t13)

conf = lambda **more: (lambda c: c["Settings"].update(more) or c)(sm.expand_games(sm.load_config(), "Windows"))
def both_changed(n, mine, theirs):
    g = lambda: next(x for x in conf()["Games"] if x["Name"] == n); at = sm.game_dir(nas, n); put(zelda((60, 12)), live / n); hush(sm.post_game_backup, g(), conf()["Settings"], "Windows", "PC")
    put(theirs, at / "Current"); f = sm.list_files(at / "Current", [], []); now = time.strftime("%Y-%m-%dT%H:%M:%S"); (at / "meta.json").write_text(json.dumps({"last_device": "Deck", "digest": sm.folder_digest(f), "last_backup": now, "newest_save_time": now})); put(mine, live / n); return g()
def flat(text): return " ".join(text.split())
SPLIT = zelda((6 * H + 600, 32), (2400, 12)), zelda((7 * H + 2700, 38), (1200, 12)); ROWS = ("Slot 1: play time: 6:10 h (this device), 7:45 h (Deck)", "Slot 1: hearts: 8 (this device), 9.5 (Deck)", "Slot 2: play time: 0:40 h (this device), 0:20 h (Deck)")
def t14():
    g = both_changed("Zelda", *SPLIT); say = ["14", "", "", "0"]; sm.ask = lambda *a: say.pop(0) if say else ""; text = flat(hush(sm.game_menu, g, conf(), "Windows")[1])
    return "7:45 h" in text and "6:10 h" in text and "No copy is further in everything" in text and "N: FROM DECK" in text and "M: MINE, THIS DEVICE" in text and "Newest file" in text, text[-900:]
check("14 'Get the other device's save now' shows both saves first", t14)
def asked(what, n, **more):
    seen = []; sm.prompt_choice = lambda title, text, labels: seen.append(text); c = conf(**more)
    try:
        if what == "all": hush(sm.cmd_syncall, argparse.Namespace(yes=False, only=n, skip="", preview=False), c, "Windows")
        else: sm.LAUNCH_GATE.update(busy=False, abandoned=False); hush(sm.pre_launch_check, next(g for g in c["Games"] if g["Name"] == n), c["Settings"], "Windows", "PC")
    finally: sm.prompt_choice = lambda *a: None
    return flat(seen[0]) if len(seen) == 1 else str(seen)
def t15():
    out = [asked("all", "Zelda", ConflictPolicy=p) for p in ("Furthest", "Ask")]; card = both_changed("Eve C", {"a.mcd": ps1(PE(1, "01:50:00"), CRASH)}, {"a.mcd": ps1(PE(1, "01:50:00"), CRASH, PE(2, "00:30:00", "<b>& DAY"))}); c = asked("all", "Eve C", ConflictPolicy="Ask")
    return all(all(row in t for row in ROWS) and "No copy is further in everything" in t and "is kept in Versions" in t for t in out) and "Deck has 1 save more".upper() in c.upper() and "Parasite Eve save 2: nothing (this device), 0:30 h (Deck)" in c, (out, c)
check("15 the question of Sync all", t15)
def t16():
    both_changed("Zelda B", *SPLIT); text = asked("launch", "Zelda B"); reads, late = [], []; real, short = Path.read_bytes, sm.compare_short; shared = str(sm.game_dir(nas, "Zelda B") / "Current")
    def read(p): (late if reads and reads[-1] == "short" else reads).append(str(p)); return real(p)
    def compare(*a, **k): reads.append("short"); return short(*a, **k)
    Path.read_bytes, sm.compare_short = read, compare
    try: again = asked("launch", "Zelda B")
    finally: Path.read_bytes, sm.compare_short = real, short
    return all(row in text for row in ROWS) and "No copy is further in everything" in text and text == again and any(p.startswith(shared) for p in reads) and not any(p.startswith(shared) for p in late), (text, reads, late)
check("16 the question before a game starts, without a second look at the NAS", t16)
def t17():
    text = asked("launch", "Zelda B", ConflictPolicy="Ask"); real = Path.read_bytes; shared = str(sm.game_dir(nas, "Zelda B") / "Current"); go = threading.Event()
    def slow(p): go.wait(20) if str(p).startswith(shared) else None; return real(p)
    Path.read_bytes = slow; start = time.time()
    try: hangs = asked("launch", "Zelda B", ConflictPolicy="Ask"); took = time.time() - start
    finally: go.set(); Path.read_bytes = real
    broke = r.compare_verdict; r.compare_verdict = lambda *a: 1 / 0
    try: error = asked("launch", "Zelda B", ConflictPolicy="Ask"), asked("launch", "Zelda B")
    finally: r.compare_verdict = broke
    both_changed("Zelda C", zelda(b"\0" * 80), zelda(b"\1" * 80)); junk = asked("launch", "Zelda C")
    return all(row in text for row in ROWS) and took < 10 and all("Slot 1" not in t.replace("slot_", "") or "Slot 1:" not in t for t in (hangs, *error)) and all("Both devices changed this save" in t and "This device (PC)" in t for t in (hangs, junk, *error)), (took, text, hangs, error, junk)
check("17 a NAS that hangs, a damaged save, an error: the question comes", t17)
def t18():
    a, b = ({"a.mcd": ps1(*[(f"BASLUS-0066200000{n:02}", f"PE-{n:02}/{t}:0{n % 10}/DAY{n} Sewer of the city", b"%d" % n) for n in range(k)])} for t, k in (("01:10", 9), ("02:20", 12)))
    both_changed("Eve", b, a); primary = nas; state, details = sm.analyze_for_pull(next(g for g in conf()["Games"] if g["Name"] == "Eve"), conf()["Settings"], "Windows", "PC", primary); hush(sm.note_conflict, "PC", "Eve", "both changed"); keys = ["pick:NEEDS YOU", "pick:CHOOSE: Eve", "pick:DECIDE", "back", "back", "back"]
    size = sm.big_screen_size; sm.big_screen_size = lambda: (sm.GAMING_COLS, sm.GAMING_ROWS)
    try: text = hush(sm.big_menu, sm.load_config(), "Windows", keys)[1]
    finally: sm.big_screen_size = size
    pages = [re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", part).rstrip().splitlines() for part in re.split(r"\x1b\[2J\x1b\[3J\x1b\[H|\x1b\[\?25l\x1b\[H", text)[1:]]; page = next((p for p in pages if any("DECIDE LATER" in l for l in p)), [])
    said = flat(" ".join(page)); return "FROM DECK" in said and "=> Probably further: THIS DEVICE" in said and "Only in THIS DEVICE: 3 saves (" in said and len(page) <= sm.GAMING_ROWS - 1 and all(len(l) <= sm.GAMING_COLS for l in page), page or text[-600:]
check("18 gaming mode: two full cards fit on the screen", t18)
def t19():
    copies = [r.copy_of(t, put(f), also=[], use=("here",)) for t, f in (("This device", ONE), ("NAS", TWO))]; g = {"Name": "Card"}; best, text = hush(r.show, sm, copies, [r.read_game(sm, g, c["files"]) for c in copies]); same = hush(r.show, sm, copies[:1] * 2, [r.read_game(sm, g, copies[0]["files"])] * 2)[1]
    return best is None and "Parasite Eve save 2" in text and "only in 2: PE-02/01:10:00/DAY2 Zoo" in text and "only in" not in same, text
check("19 FURTHEST names a save that not every card has", t19)
print("\n".join(res))
