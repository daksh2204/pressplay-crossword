"""Search connected layouts by attaching one perpendicular entry at a time."""
from collections import defaultdict
from functools import lru_cache
import random
import re

# An empty perimeter around the board prevents wraparound between rows.
STEPS = (1, 11)


@lru_cache(None)
def geometry(start, step, length):
    end = start + step * (length - 1)
    if not (12 <= start <= end <= 108 and 1 <= start % 11 <= 9 and
            (step == 11 or start % 11 + length <= 10)):
        return None
    return tuple(range(start, end + step, step))


def layouts(entries, seed, count=420):
    rng = random.Random(seed)
    index = defaultdict(list)
    for entry in entries:
        for offset, ch in enumerate(entry.answer):
            index[ch].append((entry, offset))
    if not entries:
        raise ValueError("No usable stories")
    hidden = {e: re.sub("[^A-Z]", "", e.clue.upper()) for e in entries}
    cells, path = {}, []
    budget = 0

    def search():
        nonlocal budget
        if len(path) == 8:
            return tuple(path)
        if budget <= 0:
            return
        budget -= 1
        anchors = list(cells)
        rng.shuffle(anchors)
        for pos in anchors:
            ch, axis = cells[pos]
            if not axis:
                continue
            step = 12 - axis
            bucket = index[ch]
            start = rng.randrange(len(bucket))
            for k in range(min(40, len(bucket))):
                e, off = bucket[(start + k) % len(bucket)]
                seq = geometry(pos - off * step, step, len(e.answer))
                if not seq or seq[0] - step in cells or seq[-1] + step in cells:
                    continue
                for cell, letter in zip(seq, e.answer):
                    if cell in cells:
                        if cells[cell] != (letter, axis):
                            break
                    elif cell - axis in cells or cell + axis in cells:
                        break
                else:
                    if any(e.url == old.url or e.answer == old.answer or
                           e.answer in hidden[old] or old.answer in hidden[e] for old, _, _ in path):
                        continue
                    saved = cells.copy()
                    cells.update({c: (a, 0 if c in saved else step) for c, a in zip(seq, e.answer)})
                    path.append((e, step, seq))
                    found = search()
                    if found:
                        return found
                    path.pop()
                    cells.clear()
                    cells.update(saved)
                    if budget <= 0:
                        return

    for _ in range(count * 3):
        e = rng.choice(entries)
        step = rng.choice(STEPS)
        seq = geometry(60 - step * (len(e.answer) // 2) + (12-step) * rng.randint(-3, 3),
                       step, len(e.answer))
        path[:] = [(e, step, seq)]
        cells = {c: (a, step) for c, a in zip(seq, e.answer)}
        budget = 22
        result = search()
        if result:
            yield result
            count -= 1
            if not count:
                return


def render(layout, articles):
    source = {a["url"]: {k: a[k] for k in ("title", "url", "published_date")} for a in articles}
    grid = [["#"] * 9 for _ in range(9)]
    words, numbers = [], {}
    for entry, step, seq in sorted(layout, key=lambda item: (item[2][0], item[1])):
        for pos, ch in zip(seq, entry.answer):
            r, c = divmod(pos, 11)
            grid[r-1][c-1] = ch
        r, c = divmod(seq[0], 11)
        direction = "across" if step == 1 else "down"
        number = numbers.setdefault(seq[0], len(numbers)+1)
        words.append(dict(id=str(number)+direction[0].upper(), direction=direction,
                          row=r, col=c, answer=entry.answer, clue=entry.clue,
                          topic=entry.topic, source=source[entry.url]))
    return ["".join(row) for row in grid], words
