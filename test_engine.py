import json
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import date

import check_puzzle
from engine import Model, scores, referee
from editor import Entry, clean
from player import Slot, solve
from run import dates, metrics


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


class PlayerTests(unittest.TestCase):
    def test_no_evidence_or_memory(self):
        slot = Slot("1A", "A team from ___ won today", (0, 1, 2, 3))
        guesses = []
        for reading in [["A team from Rome won today"], []]:
            solve([slot], reading, 3, lambda k, g: guesses.append(g))
        self.assertEqual(guesses, ["ROME", ""])

    def test_streak_and_blind_input(self):
        words = read("sample_puzzle.json")["words"]
        for who, limit in check_puzzle.LIMIT.items():
            result = referee(words, who, [], limit)
            self.assertTrue(result["gave_up"])
            self.assertEqual(len(result["attempts"]), limit)
        with patch("engine.solve") as spy:
            referee(words, "sports_fan", [], 3)
            for slot in spy.call_args.args[0]:
                self.assertEqual(set(vars(slot)), {"clue", "cells", "id"})

    def test_crossing_disambiguates(self):
        slots = [Slot("1A", "The ___ won", (0,1,2)),
                 Slot("1D", "The ___ scored a historic goal today", (0,3,4))]
        attempts = []
        def submit(k, guess):
            attempts.append(guess)
            return True
        solve(slots, ["The dog won", "The cat won", "The captain scored a historic goal today",
                      "The cub scored a historic goal today"], 3, submit)
        self.assertEqual(attempts, ["CUB","CAT"])

    def test_only_observed_guesses_count(self):
        e = Entry("PARIS","City of ___","sports","url","detail",1)
        model = Model()
        model.observe({"plays":[dict(persona="sports_fan", attempts=[dict(word="1A",guess="PARIS")])]},
                      {"1A":e, "2D":e})
        self.assertEqual(model.trials, [0,1,0])
        self.assertGreater(model.rates()[1], model.rates()[0])


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read("web/data.json")

    def test_dates_and_freeze_boundary(self):
        d = self.data
        actual = [p["news_date"] for p in d["training"]+d["puzzles"]]
        self.assertEqual(len(set(actual)), 8)
        self.assertEqual(actual, dates(date.fromisoformat(d["submission_date"])))
        self.assertEqual(len(d["log"]), 5)
        for i, item in enumerate(d["log"]):
            self.assertEqual(item["scores"], scores(d["training"][i]))
            if i:
                self.assertEqual(item["before"], d["log"][i-1]["after"])

    def test_files(self):
        d = self.data
        for group, key in [("training","training"), ("final","puzzles")]:
            for p in d[key]:
                self.assertEqual(p, read(f"output/{group}/{p['puzzle_id']}.json"))
                self.assertEqual(check_puzzle.check(p), [])
                self.assertEqual(len({w["source"]["url"] for w in p["words"]}), 8)
                for w in p["words"]:
                    self.assertEqual(w["clue"].count("___"), 1)
                    self.assertNotIn("example.com", w["source"]["url"])

    def test_paired_comparison(self):
        comparison = read("output/comparison.json")
        self.assertEqual(comparison["trained"], metrics(list(map(scores, self.data["puzzles"]))))
        for i, p in enumerate(self.data["puzzles"],1):
            baseline = read(f"output/baseline/baseline-{i}.json")
            self.assertEqual(check_puzzle.check(baseline), [])
            self.assertEqual(baseline["news_date"], p["news_date"])
            self.assertEqual(scores(baseline), self.data["baseline"][i-1])
        self.assertEqual(comparison["baseline"], metrics(self.data["baseline"]))

    def test_provenance(self):
        for p in self.data["training"] + self.data["puzzles"]:
            path = Path(".news")/(p["news_date"]+".json")
            if not path.exists():
                self.skipTest("Run the engine first to cache article bodies")
            sources = {row["url"]:row for row in read(path)}
            for w in p["words"]:
                doc = sources[w["source"]["url"]]
                self.assertEqual(doc["published_date"], p["news_date"])
                self.assertEqual(doc["topic"], w["topic"])
                self.assertIn(w["clue"].replace("___", w["answer"]).casefold(),
                              clean(doc["title"]+" "+doc["body"]).casefold())


if __name__ == "__main__":
    unittest.main()
