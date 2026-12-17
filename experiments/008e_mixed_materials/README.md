# 008E · When should Circular use the extra wood examples?

17 December 2026 · [Plan](protocol.md) · [48 projects and sources](cases.json) · [Rule](../../scripts/wood008e.py) · [Input hashes](lock.json) · [Results](results.json)

**Selecting the wood model by keywords kept all 17 original non-wood hits and raised wood hits from 4 to 7.** On full descriptions, the neural top-five score rose from 21/48 (43.75%) to 24/48 (50%). The rule gained four hits and lost one. Its estimated improvement of 6.25 percentage points has a paired 95% bootstrap interval of −2.1 to +14.6 points. The sample remains too small to establish a reliable overall gain. Keep 006 as the reference.

## The same score hid different errors

| Neural ranker | Correct first | Top five | Wood | Non-wood | Short names | Both wordings |
|---|---:|---:|---:|---:|---:|---:|
| Original, 208 examples | 7/48 | 21/48 | 4/16 | 17/32 | 20/48 | 17/48 |
| Expanded, 232 examples | 10/48 | 24/48 | 9/16 | 15/32 | 24/48 | 19/48 |
| Choose by text | 10/48 | 24/48 | 7/16 | 17/32 | 22/48 | 19/48 |

The first four results use the full input description. Short names are a separate top-five check. The last column requires the documented use to appear in both lists for the same project.

- **Using the expanded model everywhere** gained seven hits and lost four. On non-wood projects, it gained the furniture use for recycled HDPE but dropped animal feed for surplus bakery products, steel production for ferrous scrap and bag making for seat belts and airbags.
- **Choosing by text** sent all 32 non-wood projects to the original ranker. That prevented the three losses and also gave up the HDPE gain. The two wood descriptions the rule missed were reclaimed railway sleepers and discarded Christmas trees. The expanded ranker found the documented use for both.
- **Both approaches** missed the cladding use for reclaimed timber strips, originally in fifth place. All five expanded suggestions belonged to the eight activities that had received more examples in 008D.

The earlier aluminium can case was replayed separately. Metal recycling returned to fifth place under the rule. Always expanding had displaced it with furniture manufacturing. This case contributes nothing to the 48-project score.

## Where the gains came from

| Family, full description | In vocabulary | Original | Expanded | Choose by text |
|---|---:|---:|---:|---:|
| Wood, eight targeted uses | 8/8 | 2 | 8 | 6 |
| Wood, other uses | 5/8 | 2 | 1 | 1 |
| Food and drink | 7/8 | 4 | 3 | 4 |
| Paper and textiles | 7/8 | 2 | 2 | 2 |
| Minerals and metals | 8/8 | 8 | 7 | 8 |
| Plastics and rubber | 8/8 | 3 | 3 | 3 |

The last three columns count neural top-five hits. Animal bedding, biochar, mushroom farming, tableware and insulation were outside the 110 activities. These count as misses. On the 43 covered projects, the scores were 21, 24 and 24 respectively.

The eight targeted activities occupied 8 of the 160 non-wood shortlist positions originally, 36 when always expanding and 8 under the rule. Some are valid uses of non-wood material, so this measures how often the suggestions appear. A rise alone does not establish an error.

## What happens with less detail?

The rule recognised 14 of 16 wood descriptions and 8 of 16 short names. For instance, dropping “white oak” from a description of barrel heads removes the wood signal. For both wordings, zero of the 32 non-wood cases were sent to the expanded model. Real mixed-material descriptions may behave differently. The rule checks specific English words, with exclusions for competing materials.

The next useful test is to compare text alone against a supplier-provided material category on new cases. Record the category before looking up the use, allow unknown and mixed inputs, and include wood uses outside the eight. Correctly identifying wood would still leave the gaps in what the model can suggest.

## Controls

Top-five hits out of 48. The [full scores](results.json) also give first-place hits and mean reciprocal rank through five. The expanded linear model had one more full-description hit than the expanded neural model. These cases cannot establish a preferred model after comparing alternatives.

| Method | Original | Expanded | By text | Original short | Expanded short | By text short |
|---|---:|---:|---:|---:|---:|---:|
| Frequency | 3 | 3 | 3 | 3 | 3 | 3 |
| Exact with frequency fallback | 3 | 3 | 3 | 4 | 4 | 4 |
| Cosine | 19 | 24 | 22 | 17 | 17 | 19 |
| Ridge | 16 | 21 | 18 | 13 | 20 | 15 |
| Cosine with graph | 19 | 24 | 22 | 19 | 19 | 19 |
| Ridge with graph | 16 | 22 | 18 | 15 | 20 | 15 |
| Linear | 21 | 25 | 23 | 18 | 22 | 20 |
| Neural | 21 | 24 | 24 | 20 | 24 | 22 |

## Evidence and limits

The plan and keyword list were fixed before collection. We checked named parties, projects and source URLs against 1,172 earlier records and one another. Unnamed suppliers, aliases and corporate links can escape these checks. The cases describe products, processes or demonstrations. The source links establish a reported use and do not verify buyers, commercial transfers or the suitability of a particular batch. Recovery status is unspecified for the Wick heat network.

The test deliberately includes 16 wood cases and eight in each other family. Input descriptions and shorter names were written manually with the use visible. Some materials have multiple components or legitimate destinations. For example, the beverage carton stool is grouped with paper packaging, vehicle textiles with polymers, and dog treats with animal feed. The scorer credits only the listed activity. The rule sees only the description. The 48 projects are a targeted benchmark, so their average is not a forecast of live marketplace accuracy.

The two 008D models were rebuilt with the same frozen MiniLM encoder and five seeds. The original here means the 008D comparison model trained on 208 questions. The expanded model has the same candidates and 24 extra wood examples. Neither uses 008E records in fitting. The primary interval resamples paired projects 10,000 times with seed 7. It does not account for case selection or annotation bias.

## Reproduce offline

Restore the [008 inputs](../008_neural_ranking/README.md#reproduce-offline) and run from the repository root

```sh
python3.14 -m scripts.evaluate008e
git diff --exit-code -- experiments/008e_mixed_materials/results.json
python3.14 -m unittest discover -s tests
```

The [runner](../../scripts/evaluate008e.py) checks historical inputs and replays 008 through the main 008D comparison before evaluating the new projects. The ignored data/008e directory contains predictions.json and Circular-008E-comparison.csv. The CSV has 768 rows pairing three shortlists for each project, wording and method. The [tests](../../tests/test_mixed008e.py) check all 2,304 ranks, the selected lists, the historical can example and the full replay. See [007B attribution and terms](../007b_collection/README.md) for earlier sources.
