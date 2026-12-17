# 006D · Can additional evidence improve Circular's recommendations?

17 December 2026 · [Study plan](protocol.md) · [Input hashes](lock.json) · [Import counts](import.json) · [Scores](results.json)

**Keep 006 as the reference model.** Eight extra examples helped on one previously seen evaluation question. They did not improve results on five fresh cases. In a separate Chilean experiment, waste code and local reporting history together predicted destinations better than the fitted classifier. Neither task establishes that a business will accept a new batch.

## A · Which industry used this material?

We retrained the 006 ridge model using frozen MiniLM embeddings and the original penalty. We also updated similarity search, frequency and exact lookup. The [eight additional examples](additions.json) cover six projects in South Africa and Chile. These are short factual annotations from independent reports and programme case studies. We counted different materials in the same project separately, including wood ash used in bricks and charred wood used as fuel. Two projects involve the same supplier, Pallet Cycle.

| Evaluation set | Method | Original 006, top five | 006D, top five | 006D, first choice |
|---|---|---:|---:|---:|
| Five fresh projects | Similarity | 1/5 | 1/5 | 0/5 |
| Five fresh projects | Ridge | 0/5 | 0/5 | 0/5 |
| Japanese replay | Similarity | 9/16 | 10/16 | 7/16 |
| Japanese replay | Ridge | 8/16 | 9/16 | 5/16 |

Training grew from 134 to 142 project and material combinations, with 75 activity labels, up from 73. We checked the additional records for overlap with prior cases by project, parties and source. No candidate collisions were flagged. A text-based check can miss aliases. All 16 Japanese examples stayed out of fitting. We already knew the earlier Japanese results, so the replay measures stability and cannot independently confirm generalisation.

The gain on Japan was fruit and vegetable trimmings used to make biogas. The new South African market example described a similar use. Similarity also moved the documented particleboard and construction answers down one place each. Both stayed in the first five.

The [fresh cases](fresh.json) comprise four Australian projects and one in Northern Ireland. Similarity placed composting third for food manufacturing residue. Both methods missed recycled glass used in asphalt and discarded school uniforms turned into desks. Both models lacked the exact activities for PVC pipe manufacture and landfill capping. The latter case documents the use and remediation partner but leaves the landfill unnamed. A sixth candidate, t06, was excluded before scoring because the records described multiple wood routes. The selected sample is small and activity labels vary in specificity. Predicting plastic recycling, for example, does not identify pipe manufacture.

## B · Where did a generator report sending material?

We trained a separate categorical Naive Bayes model using the waste code, origin municipality and region. The model learns how often those three features occur for each destination. The municipality and region are related, which limits the independence assumption in this model. We compared it with four count-based rankings. Each ranking can return five destinations. Local lists use broader counts to fill empty places.

| Dataset | Eligible reports used | Origin sites | Distinct questions | Question and destination pairs |
|---|---:|---:|---:|---:|
| 2024 training | 234,240 | 8,982 | 29,272 | 42,999 |
| Separate 2025 training on returning origins | 240,103 | 7,976 | 30,945 | 44,695 |
| Shared 2025 evaluation on new origins | 12,300 | 1,384 | 2,755 | 3,465 |

One question covers one origin, code, municipality and region. Repeated reports to the same destination give one vote. A hit means at least one reported destination was in the first five suggestions. Of 2,755 questions, 504 had more than one answer. We held out origins absent from eligible 2024 reports. A new facility ID can belong to a company already represented. The test measures performance on unseen origin IDs and allows known receivers.

| Ranking | 2024 fit, tested in 2025 | 2025 fit, same test | 2024 fit, recycling subset |
|---|---:|---:|---:|
| Popularity | 10.9% | 12.2% | 7.2% |
| Waste code | 34.0% | 39.6% | 41.0% |
| Region and code | 56.7% | 67.6% | 51.1% |
| Municipality and code | **58.8%** | **68.2%** | 49.3% |
| Naive Bayes | 56.9% | 61.2% | 40.8% |

**Primary comparison.** The municipality lookup found a reported destination in its first five suggestions for 1,619 of 2,755 questions, versus 1,567 for Naive Bayes. The classifier gained 245 questions and lost 297 relative to the lookup. It ranked a recorded destination first on 28.0% versus 31.7% for the lookup. For 57 questions, no reported destination appeared in the 2024 training data. These remain in the denominator. The best-by-reciprocal-rank field in the JSON is descriptive only.

**Same-year comparison.** Training separately on 2025 reports from returning sites makes contemporary information available. This is a different operational setting. It cannot establish how well a 2025 model will perform in 2026.

**Exploratory recycling check.** After viewing the main results we restricted the test answers to those with the Spanish word *reciclaje* at any treatment level. We kept the 2024 fit and the same inputs. The 741 questions from 484 origins are a subset of the main test. Region and code found 379 answers versus 302 for the classifier. A recycling label alone does not demonstrate final use or demand. The full test includes storage and disposal. Avoid presenting these rates as successful reuse rates.

## How we used the source evidence

The [006C](../006c_pipeline/README.md) review files remain unchanged. For Chile we checked each staged report against the pinned 2025 workbook. We imported the two facility IDs and waste code, with municipality and region from the generator columns. The second release is the **2024 generator** workbook. We excluded the self-linked recipient workbook. The activity model received no destination IDs or automatic industry labels. We withheld US TRI reports because they describe chemical movements, and the research dictionary because it contains terms without receiving activities.

The five wood destinations from 006B illustrate why the distinction matters. We matched public company and location information to reported sites for a role check. No source confirmed the final use of an individual 2025 load.

| Organisation | Evidence and treatment |
|---|---|
| [REMAP](https://www.remap.cl/) | Describes reception and pre-treatment. Final recipient unresolved. |
| [Pallet Araya](https://arayaltda.cl/contacto/) | Describes pallet recycling and timber reuse. Specific output of these loads unknown. |
| [Reviste](https://www.paiscircular.cl/industria/reviste-la-vertiente-social-de-la-empresa-que-recupera-madera-de-la-construccion-para-revestimientos/) | Independent account of a Valparaíso workshop making cladding from recovered construction timber. One case entered training from this account alone. |
| [Reciclaje Choapa Siglo XXI](https://www.mercadopublico.cl/PurchaseOrder/Modules/PO/DetailsPurchaseOrder.aspx?qs=HnA8O70Y40niZYzejVGJ6A%3D%3D) | A municipal purchasing record supports the business identity. The wood outcome remains unknown. |
| [Muebles Pallets](https://www.portalchile.org/empresa/muebles-pallets-spa-77441251) | A directory describes business activities. No verified use of these reports. |

Contains information from Chile's Ministerio del Medio Ambiente, RETC SINADER [industrial generation register](https://datosretc.mma.gob.cl/dataset/residuos), made available under the [Open Database Licence](https://opendatacommons.org/licenses/odbl/1-0/). The local data projections are derived from that register. Keep source attribution and licence with any permitted reuse. Underlying reports, model files, identifiers and predictions remain local. Case URLs document the facts behind our annotations. No publication text was imported into the model. Check third-party terms separately for redistribution and commercial use.

## Reproduce

Use the [006 environment and inputs](../006_transfer/README.md#reproduce) and [006C local snapshot](../006c_pipeline/README.md#reproduce-locally). Download the [2024 generator workbook](https://datosretc.mma.gob.cl/dataset/de6d490b-6543-4060-a2a8-04d92847e123/resource/e46088e6-eab2-4113-99a1-8c9895c15e56/download/gi-sinader-2024-ckan.xlsx) as `data/006d/gi2024.xlsx`. Retain the 2025 workbook under `data/006b/generators.xlsx`. The code rejects unrecognised releases and checks both local projections against the locked import hashes.

```sh
python3.14 -m unittest discover -s tests
python3.14 -m scripts.import006d > data/006d/import.json
cmp data/006d/import.json experiments/006d_retrain/import.json
python3.14 -m scripts.retrain006d
git diff --exit-code -- experiments/006d_retrain/results.json
```

The candidate activity checkpoint and two destination fits remain in `data/006d/`. The recycling diagnostic refits the same 2024 model. The encoder may report an unused position IDs buffer. The script verifies that the original Japanese scores reproduce exactly. The study lock records inputs and the plan, with no external preregistration.

## Decision for 007

Separate material, form, required process, output and activity. A supplier with wood ash and one with reusable timber need different routes. Use local counts for a geographic comparison. Test compatibility on new cases and measure both incorrect recommendations removed and documented routes lost. Keep 006D as an experimental candidate.
