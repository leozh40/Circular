# 007 · Does material compatibility improve the shortlist?

17 December 2026 · [Plan](protocol.md) · [Study inputs](lock.json) · [New cases and sources](new.json) · [All scores](results.json) · [Wording check](sensitivity.json)

**Keep 006 as the reference.** On nine new projects, the graph gave similarity search one extra correct answer. The gain depended on the wording of one material. The graph also moved flat glass manufacturing out of the top five for wood offcuts. That is useful for reviewing recommendations, but the evidence for a general accuracy improvement is weak.

## New projects

A hit means the list contains the recorded recipient activity. Each cell shows the original count followed by the count after reranking. An unobserved activity counts as a miss. Seven of nine target labels were available to both fits.

| Training set | Ranking | First choice | Top five | Gains / losses in top five |
|---|---|---:|---:|---:|
| 006 | MiniLM similarity | 2 → 3 | **4 → 5** | 1 / 0 |
| 006 | MiniLM + ridge | 0 → 2 | 4 → 4 | 0 / 0 |
| 006D | MiniLM similarity | 1 → 2 | 4 → 5 | 1 / 0 |
| 006D | MiniLM + ridge | 0 → 1 | 3 → 4 | 1 / 0 |

**Where the gain came from.** For the Singapore road trial (n01), similarity ranked construction sixth with 006 and seventh with 006D. Both moved to first because a European paper mill ash case documented road construction. These are different ashes. The rule identifies a historical analogy and cannot verify suitability. The [Singapore environmental agency](https://www.nea.gov.sg/docs/default-source/envision/our-environment---safeguard-nurture-cherish.pdf#page=66) also describes using treated bottom ash in a trial. For 006D ridge, the extra hit was Australian timber used in particleboard (n08).

**Post-hoc wording check.** With either spelling of “stabilized”, the ash case moved to first. With “treated incinerator bottom ash”, the generic treatment precaution switched the graph off. Construction stayed sixth for both fits. Under that description the primary comparison would be 4/9 against 4/9. These are alternative descriptions of one project, never extra observations. We left the original rules and scores unchanged.

**Selection limits.** We collected nine documented projects from five countries without inspecting their scores. The sample includes trials and projects with unnamed suppliers. The records describe activities, sometimes using broad labels such as construction (three cases). We screened projects, sources and participants against previous evidence and one another, excluding a project with the same glass group as training. Name checks can miss aliases. Two UK cases are distinct projects reported in the same programme literature. The cases are a convenience sample. Two targets, bakery and skateboard deck manufacturing, were outside both vocabularies. Reranking cannot recover them.

## Replays

These projects were seen during earlier evaluations. They stayed out of training. The original top-one, top-five and truncated reciprocal rank scores reproduced for each comparison.

| Set | Fit | Ranking | First choice | Top five | Rule conflicts displaced |
|---|---|---|---:|---:|---:|
| Japan, 16 | 006 | Similarity | 6 → 7 | 9 → 9 | 2 |
| Japan, 16 | 006 | Ridge | 5 → 7 | 8 → 8 | 4 |
| Japan, 16 | 006D | Similarity | 7 → 7 | 10 → 10 | 3 |
| Japan, 16 | 006D | Ridge | 5 → 7 | 9 → 9 | 4 |
| Earlier five | Either | Similarity | 0 → 0 | 1 → 1 | 0 |
| Earlier five | Either | Ridge | 0 → 0 | 0 → 0 | 0 |

No documented top-five hit was lost. Some correct answers moved down, including biogas from first to second for fruit and vegetable trimmings in 006D similarity. No rule conflicts were displaced on the nine new cases. Conflicts are mismatches to specific example routes, not independently verified errors. A replacement may be just as unhelpful. For example, 006 similarity replaced particleboard with the stone and ceramic industry for food manufacturing residues.

## How the graph works

Each path connects a material and its form to a cited process, output and activity. The [graph rules](../../scripts/graph007.py) annotate 14 European cases for 006 and add eight South African and Chilean examples for 006D. Multiple paths can end at the same activity. Wood ash went into clay, while charred wood provided kiln heat. The graph preserves that distinction. Historical labels without a process annotation remain available.

We use only the material name at prediction time. Each method orders its full label set using the frozen MiniLM encoder and the original similarity or ridge scoring. Within the first ten, a stable sort puts analogous paths first, unresolved ones next and narrow route mismatches last. The first five become the shortlist. This is a manually defined ranking rule. No graph neural network was trained. Geography and Chilean destination prediction are unchanged.

**Wood offcuts diagnostic.** With 006 similarity, particleboard moved from second to first and flat glass dropped from fifth. With 006D ridge, flat glass dropped from first and particleboard rose from fifth to first. Wood offcuts were a known development example, excluded from the nine. The rules still generalise broadly from a single example. For instance, the board rule accepts most wood forms as analogies and the ash rule groups different combustion residues. Confirming inputs, specifications and demand requires separate evidence.

## Reproduce

Use the [006 setup](../006_transfer/README.md#reproduce), including the pinned local encoder, historical CSV and 005 evidence index. No Chilean workbooks or saved model fits are needed. Run from the repository root.

```sh
python3.14 -m unittest discover -s tests
python3.14 -m scripts.compatibility007
python3.14 -m scripts.sensitivity007
git diff --exit-code -- experiments/007_compatibility/results.json experiments/007_compatibility/sensitivity.json
python3.14 -m scripts.compatibility007 --material "wood offcuts"
```

The study lock checks the plan, graph rules, new cases and prior results. Earlier input checks remain in force. Per-project predictions stay in the ignored local data/007 directory. The wording test uses zero for an answer missing from the top five. The lock records this study locally, without external preregistration.

**Next step.** Test equivalent material descriptions and process-specific constraints on a larger independent set. Report label coverage separately. Compare any learned ranker with both the unchanged baseline and these rules.
