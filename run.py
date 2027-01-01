"""Run all five learning rounds, then compare two frozen policies on new days."""
import argparse
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import mean

from engine import Model, describe, make, scores, search, estimate, utility, FEATURES
from news import collect
from bundle import bundle

IST = timezone(timedelta(hours=5, minutes=30))


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    indent = None if path.name == "data.json" else 2
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=indent)+"\n", encoding="utf8")
    temp.replace(path)


def dates(submission):
    return [(submission - timedelta(days=d)).isoformat() for d in (18,17,16,15,14,3,2,1)]


def metrics(rows):
    values = [n for row in rows for n in row]
    return {"in_band": sum(5 <= n <= 6 for n in values),
            "mean_distance_to_band": round(mean(max(5-n, n-6, 0) for n in values), 3)}


def run(submission, output, web):
    model = Model()
    training, log, finals, controls, sources = [], [], [], [], {}
    for index, day in enumerate(dates(submission)):
        articles = collect(day)
        sources[day] = [{k:v for k,v in a.items() if k != "body"} for a in articles]
        pool = search(day, articles)
        train = index < 5
        name = f"round-{index+1}" if train else f"final-{index-4}"
        puzzle, mapping = make(day, articles, name, model, pool)
        print(day, name, scores(puzzle), flush=True)
        if train:
            training.append(puzzle)
            before, after = model.observe(puzzle, mapping)
            entries = list(mapping.values())
            n = sum(e.kind == "headline" for e in entries)
            alternative = max(pool, key=lambda layout: utility(layout, after))
            chosen = sum(e.kind == "headline" for e, _, _ in alternative)
            action = (f"On the same stories, the updated creator would pick {chosen} headline "
                      f"clues instead of {n}. " if n != chosen else
                      f"The updated creator would keep {n} headline clues on this day. ")
            log.append(dict(round=index+1, date=day, scores=scores(puzzle), before=before,
                            after=after, features=FEATURES, hits=model.hits.copy(),
                            trials=model.trials.copy(), layouts=len(pool),
                            predicted=[round(x, 2) for x in estimate(entries, before)],
                            headlines=n, details=8-n,
                            revised_headlines=chosen, change=action + describe(before, after)))
        else:
            finals.append(puzzle)
            control, _ = make(day, articles, "baseline-"+str(index-4), Model(), pool)
            controls.append(control)
            print("  baseline", scores(control))
    data = dict(training=training, puzzles=finals, baseline=list(map(scores, controls)),
                submission_date=submission.isoformat(), log=log)
    for p in training + finals + controls:
        group = {"round":"training", "final":"final", "baseline":"baseline"}[p["puzzle_id"].split("-")[0]]
        save(output/group/(p["puzzle_id"]+".json"), p)
    save(output/"improvement.json", log)
    save(output/"sources.json", sources)
    comparison = dict(baseline=metrics(data["baseline"]), trained=metrics(list(map(scores, finals))))
    save(output/"comparison.json", comparison)
    save(web/"data.json", data)
    print(comparison)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission", type=date.fromisoformat, default=date(2027, 1, 1))
    args = parser.parse_args()
    if args.submission > datetime.now(IST).date():
        parser.error("Use a submission date on or before today in India.")
    run(args.submission, Path("output"), Path("web"))
    bundle()
