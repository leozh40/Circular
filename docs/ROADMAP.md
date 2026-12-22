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
| [009](../experiments/009_expansion/README.md) | Add 57 examples to reach 289 and replay the historical questions | Complete |
| [009B](../experiments/009b_expansion/README.md) | Reach 398 examples and 102/180 neural top-five hits | Complete |
| [009C](../experiments/009c_expansion/README.md) | Reach 509 examples and 107/180 neural top-five hits | Complete |
| [009D](../experiments/009d_expansion/README.md) | Reach 612 examples, set aside another 28 questions and investigate the drop to 96/180 | Complete |
| [010](../experiments/010_architecture/README.md) | Separate the effects of adding examples and retraining. Equal project weights scored 94/180. | Complete |
| [011](../experiments/011_material_fit/README.md) | Check nominal dimensions and unknown properties on 19 workshop listings | Separate desk study |
| [012](../experiments/012_ridge_ranking/README.md) | Add a ridge score to the neural ranker, reaching 98/180 | Complete |
| [013](../experiments/013_group_support/README.md) | Test on held-out groups. The expanded model got 249/612, compared with 241/612 when counting each group once per use. | Complete |
| [014](../experiments/014_reranking/README.md) | Rerank ten uses with a second network. It recovered eight historical hits but displaced nine. | Complete |
| [015](../experiments/015_encoder/README.md) | Compare frozen MiniLM and MPNet on both banks. Both reached 249/612 with the expanded bank. | Complete |
| [016A](../experiments/016a_materials/README.md) | Define eight supplier attributes with literal supporting spans | Complete |
| [016B](../experiments/016b_enrichment/README.md) | Apply the rules to the 612 training questions and recover omitted source attributes | Complete |
| [016C](../experiments/016c_collection/README.md) | Re-screen 009A and automate source triage | Replayed |
| [017A](../experiments/017a_growth/README.md) | Grow towards 1,000 questions | 78 additions, 690 total |
| [017B](../experiments/017b_growth/README.md) | Grow towards 2,000 with more independent projects | 43 additions, 733 total |
| [018A](../experiments/018a_baseline/README.md) | Compare 612 and 733 examples on identical held-out groups and audit property coverage | Complete |
| [018B](../experiments/018b_properties/README.md) | Test material family and lifecycle stage, then the added value of physical form and composition | Complete |
| 018C | Audit near misses by material family and independent support, then check sensitivity to missing fields | Deferred |
| [019](../experiments/019_predictor/README.md) | Run local predictions without refitting and show evidence for multiple possible uses | Working local preview |
| [020](../experiments/020_intake/README.md) | Compare seven methods and screen public cases for underrepresented activities | Complete |
| 020B | Screen a dated lot against a recurring recipient requirement and record the decision | Proposed |

## How the studies connect

The [009A preview](https://github.com/leozh40/Circular/pull/16) supplied the 83 source observations re-screened in 016C. Its 58 provisional examples must never be added separately. The 44 screened questions from that archive are already part of the 78 additions in 017A.

The 180 historical questions measure progress on a familiar development set. The grouped evaluation in 013–015 and 018 holds out connected projects across five folds. A group can include several linked projects. The 28 questions reserved in 009D, 18 in 017A, 10 in 017B and 10 in 020 remain unscored. Neither development score establishes expected performance with new customers.

## Next decision

Keep 006 as the reference. The 018B neural adjustment tied the simpler approach and missed its target. Use the cached 018A text model to explore possible activities. Continue collecting independent public cases for sparse activities. Defer the 105-case audit and compare accumulated additions in one matched evaluation before updating the app. Keep all 66 reserved questions sealed.

For the next decision, obtain a recurring requirement and two dated supply examples. Use the [011 checker](../experiments/011_material_fit/README.md) where applicable. Record accepted, rejected and unresolved options separately, with evidence and time spent. Prioritise missing specifications or missing suppliers when they limit the shortlist. Reopen training if independently confirmed, feasible options repeatedly rank poorly despite adequate input information.

## Local pilot

| Period | Work | Decision point |
|---|---|---|
| Days 1–7 | Seek five recipient and five supplier conversations. Record replies separately from invitations. Request research data. | Get one recurring requirement, or investigate why recipients do not need the material. |
| Days 8–14 | Obtain two dated supply examples. Screen a past batch against a real cut list. Review classification and cost assumptions. | Continue if one plausible overlap survives. If five actual recipient interviews yield no recurring need, test fabric roll ends. |
| Days 15–35 | Audit cases and 100 graph rows. Run rules and frequency, TF-IDF and embedding baselines. Generate three private candidate records. | Review errors with a practitioner and check usable labels and rights before training. |
| Days 36–60 | Compare a small neural ranker on frozen splits if data permit. Time a human shortlist and Circular’s shortlist on matched requests. | Retain ML only if improvement survives grouped evaluation and the output is useful. |
| Days 61–90 | Get independent confirmation of quantity, timing, cost and permissions. Document one feasible match. | Seek a completed repeat only after the lawful route is clear. Test whether the coordinator would pay from actual savings. |

All targets are proposed decision rules. A few conversations test the workflow and cannot establish general market demand. Include effort spent sourcing and checking data when timing Circular.
