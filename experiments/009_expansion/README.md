# Circular 009 · First training data expansion

17 December 2026 · [Source ledger](batch01.csv) · [Counts by activity](results.json) · [All scores](comparison.json)

**57 more examples are available for experiments. The neural model lost six top-five matches when trained on all of them.** Keep 006 as the reference. The last expanded research model (232 examples) remains the comparison point.

A shortlist counts as a hit when any documented activity appears among the first five suggestions. For example, the Bondi road project used crushed glass in both asphalt and concrete. Either answer counts for that training question. Undocumented uses may also be valid.

## What changed

| Measure | Previous | With batch 1 |
|---|---:|---:|
| Project and material examples | 232 | 289 |
| Documented activity links | 259 | 320 |
| Distinct activities | 110 | 117 |
| Activities with only one example | 62 | 60 |
| Groups kept together during neural fitting | 91 | 100 |

The batch covers 21 projects from nine accepted documents. Of 73 manually annotated observations across 12 documents, five triggered historical overlap checks, two described a shipment or a hypothetical use, and four need further evidence. That leaves 62 observations. Repeated use of surplus mesh at Hutt Street accounts for one duplicate. Four more links provide additional destinations for existing questions. The remaining 57 questions include 40 from one Australian report. They are correlated.

Eight activities that previously had one example gained support. Food ingredient manufacturing rose from one to five and growing medium manufacturing from one to three. Concrete manufacturing, flooring installation, the textile industry, textile recycling, textile reuse and wood product reuse each rose from one to two. Six of the seven newly introduced activities have just one example. See [all 117 counts](results.json).

## Does the extra evidence improve matching?

Each pair shows the number of correct matches before and after adding the batch. The denominator is 180 historical questions. The 232-example arm reproduces the published 008E first and top-five totals for all eight methods.

| Method | First choice | In first five | Gained | Lost |
|---|---:|---:|---:|---:|
| Frequency | 1 → 7 | 17 → 17 | 0 | 0 |
| Exact with frequency fallback | 1 → 7 | 20 → 20 | 0 | 0 |
| Cosine similarity | 35 → 34 | 87 → 88 | 6 | 5 |
| Ridge | 32 → 29 | 77 → 80 | 11 | 8 |
| Cosine with graph | 36 → 35 | 88 → 89 | 6 | 5 |
| Ridge with graph | 33 → 32 | 78 → 81 | 10 | 7 |
| Linear | 32 → 33 | 90 → 90 | 8 | 8 |
| Neural | 40 → 39 | 94 → 88 | 6 | 12 |

**The neural model suggested construction too often.** Four building projects added 27 construction examples, raising that label from seven to 34. It appeared on 84 shortlists, up from 11. It helped for excavated clay but also appeared for surplus cooked rice, where brewing fell out of the first five.

After seeing the results, we tested leaving out just the 27 new construction-only examples. With 262 training examples the neural model put 45 answers first and 92 in the first five. That recovered four of the six net losses while still falling short of 94. This exploratory comparison changes both the training mix and the sample size. It does not isolate a cause or justify selecting a model on these questions.

| Original family | Questions | Neural first | Neural first five |
|---|---:|---:|---:|
| Wood | 48 | 23 → 18 | 36 → 35 |
| Food | 17 | 3 → 3 | 9 → 8 |
| Fibre | 17 | 1 → 3 | 5 → 4 |
| Minerals | 17 | 6 → 7 | 12 → 11 |
| Polymers | 17 | 0 → 0 | 7 → 6 |
| Paper | 4 | 0 → 0 | 2 → 2 |
| Textile | 4 | 0 → 2 | 2 → 2 |
| Earlier studies without these family labels | 56 | 7 → 6 | 21 → 20 |

The frozen questions come from 006 (16), 006D (5), 007 (9), 007D (26), 008 (20), 008B (16), 008C (16), 008D (24) and 008E (48). The 007C test split is counted once under 007D. The sixth 006D candidate was withheld at source. Alternate phrasings and replays contribute no extra questions. Original family definitions vary across studies. In particular the 24 wood questions in 008D were intentionally balanced. This pooled diagnostic weights each question equally and cannot estimate performance on live listings.

## Source selection and review

We reviewed the [64-source inventory](../006b_sources/sources.csv) and [past screening](../007b_collection/README.md). The ledger adds public evidence with identifiable inputs and actual uses. It is a selected sample, not an exhaustive crawl. Original material fields are concise source descriptions, sometimes paraphrased. The normalised material is the only input text for ranking.

| Source and scale | Evidence, access and reuse considerations | Decision |
|---|---|---|
| [Australian construction guide](https://www.dcceew.gov.au/sites/default/files/documents/case-studies.pdf), 15 case studies, 51 annotations | Public government PDF with project descriptions, including concrete and textile reuse. Commonwealth copyright notice on p. 2. | Store factual annotations and page locators. Keep all 40 accepted questions in one group. |
| Eleven additional public product, company and certification sources, 22 annotations | Named uses include [food ingredients](https://www.renewalmill.com/pages/upcycled-ingredients), [recycled textiles](https://www.soex.de/en/services/recycling/) and [growing media](https://melcourt.co.uk/products/sylvagrow-peat-free-composts/sylvagrow-multi-purpose/). No general reuse licence established. | 17 questions from eight documents. Links and evidence notes in the ledger. |
| MAESTRI, 425 local rows, 281 implemented | Downloadable CC BY-SA 4.0 workbook. Previously reviewed, including utilities, ambiguous inputs and shared sites. | Preserve earlier split. No repeat import. |
| Chile RETC, 261,011 generator rows, and US TRI, 107,613 transfer rows | Public files. Catalogue lists ODbL for the former and unconfirmed terms for the latter. A destination can be an intermediary. | Use to discover parties to investigate. No manufacturing labels inferred. |
| EPA landfill gas, 542 projects, and Barahmand vocabulary, 152,548 rows | Public register dominated by one material. CC0 research vocabulary contains terms without confirmed users. | Keep separate from the general reuse bank. |
| NSW Circulate, 61 projects in catalogue | Public programme reports, rights unconfirmed. Completed cases can cover uncommon manufacturing activities. Some participants are already reserved. | Review case by case before a further import. |

The Australian report was prepared by Edge Environment for the Australian Government in 2011. The local dataset also builds on Evans, Benedetti and Holgado Granados (2017), [Cambridge MAESTRI](https://doi.org/10.17863/CAM.12608). Derived MAESTRI fields retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See [007B](../007b_collection/README.md) for earlier terms. No original PDFs, model weights or derived training exports are included in the tracked study files. Reported use includes internal recovery and finished products. It establishes neither a verified delivery nor present demand. Commercial reuse rights remain unresolved.

### Decisions and limits

- We screened against 1,220 prior records, including previously rejected candidates and all 008E cases. A match on a prior document, project or named party holds the project and its linked parties. Supplier and recipient roles can swap. Prior source fragments, alternate URLs, common company suffixes and selected aliases are checked. Accepted projects sharing a document or party stay together during training. Separate case studies within a new report can pass when another case in the report is rejected for a prior party.
- Vinidex matches 006D. We linked CSR Gyprock to [Saint-Gobain](https://www.saint-gobain.com/en/news/saint-gobain-completes-acquisition-csr-australia). Holcim and Constellium occur in earlier evidence. The name Recover triggered possible matches in older prose. That last result may be a false positive. All five remain excluded.
- The review queue covers milk bottle processing, EPS pod offcuts, the surplus status of bananas and contradictory accounts of maple bark sourcing. The carpet yarn sale and a future treated wood market remain excluded. Generic or translated names, unreported corporate links and mirrored publications may escape screening. Named parties include programme partners where known. They need not be the legal buyer.
- The next target is 500, leaving 211 examples to collect. Prioritise multiple independent sites per rare activity. Track how many different projects support a label alongside example counts. Repeat the comparison at 500, 1,000 and 2,000 and reserve fresh projects before selecting any replacement model.

## Reproduce and extend

Use the project Python environment and [008D inputs](../008d_wood_training/README.md). Keep the pinned 008E cases and aggregate results available. Both commands run offline from the repository root.

```sh
python3.14 -m scripts.expand009 > data/009-audit.json
cmp data/009-audit.json experiments/009_expansion/results.json
python3.14 -m scripts.compare009 > data/009-check.json
cmp data/009-check.json experiments/009_expansion/comparison.json
python3.14 -m unittest discover -s tests
```

[The importer](../../scripts/expand009.py) rebuilds the ledger, review queue, exclusions, accepted questions and combined training JSONL in the ignored data/009 directory. Join accepted record IDs to ledger IDs for provenance. [The comparison](../../scripts/compare009.py) verifies the collection, fits the same eight methods with the historical graph and MiniLM encoder, and writes local shortlists. The neural and linear methods use the previous five seeds and exclude each training question's connected group when computing features. No deployed checkpoint changes.

For a new batch, review the underlying documents and add a batchNN.csv with the same header and stable IDs. Use semicolon-separated known parties and consistent canonical project and material names across reports. Use reported only for a demonstrated use with a specific receiving activity. Mark the remainder uncertain, shipment, hypothetical or research. Preserve independent observations under separate IDs. Repeated IDs must match exactly. Review the resulting holds, group sizes and counts before pinning a new version and running comparisons. Archive this snapshot for historical replay.
