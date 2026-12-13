"""
Tests, builds and (only when asked) installs a version, and stops at the first step that fails (TODO 239: 14.8.19 was first
installed with two failing tests, because the steps were typed one after the other).
    python -B -I tools/release.py [--overlay Testing/<version>]                        test and build, nothing is installed
    python -B -I tools/release.py [--overlay Testing/<version>] --install [<folder>]   ... then Upgrade, compare, test again
    --out <folder>   where the package goes (default: the overlay, else the program folder)
    --again          replace a package of this version that is there already
The steps: 1 build the package in a temporary folder; 2 run the whole test suite on the files taken out of that package; 3 only now
put the package in its place; 4 with --install: the installed program's own Upgrade (it asks as always); 5 compare every installed
program file with the package; 6 run the suite on the installed files. Ends with code 0 only when every step went well.
Tests come from the overlay when it has a tests folder.
"""
import argparse, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPARE = (".py", ".txt")                                   # .sh / .bat may get other line endings or keep your NAS address


class Stop(Exception):
    pass


def python(*words, **more):
    return subprocess.run([sys.executable, "-B", "-I", *map(str, words)], **more)


def suite(tests, folder, what):
    print(f"\n== Tests on {what} ==", flush=True)
    run = python(tests / "run_all.py", folder, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    lines = run.stdout.splitlines()
    total = next((re.match(r"(\d+) passed, (\d+) failed", line) for line in reversed(lines) if re.match(r"\d+ passed, \d+ failed", line)), None)

    if run.returncode or not total or total.group(2) != "0" or total.group(1) == "0":
        print("\n".join(line for line in lines if not line.startswith("ok")) or run.stderr[-1500:])
        raise Stop(f"the tests on {what} did not all pass")

    print(total.group(0))


def release(args):
    overlay = Path(args.overlay).resolve() if args.overlay else None
    tests = overlay / "tests" if overlay and (overlay / "tests" / "run_all.py").is_file() else ROOT / "tests"

    if overlay and not overlay.is_dir():
        raise Stop(f"{overlay} does not exist")

    with tempfile.TemporaryDirectory(prefix="gsm-release-") as temp:
        temp = Path(temp)
        (temp / "zip").mkdir()
        print("== Build ==", flush=True)

        if python(ROOT / "tools" / "build_package.py", "--out", temp / "zip", *(["--overlay", overlay] if overlay else [])).returncode:
            raise Stop("the package could not be built")

        package = next((temp / "zip").glob("*.zip"))
        target = (Path(args.out).resolve() if args.out else overlay or ROOT) / package.name

        if target.exists() and not args.again:
            raise Stop(f"{target} is there already (--again replaces it)")

        with zipfile.ZipFile(package) as archive:
            archive.extractall(temp / "files")

        files = temp / "files" / package.stem
        suite(tests, files, "the package")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(package, target)
        print(f"\nPackage: {target}")

        if args.install is None:
            print("Nothing was installed (--install does that).")
            return

        place = Path(args.install).resolve() if args.install else ROOT

        if not (place / "savemanager.py").is_file():
            raise Stop(f"there is no savemanager.py in {place}")

        print(f"\n== Upgrade of {place} ==", flush=True)

        if subprocess.run([sys.executable, str(place / "savemanager.py"), "upgrade", str(target)], cwd=str(place)).returncode:
            raise Stop("Upgrade did not finish well (back: python savemanager.py upgrade --rollback)")

        text = lambda path: path.read_bytes().replace(b"\r\n", b"\n")
        other = [p.name for p in sorted(files.iterdir()) if p.suffix in COMPARE
                 and (not (place / p.name).is_file() or text(place / p.name) != text(p))]

        if other:
            raise Stop("these installed files are not the tested ones (was Upgrade cancelled?): " + ", ".join(other))

        print("\nThe installed files are the tested ones.")
        suite(tests, place, "the installed files")
        print("\nInstalled and tested.")


def main():
    parser = argparse.ArgumentParser(description="Test, build and install a version; stops at the first failure.")
    parser.add_argument("--overlay")
    parser.add_argument("--out")
    parser.add_argument("--install", nargs="?", const="")
    parser.add_argument("--again", action="store_true")

    try:
        release(parser.parse_args())
    except Stop as problem:
        print(f"\nSTOPPED: {problem}.")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
