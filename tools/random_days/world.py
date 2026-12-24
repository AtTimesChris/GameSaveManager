"""Made-up devices, one made-up NAS, a clock of its own, and rules that every step must keep (used by fuzz.py)."""
import argparse, builtins, contextlib, datetime as dtm, importlib, importlib.util, io, json, logging, os, random, re, shutil, sys, time, types
from pathlib import Path
S = Path(os.environ["RANDOM_DAYS"])                         # made by many.py: a folder for each version of the program
os.environ["GSM_GAME_LISTS"] = os.environ["GSM_SWITCH_GAMES"] = os.pathsep; os.environ["GSM_NEW_GAMES"] = "0"

class PowerCut(BaseException): pass
class Clock:
    base, offset = time.time(), 0.0
    def now(self): return self.base + self.offset
CLOCK = Clock()
class FD(dtm.datetime):
    @classmethod
    def now(cls, tz=None): return cls.fromtimestamp(CLOCK.now(), tz)
shim = types.ModuleType("timeshim")
for k in dir(time): setattr(shim, k, getattr(time, k))
shim.time = CLOCK.now
shim.sleep = lambda s: setattr(CLOCK, "offset", CLOCK.offset + s)
shim.monotonic = CLOCK.now
shim.strftime = lambda f, t=None: time.strftime(f, t if t is not None else time.localtime(CLOCK.now()))

# ---- a power cut at change number k: from then on nothing is written any more
CUT = {"left": None, "dead": False, "count": 0, "where": ""}
real = {"copy2": shutil.copy2, "replace": os.replace, "unlink": Path.unlink, "mkdir": Path.mkdir, "rmtree": shutil.rmtree, "copytree": shutil.copytree,
        "write_text": Path.write_text, "open": builtins.open, "rmdir": Path.rmdir, "osunlink": os.unlink}
def tick(what):
    CUT["count"] += 1
    if CUT["dead"]: raise PowerCut(what)
    if CUT["left"] is not None:
        CUT["left"] -= 1
        if CUT["left"] < 0: CUT["dead"] = True; CUT["where"] = what; raise PowerCut(what)
def copy2(src, dst, *a, **k):
    try: tick(f"copy2 {dst}")
    except PowerCut:
        if CUT["left"] is not None and CUT["left"] == -1:
            CUT["left"] = -2
            try:
                data = Path(src).read_bytes()
                with real["open"](dst if not Path(dst).is_dir() else Path(dst) / Path(src).name, "wb") as f: f.write(data[:max(1, len(data) // 2)])
            except OSError: pass
        raise
    return real["copy2"](src, dst, *a, **k)
def g(name, label=None):
    f = real[name]
    def w(*a, **k): tick(f"{name} {a[0] if a else ''}"); return f(*a, **k)
    return w
def copytree(src, dst, *a, **k):
    if a: return real["copytree"](src, dst, *a, **k)
    k.setdefault("copy_function", copy2); tick(f"copytree {dst}"); return real["copytree"](src, dst, **k)
shutil.copy2 = copy2; os.replace = g("replace"); Path.unlink = g("unlink"); shutil.copytree = copytree; Path.write_text = g("write_text"); Path.rmdir = g("rmdir")
real_rmtree = shutil.rmtree
def rmtree(p, *a, **k):
    tick(f"rmtree {p}"); return real["rmtree"](p, *a, **k)
shutil.rmtree = rmtree
def guarded_open(path, mode="r", *a, **k):
    if any(c in mode for c in "wax+"): tick(f"open {path} {mode}")
    return real["open"](path, mode, *a, **k)
os.fsync = lambda fd: None

# ---- the NAS goes away after k questions to it (15.9.5): from then on every look at it is an error, and exists() / is_dir() / rglob() hide
# that error, as Python 3.14 does ("no", "nothing there"). It is back for the next operation.
DROP = {"root": None, "left": None, "gone": False, "where": "", "kind": 0}
def under(p):
    return DROP["root"] is not None and isinstance(p, (str, os.PathLike)) and os.path.normcase(os.path.abspath(os.fspath(p))).startswith(DROP["root"])
def ask_nas(what, p):
    if DROP["left"] is None or not under(p): return
    if not DROP["gone"]:
        DROP["left"] -= 1
        if DROP["left"] < 0: DROP["gone"] = True; DROP["where"] = f"{what} {p}"
    if DROP["gone"]:                                        # Windows has several words for it; two of them look like "not found"
        raise OSError(2, "The network path was not found", str(p), 53) if DROP["kind"] else OSError(22, "The specified network name is no longer available", str(p), 64)
def dropping():
    """Puts the questions in front of every way to a file; only for a run with the word drops."""
    def one(owner, name, both=False):
        f = getattr(owner, name)
        def w(p=".", *a, **k):
            ask_nas(name, p)
            if both and a: ask_nas(name, a[0])
            return f(p, *a, **k)
        setattr(owner, name, w)
    for name in ("stat", "lstat", "scandir", "listdir", "mkdir", "unlink", "remove", "rmdir", "utime", "chmod"): one(os, name)
    for name in ("rename", "replace"): one(os, name, True)
    one(io, "open"); builtins.open = io.open; real["open"] = io.open; real["replace"] = os.replace
    def no(test):
        def w(self, *a, **k):
            try: return test(os.stat(self).st_mode)
            except (OSError, ValueError): return False
        return w
    import stat
    Path.exists = no(lambda m: True); Path.is_dir = no(stat.S_ISDIR); Path.is_file = no(stat.S_ISREG)
    os.path.exists = os.path.lexists = no(lambda m: True); os.path.isdir = no(stat.S_ISDIR); os.path.isfile = no(stat.S_ISREG)
    def deep(folder):
        try:
            with os.scandir(folder) as it: here = [(e.path, e.is_dir(follow_symlinks=False)) for e in it]
        except OSError: return
        for p, d in here:
            yield Path(p)
            if d: yield from deep(p)
    import fnmatch
    Path.rglob = lambda self, pattern: (p for p in deep(self) if fnmatch.fnmatch(p.name, pattern))
    def glob(self, pattern):
        try: names = os.listdir(self)
        except OSError: names = []
        return (self / n for n in names if fnmatch.fnmatch(n, pattern))
    Path.glob = glob

def load(progdir, tag):
    spec = importlib.util.spec_from_file_location(f"sm_{tag}", Path(progdir) / "savemanager.py")
    sm = importlib.util.module_from_spec(spec); sys.modules[spec.name] = sm; spec.loader.exec_module(sm)
    assert str(sm.SCRIPT_DIR).lower().startswith(str(S).lower())
    sm.setup_logging("Test", "T")
    for lg in (sm.log, sm.flog): lg.handlers = []; lg.addHandler(logging.NullHandler()); lg.propagate = False
    sm.setup_logging = lambda *a, **k: Path(progdir) / "Logs" / "x.log"
    sm.make_windows_shortcut = lambda *a: None
    sm.ensure_helpers = lambda *a: None
    sm.time = shim; sm.datetime = FD; sm.open = guarded_open
    sm.run_with_timeout = lambda f, s: (True, f())
    rb = sm.mark_busy
    def mark_busy(f, d):
        m = rb(f, d); os.utime(m, (CLOCK.now(),) * 2); return m
    sm.mark_busy = mark_busy
    sm.age_there = lambda p: CLOCK.now() - Path(p).stat().st_mtime      # 15.9.27: the files are dated by this made-up clock, not by the NAS
    sm.nas_state = lambda settings, platform, *a, **k: ("fast", sm.get_roots(settings, platform)[0], "ok") if sm.reachable(sm.get_roots(settings, platform)[0]) else ("down", None, "gone")
    sm.warn_low_space = sm.backup_settings_to_nas = sm.write_rules_to_nas = lambda *a, **k: None
    sm.rules_differences = lambda *a: []
    sm.nas_writable = lambda p: True
    sm.launched_by_steam = lambda: False
    return sm

class Dev:
    def __init__(self, root, name, plat, ver, tag):
        self.name, self.plat, self.ver = name, plat, ver
        self.dir = root / f"prog-{name}"
        shutil.copytree(S / ver, self.dir, ignore=shutil.ignore_patterns("tests", "tools", "AutoTester"))
        (self.dir / "Games.json").write_text(json.dumps({"Settings": {}, "Games": []}))
        self.kinds = {ver: Kind(self, ver, f"{tag}{name}")}
        self.use(ver)
    def use(self, ver):
        self.ver, self.old, self.kind = ver, ver != "new", self.kinds[ver]
        self.sm = self.kind.sm
    def can_become(self, ver, tag):                         # the word upgrade: the newer program in the same folder, with the State and backups that are there
        self.kinds[ver] = Kind(self, ver, f"{tag}{self.name}to{ver}")

NAMES = {f.stem for v in S.iterdir() if v.is_dir() for f in v.glob("*.py")} - {"savemanager"}
SHIMS = {}                                                  # module name -> {attribute: what takes its place}; filled by fuzz.py
class Kind:
    """One version of the program on one device, with its own helper modules: an old savemanager.py never runs with a new instep.py."""
    now = None
    def __init__(self, dev, ver, tag):
        self.folder, self.modules = S / ver, {}
        for f in self.folder.glob("*.py"): shutil.copy2(f, dev.dir / f.name)
        self.turn(); self.sm = load(dev.dir, tag)
    def turn(self):
        if Kind.now is self: return
        if Kind.now:
            Kind.now.modules = {n: sys.modules.pop(n) for n in NAMES if n in sys.modules}; sys.path.remove(str(Kind.now.folder))
        Kind.now = self; sys.path.insert(0, str(self.folder)); sys.modules.update(self.modules)
    def mod(self, name):
        """A helper module of this version, or None when that version has none."""
        self.turn()
        if name not in sys.modules and not (self.folder / f"{name}.py").exists(): return None
        m = importlib.import_module(name)
        for k, v in SHIMS.get(name, {}).items(): setattr(m, k, v)
        return m

KEY = {"Windows": "Source", "SteamDeck": "SourceSteamDeck", "Linux": "SourceLinux"}
fwd = lambda p: str(p).replace("\\", "/")
def files_of(i, place=""):
    r = random.Random(f"{i}{place}")
    names = ["a.sav"] + (["b.sav"] if r.random() < .6 else []) + (["sub/c.sav"] if r.random() < .4 else [])
    files = {n: f"<{i}>{n}|" + "x" * r.choice((3, 3, 40)) for n in names}
    if SHRINKS["on"] and big(i): files["a.sav"] += "x" * 90000
    if not SHAPES["on"]: return files
    form = r.choice(("as always", "folder", "capitals", "folder in capitals"))      # 2026-12-23: a game update that lays its save out in another way
    new = {"as always": {}, "folder": {"a.sav": "a.sav/in.bin", "sub/c.sav": "sub"}, "capitals": {"a.sav": "A.sav", "b.sav": "B.SAV"}, "folder in capitals": {"a.sav": "a.sav/Deep/in.bin", "sub/c.sav": "Sub/c.sav"}}[form]
    return {new.get(n, n): t for n, t in files.items()}
SHAPES = {"on": False}
SHRINKS = {"on": False}
big = lambda i: random.Random(f"{i} big").random() < .75    # shrinks: the other ones are what is left after a game started anew
low = lambda files: {n.lower(): t for n, t in files.items()}        # Windows keeps the capitals that a folder had
def rd(p): 
    p = Path(p)
    return {q.relative_to(p).as_posix(): q.read_text(errors="replace") for q in p.rglob("*") if q.is_file() and not q.name.endswith(".gsm-part") and q.name != "PINNED.txt"} if p.exists() else {}
MIXED = {}
def ident(files):
    """The number of the save these files are, None = no files, or a MIX name."""
    if not files: return None
    ids = {m.group(1) for t in files.values() for m in [re.match(r"<(\w+)>", t)] if m}
    if len(ids) == 1:
        i = next(iter(ids))
        if files == files_of(i) or SHAPES["on"] and len(files) == len(files_of(i)) and low(files) == low(files_of(i)): return i
    key = json.dumps(files, sort_keys=True)
    return MIXED.setdefault(key, f"MIX{len(MIXED) + 1}")
