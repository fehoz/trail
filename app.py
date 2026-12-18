"""trail - follow a log file like tail -f, with coloured pattern highlights, pause and a filter."""
import json
import os
import re
import tkinter as tk
from tkinter import filedialog, ttk

APP = "trail"
POLL_MS = 500
MAX_LINES = 5000
INITIAL_BYTES = 64 * 1024
COLOURS = ("red", "orange", "green", "blue", "purple", "brown")
DEFAULT_PATTERNS = [["error|fatal|exception", "red"], ["warn", "orange"]]


def config_dir():
    """Return (and create) the per-user config directory for this app."""
    if os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, APP)
    os.makedirs(path, exist_ok=True)
    return path


class Tailer:
    """Reads new complete lines from a growing file; copes with truncation and rotation."""

    def __init__(self, path, initial=INITIAL_BYTES):
        self.path, self.partial = path, ""
        size = os.path.getsize(path)
        self.pos = max(0, size - initial)
        self.first = self.pos > 0

    def poll(self):
        try:
            size = os.path.getsize(self.path)
        except OSError:
            return []
        if size < self.pos:  # truncated or rotated: start again from the top
            self.pos, self.partial = 0, ""
        if size == self.pos:
            return []
        with open(self.path, "rb") as handle:
            handle.seek(self.pos)
            chunk = handle.read(size - self.pos)
        self.pos += len(chunk)
        text = self.partial + chunk.decode("utf-8", errors="replace")
        lines = text.split("\n")
        self.partial = lines.pop()
        if self.first and lines:  # the first line may start mid-way through a line
            lines.pop(0)
        self.first = False
        return [line.rstrip("\r") for line in lines]


def compile_patterns(pairs):
    """Return [(regex, colour)], skipping invalid expressions."""
    result = []
    for pattern, colour in pairs:
        try:
            result.append((re.compile(pattern, re.IGNORECASE), colour))
        except re.error:
            continue
    return result


def match_index(line, compiled):
    for number, (regex, _) in enumerate(compiled):
        if regex.search(line):
            return number
    return None


class Trail(ttk.Frame):
    def __init__(self, root):
        super().__init__(root, padding=6)
        self.pack(fill="both", expand=True)
        self.root = root
        self.state_file = os.path.join(config_dir(), "state.json")
        state = self.load_state()
        self.recent = state.get("recent", [])[:10]
        self.patterns = state.get("patterns", DEFAULT_PATTERNS)
        self.compiled = compile_patterns(self.patterns)
        self.lines, self.tailer = [], None
        self.paused = tk.BooleanVar(value=False)
        self.filter = tk.StringVar()
        self.recent_var = tk.StringVar()
        self.new_pattern, self.new_colour = tk.StringVar(), tk.StringVar(value="red")
        self.status = tk.StringVar(value="Open a log file to follow it.")
        self.build()
        self.filter.trace_add("write", lambda *_: self.redraw())
        root.bind("<Control-o>", lambda e: self.choose())
        root.bind("<Control-p>", lambda e: self.paused.set(not self.paused.get()))
        root.bind("<Control-f>", lambda e: self.filter_entry.focus_set())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.tick()

    def build(self):
        top = ttk.Frame(self)
        top.pack(fill="x")
        ttk.Button(top, text="Open...", command=self.choose).pack(side="left")
        box = ttk.Combobox(top, textvariable=self.recent_var, values=self.recent, width=36)
        box.pack(side="left", padx=6)
        box.bind("<<ComboboxSelected>>", lambda e: self.open_path(self.recent_var.get()))
        ttk.Checkbutton(top, text="Pause", variable=self.paused).pack(side="left")
        ttk.Button(top, text="Clear view", command=self.clear).pack(side="right")
        self.filter_entry = ttk.Entry(top, textvariable=self.filter, width=20)
        self.filter_entry.pack(side="right", padx=6)
        ttk.Label(top, text="Filter").pack(side="right")
        pat = ttk.Frame(self)
        pat.pack(fill="x", pady=4)
        ttk.Label(pat, text="Highlight regex").pack(side="left")
        ttk.Entry(pat, textvariable=self.new_pattern, width=24).pack(side="left", padx=4)
        ttk.Combobox(pat, textvariable=self.new_colour, values=COLOURS, width=8, state="readonly").pack(side="left")
        ttk.Button(pat, text="Add", command=self.add_pattern).pack(side="left", padx=4)
        self.pattern_label = ttk.Label(pat, cursor="hand2")
        self.pattern_label.pack(side="left", padx=6)
        self.pattern_label.bind("<Button-1>", lambda e: self.remove_last_pattern())
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True)
        self.text = tk.Text(frame, height=24, width=100, wrap="none", state="disabled", font="TkFixedFont")
        scroll = ttk.Scrollbar(frame, command=self.text.yview)
        self.text.config(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        ttk.Label(self, textvariable=self.status).pack(fill="x")
        self.apply_tags()

    def apply_tags(self):
        for number, (_, colour) in enumerate(self.compiled):
            self.text.tag_configure("p%d" % number, foreground=colour)
        names = ", ".join("%s=%s" % (p, c) for p, c in self.patterns)
        self.pattern_label.config(text="[%s]  (click to remove the last)" % names if names else "(no highlights)")

    def add_pattern(self):
        pattern = self.new_pattern.get().strip()
        if not pattern:
            return
        try:
            re.compile(pattern)
        except re.error as exc:
            self.status.set("Invalid pattern: %s" % exc)
            return
        self.patterns.append([pattern, self.new_colour.get()])
        self.new_pattern.set("")
        self.recompile()

    def remove_last_pattern(self):
        if self.patterns:
            self.patterns.pop()
            self.recompile()

    def recompile(self):
        self.compiled = compile_patterns(self.patterns)
        for tag in self.text.tag_names():
            if tag.startswith("p"):
                self.text.tag_delete(tag)
        self.apply_tags()
        self.redraw()

    def choose(self):
        path = filedialog.askopenfilename()
        if path:
            self.open_path(path)

    def open_path(self, path):
        try:
            self.tailer = Tailer(path)
        except OSError as exc:
            self.status.set("Cannot open file: %s" % exc)
            return
        self.recent = [path] + [p for p in self.recent if p != path][:9]
        self.lines = []
        self.status.set("Following %s" % path)
        self.redraw()

    def tick(self):
        if self.tailer and not self.paused.get():
            new = self.tailer.poll()
            if new:
                self.lines = (self.lines + new)[-MAX_LINES:]
                self.append(new)
        self.root.after(POLL_MS, self.tick)

    def wanted(self, line):
        return self.filter.get().lower() in line.lower()

    def append(self, new):
        at_end = self.text.yview()[1] >= 0.999
        self.text.config(state="normal")
        for line in filter(self.wanted, new):
            index = match_index(line, self.compiled)
            self.text.insert("end", line + "\n", ("p%d" % index,) if index is not None else ())
        self.text.config(state="disabled")
        if at_end:
            self.text.see("end")

    def redraw(self):
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.config(state="disabled")
        self.append(self.lines)
        self.text.see("end")

    def clear(self):
        self.lines = []
        self.redraw()

    def load_state(self):
        try:
            with open(self.state_file, encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, ValueError):
            return {}

    def close(self):
        try:
            with open(self.state_file, "w", encoding="utf-8") as handle:
                json.dump({"recent": self.recent, "patterns": self.patterns}, handle)
        except OSError:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    root.title("trail")
    root.minsize(700, 460)
    Trail(root)
    root.mainloop()


if __name__ == "__main__":
    main()
