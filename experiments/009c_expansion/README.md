# Circular 009C · 509 training examples

17 December 2026 · [Review plan](protocol.md) · [Source ledger](batch03.csv) · [Activity coverage](results.json) · [All results](comparison.json)

**Circular passed the 500-example milestone.** The neural model put the recorded activity in the first five for 107 of 180 cases (59.4%). That is five more than at 398 examples and 13 more than at the original 232. Correct first choices fell from 52 to 47 in the latest batch. The best first-choice result at 509 came from ridge with the graph (50). The neural model had the most top-five hits of the eight methods at this size.

The 509 training examples cover 260 distinct project identifiers. There are 491 more examples to collect for the 1,000 milestone. Keep the current default while we gather independent projects and reserve a fresh evaluation set.

## Evidence and coverage

| Measure | Before | With batch 3 |
|---|---:|---:|
| Project and material examples | 398 | 509 |
| Documented activity links | 435 | 548 |
| Activities | 134 | 137 |
| Activities with just one example | 59 | 49 |
| Connected training groups | 162 | 217 |

We reviewed 124 records from 64 documents. We held back 7 for historical overlap, excluded 2 for insufficient evidence of actual use and left 2 for review. There were 0 repeated IDs and 0 duplicate accepted links. The 113 accepted links yield **111 new examples** from 59 projects in 57 documents. 11 previously single-example activities gained support and 3 new activities entered the training vocabulary.

The exclusions include a battery pilot and a fly ash delivery without evidence of its end use. The review queue holds a broad biomass destination and a generic apple leather description. The seven historical overlaps include Aquafil, linked to the prior AquafilSLO record in the [extra company mapping](ownership03.csv). The importer also applies the [second batch mapping](../009b_expansion/ownership.csv). It checks both sides of the comparison.

Two examples each have two supported destinations. The Remade from Pallets workshop turns reclaimed wood into furniture and crafts. Gravita Ghana recovers lead and plastic from the same battery input. Each contributes one question.

**Coverage matters.** Packaging grew from one example at one project to seven at six projects. Paper mills grew from seven to 21 examples across nine projects. Twelve of those 21 describe distinct crop residues in one Favini product range. The importer keeps all twelve in one training group. The 12 composite surface examples come from just two producers. Of 137 activities, 61 still depend on one project. Seek additional producers for these activities before adding further inputs from the same sites.

## Results on the same 180 historical questions

A first-choice hit means the first suggestion matches a recorded use. A top-five hit means at least one recorded use appears anywhere in the first five. Gains and losses count individual questions entering and leaving that set. Each arrow compares 398 with 509 examples.

| Method | First | Top five | Gained | Lost |
|---|---:|---:|---:|---:|
| Frequency | 7 → 7 | 13 → 16 | 7 | 4 |
| Exact with frequency fallback | 8 → 8 | 17 → 21 | 8 | 4 |
| Cosine similarity | 37 → 34 | 105 → 100 | 4 | 9 |
| Ridge | 43 → 45 | 93 → 92 | 9 | 10 |
| Cosine with graph | 40 → 39 | 105 → 103 | 4 | 6 |
| Ridge with graph | 49 → 50 | 92 → 93 | 9 | 8 |
| Linear | 51 → 49 | 105 → 104 | 5 | 6 |
| Neural | 52 → 47 | 102 → 107 | 10 | 5 |

| Original family | Questions | Neural first | Neural top five | Gained | Lost |
|---|---:|---:|---:|---:|---:|
| Wood | 48 | 18 → 18 | 31 → 36 | 5 | 0 |
| Food | 17 | 4 → 4 | 12 → 11 | 0 | 1 |
| Fibre | 17 | 5 → 4 | 11 → 11 | 1 | 1 |
| Minerals | 17 | 9 → 8 | 13 → 14 | 1 | 0 |
| Polymers | 17 | 4 → 3 | 6 → 6 | 1 | 1 |
| Paper | 4 | 2 → 2 | 3 → 2 | 0 | 1 |
| Textile | 4 | 3 → 3 | 4 → 4 | 0 | 0 |
| Unclassified | 56 | 7 → 5 | 22 → 23 | 2 | 1 |

The five net extra shortlist hits came from wood. Furniture manufacturing entered the shortlist for timber from broken pallets, and craft manufacturing entered it for reclaimed oak whisky barrels. The model dropped paper mills from the corrugated cardboard shortlist. For glass from dismantled windows it moved composite surfaces ahead of flat glass manufacturing, leaving the documented answer in the first five. More plausible alternatives can displace a recorded use.

The wood total returned to 36 of 48, exactly the original 232-example level. Gains since the original training set include fibre (5 to 11) and food (9 to 11). Family labels come from the original studies. The 56 unclassified cases include some wood and food descriptions.

The exploratory rerun omitted the same 27 construction-only examples from batch one on both sides. With 371 → 482 examples, the neural model scored 49 → 48 first and 106 → 110 in the first five. This changes the sample size and mix together. The [comparison file](comparison.json) includes this check, the cumulative change from 232 and every method by family and study.

## What the evidence supports

The ledger records reported reuse, including internal recovery. Material fields preserve source terminology or a short paraphrase alongside the normalised training phrase. Each URL and locator identifies the evidence. Reports do not verify current buyer demand or establish commercial reuse rights. Unknown ownership, aliases and mirrored publications can escape screening. Multiple inputs from one producer are correlated.

The [original screening rules](../009_expansion/README.md) apply across 1,220 historical records. The nine evaluation sets stay separate from training. Earlier results informed collection priorities, so these are repeated development checks. A fresh test with unseen projects is needed before changing the default.

## Replay

Use the project Python environment and the [original local inputs](../009_expansion/README.md) from the repository root. The comparison refits the prior variants and checks their recorded results before scoring the new batch. It uses the same MiniLM checkpoint, graph, group exclusions and five seeds. All generated training data and shortlists remain in the ignored data/009c folder.

```sh
python3.14 -m scripts.expand009c > data/009c-audit.json
cmp data/009c-audit.json experiments/009c_expansion/results.json
python3.14 -m scripts.compare009c > data/009c-check.json
cmp data/009c-check.json experiments/009c_expansion/comparison.json
python3.14 -m unittest discover -s tests
```
