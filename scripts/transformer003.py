"""Compare a scratch character Transformer with the 002 MLP on the 003 split."""

import argparse
import json
import platform
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from torch import nn

from scripts.compare003 import BOOTSTRAP_DRAWS, BOOTSTRAP_SEED, family_bootstrap, hit_vector
from scripts.split003 import SOURCE_SHA256, family, load_split
from scripts.train import (
    BATCH_SIZE, EPOCHS, HIDDEN_UNITS, LEARNING_RATE as MLP_LEARNING_RATE, MIN_DF,
    NGRAM_RANGE, SEEDS, THREADS, TOP_K, WEIGHT_DECAY, evaluate, fit as fit_mlp,
    fit_tfidf, save_json, targets_for, transform,
)


PAD = 0
UNK = 1
MAX_LENGTH = 64
WIDTH = 48
HEADS = 4
LAYERS = 1
FEEDFORWARD = 96
DROPOUT = 0.1
LEARNING_RATE = 0.003


def fit_tokens(train_names):
    """Reserve 0 for padding and 1 for out-of-vocabulary characters."""
    return {char: i for i, char in enumerate(sorted(set("".join(train_names))), start=2)}


def encode(names, tokens):
    encoded = torch.full((len(names), MAX_LENGTH), PAD, dtype=torch.long)
    for row, name in enumerate(names):
        ids = [tokens.get(char, UNK) for char in name[:MAX_LENGTH]] or [UNK]
        encoded[row, :len(ids)] = torch.tensor(ids)
    return encoded


class CharacterTransformer(nn.Module):
    def __init__(self, n_tokens, n_outputs):
        super().__init__()
        self.characters = nn.Embedding(n_tokens, WIDTH, padding_idx=PAD)
        self.positions = nn.Embedding(MAX_LENGTH, WIDTH)
        layer = nn.TransformerEncoderLayer(
            d_model=WIDTH,
            nhead=HEADS,
            dim_feedforward=FEEDFORWARD,
            dropout=DROPOUT,
            batch_first=True,
        )
        self.encoder = nn.TransformerEncoder(layer, num_layers=LAYERS, enable_nested_tensor=False)
        self.output = nn.Linear(WIDTH, n_outputs)

    def forward(self, ids):
        valid = ids.ne(PAD)
        # Remove padding columns unused by the batch before computing attention.
        length = int(valid.sum(dim=1).max())
        ids, valid = ids[:, :length], valid[:, :length]
        positions = torch.arange(length, device=ids.device)
        hidden = self.encoder(
            self.characters(ids) + self.positions(positions), src_key_padding_mask=~valid
        )
        pooled = (hidden * valid.unsqueeze(-1)).sum(dim=1) / valid.sum(dim=1, keepdim=True)
        return self.output(pooled)


def fit_transformer(x, targets, n_tokens, seed):
    torch.manual_seed(seed)
    shuffle = torch.Generator().manual_seed(seed)
    model = CharacterTransformer(n_tokens, targets.shape[1])
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY)
    loss_for = nn.CrossEntropyLoss()
    losses = []
    for _ in range(EPOCHS):
        total = 0.0
        for batch in torch.randperm(len(x), generator=shuffle).split(BATCH_SIZE):
            optimizer.zero_grad()
            loss = loss_for(model(x[batch]), targets[batch])
            loss.backward()
            optimizer.step()
            total += loss.item() * len(batch)
        losses.append(total / len(x))
    return model.eval(), losses


@torch.inference_mode()
def rank(model, inputs):
    logits = torch.cat([model(batch) for batch in inputs.split(BATCH_SIZE)])
    return np.argsort(-logits.numpy(), axis=1, kind="stable")


def run(source, metrics_path, checkpoint_path, predictions_path):
    started = perf_counter()
    torch.set_num_threads(THREADS)
    train, dev = load_split(source)
    train_names, dev_names = sorted(train), sorted(dev)
    relevant = [dev[name] for name in dev_names]
    families = [family(name) for name in dev_names]
    counts = Counter(label for labels in train.values() for label in labels)
    outputs = sorted(counts, key=lambda label: (-counts[label], label))
    targets = targets_for(train_names, train, outputs)

    tokens = fit_tokens(train_names)
    n_tokens = len(tokens) + 2
    token_train, token_dev = (encode(names, tokens) for names in (train_names, dev_names))
    vocabulary, idf = fit_tfidf(train_names)
    tfidf_train, tfidf_dev = (
        transform(names, vocabulary, idf) for names in (train_names, dev_names)
    )

    frequency = np.broadcast_to(np.arange(len(outputs)), (len(dev), len(outputs)))
    seed_17_hits = {"frequency": hit_vector(frequency, relevant, outputs)}
    top_by_seed = {}
    methods = {"frequency": evaluate(frequency, relevant, outputs)}
    for method, x_train, x_dev, fit, capacity in (
        ("mlp", tfidf_train, tfidf_dev, fit_mlp, HIDDEN_UNITS),
        ("transformer", token_train, token_dev, fit_transformer, n_tokens),
    ):
        runs, top_by_seed[method] = [], {}
        for seed in SEEDS:
            before_training = perf_counter()
            model, losses = fit(x_train, targets, capacity, seed)
            duration = perf_counter() - before_training
            ranked = rank(model, x_dev)
            metrics = evaluate(ranked, relevant, outputs)
            top_by_seed[method][seed] = ranked[:, :TOP_K].copy()
            runs.append({
                "seed": seed, **metrics, "train_loss_by_epoch": losses,
                "training_seconds": round(duration, 3),
            })
            print(f"{method} seed {seed} ({duration:.2f}s) {metrics}", flush=True)
            if seed == SEEDS[0]:
                seed_17_hits[method] = hit_vector(ranked, relevant, outputs)
                if method == "transformer":
                    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
                    torch.save({
                        "seed": seed, "tokens": tokens, "outputs": outputs, "pad": PAD, "unk": UNK,
                        "max_length": MAX_LENGTH,
                        "architecture": {"width": WIDTH, "heads": HEADS, "layers": LAYERS,
                                         "feedforward": FEEDFORWARD, "dropout": DROPOUT},
                        "state_dict": model.state_dict(),
                    }, checkpoint_path)
        methods[method] = {
            "parameters": sum(p.numel() for p in model.parameters()),
            "runs": runs,
            "mean": {metric: float(np.mean([run[metric] for run in runs])) for metric in metrics},
            "population_std": {
                metric: float(np.std([run[metric] for run in runs])) for metric in metrics
            },
        }

    save_json(predictions_path, {
        "seeds": SEEDS,
        "queries": [
            {
                "input": name,
                "family": families[row],
                "relevant": sorted(relevant[row]),
                "available_relevant": sorted(relevant[row] & counts.keys()),
                "top_5": {
                    "frequency": [outputs[i] for i in frequency[row, :TOP_K]],
                    **{
                        method: {
                            seed: [outputs[i] for i in ranking[row]]
                            for seed, ranking in rankings.items()
                        }
                        for method, rankings in top_by_seed.items()
                    },
                },
            }
            for row, name in enumerate(dev_names)
        ],
    })
    report = {
        "source_sha256": SOURCE_SHA256,
        "runtime": {
            "python": platform.python_version(), "torch": str(torch.__version__),
            "numpy": np.__version__, "platform": platform.system(), "machine": platform.machine(),
            "device": "cpu", "torch_threads": THREADS,
        },
        "dimensions": {
            "train_inputs": len(train), "dev_inputs": len(dev),
            "train_families": len({family(name) for name in train_names}),
            "dev_families": len(set(families)),
            "train_outputs": len(outputs),
            "dev_inputs_with_known_output": sum(bool(counts.keys() & labels) for labels in relevant),
            "char_tfidf_features": len(vocabulary), "transformer_tokens_including_pad_unk": n_tokens,
            "train_names_truncated": sum(len(name) > MAX_LENGTH for name in train_names),
            "dev_names_truncated": sum(len(name) > MAX_LENGTH for name in dev_names),
            "dev_names_with_unknown_tokens": int(token_dev.eq(UNK).any(dim=1).sum()),
        },
        "settings": {
            "top_k": TOP_K, "seeds": SEEDS, "epochs": EPOCHS, "batch_size": BATCH_SIZE,
            "optimizer": "AdamW", "weight_decay": WEIGHT_DECAY,
            "loss": "softmax cross entropy with uniform targets over recorded positives",
            "mlp": {"ngram_range": NGRAM_RANGE, "min_document_frequency": MIN_DF,
                    "hidden_units": HIDDEN_UNITS, "learning_rate": MLP_LEARNING_RATE},
            "transformer": {"pad": PAD, "unk": UNK, "max_length": MAX_LENGTH, "width": WIDTH,
                            "heads": HEADS, "layers": LAYERS, "feedforward": FEEDFORWARD,
                            "dropout": DROPOUT, "learned_positions": True,
                            "pooling": "masked mean", "learning_rate": LEARNING_RATE},
            "family_bootstrap_seed": BOOTSTRAP_SEED, "family_bootstrap_draws": BOOTSTRAP_DRAWS,
            "comparison_model_seed": SEEDS[0],
        },
        "methods": methods,
        "seed_17_hit_at_5_differences": family_bootstrap(
            families, seed_17_hits,
            [("transformer", "frequency"), ("mlp", "frequency"), ("transformer", "mlp")],
        ),
        "elapsed_seconds": round(perf_counter() - started, 3),
    }
    save_json(metrics_path, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=Path("data/w2r.json"))
    parser.add_argument("--metrics", type=Path, default=Path("experiments/003_semantic/transformer.json"))
    parser.add_argument("--checkpoint", type=Path, default=Path("data/003_transformer.pt"))
    parser.add_argument("--predictions", type=Path, default=Path("data/003_transformer_predictions.json"))
    args = parser.parse_args()
    print(json.dumps(run(args.source, args.metrics, args.checkpoint, args.predictions), indent=2))


if __name__ == "__main__":
    main()
