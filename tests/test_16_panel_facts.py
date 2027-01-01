"""16.0 checks: the panel in the Deck's quick menu, the program's half (deckpanel.py: panel --json, --page, --do, --set). What and why (made-up devices, games and NAS in a temporary folder;
nothing real is touched): the panel opens over a running game and asks again every minute, so a look must be quick, write nothing and ask the NAS nothing; a button must never replace a save that is in use.
1     panel --json as a real process: exactly one line of JSON, exit code 0, no file changed or made (also no log); the same without Games.json, with a damaged one, and for a page that nobody knows.
2     Not one question to the NAS for the overview, what happened, the linked games and the copies of one game (counted), and nothing written; also with the NAS away the answer is the same.
3     The overview: the save that waits opens its page, the one that is not on the NAS has its button, what happened here and on the PC, the other two devices as they told it, new games and games that can be linked, the settings.
4     The choice page: hearts and play time per slot, the further ones green, a slot that only one save has; a press with its words settles it, a second press on that old screen replaces nothing.
5     A game is open: "theirs" cannot be pressed on the page, and a press that comes anyway changes nothing. The third side ("before") is on the page and can be chosen.
6     Linked games in step, on three devices: since 16.5 one green line with every program, every device and the hearts, which opens the copies; the page is read from notes, no save is opened. After a play one device is behind: not the same, newest green.
7     Two programs played apart: the row leads to the choice of the two programs, and the press makes them equal. While a program is open: "not in step yet". Only one program here: "the only copy".
8     The copies of one game are read at that moment: a save made after the last look is on the page, and "Bring in step now" does it; it is refused while something is open.
9     Back up now: only what changed is backed up and it reaches the NAS; nothing changed = it says so; with a game open the save is backed up and no other emulator's copy is written.
10    Sync all: nothing open = the newer save is fetched and the old one is in Versions. A game open, a game opened during the work, and the Deck's desktop: what waits is sent, nothing here is replaced.
11    A setting: only what the panel shows can be set, to its own values; Holiday mode of each device kind for itself; the # notes in Games.json stay; the switch shows the new value.
12    --do and --set as real processes: the last line is one line of JSON, also for words that nobody knows; exit code 0 or 1; without a readable Games.json nothing is done.
13    300 games: the work for one look grows by no more than a few files for each game, however many events there are. 300 saves that wait for the NAS are one line, and never more than a few problems are shown.
14    The same pages as text on the PC and in gaming mode: More tools > Linked games, CHECKS > LINKED GAMES and WHAT HAPPENED; every line fits 88 x 30.
15    The real page (deckpanel.INDEX_JS) draws these real answers in a browser engine: every word is there, and a press on the choice page sends exactly the words of its button.
By hand:  python -B -I tests/test_16_panel_facts.py PROGRAM WORK FOLDER      also writes pictures of 15 to FOLDER, to be compared with the approved drawings by eye."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_lab import *
from panel_lab import *
import builtins, re, struct
sys.path.insert(0, str(progdir)); import deckpanel as dp
H = 3600
def table(seconds, life=24): b = bytearray(0x28 + 4 * 8); b[:4] = b"\4\3\2\1"; struct.pack_into("<I", b, 8, len(b)); struct.pack_into("<8I", b, 0x28, 1, 2, 0xE573F564, int(seconds), 0xFBE01DA1, life, 7, 0xffffffff); return bytes(b)
def slots(*some): return {f"slot_{n:02}/progress.sav": table(*s) for n, s in enumerate(some)}
HERE, THERE = slots((6 * H + 600, 32), (2400, 12)), slots((7 * H + 2700, 38), (2400, 12), (900, 12))
def bytes_put(d, files, name=T, folder=None):
    CLOCK.offset += 60; folder = folder or where(d, name); shutil.rmtree(folder, ignore_errors=True)
    for n, data in files.items(): p = folder / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); os.utime(p, (clock(),) * 2)
def page(d, key=""):
    def f(): return hush(dp.look, d.sm, d.plat, key)
    return d.asks_here(f)
def press(d, *words): return d.asks_here(lambda: hush(dp.do, d.sm, d.conf(), d.plat, list(words)))
def row(data, text): return next((r for r in data["rows"] if text in str(r.get("text", ""))), {})
def said(data): return json.dumps(data["rows"])
def table_of(data): return [[c if isinstance(c, str) else c["text"] for c in r["cells"]] for r in data["rows"] if r.get("kind") == "cells"]
def level(data, text): return next((c.get("level", "") for r in data["rows"] if r.get("kind") == "cells" for c in r["cells"] if isinstance(c, dict) and c["text"] == text), None)
def book(d, **settings): p = d.dir / "Games.json"; data = json.loads(p.read_text()); data["Settings"].update(settings); p.write_text(json.dumps(data))
def logs(lab): return sorted(p.as_posix() for p in lab.base.rglob("*") if "Logs" in p.parts)
def tell(a, b):
    """Device a sends its list to the NAS, device b reads it, as their watchers do."""
    od = mod("otherdevices"); c = a.conf(); a.sm.note_linked_facts(c, a.plat); hush(od.send_list, a.sm, c, a.plat, a.lab.nas); hush(od.read_others, b.sm, b.conf()["Settings"], b.plat, b.lab.nas)
def phone(lab, linked=None, text="Metroid could not be backed up"):
    at = lab.nas / "_GameSaveManager" / "settings" / "Phone"; at.mkdir(parents=True, exist_ok=True)
    (at / "problems.json").write_text(json.dumps({"device": "Phone", "platform": "Linux", "when": FD.now().isoformat(timespec="seconds"), "problems": [{"text": text, "since": None}] if text else [], "last_sync": "", "events": [], "linked": linked or {}}))
class Counted:
    """Which files are asked for or opened, and which are written, while this works."""
    def __enter__(self):
        self.asked, self.wrote, self.opened, self.real = [], [], [], [(os, n, getattr(os, n)) for n in ("stat", "lstat", "scandir", "listdir", "open", "mkdir", "replace", "rename", "unlink", "remove", "utime")] + [(io, "open", io.open), (builtins, "open", builtins.open)]
        def watch(name, f):
            def g(path=".", *a, **k):
                self.asked.append(str(path)); name == "open" and self.opened.append(str(path)); mode = a[0] if a else k.get("mode", "r")
                if name in ("mkdir", "replace", "rename", "unlink", "remove", "utime") or name == "open" and (isinstance(mode, str) and set(mode) & set("wax+") or isinstance(mode, int) and mode & (os.O_WRONLY | os.O_RDWR)): self.wrote.append((name, str(path)))
                return f(path, *a, **k)
            return g
        for where_, name, f in self.real: setattr(where_, name, watch(name, f))
        return self
    def __exit__(self, *_): [setattr(where_, name, f) for where_, name, f in self.real]
    def under(self, folder): return [p for p in self.asked if fwd(p).startswith(fwd(folder))]

PAGES = ("", "events", "linked", "copies Alpha")
SEEN = {}                                                   # real answers, drawn in check 15
def waiting_deck(tag, settings=None):
    """The Deck's own save waits for a choice: the PC sent another one. The Zelda game of the drawing; the policy is Ask, else the further save would be taken without a question."""
    l = L(tag, settings={"ConflictPolicy": "Ask", **(settings or {})}, start=True); bytes_put(l.pc, slots((H, 12))); l.pc.backup(T); l.deck.syncall()
    bytes_put(l.pc, THERE); bytes_put(l.deck, HERE); l.pc.backup(T); l.deck.backup(T); return l
def t1():
    l = L("one"); put(l.deck, "zero"); l.deck.backup(T); program(l.deck, "version"); b, g = everything(l), logs(l); began = time.time(); code, data, text = program(l.deck, "panel", "--json"); took = time.time() - began; pages = {k: program(l.deck, "panel", "--json", f"--page={k}") for k in ("linked", "choice " + T, "nonsense")}
    same = everything(l) == b and logs(l) == g; p = l.deck.dir / "Games.json"; good = p.read_bytes(); p.write_text("{ half"); bad = program(l.deck, "panel", "--json"); p.unlink(); none = program(l.deck, "panel", "--json"); p.write_bytes(good); again = everything(l) == b and logs(l) == g
    return (code == 0 and len(text.splitlines()) == 1 and text.isascii() and data["format"] == 1 and data["device"] == "Deck" and data["buttons"][0]["do"] == ["backup"] and all(c == 0 and v and len(t.splitlines()) == 1 for c, v, t in pages.values()) and "not known" in pages["nonsense"][1]["error"]
            and same and again and bad[0] == 0 and "cannot be read" in bad[1]["error"] and none[0] == 0 and "no settings" in none[1]["error"]), (code, text[:300], same, again, took, [k for k, v in everything(l).items() if b.get(k) != v], pages, bad, none)
check("1 one line of JSON, and nothing is changed", t1)
def t2():
    l = waiting_deck("two"); phone(l); tell(l.pc, l.deck); out = {}; b = everything(l)
    for key in PAGES:
        with Counted() as c: data = page(l.deck, key)
        nas, wrote = c.under(l.nas), c.wrote; l.deck.off = True; gone = l.nas.rename(l.nas.with_name("nasgone")); away = page(l.deck, key); gone.rename(l.nas); l.deck.off = False
        out[key or "overview"] = (nas[:4], wrote[:4], away == data, data.get("error"))
    return all(v == ([], [], True, None) for v in out.values()) and everything(l) == b, (out, [k for k, v in everything(l).items() if b.get(k) != v])
check("2 the NAS is not asked, nothing is written", t2)
def t3():
    l = waiting_deck("three"); l.deck.off = True; put(l.deck, "x", name=PORT); l.deck.backup(PORT); l.deck.off = False; phone(l); tell(l.pc, l.deck); d = page(l.deck); SEEN["overview"] = d
    ng = mod("newgames"); real = ng.seen, ng.links_seen; ng.seen, ng.links_seen = lambda *a: {"count": 1, "text": "1 new game found: Star"}, lambda *a: {"count": 1, "text": "1 game can be linked: Beta", "names": ["Beta"]}
    try: x, y = page(l.deck), page(l.deck, "linked")
    finally: ng.seen, ng.links_seen = real
    news = row(x, "1 new game found: Star") and row(x, "1 game can be linked: Beta") and row(x, "1 game can be linked: Beta")["page"] == "linked" and row(y, "Beta").get("page") == "copies Beta" and not row(d, "can be linked")
    ask, send = row(d, "Tale: two different saves"), row(d, ": not on the NAS yet"); heads = [r["text"] for r in d["rows"] if r.get("kind") == "head"]; pc = [r for r in d["rows"] if "PC" in str(r.get("small"))]; keys_ = [s["key"] for s in d["switches"]]
    return (news and ask.get("page") == "choice " + T and "Press A to compare" in ask["small"] and ask["level"] == "warn" and send.get("do", [""])[0] == "solve" and send["do"][1].startswith("send ") and heads[:3] == ["Needs you", "What happened", "Linked games"] and "Other devices" in heads and heads[-1] == "Now" and pc
            and "Phone: Metroid could not be backed up" in said(d) and "Deck: " not in said(d) and [b["do"] for b in d["buttons"]] == [["backup"], ["sync"], ["syncsleep"]] and keys_[:4] == ["DeckWatchFetch", "DeckNotices", "HolidayMode", "FindNewGames"] and "DeckSelfUpdate" in keys_
            and next(s for s in d["switches"] if s["key"] == "DeckSelfUpdateAfter")["values"][0] == {"value": "At once", "text": "At once"} and page(l.deck, "events")["rows"]), (heads, d)
check("3 the overview", t3)
def t4():
    l = waiting_deck("four"); key = "choice " + T; d = page(l.deck, key); SEEN["choice"] = d; t = table_of(d); b = everything(l); same = page(l.deck, key) == d and everything(l) == b
    words = next(x["do"] for x in d["buttons"] if "PC" in x["text"]); r = press(l.deck, *words); now = read_bytes(where(l.deck)); after = kept_saves(l); second = press(l.deck, *words); mine = press(l.deck, *d["buttons"][0]["do"])
    return (t[0] == ["", "This Deck", "PC"] and ["Slot 1: hearts", "8", "9.5"] in t and level(d, "9.5") == "ok" and level(d, "8") != "ok" and any("play time" in x[0] and "7:45" in x[2] for x in t) and any(x[0].startswith("Slot 3") and x[1] == "-" for x in t) and d["back"] == "Back, decide later" and d["small"] == "Both devices changed this save" and "is kept" in said(d)
            and row(d, "Furthest: PC") and same and words[:3] == ["choose", key, "theirs"] and len(d["buttons"]) == 2 and r["ok"] and r["result"] == "fetched" and now == THERE and not l.deck.waits() and any(HERE.items() <= read_bytes(v).items() for v in l.base.glob("**/Versions/*")) and second["result"] in ("settled", "changed") and mine["result"] in ("settled", "changed") and kept_saves(l) == after), (t, d, same, r, second, mine)
def kept_saves(l): return {k: v for k, v in everything(l).items() if k.endswith(".sav")}
def read_bytes(folder): return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}
check("4 the choice, and the press", t4)
def t5():
    l = waiting_deck("five"); key = "choice " + T; token = page(l.deck, key)["buttons"][1]["do"]; l.deck.names.add("talegame"); d = page(l.deck, key); r = press(l.deck, *token); no = read_bytes(where(l.deck)) == HERE and T in l.deck.waits(); l.deck.names.clear()
    l.deck.lines.append((77, ["/home/deck/.local/share/Steam/ubuntu12_32/reaper", "SteamLaunch", "AppId=77", "--", "/home/deck/other"])); r2 = press(l.deck, *token); l.deck.lines.pop(); no2 = read_bytes(where(l.deck)) == HERE
    BIG, SMALL = {"a.sav": b"big|a" + b"x" * 90000, "sub/b.sav": b"big|b"}, {"a.sav": b"small|a", "sub/b.sav": b"small|b"}; m = L("fiveb"); dk = m.deck; put(dk, "zero"); dk.backup(T); dk.off = True
    for files in (BIG, SMALL): bytes_put(dk, files); hush(dk.sm.post_game_backup, dk.game(T), dk.conf()["Settings"], dk.plat, "Deck")
    dk.off = False; v = page(dk, key); SEEN["before"] = v; word = next((x["do"] for x in v["buttons"] if x["do"][2] == "before"), ["choose", key, "before", "none"]); back = press(dk, *word)
    return ("open" in d["buttons"][1]["off"] and not d["buttons"][0]["off"] and r["result"] == r2["result"] == "open" and no and no2 and len(v["buttons"]) == 3 and "Put back" in next(x["text"] for x in v["buttons"] if x["do"][2] == "before") and len(table_of(v)[0]) == 4
            and back["ok"] and read_bytes(where(dk)) == BIG and back["sent"]), (d["buttons"], r, r2, no, no2, v, back)
check("5 a game is open; the save from before", t5)
def zelda_linked(tag, **k):
    l = L(tag, start=True, **k); files = slots((7 * H, 38))
    if not l.deck_emu: p = l.deck.dir / "Games.json"; data = json.loads(p.read_text()); data["Settings"]["StepGroups"][0]["Copies"][0].pop("PathSteamDeck"); p.write_text(json.dumps(data))
    for d in (l.pc, l.deck):
        for folder in [d.port] + [d.emu] * (d is l.pc or l.deck_emu): bytes_put(d, files, folder=folder)
        hush(d.sm.step_now, d.conf()["Settings"], d.plat, "test"); d.sm.note_linked_facts(d.conf(), d.plat)
    return l, files
def t6():
    l, files = zelda_linked("six"); print_ = mod("instep").linked_to_tell(l.pc.sm, "PC")["Alpha"][0]["print"]; phone(l, {"Alpha": [{"name": "Azahar", "print": print_, "newest": int(clock()), "facts": []}], "Nobody knows it": [{"name": 5}], "Alpha 2": "x"}, text=""); tell(l.pc, l.deck)
    with Counted() as c: d = page(l.deck, "linked")
    opened = [p for p in c.opened if fwd(p).startswith(fwd(l.base / "Deck"))]; SEEN["linked"] = d; t, over = table_of(d), row(page(l.deck), "linked programs"); l.pc.names.clear(); CLOCK.offset += 600; bytes_put(l.pc, slots((9 * H, 40)), folder=l.pc.emu); hush(l.pc.sm.step_now, l.pc.conf()["Settings"], l.pc.plat, "test"); tell(l.pc, l.deck)
    calm = row(d, "Alpha"); full = page(l.deck, calm.get("page", "")); e = page(l.deck, "linked"); SEEN["differ"] = e; u = table_of(e); lone = row(page(l.deck), "Linked games: ")
    return (not t and calm["level"] == "ok" and calm["page"] == "copies Alpha" and all(x in calm["small"] for x in ("(Deck)", "(PC)", "Azahar (Phone)", "Emulator", "Recomp", "Hearts 9.5")) and len([x for x in said(d).split('"') if x == "Alpha"]) == 1 and row(d, "In step").get("kind") == "head" and u[0][:3] == ["Program", "Play time", "Hearts"] and opened == [] and over["text"] == "All linked programs are in step" and over["page"] == "linked"
            and {x[2] for x in u[1:] if "(PC)" in x[0]} == {"10"} and {x[2] for x in u[1:] if "(Deck)" in x[0]} == {"9.5"} and row(e, "Not the same on every device") and "(PC)" in row(e, "Not the same")["small"] and "not the same on every device" in lone["text"]), (d, opened, over, e, lone)
check("6 linked games in step, and one device behind", t6)
def t7():
    l, _ = zelda_linked("seven"); d = l.deck; d.names |= {"alphagame", "ryujinx"}; bytes_put(d, slots((8 * H, 38)), folder=d.port); hush(d.command, "instep", "--yes"); hush(d.sm.step_now, d.conf()["Settings"], d.plat, "test"); late = page(d, "linked")
    bytes_put(d, slots((7 * H + 60, 42)), folder=d.emu); d.names.clear(); d.command("instep", "--yes"); d.sm.note_linked_facts(d.conf(), d.plat); two = page(d, "linked"); ask = row(two, "Two different saves on this device"); over = row(page(d), "need"); v = page(d, ask.get("page", "")); SEEN["linked_choice"] = v
    words = next((x["do"] for x in v.get("buttons", []) if "Recomp" in x["text"]), ["none"]); r = press(d, *words); after = page(d, "linked"); equal = read_bytes(d.emu) == read_bytes(d.port) == slots((8 * H, 38)); m, _ = zelda_linked("sevenb", deck_emu=False, link=True); one = page(m.deck, "linked")
    return (row(late, "Not in step yet") and ask.get("page") == "linked Alpha" and over.get("page") in ("linked", "linked Alpha") and len(v["buttons"]) == 2 and any("hearts" in x[0].lower() for x in table_of(v)) and r["ok"] and equal and not row(after, "Two different") and level(after, "the only copy") is None
            and "Recomp (Deck). " in row(one, "Alpha")["small"] and "The only copy" in row(one, "Alpha")["small"]), (late, two, over, v, r, after, equal, one)
check("7 played apart; a program open; one program only", t7)
def t8():
    l, _ = zelda_linked("eight"); d = l.deck; b = page(d, "copies Alpha"); bytes_put(d, slots((8 * H, 40)), folder=d.port); noted, now = page(d, "linked"), page(d, "copies Alpha"); d.names.add("talegame"); shut = page(d, "copies Alpha"); no = press(d, "instep"); same = read_bytes(d.emu) != read_bytes(d.port); d.names.clear()
    r = press(d, *now["buttons"][0]["do"]); after = page(d, "copies Alpha"); gone = page(d, "copies Nobody"); SEEN["copies"] = now
    return (row(b, "All the same save") and not b["buttons"] and row(b, "Recomp (Deck)")["level"] == "ok" and "9.5" in row(b, "Recomp (Deck)")["small"] and "In step" in said(noted) and "10" in row(now, "Recomp (Deck)")["small"] and row(now, "Recomp (Deck)")["level"] == "ok" and row(now, "Emulator (Deck)")["level"] == "warn"
            and row(now, "Not in step yet") and "open" in shut["buttons"][0]["off"] and no["result"] == "open" and same and r["ok"] and read_bytes(d.emu) == read_bytes(d.port) and row(after, "All the same") and PORT in said(now) and "not linked" in said(gone)), (b, noted, now, shut, no, r, after, gone)
check("8 the copies as they are now", t8)
def t9():
    l = L("nine", start=True); d = l.deck; put(d, "zero"); d.backup(T); none = press(d, "backup"); put(d, "played"); v = len(versions(l.nas)); r = press(d, "backup"); there = l.there(T), len(versions(l.nas)) - v; again = press(d, "backup"); d.off = True; put(d, "alone"); away = press(d, "backup"); d.off = False
    d.names.add("alphagame"); d.play("port", "in the game"); o = press(d, "backup"); open_ = d.both(), l.there(PORT); d.names.clear()
    return ("Nothing to do" in none["text"] and none["ok"] and r["ok"] and "1 saved and on the NAS" in r["text"] and there == ("played", 1) and "Nothing to do" in again["text"] and away["ok"] and "not on the NAS yet" in away["text"] and l.kept("alone") and o["ok"] and "saved" in o["text"] and open_ == (["zero", "in the game"], "in the game")), (none, r, there, again, away, o, open_)
check("9 Back up now", t9)
def t10():
    out = {}
    for tag in ("closed", "open", "opened", "desktop"):
        l = L("ten" + tag, start=True); d = l.deck; put(l.pc, "zero"); l.pc.backup(T); d.syncall(); d.off = True; d.play("port", "waits"); d.backup(PORT); d.off = False; put(l.pc, "newer"); l.pc.backup(T); real = d.sm.bring_here; d.lines[:] = GAMING
        def start(*a, **k): d.names.add("talegame"); return real(*a, **k)
        if tag == "open": d.names.add("talegame")
        if tag == "opened": d.sm.bring_here = start
        if tag == "desktop": d.lines[:] = [(5, ["/usr/bin/plasmashell"])]
        r = press(d, "sync"); d.sm.bring_here = real; d.names.clear(); d.lines[:] = GAMING; out[tag] = (r["ok"], has(d), l.there(PORT), r["text"], "zero" in versions(d.lab.base))
    good = {"closed": ("newer", ""), "open": ("zero", "talegame is open"), "opened": ("zero", "talegame"), "desktop": ("zero", "desktop")}
    return all(out[k][0] == (k != "opened") and out[k][1] == want and out[k][2] == "waits" and text in out[k][3] for k, (want, text) in good.items()) and out["closed"][4], out
check("10 Sync all, with and without a game", t10)
def t11():
    l = L("eleven"); d = l.deck; p = d.dir / "Games.json"; p.write_text("# my own note\n" + json.dumps(json.loads(p.read_text()), indent=2)); go = lambda k, v: hush(dp.set_switch, d.sm, d.plat, k, v); on = lambda k: next(s for s in page(d)["switches"] if s["key"] == k); settings = lambda: d.sm.load_config()["Settings"]
    a = go("DeckWatchFetch", "off"), on("DeckWatchFetch")["on"], settings()["DeckWatchFetch"]; before = p.read_bytes(); bad = [go(*x) for x in (("BackupRoots", "off"), ("DeckWatchFetch", "maybe"), ("HolidayMode", ""), ("DeckSelfUpdateAfter", "12 years"), ("", "on"), ("PcWatch", "off"))]; same = p.read_bytes() == before
    b = go("DeckSelfUpdate", "on"), go("DeckSelfUpdateAfter", "3 days"), on("DeckSelfUpdate")["on"], on("DeckSelfUpdateAfter")["value"]; whole = go("HolidayMode", "on"), settings()["HolidayMode"], on("HolidayMode")["on"], page(d)["buttons"][1]["off"]; holiday = press(d, "sync")
    text = p.read_text(); data = json.loads(text.partition("\n")[2]); data["Settings"]["HolidayMode"] = {"Windows": True, "SteamDeck": True}; p.write_text("# my own note\n" + json.dumps(data)); go("HolidayMode", "off"); each = settings()["HolidayMode"]
    return (a[0][0] and a[1:] == (False, False) and not any(x[0] for x in bad) and same and b[0][0] and b[1][0] and b[2:] == (True, "3 days") and whole[0][0] and whole[1:3] == (True, True) and "Holiday" in whole[3] and holiday["result"] == "offline" and each == {"Windows": True, "SteamDeck": False} and p.read_text().startswith("# my own note")), (a, bad, same, b, whole, holiday, each, p.read_text()[:80])
check("11 the settings", t11)
def t12():
    l = L("twelve"); d = l.deck; put(d, "zero"); d.backup(T); put(d, "played"); a = program(d, "panel", "--do", "backup"); b = program(d, "panel", "--set=FindNewGames", "--value=off"); c = program(d, "panel", "--do", "dance", "now"); e = program(d, "panel", "--do", "choose", "choice " + T, "mine", "0" * 24)
    f = program(d, "panel", "--do", "choose", "choice Nobody's $(game) --x", "mine", "-t"); p = d.dir / "Games.json"; good = p.read_bytes(); p.write_text("{"); g = program(d, "panel", "--do", "backup"); kept = p.read_text() == "{"; p.write_bytes(good); text = program(d, "panel", "--page=linked")[2]
    return (a[0] == 0 and a[1]["ok"] and l.there(T) == "played" and b[0] == 0 and b[1]["ok"] and json.loads(good)["Settings"]["FindNewGames"] is False and e[1]["result"] == "settled" and c[0] == f[0] == g[0] == 1 and all(x[1] and x[1]["ok"] is False for x in (c, f, g)) and "not known" in c[1]["text"] and kept and "cannot be read" in g[1]["text"] and "Linked games" in text and "{" not in text), (a, b, c, e, f, g[1:], kept, text[-400:])
check("12 the buttons as real processes", t12)
def t13():
    cost, took = {}, {}
    for many in (30, 300):
        l = L(f"many{many}", extra=[{"Name": f"G{n:03}", "Process": f"g{n}", "SourceSteamDeck": fwd(w / f"many{many}" / "s" / f"{n}")} for n in range(many)]); d = l.deck; local = l.base / "localDeck"; stamp = FD.now().isoformat(timespec="seconds")
        for n in range(many): folder = local / f"G{n:03}"; (folder / "Current").mkdir(parents=True); (folder / "Current" / "a.sav").write_text("x"); (folder / "meta.json").write_text(json.dumps({"game": f"G{n:03}", "digest": f"{n}", "last_backup": stamp, "device": "Deck"})); d.sm.note_event("Deck", "backup", f"G{n:03}")
        page(d); began = time.time()
        with Counted() as c: data = page(d)
        took[many], cost[many] = time.time() - began, len(c.asked)
    each = (cost[300] - cost[30]) / 270
    return each <= 8 and "error" not in data and row(data, "300 saves are not on the NAS yet").get("do", [""])[0] == "solve" and len(data["rows"]) < 25, (cost, each, took, data.get("error"), said(data)[:300])
check("13 the work for 300 games", t13)
def t14():
    l, _ = zelda_linked("fourteen"); phone(l); tell(l.pc, l.deck); out = {}
    for d in (l.deck, l.pc):
        d.sm.big_screen_size = lambda: (88, 30); o = io.StringIO()
        def f():
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()): d.sm.big_menu(d.conf(), d.plat, keys=["pick:CHECKS", "pick:LINKED GAMES", "down", "back", "pick:WHAT HAPPENED", "down", "back", *["back"] * 4])
        d.asks_here(f); text = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", o.getvalue().replace("\x1b[H", "\n")); tools = [name for name, _ in d.sm.tools_items(d.conf(), d.plat)]; plain = {k: dp.as_text(page(d, k)) for k in (*PAGES, "events")}
        out[d.name] = ("Emulator, Recomp (" in text, "In step" in text, max(map(len, text.splitlines())) <= 88, any(t.startswith("Linked games") for t in tools), max(len(x) for v in plain.values() for x in v) <= 88, "Press A" not in json.dumps(plain["linked"]))
    return all(all(v) for v in out.values()), (out, plain["linked"], text[-1200:])
check("14 as text, on the PC and in gaming mode", t14)
SCENES = r'''
const test = async (name, f) => { try { const [good, detail] = await f(); results.push([name, !!good, JSON.stringify(detail)]); } catch (e) { results.push([name, false, String(e && e.stack || e)]); } };
const wordsOf = (v, key) => (typeof v === "string" ? (["text", "small", "back", "error"].includes(key) || key === "cells" ? [v] : []) : Array.isArray(v) ? v.flatMap((x) => wordsOf(x, key)) : v && typeof v === "object" ? Object.entries(v).filter(([k]) => k !== "values").flatMap(([k, x]) => wordsOf(x, k)) : []).filter(Boolean);
for (const [name, sample] of Object.entries(S)) await test(name, async () => { unmount(); await settle(); state.answers = { "": { ...sample } }; mount(plugin.content); await settle(); const text = shown(); const gone = wordsOf({ ...sample, back: "" }).filter((t) => !text.includes(t.replace(/\s+/g, " ").trim())); return [!gone.length, gone]; });
await test("press", async () => { unmount(); await settle(); const key = S.choice.buttons[1].do[1]; state.answers = { "": S.overview, [key]: S.choice }; calls.length = 0; mount(plugin.content); await settle(); await click("field", "Tale: "); await click("button", S.choice.buttons[1].text); const sent = calls.filter((c) => c[0] === "press"); return [JSON.stringify(sent) === JSON.stringify([["press", S.choice.buttons[1].do, S.choice.buttons[1].text]]), sent]; });
'''
def t15():
    web = w / "web"; why = answers(web)
    if why: return True, f"skipped: {why}"
    found, end = tests_in(web, "real", page_text(dp.INDEX_JS, SEEN, SCENES)); return len(found) == len(SEEN) + 1 and len(SEEN) >= 7 and all(good for _, good, _ in found), (sorted(SEEN), found or end)
if not os.environ.get("GSM_ONLY"): check("15 the page draws the real answers", t15)
if len(sys.argv) > 3 and browser():
    folder = Path(sys.argv[3]); folder.mkdir(parents=True, exist_ok=True)
    for name, data in SEEN.items(): (folder / f"real-{name}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    for name, wide, tall in (("overview", 420, 1650), ("choice", 420, 760), ("before", 420, 700), ("linked", 420, 620), ("differ", 420, 700), ("linked_choice", 420, 700), ("copies", 420, 640), ("choice", 300, 860)):
        if name in SEEN: picture(folder, w / "web", f"real-{name}{'-narrow' if wide < 400 else ''}", page_text(dp.INDEX_JS, SEEN, f'state.answers = {{ "": S.overview, p: S["{name}"] }}; ' + ('mount(plugin.content); await settle();' if name == "overview" else 'S.overview.rows.unshift({ text: "go there", page: "p" }); mount(plugin.content); await settle(); await click("field", "go there");'), wide, True), wide, tall)
finish()
