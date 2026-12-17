# 008C · Do form and condition improve material matching?

17 December 2026 · [Plan](protocol.md) · [Cases and sources](cases.json) · [Frozen inputs](lock.json) · [All scores](results.json)

**The neural ranker found the documented use in its top five for 4 of 16 projects with names alone and 4 of 16 with added details.** The richer description gained cashmere recycling but lost the paper mill for used coffee cups. The estimated change was zero percentage points, with a paired 95% bootstrap interval from −18.75 to +18.75 points. Keep 006 as the reference.

## Where the predictions changed

| Input to the neural ranker | First choice correct | In top five | Gained / lost vs name | Mean reciprocal rank through five |
|---|---:|---:|---:|---:|
| Material name | 0/16 | 4/16 | — | 0.115 |
| Add form | 1/16 | 3/16 | 1 / 2 | 0.115 |
| Add condition | 1/16 | 5/16 | 1 / 0 | 0.158 |
| Add both where known | 2/16 | 4/16 | 1 / 1 | 0.177 |

The two correct first choices with both details were denim and cashmere. Adding condition alone gained a single top-five hit, cashmere. This small secondary result needs independent testing. The combined description changed the first suggestion on nine projects. On average only 2.5 of five suggestions stayed on the list.

| Projects | Name | Add form | Add condition | Add both |
|---|---:|---:|---:|---:|
| Wood | 0/8 | 0/8 | 0/8 | 0/8 |
| Paper | 2/4 | 1/4 | 2/4 | 1/4 |
| Textiles | 2/4 | 2/4 | 3/4 | 3/4 |
| Activity in the vocabulary | 4/14 | 3/14 | 5/14 | 4/14 |
| Form reported | 4/9 | 3/9 | 5/9 | 4/9 |
| Condition reported | 3/15 | 2/15 | 4/15 | 3/15 |
| Both reported | 3/8 | 2/8 | 4/8 | 3/8 |

These are neural top-five hits. Subsets overlap. Missing fields leave the corresponding text unchanged. Each project contributes once to a given comparison. Pallet repair and cat litter manufacturing are outside the 110 activities and count as misses. The pallet case ranked pallet manufacturing first with both details. The operator uses parts to repair other pallets, so that prediction receives no credit.

## What the wood misses suggest

A post-hoc review of the training questions found just one input for flooring product manufacturing (mattress foam), two for fuel manufacturing (coffee grounds and olive stones) and one for particleboard manufacturing (wood production residues). Even that last activity missed the top five for untreated recycled wood. Seven wood projects had an available target. Coverage of activity names alone cannot explain the misses.

The next useful test is to add verified wood examples across distinct end uses, hold out other organisations and compare with the same ranker trained without those additions. Reserve fresh projects before tuning. These 16 cases are now diagnostic examples.

## Controls

| Method | Name | Add form | Add condition | Add both |
|---|---:|---:|---:|---:|
| Frequency | 0 | 0 | 0 | 0 |
| Exact with frequency fallback | 0 | 0 | 0 | 0 |
| Cosine | 3 | 4 | 2 | 3 |
| Ridge | 2 | 4 | 3 | 4 |
| Cosine with graph | 3 | 4 | 3 | 4 |
| Ridge with graph | 3 | 5 | 3 | 4 |
| Linear | 3 | 3 | 4 | 4 |
| Neural | 4 | 3 | 5 | 4 |

Each cell counts top-five hits out of 16. All methods use the same four versions per project. Choosing the best method and wording on these cases would bias the estimate.

## Evidence and limits

We screened the [16 source-linked projects and programmes](cases.json) against 1,108 earlier records, including both URLs per 008B project, and against each other. Named parties, project names and source documents were checked. Unnamed recipients and unrecognised aliases could still overlap. The sources document uses, sometimes at programme level. Country can refer to the featured market. A hit only recovers the recorded activity. It cannot confirm a buyer, suitability or acceptance of a particular batch.

Descriptions were manually extracted with the use visible. For example, the input to the mulch supplier is lumber, while chips describe its output. These are purposively selected examples, with three of four paper projects going to mills. The interval resamples these projects 10,000 times with seed 7 and cannot account for selection or annotation bias. No scores are pooled with 008 or 008B.

## Reproduce offline

Restore the [008 inputs](../008_neural_ranking/README.md#reproduce-offline). From the project root run

```sh
python3.14 -m scripts.evaluate008c
git diff --exit-code -- experiments/008c_material_properties/results.json
python3.14 -m unittest discover -s tests
```

The [runner](../../scripts/evaluate008c.py) verifies the locks, refits the unchanged 008 models with 208 questions and five seeds, checks the 008 scores and both 008B cohorts, then evaluates the four input versions without name normalisation. The check on 008 includes every recorded seed. The 008C examples never enter training. The ignored data/008c directory holds predictions.json, the post-hoc wood_training_examples.json and Circular-008C-comparison.csv with 512 rankings. The aggregate report contains the CSV checksum. See [007B attribution and terms](../007b_collection/README.md) for training sources.
