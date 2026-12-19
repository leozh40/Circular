"""Score activities by lexical similarity to their supporting materials."""

import math
import re
from collections import Counter, defaultdict


def _ngrams(name):
    counts = Counter()
    for word in re.findall(r'[^\W_]+', name.lower()):
        padded = f' {word} '
        for length in range(3, 6):
            counts.update(padded[start:start + length]
                          for start in range(len(padded) - length + 1))
    return counts


def _weights(counts, idf):
    weights = {gram: count * idf[gram] for gram, count in counts.items() if gram in idf}
    norm = math.sqrt(sum(weight ** 2 for weight in weights.values()))
    return {gram: weight / norm for gram, weight in weights.items()}


def lexical_scores(train_names, targets, query_names):
    """Return each query's best TF-IDF cosine for each supported activity."""
    if targets.ndim != 2 or targets.shape[0] != len(train_names):
        raise ValueError('Training names and target rows must align')

    train_counts = [_ngrams(name) for name in train_names]
    frequency = Counter()
    for counts in train_counts:
        frequency.update(counts.keys())
    idf = {gram: 1 + math.log((1 + len(train_names)) / (1 + count))
           for gram, count in frequency.items()}

    activities_by_material = [[] for _ in train_names]
    for material, activity in targets.nonzero().tolist():
        activities_by_material[material].append(activity)

    postings = defaultdict(list)
    for material, counts in enumerate(train_counts):
        if activities_by_material[material]:
            for gram, weight in _weights(counts, idf).items():
                postings[gram].append((material, weight))

    rows = []
    for name in query_names:
        similarity = defaultdict(float)
        for gram, weight in _weights(_ngrams(name), idf).items():
            for material, train_weight in postings.get(gram, ()):
                similarity[material] += weight * train_weight

        scores = [0.] * targets.shape[1]
        for material, score in similarity.items():
            for activity in activities_by_material[material]:
                scores[activity] = max(scores[activity], min(score, 1.))
        rows.append(scores)
    return targets.new_tensor(rows).reshape(len(rows), targets.shape[1])
