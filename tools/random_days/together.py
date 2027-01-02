"""
Two programs and two devices at the same moment (2026-12-23, TODO 275). The random days (many.py) do one thing after the other; here real processes of the
program run side by side on made-up saves: on each device a "menu" (Sync all, Sync, the check before a game) and a "watcher" (plays, then backs up; the sender),
all on one made-up NAS, without waiting for each other. Since 16.0 the menus also choose between two saves with a button (solving.py), while the other device plays and sends; an answer
that was refused must have changed nothing. Meanwhile and afterwards:
  - a save that was once whole in a backup folder (Current or Versions, here or on the NAS) is still somewhere at the end
  - no save, backup or version is a mix of two saves; the record on the NAS fits its files
  - when everything is quiet and the choices are made, all devices and the NAS have the same save
  - words: steps = every game is linked in two programs of a device (StepGroups), switch = in two emulators kept in step; both copies must be the same at the end;
    twins (with steps, since 16.0) = the second program's folder is an entry of its own, as an emulator and a recomp have: both entries on the NAS must follow;
    kill = the menus are ended by force again and again, in the middle of anything, and start again as the program does (finish_half_way first)
    python -B tools/random_days/together.py [seconds, default 25] [groups at the same time, default 2] [first number, default 1] [steps [twins] | switch] [kill] [-k: keep the folders of a group that went wrong]
Shown: the groups that went wrong, and one line with the total; every group is in last_run_together.txt beside this file (2027-01-02).
Nothing real is used: every device, save and NAS is a folder in the temporary directory.
"""
import argparse, contextlib, importlib.util, io, json, logging, os, random, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
GAMES, DEVICES = ("Alpha", "Bravo", "Charlie"), (("PC", "Windows"), ("Deck", "SteamDeck"))
fwd = lambda p: str(p).replace("\\", "/")
def entries(base): return GAMES + tuple(f"{n} port" for n in GAMES) if (Path(base) / "twins").exists() else GAMES      # every name that has a backup of its own

def load(folder):
    sys.path.insert(0, str(folder)); spec = importlib.util.spec_from_file_location("savemanager", Path(folder) / "savemanager.py")
    sm = importlib.util.module_from_spec(spec); sys.modules["savemanager"] = sm; spec.loader.exec_module(sm)
    assert str(sm.SCRIPT_DIR).lower() == str(Path(folder).resolve()).lower() and "gsm-together-" in str(folder)
    sm.setup_logging = lambda *a, **k: Path(folder) / "Logs" / "x.log"; sm.make_windows_shortcut = lambda *a: None; sm.ensure_helpers = lambda *a: None
    for lg in (sm.log, sm.flog, sm.plog): lg.handlers = [logging.NullHandler()]; lg.propagate = False
    return sm

def ident(folder):
    """The number of the save in this folder; None = none, "MIX" = files of more than one."""
    names, ids = set(), set()
    try:
        for p in Path(folder).rglob("*"):
            if p.is_file() and not p.name.endswith(".gsm-part") and p.name != "PINNED.txt":
                names.add(p.relative_to(folder).as_posix()); ids.add(p.read_text(errors="replace").split("|")[0])
    except OSError: return "?"
    return None if not names else ids.pop() if len(ids) == 1 and names == {"a.sav", "b.sav", "sub/c.sav"} else "MIX"

def quietly(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
ns = argparse.Namespace

class Device:
    def __init__(self, base, dev):
        self.base, self.dev, self.plat = Path(base), dev, dict(DEVICES)[dev]; self.sm = load(self.base / f"prog{dev}"); self.sm.prompt_choice = lambda *a: None; self.sm.ask = lambda *a: ""
        import pcwatch; pcwatch.proc_commands = lambda *a: [(1, ["/usr/bin/gamescope-wl", "--steam"])]; pcwatch.running_programs = lambda: (set(), {1}); self.pressed = {}      # no game is open, whatever runs on this PC
    conf = property(lambda self: self.sm.load_config())
    def game(self, n): return next(g for g in self.fresh()["Games"] if g["Name"] == n)
    def fresh(self):
        """Games.json as every command reads it: for a Switch game the newest emulator's copy is the save."""
        c = self.conf; c["Games"] = [self.sm.newest_switch_copy(g, self.plat) for g in c["Games"]]; return c
    def syncall(self): return quietly(self.sm.cmd_syncall, ns(yes=True, only="", skip="", preview=False), self.fresh(), self.plat)
    def sync(self): return quietly(self.sm.cmd_sync, ns(), self.fresh(), self.plat)
    def launch(self, n):
        s = self.conf["Settings"]; quietly(self.sm.check_linked_first, self.sm.linked_entries(self.game(n), s, self.plat), n, self.base / "nas", s, self.plat, self.dev)
        return quietly(self.sm.pre_launch_check, self.game(n), s, self.plat, self.dev)
    def press(self, r):
        """Two saves are shown; a moment later a side is chosen, whatever happened meanwhile. Not while a game writes its save (play has the same turn)."""
        import solving; waits = [f"choice {n}" for n in self.sm.waiting_conflicts(self.dev)] + [f"linked {n}" for n in self.sm.step_waiting(self.dev)]
        if not waits: return self.syncall()
        key = r.choice(waits); found = quietly(solving.look, self.sm, self.fresh(), self.plat, key); time.sleep(r.random() * .8)
        if found["state"] != "choose": return None
        said = quietly(solving.choose, self.sm, self.fresh(), self.plat, key, r.choice(found["sides"])["id"], found["token"]); self.pressed[said["result"]] = self.pressed.get(said["result"], 0) + 1
        assert "error" not in said["text"], (key, said)
    def step(self): return quietly(self.sm.step_now, self.conf["Settings"], self.plat, "together")
    def after(self, n): self.step(); r = quietly(self.sm.post_game_backup, self.game(n), self.conf["Settings"], self.plat, self.dev); quietly(self.sm.linked_after_game, self.game(n), self.fresh(), self.plat, self.dev); return r
    def play(self, n, number):
        """The game writes its save while no fetch is putting one in place (a game that saves during a fetch is another question)."""
        with self.sm.save_turn("backup", 60), self.sm.save_turn("instep", 60):
            folder = self.base / f"save{self.dev}" / n
            if (self.base / "two").exists() and int(re.sub("[^0-9]", "", number)) % 2: folder = self.base / f"save{self.dev}" / (n + " second")
            for f in ("a.sav", "b.sav", "sub/c.sav"): p = folder / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{number}|{f}" + "x" * (len(number) * 7 % 40))
    def sender(self):
        import sendwaiting, otherdevices; settings, nas = self.conf["Settings"], self.base / "nas"      # 16.0: the bell of the other device, read while its two programs write it
        for text in otherdevices.bells(self.sm, settings, self.plat, nas, otherdevices.bell_names(self.sm, settings, self.plat, nas)).values(): assert json.loads(text)["device"] != self.dev, text
        found = sendwaiting.look(self.sm, self.conf, self.plat, lambda s: None)
        return quietly(sendwaiting.send, self.sm, self.conf, self.plat, found, lambda *a: None) if found else None

def worker(base, dev, role, seconds, seed):
    d, r, until, k = Device(base, dev), random.Random(f"{seed}{dev}{role}"), time.time() + float(seconds), 0; quietly(d.sm.finish_half_way, d.fresh(), d.plat)
    while time.time() < until:
        n = r.choice(GAMES); which = r.choice([e for e in entries(base) if e.split()[0] == n]); k += 1
        try:
            if role == "menu" and r.random() < .35: d.press(r)
            elif role == "menu": r.choice((d.syncall, d.syncall, d.sync, lambda: d.launch(which), lambda: d.after(which), *([d.step] if (d.base / "two").exists() else [])))()
            elif r.random() < .8: d.play(n, f"{dev}{k}"); d.after(which)
            else: d.sender()
        except Exception as error:
            import traceback; print(f"CRASH {dev} {role}: {traceback.format_exc()[-700:]}"); return 1
        time.sleep(r.random() * .3)
    print(f"{dev} {role}: {k}" + (f" pressed {d.pressed}" if d.pressed else "")); return 0

def group(seed, seconds):
    base = Path(tempfile.mkdtemp(prefix="gsm-together-")).resolve(); repo = Path(__file__).resolve().parents[2]; (base / "nas" / "_GameSaveManager" / "settings").mkdir(parents=True); wrong, seen = [], {}
    os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep; os.environ["GSM_NEW_GAMES"] = "0"
    for dev, plat in DEVICES:
        prog = base / f"prog{dev}"; prog.mkdir(); (base / f"local{dev}").mkdir(); [shutil.copy2(f, prog) for f in [*repo.glob("*.py"), repo / "CHANGES.txt"]]; key = "Source" + ("" if plat == "Windows" else plat)
        (prog / "Games.json").write_text(json.dumps({"Settings": {"SharedConfig": False, "DeviceName": dev, "KeepInStep": False, "VersionCount": 5000, "ConflictPolicy": "Ask", "BackupRoots": {plat: fwd(base / "nas")}, "FallbackRoots": {plat: fwd(base / f"local{dev}")}},
                                                     "Games": [{"Name": n, key: fwd(base / f"save{dev}" / n)} for n in GAMES]}))
        book = json.loads((prog / "Games.json").read_text()); path = "Path" + ("" if plat == "Windows" else plat); other = lambda n: fwd(base / f"save{dev}" / (n + " second"))
        if "steps" in sys.argv:
            book["Settings"].update(KeepInStep=True, StepGroups=[{"Name": n, "Copies": [{"Name": "First", path: fwd(base / f"save{dev}" / n)}, {"Name": "Second", path: other(n)}]} for n in GAMES]); (base / f"save{dev}").mkdir()
        if "twins" in sys.argv: book["Games"] += [{"Name": f"{n} port", **{"Source" + ("" if q == "Windows" else q): fwd(base / f"save{o}" / (n + " second")) for o, q in DEVICES}} for n in GAMES]; (base / "twins").write_text("")
        if "switch" in sys.argv:
            for k, g in enumerate(book["Games"]): g.update(SwitchTitleID=f"01000000000{k}A000", SwitchCopies=[{"path": other(g["Name"]), "emulator": "Second"}])
        if "steps" in sys.argv or "switch" in sys.argv: (base / "two").write_text("")
        if "kill" in sys.argv: (base / "kill").write_text("")
        (prog / "Games.json").write_text(json.dumps(book))
    def kept():
        """{(game, save number)} of every whole copy in a backup folder now."""
        found = set()
        for root in ("nas", "localPC", "localDeck"):
            for n in entries(base):
                g = base / root / n
                try: folders = [g / "Current"] + ([v for v in (g / "Versions").iterdir() if v.is_dir() and not v.name.endswith(".partial")] if (g / "Versions").is_dir() else [])
                except OSError: continue
                for f in folders:
                    i = seen.get(f) if f.name != "Current" else None
                    i = i or ident(f)
                    if i not in (None, "?", "MIX"): found.add((n, i)); seen.update({f: i} if f.name != "Current" else {})
        for dev, _ in DEVICES:
            for n in GAMES:
                there = base / f"prog{dev}" / "Backups" / "Keep in step" / n
                for f in there.iterdir() if there.is_dir() else []:
                    i = ident(f)
                    if i not in (None, "?", "MIX"): found |= {(e, i) for e in entries(base) if e.split()[0] == n}
        return found
    jobs = [subprocess.Popen([sys.executable, "-B", __file__, "worker", str(base), dev, role, str(seconds), str(seed)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for dev, _ in DEVICES for role in ("menu", "watcher")]
    ever, killed, r, stop = set(), 0, random.Random(seed), time.time() + seconds
    start = lambda k, left: subprocess.Popen([sys.executable, "-B", __file__, "worker", str(base), DEVICES[k // 2][0], "menu", str(left), f"{seed}-{killed}"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    while any(j.poll() is None for j in jobs):
        ever |= kept(); time.sleep(.1)
        if "kill" in sys.argv and r.random() < .12 and stop - time.time() > 3:       # never the watchers: they write the saves as a game does
            k = r.choice((0, 2))
            if jobs[k].poll() is None: jobs[k].kill(); jobs[k].wait(); jobs[k].stdout.close(); killed += 1; jobs[k] = start(k, stop - time.time())
    said = [j.communicate()[0].strip() for j in jobs]; wrong += [s[:900] for j, s in zip(jobs, said) if j.returncode]
    seen.clear(); now = kept(); lost = ever - now
    if lost: wrong.append(f"LOST: {sorted(lost)}")
    r = subprocess.run([sys.executable, "-B", __file__, "end", str(base)], capture_output=True, text=True); wrong += [l for l in (r.stdout + r.stderr).splitlines() if l.strip()] if r.returncode else []
    after = kept()
    if ever - after: wrong.append(f"LOST AT THE END: {sorted(ever - after)}")
    print(f"group {seed}: {', '.join(said)[:400]}; {len(ever)} saves seen in backups, {killed} times ended by force; {'fine' if not wrong else 'WRONG'}" + "".join(f"\n   {x}" for x in wrong), flush=True)
    if wrong and "-k" in sys.argv: print("   kept:", base)
    else: shutil.rmtree(base, ignore_errors=True)
    return not wrong

def end(base):
    """Everything is quiet: each device in turn, the other one's save is taken when it asks; then all must be the same."""
    base, bad = Path(base), []; sub = [sys.executable, "-B", __file__, "calm", str(base)]
    for _ in range(3):
        for dev, _ in DEVICES:
            time.sleep(1.1); r = subprocess.run([*sub, dev], capture_output=True, text=True)
            if r.returncode: bad.append(f"CRASH at the end {dev}: {(r.stdout + r.stderr)[-600:]}")
    sm = load(base / "progPC")
    for n in GAMES:
        g = base / "nas" / n; four = [ident(base / f"save{d}" / n) for d, _ in DEVICES] + [ident(g / "Current")]
        if (base / "twins").exists(): four.append(ident(base / "nas" / f"{n} port" / "Current"))
        if (base / "two").exists(): four += [ident(base / f"save{d}" / (n + " second")) for d, _ in DEVICES]
        if len(set(four)) != 1 or "MIX" in four: bad.append(f"{n}: NO AGREEMENT {four} {[json.loads((base / f'prog{d}' / 'State' / f'{d}-conflicts.json').read_text()).get(n) if (base / f'prog{d}' / 'State' / f'{d}-conflicts.json').exists() else None for d, _ in DEVICES]}")
        if (g / "Current").is_dir() and sm.folder_digest(sm.list_files(g / "Current", [], [])) != sm.read_meta(g).get("digest"): bad.append(f"{n}: the record on the NAS does not fit")
        if (g / ".push-in-progress.json").exists(): bad.append(f"{n}: an upload marker is left on the NAS")
        for root in ("nas", "localPC", "localDeck"):
            for v in (base / root / n / "Versions").iterdir() if (base / root / n / "Versions").is_dir() else []:
                if ident(v) == "MIX" and not v.name.endswith("__NotWhole"): bad.append(f"{n}: a mixed version {root}/{v.name}: {[p.read_text()[:12] for p in v.rglob('*') if p.is_file()]}")
    for dev, _ in DEVICES:                                  # 16.0: each device rang, and nothing of it is left half written
        there = sorted(p.name for p in (base / "nas" / "_GameSaveManager" / "settings" / dev).glob("*"))
        if "last-upload.json" not in there or any(n.startswith("last-upload.json.") for n in there) and not (base / "kill").exists(): bad.append(f"the bell of {dev}: {there}")
    print("\n".join(bad)); return bool(bad)

def calm(base, dev):
    d = Device(base, dev); quietly(d.sm.finish_half_way, d.fresh(), d.plat); d.step(); import instep
    for n in list(instep.waiting(d.sm, dev)): quietly(instep.choose, d.sm, d.conf["Settings"], d.plat, n, "First")
    d.syncall()
    for _ in range(2 if (d.base / "twins").exists() else 0): d.syncall(); [quietly(d.sm.settle_one, d.game(n), d.conf, d.plat, lambda *a: "nas") for n in list(d.sm.waiting_conflicts(dev))]
    for n in list(d.sm.waiting_conflicts(dev)): quietly(d.sm.settle_one, d.game(n), d.conf, d.plat, lambda *a: "nas")
    d.syncall(); return 0

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["worker"]: sys.exit(worker(*a[1:]))
    if a[:1] == ["end"]: sys.exit(end(a[1]))
    if a[:1] == ["calm"]: sys.exit(calm(a[1], a[2]))
    if a[:1] == ["group"]: sys.exit(not group(int(a[1]), float(a[2])))
    numbers = [x for x in a if x.isdigit()] + ["25", "2", "1"][len([x for x in a if x.isdigit()]):]; seconds, many, start = map(int, numbers)
    runs = [subprocess.Popen([sys.executable, "-B", __file__, "group", str(start + i), str(seconds), *[x for x in a if x in ("-k", "steps", "switch", "kill", "twins")]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"}) for i in range(many)]
    from concurrent.futures import ThreadPoolExecutor
    said = list(ThreadPoolExecutor(many).map(lambda p: p.communicate()[0], runs))     # all at once: a full pipe would hold a group up
    log = Path(__file__).with_name("last_run_together.txt"); log.write_text("\n".join(said), encoding="utf-8"); bad = [s for s, p in zip(said, runs) if p.returncode]
    for s in bad: print(s.strip()[:1500])
    print(f"{many - len(bad)} of {many} groups fine; full text: {log}"); sys.exit(1 if bad else 0)
