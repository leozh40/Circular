# 008 · Can a neural ranker improve the shortlist?

17 December 2026 · [Evaluation plan](protocol.md) · [Cases and sources](cases.json) · [Input checksums](lock.json) · [All scores](results.json)

**Keep 006 as the reference.** On 20 fresh cases, the neural network placed a documented activity in the first five suggestions 8 times, compared with 6 for maximum similarity. Rewording the same materials reversed that lead. The neural model found 6 and similarity found 9. Both scored 6/26 on the separate 007D replay.

## What changed for users

On the original descriptions, neural ranking added three hits over similarity and lost one. Their paired difference was +10 percentage points. The 95% bootstrap interval runs from −10 to +30 points, resampling the 20 projects with replacement. It describes uncertainty within this small, deliberately selected sample. Neither the interval nor the hit rate estimates performance on a representative market.

| Material | Documented activity | Similarity rank | Neural rank |
|---|---|---:|---:|
| [Used aluminium beverage cans](https://de.novelis.com/wp-content/uploads/2024/11/ASI-Audit-Report-Novelis-UK-Latchford-Certificate-125-PS-Rev-3.pdf#page=5) | Metal recycling | Miss | 5 |
| [Ferrous scrap](https://nucor.com/wp-content/uploads/nucor-resources-SASB-index.pdf#page=2) | Iron and steel production | Miss | 1 |
| [Discarded HDPE milk bottles](https://www.veolia.co.uk/dagenham-plastic-facility-pf) | Plastic recycling | Miss | 2 |
| [Post-consumer waste timber](https://kronospan.com/en_IE/ajax/express_services/download?args%5B0%5D=express-services&args%5B1%5D=downloads&args%5B2%5D=United-Kingdom&args%5B3%5D=certificates-and-datasheets&args%5B4%5D=uk-sustainability-esg-report-2022-2023.pdf#page=74) | Particleboard manufacturing | 2 | Miss |

For the cans, the neural model actually ranked plastic recycling first. Even a top-five hit can conceal a poor first choice. Only three neural first choices matched the specified activity. A different activity can also be a legitimate but undocumented use.

## Comparisons

All methods have the same 208 training questions and 110 candidate activities. MRR@5 gives a first-place match one point, a second-place match half a point and a miss zero, averaged over all questions. The final two columns use the same cases reworded and an older test set respectively.

| Method | First, of 20 | Top five, of 20 | MRR@5 | Reworded, of 20 | 007D, of 26 |
|---|---:|---:|---:|---:|---:|
| Frequency | 0 | 1 | 0.017 | 1 | 4 |
| Exact lookup with frequency fallback | 0 | 1 | 0.017 | 1 | 6 |
| Maximum cosine | 2 | 6 | 0.188 | 9 | 6 |
| Maximum cosine with graph | 3 | 6 | 0.213 | 9 | 6 |
| Ridge | 1 | 4 | 0.108 | 6 | 5 |
| Ridge with graph | 1 | 4 | 0.108 | 7 | 5 |
| Linear model with six features | 2 | 6 | 0.168 | 8 | 6 |
| Neural model with six features | 3 | 8 | 0.245 | 6 | 6 |

Each of five neural initialisations scored 8/20. The linear runs scored 5 or 6. The neural ensemble added unsold food and aluminium cans to the linear model's original hits. The separate 007D replay reproduced all six previous baseline scores. Neural ranking there gained industrial plastic waste and lost pastry waste relative to similarity.

**Wording matters.** Changing “unsold food products” to “food that went unsold” displaced biogas production from fifth place. Changing “crumb rubber from worn tyres” to “ground rubber from used tires” displaced the asphalt plant from second. Similarity gained hits for chopsticks, ferrous scrap and milk bottles. The neural model kept its first suggestion on 14/20 and similarity on 10/20. Stability alone can preserve a wrong suggestion. These are paired hand-written probes and some change specificity. We count each project once.

| Family | Cases | Answer available | Similarity hits | Linear hits | Neural hits |
|---|---:|---:|---:|---:|---:|
| Food and drink | 5 | 4 | 3 | 2 | 3 |
| Wood and fibre | 5 | 3 | 1 | 0 | 0 |
| Minerals and metals | 5 | 4 | 1 | 2 | 3 |
| Plastics and rubber | 5 | 4 | 1 | 2 | 2 |

Only 15/20 specified answers exist in the training vocabulary. On these, neural ranking scored 8/15 and similarity 6/15. On the 11 already covered by 006D the expanded models scored 6/11 and 5/11 respectively. Five impossible questions remain in the main denominator. Missing activities were mushroom farming, insulation manufacturing twice, glass bottle manufacturing and composite decking manufacturing.

## How the comparison works

We used the [007D training set](../007d_retraining/README.md) without additional wordings. A frozen MiniLM encoder supplies embeddings. For each material and candidate activity we measure the best similarity to its past inputs, the average of its best three available similarities, word overlap, exact name match, log frequency and similarity to the activity's own name. The linear control and neural model see identical features. The neural network shares 97 parameters across activities through a single hidden layer of 12 units. Five separately trained networks contribute equally to the final score.

To prevent self-matches we removed the query's entire group when constructing each training example. Across 67 groups, 129 questions still had a documented answer available elsewhere. Those questions contributed 13,924 eligible candidate scores to training. The remaining 79 could still supply examples for retrieval. Unrecorded activities compete with documented ones during training, even though some may be plausible. Only the material text is supplied at prediction time.

The 20 source-linked cases include individual projects, commercial products and company programmes. Their country codes indicate a project or programme association. Some span facilities. We selected them with knowledge of historical vocabulary and results. We compared projects, named parties and source links with 1,072 prior records and with each other before scoring. This cannot resolve all unnamed suppliers, corporate relationships or overlapping facilities. The local lock fixes cases and the plan without external preregistration. Links in cases.json identify the evidence for each paraphrased observation. The [007B source terms](../007b_collection/README.md) still apply to the underlying training data.

**Next test.** Measure the effect of normalising input names and abbreviations using training data only. Reserve fresh projects with independently supplied descriptions, especially wood and fibre. Keep the original and reworded cases here as regression checks. No default model changed.

## Reproduce offline

Restore the [006 encoder and historical data](../006_transfer/README.md#reproduce), the [007B local review](../007b_collection/README.md#reproduce) and [007C split](../007c_preparation/README.md#reproduce-locally). The runner rebuilds the retrieval bank and earlier baselines directly.

```sh
python3.14 -m scripts.evaluate008
git diff --exit-code -- experiments/008_neural_ranking/results.json
python3.14 -m unittest discover -s tests
```

The local data/008 directory holds ranker.pt, predictions.json and Circular-008-comparison.csv. The CSV gives paired shortlists, ranks and source URLs. The checkpoint holds the bank, fitted feature scaling, candidate vectors and ten sets of model weights. The offline test reloads the checkpoint and verifies the rankings.
