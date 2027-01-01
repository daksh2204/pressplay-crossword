"""Typeset a one-page run report from the measured results. Requires reportlab."""
import json
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def report():
    d = read("web/data.json")
    last = d["log"][-1]
    audit_path = Path("output/audit/report.json")
    audit = read(audit_path) if audit_path.exists() else {}
    result = read("output/comparison.json")
    w,h = A4
    c = Canvas("output/Pressplay-notes.pdf", pagesize=A4)
    c.setTitle("Pressplay | How the creator learns")
    ink, orange = "#201f1c", "#c93d0b"
    c.setFillColor("#faf8f1")
    c.rect(0,0,w,h,fill=1,stroke=0)

    def text(x, y, value, face="Helvetica", size=11, color=ink):
        c.setFillColor(color)
        c.setFont(face,size)
        c.drawString(x,h-y,value)

    def rule(y):
        c.setStrokeColor("#aba69a")
        c.line(40,h-y,w-40,h-y)

    text(40,44,"Pressplay", "Times-BoldItalic",23)
    text(330,42,"CROSSWORD ENGINE     /     "+d["submission_date"], "Courier-Bold",10)
    rule(58)
    text(40,106,"One grid, three readers.", "Times-Bold",36)
    text(41,131,"The goal is for each reader to solve five or six of the same eight words.", size=12)
    for x, name, value in [(40,"BASELINE",str(result["baseline"]["in_band"])+" / 9"),
                          (219,"AFTER TRAINING",str(result["trained"]["in_band"])+" / 9"),
                          (398,"MEAN DISTANCE",str(result["trained"]["mean_distance_to_band"]))]:
        text(x,167,name,"Courier-Bold",10)
        text(x,199,value,"Times-Bold",28,orange)
    text(40,219,"Counts are plays in range. Distance is the number of words outside the 5-6 band per play.",size=10)
    rule(235)
    y = 263

    def section(title, body):
        nonlocal y
        text(40,y,title,"Times-Bold",17)
        y += 19
        for line in simpleSplit(body,"Helvetica",11.3,w-80):
            text(40,y,line,size=11.3)
            y += 15
        y += 15

    section("What makes a fair puzzle?",
            "A reader sees all headlines and full articles in one topic. A detail buried in a cricket story can "
            "help the sports fan catch up without giving everyone an easy point. The creator searches up to "
            "750 connected layouts per day, balancing word familiarity, grid coverage and the biggest predicted "
            "miss from 5.5. Averages alone can hide a frustrated reader.")
    a,b,t = last["after"]
    first = d["log"][0]
    section("What the attempts changed",
            f"All three solve estimates started at 68.75%. A beta-binomial update counts only attempted words, "
            f"including passes. After five rounds the estimates were {a:.1%} for headlines, {b:.1%} for details "
            f"in a reader's topic and {t:.1%} for other details. Re-ranking round one's original options after "
            f"its feedback changes the headline count from {first['headlines']} to {first['revised_headlines']}. "
            "The player stays fixed and starts fresh each time.")
    extra = ""
    if audit.get("submission_date") == d["submission_date"]:
        s = audit["summary"]
        extra = (f" A separate check on three additional dates with the policy frozen went from "
                 f"{s['baseline']['in_band']}/9 to {s['trained']['in_band']}/9 in range.")
    delta = result["trained"]["in_band"] - result["baseline"]["in_band"]
    section("Did it improve?",
            f"The untrained and trained policies ranked the same layouts for the same three dates. The change "
            f"was {delta:+d} in-range plays. Neither policy learned from these plays. I reviewed the final dates "
            "during development to refine editorial filters, so the comparison is exploratory." + extra)
    section("Why these tools?",
            "I chose backtracking over asking a language model to draw grids. Every crossing is checked before "
            "placement. Missing-word excerpts keep clues traceable and avoid API costs. I rejected changing the "
            "player or regenerating puzzles until scores looked right. Each policy plays its selected grid once.")
    section("Where the simulation falls short",
            "The reader retrieves phrases using nearby words and confirmed letters. It has unusually precise "
            "recall, takes strong matches first and often passes instead of guessing. It misses synonyms and "
            "cultural knowledge. One publisher and a few dates limit what these results say about human difficulty. "
            "The next test would compare human solve rates with the predictions on fresh editions.")
    assert y < 807, y
    rule(800)
    text(40,819,"DUBDUB    /    AI ENGINEERING INTERNSHIP", "Courier",9)
    text(w-86,819,"01 / 01","Courier",9)
    c.save()


if __name__ == "__main__":
    report()
