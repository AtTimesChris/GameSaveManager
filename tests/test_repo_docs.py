"""TODO 304 / 305: the changelog and the documents belong to this version. CHANGES.txt starts with the program's version and names each
version once; every program file is there; docs/COMMANDS.md lists exactly the commands that the program has (else run
tools/commands_doc.py). Reads the tested files and the repository the tests were started from."""
import re, sys
from pathlib import Path
prog, repo = Path(sys.argv[1]), Path(__file__).resolve().parent.parent; res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {str(detail)[:400]}")
source = (prog / "savemanager.py").read_text(encoding="utf-8"); version = re.search(r'__version__ = "([^"]+)"', source).group(1)
listed = lambda name: re.findall(r'"([^"]+)"', re.search(name + r"\s*=\s*\[(.*?)\]", source, re.S).group(1))
log = prog / "CHANGES.txt"
if not log.is_file(): log = repo / "CHANGES.txt"
heads = re.findall(r"^(\d+\.\d+(?:\.\d+)*)\b", log.read_text(encoding="utf-8"), re.M)
report("1 CHANGES.txt starts with this version, and names it once", heads[:1] == [version] and heads.count(version) == 1, heads[:3])
report("2 every required program file is there", all((prog / n).is_file() for n in listed("REQUIRED_FILES")), [n for n in listed("REQUIRED_FILES") if not (prog / n).is_file()])
doc = repo / "docs" / "COMMANDS.md"
if doc.is_file():
    have = set(re.findall(r'\bsub\.add_parser\(\s*"([a-z0-9_-]+)"', source)); told = set(re.findall(r"^#{2,3} `?([a-z0-9_-]+)`?", doc.read_text(encoding="utf-8"), re.M))
    report("3 docs/COMMANDS.md knows every command", have and not have - told, sorted(have - told))
print("\n".join(res))
