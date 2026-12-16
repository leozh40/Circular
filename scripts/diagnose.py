"""Compare neural and popularity rankings using development labels only."""

import argparse
from collections import Counter
import json
from pathlib import Path

from split import load_split


def popularity_ranking(train):
    counts = Counter(label for labels in train.values() for label in labels)
    # JavaScript string comparisons in audit.mjs order UTF-16 code units.
    return sorted(counts, key=lambda label: (-counts[label], label.encode("utf-16-be")))[:5]


def hit_count(rankings, labels, queries):
    return sum(bool(labels[query].intersection(rankings[query])) for query in queries)


def compare_rankings(train, dev, popularity, by_seed):
    """Report counts and rates over the same queries for every seed."""
    if not dev or not by_seed or len(popularity) != 5 or len(set(popularity)) != 5:
        raise ValueError("Expected development labels, seeds, and five distinct popular outputs")
    vocabulary = set().union(*train.values())
    if not vocabulary.issuperset(popularity):
        raise ValueError("Popularity contains an output absent from training")
    queries = set(dev)
    baseline = dict.fromkeys(queries, popularity)
    dev_outputs = set().union(*dev.values())
    strata = {
        "1_to_2": {query for query in queries if 1 <= len(dev[query]) <= 2},
        "3_or_more": {query for query in queries if len(dev[query]) >= 3},
    }
    if sum(map(len, strata.values())) != len(queries):
        raise ValueError("Every development query must have observed labels")

    def hit_metrics(hits, count):
        return {"hits": hits, "hit_at_5": hits / count if count else None}

    unseen_pairs = sum(len(labels - vocabulary) for labels in dev.values())
    observed_pairs = sum(map(len, dev.values()))
    predictions = {}
    for seed, rankings in by_seed.items():
        if rankings.keys() != dev.keys():
            raise ValueError(f"Development query coverage differs for seed {seed}")
        if any(len(ranking) != 5 or len(set(ranking)) != 5 for ranking in rankings.values()):
            raise ValueError(f"Expected five distinct ranked outputs for every query in seed {seed}")
        unique_predictions = {output for ranking in rankings.values() for output in ranking}
        overlap = Counter(len(set(ranking).intersection(popularity)) for ranking in rankings.values())
        paired = Counter(
            (bool(dev[query].intersection(rankings[query])),
             bool(dev[query].intersection(popularity)))
            for query in queries
        )
        predictions[str(seed)] = {
            **hit_metrics(paired[True, True] + paired[True, False], len(queries)),
            "distinct_ranked_top_five_lists": len({tuple(ranking) for ranking in rankings.values()}),
            "unique_predicted_outputs": len(unique_predictions),
            "unique_predicted_outputs_absent_from_training": len(unique_predictions - vocabulary),
            "prediction_slots_absent_from_training": sum(
                len(set(ranking) - vocabulary) for ranking in rankings.values()
            ),
            "popularity_overlap": {
                "queries_by_number_of_shared_outputs": {str(k): overlap[k] for k in range(6)},
                "mean_shared_outputs_per_query": sum(k * count for k, count in overlap.items()) / len(queries),
                "queries_with_identical_ranked_list": sum(
                    list(ranking) == list(popularity) for ranking in rankings.values()
                ),
            },
            "paired_hit_at_5": {
                "neural_only": paired[True, False],
                "popularity_only": paired[False, True],
                "both_hit": paired[True, True],
                "both_miss": paired[False, False],
            },
            "by_observed_label_count": {
                name: hit_metrics(hit_count(rankings, dev, group), len(group))
                for name, group in strata.items()
            },
        }

    return {
        "development_queries": len(queries),
        "training_vocabulary_size": len(vocabulary),
        "observed_development_outputs": {
            "distinct_outputs": len(dev_outputs),
            "distinct_outputs_absent_from_training": len(dev_outputs - vocabulary),
            "query_output_pairs": observed_pairs,
            "query_output_pairs_absent_from_training": unseen_pairs,
            "share_of_pairs_absent_from_training": unseen_pairs / observed_pairs,
            "queries_with_any_output_absent_from_training": sum(
                bool(labels - vocabulary) for labels in dev.values()
            ),
            "queries_with_all_outputs_absent_from_training": sum(
                labels.isdisjoint(vocabulary) for labels in dev.values()
            ),
        },
        "popularity": {
            **hit_metrics(hit_count(baseline, dev, queries), len(queries)),
            "distinct_ranked_top_five_lists": 1,
            "unique_predicted_outputs": len(popularity),
            "by_observed_label_count": {
                name: {"queries": len(group), **hit_metrics(hit_count(baseline, dev, group), len(group))}
                for name, group in strata.items()
            },
        },
        "neural_by_seed": predictions,
    }


def diagnose(train, dev, payload):
    popular = popularity_ranking(train)
    rows = payload["queries"]
    if len(rows) != len(dev) or {row["input"] for row in rows} != set(dev):
        raise ValueError("Prediction file must cover each development query exactly once")
    for row in rows:
        if set(row["relevant"]) != dev[row["input"]] or row["frequency"] != popular:
            raise ValueError(f"Development labels or popularity ranking disagree for {row['input']}")
    seeds = {str(seed) for seed in payload["seeds"]}
    result = {"neural_by_model": {}}
    for model in ("linear", "mlp"):
        if any(row[model].keys() != seeds for row in rows):
            raise ValueError(f"Prediction file has inconsistent seed coverage for {model}")
        by_seed = {
            seed: {row["input"]: row[model][seed] for row in rows}
            for seed in sorted(seeds, key=int)
        }
        comparison = compare_rankings(train, dev, popular, by_seed)
        result["neural_by_model"][model] = comparison.pop("neural_by_seed")
        result.update(comparison)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/w2r.json"))
    parser.add_argument("--predictions", type=Path, default=Path("data/002_dev_predictions.json"))
    parser.add_argument("--output", type=Path, default=Path("experiments/002_neural/diagnostics.json"))
    args = parser.parse_args()

    train, dev = load_split(args.source)
    result = diagnose(train, dev, json.loads(args.predictions.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
