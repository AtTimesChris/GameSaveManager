"""
Tests, builds and (only when asked) installs a version, and stops at the first step that fails (TODO 239: 14.8.19 was first
installed with two failing tests, because the steps were typed one after the other).
    python -B -I tools/release.py [--overlay Testing/<version>]                        test and build, nothing is installed
    python -B -I tools/release.py [--overlay Testing/<version>] --install [<folder>]   ... then Upgrade, and compare every installed file
    --out <folder>   where the package goes (default: the overlay, else the program folder)
    --again          replace a package of this version that is there already
    --again-installed   run the whole suite on the installed files as well, as it was before 16.0
The steps: 1 build the package in a temporary folder, and compare it with the files it was made of; 2 run the whole test suite on the files taken
out of that package, and look whether it still holds the tested files; 3 only now put the package in its place; 4 with --install: the installed
program's own Upgrade (it asks as always); 5 compare every installed file with the tested ones. Ends with code 0 only when every step went well.
16.0: the suite runs once (the user's yes): it copies the program files to a temporary folder anyway, so the same bytes give the same result.
Tests come from the overlay when it has a tests folder.
2027-01-02: from the working copy, --install "<the live folder>" installs there. The output is one line for each step; the full text of the steps is in last_release.txt
(git-ignored), the tests' own in tests/last_run.txt. What Upgrade printed is shown whole when it fails, and every line that says something did not go well is always shown.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MINE = re.compile(rb'^(NAS_IP|SHARE|SUBPATH|MOUNT_DIR|CRED_FILE)="[^"]*"', re.M)      # your own settings in the two NAS scripts: Upgrade keeps them

LOG = ROOT / "last_release.txt"                            # the full text of the last run
TROUBLE = re.compile(r"warning|could not|cannot|damaged|missing|not now|nothing was|on the NAS|older", re.I)      # lines of Upgrade that are always shown


class Stop(Exception):
    pass


def python(*words, **more):
    return subprocess.run([sys.executable, "-B", "-I", *map(str, words)], **more)


def kept(title, text):
    """The full text of a step goes to the file, not to the screen."""
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"== {title} ==\n{text.rstrip()}\n\n")

    return text


def quietly(title, command, **more):
    """Runs a step; its text goes to the file, and to the screen when it fails."""
    run = subprocess.run([str(word) for word in command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", **more)
    kept(title, run.stdout)

    if run.returncode:
        print(run.stdout.rstrip())

    return run


def suite(tests, folder, what):
    run = python(tests / "run_all.py", folder, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    lines = kept(f"Tests on {what}", run.stdout + run.stderr).splitlines()
    total = next((re.match(r"(\d+) passed, (\d+) failed", line) for line in reversed(lines) if re.match(r"\d+ passed, \d+ failed", line)), None)

    if run.returncode or not total or total.group(2) != "0" or total.group(1) == "0":
        print("\n".join(line for line in lines if not line.startswith("ok")) or run.stderr[-1500:])
        raise Stop(f"the tests on {what} did not all pass")

    print(f"Tests on {what}: {total.group(0)}", flush=True)


def content(path):
    """What must be the same: every byte, but for the kind of line ending, and your NAS address in the two NAS scripts."""
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return MINE.sub(rb'\1=""', data) if path.name in ("NasMount.sh", "NasAutoMount.sh") else data


def compare(tested, name_to_path, what):
    """Every tested file against the one that name_to_path gives for its name."""
    names = sorted(p.name for p in tested.iterdir())
    other = [name for name in names if not name_to_path(name).is_file() or content(name_to_path(name)) != content(tested / name)]

    if other or not names:
        raise Stop(f"these {what}: " + (", ".join(other) or "there are none"))

    return len(names)


def release(args):
    overlay = Path(args.overlay).resolve() if args.overlay else None
    tests = overlay / "tests" if overlay and (overlay / "tests" / "run_all.py").is_file() else ROOT / "tests"

    if overlay and not overlay.is_dir():
        raise Stop(f"{overlay} does not exist")

    with tempfile.TemporaryDirectory(prefix="gsm-release-") as temp:
        temp = Path(temp)
        (temp / "zip").mkdir()
        LOG.write_text("", encoding="utf-8")

        if quietly("Build", [sys.executable, "-B", "-I", ROOT / "tools" / "build_package.py", "--out", temp / "zip", *(["--overlay", overlay] if overlay else [])]).returncode:
            raise Stop("the package could not be built")

        package = next((temp / "zip").glob("*.zip"))
        target = (Path(args.out).resolve() if args.out else overlay or ROOT) / package.name

        if target.exists() and not args.again:
            raise Stop(f"{target} is there already (--again replaces it)")

        with zipfile.ZipFile(package) as archive:
            archive.extractall(temp / "files")

        files = temp / "files" / package.stem
        compare(files, lambda name: overlay / name if overlay and (overlay / name).is_file() else ROOT / name, "files in the package are not the ones it was made of")
        suite(tests, files, "the package")

        with zipfile.ZipFile(package) as archive:
            archive.extractall(temp / "again")

        compare(files, lambda name: temp / "again" / package.stem / name, "files in the package are not the tested ones any more")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(package, target)

        if target.read_bytes() != package.read_bytes():
            target.unlink()
            raise Stop(f"{target} was not written correctly")

        print(f"Package: {target}", flush=True)

        if args.install is None:
            print("Nothing was installed (--install does that).")
            return

        place = Path(args.install).resolve() if args.install else ROOT

        if not (place / "savemanager.py").is_file():
            raise Stop(f"there is no savemanager.py in {place}")

        command = [sys.executable, str(place / "savemanager.py"), "upgrade", str(target)]

        if sys.stdin and sys.stdin.isatty() and sys.stdout.isatty():    # you are sitting there: its question must be seen (on Windows "no input" says it is a screen too)
            run = subprocess.run(command, cwd=str(place))
        else:
            run = quietly(f"Upgrade of {place}", command, cwd=str(place), env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            print("".join(f"  {line.strip()}\n" for line in run.stdout.splitlines() if not run.returncode and TROUBLE.search(line)), end="")

        if run.returncode:
            raise Stop("Upgrade did not finish well (back: python savemanager.py upgrade --rollback)")

        count = compare(files, lambda name: place / name, "installed files are not the tested ones (was Upgrade cancelled?)")
        print(f"The installed files are the tested ones: all {count} compared.")

        if args.again_installed:
            suite(tests, place, "the installed files")

        print("Installed and tested.")


def main():
    parser = argparse.ArgumentParser(description="Test, build and install a version; stops at the first failure.")
    parser.add_argument("--overlay")
    parser.add_argument("--out")
    parser.add_argument("--install", nargs="?", const="")
    parser.add_argument("--again", action="store_true")
    parser.add_argument("--again-installed", action="store_true", help="run the suite on the installed files too")

    try:
        release(parser.parse_args())
    except Stop as problem:
        print(f"STOPPED: {problem}. Full text: {LOG}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
