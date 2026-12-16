"""TODO 281: the repository is public. The program files and the tests may hold no real network address, no Steam ID64 (other than
the base number every Steam id is counted from), and no Windows user folder other than made-up ones. Reads the files of the folder
the tests were started from (the repository), never anything else."""
import os, re, subprocess, sys
from pathlib import Path
res = []
def report(name, ok, detail=""): res.append(f"{'PASS' if ok else 'FAIL'} {name} {' / '.join(str(detail).split(chr(10)))[-600:]}")
repo = Path(__file__).resolve().parent.parent
try:
    tracked = subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True, text=True, timeout=30).stdout.split()
except OSError:
    tracked = []
files = [repo / n for n in tracked if n.endswith((".py", ".bat", ".sh")) or n in ("CHANGES.txt", "README.md")] or list(repo.glob("*.py")) + list((repo / "tests").glob("*.py"))
examples = {"192.168.1.50", "127.0.0.1", "0.0.0.0"}
found = []
for path in files:
    if path.name == "artwork.py" or not path.is_file():
        continue
    text = path.read_text(encoding="utf-8", errors="replace")
    for ip in re.findall(r"\b(?:10|100|172|192)\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", text):
        if ip not in examples:
            found.append(f"{path.name}: address {ip}")
    for sid in re.findall(r"\b7656119\d{10}\b", text):
        if sid != "76561197960265728":
            found.append(f"{path.name}: Steam id {sid[:7]}...")
    for account in re.findall(r"userdata(?:\\\\|\\|/)+(\d{5,})", text):              # 15.6.0: the short Steam number too
        if account not in ("12345678", "11111111", "22222222", "123456", "12345"):
            found.append(f"{path.name}: Steam account {account[:2]}...")
    for user in re.findall(r"[A-Za-z]:(?:\\\\|\\|/)+Users(?:\\\\|\\|/)+([A-Za-z0-9_.-]+)", text):
        if user.lower() not in ("me", "public", "default", "username", "user", "%s", "new", "you", "name"):
            found.append(f"{path.name}: user folder of '{user[:2]}...'")
report("1 no real address, Steam id or user folder in the program files and tests", files and not found, found[:10])
print("\n".join(res))
