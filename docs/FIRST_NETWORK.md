# Circular’s first neural network

**Can the spelling of an unfamiliar waste material help predict which outputs researchers have reported for it?** The computer receives one name and ranks a fixed list of possible outputs. It has no access to the process description, article, company or location when predicting.

## 1. Read a training example

The [W2RKG source graph](https://github.com/nancycyzl/W2RKG_application/tree/main/data_utils) links waste to a process, an output and references. Grouping retained training rows by name gives this example.

| Input | Recorded output | Target weight |
|---|---|---:|
| wooden pallets | activated carbon | ½ |
| wooden pallets | char | ½ |

The target describes the outputs that survived the data split. It does **not** mean half of all pallets become activated carbon. An undocumented use might be perfectly viable.

Another input, *wood ash*, has three labels in training. One is *mortar samples*. Two are *compressive strength* and *flexural strength*. These last two are properties. A model can win points for repeating an extraction error, which is why we need a reviewed evaluation set.

## 2. Understand the amount of evidence

| Quantity | Value | Interpretation |
|---|---:|---|
| Source graph rows | 33,679 | Several rows may describe one material or cite one paper. |
| Retained training pairs | 5,498 | Rows without usable source IDs and training rows sharing papers with reserved data are excluded. |
| Distinct training names | 991 | These are the actual training examples after grouping. |
| Possible output labels | 1,902 | One score per label. |
| Outputs seen for just one training name | 799 | Very little evidence for learning those labels. |
| Development names | 700 | None appears by the same normalised name in training. |
| Development names with no available correct label | 94 | Every model using this vocabulary must miss these. |

Only 763 of the 2,304 distinct development output labels occur in training. The recurring labels account for about 60% of development pairs. This is a strong reason to investigate descriptions of the *outputs* in the next experiment.

## 3. Turn text into numbers

Take the word *wood*. Pairs of adjacent characters include *wo*, *oo* and *od*. Triples include *woo* and *ood*. A four-character feature is *wood*. Boundary padding also lets the model recognise the starts and ends of names.

Count these fragments and give common ones less weight using inverse document frequency. Learn the vocabulary and its weights from the training names only. Scale the resulting vector to unit length when it has nonzero entries. Call this vector \(x\).

The model can now notice that *wooden pallets* and *wood waste* share letters. It must infer any useful association with *char* from training data. No chemical properties are supplied.

## 4. Add the hidden layer

The linear control assigns a score to each output using \(z=Wx+b\). For the neural network, the calculation becomes

$$
h=\operatorname{ReLU}(W_1x+b_1), \qquad z=W_2h+b_2.
$$

Each hidden unit combines evidence from several fragments. ReLU replaces negative values with zero. With no nonlinear activation between the two layers, they could be collapsed into a single linear transformation. The experiment asks whether that extra flexibility helps on unfamiliar names.

## 5. Follow one update by hand

Softmax converts scores into positive weights that sum to one. The loss averages the negative log weights of the observed outputs. For an input with recorded set \(Y\),

$$
p_j=\frac{e^{z_j}}{\sum_k e^{z_k}},\qquad
L=-\frac{1}{|Y|}\sum_{j\in Y}\log p_j.
$$

**Worked example with invented scores.** Suppose activated carbon receives 0.20 and char receives 0.10. The remaining outputs share 0.70. For wooden pallets, the loss is

$$
-\tfrac12(\log 0.20+\log 0.10)\approx 1.956.
$$

The derivative with respect to each score is \(p_j-y_j\), where \(y_j\) is the target weight. The two recorded labels have gradients −0.30 and −0.40. A step downhill pushes both scores up, with a stronger push for char. Each unrecorded label has a positive score gradient, so the loss also pushes down possible uses the graph missed. That is a limitation of this training objective.

Backpropagation carries these gradients through the output layer, the active ReLU units and the input layer. The optimiser updates the weights. Repeating training with different starting weights shows how sensitive the results are to initialisation.

## 6. Measure what changed

- **Hit@5** asks whether at least one of the top five is recorded.
- **Macro recall@5** asks what fraction of the recorded outputs the top five recover, giving each input name equal weight.
- **Mean reciprocal rank** gives 1 for a first-place hit, ½ for a first hit in second place, and zero if no correct label can be retrieved.

For *wood waste*, 17 of the 32 recorded development labels are available in the training vocabulary. Two correct suggestions in five would score a hit of 1 and recall of 2/32, or 6.25%. This explains why a model can score well on hit rate while recovering few of the possible uses.

Even an oracle limited to this vocabulary and five suggestions would achieve at most 86.57% hit rate and 48.45% macro recall on these development examples. The latter ceiling averages \(\min(5,|Y\cap V|)/|Y|\) across inputs, where \(V\) is the training output vocabulary.

## 7. Decide what counts as progress

The frequency baseline suggests the same five labels to everyone. Look at how often the trained model finds a hit where frequency missed, and how often it loses a hit that frequency found. A lower training loss alone gives no reason to adopt a more complicated model.

All scores are exploratory. Synonyms may cross splits and the graph was fused before splitting. The reserved test bucket remains unscored. Before making a stronger claim, separate entire material families and prevent shared papers between development and final evaluation. Actual workshop acceptance still needs its own evidence.
