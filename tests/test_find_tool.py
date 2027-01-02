"""tools/find.py on a made-up program of two files: it must print the right function and nothing else of the file, or reading the files would be safer.
What is tested, and what should happen:
1     The whole function with its decorator, and not the one after it.
2     Its callers: the function they stand in and the line, in every program file, also when it is handed on as a value; not the function itself, a comment or a file that is no program file.
3     The test files that name it, with their lines.
4     Class.method and file.py:name choose one of several; without that more than three of one name are only listed.
5     A name that does not exist: code 1, and names that look like it.
6     --brief: no code. More than 25 callers are cut short and counted; --all shows them.
7     On the real program every name of a function at the top of savemanager.py that is asked for is found."""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fresh
from pathlib import Path
prog, work = Path(sys.argv[1]), sys.argv[2]; fresh(work); w = Path(work) / "made up"; (w / "tests").mkdir(parents=True); res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {'' if ok else ' / '.join(str(detail).splitlines())[:700]}")
tool = Path(__file__).resolve().parent.parent / "tools" / "find.py"
def find(*words, root=w):
    r = subprocess.run([sys.executable, "-B", "-I", str(tool), *words, "--root", str(root)], capture_output=True, text=True, encoding="utf-8", timeout=120, stdin=subprocess.DEVNULL); return r.returncode, r.stdout + r.stderr
(w / "savemanager.py").write_text('PROGRAM_FILES = ["savemanager.py", "other.py"]\nimport other\n\n@other.mark\ndef keep(x):\n    """Keeps x."""\n    return x + 1    # the end of keep\n\ndef after():\n    return keep(1)    # keep again\n\nTABLE = {"k": keep}\n'
                                  + "".join(f"def many{n}(): return other.lots()\n" for n in range(30)))
(w / "other.py").write_text("class A:\n    def go(self): return 'A goes'\nclass B:\n    def go(self): return 'B goes'\n    def turn(self, sm):\n        # keep this\n        return sm.keep(2)\nclass C:\n    def go(self): pass\ndef go(): pass\ndef mark(f): return f\ndef lots(): pass\n")
(w / "stranger.py").write_text("keep(3)\n"); (w / "tests" / "test_a.py").write_text("x\nkeep(1)\nkeeper\n")
c, t = find("keep"); report("1 the function, whole, and nothing else of the file", c == 0 and "savemanager.py:4-7  keep" in t and "@other.mark\ndef keep(x):" in t and "the end of keep" in t and "def after" not in t, t)
report("2 the callers, with function and line", "Callers: 3\n" in t and "savemanager.py  after  10\n" in t and "savemanager.py  (the file itself)  12\n" in t and "other.py  B.turn  7\n" in t and "stranger" not in t, t)
report("3 the tests that name it", "Tests: 1\n  test_a.py  2\n" in t, t)
(c, t), (c2, t2), (c3, t3) = find("go"), find("B.go"), find("other.py:go")
report("4 several of one name", c == c2 == c3 == 0 and "4 of that name" in t and "goes" not in t and "B goes" in t2 and "A goes" not in t2 and "4 of that name" in t3, (t, t2, t3))
c, t = find("kepe"); report("5 a name that does not exist", c == 1 and "not found" in t and "keep" in t, t)
(c, t), (c2, t2), (c3, t3) = find("keep", "--brief"), find("lots"), find("lots", "--all")
report("6 short, and cut short", "the end of keep" not in t and "Keeps x." in t and "Callers: 30" in t2 and "and 5 more" in t2 and "many29" not in t2 and "many29" in t3, (t, t2))
c, t = find("game_dir", "nas_dir", "cmd_upgrade", "--brief", root=prog); report("7 the real program", c == 0 and t.count("== savemanager.py:") == 3, t)
print("\n".join(res))
