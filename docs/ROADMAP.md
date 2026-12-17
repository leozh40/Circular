# Roadmap

## Experiment sequence

| Stage | Purpose | Status |
|---|---|---|
| [006](../experiments/006_transfer/README.md) | Test European examples against Japanese cases | Complete |
| [006B](../experiments/006b_sources/README.md) | Discover and audit worldwide sources | Complete |
| [006C](../experiments/006c_pipeline/README.md) | Automate extraction, translation and cleaning | Complete for three initial sources |
| [006D](../experiments/006d_retrain/README.md) | Import eligible examples, retrain and compare against 006 | Complete |
| [007](../experiments/007_compatibility/README.md) | Build the evidence graph and test material compatibility | Complete |
| [007B](../experiments/007b_collection/README.md) | Collect and screen international reuse evidence | Complete |
| [007C](../experiments/007c_preparation/README.md) | Review source overlap, standardise labels and reserve projects before augmenting descriptions | Complete |
| [007D](../experiments/007d_retraining/README.md) | Retrain and measure gains, losses and stability under rewording | Complete |
| [008](../experiments/008_neural_ranking/README.md) | Compare neural ranking with simpler methods across four material families | Complete |
| [008B](../experiments/008b_material_names/README.md) | Test material name normalisation on paired published descriptions | Complete |
| [008C](../experiments/008c_material_properties/README.md) | Test whether known material form and condition improve wood and fibre ranking | Complete |
| [008D](../experiments/008d_wood_training/README.md) | Add wood training examples and compare on fresh projects from separate organisations | Complete |
| [008E](../experiments/008e_mixed_materials/README.md) | Check performance on a wider mix of materials and test whether limiting the new examples to wood queries prevents losses elsewhere | Complete |
| 008F | Compare text-only matching with material categories recorded independently of the eventual use, including mixed and unknown materials | Proposed |

Competitor research informs the evaluation criteria. Keep the sequence above while testing demand in parallel.

## Local pilot

| Period | Work | Decision point |
|---|---|---|
| Days 1–7 | Seek five recipient and five supplier conversations. Record replies separately from invitations. Request research data. | Get one recurring requirement, or investigate why recipients do not need the material. |
| Days 8–14 | Obtain two dated supply examples. Screen a past batch against a real cut list. Review classification and cost assumptions. | Continue if one plausible overlap survives. If five actual recipient interviews yield no recurring need, test fabric roll ends. |
| Days 15–35 | Audit cases and 100 graph rows. Run rules and frequency, TF-IDF and embedding baselines. Generate three private candidate records. | Review errors with a practitioner and check usable labels and rights before training. |
| Days 36–60 | Compare a small neural ranker on frozen splits if data permit. Time a human shortlist and Circular’s shortlist on matched requests. | Retain ML only if improvement survives grouped evaluation and the output is useful. |
| Days 61–90 | Get independent confirmation of quantity, timing, cost and permissions. Document one feasible match. | Seek a completed repeat only after the lawful route is clear. Test whether the coordinator would pay from actual savings. |

All targets are proposed decision rules. A few conversations test the workflow and cannot establish general market demand. Include effort spent sourcing and checking data when timing Circular.
