# 012 · Adding a ridge prediction to the neural ranker

18 December 2026 · [Plan](protocol.md) · [Results](results.json) · [Earlier comparison](../experiments/010_architecture/README.md)

**Keep the 509-example model as the research benchmark.** Giving the neural ranker a prediction learned across the training bank recovered two top-five hits on balance. It still missed nine more than the benchmark. The default is unchanged.

| Training and method | Correct first | Correct in five | Top-five rate |
|---|---:|---:|---:|
| 509 neural | 47 | 107 | 59.4% |
| 612 neural | 46 | 96 | 53.3% |
| 612 neural with ridge score | 48 | 98 | 54.4% |

Each row uses the same 180 historical questions. Compared with the 612 neural model we gained ten hits and lost eight. The paired 95% bootstrap interval over 166 evaluation groups runs from −3.9 to +5.8 percentage points. Compared with 509 we gained five and lost fourteen, with an interval from −9.7 to −0.5 points. The new model scored 95 to 100 hits across individual seeds. These repeatedly used development questions cannot establish performance on new sources.

Against 612, four extra hits came from unclassified materials and one from food. Wood, fibre and polymers each lost one. Wood scored 30/48, down from 36/48 on 509. This makes the new model a poor candidate for the wood pilot.

## Where the misses come from

A follow-up count separated the 82 misses by the strongest training support for any recorded answer. Twenty questions have no answer among the 137 activities available to the model. They span 19 absent activities. Two misses have support from just one connected group. **Sixty misses have an answer supported by at least two groups.** All questions remain in the denominator. The records show observed uses and can omit other valid ones.

The next priority is to test whether the model can distinguish closely related uses with different material requirements. Check support for the recorded use versus competing uses across independent projects. Collect material properties from sources independently of the answer and evaluate any change on separate groups. Avoid selecting training records to copy these development answers.

## Reproduction

Run from the repository root with the 009D training snapshots, historical predictions and local MiniLM checkpoint.

```sh
python3.14 -m scripts.evaluate012
python3.14 -m unittest discover -s tests -p '*012.py'
```

The [runner](../../scripts/evaluate012.py) checks the 010 input hashes, reproduces the saved 612 neural ensemble, all five neural seeds and standalone ridge lists. The [ridge feature](../../scripts/ridge012.py) uses 260 separate fits during training, each excluding a whole connected group. Development predictions use all 612 examples. The script saves per-question predictions to data/012/predictions.json and aggregate results here. The 28 reserved questions remain separate and unscored.
