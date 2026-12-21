"""Load a frozen MPNet checkpoint and encode input names on CPU."""

from collections.abc import Sequence
from pathlib import Path

import numpy as np
import torch

from .encode003 import DEFAULT_BATCH_SIZE, MAX_TOKENS, pool_embeddings


EMBEDDING_WIDTH = 768


def load_mpnet(path: Path):
    from transformers import AutoModel, AutoTokenizer

    torch.set_num_threads(2)
    options = {"local_files_only": True, "trust_remote_code": False}
    tokenizer = AutoTokenizer.from_pretrained(path, use_fast=True, **options)
    model = AutoModel.from_pretrained(path, use_safetensors=True, **options)
    if model.config.model_type != "mpnet" or model.config.hidden_size != EMBEDDING_WIDTH:
        raise ValueError(f"Unexpected MPNet model architecture in {path}")
    model.to(device="cpu", dtype=torch.float32)
    model.eval()
    model.requires_grad_(False)
    return tokenizer, model


@torch.inference_mode()
def encode_mpnet(names: Sequence[str], tokenizer, model,
                 batch_size: int = DEFAULT_BATCH_SIZE) -> np.ndarray:
    if batch_size < 1:
        raise ValueError("Batch size must be positive")
    embeddings = np.empty((len(names), EMBEDDING_WIDTH), dtype=np.float32)
    for start in range(0, len(names), batch_size):
        batch = list(names[start:start + batch_size])
        tokens = tokenizer(batch, padding=True, truncation=True, max_length=MAX_TOKENS,
                           return_tensors="pt", return_token_type_ids=False)
        tokens.pop("token_type_ids", None)
        hidden = model(**tokens).last_hidden_state
        vectors = pool_embeddings(hidden, tokens["attention_mask"]).float().numpy()
        if (vectors.shape != (len(batch), EMBEDDING_WIDTH)
                or not np.isfinite(vectors).all()
                or not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5, rtol=0)):
            raise ValueError(f"MPNet returned invalid embeddings for batch at index {start}")
        embeddings[start:start + len(batch)] = vectors
    return embeddings
