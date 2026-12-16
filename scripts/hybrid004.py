"""Evaluate a fixed frequency-plus-semantic-ridge hybrid on the 003 dev split."""
import json
from collections import Counter
from pathlib import Path

import numpy as np
import torch

from scripts.encode003 import MODEL_ID, MODEL_WEIGHTS_SHA256, EMBEDDING_WIDTH
from scripts.compare003 import family_bootstrap, hit_vector, load_embeddings, ridge_scores
from scripts.split003 import SOURCE_SHA256, family, load_split
from scripts.train import THREADS, evaluate, save_json, targets_for


def hybrid_rankings(ridge, n_outputs):
    """Keep three frequent outputs, then the remaining unseen ridge outputs."""
    return np.array([
        [*range(min(3, n_outputs)), *[int(i) for i in row if i >= 3]]
        for row in ridge
    ])


def run(source, embeddings, metrics_path, predictions_path):
    torch.set_num_threads(THREADS)
    train, dev = load_split(source)
    train_names, dev_names = sorted(train), sorted(dev)
    counts = Counter(label for labels in train.values() for label in labels)
    outputs = sorted(counts, key=lambda label: (-counts[label], label))
    x_train, x_dev, encoder = load_embeddings(embeddings, train_names, dev_names)
    if (encoder.get("model") != MODEL_ID
            or encoder.get("weights_sha256") != MODEL_WEIGHTS_SHA256
            or x_train.shape[1] != EMBEDDING_WIDTH):
        raise ValueError("Expected pinned MiniLM model, weights, and embedding width")
    scores = ridge_scores(x_train, x_dev, targets_for(train_names, train, outputs))
    ridge = np.argsort(-scores.numpy(), axis=1, kind="stable")
    rankings = {
        "frequency": np.broadcast_to(np.arange(len(outputs)), (len(dev), len(outputs))),
        "semantic_ridge": ridge,
        "hybrid": hybrid_rankings(ridge, len(outputs)),
    }
    relevant = [dev[name] for name in dev_names]
    hits = {key: hit_vector(value, relevant, outputs) for key, value in rankings.items()}
    metrics = {
        "source_sha256": SOURCE_SHA256,
        "encoder": encoder,
        "train_inputs": len(train),
        "dev_inputs": len(dev),
        "definition": "Top 3 global frequency outputs followed by nonduplicate semantic ridge outputs",
        "methods": {key: evaluate(value, relevant, outputs) for key, value in rankings.items()},
        "hit_at_5_differences": family_bootstrap(
            [family(name) for name in dev_names], hits,
            [("hybrid", "frequency"), ("semantic_ridge", "frequency")],
        ),
        "paired_vs_frequency": {
            key: {
                "wins": int((hits[key] & ~hits["frequency"]).sum()),
                "losses": int((~hits[key] & hits["frequency"]).sum()),
            }
            for key in ("hybrid", "semantic_ridge")
        },
    }
    save_json(metrics_path, metrics)
    save_json(predictions_path, {
        "queries": [
            {
                "input": name,
                "relevant": sorted(dev[name]),
                "top_5": {
                    key: [outputs[i] for i in value[row, :5]]
                    for key, value in rankings.items()
                },
            }
            for row, name in enumerate(dev_names)
        ]
    })
    return metrics


if __name__ == "__main__":
    print(json.dumps(run(
        Path("data/w2r.json"), Path("data/003_embeddings.npz"),
        Path("experiments/004_evidence/hybrid.json"), Path("data/004/hybrid_predictions.json"),
    ), indent=2))
