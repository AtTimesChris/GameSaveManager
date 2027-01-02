"""
16.1  The panel of the Deck's quick menu in a window on the PC: a left click on the watcher's icon, `savemanager.py panel --window`, or More tools.
It draws FORMAT 1 (top of deckpanel.py) and knows no games, problems or settings of its own: what it does not know it passes over. It never loads a game itself: a look is
`panel --json --page=KEY`, an action `panel --do ...`, a setting `panel --set=KEY --value=V`, each a program of its own. So the window never hangs, a fault in it stops nothing, and
closing it never ends a backup: an action writes to a file and goes on alone.
lines_of (what is drawn) and Work (the programs) need no window: the tests use those two. tkinter belongs to Python on Windows.
"""
import json, os, queue, subprocess, sys, threading, time
from pathlib import Path

NAME = "Game Save Manager"
LOOK_SECONDS, WORK_SECONDS = 20, 1800                       # as MAIN_PY in deckpanel.py
CHOICE_SECONDS = 120                                        # 16.11: two saves beside each other: the one on the NAS has to be read
WORKING, RESTING = 4, 60                                    # seconds between two looks
WIDTH, MARGIN = 420, 12
COLOUR = {"ok": "#8bc34a", "warn": "#ffc82c", "fail": "#ff6b6b", "dim": "#9aa4ad"}
PAGE, BOX, LIGHT, TEXT, GREY, LINE, ON, OFF = "#0e141b", "#23303d", "#32445a", "#e6e9ed", "#9aa4ad", "#232b34", "#1a9fff", "#3d4954"
KEEPS = ("", "events", "linked", "problems")                # 16.10: pages that only tell something (deckpanel.PAGES): the last known one is shown while it is read anew. A choice never
FAILED = {"format": 1, "error": "Game Save Manager gave no answer."}


# ---------------------------------------------------------------- what is drawn
def say(value):
    return value if isinstance(value, str) else str(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else ""


def dicts(value):
    return [one for one in value if isinstance(one, dict)] if isinstance(value, list) else []


def words_of(value):
    """1 to 8 short texts, or None: the same limits as on the Deck."""
    good = isinstance(value, list) and 0 < len(value) <= 8 and all(isinstance(w, str) and 0 < len(w) <= 300 and min(w) >= " " for w in value)
    return list(value) if good and not value[0].startswith("-") else None


def level_of(value):
    return value if isinstance(value, str) and value in COLOUR else ""


def press_of(item, busy):
    """What a click on a row does: ("page", KEY), ("do", WORDS, TEXT) or None."""
    if say(item.get("page")):
        return "page", say(item["page"])

    todo = words_of(item.get("do"))
    return ("do", todo, say(item.get("text")) or todo[0]) if todo and not busy else None


def lines_of(data, page="", busy="", said=None, work=None, old=False):
    """
    A page as a list of things to draw, from top to bottom: {"type": title | small | note | button | head | row | table | switch | choice, ...}; "press" = what a click does
    (None: nothing), "off" = it is grey. data None: the first look is still on its way. old (16.10): this is the last known page, the new one is on its way.
    """
    has, made = data if isinstance(data, dict) else {}, []
    made.append({"type": "title", "text": ((say(has.get("title")) or "...") if page else NAME) + " ..." * bool(old and data is not None), "press": ("back",) if page else None})
    made += [{"type": "small", "text": say(has.get("small"))}] * bool(say(has.get("small")))
    made += [{"type": "note", "text": "Looking ...", "level": "dim"}] * (data is None)
    made += [{"type": "note", "text": f"Busy: {busy} ...", "level": "warn"}] * bool(busy)
    made += [{"type": "bar", "text": say(work.get("text")), "part": max(0, min(100, int(work["part"]))) if isinstance(work.get("part"), (int, float)) else 0}] if busy and isinstance(work, dict) else []      # 16.2
    made += [{"type": "note", "text": say(said.get("text")), "level": "ok" if said.get("ok") else "warn"}] if isinstance(said, dict) and say(said.get("text")) else []
    made += [{"type": "note", "text": say(has["error"]) or "It did not work.", "level": "fail"}] if has.get("error") else []
    buttons = []

    for one in dicts(has.get("buttons")):
        todo, off = words_of(one.get("do")), say(one.get("off"))

        if todo:
            buttons.append({"type": "button", "text": say(one.get("text")) or todo[0], "small": off or say(one.get("small")), "off": bool(busy or off),
                            "press": None if busy or off else ("do", todo, say(one.get("text")) or todo[0])})

    made += [] if page else buttons
    table = None

    for row in dicts(has.get("rows")):
        kind = row.get("kind")

        if kind == "cells":
            if isinstance(row.get("cells"), list) and row["cells"]:
                if table is None:
                    table = {"type": "table", "lines": []}
                    made.append(table)

                cells = [cell if isinstance(cell, dict) else {"text": cell} for cell in row["cells"]]
                table["lines"].append({"cells": [(say(cell.get("text")), level_of(cell.get("level"))) for cell in cells], "press": press_of(row, busy)})

            continue

        if kind == "head":
            made.append({"type": "head", "text": say(row.get("text"))})
        elif not kind and (say(row.get("text")) or say(row.get("small"))):
            made.append({"type": "row", "text": say(row.get("text")), "small": say(row.get("small")), "level": level_of(row.get("level")), "press": press_of(row, busy)})
        else:
            continue                                        # a kind from a later version

        table = None

    switches = [one for one in dicts(has.get("switches")) if words_of([say(one.get("key"))])]
    made += [{"type": "head", "text": "Settings"}] * bool(switches)

    for one in switches:
        key, text, small = say(one["key"]), say(one.get("text")), say(one.get("small"))

        if isinstance(one.get("values"), list):
            values = [(say(v.get("value")), say(v.get("text")) or say(v.get("value"))) for v in dicts(one["values"])]
            made.append({"type": "choice", "text": text, "small": small, "value": say(one.get("value")), "values": [(shown, value, None if busy or value == say(one.get("value")) else ("set", key, value, text)) for value, shown in values]})
        else:
            on = one.get("on") is True
            made.append({"type": "switch", "text": text, "small": small, "on": on, "off": bool(busy), "press": None if busy else ("set", key, "off" if on else "on", text)})

    if page:
        made += buttons + [{"type": "button", "text": say(has.get("back")) or "Back", "small": "", "off": False, "press": ("back",)}]
    else:
        made.append({"type": "button", "text": f"Open {NAME}", "small": "", "off": False, "press": ("open",)})

    return made


# ---------------------------------------------------------------- the programs behind it
def last_json(text):
    for line in reversed(text.splitlines()):
        if line.startswith("{"):
            try:
                found = json.loads(line)
            except ValueError:
                continue

            if isinstance(found, dict):
                return found

    return dict(FAILED)


class Work:
    """
    Looks and actions, each in a thread, one action at a time. What they find comes through self.found: ("look", page, answer) and ("done", answer); the window reads it.
    start(words, out): starts `savemanager.py panel <words>` and returns the process (the tests hand in their own).
    """

    def __init__(self, program, start=None, look_seconds=LOOK_SECONDS):
        self.program, self.found, self.busy, self.turn = Path(program), queue.Queue(), "", 0
        self.looks, self.lock, self.look_seconds = set(), threading.Lock(), look_seconds
        self.start = start or self.start_program
        self.far, self.others = None, ""                    # 16.2: how far the work is; the words of one that this window did not start

    def read_far(self):
        """Reads the small file of the program that works (deckpanel.told_how_far). True: the work of another window has just ended."""
        try:
            path = self.program.parent / "State" / "panel-work.json"
            found = json.loads(path.read_text(encoding="utf-8")) if abs(time.time() - path.stat().st_mtime) < 60 else None
        except (OSError, ValueError):
            found = None

        self.far = found if isinstance(found, dict) and say(found.get("what")) else None
        before, self.others = self.others, say(self.far["what"]) if self.far and not self.busy else ""
        return bool(before and not self.others and not self.busy)

    def last_words(self):
        """What the action of another window said at its end."""
        try:
            answer = last_json((self.program.parent / "State" / "panel-last-run.txt").read_text(encoding="utf-8", errors="replace"))
        except OSError:
            return None

        return {"ok": answer.get("ok") is True, "text": say(answer.get("text"))} if say(answer.get("text")) else None

    def start_program(self, words, out):
        import pcwatch
        return subprocess.Popen([pcwatch.python_exe(), "-X", "utf8", str(self.program), "panel", *words], cwd=str(self.program.parent), stdin=subprocess.DEVNULL, stdout=out,
                                stderr=subprocess.DEVNULL if out == subprocess.PIPE else subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def look(self, page=""):
        """Two looks at the same page at the same time are one. One that began before an action started or ended tells the old state: it is thrown away."""
        with self.lock:
            mark = (page, self.turn)

            if mark in self.looks:
                return False

            self.looks.add(mark)

        threading.Thread(target=self._look, args=mark, daemon=True).start()
        return True

    def _look(self, page, turn):
        try:
            seconds = max(self.look_seconds, CHOICE_SECONDS) if page.startswith(("choice ", "fetch ", "linked ")) and self.look_seconds == LOOK_SECONDS else self.look_seconds
            child = self.start(["--json"] + ([f"--page={page}"] if page else ["--pages"]), subprocess.PIPE)

            try:
                answer = last_json(child.communicate(timeout=seconds)[0].decode("utf-8", "replace"))
            except subprocess.TimeoutExpired:
                child.kill()
                answer = {"format": 1, "error": f"No answer in {seconds} seconds."}
        except Exception as error:
            answer = {"format": 1, "error": str(error)}

        with self.lock:
            self.looks.discard((page, turn))
            current = turn == self.turn

        if current:
            self.found.put(("look", page, answer))

    def act(self, words, text):
        """False: something works already. The first press wins, also when two come at the same moment."""
        with self.lock:
            if self.busy or self.others:
                return False

            self.busy, self.turn = text or words[0], self.turn + 1

        threading.Thread(target=self._act, args=(words,), daemon=True).start()
        return True

    def _act(self, words):
        log = self.program.parent / "State" / "panel-last-run.txt"

        try:
            log.parent.mkdir(parents=True, exist_ok=True)

            with open(log, "wb") as out:                    # a file, never a pipe: the action goes on when the window is closed
                child = self.start(words, out)

            try:
                child.wait(timeout=WORK_SECONDS)
                answer = last_json(log.read_text(encoding="utf-8", errors="replace"))
            except subprocess.TimeoutExpired:
                answer = {"ok": False, "text": f"Still at work after {WORK_SECONDS // 60} minutes. It goes on; look again later."}
        except Exception as error:
            answer = {"ok": False, "text": str(error)}

        with self.lock:
            self.busy, self.turn = "", self.turn + 1

        answer = {"ok": answer.get("ok") is True and not answer.get("error"), "text": say(answer.get("text")) or say(answer.get("error")) or "Done", "then": answer.get("then")}
        self.found.put(("done", answer))


def read_kept(path):
    """16.10: {page: answer} of the last time, {} when there is nothing that can be used."""
    try:
        found = json.loads(Path(path).read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError):
        return {}

    return {key: one for key, one in found.items() if key in KEEPS and isinstance(one, dict) and one.get("format") == 1} if isinstance(found, dict) else {}


def write_kept(path, pages):
    """What an action was doing then is not kept: it is over the next time. A file that cannot be written only means that the next window begins empty."""
    if path:
        try:
            temp = Path(f"{path}.{os.getpid()}.tmp")
            temp.write_text(json.dumps({key: {name: value for name, value in one.items() if name != "progress"} for key, one in pages.items()}), encoding="utf-8")
            os.replace(temp, path)
        except OSError:
            pass


# ---------------------------------------------------------------- the window
class Panel:
    def __init__(self, root, work, opened=None, area=None, kept=None):
        import tkinter
        from tkinter import font
        self.tk, self.root, self.work, self.opened, self.area = tkinter, root, work, opened or (lambda: None), area
        self.pages, self.seen, self.said, self.drawn, self.press_at, self.next_look = [], {}, None, None, [], 0
        self.next_bar, self.bar_parts = 0, None
        self.kept = kept                                    # 16.10: the file with the last known pages, for the next time the window opens
        self.seen = read_kept(kept)
        self.old = set(self.seen)
        self.scale = root.winfo_fpixels("1i") / 96
        self.fonts = {name: font.Font(root=root, family="Segoe UI", size=-self.px(size), weight=weight) for name, size, weight in
                      (("title", 21, "bold"), ("text", 16, "normal"), ("small", 13, "normal"))}
        root.configure(bg=PAGE)
        self.canvas = tkinter.Canvas(root, bg=PAGE, highlightthickness=0, width=self.px(WIDTH), height=self.px(200))
        self.bar = tkinter.Frame(root, bg=OFF, width=self.px(4))
        self.canvas.pack(fill="both", expand=True)
        self.body = tkinter.Frame(self.canvas, bg=PAGE)
        self.canvas.create_window(0, 0, anchor="nw", window=self.body, width=self.px(WIDTH))
        self.canvas.configure(yscrollcommand=self.mark_place)
        root.bind_all("<MouseWheel>", lambda event: self.scroll(-event.delta / 120))
        root.bind("<Escape>", lambda event: self.back())
        root.bind("<Down>", lambda event: self.move(1))
        root.bind("<Up>", lambda event: self.move(-1))
        root.bind("<Next>", lambda event: self.scroll(5))
        root.bind("<Prior>", lambda event: self.scroll(-5))
        self.draw()
        self.look()
        self.tick()

    px = lambda self, points: max(1, round(points * self.scale))
    page = property(lambda self: self.pages[-1] if self.pages else "")

    # ---- what happens
    def look(self):
        """A page that came as the answer of an action ("then") is not asked for again."""
        self.next_look = time.monotonic() + (WORKING if self.work.busy or self.work.others else RESTING)

        if not self.page.startswith("then "):
            self.work.look(self.page)

    def tick(self):
        """Reads what the threads found. The only place where the window changes by itself."""
        try:
            while True:
                kind, *rest = self.work.found.get_nowait()

                if kind == "look":
                    self.take(*rest)
                else:
                    self.finished(*rest)
        except queue.Empty:
            pass
        except Exception as error:                          # an answer that nobody thought of must not stop the window
            self.said = {"ok": False, "text": f"This page could not be shown: {error}"}

        if time.monotonic() >= self.next_bar:               # 16.2
            self.next_bar = time.monotonic() + 0.5

            if self.work.read_far():                        # begun before this window was opened (again), and over now
                self.said = self.work.last_words()
                self.look()

        if time.monotonic() >= self.next_look:
            self.look()

        self.draw()
        self.root.after(100, self.tick)

    def take(self, page, answer):
        """The overview keeps its lines when one look fails. A page does not: its buttons may belong to a choice that is settled."""
        old, pages = self.seen.get(page), answer.get("pages")
        self.old.discard(page)

        if not page and isinstance(pages, dict):            # 16.10: the other pages came with it. Not the one that is shown: it has a look of its own
            answer = {key: value for key, value in answer.items() if key != "pages"}
            fresh = {key: one for key, one in pages.items() if key in KEEPS and key and isinstance(one, dict) and not one.get("error")}
            self.seen.update({key: one for key, one in fresh.items() if key != self.page})
            self.old -= set(fresh) - {self.page}

            if not answer.get("error"):
                write_kept(self.kept, {"": answer, **fresh})

        self.seen[page] = dict(old, error=answer["error"]) if answer.get("error") and not page and old else answer

    def finished(self, answer):
        self.said = answer
        then = answer.get("then")

        if isinstance(then, dict):
            key = f"then {time.monotonic()}"
            self.seen[key], self.said = then, None
            self.pages.append(key)
        elif self.page.startswith("then "):                 # its question is answered: back to the saves, or what became of them
            self.pages.pop()

        self.look()

    def press(self, what):
        if what[0] == "page":
            self.open(what[1])
        elif what[0] == "back":
            self.back()
        elif what[0] == "open":
            self.opened()
        elif what[0] in ("do", "set"):
            words = ["--do", *what[1]] if what[0] == "do" else [f"--set={what[1]}", f"--value={what[2]}"]

            if self.work.act(words, what[-1]):
                self.said = None
                self.look()

        self.draw()

    def open(self, page):
        self.said = None

        if self.page != page:
            self.pages.append(page)

        if page in KEEPS and self.seen.get(page) and not self.seen[page].get("error"):      # a page is always read anew; 16.10: until then you see the last known one
            self.old.add(page)
        else:
            self.seen[page] = None

        self.look()

    def back(self):
        if not self.pages:
            self.root.destroy()
            return

        self.said = None
        self.pages.pop()
        self.look()
        self.draw()

    # ---- how it looks
    def draw(self):
        """Only when something changed: it would lose the place and the focus."""
        made = lines_of(self.seen.get(self.page), self.page, self.work.busy or self.work.others, self.said, self.work.far, self.page in self.old)
        bar = next((one for one in made if one["type"] == "bar"), None)
        made = [{"type": "bar"} if one is bar else one for one in made]      # 16.2: the bar moves by itself: drawing all of it anew twice a second would flicker

        if (self.page, made) == self.drawn:
            self.move_bar(bar)
            return

        same = self.drawn is not None and self.drawn[0] == self.page
        place, at = self.canvas.yview()[0] * self.body.winfo_height() if same else 0, self.focused() if same else None
        self.drawn, self.press_at = (self.page, made), []

        for child in self.body.winfo_children():
            child.destroy()

        self.space(10)

        for one in made:
            getattr(self, f"draw_{one['type']}")(one)

        self.space(14)
        self.move_bar(bar)
        self.fit(place)

        if at is not None and self.press_at:
            self.press_at[min(at, len(self.press_at) - 1)].focus_set()
        elif not same:
            self.root.focus_set()

    def fit(self, place):
        self.root.update_idletasks()
        left, top, right, bottom = self.area or (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        whole = self.body.winfo_reqheight()
        height, width = min(whole, int((bottom - top) * 0.8)), self.px(WIDTH)
        self.canvas.configure(scrollregion=(0, 0, width, whole), height=height, width=width)
        self.root.geometry(f"{width}x{height}+{right - width - self.px(MARGIN)}+{bottom - height - self.px(MARGIN)}")
        self.root.update_idletasks()
        self.canvas.yview_moveto(place / whole if whole else 0)

    def mark_place(self, first, last):
        """A thin mark at the right instead of a scroll bar; none when everything is seen."""
        first, last = float(first), float(last)

        if last - first >= 1:
            self.bar.place_forget()
        else:
            self.bar.place(relx=1, rely=first, relheight=last - first, anchor="ne")

    def scroll(self, steps):
        if self.canvas.yview() != (0.0, 1.0):
            whole = max(1, self.body.winfo_reqheight())
            self.canvas.yview_moveto(self.canvas.yview()[0] + steps * self.px(60) / whole)

    def focused(self):
        now = self.root.focus_get()
        return self.press_at.index(now) if now in self.press_at else None

    def move(self, step):
        """The arrows: to the next thing that can be pressed; at the end they scroll."""
        at = self.focused()
        to = (0 if step > 0 else len(self.press_at) - 1) if at is None else at + step

        if self.press_at and 0 <= to < len(self.press_at):
            self.press_at[to].focus_set()
        else:
            self.scroll(step)

    def show_it(self, box):
        """The one with the focus is on screen."""
        whole, top = max(1, self.body.winfo_reqheight()), box.winfo_rooty() - self.body.winfo_rooty()
        first, last = (part * whole for part in self.canvas.yview())

        if top < first or top + box.winfo_height() > last:
            self.canvas.yview_moveto(max(0, top - self.px(40)) / whole)

    def space(self, points):
        self.tk.Frame(self.body, bg=PAGE, height=self.px(points)).pack(fill="x")

    def label(self, into, text, font="text", colour=TEXT, wide=WIDTH - 32, **more):
        return self.tk.Label(into, text=text, font=self.fonts[font], fg=colour, bg=into["bg"], justify=more.pop("justify", "left"), anchor=more.pop("anchor", "w"), wraplength=self.px(wide), bd=0, padx=0, pady=0, **more)

    def box(self, press, colour=PAGE, side=16, inside=0, into=None, off=False):
        """A frame that can be pressed, with the mouse and with Enter or the space bar, or a flat one."""
        box = self.tk.Frame(into or self.body, bg=colour, highlightthickness=self.px(2), highlightbackground=PAGE if not into else into["bg"], highlightcolor=ON, padx=self.px(inside), cursor="hand2" if press else "")
        box.lit = LIGHT if colour == BOX else BOX

        if press:
            box.configure(takefocus=1)
            box.bind("<Return>", lambda event: self.press(press))
            box.bind("<space>", lambda event: self.press(press))
            box.bind("<FocusIn>", lambda event: self.show_it(box))
            self.press_at.append(box)

        return box

    def finish_box(self, box, press, colour=PAGE):
        """Every part of it lights up and can be clicked."""
        if not press:
            return

        parts = [box]

        for part in parts:
            parts += part.winfo_children()

        plain = [part for part in parts if part["bg"] == colour]

        def light(on):
            for part in plain:
                if part.winfo_exists():
                    part.configure(bg=box.lit if on else colour)

        def leave(event):
            x, y = event.x_root - box.winfo_rootx(), event.y_root - box.winfo_rooty()

            if not (0 <= x < box.winfo_width() and 0 <= y < box.winfo_height()):
                light(False)

        for part in parts:
            part.bind("<Button-1>", lambda event: self.press(press))
            part.bind("<Enter>", lambda event: light(True))
            part.bind("<Leave>", leave)

    def draw_title(self, one):
        row = self.tk.Frame(self.body, bg=PAGE)
        row.pack(fill="x", padx=self.px(14))

        if one["press"]:
            back = self.box(one["press"], into=row, inside=4)
            self.label(back, "\u2190", "title").pack()
            back.pack(side="left", anchor="n")
            self.finish_box(back, one["press"])

        close = self.box(("close",), into=row, inside=6)
        self.label(close, "\u2715", "text", GREY).pack()
        close.pack(side="right", anchor="n")

        for part in (close, *close.winfo_children()):
            part.bind("<Button-1>", lambda event: self.root.destroy())

        for key in ("<Return>", "<space>"):
            close.bind(key, lambda event: self.root.destroy())

        self.press_at.remove(close)                         # the last of the arrows, not between the title and the first button
        self.label(row, one["text"], "title", wide=WIDTH - 110).pack(side="left", padx=self.px(4))

        for part in (row, *[p for p in row.winfo_children() if isinstance(p, self.tk.Label)]):      # the window has no frame of Windows: it is moved by its title
            part.bind("<ButtonPress-1>", lambda event: setattr(self, "held", (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())))
            part.bind("<B1-Motion>", lambda event: self.root.geometry(f"+{event.x_root - self.held[0]}+{event.y_root - self.held[1]}"))

    def draw_small(self, one):
        self.label(self.body, one["text"], "small", GREY).pack(fill="x", padx=self.px(18), pady=(self.px(2), self.px(6)))

    def draw_note(self, one):
        self.label(self.body, one["text"], "small", COLOUR.get(one["level"], TEXT)).pack(fill="x", padx=self.px(18), pady=self.px(4))

    def draw_bar(self, one):
        words = self.label(self.body, "", "small", GREY)
        words.pack(fill="x", padx=self.px(18))
        back = self.tk.Frame(self.body, bg=OFF, height=self.px(6))
        back.pack(fill="x", padx=self.px(18), pady=(self.px(4), self.px(8)))
        front = self.tk.Frame(back, bg=ON, height=self.px(6))
        self.bar_parts = (words, front)

    def move_bar(self, bar):
        if bar:
            words, front = self.bar_parts
            words.configure(text=(f"{bar['part']}%  " if bar["part"] else "") + bar["text"])
            front.place(x=0, y=0, relheight=1, relwidth=bar["part"] / 100) if bar["part"] else front.place_forget()

    def draw_head(self, one):
        self.label(self.body, one["text"], "small", GREY).pack(fill="x", padx=self.px(18), pady=(self.px(16), self.px(4)))

    def draw_button(self, one):
        box = self.box(one["press"], BOX, inside=10)
        self.label(box, one["text"], "text", GREY if one["off"] else TEXT, WIDTH - 60, anchor="center", justify="center").pack(fill="x", pady=self.px(8))
        box.pack(fill="x", padx=self.px(14), pady=self.px(2))
        self.finish_box(box, one["press"], BOX)

        if one["small"]:
            self.label(self.body, one["small"], "small", GREY).pack(fill="x", padx=self.px(18), pady=(0, self.px(6)))

    def draw_row(self, one):
        box = self.box(one["press"], inside=2)

        if one["text"]:
            self.label(box, one["text"], "text", COLOUR.get(one["level"], TEXT)).pack(fill="x", pady=(self.px(4), 0))

        if one["small"]:
            self.label(box, one["small"], "small", GREY if one["text"] or not one["level"] else COLOUR[one["level"]]).pack(fill="x", pady=(0 if one["text"] else self.px(3), self.px(4)))

        box.pack(fill="x", padx=self.px(14))
        self.finish_box(box, one["press"])

        if one["text"]:
            self.rule()

    def rule(self):
        self.tk.Frame(self.body, bg=LINE, height=1).pack(fill="x", padx=self.px(18))

    def draw_table(self, one):
        """Each column gets room by its longest text, the same in every line, as on the Deck."""
        count = max(len(line["cells"]) for line in one["lines"])
        wide = [max([5] + [min(len(line["cells"][n][0]), 28) for line in one["lines"] if n < len(line["cells"])]) for n in range(count)]
        room = [(WIDTH - 40 - 8 * (count - 1)) * size / sum(wide) for size in wide]

        for line in one["lines"]:
            box = self.box(line["press"], inside=2)

            for n, (text, level) in enumerate(line["cells"]):
                box.grid_columnconfigure(n, minsize=self.px(room[n] + 8))
                self.label(box, text, "small", COLOUR.get(level, TEXT), room[n]).grid(row=0, column=n, sticky="nw", pady=self.px(5))

            box.pack(fill="x", padx=self.px(14))
            self.finish_box(box, line["press"])
            self.rule()

    def draw_switch(self, one):
        box = self.box(one["press"], inside=2)
        knob = self.tk.Canvas(box, width=self.px(38), height=self.px(20), bg=PAGE, highlightthickness=0)
        size, colour = self.px(20), ON if one["on"] else OFF
        knob.create_oval(0, 0, size, size, fill=colour, outline=colour)
        knob.create_oval(self.px(38) - size - 1, 0, self.px(38) - 1, size, fill=colour, outline=colour)
        knob.create_rectangle(size // 2, 0, self.px(38) - size // 2, size, fill=colour, outline=colour)
        left, edge = (self.px(38) - size + self.px(1)) if one["on"] else self.px(2), self.px(2)
        knob.create_oval(left, edge, left + size - 2 * edge, size - edge, fill="white" if not one["off"] else GREY, outline="")
        knob.pack(side="right", pady=self.px(8))
        words = self.tk.Frame(box, bg=PAGE)
        words.pack(side="left", fill="x", pady=self.px(6))
        self.label(words, one["text"], "text", GREY if one["off"] else TEXT, WIDTH - 90).pack(fill="x")

        if one["small"]:
            self.label(words, one["small"], "small", GREY, WIDTH - 90).pack(fill="x")

        box.pack(fill="x", padx=self.px(14))
        self.finish_box(box, one["press"])

    def draw_choice(self, one):
        """One of several values: a button for each, the one that counts is marked."""
        self.draw_row({"text": one["text"], "small": one["small"], "level": "", "press": None})

        for shown, value, press in one["values"]:
            self.draw_button({"text": ("\u2713 " if value == one["value"] else "") + shown, "small": "", "off": press is None and value != one["value"], "press": press})


# ---------------------------------------------------------------- one window, by the clock
def bell(folder):
    """(a Windows event of this program folder, was it there already). The window that is open owns it; a second start only rings it."""
    import ctypes, hashlib
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateEventW.restype, kernel.CreateEventW.argtypes = wintypes.HANDLE, [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.SetEvent.argtypes, kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE], [wintypes.HANDLE, wintypes.DWORD]
    handle = kernel.CreateEventW(None, False, False, "Local\\GameSaveManager-panel-" + hashlib.sha256(str(folder).lower().encode("utf-8")).hexdigest()[:16])
    there = ctypes.get_last_error() == 183                  # ERROR_ALREADY_EXISTS
    return kernel, handle, there


def work_area():
    """(left, top, right, bottom) without the taskbar, of the screen where the mouse is: that is the one with the icon that was clicked."""
    import ctypes
    from ctypes import wintypes

    class INFO(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("whole", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]

    user, point, info = ctypes.WinDLL("user32"), wintypes.POINT(), INFO()
    user.MonitorFromPoint.restype, user.MonitorFromPoint.argtypes = wintypes.HMONITOR, [wintypes.POINT, wintypes.DWORD]
    user.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(INFO)]
    user.GetCursorPos(ctypes.byref(point))
    info.size = ctypes.sizeof(INFO)
    return (info.work.left, info.work.top, info.work.right, info.work.bottom) if user.GetMonitorInfoW(user.MonitorFromPoint(point, 2), ctypes.byref(info)) else None


def start(sm):
    """Starts the window as a program of its own: (process, what to say); (None, why) when that is not possible here."""
    import importlib.util
    import pcwatch

    if os.name != "nt":
        return None, "The panel in a window is for the PC. On the Deck it is in the quick menu."

    if importlib.util.find_spec("tkinter") is None or importlib.util.find_spec("_tkinter") is None:
        return None, "This Python has no tkinter, so it cannot show a window. Everything is in the menu too."

    child = subprocess.Popen([pcwatch.python_exe(True), str(sm.SCRIPT_DIR / "savemanager.py"), "panel", "--window"], cwd=str(sm.SCRIPT_DIR), stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    try:                                                    # who was clicked may let another program come to the front
        import ctypes
        ctypes.WinDLL("user32").AllowSetForegroundWindow(child.pid)
    except (AttributeError, OSError):
        pass

    return child, "The panel opens by the clock."


def main(sm, platform):
    """panel --window. Ends when the window is closed; what it started goes on."""
    if os.name != "nt" or platform != "Windows":
        print("The panel in a window is for the PC. On the Deck it is in the quick menu:  panel --zip")
        return 1

    import ctypes
    kernel, ring, there = bell(sm.SCRIPT_DIR)

    if there:                                               # it is open: it comes to the front
        ctypes.WinDLL("user32").AllowSetForegroundWindow(0xFFFFFFFF)
        kernel.SetEvent(ring)
        return 0

    try:
        try:
            ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)      # before the first window, or it is drawn small and blown up
        except (AttributeError, OSError):
            pass

        import tkinter
        import pcwatch
        root = tkinter.Tk()
        root.withdraw()
        root.title(NAME)
        root.overrideredirect(True)
        full = lambda: subprocess.Popen([pcwatch.python_exe(), str(sm.SCRIPT_DIR / "savemanager.py")], cwd=str(sm.SCRIPT_DIR), creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        root.report_callback_exception = lambda *error: sm.plog.warning("PANEL    the window: %s", error[1], exc_info=error)
        Panel(root, Work(sm.SCRIPT_DIR / "savemanager.py"), full, work_area(), sm.state_path("panel-seen.json"))

        def to_the_front():
            root.deiconify()
            root.attributes("-topmost", True)
            root.lift()
            root.focus_force()
            root.after(300, lambda: root.attributes("-topmost", False))

        def listen():
            if kernel.WaitForSingleObject(ring, 0) == 0:
                to_the_front()

            root.after(250, listen)

        to_the_front()
        listen()
        root.mainloop()
        return 0
    except Exception as error:
        try:
            sm.plog.exception("PANEL    the window could not be shown")
        except Exception:
            pass

        print(f"The panel could not be shown: {error}")
        return 3
