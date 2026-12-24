"""What test_16_choose.py and test_16_solve.py share: the two made-up devices of linked_lab.py with one ordinary game more ("Tale"), and solving.py asked as a button does it. Nothing real is touched."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
import subprocess
T = "Tale"
def tale(d, lab): return {"Name": T, "Process": "talegame", **{"Source" + k: fwd(lab.base / q / "tale") for q, k in (("PC", ""), ("Deck", "SteamDeck"))}}
def L(tag, start=False, **k): k.setdefault("extra", (tale,)); return Lab(tag, start=start, **k)      # start: the linked game has a save too, everywhere (slower)
def mod(name): return __import__(name)
def where(d, name=T): return d.lab.base / d.name / "tale" if name == T else d.port if name == PORT else d.emu
def put(d, text, name=T, files=None):
    CLOCK.offset += 60; folder = where(d, name); shutil.rmtree(folder, ignore_errors=True)
    for n, t in (files or state_of(text)).items(): p = folder / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t); os.utime(p, (clock(),) * 2)
def has(d, name=T): return read(where(d, name)).get("a.sav", "-").split("|")[0]
def on(d, f, *a, **k): return d.asks_here(lambda: hush(f, d.sm, d.conf(), d.plat, *a, **k))
def look(d, key="choice " + T): return on(d, mod("solving").look, key)
def choose(d, side, token=None, key="choice " + T): return on(d, mod("solving").choose, key, side, look(d, key)["token"] if token is None else token)
def solve(d, key, ask=None): return on(d, mod("solving").solve, key, ask)
def problems(d): return on(d, mod("solving").problems_here)
def keys(d): return [p["key"] for p in problems(d)]
def versions(root, name=T): return [read(v).get("a.sav", "-").split("|")[0] for v in sorted(root.glob("**/Versions/*")) if v.is_dir() and v.parent.parent.name == name]
def everything(lab, *leave):
    """Every file of the devices and the NAS with what is in it (never the logs and the locks, which any look may touch)."""
    return {p.relative_to(lab.base).as_posix(): p.read_bytes() for p in sorted(lab.base.rglob("*")) if p.is_file() and "Logs" not in p.parts and "__pycache__" not in p.parts and p.suffix not in (".turn", *leave)}
def two_saves(tag, **k):
    """Both devices had the save "zero"; then each played on. The Deck's save is on the NAS, the PC's waits for a choice on the PC."""
    lab = L(tag, **k); put(lab.pc, "zero"); lab.pc.backup(T); lab.deck.syncall(); put(lab.deck, "deck"); put(lab.pc, "pc"); lab.deck.backup(T); lab.pc.backup(T); return lab
def program(d, *words):
    """The program itself, as the panel starts it: (exit code, the last line as JSON, everything it said)."""
    home = d.lab.base / "home"; home.mkdir(exist_ok=True)
    r = subprocess.run([sys.executable, "-B", "-I", str(d.dir / "savemanager.py"), "--os", d.plat, *words], capture_output=True, text=True, timeout=110, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace",
                       env=dict(os.environ, HOME=str(home), USERPROFILE=str(home), GSM_NEW_GAMES="0", GSM_GAME_LISTS=os.pathsep, GSM_SWITCH_GAMES=os.pathsep))
    try: data = json.loads(r.stdout.splitlines()[-1])
    except (ValueError, IndexError): data = None
    return r.returncode, data, r.stdout + r.stderr
