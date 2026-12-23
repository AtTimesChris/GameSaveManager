"""python fuzz.py <vers, e.g. new,new or new,old1581> <first seed> <count> <places 1|2> [cuts 0|1] [out 0|1] [policy] [verbose seed]"""
import sys, collections
from world import *
vers = sys.argv[1].split(","); first, count, places = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
cuts = "cuts" in sys.argv; drops = "drops" in sys.argv; outs = "outs" in sys.argv; verbose = "-v" in sys.argv; restores = "norestore" not in sys.argv; offline = "nooff" not in sys.argv
policy = next((a[7:] for a in sys.argv if a.startswith("policy=")), None); vc = next((int(a[3:]) for a in sys.argv if a.startswith("vc=")), None)
steps = next((int(a[6:]) for a in sys.argv if a.startswith("steps=")), 25); choices = "nochoice" not in sys.argv
import tempfile
if drops: dropping()
root = Path(tempfile.mkdtemp(prefix="fz-", dir=str(S)))
PLATS = [("PC", "Windows"), ("Deck", "SteamDeck"), ("Lap", "Linux")]
devs = [Dev(root, n, p, v, "f") for (n, p), v in zip(PLATS, vers)]
LABELS = [""] if places == 1 else ["Save", "State"][:places]
bad = collections.OrderedDict(); tally = collections.Counter()

class Fault(Exception): pass

def world(seed):
    r = random.Random(seed); CLOCK.offset = 0.0; MIXED.clear(); CUT.update(left=None, dead=False, count=0); DROP.update(left=None, gone=False)
    base = root / f"w{seed}"; nas = base / "nas"; DROP["root"] = os.path.normcase(os.path.abspath(nas)); nas.mkdir(parents=True); name = f"Game {seed}"
    trail = []; anc = {}; next_id = [0]; calm = [False]
    live_dir = lambda d, l: base / f"live{d.name}" / (f"card{l}" if l else "x") / "save"
    entry = {"Name": name}
    if policy: entry["ConflictPolicy"] = policy
    if vc: entry["VersionCount"] = vc
    if places == 1: entry.update({KEY[d.plat]: fwd(live_dir(d, "")) for d in devs})
    else: entry["Locations"] = [dict({"Type": l}, **{KEY[d.plat]: fwd(live_dir(d, l)) for d in devs}) for l in LABELS]
    conf = {}
    for d in devs:
        (base / f"local{d.name}").mkdir()
        st = {"SharedConfig": False, "DeviceName": d.name, "DeviceNames": {d.plat: d.name}, "KeepInStep": False, "BackupRoots": {d.plat: fwd(nas)}, "FallbackRoots": {d.plat: fwd(base / f"local{d.name}")}}
        conf[d.name] = {"Settings": st, "Games": [dict(entry)]}
        real_reach = d.sm.__dict__.setdefault("_real_reach", d.sm.reachable)
        def reach(p, timeout=None, d=d):
            p = Path(p)
            if d.offline and (p == nas or nas in p.parents): return False
            return p.exists()
        d.offline = False; d.sm.reachable = reach
        d.sm.prompt_choice = lambda *a: None
        d.sm.ask = lambda *a: ""
    isold = lambda d: d.old
    nas_game = lambda: devs[0].sm.game_dir(nas, name)
    local_game = lambda d: devs[0].sm.game_dir(base / f"local{d.name}", name)
    split_ids = lambda folder: tuple(ident({k[len(l) + 1:] if l else k: v for k, v in rd(folder).items() if not l or k.startswith(l + "/")}) for l in LABELS)
    def live(d): return tuple(ident(rd(live_dir(d, l))) for l in LABELS)
    out = {d.name: set() for d in devs}
    def nas_now():
        g = nas_game(); 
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
        for g in [nas_game()] + [local_game(d) for d in devs]:
            for f in [g / "Current"] + ([v for v in (g / "Versions").iterdir() if v.is_dir() and not v.name.endswith(".partial")] if (g / "Versions").is_dir() else []):
                if f.is_dir():
                    for l, i in zip(LABELS, split_ids(f)):
                        if i: s.add((l, i))
        return s
    A = lambda i: anc.setdefault(i, {i})
    before = {}
    def note(text): trail.append(text)
    def fault(kind, text):
        raise Fault(kind, text)
    kept = set(); nas_valid = [None]
    def desc(new, old):              # may `new` take the place of `old` without a question?
        return old is None or new == old or old in A(new)
    def check(d, op, L0, authorised=False, played=False, cut=False):
        nonlocal kept
        # 1 live saves
        for e in devs:
            for l, a, b in zip(LABELS, L0[e.name], live(e)):
                if a == b or l in out[e.name]: continue
                if str(b).startswith("MIX") and b not in anc:
                    if cut and e is d:
                        anc[b] = set(A(a)) | {b} if a else {b}
                        for i in list(anc):
                            if a and a in anc[i] and i != a and not str(i).startswith("MIX"): anc[i].add(b)
                            if not a: anc[i].add(b)
                        continue
                    fault("MIXED LIVE", f"{e.name} {l}: {a} -> {b} = {rd(live_dir(e, l))}")
                if e is not d: fault("OTHER DEVICE'S LIVE CHANGED", f"{e.name}")
                if played or authorised: continue
                if a is not None and b is None: fault("LIVE REMOVED", f"{e.name} {l}: {a} -> nothing")
                if not desc(b, a): fault("LIVE REPLACED UNASKED", f"{e.name} {l}: {a} -> {b} (anc {sorted(A(b), key=str)})")
        # 2 the NAS copy
        n = nas_now()
        if n and n[1] and not n[2]:
            ids = n[0]
            if nas_valid[0] and not authorised:
                for l, a, b in zip(LABELS, nas_valid[0], ids):
                    if a != b and not desc(b, a): fault("NAS REPLACED UNASKED", f"{l}: {a} -> {b} by {d.name} (anc {sorted(A(b), key=str)})")
            for l, i in zip(LABELS, ids):
                if str(i).startswith("MIX") and i not in anc: fault("MIXED NAS", f"{l}: {rd(nas_game() / 'Current')}")
            nas_valid[0] = ids
        elif n and not n[1] and not n[2] and not cut:
            fault("NAS RECORD WRONG", f"{n} {devs[0].sm.read_meta(nas_game())}")
        # 3 nothing is lost
        now = stored(); gone = {x for x in kept - now if not str(x[1]).startswith("MIX")}
        if gone and not played and not vc: fault("COPY LOST", f"{gone}")
        kept = now
    def quietly(f, *a, **k):
        o = io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o): return f(*a, **k)
    def game(d): return conf[d.name]["Games"][0]
    def exists(d): return any(i is not None for i in live(d))
    def play(d):
        L0 = {e.name: live(e) for e in devs}
        ls = [l for l in LABELS if l not in out[d.name]]
        if not ls: return
        todo = r.sample(ls, r.randint(1, len(ls))) if exists(d) else ls
        for l in todo:
            next_id[0] += 1; i = str(next_id[0]); old = dict(zip(LABELS, live(d)))[l]
            anc[i] = {i} | (set(A(old)) if old else set())
            p = live_dir(d, l); shutil.rmtree(p, ignore_errors=True); CLOCK.offset += 5
            skew = 0
            for n, t in files_of(i).items():
                q = p / n; q.parent.mkdir(parents=True, exist_ok=True); q.write_text(t); os.utime(q, (CLOCK.now() + skew,) * 2)
        note(f"{d.name} plays {todo}: {live(d)}")
        check(d, "play", L0, played=True)
    def one(d, op, f, authorised=False, cut=None):
        L0 = {e.name: live(e) for e in devs}
        CUT.update(left=cut, dead=False, count=0, where="")
        was_cut = False; result = None
        if drops and not calm[0] and r.random() < .35 and op in ("after game", "backup", "sync", "syncall", "launch"): DROP.update(left=int(r.expovariate(1 / 60)), gone=False, kind=r.randint(0, 1))
        try: result = quietly(f)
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
        check(d, op, L0, authorised, cut=was_cut)
        CLOCK.offset += r.choice((3, 60, 600, 4000, 9000)) if not was_cut else r.choice((60, 600, 9000, 30000))
        return result
    ns = argparse.Namespace
    def supersede(d, winner, losers):            # you chose: from now on the winner counts as the newer of them
        for l, w, *ls in zip(LABELS, winner, *losers):
            for x in ls:
                if x and w and x != w: A(w).update(A(x))
    def op_exit(d, cut=None): return one(d, "after game", lambda: d.sm.post_game_backup(game(d), conf[d.name]["Settings"], d.plat, d.name), cut=cut)
    def op_backup(d, cut=None):
        N = nas_now()
        if N and exists(d) and d.sm.get_base(d.name, name) is None: supersede(d, live(d), [N[0]])      # known: no history here
        return one(d, "backup", lambda: d.sm.cmd_backup(ns(game=name, skip=[], platform=None, force_nas=False, dry_run=False), conf[d.name], d.plat), cut=cut)
    def op_sync(d, cut=None): return one(d, "sync", lambda: d.sm.cmd_sync(ns(), conf[d.name], d.plat), cut=cut)
    def op_syncall(d, cut=None): return one(d, "syncall", lambda: d.sm.cmd_syncall(ns(yes=True, only="", skip="", preview=False), conf[d.name], d.plat), cut=cut)
    def op_launch(d, cut=None, pick=None):
        picked = []
        def before():
            sm, st = d.sm, conf[d.name]["Settings"]; g = game(d); lg = local_game(d)
            if (lg / "Current").exists():
                sm.renew_before_sending(g, st, d.plat, d.name)
                sm.push_to_nas(name, lg, nas_game(), d.name)
            def choose(title, message, labels):
                if pick is None: return None
                l, n = live(d), split_ids(nas_game() / "Current"); picked.append(1)
                if pick < 2: supersede(d, n if pick == 0 else l, [l if pick == 0 else n])
                return pick
            sm.prompt_choice = choose
            try: return sm.pre_launch_check(g, st, d.plat, d.name)
            finally: sm.prompt_choice = lambda *a: None
        if d.offline: return
        L, N = live(d), nas_now()
        if N and exists(d) and d.sm.get_base(d.name, name) is None:       # known: no history and newer here = kept (as in 15.8.1)
            def known():
                x = before()
                if d.sm.get_base(d.name, name) and live(d) == L: supersede(d, L, [N[0]])
                return x
            return one(d, "launch (first time)", known, cut=None)
        if pick is not None: return one(d, f"launch (answer {pick})", before, cut=None)
        return one(d, "launch", before, cut=cut)
    def op_settle(d):
        pick = r.choice(("mine", "nas")); asked = []
        if name not in d.sm.waiting_conflicts(d.name): return
        def f():
            def choose(g, det):
                asked.append(1); l, n = live(d), split_ids(nas_game() / "Current"); supersede(d, n if pick == "nas" else l, [l if pick == "nas" else n]); return pick
            return d.sm.settle_one(game(d), conf[d.name], d.plat, choose)
        return one(d, f"settle {pick}", f)
    def op_restore(d):
        if not exists(d): return
        yes = r.random() < .5; L = live(d); N = nas_now()
        def f():
            sm = d.sm; g = game(d)
            roots = [("Main", nas)] * (not d.offline) + [("Local", base / f"local{d.name}")]
            pts = sm.collect_restore_points(g, roots)
            pts = [p for p in pts if not any(str(i).startswith("MIX") for i in split_ids(p["path"]))]
            if not pts: return "none"
            k = r.randrange(len(pts)); allp = sm.collect_restore_points(g, roots); k = next(i for i, p in enumerate(allp) if p["path"] == pts[k]["path"])
            want = split_ids(allp[k]["path"])
            if d.old or yes: 
                eff = tuple(w if w else l for w, l in zip(want, L)); supersede(d, eff, [L] + ([N[0]] if N else []))
            def ask(q):
                if q.startswith("Choose restore point"): return str(k + 1)
                if q.startswith("Also delete"): return "y"
                if q.startswith("Type YES"): return "YES"
                if q.startswith("Use the save you restored"): return "y" if yes else "n"
                return ""
            sm.ask = ask
            try: return sm.cmd_restore(ns(game=name), conf[d.name], d.plat), want
            finally: sm.ask = lambda *a: ""
        L0 = L
        return one(d, f"RESTORE (others too: {yes})", f, authorised=True)
    def op_undo(d):
        L = live(d)
        def f(): return d.sm.undo_last_restore(game(d), conf[d.name], d.plat, lambda *a: True)
        x = one(d, "UNDO", f, authorised=True); supersede(d, live(d), [L]); return x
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
        if restores: ops += [(op_restore, 1), (op_undo, .5)]
        if outs: ops += [(op_card, 1.5)]
        for _ in range(steps):
            d = r.choice(devs); op = r.choices([o for o, _ in ops], [w for _, w in ops])[0]
            d.offline = offline and r.random() < .2 and op in (op_exit, op_backup, op_syncall, op_sync, op_restore, op_undo)
            cut = r.randint(0, 30) if cuts and r.random() < .25 and op in (op_exit, op_sync, op_syncall, op_launch, op_backup) else None
            if op == "launchpick": op_launch(d, pick=r.choice((0, 1)))
            elif cut is not None: op(d, cut=cut)
            else: op(d)
            d.offline = False
            if op is op_syncall and cut is None and not any(l in out[d.name] for l in LABELS):
                n = nas_now(); L = live(d)
                if n and not n[2] and n[0] != L and name not in d.sm.waiting_conflicts(d.name) and trail[-1].find("OFFLINE") < 0:
                    if trail[-1].find("CUT") < 0 and trail[-1].find("NAS GONE") < 0: tally["stall"] += 1; fault("STALL: Sync all did nothing and nobody says", f"{d.name} live {L} nas {n}")
                w = d.sm.waiting_conflicts(d.name).get(name)
                if w and n and all(a == b or (a and b and (a in A(b))) for a, b in zip(L, n[0])) and not any("RESTORE" in t or "UNDO" in t for t in trail):
                    tally["false conflict"] += 1
                    if "strict" in sys.argv: fault("FALSE CONFLICT", f"{d.name} live {L} nas {n} {w}")
        # the end: everything on, all choices made, and the NAS stays
        calm[0] = True
        for d in devs:
            for l in list(out[d.name]): op_card(d)
        for round_ in range(5):
            for d in devs:
                CLOCK.offset += 9000; op_syncall(d); op_settle(d)
        for d in devs: CLOCK.offset += 9000; op_syncall(d); op_syncall(d)
        ends = {live(d) for d in devs if exists(d)} | {nas_now()[0] if nas_now() else None}
        ends |= {live(d) for d in devs}
        if len(ends) != 1 or any(d.sm.waiting_conflicts(d.name) and name in d.sm.waiting_conflicts(d.name) for d in devs):
            fault("NO AGREEMENT AT THE END", f"{[live(d) for d in devs]} nas {nas_now()} waits {[d.sm.load_conflicts(d.name).get(name) for d in devs]}")
        i = nas_now()
        ok = True
    except Fault as f:
        ok = False; bad.setdefault(f.args[0], []).append((seed, f.args[1], trail))
    except Exception as e:
        import traceback
        ok = False; bad.setdefault("CRASH " + type(e).__name__, []).append((seed, traceback.format_exc()[-900:], trail))
    if verbose: print("\n".join(trail)); print({k: v[0][1] for k, v in bad.items()})
    CUT.update(left=None, dead=False)
    real["rmtree"](base, ignore_errors=True)
    for d in devs:
        for f in (d.dir / "State").glob("*.json"): 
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
