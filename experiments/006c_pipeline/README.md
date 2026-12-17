# 006C · Prepare three sources for review

17 December 2026 · [Aggregate counts and checksums](manifest.json) · [006B source register](../006b_sources/sources.csv) · [Experiment sequence](../../docs/ROADMAP.md)

This stage extracts, translates and screens records. Each source has its own local file. **Zero examples entered training.** The 006 model and Japanese evaluation set are unchanged.

| Source | Input | Retained | Unit | Rows repeating earlier selected fields |
|---|---:|---:|---|---:|
| [Chile RETC, industrial generators 2025](https://datosretc.mma.gob.cl/dataset/residuos) | 261,011 | 252,403 | Outgoing waste report | 15,236 |
| [US EPA TRI, File 3A 2024](https://www.epa.gov/toxics-release-inventory-tri-program/tri-basic-plus-data-files-calendar-years-1987-present) | 107,613 | 84,396 | Chemical and reported destination | 5,460 |
| [Zahir Barahmand, DataverseNO v1](https://doi.org/10.18710/WEZMJE) | 48,027 | 15,875 | Dictionary entry labelled waste or by-product | 0 |

A transfer can describe a broker or an intermediate processor. A dictionary entry describes terminology. Neither establishes that a particular customer bought or used a material. Combining the rows into a single training count would be misleading.

## Findings

Chile has 526 facility pairs with both a wood description and a recycling label. Two more specific searches give different answers. An explicit treatment for recycling wood without hazardous substances occurs for 23 pairs at five destinations. Material code 17 02 01 with a recycling label occurs for 103 pairs at 27 destinations. Just **three pairs across two destinations** meet both searches, potentially in separate reports. The first describes a process, the second identifies a material. Keep both fields.

The Chile adapter assigns the first exclusion encountered. It dropped 64 records with nonpositive tonnage, 7,463 with missing or invalid facility IDs and 1,081 self-links. The 006B audit checked IDs first, which explains why its number of invalid endpoints is two higher. US records dropped 23,217 rows without a format-valid RCRA receiver ID. The 24,838 remaining distinct links use different ID schemes for reporters and receivers. We did not validate IDs against registries, add up quantities or infer purchases.

The vocabulary adapter excludes 32,152 entries with other labels. It uses only the global dictionary. The [006B discrepancy of 50 mentions](../006b_sources/README.md) remains unresolved. Do not use the membership counts as weights or add the mention table to these entries.

## Translation and cleaning

The Spanish-to-English glossary is specific to this Chilean release and includes all 335 material codes and 81 nonblank treatment strings. After screening, 327 codes and 75 treatment strings occur in retained rows. All translations are drafts. Keep the original Spanish when interpreting restrictions or exceptions. The pipeline preserves code references and fails on missing translations or conflicting descriptions for a code. New workbooks require a fresh audit and glossary review.

Ten codes affecting 7,188 retained reports receive an extra review flag. These include ambiguous wording about refractory materials, polymer abbreviations, blood products and aquaculture terms such as *planzas* and *quechas*. No missing or ambiguous term is taken as evidence of compatibility. The other two sources retain their supplied terms.

- [Chapters 01–09](ler_01_09.json), [10–17](ler_10_17.json), [18–21](ler_18_21.json) and [treatment labels](treatments.json) are translations derived from Chile's Ministerio del Medio Ambiente, RETC SINADER 2025 industrial generator release. The source catalogue lists the [Open Database Licence](https://opendatacommons.org/licenses/odbl/1-0/). The derived glossary is offered under the same licence. This is an unofficial translation.
- The DataverseNO release lists CC0. See the [source register](../006b_sources/sources.csv) for access, attribution and outstanding permissions by source. Check reuse terms for each intended training and distribution use.
- Every local row has a source, a one-based data ordinal excluding the header, the supplied material description and a comparison string with NFC and whitespace normalisation. Spanish records include translated fields, original treatment labels, facility IDs, LER code and decimal tonnes. US records retain separate reporter and receiver IDs, sequence and unit. The dictionary retains its original key, label and membership count.
- Where all selected source fields except ordinal repeat, `same_fields_as` points to the first ordinal in that source. Identical fields can describe separate reports, so both survive. Group these records before future splits. Each record carries `training_allowed=false`. This marks review status. No loader connects these files to model fitting.

## Reproduce locally

Use Python 3.14 with the three [006B downloads](../006b_sources/README.md#reproduce) named `generators.xlsx`, `us_2024.zip` and `labels.zip` in `data/006b/`. The extractor uses the standard library. Run from the repository root.

```sh
python3.14 -m unittest discover -s tests
python3.14 -m scripts.pipeline006c > data/006c-replay.json
cmp data/006c-replay.json experiments/006c_pipeline/manifest.json
```

The command verifies the three input hashes and reconciles exclusions with 006B. It publishes a complete local snapshot under `data/006c/<manifest SHA-256>/` only after all checks pass. Reruns compare every file against the existing snapshot. Only code, glossaries and aggregate results belong in Git.

## Hand-off to 006D

Check rights and evidence for the proposed target. A reported destination can support a separate transfer prediction experiment. For the existing recipient activity model, require an independently supported activity and end use. Check the five wood destinations first. Keep the 16 Japanese cases and overlapping sources out of fitting, hold out fresh examples by project or facility, and compare retraining with the unchanged 006 methods. Record the number actually used and why others were withheld.
