# 019 · Local material search

22 December 2026 · [Predictor](../../scripts/predict019.py) · [Replay](../../scripts/check019.py) · [Text baseline](../018a_baseline/README.md)

Run `./Circular.command` on the prepared Mac or `python3.14 -m scripts.predict019` from the repository root. Try **spent coffee grounds**, then **clear PET bottle flakes**. Type `+` to inspect weaker leads for the last search. Press Return on a blank line to finish. Queries stay local.

### What the results mean

- **Same description** counts distinct connected project groups documenting that activity for the same words after case and whitespace normalisation. The extra list includes recorded activities outside the five model ranks. For spent coffee grounds this shows nine uses in total.
- **Similar example** shows the nearest training description supporting that activity. The first screen requires a shared term outside a stop list or shared extracted composition. It hides comparisons where known material families or compositions are disjoint.
- **Weak evidence** means this simple display check failed. The model's original ranks stay intact. Shared words can be misleading and synonyms can be missed. Example counts do not measure acceptance rates.

The output cannot establish that a specific batch is suitable or that a buyer is available. The next useful evidence is a recipient's actual requirement, a dated lot and their decision with reasons. Keep unknowns separate from explicit rejections. Compare confirmed leads and total screening time with manual sourcing before commissioning another fit.

### Rebuild once

Use the project's Python 3.14 environment (PyTorch 2.11.0, NumPy 2.4.2, Transformers 5.4.0), verified local MiniLM checkpoint and the [017B training export](../../docs/DATA_017_HANDOFF.md). The repository excludes private data, weights and generated caches.

```sh
python3.14 -m scripts.predict019 --build data/replay/017b
python3.14 -m scripts.predict019 "spent coffee grounds"
python3.14 -m unittest discover -s tests -p '*019.py'
```

With a material argument the command returns JSON. The build reads only the verified training export and local encoder inputs. It embeds distinct names once and fits the five 018A neural scorers with connected groups excluded from their own training features. The 1.8 MiB cache under data/019 stores their weights, normalisation, activity bank and vectors. MiniLM stays frozen and separate. The observed one-time build took about 26 seconds on the development Mac. Each session loads the cache and MiniLM once. A new search encodes only the new description. No optimisation runs at query time.

### Verification

With the original local 018A predictions, run `python3.14 -m scripts.check019`. All 180 historical top-five lists matched in order. The median search took about 6 ms after loading on the development Mac. Timing depends on hardware and query mix.

| Historical development set | Recorded hits out of 180 | Suggestions across 180 queries |
|---|---:|---:|
| Full model ranking, including weak leads | 104 | 900 |
| Immediately displayed model ranks | 80 | 515 |

The filter left 26 questions without a first-screen suggestion and hid 24 recorded hits. The separate exact-description list is excluded from both scores. This is a serving and presentation check on familiar cases. It establishes no increase in model accuracy. The 56 reserved questions remain sealed. The 006 research reference is unchanged.
