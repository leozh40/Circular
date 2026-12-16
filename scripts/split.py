"""Load the checksum-pinned, DOI-disjoint training and development split."""

import hashlib
import json
from pathlib import Path
import re
from typing import Iterable


SOURCE_SHA256 = "4a3292d1abb7503afecb63a4b325aa0b2f4b965bc0a32ac2233a52564e185bd7"

# ECMAScript's whitespace set differs from Python's Unicode \s.
WHITESPACE = (
    "\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005"
    "\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
)
SPACE_RUN = re.compile(f"[{WHITESPACE}]+")
CHUNK_SUFFIX = re.compile(r"_chunk[0-9]+\Z")
DOI_PREFIX = re.compile(r"^10\.[0-9]+/")

LabelsByInput = dict[str, set[str]]


def normalize(value: str) -> str:
    return SPACE_RUN.sub(" ", value.lower().strip(WHITESPACE))


def bucket(value: str) -> int:
    hashed = 2166136261
    for char in value:
        hashed = ((hashed ^ ord(char)) * 16777619) & 0xFFFFFFFF
    return hashed % 5


def split_rows(rows: Iterable[dict[str, str]]) -> tuple[LabelsByInput, LabelsByInput]:
    """Reproduce audit.mjs, exposing labels for training and development only."""
    candidates = []
    reserved_refs = set()
    reserved_inputs = set()
    dev = {}
    for row in rows:
        waste = normalize(row["waste"])
        output = normalize(row["transformed_resource"])
        refs = {
            ref
            for raw_ref in normalize(row["reference"]).split(", ")
            if DOI_PREFIX.match(ref := CHUNK_SUFFIX.sub("", raw_ref))
        }
        if not waste or not output or not refs:
            continue
        partition = bucket(waste)
        if partition < 2:
            reserved_refs.update(refs)
            reserved_inputs.add(waste)
            if partition == 1:
                dev.setdefault(waste, set()).add(output)
        else:
            candidates.append((waste, output, refs))

    train = {}
    train_refs = set()
    for waste, output, refs in candidates:
        if refs.isdisjoint(reserved_refs):
            train.setdefault(waste, set()).add(output)
            train_refs.update(refs)
    if reserved_inputs.intersection(train) or reserved_refs.intersection(train_refs):
        raise ValueError("Training data overlaps a reserved input or DOI")
    return train, dev


def load_split(path: str | Path) -> tuple[LabelsByInput, LabelsByInput]:
    """Verify the source bytes before splitting the pinned W2RKG aggregate."""
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Source version changed. Inspect before comparing metrics.")
    return split_rows(json.loads(raw.decode("utf-8")))
