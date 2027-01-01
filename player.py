"""Fixed retrieval player. This module has no access to the creator or solutions."""
from collections import defaultdict
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Slot:
    id: str
    clue: str
    cells: tuple


def tokens(text):
    return re.findall(r"[A-Z0-9]+", text.upper())


def contexts(reading):
    """Index short contexts around every possible fill in the visible material."""
    index = defaultdict(list)
    for text in reading:
        words = tokens(text)
        for i, word in enumerate(words):
            if 3 <= len(word) <= 9 and word.isalpha():
                index[len(word)].append((word, words[max(0, i-4):i][::-1], words[i+1:i+5]))
    return index


def agreement(actual, expected):
    hits = 0
    for a, b in zip(actual, expected):
        if a != b:
            break
        hits += 1
    return hits


def hypotheses(index, slot):
    if slot.clue.count("___") != 1:
        return {}  # Free-form clues require a different reader.
    left, right = slot.clue.split("___")
    before, after = tokens(left)[::-1], tokens(right)
    scores = defaultdict(float)
    for word, prev, nxt in index[len(slot.cells)]:
        a, b = agreement(prev, before), agreement(nxt, after)
        score = a + b + (1.5 if a and b else 0)
        # A short fragment like "at the" is too little evidence on its own.
        if score >= 3:
            scores[word] = max(scores[word], score)
    return scores


def solve(slots, reading, limit, submit):
    """Only the referee knows correctness. Failed guesses never reveal letters."""
    index = contexts(reading)
    candidates = {s.id: hypotheses(index, s) for s in slots}
    filled, remaining, misses = {}, list(slots), 0
    while remaining and misses < limit:
        choices = []
        for slot in remaining:
            pattern = [filled.get(c) for c in slot.cells]
            matches = sorted(((score, w) for w, score in candidates[slot.id].items()
                              if all(x is None or x == y for x, y in zip(pattern, w))), reverse=True)
            best, guess = matches[0] if matches else (0, "")
            runner = matches[1][0] if len(matches) > 1 else 0
            known = sum(x is not None for x in pattern)
            if known == len(pattern):
                guess, best = "".join(pattern), 20
            elif best == runner:
                guess = ""
            confidence = best - runner * .6 + .4 * known if guess else 0
            choices.append((confidence, slot, guess))
        _, slot, guess = max(choices, key=lambda x: x[0])
        remaining.remove(slot)
        if submit(slot.id, guess):
            filled.update(zip(slot.cells, guess))
            misses = 0
        else:
            misses += 1
