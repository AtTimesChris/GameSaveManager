"""16.0 checks: after the yes on the Deck the whole chain works (linking.py with instep.py, both watchers, one NAS, one clock: tests/linked_lab.py; nothing real is touched).
What and why: the PC's two copies were linked, the Deck's were not, and there both programs had been played apart. The link must bring them together without one save lost or replaced unasked, and from then
on a play anywhere must reach both programs on both devices. In every check the save that was not chosen is still in a version, a backup or a safety copy.
1     Never apart: the Deck's emulator and recomp hold the same save. The link asks nothing. Then a play in each of the four programs in turn reaches all four and both entries on the NAS.
2     Played apart on the Deck, the recomp saved last: you are asked, and until then nothing of that game leaves the Deck and nothing is replaced there, however long the watchers look. The emulator's save
      (the older one) chosen: it goes on everywhere, and the next play in the recomp too.
3     Played apart, the recomp chosen, while the PC played meanwhile: the PC's play is not replaced unasked and not lost.
4     The recomp is open on the Deck at your yes: the link is made, its save is not touched, and when the game is closed the step follows by itself or you are asked.
      Linked on the PC and the recomp here never played: its empty folder is filled then, and not before.
5     A power cut while the first step copies: every save of before is still there, and the next look goes on or asks.
6     Both devices link the same new game at the same moment, each under its own Games.json: after the settings are joined there is one link with a place for each device and program.
7     The recomp keeps its save one folder deeper than its entry names: that folder is linked, a choice counts, and a play in each of the four programs reaches all four."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
def offers(d): d.instep; import linking; return linking, hush(linking.find, d.sm, d.conf(), d.plat)[0]
def link(d, *answers):
    linking, found = offers(d); left = list(answers); asked = []; d.sm.ask = lambda q="": asked.append(q) or (left.pop(0) if left else "")
    try: d.asks_here(lambda: hush(linking.link, d.sm, d.conf(), d.plat, found))
    finally: d.sm.ask = lambda *a: ""
    return found, asked
def shared(lab):
    """The Deck knows the PC's link, as after a sharing of the settings; its own two places are not in it."""
    pc, deck = (json.loads((d.dir / "Games.json").read_text()) for d in (lab.pc, lab.deck)); deck["Settings"]["StepGroups"] = pc["Settings"]["StepGroups"]; (lab.deck.dir / "Games.json").write_text(json.dumps(deck)); return lab
def t1():
    lab = Lab("one", link=False); found, asked = link(lab.deck); lab.quiet_time(300); out = []
    for dev, program, where in (("deck", "alphagame", "port"), ("deck", "ryujinx", "emu"), ("pc", "alphagame", "port"), ("pc", "lichii", "emu")):
        text = f"{dev}{where}"; getattr(lab, dev).session(program, where, text); lab.quiet_time(4200); out.append((text, lab.same(text), None if lab.same(text) else lab.now()))
    return len(found) == 1 and found[0]["sure"] and found[0]["state"] == "same" and not asked and all(o[1] for o in out), ([(f["sure"], f["state"], f["doubt"]) for f in found], asked, out)
check("1 linked on the Deck, then played in all four programs", t1)
def apart(tag):
    lab = Lab(tag, link=False); d = lab.deck; d.play("emu", "E"); d.play("port", "R"); return lab, d
def t2():
    lab, d = apart("two"); before = [lab.there(GAME), lab.there(PORT)]; found, asked = link(d); lab.quiet_time(4200); waits = list(d.waits()); still = d.both(), [lab.there(GAME), lab.there(PORT)], lab.pc.both(); hush(d.instep.choose, d.sm, d.conf()["Settings"], d.plat, "Alpha", next(c["name"] for c in found[0]["copies"] if "Recomp" not in c["name"])); lab.quiet_time(4200); all_e = lab.same("E"); kept = lab.kept("R")
    d.session("alphagame", "port", "on"); lab.quiet_time(4200)
    return found[0]["state"] == "different" and len(asked) == 1 and waits == ["Alpha"] and still == (["E", "R"], before, ["zero", "zero"]) and all_e and kept and lab.same("on"), (found[0]["state"], asked, waits, still, all_e, kept, lab.now())
check("2 played apart: asked, held, and the older save can be chosen", t2)
def t3():
    lab, d = apart("three"); p = lab.pc; p.session("lichii", "emu", "P"); found, _ = link(d); hush(d.instep.choose, d.sm, d.conf()["Settings"], d.plat, "Alpha", next(c["name"] for c in found[0]["copies"] if "Recomp" in c["name"])); lab.quiet_time(4200); n = lab.now()
    return n["PC"] == ["P", "P"] and n["Deck"] == ["R", "R"] and bool(d.waits() or p.waits()) and lab.kept("E"), n
check("3 played apart while the PC played too", t3)
def t4():
    lab, d = apart("four"); d.names.add("alphagame"); link(d); during = d.both(); d.play("port", "R2"); d.names.discard("alphagame"); lab.quiet_time(900); one = d.both(), list(d.waits())
    same = shared(Lab("fourb", link=False)); q = same.deck; shutil.rmtree(q.port); q.port.mkdir(); q.names.add("alphagame"); found, asked = link(q); mid = q.both(); q.names.discard("alphagame"); same.quiet_time(900)
    return during == ["E", "R"] and one == (["E", "R2"], ["Alpha"]) and mid == ["zero", "-"] and q.both() == ["zero", "zero"], (during, one, [f["state"] for f in found], mid, q.both(), q.notes())
check("4 the recomp is open at the yes", t4)
def t5():
    lab = shared(Lab("five", link=False)); d = lab.deck; lab.quiet_time(60); d.play("emu", "E"); shutil.rmtree(d.port); d.port.mkdir(); real, count = d.sm.copy_atomic, [0]
    def cut(*a, **k):
        count[0] += 1
        if count[0] == 2: raise Off()
        return real(*a, **k)
    d.sm.copy_atomic = cut
    try: link(d); fell = False
    except Off: fell = True
    d.sm.copy_atomic = real; d.sm.TURNS.clear(); half = read(d.port); lab.quiet_time(900); n = lab.now()
    return fell and len(half) == 1 and n["Deck"] == ["E", "E"] and not d.waits(), (fell, half, n)
check("5 a power cut in the first step", t5)
def t6():
    lab = Lab("six", link=False); p, d = lab.pc, lab.deck; book = json.loads((p.dir / "Games.json").read_text()); book["Settings"].pop("StepGroups"); (p.dir / "Games.json").write_text(json.dumps(book)); base = p.sm.load_config(); link(p); link(d); a, b = p.sm.load_config()["Settings"]["StepGroups"], d.sm.load_config()["Settings"]["StepGroups"]; clash = []
    joined = p.sm.merge3({}, {"StepGroups": a}, {"StepGroups": b}, [], clash)["StepGroups"]
    return len(joined) == 1 and sorted(k for c in joined[0]["Copies"] for k in c if k.startswith("Path")) == ["Path", "Path", "PathSteamDeck", "PathSteamDeck"] and not [c for c in clash if "Path" in str(c[0])], (joined, clash)
check("6 both devices link it at the same moment", t6)
class Deep(Lab):
    """The recomp keeps its save one folder deeper than the folder of its entry (save/user1), as Quiver's ports do."""
    def book(self, d): d.port = d.port / "user1"; return super().book(d)
    def there(self, name): g = self.pc.sm.game_dir(self.nas, name); return read(g / "Current").get("user1/a.sav" if name == PORT else "a.sav", "-").split("|")[0]
def t7():
    lab = Deep("seven", link=False); d = lab.deck; d.play("emu", "E"); d.play("port", "R"); found, asked = link(d); lab.quiet_time(4200); still = d.both(), lab.pc.both(), list(d.waits()); hush(d.instep.choose, d.sm, d.conf()["Settings"], d.plat, "Alpha", next(c["name"] for c in found[0]["copies"] if "Recomp" not in c["name"])); lab.quiet_time(4200); one = lab.now(); out = []
    for dev, program, where in (("deck", "alphagame", "port"), ("deck", "ryujinx", "emu"), ("pc", "alphagame", "port"), ("pc", "lichii", "emu")):
        text = f"{dev}{where}"; getattr(lab, dev).session(program, where, text); lab.quiet_time(4200); n = lab.now(); out.append((text, set(n["PC"] + n["Deck"]) == {text} and n["waits"] == [{}, {}], n))
    return Path(found[0]["copies"][1]["path"]).name == "user1" and still[0] == ["E", "R"] and still[2] == ["Alpha"] and one["PC"] + one["Deck"] == ["E"] * 4 and lab.kept("R") and all(o[1] for o in out), (still, one, [o for o in out if not o[1]] or out[-1])
check("7 the recomp keeps its save some folders deeper than its entry", t7)
finish()
