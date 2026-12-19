# 017B · Evidence awaiting full screening

There are 75 observations from 54 documents. The [industrial](europe.csv) and [textile and food](fibre_food.csv) batches draw on stakeholder accounts in the [European Circular Economy Stakeholder Platform](https://circulareconomy.europa.eu/platform/en/good-practices). The [survey batch](survey.csv) contains 16 reviewed leads from the American Plastics Council's [1996 source book](https://p2infohouse.org/ref/31/30490.pdf). Its IDs refer to one-based listing positions in the local extraction. Use company and product locators with other extractions. Multiple listings for the same company and stream count once. All admitted survey questions must remain in one connected group. These historical product listings are manufacturer claims and cannot establish an active exchange.

## First check

The [partial check](preflight.json) compares normalised projects, named parties and document URLs with 1,002 versioned records. Nine rows matched earlier records and six required further evidence. Four were in both sets. The other 64 are **candidates only**. The first check ran in JavaScript against the GitHub files. The [Python equivalent](../../scripts/check017.py) must reproduce it.

Do not count these 64 as new questions. The full history includes additional local sources. The final screen must handle aliases, review exclusions, group by connected sources, combine multiple supported activities, and reserve complete groups before training. Deferred examples include the projected shawl collaboration, the unclear hotel textile route and survey listings where the recycled constituent or recipient activity is unclear.

## Replay

From the repository root with the [017A inputs](../017a_growth/README.md) restored, run

```sh
python3.14 -m scripts.check017 > data/017b-preflight.json
cmp data/017b-preflight.json experiments/017b_growth/preflight.json
python3.14 -m scripts.grow017 017b --output data/replay > data/017b-check.json
python3.14 -m unittest discover -s tests
```

The growth command rebuilds 017A first and requires its screening counts to match. It then withholds the preliminary matches and uses the existing 009D split on the remaining eligible groups. Training, provenance and new reserves are separate local files. The 009D reserve and both subsequent reserve files remain distinct. The combined decision ledger includes all three sets of decisions. Only aggregate results and checksums belong in the repository.
