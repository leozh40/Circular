"""Measure frozen CPU text encoding on the exact inputs used by Circular 013."""
import gc
import platform
from statistics import median
from time import perf_counter

import numpy as np
import torch
import transformers

from scripts import encode003, encoder015, transfer006 as ref
from scripts.sources007b import ROOT, sha

LOCAL = ROOT / 'data/015'
REPORT = ROOT / 'experiments/015_encoder'
PLAN = '20d54ade9f97ebcf252ad4cb727a49957d82b1498d4f99b346113320fcc76480'
REVISION = 'e8c3b32edf5434bc2275fc9bab85f82640a19130'
WEIGHTS = '78c0197b6159d92658e319bc1d72e4c73a9a03dd03815e70e555c5ef05615658'


def verify(name):
    if name == 'minilm':
        expected = ref.read_json(ROOT / 'experiments/005_quality/results.json')['encoder']
        if ref.checkpoint_fingerprints(ref.ENCODER) != expected:
            raise ValueError('MiniLM checkpoint changed')
        return ref.ENCODER, encode003.MODEL_ID, encode003.MODEL_REVISION
    if name != 'mpnet':
        raise ValueError('Unknown encoder')
    path = LOCAL / 'mpnet'
    files = ref.read_json(REPORT / 'checkpoint.json')
    if files['model.safetensors'] != WEIGHTS or any(sha(path / f) != digest for f, digest in files.items()):
        raise ValueError('MPNet checkpoint changed')
    return path, 'sentence-transformers/all-mpnet-base-v2', REVISION


def benchmark(name, texts):
    path, model_id, revision = verify(name)
    if name == 'minilm':
        load, encode = encode003.load_encoder, encode003.encode_names
    else:
        load, encode = encoder015.load_mpnet, encoder015.encode_mpnet
    tokenizer, model = load(path)
    if torch.get_num_threads() != 2 or model.training:
        raise ValueError('Inconsistent CPU or model settings')
    encode(texts[:32], tokenizer, model, 32)
    times = []
    vectors = None
    for _ in range(3):
        start = perf_counter()
        values = encode(texts, tokenizer, model, 32)
        times.append(perf_counter() - start)
        if vectors is None:
            vectors = values
        elif not np.allclose(vectors, values, atol=1e-6):
            raise ValueError('Unstable encoder output')
    metrics = dict(model=model_id, revision=revision, texts=len(texts), dimension=vectors.shape[1],
                   parameters=sum(p.numel() for p in model.parameters()),
                   weights_bytes=(path / 'model.safetensors').stat().st_size,
                   seconds=times, median_seconds=median(times), vectors_bytes=vectors.nbytes,
                   cpu=platform.machine(), torch=str(torch.__version__), transformers=transformers.__version__)
    del tokenizer, model
    gc.collect()
    return dict(zip(texts, torch.from_numpy(vectors), strict=True)), metrics
