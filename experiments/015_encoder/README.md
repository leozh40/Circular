# 015 · MiniLM versus MPNet

19 December 2026 · [Protocol](protocol.md) · [Results](results.json) · [Exploratory combination](exploratory.json)

**Keep MiniLM.** With the expanded dataset, MPNet matched MiniLM on the grouped top-five score, found two more recorded uses in the top ten, and made 13 fewer correct first suggestions. Its median encoding time was 8.5 times as long on this machine. No default changed.

## Matched evaluation

A hit means a documented use was present by the indicated position. Other suggestions may also be suitable. Each row uses the same ranker design, retrained on the specified bank with the indicated encoder. The grouped evaluation held out each connected group in turn across five folds. The 509 version excluded the added examples from training even when evaluating them.

| Training bank and encoder | Historical first | In five | In ten | Grouped first | In five | In ten |
|---|---:|---:|---:|---:|---:|---:|
| 509 MiniLM | 47 | 107 | 120 | 95 | 228 | 293 |
| 509 MPNet | 51 | 99 | 125 | 96 | 239 | 309 |
| 612 MiniLM | 46 | 96 | 124 | 102 | 249 | 318 |
| 612 MPNet | 48 | 94 | 124 | 89 | 249 | 320 |
| Questions | 180 | 180 | 180 | 612 | 612 | 612 |

For the expanded bank, MPNet gained 35 grouped hits and lost 35. The paired 95% bootstrap interval for the difference spans −3.6 to +3.7 percentage points. It gained seven hits on the added 103 questions and lost seven on the earlier 509. Of the 226 grouped misses with a recorded use below tenth, 37 moved into the top ten while 35 previously covered questions fell out. The same 68 questions had no recorded use in their fold's training vocabulary.

On the historical questions MPNet gained 13 top-five hits and lost 15. Wood fell from 31 to 28 hits. Both evaluations have informed development. Intervals resample connected groups with predictions held fixed. The 28 separate reserved cases remain untouched.

## Did MPNet need more examples?

Both encoders were already pretrained and stayed frozen. Each converted the material descriptions and activity names into vectors. The extra examples changed which matches were available and trained the small network that ranks them. They did not update either encoder.

On the same 612 grouped questions, expanding the training bank raised MPNet from 239 to 249 top-five hits and MiniLM from 228 to 249. MPNet gained 38 hits and lost 28. The paired 95% interval for its change runs from −1.6 to +5.1 percentage points. On the 180 historical questions MPNet fell from 99 to 94 hits. The added records changed both the volume and mix of materials. Two training sizes cannot establish a learning curve or predict how fine-tuning MPNet would perform.

## Encoding cost

| Measured quantity | MiniLM | MPNet |
|---|---:|---:|
| Weight file, decimal MB | 90.9 | 438.0 |
| Parameters, millions | 22.7 | 109.5 |
| Vector dimensions | 384 | 768 |
| Median seconds for 841 strings | 0.409 | 3.464 |

The benchmark used two PyTorch CPU threads, float32, batches of 32 and a maximum length of 256 tokens. It timed three passes after warm-up over identical sorted material and activity descriptions. Downloads, loading and ranker training are excluded. Precomputing embeddings can reduce repeated work. The measurements do not establish end-to-end response latency.

## Exploratory follow-up

After seeing the equal scores and different errors, we combined the two expanded models' top tens once. Each use received 1 / (60 + rank) from each list containing it. We summed the scores, broke ties alphabetically and selected five. The combined result was **256/612** across groups and **99/180** on the historical questions. It gained 24 grouped hits and lost 17 against MiniLM. The grouped change of +1.1 points has a 95% interval from −1.5 to +3.9. Grouped first choices fell from 102 to 99. The small uncertain gain requires both encoders and falls short of the historical benchmark.

## Reproduction

The same local inputs as [013](../013_group_support/README.md) are needed, along with the checked [MPNet revision](https://huggingface.co/sentence-transformers/all-mpnet-base-v2/tree/e8c3b32edf5434bc2275fc9bab85f82640a19130). The [checkpoint manifest](checkpoint.json) lists the required files relative to data/015/mpnet. The checkpoint and individual predictions are kept locally outside version control.

```sh
python3.14 -m scripts.evaluate015
python3.14 -m scripts.fusion015
python3.14 -m unittest discover -s tests -p '*01[345].py'
```

The [runner](../../scripts/evaluate015.py) replayed both MiniLM controls, including individual seed shortlists and recorded positions, against 013. Its [benchmark](../../scripts/benchmark015.py) verifies the checkpoints and repeatability of each encoder's vectors. The [combination](../../scripts/fusion015.py) checks the prediction file hash before reading the two expanded lists.
