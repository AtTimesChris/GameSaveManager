"""
Finds a function in the program files and prints only that function, who calls it and which tests name it: cheaper than reading a file in pieces (2027-01-02).
    python -B -I tools/find.py settle_one                 the function, its callers, its tests
    python -B -I tools/find.py Watcher.fetch instep.py:add      a method; only the one in that file; several at once
    --brief        where it stands, its first line and its text, without the code
    --all          every caller and test (else at most 25 lines of each)
Callers are found by name (also when the function is handed on as a value), so another function of the same name counts too. Reads only.
Ends with code 1 when a name was not found.
"""
import argparse, ast, difflib, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
MANY = 25                                                   # lines of callers, and of tests
SEVERAL = 3                                                 # so many functions of one name are shown whole


def program_files(root):
    text = (root / "savemanager.py").read_text(encoding="utf-8")
    listed = re.findall(r'"([^"]+\.py)"', re.search(r"^PROGRAM_FILES\s*=\s*\[(.*?)\]", text, re.S | re.M).group(1))
    return [root / name for name in listed if name != "artwork.py" and (root / name).is_file()]


def places(tree):
    """[(Class.method or function, node)] of a file, also the ones inside another function."""
    found = []

    def walk(node, before):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, DEFS):
                found.append((".".join(before + [child.name]), child))
                walk(child, before + [child.name])
            else:
                walk(child, before)

    walk(tree, [])
    return found


def first_line(node):
    return min([node.lineno] + [d.lineno for d in node.decorator_list])


def callers(name, files):
    """One line for each function that uses the name: file, function, line numbers."""
    rows = []

    for file, (text, tree, defs) in files.items():
        if not re.search(rf"\b{re.escape(name)}\b", text):
            continue

        used = {}

        for node in ast.walk(tree):
            if (isinstance(node, ast.Name) and node.id == name and isinstance(node.ctx, ast.Load)) or (isinstance(node, ast.Attribute) and node.attr == name and isinstance(node.ctx, ast.Load)):
                line = node.end_lineno
                inside = [(first_line(d), q) for q, d in defs if first_line(d) <= line <= d.end_lineno]
                used.setdefault(max(inside)[1] if inside else "(the file itself)", set()).add(line)

        rows += [f"  {file.name}  {q}  {', '.join(map(str, sorted(lines)))}" for q, lines in used.items()]

    return rows


def tests(name, root):
    rows = []

    for file in sorted((root / "tests").glob("*.py")):
        lines = [n for n, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1) if re.search(rf"\b{re.escape(name)}\b", line)]

        if lines:
            rows.append((len(lines), f"  {file.name}  {', '.join(map(str, lines[:5]))}" + (f" and {len(lines) - 5} more" if len(lines) > 5 else "")))

    return [row for _, row in sorted(rows, key=lambda r: -r[0])]


def short(rows, everything):
    return rows if everything or len(rows) <= MANY else rows[:MANY] + [f"  ... and {len(rows) - MANY} more (--all)"]


def show(wanted, files, root, args):
    only, _, name = wanted.rpartition(":")
    found = [(file, q, node) for file, (_, _, defs) in files.items() if only in ("", file.name) for q, node in defs if q == name or q.endswith("." + name)]

    if not found:
        known = {q.split(".")[-1] for _, _, defs in files.values() for q, _ in defs}
        print(f"{wanted}: not found. Close: {', '.join(difflib.get_close_matches(name.split('.')[-1], known, 5, 0.6)) or 'nothing'}")
        return False

    if len(found) > SEVERAL:
        print(f"{wanted}: {len(found)} of that name. Say which, as file.py:name or Class.name:")

    for file, q, node in found:
        first, last = first_line(node), node.end_lineno
        print(f"== {file.name}:{first}-{last}  {q}")

        if len(found) > SEVERAL:
            continue

        if args.brief:
            print(f"{files[file][0].splitlines()[node.lineno - 1].strip()}\n  {(ast.get_docstring(node) or '(no text)').strip()}")
        else:
            print("\n".join(files[file][0].splitlines()[first - 1:last]))

    last_name = name.split(".")[-1]

    for title, rows in (("Callers", callers(last_name, files)), ("Tests", tests(last_name, root))):
        print(f"{title}: {len(rows) or 'none'}")
        print("\n".join(short(rows, args.all)), end="\n" if rows else "")

    return True


def main():
    parser = argparse.ArgumentParser(description="Prints a function of the program, its callers and its tests.")
    parser.add_argument("names", nargs="+", metavar="name", help="a function, Class.method or file.py:name")
    parser.add_argument("--brief", action="store_true", help="without the code")
    parser.add_argument("--all", action="store_true", help="every caller and test")
    parser.add_argument("--root", default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root, files = Path(args.root), {}

    for file in program_files(root):
        text = file.read_text(encoding="utf-8-sig")
        tree = ast.parse(text)
        files[file] = text, tree, places(tree)

    return 0 if all([show(name, files, root, args) for name in args.names]) else 1


if __name__ == "__main__":
    sys.exit(main())
