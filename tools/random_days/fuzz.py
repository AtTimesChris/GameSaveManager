"""python fuzz.py <vers, e.g. new,new or new,old1581> <first seed> <count> <places 1|2> [cuts 0|1] [out 0|1] [policy] [verbose seed]"""
import sys, collections
from world import *
vers = sys.argv[1].split(","); first, count, places = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
cuts = "cuts" in sys.argv; drops = "drops" in sys.argv; outs = "outs" in sys.argv; verbose = "-v" in sys.argv; restores = "norestore" not in sys.argv; offline = "nooff" not in sys.argv
policy = next((a[7:] for a in sys.argv if a.startswith("policy=")), None); vc = next((int(a[3:]) for a in sys.argv if a.startswith("vc=")), None)
steps = next((int(a[6:]) for a in sys.argv if a.startswith("steps=")), 25); choices = "nochoice" not in sys.argv
switch = "switch" in sys.argv; hold = "hold" in sys.argv; linked = "steps" in sys.argv; watch = "watch" in sys.argv; sender = "sender" in sys.argv     # 2026-12-23
forget = "forget" in sys.argv; moves = "moves" in sys.argv; SHAPES["on"] = "shapes" in sys.argv; SHRINKS["on"] = "shrinks" in sys.argv
if SHRINKS["on"] and (places != 1 or moves or switch or linked or SHAPES["on"]): raise SystemExit("shrinks: one save place, without moves, switch, steps and shapes (a save laid out in another way is not compared)")
if moves and (places != 1 or switch or linked): raise SystemExit("moves: one save place, without switch and steps")
TITLE = "0100000000FA2000"; two = switch or linked          # two = a second folder with the same game on every device
if two and places != 1 or switch and linked: raise SystemExit("switch and steps: one save place, one of the two")
twins = "twins" in sys.argv; apart = "apart" in sys.argv; late = "late" in sys.argv      # 2026-12-23 (16.0): the linked game has two entries, each with a backup of its own
if (twins and not linked) or ((apart or late) and not twins): raise SystemExit("twins goes with steps; apart and late go with twins")
import tempfile
if drops: dropping()
root = Path(tempfile.mkdtemp(prefix="fz-", dir=str(S)))
PLATS = [("PC", "Windows"), ("Deck", "SteamDeck"), ("Lap", "Linux")]
devs = [Dev(root, n, p, v, "f") for (n, p), v in zip(PLATS, vers)]
launches = "launches" in sys.argv; onelist = "onelist" in sys.argv      # 2026-12-24
if launches and not watch: raise SystemExit("launches goes with watch")
press = "press" in sys.argv                                 # 2026-12-24 (16.0): a choice made with a button (solving.py): also from an old screen, and while the other device sends
bells = "bells" in sys.argv                                 # 2026-12-23: the other device's watcher hears an upload
if bells and not watch: raise SystemExit("bells goes with watch")
import threading
upgrade = "upgrade" in sys.argv                             # 2026-12-23: a device with an older version gets the new one at a random step
if upgrade:
    if all(d.ver == "new" for d in devs): raise SystemExit("upgrade: give one device an older version, e.g. new,50bf0cd")
    for d in devs:
        if d.ver != "new": d.can_become("new", "f")
SHIMS.update(sendwaiting={"time": shim}, instep={"datetime": FD})
for d in devs:
    for k in d.kinds.values(): [k.mod(n) for n in ("sendwaiting", "instep")]
for d in devs:                                              # the made-up program list: also for "keep in step waits, this is open"
    d.names, d.w, d.pids = set(), None, set()
    for k in d.kinds.values(): k.sm.notify = k.sm.open_progress = lambda *a, **k: None
    for k in d.kinds.values(): k.sm.process_running_any = lambda names, d=d: bool({str(n).lower().removesuffix(".exe") for n in names} & d.names)
LABELS = [""] if places == 1 else ["Save", "State"][:places]
bad = collections.OrderedDict(); tally = collections.Counter()

class Fault(Exception): pass
class OldFault(Exception): pass                             # what the older version did wrong by itself: not a fault of this one

def world(seed):
    r = random.Random(seed); CLOCK.offset = 0.0; MIXED.clear(); CUT.update(left=None, dead=False, count=0); DROP.update(left=None, gone=False)
    base = root / f"w{seed}"; nas = base / "nas"; DROP["root"] = os.path.normcase(os.path.abspath(nas)); nas.mkdir(parents=True); name = f"Game {seed}"; [(nas / "_GameSaveManager" / "settings" / d.name).mkdir(parents=True) for d in devs]
    trail = []; anc = {}; full = {}; next_id = [0]; calm = [False]; due = {}; never_had = {}; hours = []
    if upgrade:
        for d in devs:
            if vers[devs.index(d)] != "new": d.use(vers[devs.index(d)]); due[d.name] = r.randint(1, max(1, steps - 5))
    live_dir = lambda d, l: base / f"live{d.name}" / (f"card{l}" if l else "x") / "save"
    homes, away = {}, {}                                    # moves: where the entry points now, and where the game really is until the entry is changed
    if moves: homes.update({d.name: live_dir(d, "") for d in devs}); live_dir = lambda d, l: homes[d.name]
    second = lambda d: base / f"live{d.name}" / "second" / "save"
    name2 = f"{name} port"; names = [name, name2] if twins else [name]      # twins: the second folder is an entry of its own
    main_dir = live_dir
    def newer_of(d):                                        # Switch: the save of a device is the newest of its emulators' copies
        age = lambda p: max((q.stat().st_mtime for q in p.rglob("*") if q.is_file() and not q.name.endswith(".gsm-part")), default=-1) if p.exists() else -1
        return second(d) if age(second(d)) > age(main_dir(d, "")) else main_dir(d, "")
    if switch: live_dir = lambda d, l: newer_of(d)
    entry = {"Name": name}
    if watch: entry["Process"] = ["fzgame"]
    if policy: entry["ConflictPolicy"] = policy
    if vc: entry["VersionCount"] = vc
    if places == 1: entry.update({KEY[d.plat]: fwd(live_dir(d, "")) for d in devs})
    else: entry["Locations"] = [dict({"Type": l}, **{KEY[d.plat]: fwd(live_dir(d, l)) for d in devs}) for l in LABELS]
    conf = {}
    if switch: entry.update({KEY[d.plat]: fwd(main_dir(d, "")) for d in devs}); entry["SwitchTitleID"] = TITLE
    for d in devs:
        (base / f"local{d.name}").mkdir()
        st = {"SharedConfig": False, "DeviceName": d.name, "DeviceNames": {d.plat: d.name}, "KeepInStep": False, "BackupRoots": {d.plat: fwd(nas)}, "FallbackRoots": {d.plat: fwd(base / f"local{d.name}")}}
        conf[d.name] = {"Settings": st, "Games": [dict(entry)]}
        if twins: conf[d.name]["Games"].append({"Name": name2, **({"Process": ["fzport"]} if watch else {}), **({"ConflictPolicy": policy} if policy else {}), **{KEY[e.plat]: fwd(second(e)) for e in devs}})
        if switch: conf[d.name]["Games"][0]["SwitchCopies"] = [{"path": fwd(second(d)), "emulator": "Second"}]
        if hold: st["SwitchUnifyHold"] = [TITLE]
        if linked:
            second(d).parent.mkdir(parents=True); main_dir(d, "").parent.mkdir(parents=True); st["KeepInStep"] = True; key = "Path" + ("" if d.plat == "Windows" else d.plat)
            st["StepGroups"] = [{"Name": name, "Copies": [{"Name": "First", key: fwd(main_dir(d, "")), "Process": ["fzgame"]}, {"Name": "Second", key: fwd(second(d)), "Process": ["fzport"]}]}]
            if apart and d is devs[1]: st.pop("StepGroups")     # this device has both programs, and nobody linked them there
        d.whole = dict(conf[d.name]["Games"][0]); d.w = None; d.names.clear()
        if watch or twins: real["write_text"](d.dir / "Games.json", json.dumps(conf[d.name]))
        for k in d.kinds.values(): getattr(k.sm, "KNOWN_GAMES", {}).clear()
        def reach(p, timeout=None, d=d):
            p = Path(p)
            if d.offline and (p == nas or nas in p.parents): return False
            return p.exists()
        d.offline = False
        for k in d.kinds.values(): k.sm.reachable = reach; k.sm.prompt_choice = lambda *a: None; k.sm.ask = lambda *a: ""
    isold = lambda d: d.old
    nas_game = lambda n=name: devs[0].sm.game_dir(nas, n)
    local_game = lambda d, n=name: devs[0].sm.game_dir(base / f"local{d.name}", n)
    split_ids = lambda folder: tuple(ident({k[len(l) + 1:] if l else k: v for k, v in rd(folder).items() if not l or k.startswith(l + "/")}) for l in LABELS)
    def live(d): return tuple(ident(rd(live_dir(d, l))) for l in LABELS)
    out = {d.name: set() for d in devs}; given_up = {d.name: set() for d in devs}      # what a restore by hand replaced on that device
    def nas_now(which=name):
        g = nas_game(which)
        if not (g / "Current").is_dir(): return None
        meta = devs[0].sm.read_meta(g)
        if not meta.get("digest"): return None
        cur = rd(g / "Current"); lab = [l for l in LABELS]
        # whole = its record fits (with what the record itself does not count)
        sm = next((d.sm for d in devs if not d.old), None)
        fl = devs[0].sm.list_files(g / "Current", [], []); leave = meta.get("not_counted") or ()
        fits = devs[0].sm.folder_digest({k: v for k, v in fl.items() if k.split("/")[0] not in leave}) == meta["digest"]
        return (split_ids(g / "Current"), fits, (g / ".push-in-progress.json").exists(), tuple(leave), meta.get("last_device"))
    def stored():
        s = set()
        for d in devs:
            for l in LABELS:
                p = live_dir(d, l); i = ident(rd(p if p.exists() else p.parent.with_name(p.parent.name + ".out") / "save"))
                if i: s.add((l, i))
                if l in out[d.name]: i = ident(rd(p.parent.with_name(p.parent.name + ".out") / "save")); s |= {(l, i)} if i else set()      # a restore made the folder anew, the card still has its own
            if d.name in away and ident(rd(away[d.name])): s.add(("", ident(rd(away[d.name]))))
            if two:
                kept_there = d.dir / "Backups" / "Keep in step" / d.sm.safe_name(name)
                for p in [main_dir(d, ""), second(d)] + (list(kept_there.iterdir()) if kept_there.is_dir() else []):
                    if ident(rd(p)): s.add(("", ident(rd(p))))
        for g in [nas_game(n) for n in names] + [local_game(d, n) for d in devs for n in names]:
            for f in [g / "Current"] + ([v for v in (g / "Versions").iterdir() if v.is_dir() and not v.name.endswith(".partial")] if (g / "Versions").is_dir() else []):
                if f.is_dir():
                    for l, i in zip(LABELS, split_ids(f)):
                        if i: s.add((l, i))
        return s
    A = lambda i: anc.setdefault(i, {i})
    before = {}
    def note(text): trail.append(text)
    actor = [None]
    def fault(kind, text):
        if upgrade and actor[0] is not None and actor[0].old: raise OldFault(kind)
        raise Fault(kind, text)
    kept = set(); valid = {}
    def desc(new, old):              # may `new` take the place of `old` without a question?
        if old is None or new == old or old in A(new) or "goon" in sys.argv: return True
        if not two: return False
        seen, todo = set(), [new]                           # a choice made after a save was played counts for what came from it too
        while todo:
            for i in A(todo.pop()) - seen: seen.add(i); todo.append(i)
        return old in seen
    def check(d, op, L0, authorised=False, played=False, cut=False):
        nonlocal kept
        # 1 live saves
        for e in devs:
            for l in LABELS:
                if (live_dir(e, l) / "PINNED.txt").exists(): fault("PINNED.TXT IN A SAVE", f"{e.name} {l}")
            for l, a, b in zip(LABELS, L0[e.name], live(e)):
                if a == b or l in out[e.name]: continue
                if str(b).startswith("MIX") and b not in anc:
                    if cut and e is d:
                        anc[b] = set(A(a)) | {b} if a else {b}
                        for i in list(anc):
                            if a and a in anc[i] and (i != a or switch and a in both(d)) and not str(i).startswith("MIX"): anc[i].add(b)
                            if not a: anc[i].add(b)
                        continue
                    fault("MIXED LIVE", f"{e.name} {l}: {a} -> {b} = {rd(live_dir(e, l))}")
                if e is not d: fault("OTHER DEVICE'S LIVE CHANGED", f"{e.name}")
                if played or authorised: continue
                if a is not None and b is None: fault("LIVE REMOVED", f"{e.name} {l}: {a} -> nothing")
                if not desc(b, a): fault("LIVE REPLACED UNASKED", f"{e.name} {l}: {a} -> {b} (anc {sorted(A(b), key=str)})")
        # 2 the NAS copy
        for which in names:
            n = nas_now(which)
            if n and n[1] and not n[2]:
                ids = n[0]
                if valid.get(which) and not authorised:
                    for l, a, b in zip(LABELS, valid[which], ids):
                        if a != b and not desc(b, a): fault("NAS REPLACED UNASKED", f"{which} {l}: {a} -> {b} by {d.name} (anc {sorted(A(b), key=str)})")
                for l, i in zip(LABELS, ids):
                    if str(i).startswith("MIX") and i not in anc: fault("MIXED NAS", f"{l}: {rd(nas_game(which) / 'Current')}")
                valid[which] = ids
            elif n and not n[1] and not n[2] and not cut:
                fault("NAS RECORD WRONG", f"{n} {devs[0].sm.read_meta(nas_game(which))}")
        # 3 nothing is lost
        now = stored(); gone = {x for x in kept - now if not str(x[1]).startswith("MIX")}
        if gone and not played and not vc: fault("COPY LOST", f"{gone}")
        kept = now
    def quietly(f, *a, **k):
        o = io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o): return f(*a, **k)
    def game(d, which=name): return next(g for g in conf[d.name]["Games"] if g["Name"] == which)
    mine = lambda d, which: both(d)[names.index(which):][:1] if twins else live(d)      # the save of this entry
    spots = lambda d: [main_dir(d, ""), second(d)]
    both = lambda d: tuple(ident(rd(p)) for p in spots(d))
    def exists(d): return any(i is not None for i in live(d))
    def play(d, spot=None):
        L0 = {e.name: live(e) for e in devs}
        ls = [l for l in LABELS if l not in out[d.name]]
        if not ls: return
        if two:                                             # one of the two programs; it goes on from its own copy
            spot = r.choice(spots(d)) if spot is None else spot
            next_id[0] += 1; i = str(next_id[0]); old = ident(rd(spot)); anc[i] = {i} | (set(A(old)) if old else set())
            if switch and live(d)[0]: anc[i] |= A(live(d)[0])          # by design: the newest copy of the emulators is the save of this device
            shutil.rmtree(spot, ignore_errors=True); CLOCK.offset += 5
            for n, t in files_of(i).items():
                q = spot / n; q.parent.mkdir(parents=True, exist_ok=True); q.write_text(t); os.utime(q, (CLOCK.now(),) * 2)
            note(f"{d.name} plays {'first' if spot == main_dir(d, '') else 'second'}: {both(d)}")
            return check(d, "play", L0, played=True)
        if d.name in away:                                  # the game is played where it is now; the entry still names the old place
            p = away[d.name]; next_id[0] += 1; i = str(next_id[0]); old = ident(rd(p)); anc[i] = {i} | (set(A(old)) if old else set()); shutil.rmtree(p, ignore_errors=True); CLOCK.offset += 5
            for n, t in files_of(i).items(): q = p / n; q.parent.mkdir(parents=True, exist_ok=True); q.write_text(t); os.utime(q, (CLOCK.now(),) * 2)
            note(f"{d.name} plays in the new place: {i}"); return check(d, "play", L0, played=True)
        todo = r.sample(ls, r.randint(1, len(ls))) if exists(d) else ls
        for l in todo:
            next_id[0] += 1; i = str(next_id[0]); old = dict(zip(LABELS, live(d)))[l]
            anc[i] = {i} | (set(A(old)) if old else never_had.get(d.name, set()))
            if SHRINKS["on"]:                               # a save that lost almost everything never takes the place of a big one unasked; a big one that comes back does
                full[i] = anc[i] | full.get(old, set())
                try: known = len(json.loads(d.sm.accepted_file(d.name).read_text()).get(name, [])) >= 2      # by design: the same loss was accepted twice, so it is not asked again
                except (OSError, ValueError, AttributeError): known = False
                anc[i] = set(full[i]) if big(i) or known else anc[i] if old and not str(old).startswith("MIX") and not big(old) else {x for x in full[i] if x == i or not str(x).startswith("MIX") and not big(x)}
                if not big(i) and old and not str(old).startswith("MIX") and big(old): tally["shrinks"] += 1
            p = live_dir(d, l); shutil.rmtree(p, ignore_errors=True); CLOCK.offset += 5
            skew = 0
            for n, t in files_of(i).items():
                q = p / n; q.parent.mkdir(parents=True, exist_ok=True); q.write_text(t); os.utime(q, (CLOCK.now() + skew,) * 2)
        note(f"{d.name} plays {todo}: {live(d)}")
        check(d, "play", L0, played=True)
    def one(d, op, f, authorised=False, cut=None):
        d.kind.turn(); actor[0] = d
        L0 = {e.name: live(e) for e in devs}; two0 = {e.name: both(e) for e in devs} if two else {}
        if switch: conf[d.name]["Games"] = [d.sm.newest_switch_copy(dict(d.whole), d.plat)]      # every command reads Games.json again
        CUT.update(left=cut, dead=False, count=0, where="")
        was_cut = False; result = None
        if drops and not calm[0] and r.random() < .35 and (op in ("after game", "backup", "sync", "syncall", "launch", "watcher", "sender") or op.startswith("presses")): DROP.update(left=int(r.expovariate(1 / 60)), gone=False, kind=r.randint(0, 1))
        def command():                                      # as savemanager.main: a fetch that a power cut stopped is finished first (15.9.18)
            if hasattr(d.sm, "finish_half_way") and d.sm.finish_half_way(conf[d.name], d.plat): tally["finished"] += 1
            return f()
        try: result = quietly(command)
        except PowerCut: was_cut = True
        except OSError as problem:                          # the command stops with a message; what counts is what it leaves behind
            if not DROP["gone"]: raise
            result = f"stopped ({type(problem).__name__})"; tally["stopped"] += 1
        finally:
            was_cut = was_cut or CUT["dead"]
            CUT.update(left=None, dead=False); dropped = DROP["gone"]; DROP.update(left=None, gone=False)
            for t in list(d.sm.TURNS.values()): t[1].close()
            d.sm.TURNS.clear()
        note(f"{d.name} {op}{' OFFLINE' if d.offline else ''}{' CUT at ' + str(CUT['where'])[:200].replace(str(base), '') if was_cut else ''}{' NAS GONE at ' + DROP['where'].replace(str(base), '')[:200] if dropped else ''} -> {result}   live {live(d)} nas {nas_now() and nas_now()[:4]} local {split_ids(local_game(d) / 'Current')} waits {d.sm.load_conflicts(d.name).get(name)}  base {(d.sm.get_base(d.name, name) or '-')[:6]} nas record {(d.sm.read_meta(nas_game()).get('digest') or '-')[:6]}")
        if two: trail[-1] += f"   both {both(d)}" + (f" waits {list(d.kind.mod('instep').waiting(d.sm, d.name))}" if linked else "")
        if twins: trail[-1] += f"   PORT nas {nas_now(name2) and nas_now(name2)[:3]} local {split_ids(local_game(d, name2) / 'Current')} waits {(d.sm.load_conflicts(d.name).get(name2) or {}).get('why')} base {(d.sm.get_base(d.name, name2) or '-')[:6]} nas record {(d.sm.read_meta(nas_game(name2)).get('digest') or '-')[:6]} notes {[json.loads(real['open'](p).read()) for p in (d.dir / 'State').glob('*.todo')]}"
        if was_cut: d.sm.BACKUP_LOCK = threading.Lock(); d.pids.clear()
        if was_cut: d.w = None; d.names.clear()             # the watcher starts again with the device
        if two and authorised: given_up[d.name] |= {i for i in two0[d.name] if i}
        if two and not authorised:
            for e in devs:
                for n, a, b in zip(("first", "second"), two0[e.name], both(e)):
                    if a != b and e is not d: fault("OTHER DEVICE'S LIVE CHANGED", e.name)
                    if a and not b and not was_cut: fault("SECOND REMOVED", f"{e.name} {n}: {a}")
                    if a != b and str(b).startswith("MIX") and b not in two0[e.name] and not was_cut: fault("SECOND MIXED", f"{e.name} {n}: {a} -> {b}")
                    if a and b and a != b and not str(a).startswith("MIX") and not str(b).startswith("MIX") and not desc(b, a) and a not in given_up[e.name]: fault("SECOND REPLACED UNASKED", f"{e.name} {n}: {a} -> {b} (anc {sorted(A(b), key=str)})")
        check(d, op, L0, authorised, cut=was_cut)
        n = nas_now() if d.old else None                    # known (TODO 340): 15.6.0 calls a save "in step" that this device never had
        if n and n[1] and d.sm.get_base(d.name, name) == d.sm.read_meta(nas_game()).get("digest") and not all(b is None or a is not None and desc(a, b) for a, b in zip(live(d), n[0])):
            never_had[d.name] = {i for i in n[0] if i}; [A(i).update(never_had[d.name]) for i in live(d) if i]; tally["in step without having it (the old version)"] += 1
        CLOCK.offset += r.choice((3, 60, 600, 4000, 9000)) if not was_cut else r.choice((60, 600, 9000, 30000))
        return result
    ns = argparse.Namespace
    def by_date(d):                                         # known: without a note of a common save the newer date decided. Since 16.0 it waits for a choice, unless the policy says so
        return (d.old or policy in ("AutoNewest", "AlwaysLocal")) and d.sm.get_base(d.name, name) is None
    def op_forget(d):
        """State is gone (a new disk, the same device name); the saves and the local backups are still there."""
        if any("half" in f.name for f in (d.dir / "State").glob("*.json")): return      # a fetch that was cut off is another story
        for f in (d.dir / "State").glob("*.json"): real["unlink"](f)
        d.w = None; note(f"{d.name} FORGETS: State is gone   live {live(d)} nas {nas_now() and nas_now()[:4]}")
    def supersede(d, winner, losers):            # you chose: from now on the winner counts as the newer of them
        for l, w, *ls in zip(LABELS, winner, *losers):
            for x in ls:
                if x and w and x != w: A(w).update(A(x))
    def chosen_for(d, which, theirs, l, n):
        """You chose for one entry: the saves you were shown, and what the same game holds under its other name when that is the same save."""
        supersede(d, n if theirs else l, [l if theirs else n] + ([valid[which]] if not theirs and valid.get(which) else []))
        for other in names:
            o = nas_now(other)
            if other != which and o and o[0] == n and not theirs: supersede(d, l, [o[0]])
    held_back = [False]
    def after_game(d):                                      # as savemanager.after_launch
        which = r.choice(names); held_back[0] = late and r.random() < .4      # late: the other entry is sent some time later
        if linked: d.sm.step_now(conf[d.name]["Settings"], d.plat, "after the game")
        x = d.sm.post_game_backup(d.sm.newest_switch_copy(game(d, which), d.plat) if switch else game(d, which), conf[d.name]["Settings"], d.plat, d.name)
        if twins and not held_back[0] and hasattr(d.sm, "linked_after_game"): d.sm.linked_after_game(game(d, which), conf[d.name], d.plat, d.name)
        return x
    def op_exit(d, cut=None):
        x = one(d, "after game", lambda: after_game(d), cut=cut)
        if twins and cut is None and not d.offline and not d.old and not DROP["where"] and not held_back[0] and not (apart and d is devs[1]):      # the user's rule: after a play both backups go
            here, there = both(d), [(nas_now(n) or [None])[0] for n in names]
            if here[0] == here[1] is not None and len(set(there)) == 2 and (here[0],) in there and not any((nas_game(n) / ".push-in-progress.json").exists() for n in names) and all(o is None or d.sm.get_base(d.name, n) == d.sm.read_meta(nas_game(n)).get("digest") for n, o in zip(names, there)) and not d.sm.load_conflicts(d.name) and not d.kind.mod("instep").waiting(d.sm, d.name): fault("ONLY ONE ENTRY WENT", f"{d.name} {here} nas {there}")
        DROP["where"] = ""; return x
    def op_backup(d, cut=None):
        N = nas_now()
        if N and exists(d) and by_date(d): supersede(d, live(d), [N[0]])      # known: no history here
        which = r.choice(names)
        return one(d, "backup" + " port" * (which != name), lambda: d.sm.cmd_backup(ns(game=which, skip=[], platform=None, force_nas=False, dry_run=False), conf[d.name], d.plat), cut=cut)
    def op_sync(d, cut=None): return one(d, "sync", lambda: d.sm.cmd_sync(ns(), conf[d.name], d.plat), cut=cut)
    def op_syncall(d, cut=None): return one(d, "syncall", lambda: d.sm.cmd_syncall(ns(yes=True, only="", skip="", preview=False), conf[d.name], d.plat), cut=cut)
    def op_launch(d, cut=None, pick=None):
        picked = []; which = r.choice(names)
        def before():
            sm, st = d.sm, conf[d.name]["Settings"]; g = game(d, which); lg = local_game(d, which); looks_at = [which]; check_ = sm.pre_launch_check
            if (lg / "Current").exists():
                if hasattr(sm, 'renew_before_sending'): sm.renew_before_sending(g, st, d.plat, d.name)      # not in 15.6.0
                if twins and hasattr(sm, "follow_line"): sm.follow_line(g, st, d.plat, d.name)
                sm.push_to_nas(which, lg, nas_game(which), d.name)
            def choose(title, message, labels):
                if pick is None: return None
                l, n = mine(d, looks_at[0]), split_ids(nas_game(looks_at[0]) / "Current"); picked.append(1)
                if pick < 2: chosen_for(d, looks_at[0], pick == 0, l, n)
                return pick
            sm.prompt_choice = choose
            def which_one(g, *a, **k): looks_at[0] = g["Name"]; return check_(g, *a, **k)
            sm.pre_launch_check = which_one
            try:
                if twins and hasattr(sm, "check_linked_first"): sm.check_linked_first(sm.linked_entries(g, st, d.plat), which, nas, st, d.plat, d.name)
                x = sm.pre_launch_check(g, st, d.plat, d.name)
                if linked: sm.step_now(st, d.plat, "before the game")
                if switch: sm.keep_copies_in_step(sm.newest_switch_copy(g, d.plat), st, d.plat, d.name)
                return x
            finally: sm.prompt_choice = lambda *a: None; sm.pre_launch_check = check_
        if d.offline: return
        L, N = live(d), nas_now()
        if N and exists(d) and by_date(d):       # known: no history and newer here = kept (as in 15.8.1)
            def known():
                x = before()
                if d.sm.get_base(d.name, name) and live(d) == L: supersede(d, L, [N[0]])
                return x
            return one(d, "launch (first time)", known, cut=None)
        if pick is not None: return one(d, f"launch (answer {pick})", before, cut=None)
        return one(d, "launch", before, cut=cut)
    def with_programs(d, f):
        """The program asks which programs are open (solving.something_runs): the made-up ones of this device, never those of this PC. An older version does not ask."""
        watch_ = None if d.old else d.kind.mod("pcwatch")
        if not watch_: return f()
        real_ = watch_.running_programs, watch_.proc_commands
        watch_.running_programs = lambda *a: (set(d.names), {1}); watch_.proc_commands = lambda *a: [(5, ["/usr/bin/gamescope-wl", "--steam"])] + [(900 + k, ["/usr/bin/" + n]) for k, n in enumerate(sorted(d.names))]
        try: return f()
        finally: watch_.running_programs, watch_.proc_commands = real_
    def by_hand(d, what, f):
        """Restore and Undo: never under an open game (2026-12-24)."""
        there = [mine(d, n) for n in names]; is_open = bool(d.names) and not d.old; got = one(d, what + " (a game is open)" * is_open, lambda: with_programs(d, f), authorised=True)
        if is_open and [mine(d, n) for n in names] != there: fault("REPLACED UNDER AN OPEN GAME", f"{d.name} {what}: {there} -> {[mine(d, n) for n in names]}")
        return got
    def op_settle(d):
        pick = r.choice(("mine", "nas")); asked = []; which = next((n for n in r.sample(names, len(names)) if n in d.sm.waiting_conflicts(d.name)), None)
        if which is None: return
        if two and pick == "nas" and (d.old or d.sm.waits_for_choice(d.sm.waiting_conflicts(d.name)[which].get("why", ""))): given_up[d.name] |= {i for i in both(d) if i}      # goes through restore
        def f():
            def choose(g, det):
                asked.append(1); l, n = mine(d, which), split_ids(nas_game(which) / "Current"); chosen_for(d, which, pick == "nas", l, n); return pick
            screen = None if d.old or not press else getattr(d.kind.mod("solving"), "choice_on_screen", None)      # with "press": as the screens do it (2026-12-24), which also sends it
            return with_programs(d, lambda: screen(d.sm, game(d, which), conf[d.name], d.plat, choose)) if screen else d.sm.settle_one(game(d, which), conf[d.name], d.plat, choose)
        return one(d, f"settle {pick}{' port' * (which != name)}", f)
    def op_press(d, cut=None):
        """
        The two saves are shown (solving.look), then a button is pressed (solving.choose). Meanwhile, sometimes: this device plays on, the other one sends its save, or sends it in the
        very moment that the choice is worked on. Only the saves that were shown may take each other's place.
        """
        solving = d.kind.mod("solving"); group = linked and not d.old and name in d.kind.mod("instep").waiting(d.sm, d.name)
        if d.old or not solving: return op_settle(d)
        which = next((n for n in r.sample(names, len(names)) if n in d.sm.waiting_conflicts(d.name)), None)
        if which is None and not group: return
        if group: which = name
        watch_ = d.kind.mod("pcwatch"); opened = watch and r.random() < .2; key = ("linked " if group else "choice ") + which; lines = [(5, ["/usr/bin/gamescope-wl", "--steam"])]
        def asks(f):                                        # the made-up list of programs of this device
            real_ = watch_.running_programs, watch_.proc_commands; watch_.running_programs = lambda: (set(d.names), {1}); watch_.proc_commands = lambda: lines + [(900 + k, ["/usr/bin/" + n]) for k, n in enumerate(sorted(d.names))]
            try: return f()
            finally: watch_.running_programs, watch_.proc_commands = real_
        shown = {}; one(d, "looks" + " port" * (which == name2), lambda: shown.update(asks(lambda: solving.look(d.sm, conf[d.name], d.plat, key))) or shown["state"])
        if shown.get("state") != "choose": return
        saw = lambda: (both(d) if group else mine(d, which), None if group else nas_now(which) and nas_now(which)[0]); first = saw(); side = r.choice([s["id"] for s in shown["sides"]]); others = [x for x in devs if x is not d]; between = r.random(); e = r.choice(others)
        if between < .2: play(d)
        elif between < .4 and exists(e): play(e); one(e, "after game", lambda: after_game(e))
        sends = None
        if .4 <= between < .7 and not two and exists(e) and not e.old:      # it sends while the choice is worked on, right before one of these steps
            play(e); sends = r.choice(("held_details", "analyze_for_pull", "settle_one", "bring_here", "apply_restore", "keep_this_save", "post_game_backup", "set_base", "note_conflict"))
        before_ = saw(); done = {}
        l, n = mine(d, which), first[1]
        def f():
            real_ = getattr(d.sm, sends) if sends else None; times = [r.randrange(3)]
            def first_the_other(*a, **k):
                times[0] -= 1
                if times[0] == -1:
                    setattr(d.sm, sends, real_); e.kind.turn()
                    try: quietly(after_game, e); note(f"      ({e.name} sends at {sends}: nas {nas_now(which)})")
                    finally: d.kind.turn()
                return real_(*a, **k)
            if sends: setattr(d.sm, sends, first_the_other)
            if opened: d.names.add("fzgame")
            def allowed():
                if before_ != first: return
                if group:
                    now = dict(zip(("First", "Second"), first[0]))
                    for x in now.values():
                        if x and x != now[side]: A(now[side]).update(A(x))
                    return
                if side == "before": supersede(d, live(d), [l, n] if n else [l])
                elif n: chosen_for(d, which, side == "theirs", l, n)
                if side == "theirs" and n:                  # the other device went on from the very save that you chose, and sent that in the same moment
                    for i in list(anc):
                        for a, b in zip(l, n):
                            if a and b and b in anc[i]: anc[i].update(A(a))
            try: done.update(asks(lambda: solving.choose(d.sm, conf[d.name], d.plat, key, side, shown["token"])))
            except BaseException: allowed(); raise
            finally:
                if sends: setattr(d.sm, sends, real_)
                if opened: d.names.discard("fzgame")
            if done["ok"]: allowed()
            return done["result"], done["sent"], done["text"][:90]
        if two and side == "theirs": given_up[d.name] |= {i for i in both(d) if i}
        one(d, f"presses {side}{' port' * (which == name2)}{' (a game is open)' if opened else ''}{' (an old screen)' if before_ != first else ''}", f, authorised=side == "before", cut=cut); tally[f"pressed: {done.get('result', 'cut')}"] += 1
        if not done or DROP["where"]: DROP["where"] = ""; return
        if before_ != first and done["result"] in ("kept", "fetched"): fault("AN OLD SCREEN WAS TAKEN", f"{d.name} {side}: shown {first}, there {before_}: {done}")
        if opened and done["result"] == "fetched": fault("REPLACED UNDER AN OPEN GAME", f"{d.name} {done}")
        if not done["ok"] and not two and live(d) != before_[0]: fault("REFUSED, AND YET REPLACED", f"{d.name} {before_[0]} -> {live(d)}: {done}")
        if done["result"] == "fetched" and d.sm.waiting_conflicts(d.name).get(which): fault("CHOSEN, AND IT STILL WAITS", f"{d.name} {done}")
    def op_restore(d):
        if not exists(d): return
        which = r.choice(names); yes = r.random() < .5; L = mine(d, which); N = nas_now(which); O = [o[0] for o in map(nas_now, names) if o and which] if twins else []
        def f():
            sm = d.sm; g = game(d, which)
            roots = [("Main", nas)] * (not d.offline) + [("Local", base / f"local{d.name}")]
            pts = sm.collect_restore_points(g, roots)
            pts = [p for p in pts if not any(str(i).startswith("MIX") for i in split_ids(p["path"]))]
            if not pts: return "none"
            if onelist and not d.old and r.random() < .7:       # the list of all versions and one press (gaming mode, restore --version)
                rows = [x for x in sm.timeline(g, conf[d.name], d.plat, far=r.random() < .5, linked=False) if x["kind"] != "now" and not any(str(i).startswith("MIX") for i in split_ids(x["near"]))]
                rows = [x for x in rows if x["kind"] == "version"] or rows
                if rows:
                    row = r.choice(rows); want = split_ids(row["near"])
                    if yes: supersede(d, tuple(w if w else l for w, l in zip(want, L)), [L] + ([N[0]] if N else []) + O + [(i,) for i in both(d) if twins])
                    return sm.restore_one(row, conf[d.name], d.plat, None, yes)["result"], row["kind"], want
            k = r.randrange(len(pts)); allp = sm.collect_restore_points(g, roots); k = next(i for i, p in enumerate(allp) if p["path"] == pts[k]["path"])
            want = split_ids(allp[k]["path"])
            if d.old or yes: 
                eff = tuple(w if w else l for w, l in zip(want, L)); supersede(d, eff, [L] + ([N[0]] if N else []) + O + [(i,) for i in both(d) if twins])
            def ask(q):
                if q.startswith("Choose restore point"): return str(k + 1)
                if q.startswith("Also delete"): return "y"
                if q.startswith("Type YES"): return "YES"
                if q.startswith("Use the save you restored"): return "y" if yes else "n"
                return ""
            sm.ask = ask
            try: return sm.cmd_restore(ns(game=which), conf[d.name], d.plat), want
            finally: sm.ask = lambda *a: ""
        L0 = L
        return by_hand(d, f"RESTORE (others too: {yes})", f)
    # ---- linked copies, the watcher, the sender
    def op_pick(d):
        instep = d.kind.mod("instep")
        if name not in instep.waiting(d.sm, d.name): return
        now = dict(zip(("First", "Second"), both(d))); can = [n for n, i in now.items() if i and not str(i).startswith("MIX")]
        if not can: return
        n = r.choice(can)
        for x in now.values():
            if x and x != now[n]: A(now[n]).update(A(x))
        return one(d, f"chooses {n}", lambda: instep.choose(d.sm, conf[d.name]["Settings"], d.plat, name, n))
    def watcher(d):
        if d.w is None:
            def command(*words):
                if words[0] in ("verify", "newgames"): return 0
                if switch: conf[d.name]["Games"] = [d.sm.newest_switch_copy(dict(d.whole), d.plat)]
                if "--finish" in words: d.kind.mod("instep").finish(d.sm, conf[d.name], d.plat, played=(), step="--only-the-save" not in words); return 0      # 2026-12-24
                if words[0] == "instep": d.sm.step_now(conf[d.name]["Settings"], d.plat, "watcher"); return 0
                if words[0] == "backup": return d.sm.cmd_backup(ns(game=words[-1], skip=[], platform=None, force_nas=False, dry_run=False, only_the_save="--only-the-save" in words), conf[d.name], d.plat)
                if words[0] == "sync": return d.sm.cmd_sync(ns(), conf[d.name], d.plat)
                if words[0] == "launchwatch": return d.sm.handed_to_watcher(int(words[1]), conf[d.name], d.plat)
                raise RuntimeError(words)
            d.w = d.kind.mod("pcwatch").Watcher(d.sm, d.plat, running=lambda: (set(d.names), set(d.pids)), clock=CLOCK.now, command=command, notice=lambda *a: None, helper=lambda *a: None, files=lambda *a: {},
                                                   **({"commands": lambda: [(5, ["/usr/bin/gamescope-wl", "--steam"])]} if bells else {}))      # bells: the Deck is in gaming mode, or it fetches nothing
        return d.w
    def looks(d, times, pause):
        def f():
            for _ in range(times):
                watcher(d).look(); hears = getattr(d.w, "listening", None); hears.join() if hears else None      # one thing after the other, also here
                CLOCK.offset += pause
            return d.w.last[12:]
        return f
    def op_session(d, cut=None):
        if d.old: return                                    # an older version's watcher is another one (and 15.6.0 has none on the Deck)
        N = nas_now()
        if N and exists(d) and by_date(d): supersede(d, live(d), [N[0]])
        k = r.randrange(2) if two else 0; d.names.add(("fzgame", "fzport")[k] if linked else "fzgame"); began = CLOCK.now()
        one(d, "watcher (open)", looks(d, 2, 6))
        CLOCK.offset += r.choice((60, 3000)); play(d, spots(d)[k] if two else None)
        N = nas_now()
        if N and exists(d) and by_date(d): supersede(d, live(d), [N[0]])      # its first save here: known, as in op_backup
        if r.random() < .3: one(d, "watcher (still open)", looks(d, 4, 120), cut=cut); cut = None
        d.names.clear(); hours.append((d.name, began, CLOCK.now())); CLOCK.offset += 5
        return one(d, "watcher", looks(d, r.choice((1, 6, 12)), 12), cut=cut)
    def op_launched(d, cut=None):
        """Played through 'launch': it leaves the rest to the watcher (LaunchHandsOver), or Steam ends it together with the game."""
        if d.old: return
        N = nas_now(); next_id[0] += 1; pid = 900000 + next_id[0]; lock = d.sm.launch_lock_path(d.name, name); handed = r.random() < .5
        if N and exists(d) and by_date(d): supersede(d, live(d), [N[0]])
        k = 0 if not two else r.randrange(2); real["write_text"](lock, str(pid)); d.pids.add(pid); d.names.add(("fzgame", "fzport")[k] if linked else "fzgame"); began = FD.now()
        one(d, "launch, the watcher sees it", looks(d, 2, 6)); CLOCK.offset += r.choice((60, 3000)); play(d, spots(d)[k] if two else None); N = nas_now()
        if N and exists(d) and by_date(d): supersede(d, live(d), [N[0]])
        d.names.clear(); hours.append((d.name, began.timestamp(), CLOCK.now())); d.sm.record_session(d.name, name, began, FD.now()); CLOCK.offset += 5      # as launch does: the watcher saw it too
        if handed:
            real["write_text"](lock.with_suffix(".note"), json.dumps({"lock": lock.name, "pid": pid, "game": name, "device": d.name, "force_nas": False, "started": began.isoformat(timespec="seconds"),
                                                                      "closed": FD.now().isoformat(timespec="seconds"), "at": CLOCK.now(), "version": "x", "left": []}))
            if r.random() < .8: one(d, "watcher (launch waits)", looks(d, 1, 3))
        d.pids.clear(); played = ident(rd(away[d.name])) if d.name in away else both(d)[k] if two else live(d)[0]
        waits = (lambda: name in d.kind.mod("instep").waiting(d.sm, d.name)) if linked else lambda: False
        x = one(d, f"watcher ({'handed over' if handed else 'launch was ended by Steam'})", looks(d, 14, 12), cut=cut)
        if cut is None and not DROP["where"] and d.name not in away and not waits():
            here = split_ids(local_game(d) / "Current")[0]; kept_there = [ident(rd(v)) for v in (local_game(d) / "Versions").iterdir()] if (local_game(d) / "Versions").is_dir() else []
            there = nas_now(); left = [p.name for p in lock.parent.glob("*-launch-*")]
            if played not in [here, *kept_there, *(there[0] if there else ()), *([ident(rd(v)) for v in (nas_game() / "Versions").iterdir()] if (nas_game() / "Versions").is_dir() else [])]: fault("PLAYED AND NOT BACKED UP", f"{d.name} {played}: here {here} {kept_there} nas {there}")
            if left: fault("A LAUNCH IS LEFT BEHIND", f"{d.name} {left}")
        DROP["where"] = ""; return x
    def op_look(d, cut=None):
        if d.old: return
        N = nas_now()                                       # known, as in op_backup: a first backup here, newer by date
        if N and exists(d) and by_date(d): supersede(d, live(d), [N[0]])
        return one(d, "watcher", looks(d, 3, 61), cut=cut)
    def op_bells(d, cut=None):
        """d looks at the NAS; e plays and sends its save; d hears that. When nothing stood in the way d has the save after two minutes."""
        e = r.choice([x for x in devs if x is not d])
        if d.old or e.old or not exists(d) or not exists(e): return
        for x in (d, e):                                    # known, as in op_backup
            N = nas_now()
            if N and by_date(x): supersede(x, live(x), [N[0]])
        d.names.clear(); one(d, "watcher (before the bell)", looks(d, 5, 40)); play(e); sent = one(e, "after game", lambda: after_game(e))
        N, base_ = nas_now(), d.sm.get_base(d.name, name); d.w.looked_at, d.w.next_fetch = CLOCK.now(), CLOCK.now() + 1800      # it was awake all the time, and its half hour has just begun
        ready = N and N[1] and not N[2] and N[0] == live(e) and base_ and not two and d.name not in away and not out[d.name] and name not in d.sm.load_conflicts(d.name)
        was = ready and d.sm.folder_digest(d.sm.get_save_set(game(d), conf[d.name]["Settings"], d.plat).files([], [])) == base_
        one(d, "watcher (the bell)", looks(d, 12, 10), cut=cut); tally["bells"] += 1
        if was and cut is None:
            tally["bells that had to bring the save"] += 1
            if live(d) != N[0]: fault("THE BELL WAS NOT HEARD", f"{d.name} {live(d)} nas {N[:2]} sent {sent}: {d.w.history[-3:]}")
    def op_sender(d, cut=None):
        sendwaiting = d.kind.mod("sendwaiting")
        if d.old or not sendwaiting: return
        def f():
            found = sendwaiting.look(d.sm, conf[d.name], d.plat, shim.sleep)
            return sendwaiting.send(d.sm, conf[d.name], d.plat, found, lambda *a: None) if found else "nothing"
        return one(d, "sender", f, cut=cut)
    def op_move(d):
        """The game's folder moves; some time later the entry is pointed at the new place."""
        if d.name in away:
            homes[d.name] = away.pop(d.name)
            for g in (conf[d.name]["Games"][0], d.whole): g[KEY[d.plat]] = fwd(homes[d.name])
            if watch: real["write_text"](d.dir / "Games.json", json.dumps(conf[d.name]))
            d.w = None; return note(f"{d.name}: the entry points at the new place: {live(d)}")
        if not exists(d) or str(live(d)[0]).startswith("MIX"): return
        away[d.name] = base / f"live{d.name}" / f"moved{next_id[0]}-{len(trail)}" / "save"; away[d.name].parent.mkdir(parents=True); homes[d.name].rename(away[d.name]); note(f"{d.name}: the folder moved with {ident(rd(away[d.name]))}")
    def op_undo(d):
        L = live(d)
        def f(): return d.sm.undo_last_restore(game(d), conf[d.name], d.plat, lambda *a: True)
        x = by_hand(d, "UNDO", f); supersede(d, live(d), [L]); return x
    def op_card(d):
        l = "State"; p = live_dir(d, l).parent; q = p.with_name(p.name + ".out")
        if l in out[d.name]:
            if p.exists(): shutil.rmtree(p)
            if q.exists(): q.rename(p)
            out[d.name].discard(l); note(f"{d.name}: card back {live(d)}")
        elif p.exists(): p.rename(q); out[d.name].add(l); note(f"{d.name}: card out {live(d)}")
    try:
        play(devs[0])
        if "first" not in sys.argv: [op_exit(devs[0])] + [(op_syncall(d), op_exit(d) if r.random() < .5 else None) for d in devs[1:]]
        ops = [(play, 6), (op_exit, 6), (op_sync, 3), (op_syncall, 5), (op_launch, 4), (op_backup, 2 if "direct" in sys.argv else 0)]
        if choices: ops += [(op_settle, 3), ("launchpick", 2)]
        if restores: ops += [(op_restore, 4 if onelist else 1), (op_undo, .5)]
        if outs: ops += [(op_card, 1.5)]
        if linked: ops += [(op_pick, 3)]
        if watch: ops += [(op_session, 6), (op_look, 3)]
        if sender: ops += [(op_sender, 4)]
        if bells: ops += [(op_bells, 5)]
        if launches: ops += [(op_launched, 6)]
        if moves: ops += [(op_move, 2)]
        if forget: ops += [(op_forget, 1.5)]
        def new_version(d):
            due.pop(d.name); d.use("new"); d.w = None
            note(f"{d.name} UPGRADES   live {live(d)} nas {nas_now() and nas_now()[:4]} local {split_ids(local_game(d) / 'Current')} waits {d.sm.load_conflicts(d.name).get(name)} base {(d.sm.get_base(d.name, name) or '-')[:6]}"); tally["upgrades"] += 1
        for turn_ in range(steps):
            for d in devs:
                if due.get(d.name) == turn_: new_version(d)
            d = r.choice(devs); op = r.choices([o for o, _ in ops], [w for _, w in ops])[0]
            if press and r.random() < .5:                   # a save waits somewhere: mostly somebody presses a button soon
                here = [x for x in devs if not x.old and (x.sm.waiting_conflicts(x.name) or linked and x.kind.mod("instep").waiting(x.sm, x.name))]
                if here: d, op = r.choice(here), op_press
            d.offline = offline and r.random() < .2 and op in (op_exit, op_backup, op_syncall, op_sync, op_restore, op_undo, op_session, op_look, op_sender, op_launched)
            cut = r.randint(0, 30) if cuts and r.random() < .25 and op in (op_exit, op_sync, op_syncall, op_launch, op_backup, op_session, op_look, op_sender, op_launched, op_press) else None
            if op == "launchpick": op_launch(d, pick=r.choice((0, 1)))
            elif cut is not None: op(d, cut=cut)
            else: op(d)
            d.offline = False
            if op is op_syncall and cut is None and not any(l in out[d.name] for l in LABELS):
                n = nas_now(); L = live(d)
                if (twins or hasattr(d.sm, "linked_known")) and linked and d.kind.mod("instep").waiting(d.sm, d.name) or twins and hasattr(d.sm, "linked_known") and d.sm.linked_known(d.name)[0] or twins and list((d.dir / "State").glob("*.todo")): continue      # another question first, or looked at again in a few minutes
                if n and not n[2] and n[0] != L and name not in d.sm.waiting_conflicts(d.name) and trail[-1].find("OFFLINE") < 0:
                    if trail[-1].find("CUT") < 0 and trail[-1].find("NAS GONE") < 0: tally["stall"] += 1; fault("STALL: Sync all did nothing and nobody says", f"{d.name} live {L} nas {n}")
                w = d.sm.waiting_conflicts(d.name).get(name)
                if w and n and all(a == b or (a and b and (a in A(b))) for a, b in zip(L, n[0])) and not any("RESTORE" in t or "UNDO" in t for t in trail):
                    tally["false conflict"] += 1
                    if "strict" in sys.argv: fault("FALSE CONFLICT", f"{d.name} live {L} nas {n} {w}")
        for d in devs if watch and not upgrade else ():     # 2026-12-24 (16.0): the play time, told by launch and by the watcher: never twice; all of it when nothing was cut off
            if d.old: continue
            if d.w and not (cuts or drops): d.names.clear(); one(d, "watcher (the last look)", looks(d, 4, 12))
            true = [b - a for n_, a, b in hours if n_ == d.name]; got = sum(e.get("seconds", 0) for e in d.sm.load_playtime(d.name).values()); tally["sessions"] += len(true)
            if got > sum(true) + 20 * len(true): fault("PLAY TIME COUNTED TWICE", f"{d.name} {got} s, it was {sum(true):.0f} in {len(true)}")
            if not (cuts or drops or forget or moves) and got < sum(true) - 20 * len(true): fault("PLAY TIME IS MISSING", f"{d.name} {got} s, it was {sum(true):.0f} in {len(true)}")
        # the end: everything on, all choices made, and the NAS stays
        calm[0] = True
        for d in devs:
            if d.name in due: new_version(d)
        for d in devs:
            for l in list(out[d.name]): op_card(d)
            if d.name in away: op_move(d)
        for round_ in range(5):
            for d in devs:
                CLOCK.offset += 9000; op_syncall(d); op_settle(d); op_pick(d) if linked else None
                if twins: op_settle(d)
        for d in devs: CLOCK.offset += 9000; op_syncall(d); op_syncall(d)
        ends = {live(d) for d in devs if exists(d)} | {nas_now()[0] if nas_now() else None}
        ends |= {live(d) for d in devs}
        if twins: ends |= {(i,) for d in devs for i in both(d)} | {nas_now(name2)[0] if nas_now(name2) else None}
        if len(ends) != 1 or any(n in d.sm.waiting_conflicts(d.name) for d in devs for n in names):
            fault("NO AGREEMENT AT THE END", f"{[live(d) for d in devs]} nas {nas_now()} waits {[d.sm.load_conflicts(d.name) for d in devs]} {[both(d) for d in devs]} {nas_now(name2)}")
        if two and not hold:
            for d in devs:
                if len(set(both(d))) != 1: fault("THE TWO DIFFER AT THE END", f"{d.name} {both(d)}")
        i = nas_now()
        ok = True
    except OldFault as f:
        ok = True; tally[f"the old version itself: {f.args[0]}"] += 1
    except Fault as f:
        ok = False; bad.setdefault(f.args[0], []).append((seed, f.args[1], trail))
    except Exception as e:
        import traceback
        ok = False; bad.setdefault("CRASH " + type(e).__name__, []).append((seed, traceback.format_exc()[-900:], trail))
    if verbose: print("\n".join(trail)); print({k: v[0][1] for k, v in bad.items()})
    CUT.update(left=None, dead=False)
    real["rmtree"](base, ignore_errors=True)
    for d in devs:
        real["rmtree"](d.dir / "Backups", ignore_errors=True)
        for f in [p for w in ("*.json", "*.lock", "*.note", "*.taken", "*.todo", "*.now", "*.sent", "*.others") for p in (d.dir / "State").glob(w)]: 
            try: f.unlink()
            except OSError: pass
    return ok
good = sum(world(s) for s in range(first, first + count))
print(f"{sys.argv[1:]}: {good} of {count} fine; {dict(tally)}")
for kind, l in bad.items():
    print(f"\n== {kind}: {len(l)}  seeds {[s for s, _, _ in l][:15]}")
    s, text, trail = min(l, key=lambda x: len(x[2])); print(f"   seed {s}: {text}")
    if not verbose: print("     " + "\n     ".join(trail[-14:]))
real["rmtree"](root, ignore_errors=True)
