# Circular • Experiment 003

## Does a model that knows the meaning of words find better uses for waste?

**Keep frequency as the benchmark.** The five most common outputs found at least one recorded use for 74 of 430 unfamiliar input names. Ridge regression found 48 with Apple sentence embeddings and 47 with the official MiniLM checkpoint. Each found 25 hits that frequency missed. Apple missed 51 that frequency got right, and MiniLM missed 52.

**One example makes the distinction clear.** For *fish bone*, both models using Apple sentence embeddings ranked **collagen** first. The graph records five outputs including collagen. The frequency list contained biochar, value-added products, biofuels, biogas and electricity. Neither of the two spelling-based retrieval methods found any of the five answers. This example was selected after evaluation to illustrate the difference.

## What we measured

Every method uses the same 974 training names and the same 1,869 possible output labels. A hit means one of the first five suggestions exactly matched a recorded label. Recall measures the fraction of recorded answers recovered for each input and then averages over inputs. Mean reciprocal rank (MRR) rewards correct suggestions near the top of the full list. Higher is better on all three measures.

| Method | Hits out of 430 | Hit@5 | Mean recall@5 | MRR |
|---|---:|---:|---:|---:|
| Five most frequent outputs | 74 | 17.21% | 4.67% | 0.1128 |
| Character TF-IDF and neural network (MLP) | 51 | 11.86% | 2.80% | 0.0825 |
| Apple sentence embeddings and ridge regression | 48 | 11.16% | 2.21% | 0.0709 |
| MiniLM sentence embeddings and ridge regression | 47 | 10.93% | 2.55% | 0.0883 |
| MiniLM sentence embeddings and nearest neighbours | 37 | 8.60% | 1.89% | 0.0736 |
| Character TF-IDF and ridge regression | 36 | 8.37% | 2.29% | 0.0577 |
| Character TF-IDF and nearest neighbours | 31 | 7.21% | 1.68% | 0.0637 |
| Character transformer trained from scratch | 22 | 5.12% | 1.31% | 0.0404 |
| Apple sentence embeddings and nearest neighbours | 20 | 4.65% | 0.69% | 0.0440 |

MLP and transformer rows are means over seeds 17, 23, 41, 53 and 67. The MLP produced 51, 42, 54, 62 and 46 hits. The transformer produced 20, 18, 24, 29 and 19. All other rows are single deterministic comparisons. A total of 74 queries had no available correct answer. They counted as misses for everyone.

**What changed with semantic features?** Holding ridge regression fixed, replacing character features with Apple sentence embeddings increased hit rate by 2.79 percentage points. A paired bootstrap over 426 name groups gave a 95% interval from −0.47 to +6.05 points. The data remain compatible with no improvement. Recall decreased slightly. Compared with frequency, the same semantic model trailed by 6.05 points, with an interval from −10.02 to −2.10 points. The intervals use 10,000 resamples and describe uncertainty for these development groups. They do not cover choices of dataset, grouping rules or model architecture.

With MiniLM, ridge regression gained 2.56 percentage points over character ridge, with 24 wins and 13 losses. The paired 95% interval ranged from −0.23 to +5.34 points. Against frequency, MiniLM ridge trailed by 6.28 points, with a 95% interval from −10.31 to −2.33 points. MiniLM nearest neighbours had 17 wins and 11 losses against character nearest neighbours and 22 wins and 59 losses against frequency. A win means only MiniLM hit on the query. A loss means only the comparison method hit.

## Why the benchmark changed

The earlier development and reserved partitions shared 598 distinct parsed paper identifiers. Training and development also shared seven groups of closely related input names. A particularly revealing pair was *titanium dioxide production waste* and *titanium dioxide production residues*. Both were linked to scandium.

We preserved the original reserved partition, removed development relationships citing its papers and excluded name groups that crossed the boundary. We also removed training names in the original reserved and development groups. The rules consider punctuation, selected plural endings and certain final waste/residue variants. They can miss synonyms or combine distinct materials.

| Split | Experiment 002 | Experiment 003 |
|---|---:|---:|
| Training names | 991 | 974 |
| Training relationships | 5,498 | 5,254 |
| Development names | 700 | 430 |
| Development relationships | 6,301 | 2,387 |
| Reserved names, unscored | 709 | 709 |

No parsed paper ID or defined name group now crosses the three partitions. The source graph was still assembled before splitting. Its original extraction and merging may introduce dependencies. Removing shared evidence also removes valid labels. The lower frequency score relative to Experiment 002 describes a different task, so the percentages across experiments are not directly comparable.

## How the models work

**Character TF-IDF** maps a name to a vector of 4,634 short spelling fragments. **Apple NaturalLanguage** turned the same name into a fixed 512-number representation. The encoder ran twice offline on macOS 27.2.1 using English sentence embedding revision 1, with identical arrays. Apple’s exact weights and training corpus are opaque. The reported file hash identifies the Swift wrapper.

**Nearest neighbours** select up to ten training names with positive cosine similarity. Each contributes its similarity divided among its recorded labels. **Ridge regression** instead fits a regularised linear map from features to the target distribution. Each input distributes one unit of target weight equally across recorded labels. The penalty is fixed at 1 and the intercept is unpenalised. This comparison isolates the effect of changing features within each scoring method.

**The new transformer** starts with one vector per character and adds a vector for each position. Four attention heads let each character draw information from other characters. For each head the attention weights are softmax(QKᵀ/√12), using 12 coordinates per head. Padding is masked out. The model averages the resulting 48-dimensional states over real characters, then produces 1,869 output scores. The model has 115,533 trainable parameters. Two development names exceeded 64 characters, and four contained unseen characters.

Both neural models received 25 epochs with AdamW and the same uniform-target cross-entropy. They differ in architecture, representation, capacity and learning rate. Their scores cannot by themselves identify which factor caused the gap. With just 974 training names, a transformer starting from individual characters faces a difficult learning problem.

**MiniLM** used the official frozen all-MiniLM-L6-v2 checkpoint. The loader checked the weights digest, averaged token representations with padding masked out and normalised each 384-dimensional vector. See the [reproduction commands](../../README.md#frozen-minilm-features) and [recorded metrics](minilm.json).

## What a correct label means

Two AI reviewers independently screened 100 training pairs. The sample deliberately includes 50 pairs whose output occurs for one training name and 50 whose output occurs for multiple names. The underlying strata contain 833 and 4,421 pairs respectively. This oversamples rare outputs. The sample is a diagnostic check, not an estimate of the error rate across the entire graph.

| Screening category | Terra | Sol |
|---|---:|---:|
| Identifiable product, material or carrier | 63 | 70 |
| Broad class or vague endpoint | 21 | 13 |
| Process, property or other non-resource | 13 | 13 |
| Unclear | 3 | 4 |

The reviewers agreed on 88 labels, including the same 13 non-resources. Ten of the latter came from the rare-output sample and three from the repeated-output sample. Examples include *specific capacitance*, *soil fertility* and *biofuel production*. The reviews used short excerpts and names. No subject-matter expert or original paper has confirmed these judgements. We retained every eligible label when scoring so that the audit could not quietly improve the results.

## What to do next

**Change the target before increasing model size.** Define a useful answer as a named resource, the transformation it requires and a traceable source. Keep properties and outcomes in separate fields. Ask a domain reviewer to adjudicate uncertain cases and validate a fresh, blinded development sample against the underlying papers.

In the next comparison, keep the semantic model and frequency baseline fixed. Let them propose a shared set of candidates and evaluate a small reranker using only information available at query time. Log which additional correct answers survive the five-suggestion limit. Keep the 709 reserved names untouched until the evaluation rules are fixed.

For the London pilot, record one actual cutting requirement separately. None of these metrics measures whether a business will accept a batch, what transport costs or whether an exchange is viable.

## Sources

- [Zhao and colleagues, W2RKG research paper](https://doi.org/10.1038/s41467-025-66599-7) and [the graph used in this experiment](https://github.com/nancycyzl/W2RKG_application/tree/main/data_utils).
- [Apple NaturalLanguage sentence embeddings](https://developer.apple.com/documentation/naturallanguage/nlembedding/sentenceembedding(for:)) and [the official MiniLM checkpoint](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41).
- Raw measurements and code are in the accompanying project under experiments/003_semantic and scripts.
