"""
16.12  The user, 2027-01-02: a page with two saves should be as quick as it can be, for every large save and not only for PCSX2, and as certain as before. Zelda Tears of the Kingdom has 666
files, 24 of them say how far it is, and all were copied from the NAS for one look. Now a large backup has a list next to it (save-files.json): each file's fingerprint, and which files say how
far the game is. Made-up folders only: two devices, one NAS, a save of 120 pictures and three slots.
What and why:
1   SeenFile: says the size, date and fingerprint it was given, tells when it is opened (read_bytes, open), and is an ordinary file for everything else
2   A backup writes the list, with the slots as the files that say how far it is; a small save gets none; a list that does not fit its record, is damaged, or stands beside an upload that was cut
    off counts for nothing; a list that cannot be written stops no backup
3   Two saves on a page: the same answer word for word with the list as without it, and only what differs is opened on the NAS
4   A backup from before 16.12 gets its list at the next backup that finds nothing new, once; a local backup that is sent takes its list with it
5   A file on the NAS changed by hand, same size: the page may not see it, but choosing reads the files and refuses; nothing is changed
6   Furthest: the same answer as when every file is read from the NAS
7   A fetch with several files at a time that breaks off: nothing of the save here changed, no half copy is left
What should happen: as above."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linked_lab import *
import struct
from pathlib import Path
sys.path.insert(0, str(progdir)); import saveread, solving
sm = Lab("notes").pc.sm
class swap:
    def __init__(self, thing, **new): self.thing, self.new = thing, new
    def __enter__(self): self.was = {k: getattr(self.thing, k) for k in self.new}; [setattr(self.thing, k, v) for k, v in self.new.items()]
    def __exit__(self, *a): [setattr(self.thing, k, v) for k, v in self.was.items()]
def slot(seconds, life=40): table = struct.pack("<4I", 0xE573F564, int(seconds), 0xFBE01DA1, life); return struct.pack("<4sII", b"\4\3\2\1", 0, 0x28 + len(table)).ljust(0x28, b"\0") + table
def fill(folder, hours, pictures=120, mark=""):
    for i in range(pictures): p = folder / f"album{i % 4}" / f"{i:03}.jpg"; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(f"picture {i}{mark if i < 5 else ''}".encode() * 20)
    for n, h in enumerate(hours): p = folder / f"slot_{n:02}" / "progress.sav"; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(slot(h * 3600))
class Two:
    """A PC and a Deck by name only, one program."""
    def __init__(self, name):
        self.base = w / name; self.nas = self.base / "nas"; self.nas.mkdir(parents=True)
    def of(self, who):
        (self.base / f"local{who}").mkdir(exist_ok=True); game = {"Name": "Big", "Source": fwd(self.base / who), "Platform": "PC"}
        return game, {"Settings": {"BackupRoots": {"Windows": fwd(self.nas)}, "FallbackRoots": {"Windows": fwd(self.base / f"local{who}")}, "DeviceNames": {"Windows": self.base.name + who}}, "Games": [game]}
    def backup(self, who, root=None): game, c = self.of(who); root = Path(root or self.nas); return hush(sm.backup_one_game, game, c["Settings"], "Windows", root, self.base.name + who, False, root != self.nas, True, False)
    @property
    def folder(self): return sm.game_dir(self.nas, "Big")
    def look(self, who, **more): game, c = self.of(who); return solving.look(sm, c, "Windows", "choice Big")
    def apart(self):
        """In step once, then both played."""
        fill(self.base / "PC", [5, 6, 7]); self.backup("PC"); shutil.copytree(self.base / "PC", self.base / "Deck"); self.backup("Deck")
        fill(self.base / "Deck", [5, 6, 9], mark=" of the Deck"); self.backup("Deck"); fill(self.base / "PC", [5, 8, 7]); [os.utime(p, (time.time() + 100,) * 2) for p in self.base.glob("PC/*/*")]; return self
def opens(under, work):
    """(the answer, which files under this folder were opened)"""
    import builtins; seen, real, plain = [], io.open, shutil.copyfile
    def count(path, *a, **k):
        if not isinstance(path, int) and str(os.fspath(path)).startswith(str(under)): seen.append(Path(os.fspath(path)).relative_to(under).as_posix())
        return real(path, *a, **k)
    with swap(io, open=count), swap(builtins, open=count): return work(), seen

def t1():
    p = w / "t1.bin"; p.write_bytes(b"abc"); told = []; stat = os.stat(__file__); one = sm.seen_file(p, seen=stat, sha="f" * 64, told=told.append, called="x")
    first = one.stat() is stat and sm.file_hash(one) == "f" * 64 and told == []; one.read_bytes(); open(one).close(); plain = sm.seen_file(p)
    return first and told == ["x", "x"] and plain.stat().st_size == 3 and sm.file_hash(plain) == sm.file_hash(p) and plain == p and (one.parent / "y").stat and one.parent.stat().st_size == p.parent.stat().st_size, told
check("1 a file of which something is known", t1)
def t2():
    lab = Two("t2"); fill(lab.base / "PC", [5, 6, 7]); lab.backup("PC"); meta = sm.read_meta(lab.folder); files, progress = sm.files_noted(lab.folder, meta); note = lab.folder / sm.FILES_NOTE; text = note.read_text()
    good = len(files) == 123 and progress == {f"slot_0{n}/progress.sav" for n in range(3)} and all(sm.file_hash(lab.folder / "Current" / n) == sha for n, (sha, _) in files.items()); none = ({}, None); bad = []
    bad.append(sm.files_noted(lab.folder, dict(meta, digest="0" * 64)) == none); marker = lab.folder / sm.PUSH_MARKER; marker.write_text("{}"); bad.append(sm.files_noted(lab.folder, meta) == none); marker.unlink()
    for broken in ("", "[]", text[:200], text.replace('"format": 1', '"format": 2'), text.replace("slot_01", "slot_09")): note.write_text(broken); bad.append(sm.files_noted(lab.folder, meta) == none)
    small = Two("t2b"); fill(small.base / "PC", [5], 3); small.backup("PC"); real = sm.write_json_atomic
    def shut(path, *a, **k):
        if Path(path).name == sm.FILES_NOTE: raise OSError("no room")
        return real(path, *a, **k)
    (lab.base / "PC" / "album0" / "000.jpg").write_text("new")
    with swap(sm, write_json_atomic=shut): done = lab.backup("PC")
    return good and all(bad) and not (small.folder / sm.FILES_NOTE).exists() and done == "backed_up" and sm.files_noted(lab.folder, sm.read_meta(lab.folder)) == none, (len(files), progress, bad, done)
check("2 the list next to a backup", t2)
def t3():
    lab = Two("t3").apart(); quick, few = opens(lab.folder / "Current", lambda: lab.look("PC")); (lab.folder / sm.FILES_NOTE).unlink(); slow, all_of = opens(lab.folder / "Current", lambda: lab.look("PC"))
    return quick["state"] == "choose" and quick == slow and quick["token"] and quick["compare"]["different"] == 7 and len(quick["compare"]["slots"]) == 3 and set(few) <= {"slot_01/progress.sav", "slot_02/progress.sav"} and len(set(all_of)) == 123, (quick["state"], few, len(set(all_of)), [k for k in quick if quick[k] != slow[k]], (quick["compare"] or {}).get("different"))
check("3 the same page, little read", t3)
def t4():
    lab = Two("t4"); fill(lab.base / "PC", [5]); lab.backup("PC"); note = lab.folder / sm.FILES_NOTE; was = note.read_text(); note.unlink(); first = lab.backup("PC"); late = note.is_file() and note.read_text() == was; note.unlink(); lab.backup("PC"); once = not note.exists()
    game, c = lab.of("PC"); local = sm.get_roots(c["Settings"], "Windows")[1]; (lab.base / "PC" / "album1" / "001.jpg").write_text("new picture"); CLOCK.offset += 5; lab.backup("PC", local); sent = hush(sm.push_game, game, c["Settings"], sm.game_dir(local, "Big"), lab.folder, "t4PC")
    return first == "unchanged" and late and once and sent == "pushed" and len(sm.files_noted(lab.folder, sm.read_meta(lab.folder))[0]) == 121, (first, late, once, sent)
check("4 an older backup, and one that is sent", t4)
def t5():
    lab = Two("t5").apart(); page = lab.look("PC"); p = lab.folder / "Current" / "album2" / "050.jpg"; old = p.read_bytes(); p.write_bytes(b"X" * len(old)); sm._HASH_CACHE.clear(); before = sm.folder_digest(sm.list_files(lab.base / "PC", [], []))
    game, c = lab.of("PC"); answer = hush(solving.choose, sm, c, "Windows", "choice Big", "theirs", page["token"]); return page["state"] == "choose" and not answer["ok"] and answer["result"] == "changed" and sm.folder_digest(sm.list_files(lab.base / "PC", [], [])) == before, answer
check("5 choosing reads the files", t5)
def t6():
    out = []
    for name, here, there, want in (("t6a", [5, 6, 7], [5, 6, 9], "nas"), ("t6b", [5, 8, 7], [5, 6, 9], None), ("t6c", [5, 6, 9], [5, 6, 7], "mine")):
        lab = Two(name); fill(lab.base / "Deck", there); lab.backup("Deck"); fill(lab.base / "PC", here); game = lab.of("PC")[0]; mine, nas = (sm.list_files(f, [], []) for f in (lab.base / "PC", lab.folder / "Current"))
        sm._HASH_CACHE.clear(); got = sm.furthest_side(game, mine, nas, lab.folder, "Deck")
        with swap(sm, as_here=lambda files, here: dict(files)): plain = sm.furthest_side(game, mine, nas, lab.folder, "Deck")
        out.append((got == plain and got[0] == want, got))
    return all(ok for ok, _ in out), out
check("6 the furthest save", t6)
def t7():
    lab = Two("t7"); fill(lab.base / "Deck", [9]); fill(lab.base / "PC", [5], mark=" here"); game, c = lab.of("PC"); save = sm.get_save_set(game, c["Settings"], "Windows"); before = sm.folder_digest(sm.list_files(lab.base / "PC", [], [])); there = sm.list_files(lab.base / "Deck", [], []); real = sm.copy_whole; around = set(lab.base.rglob("*"))
    def breaks(a, b):
        time.sleep(0.02)
        if a.name == "060.jpg": raise OSError("the NAS went away")
        return real(a, b)
    wanted = [(n, p, save.target(n)) for n, p in there.items()]
    with swap(sm, copy_whole=breaks):
        try: sm.bring_here(wanted, save); error = ""
        except OSError as e: error = str(e)
    same = sm.folder_digest(sm.list_files(lab.base / "PC", [], [])) == before and set(lab.base.rglob("*")) == around; ready, folders = sm.bring_here(wanted, save); right = all(copy.read_bytes() == there[n].read_bytes() for n, _, copy in ready) and [n for n, *_ in ready] == list(there)
    for f in folders: shutil.rmtree(f)
    return error == "the NAS went away" and same and right, (error, same, right)
check("7 a fetch that breaks off", t7)
print("\n".join(res))
