# 009A · A first batch of additional recipient examples

**232 existing training questions and 58 provisional additions. Zero newly admitted so far.** The first pass screened 83 manually annotated links from 54 documents. It found 60 candidate links across 43 projects, 51 distinct input descriptions and 25 activities. Two inputs have two uses each, so those 60 links make 58 questions. The maximum after this batch is 290. No model was fitted and there is no new accuracy estimate.

[Source annotations](evidence.tsv) · [Coverage for every activity](preview.json) · [Importer](../../scripts/expand009a.py)

## What was counted

One question asks which activity used one material in a particular project. For example, the [Ekofungi account](https://circulareconomy.europa.eu/platform/en/good-practices/ekofungi-waste-taste) describes spent mushroom compost used on crops and in cattle farming. We retain both answers under a single question. Project names and normalised material fields are curated grouping keys. Put aliases in the original field and reuse the same canonical project and material. Never add a paraphrase as a new project.

The 008D training bank had 232 questions, 203 distinct material names and 259 activity assignments across 110 activities. Of those activities, 62 had one example. The preview reaches nine of them, including textile reuse, pig farming and packaging reuse. Five proposed activities are new. Compare the 14 composting links with the small groups before fitting. These observations are clustered, especially the US awards. The 37 connected groups should stay together in any future split.

| Source | Reviewed | Outside scope | Uncertain | Prior overlap | Remaining links |
| --- | ---: | ---: | ---: | ---: | ---: |
| [European Circular Economy Stakeholder Platform](https://circulareconomy.europa.eu/platform/en/good-practices) | 54 | 5 | 3 | 5 | 41 |
| [NSW EPA business stories](https://www.epa.nsw.gov.au/Your-environment/Recycling-and-reuse/business-government-recycling/business-program/bin-trim-business-stories) | 10 | 2 | 1 | 0 | 7 |
| [US EPA Food Recovery Challenge](https://www.epa.gov/sustainable-management-food/about-2018-food-recovery-challenge-national-award-winners) | 14 | 0 | 2 | 0 | 12 |
| Manufacturer accounts | 5 | 0 | 1 | 4 | 0 |
| Total | 83 | 7 | 7 | 9 | 60 |

No repeated IDs or duplicate eligible claims occurred. Count exclusions before uncertain cases and then overlaps. For example a081 describes only a shipment and is also linked to a held-out project. Count it once as uncertain. Prior overlaps include different organisations within a corporate family and can be conservative. See a003 for a renamed company and a079 for an 008E participant.

## Scope, access and review

The batch draws on public HTML case histories and a company PDF, guided by [006B](../006b_sources/sources.csv). Selection favoured activities with few examples. European reports cover a variety of materials. NSW distinguishes completed changes from grant plans. US awards can supply multiple food projects per page. Company reports add detail but often cover the same operators. In contrast, the Chile and US transfer collections have tens of thousands of facility pairs, but a shipment alone does not identify an actual reuse. Paper-derived possibilities, unimplemented designs, energy, water and waste prevention stay separate. The existing MAESTRI review remains protected.

The TSV contains short material terms, original factual annotations and source locators. Site text, images and raw downloads are excluded. Treat all four source groups as research leads with commercial rights unverified. No blanket reuse permission for third-party submissions is assumed. Keep restricted cases on rights_hold. Country codes identify the operation or lead organisation where the service spans countries. The linked column includes reported parties and aliases for matching. Some play other roles. No claim is made about current demand or legal suitability. Reviewers should check the original source before commercial use.

Roles reuse, processing and feedstock require an observed use, including documented internal processing. An operating pilot counts only for the demonstrated process. For example a036 describes completed detergent production in Tunisia. The planned installation in France is excluded. Where a route or use is unclear, mark shipment or uncertain. The code groups connected records across all roles by project, party and source, with all URL parameters stripped conservatively. Generic unnamed parties do not join projects. Name changes and new reports can still escape matching. Review linked names and source context by hand.

## How to reproduce

Run from the project root with Node 18+ and Python 3.14. The default preview uses 381 versioned history records. It never writes training data. The 48 mixed-material cases are required, even on a checkout predating 008E. The importer looks in the 008E experiment folder by default. Otherwise obtain that single pinned input from the [008E study](https://github.com/leozh40/Circular/blob/65c9e7af421c2ae3333e104112515d758e396900/experiments/008e_mixed_materials/cases.json) and pass its local path via `--mixed` on both Python commands. The importer checks its SHA-256. No merge of 008E is needed.

```sh
node tests/test_screen009a.cjs
python3.14 -m scripts.expand009a
```

For full review restore the pinned [007C inputs](../007c_preparation/README.md) and [008D prerequisites](../008d_wood_training/README.md), including local evidence, the encoder and the original exchange table.

```sh
python3.14 -m scripts.expand009a --full
python3.14 -m unittest discover -s tests
```

Full mode checks 1,220 historical records, including the local 005 index and 425 MAESTRI rows, plus additional name and source comparisons. It checks the original training histogram and all 180 evaluation questions. The cohort sizes from 006 to 008E are 16, 5, 9, 26, 20, 16, 16, 24 and 48. The 007C questions are protected via their original evidence IDs. The unused sixth 006D candidate is also screened. Missing or changed local prerequisites stop the run. The local export under `data/009a/` includes review decisions, grouped additions, combined training examples and aggregate results. It rebuilds from the frozen bank. It does not change the reference model.

Use `--batch` with a cumulative TSV for future imports, retaining IDs and recording new source evidence separately. The component field must be used for grouped fitting. At 500, 1,000 and 2,000 accepted questions, compare the unchanged rankers and report first and top-five hits on the frozen cohorts by material family. Track any losses alongside gains. Those milestones have not yet been reached.

## Verification status

Only the versioned-history preview and screening logic have been exercised for this batch. The full local archive pass and Python integration tests remain outstanding. Treat preview.json as provisional until the local report exists and has been reviewed.
