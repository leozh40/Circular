# 008B · Do standard material names improve retrieval?

[Study plan](protocol.md) · [Paired source descriptions](cases.json) · [Frozen inputs](lock.json)

**Evaluation pending verification.** The study keeps the 008 rankers fixed and changes only how material descriptions enter each ranker. Each of 16 projects supplies two published descriptions. A project counts as a successful match when the recorded activity appears in the first five suggestions for both descriptions. The 20 earlier projects remain a separate regression check.

## Inputs

We selected four cases per family and screened both documents per case against earlier sources and participants. The descriptions are short phrases from the linked publications, lowercased for consistency. Different publications can share a publisher or rely on the same underlying announcement. Some describe a narrower input, such as steel instead of metal, or specify the physical form. Each case records these limits. This is a targeted sample of documented uses.

The [normalizer](../../scripts/names008b.py) protects existing training names, then checks exact training aliases and applies spelling and terminology rules. We restrict replacement terms to words and phrases found in training materials. The rules are manually specified and can still introduce errors when a term has multiple meanings. The runner measures changes in correct answers separately from changes in agreement.

## Reproduction

Use the [008 environment and local data](../008_neural_ranking/README.md#reproduce-offline).

```sh
python3.14 -m scripts.evaluate008b
python3.14 -m unittest discover -s tests
```

The runner checks the input hashes and verifies that the original 008 scores reproduce. It writes aggregate results to results.json in this directory. Individual rankings and Circular-008B-comparison.csv stay under the ignored data/008b directory. No default model changes.
