"""Typing test logic shared by the desktop (Tkinter) and web (Flask) apps. No GUI code in here."""

import json
import random
from datetime import date
from pathlib import Path

AVERAGE_WPM = 40
DURATIONS = (30, 60, 120)  # seconds
SCORES_FILE = Path.home() / ".typing_speed_scores.json"
MAX_SCORES = 10
MIN_CORRECT_FOR_SCORE = 10  # ignore accidental tiny runs

SAMPLES = (
    "The quick brown fox jumps over the lazy dog while the sun sets slowly behind the hills.",
    "Learning to type quickly is a skill that rewards patience, steady practice and good posture.",
    "Every great program starts as a small idea, a blank file and the courage to write the first line.",
    "Rain tapped on the window as she wrote the last chapter of her book by the light of a single lamp.",
    "A good developer reads more code than they write, and they never stop asking why things work.",
    "Coffee, curiosity and a stubborn bug can keep a programmer awake long after the office has gone dark.",
    "Small steps taken every day will carry you further than a giant leap taken once in a while.",
    "The market was busy on Saturday morning, full of fresh bread, ripe mangoes and friendly voices.",
    "Keep your fingers on the home row, look at the screen and let your hands find the keys by feel.",
    "Accuracy comes first and speed follows; every mistake you fix costs more time than typing slowly.",
    "Technology is best when it quietly solves a real problem for real people every single day.",
    "On the long road home, the traffic crawled while the radio played gentle music from the old days.",
    "Patience is not the ability to wait, but the ability to keep a good attitude while working hard.",
    "She tested the new app on three different phones before sending it to her very first customers.",
    "Numbers like 42, 7 and 1,000 appear in code all the time, so practise typing them without looking.",
    "Write clean functions, name things clearly, and leave a comment for the person who reads this next.",
)

# (upper limit in WPM, title, advice) - the first row whose limit is above your speed wins
RATINGS = (
    (20, "Just getting started", "Every expert began here. Short, daily practice lifts your speed fast."),
    (40, "Getting there", "You are a little under the average. Focus on accuracy and speed will follow."),
    (60, "Solid typist", "You are at or above the average. Nice work."),
    (80, "Fast typist", "Well above average. Practise tricky words and punctuation to go further."),
    (100, "Very fast", "Impressive speed. Most people never get here."),
    (1000, "Expert", "You are in the top tier of typists. Keep your accuracy high."),
)


def build_text(seconds):
    """Join random sentences until there is enough text for a fast typist (~90 WPM)."""
    needed = max(150, int(seconds / 60 * 450))
    chosen, length = [], 0
    for sentence in random.sample(SAMPLES, len(SAMPLES)):
        chosen.append(sentence)
        length += len(sentence) + 1
        if length >= needed:
            break
    return " ".join(chosen)


def compute_stats(target, typed, seconds, strokes, misses):
    """Standard typing maths: one 'word' = 5 characters.

    wpm      - net speed, counting only correct characters
    raw_wpm  - gross speed, counting everything typed
    accuracy - share of keystrokes that were right (fixed mistakes still count against you)
    """
    seconds = max(seconds, 1.0)  # avoids silly numbers in the first moments
    correct = sum(1 for expected, actual in zip(target, typed) if expected == actual)
    minutes = seconds / 60
    return {
        "wpm": correct / 5 / minutes,
        "raw_wpm": len(typed) / 5 / minutes,
        "accuracy": 100 * (strokes - misses) / strokes if strokes else 100.0,
        "correct": correct,
        "strokes": strokes,
        "misses": misses,
    }


def rating(wpm):
    for limit, title, advice in RATINGS:
        if wpm < limit:
            return title, advice
    return RATINGS[-1][1], RATINGS[-1][2]


class TypingSession:
    """Everything that happens in one test. The GUI just forwards key presses to it."""

    def __init__(self, target, seconds):
        self.target = target
        self.seconds = seconds
        self.typed = ""
        self.strokes = 0
        self.misses = 0
        self.started_at = None

    @property
    def complete(self):
        return len(self.typed) >= len(self.target)

    def type_char(self, char, now):
        if self.complete:
            return
        if self.started_at is None:
            self.started_at = now  # the clock starts on the first key
        self.strokes += 1
        if char != self.target[len(self.typed)]:
            self.misses += 1
        self.typed += char

    def backspace(self):
        self.typed = self.typed[:-1]

    def elapsed(self, now):
        return 0.0 if self.started_at is None else now - self.started_at

    def stats(self, elapsed):
        return compute_stats(self.target, self.typed, elapsed, self.strokes, self.misses)


# high scores (saved as a small JSON file in home folder)

def load_scores(path=SCORES_FILE):
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return []
    return [s for s in data if isinstance(s, dict) and {"wpm", "accuracy"} <= s.keys()] if isinstance(data, list) else []


def add_score(wpm, accuracy, seconds, path=SCORES_FILE):
    """Save a result and return its rank (1 = best), or None if it missed the top list."""
    entry = {"wpm": round(wpm, 1), "accuracy": round(accuracy, 1), "seconds": seconds,
             "date": date.today().isoformat()}
    scores = load_scores(path)
    scores.append(entry)
    scores.sort(key=lambda s: (-s["wpm"], -s["accuracy"]))
    top = scores[:MAX_SCORES]
    try:
        Path(path).write_text(json.dumps(top, indent=2))
    except OSError:
        pass
    return next((i + 1 for i, s in enumerate(top) if s is entry), None)


def clear_scores(path=SCORES_FILE):
    try:
        Path(path).unlink()
    except OSError:
        pass
