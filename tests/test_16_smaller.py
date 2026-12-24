"""16.0 checks: a save that suddenly holds much less than the last backup is backed up here, but not sent before you choose (HoldSmallerSave).
What and why (made-up games, device "PC" and NAS in temporary folders; nothing real is touched): a game that starts anew by accident, a slot that is gone or a file full of zeroes was backed up AND
sent: the other device then fetched it, and the 40 hours were only in Versions. The log said "much smaller", nobody read that.
1     200 KB, sent; then 10 bytes. After the game: the NAS keeps the big save, the local backup is the small one, the note says what is lost and which version is kept, and that one is pinned.
2     The same straight to the NAS, without a local folder.
3     Afterwards Sync, Sync all --yes, the sender and the launch do not send it either, also with ConflictPolicy AutoNewest and Furthest.
4     The NAS was away, or holiday mode was on, when the save shrank: still not sent later.
5     What can be read counts more than the size: slot 2 of a Zelda save is gone while other files grew; one game is gone from a PS1 card; 1 hour instead of 40 in the only slot.
6     A file of the same size with only zeroes in it.
7     A Switch game with two emulators: the other emulator keeps its big save.
8     Silent: a new slot; screenshots, logs and autosaves that are gone; a new Exclude rule; a card (save place) that is out; a save that is only a bit smaller; a game that is new on the NAS (nothing is replaced there).
9     Silent: the backup before was cut off and the save is only a bit smaller than the whole one from before that (since 28 it is compared); a restore of a smaller version, its undo, and a fetch of a smaller save of the other device.
10    Silent: ConflictPolicy AlwaysLocal, HoldSmallerSave false in the settings or for this game (also when it waits already), a device without a NAS.
11    The full save comes back: the note and the pin go, and it is sent. 60 percent of the old play time is not enough.
12    "Keep this device's save" sends it once and the next backup is an ordinary one; "use the NAS copy" puts the big one back; both take the pin off, but not one with a label of yours.
13    "Changed on both devices" and "older than the shared copy" do not take the place of this reason; a restore that waits keeps its own.
14    The save is exactly the one that is in step, and only the local backup is an older, bigger one: no hold. Fetched, played on and suddenly small: held.
15    A local backup folder that was emptied is filled from the NAS first: the small save is still held.
16    The menus, the watcher's notice, the list for the other device and the notice after a game say it; RomM is left alone.
17    Trimming the versions does not take the kept one.
18    A power cut during the backup of the small save (at each step): it is never sent afterwards, and the big save is always there.
19    The local backup is not always the save that is replaced on the NAS: a backup straight to the NAS (menu, watcher) went past it. It is compared again when it is sent, after a game and by Sync.
20    So is a save that was only fetched here (no local backup to compare with) and got small on the road, and a small one that was backed up by a version that did not compare.
21    Held on its way straight to the NAS (no version of it here): the full save that came back was never sent again, and "10 B, it was 195 KB" stayed in NEEDS YOU.
22    A save that waits goes by itself only when it is proved to be the one from before: not a new game that has grown to the same size, nor a game started anew on a memory card.
23    A save that is big during a mission and small after it is asked about twice; the third time it is known. A file with the time of one run says nothing while the rest of the save goes on.
24    The new game made up another file name, or a folder where a file was: the sizes are compared all the same.
25    A game whose only save is called autosave (or lies in a folder "backup"): that one is the save. Beside a real save it still does not count.
26    Of Sparks of Hope only the longest play time is read: all save files gone and the list left is a loss.
27    "Keep this device's save" was said of the save of that moment: when that one is lost afterwards it is asked; what goes on from it is sent.
28    A power cut in the middle of a backup that also filled the save with zeroes: compared with the whole version from before, with and without a local folder.
29    The big save was never on the NAS (played on the road): "use the NAS copy" gives an older one. The text says so, the save from before is a third answer, and it stays pinned.
30    Without its notes this device compares: 41 hours in slot 1 do not make up for slot 2 that is missing or lower here. Further in both: sent.
31    A copy on the NAS that was noted as damaged is no reason not to look; the full save repairs it.
32    Every play while it waits left one more pinned copy on the NAS: now one, and none when it is over."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
import struct, threading
H, G, BIG, SMALL = 3600, "Tale", "B" * 200000, "a new game"
def table(seconds, life=24): b = bytearray(0x28 + 4 * 8); b[:4] = b"\4\3\2\1"; struct.pack_into("<I", b, 8, len(b)); struct.pack_into("<8I", b, 0x28, 1, 2, 0xE573F564, int(seconds), 0xFBE01DA1, life, 7, 0xffffffff); return bytes(b)
def card(*saves):
    b = bytearray(131072); b[:2] = b"MC"; b[127] = 0x0e
    for n in range(1, 16): b[n * 128] = 0xa0
    for n, (code, title) in enumerate(saves, start=1): e = n * 128; b[e] = 0x51; b[e + 8:e + 10] = b"\xff\xff"; b[e + 10:e + 10 + len(code)] = code.encode(); b[n * 8192:n * 8192 + 2] = b"SC"; b[n * 8192 + 4:n * 8192 + 4 + len(title)] = title.encode()
    return bytes(b)
clock, tick = [time.time() - 90000], [0]
def rig(tag, game=None, near=True, name=G, **settings):
    d, sm, pcwatch = device(tag, [{"Name": name, **place(tag, "live"), **(game or {})}], "Windows", **settings); live, nas, local = w / tag / "live", w / tag / "nas", w / tag / "local"
    def stamp(author=None): tick[0] += 1; return time.strftime("%Y-%m-%d__%H-%M-%S", time.localtime(time.time() - 9000 + tick[0])) + "__" + (author or "x")      # two in one second: no waiting
    sm.make_stamp = stamp; sm.ask = lambda *a: ""
    if not near: g = json.loads((d / "Games.json").read_text()); g["Settings"].pop("FallbackRoots"); (d / "Games.json").write_text(json.dumps(g))
    raw = lambda p: {q.relative_to(p).as_posix(): q.read_bytes() for q in sorted(p.rglob("*")) if q.is_file() and q.name != "PINNED.txt"} if p.is_dir() else {}
    x = argparse.Namespace(d=d, sm=sm, live=live, raw=raw, pcwatch=pcwatch, name=name, said=[])
    def put(files, at=None):
        at = at or live; shutil.rmtree(at, ignore_errors=True); clock[0] += 300
        for n, data in (files if isinstance(files, dict) else {"s.dat": files}).items(): p = at / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data if isinstance(data, bytes) else data.encode()); os.utime(p, (clock[0],) * 2)
    x.put, x.home = put, lambda root: next((p.parent for p in root.rglob("Current") if p.is_dir()), root / name)
    x.nas, x.local = lambda: raw(x.home(nas) / "Current"), lambda: raw(x.home(local) / "Current")
    x.config = lambda: sm.expand_games(sm.load_config(), "Windows"); x.game = lambda: x.config()["Games"][0]
    x.after = lambda: hush(sm.post_game_backup, x.game(), x.config()["Settings"], "Windows", "PC")[0]
    x.sync = lambda: hush(sm.cmd_sync, argparse.Namespace(), x.config(), "Windows"); x.all = lambda: hush(sm.cmd_syncall, argparse.Namespace(yes=True, only="", skip="", preview=False), x.config(), "Windows")
    x.note = lambda: sm.load_conflicts("PC").get(name, {}); x.held = lambda: sm.SHRUNK in x.note().get("why", "") and x.note().get("keep") != "mine"
    x.settle = lambda pick: hush(sm.settle_one, x.game(), x.config(), "Windows", lambda *a: x.said.append(a) or pick)[0]
    x.kept = lambda: x.home(local) / "Versions" / x.note().get("kept", "none"); x.pins = lambda: [p.read_text() for p in x.home(local).glob("Versions/*/PINNED.txt")]
    def before(answer=None): sm.LAUNCH_GATE.update(busy=False, abandoned=False); sm.prompt_choice = lambda *a: x.said.append(a) or answer; return hush(sm.pre_launch_check, x.game(), x.config()["Settings"], "Windows", "PC")[0]
    def other(files):                                        # the other device sends another save
        at = x.home(nas); put(files, at / "Current"); f = sm.list_files(at / "Current", [], []); now = time.strftime("%Y-%m-%dT%H:%M:%S")
        (at / "meta.json").write_text(json.dumps(dict(json.loads((at / "meta.json").read_text()), last_device="Deck", digest=sm.folder_digest(f), last_backup=now, newest_save_time=now)))
    def away(yes): (nas.rename(nas.with_name("gone")) if yes else nas.with_name("gone").rename(nas)); sm.REACHABLE.clear() if hasattr(sm, "REACHABLE") else None
    x.before, x.other, x.away = before, other, away; return x
b = lambda text: {"s.dat": text.encode() if isinstance(text, str) else text}
def shrank(tag, big=BIG, small=SMALL, game=None, **more):
    x = rig(tag, game, **more); x.put(big); x.first = x.after(); x.put(small); x.last = x.after(); return x
def t1():
    x = shrank("one"); n = x.note()
    return x.first[1] == "pushed" and x.last == ("backed_up", "nas_changed") and x.nas() == b(BIG) and x.local() == b(SMALL) and x.held() and "200" in n["lost"].replace("195", "200") and x.raw(x.kept()) == b(BIG) and len(x.pins()) == 1, (x.first, x.last, n)
check("1 the big save stays on the NAS", t1)
def t2():
    x = rig("two", near=False); direct = lambda: hush(x.sm.backup_game, x.game(), x.config()["Settings"], "Windows", w / "two" / "nas", "PC", False)[0]
    x.put(BIG); a = direct(); x.put(SMALL); c = direct(); e = direct(); one = x.nas() == b(BIG) and x.held(); x.put(BIG + "more"); back = direct()
    return (a, c, e, back) == ("backed_up", "conflict", "conflict", "backed_up") and one and x.nas() == b(BIG + "more") and not x.note(), (a, c, e, back, one, x.note())
check("2 straight to the NAS", t2)
def t3():
    out = {}
    for n, policy in enumerate((None, "AutoNewest", "Furthest", "Ask")):
        x = shrank(f"three{n}", **({"ConflictPolicy": policy} if policy else {})); x.sync(); x.all(); go = x.before(); x.after(); x.put(SMALL + " and a bit more"); x.after(); x.all(); x.sync()
        import importlib; sys.modules.pop("sendwaiting", None); import sendwaiting; found = hush(sendwaiting.look, x.sm, x.config(), "Windows", lambda s: None)[0]
        out[policy] = (x.nas() == b(BIG), x.held(), go, not found, x.raw(x.kept()) == b(BIG), x.raw(x.live) == b(SMALL + " and a bit more"))
    return all(all(v) for v in out.values()), out
check("3 nothing sends it later, whatever the policy", t3)
def t4():
    x = rig("four"); x.put(BIG); x.after(); x.away(True); x.put(SMALL); a = x.after(); held = x.held(); x.away(False); x.sync(); x.all(); one = held and x.held() and x.nas() == b(BIG)
    y = rig("fourb"); y.put(BIG); y.after(); g = json.loads((y.d / "Games.json").read_text()); g["Settings"]["HolidayMode"] = True; (y.d / "Games.json").write_text(json.dumps(g)); y.put(SMALL); c = y.after()
    g["Settings"]["HolidayMode"] = False; (y.d / "Games.json").write_text(json.dumps(g)); y.sync(); y.all(); return one and y.held() and y.nas() == b(BIG), (a, one, c, y.note(), len(y.nas().get("s.dat", b"")))
check("4 the NAS was away when it shrank", t4)
def t5():
    z = lambda *hours, extra=100: {**{f"slot_{n:02}/progress.sav": table(h * H) for n, h in enumerate(hours) if h is not None}, "option.sav": b"x" * extra}
    out = {}
    for tag, big, small, word in (("slot", z(30, 20), z(31, extra=90000), "slot_01 is gone"), ("only", z(40), z(1, extra=90000), "1:00 h, it was 40:00 h"),
                                  ("card", {"c.mcd": card(("BASLUS-00067A", "ONE 21:00"), ("BASLUS-00068A", "TWO 02:00"))}, {"c.mcd": card(("BASLUS-00067A", "ONE 21:30"))}, "gone from the memory card"),
                                  ("time", {"c.mcd": card(("BASLUS-00067A", "ONE 21:00"))}, {"c.mcd": card(("BASLUS-00067A", "ONE 00:10"))}, "it was"),
                                  ("broken", z(30), {"slot_00/progress.sav": b"\0" * 72, "option.sav": b"x" * 100}, "cannot be read any more")):
        x = shrank("five" + tag, big, small); out[tag] = (x.held(), word in x.note().get("lost", ""), set(x.nas()) == set(big) and x.nas() != small, x.note().get("lost"))
    return all(all(v[:3]) for v in out.values()), out
check("5 a slot, a game on a card or most of the play time is gone", t5)
def t6():
    x = shrank("six", b"S" * 3000, b"\0" * 3000); return x.held() and x.nas() == b(b"S" * 3000), x.note()
check("6 a file full of zeroes", t6)
def t7():
    x = rig("seven", {"SwitchTitleID": "0100000000FA2000", "SwitchCopies": [{"path": fwd(w / "seven" / "second"), "emulator": "Second"}]}, name="Switch - 0100000000FA2000", SwitchUnify=True); second = w / "seven" / "second"
    x.put(BIG); x.put(BIG, second); x.after(); x.put(SMALL); x.after(); g = x.game(); hush(x.sm.keep_copies_in_step, g, x.config()["Settings"], "Windows", "PC"); one = x.held() and x.raw(second) == b(BIG) and x.nas() == b(BIG)
    text = x.settle("mine"); x.after(); return one and x.raw(second) == b(SMALL) and x.nas() == b(SMALL), (one, x.note(), text, len(x.raw(second)["s.dat"]))
check("7 the other emulator keeps the big save until you choose", t7)
def quiet_ones(cases):
    out = {}
    for tag, big, small, game, more in cases: x = shrank("eight" + tag, big, small, game, **more); out[tag] = (not x.note(), x.last[1] == "pushed", x.nas() == {n: d if isinstance(d, bytes) else d.encode() for n, d in small.items()}, x.note())
    return out
def t8():
    junk = {"Screenshots/a.png": "p" * 90000, "x.log": "l" * 90000, "autosave_1.sav": "a" * 90000}
    out = quiet_ones((("slot", {"slot_00/progress.sav": table(30 * H)}, {"slot_00/progress.sav": table(30 * H), "slot_01/progress.sav": table(60)}, None, {}), ("junk", {"s.dat": "S" * 5000, **junk}, {"s.dat": "S" * 4900 + "T"}, None, {}),
                      ("tiny", {"s.dat": "S" * 5000}, {"s.dat": "T" * 500}, None, {}), ("bit", {"s.dat": BIG}, {"s.dat": "C" * 150000}, None, {}), ("padded", {"s.dat": b"S" * 9000 + b"\0" * 200000}, {"s.dat": b"T" * 8000 + b"\0" * 201000}, None, {})))
    x = rig("eightrule"); x.put({"s.dat": "S" * 90000, "big.bin": "B" * 300000}); x.after(); g = json.loads((x.d / "Games.json").read_text()); g["Games"][0]["Exclude"] = ["big.bin"]; (x.d / "Games.json").write_text(json.dumps(g)); x.put({"s.dat": "T" * 80000, "big.bin": "B" * 300000}); x.after()
    y = rig("eightcard", {"Locations": [{"Type": t, **{q: fwd(w / "eightcard" / t) for q in ("Source", "SourceSteamDeck", "SourceLinux")}} for t in ("Save", "State")]}); y.put("S" * 5000, w / "eightcard" / "Save"); y.put(BIG, w / "eightcard" / "State"); y.after()
    (w / "eightcard" / "State").rename(w / "eightcard" / "out"); y.put("T" * 5000, w / "eightcard" / "Save"); y.after()
    z = rig("eightnew"); z.away(True); z.put(BIG); z.after(); z.put(SMALL); z.after(); asks = z.held(); z.away(False); z.sync(); new = asks and not z.note() and z.nas() == b(SMALL) and not z.pins()      # the first copy on the NAS replaces nothing
    if not new: return False, ("a game that is new on the NAS", asks, z.note(), {k: len(q) for k, q in z.nas().items()}, z.pins())
    return all(all(v[:3]) for v in out.values()) and not x.note() and set(x.nas()) == {"s.dat"} and not y.note() and y.nas().get("Save/s.dat") == b"T" * 5000 and len(y.nas()) == 2, (out, x.note(), sorted(x.nas()), y.note(), sorted(y.nas()))
check("8 nothing is asked when nothing is lost", t8)
def t9():
    x = rig("nine"); x.put({f"s{n}": BIG for n in range(4)}); x.after(); x.put({f"s{n}": "M" * 190000 for n in range(4)}); real, count = x.sm.copy_atomic, [0]
    def cut(a, z):
        if "Current" in Path(z).parts:
            count[0] += 1
            if count[0] == 2: raise OSError("cut off")
        return real(a, z)
    x.sm.copy_atomic = cut
    try: x.after()
    except OSError: pass
    x.sm.copy_atomic = real; x.put({f"s{n}": "N" * 150000 for n in range(4)}); x.after(); one = not x.note()
    y = rig("nineb"); y.put(SMALL); y.after(); y.put(BIG); y.after(); small = next(p for p in y.home(w / "nineb" / "local").glob("Versions/*") if y.raw(p) == b(SMALL)); hush(y.sm.restore_version, y.game(), small, y.config(), "Windows"); a = y.raw(y.live) == b(SMALL), y.note()
    hush(y.sm.undo_last_restore, y.game(), y.config(), "Windows", lambda *q: True); c = y.raw(y.live) == b(BIG), y.note(); hush(y.sm.undo_last_restore, y.game(), y.config(), "Windows", lambda *q: True); y.put(SMALL + "+"); e = y.after(), y.note()
    z = rig("ninec"); z.put(BIG); z.after(); z.other(SMALL); z.all(); f = z.raw(z.live) == b(SMALL), z.note(); z.put(SMALL + "+"); h = z.after()
    return one and a == c == f == (True, {}) and y.sm.SHRUNK not in str(e[1]) and h[1] == "pushed" and not z.note(), (one, a, c, e, f, h, z.note())
check("9 nor when it was put here on purpose", t9)
def t10():
    out = [(k, not x.note(), x.nas() == b(SMALL)) for k, x in ((k, shrank("ten" + str(k), game=g, **s)) for k, (g, s) in enumerate(((None, {"ConflictPolicy": "AlwaysLocal"}), ({"ConflictPolicy": "AlwaysLocal"}, {}), (None, {"HoldSmallerSave": False}), ({"HoldSmallerSave": False}, {}))))]
    x = shrank("tenlate"); held = x.held(); g = json.loads((x.d / "Games.json").read_text()); g["Settings"]["HoldSmallerSave"] = False; (x.d / "Games.json").write_text(json.dumps(g)); x.put(SMALL + "+"); x.after()
    y = rig("tenalone"); g = json.loads((y.d / "Games.json").read_text()); g["Settings"].pop("BackupRoots"); (y.d / "Games.json").write_text(json.dumps(g)); y.put(BIG); y.after(); y.put(SMALL); y.after()
    d2, sm2, _ = device("tencards", [{"Name": "Cards", "Platform": "Emulators", "PerFileGlob": "*.mcd", "PerFileLabel": "PS1", "HoldSmallerSave": False, **{"PerFileSource" + q: fwd(w / "tencards" / "cards") for q in ("", "SteamDeck", "Linux")}}], "Windows")
    save(w / "tencards" / "cards" / "Eve.mcd", "x", 60); own = [g.get("HoldSmallerSave") for g in sm2.expand_games(sm2.load_config(), "Windows")["Games"]]
    if own != [False]: return False, ("the games of an entry", own)
    return all(a and c for _, a, c in out) and held and not x.note() and x.nas() == b(SMALL + "+") and not x.pins() and not y.note() and y.local() == b(SMALL), (out, held, x.note(), y.note())
check("10 switched off, and a device without a NAS", t10)
def t11():
    x = shrank("eleven"); held = x.held(); x.put("B" * 199000 + "played on"); r = x.after(); one = held and r[1] == "pushed" and not x.note() and not x.pins()
    z = lambda hours: {"slot_00/progress.sav": table(hours * H)}; y = shrank("elevenb", z(40), z(1)); a = y.held(); y.put(z(24)); y.after(); c = y.held(), y.nas() == z(40); y.put(z(39.9)); y.after(); e = y.held(); y.put(z(40.5)); y.after()
    return one and a and c == (True, True) and e and not y.note() and y.nas() == z(40.5), (r, x.note(), a, c, e, y.note())
check("11 it goes when everything is back, not before", t11)
def t12():
    x = shrank("twelve"); a = x.settle("mine"); unpinned = not x.pins(); r = x.after(); one = x.nas() == b(SMALL) and not x.note() and any(x.raw(p) == b(BIG) for p in x.home(w / "twelve" / "nas").glob("Versions/*")); x.put(SMALL + "+"); again = x.after()
    y = shrank("twelveb"); c = y.settle("nas"); y.after(); two = y.raw(y.live) == b(BIG) == y.nas() and not y.note() and not y.pins(); z = shrank("twelvec"); (z.kept() / "PINNED.txt").write_text("my label"); z.settle("mine")
    return one and unpinned and again[1] == "pushed" and two and z.pins() == ["my label"] and len(x.said) == len(y.said) == 1, (a, r, one, unpinned, again, c, two, z.pins())
check("12 both answers", t12)
def t13():
    x = shrank("thirteen"); kept = x.note().get("kept"); x.other("O" * 210000); x.all(); x.sync(); x.after(); a = x.held() and x.note().get("kept") == kept; x.sm.note_conflict("PC", G, x.sm.OLDER_THAN_SHARED); x.sm.note_conflict("PC", G, "both changed (x)"); c = x.held()
    y = rig("thirteenb"); y.put(BIG); y.after(); y.sm.note_conflict("PC", G, y.sm.RESTORED_HERE); y.put(SMALL); y.after(); return a and c and x.nas() == b("O" * 210000) and y.sm.RESTORED_HERE in y.note()["why"] and y.nas() == b(BIG), (a, c, x.note(), y.note())
check("13 the reasons do not replace each other", t13)
def t14():
    x = rig("fourteen"); x.put(BIG); x.after(); x.put(SMALL); at = x.home(w / "fourteen" / "nas"); digest = x.sm.folder_digest(x.sm.list_files(x.live, [], [])); x.put(SMALL, at / "Current"); m = json.loads((at / "meta.json").read_text())
    (at / "meta.json").write_text(json.dumps(dict(m, digest=digest, last_device="Deck"))); x.sm.set_base("PC", G, digest); x.sync(); x.after(); one = not x.note() and x.nas() == b(SMALL)      # as an older version of the program left it
    y = rig("fourteenb"); y.put("F" * 100000); y.after(); y.other(BIG); real = y.sm.renew_local_backup; y.sm.renew_local_backup = lambda *a, **k: True; y.all(); y.sm.renew_local_backup = real; got = y.raw(y.live) == b(BIG)
    y.put(SMALL); y.sync(); y.all(); return one and got and y.held() and y.nas() == b(BIG), (one, x.note(), got, y.note(), len(y.nas()["s.dat"]))
check("14 the save in step is never called a loss; a fetched one that was played is looked at", t14)
def t15():
    x = rig("fifteen"); x.put(BIG); x.after(); shutil.rmtree(w / "fifteen" / "local"); (w / "fifteen" / "local").mkdir(); x.put(SMALL); r = x.after(); return x.held() and x.nas() == b(BIG) and x.raw(x.kept()) == b(BIG), (r, x.note())
check("15 without a local backup", t15)
def t16():
    x = shrank("sixteen"); sm, c = x.sm, x.config(); why = sm.conflict_why(x.game(), c["Settings"], "Windows", "PC", None, w / "sixteen" / "nas"); menu = "\n".join(hush(sm.menu_needs, c, "Windows", sm.waiting_conflicts("PC"), {})[0]); told = []
    sys.modules.pop("otherdevices", None); import otherdevices; mine = otherdevices.own_problems(sm, c, "Windows"); watcher = x.pcwatch.Watcher(sm, "Windows", running=lambda: (set(), {1}), command=lambda *a: 0, notice=lambda *a: told.append(a), files=lambda: []); watcher.waiting = set(); watcher.needs_you()
    note = sm.held_notice("PC", G); sys.modules.pop("romm", None); import romm; asked = []; romm.load = lambda s: {"address": "a", "token": "t", "links": {G: 1}, "base": {}}; romm.plan_one = lambda *a: asked.append(a) or ("same", "", {"local": 1}); romm.Api = lambda *a, **k: argparse.Namespace(call=lambda *b: {}); romm.save = lambda *a: None
    said = hush(romm.auto_sync, sm, c["Settings"], "Windows", c["Games"], "after the game")[0]; words = "holds much less than"
    return words in why and x.note()["kept"] in why and "Much smaller than before" in menu and "Two different" not in menu and words in mine[0]["text"] and words in str(told) and words in note and not asked and said, (why, menu, mine, told, note, said, asked)
check("16 it is said everywhere", t16)
def t17():
    x = shrank("seventeen", VersionCount=2); kept = x.note().get("kept")
    for n in range(4): x.put(f"{SMALL} {n}"); x.after()
    return x.held() and x.raw(x.kept()) == b(BIG) and x.note()["kept"] == kept and x.nas() == b(BIG), (kept, x.note(), [p.name for p in x.home(w / "seventeen" / "local").glob("Versions/*")])
check("17 the kept version is not trimmed", t17)
class Cut(BaseException): pass
def t18():
    out, ends = [], 0
    for step in range(40):
        x = rig(f"cut{step}"); x.sm.run_with_timeout = lambda f, s: (True, f()); x.put({"s.dat": BIG, "t.dat": BIG}); x.after(); x.put({"s.dat": SMALL, "t.dat": SMALL}); real = {"replace": os.replace, "copy2": shutil.copy2, "unlink": Path.unlink}; n = [step]
        def g(f):
            def go(*a, **k):
                n[0] -= 1
                if n[0] < 0: raise Cut
                return f(*a, **k)
            return go
        os.replace, shutil.copy2, Path.unlink = (g(f) for f in real.values()); whole = False
        try: x.after(); whole = True
        except Cut: pass
        finally: os.replace, shutil.copy2, Path.unlink = real.values(); [t[1].close() for t in list(x.sm.TURNS.values())]; x.sm.TURNS.clear()
        x.sm.BACKUP_LOCK = threading.Lock(); x.sync(); x.put({"s.dat": SMALL + "2", "t.dat": SMALL}); x.after(); x.sync(); x.all(); big = {"s.dat": BIG.encode(), "t.dat": BIG.encode()}
        ok = x.nas() == big and x.held() and any(x.raw(p) == big for p in x.home(w / f"cut{step}" / "local").glob("Versions/*"))
        if not ok: out.append((step, x.note(), {k: len(v) for k, v in x.nas().items()}))
        shutil.rmtree(w / f"cut{step}", ignore_errors=True)
        if whole: ends = step; break
    return not out and ends > 5, (ends, out[:4])
check("18 a power cut in between", t18)
def direct(x, tag): return hush(x.sm.backup_game, x.game(), x.config()["Settings"], "Windows", w / tag / "nas", "PC", False)[0]
def small_text(x): return "\n".join(hush(x.sm.conflict_why, x.game(), x.config()["Settings"], "Windows", "PC", None, w / x.d.parent.name / "nas")[0:1])
def t19():
    x = rig("nineteen"); x.put("t" * 3000); x.after(); x.put(BIG); a = direct(x, "nineteen"); x.put(SMALL); r = x.after(); one = x.nas() == b(BIG) and x.held()
    y = rig("nineteenb"); y.put("t" * 3000); y.after(); y.put(BIG); direct(y, "nineteenb"); y.away(True); y.put(SMALL); y.after(); y.away(False); y.sync(); y.all(); x.put("n" * 60000); x.after(); return a == "backed_up" and r[1] == "nas_changed" and one and x.held() and x.nas() == b(BIG) and y.held() and y.nas() == b(BIG), (a, r, one, y.note())
check("19 the last backup went straight to the NAS, the local one is older", t19)
def t20():
    x = rig("twenty"); x.put(BIG); direct(x, "twenty"); x.other("B" * 200001); at = x.home(w / "twenty" / "nas") / "meta.json"; m = json.loads(at.read_text()); at.write_text(json.dumps(dict(m, last_backup="2026-01-01T10:00:00"))); shutil.rmtree(x.live); shutil.rmtree(x.d / "State", ignore_errors=True)
    x.all(); got = x.raw(x.live) == b("B" * 200001) and not x.local(); x.away(True); x.put(SMALL); x.after(); x.away(False); x.sync()
    y = rig("twentyb"); y.put(BIG); y.after(); y.away(True); real = y.sm.hold_smaller; y.sm.hold_smaller = lambda *a: ("", False, None); y.put(SMALL); time.sleep(1.2); y.after(); y.sm.hold_smaller = real; y.away(False); y.sync()      # as an older version made that backup
    return got and x.held() and x.nas() == b("B" * 200001) and y.held() and y.nas() == b(BIG), (got, x.note(), y.note())
check("20 only fetched here and never backed up, or backed up small by an older version: looked at when it is sent", t20)
def t21():
    out = []
    for how in ("after", "sync", "all"): x = rig("one21" + how); x.put(BIG); x.after(); x.put(SMALL); direct(x, "one21" + how); a = x.held() and "kept" not in x.note(); x.put(BIG + "more"); time.sleep(1.2); x.away(True); x.after(); x.away(False); getattr(x, how)(); out.append((a, not x.note(), x.nas() == b(BIG + "more"), how))
    return all(all(o) for o in out), out
check("21 held on its way straight to the NAS, and the full save is back: sent again by every way", t21)
def t22():
    x = shrank("two22"); h = x.held(); x.put("N" * 185000); x.after(); text = small_text(x); one = x.held() and x.nas() == b(BIG) and len(x.pins()) == 1 and "for a while" in text; x.put("B" * 190000 + "N" * 12000); x.after(); two = not x.note() and x.nas() != b(BIG)
    c = lambda *t: {"c.mcd": card(*[(f"BASLUS-0006{n}A", s) for n, s in enumerate(t)])}; y = shrank("two22b", c("ONE A", "TWO A"), c("ONE A")); g = y.held(); y.put(c("ONE A", "TWO NEW")); y.after(); three = y.held() and y.nas() == c("ONE A", "TWO A"); y.put(c("ONE A", "TWO A")); y.after()
    return h and one and two and g and three and not y.note(), (h, one, text, two, x.note(), g, three, y.note())
check("22 a new game that has grown to the old size, or that is on the memory card under the same name, is not the save from before", t22)
def t23():
    x = rig("three23"); x.put("a" * 60000); x.after(); asked = []
    for k in range(5): x.put("M" * (150000 + k)); x.after(); x.put("b" * (60000 + k)); x.after(); asked.append(x.held()); x.settle("mine") if x.held() else None; x.after()
    x.put("M" * 150009); x.after(); x.put(SMALL); x.after(); other = x.held()      # another loss than the one that was accepted
    y = rig("three23b"); f = lambda s, k: {"run.json": json.dumps({"playtime": s}), "meta.sav": "m" * (100000 + k)}; y.put(f(3600, 0)); y.after(); y.put(f(60, 2)); y.after(); run = not y.note() and y.nas() == {n: d.encode() for n, d in f(60, 2).items()}; y.put({"run.json": json.dumps({"playtime": 2}), "meta.sav": "m" * 100002}); y.after(); still = y.held()
    return asked == [True, True, False, False, False] and other and run and still, (asked, other, run, still, y.note())
check("23 big for a while and small again: asked twice, then no more; the play time of one run is not the game's", t23)
def t24():
    out = {}
    for tag, big, small in (("names", {"profile_9F3A7C.sav": BIG}, {"profile_B21D0E.sav": SMALL}), ("folder", {"save": BIG}, {"save/new.dat": SMALL})): x = shrank("four24" + tag, big, small); out[tag] = (x.held(), x.nas() == {n: d.encode() for n, d in big.items()})
    x = shrank("four24same", {"profile_9F3A7C.sav": BIG}, {"profile_B21D0E.sav": "C" * 190000}); return all(all(o) for o in out.values()) and not x.note() and len(x.nas()) == 1, (out, x.note())
check("24 the new game has other file names", t24)
def t25():
    out = [(x.held(), len(x.nas())) for x in (shrank("five25", {"autosave.sav": BIG, "options.ini": "o" * 300}, {"autosave.sav": SMALL, "options.ini": "o" * 301}), shrank("five25b", {"autosave.sav": BIG, "options.ini": "o" * 300}, {"options.ini": "o" * 301}), shrank("five25c", {"backup/save.dat": BIG}, {"backup/save.dat": SMALL}))]
    x = shrank("five25d", {"slot1.sav": "S" * 5000, "autosave.sav": BIG}, {"slot1.sav": "S" * 5001}); return out == [(True, 2), (True, 2), (True, 1)] and not x.note(), (out, x.note())
check("25 a game that only has an autosave", t25)
def t26():
    import zlib; ID = "0100317013770000"; f = lambda *names: {"user/SHK_Metadata.SAVE": b"\0\0\0\0" + zlib.compress(b"myMainQuestsCompletionRatio = 0.5, myPlayTime = { myMilliseconds = l3600000, }"), **{f"user/{n}.SAVE": n.encode() * 60000 for n in names}}
    x = shrank("six26", f("Slot1", "Slot2", "Slot3"), f(), {"SwitchTitleID": ID}, name=f"Switch - {ID}"); y = shrank("six26b", f("Slot1", "Slot2", "Slot3"), f("Slot1", "Slot2", "Slot4"), {"SwitchTitleID": ID}, name=f"Switch - {ID}"); return x.held() and len(x.nas()) == 4 and not y.note(), (x.note(), sorted(x.nas()), y.note())
check("26 a reader that knows only the best play time: the save files count too", t26)
def t27():
    x = rig("seven27"); x.put(BIG); x.after(); x.other("O" * 210000); x.put(BIG + "p"); x.before(1); mine = x.note().get("keep"); x.put(SMALL); x.after(); one = mine == "mine" and x.held() and x.nas() == b("O" * 210000) and x.raw(x.kept()) == b(BIG + "p"); x.settle("mine"); x.after(); one = one and x.nas() == b(SMALL) and not x.note()
    y = rig("seven27b"); y.put(BIG); y.after(); y.other("O" * 210000); y.put(BIG + "p"); y.after(); y.settle("mine"); y.away(True); y.put(SMALL); y.after(); y.away(False); y.sync(); y.all(); two = y.held() and y.nas() == b("O" * 210000)
    u = rig("seven27e"); u.put(BIG); u.after(); u.other("O" * 210000); u.put(BIG + "p"); u.before(1); u.put(SMALL); u.all(); two = two and u.held() and u.nas() == b("O" * 210000)      # Sync all makes the local backup again first (random days, world 91000)
    z = rig("seven27c"); z.put(BIG); z.after(); z.other("O" * 210000); z.put(BIG + "p"); z.after(); z.settle("mine"); z.put(BIG + "p and on"); z.after(); three = not z.note() and z.nas() == b(BIG + "p and on")
    v = rig("seven27d"); v.put(BIG); v.after(); v.other("O" * 210000); v.put(SMALL); v.after(); v.settle("mine"); v.put(SMALL + "+"); v.after(); four = not v.note() and v.nas() == b(SMALL + "+"); return one and two and three and four, (one, two, y.note(), three, z.note(), four, v.note())
check("27 'keep this device's save' is for the save that you chose, and what goes on from it", t27)
def t28():
    out = []
    for tag, near in (("a", True), ("b", False)):
        x = rig("eight28" + tag, near=near); go = x.after if near else lambda: direct(x, "eight28b"); x.put({f"s{n}": BIG for n in range(4)}); go(); x.put({f"s{n}": BIG + "+" for n in range(4)}); real, count = x.sm.copy_atomic, [0]
        def cut(a, z):
            if "Current" in Path(z).parts:
                count[0] += 1
                if count[0] == 2: raise OSError("cut off")
            return real(a, z)
        x.sm.copy_atomic = cut
        try: go()
        except OSError: pass
        x.sm.copy_atomic = real; x.put({f"s{n}": b"\0" * 200001 for n in range(4)}); go(); x.sync() if near else go(); versions = [x.raw(p) for q in ("nas", "local") for p in x.home(w / ("eight28" + tag) / q).glob("Versions/*") if p.exists()]
        out.append((x.held(), not any(v and not v.strip(b"\0") for v in x.nas().values()), {f"s{n}": BIG.encode() for n in range(4)} in versions + [x.nas()]))
    return all(all(o) for o in out), out
check("28 the backup was cut off, and the save is full of zeroes after it", t28)
def t29():
    def go(tag, pick): x = rig(tag, VersionCount=3); x.put("a" * 90000); x.after(); x.away(True); x.put(BIG); x.after(); x.put(SMALL); x.after(); x.away(False); text = small_text(x); said = x.settle(pick); return x, text, said
    x, text, said = go("nine29", "nas"); old = x.raw(x.live) == b("a" * 90000); [(x.put("a" * 90000 + str(k)), x.after()) for k in range(5)]; kept = any(x.raw(p) == b(BIG) for p in x.home(w / "nine29" / "local").glob("Versions/*")) and not x.note() and x.nas() == b("a" * 90000 + "4")
    q = rig("nine29q", VersionCount=3, ConflictPolicy="Ask"); q.put("a" * 90000); q.after(); q.away(True); q.put(BIG); q.after(); q.put(SMALL); q.after(); q.away(False); q.before(0); kept = kept and q.raw(q.live) == b("a" * 90000) and not q.note() and len(q.pins()) == 1      # the question before a game starts: the same
    y, _, said = go("nine29b", "before"); back = y.raw(y.live) == b(BIG); y.sync(); y.after(); sent = y.nas() == b(BIG) and not y.note() and not y.pins(); offered = [d[1].get("before") for d in x.said + y.said]
    z = shrank("nine29c"); z.settle(None); none = z.said[0][1].get("before") is None and "not on the NAS" not in small_text(z)      # the save from before is the one on the NAS: two answers, as always
    v, _, _ = go("nine29d", None); asks = []; v.sm.ask = lambda q="": asks.append(q) or "s"; out = hush(v.sm.choose_conflicts, v.config(), "Windows"); letters = "S = the save from before" in asks[0] and v.raw(v.live) == b(BIG); line = "PUT BACK " + v.sm.before_line({"before": offered[0]})
    return "not on the NAS" in text and old and kept and back and sent and all(offered) and none and letters and len(line) <= 83, (text, old, kept, said, back, sent, y.note(), y.pins(), none, letters, len(line), line)
check("29 the save from before was never on the NAS: said, offered as a third answer, and never trimmed", t29)
def t30():
    j = lambda **k: {f"{n}.json": json.dumps({"PlayTime": h * 3600, "pad": "p" * 40000}) for n, h in k.items()}; out = {}
    for tag, here, asks in (("gone", dict(slot1=41), True), ("lower", dict(slot1=41, slot2=10), True), ("further", dict(slot1=41, slot2=30), False)):
        x = rig("thirty" + tag); x.put(j(slot1=40, slot2=30)); x.after(); at = x.home(w / ("thirty" + tag) / "nas") / "meta.json"; m = json.loads(at.read_text()); at.write_text(json.dumps(dict(m, last_backup="2026-01-01T10:00:00"))); shutil.rmtree(x.d / "State"); shutil.rmtree(w / ("thirty" + tag) / "local"); (w / ("thirty" + tag) / "local").mkdir()
        x.put(j(**here)); x.after(); out[tag] = (bool(x.note()) == asks, (x.nas() == {n: d.encode() for n, d in j(slot1=40, slot2=30).items()}) == asks, x.note())
    return all(o[0] and o[1] for o in out.values()), out
check("30 a device without its notes: further in one slot, and another one is missing or lower", t30)
def t31():
    x = rig("thirtyone"); x.put(BIG); x.after(); (x.d / "State" / "PC-checked.json").write_text(json.dumps({x.home(w / "thirtyone" / "nas").name: {"when": "2026-12-24T00:00:00", "bad": "s.dat"}})); x.put(SMALL); r = direct(x, "thirtyone"); one = r == "conflict" and x.held() and x.nas() == b(BIG); x.put(BIG + "+"); direct(x, "thirtyone")
    return one and x.nas() == b(BIG + "+") and not x.note() and not x.sm.known_damaged("PC", x.home(w / "thirtyone" / "nas").name), (r, one, x.note())
check("31 the copy on the NAS is noted as damaged", t31)
def t32():
    out = []
    for n, end in enumerate(("mine", "nas", "back")):
        x = rig(f"thirtytwo{n}"); x.put(BIG); x.after(); [(x.put(SMALL + str(k)), x.after()) for k in range(6)]; pins = lambda: len(list(x.home(w / f"thirtytwo{n}" / "nas").glob("Versions/*__ConflictCopy/PINNED.txt"))); a = pins()
        if end == "back": x.put(BIG + "x")
        else: x.settle(end)
        x.after(); out.append((a, pins(), not x.note()))
    return all(o == (1, 0, True) for o in out), out
check("32 played on while it waits: one pinned copy on the NAS, none after the choice", t32)
print("\n".join(res))
