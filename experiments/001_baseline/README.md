# Circular material prediction baseline

**Experiment 001 · 16 December 2026**

Can the name of a previously unseen waste material help recover products reported for it in the research literature? The first test uses the [W2RKG graph](https://github.com/nancycyzl/W2RKG_application/blob/main/data_utils/fused_triples_aggregated.json) from [Zhao and colleagues](https://doi.org/10.1038/s41467-025-66599-7). A successful prediction here means a match to a recorded label. It says nothing about who in London would take a delivery.

# Results

| Method | Inputs with a hit in five suggestions | Hit rate | Mean recall at five |
|---|---:|---:|---:|
| Same five common outputs for every query | 181 of 700 | 25.9% | 5.37% |
| Ten closest input names by character overlap | 87 of 700 | 12.4% | 2.27% |

**Keep the frequency baseline.** The simple text method did worse. A likely explanation is that similar names can imply very different processing options. Another is that the extraction pipeline favours generic output labels. Review a sample of wins and misses before choosing between these explanations. The comparison does not test transformer embeddings.

A hit means at least one of five suggestions appeared in the recorded set. Recall divides the number found by the number recorded for that input, then averages across inputs. At least one recorded output was in the training vocabulary for 606 of 700 development inputs. The other 94 count as misses for both closed-vocabulary methods.

# Data and split

The 9,968,428-byte JSON matched Git blob `172d63733be9d204c7bddea47d5a9d7086e22418`. It contains 33,679 rows, 3,518 distinct waste strings and 4,471 distinct output strings. There are 686 blank references and seven blank process strings. The counts reproduce the authors’ headline graph size. Source fields are waste, transforming_process, transformed_resource and reference.

Six rows use the exact input label “wood scraps”. These include biocomposite materials and electricity. Other terms such as “wood waste” also occur. None of these labels specifies a buyer’s dimensions. One forest by-products row records thermal stability as an output. Product, property and performance need separate review labels.

After removing rows without a parseable reference, 32,993 remained. Lowercase and collapse spaces, then hash each input name into one of five buckets. Keep bucket 0 for later, use bucket 1 for development and train on the remainder after removing every row sharing any parsed paper ID with either held-out bucket. Strip chunk suffixes and normalise case. Retained training data cover 5,498 rows and 991 inputs. Development covers 6,301 rows and 700 inputs.

Training shrinks sharply because papers link many materials. Exact name separation still allows synonyms, and the source graph was assembled and merged before splitting. The reserved bucket can share papers with development. Before a final result, isolate test papers from both tuning and training, group synonyms into material families and repeat on independent case records. The current result is exploratory.

Run the [audit script](../../scripts/audit.mjs) from the project root as described in the [project README](../../README.md).
