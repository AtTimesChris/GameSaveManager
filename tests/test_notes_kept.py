"""15.9.28 checks (TODO 35): your # note lines in Games.json stay when the program saves the file. What and why (made-up entries in a temporary folder): notes are allowed, but
every save from a menu removed them after a question, and sharing with the other device waited for that question. Now each note goes back before the entry it stood before.
1     Changing a value, adding, removing and moving entries: every note is there once, before its own entry; the note of a removed entry stands before what came after it.
2     A # inside a name or path is no note; notes at the very top, the very end and before a closing bracket stay there; two entries of one name keep their own notes.
3     Saving from a menu (edit_games_json): no question, the notes stay, the change is made, and saving again changes nothing.
4     A change of the other device comes in by itself, with the notes kept here; the copy on the NAS has no notes, and the other device gets none.
5     The file cannot be understood while the notes are put back: the change is saved without them, nothing else happens, and the copy from before has them."""
import contextlib, io, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, quiet, fresh
from pathlib import Path
progdir, work = sys.argv[1], sys.argv[2]
fresh(work); w = Path(work).resolve(); nas = w / "nas"; nas.mkdir(); res = []; D = {}
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[:700]}")
def check(name, test):
    try: report(name, *test())
    except Exception as error: report(name, False, f"{type(error).__name__}: {error}")
fwd = lambda p: str(p).replace("\\", "/")
TEXT = """# the very top
{
    "Settings": {
        "BackupRoots": {"Windows": "@NAS", "SteamDeck": "@NAS"}, "DeviceNames": {"Windows": "PC", "SteamDeck": "Deck"},
        # how many to keep
        "VersionCount": 15
        # last of the settings
    },
    "Games": [
        # my favourite
        {"Name": "Zelda #1", "Source": "C:/# saves/z",
         # the Deck has it on the card
         "SourceSteamDeck": "/z"},
        # sold it
        # really
        {"Source": "C:/m", "Name": "Mario"},
        # first of two
        {"Name": "Twin", "Source": "C:/t1"},
        # second of two
        {"Name": "Twin", "Source": "C:/t2"}
        # after all games
    ]
}
# the very end
""".replace("@NAS", fwd(nas))
for dev, plat in (("PC", "Windows"), ("Deck", "SteamDeck")):
    d = w / dev; d.mkdir(); [shutil.copy2(f, d) for f in Path(progdir).iterdir() if f.is_file() and f.name != "Games.json"]
    s = load(d, "tnotes" + dev); quiet(s); s.launched_by_steam = lambda: False; D[dev] = (s, plat)
sm, P = D["PC"]; asked = []; sm.ask = lambda q: asked.append(q) or "n"; here = w / "PC" / "Games.json"; there = w / "Deck" / "Games.json"
def hush(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
is_note = lambda l: l.lstrip().startswith("#")
notes = lambda text: [l.strip() for l in text.splitlines() if is_note(l)]
plain = lambda text: json.loads("\n".join(l for l in text.splitlines() if not is_note(l)))
def after(text, note):
    """The first line after this note that is no note, and the one after it when that is only a bracket."""
    lines = [l.strip() for l in text.splitlines()]; i = lines.index(note) + 1; rest = [l for l in lines[i:] if not l.startswith("#")]; return rest[1] if rest and rest[0] == "{" else rest[0] if rest else None
dump = lambda data: json.dumps(data, indent=4, ensure_ascii=False)
def t1():
    d = plain(TEXT); d["Games"] = [{"Name": "New"}, d["Games"][2], d["Games"][3], d["Games"][0]]; d["Settings"].update(VersionCount=9, Extra=1); out = sm.with_notes(TEXT, dump(d))
    got = {n: after(out, n) for n in ("# how many to keep", "# my favourite", "# the Deck has it on the card", "# sold it", "# after all games")}
    return plain(out) == d and sorted(notes(out)) == sorted(notes(TEXT)) and got == {"# how many to keep": '"VersionCount": 9,', "# my favourite": '"Name": "Zelda #1",', "# the Deck has it on the card": '"SourceSteamDeck": "/z"',
                                                                                    "# sold it": '"Name": "Twin",', "# after all games": "]"}, got
check("1 changed, added, removed and moved entries", t1)
def t2():
    out = sm.with_notes(TEXT, dump(plain(TEXT))); lines = out.splitlines(); twins = [lines[lines.index(f"        # {n} of two") + 3].strip() for n in ("first", "second")]
    return notes(out) == notes(TEXT) and lines[0] == "# the very top" and lines[-1] == "# the very end" and twins == ['"Source": "C:/t1"', '"Source": "C:/t2"'] and sm.with_notes(out, dump(plain(out))) == out, (twins, notes(out))
check("2 top, end, brackets, two of one name, a # in a path", t2)
def t3():
    here.write_text(TEXT, encoding="utf-8"); b = hush(sm.edit_games_json, lambda d: d["Games"][1].update(Source="C:/ü")); kept = b.read_text(encoding="utf-8"); one = here.read_text(encoding="utf-8"); hush(sm.edit_games_json, lambda d: None); two = here.read_text(encoding="utf-8")
    return b is not None and not asked and notes(one) == notes(TEXT) and plain(one)["Games"][1]["Source"] == "C:/ü" and one == two and kept == TEXT, (asked, notes(one))
check("3 saving from a menu asks nothing and keeps the notes", t3)
def share(dev): s, plat = D[dev]; return hush(s.share_settings, s.load_config()["Settings"], plat, interactive=False, quiet=True)
def t4():
    there.write_text(dump(plain(here.read_text(encoding="utf-8"))), encoding="utf-8"); share("PC"); share("Deck"); share("PC"); d = json.loads(there.read_text(encoding="utf-8")); d["Games"].append({"Name": "FromDeck", "SourceSteamDeck": "/f"}); d["Settings"]["VersionCount"] = 7; there.write_text(dump(d), encoding="utf-8")
    share("Deck"); r = share("PC"); t = here.read_text(encoding="utf-8"); shared = (sm.shared_folder(plain(t)["Settings"], P) / "Games.json").read_text(encoding="utf-8")
    return "Games.json" in r and not asked and notes(t) == notes(TEXT) and plain(t)["Games"][-1]["Name"] == "FromDeck" and plain(t)["Settings"]["VersionCount"] == 7 and not notes(shared) and not notes(there.read_text(encoding="utf-8")), (r, asked, notes(t))
check("4 the other device's change comes in by itself, the notes stay", t4)
def t5():
    here.write_text(TEXT, encoding="utf-8"); real = sm.json_places; sm.json_places = lambda text: 1 / 0
    try: b = hush(sm.edit_games_json, lambda d: d["Settings"].update(VersionCount=3))
    finally: sm.json_places = real
    return json.loads(here.read_text(encoding="utf-8"))["Settings"]["VersionCount"] == 3 and b.read_text(encoding="utf-8") == TEXT, b
check("5 a fault while the notes are put back never stops the saving", t5)
print("\n".join(res))
