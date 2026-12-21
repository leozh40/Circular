# 014 · Can a second network improve the shortlist?

19 December 2026 · [Protocol](protocol.md) · [Results](results.json) · [Previous experiment](../013_group_support/README.md)

**Keep the single-stage models.** The second network recovered eight of the 15 historical answers that had slipped out of the first five after expansion. It also displaced nine other hits. For example, it recovered the documented flooring use for reclaimed oak barn beams and lost the furniture use for salvaged wooden pallets. The default remains unchanged.

| Model | First on 180 | Top five on 180 | First across folds | Top five across folds |
|---|---:|---:|---:|---:|
| Original 509 | 47 | 107 | 95 | 228 |
| Expanded 612 | 46 | 96 | 102 | 249 |
| Expanded with second network | 50 | 95 | 103 | 241 |

The grouped test repeatedly held out whole project groups. Each of the 612 questions counted once. The historical questions measure a different mix of materials. Compare models within each column.

## What changed

Against the expanded baseline the second network gained eight historical hits and lost nine. Its top-five rate changed by −0.6 percentage points, with a paired 95% bootstrap interval from −5.2 to +3.8. Across folds it gained 11 hits and lost 19, a change of −1.3 points with an interval from −4.0 to +1.0. All eight net losses came from the earlier 509 examples. The newer 103 stayed at 37 hits. The intervals condition on fitted predictions and resample connected groups. Neither evaluation is a fresh test.

## What a second network can fix

| Where the recorded use appeared in the original 612 model | Historical misses | Grouped misses |
|---|---:|---:|
| Ranks 6–10 | 28 | 69 |
| Below rank 10 | 36 | 226 |
| Absent from the training vocabulary | 20 | 68 |
| Total outside the first five | 84 | 363 |

In the broader test, 294 of 363 misses (81%) were beyond the second network's reach. The largest opportunity is the 226 cases where a recorded use was available but ranked below tenth. Prioritise a controlled test of first-stage retrieval using a different material encoder. Keep the candidate vocabulary and folds fixed, measure whether the first ten contain a recorded use, and require better final top-five performance before adoption. Published uses are incomplete, so other proposals may also be suitable.

## Method and verification

The [retrieval code](../../scripts/retrieve014.py) reproduced the 612 baseline's first five, individual seeds and recorded ranks on both evaluations. The stored 509 predictions are a comparison only. The reranker learns a correction to the original ordering using six existing signals, a ridge score and [character similarity](../../scripts/lexical014.py). Of the 612 practice lists generated from held-out groups, 318 contained a recorded use and could train the second network for the historical evaluation. All 180 questions counted at scoring.

For the grouped evaluation, each outer test fold was excluded from both stages. Practice lists were generated with an additional fold excluded. Across the five fits, 174–258 lists were eligible per fit. No held-out answers entered either stage's inputs. The 28 separate reserved cases were never read. Repeating the second-stage run produced identical predictions.

Run from the repository root with the 009D and 013 local snapshots and the existing MiniLM checkpoint.

```sh
python3.14 -m scripts.retrieve014
python3.14 -m scripts.evaluate014
python3.14 -m unittest discover -s tests -p '*01[34].py'
```

Local candidate lists and predictions are under data/014. The [evaluation](../../scripts/evaluate014.py) checks the retrieval file's hash before training the [second network](../../scripts/rerank014.py).
