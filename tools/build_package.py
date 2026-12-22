"""
Builds GameSaveManager-v<version>.zip from the program files, the same way every time.
    python -B -I tools/build_package.py [--overlay Testing/<version>] [--out <folder>]
Files come from the program folder (the folder above tools/); a file that also exists in --overlay is taken from
there instead (the tested copy of a planned version). Before anything is written it checks that every file of
PROGRAM_FILES is present, the .sh files have Unix line endings, every .py compiles, and the top entry of CHANGES.txt
is this version. A git worktree fails the first two: the guide and the two NAS scripts are not in git.
The zip holds program files only: never Games.json, MyIDs.json, State, Logs or Backups.
"""
import argparse, re, sys, zipfile
from pathlib import Path

def names(source, constant):
    found = re.search(constant + r"\s*=\s*\[(.*?)\]", source, re.S)
    return re.findall(r'"([^"]+)"', found.group(1)) if found else []

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--overlay")
    parser.add_argument("--out")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    overlay = Path(args.overlay).resolve() if args.overlay else None
    pick = lambda name: overlay / name if overlay and (overlay / name).is_file() else root / name
    source = pick("savemanager.py").read_text(encoding="utf-8")
    version = re.search(r'__version__\s*=\s*"([^"]+)"', source).group(1)
    wanted = names(source, "PROGRAM_FILES")
    files = [n for n in wanted if pick(n).is_file()]
    problems = [f"required file missing: {n}" for n in names(source, "REQUIRED_FILES") if n not in files]
    problems += [f"program file missing: {n} (not in git? copy it from the program folder into {overlay or root})"      # TODO 328
                 for n in wanted if n not in files and f"required file missing: {n}" not in problems]
    problems += [f"{n} has Windows line endings, the Deck cannot run it: save it with Unix endings (LF)"
                 for n in files if n.endswith(".sh") and b"\r" in pick(n).read_bytes()]
    private = ("games.json", "myids.json", "romm.json", "steammatches.json", "state", "logs", "backups")      # TODO 280: never your data
    problems += [f"{n} is your own data and never goes into a package" for n in files
                 if n.replace("\\", "/").split("/")[0].lower() in private or n.lower().endswith((".bak", ".log"))]

    for name in files:
        if name.endswith(".py"):
            try:
                compile(pick(name).read_text(encoding="utf-8-sig"), name, "exec")
            except SyntaxError as error:
                problems.append(f"{name} does not compile: {error}")

    top = re.search(r"^(\d+\.\d+(?:\.\d+)*)\b", pick("CHANGES.txt").read_text(encoding="utf-8"), re.M)

    if not top or top.group(1) != version:
        problems.append(f"CHANGES.txt starts with {top.group(1) if top else 'no version'}, the program is {version}")

    if problems:
        print("Not built:\n  " + "\n  ".join(problems))
        return 1

    out = Path(args.out).resolve() if args.out else (overlay or root)
    target = out / f"GameSaveManager-v{version}.zip"
    folder = f"GameSaveManager-v{version}"

    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(files):
            archive.write(pick(name), f"{folder}/{name}")

    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None

    taken = [n for n in files if overlay and (overlay / n).is_file()]
    print(f"Built {target}\n  {len(files)} files: {', '.join(sorted(files))}\n  from the overlay: {', '.join(taken) or '-'}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
