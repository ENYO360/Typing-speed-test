"""Day 86 - Typing Speed Test (desktop app built with Tkinter)."""

import math
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

import typing_core as core


class TypingApp(tk.Tk):
    TICK_MS = 100  # how often the clock and live stats refresh

    def __init__(self):
        super().__init__()
        self.title("Typing Speed Test")
        self.minsize(900, 600)

        self.duration = tk.IntVar(value=60)
        self.time_var = tk.StringVar()
        self.wpm_var = tk.StringVar()
        self.acc_var = tk.StringVar()
        self.session = None
        self.state = "ready"  # ready -> running -> done
        self._job = None

        self.mono = tkfont.nametofont("TkFixedFont").copy()
        self.mono.configure(size=17)
        self.big = tkfont.nametofont("TkDefaultFont").copy()
        self.big.configure(size=26, weight="bold")

        self.build_ui()
        self.bind("<Key>", self.on_key)  # we read keys directly, so there is no input box to click
        self.bind("<Escape>", lambda e: self.new_test())
        self.new_test()

    # layout
    def build_ui(self):
        root = ttk.Frame(self, padding=16)
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        main = ttk.Frame(root)
        main.grid(row=0, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(5, weight=1)

        ttk.Label(main, text="Typing Speed Test", font=("TkDefaultFont", 20, "bold")).grid(row=0, sticky="w")
        ttk.Label(main, foreground="#555",
                  text=f"The average typist manages about {core.AVERAGE_WPM} WPM. With practice you can reach 100."
                  ).grid(row=1, sticky="w", pady=(2, 12))

        bar = ttk.Frame(main)
        bar.grid(row=2, sticky="ew")
        ttk.Label(bar, text="Length:").pack(side="left")
        for seconds in core.DURATIONS:
            ttk.Radiobutton(bar, text=f"{seconds} s", value=seconds, variable=self.duration,
                            command=self.new_test, takefocus=False).pack(side="left", padx=6)
        ttk.Button(bar, text="New text (Esc)", command=self.new_test, takefocus=False).pack(side="right")

        stats = ttk.Frame(main)
        stats.grid(row=3, sticky="w", pady=(14, 4))
        for column, (caption, var) in enumerate((("seconds left", self.time_var),
                                                 ("words per minute", self.wpm_var),
                                                 ("accuracy", self.acc_var))):
            box = ttk.Frame(stats)
            box.grid(row=0, column=column, padx=(0, 32))
            ttk.Label(box, textvariable=var, font=self.big).pack(anchor="w")
            ttk.Label(box, text=caption, foreground="#555").pack(anchor="w")

        self.progress = ttk.Progressbar(main, maximum=100)
        self.progress.grid(row=4, sticky="ew", pady=(0, 10))

        self.text = tk.Text(main, wrap="word", height=8, font=self.mono, padx=14, pady=12, relief="flat",
                            highlightthickness=1, highlightbackground="#c5d0e3", foreground="#8a94a6",
                            cursor="arrow", takefocus=0, spacing1=4, spacing2=6)
        self.text.grid(row=5, sticky="nsew")
        self.text.tag_configure("correct", foreground="#1b873f")
        self.text.tag_configure("wrong", foreground="#a61b1b", background="#f8c9c4")
        self.text.tag_configure("current", foreground="#1c2433", background="#ffe27a")

        self.message = ttk.Label(main, justify="left", wraplength=600, font=("TkDefaultFont", 12))
        self.message.grid(row=6, sticky="w", pady=(10, 0))

        side = ttk.Frame(root, padding=(20, 0, 0, 0))
        side.grid(row=0, column=1, sticky="n")
        ttk.Label(side, text="High scores", font=("TkDefaultFont", 14, "bold")).pack(anchor="w")
        self.scores_label = ttk.Label(side, justify="left", font=("TkFixedFont", 10))
        self.scores_label.pack(anchor="w", pady=8)
        ttk.Button(side, text="Clear scores", command=self.clear_scores, takefocus=False).pack(anchor="w")

    # painting the passage
    def pos(self, index):
        return f"1.0+{index}c"

    def paint_char(self, i):
        if not 0 <= i < len(self.session.target):
            return
        start, end = self.pos(i), self.pos(i + 1)
        for tag in ("correct", "wrong", "current"):
            self.text.tag_remove(tag, start, end)
        typed = self.session.typed
        if i < len(typed):
            tag = "correct" if typed[i] == self.session.target[i] else "wrong"
        elif i == len(typed) and self.state != "done":
            tag = "current"
        else:
            return
        self.text.tag_add(tag, start, end)

    def repaint_around(self):
        n = len(self.session.typed)
        for i in (n - 1, n, n + 1):  # only the characters that can have changed
            self.paint_char(i)
        self.text.see(self.pos(min(n + 120, len(self.session.target))))

    # test flow
    def new_test(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        seconds = self.duration.get()
        self.session = core.TypingSession(core.build_text(seconds), seconds)
        self.state = "ready"

        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", self.session.target)
        self.text.config(state="disabled")
        for tag in ("correct", "wrong", "current"):
            self.text.tag_remove(tag, "1.0", "end")
        self.paint_char(0)
        self.text.see("1.0")

        self.time_var.set(str(seconds))
        self.wpm_var.set("0")
        self.acc_var.set("100%")
        self.progress["value"] = 0
        self.message.config(text="Start typing to begin. The timer starts on your first key.")
        self.render_scores()
        self.focus_set()  # so the space bar never presses a button

    def on_key(self, event):
        if self.state == "done":
            return
        session = self.session
        if event.keysym == "BackSpace":
            session.backspace()
        elif event.char and event.char.isprintable():
            if self.state == "ready":
                self.state = "running"
                self.message.config(text="")
                self.tick_later()
            session.type_char(event.char, time.perf_counter())
            if session.complete:
                self.finish(session.elapsed(time.perf_counter()))
                return
        else:
            return
        self.repaint_around()

    def tick_later(self):
        self._job = self.after(self.TICK_MS, self.tick)

    def tick(self):
        elapsed = self.session.elapsed(time.perf_counter())
        if elapsed >= self.session.seconds:
            self.finish(self.session.seconds)
            return
        self.update_stats(elapsed)
        self.tick_later()

    def update_stats(self, elapsed):
        stats = self.session.stats(elapsed)
        self.time_var.set(str(max(0, math.ceil(self.session.seconds - elapsed))))
        self.wpm_var.set(f"{stats['wpm']:.0f}")
        self.acc_var.set(f"{stats['accuracy']:.0f}%")
        self.progress["value"] = min(100, elapsed / self.session.seconds * 100)
        return stats

    def finish(self, elapsed):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        self.state = "done"
        stats = self.update_stats(elapsed)
        self.repaint_around()

        title, advice = core.rating(stats["wpm"])
        diff = round(stats["wpm"] - core.AVERAGE_WPM)
        compare = (f"{diff} WPM above" if diff >= 0 else f"{-diff} WPM below") + f" the {core.AVERAGE_WPM} WPM average"
        rank = None
        if stats["correct"] >= core.MIN_CORRECT_FOR_SCORE:
            rank = core.add_score(stats["wpm"], stats["accuracy"], self.session.seconds)
        self.render_scores()

        lines = [f"{stats['wpm']:.0f} WPM  ·  {stats['accuracy']:.0f}% accuracy  ·  raw speed {stats['raw_wpm']:.0f} WPM",
                 f"{title}: {advice}", compare]
        if rank == 1:
            lines.append("New high score!")
        elif rank:
            lines.append(f"#{rank} on your high-score list.")
        lines.append("Press Esc for a new test.")
        self.message.config(text="\n".join(lines))

    # high scores
    def render_scores(self):
        scores = core.load_scores()[:5]
        if not scores:
            self.scores_label.config(text="No scores yet.\nFinish a test to set one.")
            return
        self.scores_label.config(text="\n".join(
            f"{i}. {s['wpm']:>4.0f} WPM  {s['accuracy']:>3.0f}%  {s.get('seconds', '')}s  {s.get('date', '')}"
            for i, s in enumerate(scores, start=1)))

    def clear_scores(self):
        if messagebox.askyesno("Clear scores", "Delete all saved high scores?"):
            core.clear_scores()
            self.render_scores()
        self.focus_set()


if __name__ == "__main__":
    TypingApp().mainloop()
