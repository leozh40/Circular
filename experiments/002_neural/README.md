# Experiment 002 • Does a hidden layer help?

**Decision — Keep frequency as the benchmark.** On 700 development queries, the neural network averaged one extra hit over the linear model and 58.2 fewer than frequency. No trained run matched the frequency benchmark. For a new input, a frequent output is a useful reference point, not automatically a good suggestion.

## Comparison

| Model | Mean hits per 700 | Hit@5 | Macro recall@5 | Mean reciprocal rank |
|---|---:|---:|---:|---:|
| Five most frequent outputs | 181 | 25.86% | 5.37% | 0.1667 |
| Linear | 121.8 | 17.40% | 2.98% | 0.1254 |
| One hidden layer | 122.8 | 17.54% | 3.07% | 0.1224 |

Each hit means that one or more of five suggestions appeared among the recorded answers. Scores include all 94 queries with no answer in the training vocabulary. The two trainable models used identical data, features and optimiser settings. The values above average five initialisations on the same split. These are dependent repetitions, not five independent validation datasets.

| Seed | Linear hits | Neural hits | Neural hits missed by frequency | Frequency hits missed by neural model |
|---|---:|---:|---:|---:|
| 17 | 121 | 117 | 48 | 112 |
| 23 | 121 | 115 | 42 | 108 |
| 41 | 120 | 136 | 49 | 94 |
| 53 | 125 | 119 | 43 | 105 |
| 67 | 122 | 127 | 44 | 98 |

The 0.14 percentage point gap between the trainable models is small relative to the neural model’s 1.11 percentage point standard deviation across seeds. The neural network did generate varied lists, with 601–634 different output labels used across all development queries per run. Greater variety did not translate into better average retrieval.

## Two predictions worth inspecting

**A near-duplicate helped.** For *titanium dioxide production residues*, the first checkpoint ranked the sole recorded answer, scandium, first. Training includes *titanium dioxide production waste* paired with scandium. The result is consistent with learning a spelling pattern. It provides little evidence of transfer to a new process.

**Familiar spelling can still mislead.** For *wood waste*, the first checkpoint recognised every measured character fragment. Its suggestions were cellulose, lignin, sugars, C5 and C6 value-added products, and hydrochar. None matched the 32 exact recorded labels. One of those labels was *cellulose fibers*, which illustrates how closely related terms can receive zero credit. A reviewer would need to decide which differences matter for each use.

## Setup

The [split](../../scripts/split.py) reproduces experiment 001. Training has 991 distinct input strings with 5,498 input–output associations and 1,902 distinct outputs. No normalised input or parsed source ID overlaps between the retained training rows and either reserved partition. No final test scores were calculated.

The [training script](../../scripts/train.py) kept 4,662 character fragments of length 2–4 seen in at least two training names. Both methods use unit-normalised TF-IDF. A linear layer maps the features directly to 1,902 logits using 8,869,026 parameters. The MLP uses a 96-unit ReLU bottleneck and 632,142 parameters. A hidden layer adds a nonlinearity while greatly reducing the parameter count here.

Training uses AdamW, learning rate 0.005, weight decay 0.01, batch size 64 and 25 epochs. Cross-entropy assigns equal target weight to each observed label for the input. The saved model uses seed 17, chosen by run order. The [teaching note](../../docs/FIRST_NETWORK.md) works through this objective by hand.

This intermediate experiment uses only names and the raw attributable graph. It tests whether a learnable nonlinearity adds value before paying for richer representations. The proposed pairwise model with frozen semantic embeddings remains a separate experiment. Graph labels have not been manually validated for engineering suitability. No family-level confidence interval is reported because aliases have yet to be grouped.

## Next experiment

1. Audit the named examples and a stratified sample of 100 relationships. Mark products, processes, properties, broad categories and unusable records. Preserve both original labels and reviewed aliases.
2. Group similar inputs before splitting and quarantine shared sources between tuning and final evaluation. Recompute frequency and linear controls on that split, since the current scores will no longer be directly comparable.
3. Compare word and character features against a frozen semantic encoder using the same candidate set. Separately test whether encoding candidate descriptions supports new outputs. Report results for previously seen and unseen output labels separately.

[Metrics and loss curves](metrics.json) · [Paired diagnostics](diagnostics.json) · [Instructions](../../README.md)
