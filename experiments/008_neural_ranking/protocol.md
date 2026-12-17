# 008 · Frozen evaluation plan

Question: Can a small neural network combine evidence across recipient activities more effectively than maximum similarity on new projects?

## Evaluation

Use all 20 manually selected source-linked cases in cases.json. Take five examples apiece in food, wood and fibre, minerals and metals, and polymers including rubber. The material name is the only query input. Each project has one specified documented recipient activity for this test. The alternatives are handwritten sensitivity checks on the same projects. Preserve the text as written. These cases were selected with knowledge of the vocabulary and earlier findings, before predictions. They are a deliberately varied convenience sample, not a prevalence estimate. Check projects, documents and named participants against the earlier evidence and each other. Include unknown activities as misses. No tuning or promotion on this test.

Primary comparison: change in Hit@5 for the five-seed neural ensemble versus maximum cosine over the same unaugmented 208 training questions from 007D. Count wins, losses, first-place hits and reciprocal rank through five. Use the 007D paired bootstrap with one block per new project (10,000 draws, seed 7). Give counts by material family and within the subset covered by the common 110 labels, including how many of those questions were covered by the 006D vocabulary. Compare with the same-feature linear ensemble, exact lookup with frequency fallback, global frequency, ridge, and the two frozen 007 graph methods. Report seed results separately, paired changes on the probes and a separate replay of the earlier 26 questions. Do not pool any cohorts. Restore 007D aggregate baseline scores as a check.

## Fit

Use the pinned MiniLM encoder for material text and candidate activity names. The encoder stays frozen. For each query and candidate compute six features over training examples carrying that activity. Use maximum cosine, mean of up to three highest cosines, maximum word-set Jaccard overlap, exact name match, log(1 + support count), and query-to-activity cosine. Split words on non-alphanumeric characters. No project, source, family, recipient identity, probe or test answer enters training.

For training features, leave out each query's whole historical project or 007C connected component, combining the two Pallet Cycle projects. Mask activities absent in the remaining rows. Skip training losses with no reachable answer and record their count. Keep every question in the final retrieval bank at inference. Standardise each feature on available candidate pairs for trainable questions only, with population standard deviation floored at 1e-6.

Train a shared 6 → 12 → 1 tanh network and a shared affine control. Use full-batch AdamW for 100 steps at learning rate 0.02 and weight decay 0.01 with PyTorch defaults otherwise. Use mean listwise cross entropy with equal mass on available documented labels per question. This uses unobserved activities as competitors, which can include valid undocumented uses. Average raw scores across initialisation seeds 7, 17, 27, 37, 47. Resolve learned-score ties alphabetically. Reuse the unchanged baseline tie rules. No hyperparameter search, fine-tuning or extra wordings in training. Keep individual outputs and learned weights local.
