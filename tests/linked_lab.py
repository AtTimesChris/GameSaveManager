"""What test_16_linked.py and test_16_linked_more.py share: two made-up devices (a PC and a Deck) with one NAS, a linked game (an emulator and a recomp, each with an entry of its own), the
watcher of each device, and a clock that both share. The watchers start the real functions of the program. Nothing real is touched."""
import argparse, contextlib, datetime as dtm, io, json, logging, os, shutil, sys, time, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = Path(sys.argv[1]), sys.argv[2]
fresh(work); w = Path(work).resolve(); res = []
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:900]}")
def check(name, test):
    if os.environ.get("GSM_ONLY") and name.split()[0] not in os.environ["GSM_ONLY"].split(","): return      # for work on one of them
    try: report(name, *test())
    except Exception as error:
        import traceback; report(name, False, f"{type(error).__name__}: {error} {traceback.format_exc()[-500:]}")
fwd = lambda p: str(p).replace("\\", "/"); ns = argparse.Namespace
class Off(BaseException): "The power is gone."
CLOCK = types.SimpleNamespace(base=time.time() - 400000, offset=0.0); clock = lambda: CLOCK.base + CLOCK.offset
class FD(dtm.datetime):
    @classmethod
    def now(cls, tz=None): return cls.fromtimestamp(clock(), tz)
shim = types.ModuleType("shim")
for k in dir(time): setattr(shim, k, getattr(time, k))
shim.time = shim.monotonic = clock; shim.sleep = lambda s: setattr(CLOCK, "offset", CLOCK.offset + s); shim.strftime = lambda f, t=None: time.strftime(f, t if t is not None else time.localtime(clock()))
TITLE, GAME, PORT = "0100000000ABC000", "Switch - Alpha", "Alpha Recomp"
GAMING = [(5, ["/usr/bin/gamescope-wl", "--steam"])]
def hush(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
def read(folder): return {p.relative_to(folder).as_posix(): p.read_text() for p in sorted(Path(folder).rglob("*")) if p.is_file() and not p.name.endswith(".gsm-part") and p.name != "PINNED.txt"} if Path(folder).is_dir() else {}
def state_of(text): return {"a.sav": f"{text}|a", "sub/b.sav": f"{text}|b"} if text else {}

class Device:
    """One device: its program folder, its two save folders, its watcher."""
    def __init__(self, lab, name, plat):
        self.lab, self.name, self.plat, self.key = lab, name, plat, "" if plat == "Windows" else plat; self.dir = lab.base / f"prog{name}"; shutil.copytree(progdir, self.dir); (lab.base / f"local{name}").mkdir()
        self.emu, self.port = lab.base / name / "emu" / TITLE, lab.base / name / "port" / "save"; self.emu.parent.mkdir(parents=True); self.names, self.lines, self.w, self.told, self.did, self.off = set(), list(GAMING), None, [], [], False
        (self.dir / "Games.json").write_text(json.dumps(lab.book(self))); (self.dir / "SwitchTitles.json").write_text(json.dumps({TITLE: {"Name": "Alpha"}}))
        sm = self.sm = load(self.dir, f"{lab.tag}{name}"); quiet(sm); sm.make_windows_shortcut = sm.ensure_helpers = sm.notify = lambda *a, **k: None; sm.time, sm.datetime = shim, FD; sm.push_logs = lambda *a: 0
        sm.setup_logging = lambda *a, **k: self.dir / "Logs" / "x.log"; sm.run_with_timeout = lambda f, s: (True, f()); sm.warn_low_space = sm.backup_settings_to_nas = sm.write_rules_to_nas = lambda *a, **k: None; sm.rules_differences = lambda *a: []
        sm.nas_state = lambda settings, platform, *a, **k: ("fast", sm.get_roots(settings, platform)[0], "ok") if sm.reachable(sm.get_roots(settings, platform)[0]) else ("down", None, "gone"); sm.launched_by_steam = lambda: False
        sm.age_there = lambda p: clock() - Path(p).stat().st_mtime; mark = sm.mark_busy
        def busy(f, d): m = mark(f, d); os.utime(m, (clock(),) * 2); return m
        sm.mark_busy = busy; real = sm.reachable; sm.reachable = lambda p, *a: not (self.off and str(lab.nas) in str(p)) and real(p, *a); sm.prompt_choice = lambda *a: None; sm.ask = lambda *a: ""
        sm.process_running_any = lambda names: bool({str(n).lower().removesuffix(".exe") for n in names} & self.names)
        self.instep.datetime = FD; import sendwaiting; sendwaiting.time = shim
    @property
    def instep(self): sys.path.insert(0, str(self.dir)) if str(self.dir) not in sys.path else None; import instep; return instep
    def conf(self): return self.sm.expand_games(self.sm.load_config(), self.plat)
    def game(self, name, conf=None): conf = conf or self.conf(); return next(g for g in conf["Games"] if g["Name"] == name)
    def play(self, where, text, files=None):
        """The program saves: every file of the save is written anew."""
        CLOCK.offset += 60; folder = {"emu": self.emu, "port": self.port}[where]; shutil.rmtree(folder, ignore_errors=True)
        for n, t in (files or state_of(text)).items(): p = folder / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t); os.utime(p, (clock(),) * 2)
    def command(self, *words):
        """What the watcher starts as a program of its own."""
        self.did.append(words); sm, c = self.sm, self.conf()
        if words[0] == "instep": return self.asks_here(lambda: hush(sm.run_module, "instep", c, self.plat, ns(preview=False, yes=True, finish="--finish" in words, only_the_save="--only-the-save" in words)))
        if words[0] == "backup": return hush(sm.cmd_backup, ns(game=words[-1], skip=[], platform=None, force_nas=False, dry_run=False, only_the_save="--only-the-save" in words), c, self.plat)
        if words[0] == "sync": return hush(sm.cmd_sync, ns(quick="--quick" in words, alone=True), c, self.plat)
        return 0
    def asks_here(self, f):
        """solving.something_runs asks for the programs itself: the made-up ones of this device."""
        import pcwatch; real = pcwatch.running_programs, pcwatch.proc_commands
        pcwatch.running_programs, pcwatch.proc_commands = lambda: (set(self.names), {1}), lambda: list(self.lines) + [(900 + n, [f"/usr/bin/{one}"]) for n, one in enumerate(sorted(self.names))]
        try: return f()
        finally: pcwatch.running_programs, pcwatch.proc_commands = real
    def syncall(self, yes=True): CLOCK.offset += 5; r = hush(self.sm.cmd_syncall, ns(yes=yes, only="", skip="", preview=False), self.conf(), self.plat); self.sm.TURNS.clear(); return r
    def backup(self, name=PORT): CLOCK.offset += 5; return self.command("backup", name)
    @property
    def watcher(self):
        if self.w is None:
            import pcwatch
            self.w = pcwatch.Watcher(self.sm, self.plat, running=lambda: (set(self.names), {1}), clock=clock, command=self.command, notice=lambda a, b: self.told.append(b), helper=lambda *a: False, files=lambda: [], commands=lambda: list(self.lines)); self.w.check_some = lambda *a: None; self.w.next_tell = 1e12
        return self.w
    def looks(self, seconds, step=10):
        for _ in range(int(seconds // step)):
            CLOCK.offset += step; hush(self.watcher.look)
            for t in (getattr(self.w, "asking", None), getattr(self.w, "listening", None)): t.join() if t else None
    def session(self, program, where, text, before=30, after=60, **k):
        """The program is opened, saves, and is closed; the watcher sees it all."""
        self.names.add(program); self.looks(before); self.play(where, text, **k); self.looks(20); self.names.discard(program); self.looks(after)
    def waits(self): return {**self.sm.waiting_conflicts(self.name), **self.sm.step_waiting(self.name)}
    def both(self): return [read(self.emu).get("a.sav", "-").split("|")[0], read(self.port).get("a.sav", "-").split("|")[0]]
    def notes(self): return sorted(p.name for p in (self.dir / "State").glob("*.todo"))

class Lab:
    """emu / port: which programs the Deck has. link: is the game linked on the Deck?"""
    def __init__(self, tag, deck_emu=True, link=True, extra=(), settings=None, start=True, port_places=True):
        self.tag, self.base = tag, w / tag; self.nas = self.base / "nas"; self.deck_emu, self.link, self.extra, self.settings, self.port_places = deck_emu, link, extra, settings or {}, port_places
        for q in ("PC", "Deck"): (self.nas / "_GameSaveManager" / "settings" / q).mkdir(parents=True)
        self.pc, self.deck = Device(self, "PC", "Windows"), Device(self, "Deck", "SteamDeck")
        if start:
            for d in (self.pc, self.deck):
                for folder in [d.port] + [d.emu] * (d is self.pc or deck_emu):
                    for n, t in state_of("zero").items(): p = folder / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t); os.utime(p, (clock() - 5000,) * 2)
            for d in (self.pc, self.deck, self.pc, self.deck): hush(d.sm.step_now, d.conf()["Settings"], d.plat, "start"); [d.backup(n) for n in (GAME, PORT) if n == PORT or d is self.pc or deck_emu]; CLOCK.offset += 60
    def book(self, d):
        s = {"Settings": {"SharedConfig": False, "DeviceName": d.name, "WaitAfterGameExitSeconds": 0, "BackupRoots": {d.plat: fwd(self.nas)}, "FallbackRoots": {d.plat: fwd(self.base / f"local{d.name}")}, **self.settings},
             "Games": [{"Name": f"zEmu_Switch - {'Lichii' if d.name == 'PC' else 'Ryujinx'}", "Process": "lichii" if d.name == "PC" else "ryujinx", "SwitchSource" + d.key: fwd(d.emu.parent)},
                       {"Name": PORT, "Process": "alphagame", **{"Source" + k: fwd(self.base / q / "port" / "save") for q, k in (("PC", ""), ("Deck", "SteamDeck")) if self.port_places or q == d.name}}, *[x(d, self) if callable(x) else x for x in self.extra]]}
        if d.name == "PC" or self.link:      # the emulators as in a real Games.json: Ryujinx is not named
            s["Settings"]["StepGroups"] = [{"Name": "Alpha", "SwitchTitle": TITLE, "Copies": [{"Name": "Emulator", "Path" + d.key: fwd(d.emu), "Process": ["lichii", "eden", "citron"]}, {"Name": "Recomp", "Path" + d.key: fwd(d.port), "Process": ["AlphaLauncher"]}]}]
        return s
    def there(self, name): g = self.pc.sm.game_dir(self.nas, name); return read(g / "Current").get("a.sav", "-").split("|")[0]
    def whole(self, name, marker=True): g = self.pc.sm.game_dir(self.nas, name); return self.pc.sm.folder_digest(self.pc.sm.list_files(g / "Current", [], [])) == self.pc.sm.read_meta(g).get("digest") and not (marker and (g / self.pc.sm.PUSH_MARKER).exists())
    def now(self): return {"PC": self.pc.both(), "Deck": self.deck.both(), "nas": [self.there(GAME), self.there(PORT)], "waits": [self.pc.waits(), self.deck.waits()], "notes": self.pc.notes() + self.deck.notes()}
    def same(self, text, marker=True):
        """Everything is this save: the folders, both entries on the NAS with a record that fits; nothing waits and no note is left. marker=False: the marker of an upload may be there still."""
        n = self.now(); folders = n["PC"] + (n["Deck"] if self.deck_emu else n["Deck"][1:]); return set(folders + n["nas"]) == {text} and self.whole(GAME, marker) and self.whole(PORT, marker) and n["waits"] == [{}, {}] and not n["notes"]
    def kept(self, text):
        """Is this save still somewhere in a backup, a version or a safety copy?"""
        return any(f"{text}|a" in p.read_text() for p in self.base.rglob("a.sav"))
    def quiet_time(self, seconds=600, step=10):
        for _ in range(int(seconds // (2 * step))): self.pc.looks(step, step); self.deck.looks(step, step)
def finish(): print("\n".join(res))
