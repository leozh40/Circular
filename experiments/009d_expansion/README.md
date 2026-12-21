# Circular 009D · 612 training examples and 28 reserved questions

18 December 2026 · [Plan](protocol.md) · [Evidence and sources](batch04.csv) · [Coverage](results.json) · [Results](comparison.json)

**Keep the 509-example experiment as the neural comparison point.** The extra 103 examples gave 18 activities a second project or more. On the same 180 development questions, neural top-five hits fell from 107 to 96. Correct first choices fell from 47 to 46. The new data remains available for experiments. The default model is unchanged.

## What entered the dataset

| Measure | 009C | 009D |
|---|---:|---:|
| Training examples | 509 | 612 |
| Documented activity links | 548 | 653 |
| Distinct activities | 137 | 137 |
| Activities represented by one example | 49 | 36 |
| Activities represented by one project | 61 | 43 |
| Connected training groups | 217 | 260 |

The batch includes 189 manually annotated observations from 87 public documents. We screened them against 1,553 earlier records, including rejected observations. We held back 45 for overlap, excluded three proposals, research or shipment records and left six uncertain cases for review. There were no repeated IDs.

Of 135 eligible observations, one repeated the Incador gold recovery link and three documented additional uses for an existing material and project. That left 132 distinct questions. Training received 103 questions from 49 projects in 47 documents, with 105 activity links. The other 28 questions form a separate reserve with 29 activity links.

The [source ledger](batch04.csv) records URLs, source locators, named parties and short material descriptions, sometimes paraphrased. The [coverage file](results.json) reports examples, projects and connected groups for every activity. The larger dataset still has concentrations. One project supplies all 11 new animal feed examples. Earlier use of the word apple in fruit descriptions conservatively blocked a phone manufacturer. The Tyrefield programme was also blocked because earlier club projects cited Ecopneus publications. Shared government portals were screened at document level. Unreported business links and aliases remain possible. Published use establishes neither current demand nor permission for commercial reuse.

## Reserved evaluation

The source grouping and deterministic split are described in the [plan](protocol.md). A group stays together across documents, projects and linked organisations. No reserved row was fitted or scored. For future imports, retain every decision in the cumulative ledger as screening history, including reserved and rejected rows. The 28 questions span 13 groups and 12 activities. Five belong to an activity outside the 612-example vocabulary. Keep them in the evaluation denominator and report training vocabulary coverage separately. The mix is narrow, so expand the reserve before drawing conclusions about new producers.

## Matching on 180 historical cases

The first count requires the recorded activity at position one. The second allows it anywhere in the first five. Gains and losses refer to the shortlist. Each arrow compares 509 with 612. The importer verifies the 509 training file and the comparison reproduces first and top-five counts for every previous method by family and study.

| Method | First | Top five | Gained | Lost |
|---|---:|---:|---:|---:|
| Frequency | 7 → 7 | 16 → 32 | 17 | 1 |
| Exact with frequency fallback | 8 → 9 | 21 → 35 | 15 | 1 |
| Cosine similarity | 34 → 34 | 100 → 94 | 2 | 8 |
| Ridge | 45 → 48 | 92 → 94 | 7 | 5 |
| Cosine with graph | 39 → 40 | 103 → 98 | 2 | 7 |
| Ridge with graph | 50 → 50 | 93 → 95 | 6 | 4 |
| Linear | 49 → 51 | 104 → 98 | 3 | 9 |
| Neural | 47 → 46 | 107 → 96 | 4 | 15 |

| Family | Questions | Neural first | Neural top five |
|---|---:|---:|---:|
| Wood | 48 | 18 → 15 | 36 → 31 |
| Food | 17 | 4 → 5 | 11 → 12 |
| Fibre | 17 | 4 → 3 | 11 → 10 |
| Minerals | 17 | 8 → 8 | 14 → 14 |
| Polymers | 17 | 3 → 3 | 6 → 5 |
| Paper | 4 | 2 → 2 | 2 → 3 |
| Textile | 4 | 3 → 2 | 4 → 3 |
| Unclassified | 56 | 5 → 8 | 23 → 18 |

The neural model recovered the paper mill match for corrugated cardboard and the feed match for surplus bakery products. It dropped flooring for salvaged beams and furniture for railway sleepers. Other uses may be valid. The labels record observed uses only. Older benchmark results have informed collection priorities, so the 180 questions measure development progress.

## Does reducing the influence of large projects help?

After seeing the drop, we ran [three exploratory comparisons](sensitivity.md). Each kept the 509 earlier examples and selected 53 of the 103 new ones, preserving every new project and activity combination. The [results](sensitivity.json) show all selections and scores.

| Selection | First of 180 | Top five of 180 | Wood top five of 48 |
|---|---:|---:|---:|
| 0 | 47 | 100 | 32 |
| 1 | 46 | 99 | 32 |
| 2 | 48 | 96 | 32 |

Reducing repetition recovered up to four of the 11 lost shortlist hits. All three runs remained below 107. This comparison changes both sample size and material mix. It cannot establish a single cause.

## Replay

Run from the repository root with the [original inputs](../009_expansion/README.md) and the 008E cases and results. The scripts rebuild missing 009C exports in a temporary directory, use the existing MiniLM checkpoint, 006D graph and five seeds, and write generated files under data/009d. Join record IDs to ledger IDs for provenance.

```sh
python3.14 -m scripts.expand009d > data/009d-audit.json
cmp data/009d-audit.json experiments/009d_expansion/results.json
python3.14 -m scripts.compare009d > data/009d-check.json
cmp data/009d-check.json experiments/009d_expansion/comparison.json
python3.14 -m scripts.sensitivity009d > data/009d-probe.json
cmp data/009d-probe.json experiments/009d_expansion/sensitivity.json
python3.14 -m unittest discover -s tests
```
