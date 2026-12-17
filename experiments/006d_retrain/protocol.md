# 006D evaluation plan

Freeze the cases, exclusions, import and this plan before computing predictions. Use no model selection on evaluation results. These are offline experiments. No model is promoted automatically.

## A · Recipient activity

Recreate the expanded 006 reference from the pinned 005 inputs and 14 European annotations. Confirm its scores against 006. Add all eight factual annotations in additions.json, grouped by project and canonical input. Separate material and fuel uses from the same incident. Frequency, exact lookup, frozen MiniLM similarity and MiniLM with the original ridge penalty all use material text alone. These labels describe industrial activity. They can include intermediate processing and energy recovery.

The primary new diagnostic uses t01 through t05. The ATG case identifies the final activity but leaves the site unnamed. Exclude t06 before scoring because its evidence does not resolve competing routes. Check for source, party and project collisions with prior evidence. Use the 16 locked Japanese cases only as a repeat diagnostic. Prior results are known and cannot serve as an independent discovery. Report top one, top five and truncated reciprocal rank for each set separately, counting unseen activities as misses. These small selected sets do not estimate commercial acceptance.

## B · Reported destinations

Use only the pinned Chilean industrial generator releases. Import positive outbound records with distinct valid facility IDs, material code and origin location. Cross-check the 2025 projection row by row against 006C. Exclude US reports, vocabulary entries and recipient workbooks. No training on translated descriptions, outcome fields or facility names.

Hold out all eligible 2025 origins absent from the eligible 2024 origin set. Use the same test questions twice. First train on 2024 alone for a forward test. Then fit separately on the 2025 reports of returning origins as a same-year comparison. This second fit has contemporaneous information. Do not pool the scores or interpret their difference as a causal effect. The unit is one origin, waste code, municipality and region with a set of distinct reported destinations. A hit means at least one observed destination is retrieved. Identical reports add no votes. Split by origin ID, not by parent company. Destinations may recur.

Compare popularity and ranked counts by code, region with code, and municipality with code. Fill short lists from the next broader method without duplicating destinations. Compare categorical Naive Bayes with empirical destination priors and independent code, region and municipality likelihoods, add-one smoothing including an unknown category and numeric ID tie breaks. Region and municipality are correlated. The primary comparison is top-five hit rate against municipality with code. Report all baselines, first rank, truncated reciprocal rank, coverage, paired wins and losses. The best lookup by observed reciprocal rank is descriptive only. No tuning or negative labels. A reported destination can be storage, disposal, treatment or a broker.
