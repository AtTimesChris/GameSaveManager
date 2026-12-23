"""15.9.35 checks, second part of test_deck_first.py (made-up games and NAS in a temporary folder; nothing real is touched).
Found by the attacker in the first form of this change (14 also on 15.9.34 for a game whose program is known), and by the user's Pokemon test:
14    A game is started on the Deck for the first time without a fetch, and the PC's 40 hours are on the NAS: the new, empty save does not replace them; both are kept and you choose. When you chose this
      device's save it goes up.
15    A save that was backed up straight to the NAS (no local record) and changed right before the watcher restarts, and a first save made before a restart: both are backed up after it.
16    Also seen: a save over 32 MB, a date in the future, the second save place of a game, a memory card made after the watcher started. A backup that fails is tried again after an hour, not at every look.
17    A backup that is cut off while the old save is being put in Versions leaves no half version, and the whole old save is not called NOT WHOLE. A backup straight to the NAS that is cut off is marked too.
18    launch with an emulator's entry: a memory card made in this session is backed up; a NAS that hangs holds the game up no longer than PreLaunchMaxSeconds; SkipLaunchChecks counts.
19    The look for unseen saves writes no other emulator's copy; the ordinary backup does, as before.
20    A Switch game that is played for the first time while the watcher runs (Pokemon Mystery Dungeon in Ryujinx): its new folder is known when the emulator closes, and it is backed up.
21    A NAS that hangs while the log is sent does not hold up the watcher; two sends never run together."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_lab import *
# ---- 14 to 21 the attacker, and the Pokemon test
def pair(tag):
    d1, s1, _ = device(tag + "pc", [{"Name": "Eve", **place(tag + "pc", "eve")}], "Windows"); d2, s2, _ = device(tag + "dk", [{"Name": "Eve", **place(tag + "dk", "eve")}]); nas = w / (tag + "pc") / "nas"
    for d in (d1, d2):
        c = json.loads((d / "Games.json").read_text()); c["Settings"]["BackupRoots"] = {q: fwd(nas) for q in ("Windows", "SteamDeck", P)}; (d / "Games.json").write_text(json.dumps(c))
    return (d1, s1), (d2, s2), nas
def to_nas(sm, name, plat="SteamDeck"):
    config = sm.expand_games(sm.load_config(), plat); game = next(g for g in config["Games"] if g["Name"] == name); primary, _ = sm.get_roots(config["Settings"], plat)
    return hush(sm.backup_game, game, config["Settings"], plat, primary, "PC" if plat == "Windows" else "Deck", False)[0]
def current(root, name): return {p.name: p.read_text()[:30] for p in (next(root.rglob(name)) / "Current").rglob("*") if p.is_file()}
def t14():
    (d1, s1), (d2, s2), nas = pair("a14"); save(w / "a14pc" / "eve" / "s.dat", "PC 40 hours", 9000); save(w / "a14dk" / "eve" / "s.dat", "empty new game", 60); a = to_nas(s1, "Eve", "Windows"); b = to_nas(s2, "Eve")
    there, waits = current(nas, "Eve"), list(s2.waiting_conflicts("Deck")); kept = [p.read_text() for p in (next(nas.rglob("Eve")) / "Versions").rglob("s.dat")]
    config = s2.load_config(); hush(s2.keep_this_save, config["Games"][0], config["Settings"], "SteamDeck", "Deck"); c = to_nas(s2, "Eve")
    return (a, b, c) == ("backed_up", "conflict", "backed_up") and there == {"s.dat": "PC 40 hours"} and waits == ["Eve"] and "empty new game" in kept and current(nas, "Eve") == {"s.dat": "empty new game"}, (a, b, c, there, waits, kept, current(nas, "Eve"))
check("14 a new save here does not replace the other device's", t14)
def t15():
    names = set(); d, sm, x, now, did, go = deck("fifteen", [{"Name": n, **place("fifteen", n)} for n in ("Known", "First")], names); go(10); save(w / "fifteen" / "Known" / "s", "a", 9000); r = to_nas(sm, "Known")
    f, g = w / "fifteen" / "Known" / "s", w / "fifteen" / "First" / "s"; g.parent.mkdir(); f.write_text("b"); g.write_text("first"); [os.utime(p, (now[0], now[0])) for p in (f, g)]; go(100); early = list(did); import pcwatch
    y = pcwatch.Watcher(sm, "SteamDeck", running=lambda: (set(), {1}), clock=lambda: now[0], command=lambda *a: did.append(a) or 0, notice=lambda *a: None, helper=lambda *a: False, files=lambda: []); y.next_tell = 1e12
    for _ in range(80): now[0] += 20; y.look()
    return r == "backed_up" and not early and sorted(did) == [ONLY + ("First",), ONLY + ("Known",)], (r, early, did)
check("15 a watcher that restarts", t15)
def t16():
    games = [{"Name": n, **place("sixteen", n)} for n in ("Big", "Future", "Fails")] + [{"Name": "Two", "Locations": [{"Type": "One", **place("sixteen", "one")}, {"Type": "Other", **place("sixteen", "other")}]},
             {"Name": "zEmu", "PerFileGlob": "*.mcd", "PerFileLabel": "Duck", **{"PerFileSource" + q: fwd(w / "sixteen" / "cards") for q in ("", "SteamDeck", "Linux")}}]
    names = set(); d, sm, x, now, did, go = deck("sixteen", games, names); base = w / "sixteen"
    for n in ("Big/s", "Future/s", "Fails/s", "one/s", "other/s", "cards/A.mcd"): save(base / n, "old", 9000)
    (base / "Big" / "s").write_bytes(b"a" * (33 << 20)); os.utime(base / "Big" / "s", (now[0] - 9000,) * 2)
    for n in ("Big", "Future", "Fails", "Two", "Duck - A"): backed_up(sm, n)
    x.command = lambda *a: did.append((round(now[0]), *a)) or int(a[-1] == "Fails"); go(700, 20); none = list(did); (base / "Big" / "s").write_bytes(b"b" * (33 << 20)); (base / "cards" / "New.mcd").write_text("new")
    for n, ago in (("Big/s", 0), ("Future/s", -3 * 86400), ("Fails/s", 0), ("other/s", 0), ("cards/New.mcd", 0)):
        if "Big" not in n and "New" not in n: (base / n).write_text("changed")
        os.utime(base / n, (now[0] - ago,) * 2)
    x.reload(); start = now[0]; go(7300, 20); count = {n: sum(a[-1] == n for a in did) for n in ("Big", "Future", "Fails", "Two", "Duck - New")}
    return not none and count == {"Big": 1, "Future": 1, "Fails": 2, "Two": 1, "Duck - New": 1}, (none, count)
check("16 what else it sees", t16)
def t17():
    d, sm, pcwatch = device("seventeen", [{"Name": "Echo", **place("seventeen", "echo")}]); live, nas = w / "seventeen" / "echo", w / "seventeen" / "nas"; [save(live / f"f{k}", f"one {k}", 9000) for k in range(3)]; to_nas(sm, "Echo"); folder = next(nas.rglob("Echo"))
    [save(live / f"f{k}", f"two {k}", 5000) for k in range(3)]; real = sm.shutil.copytree
    def cut(a, b, **k): Path(b).mkdir(parents=True); shutil.copy2(Path(a) / "f0", b); raise OSError("cut off")
    sm.shutil.copytree = cut
    try: to_nas(sm, "Echo")
    except OSError: pass
    sm.shutil.copytree = real; marker = folder / sm.PUSH_MARKER; marker.write_text(json.dumps({"device": "Deck", "when": "2026-12-23T10:00:00"})); time.sleep(1.1); a = to_nas(sm, "Echo"); one = {p.name: sorted(q.read_text() for q in p.iterdir()) for p in (folder / "Versions").iterdir() if not p.name.endswith(".partial")}
    [save(live / f"f{k}", f"three {k}", 1000) for k in range(3)]; (folder / "Current" / "f0").write_text("three 0"); marker.write_text(json.dumps({"device": "Deck", "when": "2026-12-23T10:00:00"})); sm._HASH_CACHE.clear(); time.sleep(1.1); b = to_nas(sm, "Echo")
    two = {p.name: sorted(q.read_text() for q in p.iterdir()) for p in (folder / "Versions").iterdir() if not p.name.endswith(".partial") and p.name not in one}
    return a == b == "backed_up" and list(one.values()) == [["one 0", "one 1", "one 2"]] and not any("NotWhole" in n for n in one) and len(two) == 1 and all(n.endswith("__NotWhole") for n in two) and current(nas, "Echo") == {f"f{k}": f"three {k}" for k in range(3)}, (a, b, one, two)
check("17 cut off in the snapshot, and straight to the NAS", t17)
def t18():
    cards = w / "eighteen" / "cards"; d, sm, pcwatch = device("eighteen", [{"Name": "zEmu_PS1 - Duckstation", "Platform": "Emulators", "PerFileGlob": "*.mcd", "PerFileLabel": "Duck", **{"PerFileSource" + q: fwd(cards) for q in ("", "SteamDeck", "Linux")}}], P)
    save(cards / "Old.mcd", "old", 9000); r = launch(d, "zEmu_PS1 - Duckstation", f"import pathlib; (pathlib.Path({str(cards)!r}) / 'New.mcd').write_text('new card')"); fresh_card = [p.read_text() for p in (w / "eighteen" / "nas").rglob("New.mcd")]
    said, times = [], []
    for extra, slow in (({"PreLaunchMaxSeconds": 1}, 6), ({"SkipLaunchChecks": True}, 0)):
        c = sm.expand_games(sm.load_config(), P); c["Settings"].update(extra); real = sm.nas_state; asked = []
        def state(*a, **k): asked.append(1); time.sleep(slow); return real(*a, **k)
        sm.nas_state = state; begun = time.monotonic(); go_ = sm.subprocess.run
        class Done: returncode = 7
        def run(command, *a, **k): times.append(time.monotonic() - begun) if command == ["the game"] else None; return Done if command == ["the game"] else go_(command, *a, **k)
        sm.subprocess.run = run
        try: code = hush(sm.cmd_launch, argparse.Namespace(game="zEmu_PS1 - Duckstation", command=["--", "the game"], force_nas=False), c, P)[0]
        finally: sm.subprocess.run = go_; sm.nas_state = real
        said.append((code, len(asked)))
    return fresh_card == ["new card"] and times[0] < 4 and said[0][0] == 7 and said[1][0] == 7 and len(times) == 2, (fresh_card, times, said, (r.stdout + r.stderr)[-200:])
check("18 launch with an entry: new card, a slow NAS, no checks", t18)
def t19():
    base = w / "nineteen"; i = "0100C1F0051B6000"; save(base / "eden" / i / "s.bin", "old", 9000); save(base / "citron" / i / "s.bin", "old", 9000); g = [{"Name": f"zEmu_Switch - {n}", "Platform": "Emulators", "Process": n.lower(), **{"SwitchSource" + q: fwd(base / n.lower()) for q in ("", "SteamDeck", "Linux")}} for n in ("Eden", "Citron")]
    d, sm, pcwatch = device("nineteen", g, P, SwitchUnify=True); env = dict(os.environ, HOME=str(w / "home"), USERPROFILE=str(w / "home")); (w / "home").mkdir(exist_ok=True); seen = []
    for text, words in (("new 1", ["--only-the-save"]), ("new 2", [])):
        save(base / "eden" / i / "s.bin", text, 100 - 10 * len(seen)); r = subprocess.run([sys.executable, "-B", "-I", str(d / "savemanager.py"), "backup", *words, "Switch - " + i], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env=env); seen.append(((base / "citron" / i / "s.bin").read_text(), r.returncode))
    return seen == [("old", 0), ("new 2", 0)] and "new 2" in str(current(w / "nineteen" / "nas", "Switch - " + i)), (seen, r.stdout[-300:])
check("19 only the save, no emulator's copy", t19)
def t20():
    base = w / "twenty" / "nand"; save(base / "0100000000010000" / "s", "a", 9000); names = set(); d, sm, x, now, did, go = deck("twenty", [{"Name": "zEmu_Switch - Eden", "Platform": "Emulators", "Process": "eden", **{"SwitchSource" + q: fwd(base) for q in ("", "SteamDeck", "Linux")}}], names)
    go(20); names.add("eden"); go(30); f = base / "01003D200BAA2000" / "s"; f.parent.mkdir(); f.write_text("first save"); os.utime(f, (now[0], now[0])); go(10); names.clear(); go(60)
    return [a for a in did if a[0] == "backup"] == [("backup", "Switch - 01003D200BAA2000")], did
check("20 a Switch game played for the first time", t20)
def t21():
    names = set(); d, sm, x, now, did, go = deck("twentyone", [{**CARD, **place("twentyone", "card")}], names); sent = []
    def slow(*a): sent.append(1); time.sleep(3)
    sm.push_logs = slow; x.next_tell = 0; begun = time.monotonic()
    for _ in range(3): now[0] += 1900; x.look()
    took = time.monotonic() - begun; x.telling.join(); return len(sent) == 1 and took < 2.5, (len(sent), round(took, 1))
check("21 a NAS that hangs does not hold up the watcher", t21)
print("\n".join(res))
