# Circular 009B · 398 training examples

17 December 2026 · [Review plan](protocol.md) · [Source ledger](batch02.csv) · [Activity coverage](results.json) · [All results](comparison.json)

**109 additional examples improved the neural shortlist on the historical questions.** It found the recorded activity in the first five in 102 of 180 cases, up from 88. Correct first choices rose from 39 to 52. Cosine similarity, cosine with the graph and the linear method each got 105 top-five hits. The neural method put the most answers first.

The next [milestone report](../009c_expansion/README.md) evaluates a further batch with more wood examples.

## Evidence and coverage

| Measure | Before | With batch 2 |
|---|---:|---:|
| Project and material examples | 289 | 398 |
| Documented activity links | 320 | 435 |
| Activities | 117 | 134 |
| Activities with just one example | 60 | 59 |
| Connected training groups | 100 | 162 |

We reviewed 136 records from 77 documents. We held back 16 for historical overlap, excluded 2 for insufficient evidence of actual use and left 3 for review. There were 0 repeated IDs and 0 duplicate accepted links. The 115 accepted links yield **109 new examples** from 80 projects in 63 documents. 9 previously single-example activities gained support and 17 new activities entered the training vocabulary.

The 16 overlaps include USG and SARVAL through the [company mapping](ownership.csv). Two proposals or research uses were excluded. The review queue holds aquatic mats, inflatable collection and bedding. Six additional destinations are retained on existing project and material questions. Every accepted record has a stable identifier.

Food manufacturing rose from one example to six across four projects. Textile recycling rose from two to seven across four projects. Of the 134 activities, 73 still depend on a single project. New coverage includes packaging, toys and eyewear. A second project for each would help test whether the evidence transfers.

## Results on the same 180 historical questions

A first-choice hit means the first suggestion matches a recorded use. A top-five hit means at least one recorded use appears anywhere in the first five. Gains and losses count individual questions entering and leaving that set. Each arrow compares 289 with 398 examples.

| Method | First | Top five | Gained | Lost |
|---|---:|---:|---:|---:|
| Frequency | 7 → 7 | 17 → 13 | 1 | 5 |
| Exact with frequency fallback | 7 → 8 | 20 → 17 | 2 | 5 |
| Cosine similarity | 34 → 37 | 88 → 105 | 22 | 5 |
| Ridge | 29 → 43 | 80 → 93 | 24 | 11 |
| Cosine with graph | 35 → 40 | 89 → 105 | 22 | 6 |
| Ridge with graph | 32 → 49 | 81 → 92 | 24 | 13 |
| Linear | 33 → 51 | 90 → 105 | 20 | 5 |
| Neural | 39 → 52 | 88 → 102 | 26 | 12 |

| Original family | Questions | Neural first | Neural top five | Gained | Lost |
|---|---:|---:|---:|---:|---:|
| Wood | 48 | 18 → 18 | 35 → 31 | 0 | 4 |
| Food | 17 | 3 → 4 | 8 → 12 | 4 | 0 |
| Fibre | 17 | 3 → 5 | 4 → 11 | 7 | 0 |
| Minerals | 17 | 7 → 9 | 11 → 13 | 2 | 0 |
| Polymers | 17 | 0 → 4 | 6 → 6 | 3 | 3 |
| Paper | 4 | 0 → 2 | 2 → 3 | 1 | 0 |
| Textile | 4 | 2 → 3 | 2 → 4 | 2 | 0 |
| Unclassified | 56 | 6 → 7 | 20 → 22 | 7 | 5 |

Fibre gained seven top-five hits and food gained four. Wood lost four and gained none. Construction still has 34 training examples, but its appearances in neural shortlists fell from 84 to 25. The composition of the rest of the training bank matters. There are only four questions each for paper and textile.

The exploratory rerun omitted the same 27 construction-only examples from batch one on both sides. With 262 → 371 examples, the neural model scored 45 → 49 first and 92 → 106 in the first five. This changes the sample size and mix together. The [comparison file](comparison.json) includes this check, the cumulative change from 232 and every method by family and study.

## What the evidence supports

The ledger records reported reuse, including internal recovery. Material fields preserve source terminology or a short paraphrase alongside the normalised training phrase. Each URL and locator identifies the evidence. Reports do not verify current buyer demand or establish commercial reuse rights. Unknown ownership, aliases and mirrored publications can escape screening. Multiple inputs from one producer are correlated.

The [original screening rules](../009_expansion/README.md) apply across 1,220 historical records. The nine evaluation sets stay separate from training. Earlier results informed collection priorities, so these are repeated development checks. A fresh test with unseen projects is needed before changing the default.

## Replay

Use the project Python environment and the [original local inputs](../009_expansion/README.md) from the repository root. The comparison refits the prior variants and checks their recorded results before scoring the new batch. It uses the same MiniLM checkpoint, graph, group exclusions and five seeds. All generated training data and shortlists remain in the ignored data/009b folder.

```sh
python3.14 -m scripts.expand009b > data/009b-audit.json
cmp data/009b-audit.json experiments/009b_expansion/results.json
python3.14 -m scripts.compare009b > data/009b-check.json
cmp data/009b-check.json experiments/009b_expansion/comparison.json
python3.14 -m unittest discover -s tests
```
