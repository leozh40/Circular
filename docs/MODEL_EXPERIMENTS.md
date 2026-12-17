# Model experiments

**Experiment 006 complete.** [The European-to-Japanese transfer test](../experiments/006_transfer/README.md) compares 005 with two larger training sets. Similarity search improved from five to nine hits in 16 questions. New activity coverage accounted for every extra search hit. The 005 checkpoint remains unchanged.

**Experiment 005 complete.** [The activity review](../experiments/005_quality/README.md) recovered seven missing labels and identified 22 original questions where vocabulary was the obstacle. After harmonising the scoring of 112 comparable questions, ridge went from 45 to 44 hits. Keep similarity search as the reference method for external evaluation.

**Experiment 004 complete.** [Independent tests for supply, recipients and published outputs](../experiments/004_evidence/README.md) also compare a trained ranker with nearest-material search. Keep search as the reference method. Separate activity labels from names, measure vocabulary coverage and check performance on independent business cases before adding model complexity.

**Experiment 003 complete.** [The new comparison](../experiments/003_semantic/README.md) isolates parsed papers and lexical groups, reruns the MLP and compares a transformer trained from scratch with frozen Apple and MiniLM sentence embeddings and simpler controls. The 709 reserved inputs remain unscored.

**Experiment 002 complete.** The [results](../experiments/002_neural/README.md) compare a linear model and a small neural network using TF-IDF and a softmax output. Start with [the worked example](FIRST_NETWORK.md) to understand the learning objective. Both models underperformed the frequency baseline. The final test bucket is still reserved.

## Proposed semantic model

**Next representation experiment** — Use the reviewed, attributable subset of W2RKG to rank documented output labels given an unseen waste name. Treat it as a literature retrieval task. Use the Zhao activity data if permissions and label definitions allow a separate model for whether an industrial activity produces or requires a material. Until then, construct a small permissioned site dataset for the pilot.

The [baseline log](../experiments/001_baseline/README.md) records 181 hits in 700 development queries for five common outputs and 87 for character-level neighbours. The stronger method ignores the input entirely. A model should improve on this frequency bias across both common and rare materials.

## Proposed pairwise learning objective

Start with frequency, character neighbours, word and character TF-IDF, then a linear classifier and a frozen sentence encoder with cosine similarity. Use the same candidate pool and splits. Compare these with a small PyTorch neural network over frozen input and output embeddings. For embeddings u and v, concatenate u, v, their absolute difference and their elementwise product. A hidden layer of 64 units with ReLU and a scalar output produces a ranking score. The difference highlights similarity while ordered inputs let the network distinguish source from product.

Train on ranked pairs with loss log(1 + exp(s_other − s_recorded)). The model pays a larger penalty when another candidate outranks a recorded output. Sample unlabelled alternatives while excluding all known positives for that training input. They can include valid uses, so repeat with different sampling schemes and a reviewed subset. A ranking score is not an acceptance probability. Never include a source sentence or process field that already names the answer.

Use five fixed random seeds, record the encoder revision and trainable parameter count, tune only on development queries and log learning curves. Group aliases before splitting. Isolate test paper IDs from both development and training, and report discarded rows. Score recall at five, hit rate at five, reciprocal rank, coverage and time per query. Compare paired differences with 95% bootstrap intervals resampling independent families. Keep the smaller model if the lift is unclear. Confirm on separate cases after checking overlap.

**Site model** — Treat produces, uses and accepts-this-lot as distinct relationships. For verified activity labels use separate output heads and masked binary cross-entropy so unknowns contribute no loss. Hold out whole organisations and later periods. Evaluate precision among the first five calls, confirmed leads per hour and refusals by reason. Record a random sample outside the shortlist to expose selection bias. Only calibrate probabilities on representative confirmed outcomes, using reliability plots and Brier score.
