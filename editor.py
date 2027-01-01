"""Extract verifiable missing-word clues from headlines and reporting."""
import re
from dataclasses import dataclass
from wordfreq import zipf_frequency

SKIP = set("""
the and but was has have not been are had for from this that its one two three their these his
her their your can may new first who whom says will after into now before them what why how
she you all would than said could more best live only out they our were even just most last also
there much many some other about with over under get like despite back against amid during every
year years season takes takes set made make makes take takes too top day time week being next
off get down still put say him any did then when while where which both such very really between
people there off part again another want games man big long need sees seen look here show much
did does well come going should never going know latest review letter obituary opinion least
monday tuesday wednesday thursday friday saturday sunday january february march april may june
july august september october november december yesterday tomorrow today please see write
month months weeks days second third late early already now again through before until little
past whose yet below since later much fifth four eight former next instead five second should
""".split())
BAD = re.compile(r"(?i)\b(sign up|read more|newsletter|click|select|settings|notifications|guardian|subscribe|contact us|messaging|view this|podcast|porn|rape|suicide|murder|abuse|died|dead|killed|obituary|fuck|shit|death|genocide|sexual|advertisement)\b|https?://|___|…")
TOKEN = re.compile(r"(?<![\w-])[A-Za-z]{3,9}(?![\w-])")


@dataclass(frozen=True)
class Entry:
    answer: str
    clue: str
    topic: str
    url: str
    kind: str
    quality: float


def clean(s):
    s = re.sub(r"[\u00ad\u200b-\u200f\u2060]", "", s)
    return re.sub(r" +([,.!?]|’s\b)", r"\1", " ".join(s.split())).strip(' ."')


def candidates(articles):
    result = []
    for row in articles:
        title = clean(row["title"])
        if BAD.search(title) or re.search(r"(?i)\b(letters?|readers|dies|dumb|strikes on)\b", title):
            continue
        sentences = re.split(r"(?<=[.!?])\s+|\n+", row["body"])
        for kind, lines in [("headline", [title]), ("detail", sentences[:45])]:
            pool = {}
            for i, line in enumerate(lines):
                line = clean(line)
                if (not line or not line[0].isupper() or line.count("“") != line.count("”")
                        or line.count("‘") > line.count("’") or re.search(r"\b(I|me|my|you|us|we|our|WhatsApp)\b", line)):
                    continue
                if not 38 <= len(line) <= 98 or BAD.search(line) or re.search(
                        r"(?i)\b(lecturer|emeritus|prof|co-chair|will be published|professor of|straight.talker|slur)\b|[0-9](am|pm),", line):
                    continue
                if re.search(r"^[A-Z] [a-z]|^(He|She|It|They|We|I|But|And|There|This|That|His|Her|You|As|So|In fact|However)\b", line):
                    continue
                if kind == "detail" and (not re.search(r"\b[A-Z][a-z]{2,}", line[1:]) or
                                         re.search(r'[“”"]|, from |, \d+,|\b(it|this|that|him|her|they|there|them)\b', line)
                                         or len(line.split()) < 7 or line.startswith(("Like ", "Neither ", "Meanwhile,"))):
                    continue
                for match in TOKEN.finditer(line):
                    w = match.group()
                    word = w.lower()
                    if word in SKIP or (kind == "detail" and word in title.lower()):
                        continue
                    clue = line[:match.start()] + "___" + line[match.end():]
                    if word in re.sub("[^a-z]", "", clue.lower()):
                        continue
                    name = w[0].isupper() and (match.start() > 0 or line[match.end():][:2].istitle())
                    if kind == "detail" and not name and row["body"].lower().count(word) < 2:
                        continue
                    familiarity = zipf_frequency(word, "en")
                    quality = (1.5 * name + .8 * (4 <= len(w) <= 7)
                               - 1.3 * max(0, 4.45 - familiarity)
                               - 1.5 * max(0, familiarity - 5.25)
                               + .5 * (match.start() > 0 and match.end() < len(line))
                               - abs(len(line) - 57) / 55 - .025 * i
                               - .8 * word.endswith(("ing", "ed", "ly")))
                    entry = Entry(w.upper(), clue, row["topic"], row["url"], kind, quality)
                    if word not in pool or pool[word].quality < quality:
                        pool[word] = entry
            result.extend(sorted(pool.values(), key=lambda e: -e.quality)[:4])
    return result
