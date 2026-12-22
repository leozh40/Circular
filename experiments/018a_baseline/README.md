# 018A · The expanded bank covered more recorded uses

22 December 2026 · [Protocol](protocol.md) · [Frozen folds](folds.json) · [Input hashes](lock.json) · [Results](results.json)

**Use the 733-example bank for the next controlled experiment.** On the same 733 grouped questions, the expanded MiniLM ranker gained 48 top-five hits and lost 31. The 17 extra hits came from broader coverage. There is little evidence that the model got better at ranking answers it could already suggest. The project reference remains 006.

## Matched comparisons

Each arrow goes from the 612-example bank to the 733-example bank. A hit means at least one documented use appeared by the stated position. Other uses may be suitable.

| Questions | First | Top five | Top ten | No recorded use in training vocabulary |
|---|---:|---:|---:|---:|
| All 733 across held-out groups | 118 → 123 | 284 → 301 | 367 → 406 | 109 → 82 |
| Original 612 within those groups | 102 → 99 | 249 → 250 | 318 → 337 | 68 → 61 |
| Added 121 within those groups | 16 → 24 | 35 → 51 | 49 → 69 | 41 → 21 |
| Separate historical 180 | 46 → 49 | 96 → 104 | 124 → 130 | 20 → 20 |

The grouped top-five rate rose from **38.7% to 41.1%**. The increase was 2.32 percentage points using unrounded counts. A paired 95% bootstrap interval over 340 connected groups runs from −0.27 to +5.11 points. The interval includes zero and conditions on the fitted predictions. The earlier 40.7% figure was 249/612 on the original questions only. The 612-example control reproduced the earlier results on all 612 original and 180 historical questions, including each seed’s top five and the ranks of recorded uses.

The added data made an answer available for 27 more questions. It reached the top five in 18 of them. Among the 624 questions with an answer already in the smaller training vocabulary, the larger model gained 30 hits and lost 31. On the separate historical questions the eight extra hits all came from ranking changes. That score remains below the [509-example benchmark](../009c_expansion/README.md) of 107/180.

## What to test in 018B

After scoring, we checked whether a held-out description and a training example for a recorded use had the same field populated. Values can differ. The final column requires two distinct connected training groups supporting the same activity and field.

| Field | Known on query | Comparable in one or more training groups | Comparable in two or more |
|---|---:|---:|---:|
| Material family | 638 | 561 | 469 |
| Lifecycle stage | 316 | 263 | 190 |
| Composition | 126 | 89 | 37 |
| Physical form | 170 | 116 | 77 |
| Treatment | 13 | 0 | 0 |
| Contamination | 3 | 0 | 0 |
| Any of the last four fields | 274 | 185 | 106 |

Test family and lifecycle stage first. Measure the incremental contribution of form and composition on the same folds. Keep missing information explicit. Only 21 rows contain details beyond the short description, so distinguish extraction from additional source evidence. Collect independent treatment and contamination observations before attempting to learn their effects. The audit uses recorded answers only for diagnosis and never selects or scores predictions.

## Reproduction

Follow the [017 handoff](../../docs/DATA_017_HANDOFF.md) to generate data/replay/017b. With the earlier 013 local predictions and MiniLM checkpoint available, run from the project root.

```sh
python3.14 -m scripts.evaluate018a --snapshot data/replay/017b
python3.14 -m unittest discover -s tests -p '*018a.py'
```

The [runner](../../scripts/evaluate018a.py) verifies the 612-row prefix and frozen assignment in 017B row order. It retains all earlier folds and assigns the 80 new groups independently. For each of five folds, both models exclude all test groups and fit on the remaining rows from their own bank. The historical evaluation fits each full bank separately. The [coverage audit](../../scripts/coverage018a.py) runs after prediction. Individual rankings stay under ignored data/018a. The 56 reserved questions remain unscored. These repeated development comparisons cannot establish performance on new customers.
