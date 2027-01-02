"""
Plays a route through the panel's own window (pcpanel.py) of a sandbox copy and tells how long everything took. Steps in autotest_project.py start it; it never runs on the live program.

    python panel_hands.py <folder of the sandbox program> <route.json> <answer.json> [--real x y w h]

A route is a list; each thing in it is one line, so a new test is a new list and no new code:
    ["press", "Sync all"]            the button or line with these words in it (a click on it)
    ["wait", "sent", 60]             until these words are on the page, at most so many seconds; a list of words: any of them
    ["gone", "Looking", 60]          until they are not there any more
    ["back"]                         the arrow
    ["picture", "name.png"]          only with --real
The answer: {"ok", "why", "did": [{"what", "seconds", "page": the words on the page then}]}. It stops at the first thing that did not happen.
Without --real the window is drawn outside every screen and the clicks are given to the window itself: mouse, keyboard and screen stay yours. With --real it stands on the screen at that place, the mouse
really goes there (win_input.py; hold Esc to stop), and a red frame says so.
"""
import json, sys, time
from pathlib import Path


class Stopped(Exception):
    pass


def frame(root, area):
    """A red frame round the part of the screen that the test uses."""
    import tkinter
    x, y, w, h = area

    for left, top, wide, high in ((x, y, w, 8), (x, y + h - 8, w, 8), (x, y, 8, h), (x + w - 8, y, 8, h)):
        one = tkinter.Toplevel(root, bg="#c62828")
        one.overrideredirect(True)
        one.attributes("-topmost", True)
        one.geometry(f"{wide}x{high}+{left}+{top}")


class Hands:
    def __init__(self, program, real=None):
        sys.path.insert(0, str(program))
        import tkinter
        import pcpanel
        self.tk, self.real, self.root = tkinter, real, tkinter.Tk()
        self.root.overrideredirect(True)
        area = (real[0], real[1], real[0] + real[2], real[1] + real[3]) if real else (-9000, -9000, -7000, -7000)
        self.work = pcpanel.Work(program / "savemanager.py")
        self.panel = pcpanel.Panel(self.root, self.work, None, area, None)

        if real:
            frame(self.root, real)
            self.root.attributes("-topmost", True)

    def labels(self, box=None):
        for child in (box or self.panel.body).winfo_children():
            if isinstance(child, self.tk.Label):
                yield child

            yield from self.labels(child)

    def words(self):
        """Without the signs of the arrow and the cross; a letter that the tester's window cannot print becomes '?'."""
        return [label["text"].encode("cp1252", "replace").decode("cp1252") for label in self.labels() if len(label["text"]) > 1]

    def until(self, true, seconds, what):
        end = time.monotonic() + seconds

        while not true():
            if time.monotonic() > end:
                raise Stopped(f"{what}: not in {seconds} seconds. On the page: {' | '.join(self.words())[:400]}")

            if self.real:
                import win_input
                win_input.check_abort()

            self.root.update()
            time.sleep(0.02)

    def press(self, words):
        def found():
            return next((label for label in self.labels() if words.lower() in label["text"].lower() and any(str(label).startswith(str(box)) for box in self.panel.press_at)), None)

        self.until(found, 10, f"nothing to press with '{words}'")
        label = found()

        if self.real:
            import win_input
            win_input.click(label.winfo_rootx() + label.winfo_width() // 2, label.winfo_rooty() + label.winfo_height() // 2)
        else:
            label.event_generate("<Button-1>")

        self.root.update()

    def one(self, kind, *more):
        has = lambda words: any(w.lower() in text.lower() for w in ([words] if isinstance(words, str) else words) for text in self.words())

        if kind == "press":
            self.press(more[0])
        elif kind == "wait":
            self.until(lambda: has(more[0]), more[1], f"waiting for {more[0]}")
        elif kind == "gone":
            self.until(lambda: not has(more[0]), more[1], f"waiting until {more[0]} is gone")
        elif kind == "back":
            self.panel.back()
        elif kind == "picture" and self.real:
            import win_input
            self.root.update()
            win_input.screenshot((self.root.winfo_rootx(), self.root.winfo_rooty(), self.root.winfo_rootx() + self.root.winfo_width(), self.root.winfo_rooty() + self.root.winfo_height()), more[0])

    def play(self, route):
        did = []

        try:
            for step in route:
                began = time.monotonic()
                self.one(*step)
                did.append({"what": " ".join(map(str, step[:2])), "seconds": round(time.monotonic() - began, 1), "page": self.words()})
        except Stopped as error:
            return {"ok": False, "why": str(error), "did": did}

        return {"ok": True, "why": "", "did": did}


if __name__ == "__main__":
    program, route, answer = map(Path, sys.argv[1:4])
    place = list(map(int, sys.argv[5:9])) if "--real" in sys.argv else None
    sys.path.insert(0, str(Path(__file__).resolve().parent))

    if place:
        import win_input
        win_input.dpi_aware()

    try:
        found = Hands(program, place).play(json.loads(route.read_text(encoding="utf-8")))
    except Exception as error:
        found = {"ok": False, "why": f"{error.__class__.__name__}: {error}", "did": []}

    answer.write_text(json.dumps(found), encoding="utf-8")
