"""Rank known outputs from a waste name with character TF-IDF and PyTorch."""

import argparse
import hashlib
import json
import platform
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from torch import nn

if __package__:
    from .split import load_split
else:
    from split import load_split


NGRAM_RANGE = (2, 4)
MIN_DF = 2
HIDDEN_UNITS = 96
SEEDS = (17, 23, 41, 53, 67)
EPOCHS = 25
BATCH_SIZE = 64
LEARNING_RATE = 0.005
WEIGHT_DECAY = 0.01
THREADS = 2
TOP_K = 5


def grams(name):
    padded = f"  {name}  "
    return Counter(
        padded[i : i + n]
        for n in range(NGRAM_RANGE[0], NGRAM_RANGE[1] + 1)
        for i in range(len(padded) - n + 1)
    )


def fit_tfidf(names):
    df = Counter(gram for name in names for gram in grams(name))
    vocabulary = sorted(gram for gram, count in df.items() if count >= MIN_DF)
    idf = np.array(
        [1 + np.log((1 + len(names)) / (1 + df[gram])) for gram in vocabulary],
        dtype=np.float32,
    )
    return vocabulary, idf


def transform(names, vocabulary, idf):
    index = {gram: i for i, gram in enumerate(vocabulary)}
    matrix = np.zeros((len(names), len(vocabulary)), dtype=np.float32)
    for row, name in enumerate(names):
        for gram, count in grams(name).items():
            if gram in index:
                col = index[gram]
                matrix[row, col] = count * idf[col]
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return torch.from_numpy(matrix / np.where(norms > 0, norms, 1))


def targets_for(names, train, outputs):
    index = {label: i for i, label in enumerate(outputs)}
    targets = torch.zeros((len(names), len(outputs)))
    for row, name in enumerate(names):
        labels = train[name]
        targets[row, [index[label] for label in labels]] = 1 / len(labels)
    return targets


def build_model(n_features, n_outputs, hidden_units):
    if hidden_units:
        return nn.Sequential(
            nn.Linear(n_features, hidden_units), nn.ReLU(), nn.Linear(hidden_units, n_outputs)
        )
    return nn.Linear(n_features, n_outputs)


def fit(x, targets, hidden_units, seed):
    torch.manual_seed(seed)
    generator = torch.Generator().manual_seed(seed)
    model = build_model(x.shape[1], targets.shape[1], hidden_units)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY)
    # Recorded outputs share the target mass. Every output still competes in softmax.
    loss_for = nn.CrossEntropyLoss()
    losses = []
    model.train()
    for _ in range(EPOCHS):
        order = torch.randperm(len(x), generator=generator)
        epoch_loss = 0.0
        for batch in order.split(BATCH_SIZE):
            optimizer.zero_grad()
            loss = loss_for(model(x[batch]), targets[batch])
            loss.backward()
            optimizer.step()
            epoch_loss += loss.item() * len(batch)
        losses.append(epoch_loss / len(x))
    return model.eval(), losses


def evaluate(rankings, relevant, outputs):
    """Average over all queries, including those with no known relevant output."""
    hits, recalls, reciprocal_ranks = [], [], []
    for ranked, labels in zip(rankings, relevant, strict=True):
        top = [outputs[i] for i in ranked[:TOP_K]]
        n_hit = sum(label in labels for label in top)
        first = next((rank for rank, i in enumerate(ranked, 1) if outputs[i] in labels), 0)
        hits.append(n_hit > 0)
        recalls.append(n_hit / len(labels))
        reciprocal_ranks.append(1 / first if first else 0)
    return {
        "hits_at_5": sum(hits),
        "hit_at_5": float(np.mean(hits)),
        "macro_recall_at_5": float(np.mean(recalls)),
        "mrr": float(np.mean(reciprocal_ranks)),
    }


def count_without_name_features(names, vocabulary):
    known = {gram for gram in vocabulary if gram.strip(" ")}
    return sum(not known.intersection(grams(name)) for name in names)


def save_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run(source, metrics_path, checkpoint_path, predictions_path):
    start = perf_counter()
    torch.set_num_threads(THREADS)
    train, dev = load_split(source)
    train_names, dev_names = sorted(train), sorted(dev)
    relevant = [dev[name] for name in dev_names]
    counts = Counter(label for labels in train.values() for label in labels)
    # Keep this order for deterministic score ties and the frequency baseline.
    outputs = sorted(counts, key=lambda label: (-counts[label], label))
    vocabulary, idf = fit_tfidf(train_names)
    x_train, x_dev = (transform(names, vocabulary, idf) for names in (train_names, dev_names))
    targets = targets_for(train_names, train, outputs)

    frequency = np.broadcast_to(np.arange(len(outputs)), (len(dev), len(outputs)))
    rankings_to_save = {"linear": {}, "mlp": {}}
    metrics = {
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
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
            "train_outputs": len(outputs),
            "char_features": len(vocabulary),
            "dev_inputs_with_known_output": sum(bool(counts.keys() & labels) for labels in relevant),
            "dev_inputs_with_no_known_name_grams": count_without_name_features(dev_names, vocabulary),
        },
        "hyperparameters": {
            "ngram_range": NGRAM_RANGE,
            "min_document_frequency": MIN_DF,
            "tf": "raw count",
            "idf": "1 + log((1 + train inputs) / (1 + document frequency))",
            "feature_normalization": "L2",
            "loss": "softmax cross entropy with a uniform target over observed positives",
            "hidden_units": HIDDEN_UNITS,
            "optimizer": "AdamW",
            "learning_rate": LEARNING_RATE,
            "weight_decay": WEIGHT_DECAY,
            "epochs": EPOCHS,
            "batch_size": BATCH_SIZE,
            "seeds": SEEDS,
        },
        "frequency": evaluate(frequency, relevant, outputs),
    }
    for name, hidden_units in (("linear", 0), ("mlp", HIDDEN_UNITS)):
        runs = []
        for seed in SEEDS:
            started = perf_counter()
            model, losses = fit(x_train, targets, hidden_units, seed)
            training_seconds = perf_counter() - started
            with torch.inference_mode():
                ranked = np.argsort(-model(x_dev).numpy(), axis=1, kind="stable")
            results = evaluate(ranked, relevant, outputs)
            runs.append(
                {
                    "seed": seed,
                    **results,
                    "training_seconds": round(training_seconds, 3),
                    "train_loss_by_epoch": losses,
                }
            )
            print(f"{name} seed {seed} ({training_seconds:.2f}s): {results}", flush=True)
            rankings_to_save[name][seed] = ranked[:, :TOP_K].copy()
            if hidden_units and seed == SEEDS[0]:
                checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
                torch.save(
                    {
                        "seed": seed,
                        "hidden_units": hidden_units,
                        "ngram_range": NGRAM_RANGE,
                        "vocabulary": vocabulary,
                        "idf": torch.from_numpy(idf),
                        "outputs": outputs,
                        "state_dict": model.state_dict(),
                    },
                    checkpoint_path,
                )
        metrics[name] = {
            "parameters": sum(parameter.numel() for parameter in model.parameters()),
            "runs": runs,
            "mean": {metric: float(np.mean([run[metric] for run in runs])) for metric in results},
            "population_std": {
                metric: float(np.std([run[metric] for run in runs])) for metric in results
            },
        }
    save_json(
        predictions_path,
        {
            "seeds": SEEDS,
            "queries": [
                {
                    "input": name,
                    "relevant": sorted(labels),
                    "frequency": [outputs[i] for i in frequency[row, :TOP_K]],
                    **{
                        method: {
                            seed: [outputs[i] for i in ranking[row]]
                            for seed, ranking in by_seed.items()
                        }
                        for method, by_seed in rankings_to_save.items()
                    },
                }
                for row, (name, labels) in enumerate(zip(dev_names, relevant, strict=True))
            ],
        },
    )
    metrics["elapsed_seconds"] = round(perf_counter() - start, 3)
    save_json(metrics_path, metrics)
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--metrics", type=Path, default=Path("experiments/002_neural/metrics.json"))
    parser.add_argument("--checkpoint", type=Path, default=Path("data/002_checkpoint.pt"))
    parser.add_argument("--predictions", type=Path, default=Path("data/002_dev_predictions.json"))
    args = parser.parse_args()
    print(json.dumps(run(args.source, args.metrics, args.checkpoint, args.predictions), indent=2))


if __name__ == "__main__":
    main()
