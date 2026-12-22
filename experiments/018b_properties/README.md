# 018B · Material properties helped a little

22 December 2026 · [Protocol](protocol.md) · [Results](results.json) · [018A baseline](../018a_baseline/README.md)

**Keep the current reference (006).** The neural adjustment moved top-five hits from 301 to 313 on 733 questions (41.1% to 42.7%). It recovered 27 hits and lost 15. The paired 95% interval for the gain runs from −0.43 to +3.48 percentage points. First choices improved from 123 to 126, but the result missed both the 338-hit target and the requirement for a positive lower bound. On the separate historical questions the model lost one net top-five hit and seven first choices.

## What helped?

| Adjustment to MiniLM ranking | First | Top 5 | Top 10 | Top 5 gained / lost vs text | Historical top 5 of 180 |
|---|---:|---:|---:|---:|---:|
| None (018A) | 123 | 301 | 406 | — | 104 |
| Family and lifecycle stage, linear | 129 | 310 | 410 | 19 / 10 | 105 |
| Add form and composition, linear | 126 | 313 | 412 | 19 / 7 | 104 |
| All four, neural (primary) | 126 | 313 | 418 | 27 / 15 | 103 |
| Availability only, neural | 120 | 306 | 402 | 11 / 6 | 104 |
| Shuffled training properties, neural | 124 | 304 | 404 | 12 / 9 | 101 |
| Reviewed properties, neural | 124 | 313 | 414 | 25 / 13 | 103 |

Family and stage accounted for nine of the twelve net extra hits in the linear model. Adding form and composition gained six and lost three. Switching from linear to neural gained ten and lost ten. The simpler four-field adjustment had a narrower interval against text (+0.39 to +2.96 points). This was a secondary comparison and also fell short of the target.

The neural model scored 311–314 across five initialisations with fixed text scores. Field availability alone gained five hits and one fixed shuffle gained three. A single shuffle cannot establish how often such changes occur by chance. Reviewed annotations changed just 18 of 733 profiles for these fields, gaining two and losing two against the primary model. This gives little evidence about rich supplier submissions.

## Where the misses occurred

The [post-scoring audit](../../scripts/support018b.py) counts distinct training groups documenting a recorded use, taking the best-supported use where there are several. It uses answers only after ranking. Material mix can also differ across these bands.

| Training groups | Questions | Text top 5 | Neural top 5 | Gained / lost |
|---|---:|---:|---:|---:|
| 0 | 82 | 0 | 0 | 0 / 0 |
| 1–2 | 182 | 78 | 83 | 8 / 3 |
| 3–9 | 396 | 178 | 183 | 16 / 11 |
| 10+ | 73 | 45 | 47 | 3 / 1 |

Of 420 misses, 82 had no available answer, 105 ranked sixth to tenth and 233 ranked lower. Before further tuning, inspect the close misses for distinctions the description omits. Seek independently documented material properties and additional projects for poorly represented uses. An unrecorded suggestion may still be viable.

## How to reproduce

Follow [018A](../018a_baseline/README.md#reproduction) first, keeping the local predictions, then run from the project root.

```sh
python3.14 -m scripts.text018b --snapshot data/replay/017b
python3.14 -m scripts.evaluate018b --snapshot data/replay/017b
python3.14 -m scripts.support018b
python3.14 -m unittest discover -s tests -p '*018b.py'
```

The [text runner](../../scripts/text018b.py) checks the original first ten, recorded answer positions and each seed's first five. In each of the five outer folds, the [adjustment](../../scripts/correct018b.py) learns from practice rankings that exclude both the test fold and the practice question's fold. Only questions with a reachable answer contribute to training. All questions count at evaluation. [Property comparisons](../../scripts/signals018b.py) use up to three distinct training groups per activity. The 10,000 paired bootstrap draws resample connected groups.

The 016 extraction rules were informed by earlier descriptions. Both evaluations have guided development. All 56 reserved questions remain unscored. Only aggregates are published. Scores and predictions stay under ignored data/018b.
