# 010 · Why did the larger training set lose matches?

This development diagnostic follows the known 009D result of 107 → 96 top-five hits. Keep the same 180 historical questions and all 137 activities. Do not read, score or tune on the new reserve. Leave model defaults and other experiments unchanged.

Separate the examples searched at prediction time from the learned ranking function. Cross both example banks (509 and 612) with both rankers (including their own feature scaling). Check the original pairings against every saved neural and linear shortlist and seed before interpreting the crossed pairings. Trace each of the 15 previously lost matches and four gains through both paths. Effects can interact. A changed example bank also changes counts and the mix of similar texts, so this comparison cannot identify individual bad records.

Make one planned intervention. With all 612 examples, give every project equal total weight in the optimisation loss, divided evenly among its eligible training questions. Preserve linked-group exclusions, scaling, features, seeds, training steps, encoder and candidates. Compare against both originals on first choice, top five and reciprocal rank through five. Report paired changes, intervals resampled by evaluation group, study and family breakdowns, seed sensitivity and losses. No parameter sweep.

A useful result should at least recover the stronger 509 model's shortlist and first-choice counts without hiding serious family losses. Treat this as a screen for further work. These reused questions cannot establish generalisation. If the change fails, move on from training weights and address the larger observed source of error. No deployment decision from this study.
