# 018B · Can material attributes improve the shortlist?

22 December 2026. Preserve the 733 examples, five connected-group folds, 180 historical questions, encoder and first-stage fits from 018A. Keep the 56 reserved questions out of this study. Verify the input fingerprints and replay the recorded first-stage rankings, including individual seed top fives and best recorded positions. No changes to the default.

## Comparisons

Apply a shared score adjustment to every supported candidate before cutting the list. Use only material inputs, with the frozen 016 rules for extracting text attributes. Treat the extra reviewed material annotations in the 017B feature export as a separate exploratory comparison. Historical questions have only their original descriptions. Never use historical family labels, record identity, source or recipient as predictive features.

For each query and candidate use, take the three nearest supporting training descriptions by MiniLM cosine, at most one per connected group. Use fewer if needed. For each field measure the fraction of these descriptions that can be compared with the query and the mean agreement among those comparable. Use exact set equality for family, lifecycle stage and form, and Jaccard overlap for composition. Both scores are zero for an unknown comparison. Leave the text score unchanged if no included fields can be compared.

1. Reproduce the text-only baseline.
2. Fit a shared linear adjustment first with family and stage, then add form and composition.
3. Primary candidate: use the same four text-derived fields with a shared eight-unit tanh network instead of the linear adjustment.
4. Fit the same network with field availability alone. Separately permute whole training profiles with a fixed seed inside each training bank, leaving queries unchanged. These controls check sensitivity to missing information and the pairing of properties with materials.
5. Repeat the four-field network with the reviewed 017B feature export for training and grouped queries. Count rows with genuinely different inputs to these four fields. They can still be paraphrases.

## Separation and decision

For each outer fold, build practice scores with both that fold and the practice query's fold excluded. For historical scoring, train the adjustment on the five ordinary held-out folds. Refit all text models with the same five seeds and average their logits. Freeze these scores, start adjustment outputs at zero and use mean cross-entropy over reachable recorded uses with equal question weight. Use full-batch AdamW (learning rate 0.01, weight decay 0.01) for 50 steps, with the same five seeds and averaged corrections. No parameter sweep. Report all questions including unavailable answers.

Primary metric is grouped top-five hits. To warrant a follow-up validation require at least 338/733 (+5 percentage points), at least 123 first hits, and a positive lower bound for a paired 95% connected-group bootstrap interval against text alone. Show gains, losses, top-ten hits, historical results and seed variation. These are development results. The extraction rules were informed by the original descriptions. If this test fails, avoid further adjustment tuning without new evidence.
