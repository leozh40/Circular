# 013 · What the additional 103 examples changed

18 December 2026 · [Protocol](protocol.md) · [Full results](results.json)

**Keep the 509-example benchmark and retain all 612 examples for research.** The expanded model found more recorded uses in a broader test, but often placed the right use just outside the first five on the familiar development questions. Counting evidence once per connected group failed both planned checks. The default stays unchanged.

## How often did the recorded use appear in the first five?

| Evaluation questions | Original model, 509 | Original model, 612 | Group support, 612 |
|---|---:|---:|---:|
| Historical development, 180 | 107 (59.4%) | 96 (53.3%) | 95 (52.8%) |
| Held-out groups, 612 | 228 (37.3%) | 249 (40.7%) | 241 (39.4%) |
| Earlier 509 within those folds | 191 | 212 | 206 |
| Added 103 within those folds | 37 | 37 | 35 |

Compare models across each row. The question sets and training sizes differ between rows. For the grouped test, we split 260 connected groups into five folds. Each example was predicted once with its entire group held out. The 509 model trained on 352–445 examples per fold and the expanded models on 436–531. All three saw the same questions. Unavailable recorded uses still count as misses. The original models got 47 and 46 first choices on development and 95 and 102 across folds. The new rule scored 45 and 93 respectively.

## What the expanded data helped

In the grouped test, adding data gained 45 top-five hits and lost 24. The net gain of 21 had two sources.

- Eight hits came from the 21 questions for which a recorded use became available in the fold's training set.
- The other 13 were a net improvement on questions with at least one answer already available.

The gain was concentrated. A single connected group contributed ten net hits. Of 260 groups, 27 improved and 20 declined. Giving every group equal weight in the evaluation changed the hit rate from 42.8% to 45.9%. The question-weighted increase of 3.4 percentage points has an approximate paired 95% bootstrap interval of −0.7 to +8.1 points. It remains uncertain how much the data will help on fresh sources. The bootstrap resamples groups with predictions held fixed. It does not measure retraining uncertainty.

## Why the historical score went down

The expanded model gained four hits but lost 15 on the 180 development questions. On those 15 losses, the best recorded use moved to rank six five times, rank seven eight times and rank eight twice. The number found in the first ten actually rose from 120 to 124. This is a diagnostic. The success measure remains five suggestions.

| Best recorded rank | Original, 509 | Original, 612 | Group support, 612 |
|---|---:|---:|---:|
| 1–5 | 107 | 96 | 95 |
| 6–10 | 13 | 28 | 31 |
| Below 10 | 40 | 36 | 34 |
| No recorded use in vocabulary | 20 | 20 | 20 |

## Decision

The [new rule](../../scripts/support013.py) retains every material description. It uses one strongest match per connected group when averaging the closest matches and counts each group once per use. It cost one development hit and eight grouped hits relative to the expanded model. Stop pursuing that change.

The next experiment should test a second ranking step on the ten leading uses. Learn from competing uses on held-out training groups and evaluate the final five with the same controls. Keep unrecorded uses as uncertain alternatives because the records do not establish that they are unsuitable. Keep the 28 reserved questions separate until a candidate warrants independent testing.

## Reproduction

With the 009D training snapshots, saved development predictions and MiniLM checkpoint available locally, run from the repository root.

```sh
python3.14 -m scripts.evaluate013
python3.14 -m unittest discover -s tests -p '*013.py'
```

The [runner](../../scripts/evaluate013.py) checks the plan, input hashes and encoder. It reproduces the saved top five for both original models and all five seeds before running the folds. It saves per-question rankings and recorded positions locally in data/013/predictions.json. Only the summaries are in this directory. The breakdown of newly reachable uses and exact lost positions is exploratory. The 612 examples informed the study design and the historical set has been examined repeatedly. Neither provides a final independent accuracy estimate.
