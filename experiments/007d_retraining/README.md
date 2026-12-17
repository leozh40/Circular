# 007D · Did more examples improve the shortlist?

17 December 2026 · [Evaluation plan](protocol.md) · [Input checksums](lock.json) · [Wording probes](probes.csv) · [Scores](results.json)

**Keep 006 as the reference.** With 66 extra training questions, similarity search improved from 4/26 to 6/26 against the immediate 006D baseline. Both gains came from adding the same previously unavailable activity, greenhouse cultivation. On the 12 questions where 006D already knew a documented activity, similarity found the same four answers. Exact lookup with a frequency fallback also found six answers overall, including three that expanded similarity missed.

## What changed

The [007C split](../007c_preparation/README.md) reserves 26 questions from 14 projects in 12 connected groups. A hit means the shortlist includes at least one documented activity for that project and material. It does not establish current demand or rule out other uses. Ten questions still have no acceptable answer among the 110 available activities. We count those as misses throughout.

| Similarity search | Available answers¹ | First choice | Top five | Already covered by 006D | Newly covered | Top five after rewording |
|---|---:|---:|---:|---:|---:|---:|
| 006, 134 questions | 12 | 0 | 3/26 | 3/12 | 0/4 | 4/26 |
| 006D, 142 questions | 12 | 0 | 4/26 | 4/12 | 0/4 | 5/26 |
| Expanded, 208 questions | 16 | 0 | 6/26 | 4/12 | 2/4 | 7/26 |
| Expanded with 58 extra wordings | 16 | 0 | 6/26 | 4/12 | 2/4 | 7/26 |

¹ Number of questions with at least one documented answer in the training vocabulary.

The primary comparison rose from 15.4% to 23.1%, with two gains and no losses. The paired 95% bootstrap interval for the change spans **0 to +20 percentage points**. We resampled whole connected groups 10,000 times and weighted questions equally within each draw. With only 12 groups and both gains on one route, this provides little evidence for improvement across materials.

- **Carbon dioxide** (q150) ranked greenhouse cultivation second. That exact material and activity pair occurs in a different training project. Two other documented activities were also acceptable on this question.
- **Fertilizer plant residual carbon dioxide** (q72) ranked greenhouse cultivation fourth. Its wording differed from the training examples. The two gains were in separate test groups.
- **Fly ash** appears in two independent projects. Construction rose from third to second and brick production fell from second to third. Identical input text gives both projects the same ranking.

## Controls and wording

| Method on the original 26 | 006D top five | Expanded top five | Expanded first choice | Expanded with extra wordings, top five |
|---|---:|---:|---:|---:|
| Global frequency | 1 | 4 | 0 | 4 |
| Exact name with frequency fallback | 3 | 6 | 0 | 6 |
| Maximum cosine similarity | 4 | 6 | 0 | 6 |
| Similarity with graph | 4 | 6 | 1 | 6 |
| Ridge regression | 3 | 5 | 0 | 5 |
| Ridge with graph | 3 | 5 | 1 | 5 |

The frozen graph moved construction to first place for fly ash. It produced no extra top-five hits. Extra training wordings helped ridge put greenhouse cultivation first on q150. With the graph this brought first-place hits to two. The extra wordings gave neither method a net top-five gain.

Changing the test wording kept both CO₂ gains. Changing “residual coconut” to “coconut residue” added animal feed at first place for both 006D and expanded similarity. Expanded similarity kept the same first choice on 20/26 and retained an average of 3.5 of five suggestions. These hand-written variants are approximations. The paired test still has 26 questions.

## Earlier evaluations

The original 006 and 006D results reproduced for top one, top five and mean reciprocal rank through five, before and after graph reranking. Treat the following counts as regression checks. Each row compares 006D with expanded training on previously evaluated questions.

| Earlier cases | Similarity | Similarity with graph | Ridge | Ridge with graph |
|---|---:|---:|---:|---:|
| Japan, 16 | 10 → 10 | 10 → 10 | 9 → 8 | 9 → 8 |
| 006D, 5 | 1 → 1 | 1 → 1 | 0 → 0 | 0 → 0 |
| 007, 9 | 4 → 3 | 5 → 4 | 3 → 2 | 4 → 3 |

For example, expanded similarity dropped construction from the top five for excavated clay and spoil. A larger vocabulary can displace useful candidates. For 008, compare a learned ranker against the simple controls on fresh projects. Report performance on shared labels and across material families separately.

## Reproduce

Follow the [006 setup](../006_transfer/README.md#reproduce) and [007C preparation](../007c_preparation/README.md#reproduce-locally). The study uses the local pinned MiniLM encoder and historical data. No new download is needed once these inputs exist.

```sh
python3.14 -m scripts.retrain007d
git diff --exit-code -- experiments/007d_retraining/results.json
python3.14 -m unittest discover -s tests
```

The local study lock fixes the plan, probes and prior inputs. Only material descriptions enter the encoder. Ridge uses a penalty of one with an unpenalised intercept. Each question contributes total weight one across its training wordings. Similarity takes the maximum per activity over all wordings, giving activities with more examples more chances to match. The controls count original questions only. The graph uses the same 22 routes for 006D and both expanded fits, and 14 for 006.

The ignored data/007d folder contains expanded.pt, augmented.pt, predictions.json and Circular-007D-comparison.csv. The CSV pairs original and alternate shortlists for each fit and semantic method. Question IDs use the first [007C review group](../007c_preparation/review.csv) prefixed with q. No default model changed.

Selected records and adapted wordings include the [MAESTRI library](https://doi.org/10.17863/CAM.12608) by Evans, Benedetti and Holgado Granados (2017), retained under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See [source terms and limitations](../007b_collection/README.md).
