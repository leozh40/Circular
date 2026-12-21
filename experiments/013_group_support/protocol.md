# 013 · Does support from different projects improve ranking?

18 December 2026. In the 612-example training bank, 336 examples share at least one connected group and use with another row. Counting each group and use once gives 410 pairs from 653 links. A group can include multiple linked projects. Experiment 010 changed how much each project contributes to training loss. Here we change the evidence seen by the network for each candidate.

## Single intervention

Keep all training descriptions and their labels. For each candidate activity and material query, take the maximum cosine similarity in each supporting connected group. Average the best three of those group scores, or all if fewer. Count supporting groups for the log count feature. Keep the best cosine, maximum token overlap, exact match, activity embedding cosine and training loss unchanged. As before exclude the entire query group for training features. Use the original six-input ranker with the same seeds, optimiser and schedule. No ridge feature, sweep or manual per-material rule.

## Comparisons fixed before the run

Compare the original model with 509 examples, the original with 612, and group support with 612. Reproduce all saved 009D neural top fives including individual seeds for both controls on the 180 development queries. Keep 137 activities for that comparison. Report first and top-five hits, reciprocal rank through five, family results, and wins, losses and paired group bootstrap intervals for the change in top-five rate.

Also evaluate transfer across the 612 examples by holding out whole connected groups in five folds. Sort group IDs by SHA-256 of their UTF-8 bytes and assign positions modulo five. Each model sees only its own remaining examples, including when deriving the candidate vocabulary and fitting scales. Use the same held-out questions for all three models. The 509 model never trains on any of the last 103 examples. Report results on the original 509 and the added 103 separately as well as together. Report the ceiling imposed by missing labels. Include uncovered cases as misses. The data guided the design and the folds share training examples, so this is a diagnostic, not a fresh test. Bootstrap intervals condition on the fitted predictions.

Primary measure is development top-five hits. For further consideration require at least 107 top-five and 47 first hits on the 180 plus an improvement over the 612 control on grouped top-five hits. No change to defaults. Do not use the separate 28-case reserve. Record close misses at positions 6–10 versus deeper misses and absent labels for the 612 control and alternative to guide the next decision.
