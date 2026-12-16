"""Export a stratified, training-only review sample for Experiment 003."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import random
import re
import unicodedata

if __package__:
    from .split import CHUNK_SUFFIX, DOI_PREFIX, SOURCE_SHA256, bucket, normalize
    from .split003 import _load_rows, split_rows
else:
    from split import CHUNK_SUFFIX, DOI_PREFIX, SOURCE_SHA256, bucket, normalize
    from split003 import _load_rows, split_rows


SAMPLE_SIZE = 50
SEED = 17
EXCERPT_LIMIT = 120
STRATA = ("one_training_input", "multiple_training_inputs")
FIELDS = ("row_id", "stratum", "input", "output", "process_excerpt")
FORMULA_START = re.compile(r"^[\s\x00-\x1f\x7f\ufeff]*[=+@-]")


def spreadsheet_text(value: str) -> str:
    """Escape strings that spreadsheet software could interpret as formulas."""
    if value.startswith(("\t", "\r", "\n")) or FORMULA_START.match(
        unicodedata.normalize("NFKC", value)
    ):
        return "'" + value
    return value


def _training_excerpts(rows: list[dict[str, str]], train: dict[str, set[str]]) -> dict:
    reserved_refs = set()
    potential_excerpts = []
    for row in rows:
        waste = normalize(row["waste"])
        output = normalize(row["transformed_resource"])
        refs = {
            ref
            for raw_ref in normalize(row["reference"]).split(", ")
            if DOI_PREFIX.match(ref := CHUNK_SUFFIX.sub("", raw_ref))
        }
        if waste and output and refs:
            if bucket(waste) < 2:
                reserved_refs.update(refs)
            elif output in train.get(waste, ()):
                potential_excerpts.append((waste, output, refs, row["transforming_process"]))

    excerpts = {}
    for waste, output, refs, process in potential_excerpts:
        if refs.isdisjoint(reserved_refs):
            pair = waste, output
            excerpt = " ".join(process.split())
            if not excerpts.get(pair):
                excerpts[pair] = spreadsheet_text(excerpt)[:EXCERPT_LIMIT]
    return excerpts


def sample_pairs(rows: list[dict[str, str]], per_stratum: int = SAMPLE_SIZE) -> tuple[list, dict]:
    train, _, _ = split_rows(rows)
    excerpts = _training_excerpts(rows, train)
    frequencies = Counter(output for outputs in train.values() for output in outputs)

    populations = {stratum: [] for stratum in STRATA}
    for waste, output in sorted((waste, output) for waste, outputs in train.items() for output in outputs):
        stratum = STRATA[0] if frequencies[output] == 1 else STRATA[1]
        populations[stratum].append((waste, output))

    rng = random.Random(SEED)
    sample = []
    for stratum, population in populations.items():
        for waste, output in rng.sample(population, per_stratum):
            sample.append((
                f"003-{len(sample) + 1:03d}",
                stratum,
                spreadsheet_text(waste),
                spreadsheet_text(output),
                excerpts[waste, output],
            ))
    return sample, {stratum: len(pairs) for stratum, pairs in populations.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, default=Path("data/003_review.csv"), nargs="?")
    args = parser.parse_args()
    if args.output.resolve() == args.source.resolve():
        parser.error("The source and CSV paths must differ.")
    sample, populations = sample_pairs(_load_rows(args.source))
    with args.output.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        writer.writerow(FIELDS)
        writer.writerows(sample)
    print(json.dumps({
        "source_sha256": SOURCE_SHA256,
        "seed": SEED,
        "pairs_per_stratum": SAMPLE_SIZE,
        "pair_populations": populations,
    }, indent=2))


if __name__ == "__main__":
    main()
