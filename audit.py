"""Independent replication on the middle week, without changing the published run."""
import json
from pathlib import Path
from datetime import date, timedelta
from engine import Model, make, scores, search
from news import collect
from run import metrics, save


def audit():
    data = json.loads(Path("web/data.json").read_text(encoding="utf8"))
    last = data["log"][-1]
    trained = Model(last["hits"], last["trials"])
    rows = []
    for offset in (11, 10, 9):
        day = (date.fromisoformat(data["submission_date"]) - timedelta(days=offset)).isoformat()
        articles = collect(day)
        pool = search(day, articles)
        row = {"date": day}
        for name, model in [("baseline", Model()), ("trained", trained)]:
            puzzle, _ = make(day, articles, name + "-" + day, model, pool)
            row[name] = scores(puzzle)
            save(Path("output/audit")/(puzzle["puzzle_id"]+".json"), puzzle)
        print(row)
        rows.append(row)
    summary = {k:metrics([r[k] for r in rows]) for k in ("baseline", "trained")}
    print(summary)
    save(Path("output/audit/report.json"), dict(rows=rows, summary=summary,
                                                 submission_date=data["submission_date"]))


if __name__ == "__main__":
    audit()
