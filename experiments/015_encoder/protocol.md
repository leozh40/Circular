# 015 · Does a different text encoder improve retrieval?

19 December 2026. A second network could only reorder the first ten uses in 014. Of 363 grouped misses for the expanded model, 226 had an available answer below tenth. Test whether a different representation of material and activity descriptions brings more recorded uses into reach.

## Test fixed before scoring

Cross the two original training banks (509 and 612) with frozen all-MiniLM-L6-v2 and all-mpnet-base-v2. Use the original single-stage neural ranker, identical training settings and five seeds. Refit the ranker for each encoder and training bank. Keep the 013 connected group splits, the same activity vocabulary within each paired comparison and identical input strings. Only frozen text vectors can be shared across folds. Exclude the whole test group from training and retain unavailable answers as misses. Check MiniLM against 013's saved ensemble, individual seed top fives and recorded ranks on all 180 historical questions and all 612 grouped predictions for both training banks.

Primary comparison is MPNet versus MiniLM using the expanded bank. Report first-choice hits, top-five hits, top-ten coverage, reciprocal rank through five, paired changes with 95% connected-group bootstrap intervals and individual seed results. Show earlier and added examples separately, historical material families, and how many misses below tenth move into the ten. The 509 comparison measures whether the change also helps with fewer examples. Do not select settings by performance. For further consideration require expanded MPNet to beat 249 grouped top-five hits and at least match 107 historical top-five and 47 historical first hits. Neither evaluation is an independent final test. Do not access the 28 reserved examples or modify the default.

## Cost comparison

Use local float32 CPU inference with two PyTorch threads, batches of 32, maximum 256 tokens, attention-masked mean pooling and unit length. Encode the same sorted set of distinct materials and training activity names with each model. After one warm-up batch, record three full passes and their median time, excluding loading, downloading and ranker training. Report actual checkpoint weight bytes, parameter count and vector storage. Time is specific to this machine and workload. Use only checked safetensors checkpoints with remote model code disabled.
