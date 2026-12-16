"""Audit paper and lexical-family isolation without returning bucket 0 labels.

Run from the repository root with python -m scripts.split003 data/w2r.json.
"""

import argparse
from collections import defaultdict
from collections.abc import Iterable
import hashlib
import json
from pathlib import Path
import re
import unicodedata

if __package__:
    from .split import CHUNK_SUFFIX, DOI_PREFIX, SOURCE_SHA256, LabelsByInput, bucket, normalize
else:
    from split import CHUNK_SUFFIX, DOI_PREFIX, SOURCE_SHA256, LabelsByInput, bucket, normalize


WORD = re.compile(r"[^\W_]+")
SINGULAR_EXCEPTIONS = {"physics", "species", "series", "news", "citrus"}
Row = tuple[str, str, set[str]]


def _singular(word: str) -> str:
    if len(word) < 4 or word in SINGULAR_EXCEPTIONS:
        return word
    if len(word) >= 5 and word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith(("ches", "shes", "xes", "sses", "zzes")):
        return word[:-2]
    if word.endswith("s") and not word.endswith(("ss", "is", "us")):
        return word[:-1]
    return word


def family(name: str) -> str:
    """Group surface variants while keeping word order and material modifiers.

    Forms use Unicode compatibility normalization, case folding, punctuation
    boundaries, a limited plural heuristic and a common final waste/residue token
    after a qualifier. This cannot resolve synonyms, abbreviations, compound words,
    irregular inflections or ambiguous materials reliably.
    """
    normalized = normalize(unicodedata.normalize("NFKC", name).casefold())
    words = [_singular(word) for word in WORD.findall(normalized)]
    if len(words) > 1 and words[-1] == "residue":
        words[-1] = "waste"
    return " ".join(words) if words else ":" + normalized


def _papers(rows: Iterable[Row]) -> set[str]:
    return {ref for _, _, refs in rows for ref in refs}


def _families(rows: Iterable[Row]) -> set[str]:
    return {family(waste) for waste, _, _ in rows}


def _labels(rows: Iterable[Row]) -> LabelsByInput:
    labels = {}
    for waste, output, _ in rows:
        labels.setdefault(waste, set()).add(output)
    return labels


def _counts(rows: list[Row]) -> dict[str, int]:
    labels = _labels(rows)
    return {
        "rows": len(rows),
        "edges": sum(map(len, labels.values())),
        "inputs": len(labels),
        "families": len({family(waste) for waste in labels}),
        "paper_ids": len(_papers(rows)),
    }


def _overlap(train: list[Row], dev: list[Row], test: list[Row]) -> dict:
    papers = [_papers(rows) for rows in (train, dev, test)]
    families = [_families(rows) for rows in (train, dev, test)]
    return {
        name: {
            "paper_ids": len(papers[i] & papers[j]),
            "families": len(families[i] & families[j]),
        }
        for name, i, j in (
            ("train_dev", 0, 1), ("train_test", 0, 2), ("dev_test", 1, 2)
        )
    }


def split_rows(rows: Iterable[dict[str, str]]) -> tuple[LabelsByInput, LabelsByInput, dict]:
    """Return train, development and aggregate audit counts from the input rows."""
    test, original_dev, candidates = [], [], []
    partitions = (test, original_dev, candidates, candidates, candidates)
    source_rows = 0
    for row in rows:
        source_rows += 1
        waste = normalize(row["waste"])
        output = normalize(row["transformed_resource"])
        refs = {
            ref
            for raw_ref in normalize(row["reference"]).split(", ")
            if DOI_PREFIX.match(ref := CHUNK_SUFFIX.sub("", raw_ref))
        }
        if waste and output and refs:
            partitions[bucket(waste)].append((waste, output, refs))

    test_papers = _papers(test)
    test_families = _families(test)
    reserved_papers = test_papers | _papers(original_dev)
    reserved_families = test_families | _families(original_dev)

    # Keep the previous row-level training DOI purge, including every original dev DOI.
    original_train = [row for row in candidates if row[2].isdisjoint(reserved_papers)]
    train = [row for row in original_train if family(row[0]) not in reserved_families]

    # A normalized input/output edge can appear under several processes or references.
    # Drop every dev row for an edge if any occurrence cites a bucket 0 paper.
    dev_edge_papers = defaultdict(set)
    for waste, output, refs in original_dev:
        dev_edge_papers[waste, output].update(refs)
    paper_filtered_dev = [
        row for row in original_dev if dev_edge_papers[row[:2]].isdisjoint(test_papers)
    ]
    dev = [row for row in paper_filtered_dev if family(row[0]) not in test_families]

    overlap_after = _overlap(train, dev, test)
    if any(count for pair in overlap_after.values() for count in pair.values()):
        raise ValueError("Experiment 003 partitions share paper IDs or lexical families.")
    if _families(train) & reserved_families or _papers(train) & reserved_papers:
        raise ValueError("Training data overlaps the original reserved families or paper IDs.")

    stages = {
        "test_reserved": _counts(test),
        "train_candidates": _counts(candidates),
        "train_after_paper_purge": _counts(original_train),
        "train_final": _counts(train),
        "dev_original": _counts(original_dev),
        "dev_after_paper_purge": _counts(paper_filtered_dev),
        "dev_final": _counts(dev),
    }
    train_labels, dev_labels = _labels(train), _labels(dev)
    train_outputs = {output for outputs in train_labels.values() for output in outputs}
    report = {
        "source_rows": source_rows,
        "ineligible_rows": source_rows - len(candidates) - len(original_dev) - len(test),
        "rules": {
            "buckets": "Original input hash. Bucket 0 reserved, bucket 1 development, buckets 2–4 train candidates.",
            "paper_ids": "DOIs after removing chunk suffixes. Train rows disjoint from all original buckets 0 and 1 paper IDs. Dev edges disjoint from bucket 0 paper IDs across all rows for each normalized input/output pair.",
            "families": "Unicode compatibility normalization and case folding, alphanumeric tokens in original order, limited plural handling, and final waste/residue equivalence after a qualifier. Train excludes all original buckets 0 and 1 families; dev excludes bucket 0 families.",
            "limitations": "Lexical groups can miss aliases and can conflate different materials. DOI isolation is limited to parsed DOI references. Counts are in-domain and contain no reserved labels.",
        },
        "stages": stages,
        "attrition": {
            step: {unit: stages[before][unit] - stages[after][unit] for unit in ("rows", "edges", "inputs", "families")}
            for step, before, after in (
                ("train_paper_purge", "train_candidates", "train_after_paper_purge"),
                ("train_family_purge", "train_after_paper_purge", "train_final"),
                ("dev_paper_purge", "dev_original", "dev_after_paper_purge"),
                ("dev_family_purge", "dev_after_paper_purge", "dev_final"),
            )
        },
        "overlap_before": _overlap(original_train, original_dev, test),
        "overlap_after": overlap_after,
        "candidate_outputs": len(train_outputs),
        "dev_inputs_with_candidate": sum(bool(outputs & train_outputs) for outputs in dev_labels.values()),
    }
    return train_labels, dev_labels, report


def _load_rows(path: str | Path) -> list[dict[str, str]]:
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Source version changed. Inspect before comparing metrics.")
    return json.loads(raw.decode("utf-8"))


def load_split(path: str | Path) -> tuple[LabelsByInput, LabelsByInput]:
    """Read the checksum-pinned training and development labels."""
    train, dev, _ = split_rows(_load_rows(path))
    return train, dev


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    _, _, report = split_rows(_load_rows(args.source))
    print(json.dumps({"source_sha256": SOURCE_SHA256, **report}, indent=2))


if __name__ == "__main__":
    main()
