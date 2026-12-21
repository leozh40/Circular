# 017B · Reviewed expansion

There are 75 observations from 54 documents. The [industrial](europe.csv) and [textile and food](fibre_food.csv) batches draw on stakeholder accounts in the [European Circular Economy Stakeholder Platform](https://circulareconomy.europa.eu/platform/en/good-practices). The [survey batch](survey.csv) contains 16 reviewed leads from the American Plastics Council's [1996 source book](https://p2infohouse.org/ref/31/30490.pdf). Its IDs refer to one-based listing positions in the local extraction. Use company and product locators with other extractions. Multiple listings for the same company and stream count once. All admitted survey questions must remain in one connected group. These historical product listings are manufacturer claims and cannot establish an active exchange.

## First check

The [partial check](preflight.json) compares normalised projects, named parties and document URLs with 1,002 versioned records. Nine rows matched earlier records and six required further evidence. Four were in both sets. The other 64 are **candidates only**. The first check ran in JavaScript against the GitHub files. The [Python equivalent](../../scripts/check017.py) reproduced it.

The [full replay](results.json) checked 1,874 earlier records. Of 75 observations, 15 overlapped, ten went to the reserve and seven remain in review. The remaining 43 questions bring the total to 733. Deferred examples include the projected shawl collaboration, the unclear hotel textile route and survey listings where the recycled constituent or recipient activity is unclear.

## Source review

The initial full screen admitted 48. Five listings identify a plastic in the finished item and report recycled content for the product as a whole. We deferred them because the wording leaves the recovered input uncertain. These are APC 0128 (mat), 0168 (bag), 0185 (container), 0497 (film) and 0993 (multilayer bottle). The [importer](../../scripts/grow017.py) preserves the raw claims and marks these records for review. The eight remaining survey examples share one group. Removing the five changed neither reserve.

For 017A, the [EPA copy of the case studies](https://nepis.epa.gov/Exe/ZyPURL.cgi?Dockey=10000UXP.TXT) corroborates the nine industrial examples from the same report. [ENEGGO coverage](https://n-simpo.co.jp/new_technology/28001/) supports the eggshell membrane use in terra011 where the original directory was unavailable. [Fil & Fab](https://www.fil-et-fab.fr/nylo/) confirms the polyamide material for a024. Keep all supplemental sources attached to the existing cases. They add no new observations. Activity labels summarise reported uses, including historical projects and pilots. Anonymous parties and broad activity categories limit certainty.

## Replay

From the repository root with the [017A inputs](../017a_growth/README.md) restored, run

```sh
python3.14 -m scripts.check017 > data/017b-preflight.json
cmp data/017b-preflight.json experiments/017b_growth/preflight.json
python3.14 -m scripts.grow017 017b --output data/replay > data/017b-check.json
cmp data/017b-check.json experiments/017b_growth/results.json
python3.14 -m unittest discover -s tests
```

The growth command rebuilds 017A first and requires its screening counts to match. It then withholds the preliminary matches and uses the existing 009D split on the remaining eligible groups. Training, provenance and new reserves are separate local files. The 009D reserve and both subsequent reserve files remain distinct. The combined decision ledger includes all three sets of decisions. Only aggregate results and checksums belong in the repository.
