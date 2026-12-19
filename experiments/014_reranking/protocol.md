# 014 · Can a second network choose five uses from ten?

19 December 2026. The 612-example ranker put a recorded use in the first ten on 124/180 historical questions, including 28 outside its top five. On the grouped evaluation the corresponding counts are 318/612 and 69. Test one reranker without changing the ten candidates. Report how many longstanding hits it drops as well as how many it recovers.

## Fixed design

Use the original 612-model procedure in 013 for retrieval. Take ten distinct uses in its ensemble order. Retain the six original signals and add two scores from the same training bank, a ridge prediction and the strongest character TF-IDF cosine between the query and materials linked to each use. Character features use padded word fragments of lengths 3 to 5. All fitted vocabularies and statistics exclude the query fold.

Learn a shared correction to minus the logarithm of first-stage rank. Use eight standardised features, a 12-unit tanh layer and a scalar output initialised to zero. Train 50 full-batch AdamW steps at 0.01 with 0.01 weight decay over the original five seeds. Average logits and preserve the original order on ties. Use cross-entropy over the ten uses, sharing target mass across recorded uses present. Only lists containing a recorded use can train the second stage. Every question counts at evaluation. Other uses may be valid even when absent from the source record.

## Separation and decisions

Reuse 013's five connected-group folds. For the historical test, build second-stage training lists from the five held-out folds and retrieve the historical lists with all 612 records. For each outer fold in the grouped test, construct second-stage training lists by excluding both the evaluation fold and the fold whose lists are being built. Reuse each pair of excluded folds in both directions. No outer-fold information enters training. Only frozen MiniLM embeddings can be shared. Validate retrieval against 013's saved ranks, top fives and seeds. Use the saved 509 and 612 baselines.

Compare first choice, top five, reciprocal rank through five, paired wins and losses and connected-group bootstrap intervals on both tests. Report original and added examples separately, historical families, changes on the 15 previously lost hits, and seed variation. Keep 107 development top-five hits, 47 first hits and more than 249 grouped top-five hits as screening criteria for further consideration. No parameter sweep. Both evaluations have informed development. Do not inspect or score the 28 reserved examples or change the default.
