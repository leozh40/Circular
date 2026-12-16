"""Compare features on development with python -m scripts.compare003 data/w2r.json."""

import argparse
import json
import platform
from collections import Counter
from pathlib import Path

import numpy as np
import torch

from scripts.split003 import SOURCE_SHA256, family, load_split
from scripts.train import (
    MIN_DF, NGRAM_RANGE, THREADS, TOP_K, evaluate, fit_tfidf, save_json, targets_for, transform,
)


NEIGHBORS = 10
RIDGE_ALPHA = 1.0
BOOTSTRAP_SEED = 17
BOOTSTRAP_DRAWS = 10000


def load_embeddings(path, train_names, dev_names):
    with np.load(path, allow_pickle=False) as archive:
        names, features = archive["names"], archive["embeddings"]
        metadata = {
            key: str(archive[key].item())
            for key in ("model", "weights_sha256", "files_sha256", "pooling_sha256")
            if key in archive
        }
    requested = train_names + dev_names
    if (
        names.ndim != 1
        or names.dtype.kind != "U"
        or len(names) != len(requested)
        or set(names.tolist()) != set(requested)
    ):
        raise ValueError("Embedding names must cover the training and development inputs exactly")
    if (
        features.ndim != 2
        or features.shape[0] != len(names)
        or not features.shape[1]
        or features.dtype != np.float32
        or not np.isfinite(features).all()
        or not metadata.get("model")
    ):
        raise ValueError("Expected finite float32 embeddings and a model identifier")
    index = {name: row for row, name in enumerate(names)}
    unit = torch.nn.functional.normalize(
        torch.from_numpy(features[[index[name] for name in requested]]), dim=1
    )
    return unit[:len(train_names)], unit[len(train_names):], metadata


def neighbor_scores(x_train, x_dev, targets):
    """Each positive neighbor transfers its cosine-weighted unit of label mass."""
    cosine = x_dev @ x_train.T
    order = torch.argsort(cosine, dim=1, descending=True, stable=True)[:, :NEIGHBORS]
    weights = cosine.gather(1, order).clamp_min_(0)
    return torch.bmm(weights.unsqueeze(1), targets[order]).squeeze(1)


def ridge_scores(x_train, x_dev, targets):
    """Fit one unpenalized intercept per output using centered dual ridge."""
    x_mean = x_train.mean(dim=0)
    target_mean = targets.mean(dim=0)
    centered = x_train - x_mean
    gram = centered @ centered.T
    gram.diagonal().add_(RIDGE_ALPHA)
    coefficients = torch.cholesky_solve(targets - target_mean, torch.linalg.cholesky(gram))
    return (x_dev - x_mean) @ centered.T @ coefficients + target_mean


def hit_vector(rankings, relevant, outputs):
    return np.array([
        any(outputs[i] in labels for i in ranked[:TOP_K])
        for ranked, labels in zip(rankings, relevant, strict=True)
    ])


def family_bootstrap(families, hits, comparisons):
    """Resample whole development families, retaining each sampled family's query count."""
    unique_families, group = np.unique(families, return_inverse=True)
    sizes = np.bincount(group)
    differences = np.column_stack([
        hits[method].astype(int) - hits[reference] for method, reference in comparisons
    ])
    family_sums = np.column_stack([
        np.bincount(group, weights=delta) for delta in differences.T
    ])
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    effects = []
    for start in range(0, BOOTSTRAP_DRAWS, 200):
        count = min(200, BOOTSTRAP_DRAWS - start)
        sampled = rng.integers(len(unique_families), size=(count, len(unique_families)))
        effects.append(family_sums[sampled].sum(axis=1) / sizes[sampled].sum(axis=1, keepdims=True))
    lower, upper = np.quantile(np.concatenate(effects), [0.025, 0.975], axis=0)
    return {
        f"{method}_minus_{reference}": {
            "difference": float(differences[:, i].mean()),
            "ci_95": [float(lower[i]), float(upper[i])],
        }
        for i, (method, reference) in enumerate(comparisons)
    }


def run(source, metrics_path, predictions_path, embeddings_path=None):
    torch.set_num_threads(THREADS)
    train, dev = load_split(source)
    train_names, dev_names = sorted(train), sorted(dev)
    families = [family(name) for name in dev_names]
    relevant = [dev[name] for name in dev_names]
    counts = Counter(label for labels in train.values() for label in labels)
    outputs = sorted(counts, key=lambda label: (-counts[label], label))
    targets = targets_for(train_names, train, outputs)
    vocabulary, idf = fit_tfidf(train_names)
    char_train = transform(train_names, vocabulary, idf)
    char_dev = transform(dev_names, vocabulary, idf)
    representations = {"char": (char_train, char_dev)}
    encoder = None
    if embeddings_path is not None:
        x_train, x_dev, encoder = load_embeddings(embeddings_path, train_names, dev_names)
        representations["semantic"] = (x_train, x_dev)
        encoder["features"] = x_train.shape[1]

    rankings = {"frequency": np.broadcast_to(np.arange(len(outputs)), (len(dev), len(outputs)))}
    for name, (x_train, x_dev) in representations.items():
        for method, score in (("neighbors", neighbor_scores), ("ridge", ridge_scores)):
            # The columns start in frequency order to break ties, including zero transfer.
            rankings[f"{name}_{method}"] = np.argsort(
                -score(x_train, x_dev, targets).numpy(), axis=1, kind="stable"
            )

    comparisons = [(method, "frequency") for method in rankings if method != "frequency"]
    if encoder is not None:
        comparisons.append(("semantic_ridge", "char_ridge"))
    hits = {method: hit_vector(ranking, relevant, outputs) for method, ranking in rankings.items()}
    metrics = {
        "source_sha256": SOURCE_SHA256,
        "runtime": {
            "python": platform.python_version(),
            "torch": str(torch.__version__),
            "numpy": np.__version__,
            "platform": platform.system(),
            "machine": platform.machine(),
            "device": "cpu",
            "torch_threads": THREADS,
        },
        "dimensions": {
            "train_inputs": len(train),
            "dev_inputs": len(dev),
            "train_families": len({family(name) for name in train_names}),
            "dev_families": len(set(families)),
            "train_outputs": len(outputs),
            "char_features": len(vocabulary),
            "dev_inputs_with_known_output": sum(bool(counts.keys() & labels) for labels in relevant),
            "dev_inputs_with_nonzero_char_vector": int(char_dev.any(dim=1).sum()),
        },
        "settings": {
            "top_k": TOP_K,
            "ngram_range": NGRAM_RANGE,
            "min_document_frequency": MIN_DF,
            "neighbors": NEIGHBORS,
            "ridge_alpha": RIDGE_ALPHA,
            "family_bootstrap_seed": BOOTSTRAP_SEED,
            "family_bootstrap_draws": BOOTSTRAP_DRAWS,
        },
        "encoder": encoder,
        "methods": {
            method: evaluate(ranking, relevant, outputs) for method, ranking in rankings.items()
        },
        "hit_at_5_differences": family_bootstrap(families, hits, comparisons),
    }
    save_json(predictions_path, {
        "queries": [
            {
                "input": name,
                "family": families[row],
                "relevant": sorted(dev[name]),
                "available_relevant": sorted(dev[name] & counts.keys()),
                "top_5": {
                    method: [outputs[i] for i in ranking[row, :TOP_K]]
                    for method, ranking in rankings.items()
                },
            }
            for row, name in enumerate(dev_names)
        ]
    })
    save_json(metrics_path, metrics)
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--embeddings", type=Path, default=Path("data/003_embeddings.npz"))
    parser.add_argument("--metrics", type=Path, default=Path("experiments/003_semantic/metrics.json"))
    parser.add_argument("--predictions", type=Path, default=Path("data/003_predictions.json"))
    parser.add_argument("--baseline-only", action="store_true", help="Skip frozen embeddings")
    args = parser.parse_args()
    embeddings = None if args.baseline_only else args.embeddings
    print(json.dumps(run(args.source, args.metrics, args.predictions, embeddings), indent=2))


if __name__ == "__main__":
    main()
