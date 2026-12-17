# Circular 006 · Do European cases help with Japanese materials?

17 December 2026 · [Study plan](protocol.md) · [Input fingerprints](lock.json) · [Aggregate scores](results.json)

**Similarity search found the documented recipient activity in nine of 16 Japanese cases after adding European examples, up from five.** All four extra hits came from activities missing from the previous vocabulary. Search still found five of the eight answers it could already name. The result supports collecting examples that expand coverage. The sample is too small and selective to estimate how often a business will accept a new batch.

## The comparison

We held aside every Japanese example and fixed the sources, exclusions, translated inputs and rules before scoring. Each question asks which activity used the material. Only the English material name goes to MiniLM. Each answer comes from a source describing a historical use. A hit means the documented activity appears in five suggestions.

| Training set | Examples grouped by project and material | Activities available | Answers the model could name | Popularity | Exact lookup | Similarity | Ridge |
|---|---:|---:|---:|---:|---:|---:|---:|
| 005 replay | 120 | 66 | 8/16 | 2 | 2 | 5 | 4 |
| Add five EU examples of known activities | 125 | 66 | 8/16 | 2 | 2 | 5 | 5 |
| Add all 14 eligible EU examples | 134 | 73 | 12/16 | 2 | 2 | 9 | 8 |

Each of the last four columns counts top-five hits out of 16. No Japanese material description exactly matched a normalised training string. Exact lookup always fell back to popularity. That does not make the underlying materials all new. The frozen encoder can recognise related descriptions. The saved 005 checkpoint and the replay returned identical top-five lists for similarity and ridge across all 16 inputs.

With the larger set, similarity returned the recorded activity **first in six cases** and ridge in five. Each method gained four top-five hits and lost none. For each, the average gain was 25 percentage points, with a descriptive 95% project bootstrap interval of 6.25 to 50 points from 10,000 draws. Each Japanese project supplies one question. Resampling captures variation among those projects only. It cannot correct selection effects or common industries.

### Where the extra hits came from

| Japanese input | Recorded activity | Similarity rank after expansion | European training example |
|---|---|---:|---|
| [Surplus cooked rice](https://www.ritsumei.ac.jp/sdgs/interview/detail/?id=73) | Brewing | 1 | [Bread and biscuit surplus in Belgium](https://circularports.vlaanderen-circulair.be/cases/brussels-beer-project/) |
| [Discarded renovation glazing](https://www.agc.com/news/detail/1211104_2148.html) | Flat glass manufacturing | 1 | [Glass offcuts in Germany](https://www.saint-gobain.com/en/news/circular-economy-heart-customer-relations) |
| [Recovered gypsum](https://www.chiyoda-ute.co.jp/common/pdf/news/release_CCB_9.5mm_20250106.pdf) | Gypsum board manufacturing | 1 | [Plaster waste in France](https://www.placo.fr/documents/fdes/fdes-megaplac-25.pdf#page=24) |
| [Chips from demolition wood](https://www.novopan.co.jp/about/flow/) | Particleboard manufacturing | 2 | [Wood residues in Italy](https://www.stenarecycling.com/news-insights/customer-case/turning-production-waste-into-new-panels--circular-collaboration-with-egger-italy/) |

Ridge gained the first three plus the construction use of coal fly ash. It missed particleboard. Four test activities were still outside both expanded rankings' vocabulary — biochar, cosmetics, chalk and leather tanning. Three further similarity misses involved known activities, namely biogas and two textile cases.

Removing one commemorative beer batch and three within-group cases leaves 12 questions. On those, similarity moved from 3 to 6 hits and ridge from 3 to 5. Some remaining sources leave the relationship between firms unclear. None of these counts establish recurring purchases.

## What was added

| Source annotations | Collected | Training | Test |
|---|---:|---:|---:|
| [EU food and drink](eu_food.json) | 8 | 5 | 0 |
| [EU industry](eu_industry.json) | 9 | 9 | 0 |
| [Japanese food and agriculture](jp_food.json) | 7 | 0 | 7 |
| [Japanese industry](jp_industry.json) | 9 | 0 | 9 |

The EU material covers eight countries and 13 eligible projects. Two same-site Belgian bakery and brewery examples were retained only as context. Five possible overlap flags concerned the generic word “farmers” in one Dutch citrus-pulp example. We excluded it because the recipient was too vague. The EU training material includes a completed Spanish road demonstration. Do not infer ongoing shipments. No Japanese case triggered a match with the earlier evidence index.

These are original summaries of public reports and cases. The entries preserve material wording, translated English descriptions, source URLs, evidence types, scope and limitations. A year can denote the report rather than the exchange. An empty year means the date was unavailable. A reporting address may differ from a receiving plant. The Japanese university beer report and the technical article on coal ash are distinct types of academic evidence. These examples do not constitute a bulk import of academic papers or government inventories.

Some activity names were aligned manually across languages, including brewing and gypsum board manufacturing. Overlap checks use project and organisation names, locations and references. They may miss translated aliases or indirect relationships. The W2RKG research partition was not opened. These cases were held out from Circular training, but we cannot verify whether a public source appeared in MiniLM pretraining. Separate test projects and a new evaluation are needed after any tuning.

## What the workshop example revealed

With **clean hardwood offcuts**, the expanded similarity ranking started with particleboard manufacturing, flat glass manufacturing and a paper mill. The second suggestion was supported by a glass-offcuts record. A similar description can hide an incompatible material. Each similarity suggestion now includes the closest supporting training material, its project and a link. A source for a suggestion does not prove compatibility.

**Decision for 007.** Build a small graph connecting materials, physical form, process, output and recipient activity with source evidence. Use the observed mismatch as a regression example. Compare compatibility checks with unfiltered retrieval on fresh cases, tracking both inappropriate suggestions removed and valid opportunities lost. Preserve unusual but evidenced routes, and keep direct reuse separate from industrial conversion.

## Reproduce

Use the [005 setup](../005_quality/README.md#reproduce-locally), including the pinned 004 encoder, candidate CSV and context index. Run the commands below from the repository root. The first command recreates the local evidence snapshot. No Pollution Inventory file is required.

```sh
python3.14 -m scripts.evidence005
python3.14 -m unittest discover -s tests
python3.14 -m scripts.transfer006
python3.14 -m scripts.transfer006 --material 'clean hardwood offcuts'
git diff -- experiments/006_transfer/results.json
```

The score file reports counts, coverage, reciprocal rank truncated at five and paired differences. Local files under `data/006/` contain the review flags, predictions and experimental checkpoint. Replaying this experiment does not change the 005 model. The cohort lock rejects edited source annotations. Version any revised study separately.
