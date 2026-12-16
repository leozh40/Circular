# Reproduce Circular 004

Run locally from the repository root in the [Python 3.14 environment](../../README.md#reproduce-experiment-003). Use the dependencies there, including transformers 5.4.0. Restore the [W2RKG input](../../data/README.md) and the six [pinned MiniLM files](../../README.md#frozen-minilm-features) in `data/003_encoder`. The comparison reuses the 003 split, model weights, pooling and ridge penalty. It runs offline once the inputs are present.

## Private inputs

The runner expects the following files. Change an environment variable to point to an equivalent local path. Do not upload workbooks, case extracts, site identifiers, predictions, embedding caches or checkpoints to GitHub. Confirm that use remains permitted before each run.

| Variable | Default location | Source |
|---|---|---|
| PI_2024 | ~/Downloads/2024 Pollution Inventory Dataset/2024 Pollution Inventory Dataset.xlsx | [Environment Agency annual archive](https://www.data.gov.uk/dataset/cfd94301-a2f2-48a2-9915-e477ca6d8b7e/pollution-inventory) |
| PI_2025 | ~/Downloads/2025 Pollution Inventory Dataset.xlsx | Same archive, 2025 edition |
| EXCHANGES | ~/Downloads/Derived_data_used_to_create_figures_and_charts/all_Exchanges.csv | [Davis and Aid archive](https://github.com/isdata-org/Industrial-Symbiosis-Word-Vectors) · [Paper](https://doi.org/10.1111/jiec.13245) |
| SYMBA | ~/Downloads/Database of IS Solutions_v3.0.xlsx | [Villanueva-Rey et al., 2025, version 3, CC BY 4.0](https://zenodo.org/records/15703413). Search reformats resource fields and references. |
| CASES | data/004/cases.json | Original UTF-8 copy of the project’s private Circular-Japan-EU.json, eight reviewed examples. The digest check normalises the final newline. Only the context step needs this file. |

The project’s own [short notes on two public company reports](disclosures.json) supply the disclosure search. The runner checks source fingerprints and stops on mismatches. New editions need a fresh audit. See [data terms](../../docs/DATA_SOURCES.md). The Environment Agency material is subject to a one-year conditional licence. Keep its outputs private and review or renew access before expiry.

## Replay

The commands replace experiment outputs with the same names. The runner rebuilds the embedding cache for 003 as well. The grouped inventory experiment uses only the pinned 2025 layout. The temporal reader handles both layouts and checks both hashes before the grouped run.

```sh
python3.14 -m unittest discover -s tests
sh scripts/run004.sh
git diff -- experiments/004_evidence/recipient.json experiments/004_evidence/hybrid.json
```

Run a single part if a source is unavailable. From the root, using the default paths, run the relevant commands below.

```sh
early="$HOME/Downloads/2024 Pollution Inventory Dataset/2024 Pollution Inventory Dataset.xlsx"
late="$HOME/Downloads/2025 Pollution Inventory Dataset.xlsx"
python3.14 -m scripts.temporal004 "$early" "$late"
python3.14 -m scripts.supply004 "$late"

python3.14 -m scripts.prepare004
python3.14 -m scripts.recipient004
python3.14 -m scripts.recipient004 --material 'clean hardwood offcuts'

python3.14 -m scripts.encode003
python3.14 -m scripts.hybrid004

python3.14 -m scripts.evidence004 build --disclosures experiments/004_evidence/disclosures.json
python3.14 -m scripts.evidence004 search 'コーヒーかす'
python3.14 -m scripts.evidence004 search wood --collection disclosure
```

## Reading the outputs

- **Inventory** · Local `data/004/temporal004_metrics.json` separates all permits from those unlinked by permit, normalised operator or valid postcode across years. Check both the denominator and recall. The grouped results are in `data/004/supply004_metrics.json`. The comparisons count each code once per permit. Each sector and subsector estimate borrows 20 pseudo-observations from its parent distribution. Reported codes, including those below reporting thresholds, provide presence evidence only.
- **Recipients** · `recipient.json` contains the fold results. The local `data/004/recipient_refit.pt` is for exploratory queries. Its two outputs are the ridge ranking and the nearest-material ranking by maximum cosine similarity for each label. Both always try to supply five labels even for weak matches. A string in either list is a research lead only.
- **Literature** · `hybrid.json` contains the development comparisons. Family resampling accounts for related inputs. The 003 data split is unchanged.
- **Context** · `data/004/context.json` holds collections with source links. The search terms match text or supplied bilingual aliases. Verify the date, use and original source before proposing a lead.
