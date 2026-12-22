# Circular

Circular ranks potential industrial uses for surplus materials using documented examples of reuse. A top-five hit means that at least one recorded use appeared among the first five suggestions. A match still needs a buyer and a material suitability check.

## Try Circular locally

On the prepared Mac, open **Circular.command** or run `python3.14 -m scripts.predict019` in the repository. Enter a material such as **spent coffee grounds** to see potential uses and supporting examples. Type `+` to inspect weaker suggestions. [Setup and limitations](experiments/019_predictor/README.md) cover the required local data and weights.

## Data and model status · 22 December 2026

**Live model · 733 training examples · 778 documented links · 161 activities · 340 connected groups.** The two verified expansion batches added 78 and 43 examples. The [data checkpoint](docs/DATA_017_HANDOFF.md) records the inputs and replay steps. Through 017B, 56 questions were reserved.

[018A](experiments/018a_baseline/README.md) compared both training banks on the same 733 questions with connected projects held out. The expanded model found a documented use in its first five suggestions for 301 questions (41.1%), up from 284 (38.7%). The gain came from broader activity coverage and remains uncertain.

[018B](experiments/018b_properties/README.md) added material family, lifecycle stage, form and composition. The simple linear adjustment and the neural network both reached **313/733 (42.7%)**. Neither reached the 338-hit target. The project reference remains 006.

**[020 research bank](experiments/020_intake/README.md) · 769 examples · 814 links · 164 activities · 375 connected groups.** The new data has passed screening and awaits a consolidated model comparison. All 66 reserved questions remain unscored.

## Research and software through 020

| Result | What we learned |
|---|---|
| [009–009D · Data expansion](experiments/009d_expansion/README.md) | The training bank grew from 232 to 612 examples. The 509-example model led on the 180 historical questions with 107 top-five hits. |
| [010–014 · Ranking tests](experiments/013_group_support/README.md) | Holding out whole project groups gave the expanded MiniLM model 249/612 top-five hits, up from 228/612 using the earlier bank. The measured gain remains uncertain. |
| [015 · Encoder comparison](experiments/015_encoder/README.md) | With the expanded bank, MiniLM and MPNet both scored 249/612. MPNet took 8.5 times as long to encode the same descriptions. |
| [016A–B · Material evidence](experiments/016b_enrichment/README.md) | Family identified on 542 of 612 questions. Earlier material annotations supplied additional details on 21. |
| [016C · Collection](experiments/016c_collection/README.md) | Re-screened the 009A archive against 1,742 records and built a manufacturer review queue. |
| [017A](experiments/017a_growth/README.md) and [017B](experiments/017b_growth/README.md) · Expansion | Replayed 733 questions in 340 groups after source review. The last encoder comparison used 612. |
| [018A · Matched text baseline](experiments/018a_baseline/README.md) | The expanded bank supplied 18 hits for previously unavailable answers and lost one net hit elsewhere. |
| [018B · Material properties](experiments/018b_properties/README.md) | The neural adjustment gained 27 top-five hits and lost 15 against text. It tied the linear adjustment. |
| [019 · Local predictor](experiments/019_predictor/README.md) | Saved the 018A text ensemble for reuse. All 180 historical shortlists replayed exactly. The first screen separates weaker suggestions. |
| [020 · Model audit and public intake](experiments/020_intake/README.md) | Compared seven methods on the same 733 questions. Screened 56 new observations and admitted 36 to a separate research bank. |

[Full experiment timeline](docs/ROADMAP.md) · [Latest results](experiments/020_intake/README.md) · [Separate workshop exercise](experiments/011_material_fit/README.md)

The historical and grouped tests ask different questions. Their percentages are not directly comparable. Both informed development.

## Earlier experiments

**008E · Mixed materials** — Selecting the expanded model by keywords raised neural top-five hits from 21/48 to 24/48. Always expanding also scored 24/48. The rule preserved all 17 original non-wood hits but missed two useful wood matches. Its advantage over the original remains uncertain. Keep 006 as the reference.

[Review the trade-off](experiments/008e_mixed_materials/README.md) · [Inspect the cases](experiments/008e_mixed_materials/cases.json) · [Compare all scores](experiments/008e_mixed_materials/results.json)

**008D · More wood examples** — Adding 24 examples improved neural top-five hits from 5/24 to 21/24 on separate wood projects. Keeping the old neural weights with the new examples already achieved 20/24. The test deliberately balanced eight known uses. One earlier non-wood hit was lost. Keep 006 as the reference.

[Review the comparison](experiments/008d_wood_training/README.md) · [Inspect the split and sources](experiments/008d_wood_training/cases.json) · [Check all scores](experiments/008d_wood_training/results.json)

**008C · Material form and condition** — The neural ranker found the documented activity in its top five for 4 of 16 new projects with the material name and 4 of 16 with added details. It gained cashmere recycling and lost the coffee-cup paper mill. All eight wood cases missed. Keep 006 as the reference.

[Review the wood misses](experiments/008c_material_properties/README.md) · [Inspect the cases](experiments/008c_material_properties/cases.json) · [Compare the scores](experiments/008c_material_properties/results.json)

**008B · Material names** — On 16 new projects, the neural ranker found the documented activity in its top five for both published descriptions in 7 cases. Normalising the names changed 14 descriptions and left the same seven hits. The default model is unchanged.

[Review the paired test](experiments/008b_material_names/README.md) · [Compare the source descriptions](experiments/008b_material_names/cases.json) · [Check the results](experiments/008b_material_names/results.json)

**008 · Neural ranking** — On 20 new cases the neural model found a documented activity in its top five 8 times, compared with 6 for similarity. Rewording the same cases reversed the lead to 6 versus 9. Keep 006 as the reference.

[Review the comparison](experiments/008_neural_ranking/README.md) · [Inspect the evidence](experiments/008_neural_ranking/cases.json) · [Check the scores](experiments/008_neural_ranking/results.json)

**007D · Retraining** — Adding 66 training questions raised similarity search from 4/26 to 6/26 top-five hits. Both gains involved CO₂ going to greenhouses. Exact lookup with a frequency fallback also scored 6/26. Keep 006 as the reference.

[Review the experiment](experiments/007d_retraining/README.md) · [Inspect the scores](experiments/007d_retraining/results.json) · [Roadmap](docs/ROADMAP.md)

**007C · Data preparation** — We prepared 66 additional training questions and reserved 26 questions from 14 other projects for testing. The expanded vocabulary contains a possible answer for 16 of 26, up from 12.

[Review the split](experiments/007c_preparation/README.md) · [See the decisions](experiments/007c_preparation/review.csv) · [Check the counts](experiments/007c_preparation/results.json)

**007B · International collection** — We screened 425 Cambridge exchange records and 177 source-linked case annotations. The first review queue contains 194 material and activity combinations across 83 project groups. A separate US register covers 542 landfill gas projects. Training is unchanged.

[Review the collection](experiments/007b_collection/README.md) · [Inspect the audit](experiments/007b_collection/results.json) · [Roadmap](docs/ROADMAP.md)

**007 · Material compatibility** — A graph of documented uses moved the correct activity into the top five for one of nine new projects. Similarity search went from 4/9 to 5/9. Changing one word erased that gain. Keep 006 as the reference.

[See the comparison](experiments/007_compatibility/README.md) · [Check the wording test](experiments/007_compatibility/sensitivity.json) · [Try a material](experiments/007_compatibility/README.md#reproduce)

**006D · Retraining and reported destinations** — Adding eight cases improved the Japanese replay by one hit but gave no gain on five fresh questions. In Chile, looking up local history by municipality and waste code found a reported destination in 58.8% of first-five lists, compared with 56.9% for Naive Bayes. Keep 006 as the reference.

[Read both experiments](experiments/006d_retrain/README.md) · [Check scores](experiments/006d_retrain/results.json) · [Roadmap](docs/ROADMAP.md)

**006C · Extraction, translation and cleaning** — We prepared Chilean waste reports, US chemical transfers and a research vocabulary as separate local review files. The model is unchanged. Next comes 006D, where we select suitable evidence and test retraining.

[Inspect the pipeline results](experiments/006c_pipeline/README.md) · [Original experiment sequence](docs/ROADMAP.md)

**006B · Worldwide data search** — We catalogued 64 sources and inspected six files. Chile's 2025 industrial waste records link 32,552 distinct pairs of facilities reporting positive tonnage. Generators reported sending nonhazardous wood to five destinations for recycling. We will check what they produce before using these cases. Training is unchanged.

[Read the findings](experiments/006b_sources/README.md) · [Explore the catalogue](experiments/006b_sources/sources.csv)

**Experiment 006** — With 14 European examples added, similarity search found the recorded activity in 9 of 16 Japanese cases, up from 5. All four gains involved new activity labels. The model also suggested a glass processor for wood offcuts. We will test material compatibility before treating suggestions as leads.

[Read the transfer test](experiments/006_transfer/README.md) · [Review the inputs](experiments/006_transfer/lock.json) · [Run 006](experiments/006_transfer/README.md#reproduce)

**Experiment 005** — Reviewing recipient names restored coverage for 22 of 77 previously unanswerable questions. On 112 comparable questions the trained model found one fewer recorded answer after retraining. We will test new sources on independent cases.

[Read the results](experiments/005_quality/README.md) · [Inspect the label audit](experiments/005_quality/audit.json) · [Run 005](experiments/005_quality/README.md#reproduce-locally)

**Experiment 004** — Which businesses might use a by-product? On 128 historical questions across 14 industrial parks, similarity search found a recorded recipient label in its top five 23 times. A trained model did so 24 times. We also tested waste-code prediction across years, checked a research ranking and built a searchable collection of 175 source-linked entries. The next priority is to distinguish direct reuse from processing and test real requirements.

[Results and next steps](experiments/004_evidence/README.md) · [Run locally](experiments/004_evidence/REPRODUCE.md) · [Data sources](docs/DATA_SOURCES.md)

**Experiment 003** — Frequency still leads on 430 development queries. Ridge regression with Apple or MiniLM sentence embeddings found 25 hits apiece that frequency missed. The Apple models ranked collagen first for fish bone. The next question is whether the suggestions describe products that someone could actually use.

[Experiment 003 report](experiments/003_semantic/README.md) · [Network maths](docs/FIRST_NETWORK.md) · [Roadmap](docs/ROADMAP.md)

## Reproduce experiment 003

Clone the private repository using the URL under **Code** on GitHub, then open a terminal in the project root. Create a Python 3.14 virtual environment and install [the dependencies](requirements.txt).

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python3.14 -m pip install -r requirements.txt
```

Follow the [data instructions](data/README.md) to obtain the research input. Run the commands below from the project root. They regenerate the reported experiments and replace local outputs with the same name. Training data, checkpoints and per-query predictions are excluded from Git.

```sh
python3.14 -m unittest discover -s tests
python3.14 -m scripts.split003 data/w2r.json
python3.14 -m scripts.compare003 data/w2r.json --baseline-only
python3.14 -m scripts.transformer003
python3.14 -m scripts.sample003 data/w2r.json
```

The split command prints the audit. Compare it with [split.json](experiments/003_semantic/split.json). The last command recreates the private training sample in row order. Match its IDs to the [two AI reviews](experiments/003_semantic/label_review.json).

### Frozen Apple features

On macOS with Swift and the English NaturalLanguage sentence embedding installed, use these two commands. The revision and OS can affect results.

```sh
python3.14 -m scripts.apple003
python3.14 -m scripts.compare003 data/w2r.json --embeddings data/003_apple.npz --metrics experiments/003_semantic/apple.json --predictions data/003_apple_predictions.json
```

### Frozen MiniLM features

The [MiniLM run](experiments/003_semantic/minilm.json) used transformers 5.4.0 and the [official pinned model directory](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41). Download the six checkpoint files into `data/003_encoder`, then encode and compare. The loader checks the weights digest before loading and runs offline.

```sh
python3.14 -m pip install transformers==5.4.0
mkdir -p data/003_encoder
for file in model.safetensors config.json tokenizer.json tokenizer_config.json special_tokens_map.json vocab.txt
do
  curl --fail --location --output "data/003_encoder/$file" \
    "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/$file" || break
done
python3.14 -m scripts.encode003
python3.14 -m scripts.compare003 data/w2r.json --embeddings data/003_embeddings.npz --metrics experiments/003_semantic/minilm.json --predictions data/003_minilm_predictions.json
```

## Experiment 002

**Earlier result** — On 700 development names, the five most frequent outputs achieved a 25.86% hit rate. The character-based neural model averaged 17.54% across five runs. The model predicts labels from research papers. It cannot confirm a local exchange.

[Read the experiment](experiments/002_neural/README.md) · [Learn the maths](docs/FIRST_NETWORK.md) · [View the roadmap](docs/ROADMAP.md)

## Run the first network

Use the same Python environment and [research input](data/README.md). Run these commands from the project root. Training overwrites the local experiment outputs. If you already have the checkpoint, you can run prediction directly.

```sh
python3.14 -m unittest discover -s tests -v
python3.14 scripts/train.py data/w2r.json
python3.14 scripts/diagnose.py
python3.14 scripts/predict.py "wood waste"
```

The first saved checkpoint uses seed 17. The coverage percentage measures the fraction of distinct nonblank character fragments recognised. It is **not a confidence score**. Unsupported text triggers an abstention. The example above has complete feature coverage and zero exact hits.

## London pilot

Start with a question a workshop can answer. Could it use a batch of untreated solid hardwood offcuts for a job it already does, at a lower total cost than its current option? Start around Blackhorse Lane in Walthamstow. Secure a repeat requirement before asking joiners to sort any wood.

**First field milestone** — One producer and one independent recipient confirm the same batch, its intended use, timing, costs and lawful route. Each should be at least as well off as before, with a positive combined saving. Track a completed collection and a repeat separately.

**First technical milestone** — Predict a documented material relationship for an unseen input better than the strongest simple baseline. [The first experiment and its code](experiments/001_baseline/README.md) are available. No local match or partnership has been established. The first neural model fell short of the benchmark.

## Reproduce experiment 001

Use Node and Python 3. The [data instructions](data/README.md) explain how to restore the excluded research snapshot. From the project root run

```sh
node scripts/audit.mjs data/w2r.json
python3 tests/replay.py
```

[Experiment notes](experiments/001_baseline/README.md) · [Roadmap](docs/ROADMAP.md)

## Start a new experiment

Update `main` with `git pull --ff-only`, then create a branch with `git switch -c experiment/018-short-name`. Record the setup and aggregate results in `experiments/`, run the tests, and push the branch. Open a pull request against `main`. For Circular experiment branches we create, review the diff, test results, data exclusions and any review feedback. Resolve issues, check that the remote head matches the tested commit, then merge and verify `main`. Respect branch protection and required checks.

## Project documents

- [Project vision](docs/PROJECT_VISION.md)
- [Competitive position](docs/COMPETITOR_ANALYSIS.md)
- [Research review](docs/RESEARCH.md)
- [Data sources and permissions](docs/DATA_SOURCES.md)
- [Data dictionary](docs/DATA_DICTIONARY.md)
- [Model experiments](docs/MODEL_EXPERIMENTS.md)
- [Architecture and repository](docs/ARCHITECTURE.md)
- [Outreach](docs/OUTREACH.md)
- [Roadmap](docs/ROADMAP.md)
- [Decisions](docs/DECISIONS.md)
- [Backlog](docs/BACKLOG.md)
