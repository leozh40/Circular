# 016B · Supplier attributes on the frozen 612

[Recorded counts and hashes](results.json) · [Classification](../016a_materials/README.md)

All 612 rows retain the exact 009D order, labels and 260 groups. Of 543 different descriptions across those rows, some are as broad as “containers”. The rules found at least one attribute on 591 rows, including a family on 542, form on 144 and specific composition on 103. Only 12 include treatment and two have reported cleanliness. Unknowns remain empty.

Most attributes restate existing text. A manual pass through the accepted original material fields recovered 23 additional values on 21 questions, including shredded timber, crushed batteries and clean gypsum scrap. These are source annotations, sometimes paraphrased, with no independent measurement. Repeated evidence for the same property adds no weight. Do not equate 612 records with 612 independently enriched examples.

## Replay

From the repository root with the [009D](../009d_expansion/README.md) exports available, run

```sh
python3.14 -m scripts.enrich016 > data/016b-check.json
cmp data/016b-check.json experiments/016b_enrichment/results.json
```

Only the controlled values in data/016b/features.jsonl are potential inputs. Join by line number only after verifying the training and feature hashes. The corresponding provenance.jsonl carries zero-based indexes, record IDs where available, and offsets into the training material or the named accepted original field in the 009D ledger. Older rows without record IDs point directly to the pinned training line. Keep all provenance, project identifiers and recipient labels out of the model. The 28 reserved examples were never classified.
