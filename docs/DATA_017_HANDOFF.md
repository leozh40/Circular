# Circular data checkpoint after 015

21 December 2026 · **Ready for the next modelling comparison.** No model was trained on the new examples.

| Snapshot | Questions | Links | Activities | Connected groups |
|---|---:|---:|---:|---:|
| 015 baseline | 612 | 653 | 137 | 260 |
| [017A](../experiments/017a_growth/results.json) | 690 | 735 | 152 | 307 |
| [017B](../experiments/017b_growth/results.json) | 733 | 778 | 161 | 340 |

The 121 additional questions include 44 from the 009A archive. Never append that preview again. Both recovered 017A files matched the local originals byte for byte. Python reproduced the 016B, 016C, survey and preliminary overlap checks. Two independent builds produced identical files after [source review](../experiments/017b_growth/README.md). The first 612 training and feature rows are byte-identical to their earlier exports. The full suite passed 250 tests.

The original 28 reserved questions were fingerprinted only. The new reserves contain 18 and ten further questions. Their projects, linked groups and record IDs are disjoint from one another and training. Keep the 180 historical questions separate. Reports contain input and output hashes. The 017B training SHA-256 is `d729a19cd58f5a452a351a55e254c2c22ab40245c5affbe6760c86182b5a60b6`.

## Replay in the project environment

Restore [009D](../experiments/009d_expansion/README.md) and its upstream local inputs. Keep the 28-question reserve unchanged and unscored. The commands below use the original training and ledger fingerprints and write new exports under ignored data directories.

```sh
python3.14 -m scripts.enrich016 > data/016b-check.json
cmp data/016b-check.json experiments/016b_enrichment/results.json
python3.14 -m scripts.collect016 > data/016c-check.json
cmp data/016c-check.json experiments/016c_collection/results.json
python3.14 -m scripts.survey016 --text data/017b/listings.txt
python3.14 -m scripts.check017 > data/017b-preflight.json
cmp data/017b-preflight.json experiments/017b_growth/preflight.json
python3.14 -m scripts.grow017 017a --output data/replay > data/017a-check.json
python3.14 -m scripts.grow017 017b --output data/replay > data/017b-check.json
cmp data/017a-check.json experiments/017a_growth/results.json
cmp data/017b-check.json experiments/017b_growth/results.json
python3.14 -m unittest discover -s tests
```

Use the reviewed CSV files to rebuild the snapshot. The survey scan requires the [local source text](../experiments/016c_collection/README.md) only for discovery. Keep generated rows, raw surveys, predictions and weights local.

## Next decisions

Use 017B for a new grouped text baseline alongside a separate replay on the original 612. Compare methods within each snapshot. Record fold membership before tuning. No new accuracy measurement is available.

Of 161 activities, 60 have support from just one connected group. Treatment appears on 13 questions and contamination on three. Only 21 questions gain information from earlier material annotations beyond the short description. Target independent sources with explicit supplier properties and repeat observations for sparse activities. There are 267 questions to reach 1,000 and 1,267 to reach 2,000.

Only the original input and approved features may enter a model. Keep project identity, record IDs, companies, publications, receiving activities, downstream outputs and all reserves out of input features.
