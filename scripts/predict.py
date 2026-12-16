"""Show speculative literature rankings for a waste name."""

import argparse
from pathlib import Path

import torch

if __package__:
    from .split import normalize
    from .train import NGRAM_RANGE, TOP_K, build_model, grams, transform
else:
    from split import normalize
    from train import NGRAM_RANGE, TOP_K, build_model, grams, transform


DEFAULT_CHECKPOINT = Path(__file__).resolve().parents[1] / "data" / "002_checkpoint.pt"
WARNING = "Speculative literature ranking only. The suggestions require independent validation."


@torch.inference_mode()
def predict(name, checkpoint):
    """Return ranked outputs and vocabulary coverage of distinct, non-padding grams."""
    if checkpoint["ngram_range"] != NGRAM_RANGE:
        raise ValueError("Checkpoint uses a different character n-gram range.")

    name = normalize(name)
    vocabulary = checkpoint["vocabulary"]
    query_grams = {gram for gram in grams(name) if gram.strip(" ")}
    known = len(query_grams.intersection(vocabulary))
    total = len(query_grams)
    if not known:
        return [], known, total

    outputs = checkpoint["outputs"]
    model = build_model(len(vocabulary), len(outputs), checkpoint["hidden_units"])
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    scores = model(transform([name], vocabulary, checkpoint["idf"].numpy()))[0]
    ranks = scores.argsort(descending=True, stable=True)[:TOP_K]
    return [outputs[int(i)] for i in ranks], known, total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="+", help="Waste name to rank")
    parser.add_argument("--checkpoint", type=Path, default=DEFAULT_CHECKPOINT)
    args = parser.parse_args()
    try:
        checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
        ranked, known, total = predict(" ".join(args.query), checkpoint)
    except (FileNotFoundError, ValueError) as error:
        parser.exit(1, f"{error}\n")

    print(WARNING)
    coverage = known / total if total else 0
    print(f"Character feature coverage: {known}/{total} ({coverage:.1%})")
    if not ranked:
        print("Abstained because the query contains no known character features.")
    for position, output in enumerate(ranked, 1):
        print(f"{position}. {output}")


if __name__ == "__main__":
    main()
