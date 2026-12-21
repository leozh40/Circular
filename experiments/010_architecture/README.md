# 010 · Why more examples reduced shortlist accuracy

18 December 2026 · [Plan](protocol.md) · [Frozen inputs](lock.json) · [Results](results.json)

**Keep the 509-example model as the research benchmark.** Both the examples searched and the way the network scored them contributed to the decline. Equal weighting by project failed the planned shortlist check. Keep the 612-example dataset for research and leave the default unchanged.

## What changed

Circular searches past examples to build six signals for each possible use. These include the closest material match, the average of the three closest matches and how often the activity appeared. The neural network learns how to combine the signals. New examples can change the signals even if the network stays fixed.

| Examples searched | Network trained on | Correct first | Correct in five | Change in top five vs original |
|---|---|---:|---:|---:|
| 509 | 509 | 47 | 107 | — |
| 612 | 509 | 48 | 100 | +1, −8 |
| 509 | 612 | 48 | 102 | +4, −9 |
| 612 | 612 | 46 | 96 | +4, −15 |
| 612 | 612 with equal weight per project | 49 | 94 | +1, −14 |

Each row uses the same 180 development questions, 137 activities, frozen encoder and five seeds. Each network retains its feature scaling. The two original pairings reproduce all saved linear and neural shortlists, including each seed. Results compare with the 509 research model, separate from the 006 reference used by the project.

Of the 15 hits lost when both parts changed, two disappeared when changing only the examples but survived changing only the network. Five showed the reverse pattern. Four disappeared under either change alone, and four disappeared only when both changed. The two effects interact. The combined drop was 6.1 percentage points, with a paired 95% bootstrap interval from −10.6 to −1.2 points over 166 historical groups. Repeated use of these questions limits generalisation.

## What we can rule out

We tested equal project weight in the loss while preserving every eligible question, linked-group exclusions and preprocessing. The result gained six hits and lost eight against the 612 model. Although first choices improved by three, top-five hits stayed below both benchmarks. Further tuning of those weights is a low priority.

A separate, exploratory inspection found that coffin manufacturing appeared on 0, 24 and 17 of the 48 wood shortlists for the original, larger search bank alone and fully retrained model respectively. Two new examples described reclaimed wood and recycled pallet wood. With the old network and larger bank, the label entered all five lost wood shortlists and a sixth case called “waste wood” historically grouped under fibre. With full retraining it entered only two of the five wood losses. This pattern illustrates how a broadly described input can influence many queries. It cannot tell us whether a particular use is feasible or whether an observed match is the only reasonable answer.

## Decision for the next phase

Before adding a more complex network, test whether a shortlist supports a real sourcing decision. Use one recurring requirement such as solid hardwood offcuts for a workshop. Record required dimensions, treatment, quantity and location before seeing matches. Check each suggestion against those constraints and flag missing information. Compare with the current shortlist on the same requests. Count viable leads and time needed to find one. Avoid choosing model settings on the 28 reserved questions.

## Verification

With the existing local 009D training files, predictions and MiniLM checkpoint, run from the repository root

```sh
python3.14 -m scripts.review010
python3.14 -m unittest discover -s tests -p '*010.py'
```

The [review](../../scripts/review010.py) reads only the two training snapshots and saved development predictions from data/009d. It checks fingerprints, repeats the original fits, tests [equal weighting](../../scripts/weight010.py) and saves 900 ranks in data/010/Circular-010-comparison.csv. No new model is installed. The separate evaluation reserve is never read by the review.
