"""Rank historical recipient proxy labels with grouped leave-one-park-out evaluation."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re

import numpy as np
import torch

from scripts.compare003 import RIDGE_ALPHA, ridge_scores
from scripts.encode003 import MODEL_ID, checkpoint_fingerprints, encode_names, file_sha256, load_encoder


BASELINES = ("frequency", "exact_material", "semantic_max_cosine")
METHODS = (*BASELINES, "minilm_ridge")


def normalize(text):
    return " ".join(text.casefold().replace("_", " ").split())


def read_queries(source):
    grouped = defaultdict(set)
    audit = Counter()
    missing_by_park = Counter()
    with source.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            audit["source_rows"] += 1
            park = re.sub(r"^Kwinana\d{4}$", "Kwinana", row["location"].strip())
            label = normalize(row["Accepter_word_vector_term"])
            if not label:
                audit["missing_target_rows"] += 1
                missing_by_park[park] += 1
                continue
            material = normalize(row["Transaction_word_vector_term"])
            if not material:
                material = normalize(row["Transaction"])
                audit["raw_material_fallback_rows"] += bool(material)
            if not material:
                audit["missing_material_rows"] += 1
                continue
            if label in grouped[park, material]:
                audit["duplicate_park_material_label_rows"] += 1
            grouped[park, material].add(label)
            audit["eligible_rows_before_deduplication"] += 1
    audit["queries"] = len(grouped)
    audit["unique_park_material_label_observations"] = sum(map(len, grouped.values()))
    audit["unique_proxy_labels"] = len(set().union(*grouped.values()))
    return grouped, dict(audit), dict(sorted(missing_by_park.items()))


def training_data(keys, queries, vectors):
    labels = sorted(set().union(*(queries[key] for key in keys)))
    targets = torch.tensor([[float(label in queries[key]) for label in labels] for key in keys])
    return labels, torch.stack([vectors[material] for _, material in keys]), targets


def rank(scores, labels):
    return [labels[index] for index in torch.argsort(scores, descending=True, stable=True)[:5]]


def exact_rank(material_counts, global_counts):
    return sorted(global_counts, key=lambda label: (-material_counts[label], -global_counts[label], label))[:5]


def semantic_rank(similarity, targets, labels, global_counts):
    maxima = similarity[:, None].masked_fill(~targets.bool(), -torch.inf).amax(dim=0)
    scores = dict(zip(labels, maxima.tolist()))
    return sorted(labels, key=lambda label: (-scores[label], -global_counts[label], label))[:5]


def fit_refit(train, targets):
    x_mean, target_mean = train.mean(dim=0), targets.mean(dim=0)
    centered = train - x_mean
    gram = centered @ centered.T
    gram.diagonal().add_(RIDGE_ALPHA)
    weights = centered.T @ torch.cholesky_solve(targets - target_mean, torch.linalg.cholesky(gram))
    return {"x_mean": x_mean, "target_mean": target_mean, "weights": weights}


def score_refit(vectors, refit):
    return (vectors - refit["x_mean"]) @ refit["weights"] + refit["target_mean"]


def rank_refit(vector, refit):
    labels = refit["labels"]
    train, targets = refit["semantic_train"], refit["semantic_targets"]
    global_counts = dict(zip(labels, targets.sum(dim=0).tolist()))
    return {
        "recipient_proxy_top5": rank(score_refit(vector, refit), labels),
        "semantic_max_cosine_top5": semantic_rank(train @ vector, targets, labels, global_counts),
    }


def evaluate(queries, vectors):
    folds, predictions = {}, []
    for park in sorted({park for park, _ in queries}):
        train = sorted(key for key in queries if key[0] != park)
        test = sorted(key for key in queries if key[0] == park)
        labels, x_train, targets = training_data(train, queries, vectors)
        vocabulary = set(labels)
        x_test = torch.stack([vectors[material] for _, material in test])
        global_counts = dict(zip(labels, targets.sum(dim=0).tolist()))
        by_material = defaultdict(Counter)
        for key in train:
            by_material[key[1]].update(queries[key])
        frequency = rank(targets.sum(dim=0), labels)
        scores = ridge_scores(x_train, x_test, targets)
        similarities = x_test @ x_train.T
        rows = []
        for key, score, similarity in zip(test, scores, similarities):
            relevant = queries[key]
            material_seen = key[1] in by_material
            ranked = {"frequency": frequency,
                      "exact_material": exact_rank(by_material.get(key[1], Counter()), global_counts),
                      "semantic_max_cosine": semantic_rank(similarity, targets, labels, global_counts),
                      "minilm_ridge": rank(score, labels)}
            seen = len(relevant & vocabulary)
            rows.append({
                "park": park, "material": key[1], "targets": sorted(relevant), "top5": ranked,
                "label_coverage": seen / len(relevant), "query_coverage": float(seen > 0),
                "training_seen_targets": seen, "target_count": len(relevant),
                "material_seen_in_training": material_seen,
                "metrics": {
                    method: {"recall_at_5": len(relevant.intersection(result)) / len(relevant),
                             "hit_at_5": float(bool(relevant.intersection(result)))}
                    for method, result in ranked.items()
                },
            })
        folds[park] = {"training_queries": len(train), "training_labels": len(labels), **aggregate(rows)}
        predictions.extend(rows)
    return folds, predictions


def aggregate(rows):
    if not rows:
        return {"queries": 0}
    return {
        "queries": len(rows),
        "target_assignments": sum(row["target_count"] for row in rows),
        "training_seen_target_assignments": sum(row["training_seen_targets"] for row in rows),
        **{key: float(np.mean([row[key] for row in rows])) for key in ("label_coverage", "query_coverage")},
        **{
            method: {metric: float(np.mean([row["metrics"][method][metric] for row in rows]))
                     for metric in ("recall_at_5", "hit_at_5")}
            for method in METHODS
        },
    }


def subgroup_parks(predictions, seen):
    grouped = defaultdict(list)
    for row in predictions:
        if row["material_seen_in_training"] == seen:
            grouped[row["park"]].append(row)
    return grouped


def park_summary(folds):
    if not folds:
        return {"parks": 0}
    indices = np.random.default_rng(4).integers(len(folds), size=(10000, len(folds)))

    def summarize(values):
        values = np.asarray(values)
        lo, hi = np.quantile(values[indices].mean(axis=1), [0.025, 0.975])
        return {"mean": float(values.mean()), "park_bootstrap_95": [float(lo), float(hi)]}

    return {
        "parks": len(folds),
        **{coverage: summarize([fold[coverage] for fold in folds.values()])
           for coverage in ("label_coverage", "query_coverage")},
        **{
            method: {metric: summarize([fold[method][metric] for fold in folds.values()])
                     for metric in ("recall_at_5", "hit_at_5")}
            for method in METHODS
        },
        **{
            f"ridge_minus_{baseline}": {
                metric: summarize([fold["minilm_ridge"][metric] - fold[baseline][metric]
                                   for fold in folds.values()])
                for metric in ("recall_at_5", "hit_at_5")
            }
            for baseline in BASELINES
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/external/isdata/byproduct_candidates.csv"))
    parser.add_argument("--encoder", type=Path, default=Path("data/003_encoder"))
    parser.add_argument("--evidence", type=Path, default=Path("experiments/004_evidence/recipient.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/004"))
    parser.add_argument("--material", help="rank an input with the saved all-park refit")
    args = parser.parse_args()
    fingerprint = checkpoint_fingerprints(args.encoder)
    tokenizer, model = load_encoder(args.encoder)
    refit_path = args.output_dir / "recipient_refit.pt"
    if args.material is not None:
        material = normalize(args.material)
        if not material:
            parser.error("--material requires nonempty text")
        refit = torch.load(refit_path, map_location="cpu", weights_only=True)
        if refit["encoder"] != fingerprint or refit["ridge_alpha"] != RIDGE_ALPHA:
            parser.error("saved refit uses a different encoder or ridge penalty")
        vector = torch.from_numpy(encode_names([material], tokenizer, model, 32))[0]
        print(json.dumps({"material": material, **rank_refit(vector, refit)}, indent=2))
        return

    queries, audit, missing_by_park = read_queries(args.source)
    materials = sorted({material for _, material in queries})
    vectors = dict(zip(materials, torch.from_numpy(encode_names(materials, tokenizer, model, 32))))
    folds, predictions = evaluate(queries, vectors)
    labels, train, targets = training_data(sorted(queries), queries, vectors)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    torch.save({"labels": labels, "encoder": fingerprint, "ridge_alpha": RIDGE_ALPHA,
                "semantic_train": train, "semantic_targets": targets,
                **fit_refit(train, targets)}, refit_path)
    write_json(args.output_dir / "recipient_predictions.json", predictions)
    evidence = {
        "source_sha256": file_sha256(args.source),
        "encoder": {"model": MODEL_ID, **fingerprint},
        "ridge_alpha": RIDGE_ALPHA,
        "audit": audit,
        "missing_target_rows_by_park": missing_by_park,
        "protocol": [
            "Historical Accepter_word_vector_term is a proxy for recipient activity. Blank target rows were excluded. "
            "The proxy includes company names, such as CSBP and Air Liquide, and non-activity terms.",
            "Material-only query per park, using normalized Transaction_word_vector_term with raw Transaction fallback. "
            "Kwinana years were merged and repeated park/material/label observations were deduplicated.",
            "Each fold trains on all other parks. Frequency counts positive training queries per label. "
            "Exact material ranks labels by training park count for that normalized material, then by global "
            "training query frequency, then lexically. It falls back to frequency when the material is unseen. "
            "Semantic max cosine ranks each label by its best MiniLM cosine among positive training queries, "
            "then by global training query frequency and lexically.",
            "Frozen MiniLM features and centered ridge are fit with binary multilabel targets, using the 003 ridge penalty.",
            "Exact proxy-label matches only. Unseen targets remain in the recall denominator and count as misses. "
            "Label coverage averages each query's fraction of training-seen targets; query coverage requires at least one.",
            "Each fold averages over its queries. Park macro averages folds equally. Intervals resample whole parks "
            "with replacement in 10,000 draws, using the same draws for paired model differences.",
        ],
        "folds": folds,
        "pooled_queries": aggregate(predictions),
        "pooled_by_material_seen_in_training": {
            name: aggregate([row for row in predictions if row["material_seen_in_training"] == seen])
            for name, seen in (("seen", True), ("unseen", False))
        },
        "park_macro": park_summary(folds),
        "park_macro_by_material_seen_in_training": {
            name: park_summary({
                park: aggregate(rows)
                for park, rows in subgroup_parks(predictions, seen).items()
            })
            for name, seen in (("seen", True), ("unseen", False))
        },
    }
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.evidence, evidence)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
