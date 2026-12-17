# 007C · Preparing the next recipient experiment

17 December 2026 · [Study plan](protocol.md) · [Decisions](review.csv) · [Training wordings](aliases.csv) · [Reproducible counts](results.json)

**66 new training questions and 26 held-out questions are ready for 007D.** Adding the training questions to 006D would expand the fit from 142 to 208 questions and from 75 to 110 distinct recipient activities. No model was trained and no accuracy was measured in this step.

## What survived review

| Disposition of the 194 groups from 007B | Groups | Decision |
|---|---:|---|
| Material input | 73 | Keep for the primary task |
| Intermediate processing | 17 | Keep the processor activity explicit |
| Direct reuse | 7 | Keep for the primary task |
| Heat or power, fuel, water | 61 | Separate 32 heat or power, 11 fuel and 18 water observations |
| Unresolved | 36 | Keep the evidence and individual reasons for deferral |

All 208 underlying record IDs are accounted for. Each decision number refers to the corresponding group in the checksum-verified 007B review CSV. Blank override fields retain the source wording with case and spacing normalised. In group 86, the starting material was bagasse but the farm received ash. In group 107, scrap wood supplied space heating to a metalworking firm. Neither establishes a direct feedstock match. The auxiliary rows are retained for a future energy or water study. The original 006D benchmark still contains some utility uses, so the scope of the historical labels is broader.

The primary 97 groups collapse to 92 questions when a project reports multiple recipients for one input. Each question has a set of acceptable activity labels. This preserves, for example, the two uses of wooden pallets in the Canadian pilot. The 66 training questions represent 65 distinct material and activity pairs. Three of those pairs also appear in the historical fit. Retain the independent project observations while tracking the overlap.

## What is independent

We grouped projects connected by a shared source document or recognised participant, including suppliers that recur as recipients. We included deferred records while linking and checked earlier parties and test sources. Company aliases are conservative and incomplete. Anonymous parties can still overlap. A publication can cover multiple unrelated projects, so this method can also group more than necessary.

We reserved 12 of 47 connected groups with primary examples using a fixed hash order before writing aliases. The split does not use model scores. The earlier tests remain separate.

| Partition | Questions | Projects | Connected groups | More than one answer |
|---|---:|---:|---:|---:|
| New training | 66 | 43 | 35 | 2 |
| New test | 26 | 14 | 12 | 2 |

Four of the 26 test materials already occur by exact normalised name in the combined training data. This tests transfer to new projects. It does not require every material to be unfamiliar.

**Label availability limits the score.** For 12 of 26 test questions, the original 006D vocabulary contains at least one correct activity. With the extra training examples this rises to 16 of 26. A ranker restricted to the expanded label set could therefore score at most 61.5% on these questions, even with perfect ordering. Examples of missing activities include insulation manufacturing and mushroom farming. Report all 26 in 007D, plus the subset answerable by both models. The sample is small and some labels differ in specificity. Review changes in rank and coverage separately.

## Wording and model inputs

The 48 distinct hand-written alternatives yield 58 additional wording rows because some inputs recur across projects. The weighted file contains 124 rows with total weight 66. A question with two alternatives has three rows weighted one third each. The aliases preserve qualifiers such as “ferrous” in spent foundry sand. We excluded aliases for inputs shared with earlier tests or the new holdout. No test question was augmented.

For 007D, compare 006D, the expanded unaugmented set, then the expanded weighted set on the same test projects. Use only the input text for embeddings. Apply the row weights during fitting or average vectors per question as a separately reported method. Do not let additional wordings multiply frequency votes. Keep recipient names, outputs, projects, sources, roles and activity labels out of the encoder. Benchmark label coverage is a separate calculation from ranking accuracy.

## Reproduce locally

Use the project environment and the [007B replay](../007b_collection/README.md#reproduce). Keep the earlier 005 CSV and evidence index. No download, model weights or fit is needed once those inputs are in place.

```sh
python3.14 -m scripts.prepare007c > data/007c-audit.json
cmp data/007c-audit.json experiments/007c_preparation/results.json
python3.14 -m unittest discover -s tests
```

The local data/007c directory contains the following outputs. The report pins their SHA-256 hashes.

- Circular-007C-review.csv records each decision alongside the original terms and source IDs.
- train.jsonl and test.jsonl contain one row per project and material, with all accepted activities.
- train_wordings.jsonl contains the weighted training texts.
- auxiliary.jsonl and hold.jsonl preserve excluded groups. The split field in auxiliary rows only identifies related projects.
- coverage.jsonl lists available and missing test labels for evaluation only.

The review uses source annotations and the [Cambridge MAESTRI library](https://doi.org/10.17863/CAM.12608) by Evans, Benedetti and Holgado Granados (2017). Selected and adapted MAESTRI records and wording retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See [007B source terms and limits](../007b_collection/README.md). This is a research preparation step. Current demand, batch suitability and rights for commercial use remain unverified.
