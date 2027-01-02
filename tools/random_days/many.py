"""
Random days on made-up devices (2026-12-22; it found faults that no ordinary test had): play, launch, backup, Sync, Sync all, restore, undo,
choices, a NAS that is away, power cuts and missing cards in random order. After every step: no save is lost, mixed up or replaced
without a question. Nothing real is used: every device, save and NAS is a folder in the temporary directory.
    python -B tools/random_days/many.py <processes> <worlds> <first number> <versions> <save places 1|2> [options]
    e.g.  many.py 16 160 1 new,new 1 direct          two devices with this version, also with the plain backup command
          many.py 16 160 1 new,fd592a4 1 cuts        one device with an older version (a commit), with power cuts
launches (with watch, since 15.9.25): games played through launch, which leaves its work to the watcher or is ended by Steam; the save must be backed up.
shapes (since 15.9.32): a new save is sometimes laid out in another way: a file that is a folder now, or the reverse, or other capitals in its names.
moves (since 15.9.23): the folder of a game moves, and some time later its entry is pointed at the new place.
shrinks (since 16.0): a new save is sometimes much smaller than the one before: it must never go over a big one on the NAS unasked.
forget (since 16.0): a device loses its State folder (a new disk, the same name): it asks, whoever wrote the save on the NAS.
bells (with watch, since 16.0): a device looks, another one plays and sends, and the first one must have that save within two minutes (last-upload.json).
press (since 16.0): two different saves are settled with a button (solving.look, then solving.choose): sometimes from an old screen, while a game is open (with watch), or while
          the other device sends. Only the saves that were shown may take each other's place.
twins (with steps, since 16.0): the two linked programs are two entries with a backup of their own each, as an emulator and a recomp are; both must follow. With it: apart = the second
          device has both programs but nobody linked them there; late = the second of the two backups after a game is sometimes made much later.
onelist (since 16.0): more than half of the restores go through the list of all versions with one press (timeline, restore_one).
upgrade (since 15.9.27): the device with the older version gets this one at a random step and goes on with its State and backups as they are, e.g.
          many.py 16 160 1 new,50bf0cd 1 upgrade     what the older version did wrong before that is counted, but is no fault of this one.
options since 15.9.14: switch (two emulators kept in step), hold (with switch: kept apart), steps (StepGroups: two linked programs), watch (the watcher sees games
open and close and looks at the NAS), sender (the Deck's timer). switch and steps: one save place, not together. Three devices: new,new,new.
goon (with policy=AutoNewest or AlwaysLocal, which replace a save without a question): that is no fault then, so the world goes on and shows whether one is lost.
options: direct cuts drops outs vc=2 policy=AutoNewest steps=25 norestore nochoice nooff. One world again, step by step:  the same with 1 1 <number> ... -v
The output is one line with the total, and for each kind of fault its number, one world and the last steps of it; the full text is in last_run.txt beside this file (2027-01-02).
About 6 seconds of work for one world, so 160 worlds with 16 processes take a minute. A fault with "outs" may be the made-up card itself: look first.
"""
import subprocess, sys, re, collections
n, total, first = map(int, sys.argv[1:4]); a = sys.argv[4:]; each = total // n
import os, shutil, tempfile
from pathlib import Path
repo = Path(__file__).resolve().parents[2]; box = Path(tempfile.mkdtemp(prefix="gsm-days-")); os.environ["RANDOM_DAYS"] = str(box)
for ver in set(a[0].split(",")):
    (box / ver).mkdir()
    if ver == "new":
        for f in repo.glob("*.py"): shutil.copy2(f, box / ver)
    else:
        names = subprocess.run(["git", "ls-tree", "--name-only", ver], capture_output=True, text=True, cwd=repo, check=True).stdout.split()
        for f in (x for x in names if x.endswith(".py")): (box / ver / f).write_bytes(subprocess.run(["git", "show", f"{ver}:{f}"], capture_output=True, cwd=repo, check=True).stdout)
ps = [subprocess.Popen([sys.executable, "-B", str(Path(__file__).with_name("fuzz.py")), a[0], str(first + i * each), str(each), *a[1:]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(n)]
outs = [p.communicate()[0] for p in ps]
fine = sum(int(m.group(1)) for o in outs for m in re.finditer(r": (\d+) of \d+ fine", o)); log = Path(__file__).with_name("last_run.txt"); full = [f"{a}\n" + "\n".join(outs)]
kinds = collections.OrderedDict()
for o in outs:
    if " fine" not in o: print("BROKEN", o[-700:])
    for part in o.split("\n== ")[1:]:
        kind, num = re.match(r"(.*): (\d+)  seeds", part).groups(); kinds.setdefault(kind, []).append((len(part), int(num), part))
for kind, l in kinds.items():
    part = min(l)[2].rstrip(); rows = part.splitlines(); full.append(f"== {kind}: {sum(x[1] for x in l)}\n{part}")
    print(f"== {kind}: {sum(x[1] for x in l)}"); print("\n".join(x[:400] for x in (rows if len(rows) <= 9 else rows[1:4] + ["     ..."] + rows[-5:])))
log.write_text("\n\n".join(full), encoding="utf-8")
old = [o.splitlines()[0][-60:] for o in outs if "{}" not in (o.splitlines() or ["{}"])[0]][:1]      # what the older version did wrong by itself
print(f"{fine} of {each * n} fine {a[0]} {' '.join(a[2:])}" + (f"; e.g. {old[0]}" if old else "") + f"; full text{' (every step)' if '-v' in a else ''}: {log}")
shutil.rmtree(box, ignore_errors=True)
