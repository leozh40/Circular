# Architecture and repository

**Data flow** — Versioned imports feed a provenance table and a normalised material vocabulary. A retrieval step suggests uses or producers. Rules then test independently supplied requirements. A human reviews unresolved items, confirms the batch and enters costs. The resulting outcome becomes a dated observation for the next experiment.

Use Python, SQLite, CSV and scikit-learn for the core workflow. Add PyTorch and a frozen encoder for the controlled comparison. The JavaScript audit can be replayed independently. Keep source snapshots read-only and outside Git. Start with a command returning a ranked CSV and a one-page match record. Add a private map only if journey planning repeatedly changes decisions. FastAPI, PostGIS, a web client and graph infrastructure can wait.

## Proposed GitHub layout

Use `docs/PROJECT_VISION.md`, `COMPETITOR_ANALYSIS.md`, `RESEARCH.md`, `DATA_SOURCES.md`, `DATA_DICTIONARY.md`, `MODEL_EXPERIMENTS.md`, `ARCHITECTURE.md`, `OUTREACH.md`, `ROADMAP.md`, `DECISIONS.md` and `BACKLOG.md` for the corresponding numbered sections. The documentation, baseline and first neural experiment are present locally. The Python package and application modules below are planned.

```text
circular/
  README.md
  .gitignore
  pyproject.toml
  docs/
  scripts/audit.mjs
  scripts/split.py
  scripts/train.py
  scripts/diagnose.py
  scripts/predict.py
  src/circular/
    ingest.py
    evidence.py
    rank.py
    eligibility.py
    economics.py
    evaluate.py
  tests/
  experiments/001_baseline/
  experiments/002_neural/
  data/README.md
  private/  # ignored
```

Keep only schema examples and synthetic fixtures under version control. Ignore private records, raw data, trained weights, secrets and local databases. Each run should record a source fingerprint, split manifest, random seeds, dependency versions, metrics and error examples. Test missing fields, unit conversions, duplicate lots, leakage across sites and papers, expiry, non-positive savings and the distinction between proposed and completed.

## How a recommendation should read

**Synthetic example** — A tutor needs 12 blanks, each at least 250 × 50 × 20 mm after allowance. A workshop reports 20 pieces of solid oak. Only 14 meet all three dimensions. Two have unassessed defects. Show 12 potential blanks and ask whether the tutor accepts the finish and date. Keep the remaining pieces out of the savings calculation. A second recipient cannot reserve the same pieces.

Use pass, fail and unknown for each requirement. Missing treatment history or uncertain classification blocks release. Exclude composite boards, painted, treated or contaminated pieces, structural uses and mixed demolition loads from this trial.

**Economic test** — Let S be the producer’s actual avoided charges minus sorting, lost alternative value and its travel. Let R be the recipient’s avoided purchase cost minus its travel, preparation and rejects. For a price P paid to the producer, benefits are S + P and R − P. A feasible price lies between −S and R. Subtract any unallocated coordination cost before declaring a joint gain.

**Worked scenario in pounds per batch** — A fixed skip bill gives £0 marginal saving. Sorting costs £6 and the producer gives up £4 of heating value. The recipient avoids a £32 purchase but spends £12 collecting and preparing the pieces. S is −£10 and R is £20. A £15 payment gives each party £5 before coordination. Another £10 of work removes the entire joint benefit. Confirm these inputs with receipts or quotes. These figures are illustrative.

Compare transport, processing, residual disposal and the loss of existing uses with the actual counterfactual. Record how much new purchasing was displaced. If displacement or replacement fuel is unknown, report measured reuse weight and leave net emissions unresolved. Later, maximise combined surplus subject to unit supply, capacity and collection windows. Keep emissions visible as a separate bound or scenario.

**England compliance check** — Use [Environment Agency waste status guidance](https://www.gov.uk/guidance/check-if-your-material-is-waste), [carrier and broker guidance](https://www.gov.uk/register-renew-waste-carrier-broker-dealer-england) and [duty of care guidance](https://www.gov.uk/government/publications/waste-duty-of-care-code-of-practice/waste-duty-of-care-code-of-practice). Establish status and the role of each party before arranging a transfer. Clean appearance, a sale price or calling something surplus cannot settle waste status. If it is waste, confirm applicable registrations, receiving permissions, records and who can lawfully arrange it. Keep the pilot at research and feasibility assessment until resolved.
