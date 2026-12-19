# Circular data checkpoint after 015

19 December 2026 · **Stay in the data branch. Training is on hold.**

| Stage | Evidence | What can be counted |
|---|---|---|
| 015 | 612 questions, 653 links, 137 activities, 260 connected groups | Last reproduced training bank |
| [016A](../experiments/016a_materials/README.md) and [016B](../experiments/016b_enrichment/README.md) | Eight supplier attributes, explicit missing values and literal evidence | 612 aligned records. No extra questions |
| [016C](../experiments/016c_collection/README.md) | Re-screened 83 observations against 1,742 earlier records | 44 of the 78 additions below |
| [017A](../experiments/017a_growth/README.md) | Initial full screen of 132 rows from 83 documents | Projected 690 questions, 735 links, 307 groups. Pending file comparison and replay |
| [017B](../experiments/017b_growth/README.md) | 75 observations from 54 documents, 64 unflagged by a partial check | No confirmed additions yet |

The target is 2,000 verified training questions. Another 1,310 would be needed if 017A reproduces. Count each project and material once, with all supported recipient activities together. Never add listings, aliases, review candidates or reserve counts to the training total.

## Local recovery

The shared Mac disconnected during 016C. The local checkout held staged 008E changes, untracked 009–015 work and ignored research data. The GitHub branch `experiment/016-017-material-evidence` starts at the tested 015 tree on [PR 17](https://github.com/leozh40/Circular/pull/17), commit `4611f01a05ee7c2b91240529a58b119da786932e`. Preserve the working tree and index. Use a separate checkout with access to the original local inputs. Compare the recovered 017A CSVs with the working copies by ID and field. Investigate differences before accepting any new total. Do not combine 009A a second time.

The pre-existing 237 tests passed, then seven focused material and enrichment tests passed locally. The initial 016C and 017A screens completed. The survey scan and 017B partial check used JavaScript during the outage. Python replay of those checks, the final growth exports and the expanded suite are outstanding.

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
python3.14 -m unittest discover -s tests
```

The optional discovery text can be restored separately as described in 016C. Growth uses reviewed CSVs directly. Confirm all accepted claims against their source locators, including anonymous parties and manufacturer claims. Check group membership, document aliases, uncertain decisions and prior-use wording. Freeze aggregate results and hashes after replay. Keep the original 180 development questions, the 28-question reserve and each new reserve disjoint from all fitting. Preserve every decision for later collision checks. Never commit generated rows, raw surveys, predictions or weights.

## When to return to the main chat

Return once source review, split checks and a second identical replay establish the next bank, the tests pass and this document records the final totals and hashes. Continue collection toward 1,000 and 2,000 with independent projects and poorly supported activities. Avoid letting one survey or stream dominate. The current algorithm recognises mostly information already present in the input. Only 21 questions received extra source details. Prioritise evidence about form, treatment and contamination. Do not infer safety from missing information.

For the later model study, use the same 013–015 held-out groups and keep the original historical benchmark separate. Separate the effects of adding examples, extracting structure from names and adding original source evidence. Only input features enter the model. The project, record ID, company, publication, receiving activity and downstream outputs stay outside. No accuracy gain has been measured here.
