# 008B · Do standard material names improve retrieval?

17 December 2026 · [Study plan](protocol.md) · [Paired source descriptions](cases.json) · [Frozen inputs](lock.json) · [Results](results.json)

**Keep the current defaults.** The neural ranker found the recorded activity in its first five suggestions for both published descriptions of **7 of 16 projects (43.75%)**. Normalisation changed 14 of the 32 descriptions. The same seven projects passed before and after. This stricter test requires two successful shortlists per project, so the percentage is not directly comparable with the original 008 single-description score.

## What changed

Two pairs became identical strings. “Waste coffee grounds” and “used coffee grounds” both became “spent coffee grounds”. That pushed fuel manufacturing from second to fourth on both lists. Turning “waste timber” into “waste wood” made both queries identical but neither retrieved furniture manufacturing. Agreement can preserve an error.

On average, the neural shortlists shared 3.25 of five suggestions after normalisation, up from 2.94. First choices agreed on 8 of 16 projects, down from 9. First-choice accuracy on description A stayed at 1/16 and on B fell from 3/16 to 2/16.

| Method | A, before → after | B, before → after | Both, before → after |
|---|---:|---:|---:|
| Frequency | 0 → 0 | 0 → 0 | 0 → 0 |
| Exact name with frequency fallback | 0 → 0 | 1 → 1 | 0 → 0 |
| Maximum cosine | 9 → 9 | 6 → 6 | 6 → 6 |
| Maximum cosine with graph | 9 → 9 | 6 → 6 | 6 → 6 |
| Ridge | 7 → 5 | 5 → 5 | 4 → 4 |
| Ridge with graph | 7 → 6 | 6 → 6 | 5 → 5 |
| Linear | 9 → 8 | 7 → 7 | 7 → 7 |
| Neural | 8 → 8 | 7 → 7 | 7 → 7 |

All counts are top-five hits out of 16. No method gained or lost a project on the two-description measure. For neural ranking, each paired difference was zero. Every bootstrap resample therefore gave zero change, producing a degenerate 95% interval of [0, 0] percentage points. This sample cannot establish that the rules have zero effect elsewhere.

## Where retrieval failed

| Family | Available activity | Neural hits on both, before | After |
|---|---:|---:|---:|
| Food and drink | 4/4 | 3/4 | 3/4 |
| Wood and fibre | 3/4 | 0/4 | 0/4 |
| Minerals and metals | 4/4 | 3/4 | 3/4 |
| Plastics and rubber | 4/4 | 1/4 | 1/4 |

The vocabulary covered 15 projects. Only insulation manufacturing was unavailable. The neural ranker missed both descriptions of each of the three covered wood and fibre cases. A useful next test would distinguish material form and condition, for example whether recovered wood is intact timber or chipped feedstock. Collect these attributes independently of the documented use and test on fresh projects.

**Separate 008 replay.** On the earlier 20 projects and their hand-written variants, neural ranking stayed at 6/20 on both descriptions. Linear ranking rose from 6 to 8, and ridge with the graph rose from 4 to 5. Neither gain appeared on the new projects. The two cohorts are kept separate.

## Evidence and scope

We chose four projects or programmes per family with knowledge of the vocabulary. Each pair comes from two publications, sometimes by the same organisation. Short source phrases were lowercased and trimmed. Some descriptions differ in specificity, such as scrap steel and scrap metal. A recorded activity establishes one documented use. Other uses can be valid. The score does not measure demand, safety or acceptance of a batch.

The [rules](../../scripts/names008b.py) use 179 training names, 48 training aliases, 45 term substitutions and two whole-input abbreviations. Known names are protected. The training set, 110 activities, scoring models and graph from [008](../008_neural_ranking/README.md) stay fixed. The manual rules and study plan were frozen before case collection and the case list was locked before scoring.

## Reproduction and verification

The original local run and the full local replay screened all 1,092 earlier records. An independent rebuild had access to 927 records because the SYMBA workbook was unavailable. The other 165 records only contribute to overlap screening. After recovering the original run, we verified that the scores and comparison CSV checksum matched the rebuild. The full local suite passed all 144 tests, including the five skipped in the rebuild.

Using the previous project list with the archived MAESTRI workbook and annotations reproduced the two 007B group indexes and review CSV byte for byte. The 007C training set, test set and training wordings matched their published SHA-256 checksums. The historical recipient table and MiniLM files passed their fingerprint checks. The rebuilt rankers reproduced 008 scores for both wordings and each recorded seed. Repeated 008B fits gave identical results and comparison CSVs. The rebuild used Python 3.12, CPU PyTorch 2.11.0, NumPy 2.4.2 and Transformers 5.4.0.

For the full evidence pass, restore the [008 inputs](../008_neural_ranking/README.md#reproduce-offline) and run from the repository root in the project environment.

```sh
python3.14 -m scripts.evaluate008b
git diff --exit-code -- experiments/008b_material_names/results.json
python3.14 -m unittest discover -s tests
```

To verify scores independently with the pinned 007C files, recipient table and encoder, run the following test. It checks the aggregate results, all 512 ranks, paired outcomes and comparison CSV checksum. The full evidence audit remains a separate test.

```sh
python3.14 -m unittest discover -s tests -p 'test_names008b.py' -k test_ranking_replay
```

The full runner keeps screening.json, predictions.json and Circular-008B-comparison.csv under the ignored data/008b directory. See [007B attribution and terms](../007b_collection/README.md) for underlying training sources.
