"""Creator, independent referee and online difficulty calibration."""
from collections import Counter
from dataclasses import dataclass, field

import check_puzzle
from editor import candidates
from grid import layouts, render
from player import solve, Slot

PERSONAS = tuple(check_puzzle.LIMIT)
FEATURES = ("headline", "own detail", "other detail")


def category(entry, persona):
    if entry.kind == "headline":
        return 0
    return 1 if persona == entry.topic + "_fan" else 2


@dataclass
class Model:
    # Exchangeable personas: share data by access level, not by proper name.
    hits: list = field(default_factory=lambda: [0, 0, 0])
    trials: list = field(default_factory=lambda: [0, 0, 0])

    def rates(self):
        # Prior strength of one observation, centered on the target midpoint.
        return [(hit + 5.5/8)/(n+1) for hit, n in zip(self.hits, self.trials)]

    def observe(self, puzzle, mapping):
        before = self.rates()
        for play in puzzle["plays"]:
            for attempt in play["attempts"]:
                e = mapping[attempt["word"]]
                group = category(e, play["persona"])
                self.trials[group] += 1
                self.hits[group] += int(e.answer == attempt["guess"])
        return before, self.rates()


def estimate(entries, rates):
    return [sum(rates[category(e, p)] for e in entries) for p in PERSONAS]


def utility(layout, rates):
    entries = [e for e, _, _ in layout]
    probs = estimate(entries, rates)
    errors = [abs(5.5 - n) for n in probs]
    # Penalize the worst-served reader as well as average deviation.
    loss = sum(x*x for x in errors) + 2 * max(errors)**2
    counts = Counter(e.topic for e in entries)
    spread = sum(max(0, 2-counts[p[:-4]]) for p in PERSONAS)
    squares = {c for _, _, seq in layout for c in seq}
    coverage = len({c//11 for c in squares}) + len({c % 11 for c in squares})
    checks = sum(len(seq) for _, _, seq in layout) - len(squares)
    balance = abs(4 - sum(step == 1 for _, step, _ in layout))
    return (sum(e.quality for e in entries) + 1.65 * coverage + .65 * checks
            - .8 * balance - 2 * spread - 7 * loss)


def make(day, articles, name, model, pool):
    layout = max(pool, key=lambda l: utility(l, model.rates()))
    grid, words = render(layout, articles)
    mapping = {w["id"]: next(e for e, _, _ in layout if e.answer == w["answer"]) for w in words}
    puzzle = dict(puzzle_id=name, news_date=day, grid=grid, words=words, plays=[])
    for persona, limit in check_puzzle.LIMIT.items():
        reading = [a["title"] for a in articles]
        reading.extend(a["body"] for a in articles if a["topic"] + "_fan" == persona)
        puzzle["plays"].append(referee(words, persona, reading, limit))
    errors = check_puzzle.check(puzzle)
    if errors:
        raise ValueError(errors)
    return puzzle, mapping


def referee(words, persona, reading, limit):
    attempts, answers, slots = [], {}, []
    for w in words:
        answers[w["id"]] = w["answer"]
        dr, dc = (1, 0) if w["direction"] == "down" else (0, 1)
        cells = tuple((w["row"] + dr*i, w["col"] + dc*i) for i in range(len(w["answer"])))
        slots.append(Slot(w["id"], w["clue"], cells))
    streak = solved = 0

    def submit(key, guess):
        nonlocal streak, solved
        attempts.append({"word": key, "guess": guess})
        correct = answers[key] == guess
        streak = 0 if correct else streak+1
        solved += int(correct)
        return correct

    solve(slots, reading, limit, submit)
    return dict(persona=persona, attempts=attempts, words_solved=solved, gave_up=streak >= limit)


def search(day, articles):
    pool = list(layouts(candidates(articles), day, count=750))
    if not pool:
        raise ValueError(f"No connected layouts for {day}")
    return pool


def scores(puzzle):
    return [p["words_solved"] for p in puzzle["plays"]]


def describe(before, after):
    changed = sorted(range(3), key=lambda i: abs(before[i]-after[i]), reverse=True)
    labels = ("Headlines", "In-topic details", "Off-topic details")
    return " · ".join(f"{labels[i]} {before[i]:.1%} → {after[i]:.1%}" for i in changed)
