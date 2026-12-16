# Circular 005 · What changed when we cleaned the data?

16 December 2026 · [Audit](audit.json) · [Ranking results](results.json) · [Evidence checks](evidence.json) · [Previous experiment](../004_evidence/README.md)

**Keep the cleaned vocabulary. Keep similarity search as the benchmark.** More of the recorded answers are now recognisable across industrial parks. On comparable questions the trained ranker got one fewer hit after retraining. The next useful test needs independent exchanges from new sites.

## Why 77 questions were out of reach

In 004, we asked 128 times which recipients had used a material. For each question we hid the entire industrial park. In 77 cases, none of the recorded answers occurred under the same name elsewhere in training. We followed those exact questions through the review.

| Outcome for the 77 original questions | Count | Implication |
|---|---:|---|
| Another park uses an equivalent activity label | 22 | The system can now return that activity. The other park could be using a different material. |
| The activity still occurs in only the held-out park | 42 | Look for an independent example of that activity elsewhere. |
| No usable activity remains after review | 13 | Recover a description from the original source or leave the question unresolved. |

The other 51 original questions retained coverage. Feed and oil refining account for 13 of the 22 newly covered questions. For example, a feed mill and an animal feed plant now share a recipient category. They may still have different specifications.

## How we reviewed the data

- **Recipient activities.** We inspected 82 nonblank terms. We kept 30, renamed or grouped 41 and set aside 11. Clinker production stays separate from finished cement production. A scrap dealer and a recycling plant perform different roles. [Review the mapping](../../scripts/labels005.py).
- **Missing information.** Seven of 44 blank entries gave an activity in the original recipient description. The other 37 remain unresolved. An additional 21 rows had a proxy term but insufficient activity evidence. All 58 are in a local review queue with their source and reason. We never used a supplier, park or material to infer the missing recipient activity.
- **Material identity.** Across 239 candidate rows, 130 input names became 127 names in 12 broad groups including “other”. Carbon dioxide and CO2 share a name. Hot seawater, different scrap grades and wet material retain their qualifiers. Wood dust and sawdust remain distinct. Families help browsing. The model only sees material names. [Review the rules](../../scripts/materials005.py).
- **Repeated observations.** The audit found no repeated source key using location with year where present, supplier, recipient and material. Of 181 eligible rows, 36 repeated an existing park–material–activity combination. We count each combination once in training and preserve all observations for inspection. This leaves 145 assignments, 66 activities and 120 questions across the same 14 parks. All Kwinana years stay together.
- **Strength of evidence.** We audited 239 research candidates and 175 context entries. Ten examples contained enough detail to assign process and output categories. For the other 404 those fields remain unknown. No current demand is inferred. Five shared URL groups and eight project overlap groups need review. Four projects link SYMBA and historical park data. Shared references alone do not establish duplicate exchanges. No exact duplicate claim was found within a collection under the stated rules. Paraphrases, translated duplicates and overlaps with the reserved research data remain unverified.

## Did the predictions improve?

The headline top-five hit rate for the trained ranker rose from 24/128 (18.75%) to 45/120 (37.50%). Both the answer labels and the questions changed. This comparison cannot establish a doubling of performance.

### Same questions and same answers

We replayed the original folds, checked the scores against 004 and translated the original five predictions into the new vocabulary. We kept the original five slots, including duplicates or unresolved terms, without filling them from lower ranks. We compared the two versions on the same reviewed answers. Of 128 original questions, 13 lost their only usable target, two gained additional answers and one split into two grades of scrap. This left **112 comparable questions across 14 parks**.

| Method | 004 rescored | 005 retrained or rebuilt | Gained | Lost |
|---|---:|---:|---:|---:|
| Popularity | 23 | 23 | 0 | 0 |
| Exact lookup then popularity | 23 | 23 | 0 | 0 |
| Similar-material search | 39 | 41 | 3 | 1 |
| MiniLM with ridge regression | 45 | 44 | 0 | 1 |

Giving each park equal weight, the change for ridge was −0.79 percentage points (95% paired park bootstrap interval −2.38 to 0.00). Search improved by 0.95 points (−1.59 to +3.81). The review used vocabulary from all parks. These are retrospective comparisons on a selected subset. Neither method shows a reliable gain from retraining.

### All 120 reviewed questions

| Method | Hits in five suggestions | Hit rate | Mean fraction of recorded answers recovered |
|---|---:|---:|---:|
| Popularity | 24 | 20.0% | 15.69% |
| Exact lookup then popularity | 24 | 20.0% | 15.69% |
| Similar-material search | 42 | 35.0% | 30.31% |
| MiniLM with ridge regression | 45 | 37.5% | 32.25% |

For 73 of the 120 questions at least one answer existed in the training vocabulary. The fitted ranker led similarity search by 3.25 percentage points when parks received equal weight, with a 95% interval from −0.99 to +7.43. The other 47 questions are still impossible for a closed list of training labels. This total differs from 42 above because the questions were rebuilt.

**Pilot check.** A query for clean hardwood offcuts still leads with a paper mill. The local query now explicitly warns that the archive has no exact training example for this input. When a matching material exists, the output also lists historical source rows and activities so a user can distinguish recorded cases from model suggestions.

## Experiment 006 · Independent validation

Freeze the 005 vocabulary and scores before importing more examples. Prioritise new, attributable material flows from European and Japanese business cases or public schemes. For each, record the source, original wording, translation, participants, material condition, direction, date and process. Keep schemes with no documented transfer in the evidence index. Separate direct reuse and conversion.

Check overlap by site, operator, project, publication, translation and year. Hold back an independent group before using any new rows for training. Quarantine unresolved overlaps, record out-of-vocabulary answers and keep a parallel count of unscorable cases. Compare search and ridge on the same questions and report top-five hits, recall and coverage. The 709 reserved literature questions remain untouched. A local cutting list is still required to validate the London pilot.

## Reproduce locally

Use [the 004 Python environment, checkpoint and input instructions](../004_evidence/REPRODUCE.md). No government inventory is required for 005. The first two commands restore the local candidate file and context index if absent. Use the same filenames for the source locators. Run from the repository root.

```sh
python3.14 -m scripts.prepare004
python3.14 -m scripts.evidence004 build --disclosures experiments/004_evidence/disclosures.json
python3.14 -m unittest discover -s tests
python3.14 -m scripts.evidence005
python3.14 -m scripts.recipient005
python3.14 -m scripts.recipient005 --material 'clean hardwood offcuts'
git diff -- experiments/005_quality
```

Run `python3.14 -m scripts.quality005` for the label audit alone. Training reruns the audit and checks encoder fingerprints, the ridge penalty, park membership and the 004 fold summaries. All predictions, source rows, matched outcomes, evidence detail and the all-park demonstration checkpoint stay in ignored `data/005/`. The aggregate JSON files record input or rule fingerprints. Review changes to the inputs or definitions before refreshing them.
