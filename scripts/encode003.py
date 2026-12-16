"""Encode experiment 003 train and development input names with frozen MiniLM."""

import argparse
import hashlib
import inspect
import json
from pathlib import Path
import tempfile

import numpy as np
import torch
import torch.nn.functional as F

if __package__:
    from .split003 import load_split
else:
    from split003 import load_split


MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MODEL_WEIGHTS_SHA256 = "53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db"
EMBEDDING_WIDTH = 384
MAX_TOKENS = 256
MAX_BATCH_SIZE = 64
DEFAULT_BATCH_SIZE = 32
TOKENIZER_FILES = ("config.json", "tokenizer.json", "tokenizer_config.json",
                   "special_tokens_map.json", "vocab.txt")


def file_sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def checkpoint_fingerprints(checkpoint: Path) -> dict[str, str]:
    weights = checkpoint / "model.safetensors"
    for required in (weights, checkpoint / "config.json", checkpoint / "tokenizer.json"):
        if not required.is_file():
            raise ValueError(f"Missing local MiniLM checkpoint file: {required}")
    digest = file_sha256(weights)
    if digest != MODEL_WEIGHTS_SHA256:
        raise ValueError(f"MiniLM checkpoint SHA256 mismatch: {weights} has {digest}, "
                         f"expected {MODEL_WEIGHTS_SHA256}")
    files = {
        filename: file_sha256(checkpoint / filename)
        for filename in TOKENIZER_FILES
        if (checkpoint / filename).is_file()
    }
    return {
        "weights_sha256": digest,
        "model_revision": MODEL_REVISION,
        "files_sha256": hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest(),
        "pooling_sha256": hashlib.sha256(
            f"max_tokens={MAX_TOKENS}\n{inspect.getsource(pool_embeddings)}".encode()
        ).hexdigest(),
    }


def pool_embeddings(hidden: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
    weights = attention_mask.unsqueeze(-1).to(hidden.dtype)
    mean = (hidden * weights).sum(dim=1) / weights.sum(dim=1).clamp_min(1)
    return F.normalize(mean, p=2, dim=1)


def load_encoder(checkpoint: Path):
    from transformers import AutoModel, AutoTokenizer

    torch.set_num_threads(2)
    options = {"local_files_only": True, "trust_remote_code": False}
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, use_fast=True, **options)
    model = AutoModel.from_pretrained(checkpoint, use_safetensors=True, **options)
    model.to(device="cpu", dtype=torch.float32)
    model.eval()
    model.requires_grad_(False)
    if model.config.model_type != "bert" or model.config.hidden_size != EMBEDDING_WIDTH:
        raise ValueError(f"Unexpected model architecture in {checkpoint}")
    return tokenizer, model


@torch.inference_mode()
def encode_names(names: list[str], tokenizer, model, batch_size: int) -> np.ndarray:
    if not 1 <= batch_size <= MAX_BATCH_SIZE:
        raise ValueError(f"Batch size must be between 1 and {MAX_BATCH_SIZE}")
    embeddings = np.empty((len(names), EMBEDDING_WIDTH), dtype=np.float32)
    for start in range(0, len(names), batch_size):
        batch = names[start:start + batch_size]
        tokens = tokenizer(batch, padding=True, truncation=True, max_length=MAX_TOKENS,
                           return_tensors="pt")
        hidden = model(**tokens).last_hidden_state
        vectors = pool_embeddings(hidden, tokens["attention_mask"]).numpy()
        if not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5):
            raise ValueError(f"MiniLM returned invalid embeddings for batch at index {start}")
        embeddings[start:start + len(batch)] = vectors
    return embeddings


def write_embeddings(output: Path, names: list[str], embeddings: np.ndarray,
                     fingerprints: dict[str, str], *, model_id: str = MODEL_ID) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with temporary.open("wb") as handle:
            np.savez_compressed(handle, names=np.asarray(names, dtype=np.str_),
                                embeddings=embeddings, model=np.asarray(model_id),
                                **fingerprints)
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/w2r.json"))
    parser.add_argument("--checkpoint", type=Path, default=Path("data/003_encoder"),
                        help=f"local checkpoint directory for {MODEL_ID}@{MODEL_REVISION}")
    parser.add_argument("--output", type=Path, default=Path("data/003_embeddings.npz"))
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    args = parser.parse_args()
    if not 1 <= args.batch_size <= MAX_BATCH_SIZE:
        parser.error(f"--batch-size must be between 1 and {MAX_BATCH_SIZE}")
    try:
        fingerprints = checkpoint_fingerprints(args.checkpoint)
    except ValueError as error:
        parser.error(str(error))
    train, dev = load_split(args.source)
    names = sorted(train.keys() | dev.keys())
    tokenizer, model = load_encoder(args.checkpoint)
    embeddings = encode_names(names, tokenizer, model, args.batch_size)
    write_embeddings(args.output, names, embeddings, fingerprints)
    print(f"Encoded {len(names)} input names with {MODEL_ID} to {args.output}")


if __name__ == "__main__":
    main()
