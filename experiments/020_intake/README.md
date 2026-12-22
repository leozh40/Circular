# 020 · Which model earns its cost?

22 December 2026 · [Comparison](comparison.json) · [Intake report](results.json) · [Local predictor](../019_predictor/README.md)

**Keep the current MiniLM ranker in the app. Collect public cases continuously and retrain in batches.** The current scorer takes about 6 ms per warm query on the development Mac, including retrieval and evidence display logic. No new neural model was fitted for this audit.

## Matched model review

Each method ranked the same activity vocabulary within each of the five [018A folds](../018a_baseline/folds.json). All 733 questions count, including 82 with no recorded activity in their training fold. The scores use the full ranking before the app separates weak evidence. They measure recovery of a documented use. We lack buyer acceptance labels.

| Method | First | In five | Top-five rate |
|---|---:|---:|---:|
| Most frequent activities | 8 | 77 | 10.5% |
| Closest spelling match, character TF-IDF | 92 | 249 | 34.0% |
| Ridge regression on MiniLM | 118 | 280 | 38.2% |
| Nearest MiniLM example per activity | 113 | 285 | 38.9% |
| Current MiniLM and neural scorer | 123 | 301 | 41.1% |
| Current model plus linear property adjustment | 126 | 313 | 42.7% |
| Current model plus neural property adjustment | 126 | 313 | 42.7% |

The [comparison runner](../../scripts/compare020.py) uses training frequency then alphabetical order to resolve ties for the first four methods. The final three replay the locked 018A and 018B predictions with their original alphabetical tie breaks. This is a retrospective comparison on familiar questions. The 10,000 paired bootstrap draws resample connected groups. The current model's advantage over nearest-example retrieval was 16 hits, with a 95% interval of −0.27 to +4.79 percentage points. Keeping the already working scorer costs little, although nearest-example search remains a credible simpler fallback.

The current method freezes MiniLM, then averages five small networks. Each has one hidden layer with 12 units. They combine closest match, mean of three closest matches, word overlap, exact match, activity frequency and similarity to the activity name. The two adjustments use material family, lifecycle stage, physical form and composition. The linear adjustment tied the more complex one. Neither met the [018B decision rule](../018b_properties/protocol.md).

## What could change the choice?

| Option | Decision |
|---|---|
| MPNet | Defer. It [tied MiniLM at 249/612](../015_encoder/README.md) with 8.5 times the encoding time. That comparison used an earlier bank. |
| Multilingual embeddings such as [BGE-M3](https://huggingface.co/BAAI/bge-m3) or [Qwen3-Embedding](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | Test one if users submit multilingual descriptions and a translated baseline misses verified equivalents. |
| [Cross-encoder](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html) | Consider when we have detailed candidate specifications. Scoring pairs of short names alone leaves missing facts unresolved. This differs from the small [014 reranker](../014_reranking/README.md). |
| CatBoost or LambdaMART | First structured challenger when dated lot properties, recipient requirements and comparable accept/reject decisions are available. Compare with simple constraints and the linear adjustment. |
| Fine-tuned bi-encoder or multilabel classifier | Wait for multiple supported uses per material and genuinely incompatible pairs. 696 of 733 questions record one activity. Treat unobserved alternatives as unknown. |
| Graph models | Reconsider when suppliers, materials and recipient nodes repeatedly connect across independent sources. Keep project identity out of held-out features. |
| Generative models | Use for proposing structured extractions with source locators. Require source checks before admission. Generated suggestions provide no independent training labels. |

An ideal reordering of the existing first ten could recover at most 406/733 (55.4%) on these folds. Reaching the proposed 65% would require at least 477 hits, so a top-ten reranker alone cannot get there. Look for independent examples that bring new uses into consideration and collect explicit recipient requirements. Test the next consolidated bank against this one on matched groups before promotion.

## Public evidence intake

[North America](america.csv) · [Asia and Oceania](asia.csv) · [Europe](europe.csv)

The [importer](../../scripts/intake020.py) compared 56 observations with 1,949 historical records. Eight collided with prior evidence, two need further verification and ten went to a new reserve. The other 36 added 35 connected groups and 36 links. The original 56 reserved questions remain unscored. There are now 66 across all reserves.

| Snapshot | Questions | Links | Activities | Connected groups |
|---|---:|---:|---:|---:|
| Live 019 model | 733 | 778 | 161 | 340 |
| New research bank | 769 | 814 | 164 | 375 |

Ten of the original 92 activities with only one or two groups now have at least three. Glass recycling rose from one to five groups and furniture refurbishment from one to three. Three new activities bring the total with one or two groups to 85. These are counts of source and party groups. Several entries are historical, pilot-scale or operator-reported. Counts do not establish current acceptance, independence of every organisation or an accuracy gain. Recheck source terms before commercial reuse.

## Replay

Follow [018B](../018b_properties/README.md#how-to-reproduce) for the frozen scores and [017B](../../docs/DATA_017_HANDOFF.md) for the training export. Use the same snapshot path for both commands. The comparison never fits on the new intake.

```sh
python3.14 -m scripts.compare020 --snapshot data/replay/017b
python3.14 -m scripts.intake020 --snapshot data/replay/017b > /tmp/020-report.json
cmp /tmp/020-report.json experiments/020_intake/results.json
python3.14 -m unittest discover -s tests -p '*020.py'
```

Local exports under data/020 include the training bank, decision ledger, feature provenance and a separate reserve. The live predictor remains pinned to the original 017B input.
