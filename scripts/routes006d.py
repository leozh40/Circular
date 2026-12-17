"""Evaluate destination rankings on questions from held-out Chilean origins."""

from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np


def _group(rows):
    questions = defaultdict(set)
    count = 0
    for origin, destination, code, commune, region in rows:
        questions[origin, code, commune, region].add(destination)
        count += 1
    return questions, count


def _ordered(counter):
    return tuple(sorted(counter, key=lambda destination: (-counter[destination], destination))[:5])


def _fill(first, broader):
    return tuple(dict.fromkeys((*first, *broader)))[:5]


def _reciprocal_rank(ranking, answers):
    return next((1 / rank for rank, destination in enumerate(ranking, 1)
                 if destination in answers), 0.0)


def _counts(questions, num_rows):
    return {
        "rows": num_rows,
        "questions": len(questions),
        "unique_question_destination_pairs": sum(map(len, questions.values())),
        "multi_answer_questions": sum(len(answers) > 1 for answers in questions.values()),
        "distinct_origins": len({key[0] for key in questions}),
        "distinct_codes": len({key[1] for key in questions}),
        "distinct_destinations": len({destination for answers in questions.values() for destination in answers}),
    }


def _pack(table, destination_index):
    keys = sorted(table)
    offsets = [0]
    indices = []
    counts = []
    for key in keys:
        for destination, count in sorted(table[key].items()):
            indices.append(destination_index[destination])
            counts.append(count)
        offsets.append(len(indices))
    return (np.array(keys, dtype=str), np.array(offsets, dtype=np.int64),
            np.array(indices, dtype=np.int64), np.array(counts, dtype=np.int64))


class NaiveBayes:
    """Sparse categorical counts and an empirical destination prior."""

    def __init__(self, arrays):
        self.arrays = arrays
        self.destinations = arrays["destinations"]
        totals = arrays["totals"]
        tables = []
        self.base_score = np.log(totals.astype(np.float64))
        for feature in ("code", "region", "commune"):
            keys = arrays[feature + "_keys"]
            self.base_score -= np.log(totals + len(keys) + 1)
            tables.append((
                {key: index for index, key in enumerate(keys)},
                arrays[feature + "_offsets"],
                arrays[feature + "_indices"],
                np.log1p(arrays[feature + "_counts"]),
            ))
        self.tables = tables

    @classmethod
    def fit(cls, totals, by_code, by_region, by_commune):
        destinations = sorted(totals)
        indexes = {destination: index for index, destination in enumerate(destinations)}
        arrays = {
            "destinations": np.array(destinations, dtype=np.int64),
            "totals": np.array([totals[destination] for destination in destinations], dtype=np.int64),
        }
        for feature, table in zip(("code", "region", "commune"), (by_code, by_region, by_commune)):
            for name, values in zip(("keys", "offsets", "indices", "counts"), _pack(table, indexes)):
                arrays[feature + "_" + name] = values
        return cls(arrays)

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as stream:
            np.savez_compressed(stream, **self.arrays)

    @classmethod
    def load(cls, path: Path):
        with np.load(path, allow_pickle=False) as archive:
            return cls(dict(archive))

    def rank(self, code, region, commune):
        score = self.base_score.copy()
        for value, (index, offsets, indices, counts) in zip((code, region, commune), self.tables):
            position = index.get(value)
            if position is not None:
                start, stop = offsets[position:position + 2]
                score[indices[start:stop]] += counts[start:stop]
        # The destination array is sorted by numeric ID. Stable sorting retains
        # that order among equal scores.
        order = np.argsort(-score, kind="stable")[:5]
        return tuple(map(int, self.destinations[order]))


def run(train_rows, test_rows, checkpoint: Path):
    train, train_row_count = _group(train_rows)
    test, test_row_count = _group(test_rows)
    if not {key[0] for key in train}.isdisjoint(key[0] for key in test):
        raise ValueError("origin overlap")
    if not test:
        raise ValueError("at least one test question is required")
    if not train:
        raise ValueError("at least one train question is required")

    totals = Counter()
    by_code, by_region, by_commune, by_region_code, by_commune_code = (
        defaultdict(Counter) for _ in range(5)
    )
    for (_, code, commune, region), answers in train.items():
        totals.update(answers)
        by_code[code].update(answers)
        by_region[region].update(answers)
        by_commune[commune].update(answers)
        by_region_code[region, code].update(answers)
        by_commune_code[commune, code].update(answers)

    model = NaiveBayes.fit(totals, by_code, by_region, by_commune)
    model.save(checkpoint)
    popularity = _ordered(totals)
    code_rankings, region_rankings, commune_rankings = (
        {key: _ordered(value) for key, value in table.items()}
        for table in (by_code, by_region_code, by_commune_code)
    )

    @lru_cache(maxsize=16384)
    def rankings(code, region, commune):
        code_ranking = _fill(code_rankings.get(code, ()), popularity)
        region_ranking = _fill(region_rankings.get((region, code), ()), code_ranking)
        commune_ranking = _fill(commune_rankings.get((commune, code), ()), region_ranking)
        return popularity, code_ranking, region_ranking, commune_ranking, model.rank(code, region, commune)

    names = ("popularity", "code", "region_code", "commune_code", "ml")
    comparisons = {name: {metric: Counter(wins=0, losses=0, ties=0)
                          for metric in ("top1", "top5", "mrr5")} for name in names[:-1]}
    scores = {name: Counter(top1_hits=0, top5_hits=0, reciprocal_rank_sum=0.0) for name in names}
    coverage = Counter(
        questions_with_seen_code=0, questions_with_seen_region_code=0,
        questions_with_seen_commune_code=0, questions_with_any_seen_destination=0,
        questions_with_only_seen_destinations=0, questions_with_unseen_destination=0,
        unseen_destination_pairs=0, seen_destination_pairs=0,
    )
    unseen_destinations = set()
    for key in sorted(test):
        _, code, commune, region = key
        answers = test[key]
        seen = answers.intersection(totals)
        unseen_destinations.update(answers - seen)
        coverage["questions_with_seen_code"] += code in by_code
        coverage["questions_with_seen_region_code"] += (region, code) in by_region_code
        coverage["questions_with_seen_commune_code"] += (commune, code) in by_commune_code
        coverage["questions_with_any_seen_destination"] += bool(seen)
        coverage["questions_with_only_seen_destinations"] += len(seen) == len(answers)
        coverage["questions_with_unseen_destination"] += len(seen) < len(answers)
        coverage["unseen_destination_pairs"] += len(answers) - len(seen)
        coverage["seen_destination_pairs"] += len(seen)
        ranks = [_reciprocal_rank(ranking, answers) for ranking in rankings(code, region, commune)]
        for name, score in zip(names, ranks):
            scores[name]["top1_hits"] += score == 1.0
            scores[name]["top5_hits"] += score > 0.0
            scores[name]["reciprocal_rank_sum"] += score
        ml = ranks[-1]
        for name, baseline in zip(names[:-1], ranks):
            for metric, pair in (("top1", (ml == 1.0, baseline == 1.0)),
                                 ("top5", (ml > 0, baseline > 0)),
                                 ("mrr5", (ml, baseline))):
                a, b = pair
                outcome = "wins" if a > b else "losses" if a < b else "ties"
                comparisons[name][metric][outcome] += 1

    denominator = len(test)
    metrics = {}
    for name, score in scores.items():
        metrics[name] = dict(score)
        for metric, count in (("top1", "top1_hits"), ("top5", "top5_hits"),
                              ("mrr5", "reciprocal_rank_sum")):
            metrics[name][metric] = score[count] / denominator if denominator else None
    # Prefer the more specific lookup in a tie. Selection uses aggregate MRR5.
    strongest = max(("commune_code", "region_code", "code"),
                    key=lambda name: scores[name]["reciprocal_rank_sum"])
    return {
        "train": _counts(train, train_row_count),
        "test": _counts(test, test_row_count),
        "coverage": {
            **coverage,
            "distinct_test_codes_seen_in_train": len({key[1] for key in test if key[1] in by_code}),
            "distinct_unseen_destinations": len(unseen_destinations),
        },
        "metrics": metrics,
        "ml_vs_baselines": comparisons,
        "strongest_local_lookup_by_mrr5": strongest,
        "ml_vs_strongest_local_lookup": comparisons[strongest],
    }
