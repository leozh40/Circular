# 008D · Does more wood evidence help?

17 December 2026 · [Study plan](protocol.md) · [48 projects and sources](cases.json) · [Input hashes](lock.json) · [Full results](results.json)

**Adding 24 wood examples raised neural top-five accuracy from 5/24 (20.8%) to 21/24 (87.5%) on projects from separate organisations.** Sixteen projects gained a hit and none lost one. The paired change was +66.7 percentage points, with a 95% bootstrap interval of +45.8 to +83.3 points. The first suggestion was correct on 13/24 after retraining, up from 3/24.

Keep 006 as the reference. This benchmark deliberately targets eight activities that received extra examples. The result applies to that mix. It does not estimate the proportion of real listings that will find a buyer.

## How much did retraining add?

| Neural configuration | First choice | Top five | Top five with shorter names |
|---|---:|---:|---:|
| Original 208 examples | 3/24 | 5/24 | 3/24 |
| Add 24 examples, keep previous neural weights | 9/24 | 20/24 | 15/24 |
| Add 24 examples and refit | 13/24 | 21/24 | 16/24 |

The middle row is an exploratory check added after scoring. Circular uses similarities to stored examples and counts of previous uses as neural inputs. Changing those examples changes predictions even when the network and feature scaling stay fixed. Refitting gained three top-five hits and lost two relative to that middle row. The net gain of one has a paired interval from −12.5 to +20.8 percentage points. Most of the measured improvement was already present with the old weights.

No full test description was an exact match in either training set. Four shorter names matched the expanded set. For the 20 shorter names without an exact match, the neural score rose from 3/20 to 14/20. Requiring a hit on both wordings of a project raised the score from 3/24 to 16/24. Across the five individual seeds, full-description hits ranged from 5 to 6 originally and 20 to 22 after expansion.

## Which uses improved?

Each cell counts neural top-five hits. Each row represents three held-out projects.

| Documented activity | Original | Expanded | Expanded, shorter name |
|---|---:|---:|---:|
| Furniture | 0 | 2 | 1 |
| Flooring products | 0 | 3 | 1 |
| Crafts | 0 | 2 | 2 |
| Particleboard | 0 | 3 | 2 |
| Fuel | 0 | 3 | 3 |
| Pallets | 2 | 3 | 3 |
| Landscape materials | 0 | 2 | 1 |
| Electricity generation | 3 | 3 | 3 |

The expanded model missed three full descriptions. It suggested pallet manufacturing first for both the dining chair project (d04) and the garden mulch project (d38). For the hand-turned pen (d16) it suggested furniture first. The same material can support several uses, and one recorded activity is an incomplete list of acceptable matches.

## Comparison with simpler methods

Top-five hits out of 24 are shown below. Ridge led on shorter names. The neural advantage over cosine and ridge on the main descriptions was one project.

| Method | Original | Expanded | Original, short | Expanded, short |
|---|---:|---:|---:|---:|
| Frequency | 3 | 3 | 3 | 3 |
| Exact with frequency fallback | 3 | 3 | 3 | 3 |
| Cosine | 8 | 20 | 5 | 16 |
| Ridge | 2 | 20 | 3 | 19 |
| Cosine with graph | 8 | 20 | 6 | 16 |
| Ridge with graph | 3 | 20 | 5 | 18 |
| Linear | 6 | 20 | 3 | 17 |
| Neural | 5 | 21 | 3 | 16 |

## Does the model favour these eight activities?

On the new wood projects the eight target activities occupied 92 of 120 shortlist positions after expansion, up from 21. If we randomly reassigned the balanced test labels to those fixed expanded shortlists, the expected score would be 11.5/24. The observed 21/24 suggests some input-specific discrimination. Concentrating most suggestions on eight activities also makes this test easier than a broader one.

| Earlier cohort, separate from the primary test | Original neural top five | Expanded neural top five |
|---|---:|---:|
| 008C wood | 0/8 | 6/8 |
| 008C paper and textiles | 4/8 | 4/8 |
| 008 food, minerals and polymers | 8/15 | 7/15 |
| 008B food, minerals and polymers | 8/12 | 8/12 |

The 008C rows were planned. The last two rows and the shortlist concentration check are exploratory. For the 15 earlier 008 cases, the eight target activities took 12 shortlist positions after expansion, up from one. On used aluminium cans, furniture manufacturing displaced metal recycling from fifth place. On the 12 earlier 008B cases those activities took nine positions, up from two. We used the first description only in these replays.

**Next test.** Reserve a mixed set of fresh projects, including wood uses outside these eight. Compare the original and expanded models with a version that uses the extra evidence only on likely wood queries. Measure misclassified materials and losses in other families before changing the default.

## Evidence and evaluation

- The [48 records](cases.json) describe products and programmes, including internal reuse. They link to operator pages, product sheets, company reports and third-party profiles. The recipient field identifies the business or programme behind the use. An unnamed supplier means a transfer partner was not identified. Public descriptions are evidence of reported use, without independent verification of deliveries, demand or quantities.
- We excluded related Kronospan and EGGER examples after finding earlier evidence from those groups. The retained records passed project, named party and document checks against one another and 1,124 earlier records. Anonymous parties, undisclosed corporate relationships and copied descriptions can escape these checks.
- We wrote a concise English description and a shorter alternative with the use visible. This creates possible annotation bias. The plan preceded collection. The canonical URL hash allocated three projects per activity to training and three to testing. The case file and split were locked before predictions. Test descriptions never enter training.
- Both arms rank 110 activities using the same MiniLM encoder and graph. The expanded training set has 232 questions across 91 groups, up from 208 across 67. Excluding each project's own group leaves 159 trainable questions, up from 129. More historical questions now have support from another project.
- Neural predictions average scores across five fixed seeds. The primary comparison uses the full description once per project. The interval resamples 24 paired projects with replacement 10,000 times using seed 7. It describes sampling variation within this benchmark. It excludes uncertainty about the selection of use cases, annotation and other possible splits.

## Reproduce offline

Restore the [008 inputs](../008_neural_ranking/README.md#reproduce-offline). From the repository root run

```sh
python3.14 -m scripts.evaluate008d
git diff --exit-code -- experiments/008d_wood_training/results.json
python3.14 -m unittest discover -s tests
```

The [runner](../../scripts/evaluate008d.py) verifies inputs, replays 008 through 008C, trains both configurations and writes the aggregate report. The ignored data/008d directory holds the experimental ranker.pt, predictions.json and Circular-008D-comparison.csv. The CSV pairs 384 original and expanded shortlists across 24 projects, two wordings and eight methods. The [tests](../../tests/test_wood008d.py) verify the split, training keys, full replay, CSV hash and 768 ranks. See [007B attribution and terms](../007b_collection/README.md) for the earlier evidence.
