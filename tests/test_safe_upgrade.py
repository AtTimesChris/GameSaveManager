"""15.9.34 checks: the safer Upgrade and rollback (TODO 306, first step). What and why (a copy of the program in a temporary folder, a made-up NAS; nothing real is touched).
Three files, so that they run side by side: checks 1 and 2 are in test_safe_upgrade_cuts.py, check 3 in test_safe_upgrade_back.py, the others here; upgrade_lab.py is what they share.
The worst that Upgrade can do is to leave a program that does not start: then no save is backed up, and upgrade --rollback does not start either. The installer copied savemanager.py first and
straight over the old file, and a file that is new in the version last. The made-up version 99.0 has a new file (zz_new.py) and does not start without it.
1     A power cut at every moment of the copying (a real process that is killed; a file that is being written is half there): the program starts every time, as the old version or as the whole new one.
2     After each of those cuts Upgrade can be run again and installs the whole new version.
3     The same for upgrade --rollback: it starts after a cut at every moment.
4     A file in the middle cannot be replaced: every file is as it was, the answer is an error, no temporary file stays, the other device is not offered the version, and --rollback does not
      find a kept copy of the version that is installed.
5     A new file that only the new version knows is damaged: refused before anything is copied. The same for an empty one.
6     The package is in Backups/Packages before the first program file changes, and on the NAS only after the last one. A cut-off package from an earlier try is replaced by the whole one.
7     --rollback passes over a kept version that is not whole (cut off, or a damaged file), says which, and puts the one before it back. When none is whole nothing changes.
8     Your settings in NasMount.sh and your own names in the title list stay; a title list that cannot be read is left as it is (it was replaced by the package's).
9     A title list that the package adds nothing to is not written.
10    The disk is full while the old version is being kept: nothing is installed and no half kept version stays.
11    A file that cannot be replaced or put back: Upgrade says which one and what to do.
12    Windows: Upgrade started from GameSaveManager.bat replaces that .bat too, and the window goes on to its next line.
13    A program file that is missing in the tested folder fails the suite (run_all.py), and its list is the program's own.
Found by the attacker in the first form of this change, or before it:
14    A cut in the middle, Upgrade again, then rollback: the old version comes back whole. The mix of that moment was kept as "the old version". The same with rollback right after the cut.
15    A damaged package of the same name in Backups/Packages whose zip can be opened (zlib.error, not BadZipFile) is replaced, and stops neither Upgrade nor the menu's look for a newer version.
16    A note in other letters in NasMount.sh stays, byte for byte, and stops nothing; half a sign in a title list leaves that list alone.
17    A program file that another program holds open: the sentence names the file, without the name of a temporary one.
18    A second Upgrade does not remove the temporary files of one that is busy, although they have the old dates of their sources; one from three hours ago is removed.
19    Rollback leaves titles that were added since the Upgrade.
20    Ctrl+C while files are replaced: all is put back and no kept copy of the installed version stays."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upgrade_lab import *
def go(d, source, answer="y", before=None):
    sm = load(d, d.parent.name); quiet(sm); builtins.input = lambda p="": answer; out = io.StringIO()
    if before: before(sm)
    with contextlib.redirect_stdout(out):
        code = sm.cmd_upgrade(argparse.Namespace(source=str(source) if source else None, rollback=source is None), sm.load_config(), "Windows")
    return code, out.getvalue(), sm
updates = lambda nas: [p.name for p in nas.rglob("GameSaveManager-v99.0.zip")]
kept = lambda d: sorted(p.name for p in (d / "Backups" / "Program versions").glob("*"))
def blocked(names):
    def patch(sm):
        real_replace, tries = sm.replace_retry, {}
        def no(a, b, *args, **k):
            b = Path(b); tries[b.name] = tries.get(b.name, 0) + (b.parent == sm.SCRIPT_DIR)
            if b.parent == sm.SCRIPT_DIR and b.name in names and names[b.name] <= tries[b.name]: raise PermissionError(13, "in use", str(b))
            return real_replace(a, b, *args, **k)
        sm.replace_retry = no
    return patch
def t4():
    d, nas = device("four"); before = program(d); code, out, sm = go(d, PACKAGE, before=blocked({"romm.py": 1})); after = program(d)
    return code == 1 and after == before and not updates(nas) and not kept(d) and "Everything is as it was" in out and "romm.py" in out, (code, out[-300:], [n for n in set(after) | set(before) if after.get(n) != before.get(n)], kept(d))
check("4 a file that cannot be replaced: everything as it was", t4)
def t5():
    said = []
    for n, body in (("a", "def broken(:\n"), ("b", "")):
        f = w / "make" / f"bad{n}"; shutil.copytree(new, f); (f / "zz_new.py").write_text(body); d, nas = device(f"five{n}"); before = program(d); code, out, sm = go(d, pack(f, f"bad{n}.zip"))
        said.append((code == 1 and "damaged" in out and program(d) == before and not kept(d), out[-200:]))
    return all(s[0] for s in said), said
check("5 a damaged new file is refused before anything is copied", t5)
def t6():
    d, nas = device("six"); seen = []; packages = d / "Backups" / "Packages"; packages.mkdir(parents=True); (packages / PACKAGE.name).write_bytes(PACKAGE.read_bytes()[:5000])
    def watch(sm):
        real = os.replace
        def look(a, b, **k):
            if Path(b).parent == sm.SCRIPT_DIR: seen.append(((packages / PACKAGE.name).read_bytes() == PACKAGE.read_bytes(), bool(updates(nas))))
            return real(a, b, **k)
        sm.os.replace = look; watch.real = real
    try: code, out, sm = go(d, PACKAGE, before=watch)
    finally: os.replace = watch.real
    return code == 0 and len(seen) == COUNT and set(seen) == {(True, False)} and updates(nas) != [], (code, set(seen), len(seen), COUNT, updates(nas), out[-200:])
check("6 the package is kept before, and shared after the copying", t6)
def t7():
    d, nas = device("seven"); root = d / "Backups" / "Program versions"; ok = root / "v98.0_a"
    for k, (n, files) in enumerate((("v98.0_a", {"savemanager.py": main.replace(VERSION, "98.0")}), ("v98.1_b", {"savemanager.py": "x = 1\n", "romm.py": "def (\n"}), ("v98.2_c", {"romm.py": "x = 1\n"}))):
        (root / n).mkdir(parents=True)
        for f, t in files.items(): (root / n / f).write_text(t, encoding="utf-8")
        os.utime(root / n, (1700000000 + k, 1700000000 + k))
    code, out, sm = go(d, None); v = version(d); first = code == 0 and v == "98.0" and "v98.1_b" in out and "v98.2_c" in out and "romm.py" in out
    shutil.rmtree(ok); before = program(d); code, out2, sm = go(d, None)
    return first and code == 1 and program(d) == before, (v, out, out2)
check("7 rollback passes over a kept version that is not whole", t7)
def t8():
    d, nas = device("eight"); f = w / "make" / "lists"; shutil.copytree(new, f); said = []
    (f / "SwitchTitles.json").write_text('{"A": "theirs", "B": "new"}'); (f / "Categories.json").write_text('{"X": "y"}'); (d / "SwitchTitles.json").write_text('{"A": "mine \u00e9"}', encoding="utf-8"); (d / "Categories.json").write_text('{"half')
    code, out, sm = go(d, pack(f, "GameSaveManager-v99.0.zip2.zip")); nm = (d / "NasMount.sh").read_text(); t = json.loads((d / "SwitchTitles.json").read_text(encoding="utf-8"))
    return code == 0 and nm == SETTINGS % ("1.2.3.4", "mine", "new") and t == {"A": "mine \u00e9", "B": "new"} and (d / "Categories.json").read_text() == '{"half' and "cannot be read" in out, (nm, t, out[-300:])
check("8 your settings and titles stay", t8)
def t9():
    d, nas = device("nine"); (d / "SwitchTitles.json").write_text('{"B":   "mine", "A": 1}'); before = (d / "SwitchTitles.json").read_bytes(); code, out, sm = go(d, w / "make" / "GameSaveManager-v99.0.zip2.zip")
    return code == 0 and (d / "SwitchTitles.json").read_bytes() == before, out[-200:]
check("9 a title list without news is not written", t9)
def t10():
    d, nas = device("ten"); before = program(d)
    def full(sm):
        real = sm.copy_atomic
        def no(a, b):
            if Path(b).name == "pcwatch.py": raise OSError(28, "No space left on device")
            return real(a, b)
        sm.copy_atomic = no
    code, out, sm = go(d, PACKAGE, before=full)
    return code == 1 and program(d) == before and not kept(d) and "Nothing was installed" in out, (code, out[-200:], kept(d))
check("10 a full disk while the old version is kept", t10)
def t11():
    d, nas = device("eleven"); code, out, sm = go(d, PACKAGE, before=blocked({"findsaves.py": 2, "romm.py": 1}))
    return code == 1 and "STOPPED HALFWAY" in out and "findsaves.py" in out and "rollback" in out and kept(d) and not updates(nas) and version(d) == VERSION, (code, out[-300:], kept(d))
check("11 a file that cannot be put back is named", t11)
def t12():
    if os.name != "nt": return True, "(Windows only)"
    d, nas = device("twelve"); z = w / "make" / "GameSaveManager-v99.0-bat.zip"
    old = f'@echo off\r\ncd /d "%~dp0"\r\n"{sys.executable}" -B -I "{w / "cut.py"}" "{tests}" "{d}" "{z}" 0\r\necho WENT ON\r\n'.encode(); (d / "GameSaveManager.bat").write_bytes(old)
    f = w / "make" / "bat"; shutil.copytree(new, f); (f / "GameSaveManager.bat").write_bytes(old + b"rem 99.0\r\n"); pack(f, z.name)
    r = subprocess.run(["cmd", "/c", str(d / "GameSaveManager.bat")], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env=env)
    return "WENT ON" in r.stdout and (d / "GameSaveManager.bat").read_bytes() == old + b"rem 99.0\r\n" and version(d) == "99.0", (r.returncode, r.stdout[-300:], r.stderr[-200:])
check("12 the running .bat is replaced", t12)
def t14():
    said = []
    for way in ("again", "at once"):
        d, nas = device(f"fourteen {way}"); before = program(d); r = run(w / "cut.py", tests, d, PACKAGE, COUNT * 2 + 9); mixed = program(d) != before
        a = run(w / "cut.py", tests, d, PACKAGE, 0) if way == "again" else None; v = version(d); b = run(w / "cut.py", tests, d, "back", 0); after = program(d)
        wrong = [n for n in before if after.get(n) != before[n]]; said.append((r.returncode == 9 and mixed and b.returncode == 0 and not wrong and v == ("99.0" if a else VERSION) and not (d / "State" / "upgrade-halfway.txt").exists(), v, wrong, b.stdout[-200:]))
        code, out, sm = go(d, PACKAGE); after = version(d); code2, out2, sm = go(d, None); said.append((code == code2 == 0 and after == "99.0" and version(d) == VERSION, out[-200:], out2[-200:]))
    return all(x[0] for x in said), said
check("14 a cut, Upgrade again, rollback: the old version is whole", t14)
def t15():
    d, nas = device("fifteen"); data = bytearray(PACKAGE.read_bytes()); packages = d / "Backups" / "Packages"; packages.mkdir(parents=True)
    with zipfile.ZipFile(PACKAGE) as a:
        for i in a.infolist(): data[i.header_offset + 30 + len(i.filename.encode())] = 0
    (packages / PACKAGE.name).write_bytes(data); sm = load(d, "fifteen0"); quiet(sm); listed_now = sm.package_versions(sm.load_config(), "Windows")
    code, out, sm = go(d, packages / PACKAGE.name, before=None); v = version(d); code2, out2, sm = go(d, PACKAGE)
    return code == 1 and "damaged" in out and v == VERSION and code2 == 0 and version(d) == "99.0" and (packages / PACKAGE.name).read_bytes() == PACKAGE.read_bytes(), (code, out[-200:], v, code2, out2[-200:], listed_now)
check("15 a damaged package that can be opened", t15)
def t16():
    d, nas = device("sixteen"); (d / "NasMount.sh").write_bytes(b'# caf\xe9\nNAS_IP="1.2.3.4"\nSHARE="m\xe9"\n'); (d / "SwitchTitles.json").write_bytes(b'{"A": "\\ud83c"}'); code, out, sm = go(d, w / "make" / "GameSaveManager-v99.0.zip2.zip")
    return code == 0 and b'SHARE="m\xe9"' in (d / "NasMount.sh").read_bytes() and (d / "SwitchTitles.json").read_bytes() == b'{"A": "\\ud83c"}' and version(d) == "99.0", (code, out[-300:])
check("16 other letters in NasMount.sh, half a sign in a title list", t16)
def t17():
    if os.name != "nt": return True, "(Windows only)"
    d, nas = device("seventeen"); before = program(d)
    with open(d / "CHANGES.txt"): code, out, sm = go(d, PACKAGE)
    last = out.split("Not installed:", 1)[-1]
    return code == 1 and program(d) == before and "CHANGES.txt is open in another program" in last and "gsm-part" not in last, last
check("17 a file that another program holds open", t17)
def t18():
    d, nas = device("eighteen"); busy = d / "romm.py.abc123.gsm-part"; busy.write_text("x"); os.utime(busy, (1600000000, 1600000000)); sm = load(d, "eighteen0"); quiet(sm)
    sm.put_program_files({"romm.py": new / "romm.py"}); stays = busy.exists(); real = sm.time.time
    try: sm.time.time = lambda: real() + 3 * 3600; sm.put_program_files({"romm.py": new / "romm.py"})
    finally: sm.time.time = real
    return stays and not busy.exists(), (stays, busy.exists())
check("18 temporary files of another Upgrade", t18)
def t19():
    d, nas = device("nineteen"); (d / "SwitchTitles.json").write_text('{"A": "1"}'); go(d, PACKAGE); (d / "SwitchTitles.json").write_text('{"A": "1", "B": "since"}'); code, out, sm = go(d, None)
    return code == 0 and version(d) == VERSION and "since" in (d / "SwitchTitles.json").read_text(), out[-200:]
check("19 rollback leaves titles added since", t19)
def t20():
    d, nas = device("twenty"); before = program(d)
    def stop(sm):
        real = sm.replace_retry
        def no(a, b, *args, **k):
            if Path(b) == sm.SCRIPT_DIR / "romm.py" and not no.done: no.done = True; raise KeyboardInterrupt
            return real(a, b, *args, **k)
        no.done = False; sm.replace_retry = no
    try: go(d, PACKAGE, before=stop); return False, "not stopped"
    except KeyboardInterrupt: return program(d) == before and not kept(d) and not (d / "State" / "upgrade-halfway.txt").exists(), kept(d)
check("20 Ctrl+C while files are replaced", t20)
def t13():
    t, p = w / "suite" / "tests", w / "suite" / "prog"; t.mkdir(parents=True); shutil.copytree(progdir, p); shutil.copy2(Path(tests) / "run_all.py", t)
    (t / "test_a.py").write_text('import sys, pathlib\np = pathlib.Path(sys.argv[1])\nprint("PASS 1" if (p / "zz_new.py").is_file() or not (p / "savemanager.py").read_text(encoding="utf-8").count("zz_new.py") else "FAIL 1 not copied")\n')
    good = run(t / "run_all.py", p); (p / "romm.py").unlink(); bad = run(t / "run_all.py", p); other = run(t / "run_all.py", new)
    return good.returncode == 0 and bad.returncode == 1 and "romm.py" in bad.stdout and other.returncode == 0, (good.stdout[-200:], bad.stdout[-200:], other.stdout[-200:])
check("13 a missing program file fails the suite", t13)
print("\n".join(res))
