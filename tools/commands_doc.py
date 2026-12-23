"""
Writes docs/COMMANDS.md: every command of savemanager.py with its own help text (from `<command> -h`).
    python -B -I tools/commands_doc.py [program folder]      (default: the folder above tools/)
The program is copied into a temporary folder first, so nothing in the program folder runs or changes (14.8.8).
"""
import re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROGRAM = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT


def helptext(folder, *words):
    run = subprocess.run([sys.executable, "-B", "-I", str(folder / "savemanager.py"), *words, "-h"], capture_output=True,
                         text=True, timeout=60, stdin=subprocess.DEVNULL, cwd=str(folder))
    return run.stdout.strip()


def main():
    with tempfile.TemporaryDirectory(prefix="gsm-doc-") as temp:
        folder = Path(temp)
        listed = re.search(r"^PROGRAM_FILES\s*=\s*\[(.*?)\]", (PROGRAM / "savemanager.py").read_text(encoding="utf-8"), re.S | re.M).group(1)

        for name in re.findall(r'"([^"]+\.py)"', listed):    # 15.9.34: the whole program, as its own list says
            shutil.copy2(PROGRAM / name, folder / name)

        top = helptext(folder)
        version = re.search(r'__version__ = "([^"]+)"', (folder / "savemanager.py").read_text(encoding="utf-8")).group(1)
        found = re.search(r"\{([a-z0-9,_-]+)\}", top)
        commands = found.group(1).split(",") if found else []
        short, last = {}, None

        for line in top.splitlines():                       # a long help text wraps onto indented lines
            entry = re.match(r"^    ([a-z0-9_-]+)\s{2,}(.+)$", line)

            if entry:
                last = entry.group(1)
                short[last] = entry.group(2).strip()
            elif last and re.match(r"^\s{10,}\S", line):
                short[last] += " " + line.strip()
            else:
                last = None
        lines = [f"# Commands — Game Save Manager {version}", "",
                 "Made by `python -B -I tools/commands_doc.py` from each command's own `-h` (do not edit by hand).",
                 "Run any of them as `python savemanager.py <command> ...` (`python3` on the Deck); with no command the menu opens.",
                 "", "| Command | What it does |", "|---|---|"]
        lines += [f"| `{c}` | {short.get(c, '').strip()} |" for c in commands]

        for command in commands:
            lines += ["", f"## {command}", "", "```text", helptext(folder, command), "```"]

    target = ROOT / "docs" / "COMMANDS.md"
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {target} ({len(commands)} commands).")


if __name__ == "__main__":
    main()
