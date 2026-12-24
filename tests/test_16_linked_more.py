"""16.0 checks, the second half of test_16_linked.py: when the entries of a linked game must NOT simply follow each other. What and why (made-up game and devices in temporary folders, tests/linked_lab.py):
1     Two uploads at two moments: the PC sent the Deck's own older save under the second name, and the Deck played on meanwhile. That is an earlier save of the same line, no second save: nothing is asked,
      the Deck's save goes up, and the one it replaces is kept on the NAS.
2     But an old save that was put back on the PC on purpose, and played over on the Deck, is still asked about.
3     After a fetch the PC does not send the other entry at once: the Deck does that itself. When the Deck does not (it sleeps), the PC does after three minutes. It said "changed on both devices" when the two crossed.
4     The emulator is started while the newer save of the Deck lies under the recomp's name: it is fetched and brought into the emulator first (the old save was started, and then there were two).
5     Both devices played: one question before a game, with the name of the game that is started; the answer counts for both entries (cloud save, and this device's save).
6     The same for a choice in NEEDS YOU and in Sync all: the game waits there once, not under both names. A save that was played in the other program a moment before the choice is the one you are shown.
7     The other entry on the NAS is another save than the one you chose about: that stays a question of its own, whichever side you take (also found by the random days, "twins apart").
8     The Deck opens a game whose save the PC sent under the other name, and has that very save already: it is not told to close the game without saving.
9     An entry that holds a whole emulator (RetroArch) is not sent because one game in it was brought in step after a fetch; after a play it goes, as before. An entry with a place on one device only does not
      hold up anything and is not sent with the others.
10    A save that is put back by hand: "no" = neither entry is sent; "yes" = both. Also when the save put back is the one that the NAS still has under one of the two names, and the newer one is there under
      the other name (found by the random days, "twins late": the newer one was replaced without a question). And when "keep mine" was chosen before for the other entry.
11    Keep in step is switched off while a choice waits: the entries are ordinary games again.
12    The PC plays the emulator, the Deck starts the recomp: the warning "is playing this game right now" comes, once.
13    While the choice waits every way to the NAS and from it says no: a backup straight to the NAS (it goes to the local folder), the upload, Sync, a fetch, the check before a game, the sender. Nothing is called sent.
14    An emulator is open on the PC while a save is fetched there by hand: nothing is written into it, and it is done after it was closed. Then the NAS is away for two hours: the other entry is
      sent when it is back, and the log is not filled meanwhile.
15    A step that waits in its note, the entry of a game that is gone from Games.json, a note that cannot be read, a step that never works: nothing breaks and nothing is repeated for ever.
16    The record of a backup says "linked" only when the programs were not played apart.
17    A second emulator on the PC that the linked game does not name: played there (watcher, and launch), the recomp and the other emulator have the save too, and both entries are on the NAS. And the
      other way round: what the Deck sends reaches all three."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
def meta(lab, name): return lab.pc.sm.read_meta(lab.pc.sm.game_dir(lab.nas, name))
def send(d, name): CLOCK.offset += 5; return hush(d.sm.post_game_backup, d.game(name), d.conf()["Settings"], d.plat, d.name)
def step(d): return hush(d.sm.step_now, d.conf()["Settings"], d.plat, "test")
def forget(d): [p.unlink() for p in (d.dir / "State").glob("*.todo")]
def crossed(tag):
    """The Deck played "one" and sent the recomp's entry only; the PC fetched it and sent the emulator's entry; the Deck played "two" and sends."""
    lab = Lab(tag); d, p = lab.deck, lab.pc; d.play("port", "one"); step(d); forget(d); send(d, PORT); hush(p.sm.pull_now, p.game(PORT), p.conf(), p.plat); hush(p.sm.finish_linked, p.conf(), p.plat, None); there = lab.there(GAME), meta(lab, GAME).get("last_device"); d.play("port", "two"); return lab, there
def t1():
    out = []
    for how in ("backup", "sync all", "launch", "sync"):
        lab, there = crossed("one" + how[:6].replace(" ", "")); d = lab.deck; asked = []; d.sm.prompt_choice = lambda *a: asked.append(a) or None
        if how == "backup": d.backup(PORT)
        elif how == "sync all": step(d); d.syncall()
        elif how == "launch": step(d); hush(d.sm.pre_launch_check, d.game(GAME), d.conf()["Settings"], d.plat, "Deck"); send(d, GAME); send(d, PORT)
        else: step(d); c = d.conf(); _, local = d.sm.get_roots(c["Settings"], d.plat); [hush(d.sm.backup_one_game, d.game(n), c["Settings"], d.plat, local, "Deck", False, True) for n in (GAME, PORT)]; CLOCK.offset += 5; d.command("sync")
        old = [read(v) for v in (lab.nas / "Switch" / GAME / "Versions").glob("*")] or [read(v) for v in (d.sm.game_dir(lab.nas, GAME) / "Versions").iterdir()]; out.append((there == ("one", "PC") and [lab.there(GAME), lab.there(PORT)] == ["two", "two"] and not asked and not d.waits() and state_of("one") in old, how, there, asked, lab.now()))
    return all(o[0] for o in out), [o for o in out if not o[0]]
check("1 an earlier save of the same line is no second save", t1)
def t2():
    lab = Lab("two"); d, p = lab.deck, lab.pc; d.session("alphagame", "port", "one"); lab.quiet_time(900); d.session("alphagame", "port", "two"); lab.quiet_time(900); both = lab.same("two")
    p.play("emu", "one"); step(p); hush(p.sm.finish_linked, p.conf(), p.plat, {GAME}); d.play("port", "three"); d.backup(PORT); return both and [lab.there(GAME), lab.there(PORT)] == ["one", "one"] and d.both() == ["three", "three"] and len(d.waits()) == 1 and set(d.waits()) <= {GAME, PORT}, lab.now()
check("2 an old save that was put back on purpose is asked about", t2)
def t3():
    out = []
    for sleeps in (False, True):
        lab = Lab(f"three{sleeps}"); lab.quiet_time(60); d, p = lab.deck, lab.pc; d.play("port", "new"); step(d); forget(d); send(d, PORT); p.looks(130); early = p.both(), lab.there(GAME), [w for w in p.did if w[0] != "verify"]; p.looks(20)
        if not sleeps: d.play("port", "newer"); d.backup(PORT)
        lab.quiet_time(1200) if not sleeps else p.looks(900); out.append((early[0] == ["new", "new"] and early[1] == "zero" and (lab.same("newer") if not sleeps else [lab.there(GAME), lab.there(PORT)] == ["new", "new"] and not p.waits()), early, lab.now()))
    return all(o[0] for o in out), out
check("3 after a fetch the other device is left time to send the other entry", t3)
def started(d, name, answer=None):
    """What launch does before the game, with your answer to its question; then the step before the game."""
    asked = []; d.sm.prompt_choice = lambda title, text, labels: asked.append((title, text)) or answer; c = d.conf(); g = d.game(name, c); primary, _ = d.sm.get_roots(c["Settings"], d.plat)
    ok = hush(d.sm.check_linked_first, d.sm.linked_entries(g, c["Settings"], d.plat), name, primary, c["Settings"], d.plat, d.name) and hush(d.sm.pre_launch_check, d.sm.newest_switch_copy(g, d.plat), c["Settings"], d.plat, d.name); step(d); d.sm.prompt_choice = lambda *a: None; return ok, asked
def t4():
    lab = Lab("four"); d, p = lab.deck, lab.pc; d.play("port", "new"); step(d); forget(d); send(d, PORT); r = started(p, GAME); return r == (True, []) and p.both() == ["new", "new"] and lab.there(GAME) == "zero", (r, lab.now())
check("4 the newer save lies under the other name", t4)
def both_played(tag):
    lab = Lab(tag); d, p = lab.deck, lab.pc; d.play("port", "D"); d.backup(PORT); p.play("emu", "P"); step(p); return lab, d, p
def t5():
    out = []
    for answer, text in ((0, "D"), (1, "P")):
        lab, d, p = both_played(f"five{answer}"); ok, asked = started(p, GAME, answer); here = p.both(); waits = p.waits(); lab.quiet_time(2400); out.append((ok and len(asked) == 1 and GAME in asked[0][0] and here == [text, text] and not waits and lab.same(text) and lab.kept("P" if answer == 0 else "D"), [a[0] for a in asked], here, waits, lab.now()))
    return all(o[0] for o in out), out
check("5 one question before a game", t5)
def t6():
    out = []
    for how in ("needs you", "sync all"):
        for pick, text in (("nas", "D"), ("mine", "P")):
            lab, d, p = both_played("six" + how[0] + pick)
            if how == "needs you": p.backup(GAME); before = set(p.waits()); r = hush(p.sm.settle_one, p.game(GAME), p.conf(), p.plat, lambda *a: pick); asked = [1]
            else: before = {GAME}; asked = []; p.sm.prompt_choice = lambda *a: asked.append(1) or (0 if pick == "nas" else 1); r = p.syncall(False); p.sm.prompt_choice = lambda *a: None
            after = p.waits(); lab.quiet_time(2400); out.append((before == {GAME} and len(asked) == 1 and not after and lab.same(text), how, pick, before, len(asked), after, r, lab.now()))
    return all(o[0] for o in out), [o for o in out if not o[0]]
check("6 one choice settles both", t6)
def t6b():
    lab, d, p = both_played("sixb"); p.backup(GAME); p.play("port", "last"); shown = []; r = hush(p.sm.settle_one, p.game(GAME), p.conf(), p.plat, lambda g, x: shown.append(sorted(f.read_text() for f in x["local_files"].values())) or "nas"); return shown == [["last|a", "last|b"]] and p.both() == ["D", "D"] and lab.kept("last"), (r, shown, lab.now())
check("6b the newest save of both programs is shown", t6b)
def t7():
    lab = Lab("seven", link=False); d, p = lab.deck, lab.pc; d.play("port", "R"); d.play("emu", "E"); d.backup(PORT); d.backup(GAME); p.play("emu", "P"); p.backup(GAME); before = set(p.waits()); hush(p.sm.settle_one, p.game(GAME), p.conf(), p.plat, lambda *a: "mine"); p.syncall(); after = set(p.waits()); return before == {GAME} and after == {PORT} and lab.there(PORT) == "R", (before, after, lab.now())
check("7 another save under the other name stays a question", t7)
def t7b():
    out = []
    for pick in ("mine", "nas"):
        lab = Lab("sevenb" + pick); lab.quiet_time(60); p = lab.pc; p.play("port", "one"); step(p); forget(p); send(p, PORT); p.sm.ask = lambda q: ""; v = next(x["path"] for x in p.sm.collect_restore_points(p.game(GAME), [("Main", lab.nas)]) if read(x["path"]) == state_of("zero"))
        p.play("emu", "two"); step(p); forget(p); hush(p.sm.renew_local_backup, p.game(GAME), p.conf()["Settings"], p.plat, "PC"); hush(p.sm.note_conflict, "PC", GAME, "changed on both devices"); p.sm.set_base("PC", GAME, "another one")      # the emulator's entry waits: "two" here, "zero" on the NAS; under the other name "one" is there
        hush(p.sm.settle_one, p.game(GAME), p.conf(), p.plat, lambda *a: pick); waits = set(p.waits()); p.syncall(); out.append((pick == "mine" or waits == {PORT} and lab.there(PORT) == "one" and p.both() == ["zero", "zero"], pick, waits, lab.now()))
    return all(o[0] for o in out), out
check("7b the same when you take the save of the NAS", t7b)
def t8():
    lab = Lab("eight"); lab.quiet_time(60); d, p = lab.deck, lab.pc; d.play("port", "new"); step(d); forget(d); send(d, PORT); hush(p.sm.pull_now, p.game(PORT), p.conf(), p.plat); hush(p.sm.finish_linked, p.conf(), p.plat, None); there = meta(lab, GAME).get("last_device"); d.told.clear(); d.names.add("ryujinx"); d.looks(20); return there == "PC" and lab.there(GAME) == "new" and not d.told and d.both() == ["new", "new"], (there, d.told, lab.now())
check("8 no false alarm at the start of a game", t8)
def t9():
    whole = lambda d, lab: {"Name": "RetroArch", "Process": "retroarch", **{"Source" + k: fwd(lab.base / q / "retro") for q, k in (("PC", ""), ("Deck", "SteamDeck"))}}
    own = lambda d, lab: {"Name": "Beta Recomp", "Process": "betagame", **{"Source" + k: fwd(lab.base / q / "beta") for q, k in (("PC", ""), ("Deck", "SteamDeck"))}}; here = lambda d, lab: {"Name": "Beta here", **{"Source" + d.key: fwd(lab.base / d.name / "beta")}}
    lab = Lab("nine", extra=(whole, own, here)); d, p = lab.deck, lab.pc
    for q in (d, p):
        b = json.loads((q.dir / "Games.json").read_text()); b["Settings"].setdefault("StepGroups", []).append({"Name": "Beta", "Copies": [{"Name": "Retro", "Path" + q.key: fwd(lab.base / q.name / "retro" / "beta")}, {"Name": "Port", "Path" + q.key: fwd(lab.base / q.name / "beta")}]}); (q.dir / "Games.json").write_text(json.dumps(b))
        for n, t in (("retro/beta/s.srm", "zero"), ("retro/other.srm", "other"), ("beta/s.srm", "zero")): f = lab.base / q.name / n; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(t); os.utime(f, (clock() - 100,) * 2)
        step(q); [q.backup(n) for n in ("RetroArch", "Beta Recomp")]
    f = lab.base / "Deck" / "beta" / "s.srm"; CLOCK.offset += 100; f.write_text("new"); os.utime(f, (clock(),) * 2); step(d); send(d, "Beta Recomp"); forget(d); names = [(n, g) for x in p.instep.with_entries(p.sm, p.instep.groups(p.sm, p.conf()["Settings"], p.plat), p.conf()["Settings"], p.plat) if x["name"] == "Beta" for n, g in x["entries"]]
    hush(p.sm.pull_now, p.game("Beta Recomp"), p.conf(), p.plat); came = (lab.base / "PC" / "retro" / "beta" / "s.srm").read_text(); p.looks(900); retro = read(p.sm.game_dir(lab.nas, "RetroArch") / "Current").get("beta/s.srm"); did = [w for w in p.did[-6:]]; only_here = p.sm.game_dir(lab.nas, "Beta here").exists()
    f = lab.base / "PC" / "retro" / "beta" / "s.srm"; p.names.add("retroarch"); p.looks(20); CLOCK.offset += 60; f.write_text("played"); os.utime(f, (clock(),) * 2); p.looks(20); p.names.clear(); p.looks(60); later = [read(p.sm.game_dir(lab.nas, n) / "Current").get(k) for n, k in (("RetroArch", "beta/s.srm"), ("Beta Recomp", "s.srm"))]
    return names == [("Beta Recomp", True), ("Beta here", False)] and came == "new" and retro == "zero" and not only_here and later[0] == "played", (names, came, retro, only_here, later, did)
check("9 a whole emulator, and an entry of one device", t9)
def t10():
    out = []
    for yes, tag in ((False, "no"), (True, "yes")):
        lab = Lab("ten" + tag); lab.quiet_time(60); d, p = lab.deck, lab.pc; p.session("lichii", "emu", "new"); lab.quiet_time(900); ready = lab.same("new")
        def ask(q): return "1" if q.startswith("Choose restore") else "y" if q.startswith("Also delete") or yes and q.startswith("Use the save you restored") else "YES" if q.startswith("Type YES") else ""
        g = p.game(PORT); points = p.sm.collect_restore_points(g, [("Main", lab.nas)]); k = next(i for i, x in enumerate(points) if read(x["path"]) == state_of("zero")); p.sm.ask = lambda q: str(k + 1) if q.startswith("Choose restore") else ask(q); hush(p.sm.cmd_restore, ns(game=PORT), p.conf(), p.plat); p.sm.ask = lambda *a: ""
        here = p.both(); waits = set(p.waits()); p.syncall(); lab.quiet_time(2400); nas = [lab.there(GAME), lab.there(PORT)]; out.append((ready and here == ["zero", "zero"] and (nas == ["zero", "zero"] and lab.same("zero") if yes else nas == ["new", "new"] and waits == {PORT} and p.both() == ["zero", "zero"] and d.both() == ["new", "new"]), tag, here, waits, lab.now()))
    return all(o[0] for o in out), [o for o in out if not o[0]]
check("10 a save put back by hand", t10)
def t10b():
    out = []
    for yes in (False, True):
        lab = Lab(f"tenb{yes}"); lab.quiet_time(60); p = lab.pc; p.play("port", "new"); step(p); forget(p); send(p, PORT); asked = []; g = p.game(GAME); v = next(x["path"] for x in p.sm.collect_restore_points(g, [("Main", lab.nas)]) if read(x["path"]) == state_of("zero")); p.sm.ask = lambda q: asked.append(q) or ("y" if yes else "")
        hush(p.sm.restore_version, g, v, p.conf(), p.plat); hush(p.sm.choose_after_restore, g, p.conf()["Settings"], p.plat, "PC"); p.sm.ask = lambda *a: ""; waits = set(p.waits()); p.syncall(); p.syncall(); nas = [lab.there(GAME), lab.there(PORT)]; out.append((len(asked) == 1 and p.both() == ["zero", "zero"] and (waits == set() and nas == ["zero", "zero"] if yes else waits == {PORT} and nas == ["zero", "new"]), len(asked), waits, lab.now()))
    return all(o[0] for o in out), out
check("10b the newer save lies under the other name", t10b)
def t10c():
    lab, d, p = both_played("tenc"); p.backup(GAME); hush(p.sm.settle_one, p.game(GAME), p.conf(), p.plat, lambda *a: "mine"); chosen = {n: e.get("keep") for n, e in p.sm.load_conflicts("PC").items()}; g = p.game(PORT); v = next(x["path"] for x in p.sm.collect_restore_points(g, [("Main", lab.nas), ("Local", lab.base / "localPC")]) if read(x["path"]) == state_of("zero"))
    p.sm.ask = lambda q: ""; hush(p.sm.restore_version, g, v, p.conf(), p.plat); hush(p.sm.choose_after_restore, g, p.conf()["Settings"], p.plat, "PC"); p.backup(GAME); p.syncall(); return chosen == {GAME: "mine", PORT: "mine"} and [lab.there(GAME), lab.there(PORT)] == ["D", "D"] and p.both() == ["zero", "zero"] and set(p.waits()) == {PORT}, (chosen, lab.now())
check("10c an earlier choice for the other entry is over", t10c)
def wait_here(tag):
    lab = Lab(tag); d = lab.deck; d.play("port", "R"); d.play("emu", "E"); step(d); return lab, d
def t11():
    lab, d = wait_here("eleven"); before = d.sm.linked_hold("Deck", PORT) != "" and d.sm.linked_hold("Deck", GAME) != ""; b = json.loads((d.dir / "Games.json").read_text()); b["Settings"]["KeepInStep"] = False; (d.dir / "Games.json").write_text(json.dumps(b)); d.syncall(); return before and [lab.there(GAME), lab.there(PORT)] == ["E", "R"] and not d.waits(), lab.now()
check("11 keep in step is switched off", t11)
def t12():
    lab = Lab("twelve"); d, p = lab.deck, lab.pc; stop = p.sm.start_playing_marker(p.sm.game_dir(lab.nas, GAME), "PC"); mark = p.sm.game_dir(lab.nas, GAME) / p.sm.PLAYING_MARKER; os.utime(mark, (clock(),) * 2); c = d.conf(); asked = []; d.sm.prompt_choice = lambda title, text, labels: asked.append(title) or (1 if "Playing" in title else None); d.sm.close_progress = d.sm.open_progress = d.sm.show_status = lambda *a, **k: None; (d.dir / "Logs").mkdir(exist_ok=True)
    r = hush(d.sm.launch_owned, d.game(PORT, c), [sys.executable, "-c", "raise SystemExit(7)"], None, ns(force_nas=False), c["Settings"], d.plat, "Deck", d.dir / "Logs" / "x.log", c["Games"]); stop(); return r == 1 and asked == [f"Playing on PC - {PORT}"], (r, asked)
check("12 played on the other device in its other program", t12)
def t13():
    lab, d = wait_here("thirteen"); c = d.conf(); s = c["Settings"]; g = d.game(PORT, c); primary, local = d.sm.get_roots(s, d.plat); out = {}; before = {str(p): p.stat().st_mtime_ns for p in lab.nas.rglob("*") if p.is_file()}
    out["direct"] = hush(d.sm.backup_one_game, g, s, d.plat, primary, "Deck", False); out["kept here"] = read(d.sm.game_dir(local, PORT) / "Current").get("a.sav") == "R|a"; out["push"] = d.sm.push_to_nas(PORT, d.sm.game_dir(local, PORT), d.sm.game_dir(primary, PORT), "Deck"); out["sync"] = hush(d.sm.sync_game_folder, d.sm.game_dir(local, PORT), primary, "Deck")
    out["after"] = hush(d.sm.post_game_backup, g, s, d.plat, "Deck"); out["analyze"] = d.sm.analyze_for_pull(g, s, d.plat, "Deck", primary)[0]; out["pull"] = hush(d.sm.pull_now, g, c, d.plat); out["settle"] = hush(d.sm.settle_one, g, c, d.plat, lambda *a: "nas"); asked = []; d.sm.prompt_choice = lambda *a: asked.append(1); out["launch"] = hush(d.sm.pre_launch_check, g, s, d.plat, "Deck"), asked
    sys.path.insert(0, str(d.dir)); import sendwaiting; out["sender"] = sendwaiting.waiting(d.sm, s, d.plat, "Deck", primary); out["menu"] = sendwaiting.here_only(d.sm, c, d.plat); text = io.StringIO(); d.syncall(); d.command("sync"); after = {str(p): p.stat().st_mtime_ns for p in lab.nas.rglob("*") if p.is_file()}; out["notice"] = d.sm.held_notice("Deck", PORT)
    return (out["direct"] == "backed_up" and out["kept here"] and out["push"] == "linked" == out["analyze"] == out["sync"][0] == out["after"][1] and out["pull"].startswith("Nothing was changed") and out["settle"].startswith("Nothing was changed") and out["launch"] == (True, []) and not out["sender"] and not out["menu"] and "NEEDS YOU" in out["notice"]
            and before == after and d.both() == ["E", "R"] and list(d.waits()) == ["Alpha"]), (out, set(after) ^ set(before))
check("13 every way to and from the NAS", t13)
def t14():
    lab = Lab("fourteen"); d, p = lab.deck, lab.pc; lab.quiet_time(60); d.session("alphagame", "port", "new"); p.names.add("lichii"); hush(p.sm.pull_now, p.game(PORT), p.conf(), p.plat); during = p.both(); notes = p.notes(); p.names.clear(); lab.quiet_time(900); one = lab.same("new"); d.play("port", "later"); step(d); forget(d); send(d, PORT); p.looks(130); p.off = True; p.did.clear(); p.looks(7200, 60); away = list(p.did), p.both(), p.notes(); p.off = False; p.looks(1900, 20)
    return during == ["zero", "new"] and notes and one and away[1] == ["later", "later"] and not away[0] and away[2] and [lab.there(GAME), lab.there(PORT)] == ["later", "later"] and not p.notes(), (during, notes, one, away, lab.now())
check("14 an emulator is open while a save is fetched by hand", t14)
def t15():
    lab = Lab("fifteen"); d = lab.deck; d.names.add("ryujinx"); d.play("port", "new"); step(d); one = d.notes(); note = d.dir / "State" / one[0]; b = json.loads((d.dir / "Games.json").read_text()); b["Games"] = [g for g in b["Games"] if g["Name"] != PORT]; (d.dir / "Games.json").write_text(json.dumps(b)); d.names.clear(); d.looks(600); gone = d.notes(), d.both(); broken = d.dir / "State" / "Deck-linked-Other.todo"; broken.write_text("{not json"); d.looks(900); d.syncall()
    b["Settings"]["StepGroups"] = []; (d.dir / "Games.json").write_text(json.dumps(b)); note.write_text(json.dumps({"group": "Alpha", "entries": [GAME, PORT], "stepped": True})); d.looks(600); ok = one and gone == ([], ["new", "new"]) and not note.exists() and not any("could not" in w for w in d.told)
    lab = Lab("fifteenb"); d = lab.deck; d.play("port", "new"); real = d.instep.bring; d.instep.bring = lambda *a, **k: (_ for _ in ()).throw(OSError("one is a file and the other a folder"))
    try: d.backup(PORT); d.did.clear(); d.looks(9000, 60); many = d.did.count(("instep", "--finish"))
    finally: d.instep.bring = real
    return ok and 3 <= many <= 13 and not d.notes(), (one, gone, d.notes(), d.told, many)
check("15 notes of games that are gone", t15)
def t16():
    lab = Lab("sixteen"); d = lab.deck; d.play("port", "a"); d.backup(PORT); one = meta(lab, PORT).get("linked"), meta(lab, GAME).get("linked"); lab2 = Lab("sixteenb", deck_emu=False, link=False); lab2.deck.play("port", "a"); lab2.deck.backup(PORT); two = meta(lab2, PORT).get("linked"); d.names |= {"ryujinx", "alphagame"}; d.play("emu", "b"); d.backup(GAME); three = meta(lab, GAME).get("linked"), lab.there(GAME)
    d.play("port", "c"); c = d.conf(); _, local = d.sm.get_roots(c["Settings"], d.plat); hush(d.sm.backup_one_game, d.game(PORT, c), c["Settings"], d.plat, local, "Deck", False, True); four = d.sm.read_meta(d.sm.game_dir(local, PORT)).get("linked"); return one == (True, True) and two is None and three == (True, "b") and four is None, (one, two, three, four)
check("16 the word linked in the record", t16)
def t17():
    other = lambda d, lab: {"Name": "zEmu_Switch - Second", "Process": "secondemu", "SwitchSource" + d.key: fwd(lab.base / d.name / "emu2")}; out = []
    for how in ("watcher", "launch"):
        lab = Lab("seventeen" + how, extra=(other,)); d, p = lab.deck, lab.pc; two = lab.base / "PC" / "emu2" / TITLE; shutil.copytree(p.emu, two); p.w = None; p.looks(20)
        def play(text):
            CLOCK.offset += 60
            for n, t in state_of(text).items(): (two / n).write_text(t); os.utime(two / n, (clock(),) * 2)
        if how == "watcher": p.names.add("secondemu"); p.looks(20); play("new"); p.looks(20); p.names.clear(); p.looks(60)
        else: play("new"); c = p.conf(); (p.dir / "Logs").mkdir(exist_ok=True); p.sm.close_progress = p.sm.open_progress = p.sm.show_status = lambda *a, **k: None; hush(p.sm.after_launch, p.game(GAME, c), c["Games"], c["Settings"], p.plat, "PC", False, FD.now(), FD.now(), p.dir / "Logs" / "x.log")
        one = p.both(), read(two) == state_of("new"), [lab.there(GAME), lab.there(PORT)]; lab.quiet_time(900); d.session("alphagame", "port", "back"); lab.quiet_time(900); out.append((one == (["new"] * 2, True, ["new"] * 2) and lab.same("back") and read(two) == state_of("back"), how, one, lab.now(), read(two)))
    return all(o[0] for o in out), [o for o in out if not o[0]]
check("17 an emulator that the linked game does not name", t17)
finish()
