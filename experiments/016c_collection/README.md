# 016C · Collect and screen source evidence

The [83 source annotations](evidence.tsv) are the unchanged input from [009A at 8e15e95](https://github.com/leozh40/Circular/blob/8e15e95634098f4befc16a9fc2009fe8e3e93e37/experiments/009a_expansion/evidence.tsv). Use this copy once. Never append the provisional 58 questions separately.

The [replay](results.json) checked 1,742 historical records, including earlier decisions, shared documents, owners and known parties. Of 83 rows, 15 collided, seven were excluded and nine stayed in review. Six questions went into a new reserve. The other 46 links gave 44 training questions in 29 groups. This is a subset of 017A.

The importer holds the two bag-design claims (a006–007), ambiguous sports surface attribution (a048) and the hotel feed link (a069). It uses the supported fertilizer activity for a067 and corrects the remanufacture page for a083. A completed detergent pilot (a036) counts as a reported use. Fuel-only evidence stays separate. The original annotation remains visible even when the effective decision changes. Sources can report a completed use without an identified business. Unknown parties leave residual overlap risk.

## Automated discovery

The [survey importer](../../scripts/survey016.py) extracts company listings from the American Plastics Council's [1996 source book](https://p2infohouse.org/ref/31/30490.pdf). Require a positive stated lower bound and a specific material term to flag a listing for source review. No automatic admissions. Repeated products, optional formulations, product names resembling grades, and descriptions of finished goods can mislead.

On the locally extracted product pages, an initial scan found 1,412 listings. 94 lacked a clear positive minimum and 1,287 more had no selected term on the comment line. That left 31 leads across 22 company strings. The scan used the same patterns in JavaScript while the local Python runner was unavailable. The Python replay confirmed all three counts on 21 December 2026. Local UTF-8 product text SHA-256 is `6cfd03ca3b86900976a2171900a0238c230ea3e63cab92efc563a065171ac2be`. Fresh Poppler extraction may change line breaks and counts. Use the reviewed annotations for stable batch replay. Keep the source, contact details and candidates local.

```sh
python3.14 -m scripts.collect016 > data/016c-check.json
cmp data/016c-check.json experiments/016c_collection/results.json
python3.14 -m scripts.survey016 --text data/017b/listings.txt
# Optional fresh discovery requires Poppler and network access
python3.14 -m scripts.survey016 --fetch
```

The [009D prerequisites](../009d_expansion/README.md) apply. The collection replay checks the original reserve by fingerprint only. Candidate matching sees the complete screening ledger. No reserved question becomes a feature, a label for fitting or a tuning example.
