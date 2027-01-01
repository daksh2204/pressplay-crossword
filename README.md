# Pressplay

**One crossword. Three readers. Can all three solve five or six clues out of eight?**

Pressplay turns a day of news into a 9×9 crossword. A sports fan, an entertainment fan and a current affairs fan play the same grid. After each round, the creator uses their guesses to choose the next puzzle.

**[Download the playable demo](https://github.com/daksh2204/pressplay-crossword/raw/refs/heads/main/Pressplay.html)** · [Read the one-page summary](output/Pressplay-notes.pdf) · [Inspect the final puzzles](output/final/) · [View the learning log](output/improvement.json)

Open the downloaded HTML file in a browser. All eight editions, recorded attempts and charts work offline without a server or API key.

![Pressplay desktop](docs/pressplay-desktop.png)

## What did the creator learn?

In round one, the three readers solved **7, 8 and 7** words. The puzzle was too easy. After observing those attempts, the creator would have selected **4 headline clues instead of 7** from the same pool. Article details gave readers an advantage in their favorite topic without making every clue easy for everyone.

| Plays within the 5–6 word target | Initial creator | Trained creator |
|---|---:|---:|
| [Three final days](output/comparison.json) | 5 of 9 | **9 of 9** |
| [Three additional days](output/audit/report.json) | 6 of 9 | **9 of 9** |

Both creators ranked the same candidate grids on each date. The readers stayed fixed. These results measure simulated play. The final dates were reviewed during development, and the additional dates were evaluated separately after the policy was frozen.

| Replay each guess | Inspect each update |
|:---:|:---:|
| [![Agent replay showing the selected reader's attempts](docs/pressplay-replay.png)](docs/pressplay-replay.png) | [![Learning report showing predicted solve rates and actual scores](docs/pressplay-learning.png)](docs/pressplay-learning.png) |

<details>
<summary>See the mobile puzzle and touch keyboard</summary>
<br>
<img src="docs/pressplay-mobile.png" width="340" alt="Pressplay mobile crossword with touch keyboard and synchronized clues">
</details>

## Two-minute tour

1. Select an edition in **Play**. Click a numbered cell, type a word, use Space at crossings and Tab to move on. The newspaper icon opens the source list behind a spoiler warning.
2. In **Agent replay**, choose a reader and step through the actual guesses. Compare the same grid for a different persona. Each reader has a separate memory for that play.
3. In **Learning**, select round one. Examine the change in the number of headline clues that would have been chosen on the same day. Select a later round to see how the estimates settle. The table compares the initial and frozen policies on matched dates.

## Rebuild the run

Python 3.10 or 3.11. From this folder on Windows, use the following commands for a fresh checkout.

```powershell
git clone https://github.com/daksh2204/pressplay-crossword.git
cd pressplay-crossword
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run.py
```

On macOS or Linux, use `.venv/bin/python` in place of `.venv\Scripts\python.exe`. With the environment activated, **`python run.py`** is the complete five-round experiment followed by three frozen evaluations. No edits or human decisions between rounds. The default submission date is January 1, 2027. Running it rebuilds output JSON, web/data.json and the portable HTML. The UI shows saved data, so reopen after a run.

A cold generation run needs internet access to The Guardian's public dated archives and article pages. It can take several minutes. Full text is cached locally in `.news/` and excluded from the repo. Warm runs reuse snapshots and deterministic date seeds. The published metadata is in [sources.json](output/sources.json). Pages may be revised or become unavailable, so a fresh download can change results. If an archive has too few stories the run stops instead of substituting unrelated news. Each day uses up to nine initial articles per topic, plus fallback links when coverage is low. The article's publication timestamp must match the requested UTC date.

For a different submission date, run the following **on the intended day** with the environment activated. This replaces generated files. The example assumes January 3. The script uses training days 18 through 14 days before submission, then the three preceding days for evaluation. The final day will be January 2 in this example. Future submission dates are rejected using the India clock.

```sh
python run.py --submission 2027-01-03
python audit.py
python -m pip install reportlab
python report.py
python -m unittest -v
python check_puzzle.py output/final/final-1.json output/final/final-2.json output/final/final-3.json
```

The audit and PDF are optional for running the engine. The audit uses three additional days 11 through 9 days before submission and never updates the creator. Refresh it before regenerating the notes. Screenshots document the January 1 demo. To edit the frontend, serve `web/` with `python -m http.server 8000 --bind 127.0.0.1 --directory web`, then run `python bundle.py` to refresh the portable version.

## What changed

| Date (2026) | Initial S / E / C | Trained S / E / C |
|---|---|---|
| Dec 29 | 7 / 8 / 7 | 6 / 5 / 5 |
| Dec 30 | 6 / 6 / 6 | 6 / 6 / 6 |
| Dec 31 | 3 / 5 / 6 | 6 / 6 / 6 |

S, E and C denote sports, entertainment and current affairs. The target is 5 or 6 out of 8 for each reader. The [paired run](output/comparison.json) moved from 5/9 to 9/9 plays in range. Mean distance to the band fell from 0.667 words to zero. These dates were inspected while developing editorial filters. In the [additional frozen check](output/audit/report.json) on Dec 21–23 the count changed from 6/9 to 9/9. These small simulations test the specified reader, not human difficulty.

## How it works

- **news.py** collects the daily pool across sports, football, film, music, TV, culture, business, technology, politics and world news. The section sets the topic. **editor.py** masks one word from a headline or article sentence, filters boilerplate and ranks answers using English word frequency, length and context. All clues are missing-word excerpts. Completing the blank reconstructs the source after punctuation and whitespace normalization.
- **grid.py** uses a letter index, seeded search and bounded backtracking. Each new word must intersect an existing one. It checks end caps, side neighbors, conflicts, duplicate stories and answer leakage. It numbers starts in reading order, with a shared number when both directions begin together.
- **player.py** gets clue text, coordinates and a filtered reading list. Its local phrase index ranks adjacent matching tokens on either side of the blank, gives extra weight to two-sided matches and filters by confirmed letters. It takes the strongest match first. Ties or weak evidence lead to a pass. The referee in **engine.py** returns only a correctness bit per guess. No solved letters are sent back. Limits are 3, 4 and 6 consecutive misses. The static UI contains solutions for human play and runs independently from the simulated player.
- **engine.py** pools outcomes into headline, own-topic detail and other-topic detail groups. Each starts with a Beta(0.6875, 0.3125) prior worth one observation. The posterior mean is (hits + 0.6875) / (attempts + 1). Empty guesses count as misses. Unattempted words contribute no observation. Only the creator updates. Scores are predicted by summing the eight probabilities per reader.
- The layout score rewards familiar fills, coverage, crossings, topic variety and balanced directions. It subtracts seven times the sum of squared deviations from 5.5 plus twice the worst squared deviation inside that same multiplier. These fixed weights are design choices. The posterior means are learned. The untrained baseline has identical estimates for every group and uses the same candidate pool. Neither policy gets to replay a puzzle for a better score.
- **run.py** logs predictions, attempts through the saved puzzles, cumulative hits, before/after estimates and the change in headline count under a same-day re-ranking. The re-ranking makes no new player calls. It then freezes the creator for evaluation.

## Review files

- [Three final files](output/final/) · [Five-round log](output/improvement.json) · [Training games](output/training/) · [Baseline games](output/baseline/)
- The supplied checker and example are unchanged. The example's fictional stories are never used to generate editions.
- Eight unit and integration tests cover information separation, memory, crossings, stopping, learning, output integrity, comparisons and source evidence. The evidence test needs cached articles.
- Full article recall makes the player unusually strong on exact phrases. It struggles with paraphrases and has no real-world knowledge. Section labels can be noisy, and proper names can be hard without reading the day's stories. A useful follow-up is a blind human playtest.
- Article titles and short missing-word excerpts are attributed to The Guardian via links on every word. Local Newsreader and DM Sans fonts include their licenses in [web/assets](web/assets/).
