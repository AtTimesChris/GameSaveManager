"""16.0 checks: the Deck goes off, or the battery is empty, at any moment while it installs a new version by itself. Nobody stands beside it to press Upgrade again.
What and why (a made-up Deck, NAS and version 99.0 in temporary folders; the process is killed at one of its writes, a copy half done; then the watcher's service starts, a real process):
1     Cut at some 17 moments, from the first copy to the last note: the program starts, after ONE start of the watcher the program folder is one whole version, and no mix is kept as "the old version".
2     Then the update is asked for again: 99.0 is there, whole, code 0 (or 1 when it was there already).
3     Cut when all files were in place, before the last notes or while the new version was tried there: it stays, counts after its watcher's first round, and can still be taken back by hand.
4     A cut in an Upgrade by hand is not touched at the start of the watcher: Upgrade puts it right, as before.
5     Cut twice, the second time while the old version was put back at the start: the next start ends it.
6     A start that only looks (pcwatch --status), and the PC's watcher, put nothing back."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from update_lab import *
old = None
def shape(d):
    """'old', 'new', or which files are neither."""
    now = files(d); a = [n for n in old if now.get(n) != old[n]]; b = [p.name for p in new.iterdir() if p.name not in OWN and now.get(p.name) != p.read_bytes()]
    return "old" if not a else "new" if not b else f"mixed: not old {a[:4]}, not new {b[:4]}"
def mixed_kept(d): return [k for k in kept(d) if (d / "Backups" / "Program versions" / k / "savemanager.py").exists() and any((d / "Backups" / "Program versions" / k / n).read_bytes() != old[n] for n in old if (d / "Backups" / "Program versions" / k / n).exists())]
d0, _ = deck("count"); old = files(d0); r0 = auto(d0, PACKAGE, "untried"); WRITES = int((r0.stdout.split("WRITES ") + ["0"])[1].split()[0]); FILES = len(old)
last = WRITES; moments = sorted({1, 2, 3, FILES, FILES + 2, FILES + 3, FILES + 4, FILES + 5, *range(FILES + 6, last - 3, max(1, (last - FILES - 9) // 6)), last - 3, last - 2, last - 1, last})
def cut(at):
    d, nas = deck(f"cut{at}"); r = auto(d, PACKAGE, "untried", at); a = shape(d); note = state(d, "trial").get("version"); s = begin(d); b = shape(d); bad = mixed_kept(d); again = auto(d, PACKAGE, "untried"); return at, r.returncode, a, note, s.returncode, b, bad, again.returncode, shape(d)
with ThreadPoolExecutor(3) as pool: cuts_ = list(pool.map(cut, moments))
wrong = [c for c in cuts_ if c[1] != 9 or c[4] != 0 or c[5] not in ("old", "new") or c[6]]
report("1 cut at any moment: whole again after one start", not wrong and r0.returncode == 0 and WRITES > 3 * FILES and any(c[2].startswith("mixed") for c in cuts_) and any(c[3] for c in cuts_), wrong or (WRITES, FILES, [c[:4] + c[5:6] for c in cuts_], r0.stderr[-200:]))
wrong = [c for c in cuts_ if (c[5], c[7]) not in (("old", 0), ("new", 1)) or c[8] != "new"]
report("2 asked again: the whole new version", not wrong, wrong)
def t3():
    out = {}
    for how in ("dies", "untried+after"):
        d, nas = deck("three" + how); r = auto(d, PACKAGE, how); a = shape(d), state(d, "trial").get("starts"); s = begin(d); x = watcher(d, "three" + how[:4]); x.go(60); out[how] = r.returncode, a, s.returncode, shape(d), state(d, "trial"), any("works" in h for h in x.history), run(d / "savemanager.py", "upgrade", "--rollback").returncode, version(d)
    return all(v == (9, ("new", 0), 0, "new", {}, True, 0, VERSION) for v in out.values()), out
check("3 cut when everything was in place, before or while it was tried", t3)
def by_hand(d, at): return run(w / "cut.py", tests, d, PACKAGE, at)
def t4():
    d, nas = deck("four"); n = len(list(new.iterdir())) * 5 // 2; r = by_hand(d, n); a = shape(d); s = begin(d); b = shape(d); again = by_hand(d, 0)
    return r.returncode == 9 and a.startswith("mixed") and a == b and s.returncode == 0 and again.returncode == 0 and shape(d) == "new", (r.returncode, a, b, s.returncode, s.stderr[-300:], again.returncode, shape(d))
check("4 an Upgrade by hand that was cut off is left to you", t4)
MEND = AUTO.split("code = sm.cmd_upgrade")[0] + "print(sm.mend_own_update()); print('WRITES', count[0])\n"; (w / "mend.py").write_text(MEND, encoding="utf-8"); middle = next((c[0] for c in cuts_ if c[2].startswith("mixed")), last - 6)
def again_cut(at):
    d, nas = deck(f"five{at}"); a = auto(d, PACKAGE, "untried", middle).returncode; b = run(w / "mend.py", tests, d, PACKAGE, "free", at); s = begin(d) if at else None
    return at, a, b.returncode, s.returncode if s else int((b.stdout.split("WRITES ") + ["0"])[1].split()[0]), shape(d), state(d, "trial")
def t5():
    first = again_cut(0); total = first[3]
    with ThreadPoolExecutor(3) as pool: out = list(pool.map(again_cut, (1, total // 2, total - 5, total - 1, total)))
    return total > 2 * FILES - 4 and first[4] == "old" and all(o[1:] == (9, 9, 0, "old", {}) for o in out), (total, first, out)
check("5 cut again while the old version was put back", t5)
def t6():
    d, nas = deck("six"); auto(d, PACKAGE, "untried", middle); a = shape(d); looks = [run(d / "savemanager.py", "--os", *words).returncode for words in (("SteamDeck", "pcwatch", "--status"), ("SteamDeck", "status"))]; b = shape(d); sm = load(d, "tsix"); quiet(sm); held = open(d / "State" / "upgrade.turn", "a+b"); sm.save_turn.hold(held); busy = sm.mend_own_update(), shape(d); held.close(); s = begin(d)
    return a.startswith("mixed") and a == b and busy == (False, a) and s.returncode == 0 and shape(d) == "old", (a, looks, b, busy, s.returncode, shape(d))
check("6 a look puts nothing back, nor while an installation runs", t6)
print("\n".join(res))
